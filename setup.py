# ==================================================================================================================== #
#             _____           _ _                                                                                      #
#  _ __  _   |_   _|__   ___ | (_)_ __   __ _                                                                          #
# | '_ \| | | || |/ _ \ / _ \| | | '_ \ / _` |                                                                         #
# | |_) | |_| || | (_) | (_) | | | | | | (_| |                                                                         #
# | .__/ \__, ||_|\___/ \___/|_|_|_| |_|\__, |                                                                         #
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
Package installer for 'pyTooling is a powerful collection of arbitrary useful classes, decorators, meta-classes and
exceptions.'.
"""
# Add package itself to PYTHON_PATH, so it can be used to package itself.
from os.path    import dirname
from sys        import path as sys_path
sys_path.insert(0, dirname(__file__))

from setuptools import setup

from pathlib    import Path
from pyTooling.Packaging  import DescribePythonPackageHostedOnGitHub
from pyTooling.Warning    import WarningCollector

gitHubNamespace =        "pyTooling"
packageName =            "pyTooling.*"
packageDirectory =       packageName[:-2]
packageInformationFile = Path(f"{packageDirectory}/Common/__init__.py")

additionalRequirements = {
	"dependencies": ["aiohttp ~= 3.14", "packaging >= 25.0", "requests >= 2.32", "ruamel.yaml ~= 0.19"],
	"diagram":      ["matplotlib >= 3.10", "plotly >= 6.0"],
	"idna":         ["idna >= 3.20"],
	"packaging":    ["setuptools >= 83.0"],
	# 'jsonschema' needs 'rpds-py', which has no wheel for PyPy on Windows
	"table":        ["jsonschema ~= 4.26 ; implementation_name != 'pypy' or sys_platform != 'win32'"],
	"terminal":     ["colorama ~= 0.4.6"],
	"testing":      ["pytest ~= 9.1"],
	# 'jsonschema' needs 'rpds-py', which has no wheel for PyPy on Windows
	"tracing":      ["jsonschema ~= 4.26 ; implementation_name != 'pypy' or sys_platform != 'win32'"],
	"yaml":         ["ruamel.yaml ~= 0.19"],
}

with WarningCollector() as warnings:
	setup(
		**DescribePythonPackageHostedOnGitHub(
			packageName=packageName,
			description="pyTooling is a powerful collection of arbitrary useful classes, decorators, meta-classes and "
			            "exceptions.",
			gitHubNamespace=gitHubNamespace,
			unittestRequirementsFile=Path("tests/requirements.txt"),
			additionalRequirements=additionalRequirements,
			sourceFileWithVersion=packageInformationFile,
			pythonVersions=("3.11", "3.12", "3.13", "3.14", "3.15"),
			dataFiles={
				packageName[:-1] + "Common": ["../py.typed"],
				packageName[:-1] + "Resources": ["*.xsd", "*.json", "*.yaml"],
				packageName[:-1] + "Resources.Tracing": ["*.css", "*.js"]
			},
			pytestPlugins={
				# The entry point's name is the module's name on purpose, so '-p <module>' finds the plugin already
				# registered instead of importing and registering it a second time.
				"pyTooling.Testing.PyTest":       "pyTooling.Testing.PyTest",
				"pyTooling.Testing.ReportWriter": "pyTooling.Testing.ReportWriter",
			},
			debug=True
		)
	)

for warning in warnings:
	print(f"[setup.py] WARNING: {warning}")
