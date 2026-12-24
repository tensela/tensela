"""The dieline for the printer: an SVG to draw the art on, as printers and designers expect it.

Each thing on its layer, from the bottom up: «Art» (empty: the design goes there), the bleed, the safe area, the
names of the faces, the creases (dashed) and the cut (solid), and under the drawing the measures (the box inside and
outside, the blank, the board it uses). In millimetres, at its real size, seen from the printed side.
"""
from __future__ import annotations

from pathlib import Path
from xml.sax.saxutils import escape, quoteattr

import numpy as np

from tensela.data import ShapeError
from tensela.language import comma, tr

#: Each layer: its colour and its dashes (in millimetres), or none.
LOOK = {"bleed": ("#00AEEF", None), "safe area": ("#EC008C", (2.0, 1.0)), "creases": ("#00A651", (4.0, 2.0)),
        "cut": ("#ED1C24", None)}
MARGIN = 10.0                       # mm around the bleed
LINE = 5.0                          # mm between the lines of the measures


def _mm(metres: float) -> str:
    text = f"{metres * 1000:.1f}"
    return comma(text[:-2] if text.endswith(".0") else text)


def _area(square_metres: float) -> str:
    return comma(f"{square_metres:.3f}")


def boxes(objects) -> list[tuple[str, dict]]:
    """The boxes among what is shown (each Carton once, whatever it shows of it)."""
    found, seen = [], set()
    for name, data, _ in objects:
        info = getattr(data, "packaging", None)
        if not info:
            continue
        key = (info["style"], tuple(info["inside"]), info["thickness"], info["bleed width"], info["safe width"])
        if key not in seen:
            seen.add(key)
            found.append((name, info))
    return found


def dieline(path, objects) -> list[Path]:
    """File → Export → Dieline for the printer: one SVG per box shown (name.svg, or name_1.svg, name_2.svg…)."""
    found = boxes(objects)
    if not found:
        raise ShapeError(tr("There is no Carton shown: turn on «Show in 3D» on one to export its dieline."))
    path = Path(path)
    written = []
    for k, (name, info) in enumerate(found, start=1):
        target = path if len(found) == 1 else path.with_name(f"{path.stem}_{k}{path.suffix}")
        target.write_text(svg(info), encoding="utf-8")
        written.append(target)
    return written


def page(info: dict) -> tuple[float, float, float, float]:
    """The page of the SVG of one box, in metres: its corners at the bottom left and at the top right."""
    every = np.vstack(info["bleed"] + info["cut"])
    (x0, y0), (x1, y1) = every.min(axis=0), every.max(axis=0)
    margin, under = MARGIN / 1000, LINE * (len(_measures(info)) + 1) / 1000
    return float(x0 - margin), float(y0 - margin - under), float(x1 + margin), float(y1 + margin)


def svg(info: dict) -> str:
    """The SVG of one box."""
    every = np.vstack(info["bleed"] + info["cut"])
    (x0, y0), (x1, y1) = every.min(axis=0) * 1000, every.max(axis=0) * 1000
    lines = _measures(info)
    left, low, right, high = page(info)
    width, height = (right - left) * 1000, (high - low) * 1000
    top = y1 + MARGIN                                       # SVG goes downwards

    def points(ring) -> str:
        return " ".join(f"{x * 1000 - x0 + MARGIN:.3f},{top - y * 1000:.3f}" for x, y in np.asarray(ring)[:, :2])

    def layer(key: str, label: str, body: str, extra: str = "") -> str:
        return (f'<g id={quoteattr(key.replace(" ", "-"))} inkscape:groupmode="layer" '
                f'inkscape:label={quoteattr(label)}{extra}>{body}</g>')

    def strokes(key: str, shapes: list[str]) -> str:
        colour, dashes = LOOK[key]
        dashed = f' stroke-dasharray="{dashes[0]} {dashes[1]}"' if dashes else ""
        return layer(key, tr(key).capitalize(), "".join(shapes),
                     f' fill="none" stroke="{colour}" stroke-width="0.25"{dashed}')

    names = []
    for face, outline in info["faces"]:
        (a, b), (c, d) = np.asarray(outline).min(axis=0) * 1000, np.asarray(outline).max(axis=0) * 1000
        w, h = c - a, d - b
        label = tr(face).upper()
        long = 0.62 * max(len(label), 1)                      # its length, at a height of 1
        along, across = min(0.18 * h, 0.75 * w / long), min(0.18 * w, 0.75 * h / long)
        size, turn = (across, -90) if across > 1.6 * along else (along, 0)      # as printing.names
        cx, cy = (a + c) / 2 - x0 + MARGIN, top - (b + d) / 2
        names.append(f'<text x="{cx:.3f}" y="{cy:.3f}" font-size="{size:.2f}" text-anchor="middle" '
                     f'dominant-baseline="central" transform="rotate({turn} {cx:.3f} {cy:.3f})">{escape(label)}</text>')
    said = "".join(f'<text x="{MARGIN:.3f}" y="{y1 - y0 + 2 * MARGIN + LINE * (i + 1):.3f}">{escape(t)}</text>'
                   for i, t in enumerate(lines))
    body = [
        layer("art", tr("Art (draw here)"), ""),
        strokes("bleed", [f'<polygon points="{points(r)}"/>' for r in info["bleed"]]),
        strokes("safe area", [f'<polygon points="{points(r)}"/>' for r in info["safe"]]),
        layer("names", tr("Names of the faces"), "".join(names),
              ' fill="#9A9A9A" font-family="sans-serif" font-weight="bold"'),
        strokes("creases", [f'<polyline points="{points(r)}"/>' for r in info["creases"]]),
        strokes("cut", [f'<polygon points="{points(r)}"/>' for r in info["cut"]]),
        layer("measures", tr("Measures"), said, ' fill="#333333" font-family="sans-serif" font-size="3.5"'),
    ]
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<svg xmlns="http://www.w3.org/2000/svg" xmlns:inkscape="http://www.inkscape.org/namespaces/inkscape" '
            f'width="{width:.3f}mm" height="{height:.3f}mm" viewBox="0 0 {width:.3f} {height:.3f}">'
            f'<title>{escape(_capital(tr(info["style"])))}</title>' + "".join(body) + "</svg>\n")


def _capital(text: str) -> str:
    return text[:1].upper() + text[1:]


def _measures(info: dict) -> list[str]:
    inside = " × ".join(_mm(v) for v in info["inside"])
    outside = " × ".join(_mm(v) for v in info["outside"])
    m = info["measures"]
    return [
        tr("{style} · board of {thickness} mm").format(style=_capital(tr(info["style"])),
                                                        thickness=_mm(info["thickness"])),
        tr("Inside: {inside} mm · outside: {outside} mm").format(inside=inside, outside=outside),
        tr("Blank: {width} × {height} mm · board: {area} m²").format(width=_mm(m["width"]), height=_mm(m["height"]),
                                                                    area=_area(m["board"])),
        tr("Bleed: {bleed} mm · safe area: {safe} mm").format(bleed=_mm(info["bleed width"]),
                                                              safe=_mm(info["safe width"])),
    ]


def open_example(window) -> None:
    """Extensions → Packaging: open an example: a new project (unnamed: saving it asks where)."""
    window.open_(Path(__file__).with_name("example.tela"), as_new=True)
