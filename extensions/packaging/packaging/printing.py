"""What the printer needs besides the cut and the creases: the bleed (how far the art goes past the cut, so a cut a
little off never leaves a white edge), the safe area (how far in from the creases and the cut the texts must stay),
the name of each face, and the measures (the sheet the blank takes and the board it uses, for the quote).

All of it in the plane of the blank, seen from its printed side, as the cut and the creases.
"""
from __future__ import annotations

import numpy as np

from .blanks import Blank


def _region(blank: Blank):
    from manifold3d import CrossSection, OpType
    return CrossSection.batch_boolean([CrossSection([p.outline.tolist()]) for p in blank.panels], OpType.Add)


def _rings(section, size: float) -> list[np.ndarray]:
    return [np.asarray(r, float) for r in section.simplify(size * 1e-9).to_polygons()]


def _area(ring: np.ndarray) -> float:
    x, y = ring[:, 0], ring[:, 1]
    return 0.5 * float(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1)))


def bleed(blank: Blank, width: float) -> list[np.ndarray]:
    """The edge of the art: the outline of the blank, out by `width` (its slots and slits filled: the art goes on
    under them)."""
    from manifold3d import JoinType
    region = _region(blank).offset(width, JoinType.Miter, 2.0)
    size = float(np.ptp(np.vstack([p.outline for p in blank.panels]), axis=0).max())
    return [r for r in _rings(region, size) if _area(r) > 0]


def safe(blank: Blank, width: float) -> list[np.ndarray]:
    """Where the texts and what must not be cut can go: each face of the box, in by `width` from its creases and its
    cut (the flaps and tabs are left out: what is printed on them is hidden)."""
    from manifold3d import CrossSection, JoinType
    out = []
    for p in blank.panels:
        if not p.face:
            continue
        inner = CrossSection([p.outline.tolist()]).offset(-width, JoinType.Miter, 2.0)
        size = float(np.ptp(p.outline, axis=0).max())
        out += [r for r in _rings(inner, size) if _area(r) > 1e-6 * size * size]
    return out


def names(blank: Blank, said) -> list[np.ndarray]:
    """The name of each face, in capitals of one stroke (to engrave, or to read on the dieline), in its middle, as
    big as fits: along the face, or turned a quarter on one clearly too narrow for it. `said(face)` gives the name in the
    language of the window."""
    from tensela.strokes import text_strokes, text_width
    lines = []
    for p in blank.panels:
        if not p.face:
            continue
        label = said(p.face).upper()
        (x0, y0), (x1, y1) = p.outline.min(axis=0), p.outline.max(axis=0)
        w, h = x1 - x0, y1 - y0
        long = text_width(label, 1.0)                  # how long it is at a height of 1
        along = min(0.18 * h, 0.75 * w / long)
        across = min(0.18 * w, 0.75 * h / long)
        tall = across > 1.6 * along                    # turned only on a face clearly narrow for it
        size = across if tall else along
        drawn = text_strokes(label, size)
        middle = np.array([(x0 + x1) / 2, (y0 + y1) / 2])
        half = np.array([text_width(label, size) / 2, size / 2])
        for stroke in drawn:
            q = np.asarray(stroke, float) - half
            if tall:                                    # read from the right, as a spine
                q = np.column_stack([-q[:, 1], q[:, 0]])
            lines.append(q + middle)
    return lines


def measures(blank: Blank, cut_rings: list[np.ndarray]) -> dict:
    """The sheet the blank takes (its width and height) and the board it uses (the area inside its cut: its outline,
    the first ring, less its holes)."""
    every = np.vstack([p.outline for p in blank.panels])
    width, height = np.ptp(every, axis=0)
    board = abs(_area(cut_rings[0])) - sum(abs(_area(r)) for r in cut_rings[1:])
    return {"width": float(width), "height": float(height), "board": float(board)}


def side_by_side(rings_of_one: list[np.ndarray], copies: int, step: float) -> list[list[np.ndarray]]:
    """`copies` of a blank's lines, one beside the other, `step` apart."""
    return [[r + [k * step, 0.0] for r in rings_of_one] for k in range(copies)]
