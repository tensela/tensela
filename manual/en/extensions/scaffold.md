---
title: Scaffold
description: The multidirectional scaffold as a material of design, for fair pavilions, stages, stands, grandstands and temporary facades. It fills a volume, follows a plan or stands in front of a wall, with bays of lengths that exist, platforms, railings and brackets, its list of pieces with their weight, and each piece to IFC.
---

## What for

To design with scaffold: a fair pavilion, a stage, a stand, a grandstand, a lookout, a temporary facade with a canvas
or slats. The multidirectional system (the rosette every 0.5 m, where up to eight pieces meet at any angle) goes
round corners and curves, and everything it draws can be built: each bay is a length that exists in the series you
choose. And it counts what it draws: how many pieces of each length, and how much they weigh, to order them from a
supplier or to price them.

It is a tool to design and to count, not a calculation: the safety of a scaffold is checked with the tables of its
maker and by whoever builds it.

It is an extension: it does not come with Tensela. Download it from its page on [Extensions](/extensions/scaffold/)
and install it with **Extensions → Manage extensions… → Install from a file…**. It needs Tensela 1.1 or later (to
IFC piece by piece, 1.1.2).

## How

1. **Extensions → Scaffold → Scaffold: open an example.** A new project opens with a fair pavilion: a cube of
   scaffold with a platform on top and a canvas on two faces. Move its **length**, **width** and **height** in
   Values: the bays change, always of lengths that exist.
2. In a project of your own: add a **Scaffold** (Tab, «scaffold»; it is with the Fabrication nodes). Without a
   **base**, it fills a box of **length**, **width** and **height**.
3. To follow a plan or a building: connect a curve (a **Line**, an **Arc**, a **Rectangle**, a polyline) to
   **base**. The scaffold runs along it, at its **separation**, with square modules at its corners. A surface (an
   **Extrude** of a line, a wall) puts it in front of the wall.
4. **platforms** → *top*, *every level* or *every other level*. Their railings and toe boards go on the free edges by
   themselves; **brackets** add a cantilever with its platform, inside (towards the wall) or outside.
5. **Extensions → Scaffold → Panel: Scaffold: pieces** opens its list of pieces, with their weight. **Save as CSV…**
   takes it to a spreadsheet.
6. **File → Export → IFC**: each piece goes as its own element, with its length and weight, inside an assembly named
   after the node.

## What it does

![A box with a platform on top](/images/manual/extensions/scaffold-box.png)

**On a box.** The bays along its length and across its width, fitted to the lengths that exist: for 7.30 m it picks
the most even mix (1.20 · 1.20 · 2.50 · 1.20 · 1.20), with the odd one in the middle. The levels follow the rosettes,
every 0.5 m; if the box does not reach a whole level, the lowest one is shorter. Diagonals on the outer faces, in the
bays that have one in the series.

![Along a curved plan](/images/manual/extensions/scaffold-plan.png)

**Along a plan.** Open or closed, straight, broken or curved. In a curve each bay is a chord of a length that exists;
the rosette lets each one turn as it needs. Where the outer row of a curve does not fit any length, a tube with
couplers, of its own length (they are counted apart).

![In front of a wall, with brackets towards it](/images/manual/extensions/scaffold-wall.png)

**In front of a wall.** With a surface as its base, it stands at its **separation**. With the separation of a facade
(0.30 or less) the side of the wall has no railing; **brackets** *inner side* bring the platform close to it.

![Round a building, with platforms on every level](/images/manual/extensions/scaffold-building.png)

**Round a building.** Its plan as the base, and platforms on every level: the railings go only where an edge is free,
and the corners close with their square modules.

### Its inputs

| Input | |
|---|---|
| **base** | empty: a box of length × width × height · a body: its box · a curve: a plan to follow · a surface: a wall to stand in front of |
| **ground** | a terrain (a surface or a mesh): each base reaches it, adjusting its screw; empty, flat at the foot of the base |
| **length**, **width**, **height** | the box when there is no base; with a plan, its width and height |
| **separation** | from the plan or the wall to the first row of verticals |
| **level height** | between levels, a multiple of 0.5 m (the rosettes) |
| **series** | *0.75–2.50* or *0.73–3.07*: the lengths, the diagonals and the platforms each series has |
| **lengths** | lengths of your own (those of your supplier), instead of those of the series |
| **diagonals** | *every other bay*, *every bay*, *zigzag* or *none* |
| **platforms** | *none*, *top*, *every level* or *every other level*. Only on bays that have a platform in the series |
| **railings** | *on free edges* (at 0.5 and 1.0 m over the platform, with a toe board) or *none* |
| **brackets** | *none*, *inner side* or *outer side*: a cantilever with its platform |
| **what** | *pieces*: all of them in 3D · *axes*: their lines, for a Pipe or the Bar analysis · *rosettes* · *verticals*, *horizontals*, *tubes*, *diagonals*, *bases*, *platforms*, *brackets*: only those, to give each its colour · *contour*: its outer faces, to clad with a canvas or to measure |

### The list of pieces

**Extensions → Scaffold → Panel: Scaffold: pieces** shows the list of the Scaffold you choose on the canvas (or the
first one of the project), and it changes as you change it: each piece and length, how many, the weight of each and
the total, and at the bottom the pieces and kilos of all of it. **Save as CSV…** writes it for a spreadsheet; **Copy
as text** pastes it in columns.

The weights are the usual ones of each series, piece by piece. Where a series gives none (the platforms of
*0.75–2.50*, the couplers), the list shows «—» and says so with an asterisk: it does not make them up. Check them with
your supplier.

### To IFC

With **File → Export → IFC**, a Scaffold that shows its pieces goes piece by piece: each vertical, horizontal and
diagonal a member (`IfcMember`), each platform and toe board a plate (`IfcPlate`), the bases generic, each with its
name («vertical 3.00»), its length and its weight, and all of them together in an assembly (`IfcElementAssembly`)
named after the node. In FreeCAD, Bonsai, Revit or ArchiCAD you choose it whole or piece by piece, and count them
there too. (In the Node panel, **IFC** says *its pieces, each its own element*; choose another class to send it as
one element.)

### The example

![The example: a fair pavilion](/images/manual/extensions/scaffold-example.png)

A cube of scaffold of 6 × 2.5 × 4.5 m, with a platform on top and its railing, and a canvas on its front and its left
side for the graphics of the stand, in front of the floor where the visitors walk. The canvas follows the scaffold:
two **Lines** just outside it, from the **Points** its length and width give, extruded up to the platform.

## Tips

- **Start with the series of your supplier**, or write its lengths in **lengths**: everything is fitted to them.
- **A width of a platform's length.** In *0.73–3.07* the platforms lie on U horizontals, that only come in 0.73 and
  1.09; in *0.75–2.50*, on the plain horizontals. If a bay has no platform in the series, the node does not use it
  where you asked for platforms.
- **The contour to clad.** **what** → *contour* gives its outer faces, from the ground to the top: a canvas, a mesh,
  slats, or its area to price them.
- **Axes to the Bar analysis** give an idea of how it works, not the calculation of its maker.
- **Big ones are quick.** A scaffold of thousands of pieces still moves at once; to IFC, a stand takes a second, a
  building wrapped in scaffold some seconds more.
- **F1 on a Scaffold** opens this page.
