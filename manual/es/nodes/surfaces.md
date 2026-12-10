---
title: Superficies
description: Superficies por curvas, puntos o bordes, revoluciones y barridos, estructuras sobre superficies, y los nodos que las miden, cortan y desarrollan.
---

Las superficies son cubiertas, muros, cáscaras, pieles y losas. En el lienzo son azul petróleo.

**En una superficie, una posición es u y v.** Una superficie tiene dos direcciones, como las filas y columnas de una
hoja: **u** a lo largo de las filas y **v** a lo largo de las columnas, cada una de `0` (un borde) a `1` (el otro).
`u 0,5, v 0,5` es el medio.

## Hacer una superficie

### Tapa

![Tapa](/images/manual/nodes/cap.png)

**Para qué.** Para cerrar una curva cerrada con una superficie: una cubierta, una losa de forma libre, una losa con
patio.

**Cómo.** Conecta una curva cerrada a **curva**: un **Rectángulo redondeado**, un **Círculo**, una **Curva dibujada**
cerrada.

**Qué hace.**

| Entrada | Qué quiere decir |
|---|---|
| **curva** | el contorno cerrado |
| **huecos** | opcional: curvas cerradas dentro de él (un patio, un lucernario) |

**Trucos.**
- **Una losa con patio:** el contorno en **curva** y el patio en **huecos**; después, **Engrosar** le da su espesor.
- **Las losas de una torre torcida:** los anillos de un **Diagrid**, cada uno cerrado con una Tapa.

### Superficie por secciones

![Superficie por secciones](/images/manual/nodes/loft.png)

**Para qué.** Una superficie por varias curvas en orden: un muro ondulado por tres perfiles, una cubierta por sus
secciones.

**Cómo.** Pon las secciones en una sola lista (de una **Serie** de curvas, o varias curvas en la misma entrada) y
conéctala a **curvas**. La superficie pasa por ellas en orden.

**Qué hace.**

| Entrada | Qué quiere decir |
|---|---|
| **curvas** | las secciones, en una lista |
| **sobre** | el nivel de las secciones; vacío: el último |
| **suave** | sí: suave por las secciones · no: recta entre ellas |
| **cerrada** | sí: la última sección vuelve a la primera |

**Trucos.**
- Si sale torcida, algunas curvas van al revés: pon antes un **Invertir curva** con una dirección.
- **Una cubierta que cambia a lo largo:** secciones de la misma curva, movidas y escaladas por una **Serie**.

### Extruir

![Extruir](/images/manual/nodes/extrude.png)

**Para qué.** Para arrastrar curvas en una lámina o un muro; con tapas, una planta cerrada se vuelve un volumen. O
para llevarlas a un punto: una pirámide, un cono, una cubierta a cuatro aguas.

**Cómo.** Conecta la curva y escribe el **vector**: `0 0 3` levanta un muro de 3 m de alto. Para un volumen, enciende
**tapas**.

**Qué hace.**

| Entrada | Qué quiere decir |
|---|---|
| **curva** | lo que se arrastra: un contorno, una línea, una planta |
| **modo** | *vector*: arrastrada · *hasta un punto*: se junta en un vértice |
| **vector** | hacia dónde y cuánto; 1 m hacia arriba de fábrica |
| **punto** | el vértice (*hasta un punto*) |
| **tapas** | sí: una curva cerrada da un cuerpo cerrado |

**Trucos.**
- **Un edificio a partir de su planta:** la planta con **tapas** da un cuerpo cerrado, listo para un **Volumen** o una
  **Booleana**.
- **Una cubierta a cuatro aguas o una pirámide:** *hasta un punto*, con el vértice encima del centro de la planta.

### Superficie por puntos

![Superficie por puntos](/images/manual/nodes/surface-from-points.png)

**Para qué.** Una superficie por puntos: una retícula de puntos (filas × columnas), o una nube suelta como los puntos
de un levantamiento topográfico.

**Cómo.** Conecta los puntos. Si vienen en filas y columnas (dos niveles), *retícula* es lo correcto; para puntos
sueltos, elige *nube*.

**Qué hace.**

| Entrada | Qué quiere decir |
|---|---|
| **puntos** | en retícula (dos niveles) o sueltos |
| **modo** | *retícula* o *nube* (unida en triángulos) |
| **suave** | sí: curva entre los puntos · no: facetas planas |

**Trucos.**
- Una **nube** da triángulos planos, que es lo correcto para un levantamiento: entre dos cotas medidas no se sabe
  más. Con **suave**, cada triángulo se curva, y sigue pasando exactamente por cada cota.
- Las formas con aristas vivas muestran pequeños escalones cuando son suaves: usa más puntos, o apaga suave.

### Superficie NURBS

![Superficie NURBS](/images/manual/nodes/nurbs-surface.png)

**Para qué.** Control total de una superficie libre: una retícula de puntos de control que la tiran, para cáscaras y
pieles libres.

**Cómo.** Conecta una retícula de puntos (filas × columnas, dos niveles) a **puntos**. La superficie no pasa por
ellos: la tiran, de forma suave.

**Qué hace.**

| Entrada | Qué quiere decir |
|---|---|
| **puntos** | los puntos de control, filas × columnas |
| **nivel u**, **nivel v** | qué niveles son las filas y las columnas; vacíos: los dos últimos |
| **grado u**, **grado v** | `1`: facetas · `2`: curvas · `3`: suave, hasta `7` |
| **pesos** | cuánto tira cada punto |
| **cerrada u**, **cerrada v** | da la vuelta completa: un tubo; en las dos, un toro |

**Trucos.**
- **Una cáscara con el medio levantado:** puntos de control en filas y columnas, los del medio levantados con un
  **Mover** cuya distancia sale de un **Atractor**.
- Para que pase por los puntos, usa **Superficie por puntos**.

### Revolución

![Revolución](/images/manual/nodes/revolve.png)

**Para qué.** Un perfil que gira alrededor de un eje: una columna, una cúpula, un jarrón, una torre.

**Cómo.** Dibuja la mitad de la sección (el borde de la cúpula, parado en alzado) y conéctala a **perfil**. Da la
vuelta completa alrededor del eje vertical que pasa por el origen.

**Qué hace.**

| Entrada | Qué quiere decir |
|---|---|
| **perfil** | la media sección que gira |
| **origen**, **eje** | un punto del eje y su dirección (vertical de fábrica) |
| **grados** | cuánto gira: `360` una vuelta completa |

**Trucos.**
- **Una cúpula abierta para ver adentro:** **grados** `270`.
- **Un Diagrid** sobre una torre de revolución da su estructura en rombos.

### Barrido

![Barrido](/images/manual/nodes/sweep.png)

**Para qué.** Un perfil que recorre un camino sin torcerse: un pasamanos, una moldura, una viga curva, un tubo.

**Cómo.** Conecta la sección a **perfil** y la curva a **camino**. Si dibujaste la sección en planta, en cualquier
lugar, elige **colocar** *centrado en el camino*.

**Qué hace.**

| Entrada | Qué quiere decir |
|---|---|
| **perfil** | la sección que recorre |
| **camino** | la curva por la que va |
| **camino 2** | opcional: un segundo camino; el perfil se estira para tocar los dos |
| **colocar** | *donde está* (dibujado al inicio del camino) o *centrado en el camino* (dibujado en cualquier lugar) |
| **giro** | cuántos grados gira a lo largo de todo el camino |

**Trucos.**
- **Una cinta retorcida:** **giro** `180` a lo largo del camino.
- Para barras simples, redondas o rectangulares, a lo largo de muchas curvas, **Tubo** es más rápido.

### Superficie por red de curvas

![Superficie por red de curvas](/images/manual/nodes/network-surface.png)

**Para qué.** Una superficie por una red de curvas en dos direcciones: las costillas de un casco o de una cubierta
libre.

**Cómo.** Conecta una familia de curvas a **curvas u** y la otra a **curvas v**; cada curva de una familia debe
cruzar todas las de la otra.

**Qué hace.**

| Entrada | Qué quiere decir |
|---|---|
| **curvas u** | una familia de curvas (por lo menos 2), en cualquier orden y sentido |
| **curvas v** | la otra familia: cada una debe cruzar todas las de la primera |

**Trucos.**
- **Una cubierta libre a partir de sus costillas:** dibuja algunos arcos transversales y dos bordes a lo largo; la
  superficie los sigue.

### Superficie por bordes

![Superficie por bordes](/images/manual/nodes/edge-surface.png)

**Para qué.** Una superficie tendida entre dos, tres o cuatro bordes que se juntan en las esquinas: una losa o una
cubierta con bordes curvos.

**Cómo.** Conecta los bordes a **a**, **b**, **c** y **d**, en cualquier orden. Con dos, una superficie reglada; con
tres, un lado se cierra en un punto.

**Qué hace.**

| Entrada | Qué quiere decir |
|---|---|
| **a**, **b** | dos bordes (curvas de esquina a esquina); con solo dos, una superficie reglada entre ellos |
| **c**, **d** | opcional: un tercer y un cuarto borde |

**Trucos.**
- **Un paraboloide hiperbólico de rectas:** dos bordes rectos que no están en el mismo plano, en **a** y **b**.

## Trabajar sobre una superficie

### Puntos de superficie

![Puntos de superficie](/images/manual/nodes/surface-points.png)

**Para qué.** Puntos sobre una superficie, o hacia dónde mira ahí: para pararle columnas, anclajes o piezas encima.

**Cómo.** Conecta la superficie y escribe **cantidad u** y **cantidad v**: da una rejilla de puntos de borde a borde.

**Qué hace.**

| Entrada | Qué quiere decir |
|---|---|
| **superficie** | la superficie |
| **qué** | *puntos* o *normales* (hacia dónde mira) |
| **modo** | *rejilla*: cantidad u × cantidad v de borde a borde · *centros*: el centro de cada panel · *fracciones*: en ciertas u y v |
| **cantidad u**, **cantidad v** | cuántos en cada dirección |
| **u**, **v** | las fracciones, varias con `;` |
| **nivel u**, **nivel v** | los nombres de las dos listas (*u* y *v* de fábrica) |

**Trucos.**
- **Una pieza en cada punto, mirando hacia afuera:** los puntos en **hasta** y las normales (un segundo Puntos de
  superficie con *qué: normales*) en **normal hasta** de un **Orientar**.

### Isocurvas

![Isocurvas](/images/manual/nodes/isocurves.png)

**Para qué.** Las líneas propias de la superficie, en u o en v: costillas, montantes, un trazado que sigue la forma.

**Cómo.** Conecta la superficie, elige la **dirección** y escribe la **cantidad**.

**Qué hace.**

| Entrada | Qué quiere decir |
|---|---|
| **superficie** | la superficie |
| **dirección** | *u* o *v* |
| **modo** | *partes* (repartidas parejo) o *fracción* (en ciertas posiciones) |
| **cantidad**, **posiciones** | cuántas, o dónde |
| **nivel** | el nombre de la lista de curvas (*isocurva* de fábrica) |

**Trucos.**
- **Las costillas de una bóveda:** Isocurvas en un **Tubo** de sección *rectangular*.

### Parte de superficie

![Parte de superficie](/images/manual/nodes/sub-surface.png)

**Para qué.** El pedazo de una superficie entre dos fracciones de u y dos de v: un paño de una cubierta, un gajo de
una cúpula.

**Cómo.** Conecta la superficie y escribe desde dónde hasta dónde en cada dirección: **u desde** `0,25`, **u hasta**
`0,5` toma el segundo cuarto a lo largo de las filas.

**Qué hace.**

| Entrada | Qué quiere decir |
|---|---|
| **superficie** | la superficie |
| **u desde**, **u hasta** | de 0 a 1, a lo largo de las filas |
| **v desde**, **v hasta** | de 0 a 1, a lo largo de las columnas |

**Trucos.**
- **Los paños de una cubierta, uno por uno:** **u desde** y **u hasta** de dos **Series**, una que empieza un paso
  más adelante.

### Punto más cercano en superficie

![Punto más cercano en superficie](/images/manual/nodes/closest-point-on-surface.png)

**Para qué.** El punto de una superficie más cercano a cada punto: para llevar algo sobre ella, o saber su u y v ahí,
a qué distancia está, o hacia dónde mira la superficie.

**Cómo.** Conecta los **puntos** y la **superficie**, y elige qué **da**: *punto*, *u v*, *distancia* o *normal*.

**Qué hace.**

| Entrada | Qué quiere decir |
|---|---|
| **puntos** | los puntos que se llevan a la superficie |
| **superficie** | la superficie donde se busca |
| **da** | el *punto* sobre ella · su *u v* (como un punto u, v, 0) · la *distancia* · la *normal* ahí |

**Trucos.**
- **Columnas que llegan a una cubierta libre:** los puntos de una retícula en planta, llevados a la cubierta; una
  **Línea** entre cada par es una columna.
- *u v* va directo a **Curva sobre superficie**.

### Curva sobre superficie

![Curva sobre superficie](/images/manual/nodes/curve-on-surface.png)

**Para qué.** Una curva acostada sobre una superficie que sigue cada lomo: un camino sobre una cubierta, una costura
en una membrana.

**Cómo.** Dale puntos por su u y su v, desde **Punto más cercano en superficie** (*u v*) o con un **Punto** donde x es
u e y es v.

**Qué hace.**

| Entrada | Qué quiere decir |
|---|---|
| **superficie** | la superficie |
| **puntos** | los puntos, por su u y su v (de 0 a 1) |
| **sobre** | el nivel de los puntos que se unen; vacío: el último |
| **suave** | sí: suave por los puntos · no: recta sobre el mapa plano de la superficie |
| **cerrada** | sí: vuelve al primer punto |

**Trucos.**
- **Una diagonal de esquina a esquina** que sigue la forma: dos Puntos, `0 0 0` y `1 1 0`.

### Geodésica

![Geodésica](/images/manual/nodes/geodesic.png)

**Para qué.** El camino más corto entre dos puntos sobre una superficie, como un hilo tenso sobre ella. Los listones
puestos sobre geodésicas quedan rectos en su propio plano: por eso los usan las gridshells.

**Cómo.** Conecta la superficie, los puntos de inicio a **desde** y los de llegada a **hasta**: una llegada por cada
inicio.

**Qué hace.**

| Entrada | Qué quiere decir |
|---|---|
| **superficie** | la superficie |
| **desde**, **hasta** | los puntos de inicio y de llegada, una llegada por cada inicio |
| **mostrar** | las *curvas*, sus *largos*, los *cruces* (los nudos de una gridshell) o las *barras* entre cruces |
| **detalle** | la red gruesa que elige por qué lado de una loma va cada una (más: más seguro, y más lento) |

**Trucos.**
- **Una gridshell:** dos familias de geodésicas, de un borde al opuesto; sus *barras* van a **Análisis de barras**.

### Curvatura de superficie

![Curvatura de superficie](/images/manual/nodes/surface-curvature.png)

**Para qué.** Para saber si una superficie se puede hacer con chapa plana, y cuánto se curva.

**Cómo.** Conecta la superficie y elige **qué**: *desarrollable* responde sí o no en cada punto.

**Qué hace.**

| Entrada | Qué quiere decir |
|---|---|
| **superficie** | la superficie |
| **qué** | *gaussiana*: cero, se hace con chapa plana; positiva, como una cúpula; negativa, como una silla de montar · *media*: cuánto se curva · *desarrollable*: sí o no |
| **modo**, **cantidad u**, **cantidad v**, **u**, **v** | dónde, como en Puntos de superficie |

**Trucos.**
- Para ver la curvatura como colores sobre la superficie, usa el panel de la geometría (**Color → según un valor**).
- **Gaussiana** cerca de cero en todas partes: se puede **Desarrollar** sin estirarse.

### Invertir superficie

**Para qué.** Para voltear una superficie (su cara), o invertir o intercambiar su u y su v.

**Cómo.** Conecta la superficie y elige **qué**: *cara* hace que mire hacia el otro lado.

**Qué hace.**

| Entrada | Qué quiere decir |
|---|---|
| **superficie** | la superficie |
| **qué** | *cara* (mira hacia el otro lado) · *u* o *v* (esa dirección al revés) · *intercambiar u y v* (las filas pasan a ser columnas) |

**Trucos.**
- **Engrosar** crece hacia la cara: inviértela para que crezca hacia el otro lado.

### Intersección

![Intersección](/images/manual/nodes/intersection.png)

**Para qué.** Donde se cruzan dos geometrías: dos superficies dan las curvas del cruce; una curva y una superficie,
los puntos.

**Cómo.** Conecta una geometría a **a** y la otra a **b**.

**Qué hace.**

| Entrada | Qué quiere decir |
|---|---|
| **a** | una superficie o un cuerpo (o una curva) |
| **b** | otra superficie u otro cuerpo: con dos, las curvas del cruce; con una curva, los puntos |

**Trucos.**
- **Los bordes de losa de un volumen libre:** el volumen con planos horizontales, uno por piso (un **Rectángulo** en
  planta, movido por una **Serie**).

### Partir superficie

![Partir superficie](/images/manual/nodes/split-surface.png)

**Para qué.** Una superficie partida en trozos por curvas proyectadas sobre ella: una chapa perforada y sus recortes.

**Cómo.** Conecta la superficie y las curvas que la cortan. Se proyectan desde arriba, salvo que des otra
**dirección**.

**Qué hace.**

| Entrada | Qué quiere decir |
|---|---|
| **superficie** | la superficie |
| **curvas** | las curvas que la cortan, proyectadas desde **dirección** (desde arriba de fábrica) |
| **dirección** | desde dónde se proyectan las curvas |
| **qué** | *todos los trozos* (el más grande primero), *el más grande* (la chapa perforada) o *los demás* (los recortes) |

**Trucos.**
- **Una fachada perforada:** **Círculos** en los centros de una **Retícula**, su radio según un **Atractor**, y *el
  más grande*.
- Cada trozo se toma con **Elegir**.

### Booleana

![Booleana](/images/manual/nodes/boolean.png)

**Para qué.** Para unir, restar o intersecar cuerpos cerrados: un muro menos sus vanos, dos volúmenes en una sola
piel.

**Cómo.** Conecta los cuerpos cerrados a **a** y **b** y elige la **operación**: *diferencia* le quita **b** a **a**.

**Qué hace.**

| Entrada | Qué quiere decir |
|---|---|
| **a**, **b** | cuerpos cerrados (o varios) |
| **operación** | *unión*, *diferencia* (a menos b) o *intersección* |

**Trucos.**
- **Un muro con vanos:** el muro en **a**, las cajas de los vanos en **b**, *diferencia*.
- Los dos tienen que ser cerrados: un **Extruir** con **tapas**, una **Caja**, un **Prisma**.

### Desarrollar

![Desarrollar](/images/manual/nodes/unroll.png)

**Para qué.** Para estirar superficies sobre el plano y cortarlas de una plancha de metal, tablero o tela. Un cuerpo
de caras planas da su red, para recortar y plegar.

**Cómo.** Conecta las superficies (o un cuerpo de caras planas) a **geometría**. Salen planas, en fila.

**Qué hace.**

| Entrada | Qué quiere decir |
|---|---|
| **geometría** | superficies, una malla, o un cuerpo de caras planas (o una lista de ellos) |
| **qué** | las piezas *desarrolladas*, sus *contornos* para cortar, los *pliegues* de una red, o el *estiramiento* de una superficie no desarrollable |
| **colocar** | *en fila* o *en su lugar* |
| **separación** | entre piezas |

**Trucos.**
- Una superficie desarrollable se estira sin deformarse; una que no lo es, como una cúpula, se estira aproximada y
  dice cuánto se deforma.
- Los *contornos* van a **Acostar en planchas** para llenar las planchas, y de ahí al DXF para la cortadora.

## Estructuras sobre una superficie

### Diagrid

![Diagrid](/images/manual/nodes/diagrid.png)

**Para qué.** Una malla de barras diagonales sobre una superficie, en rombos: una torre, una cúpula, una cubierta.

**Cómo.** Conecta la superficie y escribe las **divisiones u** y **divisiones v**: cuántos rombos alrededor y hacia
arriba.

**Qué hace.**

| Entrada | Qué quiere decir |
|---|---|
| **superficie** | una torre, una cúpula, una cubierta |
| **divisiones u**, **divisiones v** | rombos en cada dirección |
| **qué** | las *diagonales*, los *cruces* (nudos) o los *anillos* por los nudos |
| **barras** | *rectas* o *curvas* que siguen la superficie |
| **anillos en** | los anillos a lo largo de *u* o de *v* |
| **seguidas** | sí: cada diagonal de punta a punta como una sola barra (una hélice en una torre) |
| **separación de capas** | (avanzada) las dos familias de diagonales en dos capas, una apoyada sobre la otra: la distancia entre sus ejes, la mitad hacia cada lado; `0`, se cruzan en los nudos |

**Trucos.**
- Con **Tubo** sobre las diagonales, la estructura; con **Tapa** sobre los anillos, las losas.
- **Diagonales que pasan una sobre la otra**, como en un diagrid de madera: **seguidas** en sí, y **separación de
  capas** el alto de una barra.

### Malla espacial

![Malla espacial](/images/manual/nodes/space-frame.png)

**Para qué.** Una estructura de dos capas sobre una superficie: el cordón superior sobre ella, el inferior corrido
medio módulo y bajado, y diagonales que los unen en pirámides. Cuatro patrones, de la cuadrada clásica a los
tetraedros y los hexágonos.

**Cómo.** Conecta la superficie, escribe las **divisiones** y el **canto**, y elige el **patrón**. Con **Tubo**, las
barras.

**Qué hace.**

| Entrada | Qué quiere decir |
|---|---|
| **superficie** | una cubierta, una bóveda, una torre |
| **divisiones u**, **divisiones v** | módulos en cada dirección |
| **canto** | la distancia entre los dos cordones (negativo: hacia el otro lado) |
| **qué** | todas las barras, un cordón, las diagonales, los cruces (arriba, abajo o todos) o los largos distintos |
| **patrón** | *cuadrada sobre cuadrada desplazada*: pirámides de base cuadrada, la más común; *cuadrada sobre diagonal*: una pirámide en módulos alternos, con el cordón inferior en diagonal (menos barras y nudos); *triangular sobre triangular*: tetraedros, la más rígida; *triangular sobre hexagonal*: un nudo bajo cada triángulo, el cordón inferior en hexágonos |

**Trucos.**
- **Los nudos:** *todos los cruces* en una **Esfera** como **centro**: las bolas donde se encuentran las barras.
- **Cuántos tipos de barra:** *largos distintos* da cada largo una vez (al milésimo). En una cubierta plana, los
  patrones cuadrados dan dos o tres; en una curva, muchos más. Para tener menos, divide para que los módulos salgan
  parejos, o aplana la curva.
- **¿Aguanta?:** las barras a **Análisis de barras**.

### Red de Chebyshev

![Red de Chebyshev](/images/manual/nodes/chebyshev-net.png)

**Para qué.** Cómo se acomoda una malla de listones al doblarse, o una tela al caer: cuadriláteros de cuatro lados
iguales. Para cubiertas de listones y gridshells.

**Cómo.** Conecta la superficie y escribe el **paso**: el largo del listón entre nudos. Crece desde el medio de la
superficie.

**Qué hace.**

| Entrada | Qué quiere decir |
|---|---|
| **superficie** | la forma que tienen que tomar los listones |
| **u**, **v** | el punto de partida |
| **paso** | el largo de cada lado, entre nudos |
| **cantidad** | nudos a cada lado del inicio |
| **ángulo**, **giro** | el ángulo entre los dos listones de partida, y su giro |
| **qué** | todos los listones, una familia, o los nudos |
| **separación de capas** | las dos familias en dos capas, como en una cubierta de listones real: la distancia entre sus ejes, la mitad hacia cada lado por la normal; `0`, se cruzan en los nudos |

**Trucos.**
- **Listones que miden todos lo mismo entre nudos:** esa es la gracia de esta red; lo que cambia es el ángulo.
- **Una cubierta de listones real** lleva una familia encima de la otra: dale a **separación de capas** el alto de un
  listón (con listones de 5 cm, `0,05`) y los listones a un **Tubo**. Los nudos quedan sobre la superficie: ahí va el
  perno.

### Hypar

![Hypar](/images/manual/nodes/hypar.png)

**Para qué.** Para plegar cada panel en un paraboloide hiperbólico: dos esquinas opuestas suben y el panel se vuelve
una silla de rectas, como un papel doblado por una diagonal.

**Cómo.** Conecta paneles de cuatro esquinas (una **Retícula**) a **paneles** y escribe la **elevación** en metros.

**Qué hace.**

| Entrada | Qué quiere decir |
|---|---|
| **paneles** | paneles de cuatro esquinas: una Retícula, rectángulos |
| **elevación** | cuánto suben dos esquinas opuestas, en metros; una para todos o una por panel |
| **esquinas** | qué dos esquinas suben |
| **mostrar** | la *pieza plegada*, la *pieza desplegada* para cortar, el *pliegue* o el *lado más largo* |

**Trucos.**
- **Un cielorraso que ondula:** la **elevación** sale de un **Atractor**, así los paneles se pliegan más cerca de un
  punto.
- La *pieza desplegada* va a **Acostar en planchas** para cortarla; el *pliegue* es la línea para marcar.

### Entrelazar

![Entrelazar](/images/manual/nodes/weave.png)

**Para qué.** Para tejer tiras que pasan por arriba y por abajo sobre las celdas de una forma, como una tela o un
canasto: una fachada tejida, un pabellón de canasto, un cielorraso de cintas, una lámpara.

**Cómo.** Conecta celdas a **forma**: una **Retícula** (sobre un rectángulo o sobre una superficie curva), un
**Voronoi**, una malla, una **Caja**. Sin tocar nada más, salen cintas.

**Qué hace.**

| Entrada | Qué quiere decir |
|---|---|
| **forma** | las caras sobre las que se teje: una Retícula (cuadrados, triángulos, hexágonos), un Voronoi, una malla |
| **elevación** | cuánto sube una tira sobre la cara en un cruce (y baja por debajo), en metros; 0: sola |
| **curvatura** | 0: cada tira recta de lado a lado; hasta 1: curvada alrededor de cada esquina, como los lazos de un nudo |
| **ancho** | de cada cinta, en metros; 0: solo |
| **mostrar** | las *cintas*, las *tiras* como curvas, las *tiras planas* (sin pasar por arriba y por abajo) o los *cruces* |

En el medio de cada lado se cruzan dos tiras, una arriba y otra abajo, y a lo largo de una tira siempre se turnan:
arriba, abajo, arriba. Eso es lo que sostiene una tela.

**Trucos.**
- **El dibujo sale de las celdas:** los cuadrados dan un tejido simple en diagonal; los triángulos, tres familias de
  tiras (el tejido triaxial de un canasto); los hexágonos, uno más abierto.
- **Sobre una forma cerrada las tiras no terminan:** una Caja tejida da cuatro anillos, y una Esfera, una pelota
  tejida.
- **Tiras redondas:** las *tiras* a un **Tubo**, para un cable o una varilla.
- **Más lazos, menos tela:** sube la **curvatura** de a poco.

### Costillas

![Costillas](/images/manual/nodes/ribs.png)

**Para qué.** Para cortar una forma en tablas paralelas cerradas contra una pared: un muro de costillas, un
cielorraso de listones, un banco rebanado. Mira
[Dibuja la forma y después córtala](/es/manual/key-ideas/draw-then-cut/).

**Cómo.** Conecta la forma y escribe cuántas costillas (**cantidad**) y su grosor (**grosor**).

**Qué hace.**

| Entrada | Qué quiere decir |
|---|---|
| **forma** | una superficie, una malla o un volumen |
| **cantidad**, **grosor** | cuántas costillas, y su grosor |
| **cortes** | *x*, *y*: costillas verticales · *z*: rebanadas horizontales |
| **fondo** | dónde está la pared de atrás |

**Trucos.**
- La receta [Un muro de costillas](/es/manual/recipes/rib-wall/) va de la forma dibujada a las tablas listas para
  cortar.

### Encajar en superficie

![Encajar en superficie](/images/manual/nodes/surface-morph.png)

**Para qué.** Para cubrir una superficie con un módulo: la superficie se divide en celdas que siguen su curva, y el
módulo se encaja en cada una, curvándose con ella.

**Cómo.** Conecta la superficie y el módulo, y escribe cuántas celdas (**cantidad u**, **cantidad v**). Sin módulo,
da las celdas mismas.

**Qué hace.**

| Entrada | Qué quiere decir |
|---|---|
| **geometría** | el módulo, dibujado en cualquier lugar; vacío: las celdas mismas |
| **superficie** | la superficie que se cubre |
| **cantidad u**, **cantidad v** | celdas en cada dirección |
| **alto** | cuánto sube la parte de arriba del módulo desde la superficie (negativo: hacia adentro) |
| **referencia** | una caja que representa al módulo; vacía: su propia caja envolvente |

**Trucos.**
- Las celdas vecinas comparten sus esquinas, así que no queda nada abierto entre módulos.

### Tubo

![Tubo](/images/manual/nodes/pipe.png)

**Para qué.** Una barra a lo largo de cada curva: redonda (barandas, cables), rectangular (vigas, montantes), con un
perfil que dibujas (una I, una L) o una cinta sin espesor. Con **vueltas**, la sección gira a lo largo de la curva:
una barra retorcida, una cuerda, una cinta de Möbius.

**Cómo.** Conecta las curvas y escribe el **radio**. Para una viga, elige **sección** *rectangular* y escribe su
**ancho** y su **alto**.

**Qué hace.**

| Entrada | Qué quiere decir |
|---|---|
| **curvas** | las curvas |
| **sección** | *redonda*, *rectangular*, *perfil* o *cinta* |
| **radio**, **lados** | para secciones redondas |
| **ancho**, **alto** | para las rectangulares (la cinta, solo el ancho) |
| **perfil** | una curva dibujada alrededor del origen, en planta |
| **giro**, **tapas** | girar la sección; cerrar los extremos |
| **vueltas** | vueltas de la sección a lo largo de la curva; 0,5, media vuelta |

**Trucos.**
- **Una cinta de Möbius:** un **Círculo**, **sección** *cinta* y **vueltas** 0,5. Con 1,5 o 2,5, más medias vueltas.
- **Una cuerda:** un perfil acanalado (un círculo con ondas: **Serie**, **Fórmula** y **Curva por puntos**, o dibujado
  con **Curva dibujada**) y varias **vueltas**.
- **Una columna retorcida:** *rectangular* sobre una **Línea** vertical, con 0,25 o 0,5 vueltas.
- Para fundir todas las barras en una sola piel con nudos suaves, usa **Tubos**.

### Tubos

![Tubos](/images/manual/nodes/pipes.png)

**Para qué.** Un tubo alrededor de cada línea, todos fundidos en una sola piel con empalmes suaves en los nudos: una
sola estructura escultórica.

**Cómo.** Conecta las líneas (las **Aristas** de una forma, un **Diagrid**) y escribe el **radio**.

**Qué hace.**

| Entrada | Qué quiere decir |
|---|---|
| **curvas** | las líneas |
| **radio** | de los tubos |
| **empalme** | cuánto se rellenan los nudos; `0`: nada; vacío: la mitad del radio |
| **detalle** | más es más fino y más lento |

**Trucos.**
- Da una sola malla cerrada: lista para imprimir en 3D (revísala antes con **Revisar impresión**).
