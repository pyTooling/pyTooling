.. _DEP:

Dependencies
############

.. |img-pyTooling-lib-status| image:: https://img.shields.io/librariesio/release/pypi/pyTooling
   :alt: Libraries.io status for latest release
   :height: 22
   :target: https://libraries.io/github/pyTooling/pyTooling
.. |img-pyTooling-vul-status| image:: https://img.shields.io/snyk/vulnerabilities/github/pyTooling/pyTooling
   :alt: Snyk Vulnerabilities for GitHub Repo
   :height: 22
   :target: https://img.shields.io/snyk/vulnerabilities/github/pyTooling/pyTooling

+------------------------------------------+------------------------------------------+
| `Libraries.io <https://libraries.io/>`_  | Vulnerabilities Summary                  |
+==========================================+==========================================+
| |img-pyTooling-lib-status|               | |img-pyTooling-vul-status|               |
+------------------------------------------+------------------------------------------+

.. hint::

   The licenses and repositories in the dependency tables are what the package index publishes. Where it publishes one
   wrongly or not at all, the license overrides shared by every repository correct it: the file of the latest release of
   :gh:`pyTooling/PackageOverrides <pyTooling/PackageOverrides>`, read when this documentation is built. A corrected
   entry is followed by a pencil (✎): hovering it shows the override's justification. A warning sign (⚠) shows a
   finding on the license, e.g. a license text deviating from the license it names.

.. _DEP/package:

pyTooling Package (Mandatory)
*****************************

.. rubric:: Manually Installing Package Requirements

Use the :file:`requirements.txt` file to install all dependencies via ``pip3`` or install the package directly from
PyPI (see :ref:`INSTALL`).

.. tab-set::

   .. tab-item:: Linux/macOS
      :sync: Linux

      .. code-block:: bash

         pip3 install -U -r requirements.txt

   .. tab-item:: Windows
      :sync: Windows

      .. code-block:: powershell

         pip install -U -r requirements.txt


.. rubric:: Dependency List

When installed as ``pyTooling``:

.. dependency-table:: package
   :caption: Mandatory dependencies of the pyTooling package.


When installed as ``pyTooling[packaging]``:

.. dependency-table:: packaging
   :caption: Dependencies added by the ``packaging`` extra.

When installed as ``pyTooling[terminal]``:

.. dependency-table:: terminal
   :caption: Dependencies added by the ``terminal`` extra.


When installed as ``pyTooling[yaml]``:

.. dependency-table:: yaml
   :caption: Dependencies added by the ``yaml`` extra.


.. _DEP/diagram:

When installed as ``pyTooling[diagram]``:

.. dependency-table:: diagram
   :caption: Dependencies added by the ``diagram`` extra.


When installed as ``pyTooling[idna]``:

.. dependency-table:: idna
   :caption: Dependencies added by the ``idna`` extra.


When installed as ``pyTooling[dependencies]``:

.. dependency-table:: dependencies
   :caption: Dependencies added by the ``dependencies`` extra.


When installed as ``pyTooling[table]``, for reading a table from a JSON document:

.. dependency-table:: table
   :caption: Dependencies added by the ``table`` extra.


When installed as ``pyTooling[testing]``:

.. dependency-table:: testing
   :caption: Dependencies added by the ``testing`` extra.


When installed as ``pyTooling[tracing]``, for reading a trace from OTLP/JSON:

.. dependency-table:: tracing
   :caption: Dependencies added by the ``tracing`` extra.


.. _DEP/testing:

Unit Testing (Optional)
***********************

Unit Testing / Coverage / Type Checking (Optional)
==================================================

Additional Python packages needed for testing, code coverage collection and static type checking. These packages are
only needed for developers or on a CI server.


.. rubric:: Manually Installing Test Requirements

Use the :file:`tests/requirements.txt` file to install all dependencies via ``pip3``. The file will recursively install
the mandatory dependencies too.

.. tab-set::

   .. tab-item:: Linux/macOS
      :sync: Linux

      .. code-block:: bash

         pip install -U -r tests/requirements.txt

   .. tab-item:: Windows
      :sync: Windows

      .. code-block:: powershell

         pip3 install -U -r tests\requirements.txt

.. rubric:: Dependency List - Unit Testing

.. dependency-table:: unittest
   :caption: Dependencies for unit testing, coverage and type checking.

Unit Testing with Benchmarking (Optional)
=========================================

Further Python packages are needed for benchmarking. These packages are only needed for developers or on a CI server,


.. rubric:: Manually Installing Benchmarking Requirements

Use the :file:`tests/benchmark/requirements.txt` file to install all dependencies via ``pip3``. The file will
recursively install the mandatory dependencies too.

.. tab-set::

   .. tab-item:: Linux/macOS
      :sync: Linux

      .. code-block:: bash

         pip install -U -r tests/benchmark/requirements.txt

   .. tab-item:: Windows
      :sync: Windows

      .. code-block:: powershell

         pip3 install -U -r tests\benchmark\requirements.txt

.. rubric:: Dependency List - With Benchmark Testing

.. dependency-table:: benchmark
   :caption: Dependencies for benchmark testing.

Unit Testing with Performance Testing (Optional)
================================================

Further Python packages are needed for performance testing (comparison). These packages are only needed for developers
or on a CI server, 

.. rubric:: Manually Installing Benchmarking Requirements

Use the :file:`tests/performance/requirements.txt` file to install all dependencies via ``pip3``. The file will
recursively install the mandatory dependencies too.

.. tab-set::

   .. tab-item:: Linux/macOS
      :sync: Linux

      .. code-block:: bash

         pip install -U -r tests/performance/requirements.txt

   .. tab-item:: Windows
      :sync: Windows

      .. code-block:: powershell

         pip3 install -U -r tests\performance\requirements.txt

.. rubric:: Dependency List - With Performance Testing

.. dependency-table:: performance
   :caption: Dependencies for performance testing.



.. _DEP/documentation:

Sphinx Documentation (Optional)
*******************************

Additional Python packages needed for documentation generation. These packages are only needed for developers or on a
CI server, 


.. rubric:: Manually Installing Documentation Requirements

Use the :file:`doc/requirements.txt` file to install all dependencies via ``pip3``. The file will recursively install
the mandatory dependencies too.

.. tab-set::

   .. tab-item:: Linux/macOS
      :sync: Linux

      .. code-block:: bash

         pip install -U -r doc/requirements.txt

   .. tab-item:: Windows
      :sync: Windows

      .. code-block:: powershell

         pip3 install -U -r doc\requirements.txt


.. rubric:: Dependency List

.. dependency-table:: documentation
   :caption: Dependencies for building this documentation.

.. _DEP/packaging:

Packaging (Optional)
********************

Additional Python packages needed for installation package generation. These packages are only needed for developers or
on a CI server, 


.. rubric:: Manually Installing Packaging Requirements

Install the ``packaging`` extra with ``pip3``, which installs the mandatory dependencies too.

.. tab-set::

   .. tab-item:: Linux/macOS
      :sync: Linux

      .. code-block:: bash

         pip install -U pyTooling[packaging]

   .. tab-item:: Windows
      :sync: Windows

      .. code-block:: powershell

         pip3 install -U pyTooling[packaging]


.. rubric:: Dependency List

.. dependency-table:: packaging
   :caption: Dependencies for generating an installation package.


.. _DEP/publishing:

Publishing (CI-Server only)
***************************

Additional Python packages needed for publishing the generated installation package to e.g, PyPI or any equivalent
services. These packages are only needed for maintainers or on a CI server.


.. rubric:: Manually Installing Publishing Requirements

Use the :file:`dist/requirements.txt` file to install all dependencies via ``pip3``. The file will recursively
install the mandatory dependencies too.

.. tab-set::

   .. tab-item:: Linux/macOS
      :sync: Linux

      .. code-block:: bash

         pip install -U -r dist/requirements.txt

   .. tab-item:: Windows
      :sync: Windows

      .. code-block:: powershell

         pip3 install -U -r dist\requirements.txt


.. rubric:: Dependency List

.. dependency-table:: publishing
   :caption: Dependencies for publishing the package.
