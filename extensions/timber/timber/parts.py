"""The list of pieces of a Timber frame, a Timber floor or some CLT panels: each piece by its mark, its section, its
length, how many and their volume; the whole sheets of the sheathing; and what to buy, each piece from the shortest
length that is sold and fits it. For CLT, each panel with its thickness, its layers and its volume. The totals in m³,
to compare a frame with CLT; to CSV or to a spreadsheet."""
from __future__ import annotations

import csv
import io

from tensela import language
from tensela.language import comma, tr

#: The columns of the list.
COLUMNS = ("Piece", "Mark", "Section (mm)", "Length (m)", "Quantity", "m³")


def _mm(x: float) -> int:
    return int(round(x * 1000))


def framing(pieces, board, stock) -> list[dict]:
    """The rows of a frame or a floor: its pieces by mark, its whole sheets, and what to buy."""
    out, by_mark, sheets = [], {}, set()
    for kind, length, _, _, _, sizes, info in pieces:
        if kind == "sheet":
            sheets.add(info.get("sheet"))
            continue
        mark = info.get("mark")
        row = by_mark.get(mark)
        if row is None:
            a, b = sorted(sizes[1:])
            row = by_mark[mark] = {"piece": kind, "mark": str(mark), "section": (a, b), "length": float(length),
                                   "quantity": 0, "volume": 0.0, "group": "pieces"}
        row["quantity"] += 1
        row["volume"] += float(sizes[0] * sizes[1] * sizes[2])
    out += sorted(by_mark.values(), key=lambda r: int(r["mark"]) if r["mark"].isdigit() else 0)
    if sheets and board:
        w, h, t = board
        out.append({"piece": "sheet", "mark": "", "section": (w, h, t), "length": None, "quantity": len(sheets),
                    "volume": len(sheets) * w * h * t, "group": "pieces"})
    for (section, length), n in sorted(to_buy(by_mark.values(), stock).items()):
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
                fits = next((s for s in lengths if s >= piece - 1e-6), piece)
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
    used = [r for r in rows if r["group"] != "buy"]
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


def _first_capital(text: str) -> str:
    return text[:1].upper() + text[1:]


def table_rows(rows) -> list[list[str]]:
    """The list as texts, a row per piece (and per length to buy), the totals last."""
    out = []
    for r in rows:
        out.append([_first_capital(tr(r["piece"])), r["mark"], _section(r), _length(r), str(r["quantity"]),
                    number(r["volume"], 3)])
    pieces, used, bought = totals(rows)
    out.append([tr("Total"), "", "", "", str(pieces), number(used, 3)])
    if bought:
        out.append([tr("Total to buy"), "", "", "", "", number(bought, 3)])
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
