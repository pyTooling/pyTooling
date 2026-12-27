# ==================================================================================================================== #
#             _____           _ _               ____  _       _    __                                                  #
#  _ __  _   |_   _|__   ___ | (_)_ __   __ _  |  _ \| | __ _| |_ / _| ___  _ __ _ __ ___                              #
# | '_ \| | | || |/ _ \ / _ \| | | '_ \ / _` | | |_) | |/ _` | __| |_ / _ \| '__| '_ ` _ \                             #
# | |_) | |_| || | (_) | (_) | | | | | | (_| |_|  __/| | (_| | |_|  _| (_) | |  | | | | | |                            #
# | .__/ \__, ||_|\___/ \___/|_|_|_| |_|\__, (_)_|   |_|\__,_|\__|_|  \___/|_|  |_| |_| |_|                            #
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
Common platform information gathered from various sources.

.. hint::

   See :ref:`high-level help <COMMON/Platform>` for explanations and usage examples.

.. seealso::

   :mod:`pyTooling.Process`
      |rarr| Information about the running process, independent of the platform.
   :mod:`pyTooling.Filesystem`
      |rarr| Filesystem statistics, whose path style depends on the platform.
"""
import os
import platform
import sys
import sysconfig
from enum                  import Flag, Enum

from pyTooling.Decorators  import export, readonly
from pyTooling.Exceptions  import ToolingException
from pyTooling.MetaClasses import ExtendedType
from pyTooling.Versioning  import PythonVersion


__all__ = ["CurrentPlatform"]


_PythonVersion = PythonVersion
"""
Alias of :class:`~pyTooling.Versioning.PythonVersion` for annotations in a class with a property named
``PythonVersion``, which the class body binds.
"""


@export
class PlatformError(ToolingException):
	"""Base-exception of all exceptions raised by :mod:`pyTooling.Platform`."""


@export
class UnknownPlatformError(PlatformError):
	"""
	Base-class of the exceptions raised by :class:`Platform` when the platform can't be determined.

	For debugging purposes, a list of system properties from various APIs is added as notes to this exception to ease
	debugging unknown or new platforms.

	.. seealso::

	   :exc:`UnknownOperatingSystemError`
	      |rarr| The operating system is unknown.
	   :exc:`UnknownEnvironmentError`
	      |rarr| The environment on a known operating system is unknown.
	   :exc:`UnknownArchitectureError`
	      |rarr| The processor architecture is unknown.
	"""

	_unknownValue: str  #: Value reported by the system, which pyTooling doesn't know.

	def __init__(self, message: str, /, *, unknownValue: str) -> None:
		"""
		Initialize a new :class:`UnknownPlatformError` instance and add notes with further debugging information.

		:param message:      The exception's message.
		:param unknownValue: The value reported by the system, which pyTooling doesn't know (e.g. an
		                     architecture or a platform name).
		"""
		super().__init__(message)
		self._unknownValue = unknownValue

		self.add_note(f"os.name:                {os.name}")
		self.add_note(f"platform.system:        {platform.system()}")
		self.add_note(f"platform.machine:       {platform.machine()}")
		self.add_note(f"platform.architecture:  {platform.architecture()}")
		self.add_note(f"sys.platform:           {sys.platform}")
		self.add_note(f"sysconfig.get_platform: {sysconfig.get_platform()}")

	@readonly
	def UnknownValue(self) -> str:
		"""
		Read-only property to access the value reported by the system, which pyTooling doesn't know (:attr:`_unknownValue`).

		:returns: The unknown value.
		"""
		return self._unknownValue


@export
class UnknownOperatingSystemError(UnknownPlatformError):
	"""
	The exception is raised by :class:`Platform` when the operating system is unknown.

	The unknown value is :data:`os.name`.
	"""


@export
class UnknownEnvironmentError(UnknownPlatformError):
	"""
	The exception is raised by :class:`Platform` when the environment on a known operating system is unknown.

	The unknown value is :data:`sys.platform` on a POSIX system, or the platform :func:`sysconfig.get_platform` returns
	on Windows.
	"""


@export
class UnknownArchitectureError(UnknownPlatformError):
	"""
	The exception is raised by :class:`Platform` when the processor architecture is unknown.

	The unknown value is the machine :func:`platform.machine` returns, or the platform :func:`sysconfig.get_platform`
	returns, if it names the architecture (native Linux, MSYS2).
	"""


@export
class PythonImplementation(Enum):
	"""An enumeration describing the Python implementation (CPython, PyPy, ...)."""
	Unknown = 0   #: Unknown Python implementation

	CPython = 1   #: CPython (reference implementation)
	PyPy = 2      #: PyPy


_PythonImplementation = PythonImplementation
"""
Alias of :class:`PythonImplementation` for annotations in a class with a property named ``PythonImplementation``, which
the class body binds.
"""


@export
class Platforms(Flag):
	"""A flag describing on which platform Python is running on and/or in which environment it's running in."""
	Unknown = 0

	OS_FreeBSD = 1 << 0         #: Operating System: BSD (Unix).
	OS_Linux =   1 << 1         #: Operating System: Linux.
	OS_MacOS =   1 << 2         #: Operating System: macOS.
	OS_Windows = 1 << 3         #: Operating System: Windows.

	OperatingSystem = OS_FreeBSD | OS_Linux | OS_MacOS | OS_Windows  #: Mask: Any operating system.

	SEP_WindowsPath =  1 << 4   #: Seperator: Path element seperator (e.g. for directories).
	SEP_WindowsValue = 1 << 5   #: Seperator: Value seperator in variables (e.g. for paths in PATH).

	ENV_Native = 1 << 6         #: Environment: :term:`native`.
	ENV_WSL =    1 << 7         #: Environment: :term:`Windows Subsystem for Linux <WSL>`.
	ENV_MSYS2 =  1 << 8         #: Environment: :term:`MSYS2`.
	ENV_Cygwin = 1 << 9         #: Environment: :term:`Cygwin`.

	Environment = ENV_Native | ENV_WSL | ENV_MSYS2 | ENV_Cygwin  #: Mask: Any environment.

	CI_None =          1 << 10  #: CI: No CI environment detected. Running on host.
	CI_AppVeyor =      1 << 11  #: CI: AppVayor
	CI_GitHubActions = 1 << 12  #: CI: GitHub Actions
	CI_GitLabCI =      1 << 13  #: CI: GitLab CI
	CI_TravisCI =      1 << 14  #: CI: Travis CI

	ContinuousIntegration = CI_None | CI_AppVeyor | CI_GitHubActions | CI_GitLabCI | CI_TravisCI  #: Mask: Any CI environment.

	ARCH_x86_32 =  1 << 15      #: Architecture: x86-32 (IA32).
	ARCH_x86_64 =  1 << 16      #: Architecture: x86-64 (AMD64).
	ARCH_AArch64 = 1 << 17      #: Architecture: AArch64 (arm64).

	Arch_x86 =     ARCH_x86_32 | ARCH_x86_64  #: Mask: Any x86 architecture.
	Arch_Arm =     ARCH_AArch64               #: Mask: Any Arm architecture.
	Architecture = Arch_x86 | Arch_Arm        #: Mask: Any architecture.

	FreeBSD = OS_FreeBSD | ENV_Native                                       #: Group: native FreeBSD on x86-64.
	Linux =   OS_Linux   | ENV_Native                                       #: Group: native Linux on x86-64.
	MacOS =   OS_MacOS   | ENV_Native                                       #: Group: native macOS.
	Windows = OS_Windows | ENV_Native | SEP_WindowsPath | SEP_WindowsValue  #: Group: native Windows on x86-64.

	Linux_x86_64 =    Linux   | ARCH_x86_64    #: Group: native Linux on x86-64.
	Linux_AArch64 =   Linux   | ARCH_AArch64   #: Group: native Linux on aarch64.
	MacOS_Intel =     MacOS   | ARCH_x86_64    #: Group: native macOS on x86-64.
	MacOS_ARM =       MacOS   | ARCH_AArch64   #: Group: native macOS on aarch64.
	Windows_x86_64 =  Windows | ARCH_x86_64    #: Group: native Windows on x86-64.
	Windows_AArch64 = Windows | ARCH_AArch64   #: Group: native Windows on aarch64.

	MSYS =    1 << 18     #: MSYS2 Runtime: MSYS.
	MinGW32 = 1 << 19     #: MSYS2 Runtime: :term:`MinGW32 <MinGW>`.
	MinGW64 = 1 << 20     #: MSYS2 Runtime: :term:`MinGW64 <MinGW>`.
	UCRT64 =  1 << 21     #: MSYS2 Runtime: :term:`UCRT64 <UCRT>`.
	Clang32 = 1 << 22     #: MSYS2 Runtime: Clang32.
	Clang64 = 1 << 23     #: MSYS2 Runtime: Clang64.

	MSYS2_Runtime = MSYS | MinGW32 | MinGW64 | UCRT64 | Clang32 | Clang64    #: Mask: Any MSYS2 runtime environment.

	Windows_MSYS2_MSYS =    OS_Windows | ENV_MSYS2 | ARCH_x86_64 | MSYS      #: Group: MSYS runtime running on Windows x86-64
	Windows_MSYS2_MinGW32 = OS_Windows | ENV_MSYS2 | ARCH_x86_32 | MinGW32   #: Group: MinGW32 runtime running on Windows x86-64
	Windows_MSYS2_MinGW64 = OS_Windows | ENV_MSYS2 | ARCH_x86_64 | MinGW64   #: Group: MinGW64 runtime running on Windows x86-64
	Windows_MSYS2_UCRT64 =  OS_Windows | ENV_MSYS2 | ARCH_x86_64 | UCRT64    #: Group: UCRT64 runtime running on Windows x86-64
	Windows_MSYS2_Clang32 = OS_Windows | ENV_MSYS2 | ARCH_x86_32 | Clang32   #: Group: Clang32 runtime running on Windows x86-64
	Windows_MSYS2_Clang64 = OS_Windows | ENV_MSYS2 | ARCH_x86_64 | Clang64   #: Group: Clang64 runtime running on Windows x86-64

	Windows_Cygwin32 =      OS_Windows | ENV_Cygwin | ARCH_x86_32            #: Group: 32-bit Cygwin runtime on Windows x86-64
	Windows_Cygwin64 =      OS_Windows | ENV_Cygwin | ARCH_x86_64            #: Group: 64-bit Cygwin runtime on Windows x86-64


@export
class Platform(metaclass=ExtendedType, singleton=True, slots=True):
	"""An instance of this class contains all gathered information available from various sources.

	.. seealso::

	   StackOverflow question: `Python: What OS am I running on? <https://stackoverflow.com/a/54837707/3719459>`__
	"""

	_platform:             Platforms              #: Operating system, processor architecture and environment, as flags.
	_pythonImplementation: _PythonImplementation  #: The Python implementation running this program (CPython, PyPy).
	_pythonVersion:        _PythonVersion         #: Version of the Python interpreter running this program.

	def __init__(self) -> None:
		"""
		Initializes a platform by accessing multiple APIs of Python to gather all necessary information.

		:raises UnknownOperatingSystemError: If the operating system (:data:`os.name`) is unknown.
		:raises UnknownEnvironmentError:     If the platform on Windows (:func:`sysconfig.get_platform`) is unknown.
		:raises UnknownEnvironmentError:     If the POSIX platform (:data:`sys.platform`) is unknown.
		:raises UnknownArchitectureError:    If the processor architecture of a known platform is unknown.
		"""
		# Discover the Python implementation
		pythonImplementation = platform.python_implementation()
		if pythonImplementation == "CPython":
			self._pythonImplementation = PythonImplementation.CPython
		elif pythonImplementation == "PyPy":
			self._pythonImplementation = PythonImplementation.PyPy
		else:  # pragma: no cover
			self._pythonImplementation = PythonImplementation.Unknown

		# Discover the Python version
		self._pythonVersion = PythonVersion.FromSysVersionInfo()

		# Discover the platform
		self._platform = Platforms.Unknown

		machine = platform.machine()
		sys_platform = sys.platform
		sysconfig_platform = sysconfig.get_platform()

		if "APPVEYOR" in os.environ:
			self._platform |= Platforms.CI_AppVeyor
		elif "GITHUB_ACTIONS" in os.environ:
			self._platform |= Platforms.CI_GitHubActions
		elif "GITLAB_CI" in os.environ:
			self._platform |= Platforms.CI_GitLabCI
		elif "TRAVIS" in os.environ:
			self._platform |= Platforms.CI_TravisCI
		else:
			self._platform |= Platforms.CI_None

		if os.name == "nt":
			self._platform |= Platforms.OS_Windows

			if sysconfig_platform == "win32":
				self._platform |= Platforms.ENV_Native | Platforms.ARCH_x86_32 | Platforms.SEP_WindowsPath | Platforms.SEP_WindowsValue
			elif sysconfig_platform == "win-amd64":
				self._platform |= Platforms.ENV_Native | Platforms.ARCH_x86_64 | Platforms.SEP_WindowsPath | Platforms.SEP_WindowsValue
			elif sysconfig_platform == "win-arm64":
				self._platform |= Platforms.ENV_Native | Platforms.ARCH_AArch64 | Platforms.SEP_WindowsPath | Platforms.SEP_WindowsValue
			elif sysconfig_platform.startswith("mingw"):
				if machine == "AMD64":
					self._platform |= Platforms.ARCH_x86_64
				else:  # pragma: no cover
					raise UnknownArchitectureError(f"Unknown architecture '{machine}' for Windows.", unknownValue=machine)

				if sysconfig_platform == "mingw_i686_msvcrt_gnu":
					self._platform |= Platforms.ENV_MSYS2 | Platforms.MinGW32
				elif sysconfig_platform == "mingw_x86_64_msvcrt_gnu":
					self._platform |= Platforms.ENV_MSYS2 | Platforms.MinGW64
				elif sysconfig_platform == "mingw_x86_64_ucrt_gnu":
					self._platform |= Platforms.ENV_MSYS2 | Platforms.UCRT64
				elif sysconfig_platform == "mingw_x86_64_ucrt_llvm":
					self._platform |= Platforms.ENV_MSYS2 | Platforms.Clang64
				elif sysconfig_platform == "mingw_i686":          # pragma: no cover
					self._platform |= Platforms.ENV_MSYS2 | Platforms.MinGW32
				elif sysconfig_platform == "mingw_x86_64":        # pragma: no cover
					self._platform |= Platforms.ENV_MSYS2 | Platforms.MinGW64
				elif sysconfig_platform == "mingw_x86_64_ucrt":   # pragma: no cover
					self._platform |= Platforms.ENV_MSYS2 | Platforms.UCRT64
				elif sysconfig_platform == "mingw_x86_64_clang":  # pragma: no cover
					self._platform |= Platforms.ENV_MSYS2 | Platforms.Clang64
				else:  # pragma: no cover
					raise UnknownArchitectureError(
						f"Unknown MSYS2 architecture '{sysconfig_platform}'.",
						unknownValue=sysconfig_platform
					)
			else:  # pragma: no cover
				raise UnknownEnvironmentError(
					f"Unknown platform '{sysconfig_platform}' running on Windows.",
					unknownValue=sysconfig_platform
				)

		elif os.name == "posix":
			if sys_platform == "linux":
				self._platform |= Platforms.OS_Linux | Platforms.ENV_Native

				if sysconfig_platform == "linux-x86_64":            # native Linux x86_64; Windows 64 + WSL
					self._platform |= Platforms.ARCH_x86_64
				elif sysconfig_platform == "linux-aarch64":         # native Linux Aarch64
					self._platform |= Platforms.ARCH_AArch64
				else:  # pragma: no cover
					raise UnknownArchitectureError(
						f"Unknown architecture '{sysconfig_platform}' for a native Linux.",
						unknownValue=sysconfig_platform
					)

			elif sys_platform == "darwin":
				self._platform |= Platforms.OS_MacOS | Platforms.ENV_Native

				if machine == "x86_64":
					self._platform |= Platforms.ARCH_x86_64
				elif machine == "arm64":
					self._platform |= Platforms.ARCH_AArch64
				else:  # pragma: no cover
					raise UnknownArchitectureError(f"Unknown architecture '{machine}' for a native macOS.", unknownValue=machine)

			elif sys_platform == "msys":
				self._platform |= Platforms.OS_Windows | Platforms.ENV_MSYS2 | Platforms.MSYS

				if machine == "i686":
					self._platform |= Platforms.ARCH_x86_32
				elif machine == "x86_64":
					self._platform |= Platforms.ARCH_x86_64
				else:  # pragma: no cover
					raise UnknownArchitectureError(
						f"Unknown architecture '{machine}' for MSYS2-MSYS on Windows.",
						unknownValue=machine
					)

			elif sys_platform == "cygwin":
				self._platform |= Platforms.OS_Windows

				if machine == "i686":
					self._platform |= Platforms.ARCH_x86_32
				elif machine == "x86_64":
					self._platform |= Platforms.ARCH_x86_64
				else:  # pragma: no cover
					raise UnknownArchitectureError(
						f"Unknown architecture '{machine}' for Cygwin on Windows.",
						unknownValue=machine
					)

			elif sys_platform.startswith("freebsd"):
				self._platform = Platforms.OS_FreeBSD | Platforms.ENV_Native
				if machine == "amd64":
					self._platform |= Platforms.ARCH_x86_64
				elif machine in ("aarch64", "arm64"):
					self._platform |= Platforms.ARCH_AArch64
				else:  # pragma: no cover
					raise UnknownArchitectureError(f"Unknown architecture '{machine}' for FreeBSD.", unknownValue=machine)
			else:  # pragma: no cover
				raise UnknownEnvironmentError(f"Unknown POSIX platform '{sys_platform}'.", unknownValue=sys_platform)
		else:  # pragma: no cover
			raise UnknownOperatingSystemError(f"Unknown operating system '{os.name}'.", unknownValue=os.name)

	@readonly
	def PythonImplementation(self) -> _PythonImplementation:
		"""
		Read-only property to access the :class:`PythonImplementation` of the current interpreter.

		:returns: Python implementation of the current interpreter.
		"""
		return self._pythonImplementation

	@readonly
	def IsCPython(self) -> bool:
		"""Returns true, if the Python implementation is a :term:`CPython`.

		:returns: ``True``, if the Python implementation is CPython.
		"""
		return self._pythonImplementation is PythonImplementation.CPython

	@readonly
	def IsPyPy(self) -> bool:
		"""Returns true, if the Python implementation is a :term:`PyPy`.

		:returns: ``True``, if the Python implementation is PyPY.
		"""
		return self._pythonImplementation is PythonImplementation.PyPy

	@readonly
	def PythonVersion(self) -> _PythonVersion:
		"""
		Read-only property to access the :class:`pyTooling.Versioning.PythonVersion` of the current interpreter.

		:returns: Python version of the current interpreter.
		"""
		return self._pythonVersion

	@readonly
	def HostOperatingSystem(self) -> Platforms:
		"""
		Read-only property to return the host's operating system.

		:returns: The operating system portion of the platform flags.
		"""
		return self._platform & Platforms.OperatingSystem

	@readonly
	def IsNativePlatform(self) -> bool:
		"""Returns true, if the platform is a :term:`native` platform.

		:returns: ``True``, if the platform is a native platform.
		"""
		return Platforms.ENV_Native in self._platform

	@readonly
	def IsNativeFreeBSD(self) -> bool:
		"""Returns true, if the platform is a :term:`native` FreeBSD platform.

		:returns: ``True``, if the platform is a native FreeBSD platform.
		"""
		return (Platforms.OS_FreeBSD in self._platform) and (Platforms.ENV_Native in self._platform)

	@readonly
	def IsNativeMacOS(self) -> bool:
		"""Returns true, if the platform is a :term:`native` macOS x86-64 platform.

		:returns: ``True``, if the platform is a native macOS x86-64 platform.
		"""
		return Platforms.MacOS in self._platform

	@readonly
	def IsNativeLinux(self) -> bool:
		"""Returns true, if the platform is a :term:`native` Linux x86-64 platform.

		:returns: ``True``, if the platform is a native Linux x86-64 platform.
		"""
		return Platforms.Linux in self._platform

	@readonly
	def IsNativeWindows(self) -> bool:
		"""Returns true, if the platform is a :term:`native` Windows x86-64 platform.

		:returns: ``True``, if the platform is a native Windows x86-64 platform.
		"""
		return Platforms.Windows in self._platform

	@readonly
	def IsMSYS2Environment(self) -> bool:
		"""Returns true, if the platform is a :term:`MSYS2` environment on Windows.

		:returns: ``True``, if the platform is a MSYS2 environment on Windows.
		"""
		return Platforms.ENV_MSYS2 in self._platform

	@readonly
	def IsMSYSOnWindows(self) -> bool:
		"""Returns true, if the platform is a MSYS runtime on Windows.

		:returns: ``True``, if the platform is a MSYS runtime on Windows.
		"""
		return Platforms.Windows_MSYS2_MSYS in self._platform

	@readonly
	def IsMinGW32OnWindows(self) -> bool:
		"""Returns true, if the platform is a :term:`MinGW32 <MinGW>` runtime on Windows.

		:returns: ``True``, if the platform is a MINGW32 runtime on Windows.
		"""
		return Platforms.Windows_MSYS2_MinGW32 in self._platform

	@readonly
	def IsMinGW64OnWindows(self) -> bool:
		"""Returns true, if the platform is a :term:`MinGW64 <MinGW>` runtime on Windows.

		:returns: ``True``, if the platform is a MINGW64 runtime on Windows.
		"""
		return Platforms.Windows_MSYS2_MinGW64 in self._platform

	@readonly
	def IsUCRT64OnWindows(self) -> bool:
		"""Returns true, if the platform is a :term:`UCRT64 <UCRT>` runtime on Windows.

		:returns: ``True``, if the platform is a UCRT64 runtime on Windows.
		"""
		return Platforms.Windows_MSYS2_UCRT64 in self._platform

	@readonly
	def IsClang32OnWindows(self) -> bool:
		"""Returns true, if the platform is a Clang32 runtime on Windows.

		:returns: ``True``, if the platform is a Clang32 runtime on Windows.
		"""
		return Platforms.Windows_MSYS2_Clang32 in self._platform

	@readonly
	def IsClang64OnWindows(self) -> bool:
		"""Returns true, if the platform is a Clang64 runtime on Windows.

		:returns: ``True``, if the platform is a Clang64 runtime on Windows.
		"""
		return Platforms.Windows_MSYS2_Clang64 in self._platform

	@readonly
	def IsCygwin32OnWindows(self) -> bool:
		"""Returns true, if the platform is a 32-bit Cygwin runtime on Windows.

		:returns: ``True``, if the platform is a 32-bit Cygwin runtime on Windows.
		"""
		return Platforms.Windows_Cygwin32 in self._platform

	@readonly
	def IsCygwin64OnWindows(self) -> bool:
		"""Returns true, if the platform is a 64-bit Cygwin runtime on Windows.

		:returns: ``True``, if the platform is a 64-bit Cygwin runtime on Windows.
		"""
		return Platforms.Windows_Cygwin64 in self._platform

	@readonly
	def IsPOSIX(self) -> bool:
		"""
		Returns true, if the platform is POSIX or POSIX-like.

		:returns: ``True``, if POSIX or POSIX-like.
		"""
		return Platforms.SEP_WindowsPath not in self._platform

	@readonly
	def IsCI(self) -> bool:
		"""
		Returns true, if the platform is a CI environment.

		:returns: ``True``, if on CI runner.
		"""
		return Platforms.CI_None not in self._platform

	@readonly
	def IsAppVeyor(self) -> bool:
		"""
		Returns true, if the platform is on AppVeyor.

		:returns: ``True``, if on AppVeyor.
		"""
		return Platforms.CI_AppVeyor in self._platform

	@readonly
	def IsGitHub(self) -> bool:
		"""
		Returns true, if the platform is on GitHub.

		:returns: ``True``, if on GitHub.
		"""
		return Platforms.CI_GitHubActions in self._platform

	@readonly
	def IsGitLab(self) -> bool:
		"""
		Returns true, if the platform is on GitLab CI.

		:returns: ``True``, if on GitLab CI.
		"""
		return Platforms.CI_GitLabCI in self._platform

	@readonly
	def IsTravisCI(self) -> bool:
		"""
		Returns true, if the platform is on Travis CI.

		:returns: ``True``, if on Travis CI.
		"""
		return Platforms.CI_TravisCI in self._platform

	@readonly
	def PathSeperator(self) -> str:
		"""
		Returns the path element separation character.

		The character separates e.g. directories.

		* POSIX-like: ``/``
		* Windows: ``\\``

		:returns: Path separation character.
		"""
		if Platforms.SEP_WindowsPath in self._platform:
			return "\\"
		else:
			return "/"

	@readonly
	def ValueSeperator(self) -> str:
		"""
		Returns the value separation character.

		The character separates e.g. the paths in ``PATH``.

		* POSIX-like: ``:``
		* Windows: ``;``

		:returns: Value separation character.
		"""
		if Platforms.SEP_WindowsValue in self._platform:
			return ";"
		else:
			return ":"

	@readonly
	def ExecutableExtension(self) -> str:
		"""
		Returns the file extension for an executable.

		* FreeBSD: ``""`` (empty string)
		* Linux: ``""`` (empty string)
		* macOS: ``""`` (empty string)
		* Windows: ``"exe"``

		:returns:                            File extension of an executable.
		:raises UnknownOperatingSystemError: If the operating system is unknown.
		"""

		if Platforms.OS_FreeBSD in self._platform:
			return ""
		elif Platforms.OS_Linux in self._platform:
			return ""
		elif Platforms.OS_MacOS in self._platform:
			return ""
		elif Platforms.OS_Windows in self._platform:
			return "exe"
		else:  # pragma: no cover
			raise UnknownOperatingSystemError(f"Unknown operating system '{os.name}'.", unknownValue=os.name)

	@readonly
	def StaticLibraryExtension(self) -> str:
		"""
		Returns the file extension for a static library.

		* FreeBSD: ``"a"``
		* Linux: ``"a"``
		* macOS: ``"a"``
		* Windows: ``"lib"``

		:returns:                            File extension of a static library.
		:raises UnknownOperatingSystemError: If the operating system is unknown.
		"""
		if Platforms.OS_FreeBSD in self._platform:
			return "a"
		elif Platforms.OS_Linux in self._platform:
			return "a"
		elif Platforms.OS_MacOS in self._platform:
			return "a"
		elif Platforms.OS_Windows in self._platform:
			return "lib"
		else:  # pragma: no cover
			raise UnknownOperatingSystemError(f"Unknown operating system '{os.name}'.", unknownValue=os.name)

	@readonly
	def DynamicLibraryExtension(self) -> str:
		"""
		Returns the file extension for a dynamic/shared library.

		* FreeBSD: ``"so"``
		* Linux: ``"so"``
		* macOS: ``"dylib"``
		* Windows: ``"dll"``

		:returns:                            File extension of a dynamic library.
		:raises UnknownOperatingSystemError: If the operating system is unknown.
		"""
		if Platforms.OS_FreeBSD in self._platform:
			return "so"
		elif Platforms.OS_Linux in self._platform:
			return "so"
		elif Platforms.OS_MacOS in self._platform:
			return "dylib"
		elif Platforms.OS_Windows in self._platform:
			return "dll"
		else:  # pragma: no cover
			raise UnknownOperatingSystemError(f"Unknown operating system '{os.name}'.", unknownValue=os.name)

	def __repr__(self) -> str:
		"""
		Returns the platform's string representation.

		:returns: The string representation of the current platform.
		"""
		return str(self._platform)

	def __str__(self) -> str:
		"""
		Returns the platform's string equivalent.

		:returns: The string equivalent of the platform.
		"""
		runtime = ""

		if Platforms.OS_FreeBSD in self._platform:
			platform = "FreeBSD"
		elif Platforms.OS_MacOS in self._platform:
			platform = "macOS"
		elif Platforms.OS_Linux in self._platform:
			platform = "Linux"
		elif Platforms.OS_Windows in self._platform:
			platform = "Windows"
		else:
			platform = "plat:dec-err"

		if Platforms.ENV_Native in self._platform:
			environment = ""
		elif Platforms.ENV_WSL in self._platform:
			environment = "+WSL"
		elif Platforms.ENV_MSYS2 in self._platform:
			environment = "+MSYS2"

			if Platforms.MSYS in self._platform:
				runtime = " - MSYS"
			elif Platforms.MinGW32 in self._platform:
				runtime = " - MinGW32"
			elif Platforms.MinGW64 in self._platform:
				runtime = " - MinGW64"
			elif Platforms.UCRT64 in self._platform:
				runtime = " - UCRT64"
			elif Platforms.Clang32 in self._platform:
				runtime = " - Clang32"
			elif Platforms.Clang64 in self._platform:
				runtime = " - Clang64"
			else:
				runtime = "rt:dec-err"

		elif Platforms.ENV_Cygwin in self._platform:
			environment = "+Cygwin"
		else:
			environment = "env:dec-err"

		if Platforms.ARCH_x86_32 in self._platform:
			architecture = "x86-32"
		elif Platforms.ARCH_x86_64 in self._platform:
			architecture = "x86-64"
		elif Platforms.ARCH_AArch64 in self._platform:
			architecture = "aarch64"
		else:
			architecture = "arch:dec-err"

		return f"{platform}{environment} ({architecture}){runtime}"


CurrentPlatform = Platform()
"""Gathered information for the current platform."""
