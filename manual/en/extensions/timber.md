---
title: Timber
description: Houses of timber as a material of design. Light timber frame walls on a plan, with their openings and their sheathing, split into workshop panels with their assembly drawings; floors of joists on them; roofs on any plan, in rafters or in trusses, with their skylights, dormers and purlins; and panels of cross-laminated timber (CLT) for the walls, the slab and the slopes of a roof. In the sections and lengths that are sold, with the list of pieces, what to buy, the m³, and each piece to IFC.
---

## What for

To design houses of timber and to know what they are made of. A dwelling of one or two levels in light timber frame,
the way they are put together in a workshop: walls of studs at their spacing, with their openings, their blocking and
their sheathing, split into panels that can be carried, each one drawn to be put together; the floor of joists on
top; the roof, hipped or gabled on any plan, in rafters or in trusses, with its skylights, its dormers and what goes
on top; or the same house in panels of cross-laminated timber (CLT), to compare. Everything it draws comes in the
sections and lengths that are sold, and it counts it: each piece by its mark, what to buy, and the m³.

It is a tool to design and to count, not a calculation: the sections and the spans are checked by whoever builds it,
with the rules of the place.

It is an extension: it does not come with Tensela. Download it from its page on [Extensions](/extensions/timber/) and
install it with **Extensions → Manage extensions… → Install from a file…**. It needs Tensela 1.1 or later (to IFC
with a type, a number and a material for each piece, 1.1.3; the roof as a roof with each truss together, and what
each piece is, 1.1.4).

## How

1. **Extensions → Timber → Timber: open the house (frame and CLT).** A new project opens with a house of one level, 8
   by 4 m, in timber frame with its door, its windows and its roof hipped in trusses, and beside it the same house in
   CLT. Move its **length** and **width** in Values: the openings, the roofs and the CLT house follow it.
2. **Extensions → Timber → Panel: Timber: pieces** and click each house: its pieces, what to buy, and its m³.
3. **Extensions → Timber → Timber: open the house in L (roof in rafters)**: its roof with a valley, a dormer and a
   skylight, and battens on top. Move its **pitch**.
4. **Extensions → Timber → Timber: open the dwelling in modules**: a dwelling of workshop panels that grows from 32 to
   64 m² with a slider.
4. In a project of your own: add a **Timber frame** (Tab, «timber»; it is with the Fabrication nodes). Without a
   **base**, it draws the walls of a rectangle of **length** × **width**. Connect a curve to **base** (a
   **Rectangle**, a polyline, several lines) and the walls follow it, with their corners and tees.
5. **openings**: **Points** on the walls, where the middle of each one goes, joined with a **Merge**; **opening
   width**, **opening height** and **sill**, one for all or one each («0.9; 1.2»).
6. Add a **Timber floor** on the same plan: it sits on the walls, its joists across the shortest span. And a **CLT
   panels** on the same plan for the house in CLT.
7. For the roof, a **Timber roof** on the same plan: its **pitch**, its **overhang**, and in **structure**, *rafters*
   or *trusses*. After it, if you want them, a **Roof openings** (connect the roof to its **roof**, and **Points** in
   **skylights** or **dormers**) and a **Roof covering** (purlins, battens or sheets). Each one gives the whole roof
   with what it adds: hide the ones before it.
8. **File → Export → IFC**: each piece as its own element, of its type and its material.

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

![A roof in trusses on an L: the trusses where a span is whole, the hipped ends and the corner in rafters](/images/manual/extensions/timber-roof.png)

**Timber roof.** On the plan of the walls, every slope at the same **pitch** and out to the **overhang**. *Hipped*,
on any plan, with any angles: a hip over each outer corner, a valley over each inner one, and the ridges where the
slopes meet on top; or *gabled*, its short ends walls up to the ridge. In **structure**:

- *rafters*: the ridge, the hips and the valleys a size deeper; the rafters at their **spacing**, each with its
  birdsmouth on the top of the walls; the jack rafters of every length, cut at the angle of the hip or the valley;
  the ceiling joists or the collar ties; and the studs of the gables;
- *trusses*: Fink, Howe, Pratt or king post, wherever a span is whole, with gusset plates or nail plates at the
  joints; the hipped ends and the corners in rafters, as on site, the hips hung from a double truss;
- *shape only*: its slopes as flat faces, for a material, a study of the sun or the panels of a CLT roof.

![The drawings of the trusses, each one of its own kind, its pieces numbered](/images/manual/extensions/timber-roof-drawings-en.png)

**what** → *truss drawings* lays each truss of its own kind flat beside the roof, with how many there are and its
pieces numbered by their mark, to take to the workshop or to export for cutting.

![A roof in rafters with a skylight and a dormer](/images/manual/extensions/timber-roof-openings.png)

**Roof openings.** Skylights and dormers on a roof, each at a **Point** in plan. The rafters they cut end on double
headers, with a double trimmer on each side; with trusses, the trusses in their way give way to rafters. Each dormer
stands on its hole, with its front wall and its window, its cheek walls, and its roof of two slopes (meeting the roof
in two valleys) or one.

**Roof covering.** What goes on the rafters or the trusses: *purlins* for sheet metal (every 0.90 m), *battens* for
tiles (every 0.34 m) or *sheathing* in sheets of plywood or OSB, in rows with their joints on the rafters. They are
spread evenly up each slope, cut at the hips and the valleys and around the openings, they cover the roofs of the
dormers, and they are joined over a rafter when longer than what is sold. The offcuts of the sheets are fitted
together, as on site.

The three go one after the other, in any order, and each one gives the whole roof: put two Roof coverings on one roof
to compare sheet metal and tiles. Move the pitch or the plan of the Timber roof, and everything after it follows.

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

**Timber roof**

| Input | |
|---|---|
| **base** | empty: a rectangle of length × width · a closed curve: the plan of the walls under it, of any angles · several: a roof on each |
| **height** | where it bears: the top of the walls (2.44) |
| **shape** | *hipped* or *gabled* |
| **pitch** | in degrees: 15 to 20 for sheet metal, 30 to 45 for tiles |
| **overhang** | out of the line of the walls, in metres (0.40) |
| **structure** | *rafters*, *trusses* or *shape only* |
| **spacing** | of the rafters or the trusses: 0.40 or 0.60 for rafters, 0.60 or 1.20 for trusses |
| **rafter depth** | empty: from the longest rafter, in the depths that are sold · a number: your own |
| **series**, **lengths** | as in the Timber frame |
| **tie beams** | with rafters: *ceiling joists*, *collar ties* or *none* |
| **truss**, **truss joints** | with trusses: *Fink*, *Howe*, *Pratt* or *king post*; *gusset plates* or *nail plates* |
| **what** | *every piece* · *rafters*, *trusses*, *ridge, hips and valleys*, *ties*, *gable studs*, *joint plates* · *truss drawings* · *axes* · *slopes*, *gables*, *slopes and gables* · *lines*, *ridges*, *hips*, *valleys*, *eaves* |

**Roof openings**

| Input | |
|---|---|
| **roof** | a Timber roof, or a Roof openings or a Roof covering after it |
| **skylights** | points in plan: where the middle of each skylight goes |
| **skylight width**, **skylight length** | along the eaves and down the slope (0.8 and 1.2), one for all or one each |
| **dormers** | points in plan: the middle of the front wall of each dormer |
| **dormer width**, **dormer height** | between its cheek walls (1.4) and of its front wall (1.1) |
| **dormer roof**, **dormer pitch** | *two slopes* or *one slope*; empty: the roof's, or 15° for one slope |
| **what** | as in the Timber roof, and *openings* (its headers, trimmers and dormers), *on top* and *glass* |

**Roof covering**

| Input | |
|---|---|
| **roof** | a Timber roof, or a Roof openings or a Roof covering after it |
| **on top** | *purlins*, *battens*, *sheathing* or *none* |
| **top spacing** | of the purlins or the battens: empty, 0.90 for purlins and 0.34 for battens |
| **what** | as in the Roof openings |

### The list of pieces

**Extensions → Timber → Panel: Timber: pieces** shows the list of the Timber frame, Timber floor, CLT panels or roof
you choose on the canvas, and it changes as you change it. It counts every piece, whatever the node shows:

- **each piece by its mark** (the same mark, the same piece): its section, its length, how many and their m³;
- **the sheets**, whole;
- **to buy**: each piece from the shortest length that is sold and fits it, and the short ones (the blocking) from
  what is left of the others;
- **the cuts** at the ends of each piece of a roof, in degrees: seen from the side and, after a slash, seen from
  above (the cut against a hip or a valley); «40 · 40/52.5» is a jack rafter, plumb at the eaves, plumb and at an
  angle at the hip;
- **the metal hangers**, by size, out of the totals: those of the headers and the cut rafters, the skewed ones of the
  jack rafters on the hips and valleys, those of the hips on a double truss, and those of the floor around its hole;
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

From Tensela 1.1.4, a roof goes as a roof (`IfcRoof`, hipped or gabled), each truss inside it as an assembly of its
own (`TRUSS`) that can be chosen or hidden whole, and each piece says what it is: a stud, a plate, a rafter, a purlin,
a chord, a post, a brace, a sheet.

### The examples

![The example: a house in timber frame and the same in CLT](/images/manual/extensions/timber-example.png)

**The house.** 8 by 4 m and 2.44 high, a door and a window in front, a window at an end and at the back, its roof
hipped in trusses with a skylight on the back slope and purlins on top (a Timber roof, a Roof openings and a Roof
covering), and 3 m to its side the same house in CLT panels with its roof of CLT, from the slopes of a Timber roof of
only its shape: a **Move** takes its plan and its openings there. The windows and the skylight follow the walls with
**Formulas** of the length and width.

![The example: a house in L, its roof in rafters with a dormer and a skylight, battens on top](/images/manual/extensions/timber-house-l.png)

**The house in L.** A bar of 13 by 7 m and a wing of 7 by 5 m, its roof hipped in rafters at 40°, with its valley
where the wing meets, a dormer on the front, a skylight on the wing and battens for tiles on top. Move its **pitch**
from 38° to 50°: the dormer needs it steep.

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
- **A skylight or a dormer that does not fit** is too near the ridge, a hip or the walls: move its point, make it
  smaller, or the pitch steeper (a dormer needs about 36° or more).
- **One Timber roof, two Roof coverings**: purlins and sheets side by side, each with its list and its m³.
- **Hide the nodes before the last one** of a roof: each one gives the whole roof, and in IFC each one seen is a roof.
- **F1 on any node of Timber** opens this page.
