---
title: Dividir
description: Retícula, Dividir, Voronoi, Centro, Caras, Vértices, Aristas, y los nodos que eligen, parten, reordenan y unen listas.
---

Dividir es donde una cosa se vuelve muchas: una fachada en paneles, una caja en sus caras, una lista en grupos. Estos
nodos son ocre en el lienzo.

## Retícula

![Retícula](/images/manual/nodes/grid.png)

**Para qué.** Para dividir un rectángulo o una superficie curva en paneles: filas y columnas, rombos, hexágonos o
triángulos.

**Cómo.** Conecta el **rectángulo** (o una superficie) y di cómo dividirlo: por número (**columnas**, **filas**) o
por medida (**ancho celda**, **alto celda**).

**Qué hace.**

| Entrada | Qué quiere decir |
|---|---|
| **rectángulo** | un rectángulo, o una superficie curva |
| **columnas**, **filas** | cuántas, o los cortes como fracciones (`0; 0,2; 0,5; 1`: disparejos) |
| **ancho celda**, **alto celda** | la medida de cada celda, en vez de cuántas |
| **nivel filas**, **nivel columnas** | los nombres de las dos listas (*fila* y *columna* de fábrica) |
| **forma** | *cuadrados*, *rombos*, *hexágonos* (un panal), *triángulos*, o *remates de rombos* (los triángulos que completan el borde) |
| **paneles** | sobre una superficie curva: *planos* (cuatro esquinas) o *curvos* (siguen la superficie) |

**Trucos.**
- Los cortes disparejos pueden venir de otro nodo: una **Fórmula** da celdas que crecen.
- El cable dice `fila 12 × columna 20 = 240`: todo lo que viene después de la Retícula trabaja con todos los paneles
  a la vez.

## Dividir

![Dividir](/images/manual/nodes/divide.png)

**Para qué.** Para dividir un rectángulo en partes en una sola dirección: vanos a lo ancho de una fachada, franjas de
un piso.

**Cómo.** Conecta el **rectángulo** y escribe cuántas **partes**, o la **medida** de cada una. Corta a lo ancho; para
franjas horizontales, elige **dirección** *alto*.

**Qué hace.**

| Entrada | Qué quiere decir |
|---|---|
| **rectángulo** | lo que se divide |
| **partes** o **medida** | cuántas partes, o la medida de cada una |
| **dirección** | a lo *ancho* o a lo *alto* |
| **nivel** | el nombre de la lista nueva (*parte* de fábrica) |

**Trucos.**
- **Ponle al nivel el nombre de lo que es** (*vano*, *franja*): los cables y los nodos que siguen se leen mejor.
- **Vanos, y después pisos:** un Dividir a lo *ancho* y después otro a lo *alto* sobre sus partes da lo mismo que una
  Retícula, pero con cada nivel con el nombre que quieras.

## Voronoi

![Voronoi](/images/manual/nodes/voronoi.png)

**Para qué.** Celdas alrededor de semillas: cada semilla se queda con la parte del plano más cerca de ella que de
cualquier otra. Pieles orgánicas, pavimentos, perforaciones, la planta de un parque.

**Cómo.** Conecta las semillas a **puntos**: **Puntos al azar** en un rectángulo es el comienzo más rápido. Conecta
una curva cerrada a **borde** para que las celdas queden dentro de ella.

**Qué hace.**

| Entrada | Qué quiere decir |
|---|---|
| **puntos** | las semillas |
| **borde** | una curva cerrada que contiene las celdas; vacío: un rectángulo un poco más grande que las semillas |
| **radio** | ninguna celda pasa de esta distancia a su semilla: se redondean y dejan huecos |
| **nivel** | el nombre de la lista de celdas (*celda* de fábrica) |

**Trucos.**
- Semillas de **Puntos al azar** dan un aspecto natural; cambia la semilla hasta que te guste.
- Con **Vértices**, **Centro** y **Delaunay**, una pirámide en cada celda: una piel Voronoi.

## Voronoi 3D

![Voronoi 3D](/images/manual/nodes/voronoi-3d.png)

**Para qué.** Lo mismo en un volumen: cada punto se queda con el espacio más cerca de él. Cada celda es un poliedro.

**Cómo.** Conecta las semillas a **puntos** y el volumen que se divide a **región** (una **Caja**, un **Prisma**).

**Qué hace.**

| Entrada | Qué quiere decir |
|---|---|
| **puntos**, **región** | las semillas, y el volumen que se divide |
| **nivel**, **nivel caras** | los nombres de las celdas y de las caras de cada celda (*celda* y *cara* de fábrica) |

**Trucos.**
- **Un bloque de habitaciones de distintos tamaños:** semillas más juntas donde quieres habitaciones chicas, más
  separadas donde las quieres grandes.
- **Las celdas un poco separadas**, para ver cada una: **Escálalas** por `0,9`, cada una sobre su propio centro.

## Centro

![Centro](/images/manual/nodes/centre.png)

**Para qué.** El centro de cada elemento: dónde poner un quiebrasol, una lámpara, un rótulo, una columna.

**Cómo.** Conecta los elementos: los paneles de una **Retícula**, las celdas de un **Voronoi**, los pisos de una
torre. Da un punto por elemento.

**Qué hace.**

| Entrada | Qué quiere decir |
|---|---|
| **geometría** | los elementos |

**Trucos.**
- **Una pieza en el medio de cada panel:** el Centro en **en** de un **Colocar**.
- **Un atractor que trabaja sobre paneles:** un **Atractor** mide desde el centro de cada panel cuando recibe
  paneles; con un Centro, eliges tú los puntos.

## Caras

![Caras](/images/manual/nodes/faces.png)

**Para qué.** Las caras de un prisma o una caja, por su nombre, como rectángulos: para poner paneles en la fachada
sur, o paneles solares en el techo.

**Cómo.** Conecta un **Prisma** o una **Caja** a **volumen** y elige **cuáles**: *fachadas* da las cuatro, *techo* la
de arriba.

**Qué hace.**

| Entrada | Qué quiere decir |
|---|---|
| **volumen** | un Prisma o una Caja |
| **cuáles** | *sur*, *este*, *norte*, *oeste*, *techo*, *base*, *sur, este* (las dos), *fachadas* (las cuatro) o *todas* |
| **nivel** | el nombre de la lista nueva (*cara* de fábrica) |

**Trucos.**
- **Cada fachada con su propio tratamiento:** un Caras por orientación, cada uno en su propia **Retícula**.
- Las caras salen como rectángulos que miran hacia afuera: una **Retícula** las divide, y un **Engrosar** con espesor
  positivo crece hacia afuera.

## Vértices

![Vértices](/images/manual/nodes/vertices.png)

**Para qué.** Las esquinas de cada elemento, como puntos: las 8 esquinas de una caja, las esquinas de cada panel.

**Cómo.** Conecta los elementos. Da sus esquinas en una lista nueva, llamada *vértice*.

**Qué hace.**

| Entrada | Qué quiere decir |
|---|---|
| **geometría** | los elementos |
| **nivel** | el nombre de la lista nueva (*vértice* de fábrica) |

**Trucos.**
- **Una columna en cada esquina de una losa:** los Vértices de la losa en **en** de un **Colocar** con la columna.
- **Encajar módulo** en una celda torcida: los 8 Vértices de una **Caja envolvente**, algunos movidos uno por uno.

## Aristas

![Aristas](/images/manual/nodes/edges.png)

**Para qué.** Las aristas de cada elemento, como líneas: las 12 aristas de una caja, el marco de cada panel.

**Cómo.** Conecta los elementos. Da sus aristas como líneas en una lista nueva, llamada *arista*.

**Qué hace.**

| Entrada | Qué quiere decir |
|---|---|
| **geometría** | los elementos |
| **nivel** | el nombre de la lista nueva (*arista* de fábrica) |

**Trucos.**
- **Una estructura a partir de una forma:** las Aristas en un **Tubo** dan una barra en cada arista.
- **Para medir los marcos** de una fachada, saca el **Largo** de las aristas de cada panel.

## Elegir

![Elegir](/images/manual/nodes/pick.png)

**Para qué.** Para tomar elementos de una lista por su número, contando desde `0`: la fila 4, el último piso, los
puntos 1, 5 y 3, del 2 al 5.

**Cómo.** Conecta la lista a **dato** y escribe la **posición**: `0` es el primero, `último` el último. Si la lista
tiene varios niveles, di cuál en **nivel**.

**Qué hace.**

| Entrada | Qué quiere decir |
|---|---|
| **dato** | la lista |
| **nivel** | cuál nivel; vacío: el único |
| **posición** | `4` · `último` · `-1` (el último) · `1; 5; 3` · `2-5` (del 2 al 5) |

**Trucos.**
- **La planta baja y el techo:** Elegir del nivel *piso* en `0` y en `último`.
- **Un panel sí y uno no:** las posiciones salen de una **Serie** con paso `2`.

## Partir

![Partir](/images/manual/nodes/split.png)

**Para qué.** Para partir los elementos de una lista en grupos: paneles de a cuatro, una fachada en tres partes.

**Cómo.** Conecta la lista a **dato**, elige el **modo** y escribe la **cantidad**: *grupos de* `4` arma grupos de a
cuatro; *en partes* `3` arma tres grupos.

**Qué hace.**

| Entrada | Qué quiere decir |
|---|---|
| **dato**, **nivel** | la lista y cuál nivel |
| **modo** | *grupos de*: de a tantos · *en partes*: en tantos grupos iguales |
| **cantidad** | cuántos por grupo, o cuántos grupos |
| **nivel nuevo** | el nombre de los grupos (*grupo* de fábrica): *tramo*, *módulo*, *piso* |

**Trucos.**
- Para partir en dos en un punto, usa **Elegir** con dos rangos: `0-3` y `4-último`.
- **Unir niveles** lo deshace: los grupos vuelven a una sola lista, en orden.

## Reordenar

**Para qué.** Para cambiar el orden de una lista: al revés, corrida unos lugares, o de menor a mayor según un valor.

**Cómo.** Conecta la lista a **dato** y elige el **modo**. Sobre una sola curva sin nivel, *invertir* da vuelta su
sentido.

**Qué hace.**

| Entrada | Qué quiere decir |
|---|---|
| **dato**, **nivel** | la lista y cuál nivel; vacío sobre una curva: da vuelta su sentido |
| **modo** | *invertir*, *desplazar* u *ordenar* |
| **cantidad** | cuántos lugares desplazar (negativo, para el otro lado) |
| **dar la vuelta** | sí: lo que sale por una punta vuelve por la otra · no: se pierde |
| **clave** | el número por el que se ordena (una distancia, una altura); vacío: los valores mismos |

**Trucos.**
- **Desplaza** en uno, y compara cada piso con el de arriba: el *vecino*.
- **Los paneles del más cercano al más lejano de un punto:** *ordenar* con la **Distancia** al punto como **clave**.

## Unir niveles

**Para qué.** Para unir dos niveles en uno, en orden: *triángulo 4 × vértice 3* se vuelve *vértice 12*. Para dibujar
una sola curva por todos los puntos, o numerarlos en fila.

**Cómo.** Conecta la lista a **dato**. Con dos niveles, deja **primero** y **segundo** vacíos: los une.

**Qué hace.**

| Entrada | Qué quiere decir |
|---|---|
| **dato** | la lista |
| **primero** | el nivel de afuera; vacío: el primero |
| **segundo** | el nivel que va adentro; vacío: el último |
| **nivel nuevo** | el nombre del nivel unido; vacío: el del segundo |

**Trucos.**
- **Partir** en grupos lo deshace.
- **Una curva por los puntos de todos los pisos:** Unir niveles, y después **Curva por puntos**.
