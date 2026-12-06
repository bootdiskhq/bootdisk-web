#!/usr/bin/env python3
"""Assemble a local, read-only preview of this checkout's public pages over an external data area.

Only for looking at a design branch with a real snapshot (docs/kcd-design/validation.md).
It is not a release: no sitemap, no ZIP, never upload the result.

The data area is a folder outside Git with

    data/index.json, data/<entry>.json   frontend data (bootdisk-frontend-data-1)
    store/                               published assets (images, RTF, PDF)
    cd-meny/                             published original CD menus with menus.json
    public-updates.json                  update register (bootdisk-public-updates-v4), optional

The page files are the same list ``scripts/build-release.py`` ships (STATIC_FILES), copied
from this checkout. The frontend data contract is checked with the existing
``frontend_contract.validate_frontend_data``. Data, store and menus are symlinked by
default, so nothing large is copied and the source is never written; ``--copy`` copies
them instead (for a self-contained folder).

    python3 scripts/kcd_design_preview.py DATA_AREA --output PREVIEW_DIR --expected-entries N
    python3 -m http.server 8797 --bind 127.0.0.1 --directory PREVIEW_DIR
"""
from __future__ import annotations

import argparse
import json
import runpy
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
BUILD = runpy.run_path(str(ROOT / "scripts" / "build-release.py"))
from frontend_contract import validate_frontend_data  # noqa: E402

FEED_NAME = "public-updates.json"


def place(source: Path, target: Path, copy: bool) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    if copy:
        if source.is_dir():
            shutil.copytree(source, target)
        else:
            shutil.copy2(source, target)
    else:
        target.symlink_to(source.resolve(), target_is_directory=source.is_dir())


def assemble(area: Path, output: Path, expected_entries: int, copy: bool = False) -> dict:
    area = area.resolve()
    output = output.resolve()
    if output in (ROOT, area, *ROOT.parents, *area.parents) or area in output.parents or ROOT in output.parents:
        raise ValueError(f"Refusing output inside the checkout root or the data area: {output}")
    index = validate_frontend_data(area / "data", expected_entries)
    if output.exists():
        shutil.rmtree(output)
    output.mkdir(parents=True)
    for name in BUILD["STATIC_FILES"]:
        (output / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / name, output / name)
    shutil.copy2(ROOT / "collections.json", output / "collections.json")
    (output / "data").mkdir()
    for source in sorted((area / "data").glob("*.json")):
        place(source, output / "data" / source.name, copy)
    if (area / FEED_NAME).is_file():
        place(area / FEED_NAME, output / "data" / FEED_NAME, copy)
    for name in ("store", "cd-meny"):
        if (area / name).is_dir():
            place(area / name, output / name, copy)
    summary = {"entries": len(index["entries"]), "media": len(index["media"]),
               "updates": (area / FEED_NAME).is_file(), "menus": (area / "cd-meny" / "menus.json").is_file()}
    print(json.dumps(summary))
    return summary


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("area", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--expected-entries", type=int, required=True)
    parser.add_argument("--copy", action="store_true")
    args = parser.parse_args()
    assemble(args.area, args.output, args.expected_entries, args.copy)


if __name__ == "__main__":
    main()
