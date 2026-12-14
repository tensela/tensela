"""The list of pieces of a scaffold: each kind of piece, its length, how many and how much they weigh, to order them
from a supplier or to price them. The weights are those of the series' table, piece by piece; where the table has
none, it says so (nothing is made up)."""
from __future__ import annotations

import csv
import io

from tensela import language
from tensela.language import comma, tr

#: The pieces, in the order a supplier lists them.
ORDER = ("vertical", "horizontal", "u horizontal", "diagonal", "platform", "toe board", "bracket", "tube", "coupler",
         "adjustable base", "collar")
#: A tube of the system (48.3 × 3.2 mm, steel): kg per metre, for the tubes with couplers.
TUBE_KG_PER_M = 3.56
#: The columns of the list.
COLUMNS = ("Piece", "Length (m)", "Quantity", "kg each", "kg")


def rows(scaffold, table) -> list[tuple]:
    """(piece, length or None, quantity, kg each or None), grouped by piece and length."""
    tally: dict[tuple, int] = {}
    for kind, nominal, *_ in scaffold.members:
        key = (kind, round(float(nominal), 2))
        tally[key] = tally.get(key, 0) + 1
    for kind, nominal, *_ in scaffold.slabs:
        key = (kind, round(float(nominal), 2))
        tally[key] = tally.get(key, 0) + 1
    tubes = sum(n for (kind, _), n in tally.items() if kind == "tube")
    if tubes:
        tally[("coupler", None)] = 2 * tubes
    if scaffold.feet:
        tally[("adjustable base", None)] = len(scaffold.feet)
        tally[("collar", None)] = len(scaffold.feet)
    out = [(kind, length, n, weight(kind, length, table)) for (kind, length), n in tally.items()]
    out.sort(key=lambda r: (ORDER.index(r[0]) if r[0] in ORDER else len(ORDER), -(r[1] or 0)))
    return out


def weight(kind: str, length, table) -> float | None:
    """The kg of one piece, from the table of its series (a tube, by its length); None where the series gives none."""
    weights = table.get("weight", {})
    if kind == "tube":
        return round(length * TUBE_KG_PER_M, 1)
    if kind == "adjustable base":
        return weights.get("base")
    if kind == "collar":
        return weights.get("collar")
    by_length = weights.get(kind)
    return by_length.get(round(float(length), 2)) if isinstance(by_length, dict) and length is not None else None


def totals(list_) -> tuple[int, float, bool]:
    """How many pieces, how many kg (of those with a weight), and whether some have none."""
    pieces = sum(r[2] for r in list_)
    kg = sum(r[2] * r[3] for r in list_ if r[3] is not None)
    return pieces, round(kg, 1), any(r[3] is None for r in list_)


def number(x, digits: int = 2) -> str:
    """A number as the person reads it: with the decimal comma of their language."""
    if x is None:
        return "—"
    return comma(f"{x:.{digits}f}")


def _first_capital(text: str) -> str:
    return text[:1].upper() + text[1:]


def table_rows(list_) -> list[list[str]]:
    """The list as texts, a row per piece, the totals last."""
    out = [[_first_capital(tr(kind)), number(length) if length is not None else "", str(n), number(each, 1),
            number(n * each, 1) if each is not None else "—"] for kind, length, n, each in list_]
    pieces, kg, missing = totals(list_)
    out.append([tr("Total"), "", str(pieces), "", number(kg, 1) + (" *" if missing else "")])
    return out


def csv_separator() -> str:
    """«;» where the decimals are written with a comma (so a spreadsheet reads both), «,» elsewhere."""
    return ";" if language.LANGUAGE == "es" else ","


def as_text(list_, separator: str = "\t") -> str:
    """The list as text (tabs, to paste in a spreadsheet) or CSV (with «,» or «;»)."""
    output = io.StringIO()
    writer = csv.writer(output, delimiter=separator, lineterminator="\n")
    writer.writerow([tr(c) for c in COLUMNS])
    writer.writerows(table_rows(list_))
    if totals(list_)[2]:
        writer.writerow([tr("* Without the pieces the series has no weight for.")])
    return output.getvalue()
