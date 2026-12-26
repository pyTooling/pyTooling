.. _STRUCT/Graph/Router:

Connector Router
################

The layered layout routes its edges in the channels between its ranks (see :ref:`STRUCT/Graph/Layout`). The connector
router needs no ranks and no graph: it routes connectors and nets around boxes placed anywhere, e.g. by a layout, by a
designer in a schematic, or as nested states. The routes consist of horizontal and vertical lines, keep a distance to
the boxes, and leave and enter each box perpendicular to its side. All directions are equal.

.. code-block:: python

   from pyTooling.Cartesian2D                     import BoundingBox2D
   from pyTooling.Graph.Layout.Router             import candidateTerminals
   from pyTooling.Graph.Layout.Router.Connections import Connector
   from pyTooling.Graph.Layout.Router.Orthogonal  import OrthogonalRouter

   router = OrthogonalRouter()
   a =      router.AddObstacle("a", BoundingBox2D(0, 0, 60, 30))
   b =      router.AddObstacle("b", BoundingBox2D(200, 80, 260, 110))

   routes = router.Route([Connector("a->b", *candidateTerminals(a, b))])
   for point in routes["a->b"].Points:
     print(point.X, point.Y)

.. pytooling:canvas::
   :caption: Connectors between boxes at free places, a self-loop, and two connectors between the same boxes.

   from pyTooling.Cartesian2D                     import BoundingBox2D
   from pyTooling.Graph.Layout                    import PortSide
   from pyTooling.Graph.Layout.Router             import ObstacleKind, Terminal, candidateTerminals
   from pyTooling.Graph.Layout.Router.Connections import Connector, Net
   from pyTooling.Graph.Layout.Router.Orthogonal  import OrthogonalRouter

   router = OrthogonalRouter()
   boxes =  {name: router.AddObstacle(name, BoundingBox2D(x, y, x + 60, y + 32)) for name, x, y in (
     ("A", 0, 0), ("B", 200, 10), ("C", 100, 80), ("D", 0, 150), ("E", 220, 140), ("F", 110, 200)
   )}
   connectors = [
     Connector(number, *candidateTerminals(boxes[source], boxes[destination]))
     for number, (source, destination) in enumerate(("AB", "AC", "CB", "DE", "AE", "DB", "FB", "EF", "EF", "CC"))
   ]

   canvas = Canvas2D(YAxisDirection.Down)

   def draw(routes, xOffset=0):
     for obstacle in router.Obstacles:
       corners = [Point2D(point.X + xOffset, point.Y) for point in obstacle.BoundingBox.ToRectangle().Points]
       isBox =   obstacle.Kind is ObstacleKind.Solid
       Rectangle(*corners, stroke=Stroke(1, CurrentColor(), LineStyle.Solid if isBox else LineStyle.Dashed),
                 fill=Fill(RGBAColor(70, 130, 180, 0.3)) if isBox else None, parent=canvas)
       if isBox:
         center = obstacle.BoundingBox.Center
         Text(Point2D(center.X + xOffset, center.Y + 3), obstacle.Key, alignment=TextAlignment.Center,
              fill=Fill(CurrentColor()), parent=canvas)

     for route in routes.values():
       for branch in route.Branches:
         Polyline([Point2D(point.X + xOffset, point.Y) for point in branch], stroke=Stroke(1, CurrentColor()),
                  parent=canvas)
         Circle(Point2D(branch[-1].X + xOffset, branch[-1].Y), 2.5, fill=Fill(CurrentColor()), parent=canvas)

       for junction in getattr(route, "Junctions", ()):
         Circle(Point2D(junction.X + xOffset, junction.Y), 2, fill=Fill(CurrentColor()), parent=canvas)

   draw(router.Route(connectors))


.. _STRUCT/Graph/Router/Terminals:

Obstacles and Terminals
***********************

:meth:`~pyTooling.Graph.Layout.Router.Orthogonal.OrthogonalRouter.AddObstacle` adds a box to the router:

* No route passes an obstacle of kind :attr:`ObstacleKind.Solid <pyTooling.Graph.Layout.Router.ObstacleKind.Solid>`:
  a state, a block or a label.
* A route crosses the border of a :attr:`ObstacleKind.Container <pyTooling.Graph.Layout.Router.ObstacleKind.Container>`
  at a cost, so it does only, if its ends are on different sides of the border: a composite state or a hierarchical
  block. No route runs on the border.

A :class:`~pyTooling.Graph.Layout.Router.Terminal` is a place, where a route starts or ends: a point, and the side of
the box, on which the route leaves it. There are two ways to give the ends of a connector:

* A pin has one place. The connector gets one terminal at that end.
* A connector between two states may leave and enter them anywhere. It gets several candidate terminals per end, and the
  router picks the cheapest pair. :func:`~pyTooling.Graph.Layout.Router.candidateTerminals` returns the candidates for
  two obstacles: the middles of the four sides, and the places, where a straight line is possible. These terminals have
  a range (:attr:`Terminal.Slide <pyTooling.Graph.Layout.Router.Terminal.Slide>`), within which they slide along their
  side, so several routes at one side don't end at the same point.

A terminal on the border of a container may lead inwards: on the west side with side
:attr:`~pyTooling.Graph.Layout.PortSide.East`. ``candidateTerminals()`` does that, if one obstacle is inside of the
other.

.. pytooling:canvas::
   :caption: A container: the connector between its boxes stays inside, the one passing by stays outside.

   from pyTooling.Cartesian2D                     import BoundingBox2D
   from pyTooling.Graph.Layout                    import PortSide
   from pyTooling.Graph.Layout.Router             import ObstacleKind, Terminal, candidateTerminals
   from pyTooling.Graph.Layout.Router.Connections import Connector, Net
   from pyTooling.Graph.Layout.Router.Orthogonal  import OrthogonalRouter

   router = OrthogonalRouter()
   boxes =  {name: router.AddObstacle(name, BoundingBox2D(x, y, x + 60, y + 32)) for name, x, y in (
     ("A", 110, 20), ("B", 230, 70), ("C", 0, 45), ("D", 370, 45)
   )}
   state =  router.AddObstacle("State", BoundingBox2D(90, 0, 320, 122), ObstacleKind.Container)
   connectors = [
     Connector("inside",   *candidateTerminals(boxes["A"], boxes["B"])),
     Connector("into",     *candidateTerminals(boxes["C"], boxes["A"])),
     Connector("passing",  *candidateTerminals(boxes["C"], boxes["D"])),
     Connector("from",     *candidateTerminals(state, boxes["B"]))
   ]

   canvas = Canvas2D(YAxisDirection.Down)

   def draw(routes, xOffset=0):
     for obstacle in router.Obstacles:
       corners = [Point2D(point.X + xOffset, point.Y) for point in obstacle.BoundingBox.ToRectangle().Points]
       isBox =   obstacle.Kind is ObstacleKind.Solid
       Rectangle(*corners, stroke=Stroke(1, CurrentColor(), LineStyle.Solid if isBox else LineStyle.Dashed),
                 fill=Fill(RGBAColor(70, 130, 180, 0.3)) if isBox else None, parent=canvas)
       if isBox:
         center = obstacle.BoundingBox.Center
         Text(Point2D(center.X + xOffset, center.Y + 3), obstacle.Key, alignment=TextAlignment.Center,
              fill=Fill(CurrentColor()), parent=canvas)

     for route in routes.values():
       for branch in route.Branches:
         Polyline([Point2D(point.X + xOffset, point.Y) for point in branch], stroke=Stroke(1, CurrentColor()),
                  parent=canvas)
         Circle(Point2D(branch[-1].X + xOffset, branch[-1].Y), 2.5, fill=Fill(CurrentColor()), parent=canvas)

       for junction in getattr(route, "Junctions", ()):
         Circle(Point2D(junction.X + xOffset, junction.Y), 2, fill=Fill(CurrentColor()), parent=canvas)

   draw(router.Route(connectors))


.. _STRUCT/Graph/Router/Nets:

Nets
****

A :class:`~pyTooling.Graph.Layout.Router.Connections.Net` joins a driver with one or more sinks. Its route is a
:class:`~pyTooling.Graph.Layout.Router.Connections.NetRoute`, a tree with a branch per sink: the first branch starts at
the driver, each further one at a junction (:attr:`NetRoute.Junctions
<pyTooling.Graph.Layout.Router.Connections.NetRoute.Junctions>`) on a branch before it. The router joins the sink next,
which is the cheapest to reach.

.. code-block:: python

   driver = Terminal(Point2D(60, 15), PortSide.East, owner=a)
   sinks =  [Terminal(Point2D(200, 95), PortSide.West, owner=b), Terminal(Point2D(230, 80), PortSide.North, owner=b)]
   route =  router.Route([Net("clk", driver, sinks)])["clk"]
   print(route.Branches, route.Junctions)

.. pytooling:canvas::
   :caption: An accumulator placed by hand: six nets between pins, one of them with two sinks.

   from pyTooling.Cartesian2D                     import BoundingBox2D
   from pyTooling.Graph.Layout                    import PortSide
   from pyTooling.Graph.Layout.Router             import ObstacleKind, Terminal, candidateTerminals
   from pyTooling.Graph.Layout.Router.Connections import Connector, Net
   from pyTooling.Graph.Layout.Router.Orthogonal  import OrthogonalRouter

   router = OrthogonalRouter()
   blocks = {name: router.AddObstacle(name, BoundingBox2D(x, y, x + 50, y + 40)) for name, x, y in (
     ("x", -90, -4), ("add", 0, 0), ("clk", -90, 80), ("reg", 110, 20), ("mul", 110, 100), ("out", 230, 12),
     ("k", 0, 110)
   )}

   def pin(name, side, offset):
     box = blocks[name].BoundingBox
     x =   box.MaxX if side is PortSide.East else box.MinX
     return Terminal(Point2D(x, box.MinY + offset), side, owner=blocks[name])

   east =  PortSide.East
   west =  PortSide.West
   nets =  [
     Net("x",   pin("x",   east, 16), [pin("add", west, 12)]),
     Net("s",   pin("add", east, 20), [pin("reg", west, 12)]),
     Net("clk", pin("clk", east, 20), [pin("reg", west, 30)]),
     Net("q",   pin("reg", east, 20), [pin("out", west, 28), pin("mul", east, 20)]),
     Net("k",   pin("k",   east, 20), [pin("mul", west, 30)]),
     Net("p",   pin("mul", west, 10), [pin("add", west, 30)])
   ]

   canvas = Canvas2D(YAxisDirection.Down)

   def draw(routes, xOffset=0):
     for obstacle in router.Obstacles:
       corners = [Point2D(point.X + xOffset, point.Y) for point in obstacle.BoundingBox.ToRectangle().Points]
       isBox =   obstacle.Kind is ObstacleKind.Solid
       Rectangle(*corners, stroke=Stroke(1, CurrentColor(), LineStyle.Solid if isBox else LineStyle.Dashed),
                 fill=Fill(RGBAColor(70, 130, 180, 0.3)) if isBox else None, parent=canvas)
       if isBox:
         center = obstacle.BoundingBox.Center
         Text(Point2D(center.X + xOffset, center.Y + 3), obstacle.Key, alignment=TextAlignment.Center,
              fill=Fill(CurrentColor()), parent=canvas)

     for route in routes.values():
       for branch in route.Branches:
         Polyline([Point2D(point.X + xOffset, point.Y) for point in branch], stroke=Stroke(1, CurrentColor()),
                  parent=canvas)
         Circle(Point2D(branch[-1].X + xOffset, branch[-1].Y), 2.5, fill=Fill(CurrentColor()), parent=canvas)

       for junction in getattr(route, "Junctions", ()):
         Circle(Point2D(junction.X + xOffset, junction.Y), 2, fill=Fill(CurrentColor()), parent=canvas)

   draw(router.Route(nets))


.. _STRUCT/Graph/Router/Costs:

Costs
*****

The router minimizes the cost of each route: its length, plus

* ``bendPenalty`` per bend,
* ``crossingPenalty`` per crossing with another route,
* ``sharePenalty`` per length on top of another route, and
* ``containerPenalty`` per container's border the route crosses.

All penalties are in units of length: with the default of 40 per bend, a route takes a detour of 80 to save two bends.
``buffer`` is the distance of the routes to the boxes. ``stubLength`` is the length of the straight line at each
terminal, which has room for an arrowhead. Between two boxes facing each other, there is room for a bend only, if the
gap is at least twice the longer one of both; a straight line fits into every gap.

The connections are routed one after the other: the nets first, then the connectors from the shortest to the longest
distance, the self-loops last. The first ones don't know the later ones. So afterwards, each one is routed again, now
knowing all others. ``reroutingPasses`` of
:meth:`~pyTooling.Graph.Layout.Router.Orthogonal.OrthogonalRouter.Route` is the number of these passes.


.. _STRUCT/Graph/Router/Nudging:

Nudging
*******

Often, the cheapest routes run on the same line. After routing, the lines on top of each other are moved apart into
parallel tracks in a distance of ``nudgeSpacing``. The order of the tracks follows from the directions, in which the
routes part from each other, so moving them adds no crossing. A line moves only within the free space next to it, and a
line at a pin stays. ``nudge=False`` of :meth:`~pyTooling.Graph.Layout.Router.Orthogonal.OrthogonalRouter.Route` leaves
all lines, where the search has put them.

.. pytooling:canvas::
   :caption: The same connectors without nudging (left) and with nudging (right).

   from pyTooling.Cartesian2D                     import BoundingBox2D
   from pyTooling.Graph.Layout                    import PortSide
   from pyTooling.Graph.Layout.Router             import ObstacleKind, Terminal, candidateTerminals
   from pyTooling.Graph.Layout.Router.Connections import Connector, Net
   from pyTooling.Graph.Layout.Router.Orthogonal  import OrthogonalRouter

   router = OrthogonalRouter()
   boxes =  {name: router.AddObstacle(name, BoundingBox2D(x, y, x + 50, y + 50)) for name, x, y in (
     ("A", 0, 0), ("B", 0, 75), ("C", 170, 100), ("D", 170, 175)
   )}
   connectors = [
     Connector(number, *candidateTerminals(boxes[source], boxes[destination]))
     for number, (source, destination) in enumerate(("AC", "AC", "AD", "BD", "BD", "BC"))
   ]

   canvas = Canvas2D(YAxisDirection.Down)

   def draw(routes, xOffset=0):
     for obstacle in router.Obstacles:
       corners = [Point2D(point.X + xOffset, point.Y) for point in obstacle.BoundingBox.ToRectangle().Points]
       isBox =   obstacle.Kind is ObstacleKind.Solid
       Rectangle(*corners, stroke=Stroke(1, CurrentColor(), LineStyle.Solid if isBox else LineStyle.Dashed),
                 fill=Fill(RGBAColor(70, 130, 180, 0.3)) if isBox else None, parent=canvas)
       if isBox:
         center = obstacle.BoundingBox.Center
         Text(Point2D(center.X + xOffset, center.Y + 3), obstacle.Key, alignment=TextAlignment.Center,
              fill=Fill(CurrentColor()), parent=canvas)

     for route in routes.values():
       for branch in route.Branches:
         Polyline([Point2D(point.X + xOffset, point.Y) for point in branch], stroke=Stroke(1, CurrentColor()),
                  parent=canvas)
         Circle(Point2D(branch[-1].X + xOffset, branch[-1].Y), 2.5, fill=Fill(CurrentColor()), parent=canvas)

       for junction in getattr(route, "Junctions", ()):
         Circle(Point2D(junction.X + xOffset, junction.Y), 2, fill=Fill(CurrentColor()), parent=canvas)

   draw(router.Route(connectors, nudge=False))
   draw(router.Route(connectors), xOffset=280)


.. _STRUCT/Graph/Router/Unroutable:

Connections without a Route
***************************

A connection has no route, if a terminal has no room for its stub, or if boxes enclose it. It isn't dropped silently:
the router reports an :exc:`~pyTooling.Graph.Layout.Router.Connections.UnroutableConnectionWarning` with the connection.
If the route of a net doesn't reach all sinks, it's an
:exc:`~pyTooling.Graph.Layout.Router.Connections.UnreachedSinksWarning` with the missing ones. Both are critical
warnings, so they must be collected:

.. code-block:: python

   from pyTooling.Warning import WarningCollector

   with WarningCollector() as warnings:
     routes = router.Route(connectors)

   for warning in warnings:
     print(warning, *warning.__notes__)


.. _STRUCT/Graph/Router/Algorithm:

Algorithm
*********

1. *Visibility graph*: lines start at the corners of the boxes, ``buffer`` away from them, and at the terminals, and end
   at the next box. Their intersections are the nodes. The costs of a line are kept as prefix sums, so the cost of a leg
   of any length is one subtraction, and a new route changes only the lines it crosses (Wybrow, Marriott, Stuckey 2010
   [#Wybrow2010]_).
2. *Search*: a cheapest route for length and bends bends only around the corners of boxes. So an A* search goes from
   corner to corner, each step an L-shaped connection with at most one bend (Marriott, Stuckey, Wybrow 2014
   [#Marriott2014]_). These steps depend on the boxes only and are computed once.
3. *Nets* grow as trees (see :ref:`STRUCT/Graph/Router/Nets`).
4. *Rerouting* and *nudging* follow.

The time depends on the number of boxes and on the distances: a diagram of 49 boxes and 60 connectors between
neighbours takes about 0.1 s, 100 boxes and 160 connectors between any of them about 1.5 s.

.. rubric:: References

.. [#Wybrow2010] M. Wybrow, K. Marriott, P. J. Stuckey: *Orthogonal Connector Routing*. GD 2009, LNCS 5849, 2010,
   pp. 219-231, :doi:`10.1007/978-3-642-11805-0_22`.
.. [#Marriott2014] K. Marriott, P. J. Stuckey, M. Wybrow: *Seeing Around Corners: Fast Orthogonal Connector Routing*.
   Diagrams 2014, LNCS 8578, pp. 31-37, :doi:`10.1007/978-3-662-44043-8_4`.
