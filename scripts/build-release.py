#!/usr/bin/env python3
"""Build a closed, deployable Bootdisk Web directory from generated projections."""
from __future__ import annotations

import argparse
import json
import shutil
import tempfile
from xml.sax.saxutils import escape
from pathlib import Path, PurePosixPath

from cd_menu import register as register_cd_menus
from collection_registry import collection_urls
from frontend_contract import validate_frontend_data
from public_updates import FEED_NAME, fingerprint, load_projection, load_register, validate_register

ROOT = Path(__file__).resolve().parents[1]
STATIC_FILES = ("index.html", "archive.html", "collection.html", "404.html", "styles.css", "catalog.css", "cd-uttrykk.css", "accessibility.css", "archive-controls.css",
                "entry-controls.css", "publication.css", "app.js", "archive.js", "landing.js", "collection.js", "collection-core.js",
                "visit-counter.css", "visit-counter-config.js", "visit-counter-core.js", "visit-counter-adapter.js",
                "visit-counter.js", "updates.html", "updates.css", "updates-core.js", "updates.js", "landing-updates.js",
                "om-prosjektet.html", "contact-core.js", "contact.js", "api/kontakt.php",
                "VERSION")
DEFAULT_COLLECTIONS = ROOT / "collections.json"
DEFAULT_BASE_URL = "https://bootdisk.no/"


# Navn og innhold som bare finnes i den private serverkonfigurasjonen (docs/kontaktskjema.md).
# Pakken bygges fra en fast liste, så de kan ikke komme med; dette er siste kontroll før kopiering.
PRIVATE_CONFIG_NAMES = ("kontakt-config.php", "bootdisk-privat")
PRIVATE_CONFIG_KEYS = ("'client_salt' =>", "'recipient' =>")


def refuse_private_config(stage: Path) -> None:
    for path in stage.rglob("*"):
        if any(part in PRIVATE_CONFIG_NAMES for part in path.relative_to(stage).parts):
            raise ValueError(f"Private server configuration in release: {path.relative_to(stage)}")
        if path.is_file() and path.suffix == ".php":
            text = path.read_text(encoding="utf-8", errors="replace")
            if any(key in text for key in PRIVATE_CONFIG_KEYS):
                raise ValueError(f"Release file looks like a private configuration: {path.relative_to(stage)}")


def checked_asset_path(value: object) -> PurePosixPath:
    if not isinstance(value, str):
        raise ValueError(f"Asset public_path must be a string, got {value!r}")
    path = PurePosixPath(value)
    if path.is_absolute() or not path.parts or path.parts[0] != "store" or ".." in path.parts:
        raise ValueError(f"Unsafe asset public_path: {value!r}")
    return path


def referenced_assets(document: dict) -> set[PurePosixPath]:
    paths: set[PurePosixPath] = set()
    for asset in document.get("assets") or []:
        candidates = [asset.get("original") or {}, *(asset.get("derivatives") or [])]
        for candidate in candidates:
            if candidate.get("public_path"):
                paths.add(checked_asset_path(candidate["public_path"]))
    for doc in document.get("source_documents", []):
        paths.add(checked_asset_path(doc["original"]["public_path"]))
    for pdf in document.get("source_pdfs", []):
        if not any(o["artifact_id"] == "artifact:sha256:" + pdf["sha256"] and o["path"] == pdf["source_path"]
                   for o in document["occurrences"]):
            raise ValueError("Unbound source PDF")
        paths.add(checked_asset_path("store/pdf/" + pdf["sha256"] + ".pdf"))
    return paths


def discovery_files(stage: Path, entry_ids: list[str], base_url: str, collection_pages: list[str] = (), updates: bool = False) -> None:
    base_url = base_url.rstrip("/") + "/"
    # The update overview is a public page only when a validated history is packaged with it.
    pages = [f"{base_url}updates.html"] if updates else []
    urls = [base_url, f"{base_url}archive.html", *pages, f"{base_url}om-prosjektet.html", *collection_pages, *(f"{base_url}index.html?entry={entry_id}" for entry_id in entry_ids)]
    sitemap = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
    sitemap += "".join(f"  <url><loc>{escape(url)}</loc></url>\n" for url in urls)
    sitemap += "</urlset>\n"
    (stage / "sitemap.xml").write_text(sitemap, encoding="utf-8")
    (stage / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {base_url}sitemap.xml\n", encoding="utf-8")


def validate_image_coverage(index, documents):
    """A readable archive is not complete when a whole medium lost its images."""
    for medium in index.get("media", []):
        entries = [doc for _, doc in documents if doc.get("medium_id") == medium["id"]]
        scoped = medium.get("supplemental_image_requirements", {})
        if set(scoped) != set(medium.get("supplemental_manifests", [])):
            raise ValueError("Supplemental image requirements must cover exactly the added manifests")
        exceptions = medium.get("supplemental_image_exceptions", {})
        if not isinstance(exceptions, dict) or set(exceptions) - set(scoped):
            raise ValueError("Invalid supplemental image exception manifests")
        for manifest, kinds in scoped.items():
            if not isinstance(kinds,list) or not kinds or any(k not in ("icon","screenshot") for k in kinds):
                raise ValueError("Invalid supplemental image requirements")
            selected=[d for d in entries if d.get("source_manifest")==manifest]
            exempt = exceptions.get(manifest, {})
            if (not isinstance(exempt, dict) or set(exempt) - {d["entry"] for d in selected}
                    or any(not isinstance(reason, str) or not reason.strip() for reason in exempt.values())):
                raise ValueError("Invalid supplemental image exceptions")
            if any(all(any(a["kind"] == k for a in d["assets"]) for k in kinds)
                   for d in selected if d["entry"] in exempt):
                raise ValueError("Stale supplemental image exception")
            if not selected or any(not any(a["kind"]==k for a in d["assets"])
                                   for d in selected if d["entry"] not in exempt for k in kinds):
                raise ValueError("Missing supplemental source artwork")
        entries=[d for d in entries if d.get("source_manifest") not in scoped]
        assets = [asset for doc in entries for asset in doc["assets"]]
        exception = medium.get("images_unavailable_reason")
        if not assets and not (isinstance(exception, str) and exception.strip()):
            raise ValueError(f"No images for medium {medium['id']}; explicit source limitation required")
        requirements = medium.get("image_requirements", {})
        for kind in requirements.get("all_entries", []):
            if kind not in ("icon", "screenshot"):
                raise ValueError("Unknown required image kind")
            missing = [doc["entry"] for doc in entries if not any(a["kind"] == kind for a in doc["assets"])]
            if missing:
                raise ValueError(f"Missing {kind}: {', '.join(missing)}")
        for kind, minimum in requirements.get("minimum_counts", {}).items():
            if kind not in ("icon", "screenshot") or type(minimum) is not int or minimum < 0:
                raise ValueError("Invalid image coverage requirement")
            covered = sum(any(a["kind"] == kind for a in doc["assets"]) for doc in entries)
            if covered < minimum:
                raise ValueError(f"Insufficient {kind} coverage for {medium['id']}: {covered} < {minimum}")
        minimum = medium.get("description_requirements", {}).get("minimum_count", 0)
        if type(minimum) is not int or minimum < 0:
            raise ValueError("Invalid description coverage requirement")
        descriptions = [(doc.get("source_context", {}).get("description") or {}).get("value") for doc in entries]
        covered = sum(isinstance(text, str) and bool(text.strip()) for text in descriptions)
        if covered < minimum:
            raise ValueError(f"Insufficient description coverage for {medium['id']}: {covered} < {minimum}")


def load_registry(path: Path) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise ValueError(f"Collection registry not found: {path}") from None
    except json.JSONDecodeError as error:
        raise ValueError(f"Collection registry {path} is not valid JSON: {error}") from None


def checked_updates(path: Path, frontend_data: Path, index: dict) -> dict:
    """An explicitly supplied update register must be valid and describe exactly this data."""
    register = load_register(path)
    return validate_register(register, index, fingerprint(load_projection(frontend_data)))


def package(frontend_data: Path, publish_root: Path, output: Path, expected_entries: int, base_url: str = DEFAULT_BASE_URL,
            collections: Path = DEFAULT_COLLECTIONS, updates: Path | None = None) -> None:
    frontend_data = frontend_data.resolve()
    publish_root = publish_root.resolve()
    output = output.resolve()
    if output in {Path("/").resolve(), ROOT.resolve(), publish_root, frontend_data}:
        raise ValueError(f"Refusing unsafe output directory: {output}")

    index = validate_frontend_data(frontend_data, expected_entries)
    entries = index["entries"]
    entry_ids = [item.get("entry") for item in entries]
    if len(set(entry_ids)) != len(entry_ids) or any(not isinstance(item, str) for item in entry_ids):
        raise ValueError("Index entry ids must be unique strings")

    documents: list[tuple[Path, dict]] = []
    assets: set[PurePosixPath] = set()
    for entry_id in entry_ids:
        source = frontend_data / f"{entry_id.lower()}.json"
        document = json.loads(source.read_text(encoding="utf-8"))
        if document.get("entry") != entry_id:
            raise ValueError(f"Entry mismatch in {source.name}")
        documents.append((source, document))
        assets.update(referenced_assets(document))

    validate_image_coverage(index, documents)
    registry = load_registry(collections)
    register = checked_updates(updates.resolve(), frontend_data, index) if updates else None
    collection_pages = collection_urls(registry, index, base_url.rstrip("/") + "/")

    missing = [str(path) for path in sorted(assets) if not (publish_root / Path(*path.parts)).is_file()]
    if missing:
        raise FileNotFoundError("Missing published assets: " + ", ".join(missing))

    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=f".{output.name}-", dir=output.parent) as temporary:
        stage = Path(temporary) / output.name
        (stage / "data").mkdir(parents=True)
        for name in STATIC_FILES:
            (stage / name).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(ROOT / name, stage / name)
        shutil.copy2(collections, stage / "collections.json")
        # An empty menu register, so pages that look for original CD menus get an answer
        # instead of a 404. scripts/cd-menu-matrix.py replaces it with approved menus.
        register_cd_menus(stage, [])
        discovery_files(stage, entry_ids, base_url, collection_pages, updates=register is not None)
        shutil.copy2(frontend_data / "index.json", stage / "data" / "index.json")
        if register is not None:
            # Copied byte for byte: the build reads history, it never writes or stamps it.
            shutil.copy2(updates, stage / "data" / FEED_NAME)
        for source, _ in documents:
            shutil.copy2(source, stage / "data" / source.name)
        for path in assets:
            target = stage / Path(*path.parts)
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(publish_root / Path(*path.parts), target)
        refuse_private_config(stage)
        if output.exists():
            shutil.rmtree(output)
        shutil.copytree(stage, output)

    print(f"release entries: {len(entries)}")
    print(f"release assets: {len(assets)}")
    print(f"release collections: {len(collection_pages)}")
    if register is not None:
        print(f"release update events: {len(register['events'])} in {len(register['releases'])} releases")
    else:
        print("release update history: none supplied; updates.html will say that no history is published")
    print(f"release directory: {output}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("frontend_data", type=Path, help="Generated frontend data directory")
    parser.add_argument("publish_root", type=Path, help="Directory containing store/")
    parser.add_argument("--output", type=Path, default=ROOT / "dist" / "bootdisk-web")
    parser.add_argument("--expected-entries", type=int, default=39)
    parser.add_argument("--base-url", default=DEFAULT_BASE_URL)
    parser.add_argument("--collections", type=Path, default=DEFAULT_COLLECTIONS, help="Collection registry (default: collections.json)")
    parser.add_argument("--updates", type=Path, help="Public update register (bootdisk-public-updates-v4) recorded for this data")
    args = parser.parse_args()
    package(args.frontend_data, args.publish_root, args.output, args.expected_entries, args.base_url, args.collections, args.updates)


if __name__ == "__main__":
    main()
