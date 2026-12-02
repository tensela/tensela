"""The source of CPython from python.org, checked before anything is built with it (security level 2,
docs/plan-nivel-2.md): its SHA-256 as tools/appimage.lock.json pins it (`downloads.python_source`), and the signature of
the release manager of its version, checked with gpg against the fingerprint of the lock (the key comes from where
python.org says, and must have that fingerprint). The same for Linux (tools/build_python_linux.py) and Windows
(tools/build_python_windows.py). Runs with Python 3.10 (Ubuntu 22.04's).
"""
import hashlib
import json
import os
import shutil
import subprocess
import tempfile
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LOCK = ROOT / "tools" / "appimage.lock.json"


def gpg_path(path, program=""):
    """A path as gpg reads it: as it is; for the gpg of Git for Windows (a program of MSYS, in Git\\usr\\bin),
    C:\\x → /c/x."""
    text = Path(path).resolve().as_posix()
    msys = "usr" in Path(program).parts and os.name == "nt"
    if msys and len(text) > 1 and text[1] == ":":
        return "/" + text[0].lower() + text[2:]
    return text


def gpg_program():
    """gpg: the system's, or on Windows the one that comes with Git."""
    found = shutil.which("gpg")
    if found:
        return found
    for candidate in (r"C:\Program Files\Git\usr\bin\gpg.exe", r"C:\Program Files (x86)\Git\usr\bin\gpg.exe"):
        if Path(candidate).is_file():
            return candidate
    raise SystemExit("gpg is not on this machine")


def say(text):
    print("==>", text, flush=True)


def sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def fetch(url, target):
    say(f"downloading {url}")
    with urllib.request.urlopen(url, timeout=120) as answer, open(target, "wb") as out:
        shutil.copyfileobj(answer, out)


def checked_source(work):
    """The source, by the SHA-256 of the lock and by the signature of its release manager."""
    pinned = json.loads(LOCK.read_text(encoding="utf-8"))["downloads"]["python_source"]
    tarball = work / pinned["url"].rsplit("/", 1)[1]
    signature = work / (tarball.name + ".asc")
    fetch(pinned["url"], tarball)
    fetch(pinned["signature"], signature)
    found = sha256(tarball)
    if pinned["sha256"] and found != pinned["sha256"]:
        raise SystemExit(f"{tarball.name}: SHA-256 {found}, the lock says {pinned['sha256']}")
    home = Path(tempfile.mkdtemp(prefix="gnupg-"))
    os.chmod(home, 0o700)
    program = gpg_program()
    gpg = [program, "--homedir", gpg_path(home, program), "--batch", "--no-tty"]
    key = work / "release-manager.asc"
    fetch(pinned["signer"]["key"], key)
    imported = subprocess.run(gpg + ["--import", gpg_path(key, program)], capture_output=True, text=True)
    if imported.returncode != 0:
        raise SystemExit("gpg could not import the key of the release manager:\n" + imported.stdout + imported.stderr)
    wanted = pinned["signer"]["fingerprint"].replace(" ", "").upper()
    status = subprocess.run(gpg + ["--status-fd", "1", "--verify", gpg_path(signature, program), gpg_path(tarball, program)],
                            capture_output=True, text=True)
    good = [line.split() for line in status.stdout.splitlines() if line.startswith("[GNUPG:] VALIDSIG ")]
    # VALIDSIG <the fingerprint of the key that signed> ... <the fingerprint of its primary key>
    if status.returncode != 0 or not good or wanted not in (good[0][2], good[0][-1]):
        print(status.stdout, status.stderr, sep="\n")
        raise SystemExit(f"{tarball.name}: not signed by {wanted} ({pinned['signer']['who']})")
    say(f"{tarball.name}: signed by {pinned['signer']['who'].split(',')[0]} ({wanted})")
    if not pinned["sha256"]:
        say(f"SHA-256 {found}: to be written in the lock (downloads.python_source.sha256)")
    else:
        say(f"SHA-256 {found}, as the lock says")
    return tarball, found


