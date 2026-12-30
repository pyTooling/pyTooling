.. _SCHEMAS/Table-v1.0:

Table v1.0
##########

The schema of a **table's JSON document**: a :class:`~pyTooling.Table.Table` with its title, IDs, column groups and row
groups with their kinds, columns, rows and cells, spans, alignment, values and key-value-pairs.
:class:`~pyTooling.Table.JSON.JSONWriter` writes documents it accepts, :class:`~pyTooling.Table.JSON.JSONReader`
validates a document against it before reading it.

It states the format version (``format``), the structure of each element, the kinds of groups and the names of
alignments. A value is any JSON value, an ID a text, a number or a boolean, and a position covered by a span is
``null``. Records and grouped records - the writer's and reader's other forms - have no schema.

What a schema can't state is checked by the reader: a row with not one cell per column, two rows or two columns with the
same ID, a span leaving the table or its row group, a ``null`` no span covers, and a span covering a cell which isn't
``null``.

.. grid:: 2

   .. grid-item::
      :columns: 6

      .. admonition:: Download

         :download:`Table-v1.0.schema.json <../../pyTooling/Resources/Table-v1.0.schema.json>`

   .. grid-item::
      :columns: 6

      .. admonition:: Validate a document

         .. code-block:: bash

            check-jsonschema --schemafile Table-v1.0.schema.json Results.json

.. seealso::

   :ref:`STRUCT/Table/JSON`
      |rarr| Reading and writing a table as JSON.

.. _SCHEMAS/Table-v1.0/Diagram:

Diagram
*******

Every type is a box, and an edge leads from a row to the type it refers to; see :external+pyToolSphinx:ref:`how to read
a box <DIR/JSONSchemaGraph/Box>`. If the diagram is larger than the page, its buttons zoom and move it.

.. jsonschema-graph:: ../../pyTooling/Resources/Table-v1.0.schema.json
   :caption: The types of :file:`Table-v1.0.schema.json`.

.. _SCHEMAS/Table-v1.0/Source:

Source
******

.. literalinclude:: ../../pyTooling/Resources/Table-v1.0.schema.json
   :caption: Table-v1.0.schema.json
   :language: json
   :linenos:
   :tab-width: 2
