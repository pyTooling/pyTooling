# ==================================================================================================================== #
#            _   _   _        _ _           _                 _              ____                                      #
#           / \ | |_| |_ _ __(_) |__  _   _| |_ ___  ___     / \   _ __ __ _|  _ \ __ _ _ __ ___  ___                  #
#          / _ \| __| __| '__| | '_ \| | | | __/ _ \/ __|   / _ \ | '__/ _` | |_) / _` | '__/ __|/ _ \                 #
#   _ _ _ / ___ \ |_| |_| |  | | |_) | |_| | ||  __/\__ \_ / ___ \| | | (_| |  __/ (_| | |  \__ \  __/                 #
#  (_|_|_)_/   \_\__|\__|_|  |_|_.__/ \__,_|\__\___||___(_)_/   \_\_|  \__, |_|   \__,_|_|  |___/\___|                 #
#                                                                      |___/                                           #
# ==================================================================================================================== #
# Authors:                                                                                                             #
#   Patrick Lehmann                                                                                                    #
#                                                                                                                      #
# License:                                                                                                             #
# ==================================================================================================================== #
# Copyright 2017-2026 Patrick Lehmann - Bötzingen, Germany                                                             #
# Copyright 2007-2016 Patrick Lehmann - Dresden, Germany                                                               #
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
Unit tests for :mod:`pyTooling.Attributes.ArgParse`: an application declaring its commands and options as
decorated methods, and the command line it accepts as a result.
"""
from argparse                                         import ArgumentError, Namespace
from contextlib                                       import redirect_stderr, redirect_stdout
from io                                               import StringIO
from pathlib                                          import Path
from sys                                              import version_info
from typing                                           import Callable, Any, Tuple, NoReturn
from unittest                                         import skipIf
from unittest.mock                                    import patch

from pyTooling.Common                                 import StringEnum
from pyTooling.MetaClasses                            import UnfulfilledExpectationError
from pyTooling.Attributes.ArgParse                    import ArgParseHelperMixin, DefaultHandler, CommandHandler, \
                                                             CommandLineArgument, ComposeArguments, splitFormat
from pyTooling.Attributes.ArgParse.Argument           import StringArgument, StringListArgument, PositionalArgument, \
                                                             PathArgument, PathListArgument, ListArgument, \
                                                             IntegerArgument, IntegerListArgument, FloatArgument, \
                                                             FloatListArgument
from pyTooling.Attributes.ArgParse.Flag               import FlagArgument, ShortFlag, LongFlag
from pyTooling.Attributes.ArgParse.ValuedFlag         import ValuedFlag, ShortValuedFlag, LongValuedFlag
from pyTooling.Attributes.ArgParse.ValuedFlagList     import ValuedFlagList, ShortValuedFlagList, LongValuedFlagList
from pyTooling.Attributes.ArgParse.KeyValueFlag       import NamedKeyValuePairsArgument, ShortKeyValueFlag, \
                                                             LongKeyValueFlag
from pyTooling.Attributes.ArgParse.OptionalValuedFlag import OptionalValuedFlag, ShortOptionalValuedFlag, \
                                                             LongOptionalValuedFlag
from pyTooling.TerminalUI                             import TerminalApplication
from pyTooling.Testing                                import Testcase


if __name__ == "__main__":  # pragma: no cover
	print("ERROR: you called a testcase declaration file as an executable module.")
	print("Use: 'python -m unittest <testcase module>'")
	exit(1)


class ProgramBase(ArgParseHelperMixin, mixin=True):
	handler: Callable
	args: Any

	def __init__(self, allowUnknownArguments: bool = True) -> None:
		super().__init__(allowUnknownArguments, prog="Program.py")


class Common(Testcase):
	def test_NoArgs(self) -> None:
		class Program(ProgramBase):
			@DefaultHandler()
			def HandleDefault(self, args) -> None:
				self.handler = self.HandleDefault
				self.args = args

		prog = Program()

		arguments = []

		parsed = prog.MainParser.parse_args(arguments)
		prog._RouteToHandler(parsed)

		self.assertIs(prog.handler.__func__, Program.HandleDefault)
		self.assertEqual(1 + 0, len(prog.args.__dict__), f"args: {prog.args.__dict__}")  #: 1+ for 'func' as callback

	def test_DefaultHelpShort(self) -> None:
		print()

		class Program(ProgramBase, ArgParseHelperMixin):
			@DefaultHandler()
			def HandleDefault(self, args) -> None:
				self.handler = self.HandleDefault
				self.args = args

		prog = Program()

		arguments = ["-h"]

		with self.assertRaises(SystemExit) as ex:
			parsed, nonProcessedArgs = prog.MainParser.parse_known_args(arguments)

		self.assertEqual(0, ex.exception.code)

	def test_DefaultHelpLong(self) -> None:
		print()

		class Program(ProgramBase):
			@DefaultHandler()
			def HandleDefault(self, args) -> None:
				self.handler = self.HandleDefault
				self.args = args

		prog = Program()

		arguments = ["--help"]

		with self.assertRaises(SystemExit) as ex:
			parsed, nonProcessedArgs = prog.MainParser.parse_known_args(arguments)

		self.assertEqual(0, ex.exception.code)

	def test_Help(self) -> None:
		print()

		class Program(ProgramBase):
			@DefaultHandler()
			def HandleDefault(self, args) -> None:
				self.handler = self.HandleDefault
				self.args = args

			@CommandHandler("help", help="Display help page(s) for the given command name.")
			@CommandLineArgument(metavar="Command", dest="Command", type=str, nargs="?", help="Print help page(s) for a command.")
			def HandleHelp(self, args) -> None:
				self.handler = self.HandleHelp
				self.args = args

		prog = Program()

		arguments = ["help"]

		parsed, nonProcessedArgs = prog.MainParser.parse_known_args(arguments)
		prog._RouteToHandler(parsed)

		self.assertEqual(0, len(nonProcessedArgs), f"Remaining options: {nonProcessedArgs}")
		self.assertIs(prog.handler.__func__, Program.HandleHelp)
		self.assertEqual(1 + 1, len(prog.args.__dict__), f"args: {prog.args.__dict__}")  #: 1+ for 'func' as callback

	def test_HelpPlusArgWithoutArg(self) -> None:
		print()

		class Program(ProgramBase):
			@DefaultHandler()
			def HandleDefault(self, args) -> None:
				self.handler = self.HandleDefault
				self.args = args

			@CommandHandler("help", help="Display help page(s) for the given command name.")
			@CommandLineArgument(metavar="Command", dest="Command", type=str, nargs="?", help="Print help page(s) for a command.")
			def HandleHelp(self, args) -> None:
				self.handler = self.HandleHelp
				self.args = args

		prog = Program()

		arguments = ["help"]

		parsed, nonProcessedArgs = prog.MainParser.parse_known_args(arguments)
		prog._RouteToHandler(parsed)

		self.assertEqual(0, len(nonProcessedArgs), f"Remaining options: {nonProcessedArgs}")
		self.assertIs(prog.handler.__func__, Program.HandleHelp)
		self.assertEqual(1 + 1, len(prog.args.__dict__), f"args: {prog.args.__dict__}")  #: 1+ for 'func' as callback
		self.assertIsNone(prog.args.Command)

	def test_HelpPlusArgWithArg(self) -> None:
		print()

		class Program(ProgramBase):
			@DefaultHandler()
			def HandleDefault(self, args) -> None:
				self.handler = self.HandleDefault
				self.args = args

			@CommandHandler("help", help="Display help page(s) for the given command name.")
			@CommandLineArgument(metavar="Command", dest="Command", type=str, nargs="?", help="Print help page(s) for a command.")
			def HandleHelp(self, args) -> None:
				self.handler = self.HandleHelp
				self.args = args

		prog = Program()

		arguments = ["help", "info"]

		parsed, nonProcessedArgs = prog.MainParser.parse_known_args(arguments)
		prog._RouteToHandler(parsed)

		self.assertEqual(0, len(nonProcessedArgs), f"Remaining options: {nonProcessedArgs}")
		self.assertIs(prog.handler.__func__, Program.HandleHelp)
		self.assertEqual(1 + 1, len(prog.args.__dict__), f"args: {prog.args.__dict__}")  #: 1+ for 'func' as callback
		self.assertEqual("info", prog.args.Command)

	def test_HelpShort(self) -> None:
		print()

		class Program(ProgramBase):
			@DefaultHandler()
			# -h and --help causes an ArgumentError: argument -h/--help: conflicting option strings: -h, --help
			# @ArgumentAttribute("-h", "--help", dest="help", action="store_const", const=True, default=False, help="Show help.")
			def HandleDefault(self, args) -> None:
				self.handler = self.HandleDefault
				self.args = args

		prog = Program()

		arguments = ["-h"]

		with self.assertRaises(SystemExit) as ex:
			parsed, nonProcessedArgs = prog.MainParser.parse_known_args(arguments)

		self.assertEqual(0, ex.exception.code)
		# An internal help page is printed and the parser causes a SystemExit exception
		# self.assertEqual(0, len(nonProcessedArgs), f"Remaining options: {nonProcessedArgs}")

	def test_HelpLong(self) -> None:
		print()

		class Program(ProgramBase):
			@DefaultHandler()
#     -h and --help causes an ArgumentError: argument -h/--help: conflicting option strings: -h, --help
# 			@ArgumentAttribute("-h", "--help", dest="help", action="store_const", const=True, default=False, help="Show help.")
			def HandleDefault(self, args) -> None:
				self.handler = self.HandleDefault
				self.args = args

		prog = Program()

		arguments = ["--help"]

		with self.assertRaises(SystemExit) as ex:
			parsed, nonProcessedArgs = prog.MainParser.parse_known_args(arguments)

		self.assertEqual(0, ex.exception.code)
		# An internal help page is printed and the parser causes a SystemExit exception
		# self.assertEqual(0, len(nonProcessedArgs), f"Remaining options: {nonProcessedArgs}")

	def test_VerboseShortWithoutV(self) -> None:
		print()

		class Program(ProgramBase):
			@DefaultHandler()
			@CommandLineArgument("-v", "--verbose", dest="verbose", action="store_const", const=True, default=False, help="Show verbose messages.")
			def HandleDefault(self, args) -> None:
				self.handler = self.HandleDefault
				self.args = args

		prog = Program()

		arguments = []

		parsed, nonProcessedArgs = prog.MainParser.parse_known_args(arguments)
		prog._RouteToHandler(parsed)

		self.assertEqual(0, len(nonProcessedArgs), f"Remaining options: {nonProcessedArgs}")
		self.assertIs(prog.handler.__func__, Program.HandleDefault)
		self.assertEqual(1 + 1, len(prog.args.__dict__), f"args: {prog.args.__dict__}")  #: 1+ for 'func' as callback
		self.assertEqual(False, prog.args.verbose)

	def test_VerboseShortWithV(self) -> None:
		print()

		class Program(ProgramBase):
			@DefaultHandler()
			@CommandLineArgument("-v", "--verbose", dest="verbose", action="store_const", const=True, default=False, help="Show verbose messages.")
			def HandleDefault(self, args) -> None:
				self.handler = self.HandleDefault
				self.args = args

		prog = Program()

		arguments = ["-v"]

		parsed, nonProcessedArgs = prog.MainParser.parse_known_args(arguments)
		prog._RouteToHandler(parsed)

		self.assertEqual(0, len(nonProcessedArgs), f"Remaining options: {nonProcessedArgs}")
		self.assertIs(prog.handler.__func__, Program.HandleDefault)
		self.assertEqual(1 + 1, len(prog.args.__dict__), f"args: {prog.args.__dict__}")  #: 1+ for 'func' as callback
		self.assertEqual(True, prog.args.verbose)


class Commands(Testcase):
	def test_TwoCommands(self) -> None:
		print()

		class Program(ProgramBase):
			@DefaultHandler()
			@FlagArgument(short="-v", long="--verbose", dest="verbose", help="Show verbose messages.")
			def HandleDefault(self, args) -> None:
				self.handler = self.HandleDefault
				self.args = args

			@CommandHandler("cmd1", help="First command.")
			def Cmd1Handler(self, args) -> None:
				self.handler = self.Cmd1Handler
				self.args = args

			@CommandHandler("cmd2", help="First command.")
			def Cmd2Handler(self, args) -> None:
				self.handler = self.Cmd2Handler
				self.args = args

		prog = Program()

		# Checking cmd1 command
		arguments = ["cmd1"]

		parsed, nonProcessedArgs = prog.MainParser.parse_known_args(arguments)
		prog._RouteToHandler(parsed)

		self.assertEqual(0, len(nonProcessedArgs), f"Remaining options: {nonProcessedArgs}")
		self.assertIs(prog.handler.__func__, Program.Cmd1Handler)
		self.assertEqual(1 + 1, len(prog.args.__dict__), f"args: {prog.args.__dict__}")  #: 1+ for 'func' as callback

		# Checking cmd2 command
		arguments = ["cmd2"]

		parsed, nonProcessedArgs = prog.MainParser.parse_known_args(arguments)
		prog._RouteToHandler(parsed)

		self.assertEqual(0, len(nonProcessedArgs), f"Remaining options: {nonProcessedArgs}")
		self.assertIs(prog.handler.__func__, Program.Cmd2Handler)
		self.assertEqual(1 + 1, len(prog.args.__dict__), f"args: {prog.args.__dict__}")  #: 1+ for 'func' as callback

		# Checking wrong command
		arguments = ["cmd3"]

		with self.assertRaises(ArgumentError) as ctx:
			parsed, nonProcessedArgs = prog.MainParser.parse_known_args(arguments)

		self.assertIn("invalid choice", ctx.exception.message)
		self.assertIn("cmd3", ctx.exception.message)

		# Checking missing command
		arguments = []

		parsed, nonProcessedArgs = prog.MainParser.parse_known_args(arguments)
		self.assertFalse(parsed.verbose)
		self.assertEqual(0, len(nonProcessedArgs))


class Values(Testcase):
	def test_Positional(self) -> None:
		print()

		class Program(ProgramBase):
			@DefaultHandler()
			@PositionalArgument(dest="username", metaName="username", type=str, help="Name of the user.")
			def HandleDefault(self, args) -> None:
				self.handler = self.HandleDefault
				self.args = args

		prog = Program()

		# Checking short parameter
		arguments = ["paebbels"]

		parsed, nonProcessedArgs = prog.MainParser.parse_known_args(arguments)
		prog._RouteToHandler(parsed)

		self.assertEqual(0, len(nonProcessedArgs), f"Remaining options: {nonProcessedArgs}")
		self.assertIs(prog.handler.__func__, Program.HandleDefault)
		self.assertEqual(1 + 1, len(prog.args.__dict__), f"args: {prog.args.__dict__}")  #: 1+ for 'func' as callback
		self.assertEqual("paebbels", prog.args.username)

	def test_String(self) -> None:
		print()

		class Program(ProgramBase):
			@DefaultHandler()
			@StringArgument(dest="username", metaName="username", help="Name of the user.")
			def HandleDefault(self, args) -> None:
				self.handler = self.HandleDefault
				self.args = args

		prog = Program()

		# Checking short parameter
		arguments = ["paebbels"]

		parsed, nonProcessedArgs = prog.MainParser.parse_known_args(arguments)
		prog._RouteToHandler(parsed)

		self.assertEqual(0, len(nonProcessedArgs), f"Remaining options: {nonProcessedArgs}")
		self.assertIs(prog.handler.__func__, Program.HandleDefault)
		self.assertEqual(1 + 1, len(prog.args.__dict__), f"args: {prog.args.__dict__}")  #: 1+ for 'func' as callback
		self.assertEqual("paebbels", prog.args.username)

	def test_Integer(self) -> None:
		print()

		class Program(ProgramBase):
			@DefaultHandler()
			@IntegerArgument(dest="count", metaName="count", help="Number of users.")
			def HandleDefault(self, args) -> None:
				self.handler = self.HandleDefault
				self.args = args

		prog = Program()

		# Checking short parameter
		arguments = ["24"]

		parsed, nonProcessedArgs = prog.MainParser.parse_known_args(arguments)
		prog._RouteToHandler(parsed)

		self.assertEqual(0, len(nonProcessedArgs), f"Remaining options: {nonProcessedArgs}")
		self.assertIs(prog.handler.__func__, Program.HandleDefault)
		self.assertEqual(1 + 1, len(prog.args.__dict__), f"args: {prog.args.__dict__}")  #: 1+ for 'func' as callback
		self.assertEqual(24, prog.args.count)

	def test_Float(self) -> None:
		print()

		class Program(ProgramBase):
			@DefaultHandler()
			@FloatArgument(dest="maxVoltage", metaName="max voltage", help="Maximum allowed voltage.")
			def HandleDefault(self, args) -> None:
				self.handler = self.HandleDefault
				self.args = args

		prog = Program()

		# Checking short parameter
		arguments = ["12.4"]

		parsed, nonProcessedArgs = prog.MainParser.parse_known_args(arguments)
		prog._RouteToHandler(parsed)

		self.assertEqual(0, len(nonProcessedArgs), f"Remaining options: {nonProcessedArgs}")
		self.assertIs(prog.handler.__func__, Program.HandleDefault)
		self.assertEqual(1 + 1, len(prog.args.__dict__), f"args: {prog.args.__dict__}")  #: 1+ for 'func' as callback
		self.assertEqual(12.4, prog.args.maxVoltage)

	def test_Path(self) -> None:
		print()

		class Program(ProgramBase):
			@DefaultHandler()
			@PathArgument(dest="configFile", metaName="path", help="Configuration file")
			def HandleDefault(self, args) -> None:
				self.handler = self.HandleDefault
				self.args = args

		prog = Program()

		# Checking path parameter
		path = Path("../etc/config.json")
		arguments = [path.as_posix()]

		parsed, nonProcessedArgs = prog.MainParser.parse_known_args(arguments)
		prog._RouteToHandler(parsed)

		self.assertEqual(0, len(nonProcessedArgs), f"Remaining options: {nonProcessedArgs}")
		self.assertIs(prog.handler.__func__, Program.HandleDefault)
		self.assertEqual(1 + 1, len(prog.args.__dict__), f"args: {prog.args.__dict__}")  #: 1+ for 'func' as callback
		self.assertEqual(path, prog.args.configFile)


class ValueLists(Testcase):
	def test_Lists(self) -> None:
		print()

		class Program(ProgramBase):
			@DefaultHandler()
			@ListArgument(dest="usernames", metaName="usernames", type=str, help="Names of the users.")
			def HandleDefault(self, args) -> None:
				self.handler = self.HandleDefault
				self.args = args

		prog = Program()

		# Checking list of usernames
		lst = ["paebbels", "paebbelslemmi"]
		arguments = lst.copy()

		parsed, nonProcessedArgs = prog.MainParser.parse_known_args(arguments)
		prog._RouteToHandler(parsed)

		self.assertEqual(0, len(nonProcessedArgs), f"Remaining options: {nonProcessedArgs}")
		self.assertIs(prog.handler.__func__, Program.HandleDefault)
		self.assertEqual(1 + 1, len(prog.args.__dict__), f"args: {prog.args.__dict__}")  #: 1+ for 'func' as callback
		self.assertListEqual(lst, prog.args.usernames)

	def test_StringList(self) -> None:
		print()

		class Program(ProgramBase):
			@DefaultHandler()
			@StringListArgument(dest="usernames", metaName="usernames", help="Names of the users.")
			def HandleDefault(self, args) -> None:
				self.handler = self.HandleDefault
				self.args = args

		prog = Program()

		# Checking list of usernames
		lst = ["paebbels", "paebbelslemmi"]
		arguments = lst.copy()

		parsed, nonProcessedArgs = prog.MainParser.parse_known_args(arguments)
		prog._RouteToHandler(parsed)

		self.assertEqual(0, len(nonProcessedArgs), f"Remaining options: {nonProcessedArgs}")
		self.assertIs(prog.handler.__func__, Program.HandleDefault)
		self.assertEqual(1 + 1, len(prog.args.__dict__), f"args: {prog.args.__dict__}")  #: 1+ for 'func' as callback
		self.assertListEqual(lst, prog.args.usernames)

	def test_IntegerList(self) -> None:
		print()

		class Program(ProgramBase):
			@DefaultHandler()
			@IntegerListArgument(dest="counts", metaName="counts", help="Numbers of users.")
			def HandleDefault(self, args) -> None:
				self.handler = self.HandleDefault
				self.args = args

		prog = Program()

		# Checking short parameter
		lst = [24, 2, 86]
		arguments = [str(e) for e in lst]

		parsed, nonProcessedArgs = prog.MainParser.parse_known_args(arguments)
		prog._RouteToHandler(parsed)

		self.assertEqual(0, len(nonProcessedArgs), f"Remaining options: {nonProcessedArgs}")
		self.assertIs(prog.handler.__func__, Program.HandleDefault)
		self.assertEqual(1 + 1, len(prog.args.__dict__), f"args: {prog.args.__dict__}")  #: 1+ for 'func' as callback
		self.assertListEqual(lst, prog.args.counts)

	def test_FloatList(self) -> None:
		print()

		class Program(ProgramBase):
			@DefaultHandler()
			@FloatListArgument(dest="maxVoltages", metaName="max voltages", help="Maximum allowed voltages.")
			def HandleDefault(self, args) -> None:
				self.handler = self.HandleDefault
				self.args = args

		prog = Program()

		# Checking short parameter
		lst = [3.4, 5.5, 13.2]
		arguments = [str(e) for e in lst]

		parsed, nonProcessedArgs = prog.MainParser.parse_known_args(arguments)
		prog._RouteToHandler(parsed)

		self.assertEqual(0, len(nonProcessedArgs), f"Remaining options: {nonProcessedArgs}")
		self.assertIs(prog.handler.__func__, Program.HandleDefault)
		self.assertEqual(1 + 1, len(prog.args.__dict__), f"args: {prog.args.__dict__}")  #: 1+ for 'func' as callback
		self.assertListEqual(lst, prog.args.maxVoltages)

	def test_PathList(self) -> None:
		print()

		class Program(ProgramBase):
			@DefaultHandler()
			@PathListArgument(dest="configFiles", metaName="paths", help="Configuration files.")
			def HandleDefault(self, args) -> None:
				self.handler = self.HandleDefault
				self.args = args

		prog = Program()

		# Checking path parameter
		path1 = Path("../etc/config.json")
		path2 = Path("../etc/daemon.toml")
		lst = [path1, path2]
		arguments = [p.as_posix() for p in lst]

		parsed, nonProcessedArgs = prog.MainParser.parse_known_args(arguments)
		prog._RouteToHandler(parsed)

		self.assertEqual(0, len(nonProcessedArgs), f"Remaining options: {nonProcessedArgs}")
		self.assertIs(prog.handler.__func__, Program.HandleDefault)
		self.assertEqual(1 + 1, len(prog.args.__dict__), f"args: {prog.args.__dict__}")  #: 1+ for 'func' as callback
		self.assertListEqual(lst, prog.args.configFiles)


class Flags(Testcase):
	def test_DefaultHandler_ShortAndLong(self) -> None:
		print()

		class Program(ProgramBase):
			@DefaultHandler()
			@FlagArgument(short="-v", long="--verbose", dest="verbose", help="Show verbose messages.")
			def HandleDefault(self, args) -> None:
				self.handler = self.HandleDefault
				self.args = args

		prog = Program()

		# Checking short parameter
		arguments = ["-v"]

		parsed, nonProcessedArgs = prog.MainParser.parse_known_args(arguments)
		prog._RouteToHandler(parsed)

		self.assertEqual(0, len(nonProcessedArgs), f"Remaining options: {nonProcessedArgs}")
		self.assertIs(prog.handler.__func__, Program.HandleDefault)
		self.assertEqual(1 + 1, len(prog.args.__dict__), f"args: {prog.args.__dict__}")  #: 1+ for 'func' as callback
		self.assertEqual(True, prog.args.verbose)

		# Checking wrong parameter
		arguments = ["-V"]

		parsed, nonProcessedArgs = prog.MainParser.parse_known_args(arguments)
		prog._RouteToHandler(parsed)

		self.assertEqual(1, len(nonProcessedArgs), f"Remaining options: {nonProcessedArgs}")
		self.assertListEqual(arguments, nonProcessedArgs)
		self.assertIs(prog.handler.__func__, Program.HandleDefault)
		self.assertEqual(1 + 1, len(prog.args.__dict__), f"args: {prog.args.__dict__}")  #: 1+ for 'func' as callback
		self.assertEqual(False, prog.args.verbose)

		# Checking long parameter
		arguments = ["--verbose"]

		parsed, nonProcessedArgs = prog.MainParser.parse_known_args(arguments)
		prog._RouteToHandler(parsed)

		self.assertEqual(0, len(nonProcessedArgs), f"Remaining options: {nonProcessedArgs}")
		self.assertIs(prog.handler.__func__, Program.HandleDefault)
		self.assertEqual(1 + 1, len(prog.args.__dict__), f"args: {prog.args.__dict__}")  #: 1+ for 'func' as callback
		self.assertEqual(True, prog.args.verbose)

		# Checking wrong parameter
		arguments = ["--ver"]

		parsed, nonProcessedArgs = prog.MainParser.parse_known_args(arguments)
		prog._RouteToHandler(parsed)

		self.assertEqual(1, len(nonProcessedArgs), f"Remaining options: {nonProcessedArgs}")
		self.assertListEqual(arguments, nonProcessedArgs)
		self.assertIs(prog.handler.__func__, Program.HandleDefault)
		self.assertEqual(1 + 1, len(prog.args.__dict__), f"args: {prog.args.__dict__}")  #: 1+ for 'func' as callback
		self.assertEqual(False, prog.args.verbose)

	def test_DefaultHandler_Short(self) -> None:
		print()

		class Program(ProgramBase):
			@DefaultHandler()
			@ShortFlag("-v", dest="verbose", help="Show verbose messages.")
			def HandleDefault(self, args) -> None:
				self.handler = self.HandleDefault
				self.args = args

		prog = Program()

		# Checking short parameter
		arguments = ["-v"]

		parsed, nonProcessedArgs = prog.MainParser.parse_known_args(arguments)
		prog._RouteToHandler(parsed)

		self.assertEqual(0, len(nonProcessedArgs), f"Remaining options: {nonProcessedArgs}")
		self.assertIs(prog.handler.__func__, Program.HandleDefault)
		self.assertEqual(1 + 1, len(prog.args.__dict__), f"args: {prog.args.__dict__}")  #: 1+ for 'func' as callback
		self.assertEqual(True, prog.args.verbose)

		# Checking wrong parameter
		arguments = ["-V"]

		parsed, nonProcessedArgs = prog.MainParser.parse_known_args(arguments)
		prog._RouteToHandler(parsed)

		self.assertEqual(1, len(nonProcessedArgs), f"Remaining options: {nonProcessedArgs}")
		self.assertListEqual(arguments, nonProcessedArgs)
		self.assertIs(prog.handler.__func__, Program.HandleDefault)
		self.assertEqual(1 + 1, len(prog.args.__dict__), f"args: {prog.args.__dict__}")  #: 1+ for 'func' as callback
		self.assertEqual(False, prog.args.verbose)

	def test_DefaultHandler_Long(self) -> None:
		print()

		class Program(ProgramBase):
			@DefaultHandler()
			@LongFlag("--verbose", dest="verbose", help="Show verbose messages.")
			def HandleDefault(self, args) -> None:
				self.handler = self.HandleDefault
				self.args = args

		prog = Program()

		# Checking long parameter
		arguments = ["--verbose"]

		parsed, nonProcessedArgs = prog.MainParser.parse_known_args(arguments)
		prog._RouteToHandler(parsed)

		self.assertEqual(0, len(nonProcessedArgs), f"Remaining options: {nonProcessedArgs}")
		self.assertIs(prog.handler.__func__, Program.HandleDefault)
		self.assertEqual(1 + 1, len(prog.args.__dict__), f"args: {prog.args.__dict__}")  #: 1+ for 'func' as callback
		self.assertEqual(True, prog.args.verbose)

		# Checking wrong parameter
		arguments = ["--ver"]

		parsed, nonProcessedArgs = prog.MainParser.parse_known_args(arguments)
		prog._RouteToHandler(parsed)

		self.assertEqual(1, len(nonProcessedArgs), f"Remaining options: {nonProcessedArgs}")
		self.assertListEqual(arguments, nonProcessedArgs)
		self.assertIs(prog.handler.__func__, Program.HandleDefault)
		self.assertEqual(1 + 1, len(prog.args.__dict__), f"args: {prog.args.__dict__}")  #: 1+ for 'func' as callback
		self.assertEqual(False, prog.args.verbose)

	def test_CommandHandler_ShortAndLong(self) -> None:
		print()

		class Program(ProgramBase):
			@DefaultHandler()
			def HandleDefault(self, args) -> None:
				self.handler = self.HandleDefault
				self.args = args

			@CommandHandler("cmd", help="Command")
			@FlagArgument(short="-v", long="--verbose", dest="verbose", help="Show verbose messages.")
			def CmdHandler(self, args) -> None:
				self.handler = self.CmdHandler
				self.args = args

		prog = Program()

		# Checking short parameter
		arguments = ["cmd", "-v"]

		parsed, nonProcessedArgs = prog.MainParser.parse_known_args(arguments)
		prog._RouteToHandler(parsed)

		self.assertEqual(0, len(nonProcessedArgs), f"Remaining options: {nonProcessedArgs}")
		self.assertIs(prog.handler.__func__, Program.CmdHandler)
		self.assertEqual(1 + 1, len(prog.args.__dict__), f"args: {prog.args.__dict__}")  #: 1+ for 'func' as callback
		self.assertEqual(True, prog.args.verbose)

		# Checking wrong parameter
		arguments = ["cmd", "-V"]

		parsed, nonProcessedArgs = prog.MainParser.parse_known_args(arguments)
		prog._RouteToHandler(parsed)

		self.assertEqual(1, len(nonProcessedArgs), f"Remaining options: {nonProcessedArgs}")
		self.assertListEqual(arguments[1:], nonProcessedArgs)
		self.assertIs(prog.handler.__func__, Program.CmdHandler)
		self.assertEqual(1 + 1, len(prog.args.__dict__), f"args: {prog.args.__dict__}")  #: 1+ for 'func' as callback
		self.assertEqual(False, prog.args.verbose)

		# Checking long parameter
		arguments = ["cmd", "--verbose"]

		parsed, nonProcessedArgs = prog.MainParser.parse_known_args(arguments)
		prog._RouteToHandler(parsed)

		self.assertEqual(0, len(nonProcessedArgs), f"Remaining options: {nonProcessedArgs}")
		self.assertIs(prog.handler.__func__, Program.CmdHandler)
		self.assertEqual(1 + 1, len(prog.args.__dict__), f"args: {prog.args.__dict__}")  #: 1+ for 'func' as callback
		self.assertEqual(True, prog.args.verbose)

		# Checking wrong parameter
		arguments = ["cmd", "--ver"]

		parsed, nonProcessedArgs = prog.MainParser.parse_known_args(arguments)
		prog._RouteToHandler(parsed)

		self.assertEqual(1, len(nonProcessedArgs), f"Remaining options: {nonProcessedArgs}")
		self.assertListEqual(arguments[1:], nonProcessedArgs)
		self.assertIs(prog.handler.__func__, Program.CmdHandler)
		self.assertEqual(1 + 1, len(prog.args.__dict__), f"args: {prog.args.__dict__}")  #: 1+ for 'func' as callback
		self.assertEqual(False, prog.args.verbose)

	def test_CommandHandler_Short(self) -> None:
		print()

		class Program(ProgramBase):
			@DefaultHandler()
			def HandleDefault(self, args) -> None:
				self.handler = self.HandleDefault
				self.args = args

			@CommandHandler("cmd", help="Command")
			@ShortFlag("-v", dest="verbose", help="Show verbose messages.")
			def CmdHandler(self, args) -> None:
				self.handler = self.CmdHandler
				self.args = args

		prog = Program()

		# Checking short parameter
		arguments = ["cmd", "-v"]

		parsed, nonProcessedArgs = prog.MainParser.parse_known_args(arguments)
		prog._RouteToHandler(parsed)

		self.assertEqual(0, len(nonProcessedArgs), f"Remaining options: {nonProcessedArgs}")
		self.assertIs(prog.handler.__func__, Program.CmdHandler)
		self.assertEqual(1 + 1, len(prog.args.__dict__), f"args: {prog.args.__dict__}")  #: 1+ for 'func' as callback
		self.assertEqual(True, prog.args.verbose)

		# Checking wrong parameter
		arguments = ["cmd", "-V"]

		parsed, nonProcessedArgs = prog.MainParser.parse_known_args(arguments)
		prog._RouteToHandler(parsed)

		self.assertEqual(1, len(nonProcessedArgs), f"Remaining options: {nonProcessedArgs}")
		self.assertListEqual(arguments[1:], nonProcessedArgs)
		self.assertIs(prog.handler.__func__, Program.CmdHandler)
		self.assertEqual(1 + 1, len(prog.args.__dict__), f"args: {prog.args.__dict__}")  #: 1+ for 'func' as callback
		self.assertEqual(False, prog.args.verbose)

	def test_CommandHandler_Long(self) -> None:
		print()

		class Program(ProgramBase):
			@DefaultHandler()
			def HandleDefault(self, args) -> None:
				self.handler = self.HandleDefault
				self.args = args

			@CommandHandler("cmd", help="Command")
			@LongFlag("--verbose", dest="verbose", help="Show verbose messages.")
			def CmdHandler(self, args) -> None:
				self.handler = self.CmdHandler
				self.args = args

		prog = Program()

		# Checking long parameter
		arguments = ["cmd", "--verbose"]

		parsed, nonProcessedArgs = prog.MainParser.parse_known_args(arguments)
		prog._RouteToHandler(parsed)

		self.assertEqual(0, len(nonProcessedArgs), f"Remaining options: {nonProcessedArgs}")
		self.assertIs(prog.handler.__func__, Program.CmdHandler)
		self.assertEqual(1 + 1, len(prog.args.__dict__), f"args: {prog.args.__dict__}")  #: 1+ for 'func' as callback
		self.assertEqual(True, prog.args.verbose)

		# Checking wrong parameter
		arguments = ["cmd", "--ver"]

		parsed, nonProcessedArgs = prog.MainParser.parse_known_args(arguments)
		prog._RouteToHandler(parsed)

		self.assertEqual(1, len(nonProcessedArgs), f"Remaining options: {nonProcessedArgs}")
		self.assertListEqual(arguments[1:], nonProcessedArgs)
		self.assertIs(prog.handler.__func__, Program.CmdHandler)
		self.assertEqual(1 + 1, len(prog.args.__dict__), f"args: {prog.args.__dict__}")  #: 1+ for 'func' as callback
		self.assertEqual(False, prog.args.verbose)


class ValuedFlags(Testcase):
	def test_DefaultHandler_ShortAndLong(self) -> None:
		print()

		class Program(ProgramBase):
			@DefaultHandler()
			@ValuedFlag(short="-c", long="--count", dest="count", optional=True, help="Number of elements.")
			def HandleDefault(self, args) -> None:
				self.handler = self.HandleDefault
				self.args = args

		prog = Program()

		# Checking short parameter
		arguments = ["-c=1"]

		parsed, nonProcessedArgs = prog.MainParser.parse_known_args(arguments)
		prog._RouteToHandler(parsed)

		self.assertEqual(0, len(nonProcessedArgs), f"Remaining options: {nonProcessedArgs}")
		self.assertIs(prog.handler.__func__, Program.HandleDefault)
		self.assertEqual(1 + 1, len(prog.args.__dict__), f"args: {prog.args.__dict__}")  #: 1+ for 'func' as callback
		self.assertEqual("1", prog.args.count)

		# Checking wrong parameter
		arguments = ["-C=2"]

		parsed, nonProcessedArgs = prog.MainParser.parse_known_args(arguments)
		prog._RouteToHandler(parsed)

		self.assertEqual(1, len(nonProcessedArgs), f"Remaining options: {nonProcessedArgs}")
		self.assertListEqual(arguments, nonProcessedArgs)
		self.assertIs(prog.handler.__func__, Program.HandleDefault)
		self.assertEqual(1 + 1, len(prog.args.__dict__), f"args: {prog.args.__dict__}")  #: 1+ for 'func' as callback
		self.assertIsNone(prog.args.count)

		# Checking long parameter
		arguments = ["--count=3"]

		parsed, nonProcessedArgs = prog.MainParser.parse_known_args(arguments)
		prog._RouteToHandler(parsed)

		self.assertEqual(0, len(nonProcessedArgs), f"Remaining options: {nonProcessedArgs}")
		self.assertIs(prog.handler.__func__, Program.HandleDefault)
		self.assertEqual(1 + 1, len(prog.args.__dict__), f"args: {prog.args.__dict__}")  #: 1+ for 'func' as callback
		self.assertEqual("3", prog.args.count)

		# Checking wrong parameter
		arguments = ["--cnt=4"]

		parsed, nonProcessedArgs = prog.MainParser.parse_known_args(arguments)
		prog._RouteToHandler(parsed)

		self.assertEqual(1, len(nonProcessedArgs), f"Remaining options: {nonProcessedArgs}")
		self.assertListEqual(arguments, nonProcessedArgs)
		self.assertIs(prog.handler.__func__, Program.HandleDefault)
		self.assertEqual(1 + 1, len(prog.args.__dict__), f"args: {prog.args.__dict__}")  #: 1+ for 'func' as callback
		self.assertIsNone(prog.args.count)

	def test_DefaultHandler_Short(self) -> None:
		print()

		class Program(ProgramBase):
			@DefaultHandler()
			@ShortValuedFlag("-c", dest="count", optional=True, help="Number of elements.")
			def HandleDefault(self, args) -> None:
				self.handler = self.HandleDefault
				self.args = args

		prog = Program()

		# Checking short parameter
		arguments = ["-c=5"]

		parsed, nonProcessedArgs = prog.MainParser.parse_known_args(arguments)
		prog._RouteToHandler(parsed)

		self.assertEqual(0, len(nonProcessedArgs), f"Remaining options: {nonProcessedArgs}")
		self.assertIs(prog.handler.__func__, Program.HandleDefault)
		self.assertEqual(1 + 1, len(prog.args.__dict__), f"args: {prog.args.__dict__}")  #: 1+ for 'func' as callback
		self.assertEqual("5", prog.args.count)

		# Checking wrong parameter
		arguments = ["-C=6"]

		parsed, nonProcessedArgs = prog.MainParser.parse_known_args(arguments)
		prog._RouteToHandler(parsed)

		self.assertEqual(1, len(nonProcessedArgs), f"Remaining options: {nonProcessedArgs}")
		self.assertListEqual(arguments, nonProcessedArgs)
		self.assertIs(prog.handler.__func__, Program.HandleDefault)
		self.assertEqual(1 + 1, len(prog.args.__dict__), f"args: {prog.args.__dict__}")  #: 1+ for 'func' as callback
		self.assertIsNone(prog.args.count)

	def test_DefaultHandler_Long(self) -> None:
		print()

		class Program(ProgramBase):
			@DefaultHandler()
			@LongValuedFlag("--count", dest="count", optional=True, help="Number of elements.")
			def HandleDefault(self, args) -> None:
				self.handler = self.HandleDefault
				self.args = args

		prog = Program()

		# Checking long parameter
		arguments = ["--count=7"]

		parsed, nonProcessedArgs = prog.MainParser.parse_known_args(arguments)
		prog._RouteToHandler(parsed)

		self.assertEqual(0, len(nonProcessedArgs), f"Remaining options: {nonProcessedArgs}")
		self.assertIs(prog.handler.__func__, Program.HandleDefault)
		self.assertEqual(1 + 1, len(prog.args.__dict__), f"args: {prog.args.__dict__}")  #: 1+ for 'func' as callback
		self.assertEqual("7", prog.args.count)

		# Checking wrong parameter
		arguments = ["--cnt=8"]

		parsed, nonProcessedArgs = prog.MainParser.parse_known_args(arguments)
		prog._RouteToHandler(parsed)

		self.assertEqual(1, len(nonProcessedArgs), f"Remaining options: {nonProcessedArgs}")
		self.assertListEqual(arguments, nonProcessedArgs)
		self.assertIs(prog.handler.__func__, Program.HandleDefault)
		self.assertEqual(1 + 1, len(prog.args.__dict__), f"args: {prog.args.__dict__}")  #: 1+ for 'func' as callback
		self.assertIsNone(prog.args.count)

	def test_CommandHandler_ShortAndLong(self) -> None:
		print()

		class Program(ProgramBase):
			@DefaultHandler()
			def HandleDefault(self, args) -> None:
				self.handler = self.HandleDefault
				self.args = args

			@CommandHandler("cmd", help="Command")
			@ValuedFlag(short="-c", long="--count", dest="count", optional=True, help="Number of elements.")
			def CmdHandler(self, args) -> None:
				self.handler = self.CmdHandler
				self.args = args

		prog = Program()

		# Checking short parameter
		arguments = ["cmd", "-c=11"]

		parsed, nonProcessedArgs = prog.MainParser.parse_known_args(arguments)
		prog._RouteToHandler(parsed)

		self.assertEqual(0, len(nonProcessedArgs), f"Remaining options: {nonProcessedArgs}")
		self.assertIs(prog.handler.__func__, Program.CmdHandler)
		self.assertEqual(1 + 1, len(prog.args.__dict__), f"args: {prog.args.__dict__}")  #: 1+ for 'func' as callback
		self.assertEqual("11", prog.args.count)

		# Checking wrong parameter
		arguments = ["cmd", "-C=12"]

		parsed, nonProcessedArgs = prog.MainParser.parse_known_args(arguments)
		prog._RouteToHandler(parsed)

		self.assertEqual(1, len(nonProcessedArgs), f"Remaining options: {nonProcessedArgs}")
		self.assertListEqual(arguments[1:], nonProcessedArgs)
		self.assertIs(prog.handler.__func__, Program.CmdHandler)
		self.assertEqual(1 + 1, len(prog.args.__dict__), f"args: {prog.args.__dict__}")  #: 1+ for 'func' as callback
		self.assertIsNone(prog.args.count)

		# Checking long parameter
		arguments = ["cmd", "--count=13"]

		parsed, nonProcessedArgs = prog.MainParser.parse_known_args(arguments)
		prog._RouteToHandler(parsed)

		self.assertEqual(0, len(nonProcessedArgs), f"Remaining options: {nonProcessedArgs}")
		self.assertIs(prog.handler.__func__, Program.CmdHandler)
		self.assertEqual(1 + 1, len(prog.args.__dict__), f"args: {prog.args.__dict__}")  #: 1+ for 'func' as callback
		self.assertEqual("13", prog.args.count)

		# Checking wrong parameter
		arguments = ["cmd", "--cnt=14"]

		parsed, nonProcessedArgs = prog.MainParser.parse_known_args(arguments)
		prog._RouteToHandler(parsed)

		self.assertEqual(1, len(nonProcessedArgs), f"Remaining options: {nonProcessedArgs}")
		self.assertListEqual(arguments[1:], nonProcessedArgs)
		self.assertIs(prog.handler.__func__, Program.CmdHandler)
		self.assertEqual(1 + 1, len(prog.args.__dict__), f"args: {prog.args.__dict__}")  #: 1+ for 'func' as callback
		self.assertIsNone(prog.args.count)

	def test_CommandHandler_Short(self) -> None:
		print()

		class Program(ProgramBase):
			@DefaultHandler()
			def HandleDefault(self, args) -> None:
				self.handler = self.HandleDefault
				self.args = args

			@CommandHandler("cmd", help="Command")
			@ShortValuedFlag("-c", dest="count", optional=True, help="Number of elements.")
			def CmdHandler(self, args) -> None:
				self.handler = self.CmdHandler
				self.args = args

		prog = Program()

		# Checking short parameter
		arguments = ["cmd", "-c=15"]

		parsed, nonProcessedArgs = prog.MainParser.parse_known_args(arguments)
		prog._RouteToHandler(parsed)

		self.assertEqual(0, len(nonProcessedArgs), f"Remaining options: {nonProcessedArgs}")
		self.assertIs(prog.handler.__func__, Program.CmdHandler)
		self.assertEqual(1 + 1, len(prog.args.__dict__), f"args: {prog.args.__dict__}")  #: 1+ for 'func' as callback
		self.assertEqual("15", prog.args.count)

		# Checking wrong parameter
		arguments = ["cmd", "-C=16"]

		parsed, nonProcessedArgs = prog.MainParser.parse_known_args(arguments)
		prog._RouteToHandler(parsed)

		self.assertEqual(1, len(nonProcessedArgs), f"Remaining options: {nonProcessedArgs}")
		self.assertListEqual(arguments[1:], nonProcessedArgs)
		self.assertIs(prog.handler.__func__, Program.CmdHandler)
		self.assertEqual(1 + 1, len(prog.args.__dict__), f"args: {prog.args.__dict__}")  #: 1+ for 'func' as callback
		self.assertIsNone(prog.args.count)

	def test_CommandHandler_Long(self) -> None:
		print()

		class Program(ProgramBase):
			@DefaultHandler()
			def HandleDefault(self, args) -> None:
				self.handler = self.HandleDefault
				self.args = args

			@CommandHandler("cmd", help="Command")
			@LongValuedFlag("--count", dest="count", optional=True, help="Number of elements.")
			def CmdHandler(self, args) -> None:
				self.handler = self.CmdHandler
				self.args = args

		prog = Program()

		# Checking long parameter
		arguments = ["cmd", "--count=17"]

		parsed, nonProcessedArgs = prog.MainParser.parse_known_args(arguments)
		prog._RouteToHandler(parsed)

		self.assertEqual(0, len(nonProcessedArgs), f"Remaining options: {nonProcessedArgs}")
		self.assertIs(prog.handler.__func__, Program.CmdHandler)
		self.assertEqual(1 + 1, len(prog.args.__dict__), f"args: {prog.args.__dict__}")  #: 1+ for 'func' as callback
		self.assertEqual("17", prog.args.count)

		# Checking wrong parameter
		arguments = ["cmd", "--cnt=18"]

		parsed, nonProcessedArgs = prog.MainParser.parse_known_args(arguments)
		prog._RouteToHandler(parsed)

		self.assertEqual(1, len(nonProcessedArgs), f"Remaining options: {nonProcessedArgs}")
		self.assertListEqual(arguments[1:], nonProcessedArgs)
		self.assertIs(prog.handler.__func__, Program.CmdHandler)
		self.assertEqual(1 + 1, len(prog.args.__dict__), f"args: {prog.args.__dict__}")  #: 1+ for 'func' as callback
		self.assertIsNone(prog.args.count)


class KeyValueFlags(Testcase):
	"""Every occurrence of a key-value option adds a ``key=value`` pair to a dictionary; it parsed nothing."""

	def test_NamedKeyValuePairsArgument(self) -> None:
		class Program(ProgramBase):
			@DefaultHandler()
			@NamedKeyValuePairsArgument(short="-D", long="--define", dest="defines", help="Define a macro.")
			def HandleDefault(self, args) -> None:
				self.handler = self.HandleDefault
				self.args = args

		prog = Program()

		arguments = ["-DA=1", "-D", "B=2", "--define", "C=3", "--define=D=4=5", "-DE"]
		parsed, nonProcessedArgs = prog.MainParser.parse_known_args(arguments)
		prog._RouteToHandler(parsed)

		self.assertListEqual([], nonProcessedArgs)
		self.assertIs(prog.handler.__func__, Program.HandleDefault)
		self.assertDictEqual({"A": "1", "B": "2", "C": "3", "D": "4=5", "E": None}, prog.args.defines)

	def test_SameKey(self) -> None:
		"""A later value of the same key replaces the earlier one."""
		class Program(ProgramBase):
			@DefaultHandler()
			@ShortKeyValueFlag("-D", dest="defines")
			def HandleDefault(self, args) -> None:
				self.args = args

		prog = Program()
		parsed, _ = prog.MainParser.parse_known_args(["-DA=1", "-DA=2"])
		prog._RouteToHandler(parsed)

		self.assertDictEqual({"A": "2"}, prog.args.defines)

	def test_NotGiven(self) -> None:
		class Program(ProgramBase):
			@DefaultHandler()
			@LongKeyValueFlag("--define", dest="defines")
			def HandleDefault(self, args) -> None:
				self.args = args

		prog = Program()
		parsed, _ = prog.MainParser.parse_known_args([])
		prog._RouteToHandler(parsed)

		self.assertIsNone(prog.args.defines)

	def test_ShortKeyValueFlag(self) -> None:
		class Program(ProgramBase):
			@DefaultHandler()
			@ShortKeyValueFlag("-D", dest="defines")
			def HandleDefault(self, args) -> None:
				self.args = args

		prog = Program()
		parsed, nonProcessedArgs = prog.MainParser.parse_known_args(["-DA=1", "--define", "B=2"])
		prog._RouteToHandler(parsed)

		self.assertDictEqual({"A": "1"}, prog.args.defines)
		self.assertListEqual(["--define", "B=2"], nonProcessedArgs)

	def test_LongKeyValueFlag(self) -> None:
		class Program(ProgramBase):
			@DefaultHandler()
			@LongKeyValueFlag("--define", dest="defines")
			def HandleDefault(self, args) -> None:
				self.args = args

		prog = Program()
		parsed, _ = prog.MainParser.parse_known_args(["--define", "A=1", "--define=B=2"])
		prog._RouteToHandler(parsed)

		self.assertDictEqual({"A": "1", "B": "2"}, prog.args.defines)

	def test_EmptyKey(self) -> None:
		class Program(ProgramBase):
			@DefaultHandler()
			@LongKeyValueFlag("--define", dest="defines")
			def HandleDefault(self, args) -> None:
				self.args = args

		prog = Program()
		with self.assertRaises(ArgumentError) as context:
			_ = prog.MainParser.parse_known_args(["--define", "=1"])

		self.assertEqual("argument --define: expected KEY=VALUE, got '=1'", str(context.exception))

	def test_MetaName(self) -> None:
		class Program(ProgramBase):
			@DefaultHandler()
			@ShortKeyValueFlag("-D", dest="defines", metaName="NAME=VALUE", help="Define a macro.")
			def HandleDefault(self, args) -> None:
				self.args = args

		self.assertIn("-D NAME=VALUE", Program().MainParser.format_help())


class OptionalValuedFlags(Testcase):
	"""An option whose value may be omitted; it parsed no value: ``--color=red`` was an error."""

	def _Program(self) -> Any:
		class Program(ProgramBase):
			@DefaultHandler()
			@OptionalValuedFlag(short="-c", long="--color", dest="color", defaultValue="auto", help="Colorize.")
			def HandleDefault(self, args) -> None:
				self.args = args

		return Program()

	def test_Value(self) -> None:
		for arguments in (["--color=red"], ["--color", "red"], ["-c", "red"]):
			with self.subTest(arguments=arguments):
				prog = self._Program()
				parsed, nonProcessedArgs = prog.MainParser.parse_known_args(arguments)
				prog._RouteToHandler(parsed)

				self.assertListEqual([], nonProcessedArgs)
				self.assertEqual("red", prog.args.color)

	def test_WithoutValue(self) -> None:
		for arguments in (["--color"], ["-c"]):
			with self.subTest(arguments=arguments):
				prog = self._Program()
				parsed, nonProcessedArgs = prog.MainParser.parse_known_args(arguments)
				prog._RouteToHandler(parsed)

				self.assertListEqual([], nonProcessedArgs)
				self.assertEqual("auto", prog.args.color)

	def test_NotGiven(self) -> None:
		prog = self._Program()
		parsed, _ = prog.MainParser.parse_known_args([])
		prog._RouteToHandler(parsed)

		self.assertIsNone(prog.args.color)

	def test_DefaultValue(self) -> None:
		"""Without ``defaultValue``, a bare option passes an empty string, so it differs from the option not given."""
		class Program(ProgramBase):
			@DefaultHandler()
			@LongOptionalValuedFlag("--color", dest="color")
			def HandleDefault(self, args) -> None:
				self.args = args

		prog = Program()
		parsed, _ = prog.MainParser.parse_known_args(["--color"])
		prog._RouteToHandler(parsed)

		self.assertEqual("", prog.args.color)

	def test_ShortOptionalValuedFlag(self) -> None:
		class Program(ProgramBase):
			@DefaultHandler()
			@ShortOptionalValuedFlag("-r", dest="repeat", defaultValue="1")
			def HandleDefault(self, args) -> None:
				self.args = args

		prog = Program()
		parsed, nonProcessedArgs = prog.MainParser.parse_known_args(["-r", "3"])
		prog._RouteToHandler(parsed)

		self.assertListEqual([], nonProcessedArgs)
		self.assertEqual("3", prog.args.repeat)

	def test_LongOptionalValuedFlag(self) -> None:
		class Program(ProgramBase):
			@DefaultHandler()
			@LongOptionalValuedFlag("--repeat", dest="repeat", defaultValue="1")
			def HandleDefault(self, args) -> None:
				self.args = args

		prog = Program()
		parsed, nonProcessedArgs = prog.MainParser.parse_known_args(["--repeat"])
		prog._RouteToHandler(parsed)

		self.assertListEqual([], nonProcessedArgs)
		self.assertEqual("1", prog.args.repeat)

	def test_HelpPage(self) -> None:
		class Program(ProgramBase):
			@DefaultHandler()
			@LongOptionalValuedFlag("--repeat", dest="repeat", metaName="COUNT")
			def HandleDefault(self, args) -> None:
				self.args = args

		self.assertIn("--repeat [COUNT]", Program().MainParser.format_help())


class ValuedFlagLists(Testcase):
	"""Every occurrence of a repeatable valued option appends its value to a list."""

	def test_ValuedFlagList(self) -> None:
		attribute = ValuedFlagList(short="-l", long="--label", dest="labels", metaName="LABEL", help="Add a label.")

		self.assertTupleEqual(("-l", "--label"), attribute.Args)
		self.assertDictEqual(
			{
				"dest":     "labels",
				"action":   "append",
				"metavar":  "LABEL",
				"default":  [],
				"help":     "Add a label.",
				"required": True
			},
			attribute.KWArgs
		)

	def test_ValuedFlagList_Optional(self) -> None:
		attribute = ValuedFlagList(long="--label", dest="labels", optional=True)

		self.assertTupleEqual(("--label", ), attribute.Args)
		self.assertFalse(attribute.KWArgs["required"])

	def test_ShortValuedFlagList(self) -> None:
		attribute = ShortValuedFlagList("-l", dest="labels", metaName="LABEL", optional=True, help="Add a label.")

		self.assertTupleEqual(("-l", ), attribute.Args)
		self.assertEqual("labels", attribute.KWArgs["dest"])
		self.assertEqual("LABEL", attribute.KWArgs["metavar"])
		self.assertFalse(attribute.KWArgs["required"])
		self.assertEqual("Add a label.", attribute.KWArgs["help"])

	def test_LongValuedFlagList(self) -> None:
		attribute = LongValuedFlagList("--label", dest="labels", metaName="LABEL", optional=True, help="Add a label.")

		self.assertTupleEqual(("--label", ), attribute.Args)
		self.assertEqual("labels", attribute.KWArgs["dest"])
		self.assertEqual("LABEL", attribute.KWArgs["metavar"])
		self.assertFalse(attribute.KWArgs["required"])
		self.assertEqual("Add a label.", attribute.KWArgs["help"])

	def test_WrongType(self) -> None:
		for name in ("short", "long", "dest", "metaName", "help"):
			with self.subTest(parameter=name):
				with self.assertRaises(TypeError) as context:
					_ = ValuedFlagList(**{name: 1})

				self.assertEqual(f"Parameter '{name}' is not of type 'str'.", str(context.exception))
				self.assertIn("Got type 'int'.", context.exception.__notes__)

	def test_None_Optional(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = ValuedFlagList(long="--label", optional=None)

		self.assertEqual("Parameter 'optional' is None.", str(context.exception))

	def test_WrongType_Optional(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = ValuedFlagList(long="--label", optional="yes")

		self.assertEqual("Parameter 'optional' is not of type 'bool'.", str(context.exception))
		self.assertIn("Got type 'str'.", context.exception.__notes__)

	def test_Parse(self) -> None:
		class Program(ProgramBase):
			@DefaultHandler()
			@ValuedFlagList(short="-l", long="--label", dest="labels", optional=True)
			def HandleDefault(self, args) -> None:
				self.handler = self.HandleDefault
				self.args =    args

		prog = Program()

		arguments = ["--label=bug", "--label", "uart", "-l", "spi", "-lfpga"]
		parsed, nonProcessedArgs = prog.MainParser.parse_known_args(arguments)
		prog._RouteToHandler(parsed)

		self.assertListEqual([], nonProcessedArgs)
		self.assertIs(prog.handler.__func__, Program.HandleDefault)
		self.assertListEqual(["bug", "uart", "spi", "fpga"], prog.args.labels)

	def test_Parse_NotGiven(self) -> None:
		class Program(ProgramBase):
			@DefaultHandler()
			@LongValuedFlagList("--label", dest="labels", optional=True)
			def HandleDefault(self, args) -> None:
				self.args = args

		prog = Program()
		parsed, _ = prog.MainParser.parse_known_args([])
		prog._RouteToHandler(parsed)

		self.assertListEqual([], prog.args.labels)

	def test_Parse_DefaultIsNotModified(self) -> None:
		"""A parse appending values leaves the default list empty for the next parse."""
		class Program(ProgramBase):
			@DefaultHandler()
			@LongValuedFlagList("--label", dest="labels", optional=True)
			def HandleDefault(self, args) -> None:
				self.args = args

		prog = Program()
		parsed, _ = prog.MainParser.parse_known_args(["--label=bug"])
		prog._RouteToHandler(parsed)

		self.assertListEqual(["bug"], prog.args.labels)

		parsed, _ = prog.MainParser.parse_known_args([])
		prog._RouteToHandler(parsed)

		self.assertListEqual([], prog.args.labels)

	def test_Parse_Required(self) -> None:
		class Program(ProgramBase):
			@DefaultHandler()
			@LongValuedFlagList("--label", dest="labels")
			def HandleDefault(self, args) -> None:
				self.args = args

		prog = Program()
		parsed, _ = prog.MainParser.parse_known_args(["--label=bug"])
		prog._RouteToHandler(parsed)

		self.assertListEqual(["bug"], prog.args.labels)

	def test_ShortValuedFlagList_Parse(self) -> None:
		class Program(ProgramBase):
			@DefaultHandler()
			@ShortValuedFlagList("-l", dest="labels", optional=True)
			def HandleDefault(self, args) -> None:
				self.args = args

		prog = Program()
		parsed, nonProcessedArgs = prog.MainParser.parse_known_args(["-l", "bug", "--label=uart"])
		prog._RouteToHandler(parsed)

		self.assertListEqual(["bug"], prog.args.labels)
		self.assertListEqual(["--label=uart"], nonProcessedArgs)

	def test_CommandHandler(self) -> None:
		class Program(ProgramBase):
			@DefaultHandler()
			def HandleDefault(self, args) -> None:
				self.handler = self.HandleDefault
				self.args =    args

			@CommandHandler("add", help="Add an item.")
			@LongValuedFlagList("--label", dest="labels", optional=True)
			def HandleAdd(self, args) -> None:
				self.handler = self.HandleAdd
				self.args =    args

		prog = Program()
		parsed, nonProcessedArgs = prog.MainParser.parse_known_args(["add", "--label=bug", "--label=uart"])
		prog._RouteToHandler(parsed)

		self.assertListEqual([], nonProcessedArgs)
		self.assertIs(prog.handler.__func__, Program.HandleAdd)
		self.assertListEqual(["bug", "uart"], prog.args.labels)

	def test_HelpPage(self) -> None:
		class Program(ProgramBase):
			@DefaultHandler()
			@LongValuedFlagList("--label", dest="labels", metaName="LABEL", optional=True, help="Add a label.")
			def HandleDefault(self, args) -> None:
				self.args = args

		self.assertIn("--label LABEL", Program().MainParser.format_help())


class RunArguments(Testcase):
	"""'Run()' parses a given argument list or 'sys.argv', and rejects arguments no parser knows."""

	def _Program(self, allowUnknownArguments: bool = True) -> Any:
		class Program(ProgramBase):
			@DefaultHandler()
			@FlagArgument(short="-v", long="--verbose", dest="verbose", help="Show verbose messages.")
			def HandleDefault(self, args) -> None:
				self.handler = self.HandleDefault
				self.args =    args

			@CommandHandler("new-user", help="Add a new user.")
			@StringArgument(dest="username", metaName="username", help="Name of the new user.")
			@LongValuedFlag("--quota", dest="quota", optional=True, help="Max usable disk space.")
			def NewUserHandler(self, args) -> None:
				self.handler = self.NewUserHandler
				self.args =    args

		return Program(allowUnknownArguments)

	def test_Run(self) -> None:
		prog = self._Program(False)
		prog.Run(["-v"], enableAutoComplete=False)

		self.assertFalse(prog.AllowUnknownArguments)
		self.assertEqual("HandleDefault", prog.handler.__name__)
		self.assertTrue(prog.args.verbose)
		self.assertFalse(hasattr(prog.args, "unknown"))

	def test_Run_Command(self) -> None:
		prog = self._Program()
		prog.Run(["new-user", "alice", "--quota=17"], enableAutoComplete=False)

		self.assertEqual("NewUserHandler", prog.handler.__name__)
		self.assertEqual("alice", prog.args.username)
		self.assertEqual("17", prog.args.quota)

	def test_Run_Tuple(self) -> None:
		prog = self._Program()
		prog.Run(("new-user", "alice"), enableAutoComplete=False)

		self.assertEqual("NewUserHandler", prog.handler.__name__)
		self.assertEqual("alice", prog.args.username)

	@patch("sys.argv", ["Program.py", "new-user", "bob"])
	def test_Run_SysArgv(self) -> None:
		prog = self._Program()
		prog.Run(enableAutoComplete=False)

		self.assertEqual("NewUserHandler", prog.handler.__name__)
		self.assertEqual("bob", prog.args.username)

	def test_Run_Default(self) -> None:
		"""Unknown arguments are allowed by default and passed to the handler method."""
		prog = self._Program()
		prog.Run(["-v", "--extra"], enableAutoComplete=False)

		self.assertTrue(prog.AllowUnknownArguments)
		self.assertTrue(prog.args.verbose)
		self.assertListEqual(["--extra"], prog.args.unknown)

	def test_Run_EnableAutoComplete_Positional(self) -> None:
		"""A bool as first positional parameter is taken as 'enableAutoComplete' (earlier call form)."""
		from unittest.mock import patch

		prog = self._Program()
		with patch("sys.argv", ["Program.py", "-v"]):
			prog.Run(False)

		self.assertTrue(prog.args.verbose)
		self.assertListEqual([], prog.args.unknown)

	def test_Run_UnknownArgument(self) -> None:
		prog = self._Program(False)
		with self.assertRaises(ArgumentError) as context:
			prog.Run(["--verbos"], enableAutoComplete=False)

		self.assertEqual("unrecognized arguments: --verbos", str(context.exception))
		self.assertFalse(hasattr(prog, "handler"))

	def test_Run_UnknownArgument_Command(self) -> None:
		prog = self._Program(False)
		with self.assertRaises(ArgumentError) as context:
			prog.Run(["new-user", "alice", "--qouta=17", "carol"], enableAutoComplete=False)

		self.assertEqual("unrecognized arguments: --qouta=17 carol", str(context.exception))
		self.assertFalse(hasattr(prog, "handler"))

	def test_Run_UnknownArgument_ExitOnError(self) -> None:
		class Program(ArgParseHelperMixin):
			args: Any

			def __init__(self) -> None:
				super().__init__(False, prog="Program.py", exit_on_error=True)

			@DefaultHandler()
			def HandleDefault(self, args) -> None:
				self.args = args

		prog = Program()
		with redirect_stderr(StringIO()) as stderr:
			with self.assertRaises(SystemExit) as context:
				prog.Run(["--verbose"], enableAutoComplete=False)

		self.assertEqual(2, context.exception.code)
		self.assertIn("Program.py: error: unrecognized arguments: --verbose", stderr.getvalue())

	def test_Run_AllowUnknownArguments(self) -> None:
		class Program(ArgParseHelperMixin):
			args: Any

			def __init__(self) -> None:
				super().__init__(True, prog="Program.py")

			@DefaultHandler()
			@FlagArgument(short="-v", long="--verbose", dest="verbose", help="Show verbose messages.")
			def HandleDefault(self, args) -> None:
				self.args = args

		prog = Program()
		prog.Run(["-v", "--lable=bug", "extra"], enableAutoComplete=False)

		self.assertTrue(prog.AllowUnknownArguments)
		self.assertTrue(prog.args.verbose)
		self.assertListEqual(["--lable=bug", "extra"], prog.args.unknown)

		prog.Run([], enableAutoComplete=False)

		self.assertFalse(prog.args.verbose)
		self.assertListEqual([], prog.args.unknown)

	def test_AllowUnknownArguments_None(self) -> None:
		class Program(ArgParseHelperMixin):
			def __init__(self) -> None:
				super().__init__(None, prog="Program.py")

		with self.assertRaises(ValueError) as context:
			_ = Program()

		self.assertEqual("Parameter 'allowUnknownArguments' is None.", str(context.exception))

	def test_AllowUnknownArguments_WrongType(self) -> None:
		class Program(ArgParseHelperMixin):
			def __init__(self) -> None:
				super().__init__("yes", prog="Program.py")

		with self.assertRaises(TypeError) as context:
			_ = Program()

		self.assertEqual("Parameter 'allowUnknownArguments' is not of type 'bool'.", str(context.exception))
		self.assertIn("Got type 'str'.", context.exception.__notes__)

	def test_Run_WrongType(self) -> None:
		for argv in ("-v", 1):
			with self.subTest(argv=argv):
				with self.assertRaises(TypeError) as context:
					self._Program().Run(argv)

				self.assertEqual("Parameter 'argv' is not a sequence of strings.", str(context.exception))
				self.assertIn(f"Got type '{type(argv).__name__}'.", context.exception.__notes__)

	def test_Run_None_EnableAutoComplete(self) -> None:
		with self.assertRaises(ValueError) as context:
			self._Program().Run([], enableAutoComplete=None)

		self.assertEqual("Parameter 'enableAutoComplete' is None.", str(context.exception))

	def test_Run_WrongType_EnableAutoComplete(self) -> None:
		with self.assertRaises(TypeError) as context:
			self._Program().Run([], enableAutoComplete="yes")

		self.assertEqual("Parameter 'enableAutoComplete' is not of type 'bool'.", str(context.exception))
		self.assertIn("Got type 'str'.", context.exception.__notes__)


class CommandErrors(Testcase):
	"""Errors in a command's own arguments are reported like those of the main parser (``exit_on_error``)."""

	def _Program(self, exitOnError: bool = False, commandExitOnError: Any = None) -> Any:
		commandArguments = {} if commandExitOnError is None else {"exit_on_error": commandExitOnError}

		class Program(ArgParseHelperMixin):
			args: Any

			def __init__(self) -> None:
				super().__init__(False, prog="Program.py", exit_on_error=exitOnError)

			@DefaultHandler()
			def HandleDefault(self, args) -> None:
				self.args = args

			@CommandHandler("add", help="Add an item.", **commandArguments)
			@LongValuedFlag("--title", dest="title", metaName="TEXT", help="Title.")
			def HandleAdd(self, args) -> None:
				self.args = args

		return Program()

	def test_UnknownArgument(self) -> None:
		with self.assertRaises(ArgumentError) as context:
			self._Program().Run(["add", "--title=x", "--nothing"], enableAutoComplete=False)

		self.assertEqual("unrecognized arguments: --nothing", str(context.exception))
		self.assertEqual(1, len(context.exception.__notes__))
		self.assertRegex(context.exception.__notes__[0], r"^usage: \S.* add \[-h\] --title TEXT$")

	def test_UnknownCommand(self) -> None:
		with self.assertRaises(ArgumentError) as context:
			self._Program().Run(["nothing"], enableAutoComplete=False)

		self.assertTrue(str(context.exception).startswith("argument {add}: invalid choice: 'nothing'"))
		self.assertEqual(1, len(context.exception.__notes__))
		self.assertRegex(context.exception.__notes__[0], r"^usage: \S.* \{add\} \.\.\.$")

	def test_UnknownCommand_SysArgv(self) -> None:
		"""Without parameter 'argv', the command is looked up in the program's command line."""
		with (
			patch("sys.argv", ["program", "add", "--title=x", "--nothing"]),
			self.assertRaises(ArgumentError) as context
		):
			self._Program().Run(enableAutoComplete=False)

		self.assertIn(" add ", context.exception.__notes__[0])

	def test_MissingValue(self) -> None:
		with self.assertRaises(ArgumentError) as context:
			self._Program().Run(["add", "--title"], enableAutoComplete=False)

		self.assertEqual("argument --title: expected one argument", str(context.exception))

	@skipIf(version_info < (3, 12, 5), "argparse exits for a missing required argument (CPython gh-121018).")
	def test_MissingRequired(self) -> None:
		with self.assertRaises(ArgumentError) as context:
			self._Program().Run(["add"], enableAutoComplete=False)

		self.assertEqual("the following arguments are required: --title", str(context.exception))

	def test_ExitOnError(self) -> None:
		with redirect_stderr(StringIO()) as stderr:
			with self.assertRaises(SystemExit) as context:
				self._Program(exitOnError=True).Run(["add", "--title"], enableAutoComplete=False)

		self.assertEqual(2, context.exception.code)
		self.assertIn("Program.py add: error: argument --title: expected one argument", stderr.getvalue())

	def test_CommandSetting(self) -> None:
		with redirect_stderr(StringIO()):
			with self.assertRaises(SystemExit) as context:
				self._Program(commandExitOnError=True).Run(["add", "--title"], enableAutoComplete=False)

		self.assertEqual(2, context.exception.code)


RepoOptions = ComposeArguments(
	lambda: LongValuedFlag("--repo", dest="repo", metaName="NAME", optional=True, help="Repository."),
	lambda: LongValuedFlag("--dir", dest="dir", metaName="DIR", optional=True, help="Data directory.")
)

ListOptions = ComposeArguments(
	RepoOptions,
	lambda: LongFlag("--all", dest="all", help="Include closed items.")
)


class ComposedArguments(Testcase):
	"""A composition of argument attributes is declared once and decorates several handler methods."""

	def test_Empty(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = ComposeArguments()

		self.assertEqual("Parameter 'factories' is empty.", str(context.exception))

	def test_AttributeInstance(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = ComposeArguments(LongFlag("--all", dest="all"))

		self.assertEqual(
			"Parameter 'factories' contains an attribute instead of a factory creating it.",
			str(context.exception)
		)
		self.assertIn("Got type 'pyTooling.Attributes.ArgParse.Flag.LongFlag'.", context.exception.__notes__)

	def test_NotCallable(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = ComposeArguments(lambda: LongFlag("--all", dest="all"), "--repo")

		self.assertEqual("Parameter 'factories' contains an element, which is not callable.", str(context.exception))
		self.assertIn("Got type 'str'.", context.exception.__notes__)

	def test_FactoryResult(self) -> None:
		composition = ComposeArguments(lambda: "--all")

		with self.assertRaises(TypeError) as context:
			class Program(ProgramBase):
				@DefaultHandler()
				@composition
				def HandleDefault(self, args) -> None:
					pass

		self.assertEqual("Factory didn't create a command line argument attribute.", str(context.exception))
		self.assertIn("Got type 'str'.", context.exception.__notes__)

	def test_Commands(self) -> None:
		class Program(ProgramBase):
			@DefaultHandler()
			def HandleDefault(self, args) -> None:
				self.handler = self.HandleDefault
				self.args =    args

			@CommandHandler("list", help="List items.")
			@RepoOptions
			def HandleList(self, args) -> None:
				self.handler = self.HandleList
				self.args =    args

			@CommandHandler("show", help="Show an item.")
			@RepoOptions
			@StringArgument(dest="id", metaName="ID", help="Item to show.")
			def HandleShow(self, args) -> None:
				self.handler = self.HandleShow
				self.args =    args

		prog = Program()
		parsed, nonProcessedArgs = prog.MainParser.parse_known_args(["list", "--repo=pyTooling", "--dir=data"])
		prog._RouteToHandler(parsed)

		self.assertListEqual([], nonProcessedArgs)
		self.assertIs(prog.handler.__func__, Program.HandleList)
		self.assertEqual("pyTooling", prog.args.repo)
		self.assertEqual("data", prog.args.dir)

		parsed, nonProcessedArgs = prog.MainParser.parse_known_args(["show", "--repo=pyVHDLModel", "T1"])
		prog._RouteToHandler(parsed)

		self.assertListEqual([], nonProcessedArgs)
		self.assertIs(prog.handler.__func__, Program.HandleShow)
		self.assertEqual("pyVHDLModel", prog.args.repo)
		self.assertIsNone(prog.args.dir)
		self.assertEqual("T1", prog.args.id)

	def test_NewInstances(self) -> None:
		"""Each decorated method gets its own attribute instances."""
		class Program(ProgramBase):
			@CommandHandler("list", help="List items.")
			@RepoOptions
			def HandleList(self, args) -> None:
				pass

			@CommandHandler("show", help="Show an item.")
			@RepoOptions
			def HandleShow(self, args) -> None:
				pass

		listAttributes = CommandLineArgument.GetAttributes(Program.HandleList)
		showAttributes = CommandLineArgument.GetAttributes(Program.HandleShow)

		self.assertEqual(2, len(listAttributes))
		self.assertEqual(2, len(showAttributes))
		for listAttribute, showAttribute in zip(listAttributes, showAttributes):
			self.assertIsNot(listAttribute, showAttribute)
			self.assertTupleEqual(listAttribute.Args, showAttribute.Args)

	def test_Order(self) -> None:
		"""The attributes are applied in the written order, and placed where the composition is written."""
		class Program(ProgramBase):
			@CommandHandler("list", help="List items.")
			@LongFlag("--first", dest="first")
			@ListOptions
			@LongFlag("--last", dest="last")
			def HandleList(self, args) -> None:
				pass

		attributes = CommandLineArgument.GetAttributes(Program.HandleList)

		self.assertListEqual(
			["--first", "--repo", "--dir", "--all", "--last"],
			[attribute.Args[0] for attribute in attributes]
		)

		helpPage = Program().SubParsers["list"].format_help()
		self.assertLess(helpPage.index("--first"), helpPage.index("--repo"))
		self.assertLess(helpPage.index("--repo"), helpPage.index("--dir"))
		self.assertLess(helpPage.index("--dir"), helpPage.index("--all"))
		self.assertLess(helpPage.index("--all"), helpPage.index("--last"))

	def test_Nested(self) -> None:
		class Program(ProgramBase):
			@DefaultHandler()
			@ListOptions
			def HandleDefault(self, args) -> None:
				self.args = args

		prog = Program()
		parsed, nonProcessedArgs = prog.MainParser.parse_known_args(["--all", "--repo=pyTooling"])
		prog._RouteToHandler(parsed)

		self.assertListEqual([], nonProcessedArgs)
		self.assertTrue(prog.args.all)
		self.assertEqual("pyTooling", prog.args.repo)
		self.assertIsNone(prog.args.dir)


class Program(ProgramBase, mixin=True):
	@DefaultHandler()
	@FlagArgument(short="-v", long="--verbose", dest="verbose", help="Show verbose messages.")
	def HandleDefault(self, args) -> None:
		self.handler = self.HandleDefault
		self.args = args

	@CommandHandler("new-user", help="Add a new user.")
	@StringArgument(dest="username", metaName="username", help="Name of the new user.")
	@LongValuedFlag("--quota", dest="quota", help="Max usable disk space.")
	def NewUserHandler(self, args) -> None:
		self.handler = self.NewUserHandler
		self.args = args

	@CommandHandler("delete-user", help="Delete a user.")
	@StringArgument(dest="username", metaName="username", help="Name of the new user.")
	@FlagArgument(short="-f", long="--force", dest="force", help="Ignore internal checks.")
	def DeleteUserHandler(self, args) -> None:
		self.handler = self.DeleteUserHandler
		self.args = args

	@CommandHandler("list-user", help="Add a new user.")
	def ListUserHandler(self, args) -> None:
		self.handler = self.ListUserHandler
		self.args = args


class UserManager(Testcase):
	def test_UserManager(self) -> None:
		print()

		class Application(Program):
			pass

		app = Application()

		# Checking long parameter
		arguments = ["new-user", "username", "--quota=17"]

		parsed, nonProcessedArgs = app.MainParser.parse_known_args(arguments)
		app._RouteToHandler(parsed)

		self.assertEqual(0, len(nonProcessedArgs), f"Remaining options: {nonProcessedArgs}")
		self.assertIs(app.handler.__func__, Program.NewUserHandler)
		self.assertEqual(3 + 1, len(app.args.__dict__), f"args: {app.args.__dict__}")  #: 1+ for 'func' as callback
		self.assertEqual("17", app.args.quota)


class Application(TerminalApplication, Program):
	HEADLINE = "Application"

	def __init__(self) -> None:
		super().__init__()
		Program.__init__(self)

	def Run(self) -> NoReturn:
		returnCode = 0
		try:
			super().Run()  # todo: enableAutoComplete ??
		except ArgumentError as ex:
			self._PrintHeadline()
			self.WriteError(ex.message)
			returnCode = 2

		self.Exit(returnCode)


class MockedUserManager(Testcase):
	@staticmethod
	def _PrintToStdOutAndStdErr(out: StringIO, err: StringIO, stdoutEnd: str = "") -> Tuple[str, str]:
		out.seek(0)
		err.seek(0)

		stdout = out.read()
		stderr = err.read()

		print("-- STDOUT " + "-" * 70)
		print(stdout, end=stdoutEnd)
		if len(stderr) > 0:
			print("-- STDERR " + "-" * 70)
			print(stderr, end="")
		print("-" * 80)

		return stdout, stderr

	@patch("sys.argv", ["help", "expand"])
	def test_HelpForExport(self) -> None:
		print()

		app = Application()
		app._stdout, app._stderr = out, err = StringIO(), StringIO()
		with self.assertRaises(SystemExit) as ctx:
			app.Run()

		stdout, stderr = self._PrintToStdOutAndStdErr(out, err)

		self.assertEqual(2, ctx.exception.code)
		self.assertIn("Application", stdout)
		# self.assertIn(f"usage: {PROGRAM}", stdout)
		# self.assertIn(f"usage: {PROGRAM}", stderr)
		self.assertEqual("", stderr)


class PrintHelpWithoutATerminal(Testcase):
	"""'_PrintHelp()' writes through the 'Write***' methods, which 'ArgParseHelperMixin' alone does not provide."""

	def test_ReportsTheMissingMembers(self) -> None:
		class Application(ArgParseHelperMixin):
			pass

		with self.assertRaises(UnfulfilledExpectationError) as exceptionCapture:
			Application(prog="app")._PrintHelp("unknown")

		self.assertEqual(
			"Method 'Application._PrintHelp()' expects members this class doesn't provide.",
			str(exceptionCapture.exception)
		)
		self.assertIn("Missing 'WriteToStdOut'.", exceptionCapture.exception.__notes__)
		self.assertIn("Missing 'WriteWarning'.", exceptionCapture.exception.__notes__)
		self.assertIn("Missing 'WriteError'.", exceptionCapture.exception.__notes__)

	def test_TheMixinIsOtherwiseUsable(self) -> None:
		"""Only the one method that needs a terminal is rejected; parsing works."""

		class Application(ArgParseHelperMixin):
			pass

		application = Application(prog="app")

		self.assertIsNotNone(application.MainParser)

	def test_WithATerminalTheOriginalMethodIsRestored(self) -> None:
		from pyTooling.TerminalUI import TerminalApplication

		class Application(TerminalApplication, ArgParseHelperMixin):    # own class: the base class is a singleton
			pass

		self.assertFalse(hasattr(Application._PrintHelp, "__raises_unfulfilled_expectation_error__"))


class ClosedPipe(StringIO):
	"""A stream, whose reader has closed it."""

	def write(self, message: str) -> int:
		raise BrokenPipeError(32, "Broken pipe")


class PrintHelp(Testcase):
	"""'_PrintHelp()' formats the help page with argparse and writes it through 'WriteToStdOut()' (#805)."""

	@staticmethod
	def _Application() -> TerminalApplication:
		class Application(TerminalApplication, ArgParseHelperMixin):    # own class per test: the base class is a singleton
			def __init__(self) -> None:
				TerminalApplication.__init__(self)
				ArgParseHelperMixin.__init__(self, prog="app", add_help=False)

			@CommandHandler("list", help="List something.")
			def HandleList(self, args: Namespace) -> None:
				pass

		application =         Application()
		application._stdout = StringIO()
		application._stderr = StringIO()
		return application

	def test_MainParser(self) -> None:
		application = self._Application()
		with redirect_stdout(StringIO()) as terminal:
			application._PrintHelp()

		self.assertIn("usage: app", application._stdout.getvalue())
		self.assertEqual("", terminal.getvalue())

	def test_Command(self) -> None:
		application = self._Application()
		with redirect_stdout(StringIO()) as terminal:
			application._PrintHelp("list")

		self.assertIn("usage: app list", application._stdout.getvalue())
		self.assertEqual("", terminal.getvalue())

	def test_Command_Unknown(self) -> None:
		application = self._Application()
		application._PrintHelp("unknown")

		self.assertIn("Command unknown is unknown.", application._stdout.getvalue() + application._stderr.getvalue())

	def test_Quiet(self) -> None:
		"""The help page is what the user asked for: quiet mode doesn't suppress it."""
		application =        self._Application()
		application._quiet = True
		application._PrintHelp()

		self.assertIn("usage: app", application._stdout.getvalue())

	def test_ClosedPipe(self) -> None:
		"""A pipe closed by its reader isn't ignored, like argparse's print_help() does."""
		application =         self._Application()
		application._stdout = ClosedPipe()

		with self.assertRaises(BrokenPipeError):
			application._PrintHelp()


class ReportFormat(StringEnum):
	"""An option with two formats and a default."""

	JSON = "json"
	YAML = "yaml"

	DEFAULT = JSON


class UndecidedFormat(StringEnum):
	"""An option that insists on being told, because it declares no default."""

	Binary = "binary"


class SplitFormat(Testcase):
	def test_Format(self) -> None:
		self.assertEqual((ReportFormat.YAML, Path("report.txt")), splitFormat("yaml:report.txt", ReportFormat))

	def test_NoFormat(self) -> None:
		"""A value naming none gets the enumeration's default."""
		self.assertEqual((ReportFormat.JSON, Path("reports/report.txt")),
		                 splitFormat("reports/report.txt", ReportFormat))

	def test_NoFormat_SuffixIsIgnored(self) -> None:
		"""The suffix doesn't name the format: a '.yaml' file without a format gets the default."""
		self.assertEqual((ReportFormat.JSON, Path("report.yaml")), splitFormat("report.yaml", ReportFormat))

	def test_NoFormat_NoDefault(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = splitFormat("dump.bin", UndecidedFormat)

		self.assertEqual("'dump.bin' names no format, and UndecidedFormat has no default.", str(context.exception))
		self.assertIn("Write '<format>:dump.bin' with one of: binary.", context.exception.__notes__)

	def test_NoDefault_FormatNamed(self) -> None:
		self.assertEqual((UndecidedFormat.Binary, Path("dump.bin")), splitFormat("binary:dump.bin", UndecidedFormat))

	def test_WindowsDrive(self) -> None:
		"""A format is more than one character long, so a drive letter stays part of the path."""
		value = r"C:\report\out.json"

		fileFormat, file = splitFormat(value, ReportFormat)

		self.assertIs(ReportFormat.DEFAULT, fileFormat)
		self.assertEqual(Path(value), file, "The whole value is the path, so the drive is still on it.")

	def test_ColonBelowADirectory(self) -> None:
		fileFormat, file = splitFormat("reports/run:2/out.json", ReportFormat)

		self.assertIs(ReportFormat.DEFAULT, fileFormat)
		self.assertEqual(Path("reports/run:2/out.json"), file)

	def test_UnknownFormat(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = splitFormat("xml:report.xml", ReportFormat)

		self.assertEqual("'xml' is not a valid ReportFormat.", str(context.exception))
		self.assertIn("Allowed values: json, yaml.", context.exception.__notes__)

	def test_None(self) -> None:
		with self.assertRaises(ValueError) as context:
			_ = splitFormat(None, ReportFormat)

		self.assertEqual("Parameter 'value' is None.", str(context.exception))

	def test_WrongType(self) -> None:
		with self.assertRaises(TypeError) as context:
			_ = splitFormat(5, ReportFormat)

		self.assertEqual("Parameter 'value' is not of type 'str'.", str(context.exception))
		self.assertIn("Got type 'int'.", context.exception.__notes__)
