"""What a blank gives: its panels flat, its cut, its creases, and the box folding, with the board's thickness.

It folds as on a table, the printed side below: the first panel stays on the ground and each one turns about its
crease after the one it hangs from, in its stretch of the moment (eased at both ends, as a hand does it).
"""
from __future__ import annotations

import numpy as np

from .blanks import Blank


def _turning(a: np.ndarray, b: np.ndarray, angle: float) -> np.ndarray:
    """The 4 × 4 turn by `angle` (radians, by the right hand) about the line from `a` to `b` (3D points)."""
    u = (b - a) / max(float(np.linalg.norm(b - a)), 1e-300)
    k = np.array([[0.0, -u[2], u[1]], [u[2], 0.0, -u[0]], [-u[1], u[0], 0.0]])
    r = np.eye(3) + np.sin(angle) * k + (1 - np.cos(angle)) * (k @ k)
    m = np.eye(4)
    m[:3, :3] = r
    m[:3, 3] = a - r @ a
    return m


def progress(moment: float, when: tuple[float, float]) -> float:
    """How far a panel has turned at `moment`: 0 before its stretch, 1 after it, eased in between."""
    start, end = when
    p = float(np.clip((moment - start) / max(end - start, 1e-12), 0.0, 1.0))
    return p * p * (3 - 2 * p)


def moves(blank: Blank, moment: float) -> dict[str, np.ndarray]:
    """Where each panel goes at `moment`, folding seen from the printed side (the box forms below the ground: −z)."""
    out = {blank.panels[0].name: np.eye(4)}
    pending = [p for p in blank.panels[1:]]
    while pending:
        rest = []
        for p in pending:
            if p.parent not in out:
                rest.append(p)
                continue
            a, b = np.append(p.crease[0], 0.0), np.append(p.crease[1], 0.0)
            d, w = (b - a)[:2], p.outline.mean(axis=0) - a[:2]
            left = d[0] * w[1] - d[1] * w[0] > 0      # turning by the right hand lifts what is on the left
            done = progress(moment, p.when)
            turn = np.radians(p.angle * done + p.bend * np.sin(np.pi * done))
            out[p.name] = out[p.parent] @ _turning(a, b, -turn if left else turn)
        if len(rest) == len(pending):
            raise ValueError("a panel hangs from one that is not in the blank")
        pending = rest
    return out


def folded(blank: Blank, moment: float, thickness: float) -> tuple[np.ndarray, list[tuple[int, ...]]]:
    """The box at `moment` (0 flat, 1 closed) as plates as thick as the board: its points and faces. Turned over at
    the end so it rises from the ground, standing on its first panel."""
    where = moves(blank, moment)
    points, faces = [], []
    for p in blank.panels:
        m = where[p.name]
        ring = np.column_stack([p.outline, np.zeros(len(p.outline)), np.ones(len(p.outline))]) @ m.T
        inward = m[:3, :3] @ np.array([0.0, 0.0, -1.0])
        n = len(ring)
        start = sum(len(q) for q in points)
        # Its board goes from the middle of the sheet (flat, the blank is one sheet) to its layer as it folds.
        done = 1.0 if p.parent is None else progress(moment, p.when)
        for side, flat_side in zip(p.layer, (-0.5, 0.5)):
            points.append(ring[:, :3] + (flat_side + done * (side - flat_side)) * thickness * inward)
        lo, hi = range(start, start + n), range(start + n, start + 2 * n)
        faces.append(tuple(reversed(lo)))
        faces.append(tuple(hi))
        faces += [(lo[i], lo[(i + 1) % n], hi[(i + 1) % n], hi[i]) for i in range(n)]
    xyz = np.vstack(points)
    # Turned over about the first panel (a half turn about y), and lifted so its board sits on the ground.
    cx = float(blank.panels[0].outline[:, 0].mean())
    xyz = np.column_stack([2 * cx - xyz[:, 0], xyz[:, 1], -xyz[:, 2] - blank.panels[0].layer[0] * thickness])
    return xyz, faces


def flat(blank: Blank) -> tuple[np.ndarray, list[tuple[int, ...]]]:
    """The panels flat on the ground, seen from the printed side: one face each."""
    points, faces, start = [], [], 0
    for p in blank.panels:
        points.append(np.column_stack([p.outline, np.zeros(len(p.outline))]))
        faces.append(tuple(range(start, start + len(p.outline))))
        start += len(p.outline)
    return np.vstack(points), faces


def cut(blank: Blank) -> list[np.ndarray]:
    """What is cut through: the outline of all the panels together (its slots and slits included), and then the
    holes inside it (the slots the tabs go into), each turning anticlockwise, as Lay flat reads a piece."""
    from manifold3d import CrossSection, OpType
    size = float(np.ptp(np.vstack([p.outline for p in blank.panels]), axis=0).max())
    whole = CrossSection.batch_boolean([CrossSection([p.outline.tolist()]) for p in blank.panels], OpType.Add)
    away = [CrossSection([q.tolist()]) for q in blank.slits + blank.cuts]
    if away:                                         # the creases cut through (friction locks), the slots
        whole = whole - CrossSection.batch_boolean(away, OpType.Add)
    rings = [np.asarray(r, float) for r in whole.simplify(size * 1e-9).to_polygons()]
    signed = [_area(r) for r in rings]
    outline = rings[int(np.argmax(signed))]
    holes = [r[::-1] for r, a in zip(rings, signed) if a < 0]
    return [outline] + holes


def _area(ring: np.ndarray) -> float:
    x, y = ring[:, 0], ring[:, 1]
    return 0.5 * float(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1)))


def creases(blank: Blank) -> list[np.ndarray]:
    """Where it folds: the crease of each panel but the first (and of those that do not turn, as the tabs that go on
    from a panel)."""
    return [p.crease for p in blank.panels[1:] if p.angle]
