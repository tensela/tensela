---
title: Surfaces
description: Surfaces through curves, points or edges, revolutions and sweeps, structures on surfaces, and the nodes that measure, cut and flatten them.
---

Surfaces are roofs, walls, shells, skins and slabs. They are petrol blue on the canvas.

**On a surface, a position is u and v.** A surface has two directions, like the rows and columns of a sheet: **u**
along the rows and **v** along the columns, each from `0` (one edge) to `1` (the other). `u 0.5, v 0.5` is the middle.

## Make a surface

### Cap

![Cap](/images/manual/nodes/cap.png)

**What for.** To close a closed curve with a surface: a roof, a free-form slab, a slab with a courtyard.

**How.** Connect a closed curve to **curve**: a **Rounded rectangle**, a **Circle**, a closed **Drawn curve**.

**What it does.**

| Input | What it means |
|---|---|
| **curve** | the closed outline |
| **holes** | optional: closed curves inside it (a courtyard, a skylight) |

**Tips.**
- **A slab with a courtyard:** the outline to **curve** and the courtyard to **holes**; then **Thicken** gives it its
  depth.
- **The floor slabs of a twisted tower:** the rings of a **Diagrid**, each closed with a Cap.

### Loft

![Loft](/images/manual/nodes/loft.png)

**What for.** A surface through several curves in order: a wavy wall through three profiles, a roof through its
sections.

**How.** Put the sections in one list (from a **Series** of curves, or several curves into the same input) and connect
it to **curves**. The surface passes through them in order.

**What it does.**

| Input | What it means |
|---|---|
| **curves** | the sections, in a list |
| **along** | the level of the sections; empty: the last |
| **smooth** | yes: smooth through the sections · no: straight between them |
| **closed** | yes: the last section goes back to the first |

**Tips.**
- If it comes out twisted, some curves go the other way: put a **Flip curve** with a direction before it.
- **A roof that changes along its length:** sections from the same curve, moved and scaled by a **Series**.

### Extrude

![Extrude](/images/manual/nodes/extrude.png)

**What for.** To drag curves into a sheet or a wall; with caps, a closed plan becomes a volume. Or to bring them to a
point: a pyramid, a cone, a hip roof.

**How.** Connect the curve and write the **vector**: `0 0 3` raises a wall 3 m high. For a volume, turn **caps** on.

**What it does.**

| Input | What it means |
|---|---|
| **curve** | what is dragged: an outline, a line, a floor plan |
| **mode** | *vector*: dragged · *to a point*: meets at an apex |
| **vector** | which way and how far; 1 m up by default |
| **point** | the apex (*to a point*) |
| **caps** | yes: a closed curve gives a closed body |

**Tips.**
- **A building from its plan:** the plan with **caps** gives a closed body, ready for **Volume** or a **Boolean**.
- **A hip roof or a pyramid:** *to a point*, with the apex above the centre of the plan.

### Surface from points

![Surface from points](/images/manual/nodes/surface-from-points.png)

**What for.** A surface through points: a grid of points (rows × columns), or a loose cloud like the points of a land
survey.

**How.** Connect the points. If they come in rows and columns (two levels), *grid* is right; for loose points, choose
*cloud*.

**What it does.**

| Input | What it means |
|---|---|
| **points** | in a grid (two levels) or loose |
| **mode** | *grid* or *cloud* (joined in triangles) |
| **smooth** | yes: curved between the points · no: flat facets |

**Tips.**
- A **cloud** gives flat triangles, which is right for a survey: between two measured heights nothing more is known.
  With **smooth**, each triangle curves, still passing exactly through every height.
- Shapes with sharp edges show small steps when smooth: use more points, or turn smooth off.

### NURBS Surface

![NURBS Surface](/images/manual/nodes/nurbs-surface.png)

**What for.** Full control of a free surface: a grid of control points that pull it, for shells and free skins.

**How.** Connect a grid of points (rows × columns, two levels) to **points**. The surface does not pass through them:
it is pulled by them, smoothly.

**What it does.**

| Input | What it means |
|---|---|
| **points** | the control points, rows × columns |
| **level u**, **level v** | which levels are rows and columns; empty: the last two |
| **degree u**, **degree v** | `1`: facets · `2`: curves · `3`: smooth, up to `7` |
| **weights** | how much each point pulls |
| **closed u**, **closed v** | all the way round: a tube; in both, a torus |

**Tips.**
- **A shell with a raised middle:** control points in rows and columns, the middle ones raised by a **Move** whose
  distance comes from an **Attractor**.
- To make it pass through the points instead, use **Surface from points**.

### Revolve

![Revolve](/images/manual/nodes/revolve.png)

**What for.** A profile turning around an axis: a column, a dome, a vase, a tower.

**How.** Draw half of the section (the edge of the dome, standing in elevation) and connect it to **profile**. It
turns a full circle around the vertical axis through the origin.

**What it does.**

| Input | What it means |
|---|---|
| **profile** | the half section that turns |
| **origin**, **axis** | a point on the axis and its direction (vertical by default) |
| **degrees** | how much it turns: `360` a full turn |

**Tips.**
- **A dome cut open to look inside:** **degrees** `270`.
- **A Diagrid** on a revolved tower gives its structure in diamonds.

### Sweep

![Sweep](/images/manual/nodes/sweep.png)

**What for.** A profile running along a path without twisting: a handrail, a moulding, a curved beam, a tube.

**How.** Connect the section to **profile** and the curve to **path**. If you drew the section in plan, anywhere,
choose **place** *centred on the path*.

**What it does.**

| Input | What it means |
|---|---|
| **profile** | the section that runs |
| **path** | the curve it runs along |
| **path 2** | optional: a second path; the profile stretches to touch both |
| **place** | *where it is* (drawn at the start of the path) or *centred on the path* (drawn anywhere) |
| **rotation** | how many degrees it turns along the whole path |

**Tips.**
- **A twisted ribbon:** **rotation** `180` along the path.
- For simple round or rectangular members along many curves, **Pipe** is quicker.

### Network surface

![Network surface](/images/manual/nodes/network-surface.png)

**What for.** A surface through a network of curves in two directions: the ribs of a hull or of a free roof.

**How.** Connect one family of curves to **curves u** and the other to **curves v**; each curve of one family must
cross all those of the other.

**What it does.**

| Input | What it means |
|---|---|
| **curves u** | a family of curves (at least 2), in any order and direction |
| **curves v** | the other family: each one must cross all those of the first |

**Tips.**
- **A free roof from its ribs:** draw a few arches across and two edges along; the surface follows them.

### Edge surface

![Edge surface](/images/manual/nodes/edge-surface.png)

**What for.** A surface stretched between two, three or four edges that meet at the corners: a slab or a roof with
curved edges.

**How.** Connect the edges to **a**, **b**, **c** and **d**, in any order. With two, a ruled surface; with three, one
side closes into a point.

**What it does.**

| Input | What it means |
|---|---|
| **a**, **b** | two edges (curves from corner to corner); with only two, a ruled surface between them |
| **c**, **d** | optional: a third and a fourth edge |

**Tips.**
- **A hyperbolic paraboloid of straight lines:** two straight edges that do not lie in the same plane, into **a** and
  **b**.

## Work on a surface

### Surface points

![Surface points](/images/manual/nodes/surface-points.png)

**What for.** Points on a surface, or the direction it faces there: to stand columns, anchors or pieces on it.

**How.** Connect the surface and write **count u** and **count v**: it gives a grid of points from edge to edge.

**What it does.**

| Input | What it means |
|---|---|
| **surface** | the surface |
| **what** | *points* or *normals* (where it faces) |
| **mode** | *lattice*: count u × count v from edge to edge · *centres*: the centre of each panel · *fractions*: at some u and v |
| **count u**, **count v** | how many along each direction |
| **u**, **v** | the fractions, several with `;` |
| **level u**, **level v** | the names of the two lists (*u* and *v* by default) |

**Tips.**
- **A piece on each point, facing out:** the points to **to** and the normals (a second Surface points with *what:
  normals*) to **to normal** of an **Orient**.

### Isocurves

![Isocurves](/images/manual/nodes/isocurves.png)

**What for.** The surface's own lines, in u or in v: ribs, mullions, a layout that follows the shape.

**How.** Connect the surface, choose the **direction** and write the **count**.

**What it does.**

| Input | What it means |
|---|---|
| **surface** | the surface |
| **direction** | *u* or *v* |
| **mode** | *parts* (spread evenly) or *fraction* (at some positions) |
| **count**, **positions** | how many, or where |
| **level** | the name of the list of curves (*isocurve* by default) |

**Tips.**
- **Ribs of a vault:** Isocurves into a **Pipe** with a *rectangular* section.

### Sub surface

![Sub surface](/images/manual/nodes/sub-surface.png)

**What for.** The piece of a surface between two fractions of u and two of v: a bay of a roof, a segment of a dome.

**How.** Connect the surface and write from where to where in each direction: **u from** `0.25`, **u to** `0.5` takes
the second quarter along the rows.

**What it does.**

| Input | What it means |
|---|---|
| **surface** | the surface |
| **u from**, **u to** | from 0 to 1, along the rows |
| **v from**, **v to** | from 0 to 1, along the columns |

**Tips.**
- **The bays of a roof, one by one:** **u from** and **u to** from two **Series**, one starting a step later.

### Closest point on surface

![Closest point on surface](/images/manual/nodes/closest-point-on-surface.png)

**What for.** The point of a surface closest to each point: to bring something onto it, or to know its u and v there,
how far it is, or where the surface faces.

**How.** Connect the **points** and the **surface**, and choose what it **gives**: *point*, *u v*, *distance* or
*normal*.

**What it does.**

| Input | What it means |
|---|---|
| **points** | the points to bring to the surface |
| **surface** | the surface to search on |
| **gives** | the *point* on it · its *u v* (as a point u, v, 0) · the *distance* · the *normal* there |

**Tips.**
- **Columns that reach a free roof:** the points of a plan grid, brought to the roof; a **Line** between each pair is
  a column.
- *u v* goes straight into **Curve on surface**.

### Curve on surface

![Curve on surface](/images/manual/nodes/curve-on-surface.png)

**What for.** A curve lying on a surface and following every bump: a path on a roof, a seam on a membrane.

**How.** Give points by their u and v, from **Closest point on surface** (*u v*) or with a **Point** where x is u and y
is v.

**What it does.**

| Input | What it means |
|---|---|
| **surface** | the surface |
| **points** | the points, by their u and v (from 0 to 1) |
| **along** | the level of the points to join; empty: the last |
| **smooth** | yes: smooth through the points · no: straight on the flat map of the surface |
| **closed** | yes: it goes back to the first point |

**Tips.**
- **A diagonal from corner to corner** that follows the shape: two Points, `0 0 0` and `1 1 0`.

### Geodesic

![Geodesic](/images/manual/nodes/geodesic.png)

**What for.** The shortest path between two points over a surface, like a string pulled tight on it. Laths laid
along geodesics stay straight in their own plane: that is why gridshells use them.

**How.** Connect the surface, the start points to **from** and the end points to **to**: one end for each start.

**What it does.**

| Input | What it means |
|---|---|
| **surface** | the surface |
| **from**, **to** | the start and end points, one end for each start |
| **show** | *curves*, their *lengths*, the *crossings* (the knots of a gridshell) or the *bars* between crossings |
| **detail** | the coarse net that chooses which way round a hill each one goes (more: surer, and slower) |

**Tips.**
- **A gridshell:** two families of geodesics, from one edge to the opposite one; their *bars* go to **Bar analysis**.

### Surface curvature

![Surface curvature](/images/manual/nodes/surface-curvature.png)

**What for.** To know whether a surface can be built from flat sheet, and how much it bends.

**How.** Connect the surface and choose **what**: *developable* answers yes or no at each point.

**What it does.**

| Input | What it means |
|---|---|
| **surface** | the surface |
| **what** | *Gaussian*: zero, made from flat sheet; positive, like a dome; negative, like a saddle · *mean*: how much it bends · *developable*: yes or no |
| **mode**, **count u**, **count v**, **u**, **v** | where, as in Surface points |

**Tips.**
- To see the curvature as colours on the surface, use the panel of the geometry (**Colour → by a value**).
- **Gaussian** near zero everywhere: it can be **Unrolled** without stretching.

### Flip surface

**What for.** To turn a surface the other way (its face), or to reverse or swap its u and v.

**How.** Connect the surface and choose **what**: *face* makes it look the other way.

**What it does.**

| Input | What it means |
|---|---|
| **surface** | the surface |
| **what** | *face* (looks the other way) · *u* or *v* (that direction reversed) · *swap u and v* (rows become columns) |

**Tips.**
- **Thicken** grows towards the face: flip it to grow the other way.

### Intersection

![Intersection](/images/manual/nodes/intersection.png)

**What for.** Where two geometries cross: two surfaces give the crossing curves; a curve and a surface, the points.

**How.** Connect one geometry to **a** and the other to **b**.

**What it does.**

| Input | What it means |
|---|---|
| **a** | a surface or a body (or a curve) |
| **b** | another surface or body: with two, the crossing curves; with a curve, the points |

**Tips.**
- **The floor edges of a free volume:** the volume with horizontal planes, one per floor (a **Rectangle** in plan,
  moved by a **Series**).

### Split surface

![Split surface](/images/manual/nodes/split-surface.png)

**What for.** A surface split into pieces by curves projected onto it: a perforated sheet and its offcuts.

**How.** Connect the surface and the curves that cut it. They are projected from above unless you give another
**direction**.

**What it does.**

| Input | What it means |
|---|---|
| **surface** | the surface |
| **curves** | the curves that cut it, projected from **direction** (from above by default) |
| **direction** | where the curves are projected from |
| **what** | *all pieces* (largest first), *the largest* (the perforated sheet) or *the others* (the offcuts) |

**Tips.**
- **A perforated façade:** **Circles** at the centres of a **Grid**, their radius from an **Attractor**, and *the
  largest*.
- Each piece is taken with **Pick**.

### Boolean

![Boolean](/images/manual/nodes/boolean.png)

**What for.** To unite, subtract or intersect closed bodies: a wall minus its openings, two volumes in one skin.

**How.** Connect the closed bodies to **a** and **b** and choose the **operation**: *difference* takes **b** away from
**a**.

**What it does.**

| Input | What it means |
|---|---|
| **a**, **b** | closed bodies (or several) |
| **operation** | *union*, *difference* (a minus b) or *intersection* |

**Tips.**
- **A wall with openings:** the wall to **a**, the boxes of the openings to **b**, *difference*.
- Both must be closed: an **Extrude** with **caps**, a **Box**, a **Prism**.

### Unroll

![Unroll](/images/manual/nodes/unroll.png)

**What for.** To flatten surfaces to cut them from a sheet of metal, board or fabric. A body with flat faces gives its
net, to cut and fold.

**How.** Connect the surfaces (or a body with flat faces) to **geometry**. They come out flat, in a row.

**What it does.**

| Input | What it means |
|---|---|
| **geometry** | surfaces, a mesh, or a body with flat faces (or a list of them) |
| **what** | *unrolled* pieces, their *outlines* to cut, the *folds* of a net, or the *stretch* of a surface that is not developable |
| **place** | *in a row* or *in place* |
| **spacing** | between pieces |

**Tips.**
- A developable surface unrolls without stretching; one that is not, like a dome, unrolls approximately and says how
  much it stretches.
- The *outlines* go to **Lay flat** to fill the sheets, and from there to the DXF for the cutter.

## Structures on a surface

### Diagrid

![Diagrid](/images/manual/nodes/diagrid.png)

**What for.** A grid of diagonal members on a surface, in diamonds: a tower, a dome, a roof.

**How.** Connect the surface and write the **divisions u** and **divisions v**: how many diamonds around and up.

**What it does.**

| Input | What it means |
|---|---|
| **surface** | a tower, a dome, a roof |
| **divisions u**, **divisions v** | diamonds along each direction |
| **what** | the *diagonals*, the *crossings* (nodes) or the *rings* through the nodes |
| **members** | *straight* or *curves* following the surface |
| **rings along** | the rings along *u* or along *v* |
| **continuous** | yes: each diagonal from end to end as one member (a helix on a tower) |
| **separation** | (advanced) the two families of diagonals in two layers, one resting on the other: the distance between their axes, half to each side; `0`, they cross at the nodes |

**Tips.**
- With **Pipe** on the diagonals, the structure; with **Cap** on the rings, the floor slabs.
- **Diagonals that pass one over the other**, as in a timber diagrid: **continuous** on, and **separation** the height
  of a member.

### Space frame

![Space frame](/images/manual/nodes/space-frame.png)

**What for.** A two-layer structure on a surface: the top chord on it, the bottom one shifted half a module and
lowered, and diagonals joining them in pyramids. Four patterns, from the classic square one to tetrahedra and
hexagons.

**How.** Connect the surface, write the **divisions** and the **truss depth**, and choose the **pattern**. With
**Pipe**, the members.

**What it does.**

| Input | What it means |
|---|---|
| **surface** | a roof, a vault, a tower |
| **divisions u**, **divisions v** | modules along each direction |
| **truss depth** | the distance between the two chords (negative: to the other side) |
| **what** | all members, one chord, the diagonals, the crossings (above, below or all), or the distinct lengths |
| **pattern** | *square on offset square*: square pyramids, the most usual; *square on diagonal*: a pyramid in every other module, with the bottom chord on the diagonal (fewer members and joints); *triangle on triangle*: tetrahedra, the stiffest; *triangle on hexagon*: a joint under every triangle, the bottom chord in hexagons |

**Tips.**
- **The nodes:** *all crossings* into a **Sphere** as **centre**: the balls where the members meet.
- **How many kinds of member:** *distinct lengths* gives each length once (to the thousandth). On a flat roof the
  square patterns give two or three; on a curved one, many more. To have fewer, divide so the modules come out
  even, or flatten the curve.
- **Is it strong enough:** the members into **Bar analysis**.

### Chebyshev net

![Chebyshev net](/images/manual/nodes/chebyshev-net.png)

**What for.** The way a mesh of laths settles when bent, or a fabric when it drapes: quadrilaterals with four equal
sides. For lath roofs and gridshells.

**How.** Connect the surface and write the **step**: the length of the lath between knots. It grows from the middle of
the surface.

**What it does.**

| Input | What it means |
|---|---|
| **surface** | the shape the laths have to take |
| **u**, **v** | the starting point |
| **step** | the length of each side, between nodes |
| **count** | nodes on each side of the start |
| **angle**, **rotation** | the angle between the two starting laths, and their turn |
| **what** | all laths, one family, or the knots |
| **separation** | the two families in two layers, as in a real lath roof: the distance between their axes, half to each side along the normal; `0`, they cross at the knots |

**Tips.**
- **Laths that all have the same length between knots**: that is the point of this net; what changes is the angle.
- **A real lath roof** has one family on top of the other: give **separation** the height of a lath (with laths of
  5 cm, `0.05`) and the laths into a **Pipe**. The knots stay on the surface: there goes the bolt.

### Hypar

![Hypar](/images/manual/nodes/hypar.png)

**What for.** To fold each panel into a hyperbolic paraboloid: two opposite corners rise and the panel becomes a
saddle of straight lines, like paper folded along a diagonal.

**How.** Connect four-corner panels (a **Grid**) to **panels** and write the **lift** in metres.

**What it does.**

| Input | What it means |
|---|---|
| **panels** | four-corner panels: a Grid, rectangles |
| **lift** | how much two opposite corners rise, in metres; one for all or one per panel |
| **corners** | which two corners rise |
| **show** | the *folded piece*, the *flat piece* to cut, the *fold* or the *longest edge* |

**Tips.**
- **A ceiling that waves:** the **lift** from an **Attractor**, so the panels fold more near a point.
- The *flat piece* goes to **Lay flat** to cut it; the *fold* is the line to score.

### Weave

![Weave](/images/manual/nodes/weave.png)

**What for.** To weave strands over and under across the cells of a shape, as a cloth or a basket: a woven facade, a
basket pavilion, a ceiling of ribbons, a lamp.

**How.** Connect cells to **shape**: a **Grid** (on a rectangle or on a curved surface), a **Voronoi**, a mesh, a
**Box**. With nothing else, you get ribbons.

**What it does.**

| Input | What it means |
|---|---|
| **shape** | the faces to weave across: a Grid (squares, triangles, hexagons), a Voronoi, a mesh |
| **lift** | how far a strand rises over the face at a crossing (and sinks under it), in metres; 0: by itself |
| **bend** | 0: each strand straight from edge to edge; up to 1: curved round each corner, like the loops of a knot |
| **width** | of each ribbon, in metres; 0: by itself |
| **show** | the *ribbons*, the *strands* as curves, the *flat strands* (without going over and under) or the *crossings* |

Two strands cross over the middle of each edge, one above and one below, and along a strand they always take turns:
over, under, over. That is what holds a cloth together.

**Tips.**
- **The pattern comes from the cells:** squares give a plain weave on the diagonal; triangles, three families of
  strands (the triaxial weave of a basket); hexagons, a looser one.
- **On a closed shape the strands never end:** a woven Box gives four rings, and a Sphere a woven ball.
- **Round strands:** *strands* to a **Pipe**, for a cable or a rod.
- **More loops, less cloth:** raise the **bend** little by little.

### Ribs

![Ribs](/images/manual/nodes/ribs.png)

**What for.** To cut a shape into parallel boards closed against a wall: a rib wall, a slatted ceiling, a sliced
bench. See [Draw the form, then cut it](/manual/key-ideas/draw-then-cut/).

**How.** Connect the shape and write how many ribs (**count**) and their thickness (**weight**).

**What it does.**

| Input | What it means |
|---|---|
| **shape** | a surface, a mesh or a volume |
| **count**, **weight** | how many ribs, and their thickness |
| **cuts** | *x*, *y*: vertical ribs · *z*: horizontal slices |
| **back** | where the back wall is |

**Tips.**
- The recipe [Rib wall](/manual/recipes/rib-wall/) goes from the drawn shape to the boards ready to cut.

### Surface morph

![Surface morph](/images/manual/nodes/surface-morph.png)

**What for.** To cover a surface with a module: the surface is divided into cells that follow its curve, and the
module is fitted into each one, bending with it.

**How.** Connect the surface and the module, and write how many cells (**count u**, **count v**). Without a module, it
gives the cells themselves.

**What it does.**

| Input | What it means |
|---|---|
| **geometry** | the module, drawn anywhere; empty: the cells themselves |
| **surface** | the surface that is panelled |
| **count u**, **count v** | cells along each direction |
| **height** | how far the top of the module rises from the surface (negative: inwards) |
| **reference** | a box that stands for the module; empty: its own bounding box |

**Tips.**
- Neighbouring cells share their corners, so nothing is left open between modules.

### Pipe

![Pipe](/images/manual/nodes/pipe.png)

**What for.** A member along each curve: round (railings, cables), rectangular (beams, mullions), with a profile
you draw (an I, an L), or a ribbon with no thickness. With **twists**, the section turns along the curve: a twisted
bar, a rope, a Möbius strip.

**How.** Connect the curves and write the **radius**. For a beam, choose **section** *rectangular* and write its
**width** and **height**.

**What it does.**

| Input | What it means |
|---|---|
| **curves** | the curves |
| **section** | *round*, *rectangular*, *profile* or *ribbon* |
| **radius**, **sides** | for round sections |
| **width**, **height** | for rectangular ones (the ribbon, only the width) |
| **profile** | a curve drawn around the origin, in plan |
| **rotation**, **caps** | turn the section; close the ends |
| **twists** | turns of the section along the curve; 0.5, half a turn |

**Tips.**
- **A Möbius strip:** a **Circle**, **section** *ribbon* and **twists** 0.5. With 1.5 or 2.5, more half turns.
- **A rope:** a grooved profile (a circle with waves: **Series**, **Formula** and **Curve through points**, or drawn
  with **Drawn curve**) and several **twists**.
- **A twisted column:** *rectangular* along a vertical **Line**, with 0.25 or 0.5 twists.
- To fuse all the members into one skin with smooth nodes, use **Pipes**.

### Pipes

![Pipes](/images/manual/nodes/pipes.png)

**What for.** A pipe around each line, all fused into one skin with smooth fillets at the nodes: a single sculptural
structure.

**How.** Connect the lines (the **Edges** of a shape, a **Diagrid**) and write the **radius**.

**What it does.**

| Input | What it means |
|---|---|
| **curves** | the lines |
| **radius** | of the pipes |
| **fillet** | how much the nodes are filled; `0`: none; empty: half the radius |
| **detail** | more is finer and slower |

**Tips.**
- It gives one closed mesh: ready for a 3D print (check it first with **Print check**).
