"""Downloads what tools/appimage.lock.json pins, by its URL, and keeps it only if its SHA-256 is the one written there.

    python3 tools/lock_download.py FOLDER KEY [KEY...]      # e.g. appimagetool xcb_cursor …
    python3 tools/lock_download.py FOLDER --appimage        # appimagetool and every package of Ubuntu of the AppImage

For the machine of GitHub that builds the AppImage (.github/workflows/appimage.yml): it starts empty, and takes only
what the lock says, as the lock says it. Runs with the Python of Ubuntu 22.04 (3.10).
"""
import hashlib
import json
import shutil
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LOCK = ROOT / "tools" / "appimage.lock.json"
#: What the AppImage takes from the lock besides its Python: appimagetool and the libraries of the system it carries
#: (tools/build_appimage.py: SYSTEM_LIBRARIES and FALLBACK_LIBRARIES).
APPIMAGE = ["appimagetool", "xcb_cursor", "xcb_icccm", "xcb_image", "xcb_keysyms", "xcb_render_util", "xcb_util",
            "xkbcommon", "xkbcommon_x11", "xcb_xkb", "xcb_randr", "xcb_render", "xcb_shape", "xcb_shm", "xcb_sync",
            "xcb_xfixes", "xcb_glx"]


def sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def download(folder, key):
    pinned = json.loads(LOCK.read_text(encoding="utf-8"))["downloads"][key]
    target = folder / pinned["url"].rsplit("/", 1)[1]
    # (with a name of its own: the archive of Ubuntu refuses Python's, «Python-urllib», with a 403)
    request = urllib.request.Request(pinned["url"], headers={"User-Agent": "tensela-build (tools/lock_download.py)"})
    with urllib.request.urlopen(request, timeout=120) as answer, open(target, "wb") as out:
        shutil.copyfileobj(answer, out)
    found = sha256(target)
    if found != pinned["sha256"]:
        target.unlink()
        raise SystemExit(f"{key}: {target.name} has SHA-256 {found}, the lock says {pinned['sha256']}")
    print(f"✓ {key}: {target.name}, SHA-256 as in the lock", flush=True)
    return target


def main(args):
    if len(args) < 2:
        raise SystemExit(__doc__)
    folder = Path(args[0])
    folder.mkdir(parents=True, exist_ok=True)
    keys = APPIMAGE if args[1:] == ["--appimage"] else args[1:]
    for key in keys:
        download(folder, key)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
