---
title: Fabrication
description: From the model to the machine. Sections and waffles, slots, nets to fold, pieces laid flat on sheets with their numbers, plates, flat panels, bevels and a check before 3D printing.
---

Fabrication takes a design to the machine: a laser cutter, a router, a 3D printer. These nodes are olive on the
canvas. Measures are in metres by default, as everywhere in Tensela: `0.003` is a 3 mm sheet (or type `3 mm`; see [Preferences](/manual/window/preferences/)).

**The usual path to a cut file:** cut the shape into boards with **Sections** (and **Slots** for a waffle), lay
them flat with **Lay flat**, add their numbers with **Numbers and sheets**, and export with **File → Export → Cutting
file**: red lines to cut, blue to engrave.

## Cut the shape

### Sections

![Sections](/images/manual/nodes/sections.png)

**What for.** To cut a shape into boards of a sheet's thickness, each one a closed outline ready to cut: a terrain
model, a sliced landscape, a pavilion of ribs. Glued in order, the boards rebuild the shape.

**How.** Connect the shape, write the **thickness** of the sheet and choose the **cuts**: *z* gives level boards,
stacked, as in a terrain model.

**What it does.**

| Input | What it means |
|---|---|
| **shape** | a surface, a mesh or a body |
| **thickness**, **gap** | of the boards, and between one and the next (`0`: glued together) |
| **cuts** | *x*, *y*, *z* (level boards, stacked), *radial* (like the segments of an orange) or *along a curve* |
| **count** | how many radial boards |
| **guide** | the curve the boards follow, each one square to it (a spine, the axis of a leaning tower) |
| **piece** | how the section of a surface becomes a piece: a *band* that follows it, or *to base*, down to a common base |
| **depth** | how deep the band is, or how far the base goes under the lowest point |
| **show** | the *outlines* to cut, or the *boards* with their thickness, to see them |

**Tips.**
- **A terrain model:** a terrain surface, *z* cuts, **piece** *to base*: each contour comes down to a common base.
- Look at the result with **show** *boards* first; cut with *outlines*.

### Slots

**What for.** Where two families of boards cross (a waffle, an egg-crate), a slot halfway in each: one slotted from
above, the other from below. Slotted, the boards slide into one another and the structure holds itself.

**How.** Connect the boards across x (a **Sections** with *x*) to **first** and those across y to **second**, and
write the **thickness** of the sheet.

**What it does.**

| Input | What it means |
|---|---|
| **first**, **second** | two families of flat boards that cross (Sections across x and across y) |
| **thickness** | of the boards: the width of each slot |
| **clearance** | added to the slot so the boards go in (a laser: 0.1 to 0.2 mm; a router: more) |
| **slotted** | which family is slotted from above |
| **show** | the *first* or *second* family with its slots, ready to lay flat, or all the *boards* |
| **towards** | which way is «above»; empty: upwards (on a wall, its front) |

**Tips.**
- Cut a test pair first: the right **clearance** depends on the machine and the material.
- The recipe [A waffle model ready to cut](/manual/recipes/waffle-model/) goes from the shape to the sheets.

### Plates

![Plates](/images/manual/nodes/plates.png)

**What for.** To turn each face of a shape into a plate of some thickness, trimmed back from each edge so the plates
keep the same gap at any angle. For faceted pavilions of boards.

**How.** Connect a shape with flat faces (a mesh, a box) and write the **thickness** of the board and the **gap**
between plates.

**What it does.**

| Input | What it means |
|---|---|
| **shape** | a mesh, a box or a surface: each face, a plate |
| **thickness**, **gap** | of the board, and between two plates that meet |
| **show** | the *plates*, their *outlines* to lay flat, the *angles* of the edges, or the *setbacks* |

**Tips.**
- The *outlines* go to **Lay flat**; the *angles* say how to bevel or hinge each joint.

### Planarize

![Planarize](/images/manual/nodes/planarize.png)

**What for.** To make the panels of a curved surface flat, so they can be cut from boards or glass, while they keep
meeting corner to corner.

**How.** Connect the panels of a surface (a **Grid** on a surface, with **panels** *flat*).

**What it does.**

| Input | What it means |
|---|---|
| **panels** | the panels of a surface, sharing their corners (a Grid on a surface) |
| **iterations** | how many rounds at most; it stops before when nothing moves |
| **show** | the flat *panels*, their *flatness* now, or their *flatness before* |

**Tips.**
- Easy on a vault or a scroll; on a saddle, the panels bend inwards a little.
- Compare *flatness before* and *flatness*: in metres, how much each panel had to move.

## Fold

### Fold net

![Fold net](/images/manual/nodes/fold-net.png)

**What for.** To cut a body with flat faces out of one sheet and fold it: a box, a stand, a paper model. Each fold
says whether it is a mountain or a valley and how many degrees it turns, and the net folds back into the body, to
check that it closes before cutting it.

**How.** Connect a closed body with flat faces (a **Box**, an **Extrude** with caps, a pyramid) to **body**. With
**what** *outline* you get the cut; with *mountain* and *valley*, the two kinds of fold, each in a node of its own. For
a paper model, **tabs** *one per joint* on the outline, and a second node with *numbers*. To watch it fold, choose
*folded* and press the ▶ of the panel.

**What it does.**

| Input | What it means |
|---|---|
| **body** | a closed body with flat faces, or a list of them |
| **what** | *net* (its faces, flat), *outline* (the cut), *folds* (every fold), *mountain* or *valley* (only those), *angles* (how many degrees each fold turns: + mountain, − valley, in the order of *folds*), *grooves* (V-grooves, for a thick board), *tabs*, *numbers* (the same number on the two sides of each edge the net opens) or *folded* |
| **seen from** | *outside* (the face that will be seen, the printed one) or *inside* (turned over: the mountains become valleys) |
| **moment** | with *folded*: `0` flat, `1` the body again, in between on its way |
| **place**, **spacing** | *in a row* or *in place*, as in Unroll |
| **tabs** | *no tabs* or *one per joint*: a glue tab on one of the two sides of each edge the net opens, where it lands on nothing else; the outline goes round them, and the folds mark where each tab folds |
| **tab width**, **tab angle** | how far each tab sticks out (paper: 5 to 10 mm), and how much its ends lean in (45°; 90°, square) |
| **number** | with *numbers*: their height (5 mm); smaller on a short edge, so they fit |
| **thickness**, **skin** | with *grooves*: of the board, and what the groove leaves uncut at the bottom (the paper of a foam board) |

**Tips.**
- Seen from *outside*, the folds of a box are all mountains: the paper makes a ridge towards you. Turned over, they
  are all valleys. A concave body (an L in plan) has both.
- *angles* is 90 on every fold of a box, more on a steep pyramid: thick boards will need it, since the groove of
  each fold depends on how far it turns.
- *folded* rises from the largest face, as when you fold the net on a table with the outside face down. With
  **place** *in place*, it folds right where the body is and ends on it: change the body and it does not jump.
- If the net would land on itself, it comes in several pieces, side by side; each one folds on its own.
- Give the *folds* the same tabs as the *outline*: they also mark the line where each tab folds, as on any die-cut box
  (unscored, a tab folds crooked or tears).
- To put it together, glue each tab under the side with its same number. A 6 and a 9 come underlined, since a net
  is read from any side.
- With an **Image on faces** after the *net* or the *folded* one, and **share** on *on its flat net*, the art drawn on the
  [template](/manual/window/export/#the-template-for-the-art) folds with it.
- In the cutting file, the outline is cut (red), the *folds* scored (green), *mountain* and *valley* go on layers of
  their own (dash-dot and dashed greens) and the *numbers* are engraved (blue): a fold is marked, never cut through.
- For foam board or a composite panel, *grooves*, seen from *inside*: a V-groove is cut where the fold closes, and
  it is as wide as the fold turns (`2 × depth × tan(angle / 2)`: twice the depth at 90°), so its walls meet when
  folded. It gives the edges of each groove, on the *V-groove* layer (magenta), for a cutting table with a V blade
  or a router with a V bit (a laser does not cut them). Where two grooves meet, at the corner of a box, their edges
  stop at each other.
- To lay the net on a sheet, **Lay flat** with the *outline*, and a **Marks on pieces** for the folds and another for
  the numbers: they go with the net wherever it lies.
- For curved surfaces (a dome, its gores), **Unroll**.
- The recipe [A paper house](/manual/recipes/paper-house/) goes from the body to the cutting file.

## To the machine

### Lay flat

![Lay flat](/images/manual/nodes/lay-flat.png)

**What for.** To lay flat pieces on sheets, ready to cut: fitted into one another, the small ones in the holes of the
big ones, each with a number inside, the same number the 3D view gives it.

**How.** Connect the flat outlines (from **Sections**, **Slots**, **Unroll**) to **pieces** and write the size of
your sheet: **width** and **height**.

**What it does.**

| Input | What it means |
|---|---|
| **pieces** | flat closed curves: from Sections, Slots, Unroll… |
| **width**, **height** | of the sheet (600 × 400 mm: a laser bed; 2440 × 1220 mm: a board for a router) |
| **spacing**, **margin** | between pieces, and from the edge |
| **turn** | turn pieces a quarter if they fit better |
| **number** | the height of the engraved numbers (`0`: none) |
| **origin** | where the first sheet goes |
| **more** | a second family on the same sheets: numbers then carry *A* and *B* |
| **nesting** | *fit together* (in the holes of the others, less sheet) or *in rows* (quicker, tidier) |

**Tips.**
- The panel says how many sheets and how much of them is used.
- If a piece does not fit, a notice says how big it is: use larger sheets, or split the piece.

### Numbers and sheets

**What for.** The numbers of the pieces laid by a Lay flat, to engrave, or the outlines of its sheets. They always
follow the pieces.

**How.** Connect the **Lay flat** to **laid** and choose **show**: *numbers* or *sheets*.

**What it does.**

| Input | What it means |
|---|---|
| **laid** | the pieces of a Lay flat |
| **show** | *numbers* or *sheets* |
| **lettering**, **weight**, **reading**, **font** | how the numbers are drawn: single stroke, bold or outlined; along the sheet or turned |

**Tips.**
- Two of them, one with *numbers* and one with *sheets*, and the cutting file has everything: pieces, numbers and the
  sheet outlines.

### Marks on pieces

![Marks on pieces](/images/manual/nodes/marks-on-pieces.png)

**What for.** To take what is drawn on the pieces (the folds and numbers of a Fold net, a groove, a drawing to
engrave) onto the sheets with them, when Lay flat moves and turns them.

**How.** Connect the **Lay flat** to **laid** and the lines to **marks**: the same lines that were drawn on the pieces
before laying them, from the same node that gave the pieces.

**What it does.**

| Input | What it means |
|---|---|
| **laid** | the pieces of a Lay flat |
| **marks** | lines drawn on the pieces before laying them flat |

**Tips.**
- Each line goes with the piece it lies on, and keeps what the cutting file does with it: the folds of a Fold net,
  scored; its numbers, engraved.
- One for each kind of mark: one for the folds, another for the numbers.
- A line that lies on no piece is said: draw it on the pieces first.

### Bevel

**What for.** Boards with their edges eased, to see them, print them or mill them with a bevel bit. A laser always
cuts straight.

**How.** Connect the outlines or the boards of **Sections**, write the **thickness** and the **size** of the bevel,
and choose the **profile**.

**What it does.**

| Input | What it means |
|---|---|
| **pieces** | flat outlines, or the boards of Sections |
| **thickness**, **size** | of the board, and how far the bevel goes |
| **profile** | *rounded*, *chamfer*, *cove*, or *custom* (drawn with a **curve**) |
| **segments** | facets of the rounded or the cove |
| **curve** | for *custom*: the corner of the board seen from its side |
| **faces** | *both faces*, *top face* or *bottom face* |

**Tips.**
- The outline in the middle of the board stays the piece's, so it still lays flat and cuts the same.

### Print check

![Print check](/images/manual/nodes/print-check.png)

**What for.** To know whether a piece can be 3D printed, and if not, why and where: closed, every edge between two
faces, faces turned outwards, not crossing itself, fits the printer, no wall too thin.

**How.** Connect the piece and write the size of your printer (**width**, **depth**, **height**). The panel gives the
report.

**What it does.**

| Input | What it means |
|---|---|
| **geometry** | the piece, or several |
| **show** | the *problems* as red lines, whether it is *ready*, or the *printer* volume around it |
| **width**, **depth**, **height** | the printer's build volume |
| **thickness** | the thinnest wall it can make (`0`: not checked) |

**Tips.**
- A rectangle is not closed: it has no volume and cannot be printed. Give it thickness first.
- **A model at scale:** **Scale** it down before the check, so the printer's volume and the walls are judged at the
  size you will print.
