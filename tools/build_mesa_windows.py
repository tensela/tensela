"""Mesa's OpenGL drawn by the processor (llvmpipe) for Windows, compiled by us (docs/plan-mesa-windows.md): the
two files Tensela carries in python\\mesa (opengl32.dll and libgallium_wgl.dll).

1. Each piece checked as tools/appimage.lock.json pins it: the source of Mesa by its SHA-256 and the signature of a
   release maintainer of Mesa; the official LLVM for Windows by its SHA-256, its provenance attestation from
   llvm/llvm-project and the signature of its release managers; win_flex_bison by its SHA-256.
2. Compiled with MSVC and meson, statically against LLVM, with the runtime of MSVC LLVM was built with (/MT), without
   anything meson would download, and with what makes it reproducible: /Brepro (no time stamps in the files), always
   the same folders.
3. Built twice, from scratch, in the same folder: the two builds must give the same files, byte by byte.

    python tools/build_mesa_windows.py build/mesa      (on Windows, with Visual Studio; GH_TOKEN for the attestation)

At the end, build/mesa/out holds the two files, and their SHA-256 are printed.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from python_source import LOCK, fetch, gpg_path, gpg_program, say, sha256  # noqa: E402

FILES = ("opengl32.dll", "libgallium_wgl.dll")
#: The options of Mesa 26.3 for this build: only llvmpipe and desktop OpenGL for Windows; nothing that needs other
#: libraries (zlib, zstd, expat) nor that meson would fetch from the internet.
OPTIONS = [
    "--buildtype=release", "--wrap-mode=nodownload", "-Db_vscrt=mt",
    "-Dplatforms=windows", "-Dgallium-drivers=llvmpipe", "-Dvulkan-drivers=[]", "-Dvideo-codecs=[]",
    "-Dllvm=enabled", "-Dshared-llvm=disabled",
    "-Dgles1=disabled", "-Dgles2=disabled", "-Degl=disabled", "-Dgbm=disabled", "-Dglx=disabled",
    "-Dzlib=disabled", "-Dzstd=disabled", "-Dshader-cache=disabled", "-Dexpat=disabled",
    "-Dmicrosoft-clc=disabled", "-Dvalgrind=disabled", "-Dlibunwind=disabled", "-Dbuild-tests=false",
    "-Dc_args=/Brepro", "-Dcpp_args=/Brepro", "-Dc_link_args=/Brepro", "-Dcpp_link_args=/Brepro",
]


def pinned(name: str) -> dict:
    return json.loads(LOCK.read_text(encoding="utf-8"))["downloads"][name]


def checked_hash(name: str, path: Path) -> None:
    found, wanted = sha256(path), pinned(name).get("sha256", "")
    if wanted and found != wanted:
        raise SystemExit(f"{path.name}: SHA-256 {found}, the lock says {wanted}")
    say(f"{path.name}: SHA-256 {found}" + (", as the lock says" if wanted else ": to be written in the lock"))


def checked_signature(name: str, path: Path, signature: Path) -> None:
    """The signature of `path` by the key whose fingerprint the lock gives (the key from where the lock says)."""
    item = pinned(name)
    home = Path(tempfile.mkdtemp(prefix="gnupg-"))
    os.chmod(home, 0o700)
    program = gpg_program()
    gpg = [program, "--homedir", gpg_path(home, program), "--batch", "--no-tty"]
    key = path.parent / (name + "-key.asc")
    fetch(item["signer"]["key"], key)
    imported = subprocess.run(gpg + ["--import", gpg_path(key, program)], capture_output=True, text=True)
    if imported.returncode != 0:
        raise SystemExit("gpg could not import the key:\n" + imported.stdout + imported.stderr)
    wanted = item["signer"]["fingerprint"].replace(" ", "").upper()
    status = subprocess.run(gpg + ["--status-fd", "1", "--verify", gpg_path(signature, program), gpg_path(path, program)],
                            capture_output=True, text=True)
    good = [line.split() for line in status.stdout.splitlines() if line.startswith("[GNUPG:] VALIDSIG ")]
    if status.returncode != 0 or not good or wanted not in (good[0][2], good[0][-1]):
        print(status.stdout, status.stderr, sep="\n")
        raise SystemExit(f"{path.name}: not signed by {wanted} ({item['signer']['who']})")
    say(f"{path.name}: signed by {item['signer']['who'].split(',')[0]} ({wanted})")


def checked_attestation(name: str, path: Path, bundle: Path) -> None:
    item = pinned(name)
    done = subprocess.run(["gh", "attestation", "verify", str(path), "--bundle", str(bundle), "--repo",
                           item["attestation_repository"]], capture_output=True, text=True)
    if done.returncode != 0:
        print(done.stdout, done.stderr, sep="\n")
        raise SystemExit(f"{path.name}: its attestation from {item['attestation_repository']} does not verify")
    say(f"{path.name}: attested by {item['attestation_repository']}")


def pieces(work: Path) -> tuple[Path, Path, Path]:
    """The three pieces, downloaded and checked: (Mesa's tarball, LLVM's tarball, win_flex_bison's zip)."""
    work.mkdir(parents=True, exist_ok=True)
    mesa = pinned("mesa_source")
    tarball = work / mesa["url"].rsplit("/", 1)[1]
    fetch(mesa["url"], tarball)
    fetch(mesa["signature"], work / (tarball.name + ".sig"))
    checked_hash("mesa_source", tarball)
    checked_signature("mesa_source", tarball, work / (tarball.name + ".sig"))
    llvm = pinned("llvm_windows")
    archive = work / llvm["url"].rsplit("/", 1)[1].replace("+", "_")
    fetch(llvm["url"], archive)
    fetch(llvm["attestation"], archive.with_name(archive.name + ".jsonl"))
    fetch(llvm["signature"], archive.with_name(archive.name + ".sig"))
    checked_hash("llvm_windows", archive)
    checked_attestation("llvm_windows", archive, archive.with_name(archive.name + ".jsonl"))
    checked_signature("llvm_windows", archive, archive.with_name(archive.name + ".sig"))
    tools = pinned("winflexbison_windows")
    flexbison = work / tools["url"].rsplit("/", 1)[1]
    fetch(tools["url"], flexbison)
    checked_hash("winflexbison_windows", flexbison)
    return tarball, archive, flexbison


def unpacked(tarball: Path, archive: Path, flexbison: Path, work: Path) -> tuple[Path, Path, Path]:
    source, llvm, tools = work / "mesa-src", work / "llvm", work / "winflexbison"
    for folder in (source, llvm, tools):
        shutil.rmtree(folder, ignore_errors=True)
    say("unpacking")
    with tarfile.open(tarball) as t:
        t.extractall(work, filter="data")
    (work / tarball.name.removesuffix(".tar.xz")).rename(source)
    # Of LLVM, what Mesa needs (llvm-config, the headers, the libraries): not its 4 GB of tools.
    with tarfile.open(archive) as t:
        top = t.next().name.split("/")[0]
        wanted = [m for m in t.getmembers()
                  if m.name.startswith((f"{top}/include/", f"{top}/lib/")) and not m.name.startswith(f"{top}/lib/clang")
                  or m.name == f"{top}/bin/llvm-config.exe"]
        t.extractall(work, members=wanted, filter="data")
    (work / top).rename(llvm)
    with zipfile.ZipFile(flexbison) as z:
        z.extractall(tools)
    return source, llvm, tools


def msvc_environment() -> dict:
    """The environment of the x64 tools of Visual Studio (vcvars64), as a cmd that ran it would have."""
    vswhere = Path(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")) / \
        "Microsoft Visual Studio" / "Installer" / "vswhere.exe"
    root = subprocess.run([str(vswhere), "-latest", "-products", "*", "-requires",
                           "Microsoft.VisualStudio.Component.VC.Tools.x86.x64", "-property", "installationPath"],
                          capture_output=True, text=True, check=True).stdout.strip()
    vcvars = Path(root) / "VC" / "Auxiliary" / "Build" / "vcvars64.bat"
    out = subprocess.run(f'cmd /s /c ""{vcvars}" >nul && set"', capture_output=True, text=True, shell=True,
                         check=True).stdout
    return dict(line.split("=", 1) for line in out.splitlines() if "=" in line)


def built(source: Path, llvm: Path, tools: Path, folder: Path, env: dict) -> dict[str, Path]:
    """One build from scratch in `folder`: {file: its path}."""
    shutil.rmtree(folder, ignore_errors=True)
    run_env = dict(env)
    # Windows calls it «Path» (vcvars too): one key only, whatever its case, or the compiler's folders are lost.
    key = next((k for k in run_env if k.upper() == "PATH"), "PATH")
    run_env[key] = os.pathsep.join([str(llvm / "bin"), str(tools), str(Path(sys.executable).parent / "Scripts"),
                                    run_env.get(key, "")])
    run_env["SOURCE_DATE_EPOCH"] = "1794960000"            # (2026-11-18: Mesa 26.3.1 day; no clock in the files)
    meson = [sys.executable, "-m", "mesonbuild.mesonmain"]
    say("configuring Mesa")
    subprocess.run(meson + ["setup", str(folder), str(source)] + OPTIONS, env=run_env, check=True)
    say("compiling Mesa")
    subprocess.run(meson + ["compile", "-C", str(folder)], env=run_env, check=True)
    found = {}
    for name in FILES:
        hits = sorted(folder.rglob(name))
        if not hits:
            raise SystemExit(f"{name} was not built")
        found[name] = hits[0]
    return found


def main(args) -> int:
    work = Path(args[0] if args else "build/mesa").resolve()
    tarball, archive, flexbison = pieces(work)
    source, llvm, tools = unpacked(tarball, archive, flexbison, work)
    env = msvc_environment()
    folder = work / "b"                                    # the same folder both times: the same paths inside
    first = built(source, llvm, tools, folder, env)
    out = work / "out"
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir()
    for name, path in first.items():
        shutil.copy2(path, out / name)
    once = {name: sha256(out / name) for name in FILES}
    second = built(source, llvm, tools, folder, env)
    twice = {name: sha256(path) for name, path in second.items()}
    for name in FILES:
        say(f"{name}: {once[name]} ({(out / name).stat().st_size // 1024} KB)")
    different = [name for name in FILES if once[name] != twice[name]]
    if different:
        for name in different:
            say(f"{name}: the second build gave {twice[name]}")
        raise SystemExit("not reproducible: " + ", ".join(different))
    say("reproducible: the two builds gave the same files, byte by byte")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
