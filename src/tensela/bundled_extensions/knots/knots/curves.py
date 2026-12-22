"""The curves of the knots, as arrays of points (each curve closed: its last point is not its first again).

    torus_knot(2, 3, 2.0, 0.8)          → [array (n, 3)], the trefoil on a torus of radius 2 and 0.8
    torus_knot(2, 4, 2.0, 0.8)          → two curves linked (2 and 4 share a factor)
    lissajous_knot((3, 2, 7), (6, 40, 0), 1.0)
    figure_eight(1.0)

A torus knot of p and q goes p times round the axis of the torus and q times through its hole; when p and q share a
factor g, it is g curves linked, each a knot of p/g and q/g turned a little round the tube.
"""
from __future__ import annotations

from math import gcd

import numpy as np


def _t(points: int) -> np.ndarray:
    return np.linspace(0.0, 2.0 * np.pi, int(points), endpoint=False)


def torus_knot(p: int, q: int, radius: float, tube: float, points: int = 400) -> list[np.ndarray]:
    p, q = int(p), int(q)
    g = gcd(p, q)
    p1, q1 = p // g, q // g
    t = _t(points)
    curves = []
    for k in range(g):
        phi = p1 * t
        theta = q1 * t + 2.0 * np.pi * k / (g * p1)    # each copy turned round the tube, between the others
        ring = radius + tube * np.cos(theta)
        curves.append(np.column_stack([ring * np.cos(phi), ring * np.sin(phi), tube * np.sin(theta)]))
    return curves


def lissajous_knot(frequencies, phases_degrees, radius: float, points: int = 600) -> list[np.ndarray]:
    nx, ny, nz = (int(f) for f in frequencies)
    fx, fy, fz = (np.radians(float(a)) for a in phases_degrees)
    t = _t(points)
    return [radius * np.column_stack([np.cos(nx * t + fx), np.cos(ny * t + fy), np.cos(nz * t + fz)])]


def figure_eight(radius: float, points: int = 400) -> list[np.ndarray]:
    """The figure-eight knot (4₁), the simplest after the trefoil: it crosses itself four times."""
    t = _t(points)
    ring = 2.0 + np.cos(2.0 * t)
    return [radius / 3.0 * np.column_stack([ring * np.cos(3.0 * t), ring * np.sin(3.0 * t), np.sin(4.0 * t)])]
