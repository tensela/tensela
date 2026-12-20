---
title: Madera
description: Las casas de madera como material de proyecto. Muros de entramado ligero sobre una planta, con sus vanos y su placa, partidos en paneles de taller con sus planos de armado; entrepisos de viguetas encima; techos sobre cualquier planta, en cabios o en cerchas, con sus lucernarios, buhardillas y correas; y paneles de madera contralaminada (CLT) para los muros, la losa y los faldones de un techo. En las escuadrías y los largos que se venden, con la lista de piezas, qué comprar, los m³, y cada pieza a IFC.
---

## Para qué

Para proyectar casas de madera y saber de qué están hechas. Una vivienda de uno o dos niveles en entramado ligero,
como se arma en un taller: muros de montantes a su separación, con sus vanos, sus travesaños y su placa, partidos en
paneles que se pueden transportar, cada uno dibujado para armarlo; el entrepiso de viguetas encima; el techo, a varias
aguas o con hastiales sobre cualquier planta, en cabios o en cerchas, con sus lucernarios, sus buhardillas y lo que va
encima; o la misma casa en paneles de madera contralaminada (CLT), para comparar. Todo lo que dibuja viene en las escuadrías y los largos que
se venden, y lo cuenta: cada pieza por su marca, qué comprar y los m³.

Es una herramienta para proyectar y contar, no un cálculo: las escuadrías y las luces las revisa quien construye, con
las reglas del lugar.

Es una extensión: no viene con Tensela. Descárgala desde su página en [Extensiones](/es/extensions/timber/) e
instálala con **Extensiones → Gestionar extensiones… → Instalar desde un archivo…**. Necesita Tensela 1.1 o
posterior (a IFC con un tipo, un número y un material para cada pieza, la 1.1.3; el techo como techo con cada cercha
junta, y qué es cada pieza, la 1.1.4).

## Cómo

1. **Extensiones → Madera → Madera: abrir la casa (entramado y CLT).** Se abre un proyecto nuevo con una casa de un
   nivel, de 8 por 4 m, en entramado con su puerta, sus ventanas y su techo a varias aguas en cerchas, y al lado la
   misma casa en CLT. Mueve su **largo** y su **ancho** en Valores: los vanos, los techos y la casa de CLT la siguen.
2. **Extensiones → Madera → Panel: Madera: piezas** y haz clic en cada casa: sus piezas, qué comprar y sus m³.
3. **Extensiones → Madera → Madera: abrir la casa en L (techo en cabios)**: su techo con una limahoya, una buhardilla
   y un lucernario, y listones encima. Mueve su **pendiente**.
4. **Extensiones → Madera → Madera: abrir la vivienda en módulos**: una vivienda de paneles de taller que crece de 32 a
   64 m² con un deslizador.
4. En un proyecto tuyo: agrega un **Entramado** (Tab, «entramado»; está con los nodos de Fabricación). Sin **base**,
   dibuja los muros de un rectángulo de **largo** × **ancho**. Conecta una curva a **base** (un **Rectángulo**, una
   polilínea, varias líneas) y los muros la siguen, con sus esquinas y sus encuentros en T.
5. **vanos**: **Puntos** sobre los muros, donde va el medio de cada uno, juntos con un **Juntar**; **ancho de vano**,
   **alto de vano** y **antepecho**, uno para todos o uno para cada uno («0,9; 1,2»).
6. Agrega un **Entrepiso** sobre la misma planta: apoya en los muros, con sus viguetas por la luz más corta. Y unos
   **Paneles CLT** sobre la misma planta para la casa en CLT.
7. Para el techo, una **Cubierta** sobre la misma planta: su **pendiente**, su **alero**, y en **estructura**,
   *cabios* o *cerchas*. Después, si los quieres, unas **Aberturas del techo** (conecta la cubierta a su **techo**, y
   **Puntos** en **lucernarios** o **buhardillas**) y un **Encima del techo** (correas, listones o placa). Cada uno da
   toda la cubierta con lo que suma: oculta los de antes.
8. **Archivo → Exportar → IFC**: cada pieza como un elemento propio, de su tipo y de su material.

## Qué hace

![Los muros de una casa, con sus vanos](/images/manual/extensions/timber-frame.png)

**Entramado.** En cada muro la solera inferior, las dos soleras superiores y los montantes a su **separación** (0,60
o 0,40 m), todos desde la primera esquina para que las planchas caigan sobre un montante. En las esquinas, tres
montantes; donde un muro llega a otro, dos montantes de respaldo en este y su segunda solera por encima del otro muro,
para atarlos. Alrededor de cada vano sus montantes enteros, sus jambas, su dintel, sus montantes cortos arriba y
abajo, y el antepecho de una ventana. Los travesaños a media altura y donde va la junta de la placa. La placa, afuera,
en planchas enteras de 1,22 × 2,44 cortadas en los vanos.

![Los paneles de taller acostados, cada uno numerado para armarlo](/images/manual/extensions/timber-drawings.png)

**Paneles de taller y planos de armado.** Cada muro se parte en paneles de hasta **largo de panel** (2,40 m como
viene), con la junta sobre un montante, nunca a través de un vano. **qué** → *paneles de taller* muestra cada uno como
un cuerpo; *planos de armado* los acuesta, uno al lado del otro, cada uno con su nombre, su tamaño y sus piezas
numeradas por su marca, para exportarlos a un archivo de corte (SVG o DXF) y llevarlos al taller.

![Un entrepiso de viguetas con un hueco para una escalera](/images/manual/extensions/timber-floor.png)

**Entrepiso.** Sobre una planta cerrada con sus lados en ángulo recto: las vigas de borde alrededor, las viguetas a
su **separación** por la luz más corta (o la más larga), su altura según la luz si la dejas vacía, los bloqueos al
medio (una fila hasta 4 m, dos o más si es mayor), la placa de piso de 18 mm encima, cada junta sobre una vigueta. Un
**hueco** para una escalera lleva sus viguetas dobles a los lados, sus cabezales y sus viguetas cortas. **apoyos**: una
línea donde un muro o una viga sostiene las viguetas al medio, para que la luz sea más corta ahí.

![Una casa en CLT con un techo a cuatro aguas](/images/manual/extensions/timber-clt.png)

![Un techo en cerchas sobre una L: las cerchas donde la luz está entera, las puntas y la esquina en cabios](/images/manual/extensions/timber-roof.png)

**Cubierta.** Sobre la planta de los muros, todos los faldones con la misma **pendiente** y hasta el **alero**. *A
varias aguas*, sobre cualquier planta y con cualquier ángulo: una limatesa sobre cada esquina saliente, una limahoya
sobre cada entrante, y las cumbreras donde los faldones se juntan arriba; o *con hastiales*, sus puntas cortas como
muros hasta la cumbrera. En **estructura**:

- *cabios*: la cumbrera y las limas un alto más; los cabios a su **separación**, cada uno con su rebaje sobre los
  muros; los cabios de lima de todos los largos, cortados al ángulo de la limatesa o la limahoya; los tirantes o los
  collarines; y los montantes de los hastiales;
- *cerchas*: Fink, Howe, Pratt o pendolón, donde la luz está entera, con cartelas o placas dentadas en los nudos; las
  puntas a varias aguas y las esquinas en cabios, como en obra, con las limatesas colgadas de una cercha doble;
- *solo la forma*: sus faldones como caras planas, para un material, un estudio de sol o los paneles de un techo de
  CLT.

![Los planos de las cerchas, cada una distinta, con sus piezas numeradas](/images/manual/extensions/timber-roof-drawings-es.png)

**qué** → *planos de las cerchas* acuesta cada cercha distinta al lado de la cubierta, con cuántas son y sus piezas
numeradas por su marca, para llevar al taller o exportar para cortar.

![Un techo en cabios con un lucernario y una buhardilla](/images/manual/extensions/timber-roof-openings.png)

**Aberturas del techo.** Lucernarios y buhardillas sobre una cubierta, cada uno en un **Punto** en planta. Los cabios
que cortan terminan en brochales dobles, con un cabio doble a cada lado; con cerchas, las cerchas que estorban dejan su
lugar a cabios. Cada buhardilla se apoya en su hueco, con su muro de frente y su ventana, sus muros laterales y su
techo a dos aguas (que se junta con la cubierta en dos limahoyas) o de un agua.

**Encima del techo.** Lo que va sobre los cabios o las cerchas: *correas* para chapa (cada 0,90 m), *listones* para
teja (cada 0,34 m) o *placa* en planchas de fenólico u OSB, en hileras con sus juntas sobre los cabios. Se reparten
parejos faldón arriba, se cortan en las limatesas y las limahoyas y alrededor de las aberturas, cubren los techos de
las buhardillas, y se empalman sobre un cabio cuando pasan del largo que se vende. Los recortes de las planchas se
juntan, como en obra.

Los tres van uno después del otro, en cualquier orden, y cada uno da toda la cubierta: pon dos Encima del techo sobre
una misma cubierta para comparar chapa y teja. Mueve la pendiente o la planta de la Cubierta, y todo lo que viene
después la sigue.

**Paneles CLT.** Los muros y la losa de madera contralaminada sobre la misma planta, con sus vanos recortados. Un muro
más largo que el **largo de panel** (12 m como viene) va en paneles iguales, con sus juntas lejos de los vanos; la
losa en tiras todas iguales, tan anchas como lleva un camión (**ancho de panel**, 2,95 m). **techo**: una superficie o
una malla de caras planas (una **Superficie por secciones** del alero y la cumbrera, sin *suave*, da un techo a cuatro
aguas), cada cara plana un faldón con sus paneles en tiras que bajan por él. Cada panel tiene su nombre (P1, P2…), su
espesor y sus capas (3, 5 o 7), y **qué** → *contornos para cortar* acuesta cada uno con sus vanos, para cortarlo.

### Sus entradas

**Entramado**

| Entrada | |
|---|---|
| **base** | vacía: un rectángulo de largo × ancho · una curva: la planta de los muros, abierta o cerrada, con sus ejes sobre ella · varias curvas: varios muros |
| **interiores** | los muros interiores: curvas, con sus puntas sobre los muros de afuera o entre ellos |
| **vanos** | puntos sobre los muros, donde va el medio de cada vano |
| **ancho de vano**, **alto de vano**, **antepecho** | uno para todos o uno para cada uno («0,9; 1,2»); un antepecho de 0 es una puerta |
| **largo**, **ancho** | el rectángulo cuando no hay base |
| **alto** | de los muros, desde el pie de la solera inferior hasta arriba de la segunda solera (2,44, el alto de una plancha) |
| **separación** | entre montantes: 0,60 o 0,40 |
| **largo de panel** | el panel de taller más largo (2,40); vacío o 0: cada muro en uno |
| **serie** | *45 × 95 · 2,45–6,00* o *38 × 89 · 2,44–4,88*: la escuadría de sus piezas y los largos que se venden |
| **escuadría**, **largos** | los tuyos, en lugar de los de la serie |
| **placa** | *afuera* o *ninguno* · **plancha**: su tamaño y espesor, si no es 1,22 × 2,44 × 11,1 mm |
| **travesaños** | *a media altura* o *ninguno* |
| **qué** | *todas las piezas* · *estructura* (sin la placa) · *montantes*, *soleras*, *alrededor de los vanos*, *travesaños*, *placa* · *ejes* · *contorno* · *paneles de taller* · *planos de armado* |

**Entrepiso**

| Entrada | |
|---|---|
| **base** | vacía: un rectángulo · una curva cerrada con sus lados en ángulo recto: la planta de los muros de abajo |
| **apoyos** | líneas atravesadas a las viguetas, donde las sostiene un muro o una viga |
| **hueco** | una curva cerrada dentro del entrepiso, para una escalera |
| **alto** | donde apoya: la cara de abajo de las viguetas, sobre los muros (2,44) |
| **dirección** | *la luz más corta* o *la luz más larga* |
| **separación**, **altura de vigueta** | 0,40 como viene; la altura, vacía: un veinteavo de la luz, en las alturas que se venden |
| **serie**, **largos**, **espesor de muro** | como en el Entramado; el entrepiso llega a la cara de afuera de los muros |
| **placa de piso** | *encima* o *ninguno* · **plancha**: su tamaño, si no es 1,22 × 2,44 × 18 mm |
| **bloqueos** | *según la luz* o *ninguno* |
| **qué** | *todas las piezas*, *estructura*, *viguetas*, *vigas de borde*, *alrededor del hueco*, *bloqueos*, *placa de piso*, *ejes*, *contorno* |

**Paneles CLT**

| Entrada | |
|---|---|
| **base**, **interiores**, **vanos**… | como en el Entramado |
| **hueco** | curvas cerradas recortadas de la losa |
| **techo** | una superficie o una malla de caras planas: los faldones de un techo |
| **elementos** | *muros y losa*, *muros*, *losa* o *ninguno* (solo el techo) |
| **espesor de muro**, **espesor de losa** | 0,10 y 0,14 como vienen |
| **ancho de panel**, **largo de panel** | el panel más ancho y el más largo que se pueden transportar |
| **dirección** | de las tiras de la losa |
| **qué** | *todos los paneles*, *muros*, *losa*, *techo*, *juntas*, *contornos para cortar* |

**Cubierta**

| Entrada | |
|---|---|
| **base** | vacía: un rectángulo de largo × ancho · una curva cerrada: la planta de los muros de abajo, de cualquier ángulo · varias: una cubierta en cada una |
| **alto** | donde apoya: arriba de los muros (2,44) |
| **forma** | *a varias aguas* o *con hastiales* |
| **pendiente** | en grados: de 15 a 20 para chapa, de 30 a 45 para teja |
| **alero** | fuera de la línea de los muros, en metros (0,40) |
| **estructura** | *cabios*, *cerchas* o *solo la forma* |
| **separación** | de los cabios o las cerchas: 0,40 o 0,60 para cabios, 0,60 o 1,20 para cerchas |
| **alto de los cabios** | vacío: según el cabio más largo, en las alturas que se venden · un número: el tuyo |
| **serie**, **largos** | como en el Entramado |
| **tirantes** | con cabios: *tirantes en el apoyo*, *collarines* o *ninguno* |
| **cercha**, **uniones** | con cerchas: *Fink*, *Howe*, *Pratt* o *pendolón*; *cartelas* o *placas dentadas* |
| **qué** | *todas las piezas* · *cabios*, *cerchas*, *cumbrera y limas*, *tirantes y collarines*, *montantes de hastial*, *cartelas o placas* · *planos de las cerchas* · *ejes* · *faldones*, *hastiales*, *faldones y hastiales* · *líneas*, *cumbreras*, *limatesas*, *limahoyas*, *aleros* |

**Aberturas del techo**

| Entrada | |
|---|---|
| **techo** | una Cubierta, o unas Aberturas del techo o un Encima del techo después de ella |
| **lucernarios** | puntos en planta: donde va el medio de cada lucernario |
| **ancho de lucernario**, **largo de lucernario** | a lo largo del alero y faldón abajo (0,8 y 1,2), uno para todos o uno para cada uno |
| **buhardillas** | puntos en planta: el medio del muro de frente de cada buhardilla |
| **ancho de buhardilla**, **alto de buhardilla** | entre sus muros laterales (1,4) y de su muro de frente (1,1) |
| **techo de buhardilla**, **pendiente de buhardilla** | *a dos aguas* o *de un agua*; vacía: la de la cubierta, o 15° de un agua |
| **qué** | como en la Cubierta, y *vanos* (sus brochales, cabios dobles y buhardillas), *encima* y *vidrio* |

**Encima del techo**

| Entrada | |
|---|---|
| **techo** | una Cubierta, o unas Aberturas del techo o un Encima del techo después de ella |
| **encima** | *correas*, *listones*, *placa* o *ninguno* |
| **separación de correas y listones** | vacía: 0,90 para correas y 0,34 para listones |
| **qué** | como en las Aberturas del techo |

### La lista de piezas

**Extensiones → Madera → Panel: Madera: piezas** muestra la lista del Entramado, el Entrepiso, los Paneles CLT o el
techo que elijas en el lienzo, y cambia a medida que los cambias. Cuenta todas las piezas, muestre lo que muestre el nodo:

- **cada pieza por su marca** (la misma marca, la misma pieza): su escuadría, su largo, cuántas y sus m³;
- **las planchas**, enteras;
- **para comprar**: cada pieza del largo más corto que se vende y la contiene, y las cortas (los travesaños) de lo que
  sobra de las otras;
- **los cortes** de las puntas de cada pieza de un techo, en grados: vistos de costado y, después de una barra, vistos
  desde arriba (el corte contra una limatesa o una limahoya); «40 · 40/52,5» es un cabio de limatesa, a plomo en el
  alero, a plomo y en ángulo en la limatesa;
- **los colgadores metálicos**, por tamaño, fuera de los totales: los de los brochales y los cabios cortados, los
  oblicuos de los cabios de lima, los de las limatesas en una cercha doble, y los del entrepiso alrededor de su hueco;
- **los paneles CLT**, uno por uno, con su espesor, sus capas y sus m³;
- **los totales**: las piezas y los m³, y los m³ para comprar con las planchas enteras.

**Guardar como CSV…** la escribe para una planilla; **Copiar como texto** la pega en columnas.

### A IFC

Con **Archivo → Exportar → IFC**, cada pieza va como un elemento propio: los montantes, soleras y viguetas como barras
(`IfcMember`), las planchas y los paneles CLT como placas (`IfcPlate`). Las piezas de una misma marca son de un mismo
tipo («stud 45x95 2.305»), cada una numerada («#1», «#2»…, su número en su Tag; un panel CLT, su nombre), de su
material (*wood*, *wood-based panel*, *CLT*), con su marca, largo, escuadría y volumen, y todas juntas en un conjunto
con el nombre del nodo (los nombres van en inglés, como todo lo exportado). En FreeCAD, Bonsai, Revit o ArchiCAD las
eliges enteras, por tipo o pieza por pieza.

Desde Tensela 1.1.4, un techo va como techo (`IfcRoof`, a varias aguas o con hastiales), cada cercha adentro como un
conjunto propio (`TRUSS`) que se elige o se oculta entero, y cada pieza dice qué es: un montante, una solera, un
cabio, una correa, un cordón, un pendolón, una diagonal, una plancha.

### Los ejemplos

![El ejemplo: una casa en entramado y la misma en CLT](/images/manual/extensions/timber-example.png)

**La casa.** De 8 por 4 m y 2,44 de alto, una puerta y una ventana adelante, una ventana en un extremo y otra atrás,
su techo a varias aguas en cerchas con un lucernario en el faldón de atrás y correas encima (una Cubierta, unas
Aberturas del techo y un Encima del techo), y a 3 m la misma casa en paneles CLT con su techo de CLT, de los faldones
de una Cubierta de solo la forma: un **Mover** lleva ahí su planta y sus vanos. Las ventanas y el lucernario siguen a
los muros con **Fórmulas** del largo y el ancho.

![El ejemplo: una casa en L, su techo en cabios con una buhardilla y un lucernario, listones encima](/images/manual/extensions/timber-house-l.png)

**La casa en L.** Una barra de 13 por 7 m y un ala de 7 por 5 m, su techo a varias aguas en cabios a 40°, con su
limahoya donde llega el ala, una buhardilla adelante, un lucernario en el ala y listones para teja encima. Mueve su
**pendiente** de 38° a 50°: la buhardilla la necesita empinada.

![El ejemplo: una vivienda en módulos](/images/manual/extensions/timber-modules.png)

**La vivienda en módulos.** De 4 m de ancho y de 8 a 16 m de largo (de 32 a 64 m²), con un muro interior al medio
entre sus dos ambientes, sus muros en paneles de taller de hasta 2,40 m y su entrepiso encima, con las viguetas
cruzando los 4 m.

## Trucos

- **Empieza con la serie de tu barraca o aserradero**, o escribe sus largos en **largos**: todo se ajusta a ellos.
- **Un muro que no se puede partir** en paneles de taller es un vano en el camino de una junta: muévelo un poco, haz
  los paneles más largos, o deja vacío el **largo de panel**, cada muro en uno.
- **Entramado o CLT.** Haz clic en uno y en otro en el panel Madera: piezas: los m³ de cada uno quedan a la vista.
- **Los ejes al Análisis de barras** (con *timber C24* entre sus materiales) dan una idea de cómo trabaja, no el
  cálculo.
- **Un lucernario o una buhardilla que no cabe** está muy cerca de la cumbrera, de una lima o de los muros: mueve su
  punto, hazlo más chico, o la pendiente más empinada (una buhardilla pide unos 36° o más).
- **Una Cubierta, dos Encima del techo**: correas y placa lado a lado, cada uno con su lista y sus m³.
- **Oculta los nodos de antes del último** de un techo: cada uno da toda la cubierta, y en IFC cada uno que se ve es
  un techo.
- **F1 sobre cualquier nodo de Madera** abre esta página.
