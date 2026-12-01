"""How the window of Tensela starts: one window for all.

If Tensela is already open (for the same person and preferences), a second start does not open another window: it
hands its projects to the window that is open (a `.tela` opened with a double click arrives there as a new tab) and
ends. It is quick because it does not load the rest of Tensela to find out. While the first window is still loading
(the first time on Windows, the antivirus reads each of its files and that can take minutes), a second start waits
for it instead of opening a window of its own: the one that is opening holds a lock (`<address>.starting`).

The open window listens on a local socket (`$XDG_RUNTIME_DIR/tensela-<key>.sock`, or `/tmp/tensela-<uid>/…` made only
for this person when the session has no folder of its own); on Windows, on a named pipe (`tensela-<key>` among the pipes
of the computer, open only to this person). The key comes from the preferences folder, so a Tensela started with other preferences (a
test) is a window of its own.
"""
from __future__ import annotations

import hashlib
import json
import os
import socket
import stat
import sys
import tempfile
import threading
import time
from pathlib import Path

WINDOWS = os.name == "nt"


def _person() -> str:
    """Who is using the computer: the user number on Linux, the user name on Windows (it has no numbers)."""
    return str(os.getuid()) if hasattr(os, "getuid") else os.environ.get("USERNAME", "")


def own_folder() -> Path | None:
    """A folder of this person in the temporary one (/tmp/tensela-<uid>), made only for them (mode 700), for when the
    session has no folder of its own ($XDG_RUNTIME_DIR: some minimal sessions, su, a remote shell). None if it exists
    and is not only theirs: someone else could have left a socket there to receive what Tensela hands over."""
    folder = Path(tempfile.gettempdir()) / f"tensela-{_person()}"
    try:
        folder.mkdir(mode=0o700)
    except FileExistsError:
        pass
    except OSError:
        return None
    try:
        found = os.lstat(folder)
    except OSError:
        return None
    if not stat.S_ISDIR(found.st_mode) or found.st_uid != os.getuid() or found.st_mode & 0o077:
        return None
    return folder


def address() -> str:
    """Where the open window listens: in the folder of the session, which only this person can open, or in a folder of
    their own (`own_folder`). Never loose in the shared temporary folder: if there is no folder of their own, an address
    nobody else knows (then a second start opens a window of its own, which is safe). On Windows, the name of a pipe
    (the window's QLocalServer puts it among the pipes of the computer and opens it only to this person)."""
    config = os.environ.get("XDG_CONFIG_HOME") or str(Path.home() / ".config")
    key = hashlib.sha1(f"{_person()}:{Path(config).resolve()}".encode("utf-8")).hexdigest()[:12]
    if WINDOWS:
        return f"tensela-{key}"
    runtime = os.environ.get("XDG_RUNTIME_DIR")
    for folder in ((Path(runtime),) if runtime and Path(runtime).is_dir() else ()) + (own_folder(),):
        if folder is not None:
            path = folder / f"tensela-{key}.sock"
            if len(str(path).encode("utf-8")) <= 100:   # a local socket's address has room for about 100 characters
                return str(path)
    global _NOBODY_KNOWS
    if _NOBODY_KNOWS is None:                          # the same one all along this process
        _NOBODY_KNOWS = Path(tempfile.mkdtemp(prefix="tensela-"))
    return str(_NOBODY_KNOWS / f"tensela-{key}.sock")


_NOBODY_KNOWS: Path | None = None


def _message(files: list[str]) -> bytes:
    from .activate import tokens                         # the permission to come to the front (ui/activate.py)
    return json.dumps({"files": files, **tokens()}).encode("utf-8") + b"\n"


def _hand_over_by_pipe(files: list[str], timeout: float) -> bool:
    """(Windows.) The same through the window's named pipe: it is opened as a file. First, the open window may come
    to the front: this start, which the person asked for, may (ui/activate.py)."""
    try:
        import ctypes
        ctypes.windll.user32.AllowSetForegroundWindow(-1)        # ASFW_ANY: only until the person's next input
    except (OSError, AttributeError):
        pass
    try:
        pipe = open(rf"\\.\pipe\{address()}", "r+b", buffering=0)
    except OSError:                                      # no window listening (or all its pipes busy)
        return False
    try:
        pipe.write(_message(files))
    except OSError:
        pipe.close()
        return False
    reader = threading.Thread(target=lambda: pipe.read(16), daemon=True)   # «ok»; a pipe has no timeout
    reader.start()
    reader.join(timeout)
    if not reader.is_alive():                            # (closing it while a read waits could wait too)
        pipe.close()
    return True


def hand_over(files: list[str], timeout: float = 2.0) -> bool:
    """Gives `files` to the window that is open. False if there is none (then this start opens the window)."""
    if WINDOWS:
        return _hand_over_by_pipe(files, timeout)
    try:
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as connection:
            connection.settimeout(timeout)
            connection.connect(address())
            connection.sendall(_message(files))
            try:
                connection.recv(16)                  # «ok»: it arrived (if it does not answer, it was sent anyway)
            except OSError:
                pass
            return True
    except OSError:
        return False


#: How long a start waits for a window that is still opening before opening its own: the first time on Windows, with
#: the antivirus reading every file, it took more than four minutes in a virtual machine (test 193). The lock goes
#: when the one opening ends, however it ends (closed, broken, ended from the Task Manager): then this one opens at
#: once; the limit is only for one that hangs for good.
STARTING_WAIT = 900.0
#: The lock of the start that is opening the window, held while this process lives (see `become_the_window`).
_STARTING = None


def _starting_path() -> Path:
    """The lock of the window that is opening, beside its address (on Windows, in this person's temporary folder)."""
    if WINDOWS:
        return Path(tempfile.gettempdir()) / f"{address()}.starting"
    return Path(address() + ".starting")


def _lock(handle) -> bool:
    """Takes the lock of `handle` without waiting; False if another start holds it. The system lets it go when the
    process ends, however it ends."""
    try:
        if WINDOWS:
            import msvcrt
            handle.seek(0)
            msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        return True
    except OSError:
        return False


def become_the_window(files: list[str], wait: float = STARTING_WAIT, step: float = 0.25) -> bool:
    """True if this start opens the window; False if it handed `files` to the window that is open, or to the one that
    was opening and is now ready (a double click while Tensela opens, or several projects opened at once)."""
    global _STARTING
    try:
        handle = open(_starting_path(), "a+b")
    except OSError:                                      # nowhere to keep the lock: as before, without waiting
        return not hand_over(files)
    deadline = time.monotonic() + wait
    while True:
        mine = _lock(handle)
        if hand_over(files):                             # a window listens (perhaps it was ready just now)
            handle.close()
            return False
        if mine:
            _STARTING = handle
            return True
        if time.monotonic() > deadline:                  # the one opening got stuck: this one opens its own
            handle.close()
            return True
        time.sleep(step)


#: (Windows.) The card «Opening Tensela…» of the launcher that started this process (packaging/windows/launcher.c):
#: its handle, taken out of the environment at once so that the processes Tensela starts do not inherit it.
_OPENING = os.environ.pop("TENSELA_OPENING", None)


def close_opening_card() -> None:
    """(Windows.) Closes the card «Opening Tensela…» once the window is on screen. Only a window of the process that
    started this one (the launcher) is closed, whatever the variable says."""
    global _OPENING
    value, _OPENING = _OPENING, None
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


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else list(argv)
    if args[:1] == ["--pack-extension"]:                # an extension being written, packed to share
        from .. import language
        from ..data import ShapeError
        from ..extensions import pack
        language.LANGUAGE = language.system_language()
        if len(args) < 2:
            print("tensela-app --pack-extension <folder> [<where to leave the .zip>]", file=sys.stderr)
            return 2
        try:
            target, fingerprint = pack(Path(args[1]), Path(args[2]) if len(args) > 2 else None)
        except (ShapeError, OSError) as error:
            print(str(error), file=sys.stderr)
            return 2
        print(target)
        print(f"sha256 {fingerprint}")
        return 0
    if args[:1] == ["--extension"]:                     # the command of an extension, without the window
        from .. import language
        from ..extensions import run_command
        language.LANGUAGE = language.system_language()
        return run_command(args[1] if len(args) > 1 else "", args[2:])
    # Only the projects are handed over; with options (development, a capture…) it is a window of its own.
    if not any(a.startswith("-") for a in args) and not become_the_window([str(Path(a).resolve()) for a in args]):
        return 0
    from .window import main as window
    return window(args)


if __name__ == "__main__":
    sys.exit(main())
