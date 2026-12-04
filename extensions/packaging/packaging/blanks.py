"""The flat blank of a box: its panels, the creases between them and the order in which they fold.

A blank is drawn seen from its printed side (the outside of the box), on the ground (x, y), in the units of the
project. Each panel hangs from another by a crease, except the first one (the one the box stands on), and folds in
its stretch of the moment, so the folding reads as it is done by hand.

The thickness, with one rule told in the manual: the board is drawn centred on the crease of each wall, so between
two creases of a wall there is the inside measure plus one thickness; the flaps that close the bottom and the lid lie
in two layers, the big ones outside and the small ones inside, so the depth takes two thicknesses more.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np


@dataclass
class Panel:
    """A piece of the blank between creases (a wall, a flap): its outline (anticlockwise, seen from the printed side),
    its name, the panel it hangs from and the crease it turns about (two points), how many degrees it turns (always
    towards the inside of the box), when (from, to: parts of the moment) and where its board lies, in thicknesses
    towards the inside of the box (from, to): 0 is the crease."""

    name: str
    outline: np.ndarray
    parent: str | None = None
    crease: np.ndarray | None = None
    angle: float = 90.0
    when: tuple[float, float] = (0.0, 1.0)
    layer: tuple[float, float] = (-0.5, 0.5)
    #: Degrees it turns past its angle in the middle of its stretch, and back by its end: the bend a hand gives a tuck
    #: so it slides in behind the wall without catching it.
    bend: float = 0.0
    #: The face of the box it is, for the printer (its name on the dieline): front, rear, left side, right side, top,
    #: bottom; empty for the flaps and tabs.
    face: str = ""


@dataclass
class Blank:
    """The panels of a box (the first one, the one it stands on), the cuts inside it (holes) and its slits: thin
    shapes taken out of the outline, where a crease is cut through instead of marked (the friction locks of a tuck)."""

    panels: list[Panel]
    cuts: list[np.ndarray] = field(default_factory=list)
    slits: list[np.ndarray] = field(default_factory=list)
    #: The outside measures of the folded box (length, width, depth), to say it.
    outside: tuple[float, float, float] = (0.0, 0.0, 0.0)
    #: And the inside ones.
    inside: tuple[float, float, float] = (0.0, 0.0, 0.0)

    def panel(self, name: str) -> Panel:
        return next(p for p in self.panels if p.name == name)


def rectangle(x0: float, y0: float, x1: float, y1: float) -> np.ndarray:
    return np.array([[x0, y0], [x1, y0], [x1, y1], [x0, y1]], float)


def segment(a, b) -> np.ndarray:
    return np.array([a, b], float)


def anticlockwise(outline) -> np.ndarray:
    """The outline turning anticlockwise (seen from the printed side), as the cut needs it."""
    outline = np.asarray(outline, float)
    x, y = outline[:, 0], outline[:, 1]
    return outline if np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1)) > 0 else outline[::-1].copy()


def _walls(a: float, b: float, d: float, root: int, root_name: str, tube: tuple, stand: tuple) -> list[Panel]:
    """The four walls in a row (front, right side, back, left side), from x = 0, `d` high. The wall `root` hangs from
    the panel `root_name` (it stands the box up, in `stand`); the others round into a tube from it, in `tube`."""
    xs = np.cumsum([0.0, a, b, a, b])
    panels = []
    for i, wall in enumerate(WALLS):
        x0, x1 = xs[i], xs[i + 1]
        if i == root:
            parent, crease, when = root_name, None, stand        # its crease is the root's, set by the style
        elif i < root:
            parent, crease, when = WALLS[i + 1], segment((x1, 0.0), (x1, d)), tube
        else:
            parent, crease, when = WALLS[i - 1], segment((x0, 0.0), (x0, d)), tube
        panels.append(Panel(wall, rectangle(x0, 0.0, x1, d), parent, crease, 90.0, when, (-0.5, 0.5),
                            face=FACES[wall]))
    return panels


def _glue_flap(glue: float, d: float, t: float, when: tuple) -> Panel:
    """On the free side of the front, its ends cut back so it clears the flaps; it goes inside the last wall."""
    ends = min(t + glue * np.tan(np.radians(15.0)), d / 4)
    outline = np.array([[0.0, t], [0.0, d - t], [-glue, d - ends], [-glue, ends]])
    return Panel("glue flap", outline, "front", segment((0.0, d - t), (0.0, t)), 90.0, when, (0.5, 1.5))


def _first(panels: list[Panel], name: str) -> list[Panel]:
    """The panel the box stands on, first, hanging from nothing."""
    first = next(p for p in panels if p.name == name)
    first.parent, first.crease = None, None
    return [first] + [p for p in panels if p is not first]


def slotted_box(length: float, width: float, depth: float, thickness: float, glue: float, tuck: float = 0.0,
                measured: str = "inside") -> Blank:
    """The slotted box (FEFCO 0201), the shipping box of always: four walls in a row (length, width, length, width)
    with a glue flap on the first one, and four flaps above and below, each half the width, so the big ones meet in
    the middle; between flap and flap, a slot as wide as the board.

    In the order of putting it together: the walls round into a tube (lying on the first wall), the small flaps of
    the bottom go in, the tube stands up while the big ones close under it, and then the lid, the small flaps first.
    """
    t = thickness
    if measured == "outside":                  # a wall each side takes 2 t; the bottom and the lid, 2 layers each
        length, width, depth = length - 2 * t, width - 2 * t, depth - 4 * t
    a, b = length + t, width + t               # between the creases of each wall
    d = depth + 2 * t
    flap = b / 2
    xs = np.cumsum([0.0, a, b, a, b])          # the creases between walls: 0, a, a + b, 2a + b, 2a + 2b
    big = {"front", "back"}
    panels = _walls(a, b, d, 0, "bottom front", (0.0, 0.40), (0.55, 0.70))
    panels[0].crease = segment((0.0, 0.0), (a, 0.0))
    # The flaps: half a slot in from each side that has a neighbour (the outer ends of the row stay whole).
    for i, wall in enumerate(WALLS):
        x0 = xs[i] + (t / 2 if i > 0 else 0.0)
        x1 = xs[i + 1] - (t / 2 if i < 3 else 0.0)
        layer = (-1.0, 0.0) if wall in big else (0.0, 1.0)
        bottom_when = (0.40, 0.55) if wall not in big else (0.55, 0.70)
        top_when = (0.70, 0.85) if wall not in big else (0.85, 1.0)
        bottom = Panel(f"bottom {wall}", rectangle(x0, -flap, x1, 0.0), wall, segment((x1, 0.0), (x0, 0.0)), 90.0,
                       bottom_when, layer)
        top = Panel(f"top {wall}", rectangle(x0, d, x1, d + flap), wall, segment((x0, d), (x1, d)), 90.0, top_when,
                    layer)
        panels += [bottom, top]
    panels.append(_glue_flap(glue, d, t, (0.0, 0.40)))
    # The first panel is the one the box stands on: the big flap under the front.
    return Blank(_first(panels, "bottom front"), [], [], (length + 2 * t, width + 2 * t, depth + 4 * t),
                 (length, width, depth))


def _tuck(x0: float, x1: float, y: float, deep: float, up: bool, steps: int = 4) -> np.ndarray:
    """A tuck from (x0, y) to (x1, y), `deep` long, upwards or downwards, its tip corners rounded so it slides in."""
    r = min(0.5 * deep, 0.25 * (x1 - x0))
    s = 1.0 if up else -1.0
    ring = [(x0, y), (x1, y)]
    for k in range(steps + 1):                                  # the corner by x1, then the one by x0
        u = np.radians(90.0 * k / steps)
        ring.append((x1 - r + r * np.cos(u), y + s * (deep - r + r * np.sin(u))))
    for k in range(steps + 1):
        u = np.radians(90.0 + 90.0 * k / steps)
        ring.append((x0 + r + r * np.cos(u), y + s * (deep - r + r * np.sin(u))))
    ring = np.array(ring)
    keep = np.r_[True, np.linalg.norm(np.diff(ring, axis=0), axis=1) > 1e-12]
    return anticlockwise(ring[keep])


def tuck_end(length: float, width: float, depth: float, thickness: float, glue: float, tuck: float = 0.0,
             measured: str = "inside", reverse: bool = True) -> Blank:
    """The tuck end carton (ECMA), the one of pharmacies and cosmetics: four walls in a row with a glue flap; at each
    end a lid with its tuck, which goes in behind the opposite wall, and two small dust flaps from the sides, under
    the lid. `reverse`: the lids hang from opposite walls (the top one from the back, the bottom one from the front),
    so the blanks nest on the sheet; if not, both from the back.

    The tuck's crease is cut through at its ends (the friction lock): its shoulders hold on the dust flaps, so the
    lid stays closed. Put together as it arrives from the printer, glued: the tube opens, the dust flaps of the bottom
    go in, the lid closes with its tuck, and then the top the same way.
    """
    t = thickness
    if measured == "outside":
        length, width, depth = length - 2 * t, width - 2 * t, depth - 4 * t
    a, b = length + t, width + t
    d = depth + 2 * t
    xs = np.cumsum([0.0, a, b, a, b])
    deep = tuck if tuck > 0 else float(np.clip(0.35 * b, 0.010, 0.025))
    dust = min(0.45 * length, 0.75 * b)
    lock = min(0.003, 0.1 * length)                            # how far the friction lock cuts along the crease
    clear = min(0.001, 0.05 * b)                               # the dust flaps, off the walls: the tuck slides by
    bottom_wall = 0 if reverse else 2
    panels = _walls(a, b, d, bottom_wall, "bottom lid", (0.0, 0.35), (0.45, 0.60))
    slits = []
    for end, wall, when in (("bottom", bottom_wall, (0.45, 0.60)), ("top", 2, (0.75, 0.95))):
        x0, x1 = xs[wall] + t / 2, xs[wall + 1] - t / 2        # the lid, between the side walls
        up = end == "top"
        y0, y1 = (d, d + b) if up else (-b, 0.0)
        near, far = (y0, y1) if up else (y1, y0)               # its crease on the wall, and the one of its tuck
        lid = Panel(f"{end} lid", rectangle(x0, y0, x1, y1), WALLS[wall], segment((x0, near), (x1, near)), 90.0,
                    when, (-1.0, 0.0), face=end)
        tx0, tx1 = x0 + t, x1 - t                               # inside the side walls
        flap = Panel(f"{end} tuck", _tuck(tx0, tx1, far, deep, up), lid.name,
                     segment((tx0 + lock, far), (tx1 - lock, far)), 90.0, when, (0.5, 1.5), bend=50.0)
        panels += [lid, flap]
        slits += [rectangle(x0 - t, far - t / 2, tx0 + lock, far + t / 2),
                  rectangle(tx1 - lock, far - t / 2, x1 + t, far + t / 2)]
        if end == "bottom":
            panels[bottom_wall].crease = lid.crease
        dust_when = (0.35, 0.45) if end == "bottom" else (0.65, 0.75)
        for side in (1, 3):                                     # the dust flaps, from the sides
            d0, d1 = xs[side] + 1.5 * t + clear, xs[side + 1] - 1.5 * t - clear
            taper = min(0.3 * dust, 0.25 * (d1 - d0))
            yb, yt = (d, d + dust) if up else (0.0, -dust)
            outline = anticlockwise([(d0, yb), (d1, yb), (d1 - taper, yt), (d0 + taper, yt)])
            panels.append(Panel(f"{end} dust flap, {WALLS[side]}", outline, WALLS[side],
                                segment((d0, yb), (d1, yb)), 90.0, dust_when, (0.0, 1.0)))
    panels.append(_glue_flap(glue, d, t, (0.0, 0.35)))
    return Blank(_first(panels, "bottom lid"), [], slits, (length + 2 * t, width + 2 * t, depth + 4 * t),
                 (length, width, depth))


def straight_tuck_end(*args, **kwargs) -> Blank:
    return tuck_end(*args, **kwargs, reverse=False)


def mailer(length: float, width: float, depth: float, thickness: float, glue: float = 0.0, tuck: float = 0.0,
           measured: str = "inside") -> Blank:
    """The die-cut mailer (FEFCO 0427), the box of the online shops, in one piece and with no glue: a base, the front
    and the back with their ears, the sides doubled (each rolls over the ears and locks with two tabs into slots in
    the base), and a lid with two side flaps and a tuck that goes in behind the front.

    Across a side, from the outside in: the outer side, the ear, the inner side, the side flap of the lid, each one a
    thickness; so between the sides there is the inside length plus five thicknesses.

    In the order of putting it together: the front and the back rise, their ears go in, the sides rise and roll over
    them, one and then the other (the tabs into their slots), the side flaps of the lid fold, and the lid closes with
    its tuck.
    """
    t = thickness
    if measured == "outside":                  # the outside: two doubled sides with the ears, one board each end
        length, width, depth = length - 6 * t, width - 2 * t, depth - 2 * t
    if min(length, width, depth) <= 0:
        raise ValueError("too small")
    a, b = length + 5 * t, width + t           # the base, between its creases
    d = depth + t / 2                          # the walls, from the base's crease to the lid's
    inner = d - t                              # the inner side: from the roll down to just over the base
    c = t / 4                                  # a little room, so a board slides by another
    ear = 0.4 * b
    deep = tuck if tuck > 0 else min(0.5 * depth, 0.4 * width)
    panels = [Panel("base", rectangle(0.0, 0.0, a, b), layer=(-0.5, 0.5), face="bottom")]
    cuts = []
    rise, ears, sides, flaps, lid_when = (0.0, 0.12), (0.12, 0.25), (0.25, 0.40), (0.65, 0.75), (0.75, 0.97)
    roll = {"left": (0.40, 0.52), "right": (0.52, 0.64)}       # one side and then the other, as by hand
    panels.append(Panel("front", rectangle(0.0, -d, a, 0.0), "base", segment((a, 0.0), (0.0, 0.0)), 90.0, rise,
                        face="front"))
    panels.append(Panel("back", rectangle(0.0, b, a, b + d), "base", segment((0.0, b), (a, b)), 90.0, rise,
                        face="rear"))
    taper = min(0.3 * ear, 0.3 * d)
    for wall, y0, y1, top in (("front", -d + t, -t, -d + t), ("back", b + t, b + d - t, b + d - t)):
        for side, x_end, out in (("left", 0.0, -1.0), ("right", a, 1.0)):
            far = x_end + out * ear
            low = y1 if top == y0 else y0                       # the end of the ear by the base
            outline = [(x_end, low), (x_end, top), (far - out * taper, top),
                       (far, top + (taper if top == y0 else -taper)), (far, low)]
            panels.append(Panel(f"ear, {wall} {side}", anticlockwise(outline), wall,
                                segment((x_end, y0), (x_end, y1)), 90.0, ears, (0.5, 1.5)))
    tab = min(0.15 * b, 0.03)
    for side, x_end, out in (("left", 0.0, -1.0), ("right", a, 1.0)):
        x_top = x_end + out * d                                 # the roll
        x_free = x_top + out * inner
        lo, hi = sorted((x_end, x_top))
        outer = Panel(f"{side} side", rectangle(lo, t / 2, hi, b - t / 2), "base",
                      segment((x_end, t / 2), (x_end, b - t / 2)), 90.0, sides, face=f"{side} side")
        lo, hi = sorted((x_top, x_free))
        inside = Panel(f"{side} side, inside", rectangle(lo, t / 2 + c, hi, b - t / 2 - c), outer.name,
                       segment((x_top, t / 2), (x_top, b - t / 2)), 180.0, roll[side], (-2.5, -1.5))
        panels += [outer, inside]
        for k, middle in enumerate((0.25 * b, 0.75 * b)):        # its tabs, through the base
            lo, hi = sorted((x_free, x_free + out * 1.5 * t))
            panels.append(Panel(f"{side} side, tab {k + 1}", rectangle(lo, middle - tab / 2, hi, middle + tab / 2),
                                inside.name, segment((x_free, middle - tab / 2), (x_free, middle + tab / 2)), 0.0,
                                roll[side], (-2.5, -1.5)))
            near = 1.5 * t - c if side == "left" else a - 2.5 * t - c
            cuts.append(rectangle(near, middle - tab / 2 - c, near + t + 2 * c, middle + tab / 2 + c))
    # The lid, from the back; its side flaps go down inside the inner sides, cut round where the lid's hinge would
    # make them catch the front as it closes.
    y_lid = b + d
    panels.append(Panel("lid", rectangle(0.0, y_lid, a, y_lid + b), "back", segment((0.0, y_lid), (a, y_lid)), 90.0,
                        lid_when, (-1.0, 0.0), face="top"))
    reach = b - 1.5 * t - c                                    # up to the tuck, from the hinge
    start = t / 2 + c
    flap = min(0.5 * d, 0.6 * reach)
    ring = [(start, 0.0), (reach, 0.0)]
    for k in range(1, 5):                                       # the round, by the front
        u = np.arcsin(flap / reach) * k / 4
        ring.append((reach * np.cos(u), reach * np.sin(u)))
    ring.append((start + min(0.3 * flap, 0.2 * reach), flap))
    for side, x_end, out in (("left", 0.0, -1.0), ("right", a, 1.0)):
        outline = [(x_end + out * h, y_lid + q) for q, h in ring]
        panels.append(Panel(f"lid flap, {side}", anticlockwise(outline), "lid",
                            segment((x_end, y_lid), (x_end, y_lid + b)), 90.0, flaps, (2.5, 3.5)))
    x0, x1 = 3.5 * t + c, a - 3.5 * t - c                       # clear of the lid's side flaps
    panels.append(Panel("tuck", _tuck(x0, x1, y_lid + b, deep, True), "lid", segment((x0, y_lid + b),
                        (x1, y_lid + b)), 90.0, lid_when, (0.5, 1.5), bend=50.0))
    return Blank(panels, cuts, [], (length + 6 * t, width + 2 * t, depth + 2 * t), (length, width, depth))


WALLS = ["front", "right side", "back", "left side"]
#: The name of each wall as a face of the box, for the printer («rear»: the back of a pack).
FACES = {"front": "front", "right side": "right side", "back": "rear", "left side": "left side"}

STYLES = {"slotted box (FEFCO 0201)": slotted_box,
          "reverse tuck end carton (ECMA A20.20.03.01)": tuck_end,
          "straight tuck end carton (ECMA A20.20.03.03)": straight_tuck_end,
          "mailer box (FEFCO 0427)": mailer}

#: The board and the glue flap each style is usually made with (a thickness or a glue flap of 0 takes these); None:
#: the style has no glue flap.
USUAL = {"slotted box (FEFCO 0201)": (0.004, 0.035),            # single wall corrugated
         "reverse tuck end carton (ECMA A20.20.03.01)": (0.0005, 0.015),   # card
         "straight tuck end carton (ECMA A20.20.03.03)": (0.0005, 0.015),
         "mailer box (FEFCO 0427)": (0.0015, None)}                       # E flute corrugated

#: The styles with a tuck (its length in «More settings»).
TUCKED = ("reverse tuck end carton (ECMA A20.20.03.01)", "straight tuck end carton (ECMA A20.20.03.03)",
          "mailer box (FEFCO 0427)")
