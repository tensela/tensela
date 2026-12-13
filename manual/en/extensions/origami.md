---
title: Origami
description: The classic folding patterns, parametric and folding with a slider, for kinetic facades, folded roofs, vaults, screens and lamps. Flat, folded up to its moment, and its creases as mountains and valleys for the cutting file.
---

## What for

To design with folds: a facade of panels that open and close with the sun, a folded roof or screen, a vault that
rolls up from a flat sheet, a lamp, a model in card. Each pattern folds with a slider, from the flat sheet to closed,
so you see the whole movement and pick the moment you want. And the same sheet comes flat, with its cut and its
creases, ready for the cutting file.

It is an extension: it does not come with Tensela. Download it from its page on [Extensions](/extensions/origami/)
and install it with **Extensions → Manage extensions… → Install from a file…**. It needs Tensela 1.1 or later.

## How

1. **Extensions → Origami: open an example.** A new project opens with a curved facade of Miura sheets that close
   where the sun falls square and open in the shade. Move the **hour** in Values, or its ▶, to see the day. It is the
   quickest way to see it all.
2. In a project of your own: add an **Origami** (Tab, «origami»; it is with the Fabrication nodes). Choose its
   **pattern** and give **columns**, **rows** and the size of the cell (**length** and **width**).
3. **what** → *folded*, and the ▶ of the panel (**Play the moment**): the sheet folds from flat to closed.
4. To cut it: one Origami with **what** → *cut*, another with *mountains* and another with *valleys* (the same
   pattern and sizes), and **File → Export → Cutting file**. Red the cut, green the creases, each on its layer.
5. On a facade: a **Grid** on a surface (flat or curved) into **panels**. Each panel gets its own Miura sheet, sized
   to fill it. Give **moment** one number for each panel, from an **Attractor** or from the **Incidence** of the sun,
   and each panel opens its own way.

## What it does

### The patterns

![Miura-ori](/images/manual/extensions/origami-miura-ori.png)

**Miura-ori.** Parallelograms in zigzag. It opens and closes in a single gesture, and its faces never bend: it folds
in rigid plates too. The pattern of the kinetic facades and the solar panels that fold.

![Yoshimura](/images/manual/extensions/origami-yoshimura.png)

**Yoshimura.** Diamonds that roll the sheet into a vault, then into a tube. Its faces never bend either, so it
also folds in plates. The pattern of folded vaults and of a can crushed lengthwise.

![Waterbomb](/images/manual/extensions/origami-waterbomb.png)

**Waterbomb.** Bases with an X that roll into a tube with the relief of its bases. It bends its faces a little, as
paper does (about 1 % when closed): for paper and card, not for rigid plates.

![Kresling](/images/manual/extensions/origami-kresling.png)

**Kresling.** A tower of triangles that twists as it folds flat. Exact open and flat; on its way its faces bend a
little, as the paper one does, which is why it «snaps» from one to the other. For paper and card.

### Its inputs

| Input | |
|---|---|
| **pattern** | one of the four above |
| **columns** | Miura-ori: cells along the zigzag · Yoshimura and waterbomb: bases along the lines, round the tube when it closes · Kresling: the sides of its polygon |
| **rows** | Miura-ori: cells across the zigzag · Yoshimura: rows of triangles · waterbomb: rows of bases · Kresling: stories |
| **length**, **width** | the size of the cell: for each pattern, its help says which side is which |
| **angle** | only the Miura-ori: between the two sides of its cell, from 15 to 85 degrees. Near 90 the zigzag is gentle and the sheet folds tall; lower, it folds flatter and wider |
| **what** | *folded*: in 3D, up to its moment · *sheet*: flat · *cut*: the edge of the sheet · *mountains*: the creases that fold up · *valleys*: those that fold down |
| **moment** | with *folded*: 0 flat (the Kresling, its tower open), 1 closed, in between on its way. On panels, one number for each panel |
| **thickness** | only the Miura-ori and the Yoshimura: 0 is paper; above 0, each face is a plate of that thickness, set back at its creases so the plates meet as it folds. With plates, 1 is as far as they let it fold |
| **panels** | only the Miura-ori: empty, one sheet on the ground; connected (the cells of a Grid, the faces of a mesh), one sheet in each panel. Its *cut*, *mountains* and *valleys* lie flat on the ground, one sheet for each panel, ready to cut |

### The example

![The example: a facade that closes where the sun falls](/images/manual/extensions/origami-example.png)

A wall that bulges to the south, cut into 10 × 4 panels by a **Grid**. A **Sun** on the 21st of September gives its
ray to an **Incidence**, that says how square the sun falls on each panel (1 square, 0 grazing or from behind). A
**Remap** turns it around (square sun: moment 0.05, nearly flat, shading; no sun: 0.9, folded, letting the view
through) and gives it to the **Origami** as the moment of each panel. In the morning the east side closes, at noon the
middle, in the afternoon the west. Its cut, mountains and valleys are there too: the 40 sheets laid flat on the
ground, side by side, for the cutting file.

## Tips

- **Start with the Miura-ori.** It is the most useful in architecture, and the only one that goes on panels.
- **For plates, a thickness and its ▶.** With 6 mm the Miura-ori folds to about 88 % of the paper one; with 12 mm, to
  about 76 %. The plates stop it where they meet, as a real material would.
- **A test first, in paper or card,** at the size of one panel: the cutting file has the mountains and the valleys
  apart, so they can be marked differently (one scored on the front, the other on the back).
- **The waterbomb and the Kresling are for paper.** Their faces bend a little as they fold, so a thickness left from
  another pattern is not used (the panel hides it).
- **Too tall a Kresling story** cannot fold flat: the node says how tall it can be for its sides.
- **F1 on an Origami** opens this page.
