---
title: Where things are
description: "The directions, the ground, and the point each shape starts from: its corner or its centre."
---

## What for

To know where a shape will appear before you draw it, and why a Box ends up half below the ground.

## How

![Where each shape starts from: a corner or its centre](/images/manual/diagrams/where-things-are-en.svg)

**The directions.** **x** is east, **y** north and **z** up; **z = 0** is the ground. Measures are in metres. The
**axes** button in the header of the 3D view shows which way each one goes, in a corner of the view.

**The rule: rectangular things start from their corner, round things from their centre.**

| Node | It starts from | Input |
|---|---|---|
| **Rectangle**, **Rounded rectangle** | its lower-left corner (south-west, in plan) | **origin** |
| **Prism** | its lower south-west corner: it stands on the ground | **origin** |
| **Circle**, **Arc** | its centre | **centre** |
| **Sphere** | its centre | **centre** |
| **Box** | its centre: half above, half below | **centre** |
| **Line** | its two points | **from**, **to** |
| **Revolve** | a point on its axis | **origin** |

**Flat shapes and their plane.** A Rectangle, a Circle or an Arc is drawn on the plane chosen in **plane**: *plan*
(on the ground, x and y), *elevation* (upright, x and z, seen from the south) or *side elevation* (upright, y and
z). In that plane it starts from the same corner or centre.

**A cylinder** is a Circle extruded upwards: it starts from the centre of its base, at the height of the circle.

**Why the Box is centred.** It is the piece you repeat with **Place** (a fin, a louvre, a brick): centred, it turns
about its own middle. To stand one on the ground, give it its centre at half its height (`0 0 3` for a box 6 m
high), or use a **Prism**.

## Tips

- To see where the origin is, add a **Point** at `0 0 0` and turn on its eye.
- To know where something is: **Coordinate** gives the x, y or z of each point, and **Bounding box** the box around
  it; its **ⓘ** says the numbers.
- To take a shape somewhere else, **Move**; to repeat it on many points, **Place**.
