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
An exclusive lock on a lock file, shared by cooperating processes, with a timeout.

.. hint::

   See :ref:`high-level help <COMMON/Locking>` for explanations and usage examples.

.. seealso::

   :mod:`pyTooling.Timeout`
      |rarr| A cooperative timeout for loops and blocking calls inside a ``with`` block.
"""
from os                    import O_CREAT, O_RDWR, close as os_close, open as os_open
from pathlib               import Path
from sys                   import platform as sys_platform
from threading             import Lock
from time                  import perf_counter_ns, sleep
from types                 import TracebackType
from typing                import ClassVar, Optional as Nullable, Self

from pyTooling.Common      import getFullyQualifiedName
from pyTooling.Decorators  import export, readonly
from pyTooling.Exceptions  import InvalidOperationError, ToolingException
from pyTooling.MetaClasses import ExtendedType

if sys_platform == "win32":
	from msvcrt              import LK_NBLCK, LK_UNLCK, locking
else:                    # Linux, macOS and other POSIX platforms
	from fcntl               import LOCK_EX, LOCK_NB, LOCK_UN, flock


_Path = Path
"""
Alias of :class:`~pathlib.Path` for annotations in a class with a property named ``Path``, which the class body binds.
"""


@export
class LockingError(ToolingException):
	"""Base-exception of all exceptions raised by :mod:`pyTooling.Locking`."""


@export
class FileLockError(LockingError):
	"""
	The exception is raised if a :class:`FileLock` isn't acquired before its timeout ends.

	Its cause is the operating system's last refusal: a :exc:`BlockingIOError` on Linux and macOS, a
	:exc:`PermissionError` on Windows.
	"""


@export
class FileLockUsageError(LockingError, InvalidOperationError):
	"""
	The exception is raised when a lock file is locked again by the process holding it, and nesting isn't allowed.

	Whether a process may lock a lock file again, which it holds already, is decided by the outermost
	:class:`FileLock` of that lock file: created with ``reentrant=False``, entering any file lock of the same lock file
	raises this exception at once.
	"""


class _HeldLockFile(metaclass=ExtendedType, slots=True):
	"""A lock file held by this process: its file descriptor, if nesting is allowed, and the nesting depth."""

	_descriptor: int   #: File descriptor of the open and locked lock file.
	_reentrant:  bool  #: If the outermost file lock allows to nest file locks of the same lock file.
	_count:      int   #: Number of entered contexts of file locks of this lock file.

	def __init__(self, descriptor: int, reentrant: bool) -> None:
		"""
		Initializes a held lock file entered once.

		:param descriptor: File descriptor of the open and locked lock file.
		:param reentrant:  If the outermost file lock allows to nest file locks of the same lock file.
		"""
		self._descriptor = descriptor
		self._reentrant =  reentrant
		self._count =      1


@export
class FileLock(metaclass=ExtendedType, slots=True):
	"""
	A context manager holding an exclusive lock on a lock file while the context is entered.

	Entering the context opens the lock file, creating it if it doesn't exist, and tries to lock it every
	:attr:`POLLING_INTERVAL` seconds, until the lock is acquired or another process's lock isn't released before the
	timeout ends. Leaving the context releases the lock and closes the file. The lock file is never removed.

	The lock is an advisory lock on the whole file (:func:`fcntl.flock`) on Linux, macOS and other POSIX platforms, and a
	lock on the file's first byte (:func:`msvcrt.locking`) on Windows.

	The lock files held by this process are registered by their resolved path (:meth:`pathlib.Path.resolve`), so a
	relative path, an absolute path and a symbolic link of the same file are one lock file. Entering a file lock of a
	lock file held by this process - the same file lock again, or another one - is decided by the outermost file lock:

	* ``reentrant=False``: :exc:`FileLockUsageError` is raised at once, without waiting for the timeout.
	* ``reentrant=True``: the nesting depth is counted, without locking the file again. The last context left releases
	  the lock.

	Reentrancy is per process, not per thread: a file lock entered in another thread of this process joins a reentrant
	lock file held by this process, too.

	.. code-block:: Python

	   with FileLock(Path(".cache/.cache.lock"), timeout=10.0):
	     ...  # only one process at a time gets here
	"""

	POLLING_INTERVAL: ClassVar[float] = 0.05  #: Seconds between two attempts to acquire the lock.

	_heldFiles:     ClassVar[dict[_Path, _HeldLockFile]] = {}      #: Lock files held by this process, by resolved path.
	_heldFilesLock: ClassVar[Lock] =                       Lock()  #: Thread lock guarding :attr:`_heldFiles`.

	_path:         _Path            #: The lock file.
	_timeout:      float            #: Seconds to wait for another process holding the lock.
	_reentrant:    bool             #: If file locks of the same lock file can be nested within this one.
	_resolvedPath: Nullable[_Path]  #: Resolved path of the lock file while the context is entered.
	_entries:      int              #: Number of entered contexts of this file lock.

	def __init__(self, path: _Path, timeout: float = 10.0, reentrant: bool = False) -> None:
		"""
		Initializes a file lock, which is acquired when the context is entered.

		:param path:        The lock file.
		:param timeout:     Optional, seconds to wait for another process holding the lock. Default: ``10.0``.
		:param reentrant:   Optional, if file locks of the same lock file can be nested within this one, when it's the
		                    outermost one. Default: ``False``.
		:raises ValueError: If parameter 'path' is ``None``.
		:raises TypeError:  If parameter 'path' is not of type :class:`~pathlib.Path`.
		:raises ValueError: If parameter 'timeout' is ``None``.
		:raises TypeError:  If parameter 'timeout' is not of type :class:`float` or :class:`int`.
		:raises ValueError: If parameter 'timeout' is negative.
		:raises ValueError: If parameter 'reentrant' is ``None``.
		:raises TypeError:  If parameter 'reentrant' is not of type :class:`bool`.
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

		if reentrant is None:
			raise ValueError("Parameter 'reentrant' is None.")
		elif not isinstance(reentrant, bool):
			ex = TypeError("Parameter 'reentrant' is not of type 'bool'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(reentrant)}'.")
			raise ex

		self._path =         path
		self._timeout =      float(timeout)
		self._reentrant =    reentrant
		self._resolvedPath = None
		self._entries =      0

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
		Read-only property to access the seconds to wait for another process holding the lock (:attr:`_timeout`).

		:returns: The timeout in seconds.
		"""
		return self._timeout

	@readonly
	def IsReentrant(self) -> bool:
		"""
		Read-only property to access if file locks of the same lock file can be nested within this one (:attr:`_reentrant`).

		It's decisive only, when this file lock is the outermost one of its lock file.

		:returns: ``True``, if nesting is allowed.
		"""
		return self._reentrant

	@readonly
	def IsLocked(self) -> bool:
		"""
		Read-only property to return if this file lock's context is entered, so its lock file is held by this process.

		:returns: ``True``, while the context is entered - as outermost or as nested file lock.
		"""
		return self._entries > 0

	def __enter__(self) -> Self:
		"""
		Enter the context and acquire the lock, waiting at most :attr:`Timeout` seconds for another process.

		A timeout of ``0`` tries once. When the lock is acquired, the lock file is registered as held by this process. If
		this process holds the lock file already, and its outermost file lock is reentrant, the nesting depth is
		incremented instead.

		:returns:                   The file lock instance.
		:raises FileLockUsageError: If the lock file is held by this process already, and its outermost file lock isn't
		                            reentrant. |br|
		                            Create the outermost file lock with ``reentrant=True`` to nest file locks.
		:raises FileLockError:      If another process holds the lock for longer than the timeout.
		"""
		resolvedPath = self._path.resolve() if self._entries == 0 else self._resolvedPath
		deadline =     perf_counter_ns() + round(self._timeout * 1e9)
		descriptor: Nullable[int] = None
		try:
			while True:
				with self._heldFilesLock:
					if (heldLockFile := self._heldFiles.get(resolvedPath, None)) is not None:
						if not heldLockFile._reentrant:
							ex = FileLockUsageError(f"Lock file '{self._path}' is held by this process already.")
							ex.add_note(f"Resolved path: {resolvedPath}")
							ex.add_note("Create the outermost file lock with 'reentrant=True' to nest file locks.")
							raise ex

						heldLockFile._count += 1
						break

					if descriptor is None:
						descriptor = os_open(self._path, O_RDWR | O_CREAT)

					try:
						if sys_platform == "win32":
							locking(descriptor, LK_NBLCK, 1)
						else:
							flock(descriptor, LOCK_EX | LOCK_NB)
					except (BlockingIOError, PermissionError) as cause:
						if perf_counter_ns() >= deadline:
							ex = FileLockError(f"Lock file '{self._path}' is locked by another process.")
							ex.add_note(f"Waited {self._timeout:06.3f} seconds.")
							raise ex from cause
					else:
						self._heldFiles[resolvedPath] = _HeldLockFile(descriptor, self._reentrant)
						descriptor =                    None
						break

				sleep(self.POLLING_INTERVAL)
		finally:
			if descriptor is not None:
				os_close(descriptor)

		self._resolvedPath = resolvedPath
		self._entries += 1

		return self

	def __exit__(
		self,
		exc_type: Nullable[type[BaseException]] = None,
		exc_val:  Nullable[BaseException] = None,
		exc_tb:   Nullable[TracebackType] = None
	) -> Nullable[bool]:
		"""
		Exit the context and decrement the nesting depth; the last context left releases the lock and closes the lock file.

		The lock file isn't removed. When the last context is left, the lock file is no longer registered as held by this
		process, also if releasing it failed.

		:param exc_type: Optional, exception type.
		:param exc_val:  Optional, exception instance.
		:param exc_tb:   Optional, exception's traceback.
		:returns:        ``False``, so an exception raised in the context propagates.
		"""
		if self._entries == 0:
			return False

		resolvedPath = self._resolvedPath
		self._entries -= 1
		if self._entries == 0:
			self._resolvedPath = None

		with self._heldFilesLock:
			heldLockFile = self._heldFiles[resolvedPath]
			heldLockFile._count -= 1
			if heldLockFile._count == 0:
				del self._heldFiles[resolvedPath]
				try:
					if sys_platform == "win32":
						locking(heldLockFile._descriptor, LK_UNLCK, 1)
					else:
						flock(heldLockFile._descriptor, LOCK_UN)
				finally:
					os_close(heldLockFile._descriptor)

		return False
