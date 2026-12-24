---
title: Packaging
description: The boxes a printer or an online shop asks for, by their code, from the measures of what goes inside. You get the die-cut blank, the box folding in 3D, the cutting file and the dieline for the printer.
---

## What for

To design a box around what goes inside it: a model, a lamp, a product, a gift. You give the inside measures and the
board, and you get the blank to cut on a plotter or a laser, the box folding in 3D to show it, and the dieline a
printer asks for to print the art. The boxes are the usual ones, each with its code (FEFCO, ECMA), the code a
printer or a box maker understands.

It is an extension: it does not come with Tensela. Download it from its page on [Extensions](/extensions/packaging/)
and install it with **Extensions → Manage extensions… → Install from a file…**.

## How

1. **Extensions → Packaging: open an example.** A new project opens with a mailer box folding, and four of them laid
   on a sheet with their creases and the names of their faces. It is the quickest way to see it all.
2. In a project of your own: add a **Carton** (Tab, «carton»; it is with the Fabrication nodes). Choose its **style**
   and give **length**, **width** and **height**: by default, inside measures, the room what goes inside needs.
3. **what** → *folded*, and the ▶ of the panel (**Play the moment**): the box folds in the order it is put together.
4. To cut it: one Carton with **what** → *cut* and another with *creases* (the same style and measures), and
   **File → Export → Cutting file**. Red the cut, green the creases.
5. To cut several on a sheet: **copies** on the cut, a **Lay flat** with the sheet of your machine, and a **Marks on
   pieces** for the creases (and another for the names), so they go with their piece.
6. For the printer: **File → Export → Dieline for the printer**. An SVG at real size with the cut, the creases, the
   bleed, the safe area, the names of the faces and the measures, each on its layer, and an empty layer at the bottom
   to draw the art on.

## What it does

### The styles

| Style | What it is |
|---|---|
| **slotted box (FEFCO 0201)** | the shipping box: four walls, glued at one corner, and flaps that meet in the middle, at the top and at the bottom |
| **reverse tuck end carton (ECMA A20.20.03.01)** | the carton of pharmacies and cosmetics, of card: a lid with its tuck at each end, hanging from opposite walls |
| **straight tuck end carton (ECMA A20.20.03.03)** | the same, with both lids hanging from the back |
| **mailer box (FEFCO 0427)** | the box of the online shops: one piece and no glue; its sides roll over inwards, doubled, and lock into slots in the base; a lid with side flaps and a tuck |

### Its inputs

| Input | |
|---|---|
| **style** | one of the four above |
| **length**, **width**, **height** | of the front, of the side, from the bottom to the lid |
| **measured** | *inside*: what has to fit (how a box is usually ordered) · *outside*: how much room it takes |
| **thickness** | of the board. It moves the creases so the measures hold. 0: the usual one for the style (4 mm on the slotted box, 0.5 mm on the cartons, 1.5 mm on the mailer). Card: 0.3 to 0.6 mm; E flute: 1.5 mm; single wall: 3 to 4 mm; double wall: 6 to 7 mm |
| **what** | *dieline*: the panels, flat, seen from the printed side · *cut* · *creases* · *folded* · *bleed* · *safe area* · *names* |
| **moment** | with *folded*: 0 flat, 1 closed, in between on its way |
| **copies** | with the flat ones: how many, side by side, for Lay flat |
| In **More settings** | **glue flap** (0: 35 mm on corrugated, 15 mm on card), **tuck** (0: about a third of the width on the cartons, half the height on the mailer), **bleed** (3 mm) and **safe area** (3 mm) |

### The dieline for the printer

One SVG for each Carton shown, at real size, in millimetres. From the bottom up, its layers are:

- **Art (draw here)**, empty;
- **Bleed**, light blue;
- **Safe area**, magenta and dashed;
- **Names of the faces**, grey;
- **Creases**, green and dashed;
- **Cut**, red;
- **Measures**: the box inside and outside, the blank, and the board it uses in m², for the quote.

It opens in any vector drawing program. To see the art on the box, save the whole page as an image and load it in
**Image on faces**, with **share** on *on its flat net*: it folds with the box as you move the **moment** (from
Tensela 1.1.6 and Packaging 0.1.1).

## Tips

- **The measures are inside ones** by default: measure what goes inside, add a few millimetres of play, and the board
  goes around it. With *outside*, the box takes exactly that room (on a shelf, in a drawer).
- **Thickness 0 is a good start.** Change it when you know the board: a mailer of 3 mm corrugated is almost
  2 cm longer outside than inside.
- **The bleed is not cut.** The cutting file leaves it out: it is only for the art.
- **The names go on the dieline and can be engraved.** In the cutting file they come out blue: to engrave them on a
  prototype, or to delete them.
- **A test first, in paper or thin card,** at the real size: the creases of a thick board fold better marked with a
  crease rule (or scored with a v-groove) than cut halfway through.
- **F1 on a Carton** opens this page.
