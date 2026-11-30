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
An exclusive lock on a lock file, shared by cooperating processes, with a timeout.

.. hint::

   See :ref:`high-level help <FILESYS/Lock>` for explanations and usage examples.

.. seealso::

   :mod:`pyTooling.Timeout`
      |rarr| A cooperative timeout for loops and blocking calls inside a ``with`` block.
   :mod:`pyTooling.Filesystem`
      |rarr| The filesystem statistics, whose base-exception the lock's exceptions derive from.
"""
from os                    import O_CREAT, O_RDWR, close as os_close, open as os_open
from pathlib               import Path
from sys                   import platform as sys_platform
from time                  import perf_counter_ns, sleep
from types                 import TracebackType
from typing                import ClassVar, Optional as Nullable, Self

from pyTooling.Common      import getFullyQualifiedName
from pyTooling.Decorators  import export, readonly
from pyTooling.MetaClasses import ExtendedType
from pyTooling.Filesystem  import FilesystemError

if sys_platform == "win32":
	from msvcrt              import LK_NBLCK, LK_UNLCK, locking
else:                    # Linux, macOS and other POSIX platforms
	from fcntl               import LOCK_EX, LOCK_NB, LOCK_UN, flock


_Path = Path
"""
Alias of :class:`~pathlib.Path` for annotations in a class with a property named ``Path``, which the class body binds.
"""


@export
class FileLockError(FilesystemError):
	"""
	The exception is raised if a :class:`FileLock` isn't acquired before its timeout ends.

	Its cause is the operating system's last refusal: a :exc:`BlockingIOError` on Linux and macOS, a
	:exc:`PermissionError` on Windows.
	"""


@export
class FileLockUsageError(FilesystemError):
	"""
	The exception is raised when a :class:`FileLock` is used in a way it doesn't support.

	A file lock is held by one ``with`` block at a time: entering it again while it's entered raises this exception.
	"""


@export
class FileLock(metaclass=ExtendedType, slots=True):
	"""
	A context manager holding an exclusive lock on a lock file while the context is entered.

	Entering the context opens the lock file, creating it if it doesn't exist, and tries to lock it every
	:attr:`POLLING_INTERVAL` seconds, until the lock is acquired or the timeout ends. Leaving the context releases the
	lock and closes the file. The lock file is never removed.

	The lock is an advisory lock on the whole file (:func:`fcntl.flock`) on Linux, macOS and other POSIX platforms, and a
	lock on the file's first byte (:func:`msvcrt.locking`) on Windows. Two :class:`FileLock` objects of the same lock
	file exclude each other, also within one process.

	A file lock isn't reentrant: entering it again while it's entered raises :exc:`FileLockUsageError`. After its
	``with`` block, it can be entered again.

	.. code-block:: Python

	   with FileLock(Path(".cache/.cache.lock"), timeout=10.0):
	     ...  # only one process at a time gets here
	"""

	POLLING_INTERVAL: ClassVar[float] = 0.05  #: Seconds between two attempts to acquire the lock.

	_path:       _Path           #: The lock file.
	_timeout:    float           #: Seconds to wait for another holder of the lock.
	_descriptor: Nullable[int]   #: File descriptor of the open lock file while the lock is held.

	def __init__(self, path: _Path, timeout: float = 10.0) -> None:
		"""
		Initializes a file lock, which is acquired when the context is entered.

		:param path:        The lock file.
		:param timeout:     Optional, seconds to wait for another holder of the lock. Default: ``10.0``.
		:raises ValueError: If parameter 'path' is ``None``.
		:raises TypeError:  If parameter 'path' is not of type :class:`~pathlib.Path`.
		:raises ValueError: If parameter 'timeout' is ``None``.
		:raises TypeError:  If parameter 'timeout' is not of type :class:`float` or :class:`int`.
		:raises ValueError: If parameter 'timeout' is negative.
		"""
		if path is None:
			raise ValueError("Parameter 'path' is None.")
		elif not isinstance(path, Path):
			ex = TypeError("Parameter 'path' is not of type 'Path'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(path)}'.")
			raise ex

		if timeout is None:
			raise ValueError("Parameter 'timeout' is None.")
		elif isinstance(timeout, bool) or not isinstance(timeout, (float, int)):
			ex = TypeError("Parameter 'timeout' is not of type 'float' or 'int'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(timeout)}'.")
			raise ex
		elif timeout < 0:
			ex = ValueError("Parameter 'timeout' is negative.")
			ex.add_note(f"Got value '{timeout}'.")
			raise ex

		self._path =       path
		self._timeout =    float(timeout)
		self._descriptor = None

	@readonly
	def Path(self) -> _Path:
		"""
		Read-only property to access the lock file (:attr:`_path`).

		:returns: The lock file.
		"""
		return self._path

	@readonly
	def Timeout(self) -> float:
		"""
		Read-only property to access the seconds to wait for another holder of the lock (:attr:`_timeout`).

		:returns: The timeout in seconds.
		"""
		return self._timeout

	@readonly
	def IsLocked(self) -> bool:
		"""
		Read-only property to return if this file lock holds the lock.

		:returns: ``True``, while the context is entered.
		"""
		return self._descriptor is not None

	def __enter__(self) -> Self:
		"""
		Enter the context and acquire the lock, waiting at most :attr:`Timeout` seconds.

		A timeout of ``0`` tries once.

		:returns:                   The file lock instance.
		:raises FileLockUsageError: If the file lock is entered already.
		:raises FileLockError:      If another holder keeps the lock for longer than the timeout.
		"""
		if self._descriptor is not None:
			raise FileLockUsageError(f"File lock '{self._path}' is entered already.")

		descriptor = os_open(self._path, O_RDWR | O_CREAT)
		deadline =   perf_counter_ns() + round(self._timeout * 1e9)
		try:
			while True:
				try:
					if sys_platform == "win32":
						locking(descriptor, LK_NBLCK, 1)
					else:
						flock(descriptor, LOCK_EX | LOCK_NB)
					break
				except (BlockingIOError, PermissionError) as cause:
					if perf_counter_ns() >= deadline:
						ex = FileLockError(f"Lock file '{self._path}' is locked by another holder.")
						ex.add_note(f"Waited {self._timeout} seconds.")
						raise ex from cause

				sleep(self.POLLING_INTERVAL)
		except BaseException:
			os_close(descriptor)
			raise

		self._descriptor = descriptor

		return self

	def __exit__(
		self,
		exc_type: Nullable[type[BaseException]] = None,
		exc_val:  Nullable[BaseException] = None,
		exc_tb:   Nullable[TracebackType] = None
	) -> Nullable[bool]:
		"""
		Exit the context, release the lock and close the lock file.

		The lock file isn't removed.

		:param exc_type: Optional, exception type.
		:param exc_val:  Optional, exception instance.
		:param exc_tb:   Optional, exception's traceback.
		:returns:        ``False``, so an exception raised in the context propagates.
		"""
		if self._descriptor is not None:
			try:
				if sys_platform == "win32":
					locking(self._descriptor, LK_UNLCK, 1)
				else:
					flock(self._descriptor, LOCK_UN)
			finally:
				os_close(self._descriptor)
				self._descriptor = None

		return False
