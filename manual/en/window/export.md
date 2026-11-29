---
title: Exporting
description: Images, drawings, 3D files, 3D printing, cutting files, and sending the model to another program.
---

What is exported is what is shown: the nodes with their **eye** on.

| File → Export | For | Keys |
|---|---|---|
| **Image (PNG)** | a picture of the 3D view, at the size you choose | Ctrl + Shift + E |
| **Freehand sketch (PNG, SVG, PDF)** | the view as a hand sketch (see Croquis) | Ctrl + K |
| **DXF (3D or 2D)** | drawings and models for CAD programs | Ctrl + Shift + D |
| **OBJ** | 3D for any program: renderers, BIM, other modellers | Ctrl + E |
| **3D print (STL)**, **3D print (3MF)** | the printer's slicer, in millimetres; it checks each piece first | |
| **Cutting file (DXF or SVG)** | the laser or the router: one file per sheet, each operation on its own layer and colour (below) | |
| **Blender (.blend)** | a Blender scene | Ctrl + Shift + B |
| **IngeTrazo (.igz)** | an IngeTrazo model | Ctrl + Shift + I |

**File → Open in** sends the model straight to Blender (Ctrl + B) or IngeTrazo (Ctrl + I), if they are installed.

## The cutting file

Each operation goes on a layer of its own, with its colour: the machine's program gives each colour its power and
speed.

| Layer | Colour | For |
|---|---|---|
| **cut** | red | cutting through: the outlines of the pieces |
| **engrave** | blue | numbers and drawings on the surface |
| **score** | green | a line pressed or cut part way, to fold card or board |
| **v-groove** | magenta | a groove from behind, to fold foam board or composite panels |
| **mountain**, **valley** | dark green dash-dot, green dashed | the folds of an origami or a paper model, as drawn in origami |

The marks go first and the cuts last, from the inside out: a piece cut free may move. Each node brings its own
operation (the outlines are cut, the numbers engraved, the folds of a Fold net scored); to change it, **Cutting file**
in its panel, under its colour.

**Tips.**
- For a cut file, lay the pieces on sheets first with **Lay flat**. See [Fabrication](/manual/nodes/fabrication/).
- The **Data** panel exports numbers: **Save as CSV…**.
