"""Checks for the K-CD design trial (cd-uttrykk.css, docs/kcd-design/).

Static rules need no browser. The browser checks drive Chromium against the same
PRØVEDATA package as tests/test_retro_catalog_browser.py (1705 invented entries on 29
invented CDs). They say nothing about the real archive; the real snapshot check is in
docs/kcd-design/validation.md.
"""
import contextlib
import json
import os
import re
import sys
import tempfile
import unittest
from unittest import mock
import runpy
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
import synthetic_catalog  # noqa: E402
from test_publication import serve  # noqa: E402

try:
    from playwright.sync_api import sync_playwright
except ImportError:  # pragma: no cover - environment dependent
    sync_playwright = None

PUBLIC_PAGES = ("index.html", "archive.html", "collection.html", "updates.html", "om-prosjektet.html", "404.html")
LOCAL_TOOLS = ("curate.html", "overview.html", "automation.html")
REACH = 5



class PreviewSafetyTests(unittest.TestCase):
    def test_rejects_checkout_and_data_descendants_before_writing(self):
        preview = runpy.run_path(str(ROOT / "scripts/kcd_design_preview.py"))
        with tempfile.TemporaryDirectory() as temporary:
            area = Path(temporary) / "input"
            for target in (ROOT, ROOT / "docs", ROOT / "scripts", area, area / "data", area.parent):
                with self.subTest(target=target), mock.patch("shutil.rmtree") as remove:
                    with self.assertRaises(ValueError):
                        preview["assemble"](area, target, 1)
                    remove.assert_not_called()

class KcdMarkupTests(unittest.TestCase):
    def test_public_pages_load_kcd_css_last_and_local_tools_never(self):
        for name in PUBLIC_PAGES:
            with self.subTest(name):
                sheets = re.findall(r'<link rel="stylesheet" href="([^"]+)"', (ROOT / name).read_text(encoding="utf-8"))
                self.assertEqual(sheets[-1], "cd-uttrykk.css?v=cduttrykk1")
        for name in LOCAL_TOOLS:
            with self.subTest(name):
                self.assertNotIn("cd-uttrykk.css", (ROOT / name).read_text(encoding="utf-8"))

    def test_kcd_css_is_released_self_contained_and_still(self):
        self.assertIn('"cd-uttrykk.css"', (ROOT / "scripts/build-release.py").read_text(encoding="utf-8"))
        css = (ROOT / "cd-uttrykk.css").read_text(encoding="utf-8")
        self.assertNotRegex(css, r"@import|url\(|@font-face", "no images or fonts fetched, from the CD menus or elsewhere")
        self.assertNotRegex(css, r"@keyframes|animation:|transition:", "nothing blinks or moves")
        self.assertNotIn("cd-meny", css.replace("cd-meny/kcd-18-2013/html/main.css", ""), "the archive look does not depend on preserved menus")

    def test_original_menus_are_not_restyled(self):
        builder = (ROOT / "scripts/cd_menu.py").read_text(encoding="utf-8")
        self.assertNotIn("cd-uttrykk.css", builder)
        self.assertNotIn("catalog.css", builder)

    def test_changed_entry_script_carries_a_new_cache_version(self):
        self.assertIn('src="app.js?v=cduttrykk1"', (ROOT / "index.html").read_text(encoding="utf-8"))


@unittest.skipUnless(sync_playwright, "Playwright is required for the browser checks")
class KcdBrowserTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._stack = contextlib.ExitStack()
        work = Path(cls._stack.enter_context(tempfile.TemporaryDirectory()))
        synthetic_catalog.build(work / "release")
        cls.index = json.loads((work / "release/data/index.json").read_text(encoding="utf-8"))
        cls.base = cls._stack.enter_context(serve(work / "release")).rstrip("/")
        playwright = cls._stack.enter_context(sync_playwright())
        try:
            cls.browser = playwright.chromium.launch(executable_path=os.environ.get("CURATOR_CHROMIUM") or None)
        except Exception as error:  # pragma: no cover - environment dependent
            cls._stack.close()
            raise unittest.SkipTest(f"No Chromium available: {error}")
        cls._stack.callback(cls.browser.close)

    @classmethod
    def tearDownClass(cls):
        cls._stack.close()

    @contextlib.contextmanager
    def page(self, path="/", width=1280, height=900):
        context = self.browser.new_context(viewport={"width": width, "height": height})
        page = context.new_page()
        problems, requests = [], []
        page.on("pageerror", lambda error: problems.append(str(error)))
        page.on("request", lambda request: requests.append(request.url))
        page.goto(self.base + path, wait_until="networkidle")
        page.requests = requests
        try:
            yield page
            self.assertEqual(problems, [], "script errors")
            self.assertEqual([url for url in requests if not url.startswith(self.base)], [], "no external requests")
        finally:
            context.close()

    def rows_of(self, medium_id):
        return [row for row in self.index["entries"] if row["medium_id"] == medium_id]

    def test_cd_sidemenu_shows_neighbours_on_the_same_cd_in_index_order(self):
        medium = self.index["entries"][0]["medium_id"]
        rows = self.rows_of(medium)
        for position in (0, 7, len(rows) - 1):
            entry = rows[position]
            with self.subTest(position=position), self.page(f"/index.html?entry={entry['entry']}") as page:
                menu = page.locator("#cd-sidemenu")
                self.assertTrue(menu.is_visible())
                links = menu.locator("ol a")
                hrefs = links.evaluate_all("links => links.map(a => a.getAttribute('href'))")
                start = max(0, min(position - REACH, len(rows) - (2 * REACH + 1)))
                expected = [f"index.html?entry={row['entry']}" for row in rows[start:start + 2 * REACH + 1]]
                self.assertEqual(hrefs, expected)
                current = menu.locator("a[aria-current=page]")
                self.assertEqual(current.count(), 1)
                self.assertEqual(current.get_attribute("href"), f"index.html?entry={entry['entry']}")
                self.assertEqual(menu.locator("#cd-sidemenu-position").text_content(), f"Post {position + 1} av {len(rows)} på CD-en")
                self.assertEqual(menu.locator("#cd-sidemenu-all").get_attribute("href"), f"archive.html?medium={medium}")
                self.assertEqual(menu.locator("h2 a").text_content(), entry["medium"])
                # Built from the index that was already loaded: one entry file, no neighbours fetched.
                entry_files = [url for url in page.requests if re.search(r"/data/(?!index\.json)[^/]+\.json", url)]
                self.assertEqual(len(entry_files), 1)

    def test_sidemenu_stays_hidden_on_an_unknown_entry_and_on_the_front_page(self):
        with self.page("/index.html?entry=kcd-99-1999--X1") as page:
            self.assertFalse(page.locator("#cd-sidemenu").is_visible())
            self.assertEqual(page.locator(".site-nav a[aria-current]").count(), 0)
        with self.page("/") as page:
            self.assertFalse(page.locator("#cd-sidemenu").is_visible())
            self.assertEqual(page.locator(".site-nav a[aria-current=page]").all_text_contents(), ["Forside"])
        with self.page("/collection.html?collection=komputer-for-alle") as page:
            self.assertEqual(page.locator(".site-nav a[aria-current=page]").all_text_contents(), ["Samlinger"])

    def test_active_menu_item_is_marked_with_more_than_colour(self):
        with self.page("/archive.html") as page:
            marker = page.locator(".site-nav a[aria-current=page]").evaluate("a => getComputedStyle(a, '::before').content")
            self.assertEqual(marker, '"• "')

    def test_sidemenu_keyboard_focus_is_visible_and_follows_the_content(self):
        entry = self.rows_of(self.index["entries"][0]["medium_id"])[3]
        with self.page(f"/index.html?entry={entry['entry']}") as page:
            seen = []
            for _ in range(60):
                page.keyboard.press("Tab")
                info = page.evaluate("""() => { const e = document.activeElement; const s = getComputedStyle(e);
                  return [e.closest('#cd-sidemenu') !== null, e.closest('.entry-columns') !== null,
                          s.boxShadow !== 'none' || (s.outlineStyle !== 'none' && s.outlineWidth !== '0px')]; }""")
                seen.append(info)
            in_menu = [i for i, (menu, _, _) in enumerate(seen) if menu]
            in_content = [i for i, (_, content, _) in enumerate(seen) if content]
            self.assertTrue(in_menu and in_content)
            self.assertLess(min(in_content), min(in_menu), "the description comes before the side menu in reading order")
            self.assertTrue(all(visible for menu, _, visible in seen if menu), "every side menu stop shows focus")

    def test_layout_keeps_inside_the_viewport_with_the_sidemenu(self):
        entry = self.rows_of(self.index["entries"][0]["medium_id"])[2]
        for width in (1440, 1280, 768, 640, 375, 320):
            for path in ("/", f"/index.html?entry={entry['entry']}", "/collection.html?collection=komputer-for-alle", "/archive.html"):
                with self.subTest(width=width, path=path), self.page(path, width=width, height=800) as page:
                    scroll, client = page.evaluate("[document.documentElement.scrollWidth, document.documentElement.clientWidth]")
                    self.assertLessEqual(scroll, client)

    def test_text_on_the_red_and_blue_bars_meets_aa(self):
        def luminance(rgb):
            channel = [c / 255 for c in rgb]
            channel = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in channel]
            return 0.2126 * channel[0] + 0.7152 * channel[1] + 0.0722 * channel[2]

        def ratio(a, b):
            la, lb = sorted((luminance(a), luminance(b)), reverse=True)
            return (la + 0.05) / (lb + 0.05)

        css = (ROOT / "cd-uttrykk.css").read_text(encoding="utf-8")
        colour = {name: value for name, value in re.findall(r"--(kcd-[a-z0-9-]+):\s*(#[0-9a-f]{6})", css)}
        hexrgb = lambda h: tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))
        white = (255, 255, 255)
        # Lightest end of each gradient behind white text, and the text colours on white.
        for name in ("kcd-red-1", "kcd-blue-1", "kcd-page"):
            self.assertGreaterEqual(ratio(white, hexrgb(colour[name])), 4.5, name)
        for name in ("kcd-ink", "kcd-muted", "kcd-red-3", "kcd-head", "kcd-note"):
            self.assertGreaterEqual(ratio(hexrgb(colour[name]), white), 4.5, name)
        self.assertGreaterEqual(ratio(hexrgb(colour["kcd-on-dark"]), hexrgb(colour["kcd-page"])), 4.5)


if __name__ == "__main__":
    unittest.main()
