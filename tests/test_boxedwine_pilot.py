"""Boxedwine-piloten uten nettleser: profil, økt, byggesikring og pakkeoppskrift.

Alt her bruker syntetiske filer. Det sier ingenting om at Winamp virker; det gjør
tests/test_boxedwine_pilot_browser.py mot et ferdig pilotbygg med ekte program.
"""
import copy
import hashlib
import importlib.util
import json
import os
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
import zipfile
import zlib
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
NODE = shutil.which("node")
CORE = ROOT / "lab/boxedwine-core.js"
PROFILES = ROOT / "lab/boxedwine/profiles.json"


def load(name):
    spec = importlib.util.spec_from_file_location(name.replace("-", "_"), ROOT / "scripts" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


build = load("build-boxedwine-pilot")
prepare = load("prepare-boxedwine")
import nsis145  # noqa: E402


def pin(data, **extra):
    return {**extra, "size": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def node(script, payload=None):
    result = subprocess.run([NODE, "-e", f"const C=require({json.dumps(str(CORE))});const D=JSON.parse(process.argv[1]);" + script,
                             json.dumps(payload)], capture_output=True, text=True, timeout=30)
    if result.returncode:
        raise AssertionError(result.stderr)
    return json.loads(result.stdout)


@unittest.skipUnless(NODE, "Node.js er ikke installert")
class ProfileTests(unittest.TestCase):
    def setUp(self):
        self.registry = json.loads(PROFILES.read_text(encoding="utf-8"))

    def validate(self, registry):
        return node("const r=C.validateRegistry(D);console.log(JSON.stringify({ok:r.ok,errors:r.errors}))", registry)

    def test_committed_registry_is_valid(self):
        self.assertEqual(self.validate(self.registry), {"ok": True, "errors": []})

    def test_rejects_anything_outside_the_controlled_package(self):
        changes = {
            "fremmed adresse": lambda r: r["wine"].update(path="https://example.org/wine.zip"),
            "protokollrelativ": lambda r: r["wine"].update(path="//example.org/wine.zip"),
            "sti oppover": lambda r: r["profiles"][0]["package"].update(path="lab/boxedwine/kjorefiler/../x.zip"),
            "manglende hash": lambda r: r["engine"]["files"]["wasm"].pop("sha256"),
            "flytende motor": lambda r: r["engine"].update(commit="master"),
            "nettverk": lambda r: r["profiles"][0]["run"].update(network="proxy"),
            "lagring": lambda r: r["profiles"][0]["run"].update(persist=True),
            "fritt argument": lambda r: r["profiles"][0]["run"].update(args=["/c", "dir"]),
            "annet program": lambda r: r["profiles"][0]["run"].update(exe="/bin/sh"),
            "annet skjema": lambda r: r.update(schema="noe-annet"),
            "dobbel ID": lambda r: r["profiles"].append(copy.deepcopy(r["profiles"][0])),
            "ukjent status": lambda r: r["profiles"][0].update(status="godkjent"),
        }
        for name, change in changes.items():
            with self.subTest(name):
                registry = copy.deepcopy(self.registry)
                change(registry)
                self.assertFalse(self.validate(registry)["ok"])

    def test_button_needs_exact_entry_manifest_and_installer(self):
        binding = self.registry["profiles"][0]["binding"]
        entry = {"entry": binding["entry"], "source_context": {"key": {"manifest": binding["source_manifest"]}},
                 "occurrences": [{"artifact_id": "artifact:sha256:" + binding["installer"]["sha256"]}]}
        other_entry = {**entry, "entry": "kcd-16-2001--K39"}
        other_manifest = {**entry, "source_context": {"key": {"manifest": "sha256:" + "0" * 64}}}
        other_file = {**entry, "occurrences": [{"artifact_id": "artifact:sha256:" + "0" * 64}]}
        got = node("const r=C.validateRegistry(D.r);console.log(JSON.stringify(D.e.map(e=>{const p=C.profileForEntry(r,e);return p&&p.id})))",
                   {"r": self.registry, "e": [entry, other_entry, other_manifest, other_file, {}, None]})
        self.assertEqual(got, ["winamp-277-kcd-16-2001", None, None, None, None, None])


HARNESS = """
const log=[], waits={};let live=0,max=0,made=0;
const gate=(name)=>new Promise((ok,no)=>{(waits[name]=waits[name]||[]).push({ok,no})});
const open=async(name)=>{const w=(waits[name]||[]).shift();if(!w)throw new Error('ingen venter på '+name);w.ok();await settle()};
const settle=()=>new Promise(r=>setTimeout(r,5));
const s=new C.Session({load:async()=>{await gate('load');return {n:1}},create:async()=>{await gate('create');live++;made++;max=Math.max(max,live);return {id:made}},
 ready:()=>gate('ready'),destroy:async()=>{await gate('destroy');live--},abort(){},onState:(x)=>log.push(x)});
const out=()=>console.log(JSON.stringify({state:s.state,live,max,made,machine:s.live,log}));
"""


@unittest.skipUnless(NODE, "Node.js er ikke installert")
class SessionRaceTests(unittest.TestCase):
    """Kontrollerte forsinkelser på hver asynkrone grense (Birks funn 1 på PR #92)."""

    def run_session(self, body):
        return node(HARNESS + "(async()=>{" + body + ";out()})().catch(e=>{console.error(e);process.exit(1)})")

    def test_normal_run_and_double_start(self):
        got = self.run_session("s.start();s.start();await settle();await open('load');await open('create');await open('ready')")
        self.assertEqual((got["state"], got["live"], got["made"]), ("kjører", 1, 1))

    def test_late_download_after_quit_does_not_start(self):
        got = self.run_session("s.start();await settle();s.stop('avsluttet');await settle();await open('load')")
        self.assertEqual((got["state"], got["live"], got["made"]), ("avsluttet", 0, 0))

    def test_start_quit_start_with_late_first_machine(self):
        got = self.run_session("s.start();await settle();await open('load');s.stop('avsluttet');await settle();s.start();await settle();"
                               "await open('create');await open('destroy');await open('load');await open('create');await open('ready')")
        self.assertEqual((got["state"], got["live"], got["max"], got["machine"]), ("kjører", 1, 1, 1))

    def test_quit_during_delayed_teardown_in_restart(self):
        got = self.run_session("s.start();await settle();await open('load');await open('create');await open('ready');"
                               "s.restart();await settle();s.stop('avsluttet');await settle();await open('destroy');await settle()")
        self.assertEqual((got["state"], got["live"], got["made"], got["machine"]), ("avsluttet", 0, 1, 0))
        self.assertEqual(got["log"], ["laster", "starter", "kjører", "starter", "avsluttet"], "omstarten begynner ikke på nytt etter Avslutt")

    def test_quit_while_restarted_machine_is_created(self):
        got = self.run_session("s.start();await settle();await open('load');await open('create');await open('ready');"
                               "s.restart();await settle();await open('destroy');s.stop('avsluttet');await settle();await open('create');await open('destroy')")
        self.assertEqual((got["state"], got["live"], got["machine"]), ("avsluttet", 0, 0))

    def test_quit_while_the_program_is_coming_up(self):
        got = self.run_session("s.start();await settle();await open('load');await open('create');s.stop('avsluttet');await settle();"
                               "await open('destroy');await open('ready')")
        self.assertEqual((got["state"], got["live"], got["log"]), ("avsluttet", 0, ["laster", "starter", "avsluttet"]))

    def test_restart_during_delayed_quit(self):
        got = self.run_session("s.start();await settle();await open('load');await open('create');await open('ready');"
                               "s.stop('avsluttet');await settle();s.restart();await settle();const early=Object.keys(waits).filter(k=>waits[k].length);"
                               "await open('destroy');await open('load');await open('create');await open('ready');log.push(early.join())")
        self.assertEqual((got["state"], got["live"], got["max"], got["log"][-1]), ("kjører", 1, 1, "destroy"))
        self.assertNotIn("avsluttet", got["log"], "det gamle Avslutt overstyrer ikke den nye starten")

    def test_double_quit_and_start_with_delayed_teardown(self):
        got = self.run_session("s.start();await settle();await open('load');await open('create');await open('ready');"
                               "s.stop('avsluttet');s.stop('avsluttet');await settle();s.start();await settle();const early=s.state;"
                               "await open('destroy');s.start();await settle();await open('load');await open('create');await open('ready');log.push(early)")
        self.assertEqual((got["state"], got["live"], got["max"], got["log"][-1]), ("kjører", 1, 1, "kjører"))

    def test_error_then_new_start(self):
        got = self.run_session("s.start();await settle();waits.load.shift().no(new Error('x'));await settle();const first=s.state;"
                               "s.start();await settle();await open('load');await open('create');await open('ready');log.push(first)")
        self.assertEqual((got["state"], got["live"], got["log"][-1]), ("kjører", 1, "feil"))

    def test_error_after_quit_is_ignored(self):
        got = self.run_session("s.start();await settle();s.stop('avsluttet');await settle();waits.load.shift().no(new Error('x'));await settle()")
        self.assertEqual((got["state"], got["live"]), ("avsluttet", 0))


class BuildIsolationTests(unittest.TestCase):
    """Utmappen kan aldri bli, ligge i eller omslutte kilden (Birks funn 2 på PR #92)."""

    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.area = Path(self.temporary.name).resolve()
        self.site, self.runtime = self.area / "site", self.area / "kjorefiler"
        (self.site / "data").mkdir(parents=True)
        (self.site / "store").mkdir()
        self.runtime.mkdir()
        (self.site / "store" / "original.bin").write_bytes(b"original")
        (self.site / "index.html").write_text("<html><head></head><body>post</body></html>")
        (self.site / "archive.html").write_text("arkiv")
        (self.site / "data/index.json").write_text("{}")
        self.registry = json.loads(PROFILES.read_text(encoding="utf-8"))
        profile = self.registry["profiles"][0]
        for res in [*self.registry["engine"]["files"].values(), self.registry["wine"], profile["package"]]:
            data = Path(res["path"]).name.encode()
            (self.runtime / Path(res["path"]).name).write_bytes(data)
            res.update(pin(data))
        (self.site / "data" / (profile["binding"]["entry"].lower() + ".json")).write_text(
            json.dumps({"source_context": {"key": {"manifest": profile["binding"]["source_manifest"]}}}))
        self.profiles = self.area / "profiles.json"
        self.profiles.write_text(json.dumps(self.registry))
        patch = mock.patch.object(build, "PROFILES", self.profiles)
        patch.start()
        self.addCleanup(patch.stop)

    def snapshot(self):
        return {str(p.relative_to(self.site)): (p.read_bytes() if p.is_file() else None) for p in sorted(self.site.rglob("*"))}

    def assert_refused(self, output, text=None):
        before = self.snapshot()
        with self.assertRaises(ValueError) as raised:
            build.build(self.site, output, self.runtime, link_site=True)
        if text:
            self.assertIn(text, str(raised.exception))
        self.assertEqual(self.snapshot(), before)

    def test_overlap_is_refused_also_through_links_and_dots(self):
        alias = self.area / "alias"
        alias.symlink_to(self.site)
        parent_alias = self.area / "foreldre"
        parent_alias.symlink_to(self.area)
        (self.area / "ut").mkdir()
        for name, output in {
            "lik": self.site, "i": self.site / "ny", "omslutter": self.area, "alias": alias, "i alias": alias / "ny",
            "lenke i forelder": parent_alias / "site" / "ny", "prikker": self.area / "ut" / ".." / "site" / "ny",
            "kjørefilene": self.runtime / "ny",
        }.items():
            with self.subTest(name):
                self.assert_refused(output, "overlapper")

    def test_linked_store_outside_site_is_also_protected(self):
        elsewhere = self.area / "lager"
        (self.site / "store").rename(elsewhere)
        (self.site / "store").symlink_to(elsewhere)
        self.assert_refused(elsewhere / "ny", "overlapper store")

    def test_checkout_and_unrelated_folder_are_refused(self):
        for output in (ROOT, ROOT.parent, ROOT / "lab", ROOT / "docs/ny"):
            with self.subTest(str(output)):
                self.assert_refused(output)
        other = self.area / "annet"
        other.mkdir()
        (other / "viktig.txt").write_text("behold")
        self.assert_refused(other, "ikke et tidligere pilotbygg")
        self.assertEqual((other / "viktig.txt").read_text(), "behold")

    def test_build_and_rebuild_leave_the_site_alone(self):
        for link in (True, False):
            with self.subTest(link=link):
                before, output = self.snapshot(), self.area / f"ut-{link}"
                for _ in range(2):
                    manifest = build.build(self.site, output, self.runtime, link_site=link)
                self.assertEqual(self.snapshot(), before)
                html = (output / "index.html").read_text()
                self.assertEqual(html.replace(build.STYLE, "</head>").replace(build.SCRIPTS, "</body>"), (self.site / "index.html").read_text())
                self.assertEqual({f["path"] for f in manifest["files"]} >= set(build.LAB_FILES), True)
                self.assertEqual((output / "store/original.bin").read_bytes(), b"original")

    def test_changed_runtime_file_or_manifest_stops_the_build(self):
        target = self.runtime / Path(self.registry["wine"]["path"]).name
        original = target.read_bytes()
        target.write_bytes(bytes(reversed(original)))
        self.assert_refused(self.area / "ut", "stemmer ikke")
        target.unlink()
        self.assert_refused(self.area / "ut", "mangler")
        target.write_bytes(original)
        entry = self.site / "data" / (self.registry["profiles"][0]["binding"]["entry"].lower() + ".json")
        entry.write_text(json.dumps({"source_context": {"key": {"manifest": "sha256:" + "0" * 64}}}))
        self.assert_refused(self.area / "ut", "manifest")
        self.assertFalse((self.area / "ut").exists())


class PackageRecipeTests(unittest.TestCase):
    def installer(self, files):
        """Minste NSIS 1.45-fil: samme oppbygging som den ekte, med oppdiktet innhold."""
        strings, entries, body = b"\0", b"", b""

        def block(data):
            packer = zlib.compressobj()
            packed = packer.compress(data) + packer.flush(zlib.Z_SYNC_FLUSH)  # uten sluttblokk, som originalen
            return struct.pack("<I", len(packed) | 1 << 31) + packed

        for folder, name, data in files:
            folder_at = len(strings)
            strings += folder.encode() + b"\0"
            name_at = len(strings)
            strings += name.encode() + b"\0"
            entries += struct.pack("<6i", nsis145.SET_OUT_PATH, folder_at, 0, 0, 0, 0)
            entries += struct.pack("<6i", nsis145.EXTRACT_FILE, 0, name_at, len(body), 0, 0)
            body += block(data)
        header = entries + strings
        first = struct.pack("<I", 0) + nsis145.SIGNATURE + struct.pack("<3I", len(header), len(body), 0)
        return b"MZ" + b"\0" * 510 + first + body + block(header), len(entries)

    def profile(self, installer, strings_offset, program):
        sound = prepare.test_sound()
        return {"binding": {"installer": pin(installer)}, "recipe": {
            "nsis": {"strings_offset": strings_offset, "entries_offset": 0},
            "files": [pin(program, **{"from": "$INSTDIR\\program.exe", "to": "a/program.exe"})],
            "config": [{"to": "a/program.ini", "lines": ["[a]", "b=1"]}],
            "test_sound": pin(sound, to="a/testlyd.wav")}}

    def test_package_is_deterministic_and_locked(self):
        installer, offset = self.installer([("$INSTDIR", "program.exe", b"program" * 99), ("$INSTDIR\\Plugins", "annet.dll", b"x")])
        self.assertEqual([m.path for m in nsis145.read(installer, offset, 0)[1]], ["$INSTDIR\\program.exe", "$INSTDIR\\Plugins\\annet.dll"])
        profile = self.profile(installer, offset, b"program" * 99)
        first = prepare.build_package(installer, profile)
        self.assertEqual(first, prepare.build_package(installer, profile))
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "p.zip"
            path.write_bytes(first)
            with zipfile.ZipFile(path) as package:
                self.assertEqual(package.namelist(), ["a/program.exe", "a/program.ini", "a/testlyd.wav"])
                self.assertEqual(package.read("a/program.ini"), b"[a]\r\nb=1\r\n")
        with self.assertRaisesRegex(ValueError, "installasjonsfil"):
            prepare.build_package(installer + b"\0", profile)
        profile["recipe"]["files"][0]["sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            prepare.build_package(installer, profile)

    def test_broken_installer_is_refused(self):
        installer, offset = self.installer([("$INSTDIR", "program.exe", b"program")])
        for data in (b"", b"MZ" * 400, installer[:-6]):
            with self.subTest(len(data)), self.assertRaises((ValueError, struct.error)):
                nsis145.read(data, offset, 0)

    def test_test_sound_matches_the_profile(self):
        recipe = json.loads(PROFILES.read_text(encoding="utf-8"))["profiles"][0]["recipe"]["test_sound"]
        self.assertEqual(pin(prepare.test_sound()), {"size": recipe["size"], "sha256": recipe["sha256"]})


class ReleaseBoundaryTests(unittest.TestCase):
    def test_ordinary_release_and_public_pages_do_not_know_the_pilot(self):
        self.assertNotRegex((ROOT / "scripts/build-release.py").read_text(encoding="utf-8").lower(), r"boxedwine|winamp|\blab\b")
        for page in ROOT.glob("*.html"):
            with self.subTest(page.name):
                self.assertNotIn("boxedwine", page.read_text(encoding="utf-8").lower())

    def test_deployment_check_refuses_the_pilot(self):
        verifier = (ROOT / "scripts/verify-deployment.py").read_text(encoding="utf-8")
        not_public = verifier.split("NOT_PUBLIC = (", 1)[1].split(")", 1)[0]
        for name in ("lab/boxedwine-spiller.js", "lab/boxedwine/profiles.json", "lab/boxedwine/kjorer.html"):
            self.assertIn(f'"{name}"', not_public)

    def test_no_binaries_are_tracked(self):
        if not (ROOT / ".git").exists():
            self.skipTest("ikke et Git-arbeidsområde")
        names = subprocess.run(["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.split("\0")
        for name in names:
            self.assertNotRegex(name.lower(), r"\.(wasm|exe|dll|iso|zip|wav|img)$")

    def test_runner_is_isolated(self):
        frame = (ROOT / "lab/boxedwine/kjorer.html").read_text(encoding="utf-8")
        player = (ROOT / "lab/boxedwine-spiller.js").read_text(encoding="utf-8")
        self.assertIn("connect-src 'none'", frame)
        self.assertIn('setAttribute("sandbox", "allow-scripts")', player)
        self.assertIn('requested = new URLSearchParams(location.search).get("entry")', player)
        self.assertEqual(player.count("location.search"), 1, "bare post-ID leses fra nettadressen")


if __name__ == "__main__":
    unittest.main()
