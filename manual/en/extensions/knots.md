---
title: Knots and famous surfaces
description: The shapes of mathematics that have a name of their own, as common geometry to design with. Knots, rings crossed like an armillary sphere, the Möbius band, the Klein bottle, the catenoid that bends into the helicoid, and the gyroid and its kin, for a sculpture, a bench, a lamp, a roof or a lattice.
---

## What for

For three things an architect draws and that are hard to build by hand:

- **A sculpture or a bench** for a square: a knot made a ribbon, some crossed rings.
- **A roof or a stair:** the catenoid, the shape of the soap film between two rings, and the helicoid, ready to be
  divided into panels or into steps.
- **A lattice wall, a screen or a lamp:** the gyroid and its kin, in a box or inside a body of yours, closed and with
  a thickness, to print.

The three come as examples. Behind them there is a repertoire of shapes that mathematics found and named: each one comes
from its formula, changes with its inputs and gives common geometry, which goes on like any other: curves for the
**Pipe**, surfaces for a **Grid** or some **Isocurves**, meshes to print.

It comes with Tensela, off: turn it on in **Extensions → Manage extensions…**. Its four nodes then appear in the
search (Tab).

The core already has other shapes with a story of their own, and they stay there: the
[Catenary](/manual/nodes/curves/#catenary), the [Hypar](/manual/nodes/surfaces/#hypar), the
[Chebyshev net](/manual/nodes/surfaces/#chebyshev-net), the [Weave](/manual/nodes/surfaces/#weave) and the forms
that [Equilibrium](/manual/nodes/simulation/#equilibrium) finds.

## How

1. **Extensions → Knots: open the sculpture**, **…the catenoid roof** or **…the gyroid wall.** Each opens a new
   project with its sliders in Values. It is the quickest way to see what the extension does.
2. In a project of your own, add one of its four nodes (Tab, «knot», «rings», «famous», «gyroid»).
3. **A Knot or Rings, and a Pipe:** the curve becomes a body. With the Pipe's section in *ribbon* and its *twists*,
   a band that turns as it goes.
4. **A Famous surface and a Grid:** the surface in panels. Or **Isocurves** across it, and a Pipe, for ribs, steps or
   a handrail.
5. **A Minimal lattice:** in a box (its *size*) or inside a body of your own (its *volume*). For printing, *what* →
   *sheet*, and **File → Export → 3D print (STL)**.

## What it does

### Knot

![The trefoil, the star of five points, a Lissajous knot and the figure eight](/images/manual/extensions/knots-knot.png)

A closed curve tied in a knot, in one of three ways:

- **torus knot:** the curve goes round a torus, *p* times through its hole and *q* times round it. 2 and 3 give the
  trefoil, 2 and 5 a star of five points. If *p* and *q* share a factor (2 and 4, 3 and 6) it is no longer one curve
  but several rings linked: one for each time the factor goes.
- **Lissajous:** three waves, one along each axis, each with its *frequency* and its *phase*. Change one number and
  the knot is another.
- **figure eight:** the knot of four crossings, after the trefoil the simplest one there is.

| Input | |
|---|---|
| **shape** | *torus knot*, *Lissajous* or *figure eight* |
| **p**, **q** | the torus knot: the turns through the hole and round it |
| **radius** | how far it reaches from its centre, in metres |
| **tube** | the torus knot: the radius of the torus it goes round |
| **frequencies**, **phases** | Lissajous: one for each axis (the phases in degrees) |
| **centre** | where it goes |
| **points** | in *More settings*: how many points the curve has |

### Rings

![Rings as ribbons, and as curves in a Pipe](/images/manual/extensions/knots-rings.png)

Rings crossed like an armillary sphere, each one waving out of its plane. Its randomness repeats with its *seed*:
the same seed, the same rings.

- **what → ribbons:** a band along each ring, with its *width*, its *thickness* and a *twist* that turns it edge on
  and face on as it goes, the movement that makes them look alive. Its *half turns* turn it along the ring: an odd
  number gives a Möbius band.
- **what → curves:** one curve for each ring, for the Pipe or for anything that takes curves.

| Input | |
|---|---|
| **count**, **radius** | how many rings, and how big |
| **tilt**, **alternate** | how much each ring leans (0 all facing, 90 like meridians), and whether the odd ones lean the other way |
| **waves**, **amplitude** | how many waves each ring has out of its plane, and how tall |
| **randomness**, **seed** | how much each ring differs from the others, and which draw |
| **width**, **thickness**, **half turns**, **twist** | the ribbons |
| *More settings* | how they spread round the axis, the first turn, how the waves shift from ring to ring, how flat each ring is, how much smaller each one is so as not to cut the others, how the twist waves |

### Famous surface

![The nine famous surfaces](/images/manual/extensions/knots-famous.png)

Nine surfaces with a name of their own (from the back, left to right):

- **Möbius band:** a band with a single side and a single edge.
- **Klein bottle:** a bottle with no inside, in its figure of eight, which never cuts itself.
- **torus:** the ring, with its *tube*.
- **Dupin cyclide:** a torus whose tube grows thicker on one side (*shrink*).
- **catenoid:** the membrane between two hoops. Its *to helicoid*, from 0 to 1, bends it into the helicoid.
- **helicoid:** the spiral stair, with how much it rises in each turn and how many *turns*.
- **Enneper:** a saddle that folds over itself as its *reach* grows (past about 1.5).
- **Scherk:** a checkerboard of saddles, arcs up and down, with how many *arcs* along each side.
- **Boy surface:** a closed surface with a single side, like the Klein bottle, and with no cut.

They are surfaces of Tensela, with their *u* and their *v*: everything that works on a surface works on them.

| Input | |
|---|---|
| **shape** | one of the nine |
| **size** | for each shape, its help says what it measures: the radius of the waist, how far it reaches… |
| **centre** | where it goes |
| **width** | the Möbius band, across |
| **tube** | the torus, the cyclide and the Klein bottle |
| **shrink** | the cyclide: 0 is a torus |
| **height** | the catenoid, from hoop to hoop · the helicoid, how much it rises in each turn |
| **to helicoid**, **turns**, **reach**, **arcs** | of the catenoid, the helicoid, Enneper and Scherk |
| **divisions** | in *More settings*: how fine it is drawn |

### Minimal lattice

![The gyroid, Schwarz P, Schwarz D and Neovius](/images/manual/extensions/knots-lattice.png)

The minimal surfaces that repeat in the three directions, with no edge: a sponge in order.

- **pattern:** the **gyroid** (channels that twist), **Schwarz P** (straight channels in a cross), **Schwarz D**
  (like a diamond) or **Neovius** (round chambers).
- **what:** **sheet**, closed and with its *thickness*, ready to print · **skin**, the surface alone, cut clean at
  the faces · **one side**, one of its two sides filled.
- **Where:** in a box that stands on the ground (*size*: one number for a cube, or three for its width, depth and
  height), or inside a closed body of your own (*volume*: a Box, a Sphere, a piece of yours).

| Input | |
|---|---|
| **pattern**, **what** | above |
| **volume** | a closed body to fill; empty, the box of *size* |
| **size**, **centre** | the box: its measures, and the middle of its base |
| **cell** | how often it repeats, in metres |
| **thickness** | the sheet, in metres: less than half the cell |
| **level** | from −0.9 to 0.9: wider channels on one side and narrower on the other |
| **detail** | in *More settings*: how fine it is drawn (more is smoother and slower) |

### The examples

![The sculpture](/images/manual/extensions/knots-sculpture.png)

**The sculpture.** A trefoil made a ribbon with the Pipe, lying on a plinth of 4.6 × 4.6 m and resting on the three
low points of its loops, as a bench too. Move *q* for another knot and *twists* for the half turns of the ribbon.

![The catenoid roof](/images/manual/extensions/knots-roof.png)

**The catenoid roof.** A catenoid of 3 m at its waist and 3.2 m tall, in 8 × 28 panels with a Grid. Move *to helicoid*
and the same panels bend, without stretching, into a spiral.

![The gyroid wall](/images/manual/extensions/knots-wall.png)

**The gyroid wall.** A sheet of 4 cm in a box of 5 × 0.30 × 2.70 m standing on its floor. Its *cell* (from 0.25 to
0.6 m) makes the lattice finer or bolder, and its *level* opens it more on one face than on the other.

## The theory behind

**The torus knot.** A knot is a closed curve that cannot be untied without cutting it. Those that live on a torus are
the simplest family: each one is two whole numbers, the turns through the hole and the turns round it. Swapping them
gives the same knot drawn another way, and when they share a factor the curve splits into rings that cannot be pulled
apart. The trefoil (2, 3) is the smallest knot of all.

**The Möbius band and the Klein bottle.** Give a strip half a turn before joining its ends, and it has a single side:
an ant walks all of it without crossing an edge. The Klein bottle is the same idea one dimension up, a surface with no
inside and no outside. In our space it must pass through itself; the figure of eight is one way of drawing it so that
it never does.

**The catenoid and the helicoid.** Dip two hoops in soapy water and pull them apart: the film between them takes the
shape that covers it with the least area, the catenoid (its profile is the catenary, the shape of a hanging chain,
turned round its axis). It was the first minimal surface known after the plane. The helicoid, the spiral stair, is
another, and the two are the same surface: one bends into the other without stretching, every point keeping its
distances. That is why the slider of the catenoid ends in a helicoid.

**Enneper and Scherk.** Two more minimal surfaces, found in the 19th century: Enneper's, a saddle that keeps folding
over itself, and Scherk's, a field of saddles that repeats with no end.

**The gyroid and its kin.** Some minimal surfaces repeat in the three directions and divide space into two tangled
halves of equal size. Schwarz described P and D in the 19th century; the gyroid was found in 1970, while looking for
light and strong structures. Nature uses them, in the wings of some butterflies and in membranes of living cells, and
they are used today in printed lattices, because they spread forces evenly and have no sharp corners. Their formulas
are short: the gyroid is sin x cos y + sin y cos z + sin z cos x = 0.

## Tips

- **Start with the examples.** Each one shows its node at work with a slider worth moving.
- **For a ribbon, the Pipe in *ribbon*.** A width about ten times the thickness reads as a band; with *twists* at 0.5
  or 1.5, a Möbius band.
- **Panels on a catenoid:** more rows than columns, as it is taller round than it is high.
- **A lattice to print:** *sheet*, a thickness of a couple of layers of your printer at least, and the **Print
  check** before exporting. Where the sheet meets a face of the box at a grazing angle it may mark a thin spot.
- **Small marks on a thick sheet:** raise the *detail*. Where the sheet bends tight, its flat triangles begin to show.
- **A slow lattice:** raise the *cell* or lower the *detail*. If it is too fine, the node says so before it starts.
- **F1 on any of its nodes** opens this page.
