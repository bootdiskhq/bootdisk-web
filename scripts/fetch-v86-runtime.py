#!/usr/bin/env python3
"""Hent v86-kjørefilene for piloten og kontroller dem mot faste SHA-256-verdier.

Kilder (låst i lab/v86/profiles.json):

* npm-pakken v86@0.5.494, bygget av copy/v86s CI fra commit 3d290f2 (npm-proveniens).
  Tarballens SHA-256 kontrolleres før utpakking; deretter libv86.js og v86.wasm hver for seg.
* seabios.bin og vgabios.bin fra copy/v86 på samme commit (raw.githubusercontent.com).

Filene skrives til lab/v86/runtime/ (ignoreres av Git). Et avvik i størrelse eller kontrollsum
avviser filen; ingenting halvferdig blir liggende. Uten nett kan filene gis med --from-dir,
de kontrolleres da på samme måte.

    python scripts/fetch-v86-runtime.py
    python scripts/fetch-v86-runtime.py --from-dir ~/Nedlastinger/v86-filer
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import sys
import tarfile
import tempfile
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROFILES = ROOT / "lab" / "v86" / "profiles.json"
DEFAULT_OUTPUT = ROOT / "lab" / "v86" / "runtime"
NPM_MEMBERS = {"libv86": "package/build/libv86.js", "wasm": "package/build/v86.wasm"}
MAX_DOWNLOAD = 32 * 1024 * 1024


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def load_pins() -> dict:
    data = json.loads(PROFILES.read_text(encoding="utf-8"))
    return data


def download(url: str) -> bytes:
    if not url.startswith("https://"):
        raise ValueError(f"Refusing non-HTTPS source: {url}")
    request = urllib.request.Request(url, headers={"User-Agent": "bootdisk-v86-pilot-fetch"})
    with urllib.request.urlopen(request, timeout=60) as response:
        data = response.read(MAX_DOWNLOAD + 1)
    if len(data) > MAX_DOWNLOAD:
        raise ValueError(f"Download too large: {url}")
    return data


def verify(name: str, data: bytes, pin: dict) -> None:
    if len(data) != pin["size"]:
        raise ValueError(f"{name}: size {len(data)}, expected {pin['size']}; rejected")
    digest = sha256(data)
    if digest != pin["sha256"]:
        raise ValueError(f"{name}: SHA-256 {digest}, expected {pin['sha256']}; rejected")


def npm_files(tarball: bytes, expected_sha256: str) -> dict[str, bytes]:
    digest = sha256(tarball)
    if digest != expected_sha256:
        raise ValueError(f"npm tarball SHA-256 {digest}, expected {expected_sha256}; rejected")
    out = {}
    with tarfile.open(fileobj=io.BytesIO(tarball), mode="r:gz") as archive:
        for key, member_name in NPM_MEMBERS.items():
            member = archive.getmember(member_name)
            if not member.isfile():
                raise ValueError(f"{member_name} is not a regular file")
            out[key] = archive.extractfile(member).read()
    return out


def collect(pins: dict, from_dir: Path | None) -> dict[str, bytes]:
    runtime = pins["runtime"]
    files: dict[str, bytes] = {}
    if from_dir:
        for key, pin in runtime.items():
            files[key] = (from_dir / Path(pin["path"]).name).read_bytes()
        return files
    emulator = pins["emulator"]
    name, version = emulator["npm_package"].split("@")
    tarball = download(f"https://registry.npmjs.org/{name}/-/{name}-{version}.tgz")
    files.update(npm_files(tarball, emulator["npm_tarball_sha256"]))
    for key in ("bios", "vga_bios"):
        files[key] = download(runtime[key]["source"])
    return files


def write(files: dict[str, bytes], pins: dict, output: Path) -> list[str]:
    runtime = pins["runtime"]
    for key, pin in runtime.items():
        verify(key, files[key], pin)
    output.mkdir(parents=True, exist_ok=True)
    written = []
    for key, pin in runtime.items():
        target = output / Path(pin["path"]).name
        with tempfile.NamedTemporaryFile(dir=output, delete=False) as handle:
            handle.write(files[key])
            temporary = Path(handle.name)
        temporary.chmod(0o644)
        temporary.replace(target)
        written.append(f"{target.name} {pin['size']} {pin['sha256']}")
    return written


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--from-dir", type=Path, help="Use files already downloaded to this directory (still verified)")
    args = parser.parse_args()
    pins = load_pins()
    try:
        files = collect(pins, args.from_dir.expanduser() if args.from_dir else None)
        written = write(files, pins, args.output.expanduser().absolute())
    except (OSError, ValueError, KeyError, tarfile.TarError) as error:
        print(f"v86 runtime NOT installed: {error}", file=sys.stderr)
        return 1
    print(f"v86 {pins['emulator']['npm_package']} (commit {pins['emulator']['upstream_commit'][:7]}) verified:")
    for line in written:
        print("  " + line)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
