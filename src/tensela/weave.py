"""Weave: the strands that go over and under across the faces of a shape, as in a woven cloth or a basket.

Each edge between two faces is a **crossing**: two strands cross over its middle, one above the face and the other
below. Inside each face, a strand runs from the middle of one edge to the middle of the next one, turning around the
corner between them. At each crossing a strand goes straight on into the next face (it leaves the corner it came round
behind), so on a grid of squares the strands run diagonally, and on triangles they make the three families of a
triaxial weave.

**Over and under, always taking turns.** Each piece of a strand inside a face starts at the edge where its corner is
the end of that edge (going round the face) and ends at the edge where its corner is the start: it goes over at the
first and under at the second. Two faces that share an edge go round it opposite ways, so the two pieces that meet in a
crossing agree (both over, or both under) and the other strand does the opposite. Along a strand the crossings take
turns, over and under, whatever the shape: a woven cloth that holds together. The faces are turned to go round the
same way first (one faces another across each edge), so it does not matter how they came.

The **lift** is how far a strand rises over (or sinks under) the face at a crossing, along the normal there; between
two crossings it goes from one side to the other smoothly. The **bend** draws each piece as a curve towards its corner
(0: straight from edge to edge, on squares a plain weave on the diagonal; 1: round the corner itself, the loops of a
knot). As **ribbons**, each strand is a flat strip of some width lying on the shape, as the cane of a basket.

At the border of an open shape (a grid, a facade) the strands end, as the threads of a cloth.
"""
from __future__ import annotations

import numpy as np

from .data import Data, ShapeError
from .geometry import CLOSED_CURVE, CURVE, POINT
from .language import tr

SHOW = ('ribbons', 'strands', 'flat strands', 'crossings')
#: Points of each piece of a strand (from the middle of an edge to the middle of the next one).
SAMPLES = 10
#: With lift 0, the lift is this share of the average edge; with width 0, the width of a ribbon is this share of each
#: piece it runs along (from the middle of an edge to the middle of the next): narrow in small cells, wide in big ones.
AUTO_LIFT = 0.08
AUTO_WIDTH = 0.4
#: …but no wider than this share of the room between two strands that cross at a shallow angle (so they stay apart),
#: and never narrower than the last one (a share of the piece).
ROOM, NARROWEST = 0.6, 0.03


def _polygons(shape) -> list[np.ndarray]:
    """The faces of a mesh, or the closed curves (the cells of a Grid, of a Voronoi), as polygons (k, 3)."""
    from .fabrication import _closed_ring
    from .simulation import _items
    if not isinstance(shape, Data) or shape.kind is None:
        raise ShapeError(tr('Connect something with faces: a mesh, the cells of a Grid, a Voronoi.'))
    out = []
    if shape.kind.faces is not None and not shape.kind.curve:
        for _, v in _items(shape, CLOSED_CURVE):
            for face in shape.kind.faces:
                out.append(np.asarray(v, float)[list(face)])
    elif shape.kind.curve and shape.kind.closed:
        for _, v in _items(shape, CLOSED_CURVE):
            ring = _closed_ring(np.asarray(v, float), 1e-9)
            if len(ring) >= 3:
                out.append(ring)
    else:
        raise ShapeError(tr('Connect something with faces: a mesh, the cells of a Grid, a Voronoi.'))
    if not out:
        raise ShapeError(tr('There are no faces to weave.'))
    return out


def _normals(points: np.ndarray, loops: list) -> np.ndarray:
    """The normal of each face (Newell's), all at once: the faces with the same number of corners together."""
    out = np.zeros((len(loops), 3))
    by_size: dict = {}
    for f, loop in enumerate(loops):
        by_size.setdefault(len(loop), []).append(f)
    for faces in by_size.values():
        p = points[np.array([loops[f] for f in faces])]
        n = np.cross(p, np.roll(p, -1, axis=1)).sum(1)
        length = np.linalg.norm(n, axis=1, keepdims=True)
        out[faces] = np.where(length > 1e-12, n / np.maximum(length, 1e-300), (0.0, 0.0, 1.0))
    return out


class _Mesh:
    """The faces welded: each one a loop of vertex numbers, all going round the same way."""

    def __init__(self, polygons: list[np.ndarray]):
        corners = np.vstack(polygons)
        step = 1e-6 * max(float(np.ptp(corners, axis=0).max()), 1e-9)
        _, first, number = np.unique(np.round(corners / step).astype(np.int64), axis=0, return_index=True,
                                     return_inverse=True)
        self.points = corners[first]
        number = number.ravel().tolist()
        self.loops: list[list[int]] = []
        start = 0
        for p in polygons:
            loop = []
            for n in number[start:start + len(p)]:
                if not loop or loop[-1] != n:
                    loop.append(n)
            start += len(p)
            if len(loop) > 1 and loop[0] == loop[-1]:
                loop.pop()
            if len(loop) >= 3:
                self.loops.append(loop)
        if not self.loops:
            raise ShapeError(tr('There are no faces to weave.'))
        self._turn_alike()
        self.edges = self._edges()
        self.normals = _normals(self.points, self.loops)

    def _edges(self) -> dict:
        """{(a, b) unordered: [(face, i), …]}: the faces that have that edge, and where (from loop[i] to loop[i + 1])."""
        edges: dict = {}
        for f, loop in enumerate(self.loops):
            for i in range(len(loop)):
                a, b = loop[i], loop[(i + 1) % len(loop)]
                edges.setdefault((min(a, b), max(a, b)), []).append((f, i))
        for faces in edges.values():
            if len(faces) > 2:
                raise ShapeError(tr('An edge is shared by more than two faces: Weave needs a skin, one face on '
                                    'each side of each edge.'))
        return edges

    def _turn_alike(self) -> None:
        """Every face going round the way of its neighbours (each part of the shape follows its first face): two
        faces that share an edge go along it opposite ways."""
        neighbours: dict = {}
        for f, loop in enumerate(self.loops):
            for i in range(len(loop)):
                a, b = loop[i], loop[(i + 1) % len(loop)]
                neighbours.setdefault((min(a, b), max(a, b)), []).append(f)
        seen = [False] * len(self.loops)
        for first in range(len(self.loops)):
            if seen[first]:
                continue
            seen[first] = True
            todo = [first]
            while todo:
                f = todo.pop()
                loop = self.loops[f]
                for i in range(len(loop)):
                    a, b = loop[i], loop[(i + 1) % len(loop)]
                    for h in neighbours[(min(a, b), max(a, b))]:
                        if h == f or seen[h]:
                            continue
                        other = self.loops[h]
                        if other[(other.index(a) + 1) % len(other)] == b:    # the same way along it: turn it round
                            other.reverse()
                        seen[h] = True
                        todo.append(h)


def weave(shape, lift=0.0, bend=0.0, width=0.0, show='ribbons', name: str | None = None) -> Data:
    """The node Weave (see the module)."""
    if show not in SHOW:
        raise ShapeError(tr('«show» must be one of: {options}.').format(options=", ".join(tr(o) for o in SHOW)))
    mesh = _Mesh(_polygons(shape))
    P, loops = mesh.points, mesh.loops
    keys = list(mesh.edges)
    ends = np.array(keys)
    M = (P[ends[:, 0]] + P[ends[:, 1]]) / 2                     # the middle of each edge
    middles = dict(zip(keys, M))
    if show == 'crossings':
        inner = [middles[key] for key, faces in mesh.edges.items() if len(faces) == 2]
        if not inner:
            raise ShapeError(tr('No two faces share an edge: there is nothing to cross.'))
        return Data(np.array(inner), ("crossing",), name, kind=POINT)
    run = P[ends[:, 1]] - P[ends[:, 0]]
    long_ = np.linalg.norm(run, axis=1)
    edge = float(long_.mean())
    h = float(lift)
    if show == 'flat strands':
        h = 0.0
    elif h == 0.0:
        h = AUTO_LIFT * edge
    w = max(float(width), 0.0)              # 0: each ribbon as wide as a share of the cells it crosses
    way = run / np.maximum(long_, 1e-12)[:, None]              # the way along each edge
    along = dict(zip(keys, way))
    b = min(max(float(bend), 0.0), 1.0)
    # The normal at each edge: between its two faces (at the border, its face's).
    one = np.array([faces[0][0] for faces in mesh.edges.values()])
    other = np.array([faces[1][0] if len(faces) == 2 else -1 for faces in mesh.edges.values()])
    N = mesh.normals[one] + np.where(other[:, None] >= 0, mesh.normals[other], 0.0)
    N /= np.maximum(np.linalg.norm(N, axis=1), 1e-12)[:, None]
    edge_normal = dict(zip(keys, N))

    def key_of(f: int, i: int) -> tuple:
        loop = loops[f]
        a, c = loop[i % len(loop)], loop[(i + 1) % len(loop)]
        return (min(a, c), max(a, c))

    # A piece (f, i): in face f, from the middle of edge i to the middle of edge i + 1, round the corner loop[i + 1].
    # Its start goes over, its end under. Ends: (f, i, 0) its start, (f, i, 1) its end.
    partner: dict = {}
    for key, faces in mesh.edges.items():
        if len(faces) != 2:
            continue
        (A, i), (B, j) = faces
        partner[(A, i, 0)] = (B, j, 0)                                       # the two that go over
        partner[(B, j, 0)] = (A, i, 0)
        a_end, b_end = (A, (i - 1) % len(loops[A]), 1), (B, (j - 1) % len(loops[B]), 1)   # the two that go under
        partner[a_end], partner[b_end] = b_end, a_end

    # Along a piece, forwards and backwards: the weights of its curve (a parabola through the control point), of the
    # normals at its two ends, and how high it is (over at its start, under at its end).
    weights = {}
    for backwards in (False, True):
        t = np.linspace(0.0, 1.0, SAMPLES + 1)[:-1]
        t = 1.0 - t if backwards else t
        weights[backwards] = (np.stack([(1 - t) ** 2, 2 * (1 - t) * t, t ** 2], 1), np.stack([1 - t, t], 1),
                              h * np.cos(np.pi * t))

    # Every piece (f, i) numbered, with the edges it goes between (k0 → k1), the one before it (kp) and its corner.
    number = {key: n for n, key in enumerate(keys)}
    first_piece = np.cumsum([0] + [len(loop) for loop in loops])
    K0, K1, KP, C = [], [], [], []
    for f, loop in enumerate(loops):
        for i in range(len(loop)):
            K0.append(number[key_of(f, i)])
            K1.append(number[key_of(f, i + 1)])
            KP.append(number[key_of(f, i - 1)])
            C.append(loop[(i + 1) % len(loop)])
    K0, K1, KP = np.array(K0), np.array(K1), np.array(KP)

    # How squarely the two strands cross at each edge (the sine of their angle; 1 at the border). Where they cross
    # at a shallow angle, two ribbons run side by side for long: there they are made narrower, so they do not cut
    # through each other.
    # And the shortest piece that touches each edge: a strand on a short piece is back on the face sooner, closer
    # to the crossing.
    before, after = M[K0] - M[KP], M[K1] - M[K0]     # the strand that arrives round loop[i], the one that leaves
    long_before, long_after = np.linalg.norm(before, axis=1), np.linalg.norm(after, axis=1)
    shortest = np.full(len(keys), np.inf)
    np.minimum.at(shortest, K0, np.minimum(long_before, long_after))
    sine = np.ones(len(keys))
    size = long_before * long_after
    square = size > 1e-24
    np.minimum.at(sine, K0[square], np.linalg.norm(np.cross(before, after), axis=1)[square] / size[square])

    # Each piece, both ways: its points, lifted over at its start and under at its end, and how wide its ribbon is
    # by itself.
    m0, m1 = M[K0], M[K1]
    centre = (m0 + m1) / 2
    control = centre + b * (P[C] - centre)
    lifted = {}
    for backwards, (curve, across, up) in weights.items():
        normal = across[None, :, 0, None] * N[K0][:, None, :] + across[None, :, 1, None] * N[K1][:, None, :]
        normal /= np.maximum(np.linalg.norm(normal, axis=2, keepdims=True), 1e-12)
        lifted[backwards] = (curve[None, :, 0, None] * m0[:, None, :] + curve[None, :, 1, None] * control[:, None, :]
                             + curve[None, :, 2, None] * m1[:, None, :] + up[None, :, None] * normal)
    length = np.linalg.norm(m1 - m0, axis=1)
    # Two strands that leave a crossing on pieces a and b long are back at the same height after a · b / (a + b)
    # (one going down, the other up); there, in the narrow wedge between them, they are 2 · that · sin(angle / 2)
    # apart: no ribbon wider than that.
    with np.errstate(divide='ignore', invalid='ignore'):
        room = np.minimum(*(2 * length * shortest[k] / (length + shortest[k])
                            * np.sin(np.arcsin(np.minimum(sine[k], 1.0)) / 2) for k in (K0, K1))) * ROOM
    own = np.maximum(np.minimum(AUTO_WIDTH * length, room), NARROWEST * length)
    face_normals = mesh.normals

    def piece(f: int, i: int, backwards: bool) -> tuple[np.ndarray, np.ndarray, np.ndarray, float]:
        """The points of a piece and the normal of its face at each (the way its ribbon lies: flat on the face, and
        folded over the edge at a crossing), from the end it is entered by (the last one left out); the edge where
        its first point is (the line a ribbon folds along there), and how wide its ribbon is by itself."""
        j = first_piece[f] + i % len(loops[f])
        fold = np.zeros((SAMPLES, 3))
        fold[0] = way[K1[j] if backwards else K0[j]]
        return lifted[backwards][j], np.repeat(face_normals[f][None, :], SAMPLES, axis=0), fold, float(own[j])

    walked = set()
    strands: list[tuple] = []

    def walk(f: int, i: int, entered: int) -> tuple:
        """A whole strand (its points, their normals, the fold at each crossing, the width of its ribbon), from the
        end `entered` of piece (f, i): until it closes or reaches the border."""
        points, normals, folds, widths = [], [], [], []
        start = (f, i)

        def done(closed: bool):
            return np.vstack(points), np.vstack(normals), np.vstack(folds), np.concatenate(widths), closed
        while True:
            walked.add((f, i))
            p, n, fold, own = piece(f, i, backwards=entered == 1)
            points.append(p)
            normals.append(n)
            folds.append(fold)
            widths.append(np.full(SAMPLES, w if w > 0 else own))
            leaving = (f, i, 1 - entered)
            if leaving not in partner:                                       # the border: it ends here
                k = key_of(f, i + 1) if entered == 0 else key_of(f, i)
                sign = -1.0 if entered == 0 else 1.0
                points.append((middles[k] + sign * h * edge_normal[k])[None, :])
                normals.append(mesh.normals[f][None, :])
                folds.append(along[k][None, :])
                widths.append(widths[-1][-1:])
                return done(False)
            f, i, entered = partner[leaving]
            if (f, i) == start:
                return done(True)

    # The strands that reach the border first (from one of their ends), then the closed ones.
    for f, loop in enumerate(loops):
        for i in range(len(loop)):
            for end in (0, 1):
                if (f, i, end) not in partner and (f, i) not in walked:
                    strands.append(walk(f, i, end))
    for f, loop in enumerate(loops):
        for i in range(len(loop)):
            if (f, i) not in walked:
                strands.append(walk(f, i, 0))
    if show == 'ribbons':
        return _ribbons(strands, name)
    from .fabrication import _padded
    if all(s[-1] for s in strands):
        return Data(_padded([s[0] for s in strands]), ("strand",), name, kind=CLOSED_CURVE)
    curves = [np.vstack([s[0], s[0][:1]]) if s[-1] else s[0] for s in strands]
    return Data(_padded(curves), ("strand",), name, kind=CURVE)


def _ribbons(strands, name) -> Data:
    """Each strand as a flat ribbon lying on the shape (across it, square to the normal of its face), folded over
    the edge at each crossing, as one mesh. Its width follows the cells it crosses (smoothly), unless it was given."""
    from .meshes import kind_mesh
    points, faces = [], []
    start = 0
    window = np.ones(SAMPLES) / SAMPLES
    for p, n, fold, width, closed in strands:
        ahead = np.roll(p, -1, axis=0) - np.roll(p, 1, axis=0)
        if not closed:
            ahead[0], ahead[-1] = p[1] - p[0], p[-1] - p[-2]
        ahead /= np.maximum(np.linalg.norm(ahead, axis=1, keepdims=True), 1e-12)
        side = np.cross(n, ahead)
        side /= np.maximum(np.linalg.norm(side, axis=1, keepdims=True), 1e-12)
        # At a crossing the ribbon passes from one face to the next: across, half way between the two (a fold over
        # the edge, without ears).
        at = np.flatnonzero(np.linalg.norm(fold, axis=1) > 0.5)
        if not closed:
            at = at[(at > 0) & (at < len(p) - 1)]
        if len(at):
            between = side[(at - 1) % len(p)] + side[(at + 1) % len(p)]
            side[at] = between / np.maximum(np.linalg.norm(between, axis=1, keepdims=True), 1e-12)
        if np.ptp(width) > 0:      # from cell to cell without a step, and never wider than where it has to be narrow
            padded = np.r_[width[-SAMPLES:], width, width[:SAMPLES]] if closed else \
                np.r_[np.repeat(width[:1], SAMPLES), width, np.repeat(width[-1:], SAMPLES)]
            narrowest = np.lib.stride_tricks.sliding_window_view(padded, SAMPLES + 1).min(axis=1)
            narrowest = np.r_[np.repeat(narrowest[:1], SAMPLES // 2), narrowest, np.repeat(narrowest[-1:], SAMPLES // 2)]
            width = np.convolve(narrowest, window, mode='same')[SAMPLES:-SAMPLES]
        half = (width / 2)[:, None]
        k = len(p)
        points.append(np.vstack([p + side * half, p - side * half]))
        a = np.arange(k if closed else k - 1)
        b = (a + 1) % k
        faces.extend(map(tuple, (np.stack([a, b, k + b, k + a], 1) + start).tolist()))
        start += 2 * k
    return Data(np.vstack(points), (), name, kind=kind_mesh(faces, topology=False))
