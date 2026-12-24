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
| **IFC (BIM)** | the programs of building models: each element as a slab, a wall, a column…, with its storey (below) | |
| **OBJ** | 3D for any program: renderers, BIM, other modellers | Ctrl + E |
| **3D print (STL)**, **3D print (3MF)** | the printer's slicer, in millimetres; it checks each piece first | |
| **Cutting file (DXF or SVG)** | the laser or the router: one file per sheet, each operation on its own layer and colour (below) | |
| **Template for the art (SVG or PNG)** | the body opened flat at its real size, to draw on it (below) | |
| **Blender (.blend)** | a Blender scene | Ctrl + Shift + B |
| **IngeTrazo (.igz)** | an IngeTrazo model | Ctrl + Shift + I |

**File → Open in** sends the model straight to Blender (Ctrl + B) or IngeTrazo (Ctrl + I), if they are installed.

## The image of the faces

**What for.** To render in another program what you made with **Image on faces**, without placing anything again.

**How.** File → Export → **Blender (.blend)** or **OBJ**. The image always goes, even with **Images** off in the view.

**What it does.**

| File | How the image goes |
|---|---|
| **Blender (.blend)** | kept inside the file: it is a single file, and it opens showing the image |
| **OBJ** | in two files beside it: the materials (`.mtl`) and a copy of each image, with the name of the OBJ in front |

The original image goes, with all its detail. The faces without image have the colour of the piece. DXF, IFC, 3D
printing and the cutting file carry only the form.

**Tips.**

- **Send the files of the OBJ together**: without the `.mtl` or the image, only the form arrives.
- **Truer colours in Blender:** in the render properties, Color Management → View → **Standard**.
- In some programs the plain colours of an OBJ look lighter. In the `.blend` they are the same.

## IFC: to the programs of building models

**What for.** To take a design to Revit, ArchiCAD, FreeCAD, Bonsai (Blender), Allplan or any program that reads IFC,
the open standard of building models, as parts of a building and not as a loose mesh: the floors of a tower arrive as
slabs, the fins of a façade as members, each with its name, its storey and its colour.

**How.** File → Export → **IFC (BIM)**. Each visible node goes in; what each one is, in its panel: the row **IFC**.
From a terminal: `tensela project.tela --ifc model.ifc`.

**What it does.**

- **Each element of a list is one element** of the building, named after its node and its place: `slabs floor 7`,
  `frames row 3 column 5`.
- **Its class**, the one Tensela proposes or the one chosen in the panel: a slab, a wall, a roof, a column, a beam, a
  member (fins, mullions, ribs), a plate (panels), a covering, a railing, or generic. Tensela proposes by the kind of
  node and the shape of its elements (thin and lying, a slab; slender and standing, a column; a hanging vault, a roof);
  what it cannot tell stays generic. **Left out** keeps a node out of the file (the shadows of a sun study are left out
  by themselves).
- **The storeys**: if a list has a level called *floor* (or *storey*, *level*, *piso*, *nivel*), each floor is a
  storey of the building at the height of its lowest point, with its elements in it. The rest go in *Level 0*.
- **The colour** of each node in the 3D view, and its transparency.
- **Properties «Tensela»** on each element: its node, the kind of node and its place in the list, to find it again.
- **Its quantities**, with the names of the standard (`Qto_SlabBaseQuantities`, `Qto_WallBaseQuantities`…), which BIM
  programs list and add up for a take-off:

  | Class | Quantities |
  |---|---|
  | Slab | thickness, length and width in plan, perimeter, area, volume |
  | Wall | length, thickness, height, area in plan, area of one face, volume |
  | Roof | area, area in plan |
  | Column, beam, member | length, area of the section, outer surface, volume |
  | Plate, covering | thickness, perimeter, area, volume |
  | Railing | length |
  | Generic | surface, volume |

  They are measured on the shape as it is, with its holes (net quantities), with the same volume and area as the
  nodes **Volume** and **Area**. The volume only when the element is a closed body: a surface without thickness has its
  area.
- **The site**: if the project has a **Sun**, the site of the file is at its latitude and longitude.
- Curves (axes, outlines) go as annotations; loose points do not go.

The file is IFC4, in metres, and Tensela writes it itself: nothing else is installed for it. Its tests open every file
with IfcOpenShell and check it against the standard.

**Tips.**

- Name the level of the floors of your tower *floor* in its Series: then each floor is a storey in Revit or ArchiCAD.
- **The concrete of the slabs, at once:** in the BIM program, a schedule of the slabs with their *NetVolume* adds up
  the cubic metres of the whole tower.
- What arrives is the shape of each element with its class: in the other program a slab is a slab you can select,
  measure, schedule and give a material, but not one whose thickness is edited there (as with the other parametric
  design tools). The change is made in Tensela, and the IFC exported again.

## The template for the art

**What for.** To design what is printed on a piece that is put together: a fair counter, a box, a display. You draw it
flat and see it in place before sending it to print.

**How.**

1. Leave the body in view (a box, a prism, a counter) and choose File → Export → **Template for the art**.
2. Open the SVG in your drawing program and draw on the **Art** layer.
3. Turn the other layers off and save **the whole page** as PNG or JPG, without cropping it.
4. In Tensela, connect the body to **Image on faces**, choose that image and set **share** to *on its flat net*.

**What it does.** A page in millimetres, at its real size, with each thing on its layer: **Art** (empty), **Names of the
faces**, **Folds** and **Cut**. The name of each face is turned the way it reads once the piece is put together: so you
know which way is up. As a **PNG**, it gives an image with the template drawn.

**Tips.**

- **To try it before drawing**, export the PNG and load it as it is: each face shows its name.
- **Every time you save the image** from the drawing program, go back to the window of Tensela: it reads it again on its own.
- **Make the template once the measures are decided.** If they change, the net changes and the art no longer fits.
- **Several equal pieces** share one template. The different ones in the same list come together on one page.
- With a **Carton** of the Packaging extension its **Dieline for the printer** works too: it is the same page.
- An image of 3000 to 4000 pixels on its long side is enough to see it and render it.
- The body has to be closed, with flat faces. For a curved surface, use *along the surface*.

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
