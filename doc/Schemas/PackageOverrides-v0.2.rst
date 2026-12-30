.. _SCHEMAS/PackageOverrides-v0.2:

PackageOverrides v0.2
#####################

The schema of the **package-override file** the :ref:`dependency-table <DEP>` directive reads, which
:class:`~pyTooling.Dependency.Python.LicenseOverrides` parses. It states the meta-information a package index
can't answer for: a license, the URL of a project's own :file:`LICENSE` file, and a repository. A ``justification``
says why its entry is stated by hand, a ``finding`` is a caveat a reader of the license should see.

A key is a package name **optionally followed by a version expression** - the shape a requirement line has - so one
form covers both "for every version" and "for these versions". Keys are matched in the order they are written and
the first one a version satisfies wins, which is why a narrower statement goes above the bare name it refines. The
file states the structure it was written for in ``format``, and when a human last checked its statements in
``analysedAt``; both are required. ``release`` is the release of the statements - they are released as a collection -
as its date, a calendar version ``YYYY.MM.DD`` such as ``"2026.12.06"``.

Changes against :ref:`v0.1 <SCHEMAS/PackageOverrides-v0.1>`:

* ``version`` is renamed to ``format``, so it can't be mistaken for the release of the statements.
* ``release`` (optional): the release of the statements, its date as calendar version ``YYYY.MM.DD``.
* ``justification`` (optional): why an entry is stated by hand; never on its own.
* ``finding`` (optional): a caveat on an entry - the statement is right as far as it goes, but the project's license
  text deviates from what it names; never on its own.

.. grid:: 2

   .. grid-item::
      :columns: 6

      .. admonition:: Download

         :download:`PackageOverrides-v0.2.schema.json <../../pyTooling/Resources/PackageOverrides-v0.2.schema.json>`

   .. grid-item::
      :columns: 6

      .. admonition:: Validate an override file

         .. code-block:: bash

            check-jsonschema --schemafile PackageOverrides-v0.2.schema.json PackageOverrides.yaml

.. seealso::

   :ref:`DEP`
      |rarr| The directive reading the file, and what an override changes in the rendered table.

.. _SCHEMAS/PackageOverrides-v0.2/Editor:

Validating while writing
************************

An editor validates the file **as it is typed** when the YAML names the schema on its first line. In a checkout, a
relative path needs nothing published:

.. code-block:: YAML

   # yaml-language-server: $schema=../pyTooling/Resources/PackageOverrides-v0.2.schema.json

Outside a checkout, the schema is served at its ``$id``:

.. code-block:: YAML

   # yaml-language-server: $schema=https://pyTooling.GitHub.io/pyTooling/Schemas/PackageOverrides-v0.2.schema.json

.. _SCHEMAS/PackageOverrides-v0.2/Diagram:

Diagram
*******

Every type is a box, and an edge leads from a row to the type it refers to; see :external+pyToolSphinx:ref:`how to read
a box <DIR/JSONSchemaGraph/Box>`. If the diagram is larger than the page, its buttons zoom and move it.

.. jsonschema-graph:: ../../pyTooling/Resources/PackageOverrides-v0.2.schema.json
   :caption: The types of :file:`PackageOverrides-v0.2.schema.json`.

.. _SCHEMAS/PackageOverrides-v0.2/Source:

Source
******

.. literalinclude:: ../../pyTooling/Resources/PackageOverrides-v0.2.schema.json
   :caption: PackageOverrides-v0.2.schema.json
   :language: json
   :linenos:
   :tab-width: 2
