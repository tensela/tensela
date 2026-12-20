"""The panel Timber: pieces (Extensions → Timber → Panel: Timber: pieces): the list of pieces of the chosen Timber
frame, Timber floor, CLT panels or Timber roof (or of the first one of the project), with its totals in m³, to save
as CSV or copy into a spreadsheet."""
from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QApplication, QFileDialog, QHBoxLayout, QHeaderView, QLabel, QPushButton, QTreeWidget,
                               QTreeWidgetItem, QVBoxLayout, QWidget)

from tensela.language import tr

from . import parts

KINDS = ("Timber frame", "Timber floor", "CLT panels", "Timber roof", "Roof openings", "Roof covering")
#: The room added to each column, in pixels, so the numbers of two columns do not run together.
ROOM = 24


class PartsPanel(QWidget):
    def __init__(self, window):
        super().__init__()
        self.window = window
        self.chosen: str | None = None
        self.list_: list | None = None
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        self.title = QLabel()
        self.title.setWordWrap(True)
        self.title.setProperty("role", "title")
        layout.addWidget(self.title)
        self.note = QLabel()
        self.note.setWordWrap(True)
        self.note.setProperty("role", "secondary")
        layout.addWidget(self.note)
        self.tree = QTreeWidget()
        self.tree.setColumnCount(len(parts.COLUMNS))
        self.tree.setHeaderLabels([tr(c) for c in parts.COLUMNS])
        self.tree.setRootIsDecorated(False)
        self.tree.setAlternatingRowColors(True)
        # Each column as wide as it needs, with room between them; then the user's to widen (or a double click on
        # the line between two headers fits it again).
        self.tree.header().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        self._fitted = None                         # (the node whose list the widths were fitted to)
        self.tree.header().setStretchLastSection(False)
        for col in range(1, len(parts.COLUMNS)):
            self.tree.headerItem().setTextAlignment(col, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        layout.addWidget(self.tree, 1)
        buttons = QHBoxLayout()
        self.save = QPushButton(tr("Save as CSV…"))
        self.save.clicked.connect(self.save_csv)
        self.copy = QPushButton(tr("Copy as text"))
        self.copy.clicked.connect(self.copy_text)
        buttons.addWidget(self.save)
        buttons.addWidget(self.copy)
        buttons.addStretch(1)
        layout.addLayout(buttons)
        self.refresh()

    def follow(self, name: str | None) -> None:
        """A node was chosen: if it is one of Timber, its list."""
        node = self._nodes().get(name) if name else None
        if node is not None and node.kind.name in KINDS:
            self.chosen = name
            self.refresh()

    def _nodes(self) -> dict:
        project = getattr(self.window, "project", None)
        return project.graph.nodes if project is not None else {}

    def _scaffold(self):
        nodes = self._nodes()
        if self.chosen in nodes and nodes[self.chosen].kind.name in KINDS:
            return self.chosen, nodes[self.chosen]
        return next(((n, node) for n, node in nodes.items() if node.kind.name in KINDS), (None, None))

    def refresh(self) -> None:
        name, node = self._scaffold()
        self.tree.clear()
        self.list_ = getattr(getattr(node, "_value", None), "parts", None) if node is not None else None
        for button in (self.save, self.copy):
            button.setEnabled(bool(self.list_))
        if node is None:
            self.title.setText(tr("Add a Timber frame, a Timber floor, some CLT panels or a Timber roof to see their "
                                  "pieces here."))
            self.note.setText("")
            return
        if not self.list_:
            self.title.setText(name)
            self.note.setText(tr("Not calculated yet: show it in 3D (or fix what fails) to count its pieces."))
            return
        pieces, used, bought = parts.totals(self.list_)
        self.title.setText(tr("{name}: {pieces} pieces, {volume} m³").format(name=name, pieces=pieces,
                                                                           volume=parts.number(used, 2)))
        self.note.setText(tr("To buy: each piece from the shortest length sold that fits it, the short ones from "
                             "what is left of the others; {volume} m³ with the whole sheets.").format(
                              volume=parts.number(bought, 2)) if bought else
                          tr("Each panel with its thickness, its layers and its volume: to ask a maker for a price."))
        rows = parts.table_rows(self.list_)
        for k, row in enumerate(rows):
            item = QTreeWidgetItem(row)
            for col in range(1, len(row)):
                item.setTextAlignment(col, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            if row[0] in (tr("Total"), tr("Total to buy")):
                font = item.font(0)
                font.setBold(True)
                for col in range(len(row)):
                    item.setFont(col, font)
            self.tree.addTopLevelItem(item)
        if rows and self._fitted != name:
            for col in range(self.tree.columnCount()):
                self.tree.resizeColumnToContents(col)
                self.tree.setColumnWidth(col, self.tree.columnWidth(col) + ROOM)
            self._fitted = name

    def copy_text(self) -> None:
        if self.list_:
            QApplication.clipboard().setText(parts.as_text(self.list_))

    def save_csv(self) -> None:
        if not self.list_:
            return
        name, _ = self._scaffold()
        path, _ = QFileDialog.getSaveFileName(self, tr("Save the list of pieces"), f"{name} {tr('pieces')}.csv",
                                              tr("CSV table (*.csv)"))
        if path:
            if not path.lower().endswith(".csv"):
                path += ".csv"
            # With its mark at the start, so a spreadsheet reads its accents right.
            Path(path).write_text(parts.as_text(self.list_, parts.csv_separator()), encoding="utf-8-sig")
