"""Which OpenGL the 3D view uses on Windows: the graphics card's, or the one drawn by the processor (Mesa llvmpipe).

Windows without a graphics card (a virtual machine, a remote desktop, a server) offers OpenGL 1.1 only, and the 3D
view needs 3.2: it would not open. The folder of Tensela for Windows carries Mesa in `mesa/` beside its Python. Before
the 3D view loads, a short process asks the system for OpenGL 3.2; if it cannot give it, Mesa is loaded first, and the
3D view takes it instead of the system's (a library already loaded is not looked for again). With a graphics card,
Mesa is never loaded: the card is much faster.

The answer is kept in the preferences with what it was asked for (the graphics cards of the screen, whether it is a
remote desktop, the version of Tensela): asking takes a few seconds (a second process that loads VTK, which the
antivirus reads too), and the answer only changes when one of those does. `TENSELA_OPENGL=system` or `=software`
decides without asking; the processes started from Tensela inherit the choice. Nothing of this happens outside Windows.
"""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

#: Asks for OpenGL 3.2 the way the 3D view will (VTK), without a window, and draws a cube with it: «yes» only if the
#: cube came out. Some systems say they have it and cannot draw (Windows Server translates OpenGL to Direct3D, and
#: VTK breaks there); if the probe breaks, it is «no» too. The second line says which OpenGL it was. Its complaints
#: stay inside: on Windows VTK shows them in a window of its own («failed to get wglChoosePixelFormatARB»), and a
#: «no» is the expected answer on a computer without a card, not an error to show.
PROBE = """
from vtkmodules.vtkCommonCore import vtkObject, vtkOutputWindow, vtkStringOutputWindow
quiet = vtkStringOutputWindow(); vtkOutputWindow.SetInstance(quiet); vtkObject.GlobalWarningDisplayOff()
import vtkmodules.vtkRenderingOpenGL2
from vtkmodules.vtkFiltersSources import vtkCubeSource
from vtkmodules.vtkRenderingCore import (vtkActor, vtkPolyDataMapper, vtkRenderWindow, vtkRenderer,
                                         vtkWindowToImageFilter)
w = vtkRenderWindow(); w.SetOffScreenRendering(1); w.SetSize(48, 48)
if not w.SupportsOpenGL():
    print("no"); raise SystemExit
r = vtkRenderer(); r.SetBackground(0, 0, 0); w.AddRenderer(r)
c = vtkCubeSource()                                  # (kept: a source freed at once leaves the mapper empty)
m = vtkPolyDataMapper(); m.SetInputConnection(c.GetOutputPort())
a = vtkActor(); a.SetMapper(m); r.AddActor(a); r.ResetCamera()
w.Render()
f = vtkWindowToImageFilter(); f.SetInput(w); f.Update()
s = f.GetOutput().GetPointData().GetScalars()
print("yes" if any(max(s.GetTuple(i)) > 0 for i in range(s.GetNumberOfTuples())) else "no")
print(next((x for x in w.ReportCapabilities().splitlines() if "renderer string" in x), "").strip(), flush=True)
"""
PROBE_SECONDS = 30
#: Without OpenGL 3.2, VTK tries OSMesa next (a library the folder does not carry): the probe asks for the system's
#: window only, and a «no» comes at once.
ONLY_THE_SYSTEM = {"VTK_DEFAULT_OPENGL_WINDOW": "vtkWin32OpenGLRenderWindow"} if sys.platform == "win32" else {}


def mesa_folder() -> Path:
    return Path(sys.executable).resolve().parent / "mesa"


def system_is_enough(timeout: float = PROBE_SECONDS) -> bool:
    try:
        done = subprocess.run([sys.executable, "-I", "-c", PROBE], capture_output=True, text=True, timeout=timeout,
                              env={**os.environ, "TENSELA_OPENGL": "system", **ONLY_THE_SYSTEM},
                              creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except (OSError, subprocess.TimeoutExpired):
        return False
    lines = done.stdout.splitlines()
    return done.returncode == 0 and bool(lines) and lines[0].strip() == "yes"


def load_mesa(folder: Path) -> None:
    """Mesa's two libraries loaded by their full path, its own one first: when the 3D view asks for opengl32.dll,
    Windows gives it the one already loaded."""
    import ctypes
    os.add_dll_directory(str(folder))
    ctypes.WinDLL(str(folder / "libgallium_wgl.dll"))
    ctypes.WinDLL(str(folder / "opengl32.dll"))
    os.environ.setdefault("GALLIUM_DRIVER", "llvmpipe")


def screen() -> str:
    """What the answer depends on: the graphics cards that draw the desktop, whether it is a remote desktop (it offers
    an OpenGL of its own), and the version of Tensela (another VTK may ask otherwise)."""
    from .. import __version__
    cards = []
    try:
        import ctypes
        from ctypes import wintypes

        class Device(ctypes.Structure):
            _fields_ = [("cb", wintypes.DWORD), ("DeviceName", wintypes.WCHAR * 32),
                        ("DeviceString", wintypes.WCHAR * 128), ("StateFlags", wintypes.DWORD),
                        ("DeviceID", wintypes.WCHAR * 128), ("DeviceKey", wintypes.WCHAR * 128)]
        user32 = ctypes.windll.user32
        for i in range(16):
            device = Device(); device.cb = ctypes.sizeof(Device)
            if not user32.EnumDisplayDevicesW(None, i, ctypes.byref(device), 0):
                break
            if device.StateFlags & 1 and device.DeviceString not in cards:     # attached to the desktop
                cards.append(device.DeviceString)
        remote = bool(user32.GetSystemMetrics(0x1000))                          # SM_REMOTESESSION
    except (OSError, AttributeError, ValueError):
        remote = False
    return f"{' + '.join(cards) or '?'} | {'remote' if remote else 'local'} | {__version__}"


def _kept():
    """The preferences of Tensela (ui/__init__.py has already said where they live), before the application exists."""
    from PySide6.QtCore import QSettings
    return QSettings("Tensela", "Tensela")


def choose(probe=system_is_enough, kept=None) -> str:
    """«system» or «software» (and then Mesa is loaded). Once per process; outside Windows, always «system»."""
    if sys.platform != "win32":
        return "system"
    folder = mesa_folder()
    choice = os.environ.get("TENSELA_OPENGL")
    if choice not in ("system", "software"):
        if not (folder / "opengl32.dll").is_file():
            choice = "system"                             # (a Tensela without Mesa beside it: from the sources)
        else:
            settings, now = (kept or _kept)(), screen()
            if settings.value("opengl/for") == now and settings.value("opengl/choice") in ("system", "software"):
                choice = settings.value("opengl/choice")  # asked before, for this same screen
            else:
                choice = "system" if probe() else "software"
                settings.setValue("opengl/choice", choice)
                settings.setValue("opengl/for", now)
                settings.sync()
    if choice == "software" and (folder / "opengl32.dll").is_file():
        load_mesa(folder)
    os.environ["TENSELA_OPENGL"] = choice                 # the same for the processes it starts, without asking again
    return choice
