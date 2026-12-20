"""The series of a timber frame: the section of its studs and plates, and the lengths it is sold in. Usual values, to
change for those of each sawmill: the node also takes a section and lengths of one's own."""
from __future__ import annotations

#: Each series: the section of studs and plates (width along the wall × depth across it, in metres) and the lengths
#: the pieces are sold in (in metres), the longest one being the longest plate that can go without a joint; and the
#: sheet of its sheathing (width, height, thickness: 1.22 × 2.44 of 11.1 mm, OSB or plywood). On a roof: the purlins
#: for sheet metal and the battens for tiles (across the slope × high), and the sheets laid on the rafters (15 mm).
SERIES = {
    "45 × 95 · 2.45–6.00": {"section": (0.045, 0.095), "lengths": (2.45, 3.30, 3.60, 4.00, 4.88, 6.00),
                            "sheet": (1.22, 2.44, 0.0111), "purlin": (0.045, 0.07), "batten": (0.05, 0.025),
                            "roof sheet": (1.22, 2.44, 0.015)},
    "38 × 89 · 2.44–4.88": {"section": (0.038, 0.089), "lengths": (2.44, 3.05, 3.66, 4.27, 4.88),
                            "sheet": (1.22, 2.44, 0.0111), "purlin": (0.038, 0.064), "batten": (0.038, 0.019),
                            "roof sheet": (1.22, 2.44, 0.0159)},
}


def split(start: float, end: float, studs, longest: float, avoid=(), keep_from: float = 0.0) -> list[float]:
    """Where a plate from `start` to `end` is cut so that no piece is longer than `longest`: each joint on the centre
    of a stud (so both pieces bear on it), not on a joint of `avoid` (the plate below) nor closer to it than
    `keep_from`; the fewest pieces, and of those ways the one whose shortest piece is the longest. The cuts, in order;
    none if it fits in one piece. If there is no way (no studs where a joint can go), without `avoid`; and if not even
    so, as few cuts as can be made, as far as they reach."""
    if end - start <= longest + 1e-9:
        return []
    studs = sorted(s for s in studs if start + 1e-9 < s < end - 1e-9)
    for far in ((avoid, keep_from), ((), 0.0)):
        cuts = _fewest(start, end, studs, longest, *far)
        if cuts is not None:
            return cuts
    cuts, at = [], start                                 # no way: as far as each piece reaches
    while end - at > longest + 1e-9:
        reach = [s for s in studs if at + 1e-9 < s <= at + longest + 1e-9]
        if not reach:
            break
        at = reach[-1]
        cuts.append(at)
    return cuts


def _fewest(start, end, studs, longest, avoid, keep_from):
    allowed = [s for s in studs if all(abs(s - a) >= keep_from - 1e-9 for a in avoid)]
    points = [start, *allowed, end]
    n = len(points)
    # best[j] = (pieces, shortest piece so far, the point before) to reach point j
    best = [None] * n
    best[0] = (0, float("inf"), None)
    for j in range(1, n):
        for i in range(j - 1, -1, -1):
            run = points[j] - points[i]
            if run > longest + 1e-9:
                break
            if best[i] is None:
                continue
            candidate = (best[i][0] + 1, min(best[i][1], run), i)
            if best[j] is None or (candidate[0], -candidate[1]) < (best[j][0], -best[j][1]):
                best[j] = candidate
    if best[-1] is None:
        return None
    cuts, j = [], best[-1][2]
    while j:
        cuts.append(points[j])
        j = best[j][2]
    return sorted(cuts)
