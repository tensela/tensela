"""File → Export → Template for the art, from the window: the SVG and the image."""
import os
import subprocess
import sys
from pathlib import Path

SCRIPT = '''
import sys
from pathlib import Path
from PySide6.QtWidgets import QApplication
from tensela.ui import window
from tensela.graph import Graph
from tensela.project_file import save
out = Path(sys.argv[1])
g = Graph()
g.node("Box", "counter", width=1.2, depth=0.5, height=1.1)
save(g, out / "p.tela", ["counter"])
app = QApplication([])
w = window.Window()
w._continue_without_saving = lambda: True
w.open_(out / "p.tela")
w.wait_computation()
answers = [(str(out / "a.svg"), "SVG (*.svg)"), (str(out / "b.svg"), "Image (*.png)")]
window.QFileDialog.getSaveFileName = staticmethod(lambda *a, **k: answers.pop(0))
w._ask_template()
w._ask_template()
print("SAID", w.statusBar().currentMessage())
sys.stdout.flush()
import os
os._exit(0)
'''


def test_the_window_saves_the_template_as_svg_and_as_an_image(tmp_path):
    from PIL import Image
    env = {**os.environ, "QT_QPA_PLATFORM": "offscreen", "XDG_CONFIG_HOME": str(tmp_path / "c"),
           "XDG_DATA_HOME": str(tmp_path / "d")}
    done = subprocess.run([sys.executable, "-c", SCRIPT, str(tmp_path)], env=env, capture_output=True, text=True,
                          timeout=120, cwd=Path(__file__).resolve().parent.parent)
    assert "b.png" in done.stdout, done.stderr[-2000:]
    assert (tmp_path / "a.svg").read_text(encoding="utf-8").count("<polygon") == 1
    with Image.open(tmp_path / "b.png") as image:
        assert max(image.size) == 4096 and image.convert("L").getextrema()[0] < 200


AGAIN = '''
import os, sys, time
from pathlib import Path
from PIL import Image
from PySide6.QtCore import QEvent
from PySide6.QtWidgets import QApplication
from tensela.ui import window
from tensela.graph import Graph
from tensela.project_file import save
out = Path(sys.argv[1])
Image.new("RGB", (40, 40), "red").save(out / "art.png")
g = Graph()
b = g.node("Box", "counter")
g.node("Image on faces", "dressed", geometry=b, file="art.png", share="on each piece")
save(g, out / "p.tela", ["dressed"])
app = QApplication([])
w = window.Window()
w._continue_without_saving = lambda: True
w.open_(out / "p.tela")
w.wait_computation()
def back():
    calls = []
    real = w.recompute
    w.recompute = lambda: (calls.append(1), real())
    QApplication.sendEvent(w, QEvent(QEvent.Type.WindowActivate))
    app.processEvents()
    w.wait_computation()
    w.recompute = real
    return len(calls)
print("SAME", back())
Image.new("RGB", (80, 40), "blue").save(out / "art.png")
os.utime(out / "art.png", (time.time() + 5, time.time() + 5))
print("SAVED", back(), "THEN", back())
sys.stdout.flush()
os._exit(0)
'''


def test_an_image_saved_again_is_read_when_the_window_comes_back(tmp_path):
    env = {**os.environ, "QT_QPA_PLATFORM": "offscreen", "XDG_CONFIG_HOME": str(tmp_path / "c"),
           "XDG_DATA_HOME": str(tmp_path / "d")}
    done = subprocess.run([sys.executable, "-c", AGAIN, str(tmp_path)], env=env, capture_output=True, text=True,
                          timeout=120, cwd=Path(__file__).resolve().parent.parent)
    assert "SAME 0" in done.stdout and "SAVED 1 THEN 0" in done.stdout, done.stdout + done.stderr[-2000:]
