# ==================================================================================================================== #
#             _____           _ _               ____                                                                   #
#  _ __  _   |_   _|__   ___ | (_)_ __   __ _  / ___|___  _ __ ___  _ __ ___   ___  _ __                               #
# | '_ \| | | || |/ _ \ / _ \| | | '_ \ / _` || |   / _ \| '_ ` _ \| '_ ` _ \ / _ \| '_ \                              #
# | |_) | |_| || | (_) | (_) | | | | | | (_| || |__| (_) | | | | | | | | | | | (_) | | | |                             #
# | .__/ \__, ||_|\___/ \___/|_|_|_| |_|\__, (_)____\___/|_| |_| |_|_| |_| |_|\___/|_| |_|                             #
# |_|    |___/                          |___/                                                                          #
# ==================================================================================================================== #
# Authors:                                                                                                             #
#   Patrick Lehmann                                                                                                    #
#                                                                                                                      #
# License:                                                                                                             #
# ==================================================================================================================== #
# Copyright 2017-2026 Patrick Lehmann - Bötzingen, Germany                                                             #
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
Common types, helper functions and classes.

.. hint::

   See :ref:`high-level help <COMMON>` for explanations and usage examples.

.. seealso::

   :mod:`pyTooling.Decorators`
      |rarr| Decorators used throughout the package.
   :mod:`pyTooling.MetaClasses`
      |rarr| The meta-class implementing slots, singletons and abstract classes.
"""
__author__ =            "Patrick Lehmann"
__email__ =             "Paebbels@gmail.com"
__copyright__ =         "2017-2026, Patrick Lehmann"
__license__ =           "Apache License, Version 2.0"
__version__ =           "10.11.0"
__keywords__ =          [
	"abstract", "argparse", "attributes", "bfs", "cli", "console", "data structure", "decorators", "dfs",
	"double linked list", "exceptions", "file system statistics", "generators", "generic library", "generic path",
	"geometry", "graph", "installation", "iterators", "licensing", "linked list", "message logging", "meta-classes",
	"overloading", "override", "packaging", "path", "platform", "setuptools", "shapes", "shell", "singleton", "slots",
	"terminal", "text user interface", "stopwatch", "tree", "TUI", "url", "versioning", "volumes", "warning", "wheel"
]
__project_url__ =       "https://github.com/pyTooling/pyTooling"
__documentation_url__ = "https://pyTooling.github.io/pyTooling"
__issue_tracker_url__ = "https://GitHub.com/pyTooling/pyTooling/issues"

from collections         import deque
from datetime            import datetime, tzinfo
from enum                import StrEnum
from numbers             import Number
from os                  import chdir
from pathlib             import Path
from sys                 import getsizeof as sys_getsizeof
from types               import ModuleType, TracebackType, FunctionType, MethodType, BuiltinFunctionType, \
                                MethodWrapperType, MethodDescriptorType, WrapperDescriptorType
from typing              import TypeVar, Callable, Generator, Hashable, Self, Any, Union, Mapping, Iterable, \
                                Optional as Nullable

from pyTooling.Decorators  import export


@export
def getFullyQualifiedName(obj: Any) -> str:
	"""
	Assemble the fully qualified name of a type.

	:param obj: The object for with the fully qualified type is to be assembled.
	:returns:   The fully qualified name of obj's type.

	.. seealso::

	   :func:`~pyTooling.Common.getTypeName`
	      |rarr| Return the name of a type without its module.
	"""
	try:
		module = obj.__module__             # for class or function
	except AttributeError:
		module = obj.__class__.__module__

	try:
		name = obj.__qualname__             # for class or function
	except AttributeError:
		name = obj.__class__.__qualname__

	# If obj is a method of builtin class, then module will be None
	if module == "builtins" or module is None:
		return name

	return f"{module}.{name}"


_NAMED_TYPES = (
	type, FunctionType, MethodType, BuiltinFunctionType, MethodDescriptorType, WrapperDescriptorType, MethodWrapperType
)
"""Types of objects carrying their own name: classes, functions and methods, incl. built-in ones."""


@export
def getTypeName(obj: Any) -> str:
	"""
	Return the name of a type without its module.

	A class, a function or a method (built-in ones included) returns its own name, every other object the name of its
	class, like :pycode:`obj.__class__.__name__`. It's the name, not the qualified name: a nested class ``Outer.Inner``
	returns ``Inner``. Exception messages name a class by its name, while a note reporting a wrong type uses
	:func:`~pyTooling.Common.getFullyQualifiedName`.

	:param obj: The object whose type name is returned.
	:returns:   The name of obj's type.

	.. seealso::

	   :func:`~pyTooling.Common.getFullyQualifiedName`
	      |rarr| Assemble the fully qualified name of a type.
	"""
	if isinstance(obj, _NAMED_TYPES):
		return obj.__name__

	return obj.__class__.__name__


@export
def getResourceFile(module: Union[str, ModuleType], filename: Union[str, Path]) -> Path:
	"""
	Compute the path to a file within a resource package.

	:param module:            The resource package.
	:param filename:          The filename, as a string or a :class:`~pathlib.Path`.
	:returns:                 Path to the resource's file.
	:raises ToolingException: If resource file doesn't exist.
	"""
	from importlib.resources import files

	# TODO: files() has wrong TypeHint Traversible vs. Path
	resourcePath: Path = files(module) / filename
	if not resourcePath.exists():
		from pyTooling.Exceptions import ToolingException

		raise ToolingException(f"Resource file '{filename}' not found in resource '{module}'.") \
			from FileNotFoundError(str(resourcePath))

	return resourcePath


@export
def readResourceFile(module: Union[str, ModuleType], filename: Union[str, Path]) -> str:
	"""
	Read a text file resource from resource package.

	The file is read as UTF-8 on every platform.

	:param module:   The resource package.
	:param filename: The filename, as a string or a :class:`~pathlib.Path`.
	:returns:        File content.
	"""
	from importlib.resources import files

	# TODO: check if resource exists.
	return files(module).joinpath(filename).read_text(encoding="utf-8")


@export
def isnestedclass(cls: type, scope: type) -> bool:
	"""
	Returns true, if the given class ``cls`` is a member on an outer class ``scope``.

	:param cls:   Class to check, if it's a nested class.
	:param scope: Outer class which is the outer scope of ``cls``.
	:returns:     ``True``, if ``cls`` is a nested class within ``scope``.
	"""
	for mroClass in scope.mro():
		for memberName in mroClass.__dict__:
			member = getattr(mroClass, memberName)
			if isinstance(member, type):
				if cls is member:
					return True

	return False


@export
def getsizeof(obj: Any) -> int:
	"""
	Recursively calculate the "true" size of an object including complex members like ``__dict__``.

	:param obj: Object to calculate the size of.
	:returns:   True size of an object in bytes.

	.. admonition:: Background Information

	   The function :func:`sys.getsizeof` only returns the raw size of a Python object and doesn't account for the
	   overhead of e.g. ``_dict__`` to store dynamically allocated object members.

	.. seealso::

	   The code is based on code snippets and ideas from:

	   * `Compute Memory Footprint of an Object and its Contents <https://code.activestate.com/recipes/577504/>`__ (MIT License)
	   * `How do I determine the size of an object in Python? <https://stackoverflow.com/a/30316760/3719459>`__ (CC BY-SA 4.0)
	   * :gh:`Python __slots__, slots, and object layout <mCodingLLC/VideosSampleCode/tree/master/videos/080_python_slots>` (MIT License)
	"""
	visitedIDs = set()  #: A set to track visited objects, so memory consumption isn't counted multiple times.

	def recurse(obj: Any) -> int:
		"""
		Nested function for recursion.

		:param obj: Subobject to calculate the size of.
		:returns:   Size of a subobject in bytes.
		"""
		# If already visited, return 0 bytes, so no additional bytes are accumulated
		objectID = id(obj)
		if objectID in visitedIDs:
			return 0
		else:
			visitedIDs.add(objectID)

		# Get objects raw size
		size: int = sys_getsizeof(obj)

		# Skip elementary types
		if isinstance(obj, (str, bytes, bytearray, range, Number)):
			pass
		# Handle iterables
		elif isinstance(obj, (tuple, list, set, deque)):      # TODO: What about builtin "set", "frozenset" and "dict"?
			for item in obj:
				size += recurse(item)
		# Handle mappings
		elif isinstance(obj, Mapping) or hasattr(obj, 'items'):
			items = getattr(obj, 'items')
			# Check if obj.items is a bound method.
			if hasattr(items, "__self__"):
				itemView = items()
			else:
				itemView = {}  # bind(obj, items)

			for key, value in itemView:
				size += recurse(key) + recurse(value)

		# Accumulate members from __dict__
		if hasattr(obj, '__dict__'):
			v = vars(obj)
			size += recurse(v)

		# Accumulate members from __slots__
		if hasattr(obj, '__slots__') and obj.__slots__ is not None:
			for slot in obj.__slots__:
				if hasattr(obj, slot):
					size += recurse(getattr(obj, slot))

		return size

	return recurse(obj)


def bind(instance: Any, func: Callable[..., Any], methodName: Nullable[str] = None) -> None:
	"""
	Bind the function *func* to *instance*, with either provided name *as_name*
	or the existing name of *func*. The provided *func* should accept the
	instance as the first argument, i.e. "self".

	:param instance:   Object to bind the function to.
	:param func:       Function to bind. Its first parameter is the instance (``self``).
	:param methodName: Optional, name to bind the function as. If ``None``, the function's own name is used.
	:returns:          The bound method.
	"""
	if methodName is None:
		methodName = func.__name__

	boundMethod = func.__get__(instance, instance.__class__)
	setattr(instance, methodName, boundMethod)

	return boundMethod


@export
def count(iterator: Iterable[Any]) -> int:
	"""
	Returns the number of elements in an iterable.

	.. attention:: After counting the iterable's elements, the iterable is consumed.

	:param iterator: Iterable to consume and count.
	:returns:        Number of elements in the iterable.
	"""
	return len(list(iterator))


_Element = TypeVar("Element")


@export
def firstElement(indexable: Union[list[_Element], tuple[_Element, ...]]) -> _Element:
	"""
	Returns the first element from an indexable.

	:param indexable: Indexable to get the first element from.
	:returns:         First element.
	"""
	return indexable[0]


@export
def lastElement(indexable: Union[list[_Element], tuple[_Element, ...]]) -> _Element:
	"""
	Returns the last element from an indexable.

	:param indexable: Indexable to get the last element from.
	:returns:         Last element.
	"""
	return indexable[-1]


@export
def firstItem(iterable: Iterable[_Element]) -> _Element:
	"""
	Returns the first item from an iterable.

	:param iterable:    Iterable to get the first item from.
	:returns:           First item.
	:raises ValueError: If parameter 'iterable' contains no items.
	"""
	i = iter(iterable)
	try:
		return next(i)
	except StopIteration:
		raise ValueError("Iterable contains no items.")


@export
def lastItem(iterable: Iterable[_Element]) -> _Element:
	"""
	Returns the last item from an iterable.

	:param iterable:    Iterable to get the last item from.
	:returns:           Last item.
	:raises ValueError: If parameter 'iterable' contains no items.
	"""
	i = iter(iterable)
	try:
		element = next(i)
	except StopIteration:
		raise ValueError("Iterable contains no items.")

	for element in i:
		pass
	return element


_DictKey = TypeVar("_DictKey")
_DictKey1 = TypeVar("_DictKey1")
_DictKey2 = TypeVar("_DictKey2")
_DictKey3 = TypeVar("_DictKey3")
_DictValue1 = TypeVar("_DictValue1")
_DictValue2 = TypeVar("_DictValue2")
_DictValue3 = TypeVar("_DictValue3")


@export
def firstKey(d: dict[_DictKey1, _DictValue1]) -> _DictKey1:
	"""
	Retrieves the first key from a dictionary's keys.

	:param d:           Dictionary to get the first key from.
	:returns:           The first key.
	:raises ValueError: If parameter 'd' is an empty dictionary.
	"""
	if len(d) == 0:
		raise ValueError("Dictionary is empty.")

	return next(iter(d.keys()))


@export
def firstValue(d: dict[_DictKey1, _DictValue1]) -> _DictValue1:
	"""
	Retrieves the first value from a dictionary's values.

	:param d:           Dictionary to get the first value from.
	:returns:           The first value.
	:raises ValueError: If parameter 'd' is an empty dictionary.
	"""
	if len(d) == 0:
		raise ValueError("Dictionary is empty.")

	return next(iter(d.values()))


@export
def firstPair(d: dict[_DictKey1, _DictValue1]) -> tuple[_DictKey1, _DictValue1]:
	"""
	Retrieves the first key-value-pair from a dictionary.

	:param d:           Dictionary to get the first key-value-pair from.
	:returns:           A 2-tuple consisting of:

	                    * The first key.
	                    * The first key's value.
	:raises ValueError: If parameter 'd' is an empty dictionary.
	"""
	if len(d) == 0:
		raise ValueError("Dictionary is empty.")

	return next(iter(d.items()))


@export
def mergedicts(
	*dicts: dict[Hashable, Any],
	filter: Nullable[Callable[[Hashable, Any], bool]] = None
) -> dict[Hashable, Any]:
	"""
	Merge multiple dictionaries into a single new dictionary.

	If parameter ``filter`` isn't ``None``, then this function is applied to every element during the merge operation. If
	it returns true, the dictionary element will be present in the resulting dictionary.

	:param dicts:       Tuple of dictionaries to merge as positional parameters.
	:param filter:      Optional, filter function to apply to each dictionary element when merging.
	:returns:           A new dictionary containing the merge result.
	:raises ValueError: If 'mergedicts' got called without any dictionaries parameters.

	.. seealso::

	   `How do I merge two dictionaries in a single expression in Python? <https://stackoverflow.com/questions/38987/how-do-i-merge-two-dictionaries-in-a-single-expression-in-python>`__
	"""
	if len(dicts) == 0:
		raise ValueError("Called 'mergedicts' without any dictionary parameter.")

	if filter is None:
		return {k: v for d in dicts for k, v in d.items()}
	else:
		return {k: v for d in dicts for k, v in d.items() if filter(k, v)}


@export
def zipdicts(*dicts: dict[Hashable, Any]) -> Generator[tuple[Any, ...], None, None]:
	"""
	Iterate multiple dictionaries simultaneously.

	:param dicts:       Tuple of dictionaries to iterate as positional parameters.
	:returns:           A generator to iterate the keys, each as a tuple containing the key and its value in each
	                    dictionary, in the order of the given dictionaries.
	:raises ValueError: If 'zipdicts' got called without any dictionary parameters.
	:raises ValueError: If not all dictionaries have the same length.

	.. seealso::

	   The code is based on code snippets and ideas from:

	   * :gh:`zipping together Python dicts <mCodingLLC/VideosSampleCode/tree/master/videos/101_zip_dict>` (MIT License)
	"""
	if len(dicts) == 0:
		raise ValueError("Called 'zipdicts' without any dictionary parameter.")

	if any(len(d) != len(dicts[0]) for d in dicts):
		raise ValueError("All given dictionaries must have the same length.")

	def gen(ds: tuple[dict[Hashable, Any], ...]) -> Generator[tuple[Any, ...], None, None]:
		"""
		Nested generator function, so the length check runs when :func:`zipdicts` is called, not on first iteration.

		:param ds: The dictionaries to zip.
		:returns:  A generator to iterate the keys, each as a tuple containing the key and its value in each dictionary.
		"""
		for key, item0 in ds[0].items():
			yield key, item0, *(d[key] for d in ds[1:])

	return gen(dicts)


@export
def parseISO8601Timestamp(value: Nullable[str], defaultTimeZone: Nullable[tzinfo] = None) -> Nullable[datetime]:
	"""
	Parse an ISO 8601 timestamp.

	A timestamp carrying no UTC offset is naive, and a naive timestamp can't be compared with an aware one. Whether
	that's a defect depends on where the timestamp came from, so the caller decides: a time zone given as
	``defaultTimeZone`` is attached to such a timestamp, while ``None`` leaves it naive.

	:param value:           The timestamp, e.g. ``'2026-09-15T06:35:24Z'``, or ``None``.
	:param defaultTimeZone: Optional, time zone to attach to a timestamp that carries no UTC offset.
	:returns:               The timestamp, or ``None`` if the value is ``None`` or empty.
	:raises ValueError:     If the value isn't an ISO 8601 timestamp.
	"""
	if value is None or value == "":
		return None

	try:
		timestamp = datetime.fromisoformat(value)
	except (TypeError, ValueError) as ex:
		error = ValueError(f"'{value}' isn't an ISO 8601 timestamp.")
		error.add_note("An ISO 8601 timestamp reads like '2026-09-15T06:35:24Z'.")
		raise error from ex

	if defaultTimeZone is not None and timestamp.utcoffset() is None:
		timestamp = timestamp.replace(tzinfo=defaultTimeZone)

	return timestamp


@export
class StringEnum(StrEnum):
	"""
	A :class:`~enum.StrEnum` that converts a string to the member of that value, and says so when it can't.

	Every enumeration whose members come from the outside - a command line, a configuration file, a REST reply -
	needs the same three answers: what a missing value means, what a value of the wrong type is, and what a value
	no member carries is. Written per enumeration, those answers drift; written here, an enumeration adds its
	members and inherits :meth:`Parse`.

	**A missing value is answered by the enumeration itself.** ``DEFAULT`` is an *alias* of the member that stands
	for "nothing was given" - an alias, so it neither shows up when the enumeration is iterated nor becomes a
	second member to compare against. An enumeration declaring none answers ``None`` instead, which is what a
	field that may legitimately be absent wants.

	.. admonition:: ``example.py``

	   .. code-block:: python

	      from pyTooling.Common import StringEnum

	      class GanttFormat(StringEnum):
	        MatplotlibPNG = "matplotlib-png"
	        MatplotlibSVG = "matplotlib-svg"

	        DEFAULT = MatplotlibPNG

	      GanttFormat.Parse("matplotlib-svg")  # GanttFormat.MatplotlibSVG
	      GanttFormat.Parse(None)              # GanttFormat.MatplotlibPNG
	      GanttFormat.Parse("matplotlib-gif")  # ValueError, listing the values it accepts

	Because it derives from :class:`~enum.StrEnum`, a member *is* its value: it goes into a message, a header or a
	filename without being unwrapped, and :pycode:`", ".join(GanttFormat)` lists what an option accepts.

	**An enumeration belonging to a domain with its own exception overrides** :meth:`Parse`, catches the
	:exc:`ValueError` and chains it as the cause. ``Status`` of pyTooling.GitHub does that, because a value
	a service sent that pyTooling doesn't know is that service's problem and not a programming error, and the
	two are reported differently.

	.. admonition:: ``GitHub.py``

	   .. code-block:: python

	      class Status(StringEnum):
	        Queued = "queued"

	        @classmethod
	        def Parse(cls, value: Nullable[str]) -> Nullable[Self]:
	          try:
	            return super().Parse(value)
	          except ValueError as ex:
	            error = GitHubError(f"'{value}' is not a GitHub status.")
	            error.add_note(f"Known: {', '.join(member.value for member in cls)}.")
	            raise error from ex

	.. seealso::

	   :class:`enum.StrEnum`
	      |rarr| The standard library's string enumeration, which this extends.
	"""

	@classmethod
	def Parse(cls, value: Nullable[str]) -> Nullable[Self]:
		"""
		Convert a string to the member carrying that value.

		:param value:       The string to convert. ``None`` and the empty string mean *no value was given*.
		:returns:           The member carrying that value. If no value was given: ``DEFAULT``, if the enumeration
		                    declares one, otherwise ``None``.
		:raises TypeError:  If parameter 'value' is not of type :class:`str`.
		:raises ValueError: If no member of this enumeration carries that value. |br|
		                    The note lists the values it accepts.
		"""
		if value is None or value == "":
			return cls.__members__.get("DEFAULT", None)
		elif not isinstance(value, str):
			ex = TypeError("Parameter 'value' is not of type 'str'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(value)}'.")
			raise ex
		elif value not in cls._value2member_map_:
			ex = ValueError(f"'{value}' is not a valid {cls.__name__}.")
			ex.add_note(f"Allowed values: {', '.join(member.value for member in cls)}.")
			raise ex

		return cls(value)


@export
class ChangeDirectory:
	"""
	A context manager for changing a directory.
	"""
	_oldWorkingDirectory: Path  #: Working directory before directory change.
	_newWorkingDirectory: Path  #: New working directory.

	def __init__(self, directory: Path) -> None:
		"""
		Initializes the context manager for changing directories.

		:param directory: The new working directory to change into.
		"""
		self._newWorkingDirectory = directory

	def __enter__(self) -> Path:
		"""
		Enter the context and change the working directory to the parameter given in the class initializer.

		:returns: The relative path between old and new working directories.
		"""
		self._oldWorkingDirectory = Path.cwd()
		chdir(self._newWorkingDirectory)

		if self._newWorkingDirectory.is_absolute():
			return self._newWorkingDirectory.resolve()
		else:
			return (self._oldWorkingDirectory / self._newWorkingDirectory).resolve()

	def __exit__(
		self,
		exc_type: Nullable[type[BaseException]] = None,
		exc_val:  Nullable[BaseException] = None,
		exc_tb:   Nullable[TracebackType] = None
	) -> Nullable[bool]:
		"""
		Exit the context and revert any working directory changes.

		:param exc_type: Optional, exception type.
		:param exc_val:  Optional, exception instance.
		:param exc_tb:   Optional, exception's traceback.
		:returns:        ``None``
		"""
		chdir(self._oldWorkingDirectory)
