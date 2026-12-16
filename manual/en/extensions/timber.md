---
title: Timber
description: Houses of timber as a material of design. Light timber frame walls on a plan, with their openings and their sheathing, split into workshop panels with their assembly drawings; floors of joists on them; and panels of cross-laminated timber (CLT) for the walls, the slab and the slopes of a roof. In the sections and lengths that are sold, with the list of pieces, what to buy, the m³, and each piece to IFC.
---

## What for

To design houses of timber and to know what they are made of. A dwelling of one or two levels in light timber frame,
the way they are put together in a workshop: walls of studs at their spacing, with their openings, their blocking and
their sheathing, split into panels that can be carried, each one drawn to be put together; the floor of joists on
top; or the same house in panels of cross-laminated timber (CLT), to compare. Everything it draws comes in the
sections and lengths that are sold, and it counts it: each piece by its mark, what to buy, and the m³.

It is a tool to design and to count, not a calculation: the sections and the spans are checked by whoever builds it,
with the rules of the place.

It is an extension: it does not come with Tensela. Download it from its page on [Extensions](/extensions/timber/) and
install it with **Extensions → Manage extensions… → Install from a file…**. It needs Tensela 1.1 or later (to IFC
with a type, a number and a material for each piece, 1.1.3).

## How

1. **Extensions → Timber → Timber: open the house (frame and CLT).** A new project opens with a house of one level, 6
   by 4 m, in timber frame with its door, its windows and its floor on top, and beside it the same house in CLT. Move
   its **length** and **width** in Values: the openings and the CLT house follow it.
2. **Extensions → Timber → Panel: Timber: pieces** and click each house: its pieces, what to buy, and its m³.
3. **Extensions → Timber → Timber: open the dwelling in modules**: a dwelling of workshop panels that grows from 32 to
   64 m² with a slider.
4. In a project of your own: add a **Timber frame** (Tab, «timber»; it is with the Fabrication nodes). Without a
   **base**, it draws the walls of a rectangle of **length** × **width**. Connect a curve to **base** (a
   **Rectangle**, a polyline, several lines) and the walls follow it, with their corners and tees.
5. **openings**: **Points** on the walls, where the middle of each one goes, joined with a **Merge**; **opening
   width**, **opening height** and **sill**, one for all or one each («0.9; 1.2»).
6. Add a **Timber floor** on the same plan: it sits on the walls, its joists across the shortest span. And a **CLT
   panels** on the same plan for the house in CLT.
7. **File → Export → IFC**: each piece as its own element, of its type and its material.

## What it does

![The walls of a house, with their openings](/images/manual/extensions/timber-frame.png)

**Timber frame.** On each wall the bottom plate, the two top plates and the studs at their **spacing** (0.60 or 0.40
m), all of them from the first corner so that the sheets fall on a stud. At the corners, three studs; where a wall
meets another, two backing studs in it and its second top plate over the other wall, to tie them. Around each
opening its full studs, its trimmers, its header, its cripples above and below, and the sill of a window. The
blocking at mid height and where the joint of the sheathing goes. The sheathing, outside, in whole sheets of 1.22 ×
2.44 cut at the openings.

![The workshop panels laid flat, each one numbered to be put together](/images/manual/extensions/timber-drawings.png)

**Workshop panels and assembly drawings.** Each wall is split into panels of up to **panel length** (2.40 m as it
comes), the joint on a stud, never through an opening. **what** → *workshop panels* shows each one as a body;
*assembly drawings* lays them flat, one beside the other, each with its name, its size and its pieces numbered by
their mark, to export to a cutting file (SVG or DXF) and take to the workshop.

![A floor of joists with a hole for a stair](/images/manual/extensions/timber-floor.png)

**Timber floor.** On a closed plan with its sides at right angles: the rim joists around, the joists at their
**spacing** across the shortest span (or the longest), their depth from the span if you leave it empty, the bridging
in the middle (one row up to 4 m, two or more beyond), the subfloor of 18 mm on top, each joint on a joist. A **hole**
for a stair gets its double trimmers and headers and its short joists. **supports**: a line where a wall or a beam
bears the joists in the middle, so the span is shorter there.

![A house in CLT with a hip roof](/images/manual/extensions/timber-clt.png)

**CLT panels.** The walls and the slab of cross-laminated timber on the same plan, their openings cut out. A wall
longer than a **panel length** (12 m as it comes) goes in equal panels, their joints off the openings; the slab in
strips all alike, as wide as a lorry carries (**panel width**, 2.95 m). **roof**: a surface or a mesh with flat faces
(a **Loft** of the eaves and the ridge, without *smooth*, makes a hip roof), each flat face a slope with its panels in
strips running down it. Each panel has its name (P1, P2…), its thickness and its layers (3, 5 or 7), and **what** →
*cutting outlines* lays each one flat with its openings, to cut it.

### Its inputs

**Timber frame**

| Input | |
|---|---|
| **base** | empty: a rectangle of length × width · a curve: the plan of the walls, open or closed, their axes on it · several curves: several walls |
| **inner** | the inner walls: curves, their ends on the outer walls or on each other |
| **openings** | points on the walls, where the middle of each opening goes |
| **opening width**, **opening height**, **sill** | one for all or one each («0.9; 1.2»); a sill of 0 is a door |
| **length**, **width** | the rectangle when there is no base |
| **height** | of the walls, from the foot of the bottom plate to the top of the second top plate (2.44, the height of a sheet) |
| **spacing** | between studs: 0.60 or 0.40 |
| **panel length** | the longest workshop panel (2.40); empty or 0: each wall in one |
| **series** | *45 × 95 · 2.45–6.00* or *38 × 89 · 2.44–4.88*: the section of its pieces and the lengths that are sold |
| **stud section**, **lengths** | your own, instead of those of the series |
| **sheathing** | *outside* or *none* · **sheet**: its size and thickness, if not 1.22 × 2.44 × 11.1 mm |
| **blocking** | *at mid height* or *none* |
| **what** | *every piece* · *framing* (without the sheathing) · *studs*, *bottom and top plates*, *around the openings*, *blocking*, *sheathing* · *axes* · *contour* · *workshop panels* · *assembly drawings* |

**Timber floor**

| Input | |
|---|---|
| **base** | empty: a rectangle · a closed curve with its sides at right angles: the plan of the walls under it |
| **supports** | lines across the joists, where a wall or a beam bears them |
| **hole** | a closed curve inside the floor, for a stair |
| **height** | where it sits: the underside of the joists, on top of the walls (2.44) |
| **direction** | *shortest span* or *longest span* |
| **spacing**, **joist depth** | 0.40 as it comes; the depth, empty: a twentieth of the span, in the depths that are sold |
| **series**, **lengths**, **wall depth** | as in the Timber frame; the floor reaches the outer face of the walls |
| **subfloor** | *on top* or *none* · **sheet**: its size, if not 1.22 × 2.44 × 18 mm |
| **bridging** | *by the span* or *none* |
| **what** | *every piece*, *framing*, *joists*, *rim joists*, *around the hole*, *bridging*, *subfloor*, *axes*, *contour* |

**CLT panels**

| Input | |
|---|---|
| **base**, **inner**, **openings**… | as in the Timber frame |
| **hole** | closed curves cut out of the slab |
| **roof** | a surface or a mesh with flat faces: the slopes of a roof |
| **elements** | *walls and slab*, *walls*, *slab* or *none* (only the roof) |
| **wall thickness**, **slab thickness** | 0.10 and 0.14 as they come |
| **panel width**, **panel length** | the widest and the longest panel that can be carried |
| **direction** | of the strips of the slab |
| **what** | *every panel*, *walls*, *slab*, *roof*, *joints*, *cutting outlines* |

### The list of pieces

**Extensions → Timber → Panel: Timber: pieces** shows the list of the Timber frame, Timber floor or CLT panels you
choose on the canvas, and it changes as you change it. It counts every piece, whatever the node shows:

- **each piece by its mark** (the same mark, the same piece): its section, its length, how many and their m³;
- **the sheets**, whole;
- **to buy**: each piece from the shortest length that is sold and fits it, and the short ones (the blocking) from
  what is left of the others;
- **the CLT panels**, one by one, with their thickness, their layers and their m³;
- **the totals**: the pieces and the m³, and the m³ to buy with the whole sheets.

**Save as CSV…** writes it for a spreadsheet; **Copy as text** pastes it in columns.

### To IFC

With **File → Export → IFC**, each piece goes as its own element: the studs, plates and joists as members
(`IfcMember`), the sheets and the CLT panels as plates (`IfcPlate`). The pieces of one mark are of one type
(«stud 45x95 2.305»), each numbered («#1», «#2»…, its number in its Tag; a CLT panel, its name), of its material
(*wood*, *wood-based panel*, *CLT*), with its mark, length, section and volume, and all of them together in an
assembly named after the node. In FreeCAD, Bonsai, Revit or ArchiCAD you choose them whole, by type or piece by
piece.

### The examples

![The example: a house in timber frame and the same in CLT](/images/manual/extensions/timber-example.png)

**The house.** 6 by 4 m and 2.44 high, a door and a window in front, a window at an end and at the back, its floor on
top (its framing in view; the subfloor is in its list), and 3 m to its side the same house in CLT panels: a **Move**
takes its plan and its openings there. The windows follow the walls with **Formulas** of the length and width.

![The example: a dwelling in modules](/images/manual/extensions/timber-modules.png)

**The dwelling in modules.** 4 m wide and from 8 to 16 m long (32 to 64 m²), with an inner wall in the middle between
its two rooms, its walls in workshop panels of up to 2.40 m and its floor on top, the joists across the 4 m.

## Tips

- **Start with the series of your sawmill**, or write its lengths in **lengths**: everything is fitted to them.
- **A wall that cannot be split** into workshop panels is an opening in the way of a joint: move it a little, make the
  panels longer, or leave **panel length** empty, each wall in one.
- **Frame or CLT.** Click one and the other in the panel Timber: pieces: the m³ of each are side by side.
- **The axes to the Bar analysis** (with *timber C24* among its materials) give an idea of how it works, not the
  calculation.
- **F1 on a Timber frame, a Timber floor or a CLT panels** opens this page.
