"""The node finder while nothing is written: by section and in a list."""
import pytest

pytest.importorskip("PySide6")
from PySide6.QtCore import QEvent, QSettings, Qt  # noqa: E402
from PySide6.QtGui import QKeyEvent  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from tensela import node_map  # noqa: E402
from tensela.language import tr  # noqa: E402
from tensela.nodes import CATALOG, NodeType  # noqa: E402
from tensela.ui.editor import Finder  # noqa: E402


@pytest.fixture
def finder():
    QApplication.instance() or QApplication([])
    QSettings().remove(Finder.SETTING)
    yield lambda **k: Finder(None, **k)
    QSettings().remove(Finder.SETTING)


def nodes(f):
    data = [f.list_.item(i).data(Qt.ItemDataRole.UserRole) for i in range(f.list_.count())]
    return [d[0].name for d in data if d]


def headings(f):
    return [f.list_.item(i).text() for i in range(f.list_.count()) if not f.list_.item(i).data(Qt.ItemDataRole.UserRole)]


def names(f):
    return [f.sections.item(i).data(Qt.ItemDataRole.UserRole) for i in range(f.sections.count())]


def press(f, key):
    QApplication.sendEvent(f.field, QKeyEvent(QEvent.Type.KeyPress, key, Qt.KeyboardModifier.NoModifier))


def test_every_node_of_a_long_section_is_in_one_part():
    for category, parts in node_map.PARTS.items():
        listed = [n for _, kinds in parts for n in kinds]
        assert len(listed) == len(set(listed)), category
        assert set(listed) == {t.name for t in CATALOG.values() if t.category == category and not t.extension}, category


def test_the_sections_have_every_node_once():
    shown = [t.name for c in node_map.categories() for _, kinds in node_map.parts(c) for t in kinds]
    assert sorted(shown) == sorted(CATALOG)


def test_it_opens_by_section_on_the_most_used(finder):
    f = finder()
    assert f.view.value() == f.SECTIONS and not f.sections.isHidden()
    assert names(f)[:2] == [node_map.MOST_USED, 'Values'] and names(f)[-1] == 'Groups'
    assert nodes(f)[0] == 'Number' and f.list_.currentRow() == 1            # the first one, not its heading
    f.sections.setCurrentRow(names(f).index('Surfaces'))
    assert headings(f)[0] == tr('From curves').upper() and nodes(f)[0] == 'Extrude'
    assert set(nodes(f)) == {t.name for t in CATALOG.values() if t.category == 'Surfaces'}


def test_what_is_written_is_searched_in_all_of_them(finder):
    f = finder()
    f.sections.setCurrentRow(names(f).index('Measure'))
    f.field.setText("extru")
    assert 'Extrude' in nodes(f) and len(nodes(f)) < 10 and f.sections.isHidden()
    f.field.clear()
    assert not f.sections.isHidden() and nodes(f)[0] == 'Distance'          # back where it was


def test_the_list_goes_from_a_to_z_and_is_remembered(finder):
    f = finder()
    f.view._group.button(1).click()
    assert f.sections.isHidden() and headings(f) == [tr(node_map.MOST_USED).upper(), tr('All, from A to Z').upper()]
    assert sorted(nodes(f)[-len(CATALOG):]) == sorted(CATALOG)
    assert finder().view.value() == Finder.LIST


def test_the_arrows_move_among_the_sections_only_with_nothing_written(finder):
    f = finder()
    press(f, Qt.Key.Key_Right)
    assert f.sections.currentRow() == 1
    press(f, Qt.Key.Key_Down)
    assert f.list_.currentRow() == 2
    press(f, Qt.Key.Key_Left)
    press(f, Qt.Key.Key_Left)
    assert f.sections.currentRow() == 0
    f.field.setText("ca")
    press(f, Qt.Key.Key_Left)
    assert f.sections.currentRow() == 0 and f.field.cursorPosition() == 1


def test_an_extension_goes_under_its_name_at_the_end_of_the_section(finder, monkeypatch):
    spiral = NodeType("Spiral test", "Curves", (), "curve", lambda **k: None, "A spiral.", (), extension="spirals")
    monkeypatch.setitem(CATALOG, "Spiral test", spiral)
    assert node_map.parts('Curves')[-1] == ("spirals", [spiral])
    own = NodeType("Ice test", "Ice", (), "curve", lambda **k: None, "Ice.", (), extension="spirals")
    monkeypatch.setitem(CATALOG, "Ice test", own)
    f = finder()
    assert 'Ice' in names(f)                                                # a section of its own


def test_the_groups_of_the_project_have_their_section(finder):
    mine = NodeType("my louvre", "Groups", (), "curve", lambda **k: None, "")
    f = finder(own={"my louvre": mine})
    f.sections.setCurrentRow(names(f).index('Groups'))
    assert nodes(f)[0] == "my louvre" and headings(f)[0] == tr('Project groups').upper()
