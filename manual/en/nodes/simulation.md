---
title: Simulation
description: Shapes that find themselves under their weight, a first check of bars, and where the material should go.
---

Simulation lets the forces draw the shape, or tells you how hard a structure works. These nodes are rose on the
canvas. Forces are in newtons: 1 kg weighs about 10 N, 1 kN is 1000 N.

## Equilibrium

![Equilibrium](/images/manual/nodes/equilibrium.png)

**What for.** The shape a cable, a net, a membrane or a shell takes at rest, hanging from its supports or lying on a
floor, under its weight and its loads: the form finding of hanging models, cable nets, tensile fabrics, soap films
and shells. Turned upside down, the vault that works mainly in compression.

**How.** Connect what hangs to **shape**: curves (cables) or a mesh (a membrane, from **Mesh surface**). It always
gives the shape already at rest: change a support or a load and it hangs again.

**What it does.**

| Input | What it means |
|---|---|
| **shape** | curves or lines (cables) or a mesh (a membrane) |
| **spans** | into how many spans each curve is divided; a mesh keeps its own |
| **supports**, **more supports** | *ends or corners*, the whole *border*, the *start*, or *none*; and points that also hold it |
| **self weight** | of all of it, in N |
| **loads**, **load** | points where a load hangs, and how much |
| **stiffness** | the force that would stretch it to twice its length: more, it stretches less |
| **rest length** | how long each span wants to be: `1` elastic, less pre-tensioned, `0` a soap film |
| **diagonals** | none, a cable net; one or both per square, a sheet that keeps its shape |
| **bending** | `0` a cable or a cloth; `0.001` rubber; `0.01` or more, a shell |
| **weft** | the stiffness up the mesh, times the one across: a fabric that stretches more one way |
| **floor** | the height of a floor it rests on; with a floor it needs no supports |
| **imperfection** | how far its points are shaken before starting (`0.01`): a stable shape comes back, one that is not buckles |
| **ties**, **tie strength** | lines whose ends are pulled together, as stitches (a gather, a pleat), and how hard |
| **gravity** | where the weight goes; upwards gives the shape that works in compression |
| **moment** | `1` at rest, `0` the start: the ▶ of the panel plays it |
| **show** | the *shape*, the *spans*, their *elongation* or their *forces* |

**Tips.**
- Supports can be moved by hand in the 3D view with **Move supports**: the shape follows.
- The forces are for finding the shape, not for sizing cables or membranes.
- See it at work in the recipe [A vault that finds its own shape](/manual/recipes/hanging-vault/).

## Bar analysis

![Bar analysis](/images/manual/nodes/bar-analysis.png)

**What for.** How much a structure of bars bends and how hard each bar works: beams, columns, porticos, trusses,
gridshells. A first sizing: it checks the strength and the buckling of each bar, not the joints, and applies no
safety factors or building codes: an approximation for design, to be checked by a structural engineer.

**How.** Connect the bars to **shape** (lines, or a mesh: each edge a bar), the points held to **supports** and
the points loaded to **loads**. Choose the **material** and write the **section**.

**What it does.**

| Input | What it means |
|---|---|
| **shape** | the bars: lines, curves or a mesh (each edge a bar) |
| **spans** | in how many bars each curve is divided; `0`: the corners it has |
| **diagonals** | of each square of a mesh: none (a frame) or braced like a truss |
| **supports**, **support** | points held, and how: *clamped*, *pinned* or *roller* |
| **loads**, **load**, **load per metre** | point loads, and a load spread along every bar (a slab, snow) |
| **self weight** | add the weight of the bars |
| **material** | steel, timber, glulam, concrete or aluminium |
| **section** | `IPE 300`, `HEA 200`, `rect 200x400`, `tube 200x100x8`, `pipe 168x8`… in mm; or a number, its place in the catalogue, for a slider |
| **buckling length** | (advanced) the factor on the length of each member for its buckling: `1` both ends held sideways (the usual, in a braced structure), `2` a cantilever column, `0.7` or `0.5` ends clamped |
| **gravity** | where the weight goes |
| **scale** | how many times the moves are drawn exaggerated; `0`: automatic |
| **show** | the *deformed* shape, *displacements*, *axial forces*, *moments*, *utilization* (the worse of strength and buckling), *buckling* and *slenderness* of each bar, *reactions*, the *largest* of each, the *total weight*, or the *buckling factor* and *buckling shape* of the whole structure |

**Tips.**
- **Utilization** above 1 (100 %) means the bar is too weak: a larger section, or more support. Below 1 is not a
  guarantee: it is a first check.
- **To find the right section with a slider:** give **section** a number from a **Number** and drag it: it goes
  through the catalogue, IPE 80 to HEB 600.
- **Show → buckling** paints how much each bar in compression works against what it carries before it buckles. A
  slender column can be at 30 % of its strength and over 100 % of its buckling: then a stockier section (a tube, an
  HEB) does more than a heavier one.
- **The buckling factor** says how many times the loads can grow before the whole structure buckles at once: a
  gridshell, a dome of bars, a frame that sways. Below 3 to 5 is a warning, even when every bar passes. **Buckling
  shape** draws how it would go.
- **A column divided in spans buckles whole**, not span by span: bars in a straight line through a joint where nothing
  else arrives count as one member. Dividing a bar does not make it look safer.
- **Columns standing free at the top** (a cantilever, a sign, a pergola without bracing): set **buckling length** to
  `2`. The buckling factor of the whole structure does not need it: it finds the sway by itself.

**How it calculates.** Each member buckles about its weak axis at Euler's load, N cr = π² · E · I ÷ (k · L)², where k
is the **buckling length**. A real bar, with its imperfections, carries less: the factor χ of the buckling curves of
the Eurocodes, by material and section (steel curves a, b or c of Eurocode 3: tubes and pipes a, I sections b or c;
timber and glulam of Eurocode 5; aluminium of Eurocode 9; concrete roughly, with its stiffness at 0.4 E). Buckling and
bending add up: |N| ÷ (χ · A · f) + |M| ÷ (W · f) for each axis. The whole structure: the linear buckling, the loads
times the factor at which the stiffness with the forces in the bars (the geometric stiffness) is lost, each bar in
four pieces inside. Lateral-torsional buckling of beams and local buckling of the plates of a section are not checked.

## Topology optimization

![Topology optimization](/images/manual/nodes/topology-optimization.png)

**What for.** Where the material should be, inside a region, to carry some loads to some supports with the least of
it. It starts full and thin, and turn after turn the material goes where it works, until a structure is left: the
arches and diagonals of a beam, the legs of a bridge. A form study: the result still has to be designed and checked
as a structure.

**How.** Connect the **region** (a rectangle for a beam), the **supports** and the **loads**, and write how much
material stays (**density**).

**What it does.**

| Input | What it means |
|---|---|
| **region** | where the material can go: an outline (2D) or a body (3D) |
| **voids**, **solid parts** | what must stay empty (a door) or full (a slab) |
| **supports**, **rollers** | points or outlines held in every direction, or only along the weight |
| **loads**, **load** | where a force is applied, and how much |
| **self weight**, **material** | add the weight of the material; its stiffness and weight (the shape does not depend on it) |
| **thickness** | of the plate, in metres (2D) |
| **density** | how much of the region stays full: `0.3` leaves 30 % |
| **resolution** | cells along the longer side: more, finer and slower |
| **turns**, **smoothing** | at most so many turns; the thinnest bar it leaves is about twice the smoothing |
| **gravity**, **moment** | where the weight goes; `1` the shape, `0` the start (the ▶ of the panel plays it) |
| **show** | the *shape* (outlines to extrude or cut), the *plate*, the *cells*, the *density*, the *stress*… |

**Tips.**
- Start with a low **resolution** to try supports and loads, and raise it only for the final shape.
- The *shape* gives outlines: **Extrude** them for a model, or **Lay flat** them to cut.
