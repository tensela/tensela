"""The rafters of a roof on its shape: the ridge, the hips and the valleys a size deeper; the common rafters at their
spacing from the eaves to the ridge, each with its plumb cut at the top, its birdsmouth on the wall and its tail out
to the eaves; the jack rafters that die against a hip or start from a valley, each of its length, with its cut at the
angle of the hip or the valley in plan; the ceiling joists or the collar ties between each pair of common rafters;
and, on a gabled roof, the studs of the gables up to the rafter over them.

The top of the rafters is the surface of the roof: it is the shape of the Timber roof raised by the rafters, so the
seat of each birdsmouth sits on the top of its wall. Every piece is a prism of its real section, with its cuts: to see
and count, not to manufacture.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

from . import roof

#: A rule of thumb for the depth of a rafter: a twenty-fourth of its length along the slope.
RAFTER_SPAN = 24.0
#: Shorter than this, a piece is not worth cutting (a jack at the very tip of a hip).
SHORTEST = 0.12
#: Under this, two rafters are too close: the one of the grid is left out.
NARROW = 0.1
#: The kinds of piece, in the order of their marks.
KINDS = ("ridge", "hip", "valley", "common rafter", "verge rafter", "jack rafter", "valley jack", "cripple jack",
         "ceiling joist", "collar tie", "gable stud")
#: Which member bears which, where they meet: the ridge carries the valleys, the valleys carry the hips.
PRIORITY = {"ridge": 3, "valley": 2, "hip": 1, "verge": 0, "eaves": 0}
UP = np.array([0.0, 0.0, 1.0])


@dataclass
class Rafters:
    """The rafters of a roof: its pieces, each (kind, length, centre, along, across, sizes: along, across, up, and
    what it is: its body, its mark, its cuts), its axes, and the shape of its top (a Roof)."""
    pieces: list = field(default_factory=list)
    axes: list = field(default_factory=list)       # (kind, start, end)
    shape: roof.Roof = None
    gables: list = field(default_factory=list)     # the gable walls, from the top of the walls to the rafters
    depth: float = 0.145
    deeper: float = 0.195
    members: list = field(default_factory=list)    # the ridge, the hips, the valleys: (kind, start, end)
    cuts: list = field(default_factory=list)       # how each end of each member is cut
    pairs: list = field(default_factory=list)      # common rafters across a ridge: (s, g, z, heel, id) each
    glass: list = field(default_factory=list)      # the glass of the skylights and of the windows of the dormers
    holes: dict = field(default_factory=dict)      # the skylights and dormers on each slope (openings.Hole)
    board: tuple | None = None                     # the sheet of its sheathing, if it has one: width, length, thickness

    def of(self, *kinds):
        return [p for p in self.pieces if p[0] in kinds]


# --- Bodies --------------------------------------------------------------------------------------------------------

def _left(v: np.ndarray) -> np.ndarray:
    return np.array([-v[1], v[0]])


def _cross(a, b) -> float:
    return float(a[0] * b[1] - a[1] * b[0])


def prism(origin, e_u, profile, width, skew=None) -> tuple[np.ndarray, np.ndarray]:
    """A body of a profile in a vertical plane, (u, z) along the horizontal e_u (u from the origin, z absolute),
    of its width across, centred on that plane. Each vertex at the side w across (−width/2 or +width/2) moves along
    by w · skew (su, sz): an end cut at an angle in plan (a cheek cut), its top and bottom still on their slopes."""
    prof = np.asarray(profile, float)
    n = len(prof)
    sk = np.zeros((n, 2)) if skew is None else np.asarray(skew, float)
    if roof._area(prof) < 0:
        prof, sk = prof[::-1].copy(), sk[::-1].copy()
    o = np.array([origin[0], origin[1], 0.0])
    eu = np.array([e_u[0], e_u[1], 0.0]) / np.linalg.norm(e_u[:2])
    ew = np.cross(UP, eu)
    points = []
    for w in (-width / 2, width / 2):
        for (u, z), (su, sz) in zip(prof, sk):
            points.append(o + (u + w * su) * eu + w * ew + (z + w * sz) * UP)
    points = np.array(points)
    faces = []
    tri = roof.triangles(np.column_stack([prof, np.zeros(n)]))
    for a, b, c in tri:                                    # counterclockwise in (u, z): looking along −ew
        if _cross(prof[b] - prof[a], prof[c] - prof[a]) < 0:
            a, b, c = a, c, b
        faces.append((a, b, c))                            # the side at −width/2, facing −ew
        faces.append((n + a, n + c, n + b))                # the side at +width/2, facing +ew
    for i in range(n):
        j = (i + 1) % n
        du, dz = prof[j] - prof[i]
        outward = dz * eu - du * UP
        quad = [(i, j, n + j), (i, n + j, n + i)]
        p0, p1, p2 = points[i], points[j], points[n + j]
        if np.dot(np.cross(p1 - p0, p2 - p0), outward) < 0:
            quad = [(i, n + j, j), (i, n + i, n + j)]
        faces.extend(quad)
    return points, np.array(faces, np.int64)


def _piece(kind, body, axis, width, depth, **info) -> tuple:
    """A piece: its length along its axis (what is bought), its centre and its directions, its section and body."""
    points, faces = body
    a, b = np.asarray(axis[0], float), np.asarray(axis[1], float)
    d = (b - a) / np.linalg.norm(b - a)
    length = float(np.ptp(points @ d))
    across = np.cross(UP, d)
    across = across / np.linalg.norm(across) if np.linalg.norm(across) > 1e-9 else np.array([1.0, 0, 0])
    info["body"] = body
    info["axis"] = (a, b)
    return (kind, length, (a + b) / 2, d, across, (length, width, depth), info)


# --- The roof ------------------------------------------------------------------------------------------------------

def _key(p) -> tuple:
    return tuple(np.round(np.asarray(p, float), 6))


def height_at(shape: roof.Roof, xy) -> float | None:
    """The height of the top of the roof over a point in plan: on the slope it lies in."""
    x = np.asarray(xy, float)[:2]
    for _, poly in shape.slopes:
        q = poly[:, :2]
        if _in_polygon(x, q):
            n = np.cross(poly[1] - poly[0], poly[2] - poly[0])
            k = 2
            while abs(n[2]) < 1e-12 and k + 1 < len(poly):
                k += 1
                n = np.cross(poly[1] - poly[0], poly[k] - poly[0])
            if abs(n[2]) < 1e-12:
                continue
            return float(poly[0, 2] - (n[0] * (x[0] - poly[0, 0]) + n[1] * (x[1] - poly[0, 1])) / n[2])
    return None


def _in_polygon(x, q) -> bool:
    inside = False
    n = len(q)
    for i in range(n):
        a, b = q[i], q[(i + 1) % n]
        if (a[1] > x[1]) != (b[1] > x[1]):
            t = (x[1] - a[1]) / (b[1] - a[1])
            if a[0] + t * (b[0] - a[0]) > x[0] - 1e-9:
                inside = not inside
    return inside


def _depth_for(length: float, depths) -> float:
    need = length / RAFTER_SPAN
    return next((d for d in depths if d >= need - 1e-9), depths[-1])


def _deeper(d: float, depths) -> float:
    return next((x for x in depths if x > d + 1e-9), d + 0.05)


# --- Cuts ----------------------------------------------------------------------------------------------------------

def _cut(start, along, line_point, line_dir, offset, side_point):
    """Where a piece (from start, along) meets the line it bears against, moved off by offset towards the piece: its
    u at the axis and how u changes across (du/dw), or None when they are almost parallel."""
    v = line_dir / np.linalg.norm(line_dir)
    across = _left(along)
    denom = _cross(along, v)
    if abs(denom) < 0.05:
        return None
    n = _left(v)
    sign = 1.0 if _cross(v, side_point - line_point) >= 0 else -1.0
    q = line_point + sign * n * offset
    u0 = _cross(q - start, v) / denom
    k = -_cross(across, v) / denom
    return u0, k


def _hits(start, along, poly2):
    """Where the line from start along crosses the sides of a polygon: (u, the sides it crosses there), sorted. Through
    a corner it crosses once, both sides of the corner with it; touching a corner, it does not cross."""
    raw = []
    n = len(poly2)
    for i in range(n):
        a, b = poly2[i], poly2[(i + 1) % n]
        d = b - a
        denom = _cross(along, d)
        if abs(denom) < 1e-12:
            continue
        u = _cross(a - start, d) / denom
        s = _cross(a - start, along) / denom
        if -1e-9 <= s <= 1 + 1e-9:
            raw.append((u, i, s))
    raw.sort()
    out = []
    k = 0
    while k < len(raw):
        group = [raw[k]]
        while k + 1 < len(raw) and abs(raw[k + 1][0] - raw[k][0]) < 1e-7:
            k += 1
            group.append(raw[k])
        k += 1
        if len(group) == 2:
            (u, i, si), (_, j, sj) = group
            # the far ends of the two sides at the corner: on either side of the line, it crosses
            fi = poly2[(i + 1) % n] if si < 0.5 else poly2[i]
            fj = poly2[(j + 1) % n] if sj < 0.5 else poly2[j]
            if _cross(along, fi - start) * _cross(along, fj - start) > 0:
                continue
            out.append((u, [i, j]))
        else:
            out.append((group[0][0], [g[1] for g in group]))
    return out


# --- The rafters ---------------------------------------------------------------------------------------------------

def build(plan, pitch: float, height: float, overhang: float, gables: bool, spacing: float, width: float,
          wall_depth: float, depths, depth=None, ties="ceiling joists", studs=True, openings=()) -> Rafters:
    """The rafters on a closed plan (the axes of the walls under it), the seats of their birdsmouths on the top of
    the walls at height; around the openings (skylights, dormers: openings.Opening), their trimmers and headers."""
    p = roof.clean(plan)
    tan = math.tan(math.radians(pitch))
    cos = math.cos(math.radians(pitch))
    b = float(width)
    d = float(depth) if depth else _depth_for(longest(p, pitch, overhang, gables), depths)
    deep = _deeper(d, depths)
    dv = d / cos
    seat = min(wall_depth, d / (3 * tan)) if tan > 1e-9 else wall_depth
    top = height + dv + (wall_depth / 2 - seat) * tan              # the top of the rafters over the axes of the walls
    shape = roof.build(p, pitch, top, overhang, gables)
    out = Rafters(shape=shape, depth=d, deeper=deep)
    out.gables = _gable_walls(p, pitch, top - dv, overhang, height) if gables else []

    # The members on the lines: the ridge, the hips, the valleys.
    lines = [(kind, np.asarray(a, float), np.asarray(b_, float)) for kind, a, b_ in shape.lines]
    eaves = shape.eaves
    m = len(eaves)
    holes = {}
    if openings:
        from . import openings as op
        holes = op.place(openings, shape, eaves, pitch, b, overhang, wall_depth, depths)
    members = _merged(_collapsed([x for x in lines if x[0] in ("ridge", "hip", "valley")], 3 * b))
    cuts = _ends(members, b)
    out.members, out.cuts = members, cuts
    for i, (kind, a, b_) in enumerate(members):
        piece = member_piece(members[i], cuts[i], shape, b, deep, tan, (p, wall_depth, height))
        piece[6]["member"] = i
        out.pieces.append(piece)
        out.axes.append((kind, *piece[6]["axis"]))

    # The rafters, on every slope, perpendicular to its eaves.
    edge_kind = {}
    for kind, a, b_ in lines:
        # each side of a slope against its member, where the members were joined (as worked out above)
        line = (kind, a, b_)
        if kind in ("ridge", "hip", "valley"):
            mid = (a[:2] + b_[:2]) / 2
            near = [m for m in members if m[0] == kind and _segment_distance(mid, m[1][:2], m[2][:2]) < 3 * b]
            if near:
                line = min(near, key=lambda m: _segment_distance(mid, m[1][:2], m[2][:2]))
        edge_kind[frozenset((_key(a[:2]), _key(b_[:2])))] = line
    # A side of a slope that lies along a line without being exactly it (part of two ridges in line, joined; a
    # valley that ends before the side does, where two slopes in one plane meet): that line.
    found = list(edge_kind.values())
    for _, poly in shape.slopes:
        for i in range(len(poly)):
            a2, c2 = poly[i, :2], poly[(i + 1) % len(poly), :2]
            key = frozenset((_key(a2), _key(c2)))
            if key in edge_kind or np.linalg.norm(c2 - a2) < 1e-9:
                continue
            along = (c2 - a2) / np.linalg.norm(c2 - a2)
            for x in found:
                if x[0] == "eaves":
                    continue
                x0, x1 = x[1][:2] - a2, x[2][:2] - a2
                if abs(_cross(along, x0)) > 1e-6 or abs(_cross(along, x1)) > 1e-6:
                    continue                                   # not on its line
                lo, hi = sorted((float(x0 @ along), float(x1 @ along)))
                if min(hi, np.linalg.norm(c2 - a2)) - max(lo, 0.0) > 1e-6:
                    edge_kind[key] = x
                    break
    forced = _forced(p, gables, overhang, b)
    bands = wall_bands(p, wall_depth)
    ridge_ends: dict[tuple, list] = {}
    for side, poly in shape.slopes:
        e0, e1 = eaves[side, :2], eaves[(side + 1) % m, :2]
        ed = (e1 - e0) / np.linalg.norm(e1 - e0)
        g = _left(ed)                                          # up the slope
        canon = ed if (ed[0] > 1e-9 or (abs(ed[0]) <= 1e-9 and ed[1] > 0)) else -ed
        dot_e = float(np.dot(ed, canon))
        poly2 = poly[:, :2]
        t_lo = float(np.min(p @ canon))
        t_hi = float(np.max(poly2 @ canon))
        t_min = float(np.min(poly2 @ canon))
        k0 = math.ceil((t_min - t_lo) / spacing - 1e-9)
        grid = [t_lo + k * spacing for k in range(k0, int((t_hi - t_lo) / spacing) + 2)]
        own = forced.get(_key(canon), [])
        ts = [(t, "common rafter") for t in grid if all(abs(t - f) > NARROW for f, _ in own)] + list(own)
        z_eave = float(eaves[side, 2])
        here = holes.get(side, [])
        base_t = float(np.dot(e0, canon))
        if here:                       # around a hole: a double trimmer on each side, the rafters near them left out
            ts = [(t, n) for t, n in ts
                  if not any(h.zone((t - base_t) / dot_e, b) and not h.inside((t - base_t) / dot_e, b) for h in here)]
            ts += [(base_t + a * dot_e, "trimmer") for h in here for a in h.trimmers(b)]
        for t, named in sorted(ts):
            lam = (t - base_t) / dot_e
            s = e0 + lam * ed
            made = _rafters(s, g, poly2, edge_kind, b, d, dv, tan, z_eave, overhang, wall_depth, seat, height, named,
                            bands)
            cutting = [h for h in here if h.inside(lam, b)]
            if cutting:                # through a hole: what is left below and above it
                made = [x for piece in made for x in op.split(piece, cutting[0], b)]
            for piece in made:
                out.pieces.append(piece)
                info = piece[6]
                out.axes.append((piece[0], *info["axis"]))
                if piece[0] == "common rafter" and info.get("ridge") is not None and not info.get("split"):
                    ridge_ends.setdefault((_key(canon), round(t, 4), _run_of(info["ridge"], members)), []).append(
                        (s, g, z_eave, info["heel"], id(info)))

    _tidy(out, b)
    out.holes = holes
    for side in sorted(holes):         # the headers of each hole, and each dormer
        for h in holes[side]:
            out.pieces += op.headers(h, b, d, dv)
            if h.opening.kind == "dormer":
                out.pieces += op.dormer(h, b, wall_depth, spacing, overhang, depths)
            out.glass += op.glass(h, wall_depth, b)
    out.axes = [(p[0], *p[6]["axis"]) for p in out.pieces]
    alive = {id(p[6]) for p in out.pieces}
    ridge_ends = {k: v for k, v in ridge_ends.items() if all(x[4] in alive for x in v)}
    out.pairs = [v for v in ridge_ends.values() if len(v) == 2 and np.dot(v[0][1], v[1][1]) <= -0.999]
    on_gable = {id(p[6]) for p in out.pieces if p[6].get("gable_wall")}
    # no tie over a gable wall: its studs tie the pair there
    ridge_ends = {k: [x[:4] for x in v] for k, v in ridge_ends.items() if not any(x[4] in on_gable for x in v)}
    if ties != "none":
        _ties(out, ridge_ends, ties, b, d, tan, height, depths, shape)
    if gables and studs:
        _gable_studs(out, p, b, wall_depth, spacing, height, dv)
    if gables:
        _clear_gables(out, p, wall_depth)
    return out


def longest(p, pitch, overhang, gables) -> float:
    """The longest rafter of a roof on the plan p, eaves to ridge, along its slope."""
    cos = math.cos(math.radians(pitch))
    first = roof.build(p, pitch, 0.0, overhang, gables)
    out = 0.0
    for side, poly in first.slopes:
        e0, e1 = first.eaves[side, :2], first.eaves[(side + 1) % len(first.eaves), :2]
        g = _left((e1 - e0) / np.linalg.norm(e1 - e0))
        out = max(out, float(np.max((poly[:, :2] - e0) @ g)) / cos)
    return out


def _poke(shape, points) -> float:
    """How far a body reaches above the top of the roof."""
    worst = 0.0
    for x in points:
        h = height_at(shape, x)
        if h is not None:
            worst = max(worst, float(x[2] - h))
    return worst


def _segment_distance(p, a, b) -> float:
    ab = b - a
    t = float(np.clip(np.dot(p - a, ab) / max(float(np.dot(ab, ab)), 1e-18), 0.0, 1.0))
    return float(np.linalg.norm(p - (a + t * ab)))


def _footprint_distance(points, a, b) -> float:
    """How far a segment is from the plan of a body (0 if it crosses it): the plan of a rafter is a convex quad."""
    q = points[:, :2]
    centre = q.mean(axis=0)
    order = np.argsort(np.arctan2(q[:, 1] - centre[1], q[:, 0] - centre[0]))
    hull = q[order]
    n = len(hull)

    def inside(x):
        return all(_cross(hull[(i + 1) % n] - hull[i], x - hull[i]) >= -1e-12 for i in range(n)) or \
            all(_cross(hull[(i + 1) % n] - hull[i], x - hull[i]) <= 1e-12 for i in range(n))
    if inside(a) or inside(b):
        return 0.0
    best = min(_segment_distance(x, a, b) for x in q)
    for i in range(n):
        c, d = hull[i], hull[(i + 1) % n]
        if _cross(b - a, c - a) * _cross(b - a, d - a) < 0 and _cross(d - c, a - c) * _cross(d - c, b - c) < 0:
            return 0.0
        best = min(best, _segment_distance(a, c, d), _segment_distance(b, c, d))
    return best


def _tidy(out, b) -> None:
    """The ridge, the hips and the valleys lowered where an end of them would show above the roof (where they meet
    another); a rafter that would run into one of them (beside a hip almost along it, at a sharp corner) or show above
    the roof, left out."""
    shape = out.shape
    limas = []
    for i, (kind, a, c) in enumerate(out.members or shape.lines):
        if kind not in ("ridge", "hip", "valley"):
            continue
        a2, c2 = np.asarray(a[:2], float), np.asarray(c[:2], float)
        if out.cuts:                                   # out to where a member reaches past its end
            along = (c2 - a2) / np.linalg.norm(c2 - a2)
            u0, u1 = out.cuts[i][0][0], out.cuts[i][1][0]
            a2, c2 = a2 + along * min(u0, 0.0), a2 + along * max(u1, float(np.linalg.norm(c[:2] - a[:2])))
        limas.append((a2, c2))
    keep = []
    for piece in out.pieces:
        kind, info = piece[0], piece[6]
        points, faces = info["body"]
        if kind in ("ridge", "hip", "valley"):
            poke = _poke(shape, points)
            if poke > 1e-7:
                down = np.array([0.0, 0.0, poke])
                info["body"] = (points - down, faces)
                info["axis"] = (info["axis"][0] - down, info["axis"][1] - down)
        elif kind in ("common rafter", "verge rafter", "jack rafter", "valley jack", "cripple jack"):
            if _poke(shape, points) > 2e-3:
                continue
            if any(_footprint_distance(points, a, c) < b / 2 - 1e-3 for a, c in limas):
                continue
        keep.append(piece)
    out.pieces = keep
    out.axes = [(p[0], *p[6]["axis"]) for p in keep]


def _forced(p, gables, overhang, b) -> dict:
    """The rafters every gabled roof has, whatever its spacing: one over each gable wall and, out on the overhang,
    the verge rafter at its edge."""
    if not gables:
        return {}
    out: dict = {}
    n = len(p)
    for i in roof.gable_sides(p):
        a, c = p[i], p[(i + 1) % n]
        d = (c - a) / np.linalg.norm(c - a)
        across = _left(d)                                      # the rafters run along the gable wall
        canon = across if (across[0] > 1e-9 or (abs(across[0]) <= 1e-9 and across[1] > 0)) else -across
        t_wall = float(np.dot(a, canon))
        sign = 1.0 if np.dot(np.array([d[1], -d[0]]), canon) > 0 else -1.0
        key = _key(canon)
        here = out.setdefault(key, [])
        wanted = [(t_wall, "gable wall rafter")]
        if overhang - b / 2 > NARROW:
            wanted.append((t_wall + sign * (overhang - b / 2), "verge rafter"))
        for t, named in wanted:                    # (two gables on one line, the wings of a U: once)
            if all(abs(t - x) > 1e-6 for x, _ in here):
                here.append((t, named))
    return out


def _collapsed(members, shortest) -> list:
    """Without a member too short to make (where a plan is all but even, an L with its wings nearly as wide: two
    ridges almost meet, joined by a hip of a few centimetres): the ones that met its two ends meet at one point, where
    their lines cross."""
    out = [[k, np.asarray(a, float).copy(), np.asarray(c, float).copy()] for k, a, c in members]
    while True:
        tiny = next((i for i, (k, a, c) in enumerate(out) if np.linalg.norm(c[:2] - a[:2]) < shortest), None)
        if tiny is None:
            return [tuple(x) for x in out]
        _, pa, pc = out.pop(tiny)
        ends = []
        for m in out:
            for e in (1, 2):
                if np.linalg.norm(m[e][:2] - pa[:2]) < 1e-6 or np.linalg.norm(m[e][:2] - pc[:2]) < 1e-6:
                    ends.append((m, e))
        # the point nearest to all their lines
        mat, rhs = np.zeros((2, 2)), np.zeros(2)
        for m, e in ends:
            d = m[3 - e][:2] - m[e][:2]
            d = d / np.linalg.norm(d)
            proj = np.eye(2) - np.outer(d, d)
            mat += proj
            rhs += proj @ m[e][:2]
        try:
            xy = np.linalg.solve(mat, rhs) if ends else (pa[:2] + pc[:2]) / 2
        except np.linalg.LinAlgError:
            xy = (pa[:2] + pc[:2]) / 2
        if np.linalg.norm(xy - (pa[:2] + pc[:2]) / 2) > shortest:   # (lines almost parallel: halfway)
            xy = (pa[:2] + pc[:2]) / 2
        z = max(pa[2], pc[2])
        for m, e in ends:
            m[e] = np.array([xy[0], xy[1], z])
        out = [m for m in out if np.linalg.norm(m[2][:2] - m[1][:2]) > 1e-9]


def _merged(members) -> list:
    """The ridge, the hips and the valleys, each straight run in one piece: two pieces of a ridge in line, end to end
    or one over the other, become one."""
    out = [list(x) for x in members]
    changed = True
    while changed:
        changed = False
        for i in range(len(out)):
            for j in range(i + 1, len(out)):
                ki, ai, bi = out[i]
                kj, aj, bj = out[j]
                if ki != kj:
                    continue
                d = (bi[:2] - ai[:2]) / np.linalg.norm(bi[:2] - ai[:2])
                if max(abs(_cross(d, aj[:2] - ai[:2])), abs(_cross(d, bj[:2] - ai[:2]))) > 1e-6:
                    continue
                ti = sorted([(0.0, ai), (float(np.dot(bi[:2] - ai[:2], d)), bi)], key=lambda x: x[0])
                tj = sorted([(float(np.dot(aj[:2] - ai[:2], d)), aj), (float(np.dot(bj[:2] - ai[:2], d)), bj)],
                            key=lambda x: x[0])
                if tj[0][0] > ti[1][0] + 1e-6 or ti[0][0] > tj[1][0] + 1e-6:
                    continue
                lo = min(ti[0], tj[0], key=lambda x: x[0])
                hi = max(ti[1], tj[1], key=lambda x: x[0])
                out[i] = [ki, lo[1], hi[1]]
                del out[j]
                changed = True
                break
            if changed:
                break
    return [(k, np.asarray(a, float), np.asarray(c, float)) for k, a, c in out]


def _run_of(ridge, members):
    """The ridge, in one piece, that a piece of a ridge (the keys of its two ends) is part of."""
    a, c = np.array(ridge[0], float), np.array(ridge[1], float)
    for i, (kind, p, q) in enumerate(members):
        if kind == "ridge" and _on(a, p, q) and _on(c, p, q):
            return i
    return ridge


def _on(point, a, c) -> bool:
    return _segment_distance(point[:2], a[:2], c[:2]) < 1e-6


def _ends(members, b) -> list:
    """How each end of each member is cut, (u, du/dw) along it from its start: against the members that carry it
    there (the ridge carries the valleys and the hips, a valley the hips; of two alike, the one that goes on, or
    the longer one); square and a little short where hips alike meet at a point; and a little longer where it ends
    carrying others, so they find it there (a ridge out to the hips that meet its end)."""
    n = len(members)
    plan = []
    for kind, a, c in members:
        along = c[:2] - a[:2]
        length = float(np.linalg.norm(along))
        plan.append((along / length, length))
    cuts = [[(0.0, 0.0), (plan[i][1], 0.0)] for i in range(n)]
    extend = [[0.0, 0.0] for _ in range(n)]

    def ends_at(j, point):
        _, a, c = members[j]
        return np.linalg.norm(point[:2] - a[:2]) < 1e-6 or np.linalg.norm(point[:2] - c[:2]) < 1e-6

    def away(j, point):
        """The direction of member j from point, an end of it, along it."""
        _, a, c = members[j]
        far = c if np.linalg.norm(point[:2] - a[:2]) < 1e-6 else a
        v = far[:2] - point[:2]
        return v / np.linalg.norm(v)
    for i, (kind, a, c) in enumerate(members):
        along, length = plan[i]
        mine = PRIORITY[kind]
        for end, here in ((0, a), (1, c)):
            others = [j for j in range(n) if j != i and _on(here, members[j][1], members[j][2])]
            if not others:
                continue
            inward = along if end == 0 else -along

            def wins(j):
                kj = members[j][0]
                if PRIORITY[kj] != mine:
                    return PRIORITY[kj] > mine
                if not ends_at(j, here):
                    return True                                 # it goes on: this one butts against it
                if kind == "hip":
                    return False                                # hips alike meet at a point
                return (plan[j][1], -j) > (length, -i)
            winners = [j for j in others if wins(j)]
            if winners:
                sides = []
                for w in (-b / 2, b / 2):
                    best = None
                    for j in winners:
                        _, pa, pc = members[j]
                        cut = _cut(a[:2], along, pa[:2], pc[:2] - pa[:2], b / 2, here[:2] + inward * length / 2)
                        if cut is None:
                            continue
                        u = cut[0] + cut[1] * w
                        if best is None or (end == 1 and u < best) or (end == 0 and u > best):
                            best = u
                    sides.append(best)
                if None not in sides:
                    cuts[i][end] = ((sides[0] + sides[1]) / 2, (sides[1] - sides[0]) / b)
                for j in winners:                               # the one that ends here reaches out to this one
                    if ends_at(j, here):
                        out_j = -away(j, here)
                        phi = math.acos(max(-1.0, min(1.0, float(np.dot(inward, out_j)))))
                        if phi > math.radians(25):
                            je = 0 if np.linalg.norm(here[:2] - members[j][1][:2]) < 1e-6 else 1
                            extend[j][je] = max(extend[j][je], min(3 * b, (b / 2) / math.tan(phi / 2)))
                continue
            same = [j for j in others if kind == "hip" and members[j][0] == "hip" and ends_at(j, here)]
            best = math.pi
            for j in same:
                best = min(best, math.acos(max(-1.0, min(1.0, float(np.dot(away(j, here), inward))))))
            if math.radians(5) < best < math.radians(170):
                trim = (b / 2) / math.tan(best / 2)
                cuts[i][end] = (trim, 0.0) if end == 0 else (length - trim, 0.0)
    for i in range(n):
        (u0, k0), (u1, k1) = cuts[i]
        if extend[i][0] > 0 and u0 <= 1e-9 and abs(k0) < 1e-12:
            cuts[i][0] = (-extend[i][0], 0.0, extend[i][0])
        if extend[i][1] > 0 and u1 >= plan[i][1] - 1e-9 and abs(k1) < 1e-12:
            cuts[i][1] = (plan[i][1] + extend[i][1], 0.0, extend[i][1])
    return cuts


def _line_meet(p, d, q, e):
    den = _cross(d, e)
    if abs(den) < 1e-12:
        return None
    return p + d * (_cross(q - p, e) / den)


def wall_bands(plan, wall_depth) -> list:
    """The top of each wall in plan, as deep as wall_depth on its axis, mitred at the corners: (start, direction,
    length, its four corners: outer at the start, outer at the end, inner at the end, inner at the start), the inner
    side on the left of a counter-clockwise plan."""
    n = len(plan)
    h = wall_depth / 2
    out = []
    for i in range(n):
        a, c = plan[i], plan[(i + 1) % n]
        d = (c - a) / np.linalg.norm(c - a)
        left = _left(d)
        corners = []
        for k, end in ((i - 1, a), (i + 1, c)):
            o = plan[k % n], plan[(k + 1) % n]
            e = (o[1] - o[0]) / np.linalg.norm(o[1] - o[0])
            ol = _left(e)
            po = _line_meet(a - left * h, d, o[0] - ol * h, e)
            pi = _line_meet(a + left * h, d, o[0] + ol * h, e)
            corners.append((end - left * h if po is None else po, end + left * h if pi is None else pi))
        (os_, is_), (oe, ie) = corners
        out.append((a, d, float(np.linalg.norm(c - a)), np.array([os_, oe, ie, is_])))
    return out


def _in_quad(x, q) -> bool:
    sign = 0
    for k in range(4):
        c = _cross(q[(k + 1) % 4] - q[k], x - q[k])
        if abs(c) < 1e-12:
            continue
        if sign == 0:
            sign = 1 if c > 0 else -1
        elif (c > 0) != (sign > 0):
            return False
    return True


def over_walls(start, along, b, bands, reach, u_from=0.0) -> list:
    """Where a piece from start along its way passes over the walls (their bands): the stretches of u, from where
    any part of it is over them to where the last part leaves."""
    left = _left(along)
    out = []
    inside = None
    for u in np.arange(u_from, reach + 0.005, 0.005):
        hit = False
        for w in (-b / 2, 0.0, b / 2):
            x = start + along * u + left * w
            if any(_in_quad(x, q) for *_, q in bands):
                hit = True
                break
        if hit and inside is None:
            inside = [u, u]
        elif hit:
            inside[1] = u
        elif inside is not None:
            out.append(tuple(inside))
            inside = None
    if inside is not None:
        out.append(tuple(inside))
    return out


def _dips(s, g, b, bottom, bands, height) -> bool:
    """A rafter whose underside (u, z points in order) is lower than the top of the walls somewhere over them."""
    left = _left(g)
    u0, u1 = bottom[0][0], bottom[-1][0]
    us = np.array([q[0] for q in bottom])
    zs = np.array([q[1] for q in bottom])
    for u in np.arange(u0, u1 + 1e-9, 0.005):
        k = int(np.searchsorted(us, u, side="right"))
        if k <= 0:
            z = zs[0]
        elif k >= len(us):
            z = zs[-1]
        else:
            a, c = us[k - 1], us[k]
            z = zs[k - 1] if c - a < 1e-12 else zs[k - 1] + (zs[k] - zs[k - 1]) * (u - a) / (c - a)
            if c - a < 1e-12 or abs(u - c) < 1e-12:
                z = max(zs[k - 1], zs[k]) if abs(u - c) < 1e-12 else z
        if z >= height - 1e-3:
            continue
        for w in (-b / 2 + 1e-3, 0.0, b / 2 - 1e-3):
            x = s + g * u + left * w
            if any(_in_quad(x, q) for *_, q in bands):
                return True
    return False


def _seated(bottom, stretches, height, under):
    """The underside of a piece, (u, z) points in order along it, lifted to height wherever it passes over the walls
    lower than that (a seat, as a birdsmouth): under(u) is its underside before."""
    out = list(bottom)
    for a, b in stretches:
        a -= 0.005                                  # (a step early: it is found in steps)
        if under(a) >= height - 1e-9 and under(b) >= height - 1e-9:
            continue
        lo, hi = out[0][0], out[-1][0]
        a = max(a, lo)
        slope = (under(hi) - under(lo)) / (hi - lo) if hi > lo else 0.0
        if slope > 1e-9:
            x = lo + (height - under(lo)) / slope            # where it reaches the height going up
            b = max(b, min(x, hi))
        b = min(b, hi)
        if b <= a + 1e-6:
            continue
        kept = [q for q in out if q[0] < a - 1e-9 or q[0] > b + 1e-9]
        before = [q for q in kept if q[0] < a]
        after = [q for q in kept if q[0] > b]
        mid = []
        if before or a > lo + 1e-9:
            mid.append((a, min(under(a), height) if before else height))
        mid.append((a, max(height, under(a)) if not before else height))
        mid.append((b, height))
        if under(b) > height + 1e-9:
            mid.append((b, under(b)))
        out = before + mid + after
    # without repeats
    clean = []
    for q in out:
        if not clean or abs(q[0] - clean[-1][0]) > 1e-9 or abs(q[1] - clean[-1][1]) > 1e-9:
            clean.append(q)
    return clean


def member_piece(member, cuts, shape, b, deep, tan, seat=None) -> tuple:
    """A member, lowered where an end of it would show above the roof (where it meets another), its seat on the
    walls kept at their top."""
    piece = _member(member, cuts, shape, b, deep, tan, seat)
    poke = _poke(shape, piece[6]["body"][0])
    if poke > 1e-7:
        piece = _member(member, cuts, shape, b, deep, tan, seat, poke)
    return piece


def _member(member, cuts, shape, b, deep, tan, seat=None, lower=0.0) -> tuple:
    """The ridge, a hip or a valley on its line, a size deeper than the rafters, its ends cut as worked out. A hip
    or a valley that passes over a corner of the walls sits on them: its underside cut flat at their top (seat: the
    plan of their axes, their depth and their height)."""
    kind, a, c = member
    if c[2] < a[2] - 1e-9:                                     # from its low end up: its cuts the other way round
        length = float(np.linalg.norm(c[:2] - a[:2]))
        (u0, k0, *e0), (u1, k1, *e1) = cuts
        cuts = ((length - u1, k1, *e1), (length - u0, k0, *e0))
        a, c = c, a
    along = c[:2] - a[:2]
    plan = float(np.linalg.norm(along))
    along /= plan
    slope = (c[2] - a[2]) / plan
    drop = 0.0
    if kind in ("ridge", "hip"):                               # its top edges on the slopes, not its middle
        n = _left(along)
        m = len(shape.eaves)
        best = 0.0
        for side, poly in shape.slopes:
            if _has_side(poly[:, :2], a[:2], c[:2]) or _along_side(poly[:, :2], a[:2], c[:2]):
                e0, e1 = shape.eaves[side, :2], shape.eaves[(side + 1) % m, :2]
                g = _left((e1 - e0) / np.linalg.norm(e1 - e0))
                best = max(best, abs(float(np.dot(n, g))))
        drop = b / 2 * tan * best
    dvl = deep * math.sqrt(1 + slope * slope)                  # its depth, upright
    (u0, k0, *e0), (u1, k1, *e1) = cuts
    e0, e1 = (e0[0] if e0 else 0.0), (e1[0] if e1 else 0.0)
    za = a[2] - drop - lower

    def zt(u):
        return za + slope * u
    # Reaching out past its end, its top bevelled down as the slopes fall away there.
    profile = [(u0, zt(u0) - dvl)]
    skew = [(k0, k0 * slope)]
    if seat is not None and kind in ("hip", "valley") and slope > 1e-9:
        plan_, wall_depth, height = seat
        found = over_walls(a[:2], along, b, wall_bands(plan_, wall_depth), min(u1, 3.0), u0)
        over = found[0] if found else None
        if over is not None:
            first = max(over[0] - 0.005, u0)                   # (a step early: it is found in steps)
            if zt(first) - dvl < height - 1e-9:
                u_x = (height + dvl - za) / slope            # where its underside reaches the top of the walls
                if u_x < u1 - 1e-6:
                    if first > u0 + 1e-6:
                        profile += [(first, zt(first) - dvl), (first, height)]
                        skew += [(0, 0), (0, 0)]
                    else:
                        profile = [(u0, height)]
                    profile.append((u_x, height))
                    skew.append((0, 0))
    profile.append((u1, zt(u1) - dvl))
    skew.append((k1, k1 * slope))
    if e1 > 0:
        profile += [(u1, zt(u1) - e1 * tan), (u1 - e1, zt(u1 - e1))]
        skew += [(0, 0), (0, 0)]
    else:
        profile.append((u1, zt(u1)))
        skew.append((k1, k1 * slope))
    if e0 > 0:
        profile += [(u0 + e0, zt(u0 + e0)), (u0, zt(u0) - e0 * tan)]
        skew += [(0, 0), (0, 0)]
    else:
        profile.append((u0, zt(u0)))
        skew.append((k0, k0 * slope))
    body = prism(a[:2], along, profile, b, skew)
    start = np.r_[a[:2] + along * u0, zt(u0) - dvl / 2]
    cuts = ((u0, k0), (u1, k1))
    end = np.r_[a[:2] + along * u1, zt(u1) - dvl / 2]
    return _piece(kind, body, (start, end), b, deep, cut=(round(k0, 2), round(k1, 2)))


def _has_side(q, a, c) -> bool:
    n = len(q)
    for j in range(n):
        p0, p1 = q[j], q[(j + 1) % n]
        if (np.allclose(p0, a, atol=1e-6) and np.allclose(p1, c, atol=1e-6)) or \
                (np.allclose(p0, c, atol=1e-6) and np.allclose(p1, a, atol=1e-6)):
            return True
    return False


def _along_side(q, a, c) -> bool:
    """A side of the polygon lies on the segment a–c (a piece of a ridge merged into one)."""
    n = len(q)
    for j in range(n):
        p0, p1 = q[j], q[(j + 1) % n]
        if np.linalg.norm(p1 - p0) > 1e-6 and _on(p0, a, c) and _on(p1, a, c):
            return True
    return False


def _rafters(s, g, poly2, edge_kind, b, d, dv, tan, z_eave, overhang, wall_depth, seat, height, named,
             bands=()) -> list:
    """The rafters up the slope from s on its eaves: one for each stretch of the line inside the slope, from where
    it enters to where it leaves, its ends cut against what they meet."""
    across = _left(g)
    hits = _hits(s, g, poly2)
    n = len(poly2)
    out = []

    def kind_of(e):
        a, c = poly2[e], poly2[(e + 1) % n]
        found = edge_kind.get(frozenset((_key(a), _key(c))))
        return found if found else ("verge", np.r_[a, 0.0], np.r_[c, 0.0])

    for k in range(0, len(hits) - 1, 2):
        (u_in, e_in), (u_out, e_out) = hits[k], hits[k + 1]
        mid_u = (u_in + u_out) / 2

        def limits(edges, upper):
            """u at each side (−b/2, +b/2) of this end, against every side either edge or the middle meets."""
            candidates = set(edges)
            for w in (-b / 2, b / 2):
                h = _hits(s + across * w, g, poly2)
                near = [x for x in h if (x[0] > mid_u) == upper]
                if near:
                    candidates.update((near[0] if upper else near[-1])[1])
            sides = []
            for w in (-b / 2, b / 2):
                best = None
                for e in candidates:
                    kind, a, c = kind_of(e)
                    off = 0.0 if kind in ("verge", "eaves") else b / 2
                    cut = _cut(s, g, a[:2], c[:2] - a[:2], off, s + g * mid_u)
                    u_here = None if cut is None else cut[0] + cut[1] * w
                    if u_here is None:
                        continue
                    if best is None or (upper and u_here < best) or (not upper and u_here > best):
                        best = u_here
                sides.append(best)
            return sides

        lo = limits(e_in, False)
        hi = limits(e_out, True)
        if None in lo or None in hi or min(hi[0] - lo[0], hi[1] - lo[1]) < SHORTEST:
            continue
        us, ks = (lo[0] + lo[1]) / 2, (lo[1] - lo[0]) / b
        ue, ke = (hi[0] + hi[1]) / 2, (hi[1] - hi[0]) / b
        kinds_in = {kind_of(e)[0] for e in e_in}
        lines_out = [kind_of(e) for e in e_out]
        kinds_out = {x[0] for x in lines_out}

        def zt(u):
            return z_eave + u * tan
        bottom = [(us, zt(us) - dv)]
        skew = [(ks, ks * tan)]
        heel = None
        if kinds_in == {"eaves"} and abs(us) < 1e-6 and abs(ks) < 1e-9:   # the birdsmouth on the top of the wall
            u_heel = overhang - wall_depth / 2
            u_seat = u_heel + seat
            if min(hi) < u_seat + 1e-6:            # it would not sit on the wall (a corner, under a hip): left out
                continue
            if us + 1e-6 < u_seat < ue - 1e-6:
                if u_heel > us + 1e-6:
                    bottom += [(u_heel, zt(u_heel) - dv), (u_heel, height)]
                    skew += [(0, 0), (0, 0)]
                    heel = u_heel
                else:
                    bottom = [(us, height)]
                    heel = us
                bottom.append((u_seat, height))
                skew.append((0, 0))
        reach = abs(ks) * b / 2                      # (an end cut at an angle reaches that much past its middle)
        under = ([(us - reach, zt(us - reach) - dv)] if reach > 1e-9 and bottom[0][1] < height else []) + bottom
        if bands and _dips(s, g, b, under + [(ue, zt(ue) - dv)], bands, height):
            continue                                 # it would go into a wall it crosses (by a corner): left out
        profile = bottom + [(ue, zt(ue) - dv), (ue, zt(ue)), (us, zt(us))]
        skew = skew + [(ke, ke * tan), (ke, ke * tan), (ks, ks * tan)]
        body = prism(s, g, profile, b, skew)
        if named == "verge rafter":
            kind = "verge rafter"
        elif named == "trimmer":
            kind = "trimmer rafter"
        elif "valley" in kinds_in:
            kind = "cripple jack" if "hip" in kinds_out else "valley jack"
        elif "hip" in kinds_out:
            kind = "jack rafter"
        elif "valley" in kinds_out:
            kind = "valley jack"
        else:
            kind = "common rafter"
        axis = (np.r_[s + g * us, zt(us) - dv / 2], np.r_[s + g * ue, zt(ue) - dv / 2])
        ridges = [x for x in lines_out if x[0] == "ridge"]
        ridge = (_key(ridges[0][1][:2]), _key(ridges[0][2][:2])) if ridges and kinds_out == {"ridge"} else None
        out.append(_piece(kind, body, axis, b, d, cut=(round(ks, 2), round(ke, 2)), ridge=ridge,
                          heel=None if heel is None else float(heel), gable_wall=named == "gable wall rafter",
                          frame=(s, g, profile, skew, z_eave, tan, d)))
    return out


def _ties(out, ridge_ends, ties, b, d, tan, height, depths, shape) -> None:
    """Between each pair of common rafters across a ridge: a ceiling joist on the top of the walls, from the heel of
    one to the heel of the other, its ends cut to the slope; or a collar tie a third of the way down from the top.
    Beside the rafters, nailed to them."""
    for key, pair in ridge_ends.items():
        if len(pair) != 2:
            continue
        (sa, ga, za, ha), (sb, gb, zb, hb) = pair
        if np.dot(ga, gb) > -0.999:
            continue
        span = float(np.dot(sb - sa, ga))                      # from eaves to eaves
        across = _left(ga)
        origin = sa + across * b                               # beside the rafter
        if ties == "ceiling joists":
            if ha is None or hb is None:
                continue
            u0, u1 = ha, span - hb
            dj = _depth_for(u1 - u0, depths)

            def ztop(u):
                return min(za + u * tan, zb + (span - u) * tan)
            top = height + dj
            profile = [(u0, height), (u1, height)]
            if ztop(u1) < top:
                profile += [(u1, ztop(u1)), (span - (top - zb) / tan, top)]
            else:
                profile.append((u1, top))
            if ztop(u0) < top:
                profile += [((top - za) / tan, top), (u0, ztop(u0))]
            else:
                profile.append((u0, top))
            if len(profile) < 3 or u1 - u0 < SHORTEST:
                continue
            body = prism(origin, ga, profile, b, None)
            axis = (np.r_[origin + ga * u0, height + dj / 2], np.r_[origin + ga * u1, height + dj / 2])
            out.pieces.append(_piece("ceiling joist", body, axis, b, dj, cut=()))
            out.axes.append(("ceiling joist", *axis))
        else:
            dc = depths[0]
            ridge_top = za + span / 2 * tan
            ridge_low = ridge_top - b / 2 * tan - out.deeper * 1.0 - 0.02
            zc = min(ridge_top - (ridge_top - height) / 3, ridge_low)
            if zc - dc < height + 0.3:
                continue
            ua_t, ua_b = (zc - za) / tan, (zc - dc - za) / tan
            ub_t, ub_b = span - (zc - zb) / tan, span - (zc - dc - zb) / tan
            profile = [(ua_b, zc - dc), (ub_b, zc - dc), (ub_t, zc), (ua_t, zc)]
            body = prism(origin, ga, profile, b, None)
            axis = (np.r_[origin + ga * ua_b, zc - dc / 2], np.r_[origin + ga * ub_b, zc - dc / 2])
            out.pieces.append(_piece("collar tie", body, axis, b, dc, cut=()))
            out.axes.append(("collar tie", *axis))


def _gable_walls(p, pitch, under, overhang, height) -> list:
    """The gable walls, on the line of the walls: from their top up to the underside of the rafters."""
    low = roof.build(p, pitch, under, overhang, True)
    if under < height + 0.005:
        return list(low.gables)
    out = []
    for side, poly in low.gables:
        n = len(poly)
        start = next((k for k in range(n) if abs(poly[k, 2] - under) < 1e-6 and
                      abs(poly[(k + 1) % n, 2] - under) < 1e-6), None)
        if start is None:
            continue
        ring = []
        for k in range(n):
            q = poly[(start + 1 + k) % n]
            ring.append(q)
        # ring starts at the second base corner and ends at the first: go down to the top of the wall at both
        base = [np.r_[ring[-1][:2], height]]
        ring = [np.r_[ring[0][:2], height]] + ring + base
        out.append((side, np.array(ring)))
    return out


def _lowest(body, q) -> float | None:
    """Where a vertical line at q first meets a body, from below."""
    points, faces = body
    best = None
    for f in faces:
        a, b, c = points[f[0]], points[f[1]], points[f[2]]
        d = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
        if abs(d) < 1e-14:
            continue
        l1 = ((b[0] - q[0]) * (c[1] - q[1]) - (c[0] - q[0]) * (b[1] - q[1])) / d
        l2 = ((c[0] - q[0]) * (a[1] - q[1]) - (a[0] - q[0]) * (c[1] - q[1])) / d
        l3 = 1 - l1 - l2
        if min(l1, l2, l3) < -1e-9:
            continue
        z = l1 * a[2] + l2 * b[2] + l3 * c[2]
        if best is None or z < best:
            best = z
    return best


def _clear_gables(out, p, wall_depth) -> None:
    """No ceiling joist or collar tie on a gable wall: its studs are there."""
    n = len(p)
    sides = [(p[i], p[(i + 1) % n]) for i in roof.gable_sides(p)]
    keep = []
    for piece in out.pieces:
        if piece[0] in ("ceiling joist", "collar tie"):
            q = piece[6]["body"][0][:, :2]
            if any(_segment_distance_all(q, a, c) < wall_depth / 2 - 1e-4 for a, c in sides):
                continue
        keep.append(piece)
    out.pieces = keep
    out.axes = [(x[0], *x[6]["axis"]) for x in keep]


def _segment_distance_all(points, a, c) -> float:
    """The least distance from a body's footprint (its points, and its middle) to a segment."""
    pts = list(points) + [points.mean(0)]
    return min(_segment_distance(x, a, c) for x in pts)


def _gable_studs(out, p, b, wall_depth, spacing, height, dv) -> None:
    """The studs of each gable, on the top of its wall, every spacing, up to the underside of the rafter over it, their
    tops cut to the slope."""
    n = len(p)
    shape = out.shape
    tops = [(a, c) for kind, a, c in shape.lines if kind in ("ridge", "hip")]
    for i in roof.gable_sides(p):
        a, c = p[i], p[(i + 1) % n]
        along = c - a
        length = float(np.linalg.norm(along))
        along /= length

        def under(s):
            h = height_at(shape, a + along * s)
            return None if h is None else h - dv
        peaks = []
        for ta, tc in tops:
            q = np.asarray(ta, float)[:2]
            r = np.asarray(tc, float)[:2]
            denom = _cross(along, r - q)
            if abs(denom) < 1e-12:
                continue
            s = _cross(q - a, r - q) / denom
            k = _cross(q - a, along) / denom
            if 0 <= s <= length and -1e-9 <= k <= 1 + 1e-9:
                peaks.append(s)
        inward = _left(along)
        roof_pieces = [x for x in out.pieces if x[0] != "gable stud"]
        boxes = [(x[6]["body"][0].min(0), x[6]["body"][0].max(0)) for x in roof_pieces]

        def top(x):
            """The underside of what is over the stud at x along the wall: the rafter over it, or lower down a
            ridge, a hip or a rafter that passes over it."""
            z = under(x)
            if z is None:
                return None
            for w in np.linspace(-wall_depth / 2, wall_depth / 2, 7):
                q = a + along * x + inward * w
                for piece, (lo, hi) in zip(roof_pieces, boxes):
                    if lo[0] <= q[0] <= hi[0] and lo[1] <= q[1] <= hi[1] and lo[2] < z:
                        hit = _lowest(piece[6]["body"], q)
                        if hit is not None and hit < z:
                            z = hit
            return z
        k = 1
        while k * spacing < length - b / 2:
            s = k * spacing
            k += 1
            if s < b / 2:
                continue
            ends = [s - b / 2, s + b / 2]
            xs = sorted(set([ends[0], ends[1]] + [pk for pk in peaks if ends[0] < pk < ends[1]] +
                            list(np.linspace(ends[0], ends[1], 19))))
            zs = [top(x) for x in xs]
            if None in zs or min(zs) - height < 0.1:
                continue
            # under a piece that passes over it, stepped (each stretch as low as its lower end) and a millimetre
            # clear; under the rafter alone, along its slope
            stepped = []
            for k_, (x, z) in enumerate(zip(xs, zs)):
                if k_ == len(xs) - 1:
                    stepped.append((x, z if abs(z - under(x)) < 1e-6 else z - 0.001))
                    break
                x1, z1 = xs[k_ + 1], zs[k_ + 1]
                if abs(z - under(x)) < 1e-6 and abs(z1 - under(x1)) < 1e-6:
                    stepped.append((x, z))
                else:
                    m_ = min(z, z1) - 0.001
                    stepped += [(x, m_ if not stepped or stepped[-1][0] < x - 1e-9 else min(m_, stepped[-1][1])),
                                (x1 - 1e-7, m_)]
            xs, zs = [q[0] for q in stepped], [q[1] for q in stepped]
            upper = []
            for x, z in zip(xs, zs):                   # without repeats, nor points in line
                if upper and x - upper[-1][0] < 1e-6:
                    continue
                if len(upper) >= 2:
                    (x0, z0), (x1, z1) = upper[-2], upper[-1]
                    if abs((z1 - z0) * (x - x0) - (z - z0) * (x1 - x0)) < 1e-9:
                        upper[-1] = (x, z)
                        continue
                upper.append((x, z))
            profile = [(ends[0], height), (ends[1], height)] + list(reversed(upper))
            zs = [zs[0], zs[-1]]
            body = prism(a, along, profile, wall_depth, None)
            axis = (np.r_[a + along * s, height], np.r_[a + along * s, max(zs)])
            out.pieces.append(_piece("gable stud", body, axis, b, wall_depth, cut=(round(zs[1] - zs[0], 3),)))
            out.axes.append(("gable stud", *axis))
