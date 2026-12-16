---
title: Madera
description: Las casas de madera como material de proyecto. Muros de entramado ligero sobre una planta, con sus vanos y su placa, partidos en paneles de taller con sus planos de armado; entrepisos de viguetas encima; y paneles de madera contralaminada (CLT) para los muros, la losa y los faldones de un techo. En las escuadrías y los largos que se venden, con la lista de piezas, qué comprar, los m³, y cada pieza a IFC.
---

## Para qué

Para proyectar casas de madera y saber de qué están hechas. Una vivienda de uno o dos niveles en entramado ligero,
como se arma en un taller: muros de montantes a su separación, con sus vanos, sus travesaños y su placa, partidos en
paneles que se pueden transportar, cada uno dibujado para armarlo; el entrepiso de viguetas encima; o la misma casa
en paneles de madera contralaminada (CLT), para comparar. Todo lo que dibuja viene en las escuadrías y los largos que
se venden, y lo cuenta: cada pieza por su marca, qué comprar y los m³.

Es una herramienta para proyectar y contar, no un cálculo: las escuadrías y las luces las revisa quien construye, con
las reglas del lugar.

Es una extensión: no viene con Tensela. Descárgala desde su página en [Extensiones](/es/extensions/timber/) e
instálala con **Extensiones → Gestionar extensiones… → Instalar desde un archivo…**. Necesita Tensela 1.1 o
posterior (a IFC con un tipo, un número y un material para cada pieza, la 1.1.3).

## Cómo

1. **Extensiones → Madera → Madera: abrir la casa (entramado y CLT).** Se abre un proyecto nuevo con una casa de un
   nivel, de 6 por 4 m, en entramado con su puerta, sus ventanas y su entrepiso encima, y al lado la misma casa en
   CLT. Mueve su **largo** y su **ancho** en Valores: los vanos y la casa de CLT la siguen.
2. **Extensiones → Madera → Panel: Madera: piezas** y haz clic en cada casa: sus piezas, qué comprar y sus m³.
3. **Extensiones → Madera → Madera: abrir la vivienda en módulos**: una vivienda de paneles de taller que crece de 32 a
   64 m² con un deslizador.
4. En un proyecto tuyo: agrega un **Entramado** (Tab, «entramado»; está con los nodos de Fabricación). Sin **base**,
   dibuja los muros de un rectángulo de **largo** × **ancho**. Conecta una curva a **base** (un **Rectángulo**, una
   polilínea, varias líneas) y los muros la siguen, con sus esquinas y sus encuentros en T.
5. **vanos**: **Puntos** sobre los muros, donde va el medio de cada uno, juntos con un **Juntar**; **ancho de vano**,
   **alto de vano** y **antepecho**, uno para todos o uno para cada uno («0,9; 1,2»).
6. Agrega un **Entrepiso** sobre la misma planta: apoya en los muros, con sus viguetas por la luz más corta. Y unos
   **Paneles CLT** sobre la misma planta para la casa en CLT.
7. **Archivo → Exportar → IFC**: cada pieza como un elemento propio, de su tipo y de su material.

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

### La lista de piezas

**Extensiones → Madera → Panel: Madera: piezas** muestra la lista del Entramado, el Entrepiso o los Paneles CLT que
elijas en el lienzo, y cambia a medida que los cambias. Cuenta todas las piezas, muestre lo que muestre el nodo:

- **cada pieza por su marca** (la misma marca, la misma pieza): su escuadría, su largo, cuántas y sus m³;
- **las planchas**, enteras;
- **para comprar**: cada pieza del largo más corto que se vende y la contiene, y las cortas (los travesaños) de lo que
  sobra de las otras;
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

### Los ejemplos

![El ejemplo: una casa en entramado y la misma en CLT](/images/manual/extensions/timber-example.png)

**La casa.** De 6 por 4 m y 2,44 de alto, una puerta y una ventana adelante, una ventana en un extremo y otra atrás,
su entrepiso encima (con su estructura a la vista; la placa de piso está en su lista), y a 3 m la misma casa en
paneles CLT: un **Mover** lleva ahí su planta y sus vanos. Las ventanas siguen a los muros con **Fórmulas** del largo y
el ancho.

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
- **F1 sobre un Entramado, un Entrepiso o unos Paneles CLT** abre esta página.
