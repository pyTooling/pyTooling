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
#                                                                                                                      #
# License:                                                                                                             #
# ==================================================================================================================== #
# Copyright 2026-2026 Patrick Lehmann - Bötzingen, Germany                                                             #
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
"""
Unit tests for the ``expects`` class keyword argument of :class:`pyTooling.MetaClasses.ExtendedType`.

An expectation is declared in one of two places: a class lists the members it needs from whichever class it is mixed
into (``expects=``), or a single method lists what it needs from its class (:deco:`expects`). The first rejects
instantiation, the second rejects that one call.
"""
from typing                import ClassVar, Protocol

from pyTooling.Common      import getFullyQualifiedName
from pyTooling.MetaClasses import AbstractClassError, ExtendedType, UnfulfilledExpectationError, abstractclass, \
                                  abstractmethod, expects, mixin
from pyTooling.Testing     import Testcase

if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unittest <testcase module>'")
	exit(1)


class Host(metaclass=ExtendedType, slots=True):
	"""A host class providing both members the mixin below expects."""

	_counter: int

	def __init__(self) -> None:
		"""Initializes the counter the mixin reports."""
		self._counter = 0

	def Write(self, message: str) -> bool:
		return True


class HalfHost(metaclass=ExtendedType, slots=True):
	"""A host class providing only one of the two expected members."""

	_counter: int


class Mixin(metaclass=ExtendedType, mixin=True, expects=("_counter", "Write")):
	"""A mixin-class expecting a field and a method from its host class."""

	def Report(self) -> bool:
		return self.Write(f"{self._counter}")


class ExpectedMembers(Testcase):
	"""A mixin-class' expectations are collected at class construction time and checked on instantiation."""

	def test_AMixinIsNeverMissingAnything(self) -> None:
		"""A mixin-class can't provide what it expects from its host class, so it is never incomplete."""

		self.assertEqual({"_counter": "Mixin", "Write": "Mixin"}, Mixin.__expectedMembers__)
		self.assertEqual(tuple(), Mixin.__missingMembers__)

	def test_FulfilledExpectation(self) -> None:
		class Application(Host, Mixin):
			pass

		self.assertEqual({"_counter": "Mixin", "Write": "Mixin"}, Application.__expectedMembers__)
		self.assertEqual(tuple(), Application.__missingMembers__)
		self.assertTrue(Application().Report())

	def test_MissingMethod(self) -> None:
		class Application(HalfHost, Mixin):
			pass

		self.assertEqual(("Write", ), Application.__missingMembers__)
		with self.assertRaises(UnfulfilledExpectationError) as exceptionCapture:
			Application()

		self.assertEqual("Class 'Application' doesn't provide every expected member.", str(exceptionCapture.exception))
		self.assertIn("Missing 'Write', expected by 'Mixin'.", exceptionCapture.exception.__notes__)
		self.assertIs(Application, exceptionCapture.exception.IncompleteClass)
		self.assertEqual(("Write", ), exceptionCapture.exception.MissingMembers)

	def test_MessageOnly(self) -> None:
		"""The class and the member names are required: raising the exception with a message only is a 'TypeError'."""
		with self.assertRaises(TypeError) as exceptionCapture:
			raise UnfulfilledExpectationError("Unfulfilled expectation.")

		self.assertIn("'incompleteClass'", str(exceptionCapture.exception))
		self.assertIn("'missingMembers'", str(exceptionCapture.exception))

	def test_MissingField(self) -> None:
		class NoCounter(metaclass=ExtendedType, slots=True):
			def Write(self, message: str) -> bool:
				return True

		class Application(NoCounter, Mixin):
			pass

		with self.assertRaises(UnfulfilledExpectationError) as exceptionCapture:
			Application()

		self.assertIn("Missing '_counter', expected by 'Mixin'.", exceptionCapture.exception.__notes__)

	def test_EveryMissingMemberIsReported(self) -> None:
		class Empty(metaclass=ExtendedType, slots=True):
			pass

		class Application(Empty, Mixin):
			pass

		self.assertEqual(("_counter", "Write"), Application.__missingMembers__)
		with self.assertRaises(UnfulfilledExpectationError) as exceptionCapture:
			Application()

		notes = exceptionCapture.exception.__notes__
		self.assertIn("Missing '_counter', expected by 'Mixin'.", notes)
		self.assertIn("Missing 'Write', expected by 'Mixin'.", notes)

	def test_NoExpectationIsAlwaysFulfilled(self) -> None:
		class Plain(metaclass=ExtendedType, slots=True):
			pass

		self.assertEqual({}, Plain.__expectedMembers__)
		self.assertEqual(tuple(), Plain.__missingMembers__)


class WriterProtocol(Protocol):
	"""A protocol naming a field, a property and a method."""

	_counter: int

	@property
	def Width(self) -> int:
		...

	def Write(self, message: str) -> bool:
		...


class NoteWriterProtocol(WriterProtocol, Protocol):
	"""A protocol extending another protocol by one method."""

	def WriteNote(self, message: str) -> bool:
		...


class ExpectsParameter(Testcase):
	"""
	The ``expects`` class keyword argument accepts any iterable of strings, except a string itself, or a
	:class:`typing.Protocol` class.
	"""

	def test_Expects_Tuple(self) -> None:
		class Expecting(metaclass=ExtendedType, mixin=True, expects=("Write",)):
			pass

		self.assertDictEqual({"Write": "Expecting"}, Expecting.__expectedMembers__)

	def test_Expects_List(self) -> None:
		class Expecting(metaclass=ExtendedType, mixin=True, expects=["Write"]):
			pass

		self.assertDictEqual({"Write": "Expecting"}, Expecting.__expectedMembers__)

	def test_Expects_Generator(self) -> None:
		class Expecting(metaclass=ExtendedType, mixin=True, expects=(name for name in ("Write",))):
			pass

		self.assertDictEqual({"Write": "Expecting"}, Expecting.__expectedMembers__)

	def test_Expects_String(self) -> None:
		with self.assertRaises(TypeError) as context:
			class Expecting(metaclass=ExtendedType, mixin=True, expects="Write"):
				pass

		self.assertEqual("Parameter 'expects' is not an iterable of strings.", str(context.exception))
		self.assertListEqual(["Got type 'str'."], context.exception.__notes__)

	def test_Expects_NotIterable(self) -> None:
		with self.assertRaises(TypeError) as context:
			class Expecting(metaclass=ExtendedType, mixin=True, expects=5):
				pass

		self.assertEqual("Parameter 'expects' is not an iterable of strings.", str(context.exception))
		self.assertListEqual(["Got type 'int'."], context.exception.__notes__)

	def test_Expects_TupleWithNonString(self) -> None:
		with self.assertRaises(TypeError) as context:
			class Expecting(metaclass=ExtendedType, mixin=True, expects=("Write", 5)):
				pass

		self.assertEqual("Parameter 'expects' contains an element that is not a string.", str(context.exception))
		self.assertListEqual(["Got type 'int'."], context.exception.__notes__)

	def test_Expects_Protocol(self) -> None:
		class Expecting(metaclass=ExtendedType, mixin=True, expects=WriterProtocol):
			pass

		expected = {
			"Width":    "Expecting",
			"Write":    "Expecting",
			"_counter": "Expecting"
		}
		self.assertDictEqual(expected, Expecting.__expectedMembers__)

	def test_Expects_Protocol_Derived(self) -> None:
		class Expecting(metaclass=ExtendedType, mixin=True, expects=NoteWriterProtocol):
			pass

		self.assertSetEqual({"Width", "Write", "WriteNote", "_counter"}, set(Expecting.__expectedMembers__))

	def test_Expects_Protocol_Fulfilled(self) -> None:
		class Expecting(metaclass=ExtendedType, mixin=True, expects=WriterProtocol):
			pass

		class Combined(Host, Expecting):
			@property
			def Width(self) -> int:
				return 80

		self.assertTupleEqual((), Combined.__missingMembers__)
		Combined()

	def test_Expects_Protocol_Unfulfilled(self) -> None:
		class Expecting(metaclass=ExtendedType, mixin=True, expects=WriterProtocol):
			pass

		class Combined(Host, Expecting):
			pass

		self.assertTupleEqual(("Width",), Combined.__missingMembers__)
		with self.assertRaises(UnfulfilledExpectationError):
			Combined()

	def test_Expects_PlainProtocol(self) -> None:
		with self.assertRaises(ValueError) as context:
			class Expecting(metaclass=ExtendedType, mixin=True, expects=Protocol):
				pass

		self.assertEqual("Parameter 'expects' is 'typing.Protocol' itself, which names no members.", str(context.exception))
		self.assertListEqual(["Derive a protocol class naming the expected members."], context.exception.__notes__)

	def test_Expects_Class(self) -> None:
		class Writer:
			def Write(self, message: str) -> bool:
				return True

		with self.assertRaises(TypeError) as context:
			class Expecting(metaclass=ExtendedType, mixin=True, expects=Writer):
				pass

		self.assertEqual("Parameter 'expects' is a class, but not a 'typing.Protocol'.", str(context.exception))
		self.assertListEqual([f"Got class '{getFullyQualifiedName(Writer)}'."], context.exception.__notes__)

	def test_Expects_ProtocolImplementation(self) -> None:
		class Writer(WriterProtocol):
			pass

		with self.assertRaises(TypeError) as context:
			class Expecting(metaclass=ExtendedType, mixin=True, expects=Writer):
				pass

		self.assertEqual("Parameter 'expects' is a class, but not a 'typing.Protocol'.", str(context.exception))


class AbstractClasses(Testcase):
	"""An abstract class is allowed to stay incomplete, and abstractness wins over an unfulfilled expectation."""

	def test_AbstractClassReportsAbstractness(self) -> None:
		@abstractclass
		class Application(HalfHost, Mixin):
			pass

		self.assertTrue(Application.__isAbstract__)
		self.assertEqual(("Write", ), Application.__missingMembers__)
		with self.assertRaises(AbstractClassError):
			Application()

	def test_ClassWithAnAbstractMethodFulfillsTheExpectation(self) -> None:
		"""An abstract method is a member, so it satisfies the expectation - and abstractness rejects instantiation."""

		class Intermediate(HalfHost, Mixin):
			@abstractmethod
			def Write(self, message: str) -> bool:
				...

		self.assertTrue(Intermediate.__isAbstract__)
		self.assertEqual(tuple(), Intermediate.__missingMembers__)

	def test_TheDerivedClassIsCheckedAgain(self) -> None:
		@abstractclass
		class Intermediate(HalfHost, Mixin):
			pass

		class Application(Intermediate):
			pass

		with self.assertRaises(UnfulfilledExpectationError) as exceptionCapture:
			Application()

		self.assertIn("Missing 'Write', expected by 'Mixin'.", exceptionCapture.exception.__notes__)

	def test_ASubclassThatFulfillsItIsInstantiable(self) -> None:
		class Incomplete(HalfHost, Mixin):
			pass

		class Application(Incomplete):
			def Write(self, message: str) -> bool:
				return True

		self.assertEqual(tuple(), Application.__missingMembers__)
		self.assertIsInstance(Application(), Application)


class Counter(metaclass=ExtendedType, slots=True):
	"""A host class taking the counter as a constructor parameter, but providing no ``Write`` method."""

	_counter: int

	def __init__(self, counter: int) -> None:
		"""Initializes the counter the mixin reports."""
		self._counter = counter


class Instantiation(Testcase):
	"""A class fulfilling an inherited expectation again is instantiated like a class that never missed a member."""

	def test_Parameters(self) -> None:
		class Incomplete(Counter, Mixin):
			pass

		class Application(Incomplete):
			def Write(self, message: str) -> bool:
				return message == "5"

		application = Application(5)

		self.assertEqual(5, application._counter)
		self.assertTrue(application.Report())

	def test_Parameters_Keyword(self) -> None:
		class Incomplete(Counter, Mixin):
			pass

		class Application(Incomplete):
			def Write(self, message: str) -> bool:
				return True

		self.assertEqual(5, Application(counter=5)._counter)

	def test_Parameters_Derived(self) -> None:
		class Incomplete(Counter, Mixin):
			pass

		class Application(Incomplete):
			def Write(self, message: str) -> bool:
				return True

		class Derived(Application):
			pass

		self.assertEqual(7, Derived(7)._counter)

	def test_Parameters_AfterAbstract(self) -> None:
		"""An abstract class between the incomplete and the fulfilling class."""

		class Incomplete(Counter, Mixin):
			pass

		class Abstract(Incomplete):
			@abstractmethod
			def Write(self, message: str) -> bool:
				...

		class Application(Abstract):
			def Write(self, message: str) -> bool:
				return True

		self.assertEqual(3, Application(3)._counter)

	def test_NoParameters(self) -> None:
		class Incomplete(HalfHost, Mixin):
			pass

		class Application(Incomplete):
			def Write(self, message: str) -> bool:
				return True

		class Derived(Application):
			pass

		self.assertIsInstance(Application(), Application)
		self.assertIsInstance(Derived(), Derived)

	def test_Unfulfilled(self) -> None:
		"""The incomplete class still rejects instantiation, after a subclass fulfilled the expectation."""

		class Incomplete(Counter, Mixin):
			pass

		class Application(Incomplete):
			def Write(self, message: str) -> bool:
				return True

		with self.assertRaises(UnfulfilledExpectationError) as exceptionCapture:
			Incomplete(5)

		self.assertEqual("Class 'Incomplete' doesn't provide every expected member.", str(exceptionCapture.exception))
		self.assertIn("Missing 'Write', expected by 'Mixin'.", exceptionCapture.exception.__notes__)


class Inheritance(Testcase):
	"""An expectation survives until a class can satisfy it."""

	def test_ExpectationIsInherited(self) -> None:
		class DerivedMixin(Mixin, mixin=True):
			pass

		self.assertEqual({"_counter": "Mixin", "Write": "Mixin"}, DerivedMixin.__expectedMembers__)

		class Application(Host, DerivedMixin):
			pass

		self.assertTrue(Application().Report())

	def test_ExpectationsAreUnioned(self) -> None:
		"""Two mixins expecting the same member: the leftmost base is reported, deterministically."""

		class SecondMixin(metaclass=ExtendedType, mixin=True, expects=("Write",)):
			pass

		class Application(Host, Mixin, SecondMixin):
			pass

		self.assertEqual({"_counter": "Mixin", "Write": "Mixin"}, Application.__expectedMembers__)

	def test_AClassCanExpectFromItsOwnSubclasses(self) -> None:
		"""'expects' isn't limited to mixins - a base-class can state what its subclasses must provide."""

		@abstractclass
		class Base(metaclass=ExtendedType, slots=True, expects=("Write",)):
			pass

		class Application(Base):
			pass

		with self.assertRaises(UnfulfilledExpectationError):
			Application()

	def test_TheDecoratorFormKeepsTheExpectation(self) -> None:
		"""'@mixin' recreates the class, which must not drop what it expects."""

		class Decorated(metaclass=ExtendedType, mixin=True, expects=("Write",)):
			pass

		Recreated = mixin(Decorated)

		self.assertEqual({"Write": "Decorated"}, Recreated.__expectedMembers__)


class Terminal(metaclass=ExtendedType, slots=True):
	"""A class that is perfectly usable on its own, with one method needing what a mixin contributes."""

	@expects("MainParser", "SubParsers")
	def PrintHelp(self) -> str:
		return f"help from {self.MainParser}"

	def Write(self, message: str) -> bool:
		return True


class ParserMixin(metaclass=ExtendedType, mixin=True):
	"""A mixin-class contributing the two members ``PrintHelp`` needs."""

	MainParser:  str
	SubParsers:  dict


class ExpectingMethods(Testcase):
	"""A method names what it needs from its class, and only that method is rejected."""

	def test_TheClassStaysUsable(self) -> None:
		terminal = Terminal()

		self.assertTrue(terminal.Write("still works"))

	def test_CallingItReportsTheMissingMembers(self) -> None:
		with self.assertRaises(UnfulfilledExpectationError) as exceptionCapture:
			Terminal().PrintHelp()

		self.assertEqual(
			"Method 'Terminal.PrintHelp()' expects members this class doesn't provide.",
			str(exceptionCapture.exception)
		)
		self.assertIn("Missing 'MainParser'.", exceptionCapture.exception.__notes__)
		self.assertIn("Missing 'SubParsers'.", exceptionCapture.exception.__notes__)
		self.assertIs(Terminal, exceptionCapture.exception.IncompleteClass)
		self.assertEqual(("MainParser", "SubParsers"), exceptionCapture.exception.MissingMembers)

	def test_TheMarkerIsOnTheMethod(self) -> None:
		self.assertEqual(("MainParser", "SubParsers"), Terminal.PrintHelp.__wrapped__.__expectedMembers__)

	def test_ClassVariable(self) -> None:
		"""A class variable holding a class with fulfilled class-level expectations keeps the class."""
		class Complete(Host, Mixin):
			pass

		class Holder(metaclass=ExtendedType, slots=True):
			_CLASS: ClassVar[type] = Complete

		self.assertIs(Complete, Holder._CLASS)
		self.assertIs(Complete, Holder.__dict__["_CLASS"])

	def test_ClassVariable_Unfulfilled(self) -> None:
		"""A class variable holding a class with unfulfilled class-level expectations keeps the class."""
		class Incomplete(HalfHost, Mixin):
			pass

		class Holder(metaclass=ExtendedType, slots=True):
			_CLASS: ClassVar[type] = Incomplete

		self.assertIs(Incomplete, Holder._CLASS)

	def test_WithTheMixinTheOriginalMethodIsRestored(self) -> None:
		class Application(Terminal, ParserMixin):
			def __init__(self) -> None:
				self.MainParser = "<parser>"
				self.SubParsers = {}

		self.assertIs(Terminal.__dict__["PrintHelp"].__wrapped__, Application.__dict__["PrintHelp"])
		self.assertEqual("help from <parser>", Application().PrintHelp())

	def test_NoWrapperWhenTheExpectationIsFulfilled(self) -> None:
		"""A fulfilled expectation costs nothing per call - the class holds the original function."""

		class Application(Terminal, ParserMixin):
			pass

		self.assertFalse(hasattr(Application.PrintHelp, "__raises_unfulfilled_expectation_error__"))

	def test_ASubclassInheritsTheReplacement(self) -> None:
		class Derived(Terminal):
			pass

		with self.assertRaises(UnfulfilledExpectationError) as exceptionCapture:
			Derived().PrintHelp()

		self.assertEqual(
			"Method 'Derived.PrintHelp()' expects members this class doesn't provide.",
			str(exceptionCapture.exception)
		)

	def test_ASubclassProvidingOneMemberReportsOnlyTheOther(self) -> None:
		class HalfDerived(Terminal):
			MainParser: str

		with self.assertRaises(UnfulfilledExpectationError) as exceptionCapture:
			HalfDerived().PrintHelp()

		self.assertEqual(("Missing 'SubParsers'.", ), tuple(exceptionCapture.exception.__notes__)[:1])

	def test_AMethodWithoutTheMarkerIsUntouched(self) -> None:
		self.assertIs(Terminal.__dict__["Write"], Terminal.Write)

	def test_TheMixinMayArriveLevelsFurtherDown(self) -> None:
		"""The marked method is on the primary inheritance line; the mixin-class joins two levels below."""

		class Middle(Terminal):
			pass

		class Application(Middle, ParserMixin):
			def __init__(self) -> None:
				self.MainParser = "<parser>"
				self.SubParsers = {}

		self.assertEqual("help from <parser>", Application().PrintHelp())

	def test_ASiblingWithoutTheMixinStillReports(self) -> None:
		class Application(Terminal, ParserMixin):
			pass

		class Sibling(Terminal):
			pass

		with self.assertRaises(UnfulfilledExpectationError):
			Sibling().PrintHelp()

	def test_ClassicBaseClass(self) -> None:
		"""The marked method is inherited from a class not built by :class:`~pyTooling.MetaClasses.ExtendedType`."""
		class Classic:
			@expects("MainParser")
			def PrintHelp(self) -> str:
				return f"help from {self.MainParser}"

		class Application(Classic, metaclass=ExtendedType):
			pass

		class Complete(Application):
			MainParser: str = "<parser>"

		with self.assertRaises(UnfulfilledExpectationError) as exceptionCapture:
			Application().PrintHelp()

		self.assertEqual(
			"Method 'Application.PrintHelp()' expects members this class doesn't provide.",
			str(exceptionCapture.exception)
		)
		self.assertEqual("help from <parser>", Complete().PrintHelp())


class Overriding(Testcase):
	"""The expectation belongs to the method, so an override expects only what its own marker names."""

	def test_Override(self) -> None:
		"""An override without the marker expects nothing."""

		class Derived(Terminal):
			def PrintHelp(self) -> str:
				return "own help"

		self.assertEqual("own help", Derived().PrintHelp())
		with self.assertRaises(UnfulfilledExpectationError):
			Terminal().PrintHelp()

	def test_Override_Derived(self) -> None:
		"""A class further down inherits the override, not the replacement of the overridden method."""

		class Derived(Terminal):
			def PrintHelp(self) -> str:
				return "own help"

		class Leaf(Derived):
			pass

		self.assertEqual("own help", Leaf().PrintHelp())

	def test_Override_Marked(self) -> None:
		"""A marked override expects its own members, which this class provides."""

		class Derived(Terminal):
			@expects("Write")
			def PrintHelp(self) -> str:
				return "own help"

		self.assertEqual("own help", Derived().PrintHelp())

	def test_Override_MarkedUnfulfilled(self) -> None:
		"""A marked override reports only the members its own marker names."""

		class Derived(Terminal):
			@expects("Parser")
			def PrintHelp(self) -> str:
				return "own help"

		with self.assertRaises(UnfulfilledExpectationError) as exceptionCapture:
			Derived().PrintHelp()

		self.assertEqual(
			"Method 'Derived.PrintHelp()' expects members this class doesn't provide.",
			str(exceptionCapture.exception)
		)
		self.assertEqual(("Missing 'Parser'.", ), tuple(exceptionCapture.exception.__notes__)[:1])
		self.assertNotIn("Missing 'MainParser'.", exceptionCapture.exception.__notes__)

	def test_Override_Super(self) -> None:
		"""An override calls the overridden method through super() in a class providing the members."""

		class Application(Terminal, ParserMixin):
			def __init__(self) -> None:
				self.MainParser = "main"

			def PrintHelp(self) -> str:
				return super().PrintHelp().upper()

		self.assertEqual("HELP FROM MAIN", Application().PrintHelp())

	def test_Override_SuperTwoMethods(self) -> None:
		"""Each replacement reached through super() calls its own original method."""

		class Tool(metaclass=ExtendedType, slots=True):
			@expects("MainParser")
			def First(self) -> str:
				return "first"

			@expects("MainParser")
			def Second(self) -> str:
				return "second"

		class Application(Tool, ParserMixin):
			def First(self) -> str:
				return super().First()

			def Second(self) -> str:
				return super().Second()

		application = Application()

		self.assertEqual("first", application.First())
		self.assertEqual("second", application.Second())

	def test_Override_SuperUnfulfilled(self) -> None:
		"""An override calls the overridden method through super() in a class lacking the members."""

		class Derived(Terminal):
			def PrintHelp(self) -> str:
				return super().PrintHelp()

		with self.assertRaises(UnfulfilledExpectationError) as exceptionCapture:
			Derived().PrintHelp()

		self.assertEqual(
			"Method 'Derived.PrintHelp()' expects members this class doesn't provide.",
			str(exceptionCapture.exception)
		)
		self.assertEqual(("MainParser", "SubParsers"), exceptionCapture.exception.MissingMembers)

	def test_Override_Mixin(self) -> None:
		"""A mixin-class overriding the method without the marker."""

		class HelpMixin(Terminal, mixin=True):
			def PrintHelp(self) -> str:
				return "mixin help"

		class Middle(Terminal):
			pass

		class Application(Middle, HelpMixin):
			pass

		self.assertEqual("mixin help", Application().PrintHelp())

	def test_Override_MixinShadowed(self) -> None:
		"""A marked method of a mixin-class, shadowed by an unmarked one on the primary inheritance line."""

		class Plain(metaclass=ExtendedType, slots=True):
			def PrintHelp(self) -> str:
				return "plain help"

		class HelpMixin(metaclass=ExtendedType, mixin=True):
			@expects("MainParser")
			def PrintHelp(self) -> str:
				return "mixin help"

		class Application(Plain, HelpMixin):
			pass

		self.assertEqual("plain help", Application().PrintHelp())
