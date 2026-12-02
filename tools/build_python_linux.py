"""The Python of the AppImage, compiled by us from the source of python.org (security level 2, docs/plan-nivel-2.md).

On a clean Ubuntu 22.04 of GitHub (.github/workflows/python-linux.yml), so that what comes out runs on 22.04 and newer:

1. The source, as tools/appimage.lock.json pins it (`downloads.python_source`): its SHA-256, and the signature of the
   release manager of Python 3.13, checked with gpg against the fingerprint of the lock (the key comes from where
   python.org says, and must have that fingerprint).
2. Compiled with the optimizations of CPython (PGO and LTO), without what Tensela does not use (tkinter, curses,
   readline, dbm), into the layout the AppImage takes (`python/bin`, `python/lib/python3.13`).
3. The libraries of the system its modules need and a desktop may lack (OpenSSL, libffi, SQLite) copied beside it, in
   `python/lib`, and found from there (`$ORIGIN` in the modules), with the package of Ubuntu each one comes from, its
   version and its SHA-256 written in `python/BUILD-INFO.json`.
4. Moved to another folder, it runs and imports what Tensela needs; then a part of the tests of CPython.

    python3 tools/build_python_linux.py build/python      # → build/python/python-3.13.18-linux-x86_64.tar.gz

It needs, from the packages of Ubuntu: build-essential, pkg-config, patchelf, gnupg and the -dev packages of OpenSSL,
libffi, zlib, bzip2, xz, SQLite and uuid (the workflow installs them).
"""
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LOCK = ROOT / "tools" / "appimage.lock.json"
#: What every Linux with a desktop has: not copied (the C library, and the small libraries of compression and uuid).
SYSTEM = re.compile(r"^(ld-linux.*|libc|libm|libpthread|libdl|librt|libutil|libz|liblzma|libbz2|libuuid|libgcc_s)\.so")
#: What the modules of Tensela and its libraries import: all must be there.
MUST_IMPORT = ["ssl", "sqlite3", "ctypes", "lzma", "bz2", "zlib", "uuid", "hashlib", "decimal", "json", "zipfile",
               "tarfile", "multiprocessing", "concurrent.futures", "xml.etree.ElementTree", "pyexpat", "unicodedata",
               "venv", "ensurepip"]
#: The tests of CPython run on the result: what Tensela leans on. Not test_subprocess: some of its tests start Python
#: without saying where it is (an empty environment, no path to the program), and a Python made to be moved then
#: looks for itself where it was compiled (/python); Tensela always starts it by its full path.
TESTS = ["test_ssl", "test_sqlite3", "test_ctypes", "test_lzma", "test_bz2", "test_zlib", "test_hashlib",
         "test_decimal", "test_json", "test_zipfile", "test_tarfile", "test_uuid", "test_math", "test_struct",
         "test_venv"]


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
    gpg = ["gpg", "--homedir", str(home), "--batch", "--no-tty"]
    key = work / "release-manager.asc"
    fetch(pinned["signer"]["key"], key)
    subprocess.run(gpg + ["--import", str(key)], check=True, capture_output=True)
    wanted = pinned["signer"]["fingerprint"].replace(" ", "").upper()
    status = subprocess.run(gpg + ["--status-fd", "1", "--verify", str(signature), str(tarball)],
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


def compile_python(tarball, work, staging):
    with tarfile.open(tarball) as archive:
        archive.extractall(work, filter="data")
    source = work / tarball.name.replace(".tar.xz", "")
    jobs = str(os.cpu_count() or 2)
    configure = ["./configure", "--prefix=/python", "--enable-optimizations", "--with-lto",
                 "--with-ensurepip=no", "--without-readline",
                 "py_cv_module__tkinter=n/a", "py_cv_module__curses=n/a", "py_cv_module__curses_panel=n/a",
                 "py_cv_module__dbm=n/a", "py_cv_module__gdbm=n/a"]
    say("configure: " + " ".join(configure[1:]))
    subprocess.run(configure, cwd=source, check=True)
    say(f"compiling with {jobs} processors (PGO runs the tests of CPython to learn: a while)")
    subprocess.run(["make", f"-j{jobs}"], cwd=source, check=True)
    subprocess.run(["make", "install", f"DESTDIR={staging}"], cwd=source, check=True)
    lib = staging / "python" / "lib"
    for static in [*lib.glob("libpython*.a"), *lib.glob("python3.13/config-*/libpython*.a")]:
        static.unlink()                          # to compile programs that carry Python inside: not for Tensela
    return staging / "python"


def needed_libraries(elf):
    """The libraries an ELF file asks for, as this system finds them: {name: path}."""
    found = {}
    for line in subprocess.run(["ldd", str(elf)], capture_output=True, text=True).stdout.splitlines():
        match = re.match(r"\s*(\S+) => (/\S+)", line)
        if match:
            found[match.group(1)] = match.group(2)
    return found


def package_of(path):
    """The package of Ubuntu a library comes from, and its version."""
    real = os.path.realpath(path)
    for candidate in (path, real, real.replace("/usr/lib/", "/lib/", 1), real.replace("/lib/", "/usr/lib/", 1)):
        owner = subprocess.run(["dpkg", "-S", candidate], capture_output=True, text=True)
        if owner.returncode == 0:
            name = owner.stdout.split(":", 1)[0].strip()
            version = subprocess.run(["dpkg-query", "-W", "-f", "${Version}", name], capture_output=True,
                                     text=True).stdout.strip()
            return name, version
    return "?", "?"


def with_its_libraries(prefix):
    """The libraries its modules need that a desktop may lack, copied into prefix/lib and found from there."""
    lib = prefix / "lib"
    modules = sorted((lib / "python3.13" / "lib-dynload").glob("*.so")) + [prefix / "bin" / "python3.13"]
    copied = {}
    for module in modules:
        needs = {name: path for name, path in needed_libraries(module).items()
                 if not SYSTEM.match(name) and not path.startswith(str(prefix))}
        for name, path in needs.items():
            if name not in copied:
                target = lib / name
                shutil.copy2(os.path.realpath(path), target)
                os.chmod(target, 0o755)
                package, version = package_of(path)
                copied[name] = {"from": path, "package": package, "version": version, "sha256": sha256(target)}
                say(f"{name} ← {package} {version}")
        if needs:
            # lib-dynload is lib/python3.13/lib-dynload: the libraries are two folders up; the program, one.
            where = "$ORIGIN/../.." if module.suffix == ".so" else "$ORIGIN/../lib"
            subprocess.run(["patchelf", "--set-rpath", where, str(module)], check=True)
    for name in list(copied):                    # what the copied libraries ask for in turn (libssl → libcrypto)
        subprocess.run(["patchelf", "--set-rpath", "$ORIGIN", str(lib / name)], check=True)
    return copied


def moved_and_checked(prefix, out):
    """Moved to a folder of another name, with nothing of the system's libraries path, it runs and imports."""
    elsewhere = out / "moved"
    shutil.rmtree(elsewhere, ignore_errors=True)
    shutil.copytree(prefix, elsewhere / "python", symlinks=True)
    python = elsewhere / "python" / "bin" / "python3"
    env = {k: v for k, v in os.environ.items() if k not in ("LD_LIBRARY_PATH", "PYTHONHOME", "PYTHONPATH")}
    code = ("import sys, ssl, sqlite3\n" + "".join(f"import {m}\n" for m in MUST_IMPORT) +
            "print(sys.version.split()[0], sys.prefix, ssl.OPENSSL_VERSION, 'SQLite', sqlite3.sqlite_version)\n")
    done = subprocess.run([str(python), "-I", "-c", code], capture_output=True, text=True, env=env)
    if done.returncode != 0:
        raise SystemExit("the moved Python does not run:\n" + done.stderr)
    say("moved elsewhere, it runs: " + done.stdout.strip())
    for module in sorted((elsewhere / "python" / "lib" / "python3.13" / "lib-dynload").glob("*.so")):
        missing = [line for line in subprocess.run(["ldd", str(module)], capture_output=True,
                                                   text=True).stdout.splitlines() if "not found" in line]
        if missing:
            raise SystemExit(f"{module.name}: {missing}")
    say(f"the tests of CPython that Tensela leans on: {' '.join(TESTS)}")
    subprocess.run([str(python), "-I", "-m", "test", "-j0", "--timeout", "900"] + TESTS, check=True, env=env)
    return elsewhere / "python"


def main(args):
    out = Path(args[0] if args else "build/python").resolve()
    shutil.rmtree(out, ignore_errors=True)
    work, staging = out / "work", out / "staging"
    work.mkdir(parents=True)
    tarball, digest = checked_source(work)
    prefix = compile_python(tarball, work, staging)
    copied = with_its_libraries(prefix)
    version = tarball.name.replace("Python-", "").replace(".tar.xz", "")
    info = {"python": version, "source": tarball.name, "source_sha256": digest,
            "built_on": " ".join(Path("/etc/os-release").read_text().split("PRETTY_NAME=")[1].split("\n")[0]
                                 .strip('"').split()),
            "commit": os.environ.get("GITHUB_SHA", ""), "run": os.environ.get("GITHUB_RUN_ID", ""),
            "libraries": copied}
    (prefix / "BUILD-INFO.json").write_text(json.dumps(info, indent=2) + "\n")
    moved_and_checked(prefix, out)
    target = out / f"python-{version}-linux-x86_64.tar.gz"
    with tarfile.open(target, "w:gz") as archive:
        archive.add(prefix, arcname="python")
    say(f"{target} ({target.stat().st_size / 1e6:.0f} MB), SHA-256 {sha256(target)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
