---
title: Simulación
description: Formas que se encuentran solas bajo su peso, una primera revisión de barras, y dónde debe ir el material.
---

Simulación deja que las fuerzas dibujen la forma, o te dice cuánto trabaja una estructura. Estos nodos son rosa en el
lienzo. Las fuerzas van en newtons: 1 kg pesa unos 10 N, 1 kN son 1000 N.

## Equilibrio

![Equilibrio](/images/manual/nodes/equilibrium.png)

**Para qué.** La forma que toma en reposo un cable, una red, una membrana o una cáscara, colgada de sus apoyos o
apoyada en un piso, bajo su peso y sus cargas: la búsqueda de forma de las maquetas colgantes, las redes de cables,
las telas tensadas, las películas de jabón y las cáscaras. Invertida, la bóveda que trabaja sobre todo a
compresión.

**Cómo.** Conecta lo que cuelga a **forma**: curvas (cables) o una malla (una membrana, desde **Malla de
superficie**). Siempre da la forma ya en reposo: cambias un apoyo o una carga y vuelve a colgar.

**Qué hace.**

| Entrada | Qué quiere decir |
|---|---|
| **forma** | curvas o líneas (cables) o una malla (una membrana) |
| **tramos** | en cuántos tramos se divide cada curva; una malla conserva los suyos |
| **apoyos**, **más apoyos** | *extremos o esquinas*, todo el *borde*, el *inicio*, o *ninguno*; y puntos que también la sostienen |
| **peso propio** | de todo, en N |
| **cargas**, **carga** | puntos donde cuelga una carga, y cuánta |
| **rigidez** | la fuerza que la estiraría al doble de su largo: más, se estira menos |
| **largo en reposo** | cuánto quiere medir cada tramo: `1` elástico, menos pretensado, `0` una película de jabón |
| **diagonales** | ninguna, una red de cables; una o las dos por cuadro, una lámina que conserva su forma |
| **flexión** | `0` un cable o una tela; `0,001` goma; `0,01` o más, una cáscara |
| **trama** | la rigidez a lo alto de la malla, por la de lo ancho: una tela que se estira más en un sentido |
| **piso** | la altura de un piso donde se apoya; con piso no necesita apoyos |
| **imperfección** | cuánto se sacuden sus puntos antes de empezar (`0,01`): una forma estable vuelve, una que no lo es se pandea |
| **lazos**, **fuerza de los lazos** | líneas cuyos extremos se juntan, como puntadas (un fruncido, un pliegue), y con cuánta fuerza |
| **gravedad** | hacia dónde va el peso; hacia arriba da la forma que trabaja a compresión |
| **instante** | `1` en reposo, `0` el inicio: el ▶ del panel lo recorre |
| **mostrar** | la *forma*, los *tramos*, su *alargamiento* o sus *fuerzas* |

**Trucos.**
- Los apoyos se pueden mover a mano en la vista 3D con **Mover apoyos**: la forma los sigue.
- Las fuerzas sirven para encontrar la forma, no para dimensionar cables ni membranas.
- Míralo trabajar en la receta [Una bóveda que encuentra su forma](/es/manual/recipes/hanging-vault/).

## Análisis de barras

![Análisis de barras](/images/manual/nodes/bar-analysis.png)

**Para qué.** Cuánto se deforma una estructura de barras y cuánto trabaja cada barra: vigas, columnas, pórticos,
cerchas, gridshells. Un primer dimensionado: revisa la resistencia y el pandeo de cada barra, no las uniones, y no
aplica coeficientes de seguridad ni normas: una aproximación para diseñar, que revisa un ingeniero estructural.

**Cómo.** Conecta las barras a **forma** (líneas, o una malla: cada arista una barra), los puntos sostenidos a
**apoyos** y los cargados a **cargas**. Elige el **material** y escribe la **sección**.

**Qué hace.**

| Entrada | Qué quiere decir |
|---|---|
| **forma** | las barras: líneas, curvas o una malla (cada arista una barra) |
| **tramos** | en cuántas barras se divide cada curva; `0`: las esquinas que ya tiene |
| **diagonales** | de cada cuadro de una malla: ninguna (un marco) o arriostrada como una cercha |
| **apoyos**, **apoyo** | puntos sostenidos, y cómo: *empotrado*, *articulado* o *rodillo* |
| **cargas**, **carga**, **carga por metro** | cargas puntuales, y una carga repartida en cada barra (una losa, nieve) |
| **peso propio** | sumar el peso de las barras |
| **material** | acero, madera, madera laminada, hormigón o aluminio |
| **sección** | `IPE 300`, `HEA 200`, `rect 200x400`, `tube 200x100x8`, `pipe 168x8`… en mm; o un número, su lugar en el catálogo, para un deslizador |
| **largo de pandeo** | (avanzada) el factor sobre el largo de cada pieza para su pandeo: `1` los dos extremos sostenidos de costado (lo habitual, en una estructura arriostrada), `2` una columna en voladizo, `0,7` o `0,5` extremos empotrados |
| **gravedad** | hacia dónde va el peso |
| **escala** | cuántas veces se dibujan exagerados los movimientos; `0`: automática |
| **mostrar** | la *deformada*, los *desplazamientos*, los *axiles*, los *momentos*, el *aprovechamiento* (lo peor entre resistencia y pandeo), el *pandeo* y la *esbeltez* de cada barra, las *reacciones*, el *mayor* de cada uno, el *peso total*, o el *factor de pandeo* y la *forma de pandeo* de toda la estructura |

**Trucos.**
- Un **aprovechamiento** sobre 1 (100 %) quiere decir que la barra no alcanza: una sección mayor, o más apoyos. Por
  debajo de 1 no es una garantía: es una primera revisión.
- **Para encontrar la sección justa con un deslizador:** dale a **sección** un número de un **Número** y arrástralo:
  recorre el catálogo, de IPE 80 a HEB 600.
- **Mostrar → pandeo** pinta cuánto trabaja cada barra comprimida respecto de lo que aguanta antes de pandearse. Una
  columna esbelta puede estar al 30 % de su resistencia y por encima del 100 % de su pandeo: ahí una sección más
  robusta (un tubo, un HEB) rinde más que una más pesada.
- **El factor de pandeo** dice cuántas veces pueden crecer las cargas antes de que toda la estructura se pandee a la
  vez: un gridshell, una cúpula de barras, un pórtico que se desplaza de costado. Menos de 3 a 5 es una alerta, aunque
  cada barra pase. **Forma de pandeo** dibuja cómo se iría.
- **Una columna dividida en tramos se pandea entera**, no tramo por tramo: las barras en línea recta por un nudo donde
  no llega nada más cuentan como una pieza. Dividir una barra no la hace parecer más segura.
- **Columnas libres arriba** (un voladizo, un cartel, una pérgola sin arriostrar): pon **largo de pandeo** en `2`. El
  factor de pandeo de toda la estructura no lo necesita: encuentra el desplazamiento de costado solo.

**Cómo calcula.** Cada pieza se pandea por su eje débil con la carga de Euler, N cr = π² · E · I ÷ (k · L)², donde k es
el **largo de pandeo**. Una barra real, con sus imperfecciones, aguanta menos: el factor χ de las curvas de pandeo de
los Eurocódigos, por material y sección (acero, curvas a, b o c del Eurocódigo 3: tubos y caños a, perfiles I b o c;
madera maciza y laminada del Eurocódigo 5; aluminio del Eurocódigo 9; hormigón de forma aproximada, con su rigidez a
0,4 E). El pandeo y la flexión se suman: |N| ÷ (χ · A · f) + |M| ÷ (W · f) por cada eje. Toda la estructura: el pandeo
lineal, las cargas por el factor en que se pierde la rigidez con los esfuerzos de las barras (la rigidez geométrica),
cada barra en cuatro piezas por dentro. No revisa el vuelco lateral de las vigas ni el pandeo local de las chapas de un
perfil.

## Optimización topológica

![Optimización topológica](/images/manual/nodes/topology-optimization.png)

**Para qué.** Dónde debe ir el material, dentro de una región, para llevar unas cargas a unos apoyos con lo mínimo.
Empieza lleno y delgado, y vuelta a vuelta el material se va adonde trabaja, hasta que queda una estructura: los
arcos y diagonales de una viga, las patas de un puente. Un estudio de forma: el resultado hay que diseñarlo y
verificarlo como estructura.

**Cómo.** Conecta la **región** (un rectángulo para una viga), los **apoyos** y las **cargas**, y escribe cuánto
material queda (**densidad**).

**Qué hace.**

| Entrada | Qué quiere decir |
|---|---|
| **región** | dónde puede ir el material: un contorno (2D) o un cuerpo (3D) |
| **vacíos**, **partes macizas** | lo que debe quedar vacío (una puerta) o lleno (una losa) |
| **apoyos**, **rodillos** | puntos o contornos sostenidos en toda dirección, o solo en la del peso |
| **cargas**, **carga** | dónde se aplica una fuerza, y cuánta |
| **peso propio**, **material** | sumar el peso del material; su rigidez y su peso (la forma no depende de él) |
| **espesor** | de la placa, en metros (2D) |
| **densidad** | cuánto de la región queda lleno: `0,3` deja el 30 % |
| **resolución** | celdas a lo largo del lado más largo: más, más fino y más lento |
| **vueltas**, **suavizado** | como mucho tantas vueltas; la barra más delgada que deja mide cerca del doble del suavizado |
| **gravedad**, **instante** | hacia dónde va el peso; `1` la forma, `0` el inicio (el ▶ del panel lo recorre) |
| **mostrar** | la *forma* (contornos para extruir o cortar), la *placa*, las *celdas*, la *densidad*, la *tensión*… |

**Trucos.**
- Empieza con una **resolución** baja para probar apoyos y cargas, y súbela solo para la forma final.
- La *forma* da contornos: **Extrúyelos** para una maqueta, o **acuéstalos en planchas** para cortarlos.
