---
title: Transform
description: "Move, rotate, scale, place, orient, morph, twist, thicken and frame: everything that changes where a geometry is and what shape it takes."
---

Transform takes a geometry and changes where it is or what shape it takes: copies along a facade, fins that turn,
modules that bend onto a surface. These nodes are terracotta on the canvas.

**Every transform works on each element.** A Move with a distance from a Series of 6 values gives 6 copies; a Scale
whose factor comes from an Attractor shrinks each panel by its own amount.

## Take it somewhere

### Move

![Move](/images/manual/nodes/move.png)

**What for.** To take each element somewhere else: up a floor, forward from a facade, to another point.

**How.** Connect the geometry to **geometry** and write a **distance**: it goes up that many metres. For another
direction, write the **vector** too (`1 0 0` is east).

**What it does.**

| Input | What it means |
|---|---|
| **geometry** | what moves |
| **mode** | *vector* (which way and how far) or *point to point* (what is at **from** ends up at **to**) |
| **vector** | which way; up by default (`0 0 1`) |
| **distance** | if given, the vector only sets the direction: `3` moves 3 m up |
| **from**, **to** | the base point and where it ends up (*point to point*) |

**Tips.**
- To raise something without typing coordinates, give only a **distance**: it goes up.
- **Floors from one slab:** the heights of a **Series** into **distance** give one copy per floor, named by the level
  of the Series, as in the recipe [Twisting tower](/manual/recipes/twisting-tower/).
- **To bring a piece to a place**, *point to point* with **from** at its base (a **Centre**, a corner) and **to** at
  the place.

### Place

![Place](/images/manual/nodes/place.png)

**What for.** To put a piece on each point, turned: a fin on every panel, a column at every crossing.

**How.** Draw the piece around the origin (a **Box** is already centred), connect it to **geometry**, and connect the
points to **at**: the centres of a **Grid**, the points of a **Series**.

**What it does.**

| Input | What it means |
|---|---|
| **geometry** | the piece, drawn around the origin |
| **at** | the points where copies go |
| **rotation** | degrees, one for all or one per point |
| **axis** | what it turns around: *vertical*, *x* or *y* |

**Tips.**
- A **Box** is centred on the origin, so it turns around its own middle. See [Your first project](/manual/getting-started/first-project/).
- **Fins that open near a point:** the **rotation** from an **Attractor**, one angle per panel.

### Orient

![Orient](/images/manual/nodes/orient.png)

**What for.** To take a piece to other places turning it to their direction and their normal: a module on each point
of a surface, a piece along a curve. It keeps shape and size.

**How.** Connect the piece to **geometry** and the places to **to**. On a surface, connect its normals (from **Surface
points** with *what: normals*) to **to normal**; along a curve, its **Tangent** to **to direction**.

**What it does.**

| Input | What it means |
|---|---|
| **geometry** | the piece |
| **from** | the point of the piece that goes to **to** (its base, a corner); the origin by default |
| **from direction**, **from normal** | which way the piece looks along (its x) and which way is up in it |
| **to** | where it goes: one point, or many (a copy at each) |
| **to direction** | where its x looks there (some tangents); empty: the world x laid on the place |
| **to normal** | what is up there (the normals of a surface) |

**Tips.**
- Draw the piece standing on the origin, looking along x: then **from**, **from direction** and **from normal** can
  stay as they are.
- **Orient** keeps the piece as it is; to make it bend with a curved surface, use **Surface morph**.

### Rotate

![Rotate](/images/manual/nodes/rotate.png)

**What for.** To turn each element around an axis: vertical, x, y or any direction, through a centre.

**How.** Connect the geometry, write the **degrees**, and choose the **axis**. It turns around the origin unless you
give a **centre**.

**What it does.**

| Input | What it means |
|---|---|
| **geometry** | what turns |
| **degrees** | how much it turns (positive: anticlockwise, seen from the tip of the axis) |
| **axis** | *vertical*, *x*, *y* or *direction* (a hinge, the slope of a roof) |
| **centre** | a point the axis passes through |
| **direction** | the direction of the axis, for *direction* (a vector, or one per element) |

**Tips.**
- **Each element around its own middle:** connect a **Centre** of the same geometry to **centre**.
- **A building turned on its plot:** *vertical*, with the **centre** at a corner of the plot.

### Project

![Project](/images/manual/nodes/project.png)

**What for.** To bring a geometry flat to a height: its footprint on the ground, or on another level.

**How.** Connect the geometry. It comes down flat to the ground; to flatten it at another level, write that height in
**at height**.

**What it does.**

| Input | What it means |
|---|---|
| **geometry** | what is flattened |
| **at height** | the height it ends up at (`0`: the ground) |

**Tips.**
- **The footprint of a building**, to measure it or to draw the site plan: Project its volume and take its
  **Area**.

## Change its size

### Scale

![Scale](/images/manual/nodes/scale.png)

**What for.** To enlarge or shrink each element: panels that shrink towards a point, a smaller copy.

**How.** Connect the geometry and write the **factor**: `0.5` halves it, `2` doubles it. Each element shrinks about
its own middle.

**What it does.**

| Input | What it means |
|---|---|
| **geometry** | what changes size |
| **factor** | more than 1 enlarges, less than 1 shrinks |
| **centre** | empty: each element about its own centre; a point: all about that point |

**Tips.**
- **Openings that grow near a point:** the **factor** from an **Attractor** with **near** `0.8` and **far** `0.2`.
- To scale in only one direction, use **Scale by axis**.

### Scale by axis

![Scale by axis](/images/manual/nodes/scale-by-axis.png)

**What for.** To scale differently in x, y and z: a floor that stretches in width, a slab that gets thinner.

**How.** Connect the geometry and change only the factor you need: **z** `0.5` makes it half as tall, and x and y
stay at `1`.

**What it does.**

| Input | What it means |
|---|---|
| **geometry** | what changes size |
| **x**, **y**, **z** | the factor in each direction: more than 1 stretches, less than 1 shrinks |
| **centre** | empty: each element about its own centre |

**Tips.**
- **Floors that get narrower as they go up:** **x** from a **Series** that goes from `1` down to `0.6` (mode
  *between two*), one factor per floor.

## Change its shape

### Twist

![Twist](/images/manual/nodes/twist.png)

**What for.** To twist a geometry around a vertical axis: the bottom stays, the top turns. A twisting tower.

**How.** Connect the geometry (a tall volume, or all the floors of a tower) and write the **degrees** the top turns.

**What it does.**

| Input | What it means |
|---|---|
| **geometry** | what twists |
| **degrees** | how much the top turns (the bottom does not) |
| **centre** | where the vertical axis passes |
| **from** | at what height the twist starts, from 0 (bottom) to 1 (top) |

**Tips.**
- **Floor by floor** gives more control: a **Rotate** whose **degrees** come from a **Series**, as in the recipe
  [Twisting tower](/manual/recipes/twisting-tower/).
- With **from** `0.5`, the lower half stays straight: a podium with a twisting tower on it.

### Morph

![Morph](/images/manual/nodes/morph.png)

**What for.** To fit a module into each cell, bending with it: whatever fills the box of the module fills the cell,
however twisted.

**How.** Draw one module anywhere and connect it to **geometry**. Connect the cells to **into**: the panels of a
**Grid**, the blocks of a **Thicken**, or boxes.

**What it does.**

| Input | What it means |
|---|---|
| **geometry** | the module: a piece drawn anywhere; its bounding box becomes each cell |
| **into** | the cells: boxes, blocks (from Thicken), panels of a Grid, or eight corners moved one by one |
| **height** | for panels: how far the cell rises from the panel |
| **reference** | a box that stands for the module; empty: the module's own bounding box |

**Tips.**
- On a curved surface, **Surface morph** divides the surface and fits the module in one step.
- **A module with air around it:** give a larger **reference** box, so the module does not touch the edges of each
  cell.

### Thicken

![Thicken](/images/manual/nodes/thicken.png)

**What for.** To give thickness to each rectangle, a block, or to a surface: slabs, panels with depth, walls.

**How.** Connect the rectangles (or a surface) to **rectangle** and write the **thickness**.

**What it does.**

| Input | What it means |
|---|---|
| **rectangle** | the rectangles or the surface |
| **thickness** | positive outwards, negative inwards |

**Tips.**
- It grows towards the face of the surface: to grow the other way, give a negative thickness or flip the surface.
- **Panels of a facade with depth:** the panels of a **Grid** into Thicken; then a **Morph** can fit a module into
  each block.

### Frame

![Frame](/images/manual/nodes/frame.png)

**What for.** A frame with an opening in each panel, or the opening alone (the glass). Openings that grow by an
attractor give a facade that breathes.

**How.** Connect the panels (from a **Grid**) to **panel** and write the **opening**: `0.5` leaves an opening half the
size of the panel.

**What it does.**

| Input | What it means |
|---|---|
| **panel** | the panels |
| **opening** | the opening relative to the panel, from 0 (closed) to 1 |
| **thickness** | `0`: a flat frame |
| **width** | the frame width in metres, the same all round, instead of the opening |
| **output** | the *frame*, or the *hole* (the rectangle inside: the glass) |

**Tips.**
- **A facade that breathes:** the **opening** from an **Attractor**, as in the recipe
  [Breathing facade](/manual/recipes/breathing-facade/).
- **Frame and glass apart:** two Frame nodes with the same panels, one with **output** *frame* and the other *hole*,
  each with its colour.

## Dress its faces

### Image on faces

![Image on faces](/images/manual/nodes/image-on-faces.png)

**What for.** To put an image on a geometry without changing its form: a photo shared out among the panels of a façade
or the fins of a sunshade, a print on each panel, the art of a stand, a brick at its real size.

**How.** Connect what carries the image to **geometry** and choose the **file**. It is seen in the **Studio** and
**Model** styles of the 3D view.

**What it does.**

| Input | What it means |
|---|---|
| **geometry** | what carries the image: a surface, a mesh, a body or some panels |
| **file** | the image (PNG, JPG…). It stays outside the project: keep it in the same folder |
| **share** | **over everything**: each piece takes its part. **On each piece**: the whole image on each one. **Repeated**: at its real size, like a material. **On its flat net**: drawn on the piece opened flat (see the tips) |
| **plane** | from where it is laid. **Automatic**: on the flattest side. **Along the surface**: it follows its curve |
| **fit** | **cover**: without deforming, it cuts off what is left over. **Stretch to fill**: deformed to fit. **Whole image**: with a margin |
| **scale** | bigger (2, double) or smaller, about its centre |
| **width** | with **repeated**: how many metres the image measures across, really |
| **across**, **up** | metres it moves; negative, to the left and down |
| **turn** | degrees, anticlockwise |
| **mirror** | turns it over, left to right or top to bottom (in More settings) |
| **faces** | which ones take it: all, only the front, front and back, the walls, or floors and roofs (in More settings) |

**Tips.**
- **Put it at the end.** Move, Rotate, Scale, Scale by axis, Twist and Orient keep the image; a node that changes the
  form takes it off.
- **To work lighter**, turn **Images** off in the style button: each piece is seen in its own colour.
- **A brick at its real size:** photograph four bricks of 25 cm in a row, choose **repeated** and set **width** to 1.
  With **plane** on **automatic**, each wall takes it on its own plane, with its courses level.
- **One value for each piece:** connect a list to **turn**, **scale**, **across** or **up**, and each panel carries the
  image its own way.
- **On a curved surface**, use **along the surface**, so the image is not stretched at the sides.
- **Where the image is transparent**, the colour of the piece is seen.
- **Different art on each face, in a single image:** with the body in view, **File → Export → Template for the art** opens
  it flat at its real size. Draw on it, save the whole page as an image and load it with **share** on *on its flat net*:
  each face gets its own, and a drawing can go round the corner without a break
  ([Exporting](/manual/window/export/#the-template-for-the-art)).
- **To watch it being put together with its art**, put a **Fold net** (*folded*, **place** *in place*) between the body
  and the image, and move its **moment**. It is the same image: there is nothing to place again.
- **To render it**, export to **Blender (.blend)** or **OBJ**: the image goes placed as you see it
  ([Exporting](/manual/window/export/#the-image-of-the-faces)).

## Directions

### Vector

![Vector](/images/manual/nodes/vector.png)

**What for.** A direction with its length, to use wherever a point or a direction goes: in Move, Line by direction,
Rotate.

**How.** Choose the **mode** and fill in only what it asks for: *x, y, z* to type it, *axis* to go along one, *point
to point* to go from one point to another.

**What it does.**

| Mode | What it gives |
|---|---|
| *x, y, z* | typed in **x**, **y**, **z** |
| *axis* | along x, y or z (**axis**) |
| *point to point* | from **from** to **to** |
| *unit*, *to a length* | the same direction as **base**, length 1 or the **length** you give |
| *multiply* | **base** times a **factor** (negative reverses it) |
| *add*, *invert*, *perpendicular* | **base** and **other** added, **base** reversed, or perpendicular to both |

**Tips.**
- **The direction from one point to another, 1 m long:** *point to point*, then a second Vector in *unit* mode.
- **A direction along a slope's contour:** *perpendicular* of the slope and the vertical (`0 0 1`, the default
  **other**).
