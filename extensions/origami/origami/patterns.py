"""The patterns of Origami, each as a grid of vertices that folds rigidly: its faces never bend, only turn about
their creases.

Miura-ori. A sheet of parallelograms in zigzag, sides `a` and `b` with the angle `gamma` between them: the creases
along the zigzag and those across it. At the fold angle `theta` (0 flat, pi/2 folded flat on itself) its vertex
(i, j) is at

    x = i · S        y = j · L + (V if i is odd)        z = H if j is odd

with H = a sin θ sin γ, S = b cos θ tan γ / √(1 + cos² θ tan² γ), L = a √(1 − sin² θ sin² γ),
V = b / √(1 + cos² θ tan² γ) (Schenk and Guest, «Geometry of Miura-folded metamaterials», 2013). Every side keeps its
length and every face its angles: it folds in a single gesture, all its faces at once.

Yoshimura. Rows of isosceles triangles (base `a`, height `h`), every other line shifted half a base: diamonds that
roll into a vault, then a tube. Every line becomes a polygon on a circle, each base turning 2β, and the next line,
β further round, comes closer by what the chord takes: it rolls rigidly too, all its faces at once, until it closes
into a tube (or folds flat, if that comes first).

Waterbomb. Bases 2a × 2b, each an X and a midline, every other row shifted half a base. It cannot roll rigidly from
flat: its faces bend a little (about 1 % halfway to a tube of 8 bases, 2 % closed), so it is solved as paper does,
keeping its sides as long as they can be, with every base alike (the tube's symmetry).

Kresling. Rows of triangles in a helix round a polygon of n sides: a tower that twists as it folds. It has two
shapes where every side keeps its length, open (story height H, the turn φ0) and folded flat (height 0, the turn
φ1), with φ0 + φ1 = π + α and H² = −4R² cos(φ1 − α/2) cos(α/2) (α = 2π/n, R the polygon's radius). In between its
faces stretch a little (that is what makes it snap from one to the other): the turn goes from φ0 to φ1, and the
height is the one that keeps its sides closest to their length (a few % at most).
"""
from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache

import numpy as np


@dataclass
class Sheet:
    """A pattern at one moment: its vertices and its faces (each its corners, in order, counterclockwise seen from
    above when the sheet is flat)."""
    points: np.ndarray
    faces: np.ndarray           # faces · corners (4 for the Miura-ori, 3 for the others)
    columns: int
    rows: int
    plain: frozenset = frozenset()  # sides that only split a flat face in two (not creases)


def normals(sheet: Sheet) -> np.ndarray:
    """The unit normal of each face (Newell's: any number of corners)."""
    p = sheet.points[sheet.faces]
    n = np.cross(p, np.roll(p, -1, axis=1)).sum(axis=1)
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-300)


def _faces(columns: int, rows: int) -> np.ndarray:
    def at(i, j):
        return j * (columns + 1) + i
    return np.array([[at(i, j), at(i + 1, j), at(i + 1, j + 1), at(i, j + 1)]
                     for j in range(rows) for i in range(columns)], dtype=np.int64)


def miura(columns: int, rows: int, a: float, b: float, gamma: float, theta: float) -> Sheet:
    """The Miura-ori of `columns` × `rows` parallelograms at the fold angle `theta` (radians, 0 to pi/2)."""
    s, c = np.sin(theta), np.cos(theta)
    t = np.tan(gamma)
    root = np.sqrt(1 + (c * t) ** 2)
    H = a * s * np.sin(gamma)
    S = b * c * t / root
    L = a * np.sqrt(max(1 - (s * np.sin(gamma)) ** 2, 0.0))
    V = b / root
    i, j = np.meshgrid(np.arange(columns + 1), np.arange(rows + 1))
    points = np.column_stack([(i * S).ravel(), (j * L + V * (i % 2)).ravel(), (H * (j % 2)).ravel()])
    return Sheet(points.astype(float), _faces(columns, rows), columns, rows)


def creases(sheet: Sheet) -> list[tuple[int, int, int, int]]:
    """The inner creases: each its two ends and the two faces on either side."""
    sides: dict = {}
    for f, face in enumerate(sheet.faces):
        for k in range(len(face)):
            edge = tuple(sorted((int(face[k]), int(face[(k + 1) % len(face)]))))
            sides.setdefault(edge, []).append(f)
    return [(p, q, *fs) for (p, q), fs in sorted(sides.items()) if len(fs) == 2 and (p, q) not in sheet.plain]


def outline(sheet: Sheet) -> np.ndarray:
    """The edge of the sheet, closed, going round: its sides that belong to one face only, one after another."""
    count: dict = {}
    for face in sheet.faces:
        for k in range(len(face)):
            p, q = int(face[k]), int(face[(k + 1) % len(face)])
            count[(p, q)] = count.get((p, q), 0) + 1
    after = {p: q for (p, q) in count if (q, p) not in count}
    start = min(after)
    ring, p = [start], after[start]
    while p != start:
        ring.append(p)
        p = after[p]
    return sheet.points[ring + ring[:1]]


def mountains(folded: Sheet) -> set[tuple[int, int]]:
    """Which creases are mountains, seen from above (+z, the side the flat sheet faces): where the sheet bends away
    from that side. Each face goes round counterclockwise seen from above, so a crease runs one way in the face on
    its left and the other way in the face on its right; the turn from the left face's normal to the right one's
    tells the bend."""
    normal = normals(folded)
    left = {}
    for f, face in enumerate(folded.faces):
        for k in range(len(face)):
            left[(int(face[k]), int(face[(k + 1) % len(face)]))] = f
    found = set()
    for p, q, _, _ in creases(folded):
        f, g = (left[(p, q)], left[(q, p)]) if (p, q) in left else (left[(q, p)], left[(p, q)])
        a, b = (p, q) if (p, q) in left else (q, p)
        bend = float(np.dot(np.cross(normal[f], normal[g]), folded.points[b] - folded.points[a]))
        if bend > 0:
            found.add((p, q))
    return found


def _chord(radius: float, turn: float) -> float:
    return 2 * radius * abs(np.sin(turn / 2))


def yoshimura(columns: int, rows: int, a: float, h: float, moment: float) -> Sheet:
    """The Yoshimura of `columns` bases along its lines and `rows` rows of triangles, rolled up to its moment (0
    flat, 1 closed into a tube, or folded flat if that comes first). Its lines run along x, and it rolls about an
    axis along y, upwards."""
    side = np.hypot(h, a / 2)
    flat_turn = 2 * np.arccos(min(a / (2 * side), 1.0))
    beta = float(np.clip(moment, 0.0, 1.0)) * min(np.pi / columns, flat_turn)
    where, lines = [], []
    for j in range(rows + 1):
        steps = range(columns + 1) if j % 2 == 0 else [i + 0.5 for i in range(columns + 1)]
        lines.append([len(where) + k for k in range(len(steps))])
        where += [(u, j) for u in steps]
    u, j = np.array(where, float).T
    if beta < 1e-9:
        points = np.column_stack([u * a, j * h, np.zeros_like(u)])
    else:
        radius = a / (2 * np.sin(beta))
        rise = np.sqrt(max(side ** 2 - _chord(radius, beta) ** 2, 0.0))
        turn = 2 * beta * (u - columns / 2)
        points = np.column_stack([radius * np.sin(turn), j * rise, radius * (1 - np.cos(turn))])
    faces = []
    for r in range(rows):
        low, high = lines[r], lines[r + 1]
        for i in range(columns):
            if r % 2 == 0:                     # from a line of whole steps to one of half steps
                faces += [(low[i], low[i + 1], high[i]), (low[i + 1], high[i + 1], high[i])]
            else:
                faces += [(low[i], high[i + 1], high[i]), (low[i], low[i + 1], high[i + 1])]
    return Sheet(points, np.array(faces, dtype=np.int64), columns, rows)


def kresling_limit(n: int, a: float) -> float:
    """How tall a story of a Kresling can be, with `n` sides of `a`."""
    alpha = 2 * np.pi / n
    return 2 * (a / (2 * np.sin(np.pi / n))) * np.sqrt(np.cos(alpha / 2))


def _kresling_turns(n: int, a: float, height: float) -> tuple[float, float, float]:
    alpha = 2 * np.pi / n
    radius = a / (2 * np.sin(np.pi / n))
    folded = alpha / 2 + np.arccos(np.clip(-height ** 2 / (4 * radius ** 2 * np.cos(alpha / 2)), -1.0, 1.0))
    return radius, np.pi + alpha - folded, folded


def _kresling_faces(n: int, rows: int) -> np.ndarray:
    def at(i, k):
        return k * (n + 1) + i
    faces = []
    for k in range(rows):
        for i in range(n):
            faces += [(at(i, k), at(i + 1, k), at(i, k + 1)), (at(i + 1, k), at(i + 1, k + 1), at(i, k + 1))]
    return np.array(faces, dtype=np.int64)


#: How far apart the stories of a Kresling stay when it is folded flat (a share of a story's height).
_STACKED = 0.03


def kresling(n: int, rows: int, a: float, height: float, moment: float) -> Sheet:
    """The Kresling tower of `n` sides of `a` and `rows` stories `height` tall, at its moment: 0 open, 1 folded
    flat (each story a hair above the last). Its axis is z, from the ground up; the last column of each story is its
    first again (the seam)."""
    alpha = 2 * np.pi / n
    radius, open_turn, folded_turn = _kresling_turns(n, a, height)
    c2 = height ** 2 + _chord(radius, open_turn) ** 2
    d2 = height ** 2 + _chord(radius, open_turn - alpha) ** 2
    m = float(np.clip(moment, 0.0, 1.0))
    turn = open_turn + m * (folded_turn - open_turn)
    rise = np.sqrt(max((c2 - _chord(radius, turn) ** 2 + d2 - _chord(radius, turn - alpha) ** 2) / 2, 0.0))
    # Folded flat, each story still a hair above the last, as paper stacks: its layers are seen, not on each other.
    rise = max(rise, _STACKED * height)
    i, k = np.meshgrid(np.arange(n + 1), np.arange(rows + 1))
    angle = (i * alpha + k * turn).ravel()
    points = np.column_stack([radius * np.cos(angle), radius * np.sin(angle), (k * rise).ravel()])
    return Sheet(points, _kresling_faces(n, rows), n, rows)


def kresling_flat(n: int, rows: int, a: float, height: float) -> Sheet:
    """The Kresling as it is cut: rows of the same triangles, a strip leaning to one side."""
    radius, open_turn, _ = _kresling_turns(n, a, height)
    c = np.hypot(height, _chord(radius, open_turn))
    d = np.hypot(height, _chord(radius, open_turn - 2 * np.pi / n))
    dx = (c ** 2 - d ** 2 + a ** 2) / (2 * a)
    dy = np.sqrt(max(c ** 2 - dx ** 2, 0.0))
    i, k = np.meshgrid(np.arange(n + 1), np.arange(rows + 1))
    points = np.column_stack([(i * a + k * dx).ravel(), (k * dy).ravel(), np.zeros(i.size)])
    return Sheet(points.astype(float), _kresling_faces(n, rows), n, rows)


_HELD = 1e4
_STILL = 0.05


class _Waterbomb:
    """The waterbomb of `rows` rows of bases 2a × 2b, as it rolls: every base alike (each turned `turn` from the
    last, about an axis along y), so only one column is solved. Its vertices, by kind: the centre of each base C_r,
    and on the lines between rows, U_j (under a corner) and D_j (under a midpoint)."""

    def __init__(self, rows: int, a: float, b: float):
        self.rows, self.a, self.b = rows, a, b
        flat, share = {}, {}                           # each kind: where it is flat, and its turn in bases
        for r in range(rows):
            flat[("C", r)] = np.array([r * a, 2 * r * b])
            share[("C", r)] = r / 2
        for j in range(-1, rows):
            corner = np.array([j * a, 2 * j * b])
            flat[("U", j)] = corner + [a, b]
            share[("U", j)] = (j + 1) / 2
            flat[("D", j)] = corner + [0, b]
            share[("D", j)] = j / 2
        self.flat, self.share = flat, share
        self.kinds = list(flat)
        self.slot = {kind: 2 * i for i, kind in enumerate(self.kinds)}
        self.heights = np.array([self.slot[kind] + 1 for kind in self.kinds])
        faces = []
        for r in range(rows):
            c, left = (("C", r), 0), (("C", r), -1)
            up_left, up, up_mid = (("U", r), -1), (("U", r), 0), (("D", r), 0)
            down_mid, down_next, down_corner = (("D", r - 1), 0), (("D", r - 1), 1), (("U", r - 1), 0)
            faces += [[c, left, up_left], [c, up_left, up_mid, up], [c, down_mid, left],
                      [c, down_next, down_corner, down_mid]]
        self.faces = faces
        pairs = [(f[i], f[j]) for f in faces for i in range(len(f)) for j in range(i + 1, len(f))]
        self.p = np.array([[self.slot[v[0]], v[1], share[v[0]]] for v, _ in pairs])
        self.q = np.array([[self.slot[w[0]], w[1], share[w[0]]] for _, w in pairs])
        self.length = np.array([np.linalg.norm(self.at_flat(v) - self.at_flat(w)) for v, w in pairs])

    def at_flat(self, vertex) -> np.ndarray:
        kind, k = vertex
        return self.flat[kind] + k * np.array([2 * self.a, 0.0])

    def _where(self, x, index):
        radius, y = x[index[:, 0].astype(int)], x[index[:, 0].astype(int) + 1]
        turn = (index[:, 2] + index[:, 1]) * x[-1]
        return np.stack([radius * np.sin(turn), y, radius * np.cos(turn)], 1)

    def _residual(self, x, turn, before=None):
        stretch = (np.linalg.norm(self._where(x, self.p) - self._where(x, self.q), axis=1) - self.length) / self.a
        # The turn of each base and where the first centre is (along the axis) are held, not just asked for.
        held = [_HELD * (x[-1] - turn), _HELD * x[self.slot[("C", 0)] + 1] / self.a]
        # And each step moves the rows along the axis as little as it can: folding the rows over each other along
        # their lines keeps every side too, and without this the sheet slips into it (an accordion, not a tube).
        if before is None:
            before = x
        return np.concatenate([stretch, held, _STILL * (x[self.heights] - before[self.heights]) / self.a])

    def _jacobian(self, x):
        """The derivative of each residual by each unknown: a side's length moves with the radius, height and turn
        of its two ends (and the turn of all)."""
        jacobian = np.zeros((len(self.p) + 2 + len(self.heights), len(x)))
        rows = np.arange(len(self.p))
        p, q = self._where(x, self.p), self._where(x, self.q)
        unit = (p - q) / np.maximum(np.linalg.norm(p - q, axis=1, keepdims=True), 1e-300) / self.a
        for index, sign in ((self.p, 1.0), (self.q, -1.0)):
            slot = index[:, 0].astype(int)
            share = index[:, 2] + index[:, 1]
            turn = share * x[-1]
            radius = x[slot]
            by_radius = np.stack([np.sin(turn), np.zeros_like(turn), np.cos(turn)], 1)
            by_turn = share[:, None] * np.stack([radius * np.cos(turn), np.zeros_like(turn), -radius * np.sin(turn)], 1)
            np.add.at(jacobian, (rows, slot), sign * (unit * by_radius).sum(1))
            np.add.at(jacobian, (rows, slot + 1), sign * unit[:, 1])
            jacobian[rows, -1] += sign * (unit * by_turn).sum(1)
        base = len(self.p)
        jacobian[base, -1] = _HELD
        jacobian[base + 1, self.slot[("C", 0)] + 1] = _HELD / self.a
        jacobian[base + 2 + np.arange(len(self.heights)), self.heights] = _STILL / self.a
        return jacobian

    def solve(self, x, turn):
        """From `x`, the shape at `turn` that keeps its sides closest to their length (Levenberg-Marquardt)."""
        damping = 1e-3
        before = x.copy()
        r = self._residual(x, turn, before)
        for _ in range(40):
            jacobian = self._jacobian(x)
            normal = jacobian.T @ jacobian
            step = -np.linalg.solve(normal + damping * np.diag(np.diag(normal) + 1e-12), jacobian.T @ r)
            tried = self._residual(x + step, turn, before)
            if tried @ tried < r @ r:
                x, r, damping = x + step, tried, max(damping / 3, 1e-12)
                if np.abs(step).max() < 1e-10 * self.a:
                    break
            else:
                damping *= 4
                if damping > 1e8:
                    break
        return x

    def start(self, turn):
        x = np.zeros(2 * len(self.kinds) + 1)
        for kind in self.kinds:
            x[self.slot[kind]] = 2 * self.a / turn
            x[self.slot[kind] + 1] = self.flat[kind][1]
        x[-1] = turn
        return x


#: How many shapes the waterbomb is solved at, from flat to its end; in between, they are blended.
_WATERBOMB_STEPS = 24


@lru_cache(maxsize=16)
def _waterbomb_path(rows: int, a: float, b: float, end: float):
    model = _Waterbomb(rows, a, b)
    turns = np.linspace(0.0, end, _WATERBOMB_STEPS + 1)[1:]
    x, path = model.start(turns[0] / 4), []
    for t in np.linspace(turns[0] / 4, turns[0], 4):
        x = model.solve(x, t)
    for t in turns:
        x = model.solve(x, t)
        path.append(x.copy())
    return model, turns, path


def waterbomb(columns: int, rows: int, a: float, b: float, moment: float) -> Sheet:
    """The waterbomb of `columns` bases 2a wide and `rows` rows 2b tall, at its moment: 0 flat, 1 rolled into a tube
    (each base turned a quarter at most). Faces stay as close to flat and true as paper lets them."""
    end = min(2 * np.pi / columns, np.pi / 2)
    m = float(np.clip(moment, 0.0, 1.0))
    model = _Waterbomb(rows, a, b) if m <= 0 else None
    if m > 0:
        model, turns, path = _waterbomb_path(rows, a, b, end)
        at = m * end
        k = int(np.searchsorted(turns, at))
        if k == 0:
            # Before the first solved shape: the flat sheet bent gently, so the first steps look smooth.
            x = path[0].copy()
            share = at / turns[0]
        else:
            k = min(k, len(turns) - 1)
            share = (at - turns[k - 1]) / (turns[k] - turns[k - 1])
            x = path[k - 1] + share * (path[k] - path[k - 1])
    vertices, index, faces, plain = [], {}, [], set()
    for r in range(rows):
        shift = r // 2
        for column in range(columns):
            k_ = column - shift
            for face in model.faces[4 * r: 4 * r + 4]:
                ids = []
                for kind, k0 in face:
                    key = (kind, k0 + k_)
                    if key not in index:
                        index[key] = len(vertices)
                        vertices.append(key)
                    ids.append(index[key])
                if len(ids) == 4:
                    faces += [(ids[0], ids[1], ids[2]), (ids[0], ids[2], ids[3])]
                    plain.add(tuple(sorted((ids[0], ids[2]))))
                else:
                    faces.append(tuple(ids))
    flat = np.array([model.at_flat(v) for v in vertices])
    flat = np.column_stack([flat, np.zeros(len(flat))])
    if m <= 0:
        points = flat
    else:
        kinds = np.array([[model.slot[kind], k, model.share[kind]] for kind, k in vertices])
        bent = model._where(x, kinds)
        reference = x[model.slot[("C", 0)]]
        points = np.column_stack([bent[:, 0], bent[:, 1], reference - bent[:, 2]])
        if k == 0:
            points = flat + share * (points - flat)
    faces = np.array(faces, dtype=np.int64)
    # Counterclockwise seen from above, flat.
    q = flat[faces]
    turned = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0])[:, 2] < 0
    faces[turned] = faces[turned][:, ::-1]
    return Sheet(points, faces, columns, rows, frozenset(plain))
