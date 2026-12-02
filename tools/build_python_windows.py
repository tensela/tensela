"""The Python of Tensela for Windows, compiled by us from the same source of python.org as Linux's (security level 2,
docs/plan-nivel-2.md), on a clean Windows of GitHub (.github/workflows/python-windows.yml):

1. The source, by the SHA-256 of the lock and the signature of its release manager (tools/python_source.py).
2. Compiled with CPython's own tools for Windows (PCbuild, with PGO), without tkinter. What it builds with (OpenSSL,
   SQLite, libffi, xz, zlib, bzip2, mpdecimal) comes from the repositories of the Python organization on GitHub,
   cpython-source-deps and cpython-bin-deps, at the versions that version of CPython names; each one is checked by
   the fingerprint of its whole folder against the lock (`downloads.python_windows_externals`): a tag moved there
   would stop the build. While the lock has none, they are written down to be pinned.
3. Laid out with CPython's PC/layout as a folder (python.exe, pythonw.exe, the DLLs, the library, pip and venv), in
   the layout tools/build_windows.py takes: `python/python.exe`, `python/Lib`, `python/DLLs`.
4. The folder runs and imports what Tensela needs; the tests of CPython that Tensela leans on run with the
   Python built in the source.

    python tools/build_python_windows.py build/python      # → build/python/python-3.13.18-windows-x64.tar.gz
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tarfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from python_source import LOCK, checked_source, say, sha256  # noqa: E402

MUST_IMPORT = ["ssl", "sqlite3", "ctypes", "lzma", "bz2", "zlib", "uuid", "hashlib", "decimal", "json", "zipfile",
               "tarfile", "multiprocessing", "concurrent.futures", "xml.etree.ElementTree", "pyexpat", "unicodedata",
               "venv", "ensurepip", "winreg", "_overlapped"]
TESTS = ["test_ssl", "test_sqlite3", "test_ctypes", "test_lzma", "test_bz2", "test_zlib", "test_hashlib",
         "test_decimal", "test_json", "test_zipfile", "test_tarfile", "test_uuid", "test_math", "test_struct",
         "test_venv", "test_winreg"]


def folder_fingerprint(folder):
    """One SHA-256 for a whole folder: its files, by their paths and contents, in order (git's own folder left out)."""
    digest = hashlib.sha256()
    for path in sorted(p for p in folder.rglob("*") if p.is_file() and ".git" not in p.relative_to(folder).parts):
        digest.update(path.relative_to(folder).as_posix().encode("utf-8") + b"\0")
        digest.update(sha256(path).encode("ascii") + b"\n")
    return digest.hexdigest()


def checked_externals(source):
    """What CPython built with, each folder by its fingerprint as the lock pins it."""
    pinned = json.loads(LOCK.read_text(encoding="utf-8"))["downloads"].get("python_windows_externals", {})
    found = {}
    for folder in sorted((source / "externals").iterdir()):
        if folder.is_dir() and folder.name not in ("pythonx86", "pythonarm64", "windows-installer"):
            found[folder.name] = folder_fingerprint(folder)
    wanted = pinned.get("folders", {})
    if wanted:
        wrong = [f"{name}: {found.get(name)} (the lock says {fp})" for name, fp in wanted.items()
                 if found.get(name) != fp]
        extra = sorted(set(found) - set(wanted))
        if wrong or extra:
            raise SystemExit("what CPython builds with is not what the lock says:\n  " +
                             "\n  ".join(wrong + [f"{name}: not in the lock" for name in extra]))
        say(f"{len(found)} dependencies of CPython, each as the lock says: {', '.join(found)}")
    else:
        say("the dependencies of CPython, to be pinned in the lock (downloads.python_windows_externals.folders):")
        print(json.dumps(found, indent=2), flush=True)
    return found


def compile_python(tarball, work):
    with tarfile.open(tarball) as archive:
        archive.extractall(work, filter="data")
    source = work / tarball.name.replace(".tar.xz", "")
    build = ["cmd", "/c", r"PCbuild\build.bat", "-e", "-p", "x64", "-c", "Release", "--pgo", "--no-tkinter"]
    say("compiling: " + " ".join(build[2:]) + " (PGO runs the tests of CPython to learn: a while)")
    subprocess.run(build, cwd=source, check=True)
    return source


def laid_out(source, out):
    """The folder of Python, laid out by CPython's own PC/layout."""
    built = source / "PCbuild" / "amd64"
    target = out / "python"
    shutil.rmtree(target, ignore_errors=True)
    layout = [str(built / "python.exe"), str(source / "PC" / "layout"), "-s", str(source), "-b", str(built),
              "--copy", str(target), "--include-stable", "--include-pip", "--include-venv"]
    say("laid out: " + " ".join(layout[2:]))
    subprocess.run(layout, cwd=source, check=True)
    return target


def checked(home, source):
    """The folder laid out runs and imports what Tensela needs; the tests run with the Python built in the source
    (the folder laid out does not carry them)."""
    python = home / "python.exe"
    env = {k: v for k, v in os.environ.items() if k not in ("PYTHONHOME", "PYTHONPATH")}
    code = ("import sys, ssl, sqlite3\n" + "".join(f"import {m}\n" for m in MUST_IMPORT) +
            "print(sys.version.split()[0], sys.prefix, ssl.OPENSSL_VERSION, 'SQLite', sqlite3.sqlite_version)\n")
    done = subprocess.run([str(python), "-I", "-c", code], capture_output=True, text=True, env=env)
    if done.returncode != 0:
        raise SystemExit("the Python laid out does not run:\n" + done.stderr)
    say("it runs: " + done.stdout.strip())
    say(f"the tests of CPython that Tensela leans on: {' '.join(TESTS)}")
    tests = [str(source / "PCbuild" / "amd64" / "python.exe"), "-m", "test", "-j0", "--timeout", "900"] + TESTS
    subprocess.run(tests, check=True, env=env, cwd=source)


def main(args):
    out = Path(args[0] if args else "build/python").resolve()
    shutil.rmtree(out, ignore_errors=True)
    work = out / "work"
    work.mkdir(parents=True)
    tarball, digest = checked_source(work)
    source = compile_python(tarball, work)
    externals = checked_externals(source)
    home = laid_out(source, out)
    version = tarball.name.replace("Python-", "").replace(".tar.xz", "")
    info = {"python": version, "source": tarball.name, "source_sha256": digest, "built_on": "windows (GitHub)",
            "commit": os.environ.get("GITHUB_SHA", ""), "run": os.environ.get("GITHUB_RUN_ID", ""),
            "externals": externals}
    (home / "BUILD-INFO.json").write_text(json.dumps(info, indent=2) + "\n")
    checked(home, source)
    target = out / f"python-{version}-windows-x64.tar.gz"
    with tarfile.open(target, "w:gz") as archive:
        archive.add(home, arcname="python")
    say(f"{target} ({target.stat().st_size / 1e6:.0f} MB), SHA-256 {sha256(target)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
