"""Packaging: the boxes a printer, an online shop or a designer asks for, by their code. The measures of what has to
go in give the die-cut blank (the cut and the creases, each on its layer of the cutting file) and the box folding in
3D, as it is put together by hand.

    a node     Carton (Fabrication): style (the slotted box, the tuck end cartons, the mailer), length, width,
               height, measured inside or outside, thickness; what: dieline, cut, creases, folded (with its moment,
               which the ▶ of the panel plays), bleed, safe area, names; copies, side by side, to lay on sheets
    an export  Dieline for the printer (SVG): the cut, the creases, the bleed, the safe area and the names of the
               faces, each on its layer, an empty layer for the art and the measures under it
    an action  Packaging: open an example
"""
from __future__ import annotations

import numpy as np

from tensela.data import Data, ShapeError
from tensela.geometry import CLOSED_CURVE, CURVE
from tensela.language import tr
from tensela.meshes import kind_mesh
from tensela.nodes import Input

from . import folding, printing
from .blanks import STYLES, TUCKED, USUAL

WHAT = ("dieline", "cut", "creases", "folded", "bleed", "safe area", "names")
#: What lies flat, and can come in copies side by side.
FLAT = ("dieline", "cut", "creases", "bleed", "safe area", "names")
MEASURED = ("inside", "outside")


def _number(value) -> float:
    return float(np.asarray(getattr(value, "values", value), float).ravel()[0])


def _lines(lines: list[np.ndarray], level: str, name, kind, starts: dict | None = None) -> Data:
    """Lines on the ground, all as long as the longest (the last point repeated), as one Data."""
    more = max(len(r) for r in lines)
    lines = [np.column_stack([r, np.zeros(len(r))]) for r in lines]
    lines = [np.vstack([q, np.repeat(q[-1:], more - len(q), axis=0)]) for q in lines]
    return Data(np.stack(lines), (level,), name, starts=starts, kind=kind)


def _pieces(copies: list[list[np.ndarray]], name) -> Data:
    """Pieces to cut, each its outline and then its holes, as Lay flat reads them: one level «carton», and with
    holes a second one, «contour»."""
    closed = [[np.vstack([r, r[:1]]) for r in piece] for piece in copies]
    if all(len(piece) == 1 for piece in closed):
        return _lines([piece[0] for piece in closed], "carton", name, CLOSED_CURVE, {"carton": 1})
    contours = max(len(piece) for piece in closed)
    points = max(len(r) for piece in closed for r in piece)
    table = np.zeros((len(closed), contours, points, 3))
    for i, piece in enumerate(closed):
        for k in range(contours):
            r = piece[min(k, len(piece) - 1)]
            table[i, k, :, :2] = np.vstack([r, np.repeat(r[-1:], points - len(r), axis=0)])
    counts = Data(np.array([len(piece) for piece in closed]), ("carton",))
    return Data(table, ("carton", "contour"), name, {"contour": counts}, {"carton": 1}, kind=CLOSED_CURVE)


def _said(face: str) -> str:
    return tr(face)


def carton(style, length, width, height, measured, thickness, what, moment, copies, glue_flap, tuck, bleed,
           safe_area, name=None) -> Data:
    """The node: a box by its style and measures, as its die-cut blank or folded."""
    if style not in STYLES:
        raise ShapeError(tr("The style can be: {options}.").format(options=", ".join(tr(s) for s in STYLES)))
    if what not in WHAT:
        raise ShapeError(tr("«what» can be: {options}.").format(options=", ".join(tr(q) for q in WHAT)))
    if measured not in MEASURED:
        raise ShapeError(tr("It can be measured: {options}.").format(options=", ".join(tr(q) for q in MEASURED)))
    length, width, depth = _number(length), _number(width), _number(height)
    thickness, glue_flap, tuck = _number(thickness), _number(glue_flap), _number(tuck)
    bleed, safe_area = _number(bleed), _number(safe_area)
    copies = int(round(_number(copies)))
    if not 1 <= copies <= 200:
        raise ShapeError(tr("The copies go from 1 to 200."))
    if bleed < 0 or safe_area < 0:
        raise ShapeError(tr("The bleed and the safe area cannot be below 0."))
    if min(length, width, depth) <= 0:
        raise ShapeError(tr("A box needs a length, a width and a height above 0."))
    if thickness < 0:
        raise ShapeError(tr("The board's thickness cannot be below 0 (0 takes the usual one for the style)."))
    if glue_flap < 0:
        raise ShapeError(tr("The glue flap cannot be below 0 (0 takes the usual one for the style)."))
    if tuck < 0:
        raise ShapeError(tr("The tuck cannot be below 0 (0 takes the usual one)."))
    usual_thickness, usual_glue = USUAL[style]
    thickness = thickness or usual_thickness
    too_small = tr("Measured outside, the box is too small for its board: nothing would fit inside.")
    if measured == "outside" and min(length, width) <= 2 * thickness or measured == "outside" and \
            depth <= 4 * thickness:
        raise ShapeError(too_small)
    if usual_glue is not None:                 # a style with a glue flap
        inside_width = width - 2 * thickness if measured == "outside" else width
        glue_flap = glue_flap or min(usual_glue, 0.8 * inside_width)     # the usual one, if it fits in the side
        if glue_flap >= inside_width:          # it is glued inside the last wall, a side: it has to fit in it
            raise ShapeError(tr("The glue flap is as wide as the side it is glued inside ({width}): it would stick "
                                "out of the box.").format(width=f"{inside_width:g}"))
    if tuck and tuck >= depth:
        raise ShapeError(tr("The tuck is as long as the box is high: it would not go in."))
    try:
        blank = STYLES[style](length, width, depth, thickness, glue_flap, tuck, measured=measured)
    except ValueError:                         # what is left inside its boards, measured outside
        raise ShapeError(too_small) from None
    if what == "folded":
        moment = float(np.clip(_number(moment), 0.0, 1.0))
        points, faces = folding.folded(blank, moment, thickness)
        result = Data(points, (), name, kind=kind_mesh(faces))
    else:
        result = _flat(blank, what, copies, bleed, safe_area, name)
    result.packaging = _for_the_printer(blank, style, thickness, bleed, safe_area)
    if what in ("dieline", "folded"):
        result.net = _net(blank, result, what, copies, result.packaging)
    return result


def _net(blank, result: Data, what: str, copies: int, info: dict):
    """Where each corner of each face lies on the page of the dieline for the printer: the art drawn there goes with
    its panel as the box folds (Image on faces, «on its flat net»). None with a Tensela older than 1.1.6."""
    try:
        from tensela.nets import Net
    except ImportError:
        return None
    from .export import page
    corners, bare = [], []
    if what == "dieline":                      # each copy with the same art
        corners = [p.outline for _ in range(copies) for p in blank.panels]
    else:
        for p in blank.panels:                 # as `folded` gives its faces: the printed side, the back, the edges
            ring, after = p.outline, np.roll(p.outline, -1, axis=0)
            corners += [ring[::-1], ring] + [np.array([a, b, b, a]) for a, b in zip(ring, after)]
            bare += [False] + [True] * (1 + len(ring))
    # The name of each face as it reads on the closed box, with its front towards whoever looks. (`folded` turns the
    # box over about y: what goes up in the blank's frame is −z.)
    closed = folding.moves(blank, 1.0)
    turned = {p.face: closed[p.name][:3, :3] for p in blank.panels if p.face}
    names = []
    for face, outline in info["faces"]:
        up = np.array([0.0, 0.0, -1.0])
        if abs(turned[face][2, 2]) > 0.7:                      # the lid and the bottom: away from the front
            up = -turned["front"][:, 2]
        way = up @ turned[face]
        turn = float(np.degrees(np.arctan2(way[1], way[0]))) - 90.0
        across, high = np.ptp(outline, axis=0) if abs(way[1]) > abs(way[0]) else np.ptp(outline, axis=0)[::-1]
        names.append((0, (face, 0), (outline.min(axis=0) + outline.max(axis=0)) / 2, turn,
                      float(min(0.18 * high, 0.09 * across))))
    return Net(np.vstack(corners), page(info), np.array(bare) if bare else None, info["cut"], info["creases"], names)


def _flat(blank, what: str, copies: int, bleed: float, safe_area: float, name) -> Data:
    """What lies flat on the ground, in `copies` side by side (to lay on sheets with Lay flat)."""
    every = np.vstack([p.outline for p in blank.panels])
    step = float(np.ptp(every[:, 0])) * 1.1 + 2 * bleed
    if what == "dieline":
        points, faces = folding.flat(blank)
        n = len(points)
        points = np.vstack([points + [k * step, 0.0, 0.0] for k in range(copies)])
        faces = [tuple(i + k * n for i in f) for k in range(copies) for f in faces]
        return Data(points, (), name, kind=kind_mesh(faces))
    if what == "cut":
        return _pieces(printing.side_by_side(folding.cut(blank), copies, step), name)
    if what == "creases":
        lines, level, kind, operation = folding.creases(blank), "crease", CURVE, "score"
    elif what == "names":
        lines, level, kind, operation = printing.names(blank, _said), "stroke", CURVE, "engrave"
    elif what == "bleed":
        lines, level, kind, operation = printing.bleed(blank, bleed), "edge", CLOSED_CURVE, "sheet"
    else:
        lines, level, kind, operation = printing.safe(blank, safe_area), "face", CLOSED_CURVE, "sheet"
        if not lines:
            raise ShapeError(tr("The safe area leaves nothing of the faces: make it smaller."))
    if kind is CLOSED_CURVE:
        lines = [np.vstack([r, r[:1]]) for r in lines]
    result = _lines([r for copy in printing.side_by_side(lines, copies, step) for r in copy], level, name, kind)
    # In the cutting file: the creases marked, the names engraved, and the bleed and the safe area left out (they are
    # for the art: a sheet line, not cut).
    result.operation = operation
    return result


def _for_the_printer(blank, style: str, thickness: float, bleed: float, safe_area: float) -> dict:
    """What the export «Dieline for the printer» draws, carried by every result of the node (one box: no copies)."""
    cut = folding.cut(blank)
    return {"style": style, "thickness": thickness, "inside": blank.inside, "outside": blank.outside,
            "cut": cut, "creases": folding.creases(blank), "bleed": printing.bleed(blank, bleed),
            "safe": printing.safe(blank, safe_area), "faces": [(p.face, p.outline) for p in blank.panels if p.face],
            "measures": printing.measures(blank, cut), "bleed width": bleed, "safe width": safe_area}


def register(tensela):
    tensela.icon("carton", "packaging/carton.svg")
    tensela.node(
        "Carton", "Fabrication",
        (Input("style", next(iter(STYLES)), single=True, options=tuple(STYLES),
               help="the box, by its everyday name and its code (what the printer understands): slotted box (FEFCO "
                    "0201): the shipping box, four walls and flaps that meet in the middle · tuck end cartons "
                    "(ECMA): the ones of pharmacies and cosmetics, of card, a lid with its tuck at each end; reverse: "
                    "the lids hang from opposite walls; straight: both from the back · mailer box (FEFCO 0427): the "
                    "box of the online shops, in one piece and with no glue, its sides doubled and locked into the "
                    "base, a lid with its tuck"),
         Input("length", 0.30, single=True, help="of the front"),
         Input("width", 0.20, single=True, help="of the side"),
         Input("height", 0.15, single=True, help="from the bottom to the lid"),
         Input("measured", "inside", single=True, options=MEASURED,
               help="inside: what has to go in (how a box is usually ordered) · outside: how much room it takes"),
         Input("thickness", 0.0, single=True,
               help="of the board: it moves the creases so the measures hold · 0: the usual one for the style (4 mm "
                    "for the slotted box, 0.5 mm for the cartons, 1.5 mm for the mailer) · card: 0.3 to 0.6 mm; E "
                    "flute: 1.5 mm; single wall corrugated: 3 to 4 mm; double wall: 6 to 7 mm"),
         Input("what", "dieline", single=True, options=WHAT,
               help="dieline: its panels, flat, seen from the printed side · cut: what is cut through (the outline "
                    "with its slots) · creases: where it folds, to mark · folded: the box, up to its moment, with "
                    "the thickness of its board · bleed: how far the art goes past the cut · safe area: where the "
                    "texts can go, in from the creases and the cut · names: the name of each face, to engrave"),
         Input("moment", 1.0, single=True,
               help="0: flat · 1: closed · in between, on its way, in the order of putting it together (the ▶ of "
                    "the panel plays it from 0 to 1)",
               visible_if=lambda e: e.get("what", "dieline") == "folded"),
         Input("copies", 1, single=True,
               help="how many, side by side: to lay them on sheets with Lay flat (the cut), and their creases and "
                    "names with Marks on pieces",
               visible_if=lambda e: e.get("what", "dieline") in FLAT),
         Input("glue_flap", 0.0, single=True, advanced=True,
               help="how wide the glue flap is (the one glued inside the last wall to close the tube) · 0: the usual "
                    "one for the style (35 mm on corrugated, 15 mm on card; less on a narrow box) · it has to be "
                    "narrower than the side it is glued inside",
               visible_if=lambda e: USUAL.get(e.get("style", next(iter(STYLES))), (0, None))[1] is not None),
         Input("tuck", 0.0, single=True, advanced=True,
               help="how long the tuck is (the part of the lid that goes in behind the wall) · 0: on the cartons, "
                    "about a third of the width, from 10 to 25 mm; on the mailer, half the height",
               visible_if=lambda e: e.get("style") in TUCKED),
         Input("bleed", 0.003, single=True, advanced=True,
               help="how far the art goes past the cut, so a cut a little off never leaves a white edge: 3 mm is "
                    "what printers ask for"),
         Input("safe_area", 0.003, single=True, advanced=True,
               help="how far in from the creases and the cut the texts and logos stay, so neither a crease nor the "
                    "cut touches them: 3 to 5 mm")),
        "carton", carton,
        "A box by its code, from the measures of what has to go in: its die-cut blank, ready for the cutting file "
        "(the cut and the creases, each on its layer), and the box folding in 3D, in the order it is put together. "
        "The thickness of the board moves the creases so the measures hold.",
        icon="carton")
    from . import export
    tensela.export("Dieline for the printer", ".svg", export.dieline,
                   "The cut, the creases, the bleed, the safe area and the names of the faces of each Carton shown, "
                   "each on its layer, with an empty layer to draw the art on and the measures under it.")
    tensela.action("Packaging: open an example", export.open_example,
                   "A mailer box: folding with its moment, and its cut laid on a sheet with its creases and names.",
                   icon="carton")
