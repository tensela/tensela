---
title: Andamio
description: El andamio multidireccional como material de diseño, para pabellones de feria, escenarios, stands, gradas y fachadas provisorias. Llena un volumen, sigue una planta o se pone delante de un muro, con vanos de largos que existen, plataformas, barandas y ménsulas, su lista de piezas con su peso, y cada pieza a IFC.
---

## Para qué

Para diseñar con andamio: un pabellón de feria, un escenario, un stand, una grada, un mirador, una fachada provisoria
con lona o con lamas. El sistema multidireccional (la roseta cada 0,5 m, donde se encuentran hasta ocho piezas en
cualquier ángulo) dobla esquinas y sigue curvas, y todo lo que dibuja se puede armar: cada vano es un largo que existe
en la serie que elijas. Y cuenta lo que dibuja: cuántas piezas de cada largo y cuánto pesan, para pedirlas a un
proveedor o presupuestarlas.

Es una herramienta para diseñar y contar, no un cálculo: la seguridad de un andamio se comprueba con las tablas de su
fabricante y la comprueba quien lo arma.

Es una extensión: no viene con Tensela. Descárgala de su página en [Extensiones](/es/extensions/scaffold/) e
instálala con **Extensiones → Gestionar extensiones… → Instalar desde un archivo…**. Necesita Tensela 1.1 o posterior
(para el IFC pieza por pieza, la 1.1.2).

## Cómo

1. **Extensiones → Andamio → Andamio: abrir un ejemplo.** Se abre un proyecto nuevo con un pabellón de feria: un cubo
   de andamio con una plataforma arriba y una lona en dos caras. Mueve su **largo**, **ancho** y **alto** en Valores:
   los vanos cambian, siempre de largos que existen.
2. En un proyecto tuyo: agrega un **Andamio** (Tab, «andamio»; está con los nodos de Fabricación). Sin **base**,
   llena una caja de **largo**, **ancho** y **alto**.
3. Para seguir una planta o un edificio: conecta una curva (una **Línea**, un **Arco**, un **Rectángulo**, una
   polilínea) a **base**. El andamio la recorre, a su **separación**, con módulos cuadrados en sus esquinas. Una
   superficie (un **Extruir** de una línea, un muro) lo pone delante del muro.
4. **plataformas** → *arriba*, *cada nivel* o *un nivel sí y otro no*. Sus barandas y rodapiés van solos en los
   bordes libres; las **ménsulas** suman un voladizo con su plataforma, hacia adentro (hacia el muro) o hacia afuera.
5. **Extensiones → Andamio → Panel: Andamio: piezas** abre su lista de piezas, con su peso. **Guardar como CSV…** la
   lleva a una planilla.
6. **Archivo → Exportar → IFC**: cada pieza va como un elemento propio, con su largo y su peso, dentro de un conjunto
   con el nombre del nodo.

## Qué hace

![Una caja con una plataforma arriba](/images/manual/extensions/scaffold-box.png)

**Sobre una caja.** Los vanos a lo largo y a lo ancho, ajustados a los largos que existen: para 7,30 m elige la
mezcla más pareja (1,20 · 1,20 · 2,50 · 1,20 · 1,20), con el distinto en el medio. Los niveles siguen las rosetas,
cada 0,5 m; si la caja no llega a un nivel entero, el de abajo es más bajo. Diagonales en las caras de afuera, en los
vanos que tienen la suya en la serie.

![Sobre una planta curva](/images/manual/extensions/scaffold-plan.png)

**Sobre una planta.** Abierta o cerrada, recta, quebrada o curva. En una curva cada vano es una cuerda de un largo que
existe; la roseta deja que cada uno gire lo que necesita. Donde la fila de afuera de una curva no entra en ningún
largo, un tubo con grapas, de su propio largo (se cuentan aparte).

![Delante de un muro, con ménsulas hacia él](/images/manual/extensions/scaffold-wall.png)

**Delante de un muro.** Con una superficie de base, se pone a su **separación**. Con la separación de una fachada (0,30
o menos) el lado del muro no lleva baranda; las **ménsulas** *lado de adentro* acercan la plataforma a él.

![Alrededor de un edificio, con plataformas en cada nivel](/images/manual/extensions/scaffold-building.png)

**Alrededor de un edificio.** Su planta de base y plataformas en cada nivel: las barandas van solo donde un borde
queda libre, y las esquinas se cierran con sus módulos cuadrados.

### Sus entradas

| Entrada | |
|---|---|
| **base** | vacía: una caja de largo × ancho × alto · un cuerpo: su caja · una curva: una planta para seguir · una superficie: un muro delante del que ponerse |
| **suelo** | un terreno (una superficie o una malla): cada base llega a él estirando su tornillo; vacío, plano al pie de la base |
| **largo**, **ancho**, **alto** | la caja cuando no hay base; con una planta, su ancho y su alto |
| **separación** | de la planta o del muro a la primera fila de verticales |
| **alto de nivel** | entre niveles, múltiplo de 0,5 m (las rosetas) |
| **serie** | *0,75–2,50* o *0,73–3,07*: los largos, las diagonales y las plataformas que tiene cada serie |
| **largos** | largos propios (los de tu proveedor), en lugar de los de la serie |
| **diagonales** | *cada dos vanos*, *cada vano*, *en zigzag* o *ninguna* |
| **plataformas** | *ninguna*, *arriba*, *cada nivel* o *un nivel sí y otro no*. Solo en los vanos que tienen plataforma en la serie |
| **barandas** | *en los bordes libres* (a 0,5 y 1,0 m sobre la plataforma, con rodapié) o *ninguna* |
| **ménsulas** | *ninguna*, *lado de adentro* o *lado de afuera*: un voladizo con su plataforma |
| **qué** | *piezas*: todas en 3D · *ejes*: sus líneas, para un Tubo o el Análisis de barras · *rosetas* · *verticales*, *horizontales*, *tubos*, *diagonales*, *bases*, *plataformas*, *ménsulas*: solo esas, para darle a cada una su color · *contorno*: sus caras de afuera, para revestir con lona o para medir |

### La lista de piezas

**Extensiones → Andamio → Panel: Andamio: piezas** muestra la lista del Andamio que elijas en el lienzo (o del
primero del proyecto), y cambia a medida que lo cambias: cada pieza y largo, cuántas, el peso de cada una y el total,
y abajo las piezas y los kilos de todo. **Guardar como CSV…** la escribe para una planilla; **Copiar como texto** la
pega en columnas.

Los pesos son los habituales de cada serie, pieza por pieza. Donde una serie no da uno (las plataformas de
*0,75–2,50*, las grapas), la lista pone «—» y lo dice con un asterisco: no los inventa. Compruébalos con tu
proveedor.

### A IFC

Con **Archivo → Exportar → IFC**, un Andamio que muestra sus piezas va pieza por pieza: cada vertical, horizontal y
diagonal una barra (`IfcMember`), cada plataforma y rodapié una placa (`IfcPlate`), las bases genéricas, cada una con
su nombre («vertical 3.00»), su largo y su peso, y todas juntas en un conjunto (`IfcElementAssembly`) con el nombre del
nodo. En FreeCAD, Bonsai, Revit o ArchiCAD lo eliges entero o pieza por pieza, y también allí las cuentas. (En el
panel Nodo, **IFC** dice *sus piezas, cada una un elemento*; elige otra clase para mandarlo como un solo elemento.)

### El ejemplo

![El ejemplo: un pabellón de feria](/images/manual/extensions/scaffold-example.png)

Un cubo de andamio de 6 × 2,5 × 4,5 m, con una plataforma arriba y su baranda, y una lona en su frente y en su lado
izquierdo para la gráfica del stand, delante del piso por donde caminan los visitantes. La lona sigue al andamio: dos
**Líneas** apenas afuera de él, desde los **Puntos** que dan su largo y su ancho, extruidas hasta la plataforma.

## Trucos

- **Empieza con la serie de tu proveedor**, o escribe sus largos en **largos**: todo se ajusta a ellos.
- **Un ancho del largo de una plataforma.** En *0,73–3,07* las plataformas apoyan sobre horizontales en U, que solo
  vienen en 0,73 y 1,09; en *0,75–2,50*, sobre los horizontales comunes. Si un vano no tiene plataforma en la serie,
  el nodo no lo usa donde pediste plataformas.
- **El contorno para revestir.** **qué** → *contorno* da sus caras de afuera, del suelo a lo más alto: una lona, una
  malla, lamas, o su superficie para presupuestarlas.
- **Los ejes al Análisis de barras** dan una idea de cómo trabaja, no el cálculo de su fabricante.
- **Los grandes van rápido.** Un andamio de miles de piezas se mueve enseguida; a IFC, un stand tarda un segundo, un
  edificio envuelto en andamio unos segundos más.
- **F1 sobre un Andamio** abre esta página.
