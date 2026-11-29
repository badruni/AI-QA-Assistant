import threading
import unittest
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

try:
    from playwright.sync_api import sync_playwright
except ImportError:
    sync_playwright = None

ROOT = Path(__file__).resolve().parents[1]
PLAYGROUND = ROOT / "local_test_site" / "playground"


class _QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, format, *args):
        pass


class CheckpointKComponentBehaviorTests(unittest.TestCase):
    """Behavior tests for the first Checkpoint K interaction group.

    These tests exercise only the local QA Playground fixture. They do not
    change application source and do not contact external websites.
    """

    @classmethod
    def setUpClass(cls):
        if sync_playwright is None:
            raise unittest.SkipTest("Playwright Python package is unavailable.")
        if not (PLAYGROUND / "index.html").is_file():
            raise RuntimeError(f"Local fixture not found: {PLAYGROUND}")
        handler = lambda *args, **kwargs: _QuietHandler(
            *args, directory=str(PLAYGROUND), **kwargs
        )
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
        cls.server_thread = threading.Thread(
            target=cls.server.serve_forever, daemon=True
        )
        cls.server_thread.start()
        cls.base_url = f"http://127.0.0.1:{cls.server.server_address[1]}"
        cls.playwright = sync_playwright().start()
        try:
            cls.browser = cls.playwright.chromium.launch(headless=True)
        except Exception as exc:
            cls.playwright.stop()
            cls.server.shutdown()
            cls.server.server_close()
            raise unittest.SkipTest(f"Chromium unavailable: {exc}")

    @classmethod
    def tearDownClass(cls):
        browser = getattr(cls, "browser", None)
        if browser:
            browser.close()
        playwright = getattr(cls, "playwright", None)
        if playwright:
            playwright.stop()
        server = getattr(cls, "server", None)
        if server:
            server.shutdown()
            server.server_close()

    def setUp(self):
        self.context = self.browser.new_context(
            viewport={"width": 1440, "height": 900}
        )
        self.page = self.context.new_page()
        self.page.goto(self.base_url + "/", wait_until="networkidle")

    def tearDown(self):
        self.context.close()

    def _wait_for_slide(self, index):
        self.page.wait_for_function(
            """index => {
                const dots = document.querySelectorAll('#heroCarousel .dot');
                const image = document.querySelector('#heroSlideImage');
                return dots[index]?.getAttribute('aria-current') === 'true'
                    && image?.complete
                    && image.naturalWidth > 0
                    && !image.classList.contains('is-changing');
            }""",
            arg=index,
            timeout=10000,
        )

    def test_k_cmp003_hamburger_menu_lifecycle_and_accessibility_state(self):
        self.page.set_viewport_size({"width": 390, "height": 844})
        opener = self.page.locator("#menuOpen")
        drawer = self.page.locator("#mobileDrawer")
        scrim = self.page.locator("#drawerScrim")
        opener.click()
        self.assertEqual(opener.get_attribute("aria-expanded"), "true")
        self.assertEqual(drawer.get_attribute("aria-hidden"), "false")
        self.assertFalse(drawer.evaluate("el => el.inert"))
        self.assertTrue(scrim.evaluate("el => el.classList.contains('show')"))
        self.assertEqual(self.page.evaluate("document.activeElement.id"), "menuClose")
        self.page.keyboard.press("Escape")
        self.assertEqual(opener.get_attribute("aria-expanded"), "false")
        self.assertEqual(drawer.get_attribute("aria-hidden"), "true")
        self.assertTrue(drawer.evaluate("el => el.inert"))
        self.assertEqual(self.page.evaluate("document.activeElement.id"), "menuOpen")

    def test_k_cmp005_overlay_scrim_closes_mobile_drawer(self):
        self.page.set_viewport_size({"width": 390, "height": 844})
        self.page.locator("#menuOpen").click()
        scrim = self.page.locator("#drawerScrim")
        self.assertTrue(scrim.evaluate("el => el.classList.contains('show')"))
        scrim.click(position={"x": 380, "y": 400}, force=True)
        self.assertFalse(
            self.page.locator("#mobileDrawer").evaluate(
                "el => el.classList.contains('open')"
            )
        )
        self.assertEqual(self.page.locator("#menuOpen").get_attribute("aria-expanded"), "false")

    def test_k_cmp010_hero_carousel_arrows_keyboard_and_pointer_swipe(self):
        dots = self.page.locator("#heroCarousel .dot")
        self.assertEqual(dots.count(), 4)
        self.page.locator(".hero-arrow-next").click()
        self._wait_for_slide(1)
        self.page.locator(".hero-arrow-prev").click()
        self._wait_for_slide(0)
        carousel = self.page.locator("#heroCarousel")
        carousel.focus()
        self.page.keyboard.press("ArrowLeft")
        self._wait_for_slide(3)  # observed wraparound behavior at the first slide
        box = carousel.bounding_box()
        self.assertIsNotNone(box)
        y = box["y"] + box["height"] / 2
        self.page.mouse.move(box["x"] + box["width"] * 0.75, y)
        self.page.mouse.down()
        self.page.mouse.move(box["x"] + box["width"] * 0.20, y, steps=5)
        self.page.mouse.up()
        self._wait_for_slide(0)

    def test_k_cmp011_carousel_indicator_selects_matching_slide(self):
        dots = self.page.locator("#heroCarousel .dot")
        self.assertEqual(dots.count(), 4)
        dots.nth(2).click()
        self._wait_for_slide(2)
        self.assertEqual(
            dots.nth(2).get_attribute("aria-current"), "true"
        )
        self.assertTrue(dots.nth(2).evaluate("el => el.classList.contains('active')"))
        self.assertEqual(dots.nth(0).get_attribute("aria-current"), "false")

    def test_k_cmp035_expand_collapse_mobile_drawer_state(self):
        self.page.set_viewport_size({"width": 390, "height": 844})
        drawer = self.page.locator("#mobileDrawer")
        self.assertEqual(drawer.get_attribute("aria-hidden"), "true")
        self.page.locator("#menuOpen").click()
        self.assertTrue(drawer.evaluate("el => el.classList.contains('open')"))
        self.page.locator("#menuClose").click()
        self.assertFalse(drawer.evaluate("el => el.classList.contains('open')"))
        self.assertEqual(drawer.get_attribute("aria-hidden"), "true")

    def test_k_cmp039_image_modal_escape_focus_and_scroll_lifecycle(self):
        opener = self.page.locator(".media-open").nth(1)
        opener.scroll_into_view_if_needed()
        opener.focus()
        opener.click()
        modal = self.page.locator("#imageModal")
        self.assertTrue(modal.evaluate("el => el.classList.contains('open')"))
        self.assertEqual(self.page.evaluate("document.activeElement.id"), "modalClose")
        self.assertEqual(self.page.locator("body").evaluate("el => el.style.overflow"), "hidden")
        self.page.keyboard.press("Escape")
        self.assertFalse(modal.evaluate("el => el.classList.contains('open')"))
        self.assertEqual(self.page.evaluate("document.activeElement.className"), "gallery-image media-open")
        self.assertEqual(self.page.locator("body").evaluate("el => el.style.overflow"), "")

    def test_k_cmp048_gallery_viewer_uses_selected_images_data_source(self):
        buttons = self.page.locator("#gallery .media-open")
        self.assertEqual(buttons.count(), 3)
        for index in range(buttons.count()):
            button = buttons.nth(index)
            expected_path = button.get_attribute("data-image")
            button.scroll_into_view_if_needed()
            button.click()
            actual_src = self.page.locator("#modalImage").get_attribute("src")
            self.assertEqual(urlparse(actual_src).path, expected_path)
            self.page.locator("#modalClose").click()


if __name__ == "__main__":
    unittest.main(verbosity=2)
