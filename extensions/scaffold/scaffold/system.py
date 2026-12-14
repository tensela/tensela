"""The multidirectional (rosette) scaffold system: its series of lengths, how a span is filled with bays that exist,
and how a vertical is stacked from the pieces that exist."""
from __future__ import annotations

import math

#: Rosettes on a vertical, every this many metres.
ROSETTE_STEP = 0.5
#: The lowest a collar's rosette can be over the ground (the base screwed down), and the most it adds (screwed up).
COLLAR_LOW = 0.30
COLLAR_TRAVEL = ROSETTE_STEP

#: The series of lengths: horizontals (between axes), verticals, and for each bay its diagonal (for a lift of 2.0 m:
#: the length of the piece, a little shorter than between rosettes, because it is measured without its wedges); the
#: platforms (the bays that have one, and their width), the U horizontals they hang on (where the series has them:
#: otherwise they hook on the round ones), the toe boards and the brackets; and the weights in kg of each piece.
#: Usual values of the system, to change for those of each supplier.
SERIES = {
    "0.75–2.50": {
        "horizontals": (0.75, 1.10, 1.20, 1.50, 1.80, 1.95, 2.50),
        "verticals": (0.5, 1.0, 1.5, 2.0, 2.5, 3.0),
        "diagonals": {1.10: 2.28, 1.20: 2.33, 1.95: 2.80, 2.50: 3.20},
        "platforms": (0.75, 1.20, 1.95, 2.50), "platform width": 0.30,
        "u horizontals": (),
        "brackets": (0.39, 0.73),
        "weight": {
            "horizontal": {0.75: 4.3, 1.10: 5.2, 1.20: 6.7, 1.50: 8.1, 1.80: 8.7, 1.95: 9.2, 2.50: 10.2},
            "vertical": {0.5: 2.3, 1.0: 5.2, 1.5: 7.5, 2.0: 9.8, 2.5: 12.3, 3.0: 14.4},
            "diagonal": {2.28: 8.5, 2.33: 9.1, 2.80: 10.4, 3.20: 11.8},
            "base": 5.2, "collar": 1.4,
        },
    },
    "0.73–3.07": {
        "horizontals": (0.73, 1.09, 1.57, 2.07, 2.57, 3.07),
        "verticals": (1.0, 1.5, 2.0, 2.5, 3.0, 4.0),
        "diagonals": {0.73: 2.12, 1.09: 2.25, 1.57: 2.49, 2.07: 2.81, 2.57: 3.18, 3.07: 3.58},
        "platforms": (0.73, 1.09, 1.57, 2.07, 2.57, 3.07), "platform width": 0.32,
        "u horizontals": (0.73, 1.09),
        "brackets": (0.39, 0.73, 1.09),
        "weight": {
            "horizontal": {0.73: 3.1, 1.09: 4.3, 1.57: 5.9, 2.07: 7.7, 2.57: 9.7, 3.07: 11.4},
            "u horizontal": {0.73: 3.06, 1.09: 5.70},
            "platform": {0.73: 6.0, 1.09: 8.4, 1.57: 11.9, 2.07: 15.0, 2.57: 18.2, 3.07: 21.5},
            "toe board": {0.73: 1.5, 1.09: 2.5, 1.57: 3.5, 2.07: 4.6, 2.57: 5.7, 3.07: 7.1},
            "bracket": {0.39: 3.9, 0.73: 5.3, 1.09: 12.0},
            "vertical": {1.0: 5.5, 1.5: 7.8, 2.0: 10.2, 2.5: 12.2, 3.0: 14.6, 4.0: 19.1},
            "diagonal": {2.12: 6.8, 2.25: 7.0, 2.49: 7.7, 2.81: 8.6, 3.18: 9.5, 3.58: 10.5},
            "base": 4.9, "collar": 1.4,
        },
    },
}
#: Railings over a platform, at these heights; a toe board at its edge, this high.
RAILINGS = (0.5, 1.0)
TOE_BOARD = 0.15

#: The lift the diagonals of the tables are made for.
DIAGONAL_LIFT = 2.0


def fit(span: float, lengths, at_most_two: bool = True) -> list[float]:
    """The bays that fill `span` best with the `lengths` that exist: the closest total (to the centimetre), then the
    fewest different lengths, then the fewest bays. One length repeated, or two (the odd ones spread evenly)."""
    lengths = sorted({round(float(x), 4) for x in lengths if x > 0})
    if not lengths:
        return []
    best = None
    for i, x in enumerate(lengths):
        for y in lengths[:i + 1]:                       # y <= x; y == x: a single length
            for a in range(0, int(span / x) + 2):
                rest = span - a * x
                if x == y:
                    candidates = [0]
                else:
                    b0 = max(0, round(rest / y))
                    candidates = {max(0, b0 - 1), b0, b0 + 1}
                for b in candidates:
                    n = a + b
                    if n == 0:
                        continue
                    total = a * x + b * y
                    distinct = (a > 0) + (b > 0)
                    key = (round(abs(total - span), 2), distinct, n, -x)
                    if best is None or key < best[0]:
                        best = (key, a, x, b, y)
    _, a, x, b, y = best
    return spread(a, x, b, y)


def spread(a: int, x: float, b: int, y: float) -> list[float]:
    """`a` bays of `x` and `b` of `y`, the fewer ones spread evenly among the others (one alone in the middle)."""
    if b == 0 or a == 0:
        return [x] * a + [y] * b
    many, few, n_few = (x, y, b) if a >= b else (y, x, a)
    n = a + b
    places = {int(round((i + 0.5) * n / n_few - 0.5)) for i in range(n_few)}
    return [few if k in places else many for k in range(n)]


def stack(height: float, verticals) -> list[float]:
    """The pieces of a vertical that reach `height` (a multiple of the rosette step) with the fewest pieces, the
    longest at the bottom. Raises ValueError if they cannot."""
    unit = ROSETTE_STEP
    need = round(height / unit)
    sizes = sorted({round(v / unit) for v in verticals if v > 0})
    best: list[list[int] | None] = [[]] + [None] * need
    for total in range(1, need + 1):
        for s in sizes:
            if s <= total and best[total - s] is not None:
                option = best[total - s] + [s]
                if best[total] is None or len(option) < len(best[total]):
                    best[total] = option
    if best[need] is None:
        raise ValueError(height)
    return [s * unit for s in sorted(best[need], reverse=True)]


def levels(height: float, lift: float) -> tuple[float, list[float]]:
    """The collar's rosette and the heights of the levels for a scaffold whose top level is at `height`: full lifts
    from the top down, and below them, if the collar cannot reach, one shorter lift (a multiple of the rosette step).
    All over the ground."""
    step = ROSETTE_STEP
    full = max(0, math.floor((height - COLLAR_LOW) / lift + 1e-9))
    lowest = height - full * lift                    # the first full level
    if lowest < COLLAR_LOW + COLLAR_TRAVEL - 1e-9:
        collar = lowest
        heights = [lowest + k * lift for k in range(full + 1)]
    else:
        collar = COLLAR_LOW + ((lowest - COLLAR_LOW) % step)
        if collar >= COLLAR_LOW + COLLAR_TRAVEL - 1e-9:
            collar -= step
        heights = [collar] + [lowest + k * lift for k in range(full + 1)]
    return round(collar, 6), [round(h, 6) for h in heights]


def planks(width: float, plank: float) -> int:
    """How many platforms fit side by side across `width` (a little room left for the wedges)."""
    return max(1, int((width - 0.04) / plank + 1e-9))
