#!/usr/bin/env python3
"""Bygg et eget pilotbygg med Winamp i Boxedwine (docs/boxedwine-winamp/).

Den ordinære releasen (build-release.py) tar aldri med piloten. Dette skriptet lager en
separat mappe: et ferdig nettsted (SITE) pluss lab/ med spilleren og de kontrollerte
kjørefilene. SITE leses bare; bygget skriver aldri i det, heller ikke gjennom lenker.

    python scripts/prepare-boxedwine.py --installer ".../winamp277_full.exe"
    python scripts/build-boxedwine-pilot.py SITE --output dist/boxedwine-pilot --link-site
    python scripts/serve-boxedwine-pilot.py dist/boxedwine-pilot --port 8794

--link-site lenker inn nettstedets filer i stedet for å kopiere dem. Resultatet inneholder
Winamp og Wine, og skal IKKE publiseres (docs/boxedwine-winamp/lisenser.md).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROFILES = ROOT / "lab" / "boxedwine" / "profiles.json"
MANIFEST = "boxedwine-pilot-manifest.json"
REQUIRED_SITE = ("index.html", "archive.html", "data/index.json")
LAB_FILES = ("lab/boxedwine-core.js", "lab/boxedwine-spiller.js", "lab/boxedwine.css", "lab/boxedwine/profiles.json",
             "lab/boxedwine/kjorer.html", "lab/boxedwine/kjorer.js", "lab/boxedwine/kjorer.css",
             "lab/boxedwine/lisenser/boxedwine-GPL-2.0.txt", "lab/boxedwine/lisenser/emscripten-MIT.txt")
STYLE = '<link rel="stylesheet" href="lab/boxedwine.css?v=boxedwine1"></head>'
SCRIPTS = '<script src="lab/boxedwine-core.js?v=boxedwine1"></script><script src="lab/boxedwine-spiller.js?v=boxedwine1"></script></body>'


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        while chunk := source.read(1 << 20):
            digest.update(chunk)
    return digest.hexdigest()


def verified(path: Path, pin: dict) -> Path:
    if not path.is_file():
        raise ValueError(f"mangler {path} (kjør scripts/prepare-boxedwine.py)")
    if path.stat().st_size != pin["size"] or sha256(path) != pin["sha256"]:
        raise ValueError(f"{path.name} stemmer ikke med størrelse og SHA-256 i profiles.json")
    return path


def related(a: Path, b: Path) -> bool:
    return a == b or a in b.parents or b in a.parents


def check_paths(site: Path, output: Path, runtime: Path) -> None:
    """Alle stier er kanoniske her. Utmappen kan ikke være, ligge i eller omslutte en kilde."""
    for name in REQUIRED_SITE:
        if not (site / name).is_file():
            raise ValueError(f"SITE er ikke et ferdig Bootdisk-nettsted (mangler {name}): {site}")
    if (site / "lab").exists():
        raise ValueError("SITE har allerede en lab-mappe; bruk et rent nettsted")
    for source, label in ((site, "SITE"), (runtime, "kjørefilene")):
        if related(output, source):
            raise ValueError(f"utmappen overlapper {label}: {output}")
    if output in ROOT.parents or output == ROOT:
        raise ValueError(f"utmappen omslutter kodeprosjektet: {output}")
    if ROOT in output.parents and (ROOT / "dist") not in output.parents and (ROOT / "build") not in output.parents:
        raise ValueError(f"utmappe i kodeprosjektet må ligge under dist/ eller build/: {output}")
    # Nettstedets egne undermapper kan være lenker ut av SITE; heller ikke de kan være mål.
    for item in site.iterdir():
        if item.is_symlink() and related(output, item.resolve()):
            raise ValueError(f"utmappen overlapper {item.name} i SITE: {output}")
    if output.exists() and (not output.is_dir() or (any(output.iterdir()) and not (output / MANIFEST).is_file())):
        raise ValueError(f"utmappen finnes og er ikke et tidligere pilotbygg: {output}")


def inject(html: str) -> str:
    if "boxedwine" in html:
        raise ValueError("index.html har allerede piloten")
    if html.count("</head>") != 1 or html.count("</body>") != 1:
        raise ValueError("uventet index.html")
    return html.replace("</head>", STYLE).replace("</body>", SCRIPTS)


def build(site: Path, output: Path, runtime: Path, link_site: bool = False) -> dict:
    # Kanonisk før sammenligning: symbolske lenker i foreldre, «..» og macOS' /var-alias.
    site, output, runtime = (path.expanduser().resolve() for path in (site, output, runtime))
    check_paths(site, output, runtime)
    registry = json.loads(PROFILES.read_text(encoding="utf-8"))
    profile = registry["profiles"][0]
    entry = json.loads((site / "data" / f"{profile['binding']['entry'].lower()}.json").read_text(encoding="utf-8"))
    if entry["source_context"]["key"]["manifest"] != profile["binding"]["source_manifest"]:
        raise ValueError("kildeposten i SITE har et annet manifest enn startprofilen")
    pins = [*registry["engine"]["files"].values(), registry["wine"], *(item["package"] for item in registry["profiles"])]
    files = [(pin["path"], verified(runtime / Path(pin["path"]).name, pin)) for pin in pins]
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".boxedwine-", dir=output.parent) as temporary:
        stage = Path(temporary) / "pilot"
        if link_site:
            stage.mkdir()
            for item in site.iterdir():
                if item.name != "index.html":
                    (stage / item.name).symlink_to(item)
        else:
            shutil.copytree(site, stage, ignore=lambda folder, names: ["index.html"] if Path(folder) == site else [])
        (stage / "index.html").write_text(inject((site / "index.html").read_text(encoding="utf-8")), encoding="utf-8")
        for name in LAB_FILES:
            (stage / name).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / name, stage / name)
        for name, source in files:
            (stage / name).parent.mkdir(parents=True, exist_ok=True)
            try:
                os.link(source, stage / name)
            except OSError:
                shutil.copyfile(source, stage / name)
        listed = [{"path": path.relative_to(stage).as_posix(), "size": path.stat().st_size, "sha256": sha256(path)}
                  for path in sorted((stage / "lab").rglob("*")) if path.is_file()]
        manifest = {"schema": "bootdisk-boxedwine-pilot-build-1",
                    "note": "Lokalt pilotbygg. Inneholder Winamp og Wine. Ikke godkjent for publisering.",
                    "site_index_sha256": sha256(site / "data" / "index.json"), "linked_site": link_site, "files": listed}
        (stage / MANIFEST).write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        if output.exists():
            shutil.rmtree(output)  # følger ikke symbolske lenker
        stage.rename(output)
    return manifest


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("site", type=Path, help="Ferdig Bootdisk-nettsted (leses bare)")
    parser.add_argument("--output", type=Path, default=ROOT / "dist" / "boxedwine-pilot")
    parser.add_argument("--runtime", type=Path, default=ROOT / "build" / "boxedwine" / "kjorefiler")
    parser.add_argument("--link-site", action="store_true", help="Lenk nettstedets filer i stedet for å kopiere")
    args = parser.parse_args()
    try:
        manifest = build(args.site, args.output, args.runtime, args.link_site)
    except (OSError, ValueError, KeyError) as error:
        print(f"Pilotbygget er IKKE laget: {error}", file=sys.stderr)
        return 1
    print(f"Pilotbygg klart: {args.output} ({len(manifest['files'])} pilotfiler, {sum(f['size'] for f in manifest['files'])} byte)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
