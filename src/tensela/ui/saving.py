"""Asking where to save something that comes in several formats (a sketch, a cutting file, the nodes, a template).

The system's window does not change the name when another format is chosen in its list: «plan.svg» stays so, and it
asks about overwriting a file of the other format. So the name goes without its extension, the format chosen gives it,
and whether to replace a file is asked here, once its name is known.
"""
from __future__ import annotations

import re
from pathlib import Path

from PySide6.QtWidgets import QFileDialog, QMessageBox

from ..language import tr


def _extension(filter_: str) -> str:
    """The extension of a format of the list: «SVG in layers (*.svg)» → «.svg», in any language."""
    found = re.search(r"\*(\.\w+)", filter_ or "")
    return found.group(1).lower() if found else ""


def with_extension(filepath: str, chosen: str, filters: list[str], first: str | None = None) -> str:
    """The file with the extension of its format. Another format chosen in the list wins over what the name says (it
    may be that of a file picked there); if the list was not touched, an extension written by hand wins («plan.svg»)."""
    known = [_extension(f) for f in filters]
    first = _extension(first or filters[0])
    wanted = _extension(chosen)
    wanted = wanted if wanted in known else first
    stem, dot, written = filepath.rpartition(".")
    written = f".{written.lower()}" if dot else ""
    if written not in known:
        return filepath + wanted                         # («house 1.5» keeps its «.5»)
    return filepath if written == wanted or wanted == first else stem + wanted


def ask_where(parent, title: str, suggested: str, filters: list[str], first: str | None = None) -> str:
    """Where to save, with the extension of the format chosen; "" if it was cancelled. `suggested`: without it."""
    filepath, chosen = QFileDialog.getSaveFileName(parent, title, suggested, ";;".join(filters), first or filters[0],
                                                   options=QFileDialog.Option.DontConfirmOverwrite)
    if not filepath:
        return ""
    target = Path(with_extension(filepath, chosen, filters, first))
    # What comes in several files is saved as «name_1», «name_2»…: those count too.
    there = next((f for f in (target, target.with_name(f"{target.stem}_1{target.suffix}")) if f.exists()), None)
    if there is not None and QMessageBox.question(
            parent, title, tr('“{name}” already exists. Replace it?').format(name=there.name)
    ) != QMessageBox.StandardButton.Yes:
        return ""
    return str(target)
