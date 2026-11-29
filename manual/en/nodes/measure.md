---
title: Measure
description: Distances, attractors, remapping, areas, lengths and volumes, and the conditions that make each piece different.
---

Measure is where a design starts to answer back: how far each panel is from a point, how big each cell is, which
pieces pass a rule. These nodes are violet on the canvas, and most of them give **numbers**, one per element, that
you connect to a size, an angle or a distance. See [Conditions and attractors](/manual/key-ideas/conditions-and-attractors/).

**To see those numbers on the model**, paint the geometry by a value in its panel (**Colour → by a value**): that is
how the pictures of this page were made.

## Closeness

### Attractor

![Attractor](/images/manual/nodes/attractor.png)

**What for.** A value per element by how close it is to some points or curves: fins that open near an entrance,
panels that shrink towards a corner, holes that grow along a path.

**How.** Connect what feels it to **where** (the panels of a **Grid**, some points) and a **Point** to
**attractors**. Write the **reach** in metres, and the values **near** and **far**.

**What it does.**

| Input | What it means |
|---|---|
| **where** | the points that feel it, or a geometry (each element by its centre) |
| **attractors**, **more** | one or more points or curves; *more* to mix points and curves |
| **reach** | how far the effect goes, in metres; empty: to the farthest one |
| **near**, **far** | the value next to the attractor, and at the reach or beyond |
| **several** | *the closest* rules, or their effects *add up* |
| **curve** | *linear*, *smooth*, *ease in* or *ease out* |

**Tips.**
- Connect what it gives to the **rotation** of a Place, the **factor** of a Scale or the **distance** of a Move.
- **Near and far the other way round** (near `0`, far `1`) and the effect grows away from the point.

### Distance

![Distance](/images/manual/nodes/distance.png)

**What for.** The distance between points, in metres: each panel to a point, each column to the next.

**How.** Connect points to **a** and **b**. With lists of different names, every one with every other one.

**What it does.**

| Input | What it means |
|---|---|
| **a**, **b** | the points; one list against one point gives one distance per point |

**Tips.**
- To measure panels or cells, connect their **Centre**.
- **A Remap** after a Distance turns metres into what you need: an angle, a size, an opening.

### Closest point

![Closest point](/images/manual/nodes/closest-point.png)

**What for.** The point of a curve closest to each point: to join them with lines, to orient something towards the
curve, or to know where it falls along it.

**How.** Connect the points (or a geometry) and the **curve**, and choose what it **gives**.

**What it does.**

| Input | What it means |
|---|---|
| **points** | the points, or a geometry (each element by its centre) |
| **curve** | the curve to search on |
| **gives** | the *point* on the curve, its *fraction* along it (0 at the start, 1 at the end), or the *distance* |

**Tips.**
- **Paths from each house to a road:** a **Line** from each house to its closest point on the road.

## From one range to another

### Remap

![Remap](/images/manual/nodes/remap.png)

**What for.** To take a value from one range to another: distances from 0 to 12 m into angles from 90° to 0°.

**How.** Connect the numbers to **value** and write where they go: **to min** and **to max**. Without a source range,
it takes the smallest and the largest of the numbers.

**What it does.**

| Input | What it means |
|---|---|
| **value** | the numbers to remap |
| **from min**, **from max** | the source range; empty: the smallest and largest of the data |
| **to min**, **to max** | the range they go to |
| **curve** | *linear*, *smooth*, *ease in* or *ease out* |
| **limit** | yes: what goes past the source range stays at the end |

**Tips.**
- **To min** larger than **to max** reverses it: near gives the large value.
- When you want to draw how it changes instead of choosing a curve, use **Graph**.

### Graph

![Graph](/images/manual/nodes/graph.png)

**What for.** Like Remap, but you **draw the curve** by moving its points in the panel: you decide how a value
changes from bottom to top without writing a formula.

**How.** Connect the numbers to **value**, write **to min** and **to max**, and move the points of the graph in the
panel of the node.

**What it does.**

| Input | What it means |
|---|---|
| **value** | the numbers that go through the graph |
| **points** | the points of the curve, moved in the panel |
| **to min**, **to max** | what comes out at the bottom and the top |
| **smooth** | yes: a smooth curve · no: straight segments |
| **from min**, **from max** | the source range; empty: that of the data |

**Tips.**
- A guide curve, a **Distance** to it and a **Graph** make reliefs without any formula.

### Image sampler

**What for.** A value at each point read from an image: how light the picture is there. To perforate a façade from
a photo, or to raise columns from a drawing.

**How.** Choose the image in **file** and connect what reads it to **where** (the panels of a façade). Give the
façade as **frame** so the image is stretched over it.

**What it does.**

| Input | What it means |
|---|---|
| **file** | the image: a photo, a drawing, a gradient |
| **where** | the points that read it, or a geometry (each element by its centre) |
| **frame** | where the image is laid, stretched to fit; empty: around the points |
| **plane** | how it is laid: *plan*, *elevation* or *side elevation*; empty: on the flattest side of the frame |
| **channel** | *brightness*, *red*, *green*, *blue* or *alpha* |
| **black**, **white** | the values for dark and for light; swap them to invert |

**Tips.**
- **A façade perforated from a photo:** the value into the **opening** of a **Frame**.
- Keep the image in the folder of the project: then the project keeps only its name.

### Summarise

**What for.** One number from many: the total area of a façade, the tallest floor, the average angle, how many.

**How.** Connect the numbers to **data** and choose the **operation**: *sum* adds them all.

**What it does.**

| Input | What it means |
|---|---|
| **data** | the numbers |
| **operation** | *maximum*, *minimum*, *sum*, *average* or *tally* (how many) |
| **along** | which level disappears; empty: all of them |

**Tips.**
- **The area of each floor:** *sum* the areas of the panels along *column*: one number per floor remains.

## Sizes

### Area

![Area](/images/manual/nodes/area.png)

**What for.** The area of each element in m²: a plan, a surface, the skin of a volume.

**How.** Connect the plans, surfaces or volumes. It gives one area per element.

**What it does.**

| Input | What it means |
|---|---|
| **geometry** | a plan (closed curve), a surface or a volume (its skin) |

**Tips.**
- **The total built area:** the areas into a **Summarise** with *sum*.

### Length

![Length](/images/manual/nodes/length.png)

**What for.** The length of each curve in metres: a cable, an edge, a perimeter.

**How.** Connect the curves. A closed curve gives its whole loop: a perimeter.

**What it does.**

| Input | What it means |
|---|---|
| **curve** | one or more curves |

**Tips.**
- **How many metres of laths:** the Length of the laths, then a **Summarise** with *sum*.

### Volume

![Volume](/images/manual/nodes/volume.png)

**What for.** The volume of each closed body in m³: a box, a prism, some pipes.

**How.** Connect closed bodies: an **Extrude** with caps, a **Box**, a **Prism**.

**What it does.**

| Input | What it means |
|---|---|
| **geometry** | a closed body |

**Tips.**
- A rectangle has no volume: it is not closed. Extrude it with caps first.

### Centroid

![Centroid](/images/manual/nodes/centroid.png)

**What for.** The centre of gravity of each element: of its volume, area or length. Not the average of its corners,
which is what **Centre** gives.

**How.** Connect the elements. It gives one point per element.

**What it does.**

| Input | What it means |
|---|---|
| **geometry** | the elements |

**Tips.**
- **On an irregular plan** the two differ: the Centroid is where it balances, and the **Centre** is the average of its
  corners, pulled towards the side that has more of them.

### Coordinate

![Coordinate](/images/manual/nodes/coordinate.png)

**What for.** The x, y or z of each point: to compare it (the panels on one side, the ones above a height) or to use
it in a Formula.

**How.** Connect the points (a **Centre** for panels) and choose the **axis**.

**What it does.**

| Input | What it means |
|---|---|
| **point** | the points |
| **axis** | *x* (east), *y* (north) or *z* (up) |

**Tips.**
- **The panels above 10 m:** the *z* into a **Compare** *greater* than `10`, then a **Filter**.

### Normal

![Normal](/images/manual/nodes/normal.png)

**What for.** Where each rectangle faces: outwards on the faces of a prism, or on the panels of a surface. To stand
things on a surface with **Orient**, or to test which panels face south.

**How.** Connect the rectangles (panels, the faces of a prism). It gives one direction per rectangle.

**What it does.**

| Input | What it means |
|---|---|
| **rectangle** | the rectangles |

**Tips.**
- **The panels that face south:** the *y* of the Normal (a **Coordinate**) **less** than `-0.5`.

### Measure vector

**What for.** The length of a vector, or the angle in degrees between two: `90`, perpendicular.

**How.** Connect the vector to **base** and choose the **mode**. For an angle, connect the second vector to
**other**, or leave the vertical.

**What it does.**

| Input | What it means |
|---|---|
| **mode** | *length* or *angle* |
| **base** | the vector to measure |
| **other** | the second vector; vertical by default |

**Tips.**
- **How steep each panel is:** the angle between its **Normal** and the vertical: `0` lies flat, `90` stands up.

## Conditions

### Compare

![Compare](/images/manual/nodes/compare.png)

**What for.** A yes or no per element: *a* is *less*, *less or equal*, *greater*, *greater or equal*, *equal* or
*different* from *b*.

**How.** Connect the numbers to **a**, write the value to compare with in **b**, and choose the **operation**.

**What it does.**

| Input | What it means |
|---|---|
| **a**, **b** | what is compared |
| **operation** | *less*, *less or equal*, *greater*, *greater or equal*, *equal* or *different* |

**Tips.**
- What it gives goes to a **Choose** or a **Filter**.

### Combine conditions

**What for.** To join two conditions: *and* (both), *or* (either), *only one*, or *not* (the opposite of *a*).

**How.** Connect two conditions (from **Compare**, **Inside**) to **a** and **b** and choose the **operation**.

**What it does.**

| Input | What it means |
|---|---|
| **a**, **b** | the conditions: a yes or no per element |
| **operation** | *and*: both · *or*: either · *not*: the opposite of a · *only one*: one or the other, not both |

**Tips.**
- **The panels high up and facing south:** two Compares joined with *and*.

### Inside

![Inside](/images/manual/nodes/inside.png)

**What for.** Yes or no for each point: whether it falls inside a plan, seen from above, or inside a closed volume.
The columns inside the courtyard, the trees inside the building.

**How.** Connect the points (or a geometry) and the **region**: a closed plan or a closed volume.

**What it does.**

| Input | What it means |
|---|---|
| **points** | the points to test, or a geometry (each element by its centre) |
| **region** | a plan (closed curve, rectangle) or a closed volume (box, prism) |

**Tips.**
- **Trees outside the building only:** Inside, then a **Filter** with **keep** *those that don't*.

### Choose

![Choose](/images/manual/nodes/choose.png)

**What for.** One thing or another for each element: where the condition holds, the **yes**; otherwise the **no**.
An open panel or a closed one. With a single **Yes or no**, a whole variant or the other.

**How.** Connect a condition, and what goes in each case to **yes** and **no**: numbers or geometry.

**What it does.**

| Input | What it means |
|---|---|
| **condition** | a yes or no per element, or a single **Yes or no** to choose a whole variant |
| **yes** | what goes where the condition is yes |
| **no** | what goes where it is no |

**Tips.**
- **Two variants of a design in one project:** a **Yes or no** node as the condition, and each variant into **yes**
  and **no**.

### Filter

![Filter](/images/manual/nodes/filter.png)

**What for.** To keep some elements: those meeting a condition, those of a pattern, or one in every few.

**How.** Connect the list to **data** and a condition (from **Compare**) to **condition**. For a rhythm, choose
**mode** *pattern* and write it: `yes; no`.

**What it does.**

| Input | What it means |
|---|---|
| **data** | the list |
| **mode** | *condition*, *pattern* (`yes; no; no` keeps one in three) or *every* (one in every so many) |
| **condition**, **pattern**, **every**, **from** | the values of each mode |
| **level** | which level; empty: the only one |
| **remove** | yes: the others go and the list gets shorter · no: they stay in their place, empty |
| **keep** | *those that do* or *those that don't*: two Filters, one of each, split a list in two |

**Tips.**
- **A rhythm of open and closed panels:** *pattern* `yes; yes; no`.
- With **remove** *no*, the panels keep their place: the next nodes still line up with the grid.
