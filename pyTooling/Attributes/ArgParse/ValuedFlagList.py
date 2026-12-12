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
Attributes describing options carrying a value, which may be given several times, like ``--label=bug --label=uart``.

The values are collected into a list and passed to the handler method as one parameter.
"""
from typing import Optional as Nullable

from pyTooling.Decorators                   import export
from pyTooling.Common                       import getFullyQualifiedName
from pyTooling.Attributes.ArgParse.Argument import NamedAndValuedArgument


@export
class ValuedFlagList(NamedAndValuedArgument):
	"""
	Defines a switch argument with a value, which may be given several times, like ``--label=bug --label=uart``.

	Some of the named parameters passed to :meth:`~argparse.ArgumentParser.add_argument` are predefined (or overwritten),
	so every occurrence of the option appends its value to a list, which is passed to the registered handler method. The
	list keeps the order of the command line, and it's empty, if the option isn't given.
	"""

	def __init__(
		self,
		short:    Nullable[str] = None,
		long:     Nullable[str] = None,
		dest:     Nullable[str] = None,
		metaName: Nullable[str] = None,
		optional: bool = False,
		help:     Nullable[str] = None
	) -> None:
		"""
		Initializes a flag argument taking a value, which may be given several times.

		.. admonition:: ArgParse parameterization

		   :meth:`~argparse.ArgumentParser.add_argument` is called with the option strings from ``short`` and ``long``
		   as positional parameters, and with these named parameters:

		   * ``dest=dest``
		   * ``action="append"``
		   * ``metavar=metaName``
		   * ``default=[]``
		   * ``help=help``
		   * ``required=not optional``

		   ``action="append"`` adds each value to a list: ``--label=bug --label uart`` passes ``["bug", "uart"]`` to the
		   handler method. argparse copies the default list before appending to it.

		:param short:       Optional, short option name including the dash, e.g. ``"-l"``. Default: ``None``.
		:param long:        Optional, long option name including the dashes, e.g. ``"--label"``. Default: ``None``.
		:param dest:        Optional, name the list of values is stored under in the :class:`~argparse.Namespace`, and the
		                    name the handler method reads it by. Default: ``None``.
		:param metaName:    Optional, name shown for the value in the help page (``metavar``). Default: ``None``.
		:param optional:    Optional, if ``True``, the option may be omitted; otherwise it's required at least once.
		                    Default: ``False``.
		:param help:        Optional, help text shown for this argument in the help page. Default: ``None``.
		:raises TypeError:  If parameter 'short' is not of type :class:`str`.
		:raises TypeError:  If parameter 'long' is not of type :class:`str`.
		:raises TypeError:  If parameter 'dest' is not of type :class:`str`.
		:raises TypeError:  If parameter 'metaName' is not of type :class:`str`.
		:raises ValueError: If parameter 'optional' is ``None``.
		:raises TypeError:  If parameter 'optional' is not of type :class:`bool`.
		:raises TypeError:  If parameter 'help' is not of type :class:`str`.
		"""
		args = []
		for name, value in (
			("short", short),
			("long",  long)
		):
			if value is not None:
				if not isinstance(value, str):
					ex = TypeError(f"Parameter '{name}' is not of type 'str'.")
					ex.add_note(f"Got type '{getFullyQualifiedName(value)}'.")
					raise ex

				args.append(value)

		for name, value in (
			("dest",     dest),
			("metaName", metaName)
		):
			if value is not None and not isinstance(value, str):
				ex = TypeError(f"Parameter '{name}' is not of type 'str'.")
				ex.add_note(f"Got type '{getFullyQualifiedName(value)}'.")
				raise ex

		if optional is None:
			raise ValueError("Parameter 'optional' is None.")
		elif not isinstance(optional, bool):
			ex = TypeError("Parameter 'optional' is not of type 'bool'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(optional)}'.")
			raise ex

		if help is not None and not isinstance(help, str):
			ex = TypeError("Parameter 'help' is not of type 'str'.")
			ex.add_note(f"Got type '{getFullyQualifiedName(help)}'.")
			raise ex

		kwargs = {
			"dest":     dest,
			"action":   "append",
			"metavar":  metaName,
			"default":  [],
			"help":     help,
			"required": not optional
		}
		super().__init__(*args, **kwargs)


@export
class ShortValuedFlagList(ValuedFlagList):
	"""Defines a switch argument with a value in short form, which may be given several times, like ``-l bug -l uart``."""

	def __init__(
		self,
		short:    Nullable[str] = None,
		dest:     Nullable[str] = None,
		metaName: Nullable[str] = None,
		optional: bool = False,
		help:     Nullable[str] = None
	) -> None:
		"""
		Initialize a switch argument with a value in its short form, which may be given several times.

		:param short:    Optional, short form of the option, including its dash, e.g. :pycode:`short="-l"`.
		:param dest:     Optional, name of the parameter the list of values is passed to the handler method as.
		:param metaName: Optional, name of the value in the help page.
		:param optional: Optional, if ``True``, the option may be omitted.
		:param help:     Optional, help text of the option, displayed in the help page.
		"""
		super().__init__(short=short, dest=dest, metaName=metaName, optional=optional, help=help)


@export
class LongValuedFlagList(ValuedFlagList):
	"""Defines a switch argument with a value in long form, which may be given several times, like ``--label=bug``."""

	def __init__(
		self,
		long:     Nullable[str] = None,
		dest:     Nullable[str] = None,
		metaName: Nullable[str] = None,
		optional: bool = False,
		help:     Nullable[str] = None
	) -> None:
		"""
		Initialize a switch argument with a value in its long form, which may be given several times.

		:param long:     Optional, long form of the option, including its dashes, e.g. :pycode:`long="--label"`.
		:param dest:     Optional, name of the parameter the list of values is passed to the handler method as.
		:param metaName: Optional, name of the value in the help page.
		:param optional: Optional, if ``True``, the option may be omitted.
		:param help:     Optional, help text of the option, displayed in the help page.
		"""
		super().__init__(long=long, dest=dest, metaName=metaName, optional=optional, help=help)
