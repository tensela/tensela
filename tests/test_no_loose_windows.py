"""No piece of a card flashes as a window of its own. A widget made visible before it has a parent is a window for an
instant: on Linux nobody sees it, on Windows a little title bar appears in the middle of the screen and goes (Victor
saw it in a virtual machine, test 179, each time a node was made). The cards are built hiding what is not needed,
never showing it before it is in its place."""
import os
import subprocess
import sys
from pathlib import Path

import pytest

SRC = Path(__file__).resolve().parent.parent / "src"

SCRIPT = r'''
import os, sys, time
from PySide6.QtCore import QEvent, QObject, QTimer
from PySide6.QtWidgets import QApplication
app = QApplication([]); app.setOrganizationName("Tensela"); app.setApplicationName("Tensela")
from tensela.ui import window
w = window.Window(); w._continue_without_saving = lambda: True; w.resize(1400, 900); w.show()
loose = []

class Spy(QObject):
    def eventFilter(self, obj, event):
        if event.type() == QEvent.Type.Show and getattr(obj, "isWindow", lambda: False)() and obj is not w:
            loose.append(type(obj).__name__)
        return False

spy = Spy()

def settle():
    for _ in range(8):
        w.wait_computation(); app.processEvents(); time.sleep(0.01)

def run():
    w.open_(sys.argv[1]); settle()
    app.installEventFilter(spy)
    for kind in ("Number", "Code", "Rectangle", "Formula", "Info", "Extrude", "Series"):
        w.editor.add(kind, (0.0, 0.0)); settle()                 # made, selected: its card is built
    for name in list(w.project.graph.nodes):
        w.editor.select(name); settle()                           # and the card of each node of the project
    print("loose:", loose, flush=True)
    os._exit(0)

QTimer.singleShot(300, run)
QTimer.singleShot(120000, lambda: os._exit(3))
app.exec()
'''


def test_making_and_selecting_nodes_shows_no_loose_window(tmp_path):
    pytest.importorskip("PySide6")
    script = tmp_path / "loose.py"
    script.write_text(SCRIPT, encoding="utf-8")
    env = {**os.environ, "XDG_CONFIG_HOME": str(tmp_path / "config"), "XDG_DATA_HOME": str(tmp_path / "share"),
           "XDG_CACHE_HOME": str(tmp_path / "cache"), "QT_QPA_PLATFORM": "offscreen", "PYTHONPATH": str(SRC)}
    tower = SRC / "tensela" / "templates" / "twisting-tower.tela"
    done = subprocess.run([sys.executable, str(script), str(tower)], env=env, capture_output=True, text=True,
                          timeout=150)
    assert "loose: []" in done.stdout, done.stdout[-2000:] + done.stderr[-3000:]
