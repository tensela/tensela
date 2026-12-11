"""Croquis: the Blueprint (white lines on blue paper) and the title block."""
import numpy as np
import pytest
from PySide6.QtWidgets import QApplication

from tensela import croquis, language
from tensela.croquis import export, paper
from tensela.geometry import prism
from tensela.ui.viewer import camera_framed


@pytest.fixture(autouse=True)
def _app(monkeypatch):
    QApplication.instance() or QApplication([])
    monkeypatch.setattr(language, "LANGUAGE", "es")


def _drawn(**changes):
    objects = [("volumen", prism(6, 5, 9), {"color": "#d9d2c5"})]
    camera = camera_framed(objects, 600, 400)
    return croquis.draw(objects, camera, 600, s=croquis.settings("blueprint", **changes), name="Torre")


def test_the_blueprint_draws_light_lines_on_blue_paper():
    layers = _drawn()
    sheet = np.asarray(layers.sheet).reshape(-1, 3).mean(axis=0)
    assert sheet[2] > sheet[0] + 60                                          # blue
    assert layers.ink == paper.LIGHT_INK and layers.fill is None            # white lines, no marker
    picture = layers.image()
    lightest = max(picture.pixelColor(x, y).lightness() for x in range(0, 600, 3) for y in range(0, 400, 3))
    assert lightest > 200                                                    # the lines show


def test_the_ink_is_dark_on_a_light_paper():
    assert croquis.draw([("v", prism(1, 1, 1), {})], camera_framed([("v", prism(1, 1, 1), {})], 300, 200), 300,
                        "ink").ink != paper.LIGHT_INK


def test_the_title_block_says_the_name_the_date_and_no_scale(tmp_path):
    layers = _drawn(title_block=True)
    name, date, scale = layers.title
    assert name == "Torre" and scale == "S/E" and date.count("/") == 2
    x, y, w, h = layers.title_box()["frame"]
    assert x + w < layers.width and y + h < layers.height                   # in the corner, inside the sheet
    svg = export.svg_text(layers)
    assert 'inkscape:label="Torre"' in svg and 'inkscape:label="S/E"' in svg  # the letters, in their layer
    for suffix in ("png", "pdf"):
        assert export.save(layers, str(tmp_path / f"t.{suffix}"))
    assert _drawn().title is None                                            # off unless asked for



def test_a_name_with_control_characters_still_gives_a_valid_svg():
    import xml.dom.minidom
    objects = [("v", prism(1, 1, 1), {})]
    s = dict(croquis.presets.DEFAULTS, title_block=True)
    layers = croquis.draw(objects, camera_framed(objects, 400, 300), 400, s=s, name="plan\x0b<&\">")
    xml.dom.minidom.parseString(export.svg_text(layers))                     # opens in any program
