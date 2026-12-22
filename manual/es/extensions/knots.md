---
title: Nudos y superficies famosas
description: Las formas de la matemática que tienen nombre propio, como geometría común para diseñar. Nudos, anillos cruzados como una esfera armilar, la cinta de Möbius, la botella de Klein, el catenoide que se dobla en helicoide, y el giroide y sus parientes, para una escultura, una banca, una lámpara, una cubierta o una celosía.
---

## Para qué

Para tres cosas que un arquitecto dibuja y que cuesta armar a mano:

- **Una escultura o una banca** para una plaza: un nudo hecho cinta, unos anillos cruzados.
- **Una cubierta o una escalera:** el catenoide, la forma de la pompa de jabón entre dos aros, y el helicoide, listos
  para dividir en paneles o en escalones.
- **Un muro celosía, una pantalla o una lámpara:** el giroide y sus parientes, en una caja o dentro de un cuerpo tuyo,
  cerrados y con espesor para imprimir.

Las tres vienen como ejemplo. Detrás hay un repertorio de formas que la matemática encontró y bautizó: cada una sale de
su fórmula, cambia con sus entradas y da geometría común, que sigue como cualquier otra: curvas para el **Tubo**,
superficies para una **Retícula** o unas **Isocurvas**, mallas para imprimir.

Viene con Tensela, apagada: enciéndela en **Extensiones → Gestionar extensiones…**. Entonces sus cuatro nodos aparecen
en el buscador (Tab).

El núcleo ya tiene otras formas con historia propia, y se quedan ahí: la
[Catenaria](/es/manual/nodes/curves/#catenaria), el [Hypar](/es/manual/nodes/surfaces/#hypar), la
[Red de Chebyshev](/es/manual/nodes/surfaces/#red-de-chebyshev), [Entrelazar](/es/manual/nodes/surfaces/#entrelazar)
y las formas que encuentra el [Equilibrio](/es/manual/nodes/simulation/#equilibrio).

## Cómo

1. **Extensiones → Nudos: abrir la escultura**, **…la cubierta de catenoide** o **…el muro de giroide.** Cada una
   abre un proyecto nuevo con sus deslizadores en Valores. Es la forma más rápida de ver lo que hace la extensión.
2. En un proyecto tuyo, agrega uno de sus cuatro nodos (Tab, «nudo», «anillos», «superficie famosa», «giroide»).
3. **Un Nudo o unos Anillos, y un Tubo:** la curva se vuelve cuerpo. Con la sección del Tubo en *cinta* y sus
   *vueltas*, una banda que gira mientras avanza.
4. **Una Superficie famosa y una Retícula:** la superficie en paneles. O unas **Isocurvas** atravesadas, y un Tubo,
   para nervios, escalones o una baranda.
5. **Una Superficie mínima periódica:** en una caja (su *medida*) o dentro de un cuerpo tuyo (su *volumen*). Para
   imprimir, *qué* → *lámina*, y **Archivo → Exportar → Impresión 3D (STL)**.

## Qué hace

### Nudo

![El trébol, la estrella de cinco puntas, un nudo de Lissajous y el ocho](/images/manual/extensions/knots-knot.png)

Una curva cerrada anudada, de tres maneras:

- **tórico:** la curva da vueltas sobre un toro, *p* veces por su agujero y *q* veces a su alrededor. 2 y 3 dan el
  trébol, 2 y 5 una estrella de cinco puntas. Si *p* y *q* tienen un factor en común (2 y 4, 3 y 6) ya no es una curva
  sino varios anillos enlazados: uno por cada vez que entra el factor.
- **Lissajous:** tres ondas, una por eje, cada una con su *frecuencia* y su *desfase*. Cambias un número y el nudo es
  otro.
- **ocho:** el nudo de cuatro cruces, el más simple que hay después del trébol.

| Entrada | |
|---|---|
| **forma** | *tórico*, *Lissajous* u *ocho* |
| **p**, **q** | el tórico: las vueltas por el agujero y alrededor |
| **radio** | hasta dónde llega desde su centro, en metros |
| **tubo** | el tórico: el radio del toro sobre el que da vueltas |
| **frecuencias**, **desfases** | Lissajous: una por eje (los desfases en grados) |
| **centro** | dónde va |
| **puntos** | en *Más ajustes*: cuántos puntos tiene la curva |

### Anillos

![Anillos como cintas, y como curvas en un Tubo](/images/manual/extensions/knots-rings.png)

Anillos cruzados como una esfera armilar, cada uno ondulado fuera de su plano. Su azar se repite con su *semilla*:
la misma semilla, los mismos anillos.

- **qué → cintas:** una banda a lo largo de cada anillo, con su *ancho*, su *espesor* y una *torsión* que la pone de
  canto y de cara mientras avanza, el movimiento que las hace parecer vivas. Sus *medias vueltas* la giran a lo largo
  del anillo: un número impar da una cinta de Möbius.
- **qué → curvas:** una curva por anillo, para el Tubo o para lo que reciba curvas.

| Entrada | |
|---|---|
| **cantidad**, **radio** | cuántos anillos, y de qué tamaño |
| **inclinación**, **alternar** | cuánto se inclina cada anillo (0 todos de frente, 90 como meridianos), y si los impares se inclinan al revés |
| **ondas**, **altura** | cuántas ondas tiene cada anillo fuera de su plano, y de qué altura |
| **azar**, **semilla** | cuánto se diferencia cada anillo de los otros, y qué sorteo |
| **ancho**, **espesor**, **medias vueltas**, **torsión** | las cintas |
| *Más ajustes* | cómo se reparten alrededor del eje, el giro inicial, cómo se corren las ondas de un anillo al siguiente, qué tan achatado es cada uno, cuánto se achica cada uno para no cortar a los otros, cómo ondula la torsión |

### Superficie famosa

![Las nueve superficies famosas](/images/manual/extensions/knots-famous.png)

Nueve superficies con nombre propio (desde el fondo, de izquierda a derecha):

- **cinta de Möbius:** una banda de una sola cara y un solo borde.
- **botella de Klein:** una botella sin adentro, en su forma de ocho, que nunca se corta.
- **toro:** el anillo, con su *tubo*.
- **cíclide de Dupin:** un toro cuyo tubo engorda de un lado (*achicar*).
- **catenoide:** la membrana entre dos aros. Su *a helicoide*, de 0 a 1, lo dobla hasta volverlo helicoide.
- **helicoide:** la escalera de caracol, con cuánto sube en cada vuelta y cuántas *vueltas* da.
- **Enneper:** una silla que se pliega sobre sí misma cuando crece su *alcance* (pasado 1,5).
- **Scherk:** un damero de sillas, con arcos que suben y bajan, y cuántos *arcos* por lado.
- **superficie de Boy:** una superficie cerrada de una sola cara, como la botella de Klein, y sin corte.

Son superficies de Tensela, con su *u* y su *v*: todo lo que funciona sobre una superficie funciona sobre ellas.

| Entrada | |
|---|---|
| **forma** | una de las nueve |
| **medida** | para cada forma, su ayuda dice qué mide: el radio de la cintura, hasta dónde llega… |
| **centro** | dónde va |
| **ancho** | la cinta de Möbius, de lado a lado |
| **tubo** | el toro, la cíclide y la botella de Klein |
| **achicar** | la cíclide: 0 es un toro |
| **alto** | el catenoide, de aro a aro · el helicoide, cuánto sube en cada vuelta |
| **a helicoide**, **vueltas**, **alcance**, **arcos** | del catenoide, el helicoide, Enneper y Scherk |
| **divisiones** | en *Más ajustes*: qué tan fina se dibuja |

### Superficie mínima periódica

![El giroide, Schwarz P, Schwarz D y Neovius](/images/manual/extensions/knots-lattice.png)

Las superficies mínimas que se repiten en las tres direcciones, sin bordes: una esponja ordenada.

- **patrón:** el **giroide** (canales que se retuercen), **Schwarz P** (canales rectos en cruz), **Schwarz D** (como
  un diamante) o **Neovius** (cámaras redondas).
- **qué:** **lámina**, cerrada y con su *espesor*, lista para imprimir · **piel**, la superficie sola, cortada limpia
  en las caras · **un lado**, uno de sus dos lados lleno.
- **Dónde:** en una caja que se apoya en el suelo (*medida*: un número para un cubo, o tres para su ancho, fondo y
  alto), o dentro de un cuerpo cerrado tuyo (*volumen*: una Caja, una Esfera, una pieza tuya).

| Entrada | |
|---|---|
| **patrón**, **qué** | arriba |
| **volumen** | un cuerpo cerrado para llenar; vacío, la caja de *medida* |
| **medida**, **centro** | la caja: sus medidas, y el medio de su base |
| **celda** | cada cuánto se repite, en metros |
| **espesor** | la lámina, en metros: menos de la mitad de la celda |
| **nivel** | de −0,9 a 0,9: canales más anchos de un lado y más angostos del otro |
| **detalle** | en *Más ajustes*: qué tan fina se dibuja (más es más liso y más lento) |

### Los ejemplos

![La escultura](/images/manual/extensions/knots-sculpture.png)

**La escultura.** Un trébol hecho cinta con el Tubo, acostado sobre una base de 4,6 × 4,6 m y apoyado en los tres
puntos bajos de sus lazos, que también sirve de banca. Mueve *q* para otro nudo y *vueltas* para las medias vueltas de
la cinta.

![La cubierta de catenoide](/images/manual/extensions/knots-roof.png)

**La cubierta de catenoide.** Un catenoide de 3 m en su cintura y 3,2 m de alto, en 8 × 28 paneles con una Retícula.
Mueve *a helicoide* y los mismos paneles se doblan, sin estirarse, en una espiral.

![El muro de giroide](/images/manual/extensions/knots-wall.png)

**El muro de giroide.** Una lámina de 4 cm en una caja de 5 × 0,30 × 2,70 m apoyada en su piso. Su *celda* (de 0,25 a
0,6 m) hace la celosía más fina o más gruesa, y su *nivel* la abre más de una cara que de la otra.

## La teoría detrás

**El nudo tórico.** Un nudo es una curva cerrada que no se puede desatar sin cortarla. Los que viven sobre un toro son
la familia más simple: cada uno son dos números enteros, las vueltas por el agujero y las vueltas alrededor.
Cambiarlos de lugar da el mismo nudo dibujado de otra manera, y cuando tienen un factor en común la curva se parte en
anillos que no se pueden separar. El trébol (2, 3) es el nudo más chico de todos.

**La cinta de Möbius y la botella de Klein.** Dale media vuelta a una tira antes de unir sus puntas y tendrá una sola
cara: una hormiga la recorre entera sin cruzar un borde. La botella de Klein es la misma idea con una dimensión más,
una superficie sin adentro ni afuera. En nuestro espacio tiene que atravesarse a sí misma; la forma de ocho es una
manera de dibujarla para que eso no pase nunca.

**El catenoide y el helicoide.** Mete dos aros en agua jabonosa y sepáralos: la película entre ellos toma la forma
que los une con la menor área, el catenoide (su perfil es la catenaria, la forma de una cadena colgada, girada
alrededor de su eje). Fue la primera superficie mínima conocida después del plano. El helicoide, la escalera de
caracol, es otra, y las dos son la misma superficie: una se dobla en la otra sin estirarse, y cada punto conserva sus
distancias. Por eso el deslizador del catenoide termina en un helicoide.

**Enneper y Scherk.** Dos superficies mínimas más, encontradas en el siglo XIX: la de Enneper, una silla que se sigue
plegando sobre sí misma, y la de Scherk, un campo de sillas que se repite sin fin.

**El giroide y sus parientes.** Algunas superficies mínimas se repiten en las tres direcciones y parten el espacio en
dos mitades enredadas del mismo tamaño. Schwarz describió la P y la D en el siglo XIX; el giroide se encontró en 1970,
buscando estructuras livianas y resistentes. La naturaleza las usa, en las alas de algunas mariposas y en membranas de
las células, y hoy se usan en celosías impresas, porque reparten las fuerzas de forma pareja y no tienen esquinas
vivas. Sus fórmulas son cortas: el giroide es sen x cos y + sen y cos z + sen z cos x = 0.

## Trucos

- **Empieza por los ejemplos.** Cada uno muestra su nodo trabajando, con un deslizador que vale la pena mover.
- **Para una cinta, el Tubo en *cinta*.** Un ancho de unas diez veces el espesor se lee como banda; con *vueltas* en
  0,5 o 1,5, una cinta de Möbius.
- **Paneles sobre un catenoide:** más filas que columnas, porque es más largo de vuelta que de alto.
- **Una celosía para imprimir:** *lámina*, un espesor de al menos un par de capas de tu impresora, y **Revisar
  impresión** antes de exportar. Donde la lámina llega de costado a una cara de la caja puede marcar un punto delgado.
- **Marcas chicas en una lámina gruesa:** sube el *detalle*. Donde la lámina se dobla mucho, empiezan a verse sus
  triángulos planos.
- **Una celosía lenta:** sube la *celda* o baja el *detalle*. Si es demasiado fina, el nodo lo avisa antes de empezar.
- **F1 sobre cualquiera de sus nodos** abre esta página.
