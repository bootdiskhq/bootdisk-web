"""Akseptanse for Boxedwine-piloten: ekte Boxedwine, ekte Wine og ekte Winamp i Chromium.

Krever et ferdig pilotbygg (scripts/build-boxedwine-pilot.py) og hoppes ellers over:

    BOOTDISK_BOXEDWINE_PILOT=dist/boxedwine-pilot python -m unittest tests.test_boxedwine_pilot_browser -v

Lyden måles på det Boxedwine faktisk sender til nettleserens lydutgang. Ingen har lyttet;
manuell lytting står i docs/boxedwine-winamp/validering.md. BOOTDISK_BOXEDWINE_BILDER=mappe
lagrer skjermbilder underveis.
"""
import contextlib
import importlib.util
import json
import os
import threading
import time
import unittest
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path

try:
    from playwright.sync_api import sync_playwright
except ImportError:  # pragma: no cover - environment dependent
    sync_playwright = None

ROOT = Path(__file__).resolve().parents[1]
PILOT = os.environ.get("BOOTDISK_BOXEDWINE_PILOT")
PICTURES = os.environ.get("BOOTDISK_BOXEDWINE_BILDER")
ENTRY = "kcd-16-2001--K38"
FILES = "**/lab/boxedwine/kjorefiler/"
# Punkter i gjestens 512 x 400 bilde (vinduene er plassert av Winamp.ini i programpakken).
PLAY, PAUSE, STOP = (167, 122), (190, 122), (213, 122)
VOLUME_LOW, VOLUME_HIGH = (227, 89), (291, 89)
POSITION = (300, 103)
CLOCK = (164, 50, 60, 18)  # x, y, bredde, høyde

# Tar opp alt som går til lydutgangen i kjørerammen, i en egen lydtråd.
RECORD = """(()=>{const A=window.AudioContext;if(!A)return;window.__lyd=[];window.AudioContext=class extends A{
constructor(o){super(o);const g=this.createGain();g.connect(super.destination);this.__ut=g;
const u=URL.createObjectURL(new Blob([`registerProcessor('opptak',class extends AudioWorkletProcessor{process(i){const c=i[0][0];this.port.postMessage(c?c.slice():new Float32Array(128));return true}})`],{type:'text/javascript'}));
this.audioWorklet.addModule(u).then(()=>{const n=new AudioWorkletNode(this,'opptak');window.__rate=this.sampleRate;n.port.onmessage=e=>{if(window.__opptak)__lyd.push(e.data)};g.connect(n)})}
get destination(){return this.__ut||super.destination}}})()"""
# RMS i vinduer på 5 ms. Et hull er minst 10 ms stillhet mellom to lydpartier.
ANALYSE = """()=>{window.__opptak=false;if(!window.__rate)return{sekunder:0,topp:0,rms:0,forsteLydMs:null,lydMs:0,hull:[]};const d=new Float32Array(__lyd.length*128);__lyd.forEach((v,i)=>d.set(v,i*128));__lyd=[];
const w=Math.round(__rate/200),q=[];for(let i=0;i+w<=d.length;i+=w){let s=0;for(let j=0;j<w;j++)s+=d[i+j]**2;q.push(Math.sqrt(s/w))}
const on=q.findIndex(v=>v>.01);let off=q.length-1;while(off>on&&q[off]<=.01)off--;const gaps=[];let run=0;
for(let i=on;i<=off;i++){if(q[i]<.002)run++;else{if(run>1)gaps.push({vedMs:(i-run-on)*5,ms:run*5});run=0}}
const loud=q.filter(v=>v>.01);return{sekunder:d.length/__rate,topp:d.reduce((a,b)=>Math.max(a,Math.abs(b)),0),rms:loud.length?loud.reduce((a,b)=>a+b,0)/loud.length:0,forsteLydMs:on<0?null:on*5,lydMs:on<0?0:(off-on+1)*5,hull:gaps}}"""


def load_server():
    spec = importlib.util.spec_from_file_location("pilot_server", ROOT / "scripts/serve-boxedwine-pilot.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.Handler


@unittest.skipUnless(PILOT and sync_playwright, "krever BOOTDISK_BOXEDWINE_PILOT og Playwright")
class PilotCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        directory = Path(PILOT).resolve()
        if not (directory / "boxedwine-pilot-manifest.json").is_file():
            raise AssertionError(f"ikke et pilotbygg: {directory}")
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), partial(load_server(), directory=str(directory)))
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.base = f"http://localhost:{cls.server.server_port}/"
        cls.playwright = sync_playwright().start()
        # Vanlige autoplay-regler: lyden må virke på brukerens eget klikk.
        cls.browser = cls.playwright.chromium.launch(args=["--autoplay-policy=document-user-activation-required"])

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.playwright.stop()
        cls.server.shutdown()
        cls.server.server_close()

    def open(self, entry=ENTRY, record=False, **options):
        context = self.browser.new_context(**{"viewport": {"width": 1280, "height": 900}, **options})
        self.addCleanup(context.close)
        page = context.new_page()
        page.requests, page.problems = [], []
        page.on("request", lambda request: page.requests.append(request.url))
        page.on("websocket", lambda socket: page.requests.append(socket.url))
        page.on("pageerror", lambda error: page.problems.append(str(error)))
        if record:
            page.add_init_script(RECORD)
        page.goto(f"{self.base}index.html?entry={entry}")
        page.wait_for_selector("html[data-boxedwine-profil]")
        return page

    def state(self, page, *names, timeout=110):
        page.wait_for_selector(",".join(f'html[data-boxedwine-state="{name}"]' for name in names), timeout=timeout * 1000)
        return page.locator("html").get_attribute("data-boxedwine-state")

    def running(self, page):
        page.click("#boxedwine-start")
        self.assertEqual(self.state(page, "kjører", "feil"), "kjører", page.inner_text(".boxedwine-detail"))
        page.wait_for_timeout(1000)

    def instances(self, page):
        self.assertEqual(page.locator("html").get_attribute("data-boxedwine-instances"), str(page.locator("iframe").count()))
        self.assertEqual(len(page.frames) - 1, page.locator("iframe").count())
        return page.locator("iframe").count()

    def runner(self, page):
        return next(frame for frame in page.frames if frame.url.endswith("kjorer.html"))

    def point(self, page, guest):
        box = page.locator(".boxedwine-frame").bounding_box()
        return box["x"] + guest[0] * box["width"] / 512, box["y"] + guest[1] * box["height"] / 400

    def guest_click(self, page, guest):
        page.mouse.move(*self.point(page, guest))
        page.wait_for_timeout(150)
        page.mouse.down()
        page.wait_for_timeout(120)
        page.mouse.up()

    def guest_drag(self, page, start, end):
        page.mouse.move(*self.point(page, start))
        page.wait_for_timeout(150)
        page.mouse.down()
        for step in range(1, 9):
            page.mouse.move(*self.point(page, tuple(a + (b - a) * step / 8 for a, b in zip(start, end))))
            page.wait_for_timeout(60)
        page.mouse.up()
        page.wait_for_timeout(300)

    def pixels(self, page, area=CLOCK):
        return self.runner(page).evaluate(
            "a=>{const d=document.getElementById('boxedwine-webgl-canvas-0').getContext('2d').getImageData(...a).data;let h=0;for(const v of d)h=(h*31+v)|0;return h}", list(area))

    def clock_moves(self, page, wait=2300):
        before = self.pixels(page)
        page.wait_for_timeout(wait)
        return self.pixels(page) != before

    def listen(self, page, ms, action=None):
        runner = self.runner(page)
        runner.evaluate("()=>{window.__lyd=[];window.__opptak=true}")
        if action:
            action()
        page.wait_for_timeout(ms)
        return runner.evaluate(ANALYSE)

    def picture(self, page, name):
        if PICTURES:
            page.screenshot(path=str(Path(PICTURES) / f"{name}.png"))


class PlaybackTests(PilotCase):
    def test_1_nothing_is_fetched_before_start_and_the_right_program_opens(self):
        page = self.open(record=True)
        page.wait_for_load_state("networkidle")
        lab = sorted({url.split("/lab/")[1].split("?")[0] for url in page.requests if "/lab/" in url})
        self.assertEqual(lab, ["boxedwine-core.js", "boxedwine-spiller.js", "boxedwine.css", "boxedwine/profiles.json"])
        self.assertEqual(self.instances(page), 0)
        self.assertEqual(page.inner_text("#boxedwine-start"), "Start Winamp")
        self.assertIn("Forsøk", page.inner_text("#boxedwine-heading"))
        self.picture(page, "1-for-start")
        before = len(page.requests)
        self.running(page)
        self.assertEqual(self.instances(page), 1)
        registry = json.loads((Path(PILOT) / "lab/boxedwine/profiles.json").read_text(encoding="utf-8"))
        wanted = {res["path"].rsplit("/", 1)[1] for res in [*registry["engine"]["files"].values(), registry["wine"], registry["profiles"][0]["package"]]}
        after = page.requests[before:]
        self.assertEqual({url.rsplit("/", 1)[1] for url in after if "/kjorefiler/" in url}, wanted)
        self.assertEqual(sum("/kjorefiler/" in url for url in after), 4)
        # Ingen lyd før brukeren selv trykker spill i Winamp.
        self.assertEqual(self.listen(page, 1500)["topp"], 0)

    def test_2_play_pause_stop_volume_and_position_with_real_sound(self):
        page = self.open(record=True)
        self.running(page)
        heard = self.listen(page, 8000, lambda: self.guest_click(page, PLAY))
        print("\nAvspilling 8 s:", json.dumps(heard), flush=True)
        self.assertGreater(heard["topp"], 0.1)
        self.assertGreater(heard["lydMs"], 6000)
        self.assertLess(sum(gap["ms"] for gap in heard["hull"]), 400, heard["hull"])
        self.assertTrue(self.clock_moves(page))
        self.picture(page, "2-winamp-spiller")
        self.guest_click(page, PAUSE)
        page.wait_for_timeout(900)
        self.assertLess(self.listen(page, 1500)["topp"], 0.01, "pause skal være stille")
        self.guest_click(page, PAUSE)
        page.wait_for_timeout(400)
        loud = self.listen(page, 1500)
        self.assertGreater(loud["topp"], 0.05, "fortsetter etter pause")
        self.guest_click(page, STOP)
        page.wait_for_timeout(700)
        self.assertLess(self.listen(page, 1200)["topp"], 0.01, "stopp skal være stille")
        # Samme parti av testlyden på lavt og høyt volum.
        self.guest_drag(page, (271, 89), VOLUME_LOW)
        low = self.listen(page, 2500, lambda: self.guest_click(page, PLAY))
        self.guest_drag(page, VOLUME_LOW, VOLUME_HIGH)
        self.guest_click(page, STOP)
        page.wait_for_timeout(700)
        high = self.listen(page, 2500, lambda: self.guest_click(page, PLAY))
        print("Volum lavt/høyt:", round(low["topp"], 4), round(high["topp"], 4), flush=True)
        self.assertGreater(high["topp"], max(0.05, low["topp"] * 5))
        before = self.pixels(page, (134, 98, 248, 10))
        self.guest_click(page, POSITION)
        page.wait_for_timeout(500)
        self.assertNotEqual(self.pixels(page, (134, 98, 248, 10)), before, "posisjonen flytter seg")
        self.assertEqual(page.problems, [])

    def test_3_only_local_traffic_during_a_whole_session(self):
        page = self.open()
        self.running(page)
        self.guest_click(page, PLAY)
        page.wait_for_timeout(3000)
        page.click("#boxedwine-omstart")
        self.state(page, "starter")
        self.state(page, "kjører")
        page.click("#boxedwine-avslutt")
        self.state(page, "avsluttet")
        foreign = [url for url in page.requests if not url.startswith((self.base, "data:", "blob:"))]
        self.assertEqual(foreign, [])


class LifecycleTests(PilotCase):
    def test_restart_quit_and_start_again(self):
        page = self.open(record=True)
        self.running(page)
        self.guest_drag(page, (271, 89), VOLUME_LOW)
        changed = self.pixels(page, (225, 80, 70, 16))
        page.click("#boxedwine-omstart")
        self.state(page, "starter")
        self.state(page, "kjører")
        page.wait_for_timeout(1000)
        self.assertEqual(self.instances(page), 1)
        self.assertNotEqual(self.pixels(page, (225, 80, 70, 16)), changed, "omstart gir uendret grunnoppsett")
        self.assertGreater(self.listen(page, 2500, lambda: self.guest_click(page, PLAY))["topp"], 0.05)
        page.click("#boxedwine-avslutt")
        self.state(page, "avsluttet")
        self.assertEqual(self.instances(page), 0)
        self.assertEqual(page.evaluate("document.activeElement.id"), "boxedwine-start")
        session = page.context.new_cdp_session(page)
        session.send("Performance.enable")
        busy = lambda: next(m["value"] for m in session.send("Performance.getMetrics")["metrics"] if m["name"] == "TaskDuration")
        page.wait_for_timeout(500)
        before = busy()
        page.wait_for_timeout(2000)
        self.assertLess(busy() - before, 0.2, "ingen CPU-bruk etter Avslutt")
        self.running(page)
        self.assertEqual(self.instances(page), 1)
        self.assertEqual(page.evaluate("Object.keys(localStorage).concat(Object.keys(sessionStorage)).filter(k=>/wine|winamp/i.test(k))"), [])
        self.assertEqual(page.evaluate("indexedDB.databases().then(d=>d.length)"), 0)

    def test_double_click_gives_one_machine(self):
        page = self.open()
        page.dblclick("#boxedwine-start")
        self.state(page, "kjører")
        self.assertEqual(page.locator("html").get_attribute("data-boxedwine-startet"), "1")
        self.assertEqual(self.instances(page), 1)

    def test_start_quit_start_with_delayed_download(self):
        page = self.open()
        held = []
        page.route(FILES + "*.wasm", lambda route: held.append(route))
        page.click("#boxedwine-start")
        self.state(page, "laster")
        page.wait_for_timeout(600)
        self.assertEqual(page.inner_text("#boxedwine-avslutt"), "Avbryt")
        page.click("#boxedwine-avslutt")
        self.state(page, "avsluttet")
        page.unroute(FILES + "*.wasm")
        page.click("#boxedwine-start")
        for route in held:
            with contextlib.suppress(Exception):
                route.continue_()
        self.state(page, "kjører")
        self.assertEqual(page.locator("html").get_attribute("data-boxedwine-startet"), "1")
        self.assertEqual(self.instances(page), 1)
        page.click("#boxedwine-avslutt")
        self.state(page, "avsluttet")
        self.assertEqual(self.instances(page), 0)

    def test_quit_right_after_restart_and_while_starting(self):
        page = self.open()
        self.running(page)
        page.evaluate("()=>{document.getElementById('boxedwine-omstart').click();document.getElementById('boxedwine-avslutt').click()}")
        page.wait_for_timeout(500)
        self.assertEqual((self.state(page, "avsluttet", "starter", "kjører"), self.instances(page)), ("avsluttet", 0))
        page.click("#boxedwine-start")
        self.state(page, "starter")
        page.wait_for_timeout(1500)
        page.click("#boxedwine-avslutt")
        page.wait_for_timeout(9000)  # lenger enn en hel oppstart
        self.assertEqual((self.state(page, "avsluttet", "starter", "kjører"), self.instances(page)), ("avsluttet", 0))

    def test_closing_winamp_inside_the_guest_stops_the_machine(self):
        page = self.open()
        self.running(page)
        self.guest_click(page, (387, 34))
        self.state(page, "lukket", timeout=20)
        self.assertEqual(self.instances(page), 0)
        self.assertIn("Start Winamp igjen", page.inner_text("#boxedwine-start"))

    def test_navigation_and_back_keep_the_right_entry_without_a_machine(self):
        page = self.open(record=True)
        self.running(page)
        self.guest_click(page, PLAY)
        page.click(".cd-sidemenu a:has-text('WinZip 8.0')")
        page.wait_for_selector('html[data-boxedwine-profil="ingen"]')
        self.assertEqual((page.locator("iframe").count(), page.locator("#boxedwine").count()), (0, 0))
        page.go_back()
        page.wait_for_selector("#boxedwine-start:visible")
        self.assertIn(f"entry={ENTRY}", page.url)
        self.assertIn("WinAmp 2.77", page.inner_text(".entry-head h2, .entry-head h1"))
        self.assertEqual(self.instances(page), 0)


class FailureTests(PilotCase):
    def failed(self, page, words, timeout=110):
        page.click("#boxedwine-start")
        self.assertEqual(self.state(page, "feil", "kjører", timeout=timeout), "feil")
        self.assertIn(words, page.inner_text(".boxedwine-detail"))
        self.assertEqual(page.inner_text("#boxedwine-start"), "Prøv igjen")
        self.assertEqual(self.instances(page), 0)

    def change_profiles(self, page, change):
        def answer(route):
            data = json.loads((Path(PILOT) / "lab/boxedwine/profiles.json").read_text(encoding="utf-8"))
            change(data)
            route.fulfill(json=data)
        page.route("**/lab/boxedwine/profiles.json", answer)
        page.reload()
        page.wait_for_selector("html[data-boxedwine-profil]")

    def test_missing_and_wrong_files(self):
        page = self.open()
        source = Path(PILOT) / "lab/boxedwine/kjorefiler"
        for pattern, what in (("*.js", "motoren"), ("*.wasm", "WebAssembly"), ("winamp*.zip", "programpakken"), ("TinyCore*.zip", "Wine-filsystemet")):
            data = next(source.glob(pattern)).read_bytes()
            small = len(data) < 10_000_000
            wrong = {"mangler": (dict(status=404, body="nei"), "Fant ikke"), "feil størrelse": (dict(body=data[:1000]), "Feil størrelse")}
            if small:
                wrong["feil innhold"] = (dict(body=data[:-1] + bytes([data[-1] ^ 1])), "Kontrollsummen")
            for name, (answer, words) in wrong.items():
                with self.subTest(pattern, fault=name):
                    page.route(FILES + pattern, lambda route, _, answer=answer: route.fulfill(**answer))
                    self.failed(page, words)
                    self.assertIn(what, page.inner_text(".boxedwine-detail"))
                    page.unroute(FILES + pattern)
        self.picture(page, "4-feil")
        # Ny start etter feil virker.
        self.running(page)
        self.assertEqual(self.instances(page), 1)

    def test_network_failure_and_stalled_download(self):
        page = self.open()
        page.route(FILES + "*.wasm", lambda route: route.abort())
        self.failed(page, "Fikk ikke hentet")
        page.unroute(FILES + "*.wasm")
        self.change_profiles(page, lambda data: data["profiles"][0]["run"].update(stall_timeout_seconds=1))
        page.route(FILES + "*.wasm", lambda route: None)
        self.failed(page, "stoppet opp", timeout=20)

    def test_unknown_profile_or_other_manifest_gives_no_button(self):
        for name, change in {
            "annet manifest": lambda data: data["profiles"][0]["binding"].update(source_manifest="sha256:" + "0" * 64),
            "fremmed adresse": lambda data: data["wine"].update(path="https://example.org/wine.zip"),
            "ukjent skjema": lambda data: data.update(schema="x"),
        }.items():
            with self.subTest(name):
                page = self.open()
                self.change_profiles(page, change)
                self.assertEqual(page.locator("html").get_attribute("data-boxedwine-profil"), "ingen")
                self.assertEqual(page.locator("#boxedwine-start").count(), 0)
        page = self.open(entry=ENTRY + "&profil=annet&exe=https://example.org/a.exe&image=x.img&proxy=ws://example.org")
        self.assertEqual(page.locator("html").get_attribute("data-boxedwine-profil"), "winamp-277-kcd-16-2001")
        self.assertFalse([url for url in page.requests if url.startswith("https://example.org") or "a.exe" in url.split("?")[0]])

    def test_start_timeout_and_missing_program_in_the_guest(self):
        page = self.open()
        self.change_profiles(page, lambda data: data["profiles"][0]["run"].update(start_timeout_seconds=1))
        self.failed(page, "kom ikke opp innen 1 sekunder")
        page = self.open()
        self.change_profiles(page, lambda data: data["profiles"][0]["run"].update(exe="C:\\Finnes\\ikke.exe", start_timeout_seconds=25))
        self.failed(page, "Winamp", timeout=60)

    def test_crashing_engine(self):
        import hashlib
        body = b"throw new Error('prove');"
        page = self.open()
        self.change_profiles(page, lambda data: data["engine"]["files"]["js"].update(size=len(body), sha256=hashlib.sha256(body).hexdigest()))
        page.route(FILES + "*.js", lambda route: route.fulfill(body=body, content_type="text/javascript"))
        self.failed(page, "Emulatoren stoppet")


class SiteAndLayoutTests(PilotCase):
    def test_rest_of_the_site_is_unchanged(self):
        site = self.open(entry="kcd-16-2001--K39")
        self.assertEqual(site.locator("#boxedwine").count(), 0)
        self.assertEqual(site.locator("html").get_attribute("data-boxedwine-profil"), "ingen")
        page = self.open()
        self.assertEqual(page.evaluate("[...document.images].filter(i=>i.complete&&!i.naturalWidth&&i.getClientRects().length).length"), 0)
        for text in ("Les WinAmp 2.77 (PDF)", "Last ned originalfil"):
            href = page.locator(f"a:has-text('{text}')").first.evaluate("a=>a.href")
            self.assertEqual(page.request.get(href).status, 200, text)
        page.click("summary:has-text('Les tekstfilen fra CD-en')")
        page.goto(self.base + "archive.html?q=winamp")
        page.wait_for_selector("a[href*='K38'],a[href*='k38']")
        self.assertFalse([url for url in page.requests[-40:] if "/kjorefiler/" in url])
        page.goto(self.base + "updates.html")
        self.assertNotIn("Boxedwine", page.inner_text("body"))

    def test_enlarge_keeps_the_same_machine_and_focus_works(self):
        page = self.open(record=True)
        self.running(page)
        # Fokus er i Winamp etter start: X er spill og V er stopp i Winamp 2.
        self.assertEqual(page.evaluate("document.activeElement.className"), "boxedwine-frame")
        heard = self.listen(page, 2500, lambda: page.keyboard.press("x", delay=80))
        self.assertGreater(heard["topp"], 0.05, "tastaturet når Winamp")
        page.keyboard.press("Escape")
        page.wait_for_timeout(200)
        self.assertEqual(page.evaluate("document.activeElement.id"), "boxedwine-forstorr")
        self.assertFalse(page.locator(".has-guest-focus").count())
        page.keyboard.press("v", delay=80)
        page.wait_for_timeout(400)
        self.assertGreater(self.listen(page, 1200)["topp"], 0.05, "tastene går ikke til Winamp uten fokus")
        page.keyboard.press("Enter")
        self.assertEqual(page.inner_text("#boxedwine-forstorr"), "Vanlig størrelse")
        self.assertTrue(self.clock_moves(page), "samme avspilling fortsetter i forstørret visning")
        self.assertGreater(page.locator(".boxedwine-frame").bounding_box()["width"], 900)
        self.picture(page, "3-forstorret")
        self.guest_click(page, STOP)  # mus treffer riktig også i forstørret størrelse
        page.wait_for_timeout(700)
        self.assertLess(self.listen(page, 1000)["topp"], 0.01)
        page.keyboard.press("Escape")  # ut av Winamp
        page.keyboard.press("Escape")  # ut av forstørret visning
        page.wait_for_timeout(200)
        self.assertEqual(page.inner_text("#boxedwine-forstorr"), "Forstørr")
        self.assertEqual(page.evaluate("document.querySelectorAll('[inert]').length"), 0)
        self.assertEqual(page.locator("html").get_attribute("data-boxedwine-startet"), "1")
        for wanted in ("boxedwine-omstart", "boxedwine-avslutt"):
            page.keyboard.press("Tab")
            self.assertEqual(page.evaluate("document.activeElement.id"), wanted)

    def test_transition_and_reduced_motion(self):
        for motion, wanted in (("no-preference", "0.2s"), ("reduce", "0s")):
            with self.subTest(motion):
                page = self.open(reduced_motion=motion)
                # Et klikk midt i overgangen når programmet, ikke kortet som tones ut.
                self.assertEqual(page.evaluate("()=>{const b=document.getElementById('boxedwine');b.dataset.state='kjører';const v=getComputedStyle(b.querySelector('.boxedwine-card')).pointerEvents;b.dataset.state='klar';return v}"), "none")
                for part in (".boxedwine-card", ".boxedwine-screen"):
                    self.assertEqual(page.evaluate("s=>getComputedStyle(document.querySelector(s)).transitionDuration", part), wanted)

    def test_narrow_screens(self):
        for width, height in ((320, 568), (375, 667)):
            with self.subTest(width):
                page = self.open(viewport={"width": width, "height": height}, has_touch=True, is_mobile=True)
                fits = lambda: page.evaluate("document.documentElement.scrollWidth<=innerWidth")
                self.assertTrue(fits())
                self.assertTrue(page.locator(".boxedwine-touch").is_visible())
                page.locator("#boxedwine").scroll_into_view_if_needed()
                if width == 375:
                    self.picture(page, "5-mobil-for-start")
                card = page.locator(".boxedwine-card")
                self.assertTrue(card.evaluate("c=>c.scrollHeight<=c.clientHeight+1"), "teksten får plass i rammen")
                self.running(page)
                for enlarged in (False, True):
                    if enlarged:
                        page.click("#boxedwine-forstorr")
                    self.assertTrue(fits())
                    for name in ("forstorr", "omstart", "avslutt"):
                        page.locator(f"#boxedwine-{name}").scroll_into_view_if_needed()
                        box = page.locator(f"#boxedwine-{name}").bounding_box()
                        self.assertTrue(box["x"] >= 0 and box["x"] + box["width"] <= width and box["y"] >= 0 and box["y"] + box["height"] <= height, name)
                        self.assertGreaterEqual(box["height"], 44)
                    if width == 375 and not enlarged:
                        page.locator(".boxedwine-stage").scroll_into_view_if_needed()
                        self.picture(page, "6-mobil-winamp")
                page.click("#boxedwine-avslutt")


if __name__ == "__main__":
    unittest.main()
