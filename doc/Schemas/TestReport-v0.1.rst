.. _SCHEMAS/TestReport-v0.1:

TestReport v0.1
###############

The schema of :ref:`pyTooling's own test report format <TESTING/ReportFormat>`, which
:mod:`pyTooling.Testing.ReportWriter` writes and every generated report points at with
``xsi:noNamespaceSchemaLocation="TestReport-v0.1.xsd"``.

It differs from JUnit XML in the two ways JUnit cannot express: **test suites nest**, instead of being flattened
into a dotted ``classname``, and every item carries **four names** - an identifier, a title, a summary and a
description - instead of one name and a bag of ``<property>`` pairs.

.. grid:: 2

   .. grid-item::
      :columns: 6

      .. admonition:: Download

         :download:`TestReport-v0.1.xsd <../../pyTooling/Resources/TestReport-v0.1.xsd>`

   .. grid-item::
      :columns: 6

      .. admonition:: Validate a report

         .. code-block:: bash

            xmllint --schema TestReport-v0.1.xsd --noout TestReport.xml

.. seealso::

   :ref:`TESTING/ReportFormat`
      |rarr| What the format is for, and an example document.
   :ref:`TESTING/ReportFormat/Schema`
      |rarr| Reaching the schema from Python and validating with `xmlschema <https://pypi.org/project/xmlschema/>`__.

.. _SCHEMAS/TestReport-v0.1/Diagram:

Diagram
*******

Every type is a box, and an edge leads from a row to the type it refers to; see :external+pyToolSphinx:ref:`how to read
a box <DIR/XMLSchemaGraph/Box>`. The loop at the row ``testsuite`` of type ``testsuite`` is what makes a test suite
nest. The buttons zoom and move the diagram.

.. pytooling:zoom-box::
   :caption: The types of :file:`TestReport-v0.1.xsd`.

   .. xmlschema-graph:: ../../pyTooling/Resources/TestReport-v0.1.xsd
      :direction: left-to-right

.. _SCHEMAS/TestReport-v0.1/Source:

Source
******

.. literalinclude:: ../../pyTooling/Resources/TestReport-v0.1.xsd
   :caption: TestReport-v0.1.xsd
   :language: xml
   :linenos:
   :tab-width: 2
