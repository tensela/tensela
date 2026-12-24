---
title: Packaging
description: Las cajas que pide una imprenta o una tienda en línea, por su código, desde las medidas de lo que va adentro. Da el troquel, la caja plegándose en 3D, el archivo de corte y el troquel para la imprenta.
---

## Para qué

Para diseñar una caja alrededor de lo que va adentro: una maqueta, una lámpara, un producto, un regalo. Le das las
medidas de adentro y el cartón, y te da el troquel para cortar en un plotter o un láser, la caja plegándose en 3D para
mostrarla, y el troquel que pide una imprenta para imprimir el arte. Las cajas son las de siempre, cada una con su
código (FEFCO, ECMA), el que entiende una imprenta o una fábrica de cajas.

Es una extensión: no viene con Tensela. Bájala de su página en [Extensiones](/es/extensions/packaging/) e instálala
con **Extensiones → Gestionar extensiones… → Instalar desde un archivo…**.

## Cómo

1. **Extensiones → Packaging: abrir un ejemplo.** Se abre un proyecto nuevo con una caja de envío plegándose, y cuatro
   de ellas acostadas en una plancha con sus hendidos y los nombres de sus caras. Es la forma más rápida de verlo todo.
2. En un proyecto tuyo: agrega una **Caja de cartón** (Tab, «caja»; está con los nodos de Fabricación). Elige su
   **estilo** y da **largo**, **ancho** y **alto**: de entrada, medidas de adentro, el lugar que necesita lo que va
   adentro.
3. **qué** → *plegada*, y el ▶ del panel (**Reproducir el instante**): la caja se pliega en el orden en que se arma.
4. Para cortarla: una Caja de cartón con **qué** → *corte* y otra con *hendidos* (el mismo estilo y las mismas
   medidas), y **Archivo → Exportar → Archivo de corte**. Rojo el corte, verde los hendidos.
5. Para cortar varias en una plancha: **cantidad** en la del corte, un **Acostar en planchas** con la plancha de tu
   máquina, y un **Marcas en las piezas** para los hendidos (y otro para los nombres), así van con su pieza.
6. Para la imprenta: **Archivo → Exportar → Troquel para la imprenta**. Un SVG en tamaño real con el corte, los
   hendidos, el sangrado, la zona segura, los nombres de las caras y las medidas, cada cosa en su capa, y una capa
   vacía abajo de todo para dibujar el arte.

## Qué hace

### Los estilos

| Estilo | Qué es |
|---|---|
| **caja ranurada (FEFCO 0201)** | la caja de envío: cuatro paredes, pegadas en una esquina, y solapas que se juntan en el medio, arriba y abajo |
| **estuche de tapas invertidas (ECMA A20.20.03.01)** | el estuche de farmacias y cosméticos, de cartulina: una tapa con su lengüeta en cada punta, colgadas de paredes opuestas |
| **estuche de tapas del mismo lado (ECMA A20.20.03.03)** | el mismo, con las dos tapas colgadas de la pared de atrás |
| **caja de envío troquelada (FEFCO 0427)** | la caja de las tiendas en línea: una sola pieza y sin pegar; sus costados se enrollan hacia adentro, dobles, y se traban en ranuras de la base; una tapa con solapas a los lados y lengüeta |

### Sus entradas

| Entrada | |
|---|---|
| **estilo** | uno de los cuatro de arriba |
| **largo**, **ancho**, **alto** | del frente, del costado, del fondo a la tapa |
| **medida** | *adentro*: lo que tiene que entrar (como se suele pedir una caja) · *afuera*: cuánto lugar ocupa |
| **espesor** | del cartón. Corre los hendidos para que las medidas se cumplan. 0: el de siempre para el estilo (4 mm en la ranurada, 0,5 mm en los estuches, 1,5 mm en la de envío). Cartulina: 0,3 a 0,6 mm; microcorrugado (onda E): 1,5 mm; corrugado simple: 3 a 4 mm; doble: 6 a 7 mm |
| **qué** | *troquel*: los paneles, planos, vistos del lado impreso · *corte* · *hendidos* · *plegada* · *sangrado* · *zona segura* · *nombres* |
| **instante** | con *plegada*: 0 plana, 1 cerrada, en medio a mitad de camino |
| **cantidad** | con las planas: cuántas, una al lado de la otra, para Acostar en planchas |
| En **Más ajustes** | **pestaña de pegado** (0: 35 mm en corrugado, 15 mm en cartulina), **lengüeta** (0: cerca de un tercio del ancho en los estuches, la mitad del alto en la de envío), **sangrado** (3 mm) y **zona segura** (3 mm) |

### El troquel para la imprenta

Un SVG por cada Caja de cartón a la vista, en tamaño real, en milímetros. De abajo hacia arriba, sus capas son:

- **Arte (dibuja acá)**, vacía;
- **Sangrado**, celeste;
- **Zona segura**, magenta y punteada;
- **Nombres de las caras**, gris;
- **Hendidos**, verde y punteada;
- **Corte**, rojo;
- **Medidas**: la caja por dentro y por fuera, el troquel, y el cartón que usa en m², para el presupuesto.

Se abre en cualquier programa de dibujo vectorial. Para ver el arte puesto en la caja, guarda la página entera como
imagen y cárgala en **Imagen sobre las caras**, con **reparto** en *sobre su red plana*: se pliega con la caja al mover
el **instante** (desde Tensela 1.1.6 y Packaging 0.1.1).

## Trucos

- **Las medidas son de adentro** de entrada: mide lo que va adentro, suma unos milímetros de juego, y el cartón va
  alrededor. Con *afuera*, la caja ocupa justo ese lugar (en un estante, en un cajón).
- **Espesor 0 es un buen comienzo.** Cámbialo cuando conozcas el cartón: una caja de envío de corrugado de 3 mm es casi
  2 cm más larga por fuera que por dentro.
- **El sangrado no se corta.** El archivo de corte lo deja afuera: es solo para el arte.
- **Los nombres van en el troquel y se pueden grabar.** En el archivo de corte salen en azul: para grabarlos en una
  maqueta, o para borrarlos.
- **Primero una prueba, en papel o cartulina fina,** en tamaño real: los hendidos de un cartón grueso se pliegan mejor
  marcados con una regla de hendir (o con una ranura en V) que cortados hasta la mitad.
- **F1 sobre una Caja de cartón** abre esta página.
