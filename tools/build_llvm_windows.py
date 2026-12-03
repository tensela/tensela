"""LLVM for Windows, compiled by us (docs/plan-mesa-windows.md): only what Mesa's llvmpipe needs, from the signed
source of the LLVM project.

The official LLVM for Windows was built with zlib, zstd and libxml2, which it does not bring (llvm-config asks for
zs.lib, xml2s.lib and a zstd_static.lib on a drive of the machine that built it), so Mesa could not link against it.
This one has none of them: only the X86 target, static, Release, without assertions, with the static runtime of
MSVC (/MT) Mesa uses, and /Brepro (no time stamps in the files).

1. The source, by its SHA-256 as tools/appimage.lock.json pins it (`llvm_source`), its provenance attestation from
   llvm/llvm-project and the signature of one of LLVM's release managers (their keys, from releases.llvm.org).
2. Configured with CMake and compiled with Ninja and MSVC; installed: the libraries, the headers, llvm-config and the
   CMake files.
3. Packed as a tar.gz whose bytes depend only on its files (sorted, a fixed date, no owners).

    python tools/build_llvm_windows.py build/llvm      (on Windows, with Visual Studio and CMake; GH_TOKEN)

At the end, build/llvm/out/llvm-<version>-windows-x64.tar.gz, and its SHA-256 printed.
"""
from __future__ import annotations

import gzip
import io
import json
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_mesa_windows import checked_attestation, msvc_environment, pinned  # noqa: E402
from python_source import fetch, gpg_path, gpg_program, say, sha256  # noqa: E402

#: 2026-12-02, the day of LLVM 23.1.7: the date of every file in the package (no clock in it).
EPOCH = 1796169600


def checked_source(work: Path) -> Path:
    item = pinned("llvm_source")
    tarball = work / item["url"].rsplit("/", 1)[1]
    fetch(item["url"], tarball)
    fetch(item["attestation"], tarball.with_name(tarball.name + ".jsonl"))
    fetch(item["signature"], tarball.with_name(tarball.name + ".sig"))
    found = sha256(tarball)
    if found != item["sha256"]:
        raise SystemExit(f"{tarball.name}: SHA-256 {found}, the lock says {item['sha256']}")
    say(f"{tarball.name}: SHA-256 {found}, as the lock says")
    checked_attestation("llvm_source", tarball, tarball.with_name(tarball.name + ".jsonl"))
    # The signature: by any of the release managers whose fingerprints the lock lists.
    home = Path(tempfile.mkdtemp(prefix="gnupg-"))
    os.chmod(home, 0o700)
    program = gpg_program()
    gpg = [program, "--homedir", gpg_path(home, program), "--batch", "--no-tty"]
    keys = work / "llvm-release-keys.asc"
    fetch(item["signer"]["key"], keys)
    subprocess.run(gpg + ["--import", gpg_path(keys, program)], capture_output=True, text=True, check=True)
    status = subprocess.run(gpg + ["--status-fd", "1", "--verify", gpg_path(tarball.with_name(tarball.name + ".sig"),
                                                                          program), gpg_path(tarball, program)],
                            capture_output=True, text=True)
    good = [line.split() for line in status.stdout.splitlines() if line.startswith("[GNUPG:] VALIDSIG ")]
    allowed = {f.replace(" ", "").upper() for f in item["signer"]["fingerprints"]}
    if status.returncode != 0 or not good or not ({good[0][2], good[0][-1]} & allowed):
        print(status.stdout, status.stderr, sep="\n")
        raise SystemExit(f"{tarball.name}: not signed by a release manager of LLVM")
    say(f"{tarball.name}: signed by a release manager of LLVM ({good[0][-1]})")
    return tarball


def unpacked(tarball: Path, work: Path) -> Path:
    """Of the whole llvm-project, what LLVM itself builds with: llvm/, cmake/, third-party/ and libc/ (LLVM 23 shares
    some of libc's code)."""
    source = work / "src"
    shutil.rmtree(source, ignore_errors=True)
    say("unpacking llvm, cmake, third-party and libc")
    with tarfile.open(tarball) as t:
        top = t.next().name.split("/")[0]
        wanted = [m for m in t.getmembers()
                  if m.name.split("/")[1:2] in (["llvm"], ["cmake"], ["third-party"], ["libc"])]
        t.extractall(work, members=wanted, filter="data")
    (work / top).rename(source)
    return source


def compiled(source: Path, work: Path, env: dict) -> Path:
    build, install = work / "b", work / "install"
    for folder in (build, install):
        shutil.rmtree(folder, ignore_errors=True)
    run_env = dict(env)
    key = next((k for k in run_env if k.upper() == "PATH"), "PATH")
    run_env[key] = os.pathsep.join([str(Path(sys.executable).parent / "Scripts"), run_env.get(key, "")])
    repro = "/Brepro"
    options = [
        "-G", "Ninja", "-S", str(source / "llvm"), "-B", str(build),
        "-DCMAKE_BUILD_TYPE=Release", f"-DCMAKE_INSTALL_PREFIX={install}",
        "-DCMAKE_MSVC_RUNTIME_LIBRARY=MultiThreaded",                       # /MT, as Mesa
        f"-DCMAKE_C_FLAGS={repro}", f"-DCMAKE_CXX_FLAGS={repro}",
        f"-DCMAKE_EXE_LINKER_FLAGS={repro}", f"-DCMAKE_SHARED_LINKER_FLAGS={repro}",
        f"-DCMAKE_STATIC_LINKER_FLAGS={repro}",
        "-DLLVM_TARGETS_TO_BUILD=X86", "-DLLVM_ENABLE_PROJECTS=", "-DLLVM_ENABLE_RUNTIMES=",
        "-DLLVM_ENABLE_ASSERTIONS=OFF", "-DLLVM_ENABLE_ZLIB=OFF", "-DLLVM_ENABLE_ZSTD=OFF",
        "-DLLVM_ENABLE_LIBXML2=OFF", "-DLLVM_ENABLE_LIBEDIT=OFF", "-DLLVM_ENABLE_LIBPFM=OFF",
        "-DLLVM_ENABLE_DIA_SDK=OFF", "-DLLVM_ENABLE_PDB=OFF", "-DLLVM_APPEND_VC_REV=OFF",
        "-DLLVM_INCLUDE_TESTS=OFF", "-DLLVM_INCLUDE_EXAMPLES=OFF", "-DLLVM_INCLUDE_BENCHMARKS=OFF",
        "-DLLVM_INCLUDE_DOCS=OFF", "-DLLVM_INCLUDE_UTILS=OFF",
        # Tools on (llvm-config needs its install target), but only what the distribution names is compiled.
        "-DLLVM_BUILD_TOOLS=ON",
        "-DLLVM_DISTRIBUTION_COMPONENTS=llvm-libraries;llvm-headers;llvm-config;cmake-exports",
    ]
    say("configuring LLVM")
    subprocess.run(["cmake"] + options, env=run_env, check=True)
    say("compiling LLVM (the libraries Mesa needs, llvm-config)")
    subprocess.run(["cmake", "--build", str(build), "--target", "install-distribution"], env=run_env, check=True)
    config = install / "bin" / "llvm-config.exe"
    if not config.is_file():
        raise SystemExit("llvm-config was not installed")
    shown = subprocess.run([str(config), "--version", "--build-mode", "--assertion-mode", "--system-libs",
                            "--link-static"], capture_output=True, text=True, check=True).stdout
    say("llvm-config: " + " ".join(shown.split()))
    return install


def packed(install: Path, out: Path, version: str) -> Path:
    """A tar.gz whose bytes depend only on its files: in order, with a fixed date and no owners."""
    out.mkdir(parents=True, exist_ok=True)
    target = out / f"llvm-{version}-windows-x64.tar.gz"
    top = f"llvm-{version}-windows-x64"
    data = io.BytesIO()
    with tarfile.open(fileobj=data, mode="w", format=tarfile.PAX_FORMAT) as t:
        for path in sorted(install.rglob("*")):
            info = t.gettarinfo(str(path), arcname=f"{top}/{path.relative_to(install).as_posix()}")
            info.mtime, info.uid, info.gid, info.uname, info.gname = EPOCH, 0, 0, "", ""
            info.mode = 0o755 if path.is_dir() or path.suffix == ".exe" else 0o644
            info.pax_headers = {}
            if path.is_file():
                with open(path, "rb") as f:
                    t.addfile(info, f)
            else:
                t.addfile(info)
    with open(target, "wb") as raw, gzip.GzipFile(fileobj=raw, mode="wb", mtime=0, filename="") as z:
        z.write(data.getvalue())
    return target


def main(args) -> int:
    work = Path(args[0] if args else "build/llvm").resolve()
    work.mkdir(parents=True, exist_ok=True)
    version = pinned("llvm_source")["url"].rsplit("/", 1)[1].split("-")[2].removesuffix(".src.tar.xz")
    tarball = checked_source(work)
    source = unpacked(tarball, work)
    install = compiled(source, work, msvc_environment())
    target = packed(install, work / "out", version)
    say(f"{target.name}: SHA-256 {sha256(target)} ({target.stat().st_size // (1 << 20)} MB)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
