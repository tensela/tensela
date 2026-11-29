---
title: Medir
description: Distancias, atractores, remapeos, áreas, largos y volúmenes, y las condiciones que hacen cada pieza distinta.
---

Medir es donde un diseño empieza a responder: a qué distancia está cada panel de un punto, qué tan grande es cada
celda, qué piezas pasan una regla. Estos nodos son violeta en el lienzo, y la mayoría da **números**, uno por
elemento, que conectas a un tamaño, un ángulo o una distancia. Mira [Condiciones y atractores](/es/manual/key-ideas/conditions-and-attractors/).

**Para ver esos números sobre el modelo**, pinta la geometría según un valor en su panel (**Color → según un
valor**): así se hicieron las imágenes de esta página.

## Cercanía

### Atractor

![Atractor](/images/manual/nodes/attractor.png)

**Para qué.** Un valor por elemento según lo cerca que esté de unos puntos o curvas: quiebrasoles que se abren cerca
de una entrada, paneles que se achican hacia una esquina, perforaciones que crecen a lo largo de un camino.

**Cómo.** Conecta lo que lo siente a **dónde** (los paneles de una **Retícula**, unos puntos) y un **Punto** a
**atractores**. Escribe el **alcance** en metros, y los valores **cerca** y **lejos**.

**Qué hace.**

| Entrada | Qué quiere decir |
|---|---|
| **dónde** | los puntos que lo sienten, o una geometría (cada elemento por su centro) |
| **atractores**, **más** | uno o más puntos o curvas; *más* para mezclar puntos y curvas |
| **alcance** | hasta dónde llega el efecto, en metros; vacío: hasta el más lejano |
| **cerca**, **lejos** | el valor junto al atractor, y en el alcance o más allá |
| **varios** | manda *el más cercano*, o sus efectos *se suman* |
| **curva** | *lineal*, *suave*, *acelera* o *frena* |

**Trucos.**
- Conecta lo que da al **giro** de un Colocar, al **factor** de un Escalar o a la **distancia** de un Mover.
- **Cerca y lejos al revés** (cerca `0`, lejos `1`) y el efecto crece al alejarse del punto.

### Distancia

![Distancia](/images/manual/nodes/distance.png)

**Para qué.** La distancia entre puntos, en metros: cada panel a un punto, cada columna a la siguiente.

**Cómo.** Conecta puntos a **a** y **b**. Con listas de nombres distintos, todos con todos.

**Qué hace.**

| Entrada | Qué quiere decir |
|---|---|
| **a**, **b** | los puntos; una lista contra un punto da una distancia por punto |

**Trucos.**
- Para medir paneles o celdas, conecta su **Centro**.
- **Un Remapear** después de una Distancia convierte metros en lo que necesitas: un ángulo, un tamaño, una abertura.

### Punto más cercano

![Punto más cercano](/images/manual/nodes/closest-point.png)

**Para qué.** El punto de una curva más cercano a cada punto: para unirlos con líneas, orientar algo hacia la curva,
o saber dónde cae a lo largo de ella.

**Cómo.** Conecta los puntos (o una geometría) y la **curva**, y elige qué **da**.

**Qué hace.**

| Entrada | Qué quiere decir |
|---|---|
| **puntos** | los puntos, o una geometría (cada elemento por su centro) |
| **curva** | la curva donde se busca |
| **da** | el *punto* en la curva, su *fracción* a lo largo (0 al principio, 1 al final), o la *distancia* |

**Trucos.**
- **Senderos de cada casa a una calle:** una **Línea** de cada casa a su punto más cercano en la calle.

## De un rango a otro

### Remapear

![Remapear](/images/manual/nodes/remap.png)

**Para qué.** Llevar un valor de un rango a otro: distancias de 0 a 12 m a ángulos de 90° a 0°.

**Cómo.** Conecta los números a **valor** y escribe adónde van: **hacia min** y **hacia max**. Sin rango de origen,
toma el menor y el mayor de los números.

**Qué hace.**

| Entrada | Qué quiere decir |
|---|---|
| **valor** | los números que se remapean |
| **desde min**, **desde max** | el rango de origen; vacío: el menor y el mayor de los datos |
| **hacia min**, **hacia max** | el rango al que van |
| **curva** | *lineal*, *suave*, *acelera* o *frena* |
| **limitar** | sí: lo que pasa del rango de origen se queda en el extremo |

**Trucos.**
- **Hacia min** mayor que **hacia max** lo invierte: lo cercano da el valor grande.
- Cuando quieres dibujar cómo cambia en vez de elegir una curva, usa **Gráfica**.

### Gráfica

![Gráfica](/images/manual/nodes/graph.png)

**Para qué.** Como Remapear, pero **dibujas la curva** moviendo sus puntos en el panel: decides cómo cambia un valor
de abajo hacia arriba sin escribir una fórmula.

**Cómo.** Conecta los números a **valor**, escribe **hacia min** y **hacia max**, y mueve los puntos de la gráfica en
el panel del nodo.

**Qué hace.**

| Entrada | Qué quiere decir |
|---|---|
| **valor** | los números que pasan por la gráfica |
| **puntos** | los puntos de la curva, movidos en el panel |
| **hacia min**, **hacia max** | lo que sale abajo y arriba |
| **suave** | sí: una curva suave · no: tramos rectos |
| **desde min**, **desde max** | el rango de origen; vacío: el de los datos |

**Trucos.**
- Una curva guía, una **Distancia** hasta ella y una **Gráfica** hacen relieves sin ninguna fórmula.

### Muestreo de imagen

**Para qué.** Un valor en cada punto leído de una imagen: qué tan clara es ahí. Para perforar una fachada a partir de
una foto, o levantar columnas a partir de un dibujo.

**Cómo.** Elige la imagen en **archivo** y conecta lo que la lee a **dónde** (los paneles de una fachada). Da la
fachada como **marco** para que la imagen se estire sobre ella.

**Qué hace.**

| Entrada | Qué quiere decir |
|---|---|
| **archivo** | la imagen: una foto, un dibujo, un degradado |
| **dónde** | los puntos que la leen, o una geometría (cada elemento por su centro) |
| **marco** | dónde se apoya la imagen, estirada para calzar; vacío: alrededor de los puntos |
| **plano** | cómo se apoya: *planta*, *alzado* o *lateral*; vacío: sobre el lado más plano del marco |
| **canal** | *luminosidad*, *rojo*, *verde*, *azul* u *opacidad* |
| **negro**, **blanco** | los valores para lo oscuro y lo claro; intercámbialos para invertir |

**Trucos.**
- **Una fachada perforada a partir de una foto:** el valor en la **abertura** de un **Marco**.
- Guarda la imagen en la carpeta del proyecto: así el proyecto guarda solo su nombre.

### Resumir

**Para qué.** Un número a partir de muchos: el área total de una fachada, el piso más alto, el ángulo promedio,
cuántos son.

**Cómo.** Conecta los números a **dato** y elige la **operación**: *suma* los suma todos.

**Qué hace.**

| Entrada | Qué quiere decir |
|---|---|
| **dato** | los números |
| **operación** | *máximo*, *mínimo*, *suma*, *promedio* o *contar* |
| **sobre** | qué nivel desaparece; vacío: todos |

**Trucos.**
- **El área de cada piso:** *suma* las áreas de los paneles **sobre** *columna*: queda un número por piso.

## Tamaños

### Área

![Área](/images/manual/nodes/area.png)

**Para qué.** El área de cada elemento en m²: una planta, una superficie, la piel de un volumen.

**Cómo.** Conecta las plantas, superficies o volúmenes. Da un área por elemento.

**Qué hace.**

| Entrada | Qué quiere decir |
|---|---|
| **geometría** | una planta (curva cerrada), una superficie o un volumen (su piel) |

**Trucos.**
- **El área construida total:** las áreas en un **Resumir** con *suma*.

### Largo

![Largo](/images/manual/nodes/length.png)

**Para qué.** El largo de cada curva en metros: un cable, un borde, un perímetro.

**Cómo.** Conecta las curvas. Una curva cerrada da su vuelta entera: un perímetro.

**Qué hace.**

| Entrada | Qué quiere decir |
|---|---|
| **curva** | una o más curvas |

**Trucos.**
- **Cuántos metros de listones:** el Largo de los listones, y después un **Resumir** con *suma*.

### Volumen

![Volumen](/images/manual/nodes/volume.png)

**Para qué.** El volumen de cada cuerpo cerrado en m³: una caja, un prisma, unos tubos.

**Cómo.** Conecta cuerpos cerrados: un **Extruir** con tapas, una **Caja**, un **Prisma**.

**Qué hace.**

| Entrada | Qué quiere decir |
|---|---|
| **geometría** | un cuerpo cerrado |

**Trucos.**
- Un rectángulo no tiene volumen: no está cerrado. Extrúyelo con tapas primero.

### Centroide

![Centroide](/images/manual/nodes/centroid.png)

**Para qué.** El centro de gravedad de cada elemento: de su volumen, área o largo. No el promedio de sus esquinas,
que es lo que da **Centro**.

**Cómo.** Conecta los elementos. Da un punto por elemento.

**Qué hace.**

| Entrada | Qué quiere decir |
|---|---|
| **geometría** | los elementos |

**Trucos.**
- **En una planta irregular** los dos difieren: el Centroide es donde se equilibra, y el **Centro** es el promedio de
  sus esquinas, corrido hacia el lado que tiene más.

### Coordenada

![Coordenada](/images/manual/nodes/coordinate.png)

**Para qué.** La x, la y o la z de cada punto: para compararla (los paneles de un lado, los que están sobre cierta
altura) o usarla en una Fórmula.

**Cómo.** Conecta los puntos (un **Centro** para paneles) y elige el **eje**.

**Qué hace.**

| Entrada | Qué quiere decir |
|---|---|
| **punto** | los puntos |
| **eje** | *x* (este), *y* (norte) o *z* (arriba) |

**Trucos.**
- **Los paneles por encima de 10 m:** la *z* en un **Comparar** *mayor* que `10`, y después un **Filtrar**.

### Normal

![Normal](/images/manual/nodes/normal.png)

**Para qué.** Hacia dónde mira cada rectángulo: hacia afuera en las caras de un prisma, o en los paneles de una
superficie. Para parar cosas sobre una superficie con **Orientar**, o saber qué paneles miran al sur.

**Cómo.** Conecta los rectángulos (paneles, las caras de un prisma). Da una dirección por rectángulo.

**Qué hace.**

| Entrada | Qué quiere decir |
|---|---|
| **rectángulo** | los rectángulos |

**Trucos.**
- **Los paneles que miran al sur:** la *y* de la Normal (una **Coordenada**) **menor** que `-0,5`.

### Medir vector

**Para qué.** El largo de un vector, o el ángulo en grados entre dos: `90`, perpendiculares.

**Cómo.** Conecta el vector a **base** y elige el **modo**. Para un ángulo, conecta el segundo vector a **otro**, o
deja la vertical.

**Qué hace.**

| Entrada | Qué quiere decir |
|---|---|
| **modo** | *largo* o *ángulo* |
| **base** | el vector que se mide |
| **otro** | el segundo vector; la vertical de fábrica |

**Trucos.**
- **Qué tan inclinado está cada panel:** el ángulo entre su **Normal** y la vertical: `0` está acostado, `90` está
  parado.

## Condiciones

### Comparar

![Comparar](/images/manual/nodes/compare.png)

**Para qué.** Un sí o un no por elemento: *a* es *menor*, *menor o igual*, *mayor*, *mayor o igual*, *igual* o
*distinto* de *b*.

**Cómo.** Conecta los números a **a**, escribe el valor con el que se compara en **b**, y elige la **operación**.

**Qué hace.**

| Entrada | Qué quiere decir |
|---|---|
| **a**, **b** | lo que se compara |
| **operación** | *menor*, *menor o igual*, *mayor*, *mayor o igual*, *igual* o *distinto* |

**Trucos.**
- Lo que da va a un **Escoger** o a un **Filtrar**.

### Combinar condiciones

**Para qué.** Para juntar dos condiciones: *y* (las dos), *o* (cualquiera), *solo uno*, o *no* (lo contrario de *a*).

**Cómo.** Conecta dos condiciones (de **Comparar**, **Dentro de**) a **a** y **b** y elige la **operación**.

**Qué hace.**

| Entrada | Qué quiere decir |
|---|---|
| **a**, **b** | las condiciones: un sí o un no por elemento |
| **operación** | *y*: las dos · *o*: cualquiera · *no*: lo contrario de a · *solo uno*: una u otra, no las dos |

**Trucos.**
- **Los paneles altos que miran al sur:** dos Comparar unidos con *y*.

### Dentro de

![Dentro de](/images/manual/nodes/inside.png)

**Para qué.** Sí o no para cada punto: si cae dentro de una planta, vista desde arriba, o dentro de un volumen
cerrado. Las columnas dentro del patio, los árboles dentro del edificio.

**Cómo.** Conecta los puntos (o una geometría) y la **región**: una planta cerrada o un volumen cerrado.

**Qué hace.**

| Entrada | Qué quiere decir |
|---|---|
| **puntos** | los puntos que se prueban, o una geometría (cada elemento por su centro) |
| **región** | una planta (curva cerrada, rectángulo) o un volumen cerrado (caja, prisma) |

**Trucos.**
- **Solo los árboles de afuera del edificio:** Dentro de, y después un **Filtrar** con **conservar** *los que no*.

### Escoger

![Escoger](/images/manual/nodes/choose.png)

**Para qué.** Una cosa u otra para cada elemento: donde se cumple la condición, el **sí**; si no, el **no**. Un panel
abierto o uno cerrado. Con un solo **Sí o no**, toda una variante o la otra.

**Cómo.** Conecta una condición, y lo que va en cada caso a **sí** y a **no**: números o geometría.

**Qué hace.**

| Entrada | Qué quiere decir |
|---|---|
| **condición** | un sí o un no por elemento, o un solo **Sí o no** para elegir toda una variante |
| **sí** | lo que va donde la condición es sí |
| **no** | lo que va donde es no |

**Trucos.**
- **Dos variantes de un diseño en un mismo proyecto:** un nodo **Sí o no** como condición, y cada variante en **sí**
  y en **no**.

### Filtrar

![Filtrar](/images/manual/nodes/filter.png)

**Para qué.** Para quedarse con algunos elementos: los que cumplen una condición, los de un patrón, o uno de cada
tantos.

**Cómo.** Conecta la lista a **dato** y una condición (de **Comparar**) a **condición**. Para un ritmo, elige **modo**
*patrón* y escríbelo: `sí; no`.

**Qué hace.**

| Entrada | Qué quiere decir |
|---|---|
| **dato** | la lista |
| **modo** | *condición*, *patrón* (`sí; no; no` deja uno de cada tres) o *cada* (uno de cada tantos) |
| **condición**, **patrón**, **cada**, **desde** | los valores de cada modo |
| **nivel** | qué nivel; vacío: el único |
| **quitar** | sí: los otros se van y la lista se acorta · no: quedan en su lugar, vacíos |
| **conservar** | *los que sí* o *los que no*: dos Filtrar, uno de cada uno, parten una lista en dos |

**Trucos.**
- **Un ritmo de paneles abiertos y cerrados:** *patrón* `sí; sí; no`.
- Con **quitar** *no*, los paneles conservan su lugar: los nodos de después quedan alineados con la retícula.
