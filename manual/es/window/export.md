---
title: Exportar
description: Imágenes, dibujos, archivos 3D, impresión 3D, archivos de corte, y llevar el modelo a otro programa.
---

Lo que se exporta es lo que se ve: los nodos con su **ojo** encendido.

| Archivo → Exportar | Para | Teclas |
|---|---|---|
| **Imagen (PNG)** | una imagen de la vista 3D, del tamaño que elijas | Ctrl + Mayús + E |
| **Croquis a mano alzada (PNG, SVG, PDF)** | la vista como un croquis a mano (mira Croquis) | Ctrl + K |
| **DXF (3D o 2D)** | dibujos y modelos para programas CAD | Ctrl + Mayús + D |
| **OBJ** | 3D para cualquier programa: render, BIM, otros modeladores | Ctrl + E |
| **Impresión 3D (STL)**, **Impresión 3D (3MF)** | el laminador de la impresora, en milímetros; revisa antes cada pieza | |
| **Archivo de corte (DXF o SVG)** | el láser o la fresadora: un archivo por plancha, cada operación en su capa y su color (abajo) | |
| **Blender (.blend)** | una escena de Blender | Ctrl + Mayús + B |
| **IngeTrazo (.igz)** | un modelo de IngeTrazo | Ctrl + Mayús + I |

**Archivo → Abrir en** manda el modelo directo a Blender (Ctrl + B) o a IngeTrazo (Ctrl + I), si están instalados.

## El archivo de corte

Cada operación va en su propia capa, con su color: el programa de la máquina le da a cada color su potencia y su
velocidad.

| Capa | Color | Para |
|---|---|---|
| **cut** | rojo | cortar de lado a lado: los contornos de las piezas |
| **engrave** | azul | números y dibujos en la superficie |
| **score** | verde | marcar: una línea apretada o cortada en parte, para plegar cartulina o cartón |
| **v-groove** | magenta | una ranura en V por detrás, para plegar cartón pluma o paneles de aluminio compuesto |
| **mountain**, **valley** | verde oscuro de trazo y punto, verde de trazos | los pliegues en monte y en valle de un origami o una maqueta de papel, como se dibujan en origami |

Primero van las marcas y al final los cortes, de adentro hacia afuera: una pieza ya suelta se puede mover. Cada nodo
trae su operación (los contornos se cortan, los números se graban, los pliegues de una Red para plegar se marcan);
para cambiarla, **Archivo de corte** en su panel, debajo de su color.

**Trucos.**
- Para un archivo de corte, acuesta antes las piezas en planchas con **Acostar en planchas**. Mira
  [Fabricación](/es/manual/nodes/fabrication/).
- El panel **Datos** exporta números: **Guardar como CSV…**.
