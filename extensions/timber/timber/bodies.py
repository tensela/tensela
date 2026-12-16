"""Plain bodies for the pieces of a timber frame: boxes, many at once, so a house of hundreds of studs still moves
quickly. Each piece is a box of its real section and length: to see and count, not to manufacture."""
from __future__ import annotations

import numpy as np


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


#: The faces of one box of `boxes` as polygons.
BOX_POLYGONS = [[0, 2, 3, 1], [4, 5, 7, 6], [0, 1, 5, 4], [2, 6, 7, 3], [0, 4, 6, 2], [1, 3, 7, 5]]
