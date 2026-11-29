"""The pictures and icons of the catalogue of extensions (extension-catalogue/tools/catalogue.py): each extension may
bring a picture of 1200 × 675 px made with Tensela, and an icon of lines on the 24 grid; the check refuses what does
not fit, and an icon that could run something on the site."""
import importlib.util
import json
import struct
import zlib
from pathlib import Path

import pytest

CATALOGUE = Path(__file__).resolve().parent.parent / "extension-catalogue"
if not (CATALOGUE / "tools" / "catalogue.py").is_file():
    pytest.skip("the catalogue lives in its own repository here", allow_module_level=True)


def _tool(home: Path):
    spec = importlib.util.spec_from_file_location("catalogue_tool", CATALOGUE / "tools" / "catalogue.py")
    tool = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tool)
    tool.HERE = home
    tool.ENTRIES = home / "extensions"
    return tool


def _png(path: Path, width: int, height: int) -> None:
    def chunk(kind: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
    rows = b"".join(b"\x00" + b"\xff\xff\xff" * width for _ in range(height))
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
                     + chunk(b"IDAT", zlib.compress(rows, 9)) + chunk(b"IEND", b""))


def _home(tmp_path: Path, width=1200, height=675, icon='<svg viewBox="0 0 24 24"><path d="M4 4h16"/></svg>'):
    for folder in ("extensions", "images", "icons"):
        (tmp_path / folder).mkdir()
    _png(tmp_path / "images" / "demo.png", width, height)
    (tmp_path / "icons" / "demo.svg").write_text(icon, encoding="utf-8")
    entry = {"id": "demo", "image": "images/demo.png", "icon": "icons/demo.svg"}
    (tmp_path / "extensions" / "demo.json").write_text(json.dumps(entry), encoding="utf-8")
    return _tool(tmp_path), entry


def test_a_picture_and_an_icon_that_fit_pass(tmp_path):
    tool, entry = _home(tmp_path)
    assert tool.art_problems(entry, "demo.json") == []
    assert tool.art("demo") == {"image": "images/demo.png", "icon": "icons/demo.svg"}


def test_a_picture_of_another_size_is_refused(tmp_path):
    tool, entry = _home(tmp_path, width=800, height=600)
    assert any("1200 × 675" in p for p in tool.art_problems(entry, "demo.json"))


@pytest.mark.parametrize("icon", [
    '<svg viewBox="0 0 24 24"><script>alert(1)</script></svg>',
    '<svg viewBox="0 0 24 24"><path d="M4 4h16" onclick="x()"/></svg>',
    '<svg viewBox="0 0 24 24"><image href="https://example.com/a.png"/></svg>',
    '<svg viewBox="0 0 24 24"><path style="fill:url(#a)" d="M4 4h16"/></svg>',
    '<svg viewBox="0 0 48 48"><path d="M4 4h16"/></svg>',
])
def test_an_icon_that_is_more_than_a_drawing_is_refused(tmp_path, icon):
    tool, entry = _home(tmp_path, icon=icon)
    assert tool.art_problems(entry, "demo.json")


def test_the_catalogue_itself_passes():
    tool = _tool(CATALOGUE)
    assert tool.check(download=False) == 0
