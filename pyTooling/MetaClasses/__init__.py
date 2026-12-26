# ==================================================================================================================== #
#             _____           _ _               __  __      _         ____ _                                           #
#  _ __  _   |_   _|__   ___ | (_)_ __   __ _  |  \/  | ___| |_ __ _ / ___| | __ _ ___ ___  ___  ___                   #
# | '_ \| | | || |/ _ \ / _ \| | | '_ \ / _` | | |\/| |/ _ \ __/ _` | |   | |/ _` / __/ __|/ _ \/ __|                  #
# | |_) | |_| || | (_) | (_) | | | | | | (_| |_| |  | |  __/ || (_| | |___| | (_| \__ \__ \  __/\__ \                  #
# | .__/ \__, ||_|\___/ \___/|_|_|_| |_|\__, (_)_|  |_|\___|\__\__,_|\____|_|\__,_|___/___/\___||___/                  #
# |_|    |___/                          |___/                                                                          #
# ==================================================================================================================== #
# Authors:                                                                                                             #
#   Patrick Lehmann                                                                                                    #
#   Sven Köhler                                                                                                        #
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
The MetaClasses package implements Python meta-classes (classes to construct other classes in Python).

.. hint::

   See :ref:`high-level help <META>` for explanations and usage examples.

.. seealso::

   :mod:`pyTooling.Decorators`
      |rarr| The decorator form of the same class options.
   :mod:`pyTooling.Attributes`
      |rarr| Attributes, which this meta-class collects per class.
   :mod:`pyTooling.Exceptions`
      |rarr| The base-exception of everything this meta-class raises.
"""
from __future__           import annotations

from functools            import wraps
from re                   import compile as re_compile
from sys                  import modules, version_info
from threading            import Condition
from types                import BuiltinFunctionType, CodeType, FunctionType, MemberDescriptorType, MethodType
from typing               import Any, Callable, Generator, Iterator, Iterable, NoReturn, Protocol, Self, TypeVar, \
                                 Generic, _GenericAlias, _get_protocol_attrs, ClassVar, Optional as Nullable

from pyTooling.Common     import getFullyQualifiedName, getTypeName
from pyTooling.Exceptions import ToolingException
from pyTooling.Decorators import export, readonly
from pyTooling.Warning    import Warning, WarningCollector
from pyTooling.Attributes import ATTRIBUTES_MEMBER_NAME, Attribute, AttributeScope, TAttr, TAttributeFilter


__all__ = ["M"]


@export
class ThisClass:
	"""
	Sentinel for a class variable whose value is the class declaring it.

	A class doesn't exist while its body runs, so a class variable can't name it. Setting the variable to this
	sentinel says *"the class I am declared in"*, and :class:`ExtendedType` rebinds it once the class exists.

	.. code-block:: python

	   class Workflow(metaclass=ExtendedType, slots=True):
	     _PARENT_TYPE: ClassVar[Nullable[type]] = ThisClass   # a workflow is contained in a workflow

	   assert Workflow._PARENT_TYPE is Workflow

	Only a variable the class **declared** is rebound; an inherited one keeps the value its own class resolved. It is
	an empty class rather than a bare object, so a variable annotated as a :class:`type` still type-checks.

	.. note::

	   :pep:`661` adds a ``sentinel`` builtin in Python 3.15, and ``ThisClass = sentinel("ThisClass")`` would give a
	   better :func:`repr` and identity through :mod:`pickle` and :mod:`copy`. It is **not** used here: a sentinel is
	   an *instance*, so a variable annotated :class:`type` would no longer type-check, and this sentinel never
	   survives class creation anyway - it is replaced before anyone can pickle or print it. :class:`ExtendedType`
	   compares by identity, so swapping the definition is a one-line change if that day comes.
	"""


@export
class ExtendedTypeError(ToolingException):
	"""The exception is raised by the meta-class :class:`~pyTooling.MetaClasses.ExtendedType`."""


@export
class InvalidBaseClassError(ExtendedTypeError):
	"""
	Common base of the exceptions raised when a base-class can't be combined with the class under construction.

	It carries the base-class and the name of the class under construction. The class itself doesn't exist yet when the
	error is raised, so it is identified by its name.
	"""

	_baseClass: type  #: Base-class that can't be combined with the class under construction.
	_className: str   #: Name of the class under construction.

	def __init__(self, message: str, /, *, baseClass: type, className: str) -> None:
		"""
		Initializes the exception with the base-class and the name of the class under construction.

		:param message:   The exception's message.
		:param baseClass: The base-class that can't be combined with the class under construction.
		:param className: The name of the class under construction.
		"""
		super().__init__(message)
		self._baseClass = baseClass
		self._className = className

	@readonly
	def BaseClass(self) -> type:
		"""
		Read-only property to access the base-class that can't be combined with the class under construction
		(:attr:`_baseClass`).

		:returns: The base-class.
		"""
		return self._baseClass

	@readonly
	def ClassName(self) -> str:
		"""
		Read-only property to access the name of the class under construction (:attr:`_className`).

		:returns: The class' name.
		"""
		return self._className


@export
class BaseClassWithoutSlotsError(InvalidBaseClassError):
	"""
	This exception is raised when a class using ``__slots__`` inherits from at-least one base-class not using ``__slots__``.

	.. seealso::

	   :ref:`Python data model for slots <slots>`
	      |rarr| What ``__slots__`` does and which rules Python imposes on it.
	   :term:`Glossary entry __slots__ <__slots__>`
	      |rarr| The glossary's short definition.
	"""


@export
class BaseClassWithNonEmptySlotsError(InvalidBaseClassError):
	"""
	This exception is raised when a mixin-class uses slots, but Python prohibits slots.

	.. important::

	   To fulfill Python's requirements on slots, pyTooling uses slots only on the prinmary inheritance line.
	   Mixin-classes collect slots, which get materialized when the mixin-class (secondary inheritance lines) gets merged
	   into the primary inheritance line.
	"""


@export
class BaseClassIsNotAMixinError(InvalidBaseClassError):
	"""
	This exception is raised when a secondary base-class is a slotted class, but not declared as a mixin.

	Only the primary inheritance line may carry a slotted class; every further base-class needs ``mixin=True`` (or the
	:deco:`~pyTooling.MetaClasses.mixin` decorator), because that is what allows their slots to be merged.
	"""


@export
class DuplicateFieldInSlotsError(ExtendedTypeError):
	"""
	This exception is raised when a slot name is used multiple times within the inheritance hierarchy.
	"""

	_fieldName: str  #: Name of the slot that is used multiple times.
	_className: str  #: Name of the class under construction, whose hierarchy uses the slot name multiple times.

	def __init__(self, message: str, /, *, fieldName: str, className: str) -> None:
		"""
		Initializes the exception with the slot name used multiple times and the class under construction.

		:param message:   The exception's message.
		:param fieldName: The name of the slot that is used multiple times.
		:param className: The name of the class under construction.
		"""
		super().__init__(message)
		self._fieldName = fieldName
		self._className = className

	@readonly
	def FieldName(self) -> str:
		"""
		Read-only property to access the name of the slot that is used multiple times (:attr:`_fieldName`).

		:returns: The slot's name.
		"""
		return self._fieldName

	@readonly
	def ClassName(self) -> str:
		"""
		Read-only property to access the name of the class under construction (:attr:`_className`).

		:returns: The class' name.
		"""
		return self._className


@export
class UnannotatedFieldWarning(Warning):
	"""
	A class declares a field that was assigned in the class body without a type annotation.

	An object field is annotated with its type, a class variable with :class:`~typing.ClassVar`. Without an annotation,
	:class:`ExtendedType` can't tell the two apart, and the field never becomes a slot.

	.. attention::

	   It's a non-critical warning: without a :class:`~pyTooling.Warning.WarningCollector` up the call-hierarchy, it's
	   dropped silently.
	"""

	_className:  str              #: Name of the class under construction.
	_fieldNames: tuple[str, ...]  #: Names of the fields without a type annotation.

	def __init__(
		self,
		message: str,
		/, *,
		className: str,
		fieldNames: Iterable[str]
	) -> None:
		"""
		Initializes the warning with the class and its fields without a type annotation.

		:param message:    The warning's message.
		:param className:  The name of the class under construction.
		:param fieldNames: The names of the fields without a type annotation.
		"""
		super().__init__(message)
		self._className =  className
		self._fieldNames = tuple(fieldNames)

	@readonly
	def ClassName(self) -> str:
		"""
		Read-only property to access the name of the class under construction (:attr:`_className`).

		The class isn't created yet when the warning is reported, so it carries the name.

		:returns: The class' name.
		"""
		return self._className

	@readonly
	def FieldNames(self) -> tuple[str, ...]:
		"""
		Read-only property to access the names of the fields without a type annotation (:attr:`_fieldNames`).

		:returns: A tuple containing the names of the fields without a type annotation.
		"""
		return self._fieldNames


@export
class UnfulfilledExpectationError(ExtendedTypeError):
	"""
	This exception is raised when a class doesn't provide the members a mixin-class in its hierarchy expects.

	An expectation is declared in one of two places, and this exception is raised at the matching moment:

	* A **class** lists what it needs from whichever class it is mixed into, with the ``expects`` class keyword
	  argument. Which members are missing is determined when the class is constructed, and instantiating a class that
	  still misses one raises this exception. A class may stay incomplete as long as nothing instantiates it, so an
	  intermediate class can pass the expectation on to its own subclasses.
	* A single **method** lists what it needs from its class, with the :deco:`expects` decorator. The class stays
	  usable; only calling that method raises this exception.

	Either way the alternative is an :exc:`AttributeError` on first access, somewhere else entirely, and only if that
	code path runs.

	.. seealso::

	   :exc:`~pyTooling.MetaClasses.AbstractClassError`
	      |rarr| The same mechanism, for a class with methods that still need to be overridden.
	   :deco:`~pyTooling.MetaClasses.expects`
	      |rarr| Mark a *method* as needing members its class provides only in some combinations.
	   :class:`~pyTooling.MetaClasses.ExtendedType`
	      |rarr| The meta-class implementing the check.
	"""

	_incompleteClass: type             #: Class that doesn't provide every expected member.
	_missingMembers:  tuple[str, ...]  #: Names of the expected members the class doesn't provide.

	def __init__(
		self,
		message: str,
		/, *,
		incompleteClass: type,
		missingMembers: Iterable[str]
	) -> None:
		"""
		Initializes the exception with the class and the names of the members it doesn't provide.

		:param message:         The exception's message.
		:param incompleteClass: The class that doesn't provide every expected member.
		:param missingMembers:  The names of the expected members the class doesn't provide.
		"""
		super().__init__(message)
		self._incompleteClass = incompleteClass
		self._missingMembers =  tuple(missingMembers)

	@readonly
	def IncompleteClass(self) -> type:
		"""
		Read-only property to access the class that doesn't provide every expected member (:attr:`_incompleteClass`).

		:returns: The class.
		"""
		return self._incompleteClass

	@readonly
	def MissingMembers(self) -> tuple[str, ...]:
		"""
		Read-only property to access the names of the expected members the class doesn't provide (:attr:`_missingMembers`).

		:returns: A tuple containing the names of the expected members the class doesn't provide.
		"""
		return self._missingMembers


@export
class IncompatibleMetaClassError(ExtendedTypeError):
	"""
	This exception is raised when a class decorated with :deco:`slotted`, :deco:`mixin` or :deco:`singleton` uses a
	meta-class that is neither :class:`type` nor derived from :class:`~pyTooling.MetaClasses.ExtendedType`.
	"""

	_decoratedClass: type  #: Class decorated with :deco:`slotted`, :deco:`mixin` or :deco:`singleton`.
	_metaClass:      type  #: Incompatible meta-class of the decorated class.

	def __init__(
		self,
		message: str,
		/, *,
		decoratedClass: type,
		metaClass: type
	) -> None:
		"""
		Initializes the exception with the decorated class and its incompatible meta-class.

		:param message:        The exception's message.
		:param decoratedClass: The decorated class.
		:param metaClass:      The incompatible meta-class of the decorated class.
		"""
		super().__init__(message)
		self._decoratedClass = decoratedClass
		self._metaClass =      metaClass

	@readonly
	def DecoratedClass(self) -> type:
		"""
		Read-only property to access the decorated class (:attr:`_decoratedClass`).

		:returns: The decorated class.
		"""
		return self._decoratedClass

	@readonly
	def MetaClass(self) -> type:
		"""
		Read-only property to access the incompatible meta-class of the decorated class (:attr:`_metaClass`).

		:returns: The meta-class.
		"""
		return self._metaClass


@export
class AbstractClassError(ExtendedTypeError):
	"""
	This exception is raised, when a class contains methods marked with *abstractmethod* or *must-override*.

	.. seealso::

	   :deco:`~pyTooling.MetaClasses.abstractmethod`
	      |rarr| Mark a method as *abstract*.
	   :deco:`~pyTooling.MetaClasses.mustoverride`
	      |rarr| Mark a method as *must overrride*.
	   :exc:`~MustOverrideClassError`
	      |rarr| Exception raised, if a method is marked as *must-override*.
	"""

	_abstractClass:   type             #: Abstract class an instance was requested of.
	_abstractMethods: tuple[str, ...]  #: Names of the methods that need to be overridden.

	def __init__(
		self,
		message: str,
		/, *,
		abstractClass: type,
		abstractMethods: Iterable[str]
	) -> None:
		"""
		Initializes the exception with the abstract class and the names of the methods to override.

		:param message:         The exception's message.
		:param abstractClass:   The abstract class an instance was requested of.
		:param abstractMethods: The names of the methods that need to be overridden. Empty for a class declared
		                        abstract without abstract methods.
		"""
		super().__init__(message)
		self._abstractClass =   abstractClass
		self._abstractMethods = tuple(abstractMethods)

	@readonly
	def AbstractClass(self) -> type:
		"""
		Read-only property to access the abstract class an instance was requested of (:attr:`_abstractClass`).

		:returns: The abstract class.
		"""
		return self._abstractClass

	@readonly
	def AbstractMethods(self) -> tuple[str, ...]:
		"""
		Read-only property to access the names of the methods that need to be overridden (:attr:`_abstractMethods`).

		:returns: A tuple containing the names of the methods; empty for a class declared abstract without abstract methods.
		"""
		return self._abstractMethods


@export
class MustOverrideClassError(AbstractClassError):
	"""
	This exception is raised, when a class contains methods marked with *must-override*.

	.. seealso::

	   :deco:`~pyTooling.MetaClasses.abstractmethod`
	      |rarr| Mark a method as *abstract*.
	   :deco:`~pyTooling.MetaClasses.mustoverride`
	      |rarr| Mark a method as *must overrride*.
	   :exc:`~AbstractClassError`
	      |rarr| Exception raised, if a method is marked as *abstract*.
	"""


# """
# Metaclass that allows multiple dispatch of methods based on method signatures.
#
# .. seealso:
#
#    `Python Cookbook - Multiple dispatch with function annotations <https://GitHub.com/dabeaz/python-cookbook/blob/master/src/9/multiple_dispatch_with_function_annotations/example1.py?ts=2>`__
# """


M = TypeVar("M", bound=Callable[..., Any])
"""A type variable for methods."""

C = TypeVar("C", bound=type)
"""A type variable for classes."""


def _recreateClass(cls: type, decoratorName: str, **options: Any) -> type:
	"""
	Recreate a class with :class:`ExtendedType` (or the class' own compatible meta-class) applying the given options.

	A class created by :class:`ExtendedType` keeps its own options - slots, mixin, weak references, singleton - and the
	decorator's option is added to them.

	:param cls:                         Class to recreate.
	:param decoratorName:               Name of the calling decorator. It's used in the error message.
	:param options:                     Meta-class options like ``slots``, ``mixin``, ``singleton`` or ``expects``.
	:returns:                           The recreated class.
	:raises IncompatibleMetaClassError: If the class' meta-class is neither :class:`type`, nor derived from
	                                    :class:`ExtendedType`. |br|
	                                    A decorated class must use :class:`type` or a meta-class derived from
	                                    :class:`~pyTooling.MetaClasses.ExtendedType`.
	"""
	if cls.__class__ is type:
		metacls =   ExtendedType
		arguments = {}
	elif issubclass(cls.__class__, ExtendedType):
		metacls = cls.__class__
		for method in cls.__methods__:
			delattr(method, "__classobj__")

		ownSlots = cls.__dict__["__mixinSlots__"] if cls.__isMixin__ else cls.__dict__.get("__slots__", ())
		arguments = {
			"slots":     cls.__slotted__,
			"mixin":     cls.__isMixin__,
			"weakref":   "__weakref__" in ownSlots,
			"singleton": cls.__isSingleton__
		}
	else:
		metaClass = cls.__class__
		ex = IncompatibleMetaClassError(
			f"Class '{cls.__name__}' decorated with '@{decoratorName}' uses an incompatible meta-class.",
			decoratedClass=cls,
			metaClass=metaClass
		)
		ex.add_note(f"Meta-class is '{metaClass.__module__}.{metaClass.__name__}'.")
		ex.add_note("A decorated class must use 'type' or a meta-class derived from 'pyTooling.MetaClasses.ExtendedType'.")
		raise ex

	bases = tuple(base for base in cls.__bases__ if base is not object)
	slots = cls.__dict__["__slots__"] if "__slots__" in cls.__dict__ else tuple()
	members = {
		"__qualname__": cls.__qualname__
	}
	for key, value in cls.__dict__.items():
		if key not in slots:
			members[key] = value

	arguments.update(options)

	return metacls(cls.__name__, bases, members, **arguments)


@export
def slotted(cls):
	"""
	Class decorator recreating a class with slots derived from its annotated fields.

	It is the decorator form of ``metaclass=ExtendedType, slots=True``, for a class that shouldn't name the
	meta-class explicitly.

	:param cls:  The class to recreate.
	:returns:    The recreated class, using ``__slots__``.

	.. seealso::

	   :deco:`~pyTooling.MetaClasses.mixin`
	      |rarr| Recreate a class as a mixin-class.
	   :deco:`~pyTooling.MetaClasses.singleton`
	      |rarr| Recreate a class as a singleton.
	"""
	return _recreateClass(cls, "slotted", slots=True)


@export
def mixin(cls):
	"""
	Class decorator recreating a class as a mixin-class.

	A mixin-class collects its slots instead of materializing them; they are merged when the mixin joins a primary
	inheritance line.

	:param cls:  The class to recreate.
	:returns:    The recreated class, marked as a mixin.

	.. seealso::

	   :deco:`~pyTooling.MetaClasses.slotted`
	      |rarr| Recreate a class with slots.
	   :deco:`~pyTooling.MetaClasses.singleton`
	      |rarr| Recreate a class as a singleton.
	"""
	return _recreateClass(cls, "mixin", mixin=True)


@export
def singleton(cls):
	"""
	Class decorator recreating a class as a singleton.

	Every instantiation of the decorated class returns the same object, including its state.

	:param cls:  The class to recreate.
	:returns:    The recreated class, marked as a singleton.

	.. seealso::

	   :deco:`~pyTooling.MetaClasses.slotted`
	      |rarr| Recreate a class with slots.
	   :deco:`~pyTooling.MetaClasses.mixin`
	      |rarr| Recreate a class as a mixin-class.
	"""
	return _recreateClass(cls, "singleton", singleton=True)


@export
def abstractclass(cls: C) -> C:
	"""
	Mark a class as *abstract*, so it cannot be instantiated, although it has no abstract method.

	Some classes exist only to be derived from - a base-class collecting shared infrastructure, for instance - and
	have nothing to mark with :deco:`abstractmethod`. This decorator says so directly: it sets ``__abstractClass__``
	on the class and recomputes ``__isAbstract__``, which replaces ``__new__`` by a method raising an
	:exc:`~pyTooling.MetaClasses.AbstractClassError`.

	The marker belongs to the decorated class alone. :class:`ExtendedType` clears it on every class it creates, so a
	derived class is concrete again unless it is decorated itself or inherits an abstract method.

	.. warning::

	   This decorator needs meta-class :class:`~pyTooling.MetaClasses.ExtendedType`, which does the computation.

	.. admonition:: ``example.py``

	   .. code-block:: python

	      @abstractclass
	      class Base(metaclass=ExtendedType):
	        '''This class needs to be inherited.'''

	:param cls:             Class that is marked as *abstract*.
	:returns:               The same class, marked and with its abstractness recomputed.
	:raises AttributeError: If the class was not created by :class:`ExtendedType`, because nothing would compute it. |br|
	                        Add ``metaclass=ExtendedType`` to the class definition, so abstractness is computed.

	.. seealso::

	   :exc:`~pyTooling.MetaClasses.AbstractClassError`
	      |rarr| The exception raised when a still abstract class gets instantiated.
	   :deco:`~pyTooling.MetaClasses.abstractmethod`
	      |rarr| Mark a method as *abstract* and raise a :exc:`NotImplementedError` when called.
	   :deco:`~pyTooling.MetaClasses.mustoverride`
	      |rarr| Mark a method as *mustoverride* (minimal implementation, but can be called).
	   :deco:`~pyTooling.Decorators.notimplemented`
	      |rarr| Mark a *method* as not implemented and raise a :exc:`NotImplementedError`.
	"""
	if not isinstance(cls, ExtendedType):
		ex = AttributeError(f"Class '{cls.__name__}' is not created by meta-class 'ExtendedType'.")
		ex.add_note("Add 'metaclass=ExtendedType' to the class definition, so abstractness is computed.")
		raise ex

	cls.__abstractClass__ = True

	if not cls.__isAbstract__:
		cls.__isAbstract__ = ExtendedType._wrapNewMethodIfAbstract(cls)

	return cls


@export
def abstractmethod(method: M) -> M:
	"""
	Mark a method as *abstract* and replace the implementation with a new method raising a :exc:`NotImplementedError`.

	The original method is stored in ``<method>.__wrapped__`` and it's doc-string is copied to the replacing method. In
	additional field ``<method>.__abstract__`` is added.

	.. warning::

	   This decorator should be used in combination with meta-class :class:`~pyTooling.MetaClasses.ExtendedType`.
	   Otherwise, an abstract class itself doesn't throw a :exc:`~pyTooling.MetaClasses.AbstractClassError` at
	   instantiation.

	.. admonition:: ``example.py``

	   .. code-block:: python

	      class Data(mataclass=ExtendedType):
	        @abstractmethod
	        def method(self) -> bool:
	          '''This method needs to be implemented.'''

	:param method: Method that is marked as *abstract*.
	:returns:      Replacement method, which raises a :exc:`NotImplementedError`.

	.. seealso::

	   :exc:`~pyTooling.MetaClasses.AbstractClassError`
	      |rarr| The exception raised when a still abstract class gets instantiated.
	   :deco:`~pyTooling.MetaClasses.abstractclass`
	      |rarr| Mark a class as *abstract*.
	   :deco:`~pyTooling.MetaClasses.mustoverride`
	      |rarr| Mark a method as *mustoverride* (minimal implementation, but can be called).
	   :deco:`~pyTooling.Decorators.notimplemented`
	      |rarr| Mark a *method* as not implemented and raise a :exc:`NotImplementedError`.
	"""
	@wraps(method)
	def func(self) -> NoReturn:
		"""
		Replacement method, which raises a :exc:`NotImplementedError` when called.

		:raises NotImplementedError: Always, because an abstract method has no implementation.
		"""
		raise NotImplementedError(f"Method '{method.__name__}' is abstract and needs to be overridden in a derived class.")

	func.__abstract__ = True
	return func


@export
def mustoverride(method: M) -> M:
	"""
	Mark a method as *must-override*.

	The returned function is the original function, but with an additional field ``<method>.____mustOverride__``, so a
	meta-class can identify a *must-override* method and raise an error. Such an error is not raised if the method is
	overridden by an inheriting class.

	A *must-override* methods can offer a partial implementation, which is called via ``super()...``.

	.. warning::

	   This decorator needs to be used in combination with meta-class :class:`~pyTooling.MetaClasses.ExtendedType`.
	   Otherwise, an abstract class itself doesn't throw a :exc:`~pyTooling.MetaClasses.MustOverrideClassError` at
	   instantiation.

	.. admonition:: ``example.py``

	   .. code-block:: python

	      class Data(mataclass=ExtendedType):
	        @mustoverride
	        def method(self):
	          '''This is a very basic implementation.'''

	:param method: Method that is marked as *must-override*.
	:returns:      Same method, but with additional ``<method>.__mustOverride__`` field.

	.. seealso::

	   :exc:`~pyTooling.MetaClasses.MustOverrideClassError`
	      |rarr| The exception raised when a class gets instantiated still containing *mustoverride* methods.
	   :deco:`~pyTooling.MetaClasses.abstractclass`
	      |rarr| Mark a class as *abstract*.
	   :deco:`~pyTooling.MetaClasses.abstractmethod`
	      |rarr| Mark a method as *abstract* and raise a :exc:`NotImplementedError` when called.
	   :deco:`~pyTooling.Decorators.notimplemented`
	      |rarr| Mark a *method* as not implemented and raise a :exc:`NotImplementedError`.
	"""
	method.__mustOverride__ = True
	return method


@export
def expects(*memberNames: str) -> Callable[[M], M]:
	"""
	Mark a method as needing members its class provides only in some combinations, usually through a mixin-class.

	The marked method sits on the class in the **primary inheritance line** and waits for a :term:`mixin-class`
	further along the bases to supply what it reads, while the class itself stays perfectly usable without that
	mixin. The requirement belongs to the method, not to the class, so ``expects`` as a class keyword argument would
	be too strict: it would reject a class that never calls the method. It is the opposite direction of
	``ExtendedType``'s ``expects`` keyword, where a mixin-class states what it needs from its host.

	:class:`ExtendedType` checks the marked method against every class it is reachable from. If a class provides the
	members, the method is left untouched, so a fulfilled expectation costs nothing per call. If it doesn't, the
	method is replaced by one raising an :exc:`UnfulfilledExpectationError` when called - naming the missing members,
	instead of an :exc:`AttributeError` from somewhere in the method's body. A replacement inherited from a
	base-class is removed again as soon as a class provides the missing members, so the mixin-class may join any
	number of levels further down. An overriding method expects what its own marker names; without the marker it
	expects nothing.

	.. admonition:: ``example.py``

	   .. code-block:: python

	      class Terminal(metaclass=ExtendedType, slots=True):
	        @expects("MainParser", "SubParsers")
	        def PrintHelp(self) -> None:
	          self.MainParser.print_help()

	      Terminal().PrintHelp()                  # UnfulfilledExpectationError

	      class Application(Terminal, ArgParseHelperMixin):
	        pass

	      Application().PrintHelp()               # fine

	:param memberNames: Names of the members the method needs from its class.
	:returns:           Decorator marking the method with an ``<method>.__expectedMembers__`` field.
	:raises TypeError:  If an element of parameter 'memberNames' is not a string.

	.. seealso::

	   :class:`~pyTooling.MetaClasses.ExtendedType`
	      |rarr| The ``expects`` class keyword argument, for a class that needs the members as a whole.
	   :exc:`~pyTooling.MetaClasses.UnfulfilledExpectationError`
	      |rarr| The exception raised when a missing member is reached for.
	   :deco:`~pyTooling.MetaClasses.abstractmethod`
	      |rarr| Mark a method as *abstract*, when the class itself declares what has to be overridden.
	"""
	for memberName in memberNames:
		if not isinstance(memberName, str):
			ex = TypeError("Parameter 'memberNames' contains an element that is not a string.")
			ex.add_note(f"Got type '{getFullyQualifiedName(memberName)}'.")
			raise ex

	def decorator(method: M) -> M:
		"""
		Attach the expected member names to the decorated method.

		:param method:     Method that expects members from its class.
		:returns:          Same method, but with additional ``<method>.__expectedMembers__`` field.
		:raises TypeError: If applied to a class instead of a method. |br|
		                   A class states what it expects with the ``expects`` class keyword argument of
		                   :class:`ExtendedType`.
		"""
		if isinstance(method, type):
			ex = TypeError(f"Decorator 'expects' is applied to class '{method.__name__}' instead of a method.")
			ex.add_note("A class names what it expects with the 'expects' class keyword argument of 'ExtendedType'.")
			raise ex

		method.__expectedMembers__ = memberNames
		return method

	return decorator


# @export
# def overloadable(method: M) -> M:
# 	method.__overloadable__ = True
# 	return method


# @export
# class DispatchableMethod:
# 	"""Represents a single multimethod."""
#
# 	_methods: dict[Tuple, Callable]
# 	__name__: str
# 	__slots__ = ("_methods", "__name__")
#
# 	def __init__(self, name: str) -> None:
# 		self.__name__ = name
# 		self._methods = {}
#
# 	def __call__(self, *args: Any):
# 		"""Call a method based on type signature of the arguments."""
# 		types = tuple(type(arg) for arg in args[1:])
# 		meth = self._methods.get(types, None)
# 		if meth:
# 			return meth(*args)
# 		else:
# 			raise TypeError(f"No matching method for types {types}.")
#
# 	def __get__(self, instance, cls) -> Self:
# 		"""Descriptor method needed to make calls work in a class."""
# 		if instance is not None:
# 			return MethodType(self, instance)
# 		else:
# 			return self
#
# 	def register(self, method: Callable) -> None:
# 		"""Register a new method as a dispatchable."""
#
# 		# Build a signature from the method's type annotations
# 		sig = signature(method)
# 		types: list[Type] = []
#
# 		for name, parameter in sig.parameters.items():
# 			if name == "self":
# 				continue
#
# 			if parameter.annotation is Parameter.empty:
# 				raise TypeError(f"Parameter '{name}' in method '{method.__name__}' must be annotated with a type.")
#
# 			if not isinstance(parameter.annotation, type):
# 				raise TypeError(f"Parameter '{name}' in method '{method.__name__}' annotation must be a type.")
#
# 			if parameter.default is not Parameter.empty:
# 				self._methods[tuple(types)] = method
#
# 			types.append(parameter.annotation)
#
# 		self._methods[tuple(types)] = method


# @export
# class DispatchDictionary(dict):
# 	"""Special dictionary to build dispatchable methods in a metaclass."""
#
# 	def __setitem__(self, key: str, value: Any):
# 		if callable(value) and key in self:
# 			# If key already exists, it must be a dispatchable method or callable
# 			currentValue = self[key]
# 			if isinstance(currentValue, DispatchableMethod):
# 				currentValue.register(value)
# 			else:
# 				dispatchable = DispatchableMethod(key)
# 				dispatchable.register(currentValue)
# 				dispatchable.register(value)
#
# 				super().__setitem__(key, dispatchable)
# 		else:
# 			super().__setitem__(key, value)


@export
class ExtendedType(type):
	"""
	An updates meta-class to construct new classes with an extended feature set.

	.. rubric:: Features:

	* Store object members more efficiently in ``__slots__`` instead of ``_dict__``.

	  * Let instances be referenced weakly (``weakref=True``), which a slotted class otherwise cannot be.
	  * Implement ``__slots__`` only on primary inheritance line.
	  * Collect class variables on secondary inheritance lines (mixin-classes) and defer implementation as ``__slots__``.
	  * Handle object state exporting and importing for slots (:mod:`pickle` support) via ``__getstate__``/``__setstate__``.

	* Allow only a single instance to be created (:term:`singleton`). |br|
	  Further instantiations will return the previously create instance (identical object).
	* Define methods as :term:`abstract <abstract method>` or :term:`must-override <mustoverride method>` and prohibit
	  instantiation of :term:`abstract classes <abstract class>`.
	* Let a mixin-class state which members it expects from its host class (``expects``), or a single method state
	  what it needs from its class (:deco:`expects`), and reject instantiation resp. that call while a member is
	  missing.

	.. #* Allow method overloading and dispatch overloads based on argument signatures.

	.. rubric:: Added class fields:

	:__slotted__:                True, if class uses `__slots__`.
	:__allSlots__:               Set of class fields stored in slots for all classes in the inheritance hierarchy.
	:__slots__:                  Tuple of class fields stored in slots for current class in the inheritance hierarchy. |br|
	                             See :pep:`253` for details.
	:__isMixin__:                True, if class is a mixin-class
	:__mixinSlots__:             List of collected slots from secondary inheritance hierarchy (mixin hierarchy).
	:__slotDefaults__:           Mapping of a slotted field declared by this class to its initial value.
	:__allSlotDefaults__:        Mapping of every slotted field with an initial value in the inheritance hierarchy to its
	                             initial value.
	:__methods__:                List of methods.
	:__methodsWithAttributes__:  List of methods with pyTooling attributes.
	:__abstractMethods__:        List of abstract methods, which need to be implemented in the next class hierarchy levels.
	:__expectedMembers__:        Mapping of a member name expected from the host class to the name of the class
	                             expecting it.
	:__missingMembers__:         Tuple of expected members this class doesn't provide (yet).
	:__abstractClass__:          True, if this class was decorated with :deco:`abstractclass`.
	:__isAbstract__:             True, if class is abstract.
	:__isSingleton__:            True, if class is a singleton
	:__singletonInstanceCond__:  Condition variable to protect the singleton creation.
	:__singletonInstanceInit__:  Singleton is initialized.
	:__singletonInstanceCache__: The singleton object, once created.
	:__pyattr__:                 List of class attributes.

	.. rubric:: Added class properties:

	:HasClassAttributes:  Read-only property to check if the class has Attributes.
	:HasMethodAttributes: Read-only property to check if the class has methods with Attributes.

	.. rubric:: Added methods:

	If slots are used, the following methods are added to support :mod:`pickle`:

	:__getstate__: Export an object's state for serialization. |br|
	               See :pep:`307` for details.
	:__setstate__: Import an object's state for deserialization. |br|
	               See :pep:`307` for details.

	.. rubric:: Modified ``__new__`` method:

	If class is a singleton, ``__new__`` will be replaced by a wrapper method. This wrapper is marked with ``__singleton_wrapper__``.

	If class is abstract, ``__new__`` will be replaced by a method raising an exception. This replacement is marked with ``__raises_abstract_class_error__``.

	.. rubric:: Modified ``__init__`` method:

	If slotted fields have initial values, ``__init__`` will be replaced by a wrapper method assigning them, before it
	calls the original ``__init__``. This wrapper is marked with ``__slot_defaults_wrapper__``.

	If class is a singleton, ``__init__`` will be replaced by a wrapper method. This wrapper is marked by ``__singleton_wrapper__``.

	.. rubric:: Modified abstract methods:

	If a method is abstract, its marked with ``__abstract__``. |br|
	If a method is must override, its marked with ``__mustOverride__``.

	.. seealso::

	   :ref:`META/ExtendedType`
	      |rarr| Every class keyword argument, its rules and the exceptions it raises.
	"""

	# @classmethod
	# def __prepare__(cls, className, baseClasses, slots: bool = False, mixin: bool = False, singleton: bool = False):
	# 	return DispatchDictionary()

	def __new__(
		metacls,
		className: str,
		baseClasses: tuple[type],
		members: dict[str, Any],
		slots: bool = False,
		mixin: bool = False,
		weakref: bool = False,
		singleton: bool = False,
		expects: Iterable[str] | type = (),
		**kwargs: Any
	) -> Self:
		"""
		Construct a new class using this :term:`meta-class`.

		A field assigned in the class body without a type annotation is reported as an :exc:`UnannotatedFieldWarning` to
		a :class:`~pyTooling.Warning.WarningCollector`; without a collector, it's dropped.

		:param className:                   The name of the class to construct.
		:param baseClasses:                 The tuple of :term:`base-classes <base-class>` the class is derived from.
		:param members:                     The dictionary of members for the constructed class.
		:param slots:                       Optional, if ``True``, store object attributes in :term:`__slots__ <slots>`
		                                    instead of ``__dict__``. A class derived from a slotted class is slotted too.
		:param mixin:                       Optional, if ``True``, make the class a :term:`Mixin-Class`. If ``False``,
		                                    create slots if ``slots`` is true.
		:param weakref:                     Optional, if ``True``, let instances of a slotted class be referenced weakly by
		                                    adding ``__weakref__`` to :term:`__slots__ <slots>`. A mixin-class passes it on
		                                    to the class it is mixed into.
		:param singleton:                   Optional, if ``True``, make the class a :term:`Singleton`. A class derived from
		                                    a singleton is a singleton too; ``False`` doesn't switch it off.
		:param expects:                     Optional, names of members this class needs from whichever class it is mixed
		                                    into, or a :class:`typing.Protocol` class naming them as its members. |br|
		                                    See :attr:`__expectedMembers__`.
		:param kwargs:                      Any further class keyword argument, forwarded to
		                                    :meth:`~object.__init_subclass__` as :func:`type` does.
		:returns:                           The new class.
		:raises AttributeError:             If base-class has no '__slots__' attribute.
		:raises AttributeError:             If slot already exists in base-class.
		:raises BaseClassWithoutSlotsError: If the class requests slots, but its primary base-class has no slots. |br|
		                                    Declare the base-class with ``slots=True``, or remove ``slots=True`` from the
		                                    class.
		"""
		# Inherit 'slots' feature from primary base-class
		if len(baseClasses) > 0:
			primaryBaseClass = baseClasses[0]
			if isinstance(primaryBaseClass, metacls):
				if primaryBaseClass.__slotted__:
					slots = True
				elif slots:
					baseName = getFullyQualifiedName(primaryBaseClass)
					ex = BaseClassWithoutSlotsError(
						f"Class '{className}' requests slots, but its base-class '{baseName}' has no slots.",
						baseClass=primaryBaseClass,
						className=className
					)
					ex.add_note("Instances of a class derived from a base-class without slots have a '__dict__' anyway.")
					ex.add_note(
						f"Declare it as 'class {primaryBaseClass.__name__}(..., slots=True)', "
						f"or remove 'slots=True' from class '{className}'."
					)
					raise ex

		# Compute slots and mixin-slots from annotated fields as well as class- and object-fields with initial values.
		classFields, objectFields = metacls._computeSlots(className, baseClasses, members, slots, mixin, weakref)

		# Compute abstract methods
		abstractMethods, members = metacls._checkForAbstractMethods(baseClasses, members)

		# Create a new class - the remaining keyword arguments belong to '__init_subclass__', which 'type' calls.
		# Class variables with an initial value are part of 'members', so they are bound before that hook runs and
		# are not re-assigned afterwards - doing so would overwrite whatever '__init_subclass__' computed from them.
		newClass = type.__new__(metacls, className, baseClasses, members, **kwargs)

		# A class variable set to 'ThisClass' means "the class I am declared in". The class doesn't exist while its body
		# runs, so the value is resolved here. Only a variable this class declared is rebound - an inherited one keeps
		# the value its own class resolved - and the current value is read from the class, so an '__init_subclass__'
		# that replaced it wins.
		for memberName in members:
			if getattr(newClass, memberName, None) is ThisClass:
				setattr(newClass, memberName, newClass)

		# Search in inheritance tree for abstract methods
		newClass.__abstractMethods__ = abstractMethods

		newClass.__abstractClass__ = False
		newClass.__slotDefaults__ =  objectFields
		metacls._wrapInitMethodIfSlotDefaults(newClass, mixin)
		newClass.__isAbstract__ =    metacls._wrapNewMethodIfAbstract(newClass)
		newClass.__isSingleton__ =   metacls._wrapNewMethodIfSingleton(newClass, singleton)

		# Collect the members expected from the host class and reject instantiation while any of them is missing
		newClass.__expectedMembers__ = metacls._collectExpectedMembers(className, baseClasses, members, expects)
		newClass.__missingMembers__ = metacls._computeMissingMembers(newClass, mixin)
		if not newClass.__isAbstract__:
			metacls._wrapNewMethodIfExpectationUnfulfilled(newClass)

		if slots:
			# If slots are used, implement __getstate__/__setstate__ API to support serialization using pickle.
			if "__getstate__" not in members:
				def __getstate__(self) -> dict[str, Any]:
					"""
					Return the object's state for pickling, collecting every slot of the class hierarchy.

					:returns:                  Dictionary of slot names and their values.
					:raises ExtendedTypeError: If a slot was never assigned, so it has no value to serialize.
					"""
					try:
						return {slotName: getattr(self, slotName) for slotName in self.__allSlots__}
					except AttributeError as ex:
						raise ExtendedTypeError(
							f"Unassigned field '{ex.name}' in object '{self}' of type '{getTypeName(self)}'."
						) from ex

				__getstate__.__module__ =   newClass.__module__
				__getstate__.__qualname__ = f"{newClass.__qualname__}.__getstate__"
				newClass.__getstate__ =     __getstate__

			if "__setstate__" not in members:
				def __setstate__(self, state: dict[str, Any]) -> None:
					"""
					Restore the object's state from unpickling, requiring exactly the slots of the class hierarchy.

					:param state:              Dictionary of slot names and their values.
					:raises ExtendedTypeError: If the given state misses a slot or carries an unexpected one.
					"""
					if self.__allSlots__ !=  (slots := set(state.keys())):
						if len(diff := self.__allSlots__.difference(slots)) > 0:
							raise ExtendedTypeError(f"""Missing fields in parameter 'state': '{"', '".join(diff)}'""")     # WORKAROUND: Python <3.12
						else:
							diff = slots.difference(self.__allSlots__)
							raise ExtendedTypeError(f"""Unexpected fields in parameter 'state': '{"', '".join(diff)}'""")  # WORKAROUND: Python <3.12

					for slotName, value in state.items():
						setattr(self, slotName, value)

				__setstate__.__module__ =   newClass.__module__
				__setstate__.__qualname__ = f"{newClass.__qualname__}.__setstate__"
				newClass.__setstate__ =     __setstate__

		# Check for inherited class attributes
		attributes: list[Attribute] = []
		setattr(newClass, ATTRIBUTES_MEMBER_NAME, attributes)
		for base in baseClasses:
			if hasattr(base, ATTRIBUTES_MEMBER_NAME):
				pyAttr = getattr(base, ATTRIBUTES_MEMBER_NAME)
				for att in pyAttr:
					if AttributeScope.Class in att.Scope:
						attributes.append(att)
						att.__class__._classes.append(newClass)

		# Check methods for attributes
		methods, methodsWithAttributes = metacls._findMethods(newClass, baseClasses, members)

		# Add new fields for found methods
		newClass.__methods__ = tuple(methods)
		newClass.__methodsWithAttributes__ = tuple(methodsWithAttributes)

		# Reject calling a method that expects members this class doesn't provide
		metacls._wrapMethodsWithUnfulfilledExpectations(newClass)

		# Additional methods on a class
		def GetMethodsWithAttributes(
			self,
			predicate: Nullable[TAttributeFilter[TAttr]] = None
		) -> dict[Callable[..., Any], tuple[Attribute, ...]]:
			"""
			Return the class' methods that carry at least one matching attribute.

			:param predicate:   Optional, an attribute class, an iterable of attribute classes, or ``None`` to accept every
			                    attribute.
			:returns:           A dictionary mapping each method to a tuple containing the matching attributes attached to it.
			:raises ValueError: If an element of parameter 'predicate' is not a sub-class of :class:`~pyTooling.Attributes.Attribute`.
			:raises ValueError: If parameter 'predicate' is neither an attribute class nor an iterable of those.
			"""
			if predicate is None:
				predicate = Attribute
			elif isinstance(predicate, Iterable):
				for attribute in predicate:
					if not issubclass(attribute, Attribute):
						raise ValueError("Parameter 'predicate' contains an element which is not a sub-class of 'Attribute'.")

				predicate = tuple(predicate)
			elif not issubclass(predicate, Attribute):
				raise ValueError("Parameter 'predicate' is not a sub-class of 'Attribute'.")

			methodAttributePairs = {}
			for method in newClass.__methodsWithAttributes__:
				matchingAttributes: list[Attribute] = []
				for attribute in method.__pyattr__:
					if isinstance(attribute, predicate):
						matchingAttributes.append(attribute)

				if len(matchingAttributes) > 0:
					methodAttributePairs[method] = tuple(matchingAttributes)

			return methodAttributePairs

		newClass.GetMethodsWithAttributes = classmethod(GetMethodsWithAttributes)
		GetMethodsWithAttributes.__qualname__ = f"{className}.{GetMethodsWithAttributes.__name__}"

		# GetMethods(predicate) -> dict[method, list[attribute]] / generator
		# GetClassAtrributes -> list[attributes] / generator
		# MethodHasAttributes(predicate) -> bool
		# GetAttribute

		return newClass

	@classmethod
	def _findMethods(
		metacls,
		newClass:    ExtendedType,
		baseClasses: tuple[type],
		members:     dict[str, Any]
	) -> tuple[list[MethodType], list[MethodType]]:
		"""
		Find methods and methods with :mod:`pyTooling.Attributes`.

		.. todo::

		   Describe algorithm.

		:param newClass:    Newly created class instance.
		:param baseClasses: The tuple of :term:`base-classes <base-class>` the class is derived from.
		:param members:     Members of the new class.
		:returns:           A 2-tuple consisting of:

		                    * A list of all methods defined in the new class.
		                    * A list of the methods carrying at least one attribute, including those of the base-classes.
		:raises TypeError:  If a member is neither a method nor a class, so it can't be searched for methods.
		"""
		# Embedded bind function due to circular dependencies.
		def bind(instance: object, func: FunctionType, methodName: Nullable[str] = None):
			"""
			Nested function binding a function to an object as a method.

			It exists here rather than in :mod:`pyTooling.Common`, because importing that module would be circular.

			:param instance:   The object the function is bound to.
			:param func:       The function to bind.
			:param methodName: Optional, name of the method; by default the function's own name.
			:returns:          The bound method.
			"""
			if methodName is None:
				methodName = func.__name__

			boundMethod = func.__get__(instance, instance.__class__)
			setattr(instance, methodName, boundMethod)

			return boundMethod

		methods = []
		methodsWithAttributes = []
		attributeIndex = {}

		for base in baseClasses:
			if hasattr(base, "__methodsWithAttributes__"):
				methodsWithAttributes.extend(base.__methodsWithAttributes__)

		for memberName, member in members.items():
			if isinstance(member, FunctionType):
				method = newClass.__dict__[memberName]
				if hasattr(method, "__classobj__") and getattr(method, "__classobj__") is not newClass:
					raise TypeError(f"Method '{memberName}' is used by multiple classes: {method.__classobj__} and {newClass}.")
				else:
					setattr(method, "__classobj__", newClass)

				def GetAttributes(inst: Any, predicate: Nullable[type[Attribute]] = None) -> tuple[Attribute, ...]:
					"""
					Nested function attached to the class, returning the attributes of one of its methods.

					:param inst:      The method to read the attributes from.
					:param predicate: Optional, an attribute class, or ``None`` to accept every attribute.
					:returns:         A tuple containing the matching attributes.
					"""
					results = []
					try:
						for attribute in inst.__pyattr__:  # type: Attribute
							if predicate is None or isinstance(attribute, predicate):
								results.append(attribute)
						return tuple(results)
					except AttributeError:
						return tuple()

				method.GetAttributes = bind(method, GetAttributes)
				methods.append(method)

				# print(f"  convert function: '{memberName}' to method")
				# print(f"    {member}")
				if "__pyattr__" in member.__dict__:
					attributes = member.__pyattr__           # type: list[Attribute]
					if isinstance(attributes, list) and len(attributes) > 0:
						methodsWithAttributes.append(member)
						for attribute in attributes:
							# print(f"    attributes: {attribute.__class__.__name__}")
							if attribute not in attributeIndex:
								attributeIndex[attribute] = [member]
							else:
								attributeIndex[attribute].append(member)
				# else:
				# 	print(f"    But has no attributes.")
			# else:
			# 	print(f"  ??        {memberName}")
		return methods, methodsWithAttributes

	@classmethod
	def _getAnnotations(metacls, members: dict[str, Any]) -> dict[str, Any]:
		"""
		Return the type annotations declared in a class body.

		.. important::

		   Python 3.14 (:pep:`649`) no longer fills ``__annotations__`` while the class body is executed, but installs an
		   ``__annotate_func__`` instead. The :mod:`annotationlib` module needed to evaluate that function doesn't exist on
		   older Python versions, therefore both mechanisms are supported.

		:param members: Dictionary of class members.
		:returns:       Dictionary of annotated field names and their type annotations. Empty, if the class body declared
		                no annotations.
		"""
		if "__annotations__" in members:
			# WORKAROUND: LEGACY SUPPORT Python <= 3.13
			#   Accessing annotations was changed in Python 3.14.
			#   The necessary 'annotationlib' is not available for older Python versions.
			annotations = members["__annotations__"]
		elif version_info >= (3, 14) and (annotate := members.get("__annotate_func__", None)) is not None:
			from annotationlib import Format, call_annotate_function
			try:
				annotations = annotate(Format.VALUE)
			except NameError:
				# A forward reference the class body cannot resolve yet - PEP 649 offers the source text instead.
				annotations = call_annotate_function(annotate, Format.STRING)
		else:
			return {}

		# 'from __future__ import annotations' (PEP 563) makes every annotation a string, and so does the fallback
		# above. Resolve what can be resolved, so a 'ClassVar' is still recognized as one.
		return {
			name: metacls._resolveAnnotation(typeAnnotation, members)
			for name, typeAnnotation in annotations.items()
		}

	#: Matches a textual annotation denoting a :class:`~typing.ClassVar`, with or without a module qualifier.
	_CLASS_VARIABLE_PATTERN = re_compile(r"^\s*(?:\w+\.)*ClassVar\s*(?:\[|$)")
	_compiledAnnotations: ClassVar[dict[str, CodeType]] = {}  #: Code object per textual annotation, compiled once.

	@classmethod
	def _resolveAnnotation(metacls, typeAnnotation: Any, members: dict[str, Any]) -> Any:
		"""
		Evaluate a postponed (string) annotation, so it can be inspected like an ordinary one.

		:pep:`563` - ``from __future__ import annotations`` - turns **every** annotation in a module into a string, and
		:pep:`649` does the same for an annotation :mod:`annotationlib` cannot evaluate yet. A string tells this
		meta-class nothing: a ``ClassVar`` reads as ``"ClassVar[int]"`` and would silently become a slot.

		The annotation is evaluated in the defining module's namespace plus the class body itself. A name that cannot be
		resolved - typically a forward reference to the class being created right now - is **returned unchanged**, which
		is harmless: the textual fallback in :meth:`_isClassVariable` still classifies it, and nothing else needs the
		type object.

		Each distinct annotation text is compiled once and its code object is kept in :attr:`_compiledAnnotations`. Only
		the code is shared: it is evaluated in the namespaces of the class being created, every time.

		:param typeAnnotation: The annotation to resolve; returned unchanged when it is not a string.
		:param members:        Dictionary of class members, used as the local namespace.
		:returns:              The evaluated annotation, or the original string when it cannot be evaluated.
		"""
		if not isinstance(typeAnnotation, str):
			return typeAnnotation

		module = modules.get(members.get("__module__", ""), None)
		try:
			if (code := metacls._compiledAnnotations.get(typeAnnotation, None)) is None:
				# Like 'eval' does for a string, leading spaces and tabs are stripped.
				code = compile(typeAnnotation.lstrip(" \t"), "<string>", "eval")
				metacls._compiledAnnotations[typeAnnotation] = code

			# The annotation is source code written in the class being created - the same trust level as importing it.
			return eval(code, getattr(module, "__dict__", {}), members)
		except Exception:      # noqa: BLE001 - any failure means "keep the string", see above
			return typeAnnotation

	@classmethod
	def _isClassVariable(metacls, typeAnnotation: Any) -> bool:
		"""
		Check if a type annotation declares a class variable.

		Both forms are recognized: the evaluated :class:`~typing.ClassVar` and its textual form, which is what
		``from __future__ import annotations`` leaves behind when the annotation cannot be evaluated.

		:param typeAnnotation: The type annotation to check.
		:returns:              ``True``, if the annotation is a :class:`~typing.ClassVar`.
		"""
		if isinstance(typeAnnotation, str):
			return metacls._CLASS_VARIABLE_PATTERN.match(typeAnnotation) is not None

		return isinstance(typeAnnotation, _GenericAlias) and typeAnnotation.__origin__ is ClassVar

	@classmethod
	def _isField(metacls, member: Any) -> bool:
		"""
		Check if a class member is a field, so a type annotation is expected for it.

		Methods, nested classes, properties and any other descriptor carry their type information in their signature or
		in their own declaration, therefore they aren't fields.

		:param member: The class member to check.
		:returns:      ``True``, if the member is a field.
		"""
		if isinstance(member, (FunctionType, MethodType, BuiltinFunctionType, classmethod, staticmethod, property, type)):
			return False

		# Any descriptor (e.g. a custom property implementation) declares its own type information.
		return not (hasattr(member, "__get__") or hasattr(member, "__set__"))

	@classmethod
	def _checkForUnannotatedFields(metacls, className: str, members: dict[str, Any], annotations: dict[str, Any]) -> None:
		"""
		Report fields that were assigned in the class body without a type annotation.

		Every field should carry type information: an object field is annotated with its type, a class variable with
		``ClassVar[...]``. Without an annotation, :class:`ExtendedType` can't tell the two apart - an un-annotated
		assignment never becomes a slot and silently stays a class attribute.

		.. important::

		   This is reported as a :class:`~pyTooling.Warning.Warning`, so it needs a
		   :class:`~pyTooling.Warning.WarningCollector` somewhere up the call-hierarchy to be observed. Importing a module
		   with un-annotated fields doesn't fail.

		:param className:   The name of the class to construct.
		:param members:     Dictionary of class members.
		:param annotations: Dictionary of annotated field names and their type annotations.
		"""
		unannotatedFields = [
			fieldName
			for fieldName, member in members.items()
			if not (fieldName.startswith("__") and fieldName.endswith("__"))
				and fieldName not in annotations
				and metacls._isField(member)
		]

		if len(unannotatedFields) > 0:
			fieldNames = "', '".join(unannotatedFields)
			WarningCollector.Raise(
				UnannotatedFieldWarning(
					f"Class '{className}' declares {len(unannotatedFields)} field(s) without a type annotation.",
					className=className,
					fieldNames=unannotatedFields
				),
				notes=(
					f"Field(s) without a type annotation: '{fieldNames}'.",
					"Annotate a class variable as 'ClassVar[...]' or an object field with its type.",
				)
			)

	@classmethod
	def _computeSlots(
		metacls,
		className:   str,
		baseClasses: tuple[type],
		members:     dict[str, Any],
		slots:       bool,
		mixin:       bool,
		weakref:     bool
	) -> tuple[dict[str, Any], dict[str, Any]]:
		"""
		Compute which field are listed in __slots__ and which need to be initialized in an instance or class.

		.. todo::

		   Describe algorithm.

		:param className:                   The name of the class to construct.
		:param baseClasses:                 Tuple of base-classes.
		:param members:                     Dictionary of class members.
		:param slots:                       ``True``, if the class should setup ``__slots__``.
		:param mixin:                       ``True``, if the class should behave as a mixin-class.
		:param weakref:                     ``True``, if instances should be referenced weakly.
		:returns:                           A 2-tuple consisting of:

		                                    * A dictionary of the class variables with an initial value: field names and
		                                      their initial values.
		                                    * A dictionary of the slotted object fields with an initial value: field names
		                                      and their initial values.
		:raises ExtendedTypeError:          If a class annotates ``__weakref__`` instead of passing ``weakref=True``.
		                                    A class derived from a weak-referenceable class inherits ``__weakref__``.
		:raises ExtendedTypeError:          If a class annotates ``__dict__``.
		:raises AttributeError:             If a field's annotation refers to a name that can't be resolved. |br|
		                                    An assignment without a type annotation creates a class attribute, which
		                                    hides the slot's descriptor: reading the field works, but assigning it on an
		                                    instance raises. Annotate it as ``ClassVar[...]`` to declare a class
		                                    variable, or remove the assignment. A slot contributed by a mixin-class is
		                                    materialized in this class' ``__slots__``, and Python doesn't allow such a
		                                    name to be assigned in the class body.
		:raises BaseClassWithoutSlotsError: If a base-class doesn't use slots. |br|
		                                    All base-classes of a class using ``__slots__`` must use ``__slots__``
		                                    themselves.
		:raises DuplicateFieldInSlotsError: If a class member shadows a slot a base-class or mixin-class declares.
		                                    |br|
		                                    Without an annotation, annotate it as ``ClassVar[...]`` or remove the
		                                    assignment. Annotating it does **not** resolve the clash - the slot
		                                    exists either way - so a class variable of that name has to be renamed,
		                                    or the slot dropped.
		:raises DuplicateFieldInSlotsError: If a field of the class has the name of a mixin-class' slot. |br|
		                                    Remove the annotation; the mixin-class' field becomes a slot of this class.
		:raises DuplicateFieldInSlotsError: If a slot of the primary inheritance line has the name of a mixin-class'
		                                    slot. |br|
		                                    Rename one of the two fields, or declare it in one class only. Set
		                                    ``weakref=True`` in one class of a hierarchy; derived classes inherit
		                                    ``__weakref__``.
		"""
		# Compute which field are listed in __slots__ and which need to be initialized in an instance or class.
		slottedFields = []
		classFields =   {}
		objectFields =  {}
		annotations: dict[str, Any] = metacls._getAnnotations(members)
		if "__weakref__" in annotations:
			ex = ExtendedTypeError(f"Class '{className}' annotates '__weakref__' as a field.")
			ex.add_note(f"Set 'weakref=True' instead: 'class {className}(..., weakref=True)'.")
			ex.add_note("A class derived from a weak-referenceable class inherits '__weakref__' and doesn't ask again.")
			raise ex

		if "__dict__" in annotations:
			ex = ExtendedTypeError(f"Class '{className}' annotates '__dict__' as a field.")
			ex.add_note("A '__dict__' slot accepts any attribute on an instance again and gives up what slots save.")
			ex.add_note(f"Set 'slots=False' instead, if instances of '{className}' need a '__dict__'.")
			raise ex

		if slots or mixin:
			# If slots are used, all base classes must use __slots__.
			# A slotted class or mixin-class built by ExtendedType passed this check for its own base-classes already.
			if not all(
				baseClass is Generic or (isinstance(baseClass, ExtendedType) and baseClass.__slotted__)
				for baseClass in baseClasses
			):
				for baseClass in metacls._iterateBaseClasses(baseClasses):
					# Exclude object as a special case
					if baseClass is object or baseClass is Generic:
						continue

					if not hasattr(baseClass, "__slots__"):
						ex = BaseClassWithoutSlotsError(
							f"Base-classes '{baseClass.__name__}' doesn't use '__slots__'.",
							baseClass=baseClass,
							className=className
						)
						ex.add_note("All base-classes of a class using '__slots__' must use '__slots__' itself.")
						raise ex

			# Non-empty __slots__ on secondary base-classes are rejected by _aggregateMixinSlots below.

			# Copy all field names from primary base-class' __slots__, which are later needed for error checking.
			inheritedSlottedFields = {}
			if len(baseClasses) > 0:
				for base in reversed(baseClasses[0].mro()):
					# Exclude object as a special case
					if base is object or base is Generic:
						continue

					for annotation in base.__slots__:
						inheritedSlottedFields[annotation] = base

			if weakref:
				fields = annotations.copy()
				fields["__weakref__"] = None
			else:
				fields = annotations

			# When adding annotated fields to slottedFields, check if name was not used in inheritance hierarchy.
			for fieldName, typeAnnotation in fields.items():
				if fieldName in inheritedSlottedFields:
					cls = inheritedSlottedFields[fieldName]
					raise AttributeError(f"Slot '{fieldName}' declared in class '{className}' already exists in base-class '{cls.__module__}.{cls.__name__}'.")

				# A ClassVar is never a slot, with or without an initial value.
				# * If it has an initial value, note the field in classFields and **leave it in members**, so that
				#   'type.__new__' binds it before calling '__init_subclass__'. Removing it and assigning it
				#   afterwards made a derived class' value invisible to that hook, which then read the base class'.
				# * Otherwise it's a forward declaration and derived classes assign the actual value.
				isClassVariable = metacls._isClassVariable(typeAnnotation)
				hasInitialValue = fieldName in members
				if isClassVariable:
					if hasInitialValue:
						classFields[fieldName] = members[fieldName]

				# If an annotated field has an initial value
				# * copy field and initial value to objectFields dictionary
				# * remove field from members
				elif hasInitialValue:
					slottedFields.append(fieldName)
					objectFields[fieldName] = members[fieldName]
					del members[fieldName]
				else:
					slottedFields.append(fieldName)

			mixinSlots = metacls._aggregateMixinSlots(className, baseClasses)

			# A mixin-class' slot must not exist a second time: neither as a field of this class, nor as a slot of the
			# primary inheritance line. A slot both reach from the same declaring class (a diamond) exists once.
			for fieldName, declaringClass in list(mixinSlots.items()):
				mixinName = getFullyQualifiedName(declaringClass)
				if fieldName in slottedFields:
					ex = DuplicateFieldInSlotsError(
						f"Slot '{fieldName}' declared in class '{className}' already exists in mixin-class '{mixinName}'.",
						fieldName=fieldName,
						className=className
					)
					ex.add_note("Remove the annotation; the mixin-class' field becomes a slot of this class.")
					raise ex
				elif fieldName in inheritedSlottedFields:
					baseClass = metacls._findSlotDeclaration(baseClasses[0], fieldName)
					if baseClass is declaringClass:
						del mixinSlots[fieldName]
						continue

					baseName = getFullyQualifiedName(baseClass)
					ex = DuplicateFieldInSlotsError(
						f"Slot '{fieldName}' of mixin-class '{mixinName}' already exists in base-class '{baseName}'.",
						fieldName=fieldName,
						className=className
					)
					if fieldName == "__weakref__":
						ex.add_note("Set 'weakref=True' in one class of a hierarchy; derived classes inherit '__weakref__'.")
					else:
						ex.add_note("Rename one of the two fields, or declare it in one class only.")
					raise ex

			# A member assigned in the class body without a type annotation stays a class attribute. If it carries the name
			# of a slot, that class attribute shadows the slot's descriptor and the field becomes read-only on instances.
			# Report it here instead of letting the first assignment fail with a bare AttributeError.
			shadowedSlots = {**inheritedSlottedFields, **{fieldName: None for fieldName in mixinSlots}}
			for fieldName in shadowedSlots.keys() & members.keys():
				ex = DuplicateFieldInSlotsError(
					f"Slot '{fieldName}' is shadowed by a class member in class '{className}'.",
					fieldName=fieldName,
					className=className
				)
				if (baseClass := shadowedSlots[fieldName]) is not None:
					ex.add_note(f"Slot '{fieldName}' is declared in base-class '{baseClass.__module__}.{baseClass.__name__}'.")
					ex.add_note("An assignment without a type annotation creates a class attribute, which hides the slot's descriptor.")
					ex.add_note("Reading the field works, but assigning it on an instance raises an AttributeError.")
				else:
					ex.add_note(f"Slot '{fieldName}' is contributed by a mixin-class and materialized in this class' '__slots__'.")
					ex.add_note("Python doesn't allow a name to be listed in '__slots__' and assigned in the class body.")

				if fieldName in classFields:
					ex.add_note("Annotating it as 'ClassVar[...]' doesn't resolve this - the slot exists either way.")
					ex.add_note("Rename the class variable, or drop the slot the base-class or mixin-class declares.")
				else:
					ex.add_note("Annotate it as 'ClassVar[...]' to declare a class variable, or remove the assignment.")

				raise ex
		else:
			# When adding annotated fields to slottedFields, check if name was not used in inheritance hierarchy.
			for fieldName, typeAnnotation in annotations.items():
				# If annotated field is a ClassVar, and it has an initial value
				# * copy field and initial value to classFields dictionary
				# * remove field from members
				if metacls._isClassVariable(typeAnnotation) and fieldName in members:
					classFields[fieldName] = members[fieldName]

		metacls._checkForUnannotatedFields(className, members, annotations)

		if mixin:
			mixinSlots = [*mixinSlots, *slottedFields]
			members["__slotted__"] = True
			members["__slots__"] = tuple()
			members["__allSlots__"] = set()
			members["__isMixin__"] = True
			members["__mixinSlots__"] = tuple(mixinSlots)
		elif slots:
			slottedFields.extend(mixinSlots)
			members["__slotted__"] = True
			members["__slots__"] = tuple(slottedFields)
			members["__allSlots__"] = {*slottedFields, *inheritedSlottedFields.keys()}
			members["__isMixin__"] = False
			members["__mixinSlots__"] = tuple()
		else:
			members["__slotted__"] = False
			# NO     __slots__
			# members["__allSlots__"] = set()
			members["__isMixin__"] = False
			members["__mixinSlots__"] = tuple()
		return classFields, objectFields

	@classmethod
	def _aggregateMixinSlots(metacls, className: str, baseClasses: tuple[type]) -> dict[str, type]:
		"""
		Aggregate slot names requested by mixin-base-classes.

		.. todo::

		   Describe algorithm.

		:param className:                        The name of the class to construct.
		:param baseClasses:                      The tuple of :term:`base-classes <base-class>` the class is derived from.
		:returns:                                A dictionary of slot names and the mixin-class declaring each.
		:raises BaseClassIsNotAMixinError:       If a secondary base-class is a slotted class, but not a mixin-class. |br|
		                                         Only the primary base-class may be a slotted class; every further
		                                         base-class is a mixin-class. Declare it with ``mixin=True`` or apply
		                                         the :deco:`mixin` decorator.
		:raises BaseClassWithNonEmptySlotsError: If a mixin-class uses non-empty slots. |br|
		                                         In Python, only one inheritance branch can use non-empty ``__slots__``.
		:raises DuplicateFieldInSlotsError:      If two mixin-classes declare a slot of the same name. |br|
		                                         Rename one of the two fields, or move it into a mixin-class both derive
		                                         from. Set ``weakref=True`` in one class of a hierarchy; derived classes
		                                         inherit ``__weakref__``.
		"""
		mixinSlots: dict[str, type] = {}
		if len(baseClasses) > 0:
			# A secondary base-class built by ExtendedType with slots contributes its fields as a mixin-class only.
			for baseClass in baseClasses[1:]:
				if isinstance(baseClass, ExtendedType) and baseClass.__slotted__ and not baseClass.__isMixin__:
					ex = BaseClassIsNotAMixinError(
						f"Secondary base-class '{getFullyQualifiedName(baseClass)}' of class '{className}' is not a mixin-class.",
						baseClass=baseClass,
						className=className
					)
					ex.add_note("Only the primary base-class may be a slotted class; every further base-class is a mixin-class.")
					ex.add_note(f"Declare it as 'class {baseClass.__name__}(..., mixin=True)' or apply the '@mixin' decorator.")
					raise ex

			# If class has base-classes ensure only the primary inheritance path uses slots and all secondary inheritance
			# paths have an empty slots tuple. Otherwise, raise a BaseClassWithNonEmptySlotsError.
			inheritancePaths = list(metacls._iterateBaseClassPaths(baseClasses))
			primaryInharitancePath: set[type] = set(inheritancePaths[0])
			for typePath in inheritancePaths[1:]:
				for t in typePath:
					if t not in primaryInharitancePath and hasattr(t, "__slots__") and len(t.__slots__) != 0:
						ex = BaseClassWithNonEmptySlotsError(
							f"Base-class '{t.__name__}' has non-empty __slots__ and can't be used as a direct or indirect base-class "
							f"for '{className}'.",
							baseClass=t,
							className=className
						)
						ex.add_note("In Python, only one inheritance branch can use non-empty __slots__.")
						raise ex

			# If current class is set to be a mixin, then aggregate all mixinSlots in a list.
			#   Ensure all base-classes are either constructed
			#     * by meta-class ExtendedType, or
			#     * use no slots, or
			#     * are typing.Generic
			#   If it was constructed by ExtendedType, then ensure this class itself is a mixin-class.
			for baseClass in baseClasses:  # type: ExtendedType
				if isinstance(baseClass, _GenericAlias) and baseClass.__origin__ is Generic:
					pass
				elif hasattr(baseClass, "__mixinSlots__"):
					for fieldName in baseClass.__mixinSlots__:
						declaringClass = metacls._findSlotDeclaration(baseClass, fieldName)
						if fieldName not in mixinSlots:
							mixinSlots[fieldName] = declaringClass
						elif mixinSlots[fieldName] is not declaringClass:
							firstName =  getFullyQualifiedName(mixinSlots[fieldName])
							secondName = getFullyQualifiedName(declaringClass)
							ex = DuplicateFieldInSlotsError(
								f"Slot '{fieldName}' is declared by mixin-classes '{firstName}' and '{secondName}'.",
								fieldName=fieldName,
								className=className
							)
							ex.add_note(f"Both are base-classes of class '{className}'.")
							if fieldName == "__weakref__":
								ex.add_note("Set 'weakref=True' in one class of a hierarchy; derived classes inherit '__weakref__'.")
							else:
								ex.add_note("Rename one of the two fields, or move it into a mixin-class both derive from.")
							raise ex

		return mixinSlots

	@staticmethod
	def _findSlotDeclaration(baseClass: type, fieldName: str) -> type:
		"""
		Find the class in a base-class' hierarchy, which declared a slot.

		A mixin-class passes the slots of its mixin-base-classes on in ``__mixinSlots__``, and the slotted class it is mixed
		into lists them in its ``__slots__``. Searched from the root of the method resolution order, the first class
		listing the name declared it.

		:param baseClass: The base-class whose hierarchy is searched.
		:param fieldName: The slot's name.
		:returns:         The class declaring the slot.
		"""
		for cls in reversed(baseClass.__mro__):
			slots = cls.__dict__.get("__slots__", ())
			if isinstance(slots, str):
				slots = (slots, )

			if fieldName in slots or fieldName in cls.__dict__.get("__mixinSlots__", ()):
				return cls

		return baseClass

	@classmethod
	def _iterateBaseClasses(metacls, baseClasses: tuple[type]) -> Generator[type, None, None]:
		"""
		Return a generator to iterate (visit) all base-classes ...

		.. todo::

		   Describe iteration order.

		:param baseClasses: The tuple of :term:`base-classes <base-class>` the class is derived from.
		:returns:           Generator to iterate all base-classes.
		"""
		if len(baseClasses) == 0:
			return

		visited:       set[type] =            set()
		iteratorStack: list[Iterator[type]] = list()

		for baseClass in baseClasses:
			yield baseClass
			visited.add(baseClass)
			iteratorStack.append(iter(baseClass.__bases__))

			while True:
				try:
					base = next(iteratorStack[-1])  # type: type
					if base not in visited:
						yield base
						if len(base.__bases__) > 0:
							iteratorStack.append(iter(base.__bases__))
					else:
						continue

				except StopIteration:
					iteratorStack.pop()

					if len(iteratorStack) == 0:
						break

	@classmethod
	def _iterateBaseClassPaths(metacls, baseClasses: tuple[type]) -> Generator[tuple[type, ...], None, None]:
		"""
		Return a generator to iterate all possible inheritance paths for a given list of base-classes.

		An inheritance path is expressed as a tuple of base-classes from current base-class (left-most item) to
		:class:`object` (right-most item).

		:param baseClasses: The tuple of :term:`base-classes <base-class>` the class is derived from.
		:returns:           A generator to iterate all inheritance paths, each as a tuple containing the types
		                    (base-classes) from the given base-class to :class:`object`.
		"""
		if len(baseClasses) == 0:
			return

		typeStack:     list[type] =           list()
		iteratorStack: list[Iterator[type]] = list()

		for baseClass in baseClasses:
			# 'object' as a direct base-class is a path of its own.
			if len(baseClass.__bases__) == 0:
				yield (baseClass, )
				continue

			typeStack.append(baseClass)
			iteratorStack.append(iter(baseClass.__bases__))

			while True:
				try:
					base = next(iteratorStack[-1])  # type: type
					typeStack.append(base)
					if len(base.__bases__) == 0:
						yield tuple(typeStack)
						typeStack.pop()
					else:
						iteratorStack.append(iter(base.__bases__))

				except StopIteration:
					typeStack.pop()
					iteratorStack.pop()

					if len(typeStack) == 0:
						break

	@classmethod
	def _checkForAbstractMethods(
		metacls,
		baseClasses: tuple[type],
		members: dict[str, Any]
	) -> tuple[dict[str, Callable[..., Any]], dict[str, Any]]:
		"""
		Check if the current class contains abstract methods and return them, together with the class' members.

		These abstract methods might be inherited from any base-class. If there are inherited abstract methods, check if
		they are now implemented (overridden) by the current class that's right now constructed.

		:param baseClasses: The tuple of :term:`base-classes <base-class>` the class is derived from.
		:param members:     The dictionary of members for the constructed class.
		:returns:           A 2-tuple consisting of:

		                    * A dictionary of the methods, which are still abstract: method names and methods.
		                    * The dictionary of members, including the wrappers added for methods implemented by another
		                      base-class.
		"""
		abstractMethods = {}
		# Aggregate all abstract methods from all base-classes.
		for baseClass in baseClasses:
			if hasattr(baseClass, "__abstractMethods__"):
				abstractMethods.update(baseClass.__abstractMethods__)

		# Only a member implementing an inherited abstract method needs a wrapper.
		if len(abstractMethods) > 0:
			for base in baseClasses:
				for memberName, member in base.__dict__.items():
					# A method the new class defines itself is the implementation; it must not be replaced by the one an
					# inheritance branch happens to carry (pyTooling #297).
					if memberName in members or memberName not in abstractMethods:
						continue

					function = metacls._getMarkedFunction(member)
					if (isinstance(function, FunctionType) and
						not (hasattr(function, "__abstract__") or hasattr(function, "__mustOverride__"))):
						def outer(method):
							"""
							Nested function creating a wrapper, so the abstract method of the base-class isn't modified itself.

							:param method: The inherited abstract method.
							:returns:      A wrapper forwarding to that method.
							"""
							@wraps(method)
							def inner(*args: Any, **kwargs: Any):
								"""
								Wrapper forwarding to the inherited abstract method.

								:param args:   Positional parameters passed to the method, the instance or class first, if bound.
								:param kwargs: Named parameters passed to the method.
								:returns:      Whatever the wrapped method returns.
								"""
								return method(*args, **kwargs)

							# ':func:`~functools.wraps` copies the wrapped function's '__dict__', which carries the
							# bookkeeping ExtendedType attached to it. The wrapper belongs to the class being
							# constructed, so the owner is dropped and '_findMethods' assigns the new one.
							inner.__dict__.pop("__classobj__", None)

							return inner
						# Add the wrapper as new class member. Before adding it, apply classmethod/staticmethod to it, or make it
						# the getter of a copy of the property.
						if function is member:
							members[memberName] = outer(member)
						elif isinstance(member, property):
							members[memberName] = member.getter(outer(function))
						else:
							members[memberName] = type(member)(outer(function))

		# Check if methods are marked:
		# * If so, add them to list of abstract methods
		# * If not, method is now implemented and removed from list
		for memberName, member in members.items():
			function = metacls._getMarkedFunction(member)
			if callable(function):
				if ((hasattr(function, "__abstract__") and function.__abstract__) or
						(hasattr(function, "__mustOverride__") and function.__mustOverride__)):
					abstractMethods[memberName] = member
				elif memberName in abstractMethods:
					del abstractMethods[memberName]

		return abstractMethods, members

	@staticmethod
	def _getMarkedFunction(member: Any) -> Any:
		"""
		Return the function, which carries the markers of :deco:`abstractmethod` and :deco:`mustoverride` for a member.

		A :class:`classmethod` or :class:`staticmethod` wraps the marked function, a :class:`property` (and so
		:deco:`~pyTooling.Decorators.readonly`) holds it as its getter-method.

		:param member: A member of a class.
		:returns:      The wrapped function, the getter-method, or the member itself.
		"""
		if isinstance(member, (classmethod, staticmethod)):
			return member.__func__
		elif isinstance(member, property):
			return member.fget

		return member

	@classmethod
	def _wrapInitMethodIfSlotDefaults(metacls, newClass: ExtendedType, mixin: bool) -> None:
		"""
		If slotted fields have initial values, wrap the ``__init__`` method, so it assigns them before calling it.

		A slot can't have a class attribute of the same name, so an initial value of a slotted field (``_name: str =
		"root"``) can't stay in the class body. :meth:`_computeSlots` collects these values in :attr:`__slotDefaults__`
		instead. The wrapper assigns the initial values of the whole hierarchy - of every base-class and mixin-class - to
		the new instance, then calls the class' own (or inherited) ``__init__``.

		Only the wrapper of the instance's own class assigns them; a base-class' wrapper, reached by
		``super().__init__()``, calls its ``__init__`` only. So a derived class' ``__init__`` may assign a base-class'
		field before calling ``super().__init__()``, and a base-class' initial values are assigned, even if the derived
		class' ``__init__`` doesn't call it.

		A mixin-class gets no wrapper: its fields are slots of the class it is mixed into, or entries in the instance's
		``__dict__``, if that class has no slots.

		The value is assigned, not copied: a mutable initial value is shared by all instances, as a class variable is.

		The initial values of the whole hierarchy are kept in :attr:`__allSlotDefaults__`, merged from the direct
		base-classes' mappings and this class' own :attr:`__slotDefaults__`, so a class doesn't walk its method resolution
		order.

		:param newClass: The newly created class.
		:param mixin:    If ``True``, the class is a mixin-class.
		"""
		allSlotDefaults = {}
		for baseClass in reversed(newClass.__bases__):
			allSlotDefaults.update(getattr(baseClass, "__allSlotDefaults__", {}))
		allSlotDefaults.update(newClass.__slotDefaults__)
		newClass.__allSlotDefaults__ = allSlotDefaults

		if mixin or len(allSlotDefaults) == 0:
			return

		setters = []
		for fieldName, value in allSlotDefaults.items():
			slot = getattr(newClass, fieldName, None)
			if isinstance(slot, MemberDescriptorType):
				setters.append((slot.__set__, value))
			else:
				# A mixin-class' field in a class without slots is stored in the instance's '__dict__'.
				setters.append((lambda obj, val, name=fieldName: setattr(obj, name, val), value))

		init = newClass.__init__
		if hasattr(init, "__slot_defaults_wrapper__"):
			# The wrapper inherited from a base-class: this class' wrapper assigns the base-class' initial values too.
			init = init.__wrapped__

		@wraps(init)
		def init_withDefaults(self, *args: Any, **kwargs: Any) -> None:
			"""
			Replacement ``__init__`` method, which assigns the initial values of slotted fields, then calls ``__init__``.

			:param args:   Positional parameters passed to the original ``__init__``.
			:param kwargs: Named parameters passed to the original ``__init__``.
			"""
			if self.__class__ is newClass:
				for setter, value in setters:
					setter(self, value)

			init(self, *args, **kwargs)

		# ':func:`~functools.wraps` copies the bookkeeping '_findMethods' attached to the original method.
		init_withDefaults.__dict__.pop("__classobj__", None)
		init_withDefaults.__slot_defaults_wrapper__ = True

		newClass.__init__ = init_withDefaults

	@classmethod
	def _wrapNewMethodIfSingleton(metacls, newClass, singleton: bool) -> bool:
		"""
		If a class is a singleton, wrap the ``_new__`` method, so it returns a cached object, if a first object was created.

		Only the first object creation initializes the object.

		This implementation is threadsafe.

		:param newClass:  The newly constructed class for further modifications.
		:param singleton: If ``True``, the class allows only a single instance to exist. A class derived from a singleton
		                  is a singleton, too, with an instance of its own; ``False`` doesn't switch it off.
		:returns:         ``True``, if the class is a singleton.
		"""
		if not singleton:
			singleton = getattr(newClass, "__isSingleton__", False)

		if singleton:
			oldnew = newClass.__new__
			if hasattr(oldnew, "__singleton_wrapper__"):
				oldnew = oldnew.__wrapped__

			oldinit = newClass.__init__
			if hasattr(oldinit, "__singleton_wrapper__"):
				oldinit = oldinit.__wrapped__

			@wraps(oldnew)
			def singleton_new(cls, *args: Any, **kwargs: Any):
				"""
				Replacement ``__new__`` method, which returns the singleton's one instance.

				The first call creates the object and caches it; every further call returns the cached object. The
				condition variable makes that safe when several threads instantiate the class at once.

				:param cls:    The class being instantiated.
				:param args:   Positional parameters passed to the original ``__new__``.
				:param kwargs: Named parameters passed to the original ``__new__``.
				:returns:      The singleton's instance.
				"""
				with cls.__singletonInstanceCond__:
					if cls.__singletonInstanceCache__ is None:
						obj = oldnew(cls, *args, **kwargs)
						cls.__singletonInstanceCache__ = obj
					else:
						obj = cls.__singletonInstanceCache__

				return obj

			@wraps(oldinit)
			def singleton_init(self, *args: Any, **kwargs: Any):
				"""
				Replacement ``__init__`` method, which initializes the singleton's instance exactly once.

				A further instantiation waits until the first one finished initializing, so it never sees a half-built object.

				:param args:        Positional parameters passed to the original ``__init__``.
				:param kwargs:      Named parameters passed to the original ``__init__``.
				:raises ValueError: If a further instantiation passes parameters, which would be silently ignored.
				"""
				cls = self.__class__
				cv = cls.__singletonInstanceCond__
				with cv:
					if cls.__singletonInstanceInit__:
						oldinit(self, *args, **kwargs)
						cls.__singletonInstanceInit__ = False
						cv.notify_all()
					elif args or kwargs:
						raise ValueError("A further instance of a singleton can't be reinitialized with parameters.")
					else:
						while cls.__singletonInstanceInit__:
							cv.wait()

			singleton_new.__singleton_wrapper__ = True
			singleton_init.__singleton_wrapper__ = True

			newClass.__new__ = singleton_new
			newClass.__init__ = singleton_init
			newClass.__singletonInstanceCond__ = Condition()
			newClass.__singletonInstanceInit__ = True
			newClass.__singletonInstanceCache__ = None
			return True

		return False

	@classmethod
	def _collectExpectedMembers(
		metacls,
		className: str,
		baseClasses: tuple[type, ...],
		members: dict[str, Any],
		expects: Iterable[str] | type
	) -> dict[str, str]:
		"""
		Collect the members expected by this class and by every class in its inheritance hierarchy.

		A mixin-class states what it needs from the class it is mixed into, and that expectation has to survive until a
		concrete class can satisfy it. The result maps each expected member's name to the name of the class expecting
		it, so an error message can name the origin.

		:param className:   The name of the class being constructed.
		:param baseClasses: The tuple of base-classes the class is derived from.
		:param members:     The dictionary of members for the constructed class.
		:param expects:     Names of members the class being constructed expects, or a :class:`typing.Protocol` class
		                    whose members are these names.
		:returns:           Dictionary mapping an expected member's name to the name of the class expecting it.
		:raises ValueError: If parameter 'expects' is :class:`typing.Protocol` itself, which names no members. |br|
		                    Derive a protocol class naming the expected members.
		:raises TypeError:  If parameter 'expects' is a class, but not a :class:`typing.Protocol`.
		:raises TypeError:  If parameter 'expects' is not an iterable of strings.
		:raises TypeError:  If an element of parameter 'expects' is not a string.
		"""
		if isinstance(expects, type):
			if expects is Protocol:
				ex = ValueError("Parameter 'expects' is 'typing.Protocol' itself, which names no members.")
				ex.add_note("Derive a protocol class naming the expected members.")
				raise ex
			# WORKAROUND: Python <3.13
			# elif not is_protocol(expects):
			elif not getattr(expects, "_is_protocol", False):
				ex = TypeError("Parameter 'expects' is a class, but not a 'typing.Protocol'.")
				ex.add_note(f"Got class '{getFullyQualifiedName(expects)}'.")
				raise ex

			# WORKAROUND: Python <3.13
			# expects = tuple(sorted(get_protocol_members(expects)))
			expects = tuple(sorted(_get_protocol_attrs(expects)))

		# A tuple (the default) skips the slower isinstance check against the abstract base class 'Iterable'.
		elif type(expects) is not tuple and (isinstance(expects, str) or not isinstance(expects, Iterable)):
			ex = TypeError("Parameter 'expects' is not an iterable of strings.")
			ex.add_note(f"Got type '{getFullyQualifiedName(expects)}'.")
			raise ex

		expects = tuple(expects)
		for memberName in expects:
			if not isinstance(memberName, str):
				ex = TypeError("Parameter 'expects' contains an element that is not a string.")
				ex.add_note(f"Got type '{getFullyQualifiedName(memberName)}'.")
				raise ex

		expected: dict[str, str] = {}
		for baseClass in baseClasses:
			for memberName, origin in getattr(baseClass, "__expectedMembers__", {}).items():
				expected.setdefault(memberName, origin)

		# a class recreated by '@mixin' and friends carries its own expectations in the copied members
		for memberName, origin in members.get("__expectedMembers__", {}).items():
			expected.setdefault(memberName, origin)

		for memberName in expects:
			expected.setdefault(memberName, className)

		return expected

	@classmethod
	def _computeMissingMembers(metacls, newClass: type, mixin: bool) -> tuple[str, ...]:
		"""
		Determine which of the expected members the class doesn't provide.

		A member is provided when it is reachable on the class: a method, a property, a class variable, or a field, for
		which :class:`ExtendedType` created a slot descriptor when the mixin-class joined the primary inheritance line.

		A mixin-class is never missing anything, because it can't provide what it expects from its host class.

		:param newClass: The newly constructed class.
		:param mixin:    ``True``, if the class is a mixin-class.
		:returns:        A tuple containing the names of the expected members the class doesn't provide.
		"""
		if mixin:
			return tuple()

		return tuple(memberName for memberName in newClass.__expectedMembers__ if not hasattr(newClass, memberName))

	@classmethod
	def _wrapNewMethodIfExpectationUnfulfilled(metacls, newClass) -> bool:
		"""
		If the class doesn't provide every expected member, replace the ``__new__`` method, so it raises an exception.

		The diagnosis happens here, at class construction time, but the exception is raised on instantiation - the same
		way an abstract class is handled. A class is allowed to stay incomplete as long as nothing instantiates it, so
		an intermediate class can pass an expectation on to its own subclasses.

		:param newClass: The newly constructed class for further modifications.
		:returns:        ``True``, if the class has unfulfilled expectations.
		"""
		if len(newClass.__missingMembers__) == 0:
			# skip an intermediate 'new' function if the class fulfills its expectations again
			oldnew = newClass.__new__
			if hasattr(oldnew, "__raises_unfulfilled_expectation_error__"):
				metacls._restoreNewMethod(newClass, oldnew.__wrapped__)

			return False

		oldnew = newClass.__new__
		if hasattr(oldnew, "__raises_unfulfilled_expectation_error__"):
			oldnew = oldnew.__wrapped__

		@wraps(oldnew)
		def unfulfilled_new(cls, *_, **__):
			"""
			Replacement ``__new__`` method, which rejects the instantiation of a class with unfulfilled expectations.

			:param cls:                          The class an instance was requested of.
			:raises UnfulfilledExpectationError: Always, because the class doesn't provide every expected member.
			"""
			ex = UnfulfilledExpectationError(
				f"Class '{cls.__name__}' doesn't provide every expected member.",
				incompleteClass=cls,
				missingMembers=newClass.__missingMembers__
			)
			for memberName in newClass.__missingMembers__:
				ex.add_note(f"Missing '{memberName}', expected by '{newClass.__expectedMembers__[memberName]}'.")
			raise ex

		unfulfilled_new.__raises_unfulfilled_expectation_error__ = True

		newClass.__new__ = unfulfilled_new
		return True

	@classmethod
	def _wrapMethodsWithUnfulfilledExpectations(metacls, newClass) -> tuple[str, ...]:
		"""
		Replace every method marked with :deco:`expects` whose expected members the class doesn't provide.

		The replacement raises an :exc:`UnfulfilledExpectationError` when it is called, so the class stays usable and
		only the method that can't work is rejected. A method whose expectation is fulfilled is left alone - the
		original function stays in the class, so a fulfilled expectation costs nothing per call. A replacement
		inherited from a base-class is removed again as soon as a class provides the missing members.

		Only the method the class resolves counts: an override without the marker expects nothing, even if the method it
		overrides does. Such an override may still call the overridden method with :func:`super`, which reaches the
		replacement left in a base-class: the replacement calls the original method, if the instance's class provides the
		members.

		:param newClass: The newly constructed class for further modifications.
		:returns:        A tuple containing the names of the methods that were replaced.
		"""
		# Collect every marked method reachable on this class, looking underneath a replacement from a base-class
		marked: dict[str, Callable[..., Any]] = {}
		# The last class of every MRO is 'object', whose members are never marked.
		for baseClass in reversed(newClass.__mro__[:-1]):
			for memberName, member in vars(baseClass).items():
				original = getattr(member, "__wrapped__", member)
				# A class held by a class variable carries its class-level expectations, but is no marked method.
				if not isinstance(original, type) and hasattr(original, "__expectedMembers__"):
					marked[memberName] = original

		wrapped: list[str] = []
		for memberName, original in marked.items():
			inherited = getattr(newClass, memberName)
			if not hasattr(getattr(inherited, "__wrapped__", inherited), "__expectedMembers__"):
				# an override without the marker expects nothing
				continue

			missing = tuple(name for name in original.__expectedMembers__ if not hasattr(newClass, name))
			isReplaced = hasattr(inherited, "__raises_unfulfilled_expectation_error__")

			if len(missing) == 0:
				# the class provides the members now, so the original method is reachable again
				if isReplaced:
					setattr(newClass, memberName, original)
				continue

			wrapped.append(memberName)
			if isReplaced and inherited.__missingMembers__ == missing:
				# the inherited replacement already reports exactly these members
				continue

			def unfulfilledMethodFactory(
				methodName:     str,
				method:         Callable[..., Any],
				missingMembers: tuple[str, ...]
			) -> Callable[..., Any]:
				"""
				Create the replacement for one method, binding the method and the names it is missing.

				:param methodName:     Name of the method that is replaced.
				:param method:         The original method.
				:param missingMembers: Names of the members the method needs and the class doesn't provide.
				:returns:              Replacement method raising an :exc:`UnfulfilledExpectationError`.
				"""
				@wraps(method)
				def unfulfilledMethod(self, *args, **kwargs) -> Any:
					"""
					Replacement method, which rejects a call that would fail on a missing member.

					An instance of a derived class providing the members reaches the replacement through :func:`super` from an
					override; the call is passed on to the original method then.

					:param args:                         Positional parameters passed to the original method.
					:param kwargs:                       Named parameters passed to the original method.
					:returns:                            The original method's result, if the instance's class provides every
					                                     expected member.
					:raises UnfulfilledExpectationError: If the instance's class doesn't provide every expected member.
					"""
					if all(hasattr(type(self), name) for name in missingMembers):
						return method(self, *args, **kwargs)

					message = f"Method '{type(self).__name__}.{methodName}()' expects members this class doesn't provide."
					ex = UnfulfilledExpectationError(message, incompleteClass=type(self), missingMembers=missingMembers)
					for memberName in missingMembers:
						ex.add_note(f"Missing '{memberName}'.")
					raise ex

				return unfulfilledMethod

			replacement = unfulfilledMethodFactory(memberName, original, missing)

			replacement.__raises_unfulfilled_expectation_error__ = True
			replacement.__missingMembers__ = missing

			setattr(newClass, memberName, replacement)

		return tuple(wrapped)

	@staticmethod
	def _restoreNewMethod(newClass: type, originalNew: Callable[..., Any]) -> None:
		"""
		Restore the ``__new__`` method, which a replacement raising an exception had wrapped.

		:meth:`object.__new__` can't be put back as it is: assigned to a class, it rejects every parameter of the
		instantiation. A replacement calling it with the class only is assigned instead.

		:param newClass:    The newly constructed class for further modifications.
		:param originalNew: The ``__new__`` method the replacement had wrapped.
		"""
		# WORKAROUND: __new__ checks tp_new and implements different behavior
		#  Bugreport: https://github.com/python/cpython/issues/105888
		if originalNew is object.__new__:
			@wraps(object.__new__)
			def wrapped_new(inst, *_, **__):
				"""
				Replacement ``__new__`` method for a class that can be instantiated again.

				It calls :meth:`object.__new__` with the class only, because that implementation rejects further
				parameters.

				:param inst: The class being instantiated.
				:returns:    The new instance.
				"""
				return object.__new__(inst)

			newClass.__new__ = wrapped_new
		else:
			newClass.__new__ = originalNew

	@classmethod
	def _wrapNewMethodIfAbstract(metacls, newClass) -> bool:
		"""
		If the class is marked ``__abstractClass__`` or has abstract methods, replace the ``_new__`` method, so it
		raises an exception.

		:param newClass:            The newly constructed class for further modifications.
		:returns:                   ``True``, if the class is abstract.
		:raises AbstractClassError: If the class is abstract and can't be instantiated.
		:raises ExtendedTypeError:  If a singleton wrapper was found around a method raising
		                            :exc:`AbstractClassError`, which is not handled yet.
		"""
		# Replace '__new__' by a variant to throw an error on not overridden methods
		if newClass.__abstractClass__ or len(newClass.__abstractMethods__) > 0:
			oldnew = newClass.__new__
			if hasattr(oldnew, "__raises_abstract_class_error__"):
				oldnew = oldnew.__wrapped__

			@wraps(oldnew)
			def abstract_new(cls, *_, **__):
				"""
				Replacement ``__new__`` method, which rejects the instantiation of an abstract class.

				The message names the methods to override, or says that the class needs to be derived when it was declared
				abstract without having abstract methods.

				:param cls:                 The abstract class an instance was requested of.
				:raises AbstractClassError: Always, because an abstract class can't be instantiated.
				"""
				if len(newClass.__abstractMethods__) > 0:
					methodNames = "', '".join(newClass.__abstractMethods__)
					raise AbstractClassError(
						f"Class '{cls.__name__}' is abstract. The following methods: '{methodNames}' need to be overridden in a "
						f"derived class.",
						abstractClass=cls,
						abstractMethods=newClass.__abstractMethods__
					)
				else:
					raise AbstractClassError(
						f"Class '{cls.__name__}' is abstract and needs to be derived.",
						abstractClass=cls,
						abstractMethods=()
					)

			abstract_new.__raises_abstract_class_error__ = True

			newClass.__new__ = abstract_new
			return True

		# A function or built-in method without the marker: nothing to unwrap.
		elif (isinstance(newClass.__new__, (FunctionType, BuiltinFunctionType)) and
			not hasattr(newClass.__new__, "__raises_abstract_class_error__")):
			return False

		# Handle classes which are not abstract, especially derived classes, if not abstract anymore
		else:
			# skip intermediate 'new' function if class isn't abstract anymore
			try:
				if newClass.__new__.__raises_abstract_class_error__:
					metacls._restoreNewMethod(newClass, newClass.__new__.__wrapped__)
				elif newClass.__new__.__isSingleton__:
					raise ExtendedTypeError(
						"Found a singleton wrapper around an AbstractError raising method. This case is not handled yet."
					)
			except AttributeError as ex:
				if ex.name != "__raises_abstract_class_error__":
					raise ex

			return False

	# Additional properties and methods on a class
	@readonly
	def HasClassAttributes(self) -> bool:
		"""
		Read-only property to check if the class has Attributes (:attr:`__pyattr__`).

		:returns: ``True``, if the class has Attributes.
		"""
		try:
			return len(self.__pyattr__) > 0
		except AttributeError:
			return False

	@readonly
	def HasMethodAttributes(self) -> bool:
		"""
		Read-only property to check if the class has methods with Attributes (:attr:`__methodsWithAttributes__`).

		:returns: ``True``, if the class has any method with Attributes.
		"""
		try:
			return len(self.__methodsWithAttributes__) > 0
		except AttributeError:
			return False


@export
class SlottedObject(metaclass=ExtendedType, slots=True):
	"""Classes derived from this class will store all members in ``__slots__``."""
