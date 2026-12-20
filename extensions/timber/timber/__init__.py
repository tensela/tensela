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
    a node     Timber roof (Fabrication): the shape of a roof on a closed plan (any angles, an L, a T, a U): every
               slope at the same pitch through the line of the walls at their height, out to the overhang; hipped
               (its hips over the outer corners, its valleys over the inner ones, its ridges on top) or gabled (its
               short ends walls); in rafters or trusses, with their cuts; what: its pieces, the slopes (a mesh of
               flat faces, for a CLT roof too), the gables, the lines.
    a node     Roof openings (Fabrication): skylights and dormers on a Timber roof, each at a point; it gives the
               whole roof with them.
    a node     Roof covering (Fabrication): purlins, battens or sheets on a Timber roof; it gives the whole roof
               with them. The roof each one gets says how it was made (`Data.timber_roof`), and it is built again
               with what it adds; what was built last is kept, so only what changes is built.
    a panel    Timber: pieces: the list of pieces of the chosen node, by mark, with what to buy and the m³, to CSV.
    actions    Timber: open the house (frame and CLT), Timber: open the house in L (roof in rafters) and Timber:
               open the dwelling in modules.
"""
from __future__ import annotations

import copy
import math
from collections import OrderedDict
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

from . import bodies, clt, covering, floor, frame, members, openings, parts, rafters, roof, system, trusses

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
        return (p[0], _mm(p[1]), *sorted(_mm(x) for x in p[5][1:]), tuple(p[6].get("cut", ())))
    keys = sorted({key(p) for p in f.pieces if p[0] != "sheet"}, key=lambda k: (kinds.index(k[0]), -k[1], k[2:]))
    number = {k: n + 1 for n, k in enumerate(keys)}
    for p in f.pieces:
        if p[0] != "sheet":
            p[6]["mark"] = number[key(p)]


def _bodies(f, kinds) -> tuple[np.ndarray, np.ndarray]:
    chosen = f.of(*kinds)
    if not chosen:
        return np.zeros((0, 3)), np.zeros((0, 3), np.int64)
    if any("body" in p[6] for p in chosen):                   # the pieces of a roof, each with its cuts
        points, faces, start = [], [], 0
        for p in chosen:
            q, fc = p[6]["body"]
            points.append(q)
            faces.append(np.asarray(fc) + start)
            start += len(q)
        return np.vstack(points), np.vstack(faces)
    return bodies.boxes([p[2] for p in chosen], [p[3] for p in chosen], [p[4] for p in chosen],
                        [p[5] for p in chosen])


def _for_ifc(*fields) -> tuple:
    """A piece for IFC: (class, name, points, faces, properties, tag, material, group, what it is). A Tensela older
    than 1.1.3 takes only the first five (without a type, a number or a material for each piece), so it gets only
    those; 1.1.3 reads the first seven (the group, the assembly it goes in, and what it is come with 1.1.4)."""
    from tensela.connectors import ifc
    return fields if hasattr(ifc, "MATERIAL_CATEGORY") else fields[:5]


#: What each piece is, as IFC lists it (`IfcMemberTypeEnum`, `IfcPlateTypeEnum`): the others, «not defined».
IFC_WHAT = {**{k: "STUD" for k in ("stud", "king stud", "jack stud", "cripple stud", "gable stud", "dormer stud")},
            **{k: "PLATE" for k in ("bottom plate", "top plate", "cap plate", "raised plate", "dormer plate")},
            **{k: "RAFTER" for k in ("common rafter", "verge rafter", "jack rafter", "valley jack", "cripple jack",
                                     "trimmer rafter", "dormer rafter", "hip", "valley")},
            "purlin": "PURLIN", "collar tie": "COLLAR", "top chord": "CHORD", "bottom chord": "CHORD",
            "truss post": "POST", "truss diagonal": "BRACE",
            **{k: "SHEET" for k in ("sheet", "gusset plate", "nail plate")}}


#: What each piece is in IFC: the sheets are plates; every other piece of the frame or the floor, a member.
def _ifc_framing(f, kinds) -> list[tuple]:
    """Each piece on its own, for IFC: (its class, its name, its points, its faces, its properties). Its name is its
    kind, section and length («stud 45x95 2.30»): the pieces of one name are of one type."""
    out = []
    for kind, length, centre, e1, e2, sizes, info in f.of(*kinds):
        points, faces = info["body"] if "body" in info else bodies.boxes([centre], [e1], [e2], [sizes])
        volume = info.get("volume", round(float(sizes[0] * sizes[1] * sizes[2]), 6))
        extra = [("Piece", "IFCLABEL", kind), ("Volume", "IFCVOLUMEMEASURE", volume)]
        material = "wood-based panel" if kind == "sheet" else "wood"
        if kind == "sheet":
            a, b, t = sizes
            label = f"sheet {round(t * 1000, 1):g} mm"
            extra.append(("Sheet", "IFCLABEL", str(info.get("sheet", ""))))
            cls = "plate"
        elif kind in parts.PLATES:                          # the plates at the joints of a truss
            t = sizes[1]
            label = f"{kind} {round(t * 1000, 1):g} mm"
            extra.append(("Mark", "IFCLABEL", str(info.get("mark", ""))))
            cls = "plate"
            material = "wood-based panel" if kind == "gusset plate" else "steel"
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
        # the pieces of a truss, together (Tensela 1.1.4 on: an older one leaves this out)
        group = (info["assembly"], "TRUSS") if info.get("assembly") else None
        out.append(_for_ifc(cls, label, points, [list(q) for q in np.asarray(faces)], extra, None, material, group,
                            IFC_WHAT.get(kind)))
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

# --- The roof -------------------------------------------------------------------------------------------------------

ROOF_SHAPES = ("hipped", "gabled")
ROOF_STRUCTURES = ("rafters", "trusses", "shape only")
TIES = ("ceiling joists", "collar ties", "none")
TRUSSES = trusses.TYPES
JOINTS = trusses.JOINTS
DORMER_SHAPES = ("two slopes", "one slope")
ON_TOP = covering.ON_TOP
ROOF_WHAT = ("every piece", "rafters", "trusses", "ridge, hips and valleys", "ties", "gable studs", "joint plates",
             "openings", "on top", "glass", "truss drawings", "axes", "slopes", "slopes and gables", "gables", "lines",
             "ridges", "hips", "valleys", "eaves")
#: What a Timber roof alone gives: its openings and what goes on top come with the nodes after it.
ROOF_WHAT_ALONE = tuple(q for q in ROOF_WHAT if q not in ("openings", "on top", "glass"))
ROOF_KINDS = rafters.KINDS + trusses.KINDS + openings.KINDS + ("purlin", "batten")
ROOF_PIECES = {"every piece": ROOF_KINDS + ("sheet",), "on top": covering.KINDS,
               "rafters": ("common rafter", "verge rafter", "jack rafter", "valley jack", "cripple jack",
                           "raised plate", "trimmer rafter"),
               "openings": openings.KINDS,
               "trusses": ("top chord", "bottom chord", "truss post", "truss diagonal", "gusset plate", "nail plate"),
               "ridge, hips and valleys": ("ridge", "hip", "valley"), "ties": ("ceiling joist", "collar tie"),
               "gable studs": ("gable stud",), "joint plates": ("gusset plate", "nail plate")}
ROOF_LINES = {"lines": ("ridge", "hip", "valley", "verge", "eaves"), "ridges": ("ridge",), "hips": ("hip",),
              "valleys": ("valley",), "eaves": ("eaves",)}


def _closed_plans(base, length: float, width: float) -> list[np.ndarray]:
    curves, closed = _plans(base, length, width)
    if not all(closed):
        raise ShapeError(tr("The base of a roof must be a closed curve: the plan of the walls under it."))
    return curves


def _roof_openings(skylights, skylight_width, skylight_length, dormers, dormer_width, dormer_height, dormer_shape,
                   dormer_pitch) -> list:
    """The skylights and the dormers: each at its point, its sizes one for all or one each."""
    out = []
    for kind, at, widths, sizes in (("skylight", skylights, skylight_width, skylight_length),
                                    ("dormer", dormers, dormer_width, dormer_height)):
        if at is None:
            continue
        if getattr(at, "kind", None) is None:
            raise ShapeError(tr("Skylights and dormers are points on the roof, in plan: where the middle of a "
                                "skylight goes, or the middle of the front wall of a dormer."))
        points = np.asarray(at.values, float).reshape(-1, 3)
        points = points[np.all(np.isfinite(points), axis=1)]
        ws, ss = _numbers(widths), _numbers(sizes)
        if not (ws and ss):
            raise ShapeError(tr("Skylights and dormers need their sizes: numbers, one for all or one each."))
        if kind == "dormer" and dormer_shape not in DORMER_SHAPES:
            raise ShapeError(tr("«dormer roof» can be: {options}.").format(
                options=", ".join(tr(q) for q in DORMER_SHAPES)))
        pitch = None
        if kind == "dormer" and dormer_pitch is not None and not (isinstance(dormer_pitch, str)
                                                                    and not dormer_pitch.strip()):
            pitch = _numbers(dormer_pitch)[0]
        for k, p in enumerate(points):
            out.append(openings.Opening(kind, float(p[0]), float(p[1]), ws[k % len(ws)], ss[k % len(ss)],
                                        "gabled" if dormer_shape == DORMER_SHAPES[0] else "shed", pitch))
    return out


def build_roof(base=None, length=6.0, width=4.0, height=2.44, shape=ROOF_SHAPES[0], pitch=30.0, overhang=0.4,
               structure=ROOF_STRUCTURES[0], spacing=0.6, series=SERIES[0], depth=None, lengths=None,
               ties=TIES[0], truss=TRUSSES[0], joints=JOINTS[0], holes=(), on_top="none", top_spacing=None) -> list:
    """The roofs, one on each closed curve of the base: their shapes (a roof.Roof) or their rafters (rafters.Rafters,
    with their marks, their stock, their shape, and what goes on top of them)."""
    if shape not in ROOF_SHAPES:
        raise ShapeError(tr("«shape» can be: {options}.").format(options=", ".join(tr(q) for q in ROOF_SHAPES)))
    if structure not in ROOF_STRUCTURES:
        raise ShapeError(tr("«structure» can be: {options}.").format(
            options=", ".join(tr(q) for q in ROOF_STRUCTURES)))
    if truss not in TRUSSES:
        raise ShapeError(tr("«truss» can be: {options}.").format(options=", ".join(tr(q) for q in TRUSSES)))
    if joints not in JOINTS:
        raise ShapeError(tr("«truss joints» can be: {options}.").format(options=", ".join(tr(q) for q in JOINTS)))
    if ties not in TIES:
        raise ShapeError(tr("«tie beams» can be: {options}.").format(options=", ".join(tr(q) for q in TIES)))
    if series not in system.SERIES:
        raise ShapeError(tr("The series can be: {options}.").format(options=", ".join(tr(s) for s in SERIES)))
    if not 3 <= pitch <= 70:
        raise ShapeError(tr("The pitch must be between 3° and 70°: 15 to 20 for sheet metal, 30 to 45 for tiles."))
    if not 0 <= overhang <= 2:
        raise ShapeError(tr("The overhang must be between 0 and 2 m: 0.40 to 0.60 are the usual ones."))
    with_rafters = structure in ("rafters", "trusses")
    if on_top not in ON_TOP:
        raise ShapeError(tr("«on top» can be: {options}.").format(options=", ".join(tr(q) for q in ON_TOP)))
    step = None if top_spacing is None or (isinstance(top_spacing, str) and not top_spacing.strip()) \
        else _numbers(top_spacing)[0]
    if step is not None and on_top in ("purlins", "battens") and not 0.15 <= step <= 1.5:
        raise ShapeError(tr("The spacing of the purlins or the battens must be between 0.15 and 1.50 m: 0.80 to "
                            "1.00 for purlins under sheet metal, the gauge of the tiles for battens (about 0.34)."))
    if holes and not with_rafters:
        raise ShapeError(tr("Skylights and dormers need rafters or trusses in «structure»."))
    if with_rafters:
        if pitch < 10:
            raise ShapeError(tr("Rafters need a pitch of at least 10°: under that, a flat roof of joists.")
                             if structure == "rafters" else
                             tr("Trusses need a pitch of at least 10°: under that, a flat roof of joists."))
        if not 0.3 - 1e-9 <= spacing <= 1.2 + 1e-9:
            raise ShapeError(tr("The spacing of the rafters must be between 0.30 and 1.20 m: 0.40 or 0.60 are the "
                                "usual ones."))
        chosen = system.SERIES[series]
        stock = _numbers(lengths) if lengths is not None and not (isinstance(lengths, str) and not lengths.strip()) \
            else list(chosen["lengths"])
        own = None if depth is None or (isinstance(depth, str) and not depth.strip()) else _numbers(depth)[0]
        if own is not None and not 0.05 <= own <= 0.5:
            raise ShapeError(tr("The depth of the rafters must be between 0.05 and 0.50 m."))
    if not with_rafters:
        own = None
    plans = _closed_plans(base, length, width)
    key = (tuple((p.shape, p.tobytes()) for p in plans), height, shape, pitch, overhang, structure, spacing, series,
           own, ties, truss, joints, tuple(repr(h) for h in holes))
    built = _BUILT.get(key)
    if built is None:
        built = [_framed(plan, pitch, height, overhang, shape, structure, spacing, series, own, ties, truss, joints,
                         holes) for plan in plans]
        _BUILT[key] = built
        while len(_BUILT) > KEPT:
            _BUILT.popitem(last=False)
    else:
        _BUILT.move_to_end(key)
    if not with_rafters:
        return list(built)
    out = []
    sheets = 0
    for framed in built:
        r = copy.copy(framed)                       # its own pieces: what goes on top and the marks are added to them
        r.pieces = [(*p[:6], dict(p[6])) for p in framed.pieces]
        r.stock = stock
        out.append(r)
        top, started = covering.build(r, r.holes, overhang, chosen["section"][1], chosen["section"][0], on_top,
                                      series, step, max(stock), sheets)
        sheets += started
        r.pieces += top
        r.board = chosen["roof sheet"] if on_top == "sheathing" else None
    if with_rafters:
        trusses_so_far = 0
        for r in out:                  # each truss its own, across the roofs: to put its pieces together in IFC
            here = {p[6]["truss"] for p in r.pieces if "truss" in p[6]}
            for p in r.pieces:
                if "truss" in p[6]:
                    p[6]["assembly"] = f"truss {trusses_so_far + p[6]['truss']}"
            trusses_so_far += max(here, default=0)
        whole = rafters.Rafters(pieces=[p for r in out for p in r.pieces])
        _mark(whole, ROOF_KINDS)
        if len(whole.pieces) > MOST_PIECES:
            raise ShapeError(tr("That is too many pieces to draw at once: a smaller plan, or a wider spacing."))
    return out


#: The roofs built last, their frames without what goes on top: a Roof covering or a Roof openings after a Timber
#: roof builds again only what changes.
_BUILT: OrderedDict = OrderedDict()
KEPT = 6


def _framed(plan, pitch, height, overhang, shape, structure, spacing, series, own, ties, truss, joints, holes):
    """One roof on one plan: its shape, or its rafters or its trusses with its openings, without what goes on top."""
    chosen = system.SERIES[series]
    try:
        if structure == "trusses":
            return trusses.build(plan, pitch, height, overhang, shape == "gabled", spacing, chosen["section"][0],
                                 chosen["section"][1], floor.DEPTHS[series], own, truss, joints, holes)
        if structure == "rafters":
            return rafters.build(plan, pitch, height, overhang, shape == "gabled", spacing, chosen["section"][0],
                                 chosen["section"][1], floor.DEPTHS[series], own, ties, openings=holes)
        return roof.build(plan, pitch, height, overhang, shape == "gabled")
    except ShapeError:
        raise
    except ValueError as error:
        if "overhang" in str(error):
            raise ShapeError(tr("The overhang is too wide for this plan: a smaller one.")) from None
        raise ShapeError(tr("A roof needs a plan of at least three corners, without crossings.")) from None


def _faces(polygons) -> tuple[np.ndarray, np.ndarray]:
    points, faces = [], []
    start = 0
    for poly in polygons:
        tri = roof.triangles(poly)
        if not tri:
            continue
        points.append(poly)
        faces.extend([(a + start, b + start, c + start) for a, b, c in tri])
        start += len(poly)
    if not points:
        return np.zeros((0, 3)), np.zeros((0, 3), np.int64)
    return np.vstack(points), np.array(faces, np.int64)


def timber_roof(base, length, width, height, shape, pitch, overhang, structure, spacing, rafter_depth, series,
                lengths, tie_beams, truss, truss_joints, what, name=None) -> Data:
    """The node Timber roof: the roof, its shape and its frame; its openings and what goes on top come after it."""
    spec = dict(base=base, length=_number(length), width=_number(width), height=_number(height), shape=shape,
                pitch=_number(pitch), overhang=_number(overhang), structure=structure, spacing=_number(spacing),
                series=series, depth=rafter_depth, lengths=lengths, ties=tie_beams, truss=truss, joints=truss_joints,
                holes=(), on_top="none", top_spacing=None)
    return _roof_data(spec, what, ROOF_WHAT_ALONE, name)


def _roof_of(given) -> dict:
    """What a Timber roof (or a Roof openings or a Roof covering after it) says of its roof, to build it again."""
    spec = getattr(given, "timber_roof", None)
    if spec is None:
        raise ShapeError(tr("«roof» takes a roof: connect the output of a Timber roof (or of a Roof openings or a "
                            "Roof covering after it)."))
    return dict(spec)


def roof_openings(roof, skylights, skylight_width, skylight_length, dormers, dormer_width, dormer_height, dormer_roof,
                  dormer_pitch, what, name=None) -> Data:
    """The node Roof openings: the skylights and the dormers of a roof, added to those it already has."""
    spec = _roof_of(roof)   # (the input; the module roof is not used here)
    holes = _roof_openings(skylights, skylight_width, skylight_length, dormers, dormer_width, dormer_height,
                           dormer_roof, dormer_pitch)
    if not holes:
        raise ShapeError(tr("Roof openings needs points: in «skylights», where the middle of each skylight goes; in "
                            "«dormers», the middle of the front wall of each dormer."))
    spec["holes"] = tuple(spec["holes"]) + tuple(holes)
    return _roof_data(spec, what, ROOF_WHAT, name)


def roof_covering(roof, on_top, top_spacing, what, name=None) -> Data:
    """The node Roof covering: what goes on the rafters or the trusses of a roof."""
    spec = _roof_of(roof)   # (the input; the module roof is not used here)
    if spec["structure"] not in ("rafters", "trusses"):
        raise ShapeError(tr("Nothing goes on top of the shape of a roof alone: choose rafters or trusses in "
                            "«structure» of its Timber roof."))
    spec.update(on_top=on_top, top_spacing=top_spacing)
    return _roof_data(spec, what, ROOF_WHAT, name)


def _roof_data(spec, what, offered, name) -> Data:
    """What a roof node gives: its pieces, its lines or its faces, as «what» says; and its roof, for the next one."""
    data = _roof_shown(spec, what, offered, name)
    data.timber_roof = spec
    return data


def _roof_shown(spec, what, offered, name) -> Data:
    if what not in offered:
        raise ShapeError(tr("«what» can be: {options}.").format(options=", ".join(tr(q) for q in offered)))
    roofs = build_roof(**spec)
    shape, structure = spec["shape"], spec["structure"]
    with_rafters = structure in ("rafters", "trusses")
    shapes = [r.shape for r in roofs] if with_rafters else roofs
    listed = None
    if with_rafters:
        whole = rafters.Rafters(pieces=[p for r in roofs for p in r.pieces],
                                axes=[x for r in roofs for x in r.axes])
        listed = parts.framing(whole.pieces, roofs[0].board, roofs[0].stock)

    def done(data):
        return _listed(data, listed) if listed is not None else data
    if what == "glass":
        polygons = [g for r in roofs for g in getattr(r, "glass", [])] if with_rafters else []
        if not polygons:
            raise ShapeError(tr("This roof has no skylights nor dormers: points in «skylights» or «dormers»."))
        points, faces = _faces(polygons)
        return done(Data(points, (), name, kind=kind_mesh(faces, topology=False)))
    if what in ROOF_PIECES or what in ("axes", "truss drawings"):
        if not with_rafters:
            raise ShapeError(tr("This roof has no pieces: choose rafters or trusses in «structure»."))
        if what == "truss drawings":
            if structure != "trusses":
                raise ShapeError(tr("This roof has no trusses: choose trusses in «structure»."))
            lines = truss_drawings(roofs, whole)
            most = max(len(x) for x in lines)
            flat = np.array([np.vstack([x, np.repeat(x[-1:], most - len(x), axis=0)]) for x in lines])
            return done(Data(np.dstack([flat, np.zeros(flat.shape[:2])]), ("line",), name, kind=CURVE))
        if what == "axes":
            return done(Data(np.array([[a, b] for _, a, b in whole.axes], float), ("member",), name, kind=CURVE))
        if not whole.of(*ROOF_PIECES[what]):
            if what == "on top":
                raise ShapeError(tr("Nothing goes on top of this roof: choose purlins, battens or sheathing in «on "
                                    "top»."))
            raise ShapeError(tr("This roof has no {what}.").format(what=tr(what)))
        points, faces = _bodies(whole, ROOF_PIECES[what])
        data = done(Data(points, (), name, kind=kind_mesh(faces, topology=False)))
        data.ifc_parts = _ifc_framing(whole, ROOF_PIECES[what])
        data.ifc_whole = ("roof", "HIP_ROOF" if shape == "hipped" else "GABLE_ROOF")   # (Tensela 1.1.4 on)
        return data
    if what in ROOF_LINES:
        lines = [(a, b) for r in shapes for kind, a, b in r.lines if kind in ROOF_LINES[what]]
        if not lines:
            raise ShapeError(tr("This roof has no {what}.").format(what=tr(what)))
        return done(Data(np.array(lines, float).reshape(-1, 2, 3), ("line",), name, kind=CURVE))
    polygons = []
    for k, r in enumerate(shapes):
        if what in ("slopes", "slopes and gables"):
            polygons += [poly for _, poly in r.slopes]
        if what in ("gables", "slopes and gables"):
            polygons += [poly for _, poly in (roofs[k].gables if with_rafters else r.gables)]
    if not polygons:
        raise ShapeError(tr("This roof has no gables: choose gabled in «shape».") if what == "gables"
                         else tr("This roof has no slopes."))
    points, faces = _faces(polygons)
    return done(Data(points, (), name, kind=kind_mesh(faces, topology=False)))


def truss_drawings(roofs, whole) -> list[np.ndarray]:
    """Each truss of its own kind flat on the ground, beside the roof, in elevation: the outline of each piece with
    its mark (and its plates), its name and how many, and below, its span between the outer faces of the walls, in
    centimetres. In rows, left to right. The lines, in 2D."""
    lines = []
    corners = np.vstack([p[6]["body"][0][:, :2] for p in whole.pieces]) if whole.pieces else np.zeros((1, 2))
    x0, y0 = corners[:, 0].max() + 2.0, corners[:, 1].max()
    x, row = x0, 0
    kinds = {}
    for k, r in enumerate(roofs):
        for number, t in enumerate(r.trusses, 1):
            mine = [p for p in r.pieces if p[6].get("truss") == number]
            drawn = []
            for p in mine:
                if p[0] in ("gusset plate", "nail plate") and p[6]["side"] != t.faces[0]:
                    continue
                drawn.append((p[0], p[6]["mark"], tuple((round(u, 3), round(z - t.height, 3))
                                                         for u, z in p[6]["profile"])))
            # alike: the same pieces by their marks, the same span to the centimetre
            same = (round(round(t.heel_b - t.heel_a, 4) * 100), tuple(sorted((kind, mark) for kind, mark, _ in drawn)))
            if same not in kinds:
                kinds[same] = [t, 0, tuple(sorted(drawn))]
            kinds[same][1] += 1
    tall = max((max(z for _, _, q in key for _, z in q) for _, _, key in kinds.values()), default=1.0)
    for n, (t, count, key) in enumerate(kinds.values(), 1):
        lo = min(u for _, _, q in key for u, _ in q)
        hi = max(u for _, _, q in key for u, _ in q)
        if x > x0 and x + (hi - lo) > x0 + 16.0:
            x, row = x0, row + 1
        base = y0 - row * (tall + 1.4)
        for kind, mark, q in key:
            pts = np.array([[x + u - lo, base + z] for u, z in q])
            lines.append(np.vstack([pts, pts[:1]]))
            if kind in ("gusset plate", "nail plate"):
                continue
            size = min(np.ptp(pts[:, 0]), np.ptp(pts[:, 1]))
            h = min(0.08, 0.6 * size)
            if h >= 0.012:
                c = pts.mean(axis=0)
                lines += _label(str(mark), h, c[0], c[1], upright=np.ptp(pts[:, 1]) > np.ptp(pts[:, 0]))
        name = tr("truss {n}").format(n=n)
        lines += _label(f"{name}   x {count}", 0.16, x + (hi - lo) / 2, base + tall + 0.3)
        a, c = x + t.heel_a - lo, x + t.heel_b - lo
        lines += _label(str(round(round(t.heel_b - t.heel_a, 4) * 100)), 0.06, (a + c) / 2, base - 0.22)
        lines.append(np.array([[a, base - 0.34], [c, base - 0.34]]))
        for end in (a, c):
            lines.append(np.array([[end, base - 0.30], [end, base - 0.38]]))
        x += (hi - lo) + 0.8
    return lines


def open_house(window) -> None:
    """Extensions → Timber: open the house: a new project (unnamed: saving it asks where)."""
    window.open_(Path(__file__).with_name("house.tela"), as_new=True)


def open_house_l(window) -> None:
    """Extensions → Timber: open the house in L: a new project."""
    window.open_(Path(__file__).with_name("house-l.tela"), as_new=True)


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
                   "A house of one level in timber frame with its roof in trusses, and beside it the same one in "
                   "CLT, to compare", icon="timber")
    tensela.action("Timber: open the house in L (roof in rafters)", open_house_l,
                   "A house in L, its roof hipped in rafters with a valley, a dormer and a skylight, and battens on "
                   "top", icon="timber")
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

    tensela.node(
        "Timber roof", "Fabrication",
        (Input("base", None,
               help="the plan of the walls under it, their axes on it: a closed curve, of any angles (a Rectangle; an "
                    "L, a T or a U from a Curve through points with smooth off) · each closed curve, its own roof · "
                    "empty: a rectangle of the length and width below, like a Timber frame with nothing in its base"),
         Input("length", 6.0, single=True, help="along x, in metres, to the axes of the walls",
               visible_if=lambda e: e.get("base") is None),
         Input("width", 4.0, single=True, help="along y, in metres, to the axes of the walls",
               visible_if=lambda e: e.get("base") is None),
         Input("height", 2.44, single=True,
               help="where the roof bears, in metres: the top of the walls (2.44, the height of a Timber frame as "
                    "it comes) · the rafters sit on it with their birdsmouth"),
         Input("shape", ROOF_SHAPES[0], single=True, options=ROOF_SHAPES,
               help="hipped: every side of the plan with its slope, a hip over each outer corner and a valley over "
                    "each inner one (four slopes on a rectangle) · gabled: the short ends are walls up to the ridge "
                    "(the short sides of a rectangle, the tips of the wings of an L, a T or a U)"),
         Input("pitch", 30.0, single=True,
               help="of every slope, in degrees · 15 to 20 for sheet metal, 30 to 45 for tiles"),
         Input("overhang", 0.4, single=True,
               help="how far the roof reaches out of the line of the walls, in metres, along every side · 0.40 to "
                    "0.60 are the usual ones · 0: no eaves"),
         Input("structure", ROOF_STRUCTURES[0], single=True, options=ROOF_STRUCTURES,
               help="rafters: the ridge, the hips and the valleys, the rafters and the jack rafters, each with its "
                    "cuts, its birdsmouth on the top of the walls; the roof is the top of the rafters · trusses: a "
                    "truss wherever a span is whole, from wall to wall, its bottom chord on the walls; the hipped "
                    "ends and the corners in rafters, on a raised plate as high as the bottom chords · shape only: "
                    "its slopes through the line of the walls at their height, for a CLT roof or a study of the sun"),
         Input("spacing", 0.6, single=True,
               help="of the rafters or the trusses, in metres, from axis to axis · 0.40 or 0.60 for rafters, 0.60 "
                    "or 1.20 for trusses",
               visible_if=lambda e: e.get("structure", ROOF_STRUCTURES[0]) != "shape only"),
         Input("rafter_depth", None,
               help="empty: from the longest rafter, a twenty-fourth of it, in the depths that are sold (a rule of "
                    "thumb, not a calculation; with trusses, half of it, as each top chord is held in its middle, and "
                    "the depth of the studs while it is enough); the ridge, the hips and the valleys a size deeper · "
                    "a number, in metres: your own",
               visible_if=lambda e: e.get("structure", ROOF_STRUCTURES[0]) != "shape only"),
         Input("series", SERIES[0], single=True, options=SERIES,
               help="the width of the rafters, the depth of the walls under them and the lengths they are sold in, "
                    "like those of a Timber frame",
               visible_if=lambda e: e.get("structure", ROOF_STRUCTURES[0]) != "shape only"),
         Input("lengths", None,
               help="empty: those of the series · a list of numbers: the lengths your sawmill sells, in metres",
               visible_if=lambda e: e.get("structure", ROOF_STRUCTURES[0]) != "shape only"),
         Input("tie_beams", TIES[0], single=True, options=TIES,
               help="between each pair of rafters across the ridge, nailed beside them · ceiling joists: on the top "
                    "of the walls, from wall to wall, so the rafters do not push the walls out · collar ties: a third "
                    "of the way down from the top · none",
               visible_if=lambda e: e.get("structure", ROOF_STRUCTURES[0]) == "rafters"),
         Input("truss", TRUSSES[0], single=True, options=TRUSSES,
               help="its webs, between the chords · Fink: a W, the usual one in houses · Howe: posts, and diagonals "
                    "up towards the middle · Pratt: posts, and diagonals down towards the middle · king post: a post "
                    "in the middle and two struts, for short spans · Howe and Pratt with four panels, six over 8 m",
               visible_if=lambda e: e.get("structure", ROOF_STRUCTURES[0]) == "trusses"),
         Input("truss_joints", JOINTS[0], single=True, options=JOINTS,
               help="at each joint, on both sides of the truss · gusset plates: of plywood or OSB, 15 mm, nailed · "
                    "nail plates: of steel, pressed in at the workshop",
               visible_if=lambda e: e.get("structure", ROOF_STRUCTURES[0]) == "trusses"),
         Input("what", ROOF_WHAT[0], single=True, options=ROOF_WHAT_ALONE,
               help="every piece: in 3D · rafters, trusses, ridge, hips and valleys, ties, gable studs, joint plates: "
                    "only those, to give each its own colour · truss drawings: each truss of its own kind flat beside "
                    "the roof, its pieces numbered, to take to the workshop · axes: the lines of the pieces, for a "
                    "Pipe or the Bar analysis · slopes: "
                    "a mesh of flat faces (to give a material, for the sun, or the roof of CLT panels) · gables: the "
                    "walls of the ends, up to the slopes · lines: ridges, hips, valleys, verges and eaves · ridges, "
                    "hips, valleys, eaves: only those")),
        "timber roof", timber_roof,
        "A roof on the plan of the walls: every slope at the same pitch and out to the overhang. Hipped, on any "
        "plan: a hip over each outer corner, a valley over each inner one of an L, a T or a U, and the ridges where "
        "the slopes meet on top; or gabled, its short ends walls. In rafters: the ridge, the hips and the valleys a "
        "size deeper, the rafters every 60 cm with their birdsmouth on the walls, the jack rafters of every length "
        "cut at the angle of the hip or the valley, the ceiling joists or the collar ties, and the studs of the "
        "gables. In trusses: Fink, Howe, Pratt or king post, every 60 cm or 1.20 m, with gusset plates or nail "
        "plates at the joints and a drawing of each one; the hipped ends and the corners in rafters, as on site. "
        "Its skylights and dormers come with a Roof openings after it, and what goes on top with a Roof covering. "
        "In the list, the cuts at the ends of each piece and the metal hangers it hangs on. "
        "Move the pitch or the plan and everything follows. Its slopes are flat faces: they take a "
        "material, a study of the sun or the panels of a CLT roof. To design and to count, not a structural "
        "calculation: an engineer checks it before it is built.",
        icon="timber")

    tensela.node(
        "Roof openings", "Fabrication",
        (Input("roof", None,
               help="a Timber roof (or a Roof openings or a Roof covering after it): the roof it goes on, as it "
                    "is"),
         Input("skylights", None,
               help="a point on the roof, in plan, for each one: where its middle goes (a Point; its height does "
                    "not matter) · the rafters it cuts end on a double header above and below it, a double trimmer "
                    "rafter on each side · with trusses, the trusses in its way give way to rafters, as on site"),
         Input("skylight_width", 0.8,
               help="of each skylight, along the eaves, in metres · one number for all, or a list · as wide as the "
                    "eaves and as long as the slope, a strip along the ridge or down the slope"),
         Input("skylight_length", 1.2,
               help="of each skylight, down the slope (on it), in metres · one number for all, or a list"),
         Input("dormers", None,
               help="a point on the roof, in plan, for each one: the middle of its front wall · it stands on a hole "
                    "framed like that of a skylight: its front wall, with its window, on the lower header, its "
                    "cheek walls on the trimmers, and its own roof"),
         Input("dormer_width", 1.4,
               help="of each dormer, between the axes of its cheek walls, in metres · one number for all, or a "
                    "list"),
         Input("dormer_height", 1.1,
               help="of the front wall of each dormer, in metres, from the slope to the top of its top plate · its "
                    "window, as wide and as tall as the wall lets · one number for all, or a list"),
         Input("dormer_roof", DORMER_SHAPES[0], single=True, options=DORMER_SHAPES,
               help="two slopes: its ridge out to the front, meeting the roof in two valleys, its jack rafters there "
                    "on valley boards laid on the slope · one slope: its rafters from the front wall up to the upper "
                    "header, their tops flush with the roof, at a lower pitch"),
         Input("dormer_pitch", None,
               help="of its roof, in degrees · empty: two slopes, the roof's; one slope, 15° (at least 5° less than "
                    "the roof's)"),
         Input("what", ROOF_WHAT[0], single=True, options=ROOF_WHAT,
               help="every piece: the whole roof, in 3D · rafters, trusses, ridge, hips and valleys, ties, gable "
                    "studs, joint plates: only those · openings: the trimmers and headers of the skylights and "
                    "dormers, and the dormers themselves · on top: the purlins, the battens or the sheets · glass: "
                    "the glass of the skylights and of the windows of the dormers, to give it its material · truss "
                    "drawings, axes, slopes, gables, lines: as in a Timber roof")),
        "timber roof", roof_openings,
        "Skylights and dormers on a Timber roof, each at a point. The rafters they cut end on double headers, with "
        "double trimmers on each side; with trusses, the trusses in their way give way to rafters, as on site. Each "
        "dormer stands on its hole, with its front wall and its window, its cheek walls and its roof of two slopes "
        "or one. Its output is the whole roof with them: hide the Timber roof before it, and put a Roof covering "
        "after it for what goes on top.",
        icon="timber")

    tensela.node(
        "Roof covering", "Fabrication",
        (Input("roof", None,
               help="a Timber roof (or a Roof openings or a Roof covering after it): the roof it goes on, as it "
                    "is"),
         Input("on_top", ON_TOP[0], single=True, options=ON_TOP,
               help="what goes on the rafters or the trusses, on every slope and on the roofs of the dormers · "
                    "purlins: across the slope, for sheet metal · battens: for tiles · sheathing: sheets of plywood "
                    "or OSB, their ends on the rafters · each cut where the slopes meet, and around the skylights and "
                    "the dormers · none"),
         Input("top_spacing", None,
               help="of the purlins or the battens, from axis to axis up the slope, in metres, the most it can be "
                    "(they are spread evenly from the eaves to the ridge) · empty: 0.90 for purlins, 0.34 for "
                    "battens (the gauge of a clay tile)",
               visible_if=lambda e: e.get("on_top", ON_TOP[0]) in ("purlins", "battens")),
         Input("what", ROOF_WHAT[0], single=True, options=ROOF_WHAT,
               help="every piece: the whole roof, in 3D · rafters, trusses, ridge, hips and valleys, ties, gable "
                    "studs, joint plates: only those · openings: the trimmers and headers of the skylights and "
                    "dormers, and the dormers themselves · on top: the purlins, the battens or the sheets · glass: "
                    "the glass of the skylights and of the windows of the dormers, to give it its material · truss "
                    "drawings, axes, slopes, gables, lines: as in a Timber roof")),
        "timber roof", roof_covering,
        "What goes on top of a Timber roof: purlins for sheet metal, battens for tiles or sheets of plywood or OSB, "
        "on every slope and on the roofs of the dormers, cut where the slopes meet and around the skylights. Its "
        "output is the whole roof with them: hide the roof before it. Two of them on one roof, to compare.",
        icon="timber")
