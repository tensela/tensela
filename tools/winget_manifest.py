"""The manifests of Tensela for Winget (the package manager of Windows, and of UniGetUI, which shows it), for one
version: the installer published on GitHub, with its fingerprint from the SHA256SUMS of that release.

    .venv/bin/python tools/winget_manifest.py 0.9.7 [path/to/SHA256SUMS]

Writes packaging/winget/<version>/ with the three files that microsoft/winget-pkgs asks for (version, installer and
the English description) and one more in Spanish. Without a SHA256SUMS it takes the one of build/appimage. The
pull request to microsoft/winget-pkgs is opened by hand, with Victor's yes.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
IDENTIFIER = "Tensela.Tensela"
#: The newest one that microsoft/winget-pkgs has in doc/manifest/schema (its moderators ask for it).
SCHEMA = "1.28.0"
#: The AppId of the installer (packaging/windows/tensela.iss): how Windows knows a new version is the same Tensela.
PRODUCT_CODE = "{F5B9BFFA-2D37-45A9-81B6-2DD22F65263A}_is1"
RELEASES = "https://github.com/tensela/tensela/releases"


def installer_hash(version: str, sums: Path) -> str:
    name = f"Tensela-{version}-windows-x64-setup.exe"
    for line in sums.read_text(encoding="utf-8").splitlines():
        parts = line.split()
        if len(parts) == 2 and parts[1].lstrip("*") == name:
            return parts[0].upper()
    raise SystemExit(f"{name} is not in {sums}")


def manifests(version: str, sha256: str, released: str) -> dict[str, str]:
    head = f"# yaml-language-server: $schema=https://aka.ms/winget-manifest.{{kind}}.{SCHEMA}.schema.json\n\n"
    ident = f"PackageIdentifier: {IDENTIFIER}\nPackageVersion: {version}\n"
    tags = ["architecture", "parametric-design", "computational-design", "generative-design", "3d", "cad",
            "node-editor", "open-source"]
    tags_es = ["arquitectura", "diseno-parametrico", "diseno-computacional", "diseno-generativo", "3d", "cad",
               "nodos", "codigo-abierto"]
    return {
        f"{IDENTIFIER}.yaml": head.format(kind="version") + ident + (
            "DefaultLocale: en-US\n"
            "ManifestType: version\n"
            f"ManifestVersion: {SCHEMA}\n"),
        f"{IDENTIFIER}.installer.yaml": head.format(kind="installer") + ident + (
            "InstallerType: inno\n"
            "Scope: user\n"
            # The installer asks «for me or for everyone» (PrivilegesRequiredOverridesAllowed=dialog); silently, it
            # is told: for this person, as the check of the Windows folder installs it.
            "InstallerSwitches:\n"
            "  Custom: /CURRENTUSER\n"
            "UpgradeBehavior: install\n"
            "FileExtensions:\n- tela\n"
            f"ProductCode: '{PRODUCT_CODE}'\n"
            f"ReleaseDate: {released}\n"
            "AppsAndFeaturesEntries:\n"
            # Without DisplayVersion: it is the same as PackageVersion, and Winget asks to leave it out then.
            f"- DisplayName: Tensela {version}\n"
            "  Publisher: Tensela\n"
            f"  ProductCode: '{PRODUCT_CODE}'\n"
            "Installers:\n"
            "- Architecture: x64\n"
            f"  InstallerUrl: {RELEASES}/download/v{version}/Tensela-{version}-windows-x64-setup.exe\n"
            f"  InstallerSha256: {sha256}\n"
            "ManifestType: installer\n"
            f"ManifestVersion: {SCHEMA}\n"),
        f"{IDENTIFIER}.locale.en-US.yaml": head.format(kind="defaultLocale") + ident + (
            "PackageLocale: en-US\n"
            "Publisher: Tensela\n"
            "PublisherUrl: https://tensela.com\n"
            "PublisherSupportUrl: https://github.com/tensela/tensela/issues\n"
            "Author: Victor Crespo\n"
            "PackageName: Tensela\n"
            "PackageUrl: https://tensela.com\n"
            "License: GPL-3.0-or-later\n"
            "LicenseUrl: https://github.com/tensela/tensela/blob/main/LICENSE\n"
            "ShortDescription: Parametric design an architect understands.\n"
            "Description: |-\n"
            "  Tensela is a parametric design program for architects. A design is built with nodes joined by cables,\n"
            "  lists with names and the language of the trade: say a tower has 24 floors and each one turns 6 degrees\n"
            "  more than the one below, and the whole tower appears; change one number and all of it answers. It\n"
            "  exports drawings (DXF), 3D models (OBJ, Blender), building models for BIM programs (IFC), 3D printing\n"
            "  (STL, 3MF) and cutting files for a laser or a router, in English and Spanish, with its manual inside.\n"
            "Moniker: tensela\n"
            "Tags:\n" + "".join(f"- {t}\n" for t in tags) + (
            f"ReleaseNotesUrl: {RELEASES}/tag/v{version}\n"
            "Documentations:\n"
            "- DocumentLabel: Manual\n"
            "  DocumentUrl: https://tensela.com/manual/\n"
            "ManifestType: defaultLocale\n"
            f"ManifestVersion: {SCHEMA}\n")),
        f"{IDENTIFIER}.locale.es-ES.yaml": head.format(kind="locale") + ident + (
            "PackageLocale: es-ES\n"
            "Publisher: Tensela\n"
            "PublisherUrl: https://tensela.com/es/\n"
            "Author: Victor Crespo\n"
            "PackageName: Tensela\n"
            "License: GPL-3.0-or-later\n"
            "ShortDescription: Diseño paramétrico que un arquitecto entiende.\n"
            "Description: |-\n"
            "  Tensela es un programa de diseño paramétrico para arquitectos. Un diseño se arma con nodos unidos por\n"
            "  cables, listas con nombre y el lenguaje del oficio: dices que una torre tiene 24 pisos y que cada uno\n"
            "  gira 6 grados más que el de abajo, y aparece la torre entera; cambias un número y responde toda. Exporta\n"
            "  planos (DXF), modelos 3D (OBJ, Blender), modelos de edificio para programas BIM (IFC), impresión 3D\n"
            "  (STL, 3MF) y archivos de corte para láser o fresadora, en español e inglés, con su manual adentro.\n"
            "Tags:\n" + "".join(f"- {t}\n" for t in tags_es) + (
            "Documentations:\n"
            "- DocumentLabel: Manual\n"
            "  DocumentUrl: https://tensela.com/es/manual/\n"
            "ManifestType: locale\n"
            f"ManifestVersion: {SCHEMA}\n")),
    }


def main(args: list[str]) -> None:
    if not args:
        raise SystemExit(__doc__)
    version = args[0]
    sums = Path(args[1]) if len(args) > 1 else ROOT / "build" / "appimage" / "SHA256SUMS"
    released = args[2] if len(args) > 2 else None
    if released is None:
        import subprocess
        out = subprocess.run(["gh", "release", "view", f"v{version}", "-R", "tensela/tensela", "--json",
                              "publishedAt", "-q", ".publishedAt"], capture_output=True, text=True)
        released = out.stdout.strip()[:10] or "1970-01-01"
    folder = ROOT / "packaging" / "winget" / version
    folder.mkdir(parents=True, exist_ok=True)
    for name, text in manifests(version, installer_hash(version, sums), released).items():
        (folder / name).write_text(text, encoding="utf-8")
        print("✓", folder / name)


if __name__ == "__main__":
    main(sys.argv[1:])
