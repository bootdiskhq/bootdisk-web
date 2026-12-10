"""v86-piloten i Chromium: ekte emulering i pilotpakken, ikke en etterligning.

Testene bygger et lite PRØVEDATA-nettsted (tests/synthetic_catalog.py), lager pilotbygget med
scripts/build-v86-pilot.py og serverer pakken med en vanlig statisk HTTP-server (ingen spesielle
headere, ingen Range-støtte, ingen COOP/COEP). v86 0.5.494 (3d290f2) starter Bootdisks egen
bootdisk, og testene leser den emulerte tekstskjermen og sender ekte tastetrykk.

Hoppes over uten Playwright/Chromium eller uten kjørefilene (scripts/fetch-v86-runtime.py).
Et hopp er ikke bestått. Kjør lokalt med:

    pip install playwright && playwright install chromium
    python scripts/fetch-v86-runtime.py
    python -m unittest tests.test_v86_pilot_browser -v

Målingene (bytes, kald/varm oppstart, CPU) skrives til miljøvariabelen V86_PILOT_REPORT
om den er satt, og står i docs/v86-poc/validation.md.
"""
import contextlib
import functools
import http.server
import json
import os
import re
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
PROFILES = json.loads((ROOT / "lab" / "v86" / "profiles.json").read_text(encoding="utf-8"))
RUNTIME = ROOT / "lab" / "v86" / "runtime"
HAVE_RUNTIME = all((RUNTIME / Path(p["path"]).name).is_file() for p in PROFILES["runtime"].values())
READY = PROFILES["profiles"][0]["ready_text"]
PILOT_PATHS = {"/lab/v86/runtime/libv86.js", "/lab/v86/runtime/v86.wasm", "/lab/v86/runtime/seabios.bin",
               "/lab/v86/runtime/vgabios.bin", "/lab/v86/demo/bootdemo.img"}
SCREENSHOTS = os.environ.get("V86_PILOT_SCREENSHOTS")
REPORT = {}

try:
    from playwright.sync_api import sync_playwright
except ImportError:  # pragma: no cover - environment dependent
    sync_playwright = None


class Handler(http.server.SimpleHTTPRequestHandler):
    """Vanlig statisk server. Registrerer hver forespørsel og ser aldri på Range."""
    seen = []

    def log_message(self, *args):
        pass

    def do_GET(self):
        Handler.seen.append(self.path)
        super().do_GET()


class QuietServer(http.server.ThreadingHTTPServer):
    def handle_error(self, request, client_address):
        # Avbrutte nedlastinger (Avslutt, feil i en annen fil) gir brutte forbindelser; det er forventet.
        if not isinstance(sys.exc_info()[1], (BrokenPipeError, ConnectionResetError)):
            super().handle_error(request, client_address)


@contextlib.contextmanager
def serve(directory: Path):
    server = QuietServer(("127.0.0.1", 0), functools.partial(Handler, directory=str(directory)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        yield f"http://127.0.0.1:{server.server_address[1]}/"
    finally:
        server.shutdown()
        server.server_close()


@unittest.skipUnless(sync_playwright and HAVE_RUNTIME, "Playwright/Chromium or the fetched v86 runtime is missing")
class V86PilotBrowserTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import synthetic_catalog
        cls.tmp = tempfile.TemporaryDirectory(prefix="bootdisk-v86-browser-")
        site = Path(cls.tmp.name) / "site"
        synthetic_catalog.build(site, entries=200, media=5)
        cls.pilot = Path(cls.tmp.name) / "pilot"
        subprocess.run([sys.executable, str(ROOT / "scripts" / "build-v86-pilot.py"), str(site), "--output", str(cls.pilot)],
                       check=True, capture_output=True)
        cls.entry = json.loads((site / "data" / "index.json").read_text(encoding="utf-8"))["entries"][0]["entry"]
        cls.stack = contextlib.ExitStack()
        cls.base = cls.stack.enter_context(serve(cls.pilot))
        cls.playwright = cls.stack.enter_context(sync_playwright())
        try:
            cls.browser = cls.playwright.chromium.launch(executable_path=os.environ.get("CURATOR_CHROMIUM") or None)
        except Exception as error:  # pragma: no cover - environment dependent
            cls.stack.close()
            raise unittest.SkipTest(f"Chromium not available: {error}")
        REPORT["browser"] = f"Chromium {cls.browser.version}"

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.stack.close()
        cls.tmp.cleanup()
        if os.environ.get("V86_PILOT_REPORT"):
            Path(os.environ["V86_PILOT_REPORT"]).write_text(json.dumps(REPORT, ensure_ascii=False, indent=2), encoding="utf-8")

    # ---- hjelpere ------------------------------------------------------------------------

    def page(self, width=1280, height=900, context=None):
        context = context or self.browser.new_context(viewport={"width": width, "height": height})
        self.addCleanup(context.close)
        page = context.new_page()
        page.requests, page.sockets, page.errors = [], [], []
        page.on("request", lambda r: page.requests.append(r.url))
        page.on("websocket", lambda ws: page.sockets.append(ws.url))
        page.on("pageerror", lambda e: page.errors.append(str(e)))
        return page

    def open_player(self, page, query="?profil=bootdisk-bootdemo-1"):
        page.goto(self.base + "lab/v86.html" + query)
        page.wait_for_selector("html[data-v86-state]", state="attached")
        return page

    def wait_state(self, page, *states, timeout=40000):
        selector = ", ".join(f'html[data-v86-state="{s}"]' for s in states)
        page.wait_for_selector(selector, state="attached", timeout=timeout)
        return self.state(page)

    def state(self, page):
        return page.evaluate("document.documentElement.dataset.v86State")

    def screen(self, page):
        return page.evaluate("(() => { const t = document.querySelector('.v86-text'); return t ? t.innerText : ''; })()")

    def field(self, page, label):
        match = re.search(re.escape(label) + r"\s+(\d{5})", self.screen(page))
        self.assertIsNotNone(match, f"{label} not on the guest screen:\n{self.screen(page)}")
        return int(match.group(1))

    def start(self, page):
        page.click("#v86-start")
        self.assertEqual(self.wait_state(page, "kjører", "feil"), "kjører", page.text_content("#v86-detail"))
        self.assertIn(READY, self.screen(page))

    def runtime_requests(self, page):
        return [u for u in page.requests if urlparse(u).path in PILOT_PATHS]

    def task_seconds(self, page, seconds):
        cdp = page.context.new_cdp_session(page)
        cdp.send("Performance.enable")
        metric = lambda: {m["name"]: m["value"] for m in cdp.send("Performance.getMetrics")["metrics"]}["TaskDuration"]
        before = metric()
        page.wait_for_timeout(seconds * 1000)
        return metric() - before

    def shot(self, page, name):
        if SCREENSHOTS:
            Path(SCREENSHOTS).mkdir(parents=True, exist_ok=True)
            # Hopp-lenken er fast plassert og dukker opp i helsides skjermbilder; skjul den der.
            page.evaluate("document.querySelector('.skip-link').style.visibility = 'hidden'")
            page.screenshot(path=str(Path(SCREENSHOTS) / name), full_page=True)

    # ---- 1. Ingenting før Start; ekte oppstart og tastatur -----------------------------------

    def test_01_nothing_loads_before_start_then_a_real_guest_boots_and_answers_keys(self):
        page = self.page()
        page.goto(self.base + "lab/provepost.html")
        self.shot(page, "01-provepost-desktop.png")
        self.assertIn("PRØVEDATA", page.text_content(".v86-sample-banner"))
        page.click("text=Prøv i nettleseren")
        self.wait_state(page, "klar")
        page.wait_for_timeout(1500)
        self.assertEqual(self.runtime_requests(page), [])
        self.assertFalse(page.evaluate("typeof window.V86 !== 'undefined'"))
        self.assertEqual(page.workers, [], "no emulator worker before Start")
        self.assertIn("Teknisk demonstrasjon – ikke et program fra K-CD", page.text_content("#v86-label"))
        self.shot(page, "02-spiller-for-start.png")
        self.start(page)
        self.assertEqual(sorted(urlparse(u).path for u in self.runtime_requests(page)), sorted(PILOT_PATHS))
        self.assertEqual(page.evaluate("document.activeElement.id"), "v86-skjerm")
        self.assertEqual(self.field(page, "Tastetrykk:"), 0)
        page.keyboard.type("hei bootdisk")
        page.wait_for_timeout(500)
        text = self.screen(page)
        self.assertIn("hei bootdisk", text)
        self.assertEqual(self.field(page, "Tastetrykk:"), 12)
        self.assertRegex(text, r"Siste tast:\s+tegn 'k'\s+skannekode 25")
        page.keyboard.press("Backspace")
        page.wait_for_timeout(300)
        self.assertIn("hei bootdis ", self.screen(page))
        self.assertEqual(page.errors, [])
        self.shot(page, "03-gjest-kjorer-tastatur.png")

    # ---- 2. Pause, fersk ny økt, Avslutt, dobbeltklikk, Avslutt under nedlasting --------------

    def test_02_pause_resume_fresh_restart_and_quit(self):
        page = self.open_player(self.page())
        self.start(page)
        page.wait_for_timeout(2300)
        running = self.task_seconds(page, 3)
        self.assertGreater(self.field(page, "Tid siden start:"), 0)
        page.click("#v86-pause")
        self.assertEqual(self.state(page), "pause")
        frozen = self.field(page, "Tid siden start:")
        paused_cpu = self.task_seconds(page, 3)
        self.assertEqual(self.field(page, "Tid siden start:"), frozen, "guest clock stands still while paused")
        page.keyboard.type("zzz")  # fokus er på Fortsett-knappen; ingenting når gjesten
        self.assertEqual(self.field(page, "Tastetrykk:"), 0)
        self.shot(page, "04-pause.png")
        page.click("#v86-pause")
        self.assertEqual(self.state(page), "kjører")
        page.wait_for_timeout(2300)
        self.assertGreater(self.field(page, "Tid siden start:"), frozen)
        REPORT["cpu_main_thread_seconds_per_3s"] = {"running_idle_guest": round(running, 3), "paused": round(paused_cpu, 3)}
        self.assertLess(paused_cpu, 0.3, "pause must not keep the CPU busy")

        # Varm omstart i samme maskin teller opp; «Start på nytt» gir en helt ny maskin fra grunnimaget.
        page.evaluate("document.getElementById('v86-skjerm').focus()")
        page.keyboard.type("abc")
        self.assertEqual(self.field(page, "Oppstart nr.:"), 1)
        page.click("#v86-restart")
        self.assertEqual(self.wait_state(page, "kjører"), "kjører")
        page.wait_for_timeout(300)
        self.assertEqual(self.field(page, "Oppstart nr.:"), 1, "a fresh session starts from the unchanged base image")
        self.assertEqual(self.field(page, "Tastetrykk:"), 0)
        self.assertNotIn("abc", self.screen(page))
        self.assertEqual(page.evaluate("window.__bootdiskV86Started"), 2)
        self.assertEqual(page.evaluate("document.documentElement.dataset.v86Instances"), "1")

        page.click("#v86-quit")
        self.assertEqual(self.wait_state(page, "avsluttet"), "avsluttet")
        self.assertEqual(page.evaluate("document.documentElement.dataset.v86Instances"), "0")
        self.assertEqual(page.evaluate("document.getElementById('v86-screen-inner').childElementCount"), 0)
        self.assertEqual(page.evaluate("document.activeElement.id"), "v86-start")
        page.wait_for_timeout(500)
        self.assertEqual(page.workers, [], "the emulator's timing worker is gone")
        quit_cpu = self.task_seconds(page, 3)
        REPORT["cpu_main_thread_seconds_per_3s"]["after_quit"] = round(quit_cpu, 3)
        self.assertLess(quit_cpu, 0.3)
        count = len(page.requests)
        page.wait_for_timeout(1500)
        self.assertEqual(len(page.requests), count, "nothing is fetched after quit")
        self.assertEqual(page.errors, [])

    def test_03_two_quick_start_clicks_give_one_machine(self):
        page = self.open_player(self.page())
        page.evaluate("(() => { const b = document.getElementById('v86-start'); b.click(); b.click(); b.click(); })()")
        self.assertEqual(self.wait_state(page, "kjører", "feil"), "kjører")
        page.wait_for_timeout(500)
        self.assertEqual(page.evaluate("window.__bootdiskV86Started"), 1)
        self.assertEqual(page.evaluate("document.documentElement.dataset.v86Instances"), "1")
        self.assertEqual(len([u for u in page.requests if u.endswith("/v86.wasm")]), 1)
        self.assertEqual(len(page.workers), 1, "one emulator, one timing worker")

    def test_04_quit_during_download_stays_quit_when_the_late_response_arrives(self):
        page = self.page()
        held = []
        page.route("**/lab/v86/runtime/v86.wasm", lambda route: held.append(route))
        self.open_player(page)
        page.click("#v86-start")
        self.wait_state(page, "laster")
        for _ in range(50):
            if held:
                break
            page.wait_for_timeout(100)
        self.assertEqual(len(held), 1)
        page.click("#v86-quit")
        self.assertEqual(self.wait_state(page, "avsluttet"), "avsluttet")
        try:
            held[0].continue_()  # det sene svaret kommer etter Avslutt
        except Exception:
            pass  # Chromium kan allerede ha avbrutt forespørselen; det er også riktig
        page.wait_for_timeout(2000)
        self.assertEqual(self.state(page), "avsluttet")
        self.assertIsNone(page.evaluate("window.__bootdiskV86Started || null"))
        self.assertEqual(page.evaluate("document.documentElement.dataset.v86Instances"), "0")
        self.assertEqual(page.workers, [])

    GATE_DESTROY = """(() => {
      // Deterministisk forsinkelse: hver destroy venter til testen slipper den.
      const original = window.V86.prototype.destroy;
      window.__releaseDestroy = null;
      const gate = new Promise(release => { window.__releaseDestroy = release; });
      window.V86.prototype.destroy = async function () { await gate; return original.call(this); };
    })()"""

    def test_04b_quit_during_a_slow_restart_stays_quit(self):
        """Birks P2 (ee63ef1): Avslutt mens omstarten venter på teardown skal ikke gi en foreldet boot."""
        page = self.open_player(self.page())
        self.start(page)
        page.evaluate(self.GATE_DESTROY)
        page.click("#v86-restart")
        page.click("#v86-quit")
        self.assertEqual(self.wait_state(page, "avsluttet"), "avsluttet")
        page.evaluate("window.__releaseDestroy()")
        page.wait_for_timeout(1500)
        self.assertEqual(self.state(page), "avsluttet")
        self.assertEqual(page.evaluate("window.__bootdiskV86Started"), 1, "no stale boot after quit")
        self.assertEqual(page.evaluate("document.documentElement.dataset.v86Instances"), "0")
        self.assertTrue(page.is_visible("#v86-start"), "Start is offered again")
        self.assertEqual(page.workers, [])
        self.assertEqual(page.errors, [])

    def test_04c_restart_quit_and_new_start_survive_the_old_teardown(self):
        page = self.open_player(self.page())
        self.start(page)
        page.evaluate(self.GATE_DESTROY)
        page.click("#v86-restart")
        page.click("#v86-quit")
        self.wait_state(page, "avsluttet")
        self.start(page)  # ny økt mens den gamle nedrivingen fortsatt henger
        page.keyboard.type("ny")
        page.evaluate("window.__releaseDestroy()")
        page.wait_for_timeout(1500)
        self.assertEqual(self.state(page), "kjører", "the old restart does not overwrite the new session")
        self.assertEqual(page.evaluate("window.__bootdiskV86Started"), 2)
        self.assertEqual(page.evaluate("document.documentElement.dataset.v86Instances"), "1")
        self.assertIn(READY, self.screen(page), "the old teardown does not clear the new screen")
        self.assertIn("ny", self.screen(page))
        self.assertEqual(len(page.workers), 1)
        self.assertEqual(page.errors, [])

    # ---- 3. Nettverk: bare egne filer, ingen relé, ingen bakgrunnsemulering ------------------

    def test_05_only_own_static_files_no_relay_and_nothing_after_navigation(self):
        Handler.seen.clear()
        page = self.page()
        page.goto(self.base + "lab/provepost.html")
        page.click("text=Prøv i nettleseren")
        self.wait_state(page, "klar")
        self.start(page)
        page.keyboard.type("nett")
        page.wait_for_timeout(3000)
        origin = urlparse(self.base).netloc
        outside = [u for u in page.requests if urlparse(u).netloc != origin and not u.startswith(("data:", "blob:"))]
        self.assertEqual(outside, [], "no external runtime, CDN or relay")
        self.assertEqual(page.sockets, [], "no WebSocket (no relay, Wisp or modem)")
        self.assertNotIn("Range", json.dumps(Handler.seen))
        paths = {urlparse(u).path for u in page.requests if not u.startswith(("data:", "blob:"))}
        allowed = PILOT_PATHS | {"/lab/provepost.html", "/lab/v86.html", "/lab/v86.css", "/lab/v86-core.js",
                                 "/lab/v86-player.js", "/lab/v86/profiles.json", "/styles.css", "/accessibility.css",
                                 "/publication.css", "/catalog.css", "/cd-uttrykk.css", "/favicon.ico"}
        self.assertLessEqual(paths, allowed, paths - allowed)
        # Upstream lager alltid et ne2k-kort i maskinen, men uten nettverksadapter (ingen relay_url i
        # spilleren) kommer ingen pakker ut: kontrollert over som null WebSocket og null eksterne kall.
        # Navigasjon bort stopper alt.
        page.click("#v86-back")
        page.wait_for_url("**/lab/provepost.html")
        page.wait_for_timeout(500)
        self.assertEqual(page.workers, [])
        self.assertLess(self.task_seconds(page, 2), 0.2)
        REPORT["requests_first_start"] = sorted(paths)

    # ---- 4. Ærlige feil, og katalogen lever videre ----------------------------------------------

    def test_06_missing_or_wrong_files_give_honest_errors_and_retry_works(self):
        cases = [
            ("**/lab/v86/runtime/v86.wasm", lambda r: r.fulfill(status=404, body="nei"), "Mangler v86.wasm (HTTP 404)"),
            ("**/lab/v86/runtime/seabios.bin", lambda r: r.fulfill(status=404, body="nei"), "Mangler seabios.bin"),
            ("**/lab/v86/demo/bootdemo.img", lambda r: r.fulfill(status=200, body=b"\0" * 32768), "bootdemo.img stemmer ikke med forventet kontrollsum"),
            ("**/lab/v86/runtime/vgabios.bin", lambda r: r.fulfill(status=200, body=b"\0" * 100), "vgabios.bin har feil størrelse"),
            ("**/lab/v86/runtime/libv86.js", lambda r: r.fulfill(status=200, body="window.V86 = function(){};", content_type="text/javascript"),
             "libv86.js mangler eller stemmer ikke med forventet kontrollsum"),
        ]
        for pattern, handler, message in cases:
            with self.subTest(pattern):
                page = self.page()
                page.route(pattern, handler)
                self.open_player(page)
                page.click("#v86-start")
                self.assertEqual(self.wait_state(page, "feil", "kjører"), "feil")
                self.assertIn(message, page.text_content("#v86-detail"))
                self.assertEqual(page.evaluate("document.documentElement.dataset.v86Instances"), "0")
                self.assertIsNone(page.evaluate("window.__bootdiskV86Started || null"))
                self.assertEqual(page.text_content("#v86-start"), "Prøv igjen")
                if "bootdemo" in pattern:
                    self.shot(page, "05-feil-kontrollsum.png")
                page.unroute(pattern)
                page.click("#v86-start")
                self.assertEqual(self.wait_state(page, "kjører", "feil"), "kjører", "retry without reloading the page")
                page.click("#v86-quit")
                self.wait_state(page, "avsluttet")
                # Katalogen virker fortsatt: søket i toppen går til arkivet.
                page.fill("#site-search-q", "Prøvepost")
                page.press("#site-search-q", "Enter")
                page.wait_for_url("**/archive.html?q=*")
                page.wait_for_selector(".archive-card")

    def test_07_unknown_invalid_or_tampered_profiles_start_nothing(self):
        for query, message in (("", "Ingen startprofil er valgt"), ("?profil=finnes-ikke", "Ukjent startprofil"),
                               ("?profil=../../etc/passwd", "ugyldig startprofil"),
                               ("?profil=https://copy.sh/v86/images/windows98.img", "ugyldig startprofil"),
                               ("?hda=https://evil.example/x.img", "Ingen startprofil er valgt")):
            with self.subTest(query):
                page = self.page()
                self.open_player(page, query)
                self.assertEqual(self.state(page), "ugyldig-profil")
                self.assertIn(message, page.text_content("#v86-profile-error"))
                self.assertTrue(page.is_hidden("#v86-player"))
                page.wait_for_timeout(300)
                self.assertEqual(self.runtime_requests(page), [])
        tampered = json.loads(json.dumps(PROFILES))
        tampered["runtime"]["wasm"]["path"] = "https://copy.sh/v86/build/v86.wasm"
        page = self.page()
        page.route("**/lab/v86/profiles.json", lambda r: r.fulfill(status=200, body=json.dumps(tampered), content_type="application/json"))
        self.open_player(page)
        self.assertEqual(self.state(page), "ugyldig-profil")
        self.assertIn("runtime.wasm: ugyldig sti", page.text_content("#v86-profile-error"))
        self.assertFalse(any("copy.sh" in u for u in page.requests))

    # ---- 5. Arkivet, ekte post uten profil, prøvepost → spiller → tilbake ---------------------

    def test_08_archive_and_real_entry_without_profile_have_no_button(self):
        page = self.page()
        page.goto(self.base + "archive.html?q=Pr%C3%B8vepost%201")
        page.wait_for_selector(".archive-card")
        page.click(".archive-card >> nth=0")
        page.wait_for_url("**/index.html?entry=*")
        page.wait_for_selector("html[data-v86-entry-profile]", state="attached")
        self.assertEqual(page.evaluate("document.documentElement.dataset.v86EntryProfile"), "ingen")
        self.assertEqual(page.locator(".v86-launch").count(), 0, "no dead or misleading button")
        self.assertEqual(self.runtime_requests(page), [])
        self.shot(page, "06-ekte-post-uten-profil.png")
        page.go_back()
        page.wait_for_selector(".archive-card")
        self.assertEqual(page.input_value("#archive-search"), "Prøvepost 1", "back keeps the search")

    def test_09_entry_with_explicit_profile_gets_the_button(self):
        """Mekanismen for senere: en tenkt, verifisert profil (bare i testen) gir knappen."""
        registry = json.loads(json.dumps(PROFILES))
        real = json.loads(json.dumps(registry["profiles"][0]))
        real.update({"id": "tenkt-ekte-post", "type": "ekte_kildepost", "rights": "Bare i test", "verified": True})
        real["binding"] = {"kind": "kildepost", "entry_id": self.entry, "manifest": "tenkt", "artifact": None}
        registry["profiles"].append(real)
        page = self.page()
        page.route("**/lab/v86/profiles.json", lambda r: r.fulfill(status=200, body=json.dumps(registry), content_type="application/json"))
        page.goto(self.base + f"index.html?entry={self.entry}")
        page.wait_for_selector(".v86-launch-button")
        self.assertEqual(page.get_attribute(".v86-launch-button", "href"), "lab/v86.html?profil=tenkt-ekte-post")
        self.assertEqual(self.runtime_requests(page), [])

    def test_10_sample_entry_to_player_and_back_keeps_the_page(self):
        page = self.page()
        page.goto(self.base + "lab/provepost.html")
        page.click("text=Prøv i nettleseren")
        self.wait_state(page, "klar")
        self.start(page)
        page.click("#v86-back")
        page.wait_for_url("**/lab/provepost.html")
        self.assertIn("PRØVEDATA", page.text_content(".v86-sample-banner"))
        self.assertEqual(page.text_content("h1"), "Bootdisk bootdemo")
        page.go_forward()
        self.wait_state(page, "klar", "avsluttet")
        self.assertEqual(page.evaluate("document.documentElement.dataset.v86Instances || '0'"), "0")

    # ---- 6. Tastaturfokus, Esc, smale skjermer, skjermlesere ------------------------------------

    def test_11_keys_reach_the_guest_only_while_it_has_focus(self):
        page = self.open_player(self.page())
        self.start(page)
        page.keyboard.type("ab")
        page.wait_for_timeout(300)
        self.assertEqual(self.field(page, "Tastetrykk:"), 2)
        self.assertTrue(page.evaluate("document.body.classList.contains('v86-keyboard-active')"))
        page.keyboard.press("Escape")
        self.assertEqual(page.evaluate("document.activeElement.id"), "v86-pause", "Esc releases the keyboard")
        self.assertFalse(page.evaluate("document.body.classList.contains('v86-keyboard-active')"))
        page.keyboard.type("cd")
        page.wait_for_timeout(300)
        self.assertEqual(self.field(page, "Tastetrykk:"), 2, "Esc itself and later keys did not reach the guest")
        page.fill("#site-search-q", "")
        page.click("#site-search-q")
        page.keyboard.type("winamp")
        self.assertEqual(page.input_value("#site-search-q"), "winamp")
        self.assertEqual(self.field(page, "Tastetrykk:"), 2)
        # Tab-navigasjon utenfor spilleren virker; Tab inn på skjermen gir tastaturet til gjesten.
        page.focus("#v86-quit")
        page.keyboard.press("Tab")
        self.assertEqual(page.evaluate("document.activeElement.id"), "v86-skjerm")
        page.keyboard.type("e")
        page.wait_for_timeout(300)
        self.assertEqual(self.field(page, "Tastetrykk:"), 3)
        # Skjermlesere: status og knapper, men ikke VM-teksten.
        self.assertEqual(page.get_attribute("#v86-status", "role"), "status")
        self.assertEqual(page.get_attribute(".v86-text", "aria-hidden"), "true")
        self.assertIsNone(page.get_attribute("#v86-skjerm", "aria-live"))

    def test_12_narrow_screens_do_not_scroll_sideways(self):
        for width in (320, 375):
            with self.subTest(width):
                page = self.page(width=width, height=740)
                page.goto(self.base + "lab/provepost.html")
                self.assertLessEqual(page.evaluate("document.documentElement.scrollWidth"), width)
                self.shot(page, f"07-provepost-{width}.png")
                page.click("text=Prøv i nettleseren")
                self.wait_state(page, "klar")
                self.start(page)
                page.wait_for_timeout(500)
                self.assertLessEqual(page.evaluate("document.documentElement.scrollWidth"), width)
                box = page.locator("#v86-skjerm").bounding_box()
                self.assertLessEqual(box["x"] + box["width"], width)
                self.assertGreater(box["height"], 60, "screen is scaled down, not hidden")
                self.assertTrue(page.is_visible(".v86-mobile"))
                self.shot(page, f"08-spiller-{width}.png")

    # ---- 8. Kald og varm oppstart -------------------------------------------------------------

    def test_13_cold_and_warm_start_measurements(self):
        context = self.browser.new_context(viewport={"width": 1280, "height": 900})
        page = self.page(context=context)
        self.open_player(page)
        t0 = time.monotonic()
        self.start(page)
        cold_ms = round((time.monotonic() - t0) * 1000)
        cold = json.loads(page.evaluate("document.documentElement.dataset.v86Measure"))
        page.click("#v86-quit")
        self.wait_state(page, "avsluttet")
        page.reload()
        self.wait_state(page, "klar")
        t0 = time.monotonic()
        self.start(page)
        warm_ms = round((time.monotonic() - t0) * 1000)
        warm = json.loads(page.evaluate("document.documentElement.dataset.v86Measure"))
        REPORT["startup"] = {"cold_click_to_ready_ms": cold_ms, "cold_page_measure": cold,
                             "warm_click_to_ready_ms": warm_ms, "warm_page_measure": warm,
                             "memory_mib": PROFILES["profiles"][0]["machine"]["memory_mib"]}
        self.assertEqual(cold["bytes"], sum(p["size"] for p in PROFILES["runtime"].values()) + 32768)
        self.assertLess(cold_ms, 30000)


if __name__ == "__main__":
    unittest.main()
