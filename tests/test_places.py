"""Where Tensela keeps the person's things, on Linux and on Windows."""
from pathlib import Path

from tensela import places


def _clean(monkeypatch, home, windows):
    for name in ("XDG_DATA_HOME", "XDG_CACHE_HOME", "LOCALAPPDATA"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setattr(Path, "home", classmethod(lambda cls: home))
    monkeypatch.setattr(places, "WINDOWS", windows)


def test_on_linux_where_freedesktop_says(monkeypatch, tmp_path):
    _clean(monkeypatch, tmp_path, windows=False)
    assert places.data() == tmp_path / ".local" / "share" / "tensela"
    assert places.cache() == tmp_path / ".cache" / "tensela"


def test_on_windows_in_the_local_application_data(monkeypatch, tmp_path):
    _clean(monkeypatch, tmp_path, windows=True)
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "Local"))
    assert places.data() == tmp_path / "Local" / "Tensela"
    assert places.cache() == tmp_path / "Local" / "Tensela" / "cache"
    monkeypatch.delenv("LOCALAPPDATA")                  # (a Windows without the variable: its usual place)
    assert places.data() == tmp_path / "AppData" / "Local" / "Tensela"


def test_the_xdg_variables_win_on_every_system(monkeypatch, tmp_path):
    for windows in (False, True):
        _clean(monkeypatch, tmp_path, windows)
        monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "data"))
        monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path / "cache"))
        assert places.data() == tmp_path / "data" / "tensela"
        assert places.cache() == tmp_path / "cache" / "tensela"


def test_everything_of_the_person_goes_through_here(monkeypatch, tmp_path):
    """The library, the extensions, the matcaps and the pictures of the recent projects follow the same place: on
    Windows, none of them ends up in a ~/.local/share that nobody there knows."""
    from tensela import extensions, library
    from tensela.ui import matcaps, start
    _clean(monkeypatch, tmp_path, windows=True)
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "Local"))
    for name in ("TENSELA_LIBRARY", "TENSELA_BIBLIOTECA", "TENSELA_MATCAPS"):
        monkeypatch.delenv(name, raising=False)
    own = tmp_path / "Local" / "Tensela"
    assert library.folder() == own / "groups"
    assert extensions.folder() == own / "extensions"
    assert matcaps.folder() == own / "matcaps"
    assert start.previews_folder() == own / "cache" / "previews"


def test_the_preferences_are_the_window_s_from_anywhere(monkeypatch, tmp_path):
    """A command of an extension (the AI connection's bridge) reads whether it is on from the same preferences the
    window writes: on Windows Tensela.ini, not the registry (where a QSettings with the names given would look)."""
    import pytest
    QtCore = pytest.importorskip("PySide6.QtCore")
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
    monkeypatch.setattr(places, "WINDOWS", True)
    settings = places.preferences()
    assert settings.format() == QtCore.QSettings.Format.IniFormat
    assert Path(settings.fileName()) == tmp_path / "Tensela" / "Tensela.ini"
    monkeypatch.setattr(places, "WINDOWS", False)
    assert places.preferences().format() == QtCore.QSettings.Format.NativeFormat
