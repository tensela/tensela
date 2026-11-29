"""Where Tensela keeps the person's things: its own data (the library of groups, the extensions, the matcaps) and its
cache (the pictures of the recent projects, the theme's little images, the pages that open the manual).

On Linux, where the freedesktop rules say: `~/.local/share/tensela` and `~/.cache/tensela` (or under XDG_DATA_HOME and
XDG_CACHE_HOME). On Windows, in the person's local application data: `%LOCALAPPDATA%\\Tensela`, and its cache in
`%LOCALAPPDATA%\\Tensela\\cache`. The XDG variables win on every system when they are set: the tests and the tools put
everything in a temporary folder with them, and so do they on Windows. The preferences are Qt's (`preferences()`).
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

WINDOWS = sys.platform == "win32"


def _local_app_data() -> Path:
    own = os.environ.get("LOCALAPPDATA")
    return Path(own) if own else Path.home() / "AppData" / "Local"


def data() -> Path:
    """The folder of Tensela's own data (it may not exist yet)."""
    xdg = os.environ.get("XDG_DATA_HOME")
    if xdg:
        return Path(xdg) / "tensela"
    if WINDOWS:
        return _local_app_data() / "Tensela"
    return Path.home() / ".local" / "share" / "tensela"


def cache() -> Path:
    """The folder of Tensela's cache: what can be made again, and may be deleted at any time (it may not exist yet)."""
    xdg = os.environ.get("XDG_CACHE_HOME")
    if xdg:
        return Path(xdg) / "tensela"
    if WINDOWS:
        return _local_app_data() / "Tensela" / "cache"
    return Path.home() / ".cache" / "tensela"


def preferences():
    """The preferences of the window (a QSettings), the same ones from anywhere: also from a command of an extension,
    without the window. On Linux, Qt's usual file (`~/.config/Tensela/Tensela.conf`); on Windows, `Tensela.ini` in
    %APPDATA%\\Tensela (or under XDG_CONFIG_HOME), as the window keeps them (`ui/__init__.py`), not the registry: a
    QSettings with the names given goes to the registry there, whatever the default format says."""
    from PySide6.QtCore import QSettings
    if not WINDOWS:
        return QSettings("Tensela", "Tensela")
    if os.environ.get("XDG_CONFIG_HOME"):
        QSettings.setPath(QSettings.Format.IniFormat, QSettings.Scope.UserScope, os.environ["XDG_CONFIG_HOME"])
    return QSettings(QSettings.Format.IniFormat, QSettings.Scope.UserScope, "Tensela", "Tensela")
