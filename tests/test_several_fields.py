"""Several numbers at once in the panel (node_panel.SeveralFields): letting go of fields Qt already deleted, as when
the window closes, says nothing (it said «Internal C++ object already deleted» in the terminal)."""
from PySide6.QtWidgets import QApplication, QLineEdit
from shiboken6 import delete

from tensela.ui.node_panel import SeveralFields


def test_letting_go_of_fields_already_deleted():
    app = QApplication.instance() or QApplication([])
    several = SeveralFields()
    a, b = QLineEdit(), QLineEdit()
    several.add(a, "x")
    several.add(b, "y")
    several._mark(["x", "y"])
    assert [n for _, n in several.group_fields()] == ["x", "y"]
    delete(a)                                          # as Qt does when the panel goes away
    several.let_go()
    assert [n for _, n in several.fields] == ["y"] and several.group_fields() == []
    several._mark(["y"])
    app.processEvents()
