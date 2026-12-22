---
title: Extensiones
description: Lo que se agrega a Tensela sin cambiarla, cómo instalar una y qué significa cada permiso.
---

## Para qué

Una extensión le agrega a Tensela lo que no trae: un nodo para un sistema de tu estudio, una forma de exportar al
formato de una máquina, un panel con una herramienta, una conexión con otro programa. Se agrega sin cambiar Tensela, y
se va cuando se apaga.

## Cómo

1. Búscala en la [página Extensiones](/es/extensions/) de tensela.com, o pídesela a quien la hace. Es un `.zip`.
2. **Extensiones → Gestionar extensiones… → Instalar desde un archivo…** y elige el `.zip`.
3. Lee su ficha antes de instalarla: qué hace, quién la hace, su licencia y **qué puede hacer**. Lo que no pide está
   en verde; lo que pide, en ámbar, cada cosa con **para qué**, en palabras de quien la hizo.
4. **Instalar.** Queda encendida en el acto: sus nodos están en el buscador (Tab), sus entradas en los menús, sus
   paneles en el menú **Extensiones**.

En **Gestionar extensiones…**, cada tarjeta tiene su **interruptor** (encendida o apagada, en el acto) y su **⋯** (su
sitio web, dónde reportar un problema, su código, su carpeta, Quitar). Arriba, un buscador, cuáles mostrar y en qué
orden, y dos vistas: detallada (una tarjeta cada una) y compacta (una línea cada una, que se abre con un clic).

## Qué puede hacer

Toda extensión calcula dentro de Tensela. Además, su ficha dice si puede:

| En ámbar | Quiere decir |
|---|---|
| **Internet** | se conecta a internet (para bajar el clima de un lugar, un mapa…) |
| **Archivos fuera del proyecto** | lee o escribe archivos que no son del proyecto |
| **Otros programas** | abre otros programas de la computadora |
| **Habla con otros programas de la computadora** | otro programa de la computadora habla con Tensela, dentro de ella, nunca por internet |

Una extensión es un programa: Tensela muestra lo que dice que hace, pero no puede comprobarlo. Instala solo las que
vengan de alguien en quien confías. Las de la página Extensiones de tensela.com tienen su código público y las revisó
una persona antes de publicarlas: baja el riesgo, pero no es una garantía. Instala solo las que necesites.

## Actualizar una

Instala el `.zip` nuevo encima. Su ficha dice qué pasa: **actualiza la instalada** (1.0 → 1.1), **es más vieja** (en
ámbar: vuelves a una versión anterior) o **es la misma**. Si estaba encendida, sigue encendida; si estaba apagada,
sigue apagada.

## Las de Tensela

- **Animación** viene con Tensela, apagada. Encendida, **Extensiones → Animación** abre su panel: un deslizador de un
  valor a otro en un número de cuadros, la vista 3D como se ve en cada uno, como GIF o imágenes PNG.
- **Nudos y superficies famosas** viene con Tensela, apagada. Encendida, sus cuatro nodos dan las formas de la
  matemática con nombre propio (nudos, anillos, la cinta de Möbius, el catenoide, el giroide) como geometría común,
  y **Extensiones → Nudos** abre sus tres ejemplos. Su manual es
  [Nudos y superficies famosas](/es/manual/extensions/knots/).
- **Conexión con IA** viene aparte (en la página Extensiones). Un programa de IA que tú elijas mira el proyecto
  abierto y lo cambia. Tensela habla con él dentro de tu computadora; lo que ese programa haga con lo que lee depende
  de él. Cada paso se deshace con Ctrl + Z, y los nodos Código y los archivos te preguntan antes.
- **Packaging** viene aparte (en la página Extensiones). Las cajas que pide una imprenta o una tienda en línea, por
  su código: el troquel, la caja plegándose en 3D y el troquel para la imprenta. Su manual es
  [Packaging](/es/manual/extensions/packaging/).
- **Origami** viene aparte (en la página Extensiones). Los patrones de plegado clásicos, plegándose con un
  deslizador: fachadas cinéticas que se abren con el sol, cubiertas y bóvedas plegadas, y sus pliegues para el archivo
  de corte. Su manual es [Origami](/es/manual/extensions/origami/).
- **Andamio** viene aparte (en la página Extensiones). El andamio multidireccional para pabellones de feria,
  escenarios, stands y fachadas provisorias: vanos de largos que existen, plataformas y barandas, su lista de piezas
  con su peso, y cada pieza a IFC. Su manual es [Andamio](/es/manual/extensions/scaffold/).
- **Madera** viene aparte (en la página Extensiones). Casas de madera: muros de entramado ligero con sus vanos,
  partidos en paneles de taller con sus planos de armado, entrepisos de viguetas, y paneles CLT para los muros, la
  losa y un techo; su lista de piezas con qué comprar y los m³, y cada pieza a IFC. Su manual es
  [Madera](/es/manual/extensions/timber/).

## Trucos

- Un proyecto con nodos de una extensión que no está instalada (o está apagada) se abre igual: esos nodos se
  conservan, marcados en rojo, y vuelven a calcular cuando la extensión vuelve.
- Una extensión que falla al encenderse queda apagada, y Tensela dice por qué.
- Sus paneles se mueven y se sacan a una ventana aparte como los demás; una ventana aparte queda encima de Tensela.
- Para escribir la tuya: [Escribir una extensión](/es/manual/extensions/write/).
