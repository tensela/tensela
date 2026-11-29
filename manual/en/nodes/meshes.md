---
title: Meshes
description: Meshes from points and faces, from surfaces or from triangles, and the nodes that read, join, smooth and shape them by hand.
---

A mesh is a surface made of flat faces that share their corners: triangles, quadrilaterals. It is how a shape is
built with flat glass, panels or folded sheet, and how free shapes are modelled by subdivision. These nodes are
copper on the canvas.

**Geometry and topology.** In a mesh, the **points** say where the corners are (its geometry) and the **faces** say
how they are joined (its topology). Move a point and the faces follow; the order of the corners of a face says which
side is its front.

## Make a mesh

### Mesh surface

![Mesh surface](/images/manual/nodes/mesh-surface.png)

**What for.** A surface as one mesh of quadrilaterals sharing their corners. On a surface of revolution or of
translation, the quadrilaterals come out flat: panels that can be built with flat glass.

**How.** Connect the surface and write how many faces across (**count u**) and up (**count v**).

**What it does.**

| Input | What it means |
|---|---|
| **surface** | a surface, or a rectangle |
| **count u**, **count v** | faces across and up |

**Tips.**
- **Can it be glazed with flat panes?** Check with **Mesh faces** *flatness*: near zero, each face is flat.
- On a surface that goes all the way round, the seam closes too: one mesh without a gap.

### Delaunay

![Delaunay](/images/manual/nodes/delaunay.png)

**What for.** To join points in triangles as even as possible, without thin ones: a terrain from survey points, a
skin of triangles, pyramids on the cells of a Voronoi.

**How.** Connect the points. Each group of points (another level) gives its own triangles, all in one mesh.

**What it does.**

| Input | What it means |
|---|---|
| **points** | the points to join; with other levels, one group for each |
| **more** | optional: a point added to each group, like the raised centre of a cell to make a pyramid |
| **along** | the level of the points of each group; empty: the last |
| **plane** | *best fit* (each group on the plane that fits it) or *plan* (seen from above, for a terrain) |

**Tips.**
- **A terrain from survey points:** **plane** *plan*, so the triangles are made as seen from above.
- **A Voronoi skin:** the **Vertices** of each cell to **points** and its **Centre**, raised, to **more**.

### Mesh

**What for.** A mesh written by hand, from its corners and its faces: to understand meshes, or to build a precise
piece.

**How.** Connect the corners to **points** and write the **faces** with their numbers, counting from `0`.

**What it does.**

| Input | What it means |
|---|---|
| **points** | the corners, numbered from 0 in order |
| **faces** | the corners of each face, `;` between faces: `0 1 2; 2 1 3` (two triangles), `0 1 2 3` (a quadrilateral) |
| **along** | the level of the corners; empty: the last (with other levels, one mesh for each) |

**Tips.**
- Write the corners of each face counter-clockwise, seen from the front.

### Join meshes

![Join meshes](/images/manual/nodes/join-meshes.png)

**What for.** Everything with faces as one mesh. Welded, the faces that touch share their corners and become one
piece, which is what smoothing needs.

**How.** Connect what you join to **a** and **b**; another input appears each time, up to **h**.

**What it does.**

| Input | What it means |
|---|---|
| **a … h** | meshes, or anything with faces: boxes, panels, frames, surfaces |
| **weld** | yes: corners that touch become one |
| **doubled faces** | *leave* or *remove*: removing them turns a group of boxes into its outer skin |
| **tolerance** | corners closer than this, in metres, are welded |

**Tips.**
- Where the edges of two parts do not meet corner to corner (a T-node), they do not weld. **Mesh edges** with
  *naked* shows those seams.
- **A free shape from boxes:** boxes side by side, joined with **doubled faces** *remove*: the cage for **Smooth
  mesh**.

## Change it

### Smooth mesh

![Smooth mesh](/images/manual/nodes/smooth-mesh.png)

**What for.** A smooth mesh from a simple one: model the shape with a few faces, and let the levels round it. A
table, a pavilion, a free form.

**How.** Connect the mesh (or anything with faces) and write how many **levels**: `2` is usually enough.

**What it does.**

| Input | What it means |
|---|---|
| **mesh** | the coarse mesh |
| **method** | *Catmull-Clark* (any faces, they become quadrilaterals) or *Loop* (triangles) |
| **levels** | how many times it subdivides: each level about four times the faces |
| **border** | *smooth*, *fixed* or *corners fixed* |

**Tips.**
- For a shape of several parts, **join and weld** them first.
- More than `3` levels multiplies the faces fast: go up only for the final picture or the print.

### Edit mesh

**What for.** To shape a mesh by hand: in the 3D view, choose its corners and drag them (Alt: up or down). Only the
moves are kept, so if the mesh that comes in changes, the edits stay.

**How.** Connect the mesh, then in the 3D view click its corners and drag them.

**What it does.**

| Input | What it means |
|---|---|
| **mesh** | the cage to shape by hand |
| **moves** | the corners moved, kept by the node; you change them in the 3D view, not by typing |

**Tips.**
- **Edit mesh** followed by **Smooth mesh** is the way to model a free shape: a coarse cage moved by hand, and the
  levels round it.

### Triangulate

![Triangulate](/images/manual/nodes/triangulate.png)

**What for.** Every face as triangles, each quadrilateral split by a diagonal. Triangles are always flat.

**How.** Connect the mesh (or a box, a surface). Each quadrilateral is split by its shorter diagonal.

**What it does.**

| Input | What it means |
|---|---|
| **mesh** | a mesh, or anything with faces |
| **diagonal** | the *shorter* one, or always the *first* (0-2) or the *second* (1-3) |

**Tips.**
- **A skin of flat glass from a warped surface:** triangles are always flat, so each pane can be cut from a sheet.

### Flip faces

**What for.** To turn faces over, so the front becomes the back: to make all the faces of a mesh look the same way.

**How.** Connect the mesh. Without **which** it turns all the faces; with numbers, only those.

**What it does.**

| Input | What it means |
|---|---|
| **mesh** | a mesh, or anything with faces |
| **which** | the faces to turn (`1` · `0 3`); empty: all |

**Tips.**
- **Mesh faces** *orientation* says which faces are turned over (−1): those are the numbers for **which**.

## Read it

### Mesh faces

![Mesh faces](/images/manual/nodes/mesh-faces.png)

**What for.** To read each face of a mesh: its outline, its centre, its normal, how many sides it has, whether it
looks the same way as its neighbours, or how flat it is.

**How.** Connect the mesh and choose **what** to read.

**What it does.**

| Input | What it means |
|---|---|
| **mesh** | a mesh, or anything with faces |
| **what** | *outlines*, *centres*, *normals*, *sides*, *orientation* (+1 like its neighbours, −1 turned over) or *flatness* (in metres) |
| **level** | the name of the new list (*face* by default) |

**Tips.**
- **To number the panels:** the *centres* go to **at** of a **Text** with `{n}`: each panel with its number, also in
  the drawings.

### Mesh edges

![Mesh edges](/images/manual/nodes/mesh-edges.png)

**What for.** The edges of a mesh as lines: its border, or the bars of a structure along its edges.

**How.** Connect the mesh and choose **which**: *naked* gives its border.

**What it does.**

| Input | What it means |
|---|---|
| **mesh** | a mesh, or anything with faces |
| **which** | *naked* (used by one face: the border, or a seam that did not weld), *inner* (shared) or *all* |
| **level** | the name of the new list (*edge* by default) |

**Tips.**
- **A gridshell from a mesh:** *all* the edges into a **Pipe**, or into **Bar analysis**.
