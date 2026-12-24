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

WHAT_FOLD = ('net', 'outline', 'folds', 'mountain', 'valley', 'angles', 'grooves', 'tabs', 'numbers', 'folded')
SEEN_FROM = ('outside', 'inside')
TABS = ('no tabs', 'one per joint')
#: What the tabs change: the outline goes round them, and the folds mark where they fold.
WITH_TABS = ('outline', 'tabs', 'folds', 'mountain', 'valley', 'angles')
#: The numbers of the edges: how far from the edge (times their height), and how much of the edge they may take.
NUMBER_GAP = 0.4
NUMBER_ROOM = 0.7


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
    corners3d = [c[::-1] if flip[r] else c for c, r in zip(info["corners3d"], piece)]
    hinges = {h: (g, mirrored(seg, info["piece_of"][h]), angle) for h, (g, seg, angle) in hinges.items()}
    cuts = [(g1, mirrored(s1, info["piece_of"][g1]), g2, mirrored(s2, info["piece_of"][g2]))
            for g1, s1, g2, s2 in info["cuts"]]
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
    cuts = [(g1, np.column_stack([s1, np.ones(2)]) @ m, g2, np.column_stack([s2, np.ones(2)]) @ m)
            for g1, s1, g2, s2 in cuts]
    parts = np.split(pos, np.cumsum([len(p) for p in polygons + outline])[:-1])
    net = dict(polygons=parts[:len(polygons)], outline=parts[len(polygons):], face_of=info["face_of"],
               hinges=hinges, roots=info["roots"], cuts=cuts, size=x["size"],
               cut_turns=[-t if seen_from == 'inside' else t for t in info["cut_turns"]], corners3d=corners3d)
    return net, free_x


def _inside(point: np.ndarray, ring: np.ndarray) -> bool:
    """Whether a 2D point falls inside a closed outline (even-odd)."""
    a, b = ring, np.roll(ring, -1, axis=0)
    between = (a[:, 1] > point[1]) != (b[:, 1] > point[1])
    x = a[:, 0] + (point[1] - a[:, 1]) * (b[:, 0] - a[:, 0]) / np.where(b[:, 1] == a[:, 1], 1e-300, b[:, 1] - a[:, 1])
    return bool((between & (point[0] < x)).sum() % 2)


def _away(net: dict, g: int, seg: np.ndarray) -> np.ndarray:
    """The unit vector across a side of face `g` that points out of the face."""
    d = seg[1] - seg[0]
    n = np.array([-d[1], d[0]]) / max(float(np.linalg.norm(d)), 1e-300)
    probe = seg.mean(axis=0) + n * 1e-4 * net["size"]
    rings = [p for p, f in zip(net["polygons"], net["face_of"]) if f == g]
    return -n if any(_inside(probe, r) for r in rings) else n


def _tab(seg: np.ndarray, out: np.ndarray, width: float, angle: float) -> np.ndarray:
    """A glue tab on a side: a trapezoid `width` wide whose ends lean in at `angle` (a triangle on a short side),
    anticlockwise."""
    a, b = seg
    length = float(np.linalg.norm(b - a))
    u = (b - a) / max(length, 1e-300)
    inset = width / np.tan(np.radians(angle))
    if 2 * inset >= length * 0.999:
        ring = np.array([a, b, (a + b) / 2 + out * min(width, length / 2 * np.tan(np.radians(angle)))])
    else:
        ring = np.array([a, b, b - u * inset + out * width, a + u * inset + out * width])
    x, y = ring[:, 0], ring[:, 1]
    return ring if (x * np.roll(y, -1) - np.roll(x, -1) * y).sum() > 0 else ring[::-1]


def _triangles(rings: list[np.ndarray]) -> np.ndarray:
    """The triangles that cover some 2D outlines (k, 3, 2)."""
    from .geometry import _triangulate_plan
    out = []
    for r in rings:
        out += [[r[i] for i in t] for t in _triangulate_plan(np.column_stack([r, np.zeros(len(r))]))]
    return np.array(out, dtype=float).reshape(-1, 3, 2)


def _tabs(net: dict, width: float, angle: float) -> list[tuple[np.ndarray, np.ndarray, float]]:
    """One tab for each joint the net opens, on one of its two sides: on the first where it lands on neither the
    net nor the tabs already placed (if on none, on the first). Each one as (its outline, the side it folds on, how
    it folds there: as the body turns at that edge, + mountain, − valley, seen from here)."""
    from .unrolling import _triangles_cross
    laid = _triangles(net["polygons"])
    gap = 1e-7 * net["size"]
    tabs = []
    for (g1, s1, g2, s2), turn in zip(net["cuts"], net["cut_turns"]):
        options = [(_tab(s, _away(net, g, s), width, angle), s) for g, s in ((g1, s1), (g2, s2))]
        chosen = options[0]
        for tab, side in options:
            if not _triangles_cross(_triangles([tab]), laid, gap):
                chosen = (tab, side)
                break
        tabs.append((chosen[0], chosen[1], turn))
        laid = np.concatenate([laid, _triangles([chosen[0]])])
    return tabs


def _turns_into_another(label: str) -> bool:
    """Whether a number upside down reads as another one (6 and 9, 18 and 81): a number on a net is read from any
    side."""
    turned = {"0": "0", "1": "1", "6": "9", "8": "8", "9": "6"}
    if not all(c in turned for c in label):
        return False
    upside_down = "".join(turned[c] for c in reversed(label))
    return upside_down != label and not upside_down.startswith("0")


def _edge_numbers(net: dict, height: float, first: int) -> tuple[list[np.ndarray], int]:
    """The number of each joint the net opens, on its two sides (inside the face, along the edge, read from it): the
    same number on both, to know which goes with which. Smaller on a short side. Returns the lines to engrave and
    the next number."""
    from .strokes import text_strokes, text_width
    lines = []
    for k, (g1, s1, g2, s2) in enumerate(net["cuts"]):
        label = str(first + k)
        for g, seg in ((g1, s1), (g2, s2)):
            out = _away(net, g, seg)
            inward = -out
            u = np.array([inward[1], -inward[0]])        # along the edge, with the face on the left
            length = float(np.linalg.norm(seg[1] - seg[0]))
            h = min(height, NUMBER_ROOM * length * height / max(text_width(label, height), 1e-300))
            w = text_width(label, h)
            start = seg.mean(axis=0) - u * w / 2 + inward * NUMBER_GAP * h
            strokes = text_strokes(label, h)
            if _turns_into_another(label):               # 6 and 9, 16 and 91…: underlined, as on paper models
                strokes.append(np.array([[0.0, -0.25 * h], [w, -0.25 * h]]))
            lines += [start + p[:, :1] * u + p[:, 1:2] * inward for p in strokes]
    return lines, first + len(net["cuts"])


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


def _outside_strips(seg: np.ndarray, strips: list[np.ndarray], gap: float) -> list[np.ndarray]:
    """The parts of a segment outside some convex 2D outlines (those that only run along their edge stay)."""
    a, d = seg[0], seg[1] - seg[0]
    inside = []
    for q in strips:
        x, y = q[:, 0], q[:, 1]
        turn = 1.0 if (x * np.roll(y, -1) - np.roll(x, -1) * y).sum() > 0 else -1.0
        enter, leave = 0.0, 1.0
        for p0, p1 in zip(q, np.roll(q, -1, axis=0)):
            e = p1 - p0
            inward = np.array([-e[1], e[0]]) * turn / max(float(np.linalg.norm(e)), 1e-300)
            start, rate = float((a - p0) @ inward) - gap, float(d @ inward)
            if abs(rate) < 1e-15:
                if start <= 0:                         # parallel, on its edge or outside: not inside
                    enter, leave = 1.0, 0.0
                    break
                continue
            t = -start / rate
            if rate > 0:
                enter = max(enter, t)
            else:
                leave = min(leave, t)
        if leave - enter > 1e-9:
            inside.append((enter, leave))
    kept, at = [], 0.0
    for enter, leave in sorted(inside):
        if enter > at + 1e-9:
            kept.append((at, enter))
        at = max(at, leave)
    if at < 1 - 1e-9:
        kept.append((at, 1.0))
    return [np.array([a + d * t0, a + d * t1]) for t0, t1 in kept]


def _grooves(nets: list[dict], depth: float, seen_from: str, name: str | None) -> Data:
    """The V-groove of each valley fold (seen from here: the side where the fold closes, the one the machine cuts):
    its two edges, `2 · depth · tan(turn / 2)` apart, so that its walls close on each other when folded; where two
    grooves meet, their edges stop at each other."""
    lines, mountains = [], 0
    for net in nets:
        strips, edges = [], []
        for _, (_, seg, angle) in sorted(net["hinges"].items()):
            if angle >= 0:
                mountains += 1
                continue
            half = depth * np.tan(abs(angle) / 2)
            d = seg[1] - seg[0]
            across = np.array([-d[1], d[0]]) / max(float(np.linalg.norm(d)), 1e-300)
            strips.append(np.array([seg[0] - across * half, seg[1] - across * half, seg[1] + across * half,
                                    seg[0] + across * half]))
            edges += [(len(strips) - 1, seg + across * half), (len(strips) - 1, seg - across * half)]
        # Where two grooves meet (the corner of a box), each edge stops at the other groove: the outline of the two
        # together, without the edges of one crossing the other.
        for own, edge in edges:
            lines += _outside_strips(edge, [q for k, q in enumerate(strips) if k != own], 1e-9 * net["size"])
    if not lines:
        raise ShapeError(tr('There are no V-grooves seen from the {side}: a groove is cut where the fold closes, on '
                            'its valleys. Try seen from the {other}.').format(
            side=tr(seen_from), other=tr(SEEN_FROM[seen_from == 'outside'])))
    result = Data(np.stack([np.column_stack([q, np.zeros(2)]) for q in lines]), ("groove edge",), name, kind=CURVE)
    result.operation = 'v-groove'
    result.mountains = mountains                     # the folds whose groove goes on the other side
    return result


def _kept_in_place(net: dict, shapes: list[np.ndarray], seen_from: str) -> list[np.ndarray]:
    """The folded net moved so that, folded all the way, it lies on the body itself: each piece turned and moved
    (never mirrored) to put its first face on the body's face. So it folds where the body is, and a change of the body
    does not make it jump."""
    whole = _folded(net, 1.0, seen_from)
    piece = {}
    for root in net["roots"]:
        piece[root] = root
    changed = True
    while changed:
        changed = False
        for h, (g, _, _) in net["hinges"].items():
            if h not in piece and g in piece:
                piece[h] = piece[g]
                changed = True
    out = list(shapes)
    for root in net["roots"]:
        mine = [k for k, g in enumerate(net["face_of"]) if piece.get(g) == root]
        a = np.vstack([whole[k] for k in mine])
        b = np.vstack([net["corners3d"][k] for k in mine])
        if len(a) != len(b) or len(a) < 3:
            continue
        ca, cb = a.mean(axis=0), b.mean(axis=0)
        u, _, vt = np.linalg.svd((a - ca).T @ (b - cb))
        turn = u @ vt
        if np.linalg.det(turn) < 0:
            u[:, -1] *= -1
            turn = u @ vt
        for k in mine:
            out[k] = (shapes[k] - ca) @ turn + cb
    return out


def fold_net(geometry: Data, what: str = 'net', seen_from: str = 'outside', moment=1.0, place: str = 'in a row',
             spacing=1.0, name: str | None = None, tabs: str = 'no tabs', tab_width=0.01, tab_angle=45.0,
             number=0.005, thickness=0.005, skin=0.0) -> Data:
    """The net of each body with flat faces, to cut and fold: **net** (its faces, flat), **outline** (the cut, closed),
    **folds** (each hinge, a line), **mountain** and **valley** (only those that fold each way, seen from
    `seen_from`), **angles** (how many degrees each fold turns, in the order of «folds»: + mountain, − valley),
    **grooves** (the V-grooves of the valley folds, for a board `thickness` thick that keeps a `skin` uncut: the
    edges of each groove, as wide as the fold turns), **tabs** (the glue tabs, closed), **numbers** (the number of
    each joint on its two sides, to engrave) or **folded** (the net folded `moment` of the way: 0 flat, 1 the body).
    `seen_from`: **outside** (the face that will be seen, the printed one) or **inside**. `place`: **in a row** or
    **in place**, as in Unroll. `tabs`: **no tabs** or **one per joint** (`tab_width` wide, its ends leaning in at
    `tab_angle` degrees): the outline goes round them, and the folds (after those of the net) mark where each one
    folds. `number`: the height of the numbers."""
    if geometry.kind is None or geometry.kind.faces is None or geometry.kind.curve:
        raise ShapeError(tr('«{name}» should be a body with flat faces (a box, a prism, a pyramid).').format(
            name=geometry._name()))
    if what not in WHAT_FOLD:
        raise ShapeError(tr('«what» can be: {options}.').format(options=", ".join(tr(q) for q in WHAT_FOLD)))
    if seen_from not in SEEN_FROM:
        raise ShapeError(tr('It can be seen from: {options}.').format(options=", ".join(tr(q) for q in SEEN_FROM)))
    if place not in PLACE:
        raise ShapeError(tr('They can be placed: {options}.').format(options=", ".join(tr(c) for c in PLACE)))
    if tabs not in TABS:
        raise ShapeError(tr('The tabs can be: {options}.').format(options=", ".join(tr(c) for c in TABS)))

    def one(value) -> float:
        return float(np.asarray(getattr(value, "values", value), float).ravel()[0])
    spacing, tab_width, tab_angle, number = one(spacing), one(tab_width), one(tab_angle), one(number)
    thickness, skin = one(thickness), one(skin)
    if what == 'grooves' and not (thickness > 0 and 0 <= skin < thickness):
        raise ShapeError(tr('A V-groove needs a thickness above 0 and a skin from 0 up to less than the thickness.'))
    if tabs != 'no tabs' and (tab_width <= 0 or not 0 < tab_angle <= 90):
        raise ShapeError(tr('A tab needs a width above 0 and an angle above 0, up to 90 degrees.'))
    if what == 'numbers' and number <= 0:
        raise ShapeError(tr('The numbers need a height above 0.'))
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
    flaps = [_tabs(net, tab_width, tab_angle) if tabs != 'no tabs' and what in WITH_TABS else [] for net in nets]
    if what == 'grooves':
        return _grooves(nets, thickness - skin, seen_from, name)
    if what in ('folds', 'mountain', 'valley', 'angles'):
        # Each net's folds, and then where its tabs fold (a tab on paper is scored too, or it folds crooked).
        hinges = [hinge for net, f in zip(nets, flaps)
                  for hinge in [h for _, h in sorted(net["hinges"].items())]
                  + [(None, side, turn) for _, side, turn in f]]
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
        result = Data(np.stack([np.column_stack([seg, np.zeros(2)]) for _, seg, _ in hinges]), ("fold",), name,
                      kind=CURVE)
        # In the cutting file, marked, never cut through: every fold scored; mountain and valley as in origami.
        result.operation = {'folds': 'score', 'mountain': 'mountain', 'valley': 'valley'}[what]
        return result
    if what == 'tabs':
        if not any(flaps):
            raise ShapeError(tr('There are no tabs: choose «one per joint» in tabs.') if tabs == 'no tabs' else
                             tr('There are no tabs: the net opens no joint.'))
        rings = [np.column_stack([t, np.zeros(len(t))]) for f in flaps for t, _, _ in f]
        more = max(len(r) for r in rings)
        rings = [np.vstack([r, np.repeat(r[-1:], more - len(r), axis=0)]) for r in rings]
        return Data(np.stack(rings), ("tab",), name, kind=CLOSED_CURVE)
    if what == 'numbers':
        lines, first = [], 1
        for net in nets:
            mine, first = _edge_numbers(net, number, first)
            lines += mine
        if not lines:
            raise ShapeError(tr('There are no numbers: the net opens no joint.'))
        more = max(len(q) for q in lines)
        lines = [np.column_stack([q, np.zeros(len(q))]) for q in lines]
        lines = [np.vstack([q, np.repeat(q[-1:], more - len(q), axis=0)]) for q in lines]
        result = Data(np.stack(lines), ("stroke",), name, kind=CURVE)
        result.operation = 'engrave'
        return result
    if what == 'outline':
        outlines = [_polygons_outline(net["polygons"] + [t for t, _, _ in f], net["size"]) if f else net["outline"]
                    for net, f in zip(nets, flaps)]
        curves = [np.column_stack([c, np.zeros(len(c))]) for o in outlines for c in o]
        more = max(len(c) for c in curves)
        curves = [np.vstack([c, np.repeat(c[-1:], more - len(c), axis=0)]) for c in curves]
        return Data(np.stack(curves), ("border",), name, starts={"border": 1}, kind=CLOSED_CURVE)
    if what == 'folded':
        shapes = [_folded(net, moment, seen_from) for net in nets]
        if place == 'in place':                        # where the body is: folded all the way, on it
            shapes = [_kept_in_place(net, s, seen_from) for net, s in zip(nets, shapes)]
    else:
        shapes = [[np.column_stack([p, np.zeros(len(p))]) for p in net["polygons"]] for net in nets]
    lengths = [tuple(len(p) for p in s) for s in shapes]
    if len(set(lengths)) > 1:
        raise ShapeError(tr('The nets in a list must have the same faces (unroll them separately).'))
    cuts = np.cumsum((0,) + lengths[0])
    faces = tuple(tuple(range(a, b)) for a, b in zip(cuts[:-1], cuts[1:]))
    values = np.stack([np.vstack(s) for s in shapes])
    if not geometry.levels:
        result = Data(values[0], (), name, kind=kind_mesh(faces))
    else:
        result = geometry.derived(values.reshape(geometry.values.shape[:-2] + values.shape[-2:]), name,
                                  kind_mesh(faces))
    from .nets import of_folded                        # an image drawn on the net goes with it as it folds
    result.net = of_folded(geometry, seen_from, pieces)
    return result
