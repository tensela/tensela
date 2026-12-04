"""The folder of Tensela for Windows, in a .zip: unpacked anywhere, Tensela.exe opens it (nothing to install).

It runs on Windows (the machine of GitHub Actions, .github/workflows/windows-folder.yml). Everything comes from the
lock (tools/appimage.lock.json) and is checked against it before it is used:

- the portable Python for Windows: ours (compiled from python.org's source, python-windows.yml; PYTHON_ARCHIVE names
  it, `python_windows_built` in the lock), or python-build-standalone's (`python_windows`), checked by its SHA-256;
- the libraries, the same versions as the AppImage, their wheels for Windows by their hashes
  (tools/windows-requirements.txt, written by `tools/appimage_lock.py --windows`);
- Mesa (`mesa_windows_built`, ours): the OpenGL drawn by the processor, in python/mesa/, which Tensela loads only when the
  computer has no OpenGL 3.2 of its own (ui/opengl_choice.py).

The folder:

    Tensela-<version>-windows-x64/
        Tensela.exe          the window (it starts python/pythonw.exe with Tensela)
        tensela-cli.exe      the same as `tensela` on Linux: computes a project and exports it, in a terminal
        README.txt
        python/              the portable Python, the libraries, Tensela, and mesa/

The two .exe are our launcher (packaging/windows/launcher.c, compiled here with the icon of Tensela): each starts
python/pythonw.exe (or python.exe) beside itself, in isolated mode, so the folder works wherever it is unpacked.

With Inno Setup at hand (INNO_SETUP, the path of its ISCC.exe), also the installer, made from the same folder
(packaging/windows/tensela.iss): for this person by default, without asking for an administrator; the menu entry, the
.tela files with a double click, and the uninstaller in Settings.

    python tools/build_windows.py            # → build/windows/Tensela-<version>-windows-x64.zip
    INNO_SETUP=…/ISCC.exe python tools/build_windows.py        # and Tensela-<version>-windows-x64-setup.exe
    MSIX=1 python tools/build_windows.py                       # and Tensela-<version>-windows-x64.msix (the Store)
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BUILD = ROOT / "build" / "windows"
DOWNLOADS = BUILD / "downloads"
LOCK = ROOT / "tools" / "appimage.lock.json"
REQUIREMENTS = ROOT / "tools" / "windows-requirements.txt"

#: Parts of the standard library that an app does not need (as in the AppImage).
STDLIB_OUT = ["test", "idlelib", "tkinter", "turtledemo", "ensurepip", "lib2to3", "pydoc_data"]
#: Inside the libraries: the tools of Qt for developers, its headers and stubs, and its other translations.
TRIM = ["PySide6/*.exe", "PySide6/qml", "PySide6/include", "PySide6/typesystems", "PySide6/glue", "PySide6/*.pyi",
        "PySide6/metatypes", "PySide6/scripts", "shiboken6/*.pyi", "pip", "pip-*.dist-info"]
KEEP_TRANSLATIONS = re.compile(r"^qt(base)?_(es|en)\.qm$")

README = """Tensela {version} for Windows (portable, a first version for testing)

Unpack this folder wherever you like (your Documents, a USB stick…) and open Tensela.exe. Nothing is installed:
to remove it, delete the folder. The preferences are kept in %APPDATA%\\Tensela\\Tensela.ini.

On a computer without a graphics card (a virtual machine, a remote desktop), the 3D view is drawn by the processor
(Mesa, in python\\mesa): slower, but it opens. tensela-cli.exe computes a project and exports it from a terminal.

Windows may say that it protected your computer: the folder is not signed yet. «More info» → «Run anyway».

Tensela {version} para Windows (portable, una primera versión para probar): descomprime la carpeta donde quieras y
abre Tensela.exe. No se instala nada: para quitarla, borra la carpeta.
"""


def say(text: str) -> None:
    print(f"==> {text}", flush=True)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def pinned(key: str) -> dict:
    return json.loads(LOCK.read_text(encoding="utf-8"))["downloads"][key]


def downloaded(key: str) -> Path:
    """The file of the lock, downloaded (once) and checked by its SHA-256; refused if it does not match."""
    item = pinned(key)
    target = DOWNLOADS / urllib.parse.unquote(item["url"].rsplit("/", 1)[1])
    DOWNLOADS.mkdir(parents=True, exist_ok=True)
    if not target.is_file() or sha256(target) != item["sha256"]:
        say(f"downloading {item['url']}")
        urllib.request.urlretrieve(item["url"], target)
    if sha256(target) != item["sha256"]:
        target.unlink()
        raise SystemExit(f"{key}: the download is not the file of the lock")
    say(f"{target.name}: the SHA-256 of the lock")
    return target


def our_python() -> Path | None:
    """Our Python for Windows (security level 2: python-windows.yml), when PYTHON_ARCHIVE names it: checked by the
    SHA-256 the lock writes for it (`python_windows_built`; the workflow checks its attestation before). Without it,
    python-build-standalone's, by the lock too."""
    archive = os.environ.get("PYTHON_ARCHIVE")
    if not archive:
        return None
    path = Path(archive)
    if sha256(path) != pinned("python_windows_built")["sha256"]:
        raise SystemExit(f"{path.name}: not the SHA-256 of python_windows_built in the lock")
    say(f"{path.name}: our Python, SHA-256 as in the lock")
    return path


def python(folder: Path) -> Path:
    """The portable Python in folder/python (the archive holds it under python/)."""
    with tarfile.open(our_python() or downloaded("python_windows")) as archive:
        archive.extractall(folder, filter="data")
    home = folder / "python"
    for name in STDLIB_OUT:
        shutil.rmtree(home / "Lib" / name, ignore_errors=True)
    shutil.rmtree(home / "include", ignore_errors=True)
    say("portable Python")
    return home


def libraries(home: Path) -> None:
    """The libraries of the lock, by the hashes of their wheels for Windows; nothing else (no dependencies)."""
    subprocess.run([str(home / "python.exe"), "-m", "pip", "install", "--quiet", "--no-cache-dir", "--require-hashes",
                    "--only-binary=:all:", "--no-deps", "--no-compile", "--no-warn-script-location",
                    "-r", str(REQUIREMENTS)], check=True)
    say(f"{sum(1 for line in REQUIREMENTS.read_text().splitlines() if '==' in line)} libraries, by their hashes")


def tensela(site: Path) -> str:
    source = ROOT / "src" / "tensela"
    shutil.copytree(source, site / "tensela", ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    manuals = sorted((site / "tensela" / "help").glob("tensela-manual-*.html"))
    say(f"Tensela, with {len(manuals)} manual(s) inside" + ("" if manuals else " (Help opens tensela.com's)"))
    return re.search(r'__version__ = "([^"]+)"', (source / "__init__.py").read_text(encoding="utf-8")).group(1)


def mesa(home: Path) -> None:
    """Our Mesa's two files of OpenGL (mesa-windows.yml; the workflow checks their attestation before and leaves them
    in MESA_FOLDER), each checked by its own SHA-256 in the lock (`mesa_windows_built`), in python/mesa."""
    item = pinned("mesa_windows_built")
    source = os.environ.get("MESA_FOLDER")
    if not source:
        raise SystemExit("MESA_FOLDER: our Mesa, the artifact mesa-windows of the run the lock names "
                         "(windows-folder.yml downloads it and checks its attestation)")
    folder = home / "mesa"
    folder.mkdir()
    for name, fingerprint in item["files"].items():
        path = Path(source) / name
        if not path.is_file() or sha256(path) != fingerprint:
            raise SystemExit(f"Mesa: {name} is not the file of the lock")
        shutil.copy2(path, folder / name)
    say("Mesa (ours, compiled from its signed source), for computers without OpenGL 3.2")


def launchers(folder: Path, home: Path, version: str) -> None:
    """Tensela.exe and tensela-cli.exe: our launcher (packaging/windows/launcher.c), with the icon of Tensela,
    compiled with the compiler of Visual Studio (found with vswhere, as on the machines of GitHub)."""
    work = BUILD / "launcher"
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True)
    for name in ("launcher.c", "launcher.rc"):
        shutil.copy2(ROOT / "packaging" / "windows" / name, work / name)
    icon(ROOT / "src" / "tensela" / "ui" / "brand" / "tensela-512.png", work / "tensela.ico", home)
    numbers = ",".join((re.findall(r"\d+", version) + ["0"] * 4)[:4])
    (work / "version.h").write_text(f'#define VERSION_NUMBERS {numbers}\n#define VERSION_TEXT "{version}"\n',
                                    encoding="ascii")
    vswhere = Path(os.environ["ProgramFiles(x86)"]) / "Microsoft Visual Studio" / "Installer" / "vswhere.exe"
    studio = subprocess.run([str(vswhere), "-latest", "-products", "*", "-requires",
                             "Microsoft.VisualStudio.Component.VC.Tools.x86.x64", "-property", "installationPath"],
                            capture_output=True, text=True, check=True).stdout.strip()
    vcvars = Path(studio) / "VC" / "Auxiliary" / "Build" / "vcvars64.bat"
    steps = [f'call "{vcvars}" >nul', "rc /nologo /fo window.res launcher.rc",
             "rc /nologo /DCONSOLE /fo terminal.res launcher.rc",
             "cl /nologo /O2 /W3 /Fe:Tensela.exe launcher.c window.res user32.lib gdi32.lib /link /SUBSYSTEM:WINDOWS",
             "cl /nologo /O2 /W3 /DCONSOLE /Fe:tensela-cli.exe launcher.c terminal.res user32.lib "
             "/link /SUBSYSTEM:CONSOLE"]
    (work / "build.bat").write_text("@echo off\r\n" + "\r\n".join(f"{step} || exit /b 1" for step in steps) + "\r\n",
                                    encoding="ascii")                   # (cmd and Python quote differently)
    subprocess.run(["cmd", "/c", "build.bat"], cwd=work, check=True)
    for name in ("Tensela.exe", "tensela-cli.exe"):
        shutil.copy2(work / name, folder / name)
    say(f"Tensela.exe and tensela-cli.exe, with the icon and the data of Tensela {version}")


def trim(site: Path) -> None:
    removed = 0
    for pattern in TRIM:
        for path in site.glob(pattern):
            shutil.rmtree(path) if path.is_dir() else path.unlink()
            removed += 1
    for path in (site / "PySide6" / "translations").glob("*.qm"):
        if not KEEP_TRANSLATIONS.match(path.name):
            path.unlink()
            removed += 1
    say(f"{removed} parts of Qt and pip left out")


def icon(png: Path, ico: Path, home: Path) -> None:
    """An .ico of every size Windows asks for, from a PNG (with the Pillow of the folder's Python)."""
    subprocess.run([str(home / "python.exe"), "-I", "-c",
                    "import sys; from PIL import Image; Image.open(sys.argv[1]).save(sys.argv[2], "
                    "sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])",
                    str(png), str(ico)], check=True)


def installer(folder: Path, version: str, iscc: Path) -> Path:
    """Tensela-<version>-windows-x64-setup.exe, from the folder, with Inno Setup (packaging/windows/tensela.iss)."""
    work = BUILD / "installer"
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True)
    brand = ROOT / "src" / "tensela" / "ui" / "brand"
    home = folder / "python"
    icon(brand / "tensela-512.png", work / "tensela.ico", home)
    icon(brand / "application-x-tensela-256.png", work / "tensela-file.ico", home)
    numbers = ".".join((re.findall(r"\d+", version) + ["0"] * 4)[:4])
    subprocess.run([str(iscc), "/Qp", f"/DVersion={version}", f"/DVersionNumbers={numbers}", f"/DSource={folder}",
                    f"/DOutput={BUILD}", f"/DIconApp={work / 'tensela.ico'}",
                    f"/DIconFile={work / 'tensela-file.ico'}", str(ROOT / "packaging" / "windows" / "tensela.iss")],
                   check=True)
    target = BUILD / f"Tensela-{version}-windows-x64-setup.exe"
    say(f"{target} ({target.stat().st_size / 1e6:.0f} MB), SHA-256 {sha256(target)}")
    return target


#: The identity of the package, the one the Store gave when the name Tensela was reserved (Partner Center, Product
#: identity). It is public: anyone who installs it sees it. MSIX_NAME, MSIX_PUBLISHER and MSIX_PUBLISHER_NAME change it
#: for a test.
MSIX_IDENTITY = {"name": "Tensela.Tensela", "publisher": "CN=715E5696-6F2D-4EE8-BBE7-F82849CBA4F2",
                 "publisher_name": "Tensela"}
#: The pictures Windows asks of a package: (file, width, height, picture), the logo centred on a clear background.
MSIX_ASSETS = [("Square44x44Logo.png", 44, 44, "tensela"), ("Square150x150Logo.png", 150, 150, "tensela"),
               ("Wide310x150Logo.png", 310, 150, "tensela"), ("StoreLogo.png", 50, 50, "tensela"),
               ("Square44x44Logo.targetsize-256_altform-unplated.png", 256, 256, "tensela"),
               ("Square44x44Logo.targetsize-48_altform-unplated.png", 48, 48, "tensela"),
               ("FileLogo.png", 256, 256, "application-x-tensela")]


def windows_kit_tool(name: str) -> Path:
    """A program of the Windows SDK (makeappx, signtool), the newest one on the machine."""
    kits = Path(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")) / "Windows Kits" / "10" / "bin"
    found = sorted(kits.glob(f"10.*/x64/{name}"), key=lambda p: [int(x) for x in p.parent.parent.name.split(".")])
    if not found:
        raise SystemExit(f"{name} is not on this machine (the Windows SDK)")
    return found[-1]


def msix(folder: Path, version: str) -> Path:
    """Tensela-<version>-windows-x64.msix, from the folder: the same files, its manifest
    (packaging/windows/AppxManifest.xml) and its pictures. Unsigned: the Store signs it; for a test, signtool."""
    layout = BUILD / "msix"
    shutil.rmtree(layout, ignore_errors=True)
    shutil.copytree(folder, layout)
    (layout / "README.txt").unlink(missing_ok=True)
    assets = layout / "Assets"
    assets.mkdir()
    brand = ROOT / "src" / "tensela" / "ui" / "brand"
    plan = ";".join(f"{name},{w},{h},{brand / (picture + '-512.png' if picture == 'tensela' else picture + '-256.png')}"
                    for name, w, h, picture in MSIX_ASSETS)
    subprocess.run([str(folder / "python" / "python.exe"), "-I", "-c",
                    "import sys; from pathlib import Path; from PIL import Image\n"
                    "for item in sys.argv[2].split(';'):\n"
                    "    name, w, h, source = item.split(',', 3); w, h = int(w), int(h)\n"
                    "    logo = Image.open(source).convert('RGBA'); side = round(min(w, h) * 0.8)\n"
                    "    logo = logo.resize((side, side), Image.LANCZOS)\n"
                    "    canvas = Image.new('RGBA', (w, h), (0, 0, 0, 0))\n"
                    "    canvas.paste(logo, ((w - side) // 2, (h - side) // 2), logo)\n"
                    "    canvas.save(Path(sys.argv[1]) / name)",
                    str(assets), plan], check=True)
    identity = {key: os.environ.get(f"MSIX_{key.upper()}", value) for key, value in MSIX_IDENTITY.items()}
    numbers = ".".join((re.findall(r"\d+", version) + ["0"] * 4)[:4])
    manifest = (ROOT / "packaging" / "windows" / "AppxManifest.xml").read_text(encoding="utf-8")
    for key, value in {**identity, "version": numbers}.items():      # only these four (the comments have braces too)
        manifest = manifest.replace("{" + key + "}", value)
    (layout / "AppxManifest.xml").write_text(manifest, encoding="utf-8")
    target = BUILD / f"Tensela-{version}-windows-x64.msix"
    target.unlink(missing_ok=True)
    packed = subprocess.run([str(windows_kit_tool("makeappx.exe")), "pack", "/o", "/h", "SHA256", "/d", str(layout),
                             "/p", str(target)], capture_output=True, text=True)
    if packed.returncode != 0:                        # what makeappx says is the reason: shown only then (it is long)
        print(packed.stdout[-6000:], packed.stderr[-3000:], sep="\n")
        raise SystemExit("makeappx could not pack the MSIX")
    say(f"{target} ({target.stat().st_size / 1e6:.0f} MB, as {identity['name']}), SHA-256 {sha256(target)}")
    return target


def size(path: Path) -> float:
    return sum(p.stat().st_size for p in path.rglob("*") if p.is_file()) / 1e6


def main() -> int:
    shutil.rmtree(BUILD / "folder", ignore_errors=True)
    staging = BUILD / "folder"
    staging.mkdir(parents=True)
    home = python(staging)
    site = home / "Lib" / "site-packages"
    libraries(home)
    version = tensela(site)
    mesa(home)
    launchers(staging, home, version)
    trim(site)
    shutil.rmtree(home / "Scripts", ignore_errors=True)        # pip's programs, gone with pip
    subprocess.run([str(home / "python.exe"), "-m", "compileall", "-q", "-j", "0", str(home / "Lib")],
                   check=False, stdout=subprocess.DEVNULL)    # (a folder in Program Files cannot write its caches)
    (staging / "README.txt").write_text(README.format(version=version), encoding="utf-8")
    name = f"Tensela-{version}-windows-x64"
    folder = BUILD / name
    shutil.rmtree(folder, ignore_errors=True)
    staging.rename(folder)
    say(f"the folder: {size(folder):.0f} MB")
    target = BUILD / f"{name}.zip"
    target.unlink(missing_ok=True)
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for path in sorted(folder.rglob("*")):
            if path.is_file():
                z.write(path, path.relative_to(BUILD))
    say(f"{target} ({target.stat().st_size / 1e6:.0f} MB), SHA-256 {sha256(target)}")
    if os.environ.get("INNO_SETUP"):
        installer(folder, version, Path(os.environ["INNO_SETUP"]))
    if os.environ.get("MSIX"):
        msix(folder, version)
    return 0


if __name__ == "__main__":
    sys.exit(main())
