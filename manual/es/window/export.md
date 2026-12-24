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
| **IFC (BIM)** | los programas de modelos de edificios: cada elemento como losa, muro, columna…, con su nivel (abajo) | |
| **OBJ** | 3D para cualquier programa: render, BIM, otros modeladores | Ctrl + E |
| **Impresión 3D (STL)**, **Impresión 3D (3MF)** | el laminador de la impresora, en milímetros; revisa antes cada pieza | |
| **Archivo de corte (DXF o SVG)** | el láser o la fresadora: un archivo por plancha, cada operación en su capa y su color (abajo) | |
| **Plantilla para el arte (SVG o PNG)** | el cuerpo desplegado a tamaño real, para dibujar encima (abajo) | |
| **Blender (.blend)** | una escena de Blender | Ctrl + Mayús + B |
| **IngeTrazo (.igz)** | un modelo de IngeTrazo | Ctrl + Mayús + I |

**Archivo → Abrir en** manda el modelo directo a Blender (Ctrl + B) o a IngeTrazo (Ctrl + I), si están instalados.

## La imagen de las caras

**Para qué.** Para renderizar en otro programa lo que armaste con **Imagen sobre las caras**, sin volver a acomodar nada.

**Cómo.** Archivo → Exportar → **Blender (.blend)** u **OBJ**. La imagen va siempre, aunque **Imágenes** esté apagado en
la vista.

**Qué hace.**

| Archivo | Cómo va la imagen |
|---|---|
| **Blender (.blend)** | guardada dentro del archivo: es un solo archivo, y se abre mostrando la imagen |
| **OBJ** | en dos archivos al lado: los materiales (`.mtl`) y una copia de cada imagen, con el nombre del OBJ delante |

Va la imagen original, con todo su detalle. Las caras sin imagen llevan el color de la pieza. DXF, IFC, la impresión 3D
y el archivo de corte llevan solo la forma.

**Trucos.**

- **Manda juntos los archivos del OBJ**: si falta el `.mtl` o la imagen, llega solo la forma.
- **Colores más fieles en Blender:** en las propiedades de render, Color Management → View → **Standard**.
- En algunos programas, los colores lisos de un OBJ se ven más claros. En el `.blend` salen iguales.

## IFC: a los programas de modelos de edificios

**Para qué.** Para llevar un diseño a Revit, ArchiCAD, FreeCAD, Bonsai (Blender), Allplan o cualquier programa que lea
IFC, la norma abierta de los modelos de edificios, como partes de un edificio y no como una malla suelta: los pisos de
una torre llegan como losas, los quiebrasoles de una fachada como miembros, cada uno con su nombre, su nivel y su color.

**Cómo.** Archivo → Exportar → **IFC (BIM)**. Va cada nodo visible; qué es cada uno, en su panel: la fila **IFC**.
Desde una terminal: `tensela proyecto.tela --ifc modelo.ifc`.

**Qué hace.**

- **Cada elemento de una lista es un elemento** del edificio, con el nombre de su nodo y su lugar: `slabs floor 7`,
  `frames row 3 column 5`.
- **Su clase**, la que propone Tensela o la que elijas en el panel: una losa, un muro, una cubierta, una columna, una
  viga, un miembro (quiebrasoles, montantes, costillas), una placa (paneles), un revestimiento, una baranda, o genérico.
  Tensela propone por el tipo de nodo y la forma de sus elementos (fino y acostado, una losa; esbelto y parado, una
  columna; una bóveda colgante, una cubierta); lo que no sabe queda genérico. **Se deja afuera** saca a un nodo del
  archivo (las sombras de un estudio de sol quedan afuera solas).
- **Los niveles**: si una lista tiene un nivel llamado *piso* (o *nivel*, *planta*, *floor*, *level*), cada piso es un
  nivel del edificio a la altura de su punto más bajo, con sus elementos adentro. Lo demás va en *Level 0*.
- **El color** de cada nodo en la vista 3D, y su transparencia.
- **Propiedades «Tensela»** en cada elemento: su nodo, el tipo de nodo y su lugar en la lista, para volver a
  encontrarlo.
- **Sus cantidades**, con los nombres de la norma (`Qto_SlabBaseQuantities`, `Qto_WallBaseQuantities`…), que los
  programas BIM listan y suman para un cómputo:

  | Clase | Cantidades |
  |---|---|
  | Losa | espesor, largo y ancho en planta, perímetro, área, volumen |
  | Muro | largo, espesor, alto, área en planta, área de una cara, volumen |
  | Cubierta | área, área en planta |
  | Columna, viga, miembro | largo, área de la sección, superficie exterior, volumen |
  | Placa, revestimiento | espesor, perímetro, área, volumen |
  | Baranda | largo |
  | Genérico | superficie, volumen |

  Se miden sobre la forma tal como es, con sus huecos (cantidades netas), con el mismo volumen y área que los nodos
  **Volumen** y **Área**. El volumen, solo cuando el elemento es un cuerpo cerrado: una superficie sin espesor lleva su
  área.
- **El terreno**: si el proyecto tiene un **Sol**, el terreno del archivo queda en su latitud y longitud.
- Las curvas (ejes, contornos) van como anotaciones; los puntos sueltos no van.

El archivo es IFC4, en metros, y lo escribe Tensela misma: no se instala nada más para eso. Sus pruebas abren cada
archivo con IfcOpenShell y lo revisan contra la norma.

**Trucos.**

- Llama *piso* al nivel de los pisos de tu torre en su Serie: así cada piso es un nivel en Revit o ArchiCAD.
- **El hormigón de las losas, de una vez:** en el programa BIM, una planilla de las losas con su *NetVolume* suma los
  metros cúbicos de toda la torre.
- Lo que llega es la forma de cada elemento con su clase: en el otro programa una losa es una losa que se elige, se
  mide, entra en las planillas y recibe un material, pero no una a la que se le edita el espesor ahí (como con las otras
  herramientas de diseño paramétrico). El cambio se hace en Tensela, y se vuelve a exportar el IFC.

## La plantilla para el arte

**Para qué.** Diseñar lo que va impreso en una pieza que se arma: un mostrador de feria, una caja, un exhibidor. La
dibujas plana y la ves puesta antes de mandarla a imprimir.

**Cómo.**

1. Deja a la vista el cuerpo (una caja, un prisma, un mostrador) y elige Archivo → Exportar → **Plantilla para el arte**.
2. Abre el SVG en tu programa de dibujo y dibuja en la capa **Arte**.
3. Apaga las otras capas y guarda **la página entera** como PNG o JPG, sin recortarla.
4. En Tensela, conecta el cuerpo a **Imagen sobre las caras**, elige esa imagen y pon **reparto** en *sobre su red plana*.

**Qué hace.** Una página en milímetros, a tamaño real, con cada cosa en su capa: **Arte** (vacía), **Nombres de las
caras**, **Pliegues** y **Corte**. El nombre de cada cara está girado como se lee con la pieza armada: así sabes hacia
dónde es arriba. Como **PNG**, sale una imagen con la plantilla dibujada.

**Trucos.**

- **Para probar antes de dibujar**, exporta el PNG y cárgalo tal cual: cada cara muestra su nombre.
- **Cada vez que guardas la imagen** desde el programa de dibujo, vuelve a la ventana de Tensela: la lee de nuevo sola.
- **Haz la plantilla cuando las medidas estén decididas.** Si cambian, la red cambia y el arte ya no calza.
- **Varias piezas iguales** comparten una plantilla. Las de una misma lista que son distintas salen juntas en una página.
- Con una **Caja de cartón** de la extensión Packaging sirve también su **Troquel para la imprenta**: es la misma página.
- Una imagen de 3000 a 4000 píxeles en el lado largo alcanza para verla y renderizarla.
- El cuerpo tiene que ser cerrado y de caras planas. Para una superficie curva, usa *siguiendo la superficie*.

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
