---
title: Divide
description: Grid, Divide, Voronoi, Centre, Faces, Vertices, Edges, and the nodes that pick, split, reorder and join lists.
---

Divide is where one thing becomes many: a facade into panels, a box into its faces, a list into groups. These nodes
are ochre on the canvas.

## Grid

![Grid](/images/manual/nodes/grid.png)

**What for.** To divide a rectangle or a curved surface into panels: rows and columns, diamonds, hexagons or
triangles.

**How.** Connect the **rectangle** (or a surface) and say how to divide it: by number (**columns**, **rows**) or by
size (**cell width**, **cell height**).

**What it does.**

| Input | What it means |
|---|---|
| **rectangle** | a rectangle, or a curved surface |
| **columns**, **rows** | how many, or the cuts as fractions (`0; 0.2; 0.5; 1`: uneven) |
| **cell width**, **cell height** | the size of each cell, instead of how many |
| **rows level**, **columns level** | the names of the two lists (*row* and *column* by default) |
| **shape** | *squares*, *diamonds*, *hexagons* (a honeycomb), *triangles*, or *diamond trims* (the triangles that complete the border) |
| **panels** | on a curved surface: *flat* (four corners) or *curved* (following the surface) |

**Tips.**
- Uneven cuts can come from another node: a **Formula** gives cells that grow.
- The cable reads `row 12 × column 20 = 240`: everything after the Grid works on all the panels at once.

## Divide

![Divide](/images/manual/nodes/divide.png)

**What for.** To divide a rectangle into parts in one direction only: bays across a facade, strips of a floor.

**How.** Connect the **rectangle** and write how many **parts**, or the **size** of each. It cuts across the width;
for horizontal strips, choose **direction** *height*.

**What it does.**

| Input | What it means |
|---|---|
| **rectangle** | what is divided |
| **parts** or **size** | how many parts, or the size of each |
| **direction** | across the *width* or the *height* |
| **level** | the name of the new list (*part* by default) |

**Tips.**
- **Name the level** for what it is (*bay*, *strip*): the cables and the nodes after it read better.
- **Bays, then floors:** a Divide by *width* and then another by *height* on its parts gives the same as a Grid, but
  with each level named as you like.

## Voronoi

![Voronoi](/images/manual/nodes/voronoi.png)

**What for.** Cells around seeds: each seed gets the part of the plane closer to it than to any other. Organic skins,
paving, perforations, plans of a park.

**How.** Connect the seeds to **points**: **Random points** in a rectangle is the quickest start. Connect a closed
curve to **boundary** to hold the cells inside it.

**What it does.**

| Input | What it means |
|---|---|
| **points** | the seeds |
| **boundary** | a closed curve that holds the cells; empty: a rectangle a little larger than the seeds |
| **radius** | no cell goes farther than this from its seed: they round off and leave gaps |
| **level** | the name of the list of cells (*cell* by default) |

**Tips.**
- Seeds from **Random points** give a natural look; change the seed until you like it.
- With **Vertices**, **Centre** and **Delaunay**, a pyramid on each cell: a Voronoi skin.

## Voronoi 3D

![Voronoi 3D](/images/manual/nodes/voronoi-3d.png)

**What for.** The same in a volume: each point gets the space closer to it. Each cell is a polyhedron.

**How.** Connect the seeds to **points** and the volume to divide to **region** (a **Box**, a **Prism**).

**What it does.**

| Input | What it means |
|---|---|
| **points**, **region** | the seeds, and the volume to divide |
| **level**, **faces level** | the names of the cells and of the faces of each cell (*cell* and *face* by default) |

**Tips.**
- **A block of rooms of different sizes:** seeds closer together where you want small rooms, farther apart where you
  want large ones.
- **The cells a little apart**, to see each one: **Scale** them by `0.9`, each about its own centre.

## Centre

![Centre](/images/manual/nodes/centre.png)

**What for.** The centre of each element: where to put a fin, a lamp, a label, a column.

**How.** Connect the elements: the panels of a **Grid**, the cells of a **Voronoi**, the floors of a tower. It gives
one point per element.

**What it does.**

| Input | What it means |
|---|---|
| **geometry** | the elements |

**Tips.**
- **A piece in the middle of each panel:** the Centre into **at** of a **Place**.
- **An attractor that works on panels:** an **Attractor** measures from the centre of each panel when it gets
  panels; with a Centre, you choose the points yourself.

## Faces

![Faces](/images/manual/nodes/faces.png)

**What for.** The faces of a prism or a box, by name, as rectangles: to put panels on the south façade, or solar
panels on the roof.

**How.** Connect a **Prism** or a **Box** to **volume** and choose **which**: *façades* gives the four, *roof* the
top.

**What it does.**

| Input | What it means |
|---|---|
| **volume** | a Prism or a Box |
| **which** | *south*, *east*, *north*, *west*, *roof*, *base*, *south, east* (the two), *façades* (the four) or *all faces* |
| **level** | the name of the new list (*face* by default) |

**Tips.**
- **Each façade with its own treatment:** one Faces per orientation, each into its own **Grid**.
- The faces come as rectangles facing out: a **Grid** divides them, and a **Thicken** with a positive thickness
  grows outwards.

## Vertices

![Vertices](/images/manual/nodes/vertices.png)

**What for.** The corners of each element, as points: the 8 corners of a box, the corners of each panel.

**How.** Connect the elements. It gives their corners in a new list, named *vertex*.

**What it does.**

| Input | What it means |
|---|---|
| **geometry** | the elements |
| **level** | the name of the new list (*vertex* by default) |

**Tips.**
- **A column at each corner of a slab:** Vertices of the slab into **at** of a **Place** with the column.
- **Morph** into a twisted cell: the 8 Vertices of a **Bounding box**, some of them moved one by one.

## Edges

![Edges](/images/manual/nodes/edges.png)

**What for.** The edges of each element, as lines: the 12 edges of a box, the frame of each panel.

**How.** Connect the elements. It gives their edges as lines in a new list, named *edge*.

**What it does.**

| Input | What it means |
|---|---|
| **geometry** | the elements |
| **level** | the name of the new list (*edge* by default) |

**Tips.**
- **A structure from a shape:** Edges into a **Pipe** gives a bar along each edge.
- **To measure the frames** of a facade, take the **Length** of the edges of each panel.

## Pick

![Pick](/images/manual/nodes/pick.png)

**What for.** To take elements of a list by their number, counting from `0`: row 4, the top floor, points 1, 5 and 3,
from 2 to 5.

**How.** Connect the list to **data** and write the **position**: `0` is the first, `last` the last. If the list has
several levels, say which one in **level**.

**What it does.**

| Input | What it means |
|---|---|
| **data** | the list |
| **level** | which level; empty: the only one |
| **position** | `4` · `last` · `-1` (the last) · `1; 5; 3` · `2-5` (from 2 to 5) |

**Tips.**
- **The ground floor and the roof:** Pick the *floor* level at `0` and at `last`.
- **Every other panel** takes a list of positions from a **Series** with step `2`.

## Split

![Split](/images/manual/nodes/split.png)

**What for.** To split the elements of a list into groups: panels in groups of four, a facade into three parts.

**How.** Connect the list to **data**, choose the **mode** and write the **count**: *groups of* `4` makes groups of
four; *in parts* `3` makes three groups.

**What it does.**

| Input | What it means |
|---|---|
| **data**, **level** | the list and which level |
| **mode** | *groups of*: so many at a time · *in parts*: into so many equal groups |
| **count** | how many per group, or how many groups |
| **new level** | the name of the groups (*group* by default): *span*, *module*, *floor* |

**Tips.**
- To split in two at a point, use **Pick** with two ranges: `0-3` and `4-last`.
- **Join levels** undoes it: the groups go back to one list, in order.

## Reorder

**What for.** To change the order of a list: reversed, shifted a few places, or from smallest to largest by a value.

**How.** Connect the list to **data** and choose the **mode**. On a single curve with no level, *invert* reverses its
direction.

**What it does.**

| Input | What it means |
|---|---|
| **data**, **level** | the list and which level; empty on a curve: reverses its direction |
| **mode** | *invert*, *shift* or *sort* |
| **count** | how many places to shift (negative, the other way) |
| **wrap** | yes: what leaves at one end comes back at the other · no: it is dropped |
| **key** | the number to sort by (a distance, a height); empty: the values themselves |

**Tips.**
- **Shift** by one, and compare each floor with the one above: the *neighbour*.
- **The panels from nearest to farthest from a point:** *sort* with the **Distance** to the point as the **key**.

## Join levels

**What for.** To join two levels into one, in order: *triangle 4 × vertex 3* becomes *vertex 12*. To draw one curve
through all the points, or to number them in a row.

**How.** Connect the list to **data**. With two levels, leave **first** and **second** empty: it joins them.

**What it does.**

| Input | What it means |
|---|---|
| **data** | the list |
| **first** | the outer level; empty: the first |
| **second** | the level that goes inside; empty: the last |
| **new level** | the name of the joined level; empty: that of the second |

**Tips.**
- **Split** in groups undoes it.
- **One curve through the points of every floor:** Join levels, then **Curve through points**.
