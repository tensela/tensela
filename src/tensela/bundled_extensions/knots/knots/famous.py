"""The famous surfaces, each from its formula, as grids of points: rows along u, columns along v. A closed surface
repeats its first row (or column) at the end, so its panels go all the way round.

    surface("torus", size=2.0, tube=0.8, divisions=64) → [array (rows, columns, 3)]
    surface("Scherk", size=2.0, arcs=3, ...)             → one grid for each tile of its checkerboard

Sizes are in metres: of the torus, the cyclide and the Möbius band, the radius to the middle of the tube or the band;
of the catenoid, its waist; of the others, how far they reach from their centre.
"""
from __future__ import annotations

import math

import numpy as np

SHAPES = ("Möbius band", "Klein bottle", "torus", "Dupin cyclide", "catenoid", "helicoid", "Enneper", "Scherk",
          "Boy surface")


def _grid(u0, u1, v0, v1, rows, columns):
    u, v = np.meshgrid(np.linspace(u0, u1, rows), np.linspace(v0, v1, columns), indexing="ij")
    return u, v


def _reach(points: np.ndarray, size: float) -> np.ndarray:
    """Scaled round its centre so it reaches `size` from it, measured across (in plan)."""
    centre = (points.reshape(-1, 3).max(axis=0) + points.reshape(-1, 3).min(axis=0)) / 2
    points = points - centre
    across = np.hypot(points[..., 0], points[..., 1]).max()
    return points * (size / across)


def mobius(size, width, n):
    u, v = _grid(0.0, 2 * math.pi, -width / 2, width / 2, 2 * n + 1, max(3, n // 4 + 1))
    ring = size + v * np.cos(u / 2)
    return [np.stack([ring * np.cos(u), ring * np.sin(u), v * np.sin(u / 2)], axis=-1)]


def klein(size, tube, n):
    """The Klein bottle in its figure of eight, the one that never cuts itself: a figure of eight that turns half round
    as it goes round the ring. `size` is the radius to the middle of the tube, `tube` how far the eight reaches from
    that middle."""
    u, v = _grid(0.0, 2 * math.pi, 0.0, 2 * math.pi, 2 * n + 1, n + 1)
    r = tube / 1.25                                     # the eight reaches 1.25 times r from its middle
    ring = size + r * (np.cos(u / 2) * np.sin(v) - np.sin(u / 2) * np.sin(2 * v))
    return [np.stack([ring * np.cos(u), ring * np.sin(u),
                      r * (np.sin(u / 2) * np.sin(v) + np.cos(u / 2) * np.sin(2 * v))], axis=-1)]


def torus(size, tube, n):
    return cyclide(size, tube, 0.0, n)


def cyclide(size, tube, shrink, n):
    """The ring Dupin cyclide: a torus whose tube grows on one side and shrinks on the other (with shrink 0, the
    torus). a = size, d = tube, c = shrink · tube, b² = a² − c²."""
    a, d = size, tube
    c = shrink * tube
    b = math.sqrt(a * a - c * c)
    u, v = _grid(0.0, 2 * math.pi, 0.0, 2 * math.pi, 2 * n + 1, n + 1)
    below = a - c * np.cos(u) * np.cos(v)
    return [np.stack([(d * (c - a * np.cos(u) * np.cos(v)) + b * b * np.cos(u)) / below,
                      b * np.sin(u) * (a - d * np.cos(v)) / below,
                      b * np.sin(v) * (c * np.cos(u) - d) / below], axis=-1)]


def catenoid(size, height, morph, turns, n):
    """The catenoid (a membrane between two hoops, morph 0) bending into the helicoid (a spiral stair, morph 1)
    without stretching: the same surface, its points move. `turns` of the helicoid (the catenoid closes in one)."""
    theta = (1.0 - morph) * math.pi / 2
    half = height / (2 * size)
    u, v = _grid(-math.pi * turns, math.pi * turns, -half, half, int(2 * n * turns) + 1, max(9, n // 2 + 1))
    x = math.cos(theta) * np.sinh(v) * np.sin(u) + math.sin(theta) * np.cosh(v) * np.cos(u)
    y = -math.cos(theta) * np.sinh(v) * np.cos(u) + math.sin(theta) * np.cosh(v) * np.sin(u)
    z = u * math.cos(theta) + v * math.sin(theta)
    return [size * np.stack([x, y, z], axis=-1)]


def helicoid(size, rise, turns, n):
    """The helicoid, the spiral stair: straight lines through its axis, from one side to the other, rising `rise`
    metres in each turn. Rows along the spiral, columns across: its isocurves across are the steps."""
    u, v = _grid(0.0, 2 * math.pi * turns, -size, size, int(2 * n * turns) + 1, max(9, n // 2 + 1))
    return [np.stack([v * np.cos(u), v * np.sin(u), rise * u / (2 * math.pi)], axis=-1)]


def enneper(size, reach, n):
    r, t = _grid(0.0, reach, 0.0, 2 * math.pi, n // 2 + 1, 2 * n + 1)
    u, v = r * np.cos(t), r * np.sin(t)
    p = np.stack([u - u ** 3 / 3 + u * v * v, v - v ** 3 / 3 + v * u * u, u * u - v * v], axis=-1)
    return [_reach(p, size)]


def scherk(size, arcs, n):
    """Scherk's first surface, z = ln(cos y / cos x): a checkerboard of saddles, each rising to two sides and falling to
    the other two, `arcs` along each side; cut a little before it goes up for ever."""
    edge = math.pi / 2 - 0.12
    s = np.sin(np.linspace(-1.0, 1.0, n + 1) * math.pi / 2) * edge          # closer together towards the edges
    x, y = np.meshgrid(s, s, indexing="ij")
    z = np.log(np.cos(y) / np.cos(x))
    scale = size / math.pi
    tiles = []
    for i in range(arcs):
        for j in range(arcs):
            if (i + j) % 2 == 0:
                cx, cy = (i - (arcs - 1) / 2) * math.pi, (j - (arcs - 1) / 2) * math.pi
                tiles.append(scale * np.stack([x + cx, y + cy, z], axis=-1))
    return tiles


def boy(size, n):
    """Boy's surface: the projective plane in space, a surface with a single side and no edge."""
    u, v = _grid(0.0, math.pi, 0.0, math.pi, n + 1, n + 1)
    below = 2 - math.sqrt(2) * np.sin(3 * u) * np.sin(2 * v)
    p = np.stack([(math.sqrt(2) * np.cos(v) ** 2 * np.cos(2 * u) + np.cos(u) * np.sin(2 * v)) / below,
                  (math.sqrt(2) * np.cos(v) ** 2 * np.sin(2 * u) - np.sin(u) * np.sin(2 * v)) / below,
                  3 * np.cos(v) ** 2 / below], axis=-1)
    return [_reach(p, size)]
