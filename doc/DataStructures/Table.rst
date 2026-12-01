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
