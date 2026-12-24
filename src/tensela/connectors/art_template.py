"""The template for the art: the flat net of what is shown, as an SVG at its real size, to draw on it.

Each thing on its layer: «Art» (empty: the design goes there), the names of the faces (each one the way it reads once
the piece is put together), the folds (dashed) and the cut. The whole page, saved as an image from the drawing
program, is what Image on faces takes with «on its flat net».
"""
from __future__ import annotations

from pathlib import Path
from xml.sax.saxutils import escape, quoteattr

import numpy as np

from .. import nets
from ..data import Data, ShapeError
from ..language import tr

#: The layers drawn: their colour and their dashes, in millimetres for a page of LOOK_SIZE.
CUT, FOLDS, NAMES = "#ED1C24", "#00A651", "#9A9A9A"
LOOK_SIZE = 1000.0


def gather(items: list[tuple[str, Data]]) -> list[tuple[str, nets.Net]]:
    """The nets of what is shown, each one once: those some geometry brings (a Fold net, a carton, an image already on
    its net); if none does, those of the bodies with flat faces."""
    brought = [(name, data.net) for name, data in items if getattr(data, "net", None) is not None]
    if not brought:
        for name, data in items:
            try:
                brought.append((name, nets.of(data)))
            except ShapeError:                           # a curve, a surface, a curved body: it has no net
                continue
    found: list[tuple[str, nets.Net]] = []
    for name, net in brought:
        if not any(np.allclose(net.page, other.page) and len(net.cut) == len(other.cut)
                   and all(a.shape == b.shape and np.allclose(a, b) for a, b in zip(net.cut, other.cut))
                   for _, other in found):
            found.append((name, net))
    return found


def svg(net: nets.Net, title: str = "") -> str:
    """The template of one page, in millimetres."""
    x0, y0, x1, y1 = (v * 1000 for v in net.page)
    width, height = x1 - x0, y1 - y0
    line = max(0.25, 0.25 * max(width, height) / LOOK_SIZE)       # seen on a small box and on a stand of three metres

    def points(ring) -> str:                             # (SVG goes downwards)
        return " ".join(f"{x * 1000 - x0:.3f},{y1 - y * 1000:.3f}" for x, y in np.asarray(ring)[:, :2])

    def layer(key: str, label: str, body: str, extra: str = "") -> str:
        return f'<g id="{key}" inkscape:groupmode="layer" inkscape:label={quoteattr(label)}{extra}>{body}</g>'

    names = []
    for piece, (face, which), (x, y), turn, size in net.names:
        text = tr(face) + (f" {which}" if which else "") + (f" · {piece}" if piece else "")
        cx, cy = x * 1000 - x0, y1 - y * 1000
        names.append(f'<text x="{cx:.3f}" y="{cy:.3f}" font-size="{size * 1000:.2f}" text-anchor="middle" '
                     f'dy="0.35em" transform="rotate({-turn:.3f} {cx:.3f} {cy:.3f})">{escape(text.upper())}</text>')
    body = [
        layer("art", tr("Art (draw here)"), ""),
        layer("names", tr("Names of the faces"), "".join(names),
              f' fill="{NAMES}" font-family="sans-serif" font-weight="bold"'),
        layer("folds", tr("folds").capitalize(), "".join(f'<polyline points="{points(s)}"/>' for s in net.folds),
              f' fill="none" stroke="{FOLDS}" stroke-width="{line:.3f}" stroke-dasharray="{16 * line:.3f} {8 * line:.3f}"'),
        layer("cut", tr("cut").capitalize(), "".join(f'<polygon points="{points(r)}"/>' for r in net.cut),
              f' fill="none" stroke="{CUT}" stroke-width="{line:.3f}"'),
    ]
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<svg xmlns="http://www.w3.org/2000/svg" xmlns:inkscape="http://www.inkscape.org/namespaces/inkscape" '
            f'width="{width:.3f}mm" height="{height:.3f}mm" viewBox="0 0 {width:.3f} {height:.3f}">'
            f'<title>{escape(title)}</title>' + "".join(body) + "</svg>\n")


def export_template(filepath, items: list[tuple[str, Data]], draw=None) -> list[Path]:
    """One file per different net shown (name.svg, or name_1.svg, name_2.svg…). `draw(svg text, path)`: writes it as
    an image, for a path that is not .svg (the window does it)."""
    found = gather(items)
    if not found:
        raise ShapeError(tr('Nothing visible opens flat: the template needs a closed body with flat faces (a box, a '
                            'prism, a counter), or a Fold net.'))
    path = Path(filepath)
    written = []
    for k, (name, net) in enumerate(found, start=1):
        target = path if len(found) == 1 else path.with_name(f"{path.stem}_{k}{path.suffix}")
        text = svg(net, name)
        if target.suffix.lower() == ".svg" or draw is None:
            target.write_text(text, encoding="utf-8")
        else:
            draw(text, target)
        written.append(target)
    return written
