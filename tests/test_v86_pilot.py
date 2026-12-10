"""v86-piloten uten nettleser: profilkontrakt, stier, kontrollsummer, øktregler og bygg.

Den virkelige emuleringen prøves i Chromium i test_v86_pilot_browser.py. Her prøves reglene
som ikke trenger en maskin: at bare kjente profiler og kontrollerte stier godtas, at
øktstyringen aldri gir to maskiner og at et sent lastesvar etter Avslutt blir forkastet,
at hente- og byggeskriptene avviser feil kontrollsum, og at den ordinære releasen ikke tar
med piloten. Se docs/v86-poc/validation.md.
"""
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
LAB = ROOT / "lab"
PROFILES = json.loads((LAB / "v86" / "profiles.json").read_text(encoding="utf-8"))
NODE = shutil.which("node")
NASM = shutil.which("nasm")
RUNTIME = LAB / "v86" / "runtime"


def run_node(script: str, data=None) -> str:
    prelude = ("const fs = require('node:fs'), assert = require('node:assert/strict');\n"
               "const Core = require('./lab/v86-core.js');\n"
               "const DATA = " + json.dumps(data if data is not None else PROFILES, ensure_ascii=False) + ";\n")
    result = subprocess.run([NODE, "-e", prelude + script], cwd=ROOT, capture_output=True, text=True)
    if result.returncode:
        raise AssertionError(result.stderr)
    return result.stdout


def run_script(*args) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, *map(str, args)], cwd=ROOT, capture_output=True, text=True)


@unittest.skipUnless(NODE, "Node is required for the pilot logic")
class ProfileContractTests(unittest.TestCase):
    def test_registry_is_valid_and_pins_one_engine_commit(self):
        run_node("""
const r = Core.validateRegistry(DATA);
assert.deepEqual(r.errors, []);
assert.equal(r.ok, true);
assert.equal(DATA.emulator.upstream_commit, '3d290f2fcdde31e41a70374fc87fc6ba19bc6849');
assert.deepEqual([...r.profiles.keys()], ['bootdisk-bootdemo-1']);
const p = r.profiles.get('bootdisk-bootdemo-1');
assert.equal(p.type, 'teknisk_demo');
assert.equal(p.machine.network, 'ingen');
assert.equal(p.machine.persist, false);
assert.ok(p.machine.memory_mib >= 32 && p.machine.memory_mib <= 64);
assert.match(p.label, /ikke et program fra K-CD/);
""")

    def test_only_the_profil_parameter_with_a_known_id_is_accepted(self):
        run_node(r"""
const r = Core.validateRegistry(DATA);
const err = s => Core.resolveProfile(r, s).error || 'ok';
assert.equal(err('?profil=bootdisk-bootdemo-1'), 'ok');
assert.equal(err(''), 'mangler');
assert.equal(err('?profil=finnes-ikke'), 'ukjent');
for (const bad of ['?profil=../../etc/passwd', '?profil=..%2Fv86', '?profil=https://example.com/x.img',
                   '?profil=%3Cscript%3E', '?profil=BOOTDISK-BOOTDEMO-1', '?profil=', '?profil=a/b',
                   '?profil=bootdisk-bootdemo-1&profil=bootdisk-bootdemo-1'])
  assert.equal(err(bad), 'ugyldig', bad);
// Disk, proxy, HTML eller skript i adressen brukes aldri: andre parametre ignoreres helt.
const p = Core.resolveProfile(r, '?profil=bootdisk-bootdemo-1&hda=https://evil.example/x.img&proxy=wss://x&html=<b>');
assert.equal(p.profile.resources.hda.path, 'v86/demo/bootdemo.img');
""")

    def test_resource_paths_are_local_and_controlled(self):
        run_node(r"""
for (const ok of ['v86/runtime/v86.wasm', 'v86/demo/bootdemo.img'])
  assert.equal(Core.isSafeResourcePath(ok), true, ok);
for (const bad of ['../v86/runtime/v86.wasm', 'v86/runtime/../../index.html', '/v86/runtime/v86.wasm',
                   'https://copy.sh/v86/build/v86.wasm', '//cdn.example/v86.wasm', 'v86/other/x.bin',
                   'v86/runtime/', 'v86/runtime/x%2F..', 'v86\\runtime\\v86.wasm', 'data:application/wasm,00'])
  assert.equal(Core.isSafeResourcePath(bad), false, bad);
const base = 'https://bootdisk.no/lab/v86.html?profil=x';
assert.equal(Core.resolveResourceUrl('v86/runtime/v86.wasm', base), 'https://bootdisk.no/lab/v86/runtime/v86.wasm');
assert.throws(() => Core.resolveResourceUrl('https://evil.example/v86.wasm', base));
""")

    def test_invalid_registries_are_refused_as_a_whole(self):
        run_node(r"""
const clone = () => JSON.parse(JSON.stringify(DATA));
const broken = [
  d => { d.runtime.wasm.path = 'https://copy.sh/v86/build/v86.wasm'; },
  d => { d.runtime.bios.sha256 = 'abc'; },
  d => { d.profiles[0].resources.hda.path = '../../store/x.img'; },
  d => { d.profiles[0].machine.network = 'wisp://relay.example'; },
  d => { d.profiles[0].machine.persist = true; },
  d => { d.profiles[0].emulator_commit = 'latest'; },
  d => { d.profiles[0].type = 'windows'; },
  d => { d.profiles[0].binding.entry_id = 'K37'; },
  d => { d.profiles[0].resources.cdrom = d.profiles[0].resources.hda; },
  d => { d.emulator.upstream_commit = 'latest'; },
  d => { d.schema = 'x'; },
];
for (const change of broken) {
  const d = clone(); change(d);
  const r = Core.validateRegistry(d);
  assert.equal(r.ok, false, change.toString());
}
""")

    def test_a_real_entry_gets_a_button_only_with_an_explicit_verified_profile(self):
        run_node(r"""
const r = Core.validateRegistry(DATA);
assert.equal(Core.profileForEntry(r, 'K37'), null, 'no real entry has a profile in this pilot');
assert.equal(Core.profileForEntry(r, 'PRØVEDATA-V86-1'), null, 'the sample is not an archive entry');
const d = JSON.parse(JSON.stringify(DATA));
const real = JSON.parse(JSON.stringify(d.profiles[0]));
Object.assign(real, {id: 'tenkt-ekte-post', type: 'ekte_kildepost', rights: 'Tenkt grunnlag for test', verified: false});
real.binding = {kind: 'kildepost', entry_id: 'K37', manifest: 'tenkt-manifest', artifact: null};
d.profiles.push(real);
let reg = Core.validateRegistry(d);
assert.equal(reg.ok, true, reg.errors.join());
assert.equal(Core.profileForEntry(reg, 'K37'), null, 'unverified profile gives no button');
assert.equal(Core.resolveProfile(reg, '?profil=tenkt-ekte-post').error, 'ikke-startbar');
real.verified = true;
reg = Core.validateRegistry(d);
assert.equal(Core.profileForEntry(reg, 'K37').id, 'tenkt-ekte-post');
assert.equal(Core.profileForEntry(reg, 'K38'), null);
""")

    def test_sri_value_matches_the_pinned_hash(self):
        out = run_node("console.log(Core.hexToBase64(DATA.runtime.libv86.sha256));").strip()
        import base64
        self.assertEqual(base64.b64decode(out).hex(), PROFILES["runtime"]["libv86"]["sha256"])


@unittest.skipUnless(NODE, "Node is required for the pilot logic")
class SessionRuleTests(unittest.TestCase):
    """Øktreglene med innsatte avhengigheter. Den ekte maskinen prøves i Chromium."""

    HARNESS = r"""
const log = [];
let created = 0, destroyed = 0, releaseLoad;
const deps = {
  load: () => new Promise(res => { releaseLoad = () => res({disk: 'image'}); log.push('load'); }),
  create: async () => { created++; return {n: created}; },
  ready: async () => {},
  destroy: async () => { destroyed++; },
  stop: () => log.push('stop'), run: () => log.push('run'), abort: () => log.push('abort'),
};
const s = new Core.Session(deps);
const tick = () => new Promise(r => setTimeout(r, 0));
"""

    def test_double_start_gives_one_machine_and_pause_resume_restart_quit(self):
        run_node(self.HARNESS + r"""
(async () => {
  const a = s.start(), b = s.start();
  await tick(); releaseLoad();
  assert.equal(await a, true); assert.equal(await b, false);
  assert.equal(created, 1); assert.equal(s.live, 1); assert.equal(s.state, 'kjører');
  assert.equal(s.pause(), true); assert.equal(s.state, 'pause');
  assert.equal(s.pause(), false);
  assert.equal(s.resume(), true); assert.equal(s.state, 'kjører');
  assert.equal(await s.restart(), true);
  assert.equal(created, 2); assert.equal(destroyed, 1); assert.equal(s.live, 1);
  await s.quit();
  assert.equal(s.state, 'avsluttet'); assert.equal(s.live, 0); assert.equal(destroyed, 2);
  assert.equal(s.assets, null, 'quit releases the downloaded files');
})().catch(e => { console.error(e); process.exit(1); });
""")

    def test_a_late_download_after_quit_stays_quit(self):
        run_node(self.HARNESS + r"""
(async () => {
  const a = s.start();
  await tick();
  await s.quit();
  releaseLoad();
  assert.equal(await a, false);
  assert.equal(s.state, 'avsluttet'); assert.equal(created, 0); assert.equal(s.live, 0);
  assert.ok(log.includes('abort'));
})().catch(e => { console.error(e); process.exit(1); });
""")

    def test_a_failed_start_can_be_retried(self):
        run_node(r"""
let attempt = 0, created = 0;
const s = new Core.Session({
  load: async () => { attempt++; if (attempt === 1) throw new Error('Mangler v86.wasm (HTTP 404)'); return {}; },
  create: async () => ({n: ++created}), ready: async () => {}, destroy: async () => {},
  stop() {}, run() {},
});
(async () => {
  assert.equal(await s.start(), false); assert.equal(s.state, 'feil'); assert.equal(s.live, 0);
  assert.equal(await s.start(), true); assert.equal(s.state, 'kjører'); assert.equal(created, 1);
})().catch(e => { console.error(e); process.exit(1); });
""")


class DemoImageTests(unittest.TestCase):
    def test_committed_image_matches_the_profile(self):
        pin = PROFILES["profiles"][0]["resources"]["hda"]
        data = (LAB / pin["path"]).read_bytes()
        self.assertEqual(len(data), pin["size"])
        self.assertEqual(hashlib.sha256(data).hexdigest(), pin["sha256"])
        self.assertEqual(data[510:512], b"\x55\xaa", "boot signature")

    @unittest.skipUnless(NASM, "NASM is required to rebuild the demo")
    def test_image_rebuilds_byte_for_byte_from_source(self):
        with tempfile.TemporaryDirectory() as temporary:
            out = Path(temporary) / "bootdemo.img"
            subprocess.run([NASM, "-f", "bin", "-o", str(out), str(LAB / "v86" / "demo" / "bootdemo.asm")], check=True)
            self.assertEqual(out.read_bytes(), (LAB / "v86" / "demo" / "bootdemo.img").read_bytes())


class FetchScriptTests(unittest.TestCase):
    def test_wrong_runtime_files_are_rejected_and_nothing_is_written(self):
        with tempfile.TemporaryDirectory() as temporary:
            source, target = Path(temporary) / "in", Path(temporary) / "out"
            source.mkdir()
            for key, pin in PROFILES["runtime"].items():
                (source / Path(pin["path"]).name).write_bytes(b"\0" * pin["size"])
            result = run_script(ROOT / "scripts" / "fetch-v86-runtime.py", "--from-dir", source, "--output", target)
            self.assertEqual(result.returncode, 1)
            self.assertIn("SHA-256", result.stderr)
            self.assertFalse(target.exists() and any(target.iterdir()))

    @unittest.skipUnless(all((RUNTIME / Path(p["path"]).name).is_file() for p in PROFILES["runtime"].values()),
                         "runtime not fetched (scripts/fetch-v86-runtime.py)")
    def test_correct_runtime_files_are_accepted(self):
        with tempfile.TemporaryDirectory() as temporary:
            target = Path(temporary) / "out"
            result = run_script(ROOT / "scripts" / "fetch-v86-runtime.py", "--from-dir", RUNTIME, "--output", target)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(sorted(p.name for p in target.iterdir()), ["libv86.js", "seabios.bin", "v86.wasm", "vgabios.bin"])


class ReleaseSeparationTests(unittest.TestCase):
    def test_ordinary_release_file_list_has_no_pilot(self):
        text = (ROOT / "scripts" / "build-release.py").read_text(encoding="utf-8")
        start = text.index("STATIC_FILES = (")
        static = text[start:text.index(")", start)]
        for word in ("lab/", "v86", "provepost"):
            self.assertNotIn(word, static)

    def test_production_verifier_requires_the_pilot_to_be_absent(self):
        text = (ROOT / "scripts" / "verify-deployment.py").read_text(encoding="utf-8")
        for path in ("lab/v86.html", "lab/provepost.html", "lab/v86/profiles.json", "lab/v86/runtime/v86.wasm"):
            self.assertIn(f'"{path}"', text)

    def test_public_pages_do_not_reference_the_pilot(self):
        for name in ("index.html", "archive.html", "collection.html", "updates.html", "om-prosjektet.html", "404.html"):
            html = (ROOT / name).read_text(encoding="utf-8")
            self.assertNotIn("lab/", html, name)
            self.assertNotIn("v86", html, name)

    def test_pilot_pages_load_nothing_external_and_are_noindex(self):
        import re
        for name in ("v86.html", "provepost.html"):
            html = (LAB / name).read_text(encoding="utf-8")
            self.assertIn('content="noindex,nofollow"', html)
            self.assertIn("connect-src 'self'", html)
            external = re.findall(r'(?:src|href)="((?:https?:)?//[^"]*)"', html)
            self.assertEqual(external, [], name)
        self.assertIn("PRØVEDATA", (LAB / "provepost.html").read_text(encoding="utf-8"))


@unittest.skipUnless(all((RUNTIME / Path(p["path"]).name).is_file() for p in PROFILES["runtime"].values()),
                     "runtime not fetched (scripts/fetch-v86-runtime.py)")
class PilotBuildTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import synthetic_catalog
        cls.tmp = tempfile.TemporaryDirectory(prefix="bootdisk-v86-build-")
        cls.site = Path(cls.tmp.name) / "site"
        synthetic_catalog.build(cls.site, entries=200, media=5)
        cls.site_index = (cls.site / "index.html").read_bytes()

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def build(self, *extra, output=None):
        output = output or Path(self.tmp.name) / "pilot"
        return run_script(ROOT / "scripts" / "build-v86-pilot.py", self.site, "--output", output, *extra), output

    def test_pilot_build_is_closed_verified_and_leaves_the_site_untouched(self):
        result, output = self.build()
        self.assertEqual(result.returncode, 0, result.stderr)
        manifest = json.loads((output / "v86-pilot-manifest.json").read_text(encoding="utf-8"))
        paths = {f["path"] for f in manifest["pilot_files"]}
        for path in ("lab/v86.html", "lab/provepost.html", "lab/v86/runtime/v86.wasm", "lab/v86/demo/bootdemo.img",
                     "lab/v86/demo/bootdemo.asm", "lab/v86/lisenser/LISENSER.md", "lab/v86/lisenser/seabios-COPYING.LESSER.txt"):
            self.assertIn(path, paths)
        self.assertFalse(any("debug" in p or "fallback" in p for p in paths))
        index = (output / "index.html").read_text(encoding="utf-8")
        self.assertEqual(index.count("lab/v86-entry-link.js"), 1)
        self.assertEqual((self.site / "index.html").read_bytes(), self.site_index, "SITE is never written")
        self.assertFalse((self.site / "lab").exists())

    def test_linked_site_writes_nothing_through_the_links(self):
        result, output = self.build("--link-site", output=Path(self.tmp.name) / "linked")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue((output / "archive.html").is_symlink())
        self.assertFalse((output / "index.html").is_symlink())
        self.assertEqual((self.site / "index.html").read_bytes(), self.site_index)

    def test_wrong_runtime_hash_stops_the_build(self):
        with tempfile.TemporaryDirectory() as temporary:
            runtime = Path(temporary)
            for pin in PROFILES["runtime"].values():
                shutil.copy2(RUNTIME / Path(pin["path"]).name, runtime)
            data = bytearray((runtime / "seabios.bin").read_bytes())
            data[100] ^= 0xFF
            (runtime / "seabios.bin").write_bytes(bytes(data))
            result, output = self.build("--runtime", runtime, output=Path(temporary) / "out")
            self.assertEqual(result.returncode, 1)
            self.assertIn("SHA-256", result.stderr)
            self.assertFalse(output.exists())

    def test_build_refuses_to_write_into_the_site_or_the_source_tree(self):
        for output in (self.site / "pilot", ROOT / "docs" / "pilot", ROOT / "lab"):
            result, _ = self.build(output=output)
            self.assertEqual(result.returncode, 1, output)
        self.assertFalse((self.site / "pilot").exists())
        self.assertFalse((ROOT / "docs" / "pilot").exists())


if __name__ == "__main__":
    unittest.main()
