#!/usr/bin/env python3
"""Hent, bygg og kontroller alt Boxedwine-piloten kjører. Én kommando, ingen stille avvik.

    python scripts/prepare-boxedwine.py --installer ".../WinAmp/winamp277_full.exe"

Lager build/boxedwine/kjorefiler/ (utenfor Git) med nøyaktig de fire filene
lab/boxedwine/profiles.json låser med størrelse og SHA-256:

  motor  Boxedwine bygges fra låst commit med låst Emscripten (målet «release», én tråd)
  wine   Wine-filsystemet lastes ned fra boxedwine.org
  app    Winamp pakkes ut av den bevarte installasjonsfilen uten å kjøre veiviseren, sammen
         med en fast startkonfigurasjon og egenprodusert testlyd

Installasjonsfilen leses bare. Winamps lisens gjelder bruk, ikke bare installasjon: les
docs/boxedwine-winamp/lisenser.md før du kjører denne.

Krever git, make og nett første gang, og rundt 3 GB ledig plass under --work. --wine-zip og
--engine-build kan peke på filer du allerede har; de kontrolleres like strengt.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
import shutil
import struct
import subprocess
import sys
import tempfile
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import nsis145  # noqa: E402

PROFILES = ROOT / "lab" / "boxedwine" / "profiles.json"
ZIP_TIME = (1980, 1, 1, 0, 0, 0)


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def check(data: bytes, pin: dict, what: str) -> bytes:
    if len(data) != pin["size"]:
        raise ValueError(f"{what}: størrelse {len(data)}, ventet {pin['size']}")
    if sha256(data) != pin["sha256"]:
        raise ValueError(f"{what}: SHA-256 {sha256(data)}, ventet {pin['sha256']}")
    return data


def test_sound() -> bytes:
    spec = importlib.util.spec_from_file_location("testlyd", ROOT / "scripts" / "make-boxedwine-testlyd.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.wav_bytes()


def build_package(installer: bytes, profile: dict) -> bytes:
    """Deterministisk zip som legges over Wine-filsystemet. Samme inndata, samme bytes."""
    recipe = profile["recipe"]
    check(installer, profile["binding"]["installer"], "installasjonsfil")
    _, members = nsis145.read(installer, recipe["nsis"]["strings_offset"], recipe["nsis"]["entries_offset"])
    by_path = {member.path: member.data for member in members}
    files = {}
    for item in recipe["files"]:
        if item["from"] not in by_path:
            raise ValueError(f"{item['from']} finnes ikke i installasjonsfilen")
        files[item["to"]] = check(by_path[item["from"]], item, item["from"])
    for item in recipe["config"]:
        files[item["to"]] = ("\r\n".join(item["lines"]) + "\r\n").encode("ascii")
    files[recipe["test_sound"]["to"]] = check(test_sound(), recipe["test_sound"], "testlyd")
    with tempfile.TemporaryFile() as buffer:
        # Ukomprimert: resultatet avhenger da ikke av zlib-versjonen på byggemaskinen.
        with zipfile.ZipFile(buffer, "w", zipfile.ZIP_STORED) as target:
            for name in sorted(files):
                info = zipfile.ZipInfo(name, ZIP_TIME)
                info.create_system = 3
                info.external_attr = 0o100644 << 16
                target.writestr(info, files[name])
        buffer.seek(0)
        return buffer.read()


def run(command: list[str], **options) -> None:
    print("+", " ".join(command), flush=True)
    subprocess.run(command, check=True, **options)


def checkout(url: str, commit: str, target: Path) -> None:
    if not target.is_dir():
        target.mkdir(parents=True)
        run(["git", "init", "-q"], cwd=target)
        run(["git", "fetch", "-q", "--depth", "1", url, commit], cwd=target)
        run(["git", "checkout", "-q", "FETCH_HEAD"], cwd=target)
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=target, check=True, capture_output=True, text=True).stdout.strip()
    if head != commit:
        raise ValueError(f"{target}: står på {head}, ventet {commit}")
    if subprocess.run(["git", "status", "--porcelain", "--untracked-files=no"], cwd=target, check=True, capture_output=True, text=True).stdout.strip():
        raise ValueError(f"{target}: kildekoden er endret lokalt")


def build_engine(engine: dict, work: Path) -> Path:
    free = shutil.disk_usage(work).free
    sdk = work / "emsdk"
    if free < (0.5e9 if (sdk / "upstream").is_dir() else 3e9):
        raise ValueError(f"For lite ledig plass til å bygge motoren: {free / 1e9:.1f} GB")
    source = work / "Boxedwine"
    checkout(engine["repository"], engine["commit"], source)
    checkout(engine["emsdk_repository"], engine["emsdk_commit"], sdk)
    environment = {key: value for key, value in os.environ.items() if key not in ("EMCC_CFLAGS", "MAKEFLAGS")}
    # emsdk trenger en nyere Python enn den macOS-brukeren kan ha først i PATH.
    environment["PATH"] = os.pathsep.join([str(Path(sys.executable).resolve().parent), environment["PATH"]])
    run(["./emsdk", "install", engine["emscripten"]], cwd=sdk, env=environment)
    run(["./emsdk", "activate", engine["emscripten"]], cwd=sdk, env=environment)
    project = source / "project" / "emscripten"
    # Uten prefikskartet havner byggemaskinens mappenavn i WASM-filen.
    environment["SOURCE_DATE_EPOCH"] = str(engine["source_date_epoch"])
    script = ('. "$1/emsdk_env.sh" >/dev/null 2>&1; exec make ' + engine["make_target"]
              + ' GCC_EXTRA_FLAGS="-ffile-prefix-map=$2=/boxedwine -ffile-prefix-map=$1=/emsdk"')
    run(["bash", "-c", script, "bygg", str(sdk), str(source)], cwd=project, env=environment)
    return project / "Build" / "Release"


def fetch_wine(pin: dict, cached: Path | None, work: Path) -> Path:
    path = cached or work / Path(pin["path"]).name
    if not path.is_file():
        print(f"Laster ned {pin['url']} ({pin['size']} byte)", flush=True)
        partial = path.with_suffix(".del")
        with urllib.request.urlopen(pin["url"], timeout=60) as response, partial.open("wb") as target:
            shutil.copyfileobj(response, target)
        check(partial.read_bytes(), pin, "Wine-filsystem")
        partial.rename(path)
    check(path.read_bytes(), pin, "Wine-filsystem")
    return path


def prepare(installer: Path, work: Path, output: Path, wine_zip: Path | None = None, engine_build: Path | None = None) -> None:
    registry = json.loads(PROFILES.read_text(encoding="utf-8"))
    profile = registry["profiles"][0]
    package = check(build_package(installer.read_bytes(), profile), profile["package"], "programpakke")
    work.mkdir(parents=True, exist_ok=True)
    wine = fetch_wine(registry["wine"], wine_zip, work)
    built = engine_build or build_engine(registry["engine"], work)
    engine = {key: check((built / pin["built_as"]).read_bytes(), pin, f"motor ({pin['built_as']})")
              for key, pin in registry["engine"]["files"].items()}
    # Alt er kontrollert; først nå skrives kjørefilene.
    output.mkdir(parents=True, exist_ok=True)
    for key, pin in registry["engine"]["files"].items():
        (output / Path(pin["path"]).name).write_bytes(engine[key])
    (output / Path(profile["package"]["path"]).name).write_bytes(package)
    target = output / Path(registry["wine"]["path"]).name
    target.unlink(missing_ok=True)
    try:
        os.link(wine, target)  # sparer 97 MB på samme disk
    except OSError:
        shutil.copyfile(wine, target)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--installer", type=Path, required=True, help="Bevart winamp277_full.exe (leses bare)")
    parser.add_argument("--work", type=Path, default=ROOT / "build" / "boxedwine" / "arbeid")
    parser.add_argument("--output", type=Path, default=ROOT / "build" / "boxedwine" / "kjorefiler")
    parser.add_argument("--wine-zip", type=Path, help="Allerede nedlastet Wine-filsystem")
    parser.add_argument("--engine-build", type=Path, help="Allerede bygget project/emscripten/Build/Release")
    args = parser.parse_args()
    try:
        prepare(args.installer, args.work.resolve(), args.output.resolve(), args.wine_zip, args.engine_build)
    except (OSError, ValueError, KeyError, struct.error, subprocess.CalledProcessError) as error:
        print(f"Kjørefilene er IKKE laget: {error}", file=sys.stderr)
        return 1
    print(f"Kjørefiler kontrollert og klare i {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
