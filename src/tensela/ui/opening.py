"""(Windows.) The card «Opening Tensela…» that the launcher shows while Tensela loads (packaging/windows/launcher.c),
and closing it once the window is on screen.

Its handle comes in TENSELA_OPENING. It is taken out of the environment when this module is first imported, so the
processes Tensela starts (the calculator, an extension) do not inherit it. It lives in a module of its own because
ui/launch.py runs as the main program (`python -m tensela.ui.launch`): a value kept there is in another copy of the
module than the one the window would import, and the card never closed (test 194).
"""
from __future__ import annotations

import os

WINDOWS = os.name == "nt"
_HANDLE = os.environ.pop("TENSELA_OPENING", None)


def close() -> None:
    """Closes the card, once. Only a window of the process that started this one (the launcher) is closed, whatever
    the variable says."""
    global _HANDLE
    value, _HANDLE = _HANDLE, None
    if not WINDOWS or not value:
        return
    try:
        import ctypes
        from ctypes import wintypes
        user32 = ctypes.windll.user32
        window = wintypes.HWND(int(value))
        owner = wintypes.DWORD()
        user32.GetWindowThreadProcessId(window, ctypes.byref(owner))
        if owner.value and owner.value == os.getppid():
            user32.PostMessageW(window, 0x0010, 0, 0)           # WM_CLOSE
    except (ValueError, OSError, AttributeError):
        pass
