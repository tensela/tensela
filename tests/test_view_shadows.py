"""The sun's shadows of the 3D view (docs/plan-sombras-vista.md, package 1): the ray of the project's Sun whatever
its «show», and the shadows of a scene, exact on the ground and face by face on the objects."""

import numpy as np
import pytest

from tensela.geometry import box
from tensela.graph import Graph
from tensela.meshes import _triangles
from tensela.shadows import VIEW_LIMIT, scene_shadows, sun_of, sun_ray


def normals(t):
    n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
    return n / np.linalg.norm(n, axis=1)[:, None]


def area(t):
    return float(np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1).sum() / 2)


def test_a_cube_with_the_sun_at_45_degrees():
    cube = _triangles(box(2, 2, 2))                          # from z −1 to 1
    ray = np.array([-1.0, 0.0, -1.0]) / np.sqrt(2)           # the light goes towards −x and down: the sun is at +x
    ground, (shade,) = scene_shadows([cube], ray)
    assert np.allclose(ground[..., 2], -1)                   # on the ground, at the lowest point
    assert area(ground) == pytest.approx(8)                  # its foot and its top carried 2 m along −x
    n = normals(cube)
    assert not shade[n[:, 2] > 0.9].any()                    # the top, in the sun
    assert not shade[n[:, 0] > 0.9].any()                    # the side facing the sun, in the sun
    assert shade[n[:, 0] < -0.9].all() and shade[n[:, 2] < -0.9].all()   # the other side and the bottom, in shadow


def test_an_eave_shades_the_wall_below_it():
    wall = _triangles(box(0.2, 4, 3, centre=(0, 0, 1.5)))    # its face at x = 0.1, from z 0 to 3
    eave = _triangles(box(2, 4, 0.1, centre=(1.1, 0, 3.05)))  # 2 m out over it
    ray = np.array([-1.0, 0.0, -2.0]) / np.sqrt(5)           # a high sun from +x
    _, (wall_shade, eave_shade) = scene_shadows([wall, eave], ray)
    face = normals(wall)[:, 0] > 0.9
    assert wall_shade[face].all()                            # the middle of the face, under the eave's shadow
    assert not eave_shade[normals(eave)[:, 2] > 0.9].any()


def test_the_ray_of_the_project_sun_whatever_it_shows():
    g = Graph()
    g.node("Sun", "sun", location="Montevideo", month=6, day=21, hour=12.0)   # its «show»: the diagram
    assert sun_of(g).name == "sun"
    ray = sun_ray(g.nodes["sun"])
    assert ray is not None and ray[2] < 0 and np.linalg.norm(ray) == pytest.approx(1)
    assert ray[1] < 0                                         # the winter sun in the south hemisphere: from the north
    g.change("sun", "hour", 2.0)
    assert sun_ray(g.nodes["sun"]) is None                    # night: no shadows
    g.node("Number", "h", value=15.0)
    g.change("sun", "hour", g.nodes["h"])
    assert sun_ray(g.nodes["sun"]) is None                    # its hour not computed yet
    g.value("h")
    assert sun_ray(g.nodes["sun"]) is not None
    assert sun_of(Graph()) is None


def test_too_big_or_empty_scenes_are_left_alone():
    ray = np.array([0.0, 0.0, -1.0])
    assert scene_shadows([], ray) is None
    assert scene_shadows([np.zeros((VIEW_LIMIT + 1, 3, 3))], ray) is None


WINDOW = r"""
import os, sys
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication
app = QApplication([]); app.setOrganizationName("Tensela"); app.setApplicationName("Tensela")
from tensela import language
language.LANGUAGE = "en"
from tensela.ui import window
w = window.Window(); w._continue_without_saving = lambda: True; w.resize(1400, 900); w.show()

def run():
    w.open_(sys.argv[1]); w.wait_computation(); app.processEvents()
    v = w.viewer
    assert not v.sun_shadows and not v._sun_actors
    w.put_sun_shadows(True); app.processEvents()
    assert v.sun_shadows and v._sun_ray is not None and v._sun_ray[2] < 0
    assert v.SUN_GROUND in v._sun_actors, v._sun_actors                     # the building's shadow on the ground
    assert any(n.endswith(v.SUN_FACES) for n in v._sun_actors), v._sun_actors
    assert w.project.look["sun_shadows"] is True
    before = tuple(v._sun_ray)
    sun = next(n for n in w.project.graph.nodes.values() if n.kind.name == "Sun")
    w.project.graph.change(sun.name, "hour", 9.0); w.recompute(); w.wait_computation(); app.processEvents()
    assert tuple(v._sun_ray) != before                                     # another hour, another shadow
    w.put_style_name_view("model"); app.processEvents()
    assert v.SUN_GROUND in v._sun_actors                                   # in another style too
    w.put_sun_shadows(False); app.processEvents()
    assert not v._sun_actors
    print("ok", flush=True)
    os._exit(0)

def safely():
    try:
        run()
    except Exception:
        import traceback; traceback.print_exc(); os._exit(4)
QTimer.singleShot(500, safely)
QTimer.singleShot(90000, lambda: os._exit(3))
app.exec()
"""


def test_the_window_draws_the_shadows_of_the_project_sun(tmp_path):
    """The sun study with «Sun shadows» on: the building's shadow on the ground and its faces in shadow; another hour
    moves them; another style keeps them; off, they go."""
    import os
    import subprocess
    import sys
    from pathlib import Path
    pytest.importorskip("PySide6")
    templates = Path(__file__).resolve().parent.parent / "src" / "tensela" / "templates"
    env = {**os.environ, "XDG_CONFIG_HOME": str(tmp_path / "config"), "XDG_DATA_HOME": str(tmp_path / "share"),
           "QT_QPA_PLATFORM": "offscreen"}
    script = tmp_path / "sun.py"
    script.write_text(WINDOW)
    done = subprocess.run([sys.executable, str(script), str(templates / "sun-study.tela")], env=env,
                          capture_output=True, text=True, timeout=150)
    assert "ok" in done.stdout, done.stdout[-1000:] + done.stderr[-3000:]
