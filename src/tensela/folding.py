"""Fold net: the net of a body with flat faces, ready to fold (a box, a stand, a paper model).

The net comes from Unroll (`unrolling._net`): each face hangs from another by a hinge. Here each hinge also says which
way it folds and how much: a **mountain** fold (the paper makes a ridge towards whoever looks at the net) or a
**valley** fold (a groove), and how many degrees it turns. And the net folds back, from flat (moment 0) to the body
(moment 1), each face turning about its hinge, to check that it closes and to watch it being put together.
"""
from __future__ import annotations

import numpy as np

from .data import Data, ShapeError, _require_size_
from .geometry import CURVE, CLOSED_CURVE
from .language import tr
from .meshes import _elements, kind_mesh
from .unrolling import PLACE, _pieces_flattened, _placed, _polygons_outline

WHAT_FOLD = ('net', 'outline', 'folds', 'mountain', 'valley', 'angles', 'folded')
SEEN_FROM = ('outside', 'inside')


def _turning(a: np.ndarray, b: np.ndarray, angle: float) -> np.ndarray:
    """The 4 × 4 turn by `angle` (radians, by the right hand) about the line from `a` to `b` (3D points)."""
    u = (b - a) / max(float(np.linalg.norm(b - a)), 1e-300)
    k = np.array([[0.0, -u[2], u[1]], [u[2], 0.0, -u[0]], [-u[1], u[0], 0.0]])
    r = np.eye(3) + np.sin(angle) * k + (1 - np.cos(angle)) * (k @ k)
    m = np.eye(4)
    m[:3, :3] = r
    m[:3, 3] = a - r @ a
    return m


def _a_net(x: dict, seen_from: str, place: str, free_x: float, spacing: float):
    """One body's net where it goes, seen from `seen_from`: its polygons (one per face, anticlockwise), the face of
    each one, its outline, its hinges ({face: (the face it hangs from, the 2D segment, the angle seen from there)}) and
    the faces each piece starts from. Returns that and where the next one starts."""
    info = x["fold_info"]
    polygons = [p.copy() for p in x["polygons"]]
    hinges = {h: (g, seg.copy(), angle) for h, (g, seg, angle) in info["hinges"].items()}
    # Each piece seen from the other side, mirrored where it lies (and its folds swapped, below).
    flip = {r: (seen_from == 'outside') != out for r, out in info["outside"].items()}
    piece = [info["piece_of"][g] for g in info["face_of"]]
    middle = {r: float(np.mean(np.vstack([p for p, q in zip(polygons, piece) if q == r])[:, 0])) for r in flip}

    def mirrored(q: np.ndarray, r: int) -> np.ndarray:
        return np.column_stack([2 * middle[r] - q[:, 0], q[:, 1]]) if flip[r] else q
    polygons = [mirrored(p, r)[::-1] if flip[r] else p for p, r in zip(polygons, piece)]
    hinges = {h: (g, mirrored(seg, info["piece_of"][h]), angle) for h, (g, seg, angle) in hinges.items()}
    if seen_from == 'inside':
        hinges = {h: (g, seg, -angle) for h, (g, seg, angle) in hinges.items()}
    outline = _polygons_outline(polygons, x["size"])
    n_pos = sum(len(p) for p in polygons)
    pos = np.vstack(polygons + outline)
    used = np.arange(n_pos)
    before = pos.copy()
    pos, free_x = _placed(pos, used, x["v"].mean(axis=0), place, free_x, spacing)
    m = np.linalg.lstsq(np.column_stack([before[used], np.ones(n_pos)]), pos[used], rcond=None)[0]
    hinges = {h: (g, np.column_stack([seg, np.ones(2)]) @ m, angle) for h, (g, seg, angle) in hinges.items()}
    cuts = np.cumsum([len(p) for p in polygons + outline])[:-1]
    parts = np.split(pos, cuts)
    net = dict(polygons=parts[:len(polygons)], outline=parts[len(polygons):], face_of=info["face_of"],
               hinges=hinges, roots=info["roots"])
    return net, free_x


def _folded(net: dict, moment: float, seen_from: str) -> list[np.ndarray]:
    """The polygons of a net folded `moment` of the way (0 flat, 1 the body): each face turned about its hinge, after
    the face it hangs from. It is folded as on a table, the outside of the body below (seen from outside, the net is
    turned over first): the body rises from the face each piece starts from."""
    polygons = [np.column_stack([p, np.zeros(len(p))]) for p in net["polygons"]]
    centre = {}
    for p, g in zip(polygons, net["face_of"]):
        centre.setdefault(g, []).append(p)
    centre = {g: np.vstack(ps).mean(axis=0) for g, ps in centre.items()}
    children: dict = {}
    for h, (g, _, _) in net["hinges"].items():
        children.setdefault(g, []).append(h)
    up = 1.0 if seen_from == 'inside' else -1.0         # where the inside of the body is: above the sheet or below
    moves, piece = {}, {}
    for root in net["roots"]:
        moves[root], piece[root] = np.eye(4), root
        pending = [root]
        while pending:
            g = pending.pop()
            for h in children.get(g, ()):
                _, seg, angle = net["hinges"][h]
                a, b = np.append(seg[0], 0.0), np.append(seg[1], 0.0)
                d, w = b - a, centre[h] - a
                left = d[0] * w[1] - d[1] * w[0] > 0      # turning by the right hand lifts what is on the left
                # A mountain fold (seen from here) sends the face away from whoever looks; a valley, towards them.
                towards = -1.0 if angle > 0 else 1.0
                sign = towards if left else -towards
                moves[h] = moves[g] @ _turning(a, b, sign * abs(angle) * moment)
                piece[h] = root
                pending.append(h)
    out = []
    for p, g in zip(polygons, net["face_of"]):
        q = np.column_stack([p, np.ones(len(p))]) @ moves[g].T
        q = q[:, :3]
        if up < 0:                                     # seen from outside: turned over about its first face
            c = centre[piece[g]]
            q = np.column_stack([q[:, 0], 2 * c[1] - q[:, 1], -q[:, 2]])
        out.append(q)
    return out


def fold_net(geometry: Data, what: str = 'net', seen_from: str = 'outside', moment=1.0, place: str = 'in a row',
             spacing=1.0, name: str | None = None) -> Data:
    """The net of each body with flat faces, to cut and fold: **net** (its faces, flat), **outline** (the cut, closed),
    **folds** (each hinge, a line), **mountain** and **valley** (only those that fold each way, seen from
    `seen_from`), **angles** (how many degrees each fold turns, in the order of «folds»: + mountain, − valley) or
    **folded** (the net folded `moment` of the way: 0 flat, 1 the body). `seen_from`: **outside** (the face that will
    be seen, the printed one) or **inside**. `place`: **in a row** or **in place**, as in Unroll."""
    if geometry.kind is None or geometry.kind.faces is None or geometry.kind.curve:
        raise ShapeError(tr('«{name}» should be a body with flat faces (a box, a prism, a pyramid).').format(
            name=geometry._name()))
    if what not in WHAT_FOLD:
        raise ShapeError(tr('«what» can be: {options}.').format(options=", ".join(tr(q) for q in WHAT_FOLD)))
    if seen_from not in SEEN_FROM:
        raise ShapeError(tr('It can be seen from: {options}.').format(options=", ".join(tr(q) for q in SEEN_FROM)))
    if place not in PLACE:
        raise ShapeError(tr('They can be placed: {options}.').format(options=", ".join(tr(c) for c in PLACE)))
    spacing = float(np.asarray(getattr(spacing, "values", spacing), float).ravel()[0])
    moment = float(np.clip(np.asarray(getattr(moment, "values", moment), float).ravel()[0], 0.0, 1.0))
    elements = _elements(geometry)
    _require_size_({"point": int(np.prod(elements.shape[:-1]))}, tr('The unrolling'))
    pieces = _pieces_flattened(geometry, elements)
    if not all(x.get("net") for x in pieces):
        raise ShapeError(tr('«{name}» is not a closed body with flat faces: a Fold net needs one (a box, a prism, a '
                            'pyramid). To flatten a surface, Unroll.').format(name=geometry._name()))
    nets, free_x = [], 0.0
    for x in pieces:
        net, free_x = _a_net(x, seen_from, place, free_x, spacing)
        nets.append(net)
    if what in ('folds', 'mountain', 'valley', 'angles'):
        hinges = [hinge for net in nets for _, hinge in sorted(net["hinges"].items())]
        if not hinges:
            raise ShapeError(tr('There are no folds: the body is a single face.'))
        if what == 'angles':
            return Data(np.array([np.degrees(angle) for _, _, angle in hinges]), ("fold",), name)
        if what != 'folds':
            hinges = [hinge for hinge in hinges if (hinge[2] > 0) == (what == 'mountain')]
            if not hinges:
                raise ShapeError(tr('There are no mountain folds seen from the {side}: try seen from the {other}.')
                                 .format(side=tr(seen_from), other=tr(SEEN_FROM[seen_from == 'outside']))
                                 if what == 'mountain' else
                                 tr('There are no valley folds seen from the {side}: a body convex everywhere has '
                                    'none (seen from the {other}, all its folds are valleys).')
                                 .format(side=tr(seen_from), other=tr(SEEN_FROM[seen_from == 'outside'])))
        return Data(np.stack([np.column_stack([seg, np.zeros(2)]) for _, seg, _ in hinges]), ("fold",), name,
                    kind=CURVE)
    if what == 'outline':
        curves = [np.column_stack([c, np.zeros(len(c))]) for net in nets for c in net["outline"]]
        more = max(len(c) for c in curves)
        curves = [np.vstack([c, np.repeat(c[-1:], more - len(c), axis=0)]) for c in curves]
        return Data(np.stack(curves), ("border",), name, kind=CLOSED_CURVE)
    if what == 'folded':
        shapes = [_folded(net, moment, seen_from) for net in nets]
    else:
        shapes = [[np.column_stack([p, np.zeros(len(p))]) for p in net["polygons"]] for net in nets]
    lengths = [tuple(len(p) for p in s) for s in shapes]
    if len(set(lengths)) > 1:
        raise ShapeError(tr('The nets in a list must have the same faces (unroll them separately).'))
    cuts = np.cumsum((0,) + lengths[0])
    faces = tuple(tuple(range(a, b)) for a, b in zip(cuts[:-1], cuts[1:]))
    values = np.stack([np.vstack(s) for s in shapes])
    if not geometry.levels:
        return Data(values[0], (), name, kind=kind_mesh(faces))
    return geometry.derived(values.reshape(geometry.values.shape[:-2] + values.shape[-2:]), name, kind_mesh(faces))
