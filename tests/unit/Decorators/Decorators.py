# ==================================================================================================================== #
#             _____           _ _               ____                           _                                       #
#  _ __  _   |_   _|__   ___ | (_)_ __   __ _  |  _ \  ___  ___ ___  _ __ __ _| |_ ___  _ __ ___                       #
# | '_ \| | | || |/ _ \ / _ \| | | '_ \ / _` | | | | |/ _ \/ __/ _ \| '__/ _` | __/ _ \| '__/ __|                      #
# | |_) | |_| || | (_) | (_) | | | | | | (_| |_| |_| |  __/ (_| (_) | | | (_| | || (_) | |  \__ \                      #
# | .__/ \__, ||_|\___/ \___/|_|_|_| |_|\__, (_)____/ \___|\___\___/|_|  \__,_|\__\___/|_|  |___/                      #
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
Unit tests for :mod:`pyTooling.Decorators`: :deco:`~pyTooling.Decorators.export`,
:deco:`~pyTooling.Decorators.readonly`, :deco:`~pyTooling.Decorators.deprecated` and
:deco:`~pyTooling.Decorators.InheritDocString`.
"""
from inspect               import currentframe, iscoroutinefunction
from sys                   import version_info
from typing                import Any, Callable
from unittest              import skipIf
from unittest.mock         import patch
from warnings              import catch_warnings, simplefilter

from pyTooling.Decorators  import export, InheritDocString, DocStringMergeStrategy, readonly, deprecated, \
                                  Deprecation
from pyTooling.MetaClasses import ExtendedType
from pyTooling.Testing     import Testcase


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unittest <testcase module>'")
	exit(1)


__all__ = []


@export
class ExportedClass:
	pass


class NotYetExportedClass:
	pass


class NotExportedClass:
	pass


@export
def ExportedFunction():
	pass


def NotYetExportedFunction():
	pass


def NotExportedFunction():
	pass


L = lambda x: x


class Export(Testcase):
	def test_ExportedClass(self) -> None:
		self.assertIn(ExportedClass.__name__, __all__)
		self.assertNotIn(NotExportedClass.__name__, __all__)

	def test_ExportedFunction(self) -> None:
		self.assertIn(ExportedFunction.__name__, __all__)
		self.assertNotIn(NotExportedFunction.__name__, __all__)

	def test_ExportTopLevelClass(self) -> None:
		export(NotYetExportedClass)

	def test_ExportTopLevelFunction(self) -> None:
		export(NotYetExportedFunction)

	def test_ExportTopLevelLambda(self) -> None:
		with self.assertRaises(TypeError):
			export(L)

	def test_ExportLocalFunction(self) -> None:
		with self.assertRaises(TypeError):
			@export
			def F():
				pass

	def test_ExportLocalClass(self) -> None:
		with self.assertRaises(TypeError):
			@export
			class C:
				pass


class ReadOnly(Testcase):
	def test_ReadOnly(self) -> None:
		class Data:
			_data: int

			def __init__(self, data: int) -> None:
				self._data = data

			@readonly
			def length(self) -> int:
				return 2 ** self._data

		d = Data(2)
		self.assertEqual(4, d.length)
		with self.assertRaises(AttributeError):
			d.length = 5

		with self.assertRaises(AttributeError):
			del d.length

	def test_Get(self) -> None:
		"""Reading the property runs :class:`property`'s own ``__get__``; the overloads exist for type checkers only."""
		class Data:
			_data: int

			def __init__(self, data: int) -> None:
				self._data = data

			@readonly
			def length(self) -> int:
				return 2 ** self._data

		d = Data(3)

		self.assertIs(property.__get__, readonly.__get__)
		self.assertEqual(8, Data.length.__get__(d, Data))
		self.assertEqual(8, Data.length.__get__(d))
		self.assertIs(Data.__dict__["length"], Data.length.__get__(None, Data))

	def test_Setter(self) -> None:
		"""Attaching a setter to a read-only property is rejected while the class body is executed."""
		with self.assertRaises(AttributeError) as context:
			class Data:
				_data: int

				def __init__(self, data: int) -> None:
					self._data = data

				@readonly
				def length(self) -> int:
					return 2 ** self._data

				@length.setter
				def length(self, value):
					self._data = value

		self.assertIn("Property 'length' is read-only, so it can't have a setter.", str(context.exception))

	def test_Deleter(self) -> None:
		"""Attaching a deleter to a read-only property is rejected while the class body is executed."""
		with self.assertRaises(AttributeError) as context:
			class Data:
				_data: int

				def __init__(self, data: int) -> None:
					self._data = data

				@readonly
				def length(self) -> int:
					return 2 ** self._data

				@length.deleter
				def length(self):
					del self._data

		self.assertIn("Property 'length' is read-only, so it can't have a deleter.", str(context.exception))

	def test_ReadOnlyPropertyType(self) -> None:
		class Data:
			_data: int

			@readonly
			def length(self) -> int:
				"""Doc-string of the getter."""
				return 2 ** self._data

		self.assertIsInstance(Data.length, readonly)
		self.assertIsInstance(Data.length, property)
		self.assertEqual("Doc-string of the getter.", Data.length.__doc__)



	def test_Getter(self) -> None:
		"""A derived class can replace the getter, and the result is still a read-only property."""
		class Data:
			_data: int

			def __init__(self, data: int) -> None:
				self._data = data

			@readonly
			def length(self) -> int:
				"""Doc-string of the base getter."""
				return 2 ** self._data

		class DerivedData(Data):
			@Data.length.getter
			def length(self) -> int:
				"""Doc-string of the derived getter."""
				return 3 ** self._data

		self.assertIsInstance(DerivedData.length, readonly)
		self.assertEqual("Doc-string of the derived getter.", DerivedData.length.__doc__)
		self.assertEqual(9, DerivedData(2).length)
		self.assertEqual(4, Data(2).length)

	def test_GetterKeepsRejectingASetter(self) -> None:
		"""The property derived by 'getter' is read-only as well."""
		class Data:
			_data: int

			@readonly
			def length(self) -> int:
				return 2 ** self._data

		derived = Data.length.getter(lambda self: 0)

		with self.assertRaises(AttributeError):
			derived.setter(lambda self, value: None)

		with self.assertRaises(AttributeError):
			derived.deleter(lambda self: None)

class InheritDocStrings(Testcase):
	def test_Class_Copy(self) -> None:
		class Class1:
			"""Class1"""

		@InheritDocString(Class1)
		class Class2(Class1):
			pass

		self.assertEqual("Class1", Class1.__doc__)
		self.assertEqual(Class1.__doc__, Class2.__doc__)

	def test_Class_BaseLastIsTheDefault(self) -> None:
		class Class1:
			"""Class1"""

		@InheritDocString(Class1)
		class Class2(Class1):
			"""Class2"""

		self.assertEqual("Class1", Class1.__doc__)
		self.assertEqual("Class2\n\nClass1", Class2.__doc__)

	def test_Class_Fallback(self) -> None:
		class Class1:
			pass

		@InheritDocString(Class1)
		class Class2(Class1):
			"""Class2"""

		self.assertIsNone(Class1.__doc__)
		self.assertEqual("Class2", Class2.__doc__)

	def test_Class_BaseFirst(self) -> None:
		class Class1:
			"""Class1"""

		@InheritDocString(Class1, DocStringMergeStrategy.BaseFirst)
		class Class2(Class1):
			"""Class2"""

		self.assertEqual("Class1\n\nClass2", Class2.__doc__)

	def test_Class_MergeAffixes(self) -> None:
		class Class1:
			"""Class1"""

		@InheritDocString(Class1, DocStringMergeStrategy.BaseFirst, prefix="<", interfix="|", postfix=">")
		class Class2(Class1):
			"""Class2"""

		self.assertEqual("<Class1|Class2>", Class2.__doc__)

	def test_Class_MergeAffixesWithoutBaseDocString(self) -> None:
		class Class1:
			pass

		@InheritDocString(Class1, DocStringMergeStrategy.BaseFirst, prefix="<", interfix="|", postfix=">")
		class Class2(Class1):
			"""Class2"""

		self.assertEqual("<Class2>", Class2.__doc__)

	def test_Class_MergeAffixesWithoutDerivedDocString(self) -> None:
		class Class1:
			"""Class1"""

		@InheritDocString(Class1, DocStringMergeStrategy.BaseFirst, prefix="<", interfix="|", postfix=">")
		class Class2(Class1):
			pass

		self.assertEqual("<Class1>", Class2.__doc__)

	def test_Class_MergeWithoutAnyDocString(self) -> None:
		class Class1:
			pass

		@InheritDocString(Class1, prefix="<", postfix=">")
		class Class2(Class1):
			pass

		self.assertIsNone(Class2.__doc__)

	def test_Class_MergeDedentsBothDocStrings(self) -> None:
		"""Both parts are dedented, even if they were indented differently (tabs vs. spaces)."""
		class Class1:
			pass

		class Class2(Class1):
			pass

		# Python 3.13+ strips a doc-string's indentation at compile time, so assign the raw form explicitly.
		Class1.__doc__ = "\n\tLine 1.\n\n\tLine 2.\n\t"
		Class2.__doc__ = "\n    Line 3.\n\n    Line 4.\n    "

		InheritDocString(Class1, DocStringMergeStrategy.BaseFirst)(Class2)

		self.assertEqual("Line 1.\n\nLine 2.\n\nLine 3.\n\nLine 4.", Class2.__doc__)

	def test_Method(self) -> None:
		class Class1:
			def method(self):
				"""Method's doc-string."""

		class Class2(Class1):
			@InheritDocString(Class1)
			def method(self):
				pass

		self.assertEqual(Class1.method.__doc__, Class2.method.__doc__)

	def test_Method_Merge(self) -> None:
		class Class1:
			def method(self):
				"""Base method's doc-string."""

		class Class2(Class1):
			@InheritDocString(Class1)
			def method(self):
				"""Derived method's doc-string."""

		self.assertEqual("Derived method's doc-string.\n\nBase method's doc-string.", Class2.method.__doc__)


class MergeStrategies(Testcase):
	"""Every strategy, on a base and a derived doc-string that both have a summary and a body."""

	class Base:
		def method(self) -> None:
			"""
			Base summary.

			Base body.
			"""

	def _Derived(self, strategy: DocStringMergeStrategy) -> str:
		class Derived(MergeStrategies.Base):
			@InheritDocString(MergeStrategies.Base, strategy)
			def method(self) -> None:
				"""
				Derived summary.

				Derived body.
				"""

		return Derived.method.__doc__

	def test_SummaryOnly(self) -> None:
		expected = "Base summary.\n\nDerived summary.\n\nDerived body."
		self.assertEqual(expected, self._Derived(DocStringMergeStrategy.SummaryOnly))

	def test_BaseLast(self) -> None:
		expected = "Derived summary.\n\nDerived body.\n\nBase summary.\n\nBase body."
		self.assertEqual(expected, self._Derived(DocStringMergeStrategy.BaseLast))

	def test_BaseLastWithoutSummary(self) -> None:
		expected = "Derived summary.\n\nDerived body.\n\nBase body."
		self.assertEqual(expected, self._Derived(DocStringMergeStrategy.BaseLastWithoutSummary))

	def test_BaseFirst(self) -> None:
		expected = "Base summary.\n\nBase body.\n\nDerived summary.\n\nDerived body."
		self.assertEqual(expected, self._Derived(DocStringMergeStrategy.BaseFirst))

	def test_BaseInBetweenWithoutSummary(self) -> None:
		expected = "Derived summary.\n\nBase body.\n\nDerived body."
		self.assertEqual(expected, self._Derived(DocStringMergeStrategy.BaseInBetweenWithoutSummary))


class InheritSummaryOnly(Testcase):
	"""'SummaryOnly' takes the base doc-string's first paragraph and leaves its field list behind."""

	class Base:
		def method(self) -> None:
			"""
			Summary line of the base.

			:param value: A parameter the derived method does not have.
			:returns:     Something.
			"""

	def test_TheDerivedFieldListIsKept(self) -> None:
		class Derived(self.Base):
			@InheritDocString(InheritSummaryOnly.Base, DocStringMergeStrategy.SummaryOnly)
			def method(self, caseNode) -> None:
				""":param caseNode: The node this variant takes first."""

		expected = "Summary line of the base.\n\n:param caseNode: The node this variant takes first."
		self.assertEqual(expected, Derived.method.__doc__)

	def test_ASingleParagraphBaseIsUsedInFull(self) -> None:
		class SingleParagraph:
			def method(self) -> None:
				"""Only a summary."""

		class Derived(SingleParagraph):
			@InheritDocString(SingleParagraph, DocStringMergeStrategy.SummaryOnly)
			def method(self) -> None:
				"""Kept underneath."""

		self.assertEqual("Only a summary.\n\nKept underneath.", Derived.method.__doc__)

	def test_ADerivedWithoutADocStringGetsTheSummary(self) -> None:
		class Derived(self.Base):
			@InheritDocString(InheritSummaryOnly.Base, DocStringMergeStrategy.SummaryOnly)
			def method(self) -> None:
				pass

		self.assertEqual("Summary line of the base.", Derived.method.__doc__)

	def test_TheWholeBaseIsUsedByDefault(self) -> None:
		class Derived(self.Base):
			@InheritDocString(InheritSummaryOnly.Base)
			def method(self, caseNode) -> None:
				""":param caseNode: The node this variant takes first."""

		self.assertIn(":param value:", Derived.method.__doc__)


class Deprecated(Testcase):
	def test_Function(self) -> None:
		@deprecated("Function 'function' is deprecated.")
		def function(value: int) -> int:
			"""Doubles the value."""
			return 2 * value

		with self.assertWarns(DeprecationWarning) as context:
			line =   currentframe().f_lineno + 1
			result = function(2)

		self.assertEqual(4, result)
		self.assertEqual("Function 'function' is deprecated.", str(context.warning))
		self.assertEqual(__file__, context.filename)
		self.assertEqual(line, context.lineno)
		self.assertEqual("function", function.__name__)
		self.assertEqual("Doubles the value.", function.__doc__)
		self.assertEqual("Function 'function' is deprecated.", function.__deprecated__)
		self.assertEqual("Function 'function' is deprecated.", function.__wrapped__.__deprecated__)

	def test_Method(self) -> None:
		class Data:
			@deprecated("Method 'Data.Method' is deprecated.")
			def Method(self, value: int) -> int:
				return 2 * value

		data = Data()
		with self.assertWarns(DeprecationWarning) as context:
			line =   currentframe().f_lineno + 1
			result = data.Method(3)

		self.assertEqual(6, result)
		self.assertEqual("Method 'Data.Method' is deprecated.", str(context.warning))
		self.assertEqual(__file__, context.filename)
		self.assertEqual(line, context.lineno)
		self.assertEqual("Method 'Data.Method' is deprecated.", Data.Method.__deprecated__)

	def test_ClassMethod(self) -> None:
		class Data:
			@classmethod
			@deprecated("Method 'Data.Create' is deprecated.")
			def Create(cls) -> "Data":
				return cls()

		with self.assertWarns(DeprecationWarning) as context:
			line =   currentframe().f_lineno + 1
			result = Data.Create()

		self.assertIsInstance(result, Data)
		self.assertEqual("Method 'Data.Create' is deprecated.", str(context.warning))
		self.assertEqual(line, context.lineno)

	def test_ReadOnlyProperty(self) -> None:
		class Data:
			@readonly
			@deprecated("Property 'Data.Size' is deprecated.")
			def Size(self) -> int:
				"""Read-only property to return the size."""
				return 2

		data = Data()
		with self.assertWarns(DeprecationWarning) as context:
			line =   currentframe().f_lineno + 1
			result = data.Size

		self.assertEqual(2, result)
		self.assertEqual("Property 'Data.Size' is deprecated.", str(context.warning))
		self.assertEqual(__file__, context.filename)
		self.assertEqual(line, context.lineno)
		self.assertIsInstance(Data.Size, readonly)
		self.assertEqual("Read-only property to return the size.", Data.Size.__doc__)
		self.assertEqual("Property 'Data.Size' is deprecated.", Data.Size.fget.__deprecated__)

	def test_PropertySetter(self) -> None:
		class Data:
			_size: int

			def __init__(self) -> None:
				self._size = 2

			@property
			def Size(self) -> int:
				return self._size

			@Size.setter
			@deprecated("Assigning property 'Data.Size' is deprecated.")
			def Size(self, value: int) -> None:
				self._size = value

		data = Data()
		with catch_warnings(record=True) as warnings:
			simplefilter("always")
			result = data.Size

		self.assertEqual(2, result)
		self.assertEqual(0, len(warnings))

		with self.assertWarns(DeprecationWarning) as context:
			line =      currentframe().f_lineno + 1
			data.Size = 3

		self.assertEqual(3, data.Size)
		self.assertEqual("Assigning property 'Data.Size' is deprecated.", str(context.warning))
		self.assertEqual(line, context.lineno)

	def test_Class(self) -> None:
		@deprecated("Class 'Data' is deprecated.")
		class Data:
			_value: int

			def __init__(self, value: int) -> None:
				self._value = value

		with self.assertWarns(DeprecationWarning) as context:
			line = currentframe().f_lineno + 1
			data = Data(5)

		self.assertEqual(5, data._value)
		self.assertEqual("Class 'Data' is deprecated.", str(context.warning))
		self.assertEqual(__file__, context.filename)
		self.assertEqual(line, context.lineno)
		self.assertEqual("Class 'Data' is deprecated.", Data.__deprecated__)

	def test_Class_Derived(self) -> None:
		"""Deriving from a deprecated class warns; instantiating the derived class doesn't."""
		@deprecated("Class 'Data' is deprecated.")
		class Data:
			pass

		with self.assertWarns(DeprecationWarning) as context:
			line = currentframe().f_lineno + 1
			class Derived(Data):
				pass

		self.assertEqual("Class 'Data' is deprecated.", str(context.warning))
		self.assertEqual(__file__, context.filename)
		self.assertEqual(line, context.lineno)

		with catch_warnings(record=True) as warnings:
			simplefilter("always")
			Derived()

		self.assertEqual(0, len(warnings))

	def test_Class_InitSubclass(self) -> None:
		"""A deprecated class' own ``__init_subclass__`` still receives the class keywords."""
		@deprecated("Class 'Base' is deprecated.")
		class Base:
			_kind: str

			def __init_subclass__(cls, kind: str = "none", **kwargs) -> None:
				super().__init_subclass__(**kwargs)
				cls._kind = kind

		with self.assertWarns(DeprecationWarning):
			class Derived(Base, kind="special"):
				pass

		self.assertEqual("special", Derived._kind)

	def test_Class_NoArguments(self) -> None:
		"""A class taking no parameters still rejects them."""
		@deprecated("Class 'Data' is deprecated.")
		class Data:
			pass

		with self.assertWarns(DeprecationWarning):
			Data()

		with self.assertWarns(DeprecationWarning), self.assertRaises(TypeError) as context:
			Data(1)

		self.assertEqual("Data() takes no arguments", str(context.exception))

	def test_Class_ExtendedType(self) -> None:
		@deprecated("Class 'Data' is deprecated.")
		class Data(metaclass=ExtendedType, slots=True):
			_value: int

			def __init__(self, value: int) -> None:
				self._value = value

		with self.assertWarns(DeprecationWarning) as context:
			line = currentframe().f_lineno + 1
			data = Data(5)

		self.assertEqual(5, data._value)
		self.assertEqual(line, context.lineno)
		self.assertEqual("Class 'Data' is deprecated.", Data.__deprecated__)

		with self.assertWarns(DeprecationWarning):
			class Derived(Data):
				pass

		self.assertEqual(7, Derived(7)._value)

	def test_StackLevel(self) -> None:
		"""Stack level 2 attributes the warning to the caller of the function using the deprecated entity."""
		@deprecated("Function 'function' is deprecated.", stacklevel=2)
		def function() -> int:
			return 1

		def user() -> int:
			return function()

		with self.assertWarns(DeprecationWarning) as context:
			line =   currentframe().f_lineno + 1
			result = user()

		self.assertEqual(1, result)
		self.assertEqual(line, context.lineno)

	def test_Category(self) -> None:
		@deprecated("Function 'function' is deprecated.", category=FutureWarning)
		def function() -> int:
			return 1

		with self.assertWarns(FutureWarning) as context:
			function()

		self.assertIs(FutureWarning, type(context.warning))

	def test_CategoryNone(self) -> None:
		"""Without a category, only ``__deprecated__`` is set: the entity isn't replaced and emits no warning."""
		def original() -> int:
			return 1

		function = deprecated("Function 'function' is deprecated.", category=None)(original)

		with catch_warnings(record=True) as warnings:
			simplefilter("always")
			result = function()

		self.assertEqual(1, result)
		self.assertEqual(0, len(warnings))
		self.assertIs(original, function)
		self.assertEqual("Function 'function' is deprecated.", function.__deprecated__)

	def test_Coroutine(self) -> None:
		@deprecated("Coroutine 'function' is deprecated.")
		async def function() -> int:
			return 1

		if version_info >= (3, 12):
			self.assertTrue(iscoroutinefunction(function))

		with self.assertWarns(DeprecationWarning):
			coroutine = function()

		with self.assertRaises(StopIteration) as context:
			coroutine.send(None)

		self.assertEqual(1, context.exception.value)

	def test_Coroutine_Python311(self) -> None:
		"""Python 3.11 has no :func:`inspect.markcoroutinefunction`: the replacement is a plain function there."""
		with patch("pyTooling.Decorators.version_info", (3, 11, 0)):
			@deprecated("Coroutine 'function' is deprecated.")
			async def function() -> int:
				return 1

		self.assertFalse(iscoroutinefunction(function))

		with self.assertWarns(DeprecationWarning):
			coroutine = function()

		with self.assertRaises(StopIteration) as context:
			coroutine.send(None)

		self.assertEqual(1, context.exception.value)

	@skipIf(version_info < (3, 13), "'warnings.deprecated' needs Python 3.13.")
	def test_DefaultCategory(self) -> None:
		"""The warning is a 'Deprecation', pyTooling's root class of deprecations, which is a 'DeprecationWarning'."""
		@deprecated("Function 'function' is deprecated.")
		def function() -> int:
			return 1

		with self.assertWarns(Deprecation) as context:
			function()

		self.assertIs(Deprecation, type(context.warning))
		self.assertTrue(issubclass(Deprecation, DeprecationWarning))

	def test_SameAsWarningsDeprecated(self) -> None:
		"""pyTooling's decorator emits the same warnings as the one of the standard library."""
		from warnings import deprecated as stdlibDeprecated

		def useDeprecatedEntities(decorator: Callable[[str], Callable[[Any], Any]]) -> list[tuple[type, str, str, int]]:
			"""Nested function declaring and using a deprecated function, property and class, returning the warnings."""
			@decorator("Function 'function' is deprecated.")
			def function() -> int:
				return 1

			class Data:
				@readonly
				@decorator("Property 'Data.Size' is deprecated.")
				def Size(self) -> int:
					return 2

			@decorator("Class 'Base' is deprecated.")
			class Base:
				pass

			with catch_warnings(record=True) as warnings:
				simplefilter("always")
				function()
				Data().Size
				Base()

				class Derived(Base):
					pass

				Derived()

			return [(type(w.message), str(w.message), w.filename, w.lineno) for w in warnings]

		expected = useDeprecatedEntities(lambda message: stdlibDeprecated(message, category=Deprecation))
		actual =   useDeprecatedEntities(deprecated)

		self.assertEqual(4, len(actual))
		self.assertListEqual(expected, actual)

	def test_Message_None(self) -> None:
		with self.assertRaises(ValueError) as context:
			deprecated(None)

		self.assertEqual("Parameter 'message' is None.", str(context.exception))

	def test_Message_Type(self) -> None:
		with self.assertRaises(TypeError) as context:
			deprecated(42)

		self.assertEqual("Parameter 'message' is not of type 'str'.", str(context.exception))
		self.assertListEqual(["Got type 'int'."], context.exception.__notes__)

	def test_Message_Empty(self) -> None:
		with self.assertRaises(ValueError) as context:
			deprecated("")

		self.assertEqual("Parameter 'message' is empty.", str(context.exception))

	def test_Category_Type(self) -> None:
		with self.assertRaises(TypeError) as context:
			deprecated("Function 'function' is deprecated.", category="DeprecationWarning")

		self.assertEqual("Parameter 'category' is not a subclass of 'Warning'.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)

	def test_Category_NoWarning(self) -> None:
		with self.assertRaises(TypeError) as context:
			deprecated("Function 'function' is deprecated.", category=int)

		self.assertEqual("Parameter 'category' is not a subclass of 'Warning'.", str(context.exception))
		self.assertListEqual(["Got type 'int'."], context.exception.__notes__)

	def test_StackLevel_None(self) -> None:
		with self.assertRaises(ValueError) as context:
			deprecated("Function 'function' is deprecated.", stacklevel=None)

		self.assertEqual("Parameter 'stacklevel' is None.", str(context.exception))

	def test_StackLevel_Type(self) -> None:
		with self.assertRaises(TypeError) as context:
			deprecated("Function 'function' is deprecated.", stacklevel=1.0)

		self.assertEqual("Parameter 'stacklevel' is not of type 'int'.", str(context.exception))
		self.assertListEqual(["Got type 'float'."], context.exception.__notes__)

	def test_StackLevel_Range(self) -> None:
		with self.assertRaises(ValueError) as context:
			deprecated("Function 'function' is deprecated.", stacklevel=0)

		self.assertEqual("Parameter 'stacklevel' is less than 1.", str(context.exception))
		self.assertListEqual(["Got value '0'."], context.exception.__notes__)

	def test_Entity_Type(self) -> None:
		"""A property can't be deprecated as a whole: the getter-method below it is."""
		decorator = deprecated("Property 'Data.Size' is deprecated.")

		with self.assertRaises(TypeError) as context:
			decorator(property(lambda self: 2))

		self.assertEqual("Parameter 'entity' is neither a class nor callable.", str(context.exception))
		self.assertListEqual(
			[
				"Got type 'property'.",
				"Apply '@deprecated' to the getter-method below '@property' or '@readonly'."
			],
			context.exception.__notes__
		)
