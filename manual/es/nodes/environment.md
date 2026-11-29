---
title: Ambiente
description: El sol de cualquier lugar y fecha, sombras, qué tan de frente llega el sol a cada cara, energía solar y horas de sol, luz natural dentro de una sala, y el clima de un archivo meteorológico.
---

Ambiente trae el lugar al diseño: dónde está el sol, a qué caras llega, cuánta luz entra. Estos nodos son ámbar en el
lienzo.

**La hora es la hora local estándar, sin horario de verano.** `13,5` es la una y media. El **huso horario** son las
horas desde UTC sin horario de verano: Madrid `+1`, Montevideo `-3`.

## Sol y sombra

### Sol

![Sol](/images/manual/nodes/sun.png)

**Para qué.** Dónde está el sol para un lugar, un día y una hora, y su recorrido: el diagrama solar, el rayo de luz
para sombras y ángulos, su altura y azimut, la salida y la puesta.

**Cómo.** Elige el **lugar** y escribe el **día**, el **mes** y la **hora**. Con **mostrar** *diagrama* ves todo el
año; *rayo* es lo que necesitan Sombra e Incidencia.

**Qué hace.**

| Entrada | Qué quiere decir |
|---|---|
| **lugar** | una ciudad de la lista, u *otro lugar* para dar su **latitud**, **longitud** y **huso horario** |
| **día**, **mes**, **hora** | el momento; cada uno puede ser una lista |
| **norte** | cuántos grados está girado el norte desde +Y, contra reloj (`0`: el norte arriba en planta) |
| **centro** | dónde se para el diagrama |
| **escala** | el radio del diagrama y la distancia del sol, en metros |
| **mostrar** | el *diagrama*, el *recorrido del día*, la *posición*, un *haz*, el *rayo*, la *altura*, el *azimut*, la *salida*… |

**Trucos.**
- El ▶ de la hora, en el panel, recorre el día: las sombras y los ángulos se mueven con él.
- Para **Sombra** e **Incidencia**, pon **mostrar** en *rayo*.
- **Un terreno que no está alineado con el norte:** gira el **norte**, y el sol sigue la orientación real de la
  planta.

### Sombra

![Sombra](/images/manual/nodes/shadow.png)

**Para qué.** La sombra de una geometría con el rayo de un Sol: en el suelo, exacta, con su contorno y su área; o
sobre otras superficies (un terreno, una fachada), cara por cara.

**Cómo.** Conecta lo que hace sombra a **geometría** y un **Sol** con **mostrar** *rayo* a **rayo**.

**Qué hace.**

| Entrada | Qué quiere decir |
|---|---|
| **geometría** | lo que hace sombra |
| **rayo** | el rayo de un Sol; con una lista de horas, las sombras de todas |
| **suelo** | la altura del suelo |
| **superficies** | opcional: donde cae en vez del suelo, cara por cara |
| **mostrar** | la *sombra*, su *contorno*, su *área*, o las caras *al sol* o *en sombra* |

**Trucos.**
- **La sombra de todo un día de invierno:** una lista de horas en el **Sol** (una **Serie** de `8` a `17`), y salen
  todas las sombras a la vez.
- Con el ▶ de la hora del Sol, la sombra se mueve a lo largo del día.

### Incidencia

![Incidencia](/images/manual/nodes/incidence.png)

**Para qué.** Qué tan de frente llega el sol a cada cara: 1 cuando cae a escuadra, 0 cuando roza o viene de atrás.
Para paneles que se abren o cierran con el sol, o para ver qué lado de un edificio recibe sol.

**Cómo.** Conecta las caras (los paneles de una **Retícula**, una caja) y un **Sol** con **mostrar** *rayo* a **rayo**.

**Qué hace.**

| Entrada | Qué quiere decir |
|---|---|
| **caras** | paneles, una malla, una superficie o una caja |
| **rayo** | el rayo de un Sol; con una lista de horas, su promedio |
| **lado** | *su cara* (hacia donde mira cada cara) o *las dos caras* |
| **mostrar** | *sol que llega* (1 a 0) o el *ángulo* desde la cara, en grados |

**Trucos.**
- **Paneles que se cierran contra el sol:** el sol que llega en la **abertura** de un **Marco**, pasando por un
  **Remapear** de 1 a 0 (mucho sol, poca abertura).

## Energía y luz

### Asoleamiento

![Asoleamiento](/images/manual/nodes/insolation.png)

**Para qué.** La energía solar que recibe cada cara en un período, con lo que la sombrea: en kWh/m², las horas de
sol, o cuánto cielo ve. Para la ganancia pasiva (mucho sol en invierno, poco en verano) y para ubicar paneles
solares. Una estimación para comparar opciones, no un cálculo energético ni de rendimiento.

**Cómo.** Conecta las caras, elige el **lugar** y el **período**. Suma lo que las sombrea en **obstrucciones**.

**Qué hace.**

| Entrada | Qué quiere decir |
|---|---|
| **caras** | lo que se analiza |
| **obstrucciones** | opcional: lo que la sombrea (vecinos, árboles, el resto del edificio) |
| **clima** | opcional: un nodo **Clima**, para el sol real de cada hora; sin él, un cielo despejado |
| **lugar** y su **latitud**, **longitud**, **huso horario** | el lugar |
| **período** | *año*, *verano*, *invierno*, *mes* o *día* |
| **mes**, **día** | para *mes* o *día* |
| **desde la hora**, **hasta la hora** | solo las horas entre estas (hora oficial de invierno) |
| **lado** | *su cara* o *la otra cara* (si las caras vienen hacia adentro) |
| **norte** | cuántos grados está girado el norte desde +Y |
| **zonas del cielo** | en cuántos pedazos se divide el cielo: más es más fino y más lento |
| **mostrar** | *radiación*, *directa*, *difusa*, *horas de sol* o *factor de cielo* |

**Trucos.**
- Pinta las caras según su valor (**Color → según un valor**) para ver el resultado sobre el edificio.
- **Ganancia pasiva:** compara *invierno* y *verano*: una buena fachada recibe mucho en invierno y poco en verano.

### Luz natural

**Para qué.** Cuánta luz natural llega a unos puntos dentro de una sala bajo un cielo nublado: el factor de luz
diurna, los lux, y el promedio y la uniformidad de la sala. Una estimación simplificada para comparar opciones; para
normativa o certificación, una simulación validada.

**Cómo.** Conecta una retícula de puntos a la altura de un escritorio a **puntos**, la sala a **sala** y las ventanas a
**vidrio**.

**Qué hace.**

| Entrada | Qué quiere decir |
|---|---|
| **puntos** | dónde se mide: una retícula a la altura de un escritorio, de 0,7 a 0,85 m |
| **sala** | la sala: una caja, o sus muros, piso y cielorraso |
| **vidrio** | las ventanas: rectángulos sobre los muros |
| **obstrucciones** | opcional: lo que tapa el cielo afuera (quiebrasoles, aleros, vecinos) |
| **transmisión** | cuánta luz deja pasar el vidrio, en % (doble vidrio, unos 70) |
| **reflexión** | cuánta luz reflejan los muros, en % (muros claros, unos 70; oscuros, 30) |
| **lugar**, **latitud** | el lugar, para el brillo del cielo nublado |
| **lux del cielo** | la luz del cielo nublado afuera, en lux; `0`: según la latitud |
| **zonas del cielo** | en cuántos pedazos se divide el cielo |
| **mostrar** | *factor de luz diurna*, *iluminancia*, *componente de cielo*, *iluminancia media*, *factor de luz diurna medio* o *uniformidad* |

**Trucos.**
- Como referencia, suele tomarse 2 % como una sala bien iluminada y 5 % como una muy luminosa.
- **Compara dos ventanas:** el *factor de luz diurna medio* con cada una, lado a lado, antes de elegir.

### Clima

**Para qué.** El clima de un lugar a partir de un archivo meteorológico (`.epw`): temperatura, humedad, sol y viento
de cada hora de un año típico. Conectado a **Asoleamiento**, el sol real en vez de un cielo despejado.

**Cómo.** Elige el archivo meteorológico del lugar en **archivo** (un `.epw`, o el `.zip` en que viene) y qué
**mostrar**.

**Qué hace.**

| Entrada | Qué quiere decir |
|---|---|
| **archivo** | un archivo meteorológico `.epw`, o el `.zip` en que viene (climate.onebuilding.org) |
| **mostrar** | *temperatura*, *humedad*, *radiación global*, *directa* o *difusa*, *velocidad* o *dirección del viento*, *nubosidad* |
| **por** | *hora* (8760), *día* (365) o *mes* (12) |

**Trucos.**
- Conectado al **clima** de un **Asoleamiento**, el resultado usa el sol y las nubes reales de cada hora.
- Guarda el archivo meteorológico en la carpeta del proyecto: así el proyecto guarda solo su nombre.
