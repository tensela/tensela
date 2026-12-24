---
title: Transformar
description: "Mover, girar, escalar, colocar, orientar, encajar, torcer, engrosar y enmarcar: todo lo que cambia dónde está una geometría y qué forma toma."
---

Transformar toma una geometría y cambia dónde está o qué forma tiene: copias a lo largo de una fachada,
quiebrasoles que giran, módulos que se curvan sobre una superficie. Estos nodos son rojo teja en el lienzo.

**Cada transformación trabaja sobre cada elemento.** Un Mover con una distancia que viene de una Serie de 6 valores da
6 copias; un Escalar cuyo factor viene de un Atractor achica cada panel según su propia medida.

## Llevarla a otro lugar

### Mover

![Mover](/images/manual/nodes/move.png)

**Para qué.** Llevar cada elemento a otro lugar: un piso más arriba, adelante de una fachada, a otro punto.

**Cómo.** Conecta la geometría a **geometría** y escribe una **distancia**: sube esos metros. Para otra dirección,
escribe también el **vector** (`1 0 0` es el este).

**Qué hace.**

| Entrada | Qué quiere decir |
|---|---|
| **geometría** | lo que se mueve |
| **modo** | *vector* (hacia dónde y cuánto) o *de un punto a otro* (lo que está en **desde** termina en **hasta**) |
| **vector** | hacia dónde; hacia arriba de fábrica (`0 0 1`) |
| **distancia** | si la das, el vector solo marca la dirección: `3` sube 3 m |
| **desde**, **hasta** | el punto base y dónde termina (*de un punto a otro*) |

**Trucos.**
- Para subir algo sin escribir coordenadas, da solo una **distancia**: sube.
- **Los pisos a partir de una losa:** las alturas de una **Serie** en **distancia** dan una copia por piso, con el
  nombre del nivel de la Serie, como en la receta [Una torre que gira](/es/manual/recipes/twisting-tower/).
- **Para llevar una pieza a un lugar**, *de un punto a otro*, con **desde** en su base (un **Centro**, una esquina) y
  **hasta** en el lugar.

### Colocar

![Colocar](/images/manual/nodes/place.png)

**Para qué.** Poner una pieza en cada punto, girada: un quiebrasol en cada panel, una columna en cada cruce.

**Cómo.** Dibuja la pieza alrededor del origen (una **Caja** ya viene centrada), conéctala a **geometría**, y conecta
los puntos a **en**: los centros de una **Retícula**, los puntos de una **Serie**.

**Qué hace.**

| Entrada | Qué quiere decir |
|---|---|
| **geometría** | la pieza, dibujada alrededor del origen |
| **en** | los puntos donde van las copias |
| **giro** | grados, uno para todas o uno por punto |
| **eje** | sobre qué gira: *vertical*, *x* o *y* |

**Trucos.**
- Una **Caja** está centrada en el origen, así que gira sobre su propio centro. Mira [Tu primer proyecto](/es/manual/getting-started/first-project/).
- **Quiebrasoles que se abren cerca de un punto:** el **giro** sale de un **Atractor**, un ángulo por panel.

### Orientar

![Orientar](/images/manual/nodes/orient.png)

**Para qué.** Llevar una pieza a otros lugares girándola hacia su dirección y su normal: un módulo en cada punto de
una superficie, una pieza a lo largo de una curva. Conserva forma y tamaño.

**Cómo.** Conecta la pieza a **geometría** y los lugares a **hasta**. Sobre una superficie, conecta sus normales (de
**Puntos de superficie** con *qué: normales*) a **normal hasta**; a lo largo de una curva, su **Tangente** a
**dirección hasta**.

**Qué hace.**

| Entrada | Qué quiere decir |
|---|---|
| **geometría** | la pieza |
| **desde** | el punto de la pieza que va a **hasta** (su base, una esquina); el origen de fábrica |
| **dirección desde**, **normal desde** | hacia dónde mira la pieza a lo largo (su x) y qué es arriba en ella |
| **hasta** | adónde va: un punto, o muchos (una copia en cada uno) |
| **dirección hasta** | hacia dónde mira su x ahí (unas tangentes); vacío: la x del mundo acostada en el lugar |
| **normal hasta** | qué es arriba ahí (las normales de una superficie) |

**Trucos.**
- Dibuja la pieza parada sobre el origen, mirando hacia x: así **desde**, **dirección desde** y **normal desde**
  quedan como están.
- **Orientar** conserva la pieza tal cual; para que se curve con una superficie, usa **Encajar en superficie**.

### Girar

![Girar](/images/manual/nodes/rotate.png)

**Para qué.** Girar cada elemento alrededor de un eje: vertical, x, y o cualquier dirección, por un centro.

**Cómo.** Conecta la geometría, escribe los **grados** y elige el **eje**. Gira alrededor del origen, salvo que des un
**centro**.

**Qué hace.**

| Entrada | Qué quiere decir |
|---|---|
| **geometría** | lo que gira |
| **grados** | cuánto gira (positivo: en sentido antihorario, mirando desde la punta del eje) |
| **eje** | *vertical*, *x*, *y* o *dirección* (una bisagra, la pendiente de una cubierta) |
| **centro** | un punto por donde pasa el eje |
| **dirección** | la dirección del eje, para *dirección* (un vector, o uno por elemento) |

**Trucos.**
- **Cada elemento sobre su propio centro:** conecta un **Centro** de la misma geometría a **centro**.
- **Un edificio girado en su terreno:** *vertical*, con el **centro** en una esquina del terreno.

### Proyectar

![Proyectar](/images/manual/nodes/project.png)

**Para qué.** Llevar una geometría plana a una altura: su huella en el suelo, o en otro nivel.

**Cómo.** Conecta la geometría. Baja plana al suelo; para aplanarla en otro nivel, escribe esa altura en **a la altura**.

**Qué hace.**

| Entrada | Qué quiere decir |
|---|---|
| **geometría** | lo que se aplana |
| **a la altura** | la altura a la que queda (`0`: el suelo) |

**Trucos.**
- **La huella de un edificio**, para medirla o para dibujar la planta de ubicación: proyecta su volumen y saca su
  **Área**.

## Cambiar su tamaño

### Escalar

![Escalar](/images/manual/nodes/scale.png)

**Para qué.** Agrandar o achicar cada elemento: paneles que se achican hacia un punto, una copia más pequeña.

**Cómo.** Conecta la geometría y escribe el **factor**: `0.5` la reduce a la mitad, `2` la duplica. Cada elemento se
achica sobre su propio centro.

**Qué hace.**

| Entrada | Qué quiere decir |
|---|---|
| **geometría** | lo que cambia de tamaño |
| **factor** | más de 1 agranda, menos de 1 achica |
| **centro** | vacío: cada elemento sobre su propio centro; un punto: todos sobre ese punto |

**Trucos.**
- **Aberturas que crecen cerca de un punto:** el **factor** sale de un **Atractor** con **cerca** `0.8` y **lejos**
  `0.2`.
- Para escalar en una sola dirección, usa **Escalar por ejes**.

### Escalar por ejes

![Escalar por ejes](/images/manual/nodes/scale-by-axis.png)

**Para qué.** Escalar distinto en x, y y z: un piso que se estira a lo ancho, una losa que se adelgaza.

**Cómo.** Conecta la geometría y cambia solo el factor que necesitas: **z** `0.5` la deja a la mitad de alta, y x e y
quedan en `1`.

**Qué hace.**

| Entrada | Qué quiere decir |
|---|---|
| **geometría** | lo que cambia de tamaño |
| **x**, **y**, **z** | el factor en cada dirección: más de 1 estira, menos de 1 achica |
| **centro** | vacío: cada elemento sobre su propio centro |

**Trucos.**
- **Pisos que se angostan a medida que suben:** **x** sale de una **Serie** que va de `1` a `0.6` (modo *entre
  dos*), un factor por piso.

## Cambiar su forma

### Torcer

![Torcer](/images/manual/nodes/twist.png)

**Para qué.** Torcer una geometría alrededor de un eje vertical: abajo queda quieta, arriba gira. Una torre que se
retuerce.

**Cómo.** Conecta la geometría (un volumen alto, o todos los pisos de una torre) y escribe los **grados** que gira
arriba.

**Qué hace.**

| Entrada | Qué quiere decir |
|---|---|
| **geometría** | lo que se tuerce |
| **grados** | cuánto gira arriba (abajo no gira) |
| **centro** | por dónde pasa el eje vertical |
| **desde** | a qué altura empieza a torcerse, de 0 (abajo) a 1 (arriba) |

**Trucos.**
- **Piso por piso** da más control: un **Girar** cuyos **grados** salen de una **Serie**, como en la receta
  [Una torre que gira](/es/manual/recipes/twisting-tower/).
- Con **desde** `0.5`, la mitad de abajo queda derecha: un basamento con una torre que se retuerce encima.

### Encajar módulo

![Encajar módulo](/images/manual/nodes/morph.png)

**Para qué.** Encajar un módulo en cada celda, curvándose con ella: lo que llena la caja del módulo llena la celda,
por torcida que esté.

**Cómo.** Dibuja un módulo en cualquier lugar y conéctalo a **geometría**. Conecta las celdas a **celdas**: los
paneles de una **Retícula**, los bloques de un **Engrosar**, o cajas.

**Qué hace.**

| Entrada | Qué quiere decir |
|---|---|
| **geometría** | el módulo: una pieza dibujada en cualquier lugar; su caja envolvente pasa a ser cada celda |
| **celdas** | las celdas: cajas, bloques (de Engrosar), paneles de una Retícula, u ocho esquinas movidas una por una |
| **alto** | para paneles: cuánto sube la celda desde el panel |
| **referencia** | una caja que representa al módulo; vacía: la caja envolvente del propio módulo |

**Trucos.**
- Sobre una superficie curva, **Encajar en superficie** divide la superficie y encaja el módulo en un solo paso.
- **Un módulo con aire alrededor:** da una caja de **referencia** más grande, así el módulo no toca los bordes de cada
  celda.

### Engrosar

![Engrosar](/images/manual/nodes/thicken.png)

**Para qué.** Darle espesor a cada rectángulo, un bloque, o a una superficie: losas, paneles con espesor, muros.

**Cómo.** Conecta los rectángulos (o una superficie) a **rectángulo** y escribe el **espesor**.

**Qué hace.**

| Entrada | Qué quiere decir |
|---|---|
| **rectángulo** | los rectángulos o la superficie |
| **espesor** | positivo hacia afuera, negativo hacia adentro |

**Trucos.**
- Crece hacia la cara de la superficie: para que crezca hacia el otro lado, da un espesor negativo o invierte la
  superficie.
- **Paneles de fachada con espesor:** los paneles de una **Retícula** en Engrosar; después, un **Encajar módulo**
  puede encajar un módulo en cada bloque.

### Marco

![Marco](/images/manual/nodes/frame.png)

**Para qué.** Un marco con una abertura en cada panel, o solo la abertura (el vidrio). Aberturas que crecen según un
atractor dan una fachada que respira.

**Cómo.** Conecta los paneles (de una **Retícula**) a **panel** y escribe la **abertura**: `0.5` deja una abertura de
la mitad del panel.

**Qué hace.**

| Entrada | Qué quiere decir |
|---|---|
| **panel** | los paneles |
| **abertura** | la abertura respecto del panel, de 0 (cerrado) a 1 |
| **espesor** | `0`: un marco plano |
| **ancho** | el ancho del marco en metros, igual en todo el borde, en vez de la abertura |
| **salida** | el *marco*, o el *hueco* (el rectángulo de adentro: el vidrio) |

**Trucos.**
- **Una fachada que respira:** la **abertura** sale de un **Atractor**, como en la receta
  [Una fachada que respira](/es/manual/recipes/breathing-facade/).
- **Marco y vidrio por separado:** dos Marco con los mismos paneles, uno con **salida** *marco* y el otro *hueco*,
  cada uno con su color.

## Vestir sus caras

### Imagen sobre las caras

![Imagen sobre las caras](/images/manual/nodes/image-on-faces.png)

**Para qué.** Poner una imagen sobre una geometría sin cambiar su forma: una foto repartida entre los paños de una
fachada o las lamas de un quiebrasol, una impresión en cada panel, el arte de un stand, un ladrillo a su tamaño real.

**Cómo.** Conecta lo que lleva la imagen a **geometría** y elige el **archivo**. Se ve en los estilos **Estudio** y
**Maqueta** de la vista 3D.

**Qué hace.**

| Entrada | Qué quiere decir |
|---|---|
| **geometría** | lo que lleva la imagen: una superficie, una malla, un cuerpo o unos paneles |
| **archivo** | la imagen (PNG, JPG…). Queda fuera del proyecto: guárdala en su misma carpeta |
| **reparto** | **sobre todo el conjunto**: cada pieza toma su parte. **En cada pieza**: la imagen entera en cada una. **Repetido**: a su tamaño real, como un material. **Sobre su red plana**: dibujada en la pieza desplegada (mira los trucos) |
| **plano** | desde dónde se pone. **Automático**: por el lado más plano. **Siguiendo la superficie**: acompaña su curva |
| **ajuste** | **cubrir**: sin deformar, recorta lo que sobra. **Estirar**: la deforma hasta calzar. **Entera**: con margen |
| **escala** | más grande (2, el doble) o más chica, desde su centro |
| **ancho** | con **repetido**: cuántos metros mide la imagen de ancho, en la realidad |
| **a lo ancho**, **hacia arriba** | metros que se corre; en negativo, a la izquierda y hacia abajo |
| **girar** | grados, en sentido contrario al reloj |
| **espejar** | la da vuelta, de izquierda a derecha o de arriba abajo (en Más ajustes) |
| **caras** | cuáles la llevan: todas, solo el frente, frente y fondo, los muros, o pisos y techos (en Más ajustes) |

**Trucos.**
- **Ponlo al final.** Mover, Girar, Escalar, Escalar por ejes, Torcer y Orientar conservan la imagen; un nodo que
  cambia la forma la quita.
- **Para trabajar más liviano**, apaga **Imágenes** en el botón del estilo: cada pieza se ve con su color.
- **Un ladrillo a tamaño real:** fotografía cuatro ladrillos de 25 cm seguidos, elige **repetido** y pon **ancho** en 1.
  Con **plano** en **automático**, cada muro lo lleva en su propio plano, con las hiladas a nivel.
- **Un valor por pieza:** conecta una lista a **girar**, **escala**, **a lo ancho** o **hacia arriba**, y cada panel
  lleva la imagen a su manera.
- **En una superficie curva**, usa **siguiendo la superficie**: así la imagen no se estira en los costados.
- **Donde la imagen es transparente** se ve el color de la pieza.
- **Un arte distinto en cada cara, en una sola imagen:** con el cuerpo a la vista, **Archivo → Exportar → Plantilla para
  el arte** lo despliega a tamaño real. Dibuja encima, guarda la página entera como imagen y cárgala con **reparto** en
  *sobre su red plana*: cada cara recibe lo suyo, y un dibujo puede doblar la esquina sin cortarse
  ([Exportar](/es/manual/window/export/#la-plantilla-para-el-arte)).
- **Para verla armarse con su arte**, pon una **Red para plegar** (*plegada*, **lugar** *en su lugar*) entre el cuerpo y
  la imagen, y mueve su **instante**. Es la misma imagen: no hay que acomodarla otra vez.
- **Para renderizar**, exporta a **Blender (.blend)** o a **OBJ**: la imagen va puesta como la ves
  ([Exportar](/es/manual/window/export/#la-imagen-de-las-caras)).

## Direcciones

### Vector

![Vector](/images/manual/nodes/vector.png)

**Para qué.** Una dirección con su largo, para usar donde va un punto o una dirección: en Mover, Línea por dirección,
Girar.

**Cómo.** Elige el **modo** y llena solo lo que pide: *x, y, z* para escribirlo, *eje* para ir a lo largo de uno, *de
un punto a otro* para ir de un punto a otro.

**Qué hace.**

| Modo | Lo que da |
|---|---|
| *x, y, z* | escrito en **x**, **y**, **z** |
| *eje* | a lo largo de x, y o z (**eje**) |
| *de un punto a otro* | de **desde** a **hasta** |
| *unitario*, *a un largo* | la misma dirección que **base**, de largo 1 o del **largo** que des |
| *multiplicar* | **base** por un **factor** (negativo lo invierte) |
| *sumar*, *invertir*, *perpendicular* | **base** y **otro** sumados, **base** al revés, o perpendicular a los dos |

**Trucos.**
- **La dirección de un punto a otro, de 1 m de largo:** *de un punto a otro*, y después un segundo Vector en modo
  *unitario*.
- **Una dirección a lo largo de las curvas de nivel de una pendiente:** *perpendicular* de la pendiente y la vertical
  (`0 0 1`, el **otro** de fábrica).
