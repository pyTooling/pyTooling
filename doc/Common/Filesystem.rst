.. _FILESYS:

Filesystem
##########

The :mod:`pyTooling.Filesystem` package provides fast and simple access to directory statistics like file sizes,
accumulated directory sizes, symlinks, hardlinks, etc.


.. _FILESYS/Features:

Features
********

* Scan a directory and its subdirectories for files and create a in-memory filesystem view (directories, files, symbolic
  links, hard links).
* Identify filenames pointing to the same file (a.k.a hard links), also if other filesystems are mounted below the
  directory.
* Compute directory sizes by aggregating file sizes.
* Continue a scan at a directory which can't be read, and at a device, pipe or socket. Each is reported as a warning
  (:class:`~pyTooling.Filesystem.PermissionWarning`, :class:`~pyTooling.Filesystem.UnsupportedElementWarning`).
* Delete a scanned tree no longer needed, so its memory is freed without waiting for the garbage collector.


.. _FILESYS/MissingFeatures:

Missing Features
================

* tbd


.. _FILESYS/PlannedFeatures:

Planned Features
================

* tbd


.. _FILESYS/RejectedFeatures:

Out of Scope
============

* tbd


.. _FILESYS/ByFeature:

By Feature
**********

.. danger::

   Accessing internal fields of a node is strongly not recommended for users, as it might lead to a corrupted tree data
   structure. If a power-user wants to access these fields, feel free to use them for achieving a higher performance,
   but you got warned 😉.


.. _FILESYS/Root:

Root Reference
==============

Every element of a scanned filesystem - a :class:`~pyTooling.Filesystem.Directory`, a
:class:`~pyTooling.Filesystem.Filename`, a :class:`~pyTooling.Filesystem.SymbolicLink` - knows the
:class:`~pyTooling.Filesystem.Root` it belongs to, through :attr:`~pyTooling.Filesystem.Base.Root`. The root knows
itself, so the reference is never ``None`` within a scan and needs no special case at the top:

.. code-block:: Python

   from pathlib import Path
   from pyTooling.Filesystem import Root

   root = Root(Path("/home/user/project"))

   root.Root is root                        # True

   source = next(root.Subdirectories)
   source.Root is root                      # True
   next(source.RegularFiles).Root is root   # True

The reference exists because the interesting questions are asked of the **root** and answered for the whole scan:
which symbolic links are broken, how many distinct files there are, how much space would be needed without hard
links. An element deep in the tree can reach those answers without being handed the root separately.

.. list-table::
   :header-rows: 1
   :widths: 46 54

   * - On the root
     - Answers
   * - :attr:`~pyTooling.Filesystem.Root.BrokenSymbolicLinks`
     - the links whose target doesn't exist
   * - :attr:`~pyTooling.Filesystem.Root.UnconnectedSymbolicLinks`
     - the links whose target lies outside the scanned tree
   * - :attr:`~pyTooling.Filesystem.Root.TotalUniqueFileCount`
     - distinct file storage objects, hard links counted once
   * - :attr:`~pyTooling.Filesystem.Root.TotalHardLinkCount`
     - directory entries pointing at multiply-linked files

.. attention::

   :attr:`~pyTooling.Filesystem.Base.Root` is writable, and assigning it is how the scan wires an element into its
   tree - not something user code should do. Assigning ``None`` raises :exc:`ValueError` and assigning anything that
   is not a :class:`~pyTooling.Filesystem.Root` raises :exc:`TypeError`, but neither protects a tree from being
   re-parented into an inconsistent state.


.. _FILESYS/Parent:

Parent Reference
================

:attr:`~pyTooling.Filesystem.Element.Parent` is the containing directory, so the tree can be walked **upwards** as
well as downwards. :attr:`~pyTooling.Filesystem.Element.Path` is built from that chain, which is why an element
knows its full path without storing one:

.. code-block:: Python

   source = next(root.Subdirectories)

   source.Parent is root      # True
   source.Name                # 'source'
   source.Path                # PosixPath('/home/user/project/source')

   file = next(source.RegularFiles)
   file.Parent is source      # True

Walking downwards is done with the generators on :class:`~pyTooling.Filesystem.Directory` -
:attr:`~pyTooling.Filesystem.Directory.Subdirectories`, :attr:`~pyTooling.Filesystem.Directory.Files`,
:attr:`~pyTooling.Filesystem.Directory.RegularFiles`, :attr:`~pyTooling.Filesystem.Directory.SymbolicLinks` for one
level, and :meth:`~pyTooling.Filesystem.Directory.IterateDirectories` /
:meth:`~pyTooling.Filesystem.Directory.IterateFiles` for the whole subtree.

.. hint::

   A :class:`~pyTooling.Filesystem.File` is the *storage object* and a :class:`~pyTooling.Filesystem.Filename` is a
   directory entry naming it. That is the distinction hard links are built on: one
   :class:`~pyTooling.Filesystem.File` with several :attr:`~pyTooling.Filesystem.File.Parents`. So an element's
   parent is its directory, while a file's ``Parents`` are the names it is reachable by.


.. _FILESYS/Size:

Size
====

:attr:`~pyTooling.Filesystem.Base.Size` is in bytes, and a directory's size is the sum of everything below it.
:meth:`~pyTooling.Filesystem.Directory.AggregateSizes` computes those sums for the whole tree:

.. code-block:: Python

   root = Root(Path("/home/user/project"))
   root.AggregateSizes()

   root.Size                  # every file, a hard-linked one counted once
   next(root.Subdirectories).Size

**Hard links make "the size of a directory" ambiguous**, so three properties answer three different questions rather
than one of them pretending to be the answer. For a tree of ``a.txt`` (100 bytes), ``b.txt`` (200 bytes),
``c.txt`` (50 bytes), a second directory entry hard-linked to ``a.txt``, and a symbolic link to ``b.txt``:

.. list-table::
   :header-rows: 1
   :widths: 34 12 54

   * - Property
     - Value
     - Question it answers
   * - :attr:`~pyTooling.Filesystem.Base.Size`
     - ``350``
     - How much do the files add up to? A hard-linked file is counted **once** - ``100 + 200 + 50``.
   * - :attr:`~pyTooling.Filesystem.Root.Size2`
     - ``100``
     - How much of that is hard-linked content, counted **once** per file?
   * - :attr:`~pyTooling.Filesystem.Root.Size3`
     - ``200``
     - How much would the hard-linked content cost on a filesystem **without** hard links? ``100 × 2 entries``.

So ``Size3 - Size2`` is what hard-linking saves, and the counts alongside them tell the same story in files:
:attr:`~pyTooling.Filesystem.Root.TotalFileCount` is ``5``,
:attr:`~pyTooling.Filesystem.Root.TotalUniqueFileCount` is ``3``, and
:attr:`~pyTooling.Filesystem.Root.TotalHardLinkCount` is ``2``.

.. hint::

   :attr:`~pyTooling.Filesystem.Directory.ScanDuration` and
   :attr:`~pyTooling.Filesystem.Directory.AggregateDuration` report what the two phases cost, measured with
   :class:`~pyTooling.Stopwatch.Stopwatch`. On a large tree the scan dominates, because it is the part that touches
   the filesystem.


.. _FILESYS/Delete:

Deleting a Scope
================

The elements of a scanned tree reference each other: a directory its subdirectories, filenames and symbolic links,
each of them its parent and the root, a filename its file object and the file object all its filenames, and the root
every file object. These are *reference cycles*, so when the last reference to a :class:`~pyTooling.Filesystem.Root`
is dropped, Python's reference counting can't free the tree. The memory is freed only by the cyclic garbage collector
(:mod:`gc`), which runs from time to time, or when a program calls :func:`gc.collect`. A full collection visits every
object of the program, not only the tree - and a scan creates one object per directory entry.

:meth:`~pyTooling.Filesystem.Root.Delete` disconnects all elements: no element has a root, a parent, subelements or
link sources any more, no filename refers to a file object and no file object to a filename. This includes the
elements :meth:`~pyTooling.Filesystem.Directory.Collapse` removed from their directories, which the root still reaches
through the file objects. Afterwards, nothing but the program's own references keeps the elements alive, so reference
counting frees them as soon as these are dropped.

.. code-block:: Python

   root = Root(Path("/home/user/project"))
   root.AggregateSizes()
   print(root.Size)

   root.Delete()
   del root               # freed now, not at the next garbage collection

Deleting pays off where a program scans directory trees again while it keeps running.




.. _FILESYS/Competitors:

Competing Solutions
*******************

Programs like ``du``, ``ncdu`` and ``tree`` show the sizes or the structure of a directory in a terminal. The packages
below do this for a Python program. This package keeps the scanned directory as a model: every directory, filename,
file and symbolic link is an object, which knows its parent. So a program can ask further questions without scanning
again, e.g. which filenames share a file, or which symbolic links refer to a file.


.. _FILESYS/Competitors/stdlib:

Standard Library
================

Source: :func:`os.scandir`, :func:`os.walk`, :meth:`pathlib.Path.walk`. Python 3.15, compared in January 2027.

.. rubric:: Disadvantages

* The functions list names. The caller reads and sums the sizes, detects hard links by :attr:`~os.stat_result.st_ino`
  and :attr:`~os.stat_result.st_dev`, and resolves symbolic links.
* No model of the directory remains: another question needs another scan or a data structure of the caller.
* :func:`os.walk` ignores a directory it can't read, unless a function is passed by ``onerror``.

.. rubric:: Standoff

* This package scans with :func:`os.scandir`, too.

.. rubric:: Advantages

* It has no dependency.
* A loop which only sums up the sizes is faster, as it creates no objects: about twice as fast for 11 800 files.
* The loop can leave out directories and stop early. A scan of this package always reads the whole directory.
* All other information of a file is available, e.g. its times, owner and permissions. This package reads the size only.


.. _FILESYS/Competitors/scandir-rs:

scandir-rs
==========

Source: :gh:`scandir-rs <brmmm3/scandir-rs>`, on PyPI as :pypi:`scandir-rs`. Version 2.10.1, compared in January 2027.

.. rubric:: Disadvantages

* The results are numbers for the whole directory (``Count``) or lists of entries (``Walk``, ``Scandir``). There is no
  size per subdirectory, and an entry doesn't know its directory.
* Hard links are counted (only with ``ReturnType.Ext``), but the filenames sharing a file aren't connected. The size
  has a hard-linked file once per filename.
* Symbolic links are counted, or followed on request (``follow_links=True``). A link isn't connected to its target, so
  broken links aren't found.
* It's a compiled extension written in Rust, so it needs a wheel for the platform or a Rust compiler.

.. rubric:: Standoff

* Files, directories, symbolic links and hard links are counted, and the duration of a scan is measured.
* A directory which can't be read doesn't stop the scan. scandir-rs collects the messages, this package raises a
  :class:`~pyTooling.Filesystem.PermissionWarning` with the directory.

.. rubric:: Advantages

* It's made for speed: its author measured it 3 to 11 times faster than :func:`os.walk` on Linux.
* A scan runs in the background without holding Python's global interpreter lock. Intermediate results can be read, and
  the scan can be stopped.
* Filters include and exclude directories and files, and limit the depth.
* It counts devices and pipes, and it reports the used disk space besides the size. This package skips a device, pipe or
  socket with an :class:`~pyTooling.Filesystem.UnsupportedElementWarning`.
* ``Scandir`` returns the times, the mode and further data of a file.


.. _FILESYS/Competitors/folderstats:

folderstats
===========

Source: :gh:`folderstats <njanakiev/folderstats>`, on PyPI as :pypi:`folderstats`.
Version 0.4.1, compared in January 2027.

.. rubric:: Disadvantages

* It needs :pypi:`pandas`, as the result is a table (``DataFrame``) with a row per file and directory.
* Hard links aren't detected: a hard-linked file is counted once per filename.
* Symbolic links are left out by default, so broken links aren't found.
* A directory which can't be read is listed with size 0, and nothing is reported.

.. rubric:: Standoff

* A directory has the accumulated size of its files and subdirectories. folderstats adds the size of the subdirectories'
  own entries, this package doesn't.
* The hierarchy is kept: a row has the number of its parent's row, where this package has a reference.

.. rubric:: Advantages

* The table can be filtered, grouped, plotted and exported by the means of pandas, e.g. the size per file extension.
* A row has the times and the owner of a file and, on request, a hash of its content, which finds equal files.
* Names, file extensions and hidden files can be left out.
* It has a command line interface, which writes a CSV or JSON file.


.. _FILESYS/Competitors/dutree:

dutree
======

Source: :gh:`dutree <ossobv/dutree>`, on PyPI as :pypi:`dutree`. Version 1.8, compared in January 2027.

.. rubric:: Disadvantages

* The result has only paths which hold at least 5 % of the total size. All others are merged into a sum per directory,
  so it answers one question: where is the space used?
* Hard links aren't detected: a hard-linked file is counted once per filename.
* Symbolic links are only a part of the size. They are neither listed nor resolved.
* It reads the used blocks of a file (:attr:`~os.stat_result.st_blocks`), which Windows doesn't provide.
* The license is GPL v3 or later, while this package has the Apache License 2.0.

.. rubric:: Standoff

* It has no dependencies and is written in Python.
* A directory which can't be read is reported as a warning, and the scan continues.

.. rubric:: Advantages

* It needs little memory, as small files are merged while scanning.
* It reports the used disk space besides the size of the files.
* Other filesystems below the directory can be skipped, e.g. ``/proc``.
* It has a command line interface.


.. _FILESYS/Competitors/Directory-Tree:

Directory Tree
==============

Source: :gh:`Directory Tree <rahulbordoloi/Directory-Tree>`, on PyPI as :pypi:`directory-tree`.
Version 1.0.0, compared in January 2027.

.. rubric:: Disadvantages

* The result is a text for the terminal, printed or returned as string. There are no sizes and no counts.
* A symbolic link looks like its target, and a linked directory is listed like a subdirectory.
* If the directory can't be read, the message is printed by default, and no exception is raised.
* The license is GPL v3, while this package has the Apache License 2.0.

.. rubric:: Standoff

* The hierarchy can be shown as a text. This package converts it to a :ref:`tree <STRUCT/Tree>`
  (:meth:`~pyTooling.Filesystem.Directory.ToTree`), whose nodes have the sizes and can be formatted by the caller.

.. rubric:: Advantages

* A single call shows a directory.
* Names and patterns can be ignored, hidden files are left out by default, and the depth can be limited.
* Files or directories can be sorted first.
* It has a command line interface.
