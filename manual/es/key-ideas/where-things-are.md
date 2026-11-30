---
title: Dónde queda cada cosa
description: "Las direcciones, el suelo y el punto desde donde arranca cada forma: su esquina o su centro."
---

## Para qué

Para saber dónde va a aparecer una forma antes de dibujarla, y por qué una Caja queda con la mitad bajo el suelo.

## Cómo

![Desde dónde arranca cada forma: una esquina o su centro](/images/manual/diagrams/where-things-are-es.svg)

**Las direcciones.** **x** es el este, **y** el norte y **z** hacia arriba; **z = 0** es el suelo. Las medidas van en
metros. El botón de **ejes**, en la cabecera de la vista 3D, muestra hacia dónde va cada una, en una esquina de la
vista.

**La regla: lo rectangular arranca en su esquina, lo redondo en su centro.**

| Nodo | Arranca en | Entrada |
|---|---|---|
| **Rectángulo**, **Rectángulo redondeado** | su esquina inferior izquierda (la suroeste, en planta) | **origen** |
| **Prisma** | su esquina inferior suroeste: queda apoyado en el suelo | **origen** |
| **Círculo**, **Arco** | su centro | **centro** |
| **Esfera** | su centro | **centro** |
| **Caja** | su centro: mitad arriba, mitad abajo | **centro** |
| **Línea** | sus dos puntos | **desde**, **hasta** |
| **Revolución** | un punto de su eje | **origen** |

**Las formas planas y su plano.** Un Rectángulo, un Círculo o un Arco se dibujan en el plano que elijas en
**plano**: *planta* (en el suelo, x e y), *alzado* (de pie, x y z, visto desde el sur) o *lateral* (de pie, y y z).
En ese plano arrancan desde la misma esquina o el mismo centro.

**Un cilindro** es un Círculo extruido hacia arriba: arranca en el centro de su base, a la altura del círculo.

**Por qué la Caja está centrada.** Es la pieza que repites con **Colocar** (un quiebrasol, una lama, un ladrillo):
centrada, gira sobre su propio centro. Para apoyarla en el suelo, dale su centro a la mitad de su alto (`0 0 3` para
una caja de 6 m de alto), o usa un **Prisma**.

## Trucos

- Para ver dónde está el origen, agrega un **Punto** en `0 0 0` y enciende su ojo.
- Para saber dónde está algo: **Coordenada** da la x, la y o la z de cada punto, y **Caja envolvente** la caja que lo
  rodea; su **ⓘ** dice los números.
- Para llevar una forma a otro lugar, **Mover**; para repetirla en muchos puntos, **Colocar**.
