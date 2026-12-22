"""Rings crossed like an armillary sphere, each one waving out of its plane: their curves, and their own ribbons with a
twist that oscillates along them (seen edge on, then face on).

    settings = Rings(count=4, tilt=28.0, ...)
    curves(settings)        → array (count, points, 3): one closed curve for each ring
    ribbons(settings)       → (array (count, vertices, 3), faces): one band for each ring, all with the same faces

The randomness uses Python's own generator with the seed, ring after ring, as the add-on for Blender it comes from:
the same settings give the same rings.
"""
from __future__ import annotations

import math
import random
from dataclasses import dataclass

import numpy as np


@dataclass
class Rings:
    count: int = 4
    spread: float = 360.0          # degrees in which the rings are shared round the axis (360: evenly)
    start: float = 20.0            # degrees the whole set is turned round the axis
    tilt: float = 28.0             # degrees each ring leans (0: all facing, 90: meridians)
    alternate: bool = False        # the odd ones lean the other way
    waves: int = 2                 # waves of each ring out of its plane
    amplitude: float = 0.06        # their height, a fraction of the radius
    shift: float = 45.0            # degrees the waves move from one ring to the next
    seed: int = 0
    randomness: float = 0.3        # 0: none
    radius: float = 1.0
    eccentricity: float = 0.0      # flattened into an ellipse
    step_in: float = 0.015         # how much each ring is smaller than the one before (so they do not cut each other)
    width: float = 0.18            # of the ribbon
    thickness: float = 0.01        # of the ribbon (0: a band with no thickness)
    facing: float = 65.0           # degrees: 0 a band like a cylinder, 90 flat like a washer
    half_turns: int = 0            # of the ribbon along its ring (odd: a Möbius band)
    twist: float = 45.0            # degrees of the twist that oscillates along it
    twist_waves: int = 0           # its oscillations (0: as many as the waves)
    points: int = 256              # along each ring


def _rotation(axis: str, angle: float) -> np.ndarray:
    c, s = math.cos(angle), math.sin(angle)
    if axis == "x":
        return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


def _each(r: Rings):
    """What changes from ring to ring (with its randomness), in order: as the add-on draws its numbers."""
    rng = random.Random(int(r.seed))

    def jitter(scale):
        return (rng.random() * 2.0 - 1.0) * scale * r.randomness

    step = r.spread / r.count
    for i in range(r.count):
        turn = math.radians(r.start) + math.radians(step) * i + math.radians(jitter(step * 0.5))
        tilt = math.radians(r.tilt)
        if r.alternate and i % 2 == 1:
            tilt = -tilt
        tilt += math.radians(jitter(20.0))
        yield {
            "radius": max(1e-4, r.radius * (1.0 + jitter(0.08)) - r.step_in * i),
            "turn": turn,
            "tilt": tilt,
            "phase": rng.random() * 2.0 * math.pi * r.randomness + i * math.radians(r.shift),
            "twist_phase": rng.random() * 2.0 * math.pi * r.randomness,
            "amplitude": r.amplitude * r.radius * (1.0 + jitter(0.5)),
            "width": max(1e-4, r.width * (1.0 + jitter(0.3))),
        }


def _centre(r: Rings, ring: dict, t: np.ndarray) -> np.ndarray:
    radius = ring["radius"] * (1.0 + r.eccentricity * np.cos(2.0 * t))
    return np.stack([radius * np.cos(t), radius * np.sin(t),
                     ring["amplitude"] * np.sin(r.waves * t + ring["phase"])], axis=-1)


def _orientation(ring: dict) -> np.ndarray:
    # The axis of the set lies along -y: the rings stand up, seen from the front.
    return _rotation("x", math.radians(90.0)) @ _rotation("z", ring["turn"]) @ _rotation("x", ring["tilt"])


def _t(r: Rings) -> np.ndarray:
    return np.arange(r.points) * (2.0 * math.pi / r.points)


def curves(r: Rings) -> np.ndarray:
    t = _t(r)
    return np.stack([_centre(r, ring, t) @ _orientation(ring).T for ring in _each(r)])


def ribbons(r: Rings) -> tuple[np.ndarray, list[tuple[int, int, int]]]:
    t = _t(r)
    dt = 2.0 * math.pi / r.points
    half_t = r.thickness * 0.5
    twist_waves = r.twist_waves if r.twist_waves > 0 else r.waves
    bodies = []
    for ring in _each(r):
        half_w = ring["width"] * 0.5
        corners = ([(half_w, half_t), (-half_w, half_t), (-half_w, -half_t), (half_w, -half_t)] if half_t > 0
                   else [(half_w, 0.0), (-half_w, 0.0)])
        c = _centre(r, ring, t)
        tangent = _centre(r, ring, t + dt * 0.5) - _centre(r, ring, t - dt * 0.5)
        tangent /= np.linalg.norm(tangent, axis=1, keepdims=True)
        radial = np.column_stack([c[:, 0], c[:, 1], np.zeros(len(t))])
        flat = np.linalg.norm(radial, axis=1) < 1e-9
        radial[flat] = np.column_stack([np.cos(t[flat]), np.sin(t[flat]), np.zeros(flat.sum())])
        n0 = radial - tangent * np.sum(radial * tangent, axis=1, keepdims=True)
        n0 /= np.linalg.norm(n0, axis=1, keepdims=True)
        w0 = np.cross(n0, tangent)
        w0 /= np.linalg.norm(w0, axis=1, keepdims=True)
        theta = (math.radians(r.facing) + r.half_turns * 0.5 * t
                 + math.radians(r.twist) * np.sin(twist_waves * t + ring["twist_phase"]))
        w = w0 * np.cos(theta)[:, None] + n0 * np.sin(theta)[:, None]
        nn = -w0 * np.sin(theta)[:, None] + n0 * np.cos(theta)[:, None]
        section = np.stack([c + w * a + nn * b for a, b in corners], axis=1)       # (points, corners, 3)
        bodies.append(section.reshape(-1, 3) @ _orientation(ring).T)
    return np.stack(bodies), _faces(r.points, 4 if half_t > 0 else 2, r.half_turns)


def _faces(n: int, corners: int, half_turns: int) -> list[tuple[int, int, int]]:
    """The faces of one ring, in triangles: its section has `corners` points (4 a rectangle, 2 a band with no
    thickness), one after the other along the ring. On closing, the section has turned half_turns · 180°."""
    sides = [(0, 1), (1, 2), (2, 3), (3, 0)] if corners == 4 else [(0, 1)]
    if corners == 4:
        moved = (2 * half_turns) % 4                     # each half turn moves the rectangle two corners round
        def closing(k):
            return (k + moved) % 4
    else:
        flipped = half_turns % 2 == 1                    # odd: the two edges of the band swap (Möbius)
        def closing(k):
            return 1 - k if flipped else k
    faces = []
    for i in range(n):
        last = i == n - 1
        j = 0 if last else i + 1
        for a, b in sides:
            a2, b2 = (closing(a), closing(b)) if last else (a, b)
            p, q = i * corners + a, i * corners + b
            r_, s = j * corners + b2, j * corners + a2
            faces += [(p, q, r_), (p, r_, s)]
    return faces
