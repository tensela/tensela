"""Plain bodies for the pieces of a scaffold: prisms of a few sides along segments (tubes, rosettes, plates), many at
once, so a stand of thousands of pieces still moves quickly. Approximate: to see and count, not to manufacture."""
from __future__ import annotations

import numpy as np


def prisms(starts, ends, radius: float, sides: int = 6, turn: float = 0.0) -> tuple[np.ndarray, np.ndarray]:
    """One closed prism of `sides` sides around each segment start → end: its points (n·2·sides, 3) and triangles."""
    starts = np.asarray(starts, float).reshape(-1, 3)
    ends = np.asarray(ends, float).reshape(-1, 3)
    n = len(starts)
    if n == 0:
        return np.zeros((0, 3)), np.zeros((0, 3), np.int64)
    d = ends - starts
    d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-12)
    ref = np.where(np.abs(d[:, 2:3]) > 0.9, [[1.0, 0.0, 0.0]], [[0.0, 0.0, 1.0]])
    u = np.cross(d, ref)
    u /= np.linalg.norm(u, axis=1, keepdims=True)
    v = np.cross(d, u)
    a = turn + np.arange(sides) * 2 * np.pi / sides
    ring = radius * (np.cos(a)[None, :, None] * u[:, None, :] + np.sin(a)[None, :, None] * v[:, None, :])
    points = np.concatenate([starts[:, None, :] + ring, ends[:, None, :] + ring], axis=1)   # (n, 2·sides, 3)
    k = np.arange(sides)
    k1 = (k + 1) % sides
    side = np.concatenate([np.stack([k, k1, sides + k1], 1), np.stack([k, sides + k1, sides + k], 1)])
    fan = np.arange(1, sides - 1)
    bottom = np.stack([np.zeros_like(fan), fan + 1, fan], 1)
    top = sides + np.stack([np.zeros_like(fan), fan, fan + 1], 1)
    one = np.concatenate([side, bottom, top])
    faces = (one[None, :, :] + (np.arange(n) * 2 * sides)[:, None, None]).reshape(-1, 3)
    return points.reshape(-1, 3), faces


def join(*parts) -> tuple[np.ndarray, np.ndarray]:
    """Several (points, faces) as one."""
    points, faces, offset = [], [], 0
    for p, f in parts:
        if len(p):
            points.append(p)
            faces.append(f + offset)
            offset += len(p)
    if not points:
        return np.zeros((0, 3)), np.zeros((0, 3), np.int64)
    return np.concatenate(points), np.concatenate(faces)


def boxes(centres, e1, e2, sizes) -> tuple[np.ndarray, np.ndarray]:
    """One box around each centre: along e1, e2 and their cross, of sizes (n, 3); for platforms and toe boards."""
    centres = np.asarray(centres, float).reshape(-1, 3)
    n = len(centres)
    if n == 0:
        return np.zeros((0, 3)), np.zeros((0, 3), np.int64)
    e1 = np.asarray(e1, float).reshape(-1, 3)
    e2 = np.asarray(e2, float).reshape(-1, 3)
    e3 = np.cross(e1, e2)
    half = np.asarray(sizes, float).reshape(-1, 3) / 2
    signs = np.array([[x, y, z] for z in (-1, 1) for y in (-1, 1) for x in (-1, 1)], float)   # (8, 3)
    points = (centres[:, None, :] + signs[None, :, 0:1] * (e1 * half[:, 0:1])[:, None, :]
              + signs[None, :, 1:2] * (e2 * half[:, 1:2])[:, None, :]
              + signs[None, :, 2:3] * (e3 * half[:, 2:3])[:, None, :])
    one = np.array([[0, 2, 3], [0, 3, 1], [4, 5, 7], [4, 7, 6], [0, 1, 5], [0, 5, 4],
                    [2, 6, 7], [2, 7, 3], [0, 4, 6], [0, 6, 2], [1, 3, 7], [1, 7, 5]])
    faces = (one[None, :, :] + (np.arange(n) * 8)[:, None, None]).reshape(-1, 3)
    return points.reshape(-1, 3), faces


def prism_polygons(sides: int) -> list[list[int]]:
    """The faces of one prism of `prisms` as polygons (its sides, four corners; its two ends, `sides` corners), with
    the same outward turn as its triangles: for a file that keeps faces as they are (IFC)."""
    k = range(sides)
    walls = [[i, (i + 1) % sides, sides + (i + 1) % sides, sides + i] for i in k]
    return walls + [[0] + list(range(sides - 1, 0, -1)), [sides + i for i in k]]


#: The faces of one box of `boxes` as polygons.
BOX_POLYGONS = [[0, 2, 3, 1], [4, 5, 7, 6], [0, 1, 5, 4], [2, 6, 7, 3], [0, 4, 6, 2], [1, 3, 7, 5]]
