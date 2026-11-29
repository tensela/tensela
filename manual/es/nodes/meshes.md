---
title: Mallas
description: Mallas a partir de puntos y caras, de superficies o de triángulos, y los nodos que las leen, unen, suavizan y modelan a mano.
---

Una malla es una superficie hecha de caras planas que comparten sus esquinas: triángulos, cuadriláteros. Es la forma
de construir con vidrio plano, paneles o chapa plegada, y la forma de modelar formas libres por subdivisión. Estos
nodos son cobre en el lienzo.

**Geometría y topología.** En una malla, los **puntos** dicen dónde están las esquinas (su geometría) y las **caras**
dicen cómo se unen (su topología). Mueves un punto y las caras lo siguen; el orden de las esquinas de una cara dice
cuál es su frente.

## Hacer una malla

### Malla de superficie

![Malla de superficie](/images/manual/nodes/mesh-surface.png)

**Para qué.** Una superficie como una sola malla de cuadriláteros que comparten sus esquinas. Sobre una superficie de
revolución o de traslación, los cuadriláteros salen planos: paneles que se pueden construir con vidrio plano.

**Cómo.** Conecta la superficie y escribe cuántas caras a lo ancho (**cantidad u**) y a lo alto (**cantidad v**).

**Qué hace.**

| Entrada | Qué quiere decir |
|---|---|
| **superficie** | una superficie, o un rectángulo |
| **cantidad u**, **cantidad v** | caras a lo ancho y a lo alto |

**Trucos.**
- **¿Se puede vidriar con paños planos?** Revísalo con **Caras de malla** *planitud*: cerca de cero, cada cara es
  plana.
- En una superficie que da toda la vuelta, la costura también se cierra: una sola malla sin rendija.

### Delaunay

![Delaunay](/images/manual/nodes/delaunay.png)

**Para qué.** Unir puntos en triángulos lo más parejos posible, sin triángulos delgados: un terreno a partir de
puntos de levantamiento, una piel de triángulos, pirámides sobre las celdas de un Voronoi.

**Cómo.** Conecta los puntos. Cada grupo de puntos (otro nivel) da sus propios triángulos, todos en una sola malla.

**Qué hace.**

| Entrada | Qué quiere decir |
|---|---|
| **puntos** | los puntos que se unen; con otros niveles, un grupo por cada uno |
| **más** | opcional: un punto que se suma a cada grupo, como el centro levantado de una celda para hacer una pirámide |
| **sobre** | el nivel de los puntos de cada grupo; vacío: el último |
| **plano** | *el que mejor ajusta* (cada grupo sobre el plano que le calza) o *planta* (visto desde arriba, para un terreno) |

**Trucos.**
- **Un terreno a partir de puntos de levantamiento:** **plano** *planta*, así los triángulos se arman como se ven
  desde arriba.
- **Una piel Voronoi:** los **Vértices** de cada celda en **puntos** y su **Centro**, levantado, en **más**.

### Malla

**Para qué.** Una malla escrita a mano, a partir de sus esquinas y sus caras: para entender las mallas, o para armar
una pieza precisa.

**Cómo.** Conecta las esquinas a **puntos** y escribe las **caras** con sus números, contando desde `0`.

**Qué hace.**

| Entrada | Qué quiere decir |
|---|---|
| **puntos** | las esquinas, numeradas desde 0 en orden |
| **caras** | las esquinas de cada cara, `;` entre caras: `0 1 2; 2 1 3` (dos triángulos), `0 1 2 3` (un cuadrilátero) |
| **sobre** | el nivel de las esquinas; vacío: el último (con otros niveles, una malla por cada uno) |

**Trucos.**
- Escribe las esquinas de cada cara contra reloj, vista desde el frente.

### Unir mallas

![Unir mallas](/images/manual/nodes/join-meshes.png)

**Para qué.** Todo lo que tiene caras como una sola malla. Soldadas, las caras que se tocan comparten sus esquinas y
quedan en una sola pieza, que es lo que necesita el suavizado.

**Cómo.** Conecta lo que unes a **a** y **b**; aparece otra entrada cada vez, hasta **h**.

**Qué hace.**

| Entrada | Qué quiere decir |
|---|---|
| **a … h** | mallas, o cualquier cosa con caras: cajas, paneles, marcos, superficies |
| **soldar** | sí: las esquinas que se tocan se vuelven una |
| **caras dobles** | *dejar* o *quitar*: quitarlas deja de un grupo de cajas solo su piel exterior |
| **tolerancia** | las esquinas más cercanas que esto, en metros, se sueldan |

**Trucos.**
- Donde los bordes de dos partes no coinciden esquina con esquina (un nodo en T), no se sueldan. **Aristas de malla**
  con *libres* muestra esas costuras.
- **Una forma libre a partir de cajas:** cajas una al lado de otra, unidas con **caras dobles** *quitar*: la jaula
  para **Suavizar malla**.

## Cambiarla

### Suavizar malla

![Suavizar malla](/images/manual/nodes/smooth-mesh.png)

**Para qué.** Una malla suave a partir de una simple: modela la forma con pocas caras y deja que los niveles la
redondeen. Una mesa, un pabellón, una forma libre.

**Cómo.** Conecta la malla (o cualquier cosa con caras) y escribe cuántos **niveles**: `2` suele alcanzar.

**Qué hace.**

| Entrada | Qué quiere decir |
|---|---|
| **malla** | la malla gruesa |
| **método** | *Catmull-Clark* (cualquier cara; se vuelven cuadriláteros) o *Loop* (triángulos) |
| **niveles** | cuántas veces se subdivide: cada nivel, unas cuatro veces las caras |
| **borde** | *suave*, *fijo* o *esquinas fijas* |

**Trucos.**
- Para una forma de varias partes, **únelas y suéldalas** primero.
- Más de `3` niveles multiplica las caras muy rápido: súbelos solo para la imagen final o la impresión.

### Editar malla

**Para qué.** Dar forma a una malla a mano: en la vista 3D, elige sus esquinas y arrástralas (Alt: hacia arriba o
abajo). Solo se guardan las movidas, así que si la malla que entra cambia, las ediciones se mantienen.

**Cómo.** Conecta la malla, y en la vista 3D haz clic en sus esquinas y arrástralas.

**Qué hace.**

| Entrada | Qué quiere decir |
|---|---|
| **malla** | la jaula que se modela a mano |
| **movimientos** | las esquinas movidas, que guarda el nodo; se cambian en la vista 3D, no escribiéndolas |

**Trucos.**
- **Editar malla** seguido de **Suavizar malla** es la forma de modelar una forma libre: una jaula gruesa movida a
  mano, y los niveles la redondean.

### Triangular

![Triangular](/images/manual/nodes/triangulate.png)

**Para qué.** Cada cara como triángulos: cada cuadrilátero partido por una diagonal. Los triángulos siempre son
planos.

**Cómo.** Conecta la malla (o una caja, una superficie). Cada cuadrilátero se parte por su diagonal más corta.

**Qué hace.**

| Entrada | Qué quiere decir |
|---|---|
| **malla** | una malla, o cualquier cosa con caras |
| **diagonal** | la *más corta*, o siempre la *primera* (0-2) o la *segunda* (1-3) |

**Trucos.**
- **Una piel de vidrio plano a partir de una superficie alabeada:** los triángulos siempre son planos, así que cada
  paño se corta de una plancha.

### Voltear caras

**Para qué.** Voltear caras, que el frente pase a ser el dorso: para que todas las caras de una malla miren hacia
el mismo lado.

**Cómo.** Conecta la malla. Sin **cuáles** voltea todas las caras; con números, solo esas.

**Qué hace.**

| Entrada | Qué quiere decir |
|---|---|
| **malla** | una malla, o cualquier cosa con caras |
| **cuáles** | las caras que se voltean (`1` · `0 3`); vacío: todas |

**Trucos.**
- **Caras de malla** *orientación* dice qué caras están volteadas (−1): esos son los números para **cuáles**.

## Leerla

### Caras de malla

![Caras de malla](/images/manual/nodes/mesh-faces.png)

**Para qué.** Leer cada cara de una malla: su contorno, su centro, su normal, cuántos lados tiene, si mira hacia el
mismo lado que sus vecinas, o qué tan plana es.

**Cómo.** Conecta la malla y elige **qué** leer.

**Qué hace.**

| Entrada | Qué quiere decir |
|---|---|
| **malla** | una malla, o cualquier cosa con caras |
| **qué** | *contornos*, *centros*, *normales*, *lados*, *orientación* (+1 como sus vecinas, −1 volteada) o *planitud* (en metros) |
| **nivel** | el nombre de la lista nueva (*cara* de fábrica) |

**Trucos.**
- **Para numerar los paneles:** los *centros* van a **en** de un **Texto** con `{n}`: cada panel con su número,
  también en los dibujos.

### Aristas de malla

![Aristas de malla](/images/manual/nodes/mesh-edges.png)

**Para qué.** Las aristas de una malla como líneas: su borde, o las barras de una estructura a lo largo de sus
aristas.

**Cómo.** Conecta la malla y elige **cuáles**: *libres* da su borde.

**Qué hace.**

| Entrada | Qué quiere decir |
|---|---|
| **malla** | una malla, o cualquier cosa con caras |
| **cuáles** | *libres* (de una sola cara: el borde, o una costura que no se soldó), *interiores* (compartidas) o *todos* |
| **nivel** | el nombre de la lista nueva (*arista* de fábrica) |

**Trucos.**
- **Una gridshell a partir de una malla:** con *todos*, cada arista en un **Tubo**, o en **Análisis de barras**.
