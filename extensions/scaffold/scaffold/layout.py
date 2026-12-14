"""Where the verticals of a scaffold stand and how they are joined: on a box (a grid), along a plan (a curve, open or
closed, and the rows beside it), or along a wall (its foot). And the ground under each foot."""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from . import system


@dataclass
class Layout:
    """The columns (x, y), the links between them: (a, b, bay index along its line, on an outer face), and the cells
    a platform can lie in: (a, b, c, d, side of a–b, side of c–d), a–b and d–c along the platforms, b–c and a–d the
    horizontals they lie on; a side is "inner" (towards the plan or the wall, or the first side of a box), "outer"
    (the far one) or "" (inside the scaffold, or an end)."""
    columns: list = field(default_factory=list)
    links: list = field(default_factory=list)
    cells: list = field(default_factory=list)

    def add(self, other: "Layout") -> None:
        offset = len(self.columns)
        self.columns += other.columns
        self.links += [(a + offset, b + offset, i, face) for a, b, i, face in other.links]
        self.cells += [(a + offset, b + offset, c + offset, d + offset, s, t) for a, b, c, d, s, t in other.cells]


def grid(xs, ys) -> Layout:
    """A box: its columns on a grid; its outer faces are the first and last rows and columns."""
    out = Layout([(x, y) for x in xs for y in ys])
    at = lambda i, j: i * len(ys) + j
    for j in range(len(ys)):
        for i in range(len(xs) - 1):
            out.links.append((at(i, j), at(i + 1, j), i, j in (0, len(ys) - 1)))
    for i in range(len(xs)):
        for j in range(len(ys) - 1):
            out.links.append((at(i, j), at(i, j + 1), j, i in (0, len(xs) - 1)))
    for i in range(len(xs) - 1):
        for j in range(len(ys) - 1):
            out.cells.append((at(i, j), at(i + 1, j), at(i + 1, j + 1), at(i, j + 1),
                              "inner" if j == 0 else "", "outer" if j == len(ys) - 2 else ""))
    return out


def clean(points: np.ndarray, closed: bool) -> np.ndarray:
    """The polyline in plan, without repeated points (a closed one, without its last point back at the start)."""
    p = np.asarray(points, float)[:, :2]
    keep = np.r_[True, np.linalg.norm(np.diff(p, axis=0), axis=1) > 1e-9]
    p = p[keep]
    if closed and len(p) > 1 and np.linalg.norm(p[0] - p[-1]) < 1e-9:
        p = p[:-1]
    return p


def dense(points: np.ndarray, closed: bool, step: float = 0.005) -> tuple[np.ndarray, list[int]]:
    """The polyline resampled every `step` (closed back to its start if `closed`), and where each of its vertices
    falls in it."""
    p = np.asarray(points, float)[:, :2]
    if closed:
        p = np.vstack([p, p[:1]])
    out, where = [p[:1]], [0]
    for a, b in zip(p[:-1], p[1:]):
        n = max(1, int(np.ceil(np.linalg.norm(b - a) / step)))
        out.append(a + (b - a) * (np.arange(1, n + 1) / n)[:, None])
        where.append(where[-1] + n)
    return np.vstack(out), where


def offset(p: np.ndarray, distance: float, closed: bool) -> np.ndarray:
    """The polyline (its vertices, not resampled) moved `distance` to its left, its sides parallel (mitred)."""
    if abs(distance) < 1e-12 or len(p) < 2:
        return p.copy()
    q = np.vstack([p, p[:1]]) if closed else p
    d = np.diff(q, axis=0)
    d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-12)
    n = np.stack([-d[:, 1], d[:, 0]], 1)                       # left of each side
    if closed:
        before, after = np.roll(n, 1, axis=0), n
    else:
        before, after = np.vstack([n[:1], n]), np.vstack([n, n[-1:]])
    m = before + after
    m /= np.maximum(np.linalg.norm(m, axis=1, keepdims=True), 1e-12)
    cos = np.maximum(np.sum(m * after, axis=1, keepdims=True), 0.3)
    return p + m * distance / cos


def turns(p: np.ndarray, closed: bool) -> list[int]:
    """The vertices of the polyline where it turns sharply: its corners."""
    if len(p) < 3:
        return []
    q = np.vstack([p, p[:1]]) if closed else p
    d = np.diff(q, axis=0)
    d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-12)
    before, after = (np.roll(d, 1, axis=0), d) if closed else (d[:-1], d[1:])
    angle = np.degrees(np.arccos(np.clip(np.sum(before * after, axis=1), -1, 1)))
    idx = range(len(p)) if closed else range(1, len(p) - 1)
    return [i for i, a in zip(idx, angle) if a > CORNER]


#: A turn sharper than this (in degrees) is a corner: each side between corners gets its own bays.
CORNER = 20.0


def walk(line: np.ndarray, bays) -> list[np.ndarray]:
    """Stations along the dense plan line, each one bay (a chord) from the last."""
    stations, i = [line[0]], 0
    step = float(np.linalg.norm(line[1] - line[0])) if len(line) > 1 else 1.0
    for bay in bays:
        start = stations[-1]
        window = i + int(3 * bay / max(step, 1e-6)) + 8       # a chord never needs more than this much of the line
        d = np.linalg.norm(line[i:window] - start, axis=1)
        beyond = np.nonzero(d >= bay)[0]
        if not len(beyond):
            d = np.linalg.norm(line[i:] - start, axis=1)
            beyond = np.nonzero(d >= bay)[0]
            if not len(beyond):
                break
        k = i + beyond[0]
        a, b = line[k - 1], line[k]                  # the chord ends between these two samples
        da, db = np.linalg.norm(a - start), np.linalg.norm(b - start)
        t = 0.0 if db - da < 1e-12 else (bay - da) / (db - da)
        stations.append(a + (b - a) * np.clip(t, 0, 1))
        i = k
    return stations


def _walk_on(line: np.ndarray, bays) -> list[np.ndarray]:
    """Like walk, every bay to the end, the last ones going on straight past the end of the line if it is short."""
    stations = walk(line, bays)
    if len(stations) < len(bays) + 1 and len(line) > 1:
        d = line[-1] - line[-2]
        d /= max(float(np.linalg.norm(d)), 1e-12)
        for bay in bays[len(stations) - 1:]:
            stations.append(stations[-1] + d * bay)
    return stations


def _index(line: np.ndarray, point) -> int:
    """The sample of the line nearest a point on it."""
    return int(np.argmin(np.linalg.norm(line - point, axis=1)))


def round_plan(line: np.ndarray, usable) -> list[np.ndarray]:
    """The stations round a closed plan without corners: of the combinations of one or two lengths that exist, the
    one whose last bay closes best on the first (then the fewest different lengths, then the fewest bays)."""
    perimeter = float(np.sum(np.linalg.norm(np.diff(line, axis=0), axis=1)))
    lengths = sorted(set(usable))
    # How much of the line one chord of each length takes, on average round this plan.
    arc = {}
    for x in lengths:
        n = max(1, int(perimeter / x) - 1)
        stations = walk(line, [x] * n)
        covered = float(np.sum(np.linalg.norm(np.diff(line, axis=0), axis=1)[:_index(line, stations[-1])]))
        arc[x] = covered / max(len(stations) - 1, 1) if len(stations) > 1 else x
    options = []
    for i, x in enumerate(lengths):
        for y in lengths[:i + 1]:
            for a in range(0, int(perimeter / arc[x]) + 2):
                rest = perimeter - a * arc[x]
                counts = [0] if x == y else {max(0, int(rest / arc[y])), max(0, int(rest / arc[y])) + 1}
                for b in counts:
                    if a + b < 3:
                        continue
                    miss = abs(a * arc[x] + b * arc[y] - perimeter)
                    options.append((round(miss, 2), (a > 0) + (b > 0) if x != y else 1, a + b, a, x, b, y))
    best = None
    for *_, a, x, b, y in sorted(options)[:12]:        # only the most promising are walked for real
        bays = system.spread(a, x, b, y)
        stations = walk(line, bays[:-1])
        if len(stations) < len(bays):
            continue
        error = abs(float(np.linalg.norm(stations[-1] - stations[0])) - bays[-1])
        key = (round(error, 2), (a > 0) + (b > 0) if x != y else 1, len(bays))
        if best is None or key < best[0]:
            best = (key, stations)
    if best is None:                                   # too small for three bays: whatever walks round it
        return walk(line, system.fit(perimeter, usable)[:-1])
    return best[1]


def plan(points: np.ndarray, closed: bool, separation: float, across, usable) -> Layout:
    """Along a plan: the first row of verticals `separation` to the left of the line (outside a closed one drawn
    anticlockwise: a scaffold round a building), the bays along it fitted to the lengths that exist, and the rows
    beside it, `across` bays further out."""
    p = clean(points, closed)
    if closed:
        q = np.vstack([p, p[:1]])
        if 0.5 * np.sum(q[:-1, 0] * q[1:, 1] - q[1:, 0] * q[:-1, 1]) > 0:
            p = p[::-1]                                 # anticlockwise: its left is inside; go round the other way
    p = offset(p, separation, closed)
    vertices = turns(p, closed)
    if closed and vertices:                             # start at a corner: then every side runs corner to corner
        p = np.roll(p, -vertices[0], axis=0)
        vertices = turns(p, closed)
    first, where = dense(p, closed)
    corners = [where[v] for v in vertices]
    if corners or not closed:
        ends = sorted({0, len(first) - 1, *corners})
        stations, at_corner = [], []
        for a, b in zip(ends[:-1], ends[1:]):
            run = first[a:b + 1]
            bays = system.fit(float(np.sum(np.linalg.norm(np.diff(run, axis=0), axis=1))), usable)
            if not closed and b == len(first) - 1:
                here = _walk_on(run, bays)              # the open end: every bay a length that exists
            else:
                here = walk(run, bays[:-1]) + [run[-1]]  # each side ends at its corner
            new = here if not stations else here[1:]
            stations += new
            at_corner += [False] * (len(new) - 1) + [b in corners or (closed and b == len(first) - 1)]
        at_corner[0] = closed and bool(corners)
        if closed:
            stations, at_corner = stations[:-1], at_corner[:-1]    # the last corner is the first
    else:
        at_corner = None
        stations = round_plan(first, usable)
    stations = np.asarray(stations)
    m = len(stations)
    nxt = np.roll(stations, -1, axis=0) if closed else np.vstack([stations[1:], 2 * stations[-1:] - stations[-2:-1]])
    prv = np.roll(stations, 1, axis=0) if closed else np.vstack([2 * stations[:1] - stations[1:2], stations[:-1]])
    unit = lambda d: d / np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-12)
    d0, d1 = unit(stations - prv), unit(nxt - stations)
    left = lambda d: np.stack([-d[:, 1], d[:, 0]], 1)
    l0, l1 = left(d0), left(d1)
    sharp = np.zeros(m, bool) if at_corner is None else np.asarray(at_corner, bool)    # the corners of the plan
    outward = d0[:, 0] * d1[:, 1] - d0[:, 1] * d1[:, 0] < 0           # turning right: its left is outside the turn
    depth = np.concatenate([[0.0], np.cumsum(across)])
    rows = len(depth) - 1

    out = Layout()

    def column(p) -> int:
        out.columns.append((float(p[0]), float(p[1])))
        return len(out.columns) - 1

    entry, leave = [], []                              # the column of each row where a station is entered and left
    for k in range(m):
        if sharp[k] and outward[k] and rows > 0:
            # A corner module: a grid of across × across bays, every link a horizontal that exists.
            g = [[column(stations[k] + l0[k] * depth[i] + l1[k] * depth[j]) for j in range(rows + 1)]
                 for i in range(rows + 1)]
            for i in range(rows + 1):
                for j in range(rows + 1):
                    if i < rows:
                        out.links.append((g[i][j], g[i + 1][j], i, j == rows))
                    if j < rows:
                        out.links.append((g[i][j], g[i][j + 1], j, i == rows))
                    if i < rows and j < rows:              # along l1, the way the next side goes
                        out.cells.append((g[i][j], g[i][j + 1], g[i + 1][j + 1], g[i + 1][j], "",
                                          "outer" if i == rows - 1 else ""))
            entry.append([g[r][0] for r in range(rows + 1)])
            leave.append([g[0][r] for r in range(rows + 1)])
        else:
            n = unit(l0[k:k + 1] + l1[k:k + 1])[0]
            if sharp[k]:                               # an inner corner: the rows meet mitred
                n = n / max(float(n @ l1[k]), 0.5)
            here = [column(stations[k] + n * depth[r]) for r in range(rows + 1)]
            for r in range(rows):
                out.links.append((here[r], here[r + 1], r, not closed and k in (0, m - 1)))
            entry.append(here)
            leave.append(here)
    for k in range(m if closed else m - 1):
        for r in range(rows + 1):
            out.links.append((leave[k][r], entry[(k + 1) % m][r], k, r in (0, rows)))
        for r in range(rows):
            out.cells.append((leave[k][r], entry[(k + 1) % m][r], entry[(k + 1) % m][r + 1], leave[k][r + 1],
                              "inner" if r == 0 else "", "outer" if r == rows - 1 else ""))
    return out


def wall_foot(points: np.ndarray, grid_shape) -> tuple[np.ndarray, float, float]:
    """A wall (a surface on a grid): its foot in plan, from the edge that runs most level, oriented so that its left
    is the side the surface faces; its lowest and its highest point."""
    rows, columns = grid_shape
    g = np.asarray(points, float).reshape(rows, columns, 3)
    # The edge that runs most level: along the rows, or along the columns.
    flat_rows = np.ptp(g[0, :, 2]) + np.ptp(g[-1, :, 2])
    flat_columns = np.ptp(g[:, 0, 2]) + np.ptp(g[:, -1, 2])
    if flat_columns < flat_rows:
        g = g.transpose(1, 0, 2)
    lowest = 0 if g[0, :, 2].mean() <= g[-1, :, 2].mean() else -1
    foot = g[lowest]
    up = g[-1 - lowest] - foot                         # up the wall
    along = np.gradient(foot, axis=0)
    normal = np.cross(along, up) if lowest == 0 else np.cross(up, along)
    left = np.stack([-along[:, 1], along[:, 0]], 1)
    if np.sum(left * normal[:, :2]) < 0:               # its left should be the side the surface faces
        foot = foot[::-1]
    return foot, float(g[..., 2].min()), float(g[..., 2].max())


class Ground:
    """A terrain (a surface on a grid, or a mesh): the height under a point, from above."""

    def __init__(self, points: np.ndarray, faces: np.ndarray):
        self.tri = np.asarray(points, float)[np.asarray(faces, np.int64)]          # (n, 3, 3)

    @classmethod
    def of(cls, data) -> "Ground":
        points = np.asarray(data.values, float).reshape(-1, 3)
        faces = getattr(data.kind, "faces", None) if data.kind is not None else None
        if not faces:
            raise ValueError("not a surface")
        faces = np.array([(f[0], f[i], f[i + 1]) for f in faces for i in range(1, len(f) - 1)], np.int64)
        return cls(points, faces)

    def height(self, xy) -> np.ndarray:
        """The height of the ground under each (x, y): NaN where there is none."""
        xy = np.asarray(xy, float).reshape(-1, 2)
        a, b, c = self.tri[:, 0], self.tri[:, 1], self.tri[:, 2]
        v0, v1 = (b - a)[:, :2], (c - a)[:, :2]
        den = v0[:, 0] * v1[:, 1] - v1[:, 0] * v0[:, 1]
        ok = np.abs(den) > 1e-14
        out = np.full(len(xy), np.nan)
        for k, p in enumerate(xy):
            w = p - a[:, :2]
            with np.errstate(divide="ignore", invalid="ignore"):
                u = (w[:, 0] * v1[:, 1] - v1[:, 0] * w[:, 1]) / den
                v = (v0[:, 0] * w[:, 1] - w[:, 0] * v0[:, 1]) / den
            inside = ok & (u >= -1e-9) & (v >= -1e-9) & (u + v <= 1 + 1e-9)
            if inside.any():
                z = a[inside, 2] + u[inside] * (b - a)[inside, 2] + v[inside] * (c - a)[inside, 2]
                out[k] = z.max()
        return out
