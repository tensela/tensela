"""The list of pieces of a Timber frame, a Timber floor or some CLT panels: each piece by its mark, its section, its
length, how many and their volume; the whole sheets of the sheathing; and what to buy, each piece from the shortest
length that is sold and fits it. The cuts at both ends of each piece, in degrees from square, and the metal hangers
the pieces hang on, by kind and size. For CLT, each panel with its thickness, its layers and its volume. The totals in
m³, to compare a frame with CLT; to CSV or to a spreadsheet."""
from __future__ import annotations

import csv
import io
import math

import numpy as np

from tensela import language
from tensela.language import comma, tr

#: The columns of the list.
COLUMNS = ("Piece", "Mark", "Section (mm)", "Length (m)", "Cuts (°)", "Quantity", "m³")


def _mm(x: float) -> int:
    return int(round(x * 1000))


#: The plates at the joints of the trusses: counted, not bought by the length.
PLATES = ("gusset plate", "nail plate")
#: The metal hangers: square to what carries it, or at an angle (a jack rafter against a hip).
HANGERS = ("joist hanger", "skewed hanger")
#: The short pieces of a roof that die against a hip or a valley, each end there on a skewed hanger (and a trimmer
#: rafter that ends against one).
JACKS = ("jack rafter", "valley jack", "cripple jack")


def cuts(piece) -> tuple:
    """How the two ends of a piece are cut, each (as seen on its broad side, as seen on its narrow side), in degrees
    from square: a rafter's plumb cut shows its pitch on its side; a jack rafter's cheek cut, on its top too."""
    kind, length, centre, along, across, sizes, info = piece
    body = info.get("body")
    if body is None or "axis" not in info:
        return ((0.0, 0.0), (0.0, 0.0))
    q = np.asarray(body[0], float)
    tris = [(f[0], f[i], f[i + 1]) for f in body[1] for i in range(1, len(f) - 1)]
    if not tris:
        return ((0.0, 0.0), (0.0, 0.0))
    t = np.asarray(tris)
    a, b, c = q[t[:, 0]], q[t[:, 1]], q[t[:, 2]]
    cross = np.cross(b - a, c - a)
    area = np.linalg.norm(cross, axis=1)
    ok = area > 1e-12
    normal = cross[ok] / area[ok][:, None]
    area, mid = area[ok] / 2, ((a + b + c) / 3)[ok]
    start, end = (np.asarray(x, float) for x in info["axis"])
    e = end - start
    if np.linalg.norm(e) < 1e-9:
        return ((0.0, 0.0), (0.0, 0.0))
    e = e / np.linalg.norm(e)
    side = np.abs(normal @ e) < 0.05                    # the faces along it: the broadest is its side
    if not side.any():
        return ((0.0, 0.0), (0.0, 0.0))
    sums: dict[tuple, float] = {}
    for n, x in zip(normal[side], area[side]):
        key = tuple(np.round(n, 3))
        sums[key] = sums.get(key, 0.0) + x
    ew = np.array(max(sums, key=sums.get))
    ew = ew - e * (ew @ e)
    ew = ew / np.linalg.norm(ew)
    ez = np.cross(e, ew)
    reach = np.max(np.stack([a, b, c], axis=1)[ok] @ e, axis=1), np.min(np.stack([a, b, c], axis=1)[ok] @ e, axis=1)
    out = []
    for sign, outward in ((-1, -e), (1, e)):
        far = reach[1] if sign > 0 else -reach[0]       # how far each face reaches out at this end
        facing = (normal @ outward > 0.05) & (far >= far.max() - 0.002)
        if not facing.any():
            out.append((0.0, 0.0))
            continue
        # of the faces at the end, the plane that covers most of the end of the piece
        cover: dict[tuple, float] = {}
        for k in np.flatnonzero(facing):
            key = tuple(np.round(normal[k], 3))
            cover[key] = cover.get(key, 0.0) + area[k] * float(normal[k] @ outward)
        n = np.array(max(cover, key=cover.get))
        n = n / np.linalg.norm(n)
        along_n = float(n @ outward)
        seen_side = math.degrees(math.atan2(abs(float(n @ ez)), along_n))
        seen_top = math.degrees(math.atan2(abs(float(n @ ew)), along_n))
        out.append(tuple(round(x * 2) / 2 for x in (seen_side, seen_top)))
    return tuple(out)


def hangers(pieces) -> dict[tuple, int]:
    """How many hangers of each kind and size: (kind, (width, depth)) → how many. A jack rafter hangs on a skewed one
    at each end against a hip or a valley; a piece cut by an opening, on a square one at the header; and the pieces
    that say so (the headers, the tail joists of a floor, the hips on a girder truss)."""
    out: dict[tuple, int] = {}

    def add(kind, w, d, n=1):
        if n:
            key = (kind, (round(float(w), 4), round(float(d), 4)))
            out[key] = out.get(key, 0) + n
    for kind, _, _, _, _, sizes, info in pieces:
        w, d = sizes[1], sizes[2]
        if kind in JACKS or kind == "trimmer rafter":
            add("skewed hanger", w, d, sum(1 for k in tuple(info.get("cut", ()))[:2] if abs(k) > 0.01))
        if info.get("split"):
            add("joist hanger", w, d)
        for name, ww, dd in info.get("hangers", ()):
            add(name, ww, dd)
    return out


def framing(pieces, board, stock) -> list[dict]:
    """The rows of a frame, a floor or a roof: its pieces by mark (with their cuts), its whole sheets, its hangers,
    and what to buy."""
    out, by_mark, sheets = [], {}, set()
    for piece in pieces:
        kind, length, _, _, _, sizes, info = piece
        if kind == "sheet":
            sheets.add(info.get("sheet"))
            continue
        mark = info.get("mark")
        row = by_mark.get(mark)
        if row is None:
            a, b = sorted(sizes[1:])
            row = by_mark[mark] = {"piece": kind, "mark": str(mark), "section": (a, b), "length": float(length),
                                   "quantity": 0, "volume": 0.0, "group": "pieces",
                                   "cuts": cuts(piece) if kind not in PLATES else None}
        row["quantity"] += 1
        row["volume"] += float(sizes[0] * sizes[1] * sizes[2])
    out += sorted(by_mark.values(), key=lambda r: int(r["mark"]) if r["mark"].isdigit() else 0)
    if sheets and board:
        w, h, t = board
        out.append({"piece": "sheet", "mark": "", "section": (w, h, t), "length": None, "quantity": len(sheets),
                    "volume": len(sheets) * w * h * t, "group": "pieces"})
    for (kind, section), n in sorted(hangers(pieces).items(), key=lambda x: (HANGERS.index(x[0][0]), x[0][1])):
        out.append({"piece": kind, "mark": "", "section": section, "length": None, "quantity": n, "volume": 0.0,
                    "group": "hangers"})
    for (section, length), n in sorted(to_buy([r for r in by_mark.values() if r["piece"] not in PLATES],
                                              stock).items()):
        out.append({"piece": "to buy", "mark": "", "section": section, "length": length, "quantity": n,
                    "volume": n * length * section[0] * section[1], "group": "buy"})
    return out


#: What a saw cut takes, in metres.
KERF = 0.003


def to_buy(rows, stock) -> dict[tuple, int]:
    """How many of each length that is sold, for each section: the longest pieces first, each in a length already
    started where it fits, else in a new one, the shortest that fits it; and each one, at the end, the shortest that
    holds what was cut from it."""
    lengths = sorted(stock)
    by_section: dict[tuple, list] = {}
    for r in rows:
        key = tuple(round(x, 4) for x in r["section"])
        by_section.setdefault(key, []).extend([r["length"]] * r["quantity"])
    out: dict[tuple, int] = {}
    for section, pieces in by_section.items():
        bars = []                                       # [length, used]
        for piece in sorted(pieces, reverse=True):
            bar = next((b for b in bars if b[0] - b[1] >= piece + KERF - 1e-9), None)
            if bar is None:
                # (longer than any that is sold: as it is, to the millimetre)
                fits = next((s for s in lengths if s >= piece - 1e-6), math.ceil(piece * 1000 - 1e-6) / 1000)
                bar = [fits, 0.0]
                bars.append(bar)
            bar[1] += piece + KERF
        for length, used in bars:
            fits = next((s for s in lengths if s >= used - KERF - 1e-6), length)
            out[(section, fits)] = out.get((section, fits), 0) + 1
    return out


def panels(clt_panels, layers) -> list[dict]:
    """The rows of some CLT panels: each one by its name."""
    return [{"piece": p.kind, "mark": p.name, "section": (p.thickness, layers(p.thickness)), "length": p.size,
             "quantity": 1, "volume": p.volume, "group": "panels"} for p in clt_panels]


def totals(rows) -> tuple[int, float, float]:
    """How many pieces, their m³, and the m³ to buy, the whole sheets with them (0 if there is nothing to buy)."""
    used = [r for r in rows if r["group"] not in ("buy", "hangers")]
    bought = [r for r in rows if r["group"] == "buy"]
    sheets = [r for r in used if r["piece"] == "sheet"]          # bought whole, as they are
    return (sum(r["quantity"] for r in used), round(sum(r["volume"] for r in used), 3),
            round(sum(r["volume"] for r in bought + sheets), 3) if bought else 0.0)


def number(x, digits: int = 2) -> str:
    """A number as the person reads it: with the decimal comma of their language."""
    return "—" if x is None else comma(f"{x:.{digits}f}")


def _section(row) -> str:
    s = row["section"]
    if row["group"] == "panels":
        return tr("{thickness} · {layers} layers").format(thickness=_mm(s[0]), layers=s[1])
    if len(s) == 3:                                     # a whole sheet: width × length × thickness
        return f"{_mm(s[0])} × {_mm(s[1])} × {comma(f'{s[2] * 1000:g}')}"
    return f"{_mm(s[0])} × {_mm(s[1])}"


def _length(row) -> str:
    x = row["length"]
    if x is None:
        return ""
    if isinstance(x, tuple):
        return f"{number(x[0])} × {number(x[1])}"
    return number(x)


def _cuts(row) -> str:
    """The cuts at its two ends («30 · 30/45»: as seen on its side, and on its top where that is not square); empty
    if both are square."""
    c = row.get("cuts")
    if not c or all(x == 0 for end in c for x in end):
        return ""

    def one(end):
        side, top = end
        return comma(f"{side:g}") if top == 0 else f"{comma(f'{side:g}')}/{comma(f'{top:g}')}"
    return " · ".join(one(end) for end in c)


def _first_capital(text: str) -> str:
    return text[:1].upper() + text[1:]


def table_rows(rows) -> list[list[str]]:
    """The list as texts, a row per piece (and per length to buy), the totals last."""
    out = []
    for r in rows:
        out.append([_first_capital(tr(r["piece"])), r["mark"], _section(r), _length(r), _cuts(r), str(r["quantity"]),
                    "" if r["group"] == "hangers" else number(r["volume"], 3)])
    pieces, used, bought = totals(rows)
    out.append([tr("Total"), "", "", "", "", str(pieces), number(used, 3)])
    if bought:
        out.append([tr("Total to buy"), "", "", "", "", "", number(bought, 3)])
    return out


def csv_separator() -> str:
    """«;» where the decimals are written with a comma (so a spreadsheet reads both), «,» elsewhere."""
    return ";" if language.LANGUAGE == "es" else ","


def as_text(rows, separator: str = "\t") -> str:
    """The list as text (tabs, to paste in a spreadsheet) or CSV (with «,» or «;»)."""
    output = io.StringIO()
    writer = csv.writer(output, delimiter=separator, lineterminator="\n")
    writer.writerow([tr(c) for c in COLUMNS])
    writer.writerows(table_rows(rows))
    return output.getvalue()
