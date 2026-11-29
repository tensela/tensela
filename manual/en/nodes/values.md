---
title: Values
description: Number, Series, Formula, Calculator, Function, Random, Point, Yes or no, Info, Repeat, Merge, Merge lists and Code.
---

Values are the numbers and lists that drive a design: the width of a bay, 16 floors, an angle that depends on a
distance. They are green on the canvas.

## Number

**What for.** A value you want to change by hand: the height of a floor, the depth of a fin. Or a short list typed
by hand: floors of different heights, bays of different widths.

**How.** Write the **value**. In the window it becomes a slider you can drag.

**What it does.**

| Input | What it means |
|---|---|
| **value** | one number, or several separated by `;`: `3.5; 3; 3; 4` |
| **level** | the name of the list when there are several values (*value* by default): *floor*, *bay*, *axis* |

**Tips.**
- With several values, give the list a name, so it pairs or crosses well with others.
  [Lists with names](/manual/key-ideas/named-lists/)
- A Number with a slider is the quickest way to try sizes: connect it to a width or a count and drag.

## Series

**What for.** Many numbers that follow a rule: 25 floors every 3.2 m, 12 steps, 40 fins spread across a facade.

**How.** Write how many (**count**) and how they advance: **with step** (from the start, so much each time) or
**between two** (spread evenly from the start to the end).

**What it does.**

| Input | What it means |
|---|---|
| **count** | how many numbers |
| **mode** | *with step* or *between two* |
| **start** | the first number |
| **step** | how much each one adds (with step) |
| **to** | the last number, included (between two) |
| **level** | the name of the new list (*element* by default): *floor*, *step*, *axis* |

**Tips.**
- A Series is the usual way to start a list. Name its level from the start.
- `count 5, start 0, step 3.2` gives `0; 3.2; 6.4; 9.6; 12.8`: the levels of five floors.

## Formula

**What for.** A calculation, like a spreadsheet cell: an angle from a distance, a height that grows floor by floor.

**How.** Write the **formula** with the letters **a** to **h**, and connect a value to each letter you use. The
letters **e** to **h** appear when you write them.

**What it does.**

| Input | What it means |
|---|---|
| **formula** | as in a spreadsheet: `a * 3.5`, `if(a < 5; 90; 0)`, `sin(a)` |
| **a … h** | the values the formula uses |

**Tips.**
- Angles are in **degrees**: `sin(30)` is 0.5.
- It understands Spanish and English, even mixed: `si(a < 7; 3; 6)` = `if(a < 7, 3, 6)`.
- If **a** is a list of 240 values, the formula is calculated 240 times, once for each.

## Calculator

**What for.** A calculation of two values without writing a formula: a width minus a margin, a height times the
floors, the larger of two, a size rounded to a module.

**How.** Connect a value to **a** and another to **b** (or write them), and choose the **operation** from the list.

**What it does.**

| Input | What it means |
|---|---|
| **a**, **b** | the two values; each can be a list, as in a Formula |
| **operation** | *add*, *subtract* (a − b), *multiply*, *divide* (a ÷ b), *power* (a to the b), *minimum* or *maximum* of the two, *average*, *round to a multiple* (a to the nearest multiple of b), *remainder* |

**Tips.**
- **Bays that fit a module:** *round to a multiple* with **b** `0.6`: `2.3` becomes `2.4`.
- When you need more than one operation, or an `if`, use a **Formula**: the Calculator is for the quick ones.

## Function

![Function](/images/manual/nodes/function.png)

**What for.** Ready-made shapes for a number: a wave, an arch, a catenary, a hill, a saddle. To give a facade a
wave or a roof a swell without writing a formula.

**How.** Choose the **shape**, connect where it is calculated (**x**, and **y** for the shapes of two variables),
and set its **amplitude** and **width**.

**What it does.**

| Input | What it means |
|---|---|
| **shape** | of one variable: *wave*, *ramp*, *parabola*, *catenary*, *bell*, *stair step*, *sawtooth* · of two: *swell*, *ripples*, *hill*, *saddle*, *dome*, *pyramid* |
| **x** | where it is calculated: a Series, some distances, the x of some points |
| **y** | the second variable, for the shapes of two: another Series, with another level name |
| **amplitude** | how high it rises |
| **width** | how often it repeats, or how big the shape is |

**Tips.**
- The *saddle* is the hyperbolic paraboloid, the shape of many shells by Félix Candela.
- The panel of the node says what each shape is good for.

## Random

![Random](/images/manual/nodes/random.png)

**What for.** A bit of variety: fins of slightly different angles, panels of random colours, trees of different
heights.

**How.** **Per element:** one random number for each element of some data. **Count:** a loose amount of numbers.

**What it does.**

| Input | What it means |
|---|---|
| **mode** | *per element* or *count* |
| **data** | the elements that get a number each (per element) |
| **along** | one number for each… cell, row; empty: the first level |
| **count** | how many numbers (count) |
| **level** | the name of the new list (*element* by default); the same name as another list, to pair them |
| **minimum**, **maximum** | the range |
| **integers** | yes: whole numbers, from minimum to maximum, both included |
| **seed** | the same seed always gives the same numbers; another seed, others |

**Tips.**
- Random here is repeatable: the design does not change every time you open it, only when you change the seed.
- **Fins with a little variety:** Random *per element* between `-5` and `5`, added to the angle in a **Formula**.

## Point

![Point](/images/manual/nodes/point.png)

**What for.** A point in space: an attractor, a corner, the centre of something.

**How.** Write its **x**, **y** and **z**.

**What it does.**

| Input | What it means |
|---|---|
| **x**, **y**, **z** | its coordinates in metres; a list in any of them gives many points |

**Tips.**
- If a coordinate is a list, you get many points. Two lists with different names give a grid of points.
  [Lists with names](/manual/key-ideas/named-lists/)
- X goes east, Y goes north, Z goes up.

## Yes or no

**What for.** A switch: to turn a part of the model on or off, or to compare two variants.

**How.** Connect it to the **condition** of a **Choose**, which then gives one variant or the other.

**What it does.**

| Input | What it means |
|---|---|
| **value** | *yes* or *no*: a switch on the card |

**Tips.**
- **A flat roof or a pitched one:** each roof to **yes** and **no** of a **Choose**, and the switch decides which
  one is seen and exported.

## Info

**What for.** To read what a cable carries: numbers, a list, points. It passes it on unchanged, so you can put it in
the middle of a chain.

**How.** Connect anything to its **value** and read it on the card.

**What it does.**

| Input | What it means |
|---|---|
| **value** | what you want to read; it comes out as it went in |

**Tips.**
- **Before a long chain fails**, an Info in the middle shows whether the numbers are what you expected.

## Repeat

**What for.** To make a short list go with a long one: a pattern of three bay widths repeated along a facade of 20.

**How.** Connect the **data**, choose the **level** and write the final **length**.

**What it does.**

| Input | What it means |
|---|---|
| **data** | the list to repeat |
| **level** | which level, if there are several; empty: the only one |
| **length** | how many elements it must have in the end |

**Tips.**
- `2; 6; 1` repeated up to 5 gives `2; 6; 1; 2; 6`.

## Merge

**What for.** To put two to eight things **side by side**, with a new level: a curve and its footprint, to join them
with a surface; the start, the middle and the end of each line, for a curve through the three.

**How.** Connect **a** and **b**; connect the last one and another input appears, up to **h**.

**What it does.**

| Input | What it means |
|---|---|
| **a … h** | what you merge |
| **level** | the name of the new level (*part* by default) |

**Tips.**
- **A roof between two edges:** the two edge curves into Merge, then a **Loft** along *part*.

## Merge lists

**What for.** To put lists **one after the other** in a single list: the edges of a box and some extra bars.

**How.** Connect **a** and **b**; another input appears each time, up to **h**.

**What it does.**

| Input | What it means |
|---|---|
| **a … h** | the lists that go one after the other |
| **level** | the name of the joined list (*element* by default) |

**Tips.**
- **Merge** puts things side by side and adds a level; **Merge lists** puts them in a row in one list.

## Code

**What for.** For what the nodes do not reach: a loop, a function that calls itself, a rule of your own. Most
designs never need it.

**How.** Write a short piece of **Python**. What you connect to **a … h** reaches the code under those letters, and
what the code leaves in `result` comes out of the node.

**What it does.**

| Input | What it means |
|---|---|
| **code** | up to 200 lines of Python that leave their answer in `result` |
| **a … h** | the values the code uses |
| **levels** | the name of the list the code gives; for lists inside lists, one name each, separated by `;` |

**Tips.**
- The code runs **apart from the app and with limits**: it works with numbers, lists, points, lines and meshes, and
  it is made not to open files, use the network or run other programs.
- A new Code node already brings a small example: a wave of points to start from.
