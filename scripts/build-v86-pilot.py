#!/usr/bin/env python3
"""Bygg et eget pilotbygg for v86-forsøket (docs/v86-poc/).

Den ordinære releasen (build-release.py) tar aldri med piloten. Dette skriptet lager en
separat, lukket mappe: en kopi av et ferdig nettsted (SITE) pluss lab/ med spilleren,
PRØVEDATA-kildeposten, startprofilene, egen bootdisk, lisenser og de kontrollerte
v86-kjørefilene. Alle kjørefiler og disken kontrolleres mot SHA-256 i
lab/v86/profiles.json før kopiering; avvik stopper bygget.

SITE leses bare. Med --link-site lenkes nettstedets filer inn (symbolske lenker) i stedet
for å kopieres, nyttig for et stort, skrivebeskyttet snapshot; bare index.html kopieres,
fordi pilotbygget legger inn lenken til «Prøv i nettleseren» der. Ingenting skrives i SITE.

    python scripts/fetch-v86-runtime.py
    python tests/synthetic_catalog.py /tmp/bootdisk-provedata --entries 200 --media 5
    python scripts/build-v86-pilot.py /tmp/bootdisk-provedata --output dist/v86-pilot
    python -m http.server --directory dist/v86-pilot 8792
    # http://localhost:8792/lab/provepost.html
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

ROOT = Path(__file__).resolve().parents[1]  # resolve(): kanonisk, som site og output
LAB = ROOT / "lab"
PROFILES = LAB / "v86" / "profiles.json"
MANIFEST_NAME = "v86-pilot-manifest.json"
ENTRY_SCRIPTS = ('<script src="lab/v86-core.js?v=v86pilot1"></script>'
                 '<script src="lab/v86-entry-link.js?v=v86pilot1"></script>')
# Fast liste: ingenting annet fra repoet kommer med i pilotbygget.
LAB_FILES = ("v86.html", "provepost.html", "v86.css", "v86-core.js", "v86-player.js", "v86-entry-link.js",
             "v86/profiles.json", "v86/demo/bootdemo.asm", "v86/demo/README.md",
             "v86/lisenser/LISENSER.md", "v86/lisenser/v86-LICENSE.txt", "v86/lisenser/v86-LICENSE.MIT.txt",
             "v86/lisenser/softfloat-LICENSE.txt", "v86/lisenser/zstd-LICENSE.txt",
             "v86/lisenser/seabios-COPYING.LESSER.txt", "v86/lisenser/seabios-COPYING.txt",
             "v86/lisenser/seabios.config.txt")
REQUIRED_SITE = ("index.html", "archive.html", "data/index.json")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verified(path: Path, pin: dict, what: str) -> Path:
    if not path.is_file():
        raise ValueError(f"{what} missing: {path} (run scripts/fetch-v86-runtime.py)")
    size = path.stat().st_size
    if size != pin["size"]:
        raise ValueError(f"{what}: size {size}, expected {pin['size']}")
    digest = sha256(path)
    if digest != pin["sha256"]:
        raise ValueError(f"{what}: SHA-256 {digest}, expected {pin['sha256']}")
    return path


def inside(path: Path, parent: Path) -> bool:
    try:
        path.relative_to(parent)
        return True
    except ValueError:
        return False


def check_paths(site: Path, output: Path) -> None:
    for name in REQUIRED_SITE:
        if not (site / name).is_file():
            raise ValueError(f"SITE is not a built Bootdisk site (missing {name}): {site}")
    if (site / "lab").exists():
        raise ValueError(f"SITE already has lab/; refusing to mix pilot files: {site}")
    if output == site or inside(output, site) or inside(site, output):
        raise ValueError("Output and SITE must be separate directories (after resolving links and ..); SITE is never written")
    if inside(output, ROOT) and not (inside(output, ROOT / "dist") or inside(output, ROOT / "build")):
        raise ValueError(f"Output inside the repository must be under dist/ or build/: {output}")
    if output.exists() and not (output / MANIFEST_NAME).is_file():
        raise ValueError(f"Refusing to replace a directory that is not an earlier pilot build: {output}")


def inject_entry_link(html: str) -> str:
    if html.count("</body>") != 1:
        raise ValueError("index.html must have exactly one </body>")
    if "v86-entry-link.js" in html:
        raise ValueError("index.html already has the pilot entry link")
    return html.replace("</body>", ENTRY_SCRIPTS + "</body>")


def build(site: Path, output: Path, runtime: Path, link_site: bool = False) -> dict:
    # Kanonisk oppløsning av begge stier (symbolske lenker, «..», macOS /var -> /private/var) før
    # sammenligning, slik at et alias for snapshotet ikke slipper gjennom. Ingenting opprettes før dette.
    site = site.expanduser().resolve()
    output = output.expanduser().resolve()
    check_paths(site, output)
    pins = json.loads(PROFILES.read_text(encoding="utf-8"))
    runtime_files = {key: verified(runtime / Path(pin["path"]).name, pin, key) for key, pin in pins["runtime"].items()}
    disks = {}
    for profile in pins["profiles"]:
        for key, pin in profile["resources"].items():
            disks[pin["path"]] = verified(LAB / pin["path"], pin, f"{profile['id']}.{key}")

    with tempfile.TemporaryDirectory(prefix="bootdisk-v86-pilot-", dir=output.parent if output.parent.exists() else None) as temporary:
        stage = Path(temporary) / "pilot"
        if link_site:
            stage.mkdir()
            for item in sorted(site.iterdir()):
                if item.name != "index.html":
                    os.symlink(item, stage / item.name)
            shutil.copy2(site / "index.html", stage / "index.html")
        else:
            shutil.copytree(site, stage, symlinks=False)
        index = stage / "index.html"
        index.unlink()  # never write through a link or into a copied hard link
        index.write_text(inject_entry_link((site / "index.html").read_text(encoding="utf-8")), encoding="utf-8")
        files = []
        for name in LAB_FILES:
            target = stage / "lab" / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(LAB / name, target)
        for key, source in runtime_files.items():
            target = stage / "lab" / pins["runtime"][key]["path"]
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, target)
        for path, source in disks.items():
            target = stage / "lab" / path
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, target)
        for path in sorted((stage / "lab").rglob("*")):
            if path.is_file():
                files.append({"path": path.relative_to(stage).as_posix(), "size": path.stat().st_size, "sha256": sha256(path)})
        manifest = {
            "schema": "bootdisk-v86-pilot-build-1",
            "note": "Pilotbygg. Ikke en release og ikke godkjent for publisering. lab/provepost.html er PRØVEDATA.",
            "emulator": pins["emulator"],
            "site": {"name": site.name, "linked": link_site, "index_sha256": sha256(site / "index.html")},
            "index_html_sha256": sha256(index),
            "pilot_files": files,
            "pilot_bytes": sum(f["size"] for f in files),
        }
        (stage / MANIFEST_NAME).write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        if output.exists():
            shutil.rmtree(output)
        output.parent.mkdir(parents=True, exist_ok=True)
        stage.rename(output)
    return manifest


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("site", type=Path, help="A built Bootdisk site (read only)")
    parser.add_argument("--output", type=Path, default=ROOT / "dist" / "v86-pilot")
    parser.add_argument("--runtime", type=Path, default=LAB / "v86" / "runtime")
    parser.add_argument("--link-site", action="store_true", help="Symlink the site instead of copying it")
    args = parser.parse_args()
    try:
        manifest = build(args.site, args.output, args.runtime.expanduser().absolute(), args.link_site)
    except (OSError, ValueError, KeyError) as error:
        print(f"v86 pilot NOT built: {error}", file=sys.stderr)
        return 1
    print(f"v86 pilot built: {len(manifest['pilot_files'])} pilot files, {manifest['pilot_bytes']} bytes, "
          f"emulator {manifest['emulator']['npm_package']} ({manifest['emulator']['upstream_commit'][:7]}).")
    print(f"Serve with: python -m http.server --directory {args.output} 8792  ->  /lab/provepost.html")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
