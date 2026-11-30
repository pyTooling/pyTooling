# ==================================================================================================================== #
#             _____           _ _               _               _    _                                                 #
#  _ __  _   |_   _|__   ___ | (_)_ __   __ _  | |    ___   ___| | _(_)_ __   __ _                                     #
# | '_ \| | | || |/ _ \ / _ \| | | '_ \ / _` | | |   / _ \ / __| |/ / | '_ \ / _` |                                    #
# | |_) | |_| || | (_) | (_) | | | | | | (_| |_| |__| (_) | (__|   <| | | | | (_| |                                    #
# | .__/ \__, ||_|\___/ \___/|_|_|_| |_|\__, (_)_____\___/ \___|_|\_\_|_| |_|\__, |                                    #
# |_|    |___/                          |___/                                |___/                                     #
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
Unit tests for :mod:`pyTooling.Locking`: an exclusive lock on a lock file with a timeout.
"""
from contextlib            import chdir
from inspect               import getfile
from os                    import environ, pathsep, symlink
from pathlib               import Path
from subprocess            import PIPE, Popen, run as subprocess_run
from sys                   import executable, platform as sys_platform
from tempfile              import TemporaryDirectory
from textwrap              import dedent
from threading             import Thread
from time                  import perf_counter_ns, sleep
from typing                import Callable
from unittest.mock         import patch

from pytest                import mark

from pyTooling.Exceptions  import InvalidOperationError, ToolingException
from pyTooling.Locking     import LockingError, FileLock, FileLockError, FileLockUsageError
from pyTooling.Testing     import Testcase


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unittest <testcase module>'")
	exit(1)


REFUSAL = PermissionError if sys_platform == "win32" else BlockingIOError
"""The exception the operating system raises for a lock held by another process."""

CHILD_SCRIPT = dedent("""\
	import sys
	from pathlib import Path
	from pyTooling.Locking import FileLock, FileLockError

	try:
		with FileLock(Path(sys.argv[1]), float(sys.argv[2])):
			print("locked")
	except FileLockError:
		print("timeout")
""")
"""Script run in a second process, trying to acquire the lock within a timeout."""

HOLDER_SCRIPT = dedent("""\
	import sys
	from pathlib import Path
	from pyTooling.Locking import FileLock

	with FileLock(Path(sys.argv[1]), 0):
		print("locked", flush=True)
		sys.stdin.read()
""")
"""Script run in a second process, holding the lock until its standard input is closed."""


class Instantiation(Testcase):
	def test_FileLock(self) -> None:
		lock = FileLock(Path("file.lock"))

		self.assertEqual(Path("file.lock"), lock.Path)
		self.assertEqual(10.0, lock.Timeout)
		self.assertFalse(lock.IsReentrant)
		self.assertFalse(lock.IsLocked)
		self.assertFalse(Path("file.lock").exists())

	def test_Reentrant(self) -> None:
		lock = FileLock(Path("file.lock"), 1.0, True)

		self.assertTrue(lock.IsReentrant)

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
		self.assertIsSubclass(LockingError, ToolingException)
		self.assertIsSubclass(FileLockError, LockingError)
		self.assertIsSubclass(FileLockUsageError, LockingError)
		self.assertIsSubclass(FileLockUsageError, InvalidOperationError)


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

	def test_Reentrant_None(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = FileLock(Path("file.lock"), 1.0, None)

		self.assertEqual("Parameter 'reentrant' is None.", str(context.exception))

	def test_Reentrant_Type(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = FileLock(Path("file.lock"), 1.0, 1)

		self.assertEqual("Parameter 'reentrant' is not of type 'bool'.", str(context.exception))
		self.assertEqual(["Got type 'int'."], context.exception.__notes__)


class Acquiring(Testcase):
	_directory: Path
	_path:      Path

	def setUp(self) -> None:
		super().setUp()

		self._directory = Path(self.enterContext(TemporaryDirectory()))
		self._path =      self._directory / "file.lock"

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

	def test_Lock_AfterExit(self) -> None:
		"""Another file lock of the same lock file is entered after the first one's ``with`` block."""
		with FileLock(self._path, 0.2):
			pass

		with FileLock(self._path, 0) as second:
			self.assertTrue(second.IsLocked)

	def test_Lock_Exception(self) -> None:
		"""An exception raised in the ``with`` block propagates, and the lock is released."""
		lock = FileLock(self._path, 0.2)

		with self.assertRaises(KeyError):
			with lock:
				raise KeyError("key")

		self.assertFalse(lock.IsLocked)

		with FileLock(self._path, 0):
			pass

	def test_NonReentrant_SameObject(self) -> None:
		lock = FileLock(self._path, 0.2)

		with lock:
			with self.assertRaises(FileLockUsageError) as context:
				with lock:
					pass

			self.assertEqual(f"Lock file '{self._path}' is held by this process already.", str(context.exception))
			self.assertEqual(
				[
					f"Resolved path: {self._path.resolve()}",
					"Create the outermost file lock with 'reentrant=True' to nest file locks."
				],
				context.exception.__notes__
			)
			self.assertTrue(lock.IsLocked)

		self.assertFalse(lock.IsLocked)

	def test_NonReentrant_SecondObject(self) -> None:
		"""A second file lock of a lock file held by this process raises at once, without waiting for its timeout."""
		second = FileLock(self._path, 10.0)

		with FileLock(self._path, 0.2):
			start = perf_counter_ns()
			with self.assertRaises(FileLockUsageError) as context:
				with second:
					pass

			duration = (perf_counter_ns() - start) / 1e9

		self.assertLess(duration, 1.0)
		self.assertEqual(f"Lock file '{self._path}' is held by this process already.", str(context.exception))
		self.assertFalse(second.IsLocked)

		with second:
			self.assertTrue(second.IsLocked)

	def test_SecondLock_RelativePath(self) -> None:
		self.enterContext(chdir(self._directory))

		with FileLock(self._path, 0.2):
			with self.assertRaises(FileLockUsageError):
				with FileLock(Path("file.lock"), 10.0):
					pass

	def test_SecondLock_ParentReference(self) -> None:
		(self._directory / "sub").mkdir()

		with FileLock(self._path, 0.2):
			with self.assertRaises(FileLockUsageError):
				with FileLock(self._directory / "sub" / ".." / "file.lock", 10.0):
					pass

	@mark.skipif(sys_platform == "win32", reason="Creating a symbolic link needs a privilege on Windows.")
	def test_SecondLock_SymbolicLink(self) -> None:
		link = self._directory / "link.lock"
		symlink(self._path, link)

		with FileLock(self._path, 0.2):
			with self.assertRaises(FileLockUsageError):
				with FileLock(link, 10.0):
					pass

	def test_SecondLock_Thread(self) -> None:
		"""A file lock entered in another thread raises at once, while this thread holds the lock file."""
		exceptions: list[BaseException] = []

		def enter() -> None:
			"""Nested function entering a second file lock and collecting the exception it raises."""
			try:
				with FileLock(self._path, 10.0):
					pass
			except BaseException as ex:
				exceptions.append(ex)

		with FileLock(self._path, 0.2):
			thread = Thread(target=enter)
			start =  perf_counter_ns()
			thread.start()
			thread.join(timeout=5.0)
			duration = (perf_counter_ns() - start) / 1e9

		self.assertLess(duration, 1.0)
		self.assertEqual(1, len(exceptions))
		self.assertIsInstance(exceptions[0], FileLockUsageError)

	def test_DifferentFiles(self) -> None:
		with FileLock(self._path, 0.2) as first:
			with FileLock(self._directory / "other.lock", 0.2) as second:
				self.assertTrue(first.IsLocked)
				self.assertTrue(second.IsLocked)


class Reentrancy(Testcase):
	_path: Path

	def setUp(self) -> None:
		super().setUp()

		self._path = Path(self.enterContext(TemporaryDirectory())) / "file.lock"

	def _Count(self) -> int:
		"""
		Return the nesting depth of the lock file registered as held by this process.

		:returns: The nesting depth, or ``0`` if the lock file isn't held.
		"""
		heldLockFile = FileLock._heldFiles.get(self._path.resolve(), None)

		return 0 if heldLockFile is None else heldLockFile._count

	def test_NonReentrant_InnerReentrant(self) -> None:
		"""The outermost file lock decides: a reentrant inner file lock raises, if the outermost isn't reentrant."""
		with FileLock(self._path, 0.2):
			start = perf_counter_ns()
			with self.assertRaises(FileLockUsageError):
				with FileLock(self._path, 10.0, True):
					pass

			duration = (perf_counter_ns() - start) / 1e9

		self.assertLess(duration, 1.0)
		self.assertEqual(0, self._Count())

	def test_SameObject(self) -> None:
		lock = FileLock(self._path, 0.2, True)

		with lock:
			self.assertEqual(1, self._Count())

			with lock:
				self.assertTrue(lock.IsLocked)
				self.assertEqual(2, self._Count())

			self.assertTrue(lock.IsLocked)
			self.assertEqual(1, self._Count())

		self.assertFalse(lock.IsLocked)
		self.assertEqual(0, self._Count())

	def test_SecondObject(self) -> None:
		"""A non-reentrant inner file lock joins a reentrant outermost one, without waiting for its timeout."""
		outer = FileLock(self._path, 0.2, True)
		inner = FileLock(self._path, 10.0)

		with outer:
			start = perf_counter_ns()
			with inner:
				duration = (perf_counter_ns() - start) / 1e9

				self.assertTrue(inner.IsLocked)
				self.assertEqual(2, self._Count())

			self.assertFalse(inner.IsLocked)
			self.assertTrue(outer.IsLocked)
			self.assertEqual(1, self._Count())

		self.assertLess(duration, 1.0)
		self.assertFalse(outer.IsLocked)
		self.assertEqual(0, self._Count())

	def test_ReleaseOrder(self) -> None:
		"""The lock is released by the last context left, also if the outermost file lock is left first."""
		outer = FileLock(self._path, 0.2, True)
		inner = FileLock(self._path, 0.2)

		outer.__enter__()
		inner.__enter__()
		outer.__exit__()

		self.assertFalse(outer.IsLocked)
		self.assertTrue(inner.IsLocked)
		self.assertEqual(1, self._Count())

		inner.__exit__()

		self.assertFalse(inner.IsLocked)
		self.assertEqual(0, self._Count())

	def test_Thread(self) -> None:
		"""Reentrancy is per process: a file lock entered in another thread joins the reentrant outermost one."""
		results: list[bool] = []

		def enter() -> None:
			"""Nested function entering a second file lock and collecting its lock state and the nesting depth."""
			with FileLock(self._path, 10.0) as lock:
				results.append(lock.IsLocked)
				results.append(self._Count() == 2)

		with FileLock(self._path, 0.2, True):
			thread = Thread(target=enter)
			thread.start()
			thread.join(timeout=5.0)

			self.assertEqual(1, self._Count())

		self.assertEqual([True, True], results)
		self.assertEqual(0, self._Count())


class AnotherProcess(Testcase):
	_path:        Path
	_environment: dict[str, str]

	def setUp(self) -> None:
		super().setUp()

		self._path = Path(self.enterContext(TemporaryDirectory())) / "file.lock"

		pythonPath = str(Path(getfile(FileLock)).parents[2])
		if "PYTHONPATH" in environ:
			pythonPath = f"{pythonPath}{pathsep}{environ['PYTHONPATH']}"

		self._environment =               dict(environ)
		self._environment["PYTHONPATH"] = pythonPath

	def test_Locked(self) -> None:
		with FileLock(self._path, 0.2):
			result = subprocess_run(
				[executable, "-c", CHILD_SCRIPT, str(self._path), "0.2"],
				capture_output=True, text=True, timeout=60.0, env=self._environment
			)

		self.assertEqual(0, result.returncode, msg=result.stderr)
		self.assertEqual("timeout\n", result.stdout)

	def test_Unlocked(self) -> None:
		with FileLock(self._path, 0.2):
			pass

		result = subprocess_run(
			[executable, "-c", CHILD_SCRIPT, str(self._path), "0.2"],
			capture_output=True, text=True, timeout=60.0, env=self._environment
		)

		self.assertEqual(0, result.returncode, msg=result.stderr)
		self.assertEqual("locked\n", result.stdout)

	def test_Waits(self) -> None:
		"""The other process acquires the lock, when this process releases it before the other's timeout ends."""
		with FileLock(self._path, 0.2):
			process = Popen(
				[executable, "-c", CHILD_SCRIPT, str(self._path), "30.0"],
				stdout=PIPE, stderr=PIPE, text=True, env=self._environment
			)
			sleep(0.5)

		stdout, stderr = process.communicate(timeout=60.0)

		self.assertEqual(0, process.returncode, msg=stderr)
		self.assertEqual("locked\n", stdout)

	def test_Reentrant(self) -> None:
		"""The other process acquires the lock only after the outermost context of a reentrant file lock is left."""
		outer = FileLock(self._path, 0.2, True)

		with outer:
			with FileLock(self._path, 0.2):
				pass

			result = subprocess_run(
				[executable, "-c", CHILD_SCRIPT, str(self._path), "0.2"],
				capture_output=True, text=True, timeout=60.0, env=self._environment
			)
			self.assertEqual("timeout\n", result.stdout, msg=result.stderr)

		result = subprocess_run(
			[executable, "-c", CHILD_SCRIPT, str(self._path), "0.2"],
			capture_output=True, text=True, timeout=60.0, env=self._environment
		)
		self.assertEqual("locked\n", result.stdout, msg=result.stderr)

	def test_Refusal(self) -> None:
		"""The timeout's cause is the operating system's refusal."""
		process = Popen(
			[executable, "-c", HOLDER_SCRIPT, str(self._path)],
			stdin=PIPE, stdout=PIPE, stderr=PIPE, text=True, env=self._environment
		)
		try:
			self.assertEqual("locked\n", process.stdout.readline())

			with self.assertRaises(FileLockError) as context:
				with FileLock(self._path, 0.2):
					pass
		finally:
			process.communicate(input="", timeout=60.0)

		self.assertEqual(f"Lock file '{self._path}' is locked by another process.", str(context.exception))
		self.assertEqual(["Waited 00.200 seconds."], context.exception.__notes__)
		self.assertIsInstance(context.exception.__cause__, REFUSAL)


class WindowsLocking(Testcase):
	"""The Windows branch, with :func:`msvcrt.locking` replaced by a stub, so it runs on every platform."""

	_path:  Path
	_calls: list[tuple[int, int, int]]

	def setUp(self) -> None:
		super().setUp()

		self._path =  Path(self.enterContext(TemporaryDirectory())) / "file.lock"
		self._calls = []

		self.enterContext(patch("pyTooling.Locking.sys_platform", "win32"))
		self.enterContext(patch("pyTooling.Locking.LK_NBLCK", 2, create=True))
		self.enterContext(patch("pyTooling.Locking.LK_UNLCK", 0, create=True))

	def _Stub(self, refusals: int, unlockFails: bool = False) -> Callable[[int, int, int], None]:
		"""
		Return a stub of :func:`msvcrt.locking`, which records its calls and refuses the first locking attempts.

		:param refusals:    Number of attempts to refuse with a :exc:`PermissionError`.
		:param unlockFails: Optional, unlocking raises an :exc:`OSError`. Default: ``False``.
		:returns:           The stub.
		"""
		calls = self._calls

		def locking(descriptor: int, mode: int, byteCount: int) -> None:
			"""Nested function recording a call, and refusing it while refusals are left."""
			calls.append((descriptor, mode, byteCount))
			if mode == 2 and sum(1 for call in calls if call[1] == 2) <= refusals:
				raise PermissionError(13, "Permission denied")
			elif mode == 0 and unlockFails:
				raise OSError(22, "Invalid argument")

		return locking

	def test_Lock(self) -> None:
		self.enterContext(patch("pyTooling.Locking.locking", self._Stub(2), create=True))

		lock = FileLock(self._path, 1.0)
		with lock:
			self.assertTrue(lock.IsLocked)

		self.assertFalse(lock.IsLocked)
		self.assertEqual(4, len(self._calls))

		descriptor = self._calls[0][0]
		self.assertEqual([(descriptor, 2, 1)] * 3, self._calls[:3])
		self.assertEqual((descriptor, 0, 1), self._calls[3])

	def test_Timeout(self) -> None:
		self.enterContext(patch("pyTooling.Locking.locking", self._Stub(1000), create=True))

		lock = FileLock(self._path, 0.2)
		with self.assertRaises(FileLockError) as context:
			with lock:
				pass

		self.assertIsInstance(context.exception.__cause__, PermissionError)
		self.assertFalse(lock.IsLocked)
		self.assertTrue(all(call[1] == 2 for call in self._calls))

	def test_UnlockFails(self) -> None:
		"""A lock file is no longer registered as held, when releasing it failed."""
		self.enterContext(patch("pyTooling.Locking.locking", self._Stub(0, True), create=True))

		lock = FileLock(self._path, 0.2)
		with self.assertRaises(OSError):
			with lock:
				pass

		self.assertFalse(lock.IsLocked)
		self.assertNotIn(self._path.resolve(), FileLock._heldFiles)

		with patch("pyTooling.Locking.locking", self._Stub(0)):
			with lock:
				self.assertTrue(lock.IsLocked)
