"""Saving in one of several formats: the one chosen in the list gives the extension (ui/saving.py)."""
import re
from pathlib import Path

import pytest

from tensela.ui import saving

SVG, PNG, PDF = "SVG in layers (*.svg)", "Imagen (*.png)", "PDF (*.pdf)"
ALL = [SVG, PNG, PDF]


@pytest.mark.parametrize("name, chosen, first, wanted", [
    ("plan", SVG, None, "plan.svg"),                 # nothing written: the format of the list
    ("plan", PNG, None, "plan.png"),
    ("plan.svg", PNG, None, "plan.png"),             # the list was changed: it wins over the old extension
    ("plan.PDF", PNG, None, "plan.png"),
    ("plan.png", SVG, None, "plan.png"),             # written by hand, with the list as it was
    ("plan.svg", SVG, PNG, "plan.svg"),
    ("house 1.5", PNG, None, "house 1.5.png"),       # a dot of the name is not an extension
    ("plan", "", PNG, "plan.png"),                   # a system that does not say what was chosen
])
def test_the_extension_is_that_of_the_format(name, chosen, first, wanted):
    assert saving.with_extension(name, chosen, ALL, first) == wanted


def test_the_name_goes_without_extension_and_replacing_is_asked_with_the_real_one(tmp_path, monkeypatch):
    said = []

    def dialog(parent, title, suggested, filters, first, options=None):
        said.append((suggested, options))
        return suggested, PNG

    answers = [saving.QMessageBox.StandardButton.No, saving.QMessageBox.StandardButton.Yes]
    monkeypatch.setattr(saving.QFileDialog, "getSaveFileName", staticmethod(dialog))
    monkeypatch.setattr(saving.QMessageBox, "question",
                        staticmethod(lambda parent, title, text: said.append(text) or answers.pop(0)))
    where = str(tmp_path / "plan")
    assert saving.ask_where(None, "t", where, ALL) == where + ".png"
    assert said == [(where, saving.QFileDialog.Option.DontConfirmOverwrite)]     # nothing there: nothing asked
    (tmp_path / "plan.svg").touch()
    assert saving.ask_where(None, "t", where, ALL) == where + ".png" and len(said) == 2      # another format
    (tmp_path / "plan_1.png").touch()                                            # one of several files
    assert saving.ask_where(None, "t", where, ALL) == "" and "plan_1.png" in said[-1]
    (tmp_path / "plan.png").touch()
    assert saving.ask_where(None, "t", where, ALL) == where + ".png" and "plan.png" in said[-1]


def test_every_window_with_several_formats_asks_this_way():
    """A list of formats given straight to the system's window would bring the problem back."""
    root = Path(saving.__file__).resolve().parent.parent
    for file in root.rglob("*.py"):
        if file.name == "saving.py":
            continue
        for call in re.findall(r"getSaveFileName\((?:[^()]|\([^()]*\)|\((?:[^()]|\([^()]*\))*\))*\)", file.read_text("utf-8")):
            assert ";;" not in call and "join(" not in call, f"{file.name}: {call[:90]}"
