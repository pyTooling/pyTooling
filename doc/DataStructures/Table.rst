.. _STRUCT/Table:

Table
#####

The :mod:`pyTooling.Table` package provides a **table** data structure: rows and columns, whose cells hold values of
any type. The rows and columns are grouped into headers, bodies and footers.

.. contents:: Table of Contents
   :local:
   :depth: 2


.. _STRUCT/Table/Features:

Features
********

* A cell holds a value of any type. Its length is the length of its value, e.g. the number of characters of a text.
* Rows and columns share their cells: a row holds one cell per column, a column one cell per row.
* Rows and columns are grouped into headers, bodies and footers - any number of each kind, in any order.
* Every element carries a value of any type and key-value-pairs.
* A table holds its row groups and column groups in order. Its rows and columns are those of its groups.
* Rows and columns can have an ID, unique within their table. A table looks rows and columns up by their ID.
* Rows and columns are added, inserted at an index, or added before or after another row or column.
* Rows, columns and groups are removed - keeping their cells - or deleted.
* A cell spans several columns and rows. Adding and removing rows and columns enlarges and shrinks the spans.
* A visitor walks a table. Renderers write a table as a Markdown table, a reStructuredText table or plain text.
* A table is read from and written as a CSV file, in a dialect like Excel's or Unix's, converting a column's texts
  on reading.
* A table is written as and read from a JSON file: the whole table, validated by a JSON Schema, records, or records
  grouped by row-group kind.
* Cells, rows, columns and tables have a horizontal and a vertical alignment. A cell without one takes its row's, else
  its column's, else its table's.


.. _STRUCT/Table/Elements:

Cells, Rows and Columns
***********************

A :class:`~pyTooling.Table.Cell` holds a value of any type. Its :attr:`~pyTooling.Table.Cell.Length` is
:pycode:`len(value)`, e.g. the number of characters of a text, or ``0`` for a cell without a value. A value without a
length - e.g. an :class:`int` - raises a :exc:`TypeError`, when its length is requested.

A :class:`~pyTooling.Table.Row` holds one cell per column, in the order of the columns. A
:class:`~pyTooling.Table.Column` holds one cell per row, in the order of the rows. In a table, a row and a column share
the cell at their crossing: the cell's :attr:`~pyTooling.Table.Cell.Parent` is its row, its
:attr:`~pyTooling.Table.Cell.Column` its column. A row knows the sum of its cells' lengths
(:attr:`~pyTooling.Table.Row.Length`), a column the smallest and the largest length of its cells
(:attr:`~pyTooling.Table.Column.MinLength`, :attr:`~pyTooling.Table.Column.MaxLength`), e.g. for the width of a
rendered column.

.. code-block:: Python

   from pyTooling.Table import Cell, Row, Column

   row =    Row((Cell("Name"), Cell("Value")))
   column = Column((Cell("x"), Cell("12")))

   print(row.Length)        # 9
   print(column.MaxLength)  # 2

A cell is given to one row or one column. A cell given to a second row or column raises an
:exc:`~pyTooling.Table.AlreadyAttachedError`.

Every element - cell, row, column, group and table - carries a :attr:`~pyTooling.Table.Base.Value` of any type and
key-value-pairs (:class:`~pyTooling.DataModel.KeyValuePairsMixin`), e.g. the format of a cell:
:pycode:`cell["format"] = "bold"`. Its dunder methods (``len``, ``in``, ``[]``, ``del``, iteration) serve these pairs.


.. _STRUCT/Table/Groups:

Groups
******

A :class:`~pyTooling.Table.RowGroup` holds rows, from top to bottom. A :class:`~pyTooling.Table.ColumnGroup` holds
columns, from left to right. A group's :class:`~pyTooling.Table.GroupKind` is its role:

+------------------------------------------------+----------------------------------+
| Row group                                      | Adds the row ...                 |
+================================================+==================================+
| :meth:`~pyTooling.Table.RowGroup.AddRow`       | below the last row of the group. |
+------------------------------------------------+----------------------------------+
| :meth:`~pyTooling.Table.RowGroup.InsertRow`    | at an index of the group.        |
+------------------------------------------------+----------------------------------+
| :meth:`~pyTooling.Table.RowGroup.AddRowBefore` | above a row of the group.        |
+------------------------------------------------+----------------------------------+
| :meth:`~pyTooling.Table.RowGroup.AddRowAfter`  | below a row of the group.        |
+------------------------------------------------+----------------------------------+

The kind doesn't decide the position: a table orders its groups as they were added. A table has any number of groups of
each kind - e.g. two header groups and three body groups, or only a footer for a sum.

Column titles are the cells of the rows in the header row groups. Several header rows describe columns at several
levels, e.g. a title above three sub-titles. A column's :attr:`~pyTooling.Table.Base.Value` is free for other data.

.. code-block:: Python

   from pyTooling.Table import GroupKind, Cell, Row, RowGroup

   header = RowGroup(GroupKind.Header, (Row((Cell("Name"), Cell("Value"))), ))
   body =   RowGroup(GroupKind.Body, (
     Row((Cell("x"), Cell("12"))),
     Row((Cell("y"), Cell("3")))
   ))


.. _STRUCT/Table/Table:

Tables
******

A :class:`~pyTooling.Table.Table` holds its row groups from top to bottom and its column groups from left to right. Its
:attr:`~pyTooling.Table.Table.Rows` and :attr:`~pyTooling.Table.Table.Columns` are those of its groups, in this order.
Every row has one cell per column of its table: a row with another number of cells raises a
:exc:`~pyTooling.Table.CellCountError`. A table can have an ID and a :attr:`~pyTooling.Table.Table.Title`.

A table's column groups are added before its row groups: the columns hold no cells, the rows bring them along. Each
cell is added to the column at its position.

.. code-block:: Python

   from pyTooling.Table import GroupKind, Cell, Row, Column, RowGroup, ColumnGroup, Table

   table = Table(
     title="Results",
     columnGroups=(ColumnGroup(GroupKind.Body, (Column(columnID="name"), Column(columnID="value"))), ),
     rowGroups=(
       RowGroup(GroupKind.Header, (Row((Cell("Name"), Cell("Value"))), )),
       RowGroup(GroupKind.Body, (Row((Cell("x"), Cell("12")), "x"), Row((Cell("y"), Cell("3")), "y")))
     )
   )

   print(table.RowCount)                    # 3
   print(table.GetColumn("value").MaxLength)  # 5
   print(table.GetRow("y").Cells[1].Value)  # 3

:meth:`~pyTooling.Table.Table.AddRowGroup`, :meth:`~pyTooling.Table.Table.InsertRowGroup` and the same methods for
column groups add a group to a table later. A group can also be given its table as ``parent``.

.. rubric:: IDs

A row and a column can have an ID: any hashable object, unique among the rows or the columns of a table. A second row
with the same ID raises a :exc:`~pyTooling.Table.DuplicateRowError`, a second column a
:exc:`~pyTooling.Table.DuplicateColumnError`. :meth:`~pyTooling.Table.Table.GetRow` and
:meth:`~pyTooling.Table.Table.GetColumn` look a row or a column up by its ID,
:meth:`~pyTooling.Table.Table.ContainsRow` and :meth:`~pyTooling.Table.Table.ContainsColumn` check for one.

.. rubric:: Iterating

:meth:`~pyTooling.Table.Table.IterateRows` and :meth:`~pyTooling.Table.Table.IterateColumns` iterate all rows or columns
of a table, or those a :data:`~pyTooling.DataModel.Predicate` selects.


.. _STRUCT/Table/Adding:

Adding Rows and Columns
***********************

A row is added to a row group with its cells: one per column of the table. A column is added to a column group with
its cells: one per row of the table. Each cell is added to the column or row at its position.

+-------------------------------------------------+----------------------------------------------------------------+
| Row group                                       | Adds the row ...                                               |
+=================================================+================================================================+
| :meth:`~pyTooling.Table.RowGroup.AddRow`        | below the last row of the group.                               |
+-------------------------------------------------+----------------------------------------------------------------+
| :meth:`~pyTooling.Table.RowGroup.InsertRow`     | at an index of the group.                                      |
+-------------------------------------------------+----------------------------------------------------------------+
| :meth:`~pyTooling.Table.RowGroup.AddRowBefore`  | above a row of the group.                                      |
+-------------------------------------------------+----------------------------------------------------------------+
| :meth:`~pyTooling.Table.RowGroup.AddRowAfter`   | below a row of the group.                                      |
+-------------------------------------------------+----------------------------------------------------------------+

A table has the same methods. :meth:`~pyTooling.Table.Table.AddRow` adds the row to the last row group,
:meth:`~pyTooling.Table.Table.InsertRow` takes an index among all rows of the table. If the table has no row group, a
body row group is added first. A column group and a table have the same methods for columns. A row or a column can also
be given its group as ``parent``.

A table can be built **bottom-up**, handing the children to the constructors (cells to a row, rows to a row group,
groups to the table), or **top-down**, creating the table first and giving each element its parent. Both build the same
table. Bottom-up is about 10 % faster: 0.61 ms instead of 0.69 ms for a table of 5 columns and 100 rows on Python 3.15
(Python 3.13: 0.47 ms instead of 0.54 ms); 9 to 14 % for 3 x 10 up to 10 x 1000 cells.

.. tab-set::

   .. tab-item:: Bottom-up (children)
      :selected:

      .. code-block:: Python

         from pyTooling.Table import GroupKind, Cell, Row, Column, RowGroup, ColumnGroup, Table

         table = Table(
           title="Results",
           columnGroups=[ColumnGroup(GroupKind.Body, [Column(columnID="name"), Column(columnID="value")])],
           rowGroups=[
             RowGroup(GroupKind.Header, [Row((Cell("Name"), Cell("Value")))]),
             RowGroup(GroupKind.Body, [Row((Cell("x"), Cell("12")), "x")])
           ]
         )

   .. tab-item:: Top-down (parent)

      .. code-block:: Python

         from pyTooling.Table import GroupKind, Cell, Row, Column, RowGroup, ColumnGroup, Table

         table =   Table(title="Results")
         columns = ColumnGroup(GroupKind.Body, parent=table)
         Column(columnID="name", parent=columns)
         Column(columnID="value", parent=columns)

         header = RowGroup(GroupKind.Header, parent=table)
         Row((Cell("Name"), Cell("Value")), parent=header)

         body = RowGroup(GroupKind.Body, parent=table)
         Row((Cell("x"), Cell("12")), "x", parent=body)

Rows and columns are added to an existing table at any time:

.. code-block:: Python

   table.AddRow(Row((Cell("y"), Cell("7")), "y"))
   table.InsertColumn(1, Column((Cell("Unit"), Cell("ms"), Cell("ms"))))


.. _STRUCT/Table/Removing:

Removing Rows and Columns
*************************

:meth:`~pyTooling.Table.RowGroup.RemoveRow` removes a row from its group: the row keeps its cells, each cell is removed
from its column. The row can be added to a table again. :meth:`~pyTooling.Table.RowGroup.DeleteRow` removes a row and
disconnects it from its cells, so neither can be used any more. A table has the same methods for all its rows,
:meth:`~pyTooling.Table.Table.RemoveRowGroup` removes a row group with its rows. A column group and a table have the
same methods for columns.

.. code-block:: Python

   row = table.GetRow("x")
   table.RemoveRow(row)   # the row keeps its cells ...
   table.AddRow(row)      # ... and is added again

   table.DeleteColumn(table.GetColumn("name"))


.. _STRUCT/Table/Spans:

Spans
*****

A cell spans several columns and rows: :attr:`~pyTooling.Table.Cell.ColumnSpan`, :attr:`~pyTooling.Table.Cell.RowSpan`
or both at once by :meth:`~pyTooling.Table.Cell.SetSpan`. The cell is the anchor of its span: the top-left position.
The other positions of the span hold a :class:`~pyTooling.Table.SpannedCell` referencing the anchor
(:attr:`~pyTooling.Table.SpannedCell.Anchor`), so a row still holds one cell per column, and a column one cell per row.

.. code-block:: Python

   from pyTooling.Table import GroupKind, Cell, Row, Column, RowGroup, ColumnGroup, Table

   table = Table(
     columnGroups=(ColumnGroup(GroupKind.Body, (Column(), Column(), Column())), ),
     rowGroups=(
       RowGroup(GroupKind.Header, (
         Row((Cell("Measurements"), Cell(), Cell())),
         Row((Cell("min"), Cell("avg"), Cell("max")))
       )),
       RowGroup(GroupKind.Body, (Row((Cell("1"), Cell("2"), Cell("3"))), ))
     )
   )
   table.Rows[0].Cells[0].ColumnSpan = 3

* A span stays within its table and within the row group of its anchor. It crosses column groups.
* A position a span covers must hold a cell without a value and without key-value-pairs: the span replaces it by a
  spanned cell, so no data is dropped. A span covering a cell of another span raises a
  :exc:`~pyTooling.Table.SpanError`.
* A position a shrinking span no longer covers gets a new cell without a value.
* A cell spans only in a table. A spanned cell has no span of its own.
* A row inserted between two rows of a span enlarges the span, a column inserted between two columns of a span too.
  Its cells at the span's positions must have no value; they're replaced by spanned cells.
* A removed row or column, which holds a span's anchor, removes the span: the anchor - with its value - leaves with the
  row or column, the other positions of the span get cells without a value. A removed row or column covered by a span
  of an anchor above or left of it shrinks that span. The removed row or column leaves without spans: its positions of
  a span get cells without a value.
* :attr:`~pyTooling.Table.Column.MinLength` and :attr:`~pyTooling.Table.Column.MaxLength` leave out cells spanning
  several columns and spanned cells.


.. _STRUCT/Table/Alignment:

Alignment
*********

A cell, a row, a column and a table have a horizontal alignment (:class:`~pyTooling.Table.HorizontalAlignment`: left,
center, right) and a vertical alignment (:class:`~pyTooling.Table.VerticalAlignment`: top, center, bottom). Both are
given to the constructor or assigned later, e.g. :attr:`Cell.HorizontalAlignment
<pyTooling.Table.AlignmentMixin.HorizontalAlignment>`. ``None`` means the element has no alignment of its own, so it's
looked up:

* A cell takes its row's alignment, else its column's, else its table's.
* A row and a column take their table's alignment.
* A table without an alignment returns ``None``: a renderer chooses its default.
* A spanned cell takes its anchor's alignment.

So an alignment set on a row is overridden in a few of its cells, and assigning ``None`` removes an element's own
alignment again.

The properties come from :class:`~pyTooling.Table.AlignmentMixin`, which all four kinds of elements use: a renderer
reads the alignment of any element the same way. Each kind names the elements to look the alignment up in by a method
``_AlignmentParents()``, which the mixin requires.

.. code-block:: Python

   from pyTooling.Table import HorizontalAlignment, VerticalAlignment

   table.HorizontalAlignment = HorizontalAlignment.Left              # all cells left aligned ...
   table.Columns[1].HorizontalAlignment = HorizontalAlignment.Right  # ... but the cells of the 2nd column
   table.Rows[0].HorizontalAlignment = HorizontalAlignment.Center    # ... and the cells of the 1st row
   table.Rows[0].Cells[1].HorizontalAlignment = None                 # the cell takes its row's alignment: center


.. _STRUCT/Table/Rendering:

Rendering
*********

A :class:`~pyTooling.Table.Visitor` walks a table: :meth:`Table.Visit(visitor) <pyTooling.Table.Table.Visit>` reports
the table, then its column groups with their columns, then its row groups with their rows and the rows' cells. Each
element is reported by a pair of events, ``Visit<Class>`` before its children and ``Depart<Class>`` after them, e.g.
:meth:`~pyTooling.Table.Visitor.VisitRow` and :meth:`~pyTooling.Table.Visitor.DepartRow`. A position covered by a
span is reported as a spanned cell (:meth:`~pyTooling.Table.Visitor.VisitSpannedCell`). A visitor overrides the events
it needs; the others do nothing.

Three renderers are visitors. A cell's text is :pycode:`str(value)`, or empty for a cell without a value. A column is as
wide as its longest cell (:attr:`~pyTooling.Table.Column.MaxLength`). A cell's text is padded by the cell's horizontal
alignment, left without one.

.. rubric:: Markdown

:class:`~pyTooling.Table.Markdown.MarkdownRenderer` writes a table in one of two styles, given to its constructor as a
:class:`~pyTooling.Table.Markdown.MarkdownTableStyle`:

+-------------------------+-------------------------------------------------+------------------------------------------+
| Style                   | Expresses                                       | Alignment                                |
+=========================+=================================================+==========================================+
| ``Pipe`` (default)      | one header row; no spans, no footer, no title   | columns (delimiter row)                  |
| GitHub Flavored         |                                                 |                                          |
| Markdown                |                                                 |                                          |
+-------------------------+-------------------------------------------------+------------------------------------------+
| ``Grid``                | header and footer rows, column and row spans,   | columns (``:`` in the line below the     |
| Pandoc's Markdown       | title as a caption                              | header rows)                             |
+-------------------------+-------------------------------------------------+------------------------------------------+

A pipe table's first row is its header row, so the first row group holding rows must be a header row group of exactly
one row: :meth:`~pyTooling.Table.Markdown.MarkdownRenderer.IsValid` checks it, rendering another table raises a
:exc:`~pyTooling.Table.Markdown.MarkdownTableError`. :meth:`~pyTooling.Table.Table.MoveFirstRowToHeader` moves the
table's first row into a new header row group at the top; :meth:`~pyTooling.Table.Table.MoveLastRowToFooter` moves the
last row into a new footer row group at the bottom.

.. code-block:: Python

   from pyTooling.Table          import GroupKind, Cell, Row, Column, RowGroup, ColumnGroup, Table
   from pyTooling.Table.Markdown import MarkdownRenderer

   table = Table(
     columnGroups=(ColumnGroup(GroupKind.Body, (Column(), Column())), ),
     rowGroups=(RowGroup(GroupKind.Body, (Row((Cell("Name"), Cell("Value"))), Row((Cell("x"), Cell("12"))))), )
   )

   renderer = MarkdownRenderer()
   print(renderer.IsValid(table))  # False: the first row is no header row
   table.MoveFirstRowToHeader()
   print(renderer.Render(table))

.. code-block:: Markdown

   | Name | Value |
   |------|-------|
   | x    | 12    |

.. attention::

   A pipe table has one header row, no spans, no column groups and no title:

   * Further header rows and the footer rows are written as body rows.
   * A cell spanning several columns or rows is written at its own position; the positions its span covers are empty.
   * Column groups and the table's title aren't written.

The delimiter row states each column's horizontal alignment
(:attr:`~pyTooling.Table.AlignmentMixin.HorizontalAlignment`): ``:---`` left, ``:---:`` center, ``---:`` right, ``---``
without one. A pipe table has no vertical alignment.

A grid table of Pandoc's Markdown is written like a reStructuredText grid table: a span is one cell, the header rows
are separated by a line of ``=``, which states each column's horizontal alignment (``:==`` left, ``:=:`` center,
``==:`` right). The footer rows at the bottom are enclosed in lines of ``=``; Pandoc reads the first line of ``=`` as
the end of the header rows, so a table without header rows has no footer rows. A table with a title is followed by a
caption (``: title``).

.. code-block:: Python

   from pyTooling.Table.Markdown import MarkdownRenderer, MarkdownTableStyle

   print(MarkdownRenderer(MarkdownTableStyle.Grid).Render(table))  # the table of section Spans

.. code-block:: Markdown

   +-----------------+
   | Measurements    |
   +-----+-----+-----+
   | min | avg | max |
   +=====+=====+=====+
   | 1   | 2   | 3   |
   +-----+-----+-----+

.. rubric:: reStructuredText

:class:`~pyTooling.Table.ReST.ReSTRenderer` writes a table in one of three styles, or picks one (``Auto``), given to its
constructor as a :class:`~pyTooling.Table.ReST.ReSTTableStyle`. The rows of the header row groups at the top are the
header rows. A table with a title is written in a ``table`` directive, a list table has the title as its argument.

+-------------------------+----------------------------------------------------+---------------------------------------+
| Style                   | Spans                                              | Alignment                             |
+=========================+====================================================+=======================================+
| ``Grid`` (default)      | columns and rows                                   | horizontal and vertical               |
+-------------------------+----------------------------------------------------+---------------------------------------+
| ``Simple``              | columns (underlined by ``-``); needs two columns   | horizontal                            |
+-------------------------+----------------------------------------------------+---------------------------------------+
| ``ListTable``           | none                                               | none                                  |
+-------------------------+----------------------------------------------------+---------------------------------------+
| ``Auto``                | as ``Simple``, if the table fits, else as ``Grid`` | as the chosen style                   |
+-------------------------+----------------------------------------------------+---------------------------------------+

:meth:`~pyTooling.Table.ReST.ReSTRenderer.IsValid` checks if the renderer's style expresses a table, rendering another
table raises a :exc:`~pyTooling.Table.ReST.ReSTTableError`. A grid table expresses every table, so ``Auto`` writes every
table: as a simple table, if it fits, else as a grid table;
:attr:`~pyTooling.Table.ReST.ReSTRenderer.RenderedStyle` tells which one was written. The text of a grid
table's cell spanning several rows is in its top, middle or bottom line by the cell's vertical alignment, top without
one. A simple table writes an empty cell of its first column as an empty comment (``..``), because a blank first column
continues the row above.

.. code-block:: Python

   from pyTooling.Table.ReST import ReSTRenderer, ReSTTableStyle

   print(ReSTRenderer().Render(table))                       # the table of section Spans, as a grid table
   print(ReSTRenderer(ReSTTableStyle.Simple).Render(table))  # ... as a simple table

.. tab-set::

   .. tab-item:: Grid

      .. code-block:: ReST

         +-----------------+
         | Measurements    |
         +-----+-----+-----+
         | min | avg | max |
         +=====+=====+=====+
         | 1   | 2   | 3   |
         +-----+-----+-----+

   .. tab-item:: Simple

      .. code-block:: ReST

         ===  ===  ===
         Measurements
         -------------
         min  avg  max
         ===  ===  ===
         1    2    3
         ===  ===  ===

   .. tab-item:: ListTable (without the span)

      .. code-block:: ReST

         .. list-table::
            :header-rows: 2

            * - Measurements
              -
              -
            * - min
              - avg
              - max
            * - 1
              - 2
              - 3

.. attention::

   * The three styles have no footer and no column groups: footer rows are written as body rows, column groups aren't
     written. A table of header rows only is written without a header, because a table needs a body row.
   * A cell's text is reStructuredText: markup in it is interpreted. A text with a line break, or - in a grid or simple
     table - longer than its cell's length (:pycode:`len(value)`), raises a :exc:`ValueError`.

.. _STRUCT/Table/Text:

.. rubric:: Plain text

:class:`~pyTooling.Table.Text.TextRenderer` writes a table as plain text for command line output: a line per row, the
columns aligned and joined by a separator (default: two blanks). The text has no escape sequences and no blanks at the
end of a line, so a left aligned last column isn't padded. A cell spanning several columns covers the separators, the
text of a cell spanning several rows is in its top, middle or bottom row by its vertical alignment. Header, body and
footer rows follow each other; a line of the ``headerRule`` character (default ``-``, ``None`` for none) follows the
header rows. The title and
the column groups aren't written. A text with a line break raises a :exc:`ValueError`. A
:class:`~pyTooling.TerminalUI.TerminalApplication` writes a table by
:meth:`~pyTooling.TerminalUI.TerminalApplication.WriteTable` (:ref:`TERM/WriteTable`).

.. code-block:: Python

   from pyTooling.Table      import GroupKind, Cell, Row, Column, RowGroup, ColumnGroup, Table
   from pyTooling.Table.Text import TextRenderer

   table = Table(
     columnGroups=(ColumnGroup(GroupKind.Body, (Column(), Column(), Column())), ),
     rowGroups=(
       RowGroup(GroupKind.Header, (Row((Cell("ID"), Cell("PRIORITY"), Cell("TITLE"))), )),
       RowGroup(GroupKind.Body, (
         Row((Cell("VM1"), Cell("high"), Cell("Name resolution ignores context items"))),
         Row((Cell("VM2"), Cell("low"), Cell("Typo")))
       ))
     )
   )

   print(TextRenderer().Render(table), end="")

.. code-block:: text

   ID   PRIORITY  TITLE
   ----------------------------------------------------
   VM1  high      Name resolution ignores context items
   VM2  low       Typo


.. _STRUCT/Table/CSV:

CSV Files
*********

:mod:`pyTooling.Table.CSV` reads and writes a table as comma-separated values (CSV): each line is a row, each field a
cell. :meth:`Table.FromCSV() <pyTooling.Table.Table.FromCSV>` reads a CSV file into a new table,
:meth:`~pyTooling.Table.Table.ToCSV` writes a table as a CSV file:

.. code-block:: Python

   from pathlib         import Path
   from pyTooling.Table import Table

   table = Table.FromCSV(Path("Results.csv"), converters={"Value": int})
   table.ToCSV(Path("Copy.csv"))

Both are shortcuts for a :class:`~pyTooling.Table.CSV.CSVReader` and a :class:`~pyTooling.Table.CSV.CSVWriter`. A
reader or a writer is configured once and reads or writes many files; :meth:`~pyTooling.Table.CSV.CSVReader.Parse`
and :meth:`~pyTooling.Table.CSV.CSVWriter.Render` read and write a CSV text instead of a file.

.. rubric:: Reading

A read table has a body column group of one column per field, and a body row group of the lines. With ``header``
(default), the first line becomes a header row group, and its texts become the column IDs; an empty text gives a column
without an ID. A cell's value is the field's text. A converter per column - a callable taking the text, by column ID or
by column index - converts the texts of the column's body cells.

.. code-block:: Python

   from pyTooling.Table.CSV import CSVReader

   reader = CSVReader(converters={"Value": int, 0: str.upper})
   table =  reader.Parse("Name,Value\r\nalpha,1\r\nbeta,2\r\n")

   print(table.GetColumn("Value").Cells[2].Value + 1)  # 3
   print(table.Rows[1].Cells[0].Value)                 # ALPHA

Every line needs the same number of fields, an empty line is no row. A line with another number of fields, a header
text given twice, a converter naming no column and a failing converter raise a
:exc:`~pyTooling.Table.CSV.CSVTableError` naming the line.

.. rubric:: Writing

A written table's rows are the rows of its header row groups, then those of its body row groups, then those of its
footer row groups. A cell's value is written as :pycode:`str(value)`, a cell without a value as an empty field. A CSV
text has no spans: :meth:`~pyTooling.Table.CSV.CSVWriter.IsValid` checks that no cell spans several columns or rows,
writing another table raises a :exc:`~pyTooling.Table.CSV.CSVTableError`.

.. code-block:: Python

   from pyTooling.Table     import GroupKind, Cell, Row, Column, RowGroup, ColumnGroup, Table
   from pyTooling.Table.CSV import CSVWriter

   table = Table(
     columnGroups=(ColumnGroup(GroupKind.Body, (Column(), Column())), ),
     rowGroups=(
       RowGroup(GroupKind.Header, (Row((Cell("Name"), Cell("Value"))), )),
       RowGroup(GroupKind.Body, (Row((Cell("ALPHA"), Cell(1))), Row((Cell("BETA"), Cell(2)))))
     )
   )

   print(CSVWriter().Render(table), end="")

.. code-block:: text

   Name,Value
   ALPHA,1
   BETA,2

.. attention::

   A CSV text has no title, no column groups, no IDs, no alignment and no key-value-pairs: they aren't written. Several
   header rows are written, but reading takes the first line as the header row only.

.. rubric:: Dialects

A :class:`~pyTooling.Table.CSV.Dialect` is the syntax of a CSV text: the delimiter between fields, the quote character
and the escape character, the line terminator, and which fields are quoted (:class:`~pyTooling.Table.CSV.Quoting`).
A reader and a writer take a dialect, the default is Excel's. The standard library's dialects are classmethods:

+-------------------------------------------------+--------------------------+-------------+------------------+
| Dialect                                         | Delimiter                | Line ending | Quoted fields    |
+=================================================+==========================+=============+==================+
| :meth:`~pyTooling.Table.CSV.Dialect.Excel`      | ``,``                    | ``\r\n``    | if needed        |
+-------------------------------------------------+--------------------------+-------------+------------------+
| :meth:`~pyTooling.Table.CSV.Dialect.ExcelTab`   | tab                      | ``\r\n``    | if needed        |
+-------------------------------------------------+--------------------------+-------------+------------------+
| :meth:`~pyTooling.Table.CSV.Dialect.Unix`       | ``,``                    | ``\n``      | all              |
+-------------------------------------------------+--------------------------+-------------+------------------+

A dialect is immutable. Its constructor takes each setting, :meth:`~pyTooling.Table.CSV.Dialect.With` derives a dialect
with other settings:

.. code-block:: Python

   from pyTooling.Table.CSV import Dialect, Quoting, CSVWriter

   semicolon = Dialect.Excel().With(delimiter=";")
   escaped =   Dialect(delimiter="|", quoteCharacter=None, escapeCharacter="\\", quoting=Quoting.Never)

   print(CSVWriter(semicolon).Render(table), end="")

.. code-block:: text

   Name;Value
   ALPHA;1
   BETA;2

A dialect hands its settings to the standard library's :mod:`csv` module, which reads and writes the fields. With
:attr:`Quoting.NonNumeric <pyTooling.Table.CSV.Quoting.NonNumeric>`, the :mod:`csv` module reads an unquoted field as a
:class:`float`.


.. _STRUCT/Table/JSON:

JSON Files
**********

:mod:`pyTooling.Table.JSON` writes and reads a table as JSON. :meth:`~pyTooling.Table.Table.ToJSON` writes a table as a
JSON file, :meth:`Table.FromJSON() <pyTooling.Table.Table.FromJSON>` reads one into a new table:

.. code-block:: Python

   from pathlib         import Path
   from pyTooling.Table import Table

   table.ToJSON(Path("Results.json"))  # the table of section Tables
   copy = Table.FromJSON(Path("Results.json"))

Both are shortcuts for a :class:`~pyTooling.Table.JSON.JSONWriter` and a :class:`~pyTooling.Table.JSON.JSONReader`. A
writer or a reader is configured once and writes or reads many files; :meth:`~pyTooling.Table.JSON.JSONWriter.Render`
and :meth:`~pyTooling.Table.JSON.JSONReader.Parse` write and read a JSON text instead of a file. A file is encoded in
UTF-8.

.. rubric:: Documents

A **document** is a JSON object holding the whole table, so a table is read back as it was written: the format version
(``format``), the table's ID, title, value, alignment and key-value-pairs, its column groups with their columns and its
row groups with their rows and cells. A group states its kind. An element states only what it has, e.g. no ``id`` for
an element without an ID, and only its own alignment. A cell spanning several columns or rows states its
``columnSpan`` and ``rowSpan``; a position covered by a span is ``null``.

.. code-block:: Python

   from pyTooling.Table      import GroupKind, Cell, Row, Column, RowGroup, ColumnGroup, Table
   from pyTooling.Table.JSON import JSONWriter

   table = Table(
     title="Results",
     columnGroups=(ColumnGroup(GroupKind.Body, (Column(columnID="name"), Column(columnID="value"))), ),
     rowGroups=(RowGroup(GroupKind.Body, (Row((Cell("x"), Cell(12)), "x"), )), )
   )

   print(JSONWriter().Render(table))

.. code-block:: JSON

   {
     "format": "1.0",
     "title": "Results",
     "columnGroups": [
       {
         "kind": "Body",
         "columns": [
           {
             "id": "name"
           },
           {
             "id": "value"
           }
         ]
       }
     ],
     "rowGroups": [
       {
         "kind": "Body",
         "rows": [
           {
             "id": "x",
             "cells": [
               {
                 "value": "x"
               },
               {
                 "value": 12
               }
             ]
           }
         ]
       }
     ]
   }

The reader validates a document against the JSON Schema of the format version it states, :ref:`Table v1.0
<SCHEMAS/Table-v1.0>` (:data:`~pyTooling.Table.JSON.SCHEMA_FILES`), so reading a document needs the package
``jsonschema``, which the extra ``pyTooling[table]`` installs. Then it checks what a schema can't: one cell per column
in each row, unique IDs, and spans matching the ``null`` positions.

.. rubric:: Records

As another dialect (:attr:`JSONDialect.Records <pyTooling.Table.JSON.JSONDialect.Records>`), the writer and the reader
use **records**: a JSON array of objects, one per body row, mapping each column's ID to the row's value in that column.
A writer needs an ID of type :class:`str` for each column and no spans
(:meth:`~pyTooling.Table.JSON.JSONWriter.IsValid`). A reader creates a column per key, in the order the keys appear
first; a record without a key gets a cell without a value in that column.

.. code-block:: Python

   from pyTooling.Table.JSON import JSONDialect

   print(JSONWriter(JSONDialect.Records, indent=None).Render(table))

.. code-block:: JSON

   [{"name": "x", "value": 12}]

.. attention::

   Records hold the body rows' values only: no title, no groups, no row IDs, no alignment and no key-value-pairs, no
   header and no footer rows.

.. rubric:: Grouped Records

As a third dialect (:attr:`JSONDialect.GroupedRecords <pyTooling.Table.JSON.JSONDialect.GroupedRecords>`), the writer
and the reader use **grouped records**: a JSON object of the format version (``format``), the table's ID and title, if
it has them, the column IDs (``columns``), and the records of the header, body and footer rows (``headers``, ``body``,
``footers``). The rows of several row groups of one kind are one list; a kind without rows is left out, like a missing
ID or title. As for records, a writer needs an ID of type :class:`str` for each column and no spans, and the row groups
in the order header, body, footer. A table with a header row group between two body row groups doesn't fit
(:meth:`~pyTooling.Table.JSON.JSONWriter.IsValid`).

.. code-block:: Python

   from pyTooling.Table      import GroupKind, Cell, Row, Column, RowGroup, ColumnGroup, Table
   from pyTooling.Table.JSON import JSONDialect, JSONWriter

   groceries = Table(
     "groceries",
     "Groceries",
     (ColumnGroup(GroupKind.Body, (Column(columnID="item"), Column(columnID="count"), Column(columnID="price"))), ),
     (
       RowGroup(GroupKind.Header, (Row((Cell("Item"), Cell("Count"), Cell("Price"))), )),
       RowGroup(GroupKind.Body, (Row((Cell("apple"), Cell(6), Cell(0.5))), Row((Cell("pear"), Cell(2), Cell(0.7))))),
       RowGroup(GroupKind.Body, (Row((Cell("carrot"), Cell(10), Cell(0.1))), )),
       RowGroup(GroupKind.Footer, (Row((Cell("total"), Cell(18), Cell(5.4))), ))
     )
   )

   print(JSONWriter(JSONDialect.GroupedRecords).Render(groceries))

.. code-block:: JSON

   {
     "format": "1.0",
     "id": "groceries",
     "title": "Groceries",
     "columns": [
       "item",
       "count",
       "price"
     ],
     "headers": [
       {
         "item": "Item",
         "count": "Count",
         "price": "Price"
       }
     ],
     "body": [
       {
         "item": "apple",
         "count": 6,
         "price": 0.5
       },
       {
         "item": "pear",
         "count": 2,
         "price": 0.7
       },
       {
         "item": "carrot",
         "count": 10,
         "price": 0.1
       }
     ],
     "footers": [
       {
         "item": "total",
         "count": 18,
         "price": 5.4
       }
     ]
   }

A reader creates a table of the ID and title stated, a body column group of a column per column ID, and a header, a body
and a footer row group; the body row group always, the header and footer row groups only if they have records. Missing
``headers``, ``body`` and ``footers`` are read as empty lists, a record without a column's key gets a cell without a
value in that column. A key the dialect doesn't know, in the object or in a record, raises a
:exc:`~pyTooling.Table.JSON.JSONTableError`.

.. attention::

   Grouped records hold the table's ID and title, the column IDs and all rows' values by row-group kind: no boundaries
   between row groups of one kind (the fruit and the vegetables are one list), no column groups, no row IDs, no values
   of the table, its groups, rows and columns, no alignment and no key-value-pairs.

.. rubric:: Values

A value is written as the :mod:`json` module writes it: a tuple as an array, the keys of a dictionary as texts. An ID
is a text, a number or a boolean, a key of a key-value-pair a text. A value or an ID JSON can't encode - a
:class:`~datetime.datetime`, a :class:`~pathlib.Path`, an own class, a ``NaN`` - raises a
:exc:`~pyTooling.Table.JSON.JSONTableError` naming its element, e.g. ``Cell in row 2, column 1 has a value JSON can't
encode.``
