"""Scaffold: the multidirectional (rosette) scaffold as a material of design, for fair pavilions, stages, stands,
grandstands, lookouts and temporary facades. It fills a volume, follows a plan or stands in front of a wall, with
the bays fitted to the lengths that exist, and gives its pieces to see, to give body to, or to count.

    a node     Scaffold (Fabrication): base (a body: its box; a curve: a plan, open or closed, with square corner
               modules; a surface: a wall; empty: a box of length × width × height), the ground (a terrain: each
               base reaches it), the separation, the height of a lift, the series of lengths (or lengths of one's
               own), the diagonals, the platforms (on which levels, on U horizontals where the series has them),
               the railings and toe boards on their free edges, the brackets (inner or outer side); what: pieces
               (in 3D), axes (lines, for a Pipe or the Bar analysis), rosettes, or only the verticals, the
               horizontals, the tubes (where no length fits, on curves), the diagonals, the bases, the platforms
               or the brackets; or its contour (its outer faces, to clad). To IFC, each piece its own element
               (members, plates), with its length and weight, inside an assembly.
    a panel    Scaffold: pieces: the list of pieces of the chosen Scaffold, with their weight, to CSV.
    an action  Scaffold: open an example (a fair pavilion).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

from tensela.data import Data, ShapeError
from tensela.geometry import CURVE, POINT
from tensela.language import tr
from tensela.meshes import kind_mesh
from tensela.nodes import Input
from tensela.values import read_numbers

from . import bodies, layout, parts, system

SERIES = tuple(system.SERIES)
DIAGONALS = ("every other bay", "every bay", "zigzag", "none")
WHAT = ("pieces", "axes", "rosettes", "verticals", "horizontals", "tubes", "diagonals", "bases", "platforms",
        "brackets", "contour")
PLATFORMS = ("none", "top", "every level", "every other level")
RAILINGS = ("on free edges", "none")
BRACKETS = ("none", "inner side", "outer side")

#: The tubes of the system (48.3 mm), the base's screw (38 mm), a rosette and a base plate, all as plain prisms.
TUBE = 0.0483 / 2
SCREW = 0.038 / 2
ROSETTE = (0.124 / 2, 0.010)
PLATE = (0.15, 0.008)
#: The collar: from a little below its rosette to a little above it.
COLLAR = (0.20, 0.05)
#: A platform's thickness; a toe board's.
DECK = 0.04
BOARD = 0.03
#: Bays and lifts above these many make a scaffold too big to draw at once.
MOST_BAYS = 200


def _number(value) -> float:
    return float(np.asarray(getattr(value, "values", value), float).ravel()[0])


@dataclass
class Scaffold:
    """A scaffold: its members (kind, the length that names the piece, start, end), its rosettes, its feet."""
    members: list = field(default_factory=list)
    rosettes: list = field(default_factory=list)
    feet: list = field(default_factory=list)       # (x, y, ground, collar)
    slabs: list = field(default_factory=list)      # (kind, nominal, centre, along, across, sizes): platforms, boards
    posts: set = field(default_factory=set)
    top: float = 0.0
    faces: list = field(default_factory=list)      # the links on its outer faces (a, b, the cell behind), for its contour
    columns: object = None

    def of(self, *kinds):
        return [m for m in self.members if m[0] in kinds]


def _points(data) -> np.ndarray:
    points = np.asarray(getattr(data, "values", data), float)
    if points.ndim == 0 or points.shape[-1] != 3:
        raise ShapeError(tr("The base must be geometry (a box, a body, a curve…): its box is filled."))
    points = points.reshape(-1, 3)
    points = points[np.all(np.isfinite(points), axis=1)]
    if not len(points):
        raise ShapeError(tr("The base must be geometry (a box, a body, a curve…): its box is filled."))
    return points


def _elements(data) -> list[np.ndarray]:
    """Each curve of a base that may hold several (a list of plans)."""
    values = np.asarray(data.values, float)
    if not data.levels:
        return [_points(values)]
    flat = values.reshape(-1, *values.shape[len(data.levels):])
    mask = np.asarray(data.mask).reshape(-1) if getattr(data, "mask", None) is not None else np.ones(len(flat), bool)
    return [_points(v) for v, keep in zip(flat, mask) if keep]


def _nominal(length: float, horizontals) -> tuple[str, float]:
    """A horizontal of a length that exists (within 2 cm), or a tube with couplers, of its own length."""
    nearest = min(horizontals, key=lambda x: abs(x - length))
    if abs(nearest - length) <= 0.02:
        return "horizontal", nearest
    return "tube", round(length, 2)


def build(base=None, length=5.0, width=2.5, height=4.5, level_height=2.0, series=SERIES[0], lengths=None,
          diagonals=DIAGONALS[0], separation=0.2, ground=None, platforms="none", railings=RAILINGS[0],
          brackets="none") -> Scaffold:
    """The scaffold: where its verticals stand (a box, a plan, a wall), its levels from the top down, and for each
    column, its base on the ground and the rosette it starts from."""
    if series not in system.SERIES:
        raise ShapeError(tr("The series can be: {options}.").format(options=", ".join(SERIES)))
    if diagonals not in DIAGONALS:
        raise ShapeError(tr("The diagonals can be: {options}.").format(options=", ".join(tr(d) for d in DIAGONALS)))
    for value, options, what in ((platforms, PLATFORMS, "platforms"), (railings, RAILINGS, "railings"),
                                 (brackets, BRACKETS, "brackets")):
        if value not in options:
            raise ShapeError(tr("«{input}» can be: {options}.").format(
                input=tr(what), options=", ".join(tr(o) for o in options)))
    table = system.SERIES[series]
    lift = _number(level_height)
    steps = lift / system.ROSETTE_STEP
    if lift <= 0 or abs(steps - round(steps)) > 1e-6:
        raise ShapeError(tr("The height of a lift must be a multiple of 0.5 m: the rosettes are every 0.5 m."))
    if isinstance(lengths, str):                       # written by hand in the field: «1,2; 2,5» · «1,2 2,5»
        lengths = read_numbers(lengths) or [0.0]
    own = None if lengths is None else np.asarray(getattr(lengths, "values", lengths), float).ravel()
    if own is not None and (not len(own) or not np.all(np.isfinite(own)) or np.any(own <= 0)):
        raise ShapeError(tr("The lengths must be numbers above 0: the horizontals that exist, in metres."))
    horizontals = tuple(float(x) for x in own) if own is not None else table["horizontals"]
    braced = diagonals != "none"
    by_table = own is None and abs(lift - system.DIAGONAL_LIFT) < 1e-9
    # Only bays that have their diagonal, where diagonals go (lengths of one's own: all are taken to have one).
    usable = tuple(x for x in horizontals if x in table["diagonals"]) if braced and by_table else horizontals
    decked = platforms != "none"
    if decked and own is None:                          # and, where platforms go, the bays that have one
        usable = tuple(x for x in usable if x in table["platforms"])
        # Across, the horizontals the platforms lie on: the U ones where the series has them.
        wide = tuple(x for x in horizontals if x in (table["u horizontals"] or table["platforms"]))
    else:
        wide = horizontals
    if not usable or not wide:
        raise ShapeError(tr("No bay of this series has all it needs: a diagonal and a platform."))
    shortest = min(usable)
    separation = _number(separation)

    kind = getattr(base, "kind", None)
    if base is not None and kind is not None and (kind.curve or kind.name == "rectangle"):
        # Along a plan: each curve, a row of verticals at the separation, and the rows beside it.
        floor = min(float(p[:, 2].min()) for p in _elements(base))
        top = floor + _number(height)
        across = system.fit(_number(width), wide)
        lay = layout.Layout()
        for points in _elements(base):
            closed = bool(kind.closed or kind.name == "rectangle")
            lay.add(layout.plan(points, closed, separation, across, usable))
        against = True
    elif base is not None and kind is not None and getattr(kind, "grid", None):
        # Along a wall: its foot, the scaffold in front of it, as high as the wall.
        foot, floor, top = layout.wall_foot(_points(base), kind.grid)
        across = system.fit(_number(width), wide)
        lay = layout.plan(foot, False, separation, across, usable)
        against = True
    else:
        if base is None:
            corner, size = np.zeros(3), np.array([_number(length), _number(width), _number(height)])
        else:
            points = _points(base)
            corner, size = points.min(0), np.ptp(points, axis=0)
        if size[0] < shortest * 0.5 or size[1] < shortest * 0.5:
            raise ShapeError(tr("The base is too small: it must be at least half the shortest horizontal ({length} m) "
                                "each way.").format(length=f"{shortest:g}"))
        along, across_box = system.fit(size[0], usable), system.fit(size[1], wide if decked else usable)
        if max(len(along), len(across_box)) > MOST_BAYS:
            raise ShapeError(tr("That is too many bays to draw at once: a smaller base, or longer horizontals."))
        xs = corner[0] + (size[0] - sum(along)) / 2 + np.concatenate([[0.0], np.cumsum(along)])
        ys = corner[1] + (size[1] - sum(across_box)) / 2 + np.concatenate([[0.0], np.cumsum(across_box)])
        lay = layout.grid(xs, ys)
        floor, top = float(corner[2]), float(corner[2] + size[2])
        against = False
    if len(lay.columns) > MOST_BAYS * 50:
        raise ShapeError(tr("That is too many bays to draw at once: a smaller base, or longer horizontals."))

    columns = np.asarray(lay.columns, float)
    feet = np.full(len(columns), floor)
    if ground is not None:
        try:
            terrain = layout.Ground.of(ground)
        except ValueError:
            raise ShapeError(tr("The ground must be a surface or a mesh: the terrain the bases stand on.")) from None
        under = terrain.height(columns)
        feet = np.where(np.isfinite(under), under, feet)
    highest = float(feet.max())
    if top - highest < system.COLLAR_LOW + system.ROSETTE_STEP - 1e-9:
        raise ShapeError(tr("The base is too low: a scaffold needs at least {height} m, its base and one level.")
                         .format(height=f"{system.COLLAR_LOW + system.ROSETTE_STEP:g}"))
    # The levels: full lifts from the top down to the highest ground; lower ground, more lifts further down.
    _, heights = system.levels(top - highest, lift)
    levels = [highest + h for h in heights]
    z = levels[1] - lift if len(levels) > 1 and abs(levels[1] - levels[0] - lift) > 1e-6 else levels[0] - lift
    while z >= feet.min() + system.COLLAR_LOW - 1e-9:
        levels.append(z)
        z -= lift
    levels = sorted(set(round(v, 6) for v in levels))
    # Each column starts at the rosette over its own ground that its base reaches.
    step = system.ROSETTE_STEP
    starts = top - step * np.floor((top - feet - system.COLLAR_LOW) / step + 1e-9)

    decks = _decks(lay, columns, starts, levels, feet, platforms, horizontals, table, own is None)
    if brackets == "inner side" and against and separation < min(table["brackets"]) + 0.05:
        raise ShapeError(tr("The brackets on the inner side do not fit: the separation must be more than {length} m.")
                         .format(length=f"{min(table['brackets']) + 0.05:g}"))
    railed = railings != "none"
    # Railings over the top platforms: their verticals go up 1 m more.
    over = {i for _, h, cell in decks if railed and abs(h - top) < 1e-6 for i in cell[:4]}

    out = Scaffold()
    for i, ((x, y), g, start) in enumerate(zip(columns, feet, starts)):
        out.feet.append((x, y, g, start))
        high = top + (system.RAILINGS[-1] if i in over else 0.0)
        try:
            pieces = system.stack(high - start, table["verticals"])
        except ValueError:
            raise ShapeError(tr("The verticals of this series cannot reach that height.")) from None
        zz = start
        for piece in pieces:
            out.members.append(("vertical", piece, (x, y, zz), (x, y, zz + piece)))
            zz += piece
        for k in range(int(round((high - start) / step)) + 1):
            out.rosettes.append((x, y, start + k * step))
    ledger = {}                                         # (a, b, height) → the member there
    for a, b, index, face in lay.links:
        pa, pb = columns[a], columns[b]
        kind_, nominal = _nominal(float(np.linalg.norm(pb - pa)), horizontals)
        low = max(starts[a], starts[b])
        heights_here = sorted({low} | {v for v in levels if v >= low - 1e-6})
        for h in heights_here:
            ledger[(min(a, b), max(a, b), round(h, 6))] = len(out.members)
            out.members.append((kind_, nominal, (*pa, h), (*pb, h)))
        if not (braced and face and kind_ == "horizontal"):
            continue
        if by_table and nominal not in table["diagonals"]:
            continue
        if diagonals == "every other bay" and index % 2:
            continue
        for k, h in enumerate(heights_here):
            if not any(abs(h + lift - w) < 1e-6 for w in levels):
                continue                                # a shorter lift: no diagonal is made for it
            rising = (index + k) % 2 == 0 if diagonals == "zigzag" else round((top - h) / lift) % 2 == 1
            p0, p1 = (pa, pb) if rising else (pb, pa)
            piece = table["diagonals"][nominal] if by_table else round(float(np.hypot(nominal, lift)), 2)
            out.members.append(("diagonal", piece, (*p0, h), (*p1, h + lift)))
    if decks:
        _platforms(out, decks, columns, ledger, levels, table, horizontals, railed, brackets,
                   against and separation <= 0.30 + 1e-9)
    out.top = top + (system.RAILINGS[-1] if over else 0.0)
    inside = {}                                         # each link, the middle of a cell it bounds
    for cell in lay.cells:
        middle = columns[list(cell[:4])].mean(axis=0)
        for p, q in zip(cell[:4], cell[1:4] + cell[:1]):
            inside.setdefault((min(p, q), max(p, q)), middle)
    out.faces = [(a, b, inside.get((min(a, b), max(a, b)))) for a, b, _, face in lay.links if face]
    out.columns = columns
    return out


def _decks(lay, columns, starts, levels, feet, platforms, horizontals, table, by_table) -> list:
    """The cells with platforms: (platform length, height, cell), on the levels asked for, where every column of the
    cell reaches and its sides along are horizontals that exist (the shorter side, on a curve) with a platform."""
    if platforms == "none" or not lay.cells:
        return []
    levels = sorted(levels)
    top = levels[-1]
    lowest = float(np.max(feet)) + 1.0                  # anything lower is the foot of the scaffold, not a floor
    if platforms == "top":
        chosen = [top]
    elif platforms == "every level":
        chosen = [h for h in levels if h >= lowest - 1e-6]
    else:                                               # every other level, from the top down
        chosen = [h for k, h in enumerate(reversed(levels)) if k % 2 == 0 and h >= lowest - 1e-6]
    out = []
    for cell in lay.cells:
        a, b, c, d = cell[:4]
        sides = [float(np.linalg.norm(columns[b] - columns[a])), float(np.linalg.norm(columns[c] - columns[d]))]
        kind_, nominal = _nominal(min(sides), horizontals)
        if kind_ != "horizontal" or (by_table and nominal not in table["platforms"]):
            continue
        reach = max(starts[i] for i in (a, b, c, d))
        out += [(nominal, h, cell) for h in chosen if h >= reach - 1e-6]
    return out


def _platforms(out, decks, columns, ledger, levels, table, horizontals, railed, brackets, against) -> None:
    """The platforms in their cells, the U horizontals they hang on, the brackets with theirs, and the railings and
    toe boards on every edge left free."""
    plank = table["platform width"]
    at = lambda i, h: np.array([*columns[i], h])
    edges = {}                                          # (a, b, height) → how many platforms share it
    outward = {}                                        # (column, height) → out of the inner or outer side
    bracketed = {}                                      # (a, b, height) → (side, out)
    for nominal, h, (a, b, c, d, side_ab, side_cd) in decks:
        pa, pb, pc, pd = at(a, h), at(b, h), at(c, h), at(d, h)
        u = (pb - pa) + (pc - pd)
        u /= np.linalg.norm(u)
        m1, m2 = (pa + pb) / 2, (pd + pc) / 2
        v = (m2 - m1) - u * ((m2 - m1) @ u)
        wide = float(np.linalg.norm(v))
        v /= max(wide, 1e-12)
        centre = m1 + u * (((pa + pb + pc + pd) / 4 - m1) @ u)
        n = system.planks(wide, plank)
        for k in range(n):
            where = centre + v * (wide / 2 + (k - (n - 1) / 2) * plank) + [0.0, 0.0, TUBE + DECK / 2]
            out.slabs.append(("platform", nominal, where, u, v, (nominal - 2 * TUBE, plank - 0.01, DECK)))
        for p, q in ((b, c), (d, a)):                   # the horizontals they lie on
            key = (min(p, q), max(p, q), round(h, 6))
            m = ledger.get(key)
            if m is not None and table["u horizontals"] and out.members[m][1] in table["u horizontals"]:
                out.members[m] = ("u horizontal", *out.members[m][1:])
        for p, q, side, other in ((a, b, side_ab, m2), (d, c, side_cd, m1)):
            key = (min(p, q), max(p, q), round(h, 6))
            if side and brackets.startswith(side):
                normal = (at(p, h) + at(q, h)) / 2 - other
                normal[2] = 0.0
                normal /= np.linalg.norm(normal)
                bracketed[key] = (side, normal, p, q)
                for i in (p, q):
                    outward[(i, round(h, 6))] = outward.get((i, round(h, 6)), 0.0) + normal
        for p, q in ((a, b), (b, c), (c, d), (d, a)):
            key = (min(p, q), max(p, q), round(h, 6))
            edges[key] = edges.get(key, 0) + 1
        for side, p, q in ((side_ab, a, b), (side_cd, d, c)):
            if side == "inner" and against:
                edges[(min(p, q), max(p, q), round(h, 6))] = 2     # against the wall: no railing there
    # The brackets, one at each column of a side with platforms, out of it.
    length_of = {"inner side": min(table["brackets"]), "outer side": table["brackets"][1 if len(table["brackets"]) > 1 else 0]}
    tips = {}
    for (i, h), normal in outward.items():
        normal = normal / np.linalg.norm(normal)
        size = length_of[brackets]
        start = at(i, h)
        tips[(i, h)] = start + normal * size
        out.members.append(("bracket", size, tuple(start), tuple(tips[(i, h)])))
    for (p0, q0, h), (side, normal, p, q) in bracketed.items():
        edges[(p0, q0, h)] = 2                          # the platform goes on over the brackets
        tp, tq = tips[(p, h)], tips[(q, h)]
        kind_, nominal = _nominal(float(np.linalg.norm(tq - tp)), horizontals)
        span = float(np.linalg.norm(at(q, h) - at(p, h)))
        along = (at(q, h) - at(p, h)) / span
        size = length_of[brackets]
        n = system.planks(size, plank)
        if kind_ == "horizontal" and nominal in table["platforms"]:
            for k in range(n):
                where = ((at(p, h) + at(q, h)) / 2 + normal * (TUBE + 0.01 + plank * (k + 0.5))
                         + [0.0, 0.0, TUBE + DECK / 2])
                out.slabs.append(("platform", nominal, where, along, normal, (nominal - 2 * TUBE, plank - 0.01, DECK)))
        if side == "outer" and railed:                  # posts on the brackets' ends, and the railing between them
            for t in (tp, tq):
                post = (round(t[0], 6), round(t[1], 6), h)
                if post not in out.posts:
                    out.posts.add(post)
                    out.members.append(("vertical", system.RAILINGS[-1], tuple(t), tuple(t + [0, 0, system.RAILINGS[-1]])))
            _railing(out, tp, tq, h, kind_, nominal, -normal)
    if railed and brackets == "outer side":            # and across each end of a run of brackets
        ends = {}
        for (_, _, h), (_, normal, p, q) in bracketed.items():
            for i, j in ((p, q), (q, p)):
                ends.setdefault((i, h), []).append(j)
        for (i, h), others in ends.items():
            if len(others) != 1:
                continue
            start, tip = at(i, h), tips[(i, h)]
            towards = at(others[0], h) - start
            towards[2] = 0.0
            kind_, nominal = _nominal(float(np.linalg.norm(tip - start)), horizontals)
            _railing(out, start, tip, h, kind_, nominal, towards / np.linalg.norm(towards))
    if not railed:
        return
    # Railings and toe boards on every edge that only one platform has.
    for (p, q, h), count in edges.items():
        if count != 1:
            continue
        pa, pb = at(p, h), at(q, h)
        kind_, nominal = _nominal(float(np.linalg.norm(pb - pa)), horizontals)
        # Inwards: towards the platform this edge belongs to.
        inside = None
        for _, hh, cell in decks:
            if abs(hh - h) < 1e-9 and p in cell[:4] and q in cell[:4]:
                inside = np.mean([at(i, h) for i in cell[:4]], axis=0) - (pa + pb) / 2
                break
        inside[2] = 0.0
        _railing(out, pa, pb, h, kind_, nominal, inside / np.linalg.norm(inside), levels)


def _railing(out, pa, pb, h, kind_, nominal, inside, levels=()) -> None:
    """Two horizontals over a platform's free edge, and its toe board, just inside it."""
    for r in system.RAILINGS:
        if any(abs(h + r - w) < 1e-6 for w in levels):
            continue                                    # a level's horizontal is already there
        out.members.append((kind_, nominal, tuple(pa + [0, 0, r]), tuple(pb + [0, 0, r])))
    along = pb - pa
    span = float(np.linalg.norm(along))
    along /= span
    where = (pa + pb) / 2 + inside * (TUBE + BOARD / 2) + [0.0, 0.0, TUBE + DECK + system.TOE_BOARD / 2]
    out.slabs.append(("toe board", nominal, where, along, inside, (span - 2 * TUBE, BOARD, system.TOE_BOARD)))


def _bodies(scaffold: Scaffold, kinds) -> tuple[np.ndarray, np.ndarray]:
    parts = []
    lines = [m for m in scaffold.members if m[0] in kinds and m[0] not in ("u horizontal", "bracket")]
    if lines:
        parts.append(bodies.prisms([m[2] for m in lines], [m[3] for m in lines], TUBE, 6))
    u = [m for m in scaffold.members if m[0] == "u horizontal" and m[0] in kinds]
    if u:                                               # a U profile: square, a little bigger than a tube
        parts.append(bodies.prisms([m[2] for m in u], [m[3] for m in u], TUBE * 1.4, 4, np.pi / 4))
    if "vertical" in kinds and scaffold.rosettes:
        r = np.asarray(scaffold.rosettes, float)
        half = np.array([0.0, 0.0, ROSETTE[1] / 2])
        parts.append(bodies.prisms(r - half, r + half, ROSETTE[0], 8))
    bracket = [m for m in scaffold.members if m[0] == "bracket" and "bracket" in kinds]
    if bracket:                                         # its arm, and its strut from the rosette below
        start = np.array([m[2] for m in bracket], float)
        end = np.array([m[3] for m in bracket], float)
        parts.append(bodies.prisms(start, end, TUBE, 6))
        parts.append(bodies.prisms(start - [0, 0, system.ROSETTE_STEP], start + (end - start) * 0.85, TUBE * 0.8, 6))
    slabs = [m for m in scaffold.slabs if m[0] in kinds]
    if slabs:
        parts.append(bodies.boxes([m[2] for m in slabs], [m[3] for m in slabs], [m[4] for m in slabs],
                                  [m[5] for m in slabs]))
    if "base" in kinds and scaffold.feet:
        f = np.asarray(scaffold.feet, float)
        xy, ground, collar = f[:, :2], f[:, 2:3], f[:, 3:4]
        at = lambda z: np.hstack([xy, z])
        parts.append(bodies.prisms(at(ground), at(ground + PLATE[1]), PLATE[0] / np.sqrt(2), 4, np.pi / 4))
        parts.append(bodies.prisms(at(ground), at(collar - COLLAR[0] + 0.05), SCREW, 6))
        parts.append(bodies.prisms(at(collar - COLLAR[0]), at(collar + COLLAR[1]), TUBE, 6))
        half = np.array([0.0, 0.0, ROSETTE[1] / 2])
        parts.append(bodies.prisms(at(collar) - half, at(collar) + half, ROSETTE[0], 8))
    return bodies.join(*parts)


#: The pieces each «what» shows.
PIECES = {"pieces": ("vertical", "horizontal", "u horizontal", "tube", "diagonal", "base", "bracket", "platform",
                     "toe board"),
          "verticals": ("vertical",), "horizontals": ("horizontal", "u horizontal"), "tubes": ("tube",),
          "diagonals": ("diagonal",), "bases": ("base",), "platforms": ("platform", "toe board"),
          "brackets": ("bracket",)}
#: What each piece is in IFC: the tubes and brackets, members; the platforms and toe boards, plates; a base, generic.
IFC_CLASS = {"vertical": "member", "horizontal": "member", "u horizontal": "member", "tube": "member",
             "diagonal": "member", "bracket": "member", "platform": "plate", "toe board": "plate",
             "adjustable base": "proxy", "collar": "proxy"}


def _for_ifc(*fields) -> tuple:
    """A piece for IFC: (class, name, points, faces, properties, tag, material). A Tensela older than 1.1.3 takes only
    the first five (without a type, a number or a material for each piece), so it gets only those."""
    from tensela.connectors import ifc
    return fields if hasattr(ifc, "MATERIAL_CATEGORY") else fields[:5]


#: What each piece is made of, as the catalogues of both series say: the tubes, the bases and the platforms (of sheet)
#: of steel. The toe boards, a «board» without saying of what, without a material.
MATERIAL = {kind: "steel" for kind in IFC_CLASS if kind != "toe board"}


def _ifc_parts(scaffold: Scaffold, kinds, table) -> list[tuple]:
    """Each piece on its own, for IFC: (its class, its name, its points, its faces as polygons, its properties). The
    pieces of one shape are made all at once and then cut apart, so thousands of them still take little time."""
    out = []

    def add(kind, length, points, faces):
        extra = [("Piece", "IFCLABEL", kind)]
        name = kind
        if length is not None:
            extra.append(("Length", "IFCPOSITIVELENGTHMEASURE", round(float(length), 3)))
            name = f"{kind} {float(length):.2f}"
        kg = parts.weight(kind, length, table)
        if kg is not None:
            extra.append(("Weight", "IFCMASSMEASURE", float(kg)))
        out.append(_for_ifc(IFC_CLASS[kind], name, points, faces, extra, None, MATERIAL.get(kind)))

    def apart(starts, ends, radius, sides, turn=0.0):
        """Prisms, one (points, polygons) per segment."""
        points, _ = bodies.prisms(starts, ends, radius, sides, turn)
        return [points[i * 2 * sides:(i + 1) * 2 * sides] for i in range(len(points) // (2 * sides))]

    def together(*shapes):
        points, faces, offset = [], [], 0
        for p, polygons in shapes:
            points.append(p)
            faces += [[i + offset for i in face] for face in polygons]
            offset += len(p)
        return np.concatenate(points), faces

    six, four, eight = bodies.prism_polygons(6), bodies.prism_polygons(4), bodies.prism_polygons(8)
    members = [m for m in scaffold.members if m[0] in kinds]
    rosettes = np.asarray(scaffold.rosettes, float).reshape(-1, 3)
    half = np.array([0.0, 0.0, ROSETTE[1] / 2])
    for shape in ("tube", "u", "bracket"):
        mine = [m for m in members if (m[0] == "u horizontal") == (shape == "u") and (m[0] == "bracket") == (
            shape == "bracket")]
        if not mine:
            continue
        a = np.array([m[2] for m in mine], float)
        b = np.array([m[3] for m in mine], float)
        if shape == "u":
            for m, p in zip(mine, apart(a, b, TUBE * 1.4, 4, np.pi / 4)):
                add(m[0], m[1], p, four)
            continue
        tubes = apart(a, b, TUBE, 6)
        if shape == "bracket":                              # its arm, and its strut from the rosette below
            struts = apart(a - [0, 0, system.ROSETTE_STEP], a + (b - a) * 0.85, TUBE * 0.8, 6)
            for m, p, q in zip(mine, tubes, struts):
                add(m[0], m[1], *together((p, six), (q, six)))
            continue
        for m, p, start, end in zip(mine, tubes, a, b):
            if m[0] == "vertical" and len(rosettes):        # with its rosettes
                low, high = min(start[2], end[2]), max(start[2], end[2])
                on = rosettes[(np.hypot(*(rosettes[:, :2] - start[:2]).T) < 1e-6) & (rosettes[:, 2] >= low - 1e-6)
                              & (rosettes[:, 2] < high - 1e-6)]
                rings = apart(on - half, on + half, ROSETTE[0], 8)
                add(m[0], m[1], *together((p, six), *((r, eight) for r in rings)))
            else:
                add(m[0], m[1], p, six)
    slabs = [m for m in scaffold.slabs if m[0] in kinds]
    if slabs:
        points, _ = bodies.boxes([m[2] for m in slabs], [m[3] for m in slabs], [m[4] for m in slabs],
                                 [m[5] for m in slabs])
        for i, m in enumerate(slabs):
            add(m[0], m[1], points[i * 8:(i + 1) * 8], BOX)
    if "base" in kinds and scaffold.feet:
        f = np.asarray(scaffold.feet, float)
        xy, ground, collar = f[:, :2], f[:, 2:3], f[:, 3:4]
        at = lambda z: np.hstack([xy, z])
        plates = apart(at(ground), at(ground + PLATE[1]), PLATE[0] / np.sqrt(2), 4, np.pi / 4)
        screws = apart(at(ground), at(collar - COLLAR[0] + 0.05), SCREW, 6)
        sleeves = apart(at(collar - COLLAR[0]), at(collar + COLLAR[1]), TUBE, 6)
        rings = apart(at(collar) - half, at(collar) + half, ROSETTE[0], 8)
        for p, q, r, t in zip(plates, screws, sleeves, rings):
            add("adjustable base", None, *together((p, four), (q, six)))
            add("collar", None, *together((r, six), (t, eight)))
    return out


BOX = bodies.BOX_POLYGONS


def _contour(scaffold: Scaffold) -> tuple[np.ndarray, np.ndarray]:
    """Its outer faces, from each base's ground to the top (and its railings): to clad with a canvas, or to measure."""
    ground = {i: f[2] for i, f in enumerate(scaffold.feet)}
    points, faces = [], []
    for a, b, middle in scaffold.faces:
        (xa, ya), (xb, yb) = scaffold.columns[a], scaffold.columns[b]
        # Every face looking out of the scaffold, away from the cell behind it, so all are lit alike.
        if middle is not None and (xb - xa) * (middle[1] - ya) - (yb - ya) * (middle[0] - xa) < 0:
            a, b, (xa, ya), (xb, yb) = b, a, (xb, yb), (xa, ya)
        k = len(points)
        points += [(xa, ya, ground[a]), (xb, yb, ground[b]), (xb, yb, scaffold.top), (xa, ya, scaffold.top)]
        faces += [(k, k + 1, k + 2), (k, k + 2, k + 3)]
    return np.asarray(points, float).reshape(-1, 3), np.asarray(faces, np.int64).reshape(-1, 3)


def scaffold(base, ground, length, width, height, separation, level_height, series, lengths, diagonals, platforms,
             railings, brackets, what, name=None) -> Data:
    """The node."""
    if what not in WHAT:
        raise ShapeError(tr("«what» can be: {options}.").format(options=", ".join(tr(q) for q in WHAT)))
    s = build(base, length, width, height, level_height, series, lengths, diagonals, separation, ground, platforms,
              railings, brackets)
    data = _output(s, what, name)
    data.parts = parts.rows(s, system.SERIES[series])     # for its panel: the list of pieces
    if what in PIECES:                                     # to IFC, each piece its own element
        data.ifc_parts = _ifc_parts(s, PIECES[what], system.SERIES[series])
    return data


def _output(s: Scaffold, what: str, name) -> Data:
    if what == "rosettes":
        return Data(np.asarray(s.rosettes, float), ("rosette",), name, kind=POINT)
    if what == "axes":
        members = s.of("vertical", "horizontal", "u horizontal", "tube", "diagonal", "bracket")
        return Data(np.array([[m[2], m[3]] for m in members], float), ("member",), name, kind=CURVE)
    if what == "contour":
        points, faces = _contour(s)
        return Data(points, (), name, kind=kind_mesh(faces, topology=False))
    kinds = PIECES[what]
    points, faces = _bodies(s, kinds)
    if not len(faces):
        if what in ("platforms", "brackets"):
            raise ShapeError(tr("This scaffold has none of those: no platforms (choose on which levels), or no "
                                "brackets (they go with the platforms)."))
        raise ShapeError(tr("This scaffold has none of those: no tubes (every bay is a length that exists), or no "
                            "diagonals (no bay here has one in this series)."))
    return Data(points, (), name, kind=kind_mesh(faces, topology=False))


def open_example(window) -> None:
    """Extensions → Scaffold: open an example: a new project (unnamed: saving it asks where)."""
    window.open_(Path(__file__).with_name("example.tela"), as_new=True)


#: Its panel, once built (the first time it is opened).
_PANEL = None


def _panel(window):
    global _PANEL
    from .panel import PartsPanel
    _PANEL = PartsPanel(window)
    return _PANEL


def _chosen(window, name=None) -> None:
    if _PANEL is not None:
        _PANEL.follow(name)


def _refresh(window, *_) -> None:
    if _PANEL is not None:
        _PANEL.refresh()


def register(tensela):
    tensela.icon("scaffold", "scaffold/scaffold.svg")
    tensela.panel("Scaffold: pieces", _panel, "The list of pieces of a Scaffold: how many of each, and their weight")
    tensela.action("Scaffold: open an example", open_example,
                   "A fair pavilion: a cube of scaffold with a platform on top and a canvas on two faces",
                   icon="scaffold")
    tensela.on("selected", _chosen)
    for event in ("computed", "project"):
        tensela.on(event, _refresh)
    tensela.node(
        "Scaffold", "Fabrication",
        (Input("base", None,
               help="what the scaffold goes on · empty: a box of the length, width and height below, on the ground · "
                    "a Box or a body: its box is filled · a curve: a plan, open or closed (a Rectangle, the outline of "
                    "a building: the scaffold goes round it), followed at the separation, its bays as chords · a "
                    "surface: a wall, the scaffold in front of the side it faces, as high as the wall"),
         Input("ground", None,
               help="empty: flat, at the foot of the base · a surface or a mesh: the terrain · each base reaches "
                    "its own ground, and each vertical starts at the rosette its base can reach"),
         Input("length", 5.0, single=True, help="along x, in metres",
               visible_if=lambda e: e.get("base") is None),
         Input("width", 2.5, single=True,
               help="across, in metres: of the box, or of the scaffold beside a plan or a wall (each bay across, "
                    "a horizontal that exists)"),
         Input("height", 4.5, single=True,
               help="of the top level over the ground, in metres (on a box or a wall, theirs is taken)"),
         Input("separation", 0.2, single=True,
               help="from the plan or the wall to the first row of verticals, in metres · on an open curve the "
                    "scaffold goes to its left (Flip curve puts it on the other side)",
               visible_if=lambda e: e.get("base") is not None),
         Input("level_height", 2.0, single=True,
               help="between two levels, a multiple of 0.5 (the rosettes are every 0.5 m) · 2.0 is the usual one, "
                    "and the one the diagonals are made for · below the full lifts, if the base cannot reach, a "
                    "shorter one"),
         Input("series", SERIES[0], single=True, options=SERIES,
               help="the lengths that exist · 0.75–2.50: horizontals of 0.75, 1.10, 1.20, 1.50, 1.80, 1.95 and 2.50, "
                    "verticals up to 3.0 · 0.73–3.07: horizontals of 0.73, 1.09, 1.57, 2.07, 2.57 and 3.07, verticals "
                    "up to 4.0 · each bay takes the lengths that fill the base best"),
         Input("lengths", None,
               help="empty: those of the series · a list of numbers: the horizontals your supplier has, in metres "
                    "(each one is taken to have its diagonal)"),
         Input("diagonals", DIAGONALS[0], single=True, options=DIAGONALS,
               help="on the four outer faces, in each full lift: every other bay, every bay, or every bay in "
                    "zigzag · where they go, only the bays that have a diagonal in the series are used"),
         Input("platforms", "none", single=True, options=PLATFORMS,
               help="on which levels: none, the top one, every level or every other level (from the top down; not "
                    "the foot) · they go in the bays that have a platform in the series, side by side across (3 of "
                    "0.30 in 1.20), and where the series has them, on U horizontals (0.73 and 1.09 wide) · with "
                    "platforms, only those bays are used"),
         Input("railings", RAILINGS[0], single=True, options=RAILINGS,
               help="on free edges: two horizontals, at 0.5 and 1.0 m over the platform, and a toe board, on every "
                    "edge no other platform goes on from (not against the plan or the wall, if it is 0.30 m away or "
                    "less) · over the top platforms the verticals go up 1 m more",
               visible_if=lambda e: e.get("platforms", "none") != "none"),
         Input("brackets", "none", single=True, options=BRACKETS,
               help="on the levels with platforms, a bracket at each column of one side, with its platform: the inner "
                    "side (towards the plan or the wall, 0.39 m, to close the gap) or the outer one (0.73 m, with its "
                    "posts and railing) · on a box, its first and last sides along x",
               visible_if=lambda e: e.get("platforms", "none") != "none"),
         Input("what", "pieces", single=True, options=WHAT,
               help="pieces: all of them, in 3D · axes: the lines of the verticals, horizontals and diagonals, for a "
                    "Pipe or the Bar analysis (an idea of how it works, not the calculation of its maker) · rosettes: their points · verticals, horizontals, tubes (with couplers, "
                    "where no length fits), diagonals, bases, platforms (with their toe boards), brackets: only "
                    "those, to give each its own colour · contour: its outer faces, from the ground to the top, to "
                    "clad with a canvas or to measure")),
        "scaffold", scaffold,
        "A multidirectional scaffold that fills a volume, follows a plan or stands in front of a wall: the bays fitted "
        "to the lengths that exist, the levels to the rosettes every 0.5 m, each base on its own ground. Where no "
        "length fits (the outer rows of a curve), a tube with couplers, of its own length. With platforms on the "
        "levels you choose, their railings and toe boards on the free edges, and brackets. Its list of pieces, with "
        "their weight, in its panel (Extensions → Scaffold → Panel: Scaffold: pieces). For fair pavilions, "
        "stages, stands, grandstands and temporary facades. To design and to count, not a calculation by any code: "
        "the safety of a scaffold is checked with the tables of its maker and by whoever builds it.",
        icon="scaffold")
