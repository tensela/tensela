---
title: Origami
description: Los patrones de plegado clásicos, paramétricos y plegándose con un deslizador, para fachadas cinéticas, cubiertas plegadas, bóvedas, pantallas y lámparas. Planos, plegados hasta su instante, y sus pliegues como montes y valles para el archivo de corte.
---

## Para qué

Para diseñar con pliegues: una fachada de paneles que se abren y se cierran con el sol, una cubierta o una pantalla
plegada, una bóveda que se enrolla desde una hoja plana, una lámpara, una maqueta en cartulina. Cada patrón se pliega
con un deslizador, desde la hoja plana hasta cerrado, así ves todo el movimiento y eliges el instante que quieres. Y
la misma hoja sale plana, con su corte y sus pliegues, lista para el archivo de corte.

Es una extensión: no viene con Tensela. Bájala de su página en [Extensiones](/es/extensions/origami/) e instálala
con **Extensiones → Gestionar extensiones… → Instalar desde un archivo…**. Necesita Tensela 1.1 o posterior.

## Cómo

1. **Extensiones → Origami: abrir un ejemplo.** Se abre un proyecto nuevo con una fachada curva de hojas de Miura que
   se cierran donde el sol da de frente y se abren a la sombra. Mueve la **hora** en Valores, o su ▶, para ver el
   día. Es la forma más rápida de verlo todo.
2. En un proyecto tuyo: agrega un **Origami** (Tab, «origami»; está con los nodos de Fabricación). Elige su
   **patrón** y da **columnas**, **filas** y la medida de la celda (**largo** y **ancho**).
3. **qué** → *plegado*, y el ▶ del panel (**Reproducir el instante**): la hoja se pliega desde plana hasta cerrada.
4. Para cortarla: un Origami con **qué** → *corte*, otro con *montes* y otro con *valles* (el mismo patrón y las
   mismas medidas), y **Archivo → Exportar → Archivo de corte**. Rojo el corte, verdes los pliegues, cada uno en su
   capa.
5. En una fachada: una **Retícula** sobre una superficie (plana o curva) en **paneles**. Cada panel recibe su propia
   hoja de Miura, a la medida para llenarlo. Dale al **instante** un número para cada panel, de un **Atractor** o de
   la **Incidencia** del sol, y cada panel se abre a su manera.

## Qué hace

### Los patrones

![Miura-ori](/images/manual/extensions/origami-miura-ori.png)

**Miura-ori.** Paralelogramos en zigzag. Se abre y se cierra en un solo gesto, y sus caras nunca se doblan: también
se pliega en placas rígidas. Es el patrón de las fachadas cinéticas y de los paneles solares que se pliegan.

![Yoshimura](/images/manual/extensions/origami-yoshimura.png)

**Yoshimura.** Rombos que enrollan la hoja en una bóveda y después en un tubo. Sus caras tampoco se doblan, así que
también se pliega en placas. Es el patrón de las bóvedas plegadas y de una lata aplastada a lo largo.

![Bomba de agua](/images/manual/extensions/origami-waterbomb.png)

**Bomba de agua.** Bases con una X que se enrollan en un tubo con el relieve de sus bases. Dobla un poco sus caras,
como hace el papel (alrededor de 1 % cerrada): para papel y cartulina, no para placas rígidas.

![Kresling](/images/manual/extensions/origami-kresling.png)

**Kresling.** Una torre de triángulos que gira al aplastarse. Es exacta abierta y aplastada; en el camino sus caras
se doblan un poco, como las del papel, y por eso «salta» de un estado al otro. Para papel y cartulina.

### Sus entradas

| Entrada | |
|---|---|
| **patrón** | uno de los cuatro de arriba |
| **columnas** | Miura-ori: celdas a lo largo del zigzag · Yoshimura y bomba de agua: bases a lo largo de las líneas, alrededor del tubo cuando se cierra · Kresling: los lados de su polígono |
| **filas** | Miura-ori: celdas a lo ancho del zigzag · Yoshimura: filas de triángulos · bomba de agua: filas de bases · Kresling: pisos |
| **largo**, **ancho** | la medida de la celda: en cada patrón, su ayuda dice qué lado es cuál |
| **ángulo** | solo el Miura-ori: entre los dos lados de su celda, de 15 a 85 grados. Cerca de 90 el zigzag es suave y la hoja se pliega alta; más bajo, se pliega más chata y ancha |
| **qué** | *plegado*: en 3D, hasta su instante · *hoja*: plana · *corte*: el borde de la hoja · *montes*: los pliegues que suben · *valles*: los que bajan |
| **instante** | con *plegado*: 0 plano (el Kresling, su torre abierta), 1 cerrado, en medio en camino. Sobre paneles, un número para cada panel |
| **espesor** | solo el Miura-ori y el Yoshimura: 0 es papel; mayor que 0, cada cara es una placa de ese espesor, retirada en sus pliegues para que las placas se encuentren al plegar. Con placas, el 1 es hasta donde lo dejan plegarse |
| **paneles** | solo el Miura-ori: vacío, una hoja en el suelo; conectado (las celdas de una Retícula, las caras de una malla), una hoja en cada panel. Su *corte*, sus *montes* y sus *valles* quedan acostados en el suelo, una hoja por panel, listos para cortar |

### El ejemplo

![El ejemplo: una fachada que se cierra donde da el sol](/images/manual/extensions/origami-example.png)

Un muro que se curva hacia el sur, dividido en 10 × 4 paneles por una **Retícula**. Un **Sol** del 21 de septiembre
le pasa su rayo a una **Incidencia**, que dice qué tan de frente da el sol en cada panel (1 de frente, 0 rasante o
desde atrás). Un **Remapear** lo invierte (sol de frente: instante 0,05, casi plano, dando sombra; sin sol: 0,9,
plegado, dejando pasar la vista) y se lo da al **Origami** como el instante de cada panel. A la mañana se cierra el
lado este, al mediodía el centro, a la tarde el oeste. También están su corte, sus montes y sus valles: las 40 hojas
acostadas en el suelo, una al lado de la otra, para el archivo de corte.

## Trucos

- **Empieza por el Miura-ori.** Es el más útil en arquitectura, y el único que va sobre paneles.
- **Para placas, un espesor y su ▶.** Con 6 mm el Miura-ori se pliega hasta un 88 % del de papel; con 12 mm, hasta un
  76 %. Las placas lo frenan donde se encuentran, como lo haría un material de verdad.
- **Primero una prueba en papel o cartulina,** del tamaño de un panel: el archivo de corte trae los montes y los valles
  por separado, así se pueden marcar distinto (unos hendidos por delante, otros por detrás).
- **La bomba de agua y el Kresling son para papel.** Sus caras se doblan un poco al plegar, así que un espesor que
  quedó de otro patrón no se usa (el panel lo oculta).
- **Un piso de Kresling demasiado alto** no se puede aplastar: el nodo dice cuánto puede medir para sus lados.
- **F1 sobre un Origami** abre esta página.
