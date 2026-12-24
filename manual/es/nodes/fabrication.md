---
title: Fabricación
description: Del modelo a la máquina. Secciones y waffles, encastres, redes para plegar, piezas acostadas en planchas con su número, placas, paneles planos, biseles y una revisión antes de imprimir en 3D.
---

Fabricación lleva un diseño a la máquina: una cortadora láser, una fresadora, una impresora 3D. Estos nodos son
verde oliva en el lienzo. Las medidas van en metros de fábrica, como en todo Tensela: `0,003` es una plancha de 3 mm (o escribe `3 mm`; mira [Preferencias](/es/manual/window/preferences/)).

**El camino habitual a un archivo de corte:** corta la forma en tablas con **Secciones** (y **Encastres** para un
waffle), acuéstalas con **Acostar en planchas**, súmales sus números con **Números y planchas**, y exporta con
**Archivo → Exportar → Archivo de corte**: rojo para cortar, azul para grabar.

## Cortar la forma

### Secciones

![Secciones](/images/manual/nodes/sections.png)

**Para qué.** Cortar una forma en tablas del espesor de una plancha, cada una un contorno cerrado listo para cortar:
una maqueta de terreno, un paisaje rebanado, un pabellón de costillas. Pegadas en orden, las tablas rearman la forma.

**Cómo.** Conecta la forma, escribe el **espesor** de la plancha y elige los **cortes**: *z* da tablas a nivel,
apiladas, como en una maqueta de terreno.

**Qué hace.**

| Entrada | Qué quiere decir |
|---|---|
| **forma** | una superficie, una malla o un cuerpo |
| **espesor**, **separación** | de las tablas, y entre una y la siguiente (`0`: pegadas) |
| **cortes** | *x*, *y*, *z* (tablas a nivel, apiladas), *radial* (como los gajos de una naranja) o *a lo largo de una curva* |
| **cantidad** | cuántas tablas radiales |
| **guía** | la curva que siguen las tablas, cada una a escuadra con ella (un espinazo, el eje de una torre inclinada) |
| **trozo** | cómo la sección de una superficie se vuelve pieza: una *franja* que la sigue, o *hasta la base* común |
| **fondo** | qué tan honda es la franja, o cuánto baja la base bajo el punto más bajo |
| **mostrar** | los *contornos* para cortar, o las *tablas* con su espesor, para verlas |

**Trucos.**
- **Una maqueta de terreno:** una superficie de terreno, cortes *z*, **trozo** *hasta la base*: cada curva de nivel
  baja hasta una base común.
- Mira el resultado primero con **mostrar** *tablas*; corta con *contornos*.

### Encastres

**Para qué.** Donde se cruzan dos familias de tablas (un waffle, una caja de huevos), una ranura hasta la mitad en
cada una: una ranurada desde arriba, la otra desde abajo. Ranuradas, las tablas entran una en otra y la estructura
se sostiene sola.

**Cómo.** Conecta las tablas en x (un **Secciones** con *x*) a **primero** y las de y a **segundo**, y escribe el
**espesor** de la plancha.

**Qué hace.**

| Entrada | Qué quiere decir |
|---|---|
| **primero**, **segundo** | dos familias de tablas planas que se cruzan (Secciones en x y en y) |
| **espesor** | de las tablas: el ancho de cada ranura |
| **holgura** | lo que se suma a la ranura para que las tablas entren (láser: 0,1 a 0,2 mm; fresadora: más) |
| **ranurada** | qué familia va ranurada desde arriba |
| **mostrar** | la familia *primera* o *segunda* con sus ranuras, lista para acostar, o todas las *tablas* |
| **hacia** | hacia dónde es «arriba»; vacío: hacia arriba (en un muro, su frente) |

**Trucos.**
- Corta primero un par de prueba: la **holgura** justa depende de la máquina y del material.
- La receta [Una maqueta waffle lista para cortar](/es/manual/recipes/waffle-model/) va de la forma a las planchas.

### Placas

![Placas](/images/manual/nodes/plates.png)

**Para qué.** Convertir cada cara de una forma en una placa con espesor, recortada desde cada borde para que las
placas mantengan la misma separación en cualquier ángulo. Para pabellones facetados de tableros.

**Cómo.** Conecta una forma de caras planas (una malla, una caja) y escribe el **espesor** del tablero y la
**separación** entre placas.

**Qué hace.**

| Entrada | Qué quiere decir |
|---|---|
| **forma** | una malla, una caja o una superficie: cada cara, una placa |
| **espesor**, **separación** | del tablero, y entre dos placas que se juntan |
| **mostrar** | las *placas*, sus *contornos* para acostar, los *ángulos* de las aristas, o los *retiros* |

**Trucos.**
- Los *contornos* van a **Acostar en planchas**; los *ángulos* dicen cómo biselar o articular cada junta.

### Planarizar

![Planarizar](/images/manual/nodes/planarize.png)

**Para qué.** Dejar planos los paneles de una superficie curva, para cortarlos de tableros o vidrio, sin que dejen de
juntarse esquina con esquina.

**Cómo.** Conecta los paneles de una superficie (una **Retícula** sobre una superficie, con **paneles** *planos*).

**Qué hace.**

| Entrada | Qué quiere decir |
|---|---|
| **paneles** | los paneles de una superficie, que comparten sus esquinas (una Retícula sobre una superficie) |
| **vueltas** | cuántas vueltas como máximo; para antes si ya nada se mueve |
| **mostrar** | los *paneles* planos, su *planitud* ahora, o su *planitud antes* |

**Trucos.**
- Es fácil en una bóveda o un rollo; en una silla de montar, los paneles se curvan un poco hacia adentro.
- Compara *planitud antes* con *planitud*: en metros, cuánto tuvo que moverse cada panel.

## Plegar

### Red para plegar

![Red para plegar](/images/manual/nodes/fold-net.png)

**Para qué.** Cortar un cuerpo de caras planas de una sola plancha y plegarlo: una caja, un stand, una maqueta de
papel. Cada pliegue dice si es monte o valle y cuántos grados gira, y la red se vuelve a plegar en el cuerpo, para
comprobar que cierra antes de cortarla.

**Cómo.** Conecta un cuerpo cerrado de caras planas (una **Caja**, un **Extruir** con tapas, una pirámide) a
**cuerpo**. Con **qué** *contorno* sale el corte; con *monte* y *valle*, los dos tipos de pliegue, cada uno en su
propio nodo. Para una maqueta de papel, **pestañas** *una por unión* en el contorno, y un segundo nodo con *números*.
Para verla plegarse, elige *plegada* y aprieta el ▶ del panel.

**Qué hace.**

| Entrada | Qué quiere decir |
|---|---|
| **cuerpo** | un cuerpo cerrado de caras planas, o una lista de ellos |
| **qué** | *red* (sus caras, planas), *contorno* (el corte), *pliegues* (todos), *monte* o *valle* (solo esos), *ángulos* (cuántos grados gira cada pliegue: + monte, − valle, en el orden de *pliegues*), *ranuras* (ranuras en V, para un tablero grueso), *pestañas*, *números* (el mismo número en los dos lados de cada arista que la red abre) o *plegada* |
| **vista desde** | *afuera* (la cara que se verá, la impresa) o *adentro* (dada vuelta: los montes pasan a ser valles) |
| **instante** | con *plegada*: `0` plana, `1` el cuerpo otra vez, en medio a mitad de camino |
| **colocar**, **separación** | *en fila* o *en su lugar*, como en Desarrollar |
| **pestañas** | *sin pestañas* o *una por unión*: una pestaña de pegado en uno de los dos lados de cada arista que la red abre, donde no pisa nada; el contorno las rodea, y los pliegues marcan dónde se dobla cada pestaña |
| **ancho de pestaña**, **ángulo de pestaña** | cuánto sobresale cada pestaña (papel: de 5 a 10 mm), y cuánto se inclinan sus extremos (45°; 90°, rectos) |
| **número** | con *números*: su alto (5 mm); más chicos en una arista corta, para que quepan |
| **espesor**, **piel** | con *ranuras*: del tablero, y lo que la ranura deja sin cortar en el fondo (el papel del cartón pluma) |

**Trucos.**
- Vista desde *afuera*, los pliegues de una caja son todos montes: el papel hace una cresta hacia ti. Dada vuelta,
  son todos valles. Un cuerpo cóncavo (una L en planta) tiene de los dos.
- *ángulos* da 90 en cada pliegue de una caja, más en una pirámide empinada: los tableros gruesos lo van a
  necesitar, porque la ranura de cada pliegue depende de cuánto gira.
- *plegada* se levanta desde la cara más grande, como cuando pliegas la red sobre una mesa con la cara de afuera
  abajo. Con **colocar** *en su lugar*, se pliega justo donde está el cuerpo y termina sobre él: si cambias el cuerpo,
  no salta.
- Si la red se pisaría a sí misma, sale en varias piezas, una al lado de la otra; cada una se pliega por su cuenta.
- Pon en los *pliegues* las mismas pestañas que en el *contorno*: así también marcan la línea donde se dobla cada
  pestaña, como en cualquier caja troquelada (sin marcar, una pestaña se dobla torcida o se rompe).
- Para armarla, pega cada pestaña debajo del lado que tiene su mismo número. El 6 y el 9 salen subrayados, porque una
  red se lee desde cualquier lado.
- Con **Imagen sobre las caras** detrás de la *red* o de la *plegada*, y **reparto** en *sobre su red plana*, el arte
  dibujado en la [plantilla](/es/manual/window/export/#la-plantilla-para-el-arte) se pliega con ella.
- En el archivo de corte, el contorno se corta (rojo), los *pliegues* se marcan (verde), *monte* y *valle* van en
  sus propias capas (verdes de trazo y punto y de trazos) y los *números* se graban (azul): un pliegue queda marcado,
  nunca cortado.
- Para cartón pluma o un panel de aluminio compuesto, *ranuras*, vista desde *adentro*: la ranura en V se corta
  donde el pliegue se cierra, y es tan ancha como gira el pliegue (`2 × profundidad × tan(ángulo / 2)`: el doble de
  la profundidad a 90°), para que sus paredes se junten al plegar. Da los bordes de cada ranura, en la capa
  *ranura en V* (magenta), para una mesa de corte con cuchilla en V o una fresadora con fresa en V (un láser no las
  hace). Donde dos ranuras se encuentran, en la esquina de una caja, sus bordes se cortan uno en el otro.
- Para acostar la red en una plancha, **Acostar en planchas** con el *contorno*, y una **Marcas en las piezas** para
  los pliegues y otra para los números: van con la red adonde quede.
- Para superficies curvas (una cúpula, sus gajos), **Desarrollar**.
- La receta [Una casita de papel](/es/manual/recipes/paper-house/) va del cuerpo al archivo de corte.

## A la máquina

### Acostar en planchas

![Acostar en planchas](/images/manual/nodes/lay-flat.png)

**Para qué.** Acostar piezas planas en planchas, listas para cortar: encajadas unas en otras, las pequeñas en los
huecos de las grandes, cada una con un número adentro, el mismo que le da la vista 3D.

**Cómo.** Conecta los contornos planos (de **Secciones**, **Encastres**, **Desarrollar**) a **trozos** y escribe la
medida de tu plancha: **ancho** y **alto**.

**Qué hace.**

| Entrada | Qué quiere decir |
|---|---|
| **trozos** | curvas cerradas planas: de Secciones, Encastres, Desarrollar… |
| **ancho**, **alto** | de la plancha (600 × 400 mm: la cama de un láser; 2440 × 1220 mm: un tablero para fresadora) |
| **separación**, **margen** | entre piezas, y desde el borde |
| **girar** | girar piezas un cuarto si caben mejor |
| **número** | el alto de los números grabados (`0`: sin números) |
| **origen** | dónde va la primera plancha |
| **más** | una segunda familia en las mismas planchas: los números llevan *A* y *B* |
| **acomodo** | *encajadas* (en los huecos de las otras, menos plancha) o *en filas* (más rápido, más ordenado) |

**Trucos.**
- El panel dice cuántas planchas son y cuánto se aprovechan.
- Si una pieza no cabe, un aviso dice cuánto mide: usa planchas más grandes, o divide la pieza.

### Números y planchas

**Para qué.** Los números de las piezas acostadas por un Acostar en planchas, para grabar, o los contornos de sus
planchas. Siempre siguen a las piezas.

**Cómo.** Conecta el **Acostar en planchas** a **acostadas** y elige qué **mostrar**: *números* o *planchas*.

**Qué hace.**

| Entrada | Qué quiere decir |
|---|---|
| **acostadas** | las piezas de un Acostar en planchas |
| **mostrar** | *números* o *planchas* |
| **letra**, **grosor**, **lectura**, **tipografía** | cómo se dibujan los números: un trazo, negrita o contorno; a lo largo de la plancha o girados |

**Trucos.**
- Con dos, uno con *números* y otro con *planchas*, el archivo de corte lleva todo: piezas, números y los contornos de
  las planchas.

### Marcas en las piezas

![Marcas en las piezas](/images/manual/nodes/marks-on-pieces.png)

**Para qué.** Llevar lo dibujado sobre las piezas (los pliegues y los números de una Red para plegar, una ranura, un
dibujo para grabar) a las planchas junto con ellas, cuando Acostar en planchas las mueve y las gira.

**Cómo.** Conecta el **Acostar en planchas** a **acostadas** y las líneas a **marcas**: las mismas líneas que estaban
dibujadas sobre las piezas antes de acostarlas, del mismo nodo que dio las piezas.

**Qué hace.**

| Entrada | Qué quiere decir |
|---|---|
| **acostadas** | las piezas de un Acostar en planchas |
| **marcas** | líneas dibujadas sobre las piezas antes de acostarlas |

**Trucos.**
- Cada línea va con la pieza sobre la que está, y conserva lo que el archivo de corte hace con ella: los pliegues de
  una Red para plegar, marcados; sus números, grabados.
- Una para cada tipo de marca: una para los pliegues, otra para los números.
- Una línea que no cae sobre ninguna pieza se avisa: dibújala antes sobre las piezas.

### Bisel

**Para qué.** Tablas con sus bordes suavizados, para verlas, imprimirlas o fresarlas con una fresa de bisel. Un láser
siempre corta recto.

**Cómo.** Conecta los contornos o las tablas de **Secciones**, escribe el **espesor** y la **medida** del bisel, y
elige el **perfil**.

**Qué hace.**

| Entrada | Qué quiere decir |
|---|---|
| **trozos** | contornos planos, o las tablas de Secciones |
| **espesor**, **medida** | de la tabla, y cuánto entra el bisel |
| **perfil** | *redondeado*, *chaflán*, *media caña*, o *propio* (dibujado con una **curva**) |
| **facetas** | del redondeado o la media caña |
| **curva** | para *propio*: la esquina de la tabla vista de costado |
| **caras** | *las dos caras*, *cara de arriba* o *cara de abajo* |

**Trucos.**
- El contorno del medio de la tabla sigue siendo el de la pieza, así que se acuesta y se corta igual.

### Revisar impresión

![Revisar impresión](/images/manual/nodes/print-check.png)

**Para qué.** Saber si una pieza se puede imprimir en 3D, y si no, por qué y dónde: cerrada, cada arista entre dos
caras, las caras hacia afuera, sin cruzarse a sí misma, que quepa en la impresora, sin paredes demasiado delgadas.

**Cómo.** Conecta la pieza y escribe la medida de tu impresora (**ancho**, **fondo**, **alto**). El panel da el
informe.

**Qué hace.**

| Entrada | Qué quiere decir |
|---|---|
| **geometría** | la pieza, o varias |
| **mostrar** | los *problemas* como líneas rojas, si está *lista*, o el volumen de la *impresora* alrededor |
| **ancho**, **fondo**, **alto** | el volumen de impresión |
| **espesor** | la pared más delgada que puede hacer (`0`: no se revisa) |

**Trucos.**
- Un rectángulo no está cerrado: no tiene volumen y no se puede imprimir. Dale espesor primero.
- **Una maqueta a escala:** **Escálala** antes de revisarla, así el volumen de la impresora y las paredes se juzgan a
  la medida en que vas a imprimir.
