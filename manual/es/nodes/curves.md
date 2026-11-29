---
title: Curvas
description: Líneas, arcos, círculos, catenarias, curvas por puntos o dibujadas a mano, y los nodos que las dividen, cortan, desplazan y rotulan.
---

Las curvas son ejes, bordes, perfiles, recorridos y cables. En el lienzo son verde azulado.

**En una curva, una posición es una fracción o una distancia.** Muchos nodos de aquí preguntan *dónde* en la curva:
una **fracción** va de `0` (el inicio) a `1` (el final), así que `0,5` es el medio; una **distancia** va en metros
desde el inicio, y negativa desde el final.

## Línea

![Línea](/images/manual/nodes/line.png)

**Para qué.** Una viga, un borde, un eje entre dos puntos.

**Cómo.** Conecta un punto a **desde** y otro a **hasta**. Si los puntos son listas, salen muchas líneas.

**Qué hace.**

| Entrada | Qué quiere decir |
|---|---|
| **desde**, **hasta** | los dos extremos: puntos, o listas de puntos (una línea por cada par) |

**Trucos.**
- **Columnas de una losa hasta el suelo:** las esquinas de la losa en **desde**, y las mismas esquinas bajadas (un
  **Mover** con distancia negativa) en **hasta**.

## Línea por dirección

![Línea por dirección](/images/manual/nodes/line-by-direction.png)

**Para qué.** Un mástil, una columna, una perpendicular: una línea que sale de un punto y va hacia algún lado.

**Cómo.** Conecta el punto a **desde**, y dale una **dirección** y un **largo**.

**Qué hace.**

| Entrada | Qué quiere decir |
|---|---|
| **desde** | dónde empieza |
| **dirección** | hacia dónde va; hacia arriba de fábrica (`0 0 1`) |
| **largo** | cuánto mide; negativo, hacia el otro lado |

**Trucos.**
- **Columnas de distintas alturas:** el **largo** sale de un **Atractor** o de una **Serie**, uno por punto.

## Arco

![Arco](/images/manual/nodes/arc.png)

**Para qué.** Un borde curvo, el perfil de una bóveda, una curva que continúa a otra sin quiebre.

**Cómo.** Elige el **modo** y dale lo que pide.

**Qué hace.**

| Modo | Lo que das |
|---|---|
| *tres puntos* | el **inicio**, un punto **medio** por donde pasa, y el **fin** |
| *centro y ángulos* | el **centro**, el **radio**, y los ángulos **desde** y **hasta** (grados; 0° hacia +X, contra reloj) |
| *inicio, dirección y fin* | el **inicio**, la **dirección** en que sale, y el **fin**: continúa una curva sin quiebre |

El **plano** lo acuesta en *planta*, *alzado* o *lateral*.

**Trucos.**
- Para continuar una curva suave, conecta la **Tangente** de su final a **dirección**.
- **El perfil de una bóveda de cañón:** *tres puntos* en *alzado*, con el punto medio a la altura de la clave.

## Catenaria

![Catenaria](/images/manual/nodes/catenary.png)

**Para qué.** La forma exacta de una cadena o un cable colgando entre dos puntos. Invertida, el arco o la bóveda que
trabaja sobre todo a compresión, como hacía Gaudí con sus maquetas colgantes.

**Cómo.** Dale el **inicio**, el **fin** y el **largo** del cable.

**Qué hace.**

| Entrada | Qué quiere decir |
|---|---|
| **inicio**, **fin** | de dónde cuelga el cable |
| **largo** | más largo, cuelga más; más corto que la distancia, queda tenso |
| **largo en** | *metros*, o *veces la distancia* entre los extremos (`1,2`: un quinto más largo), para muchos cables con luces distintas |
| **gravedad** | hacia dónde cuelga; hacia arriba (`0 0 1`) da el arco |

**Trucos.**
- Sus puntos quedan repartidos parejo a lo largo, listos para **Puntos de curva** o para colgantes.
- **Un arco que trabaja a compresión:** **gravedad** `0 0 1`. La misma idea en una superficie es la receta
  [Una bóveda que encuentra su forma](/es/manual/recipes/hanging-vault/).

## Círculo

![Círculo](/images/manual/nodes/circle.png)

**Para qué.** La sección de una columna, una ventana redonda, una elipse, un círculo que toca una curva.

**Cómo.** Escribe el **radio**; queda centrado en el origen, salvo que conectes un **centro**. Para muchos círculos,
conecta muchos centros.

**Qué hace.**

| Entrada | Qué quiere decir |
|---|---|
| **modo** | *centro y radio* o *tangente a una curva* (la toca en un punto sin cruzarla) |
| **centro**, **radio** | el círculo de siempre |
| **radio 2** | vacío: un círculo; con un valor: una elipse |
| **curva**, **en**, **medida**, **lado** | modo tangente: qué curva, dónde (fracción o distancia) y de qué lado |
| **plano** | *planta*, *alzado* o *lateral* |
| **normal** | hacia dónde mira; las normales de una superficie lo acuestan sobre ella |

**Trucos.**
- **Aberturas redondas que crecen hacia un punto:** los centros de una **Retícula**, y el **radio** según un
  **Atractor**.

## Curva por puntos

![Curva por puntos](/images/manual/nodes/curve-through-points.png)

**Para qué.** Para unir puntos en una curva: un perfil, un recorrido, el borde de una cubierta.

**Cómo.** Conecta los **puntos**. Se unen a lo largo de un nivel, el último si dejas **sobre** vacío.

**Qué hace.**

| Entrada | Qué quiere decir |
|---|---|
| **puntos** | los puntos que se unen |
| **sobre** | el nivel de los puntos que se unen; vacío: el último |
| **suave** | sí: una curva suave; no: una polilínea con esquinas |
| **cerrada** | sí: vuelve al primer punto |

**Trucos.**
- Con una retícula de puntos, `fila × columna`, sale una curva por fila o por columna, según **sobre**.

## Curva de transición

![Curva de transición](/images/manual/nodes/transition-curve.png)

**Para qué.** Para unir el final de una curva con el inicio de otra, suave, sin quiebres.

**Cómo.** Conecta la curva de donde sale a **a** y la curva a la que llega a **b**.

**Qué hace.**

| Entrada | Qué quiere decir |
|---|---|
| **a**, **b** | la curva de donde sale y a la que llega |
| **abombado** | `0,1`: casi recta · `1`: muy ancha |
| **unir** | sí: da *a + transición + b* como una sola curva |

**Trucos.**
- **Un sendero que une dos caminos rectos:** dos **Líneas** y una Curva de transición; con **unir**, una sola curva
  para **Desplazar** o para un **Barrido**.

## Curva dibujada

![Curva dibujada](/images/manual/nodes/drawn-curve.png)

**Para qué.** Para dibujar una curva con el ratón, directo en la vista 3D.

**Cómo.** Haz clic en la vista para marcar sus puntos, y después arrástralos.

**Qué hace.**

| Entrada | Qué quiere decir |
|---|---|
| **puntos** | los puntos dibujados en la vista 3D |
| **modo** | *por los puntos*: la curva pasa por ellos · *de control*: la tiran como imanes |
| **grado** | `1`: una polilínea · `3`: suave · hasta `5`: más tensa |
| **cerrada** | sí: una curva cerrada |

**Trucos.**
- Mantén **Mayús** mientras dibujas para alinear el punto con los demás.
- **Una planta libre:** una Curva dibujada cerrada en un **Extruir** con tapas.

## Curva NURBS

![Curva NURBS](/images/manual/nodes/nurbs-curve.png)

**Para qué.** Control total de una curva libre: sus puntos de control la tiran como imanes, con grado, pesos y nudos.

**Cómo.** Conecta unos **puntos**, o dibújalos con **Editar curva**. En modo *pluma*, marca anclas por donde pasa,
con manijas que le dan forma.

**Qué hace.**

| Entrada | Qué quiere decir |
|---|---|
| **modo** | *puntos de control* o *pluma* |
| **puntos**, **trazo** | los puntos de control, o las anclas y manijas de la pluma (dibujados con **Editar curva**) |
| **sobre** | el nivel de los puntos de una curva; vacío: el último |
| **grado** | `1`: la polilínea de los puntos · `2`: arcos · `3`: suave · hasta `7`: más tensa |
| **pesos** | cuánto tira cada punto: `1` es lo normal, más acerca la curva |
| **nudos**, **lista** | cómo se reparte la curva entre los puntos: parejo, por distancia, a medias, o a mano (la **lista**) |
| **cerrada** | sí: una curva cerrada |

**Trucos.**
- Una curva que viene de otro programa trae sus nudos: pégalos en **lista** con **nudos** *a mano*.
- Cuando solo quieres dibujar, **Curva dibujada** es más rápida.

## Puntos de curva

![Puntos de curva](/images/manual/nodes/points-on-curve.png)

**Para qué.** Puntos a lo largo de una curva: postes cada 3 m, 20 divisiones iguales, el medio de un borde.

**Cómo.** Conecta la **curva** y elige el **modo**.

**Qué hace.**

| Modo | Lo que da |
|---|---|
| *partes* | **cantidad** puntos, repartidos parejo a lo largo de la curva |
| *cada* | un punto cada **distancia** metros |
| *fracción* | las **posiciones** como fracciones: `0,5` · `0,25; 0,75` |
| *distancia* | las **posiciones** en metros: `2; -2` (a 2 m de cada extremo) |

El **nivel** le da nombre a la lista nueva (*punto* de fábrica).

**Trucos.**
- Ponle nombre al **nivel** (*poste*, *costilla*), para que los puntos se combinen bien después.

## Tangente

![Tangente](/images/manual/nodes/tangent.png)

**Para qué.** La dirección de una curva en algunos puntos: hacia dónde va, o su perpendicular. Para orientar piezas a
lo largo de un recorrido, o para continuar una curva.

**Cómo.** Conecta la **curva**, elige **qué** (*tangente* o *normal*) y dónde, como en Puntos de curva.

**Qué hace.**

| Entrada | Qué quiere decir |
|---|---|
| **curva** | la curva |
| **qué** | *tangente*: hacia dónde va · *normal*: su perpendicular en el plano de la curva (hacia la izquierda) |
| **modo**, **cantidad**, **distancia**, **posiciones** | dónde, como en Puntos de curva |
| **nivel** | el nombre de la lista nueva (*punto* de fábrica) |

**Trucos.**
- Con **Puntos de curva** en las mismas posiciones, tienes cada punto y su dirección.
- **Piezas a lo largo de un recorrido:** los puntos en **hasta** y las tangentes en **dirección hasta** de un
  **Orientar**.

## Invertir curva

**Para qué.** Para invertir las curvas, que empiecen donde terminaban. Con una **dirección**, todas quedan yendo
hacia el mismo lado: antes de una **Superficie por secciones**, para que no salga torcida.

**Cómo.** Conecta las curvas. Sin dirección las invierte todas; con una, solo las que van en contra.

**Qué hace.**

| Entrada | Qué quiere decir |
|---|---|
| **curva** | las curvas |
| **dirección** | vacía: las invierte todas · un vector: solo las que van en contra (las cerradas: según hacia dónde giran) |

**Trucos.**
- **Secciones de una cubierta dibujadas en cualquier sentido:** un Invertir curva con **dirección** `1 0 0` antes de
  la **Superficie por secciones**.

## Cortar curva

![Cortar curva](/images/manual/nodes/cut-curve.png)

**Para qué.** Para cortar cada curva en pedazos y trabajarlos uno por uno.

**Cómo.** Conecta la curva y elige cómo: *partes* `4` da cuatro pedazos iguales.

**Qué hace.**

| Entrada | Qué quiere decir |
|---|---|
| **curva** | las curvas |
| **modo** | *partes*, *cada*, *fracción*, *distancia*, o *en puntos* (donde caen unos puntos) |
| **cantidad**, **distancia**, **posiciones**, **puntos** | los valores de cada modo (con *cada*, el último pedazo es lo que sobra) |
| **nivel** | el nombre de la lista de pedazos (*tramo* de fábrica) |

**Trucos.**
- **Un muro cortado en sus vanos:** *en puntos*, con los puntos de los vanos sobre su eje.

## Rectángulo redondeado

![Rectángulo redondeado](/images/manual/nodes/rounded-rectangle.png)

**Para qué.** El contorno de un rectángulo con las esquinas redondeadas, en planta: una mesa, una piscina, un terreno.

**Cómo.** Escribe el **ancho**, el **alto** y el **radio** de las esquinas.

**Qué hace.**

| Entrada | Qué quiere decir |
|---|---|
| **ancho**, **alto** | su tamaño |
| **radio** | de las esquinas |
| **origen** | la esquina inferior izquierda |
| **esquina** | *redonda*: un arco · *curva continua*: su curvatura crece de a poco desde el lado, sin el pequeño quiebre del arco (las esquinas de un ícono del teléfono, un «squircle»); empieza un poco más adentro del lado |

**Trucos.**
- **Una losa con las esquinas redondeadas:** el contorno en una **Tapa**, y después **Engrosar**.
- **Una esquina más suave para un mueble o una piscina:** la *curva continua* se ve igual de grande que el arco del
  mismo radio, pero sin la línea donde termina el lado recto.

## Parte de curva

![Parte de curva](/images/manual/nodes/part-of-curve.png)

**Para qué.** El pedazo de una curva entre dos fracciones de su largo: un arco de círculo, un trozo de borde.

**Cómo.** Dale **desde** y **hasta**, de `0` (el inicio) a `1` (el final). En una curva cerrada puede dar la vuelta.

**Qué hace.**

| Entrada | Qué quiere decir |
|---|---|
| **curva** | la curva |
| **desde**, **hasta** | de `0` (el inicio) a `1` (el final); en una curva cerrada puede dar la vuelta |

**Trucos.**
- **Un semicírculo:** un **Círculo** con **desde** `0` y **hasta** `0,5`.

## Flecha

![Flecha](/images/manual/nodes/arrow.png)

**Para qué.** Para ver un vector, una dirección o una fuerza, como una flecha en un punto. También funciona como
línea.

**Cómo.** Conecta el vector, y el punto donde empieza a **desde**.

**Qué hace.**

| Entrada | Qué quiere decir |
|---|---|
| **desde** | dónde empieza la flecha |
| **vector** | la dirección y el tamaño |
| **escala** | para verla más larga o más corta |

**Trucos.**
- **Para revisar hacia dónde miran los paneles:** las **Normales** de los paneles como **vector** y sus **Centros**
  como **desde**.

## Unir cercanos

![Unir cercanos](/images/manual/nodes/join-nearest.png)

**Para qué.** Una red de barras: cada punto unido a sus vecinos más cercanos.

**Cómo.** Conecta los **puntos** y di con cuántos vecinos (**cantidad**) se une cada uno.

**Qué hace.**

| Entrada | Qué quiere decir |
|---|---|
| **puntos** | los puntos |
| **cantidad** | con cuántos vecinos se une cada punto |
| **nivel** | el nombre de la lista nueva (*vecino* de fábrica) |

**Trucos.**
- **Una estructura espacial a partir de puntos sueltos:** **Puntos al azar** en una caja, Unir cercanos `4`, y un
  **Tubo**.

## Desplazar curva

![Desplazar curva](/images/manual/nodes/offset-curve.png)

**Para qué.** El contorno de un muro a partir de su eje, un borde alrededor de una planta, el segundo lado de una
pieza para cortar.

**Cómo.** Conecta una curva plana y escribe la **distancia**.

**Qué hace.**

| Entrada | Qué quiere decir |
|---|---|
| **curva** | una o más curvas planas |
| **distancia** | curva cerrada: hacia afuera (negativa: hacia adentro) · curva abierta: a su izquierda, vista desde arriba (negativa: a su derecha) |
| **esquinas** | en curvas cerradas: *redonda* o *viva* |

**Trucos.**
- **Un muro de 30 cm a partir de su eje:** dos Desplazar, `0,15` y `-0,15`.

## Texto

![Texto](/images/manual/nodes/text.png)

**Para qué.** Un rótulo en cada elemento: el número de un panel, la letra de un tipo de ladrillo, un área. Se ve en
3D y sale en los dibujos y los archivos de corte.

**Cómo.** Conecta **en** (puntos, o los paneles, cuerpos o curvas que quieres rotular) y escribe el **texto**.

**Qué hace.**

| Entrada | Qué quiere decir |
|---|---|
| **en** | dónde van los rótulos: puntos, o los elementos que se rotulan (cada uno en su centro) |
| **texto** | `{n}`: el número de cada elemento · `{floor}`, `{row}`…: su número en ese nivel · `{value}`: el número que da **valor** · `A; B; C`: un texto por elemento · `\|`: una línea nueva |
| **valor**, **decimales** | los números que se escriben con `{value}`, y cuántos decimales |
| **alto** | de las letras mayúsculas |
| **plano** | *planta*, *alzado*, *lateral*, o *sobre la cara* (acostado sobre cada panel) |
| **letra** | *recta* o *redondeada*: letras de un solo trazo, para grabar · *tipografía*: una tipografía instalada, como contornos |
| **tipografía**, **alinear** | qué tipografía, y cómo se alinean las líneas |

**Trucos.**
- `P{n}` escribe `P0, P1, P2…`; `F{piso}-{vano}` escribe `F0-0, F0-1…`; `{value} m2` escribe cada área.

## Curvas de nivel

![Curvas de nivel](/images/manual/nodes/contour.png)

**Para qué.** Corta una superficie o un volumen con planos paralelos cada cierta distancia: las curvas de nivel de
un terreno, las losas de una torre, anillos.

**Cómo.** Conecta la geometría y escribe cada cuánto se corta (**distancia**). Los cortes son horizontales, salvo que
des otra **dirección**.

**Qué hace.**

| Entrada | Qué quiere decir |
|---|---|
| **geometría** | una superficie, un volumen o una malla |
| **distancia** | cada cuánto se corta |
| **dirección** | hacia dónde avanzan los cortes; hacia arriba: cortes horizontales |
| **inicio** | la altura del primer corte; vacío: el punto más bajo |
| **nivel** | el nombre de la lista de cortes (*corte* de fábrica) |

**Trucos.**
- **Las losas de una torre libre:** Curvas de nivel cada `3,5` m, y después una **Tapa** en cada corte.
- **Las curvas de nivel de un terreno**, a partir de una **Superficie por puntos** en modo *nube*.
