# ==================================================================================================================== #
#             _____           _ _               _____ _ _                     _                                        #
#  _ __  _   |_   _|__   ___ | (_)_ __   __ _  |  ___(_) | ___  ___ _   _ ___| |_ ___ _ __ ___                         #
# | '_ \| | | || |/ _ \ / _ \| | | '_ \ / _` | | |_  | | |/ _ \/ __| | | / __| __/ _ \ '_ ` _ \                        #
# | |_) | |_| || | (_) | (_) | | | | | | (_| |_|  _| | | |  __/\__ \ |_| \__ \ ||  __/ | | | | |                       #
# | .__/ \__, ||_|\___/ \___/|_|_|_| |_|\__, (_)_|   |_|_|\___||___/\__, |___/\__\___|_| |_| |_|                       #
# |_|    |___/                          |___/                       |___/                                              #
# ==================================================================================================================== #
# Authors:                                                                                                             #
#   Patrick Lehmann                                                                                                    #
#                                                                                                                      #
# License:                                                                                                             #
# ==================================================================================================================== #
# Copyright 2026-2026 Patrick Lehmann - Boetzingen, Germany                                                            #
#                                                                                                                      #
# Licensed under the Apache License, Version 2.0 (the "License");                                                      #
# you may not use this file except in compliance with the License.                                                     #
# You may obtain a copy of the License at                                                                              #
#                                                                                                                      #
#   http://www.apache.org/licenses/LICENSE-2.0                                                                         #
#                                                                                                                      #
# Unless required by applicable law or agreed to in writing, software                                                  #
# distributed under the License is distributed on an "AS IS" BASIS,                                                    #
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.                                             #
# See the License for the specific language governing permissions and                                                  #
# limitations under the License.                                                                                       #
#                                                                                                                      #
# SPDX-License-Identifier: Apache-2.0                                                                                  #
# ==================================================================================================================== #
#
"""
Unit tests for :mod:`pyTooling.Filesystem.Lock`: an exclusive lock on a lock file with a timeout.
"""
from inspect                   import getfile
from os                        import environ, pathsep
from pathlib                   import Path
from subprocess                import run as subprocess_run
from sys                       import executable, platform as sys_platform
from tempfile                  import TemporaryDirectory
from textwrap                  import dedent
from threading                 import Thread
from time                      import sleep
from typing                    import Callable
from unittest.mock             import patch

from pyTooling.Filesystem      import FilesystemError
from pyTooling.Filesystem.Lock import FileLock, FileLockError, FileLockUsageError
from pyTooling.Testing         import Testcase


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unittest <testcase module>'")
	exit(1)


REFUSAL = PermissionError if sys_platform == "win32" else BlockingIOError
"""The exception the operating system raises for a lock held elsewhere."""

CHILD_SCRIPT = dedent("""\
	import sys
	from pathlib import Path
	from pyTooling.Filesystem.Lock import FileLock, FileLockError

	try:
		with FileLock(Path(sys.argv[1]), 0.2):
			print("locked")
	except FileLockError:
		print("timeout")
""")
"""Script run in a second process, trying to acquire the lock for 0.2 seconds."""


class Instantiation(Testcase):
	def test_FileLock(self) -> None:
		lock = FileLock(Path("file.lock"))

		self.assertEqual(Path("file.lock"), lock.Path)
		self.assertEqual(10.0, lock.Timeout)
		self.assertFalse(lock.IsLocked)
		self.assertFalse(Path("file.lock").exists())

	def test_Timeout_Int(self) -> None:
		lock = FileLock(Path("file.lock"), 2)

		self.assertIsInstance(lock.Timeout, float)
		self.assertEqual(2.0, lock.Timeout)

	def test_Timeout_Zero(self) -> None:
		lock = FileLock(Path("file.lock"), 0)

		self.assertEqual(0.0, lock.Timeout)

	def test_PollingInterval(self) -> None:
		self.assertEqual(0.05, FileLock.POLLING_INTERVAL)

	def test_Exceptions(self) -> None:
		self.assertIsSubclass(FileLockError, FilesystemError)
		self.assertIsSubclass(FileLockUsageError, FilesystemError)


class Parameters(Testcase):
	def test_Path_None(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = FileLock(None)

		self.assertEqual("Parameter 'path' is None.", str(context.exception))

	def test_Path_Type(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = FileLock("file.lock")

		self.assertEqual("Parameter 'path' is not of type 'Path'.", str(context.exception))
		self.assertEqual(["Got type 'str'."], context.exception.__notes__)

	def test_Timeout_None(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = FileLock(Path("file.lock"), None)

		self.assertEqual("Parameter 'timeout' is None.", str(context.exception))

	def test_Timeout_Type(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = FileLock(Path("file.lock"), "1.0")

		self.assertEqual("Parameter 'timeout' is not of type 'float' or 'int'.", str(context.exception))
		self.assertEqual(["Got type 'str'."], context.exception.__notes__)

	def test_Timeout_Bool(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = FileLock(Path("file.lock"), True)

		self.assertEqual("Parameter 'timeout' is not of type 'float' or 'int'.", str(context.exception))
		self.assertEqual(["Got type 'bool'."], context.exception.__notes__)

	def test_Timeout_Negative(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = FileLock(Path("file.lock"), -0.5)

		self.assertEqual("Parameter 'timeout' is negative.", str(context.exception))
		self.assertEqual(["Got value '-0.5'."], context.exception.__notes__)


class Locking(Testcase):
	_path: Path

	def setUp(self) -> None:
		super().setUp()

		self._path = Path(self.enterContext(TemporaryDirectory())) / "file.lock"

	def test_Lock(self) -> None:
		lock = FileLock(self._path, 0.2)

		with lock as context:
			self.assertIs(lock, context)
			self.assertTrue(lock.IsLocked)
			self.assertTrue(self._path.exists())

		self.assertFalse(lock.IsLocked)
		self.assertTrue(self._path.exists())

	def test_Lock_ExistingFile(self) -> None:
		self._path.write_text("content")

		with FileLock(self._path, 0.2):
			pass

		self.assertEqual("content", self._path.read_text())

	def test_Lock_Again(self) -> None:
		"""A file lock is entered again after its ``with`` block."""
		lock = FileLock(self._path, 0.2)

		with lock:
			pass

		with lock:
			self.assertTrue(lock.IsLocked)

		self.assertFalse(lock.IsLocked)

	def test_Lock_Exception(self) -> None:
		"""An exception raised in the ``with`` block propagates, and the lock is released."""
		lock = FileLock(self._path, 0.2)

		with self.assertRaises(KeyError):
			with lock:
				raise KeyError("key")

		self.assertFalse(lock.IsLocked)

		with FileLock(self._path, 0):
			pass

	def test_Reentrant(self) -> None:
		lock = FileLock(self._path, 0.2)

		with lock:
			with self.assertRaises(FileLockUsageError) as context:
				with lock:
					pass

			self.assertEqual(f"File lock '{self._path}' is entered already.", str(context.exception))
			self.assertTrue(lock.IsLocked)

		self.assertFalse(lock.IsLocked)

	def test_SecondLock(self) -> None:
		"""A second file lock of the same lock file waits for its timeout, also within one process."""
		second = FileLock(self._path, 0.2)

		with FileLock(self._path, 0.2):
			with self.assertRaises(FileLockError) as context:
				with second:
					pass

		self.assertEqual(f"Lock file '{self._path}' is locked by another holder.", str(context.exception))
		self.assertEqual(["Waited 0.2 seconds."], context.exception.__notes__)
		self.assertIsInstance(context.exception.__cause__, REFUSAL)
		self.assertFalse(second.IsLocked)

		with second:
			self.assertTrue(second.IsLocked)

	def test_SecondLock_TimeoutZero(self) -> None:
		with FileLock(self._path, 0.2):
			with self.assertRaises(FileLockError) as context:
				with FileLock(self._path, 0):
					pass

		self.assertEqual(["Waited 0.0 seconds."], context.exception.__notes__)

	def test_SecondLock_Waits(self) -> None:
		"""A second file lock acquires the lock, when the first releases it before the timeout ends."""
		first = FileLock(self._path, 0.2)

		def release() -> None:
			"""Nested function releasing the first lock after 0.2 seconds."""
			sleep(0.2)
			first.__exit__()

		first.__enter__()
		thread = Thread(target=release)
		thread.start()

		with FileLock(self._path, 10.0) as second:
			self.assertTrue(second.IsLocked)
			self.assertFalse(first.IsLocked)

		thread.join()


class AnotherProcess(Testcase):
	_path:        Path
	_environment: dict[str, str]

	def setUp(self) -> None:
		super().setUp()

		self._path = Path(self.enterContext(TemporaryDirectory())) / "file.lock"

		pythonPath = str(Path(getfile(FileLock)).parents[2])
		if "PYTHONPATH" in environ:
			pythonPath = f"{pythonPath}{pathsep}{environ['PYTHONPATH']}"

		self._environment = dict(environ)
		self._environment["PYTHONPATH"] = pythonPath

	def test_Locked(self) -> None:
		with FileLock(self._path, 0.2):
			result = subprocess_run(
				[executable, "-c", CHILD_SCRIPT, str(self._path)],
				capture_output=True, text=True, timeout=60.0, env=self._environment
			)

		self.assertEqual(0, result.returncode, msg=result.stderr)
		self.assertEqual("timeout\n", result.stdout)

	def test_Unlocked(self) -> None:
		with FileLock(self._path, 0.2):
			pass

		result = subprocess_run(
			[executable, "-c", CHILD_SCRIPT, str(self._path)],
			capture_output=True, text=True, timeout=60.0, env=self._environment
		)

		self.assertEqual(0, result.returncode, msg=result.stderr)
		self.assertEqual("locked\n", result.stdout)


class WindowsLocking(Testcase):
	"""The Windows branch, with :func:`msvcrt.locking` replaced by a stub, so it runs on every platform."""

	_path:  Path
	_calls: list[tuple[int, int, int]]

	def setUp(self) -> None:
		super().setUp()

		self._path = Path(self.enterContext(TemporaryDirectory())) / "file.lock"
		self._calls = []

		self.enterContext(patch("pyTooling.Filesystem.Lock.sys_platform", "win32"))
		self.enterContext(patch("pyTooling.Filesystem.Lock.LK_NBLCK", 2, create=True))
		self.enterContext(patch("pyTooling.Filesystem.Lock.LK_UNLCK", 0, create=True))

	def _Stub(self, refusals: int) -> Callable[[int, int, int], None]:
		"""
		Return a stub of :func:`msvcrt.locking`, which records its calls and refuses the first locking attempts.

		:param refusals: Number of attempts to refuse with a :exc:`PermissionError`.
		:returns:        The stub.
		"""
		calls = self._calls

		def locking(descriptor: int, mode: int, byteCount: int) -> None:
			"""Nested function recording a call, and refusing it while refusals are left."""
			calls.append((descriptor, mode, byteCount))
			if mode == 2 and sum(1 for call in calls if call[1] == 2) <= refusals:
				raise PermissionError(13, "Permission denied")

		return locking

	def test_Lock(self) -> None:
		self.enterContext(patch("pyTooling.Filesystem.Lock.locking", self._Stub(2), create=True))

		lock = FileLock(self._path, 1.0)
		with lock:
			self.assertTrue(lock.IsLocked)

		self.assertFalse(lock.IsLocked)
		self.assertEqual(4, len(self._calls))

		descriptor = self._calls[0][0]
		self.assertEqual([(descriptor, 2, 1)] * 3, self._calls[:3])
		self.assertEqual((descriptor, 0, 1), self._calls[3])

	def test_Timeout(self) -> None:
		self.enterContext(patch("pyTooling.Filesystem.Lock.locking", self._Stub(1000), create=True))

		lock = FileLock(self._path, 0.2)
		with self.assertRaises(FileLockError) as context:
			with lock:
				pass

		self.assertIsInstance(context.exception.__cause__, PermissionError)
		self.assertFalse(lock.IsLocked)
		self.assertTrue(all(call[1] == 2 for call in self._calls))
