---
title: Curves
description: Lines, arcs, circles, catenaries, curves through points or drawn by hand, and the nodes that divide, cut, offset and label them.
---

Curves are axes, edges, profiles, paths and cables. They are teal on the canvas.

**On a curve, a position is a fraction or a distance.** Many nodes here ask *where* on the curve: a **fraction**
goes from `0` (the start) to `1` (the end), so `0.5` is the middle; a **distance** is in metres from the start, and
negative from the end.

## Line

![Line](/images/manual/nodes/line.png)

**What for.** A beam, an edge, an axis between two points.

**How.** Connect a point to **from** and another to **to**. If the points are lists, you get many lines.

**What it does.**

| Input | What it means |
|---|---|
| **from**, **to** | the two ends: points, or lists of points (one line for each pair) |

**Tips.**
- **Columns from a slab down to the ground:** the corners of the slab to **from**, and the same corners moved down
  (a **Move** with a negative distance) to **to**.

## Line by direction

![Line by direction](/images/manual/nodes/line-by-direction.png)

**What for.** A mast, a column, a perpendicular: a line that starts at a point and goes some way.

**How.** Connect the point to **from**, give a **direction** and a **length**.

**What it does.**

| Input | What it means |
|---|---|
| **from** | where it starts |
| **direction** | which way it goes; upwards by default (`0 0 1`) |
| **length** | how long; negative, the other way |

**Tips.**
- **Columns of different heights:** the **length** from an **Attractor** or a **Series**, one per point.

## Arc

![Arc](/images/manual/nodes/arc.png)

**What for.** A curved edge, a vault profile, a bend that continues a curve without a kink.

**How.** Choose the **mode** and give what it asks for.

**What it does.**

| Mode | What you give |
|---|---|
| *three points* | the **start**, a **middle** point it passes through, and the **end** |
| *centre and angles* | the **centre**, the **radius**, and the angles **from** and **to** (degrees; 0° towards +X, counter-clockwise) |
| *start, direction and end* | the **start**, the **direction** it leaves in, and the **end**: it continues a curve without a kink |

The **plane** lays it in *plan*, *elevation* or *side elevation*.

**Tips.**
- To continue a curve smoothly, connect the **Tangent** of its end to **direction**.
- **The profile of a barrel vault:** *three points* in *elevation*, with the middle point at the height of the crown.

## Catenary

![Catenary](/images/manual/nodes/catenary.png)

**What for.** The exact shape of a chain or a cable hanging between two points. Turned upside down, the arch or vault
that works mainly in compression, as Gaudí did with his hanging models.

**How.** Give the **start**, the **end** and the **length** of the cable.

**What it does.**

| Input | What it means |
|---|---|
| **start**, **end** | where the cable hangs from |
| **length** | longer, it sags more; shorter than the distance, it stays taut |
| **length in** | *metres*, or *times the distance* between the ends (`1.2`: a fifth longer), for many cables at different spans |
| **gravity** | where it hangs towards; upwards (`0 0 1`) gives the arch |

**Tips.**
- Its points are evenly spaced along it, ready for **Points on curve** or for hangers.
- **An arch that works in compression:** **gravity** `0 0 1`. The same idea in a surface is the recipe
  [A vault that finds its own shape](/manual/recipes/hanging-vault/).

## Circle

![Circle](/images/manual/nodes/circle.png)

**What for.** A column section, a round window, an ellipse, a circle touching a curve.

**How.** Write the **radius**; it is centred on the origin unless you connect a **centre**. For many circles,
connect many centres.

**What it does.**

| Input | What it means |
|---|---|
| **mode** | *centre and radius* or *tangent to a curve* (it touches the curve at a point without crossing it) |
| **centre**, **radius** | the usual circle |
| **radius 2** | empty: a circle; with a value: an ellipse |
| **curve**, **at**, **size**, **side** | tangent mode: which curve, where (a fraction or a distance), and on which side |
| **plane** | *plan*, *elevation* or *side elevation* |
| **normal** | which way it faces; the normals of a surface lay it on the surface |

**Tips.**
- **Round openings that grow towards a point:** the centres of a **Grid**, and the **radius** from an **Attractor**.

## Curve through points

![Curve through points](/images/manual/nodes/curve-through-points.png)

**What for.** To join points into a curve: a profile, a path, the edge of a roof.

**How.** Connect the **points**. They are joined along a level, the last one if you leave **along** empty.

**What it does.**

| Input | What it means |
|---|---|
| **points** | the points to join |
| **along** | the level of the points to join; empty: the last |
| **smooth** | yes: a smooth curve; no: a polyline with corners |
| **closed** | yes: back to the first point |

**Tips.**
- With a grid of points, `row × column`, you get one curve per row or per column, depending on **along**.

## Transition curve

![Transition curve](/images/manual/nodes/transition-curve.png)

**What for.** To join the end of one curve to the start of another, smoothly, without kinks.

**How.** Connect the curve it starts from to **a** and the one it arrives at to **b**.

**What it does.**

| Input | What it means |
|---|---|
| **a**, **b** | the curve it starts from and the one it arrives at |
| **bulge** | `0.1`: almost straight · `1`: very wide |
| **join** | yes: gives *a + transition + b* as one curve |

**Tips.**
- **A path that joins two straight walks:** two **Lines** and a Transition curve; with **join**, one curve to
  **Offset** or **Sweep**.

## Drawn curve

![Drawn curve](/images/manual/nodes/drawn-curve.png)

**What for.** To draw a curve with the mouse, right in the 3D view.

**How.** Click in the view to place its points, then drag them.

**What it does.**

| Input | What it means |
|---|---|
| **points** | the points drawn in the 3D view |
| **mode** | *through points*: the curve passes through them · *by control points*: they pull it like magnets |
| **degree** | `1`: a polyline · `3`: smooth · up to `5`: tauter |
| **closed** | yes: a closed curve |

**Tips.**
- Hold **Shift** while you draw to line the point up with the others.
- **A free plan:** a closed Drawn curve into an **Extrude** with caps.

## NURBS Curve

![NURBS Curve](/images/manual/nodes/nurbs-curve.png)

**What for.** Full control of a free curve: its control points pull it like magnets, with degree, weights and knots.

**How.** Connect some **points**, or draw them with **Edit curve**. In *pen* mode, place anchors it passes through,
with handles that shape it.

**What it does.**

| Input | What it means |
|---|---|
| **mode** | *control points* or *pen* |
| **points**, **stroke** | the control points, or the anchors and handles of the pen (drawn with **Edit curve**) |
| **along** | the level of the points of one curve; empty: the last |
| **degree** | `1`: the polyline of the points · `2`: arcs · `3`: smooth · up to `7`: tauter |
| **weights** | how much each point pulls: `1` is normal, more brings the curve closer |
| **knots**, **list** | how the curve is spread between the points: evenly, by distance, halfway, or by hand (the **list**) |
| **closed** | yes: a closed curve |

**Tips.**
- A curve from another program comes with its knots: paste them in **list** with **knots** *by hand*.
- When you just want to draw, **Drawn curve** is quicker.

## Points on curve

![Points on curve](/images/manual/nodes/points-on-curve.png)

**What for.** Points along a curve: posts every 3 m, 20 equal divisions, the middle of an edge.

**How.** Connect the **curve** and choose the **mode**.

**What it does.**

| Mode | What it gives |
|---|---|
| *parts* | **count** points, evenly spread along the curve |
| *every* | one point every **distance** metres |
| *fraction* | the **positions** as fractions: `0.5` · `0.25; 0.75` |
| *distance* | the **positions** in metres: `2; -2` (2 m from each end) |

The **level** names the new list (*point* by default).

**Tips.**
- Name the **level** (*post*, *rib*), so the points combine well later.

## Tangent

![Tangent](/images/manual/nodes/tangent.png)

**What for.** The direction of a curve at some points: where it goes, or its perpendicular. To orient pieces along a
path, or to continue a curve.

**How.** Connect the **curve**, choose **what** (*tangent* or *normal*) and where, as in Points on curve.

**What it does.**

| Input | What it means |
|---|---|
| **curve** | the curve |
| **what** | *tangent*: where it goes · *normal*: its perpendicular in the plane of the curve (to the left) |
| **mode**, **count**, **distance**, **positions** | where, as in Points on curve |
| **level** | the name of the new list (*point* by default) |

**Tips.**
- With **Points on curve** at the same positions, you get each point and its direction.
- **Pieces along a path:** the points to **to** and the tangents to **to direction** of an **Orient**.

## Flip curve

**What for.** To reverse curves, so they start where they ended. With a **direction**, all of them end up going the
same way: before a **Loft**, so it does not come out twisted.

**How.** Connect the curves. Without a direction it reverses them all; with one, only those going against it.

**What it does.**

| Input | What it means |
|---|---|
| **curve** | the curves |
| **direction** | empty: flips them all · a vector: only those going against it (closed ones: by the way they turn) |

**Tips.**
- **Sections of a roof drawn in any direction:** a Flip curve with **direction** `1 0 0` before the **Loft**.

## Cut curve

![Cut curve](/images/manual/nodes/cut-curve.png)

**What for.** To cut each curve into pieces and work on them one by one.

**How.** Connect the curve and choose how: *parts* `4` gives four equal pieces.

**What it does.**

| Input | What it means |
|---|---|
| **curve** | the curves |
| **mode** | *parts*, *every*, *fraction*, *distance*, or *at points* (where some points fall) |
| **count**, **distance**, **positions**, **points** | the values of each mode (with *every*, the last piece is what is left) |
| **level** | the name of the list of pieces (*segment* by default) |

**Tips.**
- **A wall cut at its openings:** *at points*, with the points of the openings along its axis.

## Rounded rectangle

![Rounded rectangle](/images/manual/nodes/rounded-rectangle.png)

**What for.** The outline of a rectangle with rounded corners, in plan: a table, a pool, a plot.

**How.** Write the **width**, the **height** and the **radius** of the corners.

**What it does.**

| Input | What it means |
|---|---|
| **width**, **height** | its size |
| **radius** | of the corners |
| **origin** | the lower-left corner |
| **corner** | *round*: an arc · *continuous curve*: its curvature grows little by little from the side, without the slight kink of the arc (the corners of a phone icon, a «squircle»); it starts a little further along the side |

**Tips.**
- **A slab with rounded corners:** the outline into a **Cap**, then **Thicken**.
- **A softer corner for a piece of furniture or a pool:** *continuous curve* looks as big as the arc of the same
  radius, but without the line where the straight side ends.

## Part of curve

![Part of curve](/images/manual/nodes/part-of-curve.png)

**What for.** The piece of a curve between two fractions of its length: an arc of a circle, a piece of an edge.

**How.** Give **from** and **to**, from `0` (the start) to `1` (the end). On a closed curve it can wrap around.

**What it does.**

| Input | What it means |
|---|---|
| **curve** | the curve |
| **from**, **to** | from `0` (the start) to `1` (the end); on a closed curve it can wrap around |

**Tips.**
- **A semicircle:** a **Circle** with **from** `0` and **to** `0.5`.

## Arrow

![Arrow](/images/manual/nodes/arrow.png)

**What for.** To see a vector, a direction or a force, as an arrow at a point. It also works as a line.

**How.** Connect the vector, and the point where it starts to **from**.

**What it does.**

| Input | What it means |
|---|---|
| **from** | where the arrow starts |
| **vector** | the direction and size |
| **scale** | to see it longer or shorter |

**Tips.**
- **To check where panels face:** the **Normals** of the panels as **vector** and their **Centres** as **from**.

## Join nearest

![Join nearest](/images/manual/nodes/join-nearest.png)

**What for.** A network of bars: each point joined to its nearest neighbours.

**How.** Connect the **points** and say how many neighbours (**count**) each one joins.

**What it does.**

| Input | What it means |
|---|---|
| **points** | the points |
| **count** | how many neighbours each point is joined to |
| **level** | the name of the new list (*neighbour* by default) |

**Tips.**
- **A spatial structure from scattered points:** **Random points** in a box, Join nearest `4`, and a **Pipe**.

## Offset curve

![Offset curve](/images/manual/nodes/offset-curve.png)

**What for.** The outline of a wall from its axis, a border around a plan, the second side of a piece to cut.

**How.** Connect a flat curve and write the **distance**.

**What it does.**

| Input | What it means |
|---|---|
| **curve** | one or more flat curves |
| **distance** | closed curve: outwards (negative: inwards) · open curve: to its left, seen from above (negative: to its right) |
| **corners** | for closed curves: *round* or *sharp* |

**Tips.**
- **A wall of 30 cm from its axis:** two Offsets, `0.15` and `-0.15`.

## Text

![Text](/images/manual/nodes/text.png)

**What for.** A label on each element: the number of a panel, the letter of a brick type, an area. Seen in 3D, and
exported in drawings and cutting files.

**How.** Connect **at** (points, or the panels, bodies or curves to label) and write the **text**.

**What it does.**

| Input | What it means |
|---|---|
| **at** | where the labels go: points, or the elements to label (each at its centre) |
| **text** | `{n}`: the number of each element · `{floor}`, `{row}`…: its number in that level · `{value}`: the number given in **value** · `A; B; C`: one text per element · `\|`: a new line |
| **value**, **decimals** | the numbers to write with `{value}`, and how many decimals |
| **height** | of the capital letters |
| **plane** | *plan*, *elevation*, *side elevation*, or *on the face* (lying on each panel) |
| **lettering** | *plain* or *rounded*: single-stroke letters, to engrave · *font*: an installed font, as outlines |
| **font**, **align** | which font, and how lines align |

**Tips.**
- `P{n}` writes `P0, P1, P2…`; `F{floor}-{bay}` writes `F0-0, F0-1…`; `{value} m2` writes each area.

## Contour

![Contour](/images/manual/nodes/contour.png)

**What for.** Cuts a surface or a volume with parallel planes at a set spacing: contour lines of a terrain, slabs of a
tower, rings.

**How.** Connect the geometry and write how often to cut (**distance**). The cuts are horizontal unless you give
another **direction**.

**What it does.**

| Input | What it means |
|---|---|
| **geometry** | a surface, a volume or a mesh |
| **distance** | how often to cut |
| **direction** | which way the cuts advance; upwards: horizontal cuts |
| **start** | the height of the first cut; empty: the lowest point |
| **level** | the name of the list of cuts (*cut* by default) |

**Tips.**
- **The floor plates of a free tower:** Contour every `3.5` m, then a **Cap** on each cut.
- **Contour lines of a terrain** from a **Surface from points** in *cloud* mode.
