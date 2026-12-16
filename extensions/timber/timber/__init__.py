"""Timber: houses of timber as a material of design. Light timber frame walls on a plan, with their studs and plates,
their corners and tees, their openings, their blocking and their sheathing, split into workshop panels, in the
sections and lengths that are sold; to see, to give body to, to count and to put together.

    a node     Timber frame (Fabrication): base (a curve: the plan of the walls, open or closed, their axes on it;
               several curves: several walls, their corners and tees found where they meet; empty: a rectangle of
               length × width), inner walls, openings (points on the walls, with their width, height and sill), the
               height of the walls, the spacing of the studs, the length of the workshop panels, the series (or a
               section and lengths of one's own), the sheathing, the blocking; what: every piece (in 3D) or some of
               them, axes (lines, for the Bar analysis), contour, workshop panels (each one a body) or assembly
               drawings (each panel flat, in elevation, its pieces numbered, to export and take to the workshop).
    a node     Timber floor (Fabrication): base (the plan of the walls under it, a closed curve with its sides at
               right angles; empty: a rectangle), supports (lines across the joists, a wall or a beam under them),
               a hole for a stair, the height it sits at, the way of the joists, their spacing and depth, the
               subfloor and the bridging; what: every piece or some of them, axes, contour.
    a node     CLT panels (Fabrication): walls and a slab of cross-laminated timber on the same plan, their openings
               cut out, split into panels that can be carried; the slopes of a roof from the flat faces of a surface;
               what: every panel or some, joints, cutting outlines.
    a panel    Timber: pieces: the list of pieces of the chosen node, by mark, with what to buy and the m³, to CSV.
    actions    Timber: open the house (frame and CLT) and Timber: open the dwelling in modules.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

from tensela.data import Data, ShapeError
from tensela.geometry import CURVE
from tensela.language import tr
from tensela.meshes import kind_mesh
from tensela.nodes import Input
from tensela.strokes import text_strokes, text_width
from tensela.values import read_numbers

from . import bodies, clt, floor, frame, members, parts, system

SERIES = tuple(system.SERIES)
WHAT = ("every piece", "framing", "studs", "bottom and top plates", "around the openings", "blocking", "sheathing",
        "axes", "contour", "workshop panels", "assembly drawings")
#: Each kind of piece, in the order of their marks.
KINDS = ("stud", "king stud", "jack stud", "cripple stud", "bottom plate", "top plate", "cap plate", "header",
         "sill", "blocking", "sheet")
#: The kinds of piece each «what» shows.
PIECES = {"every piece": KINDS, "framing": KINDS[:-1],
          "studs": ("stud", "king stud", "jack stud", "cripple stud"),
          "bottom and top plates": ("bottom plate", "top plate", "cap plate"),
          "around the openings": ("king stud", "jack stud", "cripple stud", "header", "sill"),
          "blocking": ("blocking",), "sheathing": ("sheet",)}
FLOOR_WHAT = ("every piece", "framing", "joists", "rim joists", "around the hole", "bridging", "subfloor", "axes",
              "contour")
FLOOR_KINDS = ("joist", "tail joist", "trimmer", "header joist", "rim joist", "bridging", "sheet")
FLOOR_PIECES = {"every piece": FLOOR_KINDS, "framing": FLOOR_KINDS[:-1], "joists": ("joist", "tail joist", "trimmer"),
                "rim joists": ("rim joist",), "around the hole": ("trimmer", "header joist", "tail joist"),
                "bridging": ("bridging",), "subfloor": ("sheet",)}
DIRECTIONS = ("shortest span", "longest span")
SUBFLOOR = ("on top", "none")
BRIDGING = ("by the span", "none")
SHEATHING = ("outside", "none")
BLOCKING = ("at mid height", "none")
#: More pieces than these make a frame too big to draw at once.
MOST_PIECES = 30000


@dataclass
class Frame:
    """A timber frame: its walls and its pieces, each (kind, length, centre, along, across, sizes: along, across, up,
    and what it is: its mark, its panel, the sheet it is cut from)."""
    walls: list = field(default_factory=list)
    pieces: list = field(default_factory=list)
    axes: list = field(default_factory=list)       # (kind, start, end)
    panels: list = field(default_factory=list)     # (name, wall, from, to)
    drawn: list = field(default_factory=list)      # (wall, WallPieces)
    section: tuple = (0.045, 0.095)
    height: float = 2.44

    def of(self, *kinds):
        return [p for p in self.pieces if p[0] in kinds]


def _number(value) -> float:
    if isinstance(value, str):
        return _numbers(value)[0] if _numbers(value) else 0.0
    return float(np.asarray(getattr(value, "values", value), float).ravel()[0])


def _numbers(value) -> list[float]:
    """Numbers from a node, or written by hand in the field («0,05 0,15» · «3; 4»)."""
    if isinstance(value, str):
        numbers = read_numbers(value)
        if numbers is None:
            raise ShapeError(tr('“{text}” cannot be read as a number (for example: 0.4 · 120 cm · (0; −0.3; 0)).')
                             .format(text=value.strip()))
        return [float(x) for x in numbers]
    return [float(x) for x in np.asarray(getattr(value, "values", value), float).ravel()]


def _plans(base, length: float, width: float) -> tuple[list[np.ndarray], list[bool]]:
    """The polylines of the walls: those of the base, or a rectangle of length × width."""
    if base is None:
        if not (length > 0 and width > 0):
            raise ShapeError(tr("The length and the width must be greater than 0."))
        return [np.array([[0, 0, 0], [length, 0, 0], [length, width, 0], [0, width, 0]], float)], [True]
    kind = getattr(base, "kind", None)
    outline = kind is not None and not kind.curve and kind.faces is not None and len(kind.faces) == 1
    if kind is None or not (kind.curve or outline):          # a curve, or a Rectangle or polygon: its outline
        raise ShapeError(tr("The base must be one or more curves: the plan of the walls, their axes on it."))
    values = np.asarray(base.values, float)
    levels = len(base.levels or ())
    flat = values.reshape(-1, *values.shape[levels:]) if levels else values[None]
    mask = np.asarray(base.mask).reshape(-1) if getattr(base, "mask", None) is not None else np.ones(len(flat), bool)
    curves = []
    for v, keep in zip(flat, mask):
        p = np.asarray(v, float).reshape(-1, 3)
        if outline:
            p = p[list(kind.faces[0])]
        p = p[np.all(np.isfinite(p), axis=1)]
        if keep and len(p) > 1:
            curves.append(p)
    if not curves:
        raise ShapeError(tr("The base must be one or more curves: the plan of the walls, their axes on it."))
    return curves, [bool(kind.closed) or outline] * len(curves)


def _openings(at, widths, heights, sills, walls, depth) -> dict[int, list]:
    """Each opening on the wall nearest its point, at its place along it."""
    if at is None:
        return {}
    if getattr(at, "kind", None) is None:
        raise ShapeError(tr("The openings must be points on the walls: where the middle of each one goes."))
    points = np.asarray(at.values, float).reshape(-1, 3)
    points = points[np.all(np.isfinite(points), axis=1)]
    widths, heights, sills = _numbers(widths), _numbers(heights), _numbers(sills)
    if not (widths and heights and sills):
        raise ShapeError(tr("The openings need their width, height and sill: numbers, one for all or one each."))
    out: dict[int, list] = {}
    for k, p in enumerate(points):
        best = None
        for i, w in enumerate(walls):
            u = float(np.clip(np.dot(p[:2] - w.a, w.d), 0.0, w.length))
            far = float(np.linalg.norm(p[:2] - (w.a + u * w.d)))
            if best is None or far < best[0] - 1e-9:
                best = (far, i, u)
        if best is None or best[0] > depth / 2 + 1.0:
            raise ShapeError(tr("An opening is more than a metre away from every wall: its point goes on a wall."))
        out.setdefault(best[1], []).append(members.Opening(best[2], widths[k % len(widths)],
                                                           heights[k % len(heights)], sills[k % len(sills)]))
    return out


def build(base=None, length=6.0, width=4.0, height=2.44, spacing=0.6, series=SERIES[0], section=None,
          lengths=None, inner=None, openings=None, opening_width=0.9, opening_height=2.0, sill=0.0, panel=2.4,
          sheathing="outside", sheet=None, blocking="at mid height") -> Frame:
    if series not in system.SERIES:
        raise ShapeError(tr("The series can be: {options}.").format(options=", ".join(tr(s) for s in SERIES)))
    if sheathing not in SHEATHING:
        raise ShapeError(tr("«sheathing» can be: {options}.").format(options=", ".join(tr(s) for s in SHEATHING)))
    if blocking not in BLOCKING:
        raise ShapeError(tr("«blocking» can be: {options}.").format(options=", ".join(tr(s) for s in BLOCKING)))
    table = system.SERIES[series]
    b, depth = table["section"] if section is None else (_numbers(section) + [0, 0])[:2]
    if not (0.01 <= b <= 0.3 and 0.03 <= depth <= 0.4):
        raise ShapeError(tr("The section must be two numbers in metres, its width along the wall and its depth "
                            "across it: 0.045 0.095 is a 2\" × 4\"."))
    longest = max(table["lengths"] if lengths is None else _numbers(lengths) or [0])
    if lengths is not None and not all(x > 0 for x in _numbers(lengths)):
        raise ShapeError(tr("The lengths must be numbers above 0: those the pieces are sold in, in metres."))
    if not longest > 0:
        raise ShapeError(tr("The lengths must be numbers above 0: those the pieces are sold in, in metres."))
    board = None
    if sheathing == "outside":
        board = tuple(table["sheet"]) if sheet is None else tuple((_numbers(sheet) + [0, 0, 0])[:3])
        if not (0.3 <= board[0] <= 3.0 and 0.3 <= board[1] <= 6.0 and 0.003 <= board[2] <= 0.05):
            raise ShapeError(tr("The sheet must be three numbers in metres: its width, its height and its "
                                "thickness (1.22 2.44 0.0111)."))
    height, spacing = float(height), float(spacing)
    stud = height - 3 * b
    if stud < 0.3:
        raise ShapeError(tr("The walls are too low: they need at least {height} m, their three plates and a stud.")
                         .format(height=f"{3 * b + 0.3:.2f}"))
    if stud > longest + 1e-9:
        raise ShapeError(tr("The studs would be {stud} m long, and the longest piece is {longest} m: lower walls, or "
                            "longer lengths.").format(stud=f"{stud:.2f}", longest=f"{longest:.2f}"))
    if not b < spacing <= 1.2:
        raise ShapeError(tr("The spacing of the studs must be more than their width and at most 1.2 m: 0.60 or "
                            "0.40 are the usual ones."))
    curves, closed = _plans(base, float(length), float(width))
    sheathed = [True] * len(curves)
    if inner is not None:
        more, open_ = _plans(inner, 0, 0)
        curves, closed, sheathed = curves + more, closed + open_, sheathed + [False] * len(more)
    walls, corners = frame.plans(curves, closed, sheathed)
    if not walls:
        raise ShapeError(tr("The base must be one or more curves: the plan of the walls, their axes on it."))
    walls = frame.build(walls, corners, depth)
    placed = _openings(openings, opening_width, opening_height, sill, walls, depth)
    out = Frame(walls=walls, section=(b, depth), height=height)
    out.board = board
    out.stock = list(table["lengths"]) if lengths is None else _numbers(lengths)
    up = np.array([0.0, 0.0, 1.0])
    count = 0
    for i, w in enumerate(walls):
        if w.reach("main")[1] - w.reach("main")[0] < 2 * b:
            raise ShapeError(tr("A wall is too short for its two end studs: {length} m. (Is the curve smooth? The walls go on its straight stretches: a Curve through points with smooth off.)").format(
                length=f"{w.length:.2f}"))
        wp = members.pieces(w, b, depth, height, spacing, longest, placed.get(i, ()), blocking == "at mid height",
                            panel, board)
        count += len(wp.members)
        if count > MOST_PIECES:
            raise ShapeError(tr("That is too many pieces to draw at once: a smaller plan, or a wider spacing."))
        first = len(out.panels)
        out.panels += [(f"P{first + k + 1}", i, p0, p1) for k, (p0, p1) in enumerate(wp.panels)]
        out.drawn.append((w, wp, first))
        d3, n3 = np.r_[w.d, 0.0], np.r_[w.n, 0.0]
        sheets = {}
        for m in wp.members:
            uc, zc = (m.u0 + m.u1) / 2, w.z + (m.z0 + m.z1) / 2
            label = out.panels[first + m.panel][0]
            if m.kind == "sheet":
                t = board[2]
                centre = np.r_[w.a + uc * w.d + w.outside * (depth / 2 + t / 2) * w.n, zc]
                name = sheets.setdefault(m.sheet, f"{label}-{len(sheets) + 1}")
                out.pieces.append(("sheet", m.u1 - m.u0, centre, d3, up, (m.u1 - m.u0, m.z1 - m.z0, t),
                                   {"panel": label, "sheet": name}))
            elif m.upright:
                out.pieces.append((m.kind, m.z1 - m.z0, np.r_[w.a + uc * w.d, zc], up, d3,
                                   (m.z1 - m.z0, m.u1 - m.u0, depth), {"panel": label}))
            else:
                out.pieces.append((m.kind, m.u1 - m.u0, np.r_[w.a + uc * w.d, zc], d3, n3,
                                   (m.u1 - m.u0, depth, m.z1 - m.z0), {"panel": label}))
        at = lambda s, z: np.r_[w.a + s * w.d, w.z + z]
        full = sorted((m.u0 + m.u1) / 2 for m in wp.members if m.kind in ("stud", "king stud"))
        doors = [(o.u0, o.u1) for o in placed.get(i, ()) if o.sill == 0]
        for s in full:
            out.axes.append(("stud", at(s, b / 2), at(s, height - b)))
        for z, bottom in ((b / 2, True), (height - b, False)):   # the plates as bars between studs (Bar analysis)
            for s0, s1 in zip(full[:-1], full[1:]):
                if not (bottom and any(s0 < d1 and d0 < s1 for d0, d1 in doors)):
                    out.axes.append(("plate", at(s0, z), at(s1, z)))
    _mark(out)
    return out


def _mm(x: float) -> int:
    """In millimetres, half up, the same for 3222.4999… and 3222.5000…: the same piece, the same mark."""
    return int(math.floor(float(x) * 1000 + 0.5 + 1e-6))


def _mark(f, kinds=KINDS) -> None:
    """Each piece of the framing gets the mark of its kind and size: the same mark, the same piece (1, 2, 3…, in the
    order of the kinds and from the longest)."""
    def key(p):
        return (p[0], _mm(p[1]), *sorted(_mm(x) for x in p[5][1:]))
    keys = sorted({key(p) for p in f.pieces if p[0] != "sheet"}, key=lambda k: (kinds.index(k[0]), -k[1], k[2:]))
    number = {k: n + 1 for n, k in enumerate(keys)}
    for p in f.pieces:
        if p[0] != "sheet":
            p[6]["mark"] = number[key(p)]


def _bodies(f, kinds) -> tuple[np.ndarray, np.ndarray]:
    chosen = f.of(*kinds)
    if not chosen:
        return np.zeros((0, 3)), np.zeros((0, 3), np.int64)
    return bodies.boxes([p[2] for p in chosen], [p[3] for p in chosen], [p[4] for p in chosen],
                        [p[5] for p in chosen])


def _for_ifc(*fields) -> tuple:
    """A piece for IFC: (class, name, points, faces, properties, tag, material). A Tensela older than 1.1.3 takes only
    the first five (without a type, a number or a material for each piece), so it gets only those."""
    from tensela.connectors import ifc
    return fields if hasattr(ifc, "MATERIAL_CATEGORY") else fields[:5]


#: What each piece is in IFC: the sheets are plates; every other piece of the frame or the floor, a member.
def _ifc_framing(f, kinds) -> list[tuple]:
    """Each piece on its own, for IFC: (its class, its name, its points, its faces, its properties). Its name is its
    kind, section and length («stud 45x95 2.30»): the pieces of one name are of one type."""
    out = []
    for kind, length, centre, e1, e2, sizes, info in f.of(*kinds):
        points, faces = bodies.boxes([centre], [e1], [e2], [sizes])
        extra = [("Piece", "IFCLABEL", kind), ("Volume", "IFCVOLUMEMEASURE",
                                              round(float(sizes[0] * sizes[1] * sizes[2]), 6))]
        if kind == "sheet":
            a, b, t = sizes
            label = f"sheet {round(t * 1000, 1):g} mm"
            extra.append(("Sheet", "IFCLABEL", str(info.get("sheet", ""))))
            cls = "plate"
        else:
            a, b = sorted(sizes[1:])
            # its length to the millimetre, as its mark: the same mark, the same type
            label = f"{kind} {_mm(a)}x{_mm(b)} {_mm(length) / 1000:.3f}"
            extra += [("Mark", "IFCLABEL", str(info.get("mark", ""))),
                      ("Length", "IFCPOSITIVELENGTHMEASURE", round(float(length), 3)),
                      ("Section", "IFCLABEL", f"{round(a * 1000)} x {round(b * 1000)}")]
            cls = "member"
        if info.get("panel"):
            extra.append(("Panel", "IFCLABEL", str(info["panel"])))
        out.append(_for_ifc(cls, label, points, [list(q) for q in np.asarray(faces)], extra, None,
                            "wood-based panel" if kind == "sheet" else "wood"))
    return out


def _ifc_panels(panels) -> list[tuple]:
    """Each CLT panel on its own, a plate, of the type of its kind and thickness, its name its tag («P3»)."""
    out = []
    for p in panels:
        points, faces = clt.bodies([p])
        extra = [("Piece", "IFCLABEL", p.kind), ("Layers", "IFCINTEGER", clt.layers(p.thickness)),
                 ("Thickness", "IFCPOSITIVELENGTHMEASURE", round(p.thickness, 4)),
                 ("Area", "IFCAREAMEASURE", round(p.area, 4)), ("Volume", "IFCVOLUMEMEASURE", round(p.volume, 6))]
        out.append(_for_ifc("plate", f"CLT {p.kind} {round(p.thickness * 1000)} mm", points,
                            [list(q) for q in faces], extra, p.name, "CLT"))
    return out


def _contour(f: Frame, by_panel: bool = False) -> tuple[np.ndarray, np.ndarray]:
    """Each wall (or each workshop panel) as a body: its length, its depth, from its foot to its top."""
    centres, along, across, sizes = [], [], [], []
    stretches = [(f.walls[i], p0, p1) for _, i, p0, p1 in f.panels] if by_panel else \
        [(w, *w.reach("main")) for w in f.walls]
    for w, s0, s1 in stretches:
        centres.append(np.r_[w.a + (s0 + s1) / 2 * w.d, w.z + f.height / 2])
        along.append(np.r_[w.d, 0.0])
        across.append(np.r_[w.n, 0.0])
        sizes.append((s1 - s0 - (0.004 if by_panel else 0.0), f.section[1], f.height))   # (a gap between panels)
    return bodies.boxes(centres, along, across, sizes)


# --- The assembly drawings ----------------------------------------------------------------------------------------

def _label(text: str, height: float, x: float, y: float, upright: bool = False) -> list[np.ndarray]:
    """The strokes of a text centred on (x, y), along x or (upright) along y."""
    w = text_width(text, height)
    out = []
    for s in text_strokes(text, height):
        s = s - [w / 2, height / 2]
        if upright:
            s = np.c_[-s[:, 1], s[:, 0]]
        out.append(s + [x, y])
    return out


def drawings(f: Frame) -> list[np.ndarray]:
    """Each workshop panel flat on the ground, beside the frame, in elevation (seen from outside, without its
    sheathing): the outline of each piece with its mark, the name of the panel and its length above, and below, where
    each stud stands from its left end, in centimetres. In rows, left to right. The lines, in 2D."""
    lines = []
    b, height = f.section[0], f.height
    corners = np.array([p[2][:2] for p in f.pieces]) if f.pieces else np.zeros((1, 2))
    x0, y0 = corners[:, 0].max() + 2.0, corners[:, 1].max()
    x, row = x0, 0
    for w, wp, first in f.drawn:
        flip = w.outside > 0
        for k, (p0, p1) in enumerate(wp.panels):
            name = f.panels[first + k][0]
            mine = [m for m in wp.members if m.panel == k and m.kind not in ("cap plate", "sheet")]
            lo = min([p0] + [m.u0 for m in mine])
            hi = max([p1] + [m.u1 for m in mine])
            if x > x0 and x + (hi - lo) > x0 + 16.0:
                x, row = x0, row + 1
            base = y0 - row * (height + 1.4)
            marks = {}
            for p in f.pieces:
                if p[0] != "sheet" and p[6]["panel"] == name:
                    marks.setdefault(p[0], []).append(p)

            def along(u):
                return x + (hi - u if flip else u - lo)
            for m in mine:
                a, c = sorted((along(m.u0), along(m.u1)))
                lines.append(np.array([[a, base + m.z0], [c, base + m.z0], [c, base + m.z1], [a, base + m.z1],
                                       [a, base + m.z0]]))
                mark = _mark_of(f, w, m, marks)
                small = min(c - a, m.z1 - m.z0)
                h = min(0.08, 0.6 * small)
                tall = (m.z1 - m.z0) > (c - a)
                at = m.z0 + (0.3 if tall and m.z1 - m.z0 > 0.6 else 0.5) * (m.z1 - m.z0)  # (off the blocking)
                if mark is not None and h >= 0.012:
                    lines += _label(str(mark), h, (a + c) / 2, base + at, upright=tall)
            lines += _label(f"{name}   {round((hi - lo) * 100)}", 0.16, x + (hi - lo) / 2, base + height + 0.3)
            standing = sorted({round(along((m.u0 + m.u1) / 2), 6) for m in mine
                               if m.upright and m.kind != "jack stud" and m.z0 <= b + 1e-6})
            last = None
            for at in standing:                         # (one beside another one is left out: they would overlap)
                if last is None or at - last >= 0.06:
                    lines += _label(str(round((at - x) * 100)), 0.045, at, base - 0.16, upright=True)
                    last = at
            lines.append(np.array([[x, base - 0.34], [x + hi - lo, base - 0.34]]))
            for end in (x, x + hi - lo):
                lines.append(np.array([[end, base - 0.30], [end, base - 0.38]]))
            x += (hi - lo) + 0.8
    return lines


def _mark_of(f, w, m, marks):
    """The mark of the piece of the frame that member m of wall w became."""
    uc = (m.u0 + m.u1) / 2
    centre = np.r_[w.a + uc * w.d, w.z + (m.z0 + m.z1) / 2]
    for p in marks.get(m.kind, ()):
        if np.allclose(p[2], centre, atol=1e-6):
            return p[6]["mark"]
    return None


def _listed(data: Data, rows) -> Data:
    """For its panel: the list of pieces, whatever it shows."""
    data.parts = rows
    return data


def timber_frame(base, inner, openings, opening_width, opening_height, sill, length, width, height, spacing,
                 panel_length, series, stud_section, lengths, sheathing, sheet, blocking, what, name=None) -> Data:
    """The node."""
    if what not in WHAT:
        raise ShapeError(tr("«what» can be: {options}.").format(options=", ".join(tr(q) for q in WHAT)))
    # Empty or 0: one panel for each wall.
    typed = [] if panel_length is None or (isinstance(panel_length, str) and not panel_length.strip()) \
        else _numbers(panel_length)
    panel = typed[0] if typed and typed[0] > 0 else None
    f = build(base, _number(length), _number(width), _number(height), _number(spacing), series, stud_section,
              lengths, inner, openings, opening_width, opening_height, sill, panel, sheathing, sheet, blocking)
    if what == "axes":
        return _listed(Data(np.array([[a, b] for _, a, b in f.axes], float), ("member",), name, kind=CURVE),
                       parts.framing(f.pieces, f.board, f.stock))
    if what == "assembly drawings":
        lines = drawings(f)
        most = max(len(s) for s in lines)
        flat = np.array([np.vstack([s, np.repeat(s[-1:], most - len(s), axis=0)]) for s in lines])
        return _listed(Data(np.dstack([flat, np.zeros(flat.shape[:2])]), ("line",), name, kind=CURVE),
                       parts.framing(f.pieces, f.board, f.stock))
    if what in ("contour", "workshop panels"):
        points, faces = _contour(f, what == "workshop panels")
    else:
        points, faces = _bodies(f, PIECES[what])
    data = Data(points, (), name, kind=kind_mesh(faces, topology=False))
    data.parts = parts.framing(f.pieces, f.board, f.stock)           # for its panel: the list of pieces
    if what in PIECES:                                               # to IFC, each piece its own element
        data.ifc_parts = _ifc_framing(f, PIECES[what])
    return data


# --- The floor ----------------------------------------------------------------------------------------------------

def _lines(data, message: str) -> list[np.ndarray]:
    """The polylines of some curves (or of the outline of a Rectangle)."""
    if data is None:
        return []
    kind = getattr(data, "kind", None)
    outline = kind is not None and not kind.curve and kind.faces is not None and len(kind.faces) == 1
    if kind is None or not (kind.curve or outline):
        raise ShapeError(tr(message))
    values = np.asarray(data.values, float)
    levels = len(data.levels or ())
    flat = values.reshape(-1, *values.shape[levels:]) if levels else values[None]
    out = []
    for v in flat:
        p = np.asarray(v, float).reshape(-1, 3)
        if outline:
            p = p[list(kind.faces[0])]
        p = p[np.all(np.isfinite(p), axis=1)]
        if len(p) > 1:
            out.append(p)
    return out


def build_floor(base=None, length=6.0, width=4.0, height=2.44, direction=DIRECTIONS[0], spacing=0.4, depth=None,
                series=SERIES[0], lengths=None, wall_depth=None, supports=None, hole=None, subfloor="on top",
                sheet=None, bridging="by the span") -> floor.Floor:
    if series not in system.SERIES:
        raise ShapeError(tr("The series can be: {options}.").format(options=", ".join(tr(s) for s in SERIES)))
    if base is None:
        if not (length > 0 and width > 0):
            raise ShapeError(tr("The length and the width must be greater than 0."))
        outline = np.array([[0, 0, 0], [length, 0, 0], [length, width, 0], [0, width, 0]], float)
    else:
        curves = _lines(base, "The outline of a floor must be one closed curve: the plan of the walls under it.")
        if len(curves) != 1:
            raise ShapeError(tr("The outline of a floor must be one closed curve: the plan of the walls under it."))
        outline = curves[0]
    chosen = system.SERIES[series]
    pieces = _numbers(lengths) if lengths is not None and not (isinstance(lengths, str) and not lengths.strip()) \
        else list(chosen["lengths"])
    walls = chosen["section"][1] if wall_depth is None or (isinstance(wall_depth, str) and not wall_depth.strip()) \
        else _numbers(wall_depth)[0]
    joist = None if depth is None or (isinstance(depth, str) and not depth.strip()) else _numbers(depth)[0]
    own = None if sheet is None or (isinstance(sheet, str) and not sheet.strip()) else _numbers(sheet)
    if own is not None and len(own) != 3:
        raise ShapeError(tr("A sheet needs its width, its length and its thickness: three numbers greater than 0, "
                            "in metres."))
    f = floor.build(outline, height, spacing, series, max(pieces), chosen["section"][0], walls, joist,
                       direction != "longest span",
                       _lines(supports, "The supports must be lines across the joists, under the floor."),
                       _lines(hole, "A hole must be inside the floor, with room around it for its trimmers and "
                                    "headers."),
                       subfloor != "none", own, bridging != "none")
    f.board = (tuple(own) if own else floor.FLOOR_SHEET) if subfloor != "none" else None
    f.stock = pieces
    _mark(f, FLOOR_KINDS)
    return f


def _floor_contour(f: floor.Floor) -> tuple[np.ndarray, np.ndarray]:
    """The floor as a body: its outline, from the underside of the joists to the top of the subfloor, in boxes."""
    q = f.outline
    a = q[1, :2] - q[0, :2]
    x = a / np.linalg.norm(a)
    y = np.array([-x[1], x[0]])
    local = np.c_[(q[:, :2] - q[0, :2]) @ x, (q[:, :2] - q[0, :2]) @ y]
    if floor._area(local) < 0:
        local = local[::-1]
    top = f.depth + (f.thickness if f.of("sheet") else 0.0)
    cuts = sorted(set(np.round(local[:, 0], 9)))
    centres, sizes = [], []
    for s0, s1 in zip(cuts, cuts[1:]):
        for t0, t1 in floor.intervals(local, 0, (s0 + s1) / 2):
            mid = q[0, :2] + (s0 + s1) / 2 * x + (t0 + t1) / 2 * y
            centres.append(np.r_[mid, f.level + top / 2])
            sizes.append((s1 - s0, t1 - t0, top))
    return bodies.boxes(centres, [np.r_[x, 0.0]] * len(centres), [np.r_[y, 0.0]] * len(centres), sizes)


def timber_floor(base, supports, hole, length, width, height, direction, spacing, joist_depth, series, lengths,
                 wall_depth, subfloor, sheet, bridging, what, name=None) -> Data:
    """The node."""
    if what not in FLOOR_WHAT:
        raise ShapeError(tr("«what» can be: {options}.").format(options=", ".join(tr(q) for q in FLOOR_WHAT)))
    f = build_floor(base, _number(length), _number(width), _number(height), direction, _number(spacing),
                    joist_depth, series, lengths, wall_depth, supports, hole, subfloor, sheet, bridging)
    if len(f.pieces) > MOST_PIECES:
        raise ShapeError(tr("That is too many pieces to draw at once: a smaller plan, or a wider spacing."))
    if what == "axes":
        return _listed(Data(np.array([[a, b] for _, a, b in f.axes], float), ("member",), name, kind=CURVE),
                       parts.framing(f.pieces, f.board, f.stock))
    points, faces = _floor_contour(f) if what == "contour" else _bodies(f, FLOOR_PIECES[what])
    data = _listed(Data(points, (), name, kind=kind_mesh(faces, topology=False)),
                   parts.framing(f.pieces, f.board, f.stock))
    if what in FLOOR_PIECES:
        data.ifc_parts = _ifc_framing(f, FLOOR_PIECES[what])
    return data



# --- The CLT panels -------------------------------------------------------------------------------------------------

CLT_WHAT = ("every panel", "walls", "slab", "roof", "joints", "cutting outlines")
CLT_KINDS = {"every panel": ("wall panel", "slab panel", "roof panel"), "walls": ("wall panel",),
             "slab": ("slab panel",), "roof": ("roof panel",)}
ELEMENTS = ("walls and slab", "walls", "slab", "none")


def _mesh(data, message: str):
    """The points and the faces of a mesh (or of a surface)."""
    kind = getattr(data, "kind", None)
    if kind is None or kind.curve or kind.faces is None:
        raise ShapeError(tr(message))
    values = np.asarray(data.values, float)
    faces = [tuple(f) for f in kind.faces]
    count = 1 + max(max(f) for f in faces) if faces else 0
    flat = values.reshape(-1, 3)
    if count == 0 or len(flat) % count:
        raise ShapeError(tr(message))
    return [(flat[k:k + count], faces) for k in range(0, len(flat), count)]


def build_clt(base=None, length=6.0, width=4.0, height=2.44, elements=ELEMENTS[0], inner=None, openings=None,
              opening_width=0.9, opening_height=2.0, sill=0.0, hole=None, roof=None, wall_thickness=0.1,
              slab_thickness=0.14, panel_width=2.95, panel_length=12.0, direction=DIRECTIONS[0]) -> clt.CLT:
    if elements not in ELEMENTS:
        raise ShapeError(tr("«elements» can be: {options}.").format(options=", ".join(tr(q) for q in ELEMENTS)))
    if direction not in DIRECTIONS:
        raise ShapeError(tr("«direction» can be: {options}.").format(options=", ".join(tr(q) for q in DIRECTIONS)))
    t_wall, t_slab = float(wall_thickness), float(slab_thickness)
    if not (0.05 <= t_wall <= 0.4 and 0.05 <= t_slab <= 0.4):
        raise ShapeError(tr("A CLT panel is between 0.05 and 0.40 m thick: 0.10 or 0.12 for a wall, 0.14 to 0.20 "
                            "for a slab are the usual ones."))
    w, longest = float(panel_width), float(panel_length)
    if not (0.5 <= w <= 4.5 and 1.0 <= longest <= 20.0):
        raise ShapeError(tr("A CLT panel is up to about 3 m wide and 12 to 16 m long, what a lorry carries: its "
                            "width between 0.5 and 4.5 m, its length between 1 and 20 m."))
    height = float(height)
    out = clt.CLT()
    if elements != "none":
        curves, closed = _plans(base, float(length), float(width))
        if elements in ("walls and slab", "walls"):
            if not 0.3 <= height <= w + 1e-9:
                raise ShapeError(tr("A wall panel stands with its width up: the walls go from 0.3 m up to the "
                                    "width of a panel ({width} m). Lower walls, or wider panels.")
                                 .format(width=f"{w:.2f}"))
            every, flags = list(curves), list(closed)
            if inner is not None:
                more, open_ = _plans(inner, 0, 0)
                every, flags = every + more, flags + open_
            walls, corners = frame.plans(every, flags)
            if not walls:
                raise ShapeError(tr("The base must be one or more curves: the plan of the walls, their axes on it."))
            walls = frame.build(walls, corners, t_wall)
            placed = _openings(openings, opening_width, opening_height, sill, walls, t_wall)
            for i, ones in placed.items():
                for o in ones:
                    if o.top > height + 1e-9:
                        raise ShapeError(tr("An opening is higher than its wall: its sill and height, at most the "
                                            "wall."))
            clt.walls(out, walls, placed, height, t_wall, longest)
        if elements in ("walls and slab", "slab"):
            rings = [c for c, k in zip(curves, closed) if k]
            if len(rings) != 1:
                raise ShapeError(tr("The slab needs one closed curve in the base: the plan of the walls under it."))
            reach = t_wall / 2 if elements == "walls and slab" else 0.0
            clt.slab(out, rings[0], _lines(hole, "A hole must be a closed curve inside the slab."), height, t_slab,
                     w, longest, direction != "longest span", reach)
    if roof is not None:
        for points, faces in _mesh(roof, "The roof must be a surface or a mesh: each flat face of it a slope."):
            clt.roof(out, points, faces, t_slab, w, longest)
    if not out.panels:
        raise ShapeError(tr("There are no panels: choose some elements, or connect a roof."))
    clt.name(out)
    return out


def timber_clt(base, inner, openings, opening_width, opening_height, sill, hole, roof, length, width, height,
               elements, wall_thickness, slab_thickness, panel_width, panel_length, direction, what,
               name=None) -> Data:
    """The node."""
    if what not in CLT_WHAT:
        raise ShapeError(tr("«what» can be: {options}.").format(options=", ".join(tr(q) for q in CLT_WHAT)))
    c = build_clt(base, _number(length), _number(width), _number(height), elements, inner, openings, opening_width,
                  opening_height, sill, hole, roof, _number(wall_thickness), _number(slab_thickness),
                  _number(panel_width), _number(panel_length), direction)
    rows = parts.panels(c.panels, clt.layers)
    if what == "joints":
        return _listed(Data(np.array([[a, b] for a, b in c.joints], float).reshape(-1, 2, 3), ("joint",), name,
                            kind=CURVE), rows)
    if what == "cutting outlines":
        lines = clt.outlines(c, _label)
        most = max(len(s) for s in lines)
        flat = np.array([np.vstack([s, np.repeat(s[-1:], most - len(s), axis=0)]) for s in lines])
        return _listed(Data(np.dstack([flat, np.zeros(flat.shape[:2])]), ("line",), name, kind=CURVE), rows)
    chosen = c.of(*CLT_KINDS[what])
    points, faces = clt.bodies(chosen)
    data = _listed(Data(points, (), name, kind=kind_mesh(faces, topology=False)), rows)
    if chosen:
        data.ifc_parts = _ifc_panels(chosen)
    return data

def open_house(window) -> None:
    """Extensions → Timber: open the house: a new project (unnamed: saving it asks where)."""
    window.open_(Path(__file__).with_name("house.tela"), as_new=True)


def open_modules(window) -> None:
    """Extensions → Timber: open the dwelling in modules: a new project."""
    window.open_(Path(__file__).with_name("modules.tela"), as_new=True)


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
    tensela.icon("timber", "timber/timber.svg")
    tensela.panel("Timber: pieces", _panel, "The list of pieces of a Timber frame, a Timber floor or some CLT "
                  "panels: how many of each, their m³, and what to buy")
    tensela.action("Timber: open the house (frame and CLT)", open_house,
                   "A house of one level in timber frame, and beside it the same one in CLT, to compare",
                   icon="timber")
    tensela.action("Timber: open the dwelling in modules", open_modules,
                   "A dwelling of workshop panels that grows from 32 to 64 m² with a slider", icon="timber")
    tensela.on("selected", _chosen)
    for event in ("computed", "project"):
        tensela.on(event, _refresh)
    tensela.node(
        "Timber frame", "Fabrication",
        (Input("base", None,
               help="the plan of the walls · a curve, open or closed: each straight stretch a wall, its axis on the "
                    "curve (a Rectangle: the four walls of a house; a Curve through points with smooth off, or a "
                    "Drawn curve of degree 1) · several curves: several walls, with a corner where two ends meet and "
                    "a tee where an end meets the length of another wall (one that crosses another is cut into two "
                    "tees) · empty: a rectangle of the length and width below · these walls take the sheathing "
                    "outside"),
         Input("inner", None,
               help="more walls, inside: curves of straight stretches (a Line, a Curve through points with smooth "
                    "off), each stretch a wall · where one of their ends meets a wall, a tee; where they cross a "
                    "wall, two tees · without sheathing"),
         Input("openings", None,
               help="doors and windows: a point on a wall for each one, where its middle goes (a Point, or a Divide "
                    "curve on the plan) · around each one: a king stud and a jack stud on each side, the header on "
                    "the jacks, short studs above it and, under a window, its sill and short studs below"),
         Input("opening_width", 0.9,
               help="of each opening, in metres · one number for all, or a list, one for each point"),
         Input("opening_height", 2.0,
               help="of each opening, in metres, from its sill · one number for all, or a list"),
         Input("sill", 0.0,
               help="the height of the bottom of each opening, in metres: 0 is a door (the bottom plate stops "
                    "there), 0.9 a window · one number for all, or a list"),
         Input("length", 6.0, single=True, help="along x, in metres, to the axes of the walls",
               visible_if=lambda e: e.get("base") is None),
         Input("width", 4.0, single=True, help="along y, in metres, to the axes of the walls",
               visible_if=lambda e: e.get("base") is None),
         Input("height", 2.44, single=True,
               help="of the walls, in metres: from the foot of the bottom plate to the top of the second top plate "
                    "(the studs are three plates shorter) · 2.44 is the height of a board"),
         Input("spacing", 0.6, single=True,
               help="of the studs, in metres, from axis to axis, from the start of each wall · 0.60 or 0.40 are the "
                    "usual ones · at the ends, corners, tees and openings go the studs they need"),
         Input("panel_length", 2.4, single=True,
               help="the longest workshop panel, in metres: each wall is split into panels as long as they can be "
                    "up to it, the joint on the spacing of the studs (a stud of each panel there), not through an "
                    "opening · the second top plate goes over the joints, on site · empty: each wall in one panel"),
         Input("series", SERIES[0], single=True, options=SERIES,
               help="the section of studs and plates, and the lengths they are sold in · 45 × 95 · 2.45–6.00: 2\" × 4\" "
                    "of 45 × 95 mm, in 2.45, 3.30, 3.60, 4.00, 4.88 and 6.00 m · 38 × 89 · 2.44–4.88: 2\" × 4\" of "
                    "38 × 89 mm, in 2.44, 3.05, 3.66, 4.27 and 4.88 m · a plate longer than the longest piece is cut "
                    "on a stud · both with sheets of 1.22 × 2.44"),
         Input("stud_section", None,
               help="empty: that of the series · two numbers, in metres: your own, its width along the wall and its "
                    "depth across it (0.045 0.095)"),
         Input("lengths", None,
               help="empty: those of the series · a list of numbers: the lengths your sawmill sells, in metres"),
         Input("sheathing", SHEATHING[0], single=True, options=SHEATHING,
               help="outside: whole sheets on the outer face of the walls of the base, standing up, each joint on a "
                    "stud and at the joints of the panels, cut around the openings; at a corner one covers the edge "
                    "of the other · none: only the framing"),
         Input("sheet", None,
               help="empty: 1.22 × 2.44, 11.1 mm thick (OSB or plywood) · three numbers, in metres: your own, its "
                    "width, its height and its thickness"),
         Input("blocking", BLOCKING[0], single=True, options=BLOCKING,
               help="at mid height: a row of short pieces between the studs, to stiffen them (and one under each "
                    "horizontal joint of the sheathing, if the wall is taller than a sheet) · none"),
         Input("what", "every piece", single=True, options=WHAT,
               help="every piece: in 3D · framing, studs, bottom and top plates, around the openings, blocking, "
                    "sheathing: only those, to give each its own colour · axes: the lines of the studs and plates, "
                    "for a Pipe or the Bar analysis (an idea of how it works, not a calculation) · contour: each "
                    "wall as a body · workshop panels: each panel as a body · assembly drawings: each panel flat "
                    "beside the frame, in elevation seen from outside, its pieces outlined with their marks (the same "
                    "mark, the same piece), its name and length above and below where each stud stands, in "
                    "centimetres; to the cutting file (SVG, DXF) or to Croquis")),
        "timber frame", timber_frame,
        "The walls of a light timber frame on a plan: each with its bottom plate, its studs every 60 cm (or 40) and "
        "its double top plate; at the corners, one wall goes through and the other stops against it, with three "
        "studs, and the second top plate the other way round to tie them; where a wall meets another one, a tee "
        "with two backing studs. Doors and windows framed, blocking, the sheathing in whole sheets, and each wall "
        "split into workshop panels, with a drawing of each one to put it together. The plates longer than the "
        "longest piece are cut on a stud. In the sections and lengths that are sold, or those of your sawmill. To "
        "design, to count and to take to the workshop, not a structural calculation: an engineer checks it before it "
        "is built.",
        icon="timber")
    tensela.node(
        "Timber floor", "Fabrication",
        (Input("base", None,
               help="the plan of the walls under it, their axes on it: a closed curve with its sides at right angles "
                    "(a Rectangle; an L or a U from a Curve through points with smooth off) · the floor reaches the "
                    "outer face of the walls · empty: a rectangle of the length and width below, like a Timber frame "
                    "with nothing in its base"),
         Input("supports", None,
               help="lines across the joists, where a wall or a beam bears them in the middle (not drawn): the span "
                    "is shorter there, and a joist longer than the longest piece is cut on one"),
         Input("hole", None,
               help="a closed curve for a stair: a rectangle inside the floor · around it, a double trimmer on each "
                    "side, a double header at each end and short joists from the headers to the rims"),
         Input("length", 6.0, single=True, help="along x, in metres, to the axes of the walls",
               visible_if=lambda e: e.get("base") is None),
         Input("width", 4.0, single=True, help="along y, in metres, to the axes of the walls",
               visible_if=lambda e: e.get("base") is None),
         Input("height", 2.44, single=True,
               help="where it sits, in metres: the underside of the joists, on top of the walls (2.44, the height "
                    "of a Timber frame as it comes)"),
         Input("direction", DIRECTIONS[0], single=True, options=DIRECTIONS,
               help="of the joists · shortest span: across the narrow way of the floor, the usual · longest span: "
                    "the other way"),
         Input("spacing", 0.4, single=True,
               help="of the joists, in metres, from axis to axis · 0.40 or 0.60 are the usual ones"),
         Input("joist_depth", None,
               help="empty: from the span, a twentieth of it, in the depths that are sold (a rule of thumb, not a "
                    "calculation) · a number, in metres: your own"),
         Input("series", SERIES[0], single=True, options=SERIES,
               help="the width of the joists and the lengths they are sold in, like those of a Timber frame · "
                    "45 × 95: joists 45 mm wide, 145 to 295 deep · 38 × 89: 38 mm wide, 140 to 286 deep"),
         Input("lengths", None,
               help="empty: those of the series · a list of numbers: the lengths your sawmill sells, in metres"),
         Input("wall_depth", None,
               help="empty: that of the series (0.095) · the depth of the walls under it, in metres: the floor "
                    "reaches their outer face · 0: the base is the outer edge of the floor"),
         Input("subfloor", SUBFLOOR[0], single=True, options=SUBFLOOR,
               help="on top: whole sheets, the long side across the joists, staggered, each end joint on a joist, "
                    "cut around the hole · none: only the framing"),
         Input("sheet", None,
               help="empty: 1.22 × 2.44, 18 mm thick (plywood or OSB) · three numbers, in metres: your own, its "
                    "width, its length and its thickness"),
         Input("bridging", BRIDGING[0], single=True, options=BRIDGING,
               help="by the span: short pieces between the joists, a row in the middle of each span up to 4 m, two "
                    "or more if it is longer · none"),
         Input("what", "every piece", single=True, options=FLOOR_WHAT,
               help="every piece: in 3D · framing, joists, rim joists, around the hole, bridging, subfloor: only "
                    "those, to give each its own colour · axes: the lines of the joists, headers and rims, for a "
                    "Pipe or the Bar analysis (an idea of how it works, not a calculation) · contour: the floor as "
                    "a body")),
        "timber floor", timber_floor,
        "A timber floor on the plan of the walls under it: the joists every 40 cm (or 60), across the shortest "
        "span, butting the rim joists around; bridging in the middle of each span; a hole for a stair framed with "
        "double trimmers and headers; and the subfloor in whole sheets on top. The depth of the joists from the "
        "span, a rule of thumb, and the joists longer than the longest piece cut on a support. To design and to "
        "count, not a structural calculation: an engineer checks it before it is built.",
        icon="timber")

    tensela.node(
        "CLT panels", "Fabrication",
        (Input("base", None,
               help="the plan of the walls, their axes on it · a closed curve: the walls of a house and the slab on "
                    "them (a Rectangle; an L from a Curve through points with smooth off) · open curves: walls "
                    "only · empty: a rectangle of the length and width below"),
         Input("inner", None,
               help="inner walls: open curves, each straight stretch a wall, ending in a tee against the outer "
                    "ones"),
         Input("openings", None,
               help="doors and windows: a point on a wall for each one, where its middle goes · each one is cut out "
                    "of its panel, and the joints between panels keep 30 cm away from it"),
         Input("opening_width", 0.9,
               help="of each opening, in metres · one number for all, or a list, one for each point"),
         Input("opening_height", 2.0,
               help="of each opening, in metres, from its sill · one number for all, or a list"),
         Input("sill", 0.0,
               help="the height of the bottom of each opening, in metres: 0 is a door, 0.9 a window · one number "
                    "for all, or a list"),
         Input("hole", None, help="closed curves cut out of the slab: a stair, a skylight"),
         Input("roof", None,
               help="a surface or a mesh with flat faces: each flat face a slope of a roof (or any flat piece), "
                    "its panels on top of it, in strips running down the slope · the faces in one plane are "
                    "joined"),
         Input("length", 6.0, single=True, help="along x, in metres, to the axes of the walls",
               visible_if=lambda e: e.get("base") is None),
         Input("width", 4.0, single=True, help="along y, in metres, to the axes of the walls",
               visible_if=lambda e: e.get("base") is None),
         Input("height", 2.44, single=True,
               help="of the walls, in metres: the slab sits on top of them · at most the width of a panel, which "
                    "stands up"),
         Input("elements", ELEMENTS[0], single=True, options=ELEMENTS,
               help="what to make of the base · walls and slab · walls · slab: only the slab, at the height above "
                    "(on a Timber frame, for one) · none: only the roof"),
         Input("wall_thickness", 0.1, single=True,
               help="of the wall panels, in metres · 0.10 or 0.12 (3 layers) are the usual ones"),
         Input("slab_thickness", 0.14, single=True,
               help="of the slab and the roof panels, in metres · 0.14 to 0.20 (5 layers) are the usual ones"),
         Input("panel_width", 2.95, single=True,
               help="the widest a panel can be, in metres: what a lorry carries, about 3 m · the slab and the roof "
                    "are cut into strips all alike, as wide as this can be"),
         Input("panel_length", 12.0, single=True,
               help="the longest a panel can be, in metres: 12 to 16 m · a longer wall is cut into equal panels, "
                    "a longer strip of slab into equal pieces"),
         Input("direction", DIRECTIONS[0], single=True, options=DIRECTIONS,
               help="of the strips of the slab · shortest span: each strip across the narrow way, the usual · "
                    "longest span: the other way"),
         Input("what", CLT_WHAT[0], single=True, options=CLT_WHAT,
               help="every panel: in 3D · walls, slab, roof: only those, to give each its own colour · joints: "
                    "the lines where two panels meet · cutting outlines: each panel flat beside the building, "
                    "with its name and its length × width × thickness in cm, to export for cutting")),
        "clt panels", timber_clt,
        "Panels of cross-laminated timber (CLT) on the plan of the walls: a panel for each wall, as long as it fits "
        "on a lorry, its doors and windows cut out; the slab on top in strips as wide as a panel can be; and the "
        "slopes of a roof from the flat faces of a surface. Each panel numbered, with its volume, and laid flat to "
        "export for cutting. To design and to count, not a structural calculation: an engineer checks it before "
        "it is built.",
        icon="timber")
