.. _COMMON/Locking:

Locking
#######

A :class:`~pyTooling.Locking.FileLock` holds an exclusive lock on a lock file while its
:ref:`with-statement <with>` runs. Cooperating processes - e.g. several command line tools writing the same files - use
the same lock file, so only one of them at a time enters the block. A process waits at most the given timeout for
another process holding the lock, then :exc:`~pyTooling.Locking.FileLockError` is raised.

.. code-block:: Python

   from pathlib           import Path
   from pyTooling.Locking import FileLock, FileLockError

   try:
     with FileLock(Path(".cache/.cache.lock"), timeout=10.0):
       ...  # only one process at a time gets here
   except FileLockError as ex:
     print(ex)  # Lock file '.cache/.cache.lock' is locked by another process.

Leaving the context releases the lock and closes the lock file. The lock file is **never removed**: removing it would
let a second process lock a new file while the first one still holds the old one.

:attr:`~pyTooling.Locking.FileLock.Path` and :attr:`~pyTooling.Locking.FileLock.Timeout` return the parameters,
:attr:`~pyTooling.Locking.FileLock.IsLocked` tells whether the object holds the lock. All exceptions of the package
derive from :exc:`~pyTooling.Locking.LockingError`.


.. _COMMON/Locking/Waiting:

Waiting for the Lock
********************

Entering the context opens the lock file - creating it, if it doesn't exist - and tries to lock it every
:attr:`~pyTooling.Locking.FileLock.POLLING_INTERVAL` seconds (``0.05``), until the lock is acquired or the timeout
ends. A timeout of ``0`` tries once. The deadline is a :func:`time.perf_counter_ns` value, so a change of the system's
clock doesn't shorten or extend it.

When the timeout ends, :exc:`~pyTooling.Locking.FileLockError` reports the lock file, a note says how long it waited,
and its cause is the operating system's last refusal.


.. _COMMON/Locking/Process:

Within a Process
****************

The lock files held by this process are registered by their resolved path (:meth:`pathlib.Path.resolve`), so a
relative path, an absolute path, a path with ``..`` and a symbolic link of the same file are one lock file. Entering a
file lock of a lock file held by this process already - the same :class:`~pyTooling.Locking.FileLock` inside its own
``with`` block, or another one of the same lock file - never waits for the timeout. The **outermost** file lock decides
what happens, by its parameter ``reentrant`` (:attr:`~pyTooling.Locking.FileLock.IsReentrant`):

``reentrant=False`` (default)
  Locking the lock file again is an error: :exc:`~pyTooling.Locking.FileLockUsageError` is raised at once. It's an
  :exc:`~pyTooling.Exceptions.InvalidOperationError` too.

``reentrant=True``
  The nesting depth is counted, without locking the file again. Leaving a nested context decrements it; the last
  context left - usually the outermost one - releases the lock and closes the lock file.

The ``reentrant`` parameter of a nested file lock doesn't matter; it decides only, when that file lock is the outermost
one of its lock file.

.. code-block:: Python

   lock = Path(".cache/.cache.lock")

   with FileLock(lock, reentrant=True):
     with FileLock(lock):    # nested: counted, no second lock, no waiting
       ...
     ...                     # still locked
   ...                       # released

.. important::

   Reentrancy is per **process**, not per thread: a file lock entered in another thread of this process joins a
   reentrant lock file held by this process, too. A non-reentrant lock file raises
   :exc:`~pyTooling.Locking.FileLockUsageError` in every thread of the process.

:attr:`~pyTooling.Locking.FileLock.IsLocked` is ``True`` while a file lock's context is entered, as the outermost or as
a nested file lock. A lock file is registered when the operating system granted the lock, and unregistered when the
last context is left, also if releasing the lock failed. Afterwards, any file lock of the same lock file can be entered
again.


.. _COMMON/Locking/Platforms:

Platforms
*********

Linux, macOS and other POSIX platforms
  The whole lock file is locked with :func:`fcntl.flock`. A refused attempt raises :exc:`BlockingIOError`. The lock
  is advisory: it excludes only processes, which lock the same file, but doesn't keep others from reading or writing
  it.

Windows
  The first byte of the lock file is locked with :func:`msvcrt.locking`. A refused attempt raises
  :exc:`PermissionError`. The lock is mandatory for the locked byte: other processes can't read or write it, while
  the lock is held.
