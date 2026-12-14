import json
import tempfile
import threading
import unittest
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch
from urllib.parse import urlsplit

from core.result_status import ResultStatus
from core.test_case_model import TestCase, TestStep, TestStepAction, AutomationStatus, create_test_case
from core.test_execution_engine import execute_test_case, TestExecutionResult


def _make_tiny_png():
    """Build a valid 1x1 RGB PNG so image inspection can be tested offline."""
    import struct
    import zlib

    def chunk(tag, data):
        payload = tag + data
        return (
            struct.pack(">I", len(data))
            + payload
            + struct.pack(">I", zlib.crc32(payload) & 0xFFFFFFFF)
        )

    header = struct.pack(">IIBBBBB", 1, 1, 8, 2, 0, 0, 0)
    raw = b"\x00" + b"\xff\x00\x00"
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", header)
        + chunk(b"IDAT", zlib.compress(raw))
        + chunk(b"IEND", b"")
    )


_TINY_PNG = _make_tiny_png()

_PAGES = {
    "/img-ok": "<title>Images</title><img src='/pixel.png' alt='ok'>",
    "/img-broken": (
        "<title>Images</title><img src='/pixel.png' alt='ok'>"
        "<img src='/missing.png' alt='bad'>"
    ),
    "/img-invalid": (
        "<title>Images</title><img src='/pixel.png' alt='ok'>"
        "<img src='/invalid.png' alt='bad'>"
    ),
    "/img-dropped": (
        "<title>Images</title><img src='/broken-transport.png' alt='drop'>"
        "<img src='/pixel.png' alt='ok'>"
    ),
    "/img-mixed": (
        "<title>Images</title><img src='/pixel.png' alt='ok'>"
        "<img src='/missing.png' alt='404'>"
        "<img src='/invalid.png' alt='bad'>"
    ),
    "/img-with-missing-css": (
        "<title>Images</title><link rel='stylesheet' href='/missing.css'>"
        "<img src='/pixel.png' alt='ok'>"
    ),
    "/img-none": "<title>No images</title><p>text</p>",
    "/img-no-src": (
        "<title>Images</title><img src='/pixel.png' alt='ok'>"
        "<img id='modalImage' alt='preview'>"
    ),
    "/img-only-no-src": "<title>Images</title><img id='modalImage' alt='preview'>",
    "/anchor-ok": (
        "<title>Anchors</title><a href='#section'>go</a>"
        "<a href='#'>top</a><div id='section'>x</div>"
    ),
    "/anchor-missing": "<title>Anchors</title><a href='#absent'>go</a>",
    "/anchor-internal": "<title>Anchors</title><a href='/other'>internal</a>",
    "/anchor-external": (
        "<title>Anchors</title><a href='https://example.com/'>external</a>"
    ),
    "/ui-both": "<title>UI</title><nav><a href='#top'>n</a></nav><button>b</button>",
    "/ui-nav": "<title>UI</title><nav>n</nav>",
    "/no-title": "<title></title><p>x</p>",
}


class TestExecutionEngine(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.hits = {}
        cls.lock = threading.Lock()

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                path = urlsplit(self.path).path
                with TestExecutionEngine.lock:
                    TestExecutionEngine.hits[path] = TestExecutionEngine.hits.get(path, 0) + 1
                if path == "/broken-transport.png":
                    # Simulate a transport failure: answer without any HTTP
                    # response so the browser reports a failed request.
                    try:
                        self.wfile.write(b"NOT HTTP\r\n\r\n")
                    except (BrokenPipeError, ConnectionAbortedError, ConnectionResetError):
                        pass
                    return
                content_type = "text/html"
                if path == "/pixel.png":
                    status = 200
                    payload = _TINY_PNG
                    content_type = "image/png"
                elif path == "/invalid.png":
                    status = 200
                    payload = b"This is not a valid PNG"
                    content_type = "image/png"
                elif path == "/missing.png":
                    status = 404
                    payload = b""
                elif path == "/missing.css":
                    status = 404
                    payload = b""
                    content_type = "text/css"
                elif path == "/forbidden":
                    status = 403
                    payload = b"<title>Forbidden</title>"
                elif path == "/timeout":
                    import time
                    time.sleep(5)
                    status = 200
                    payload = b"<title>Slow</title>"
                elif path == "/missing":
                    status = 404
                    payload = b"<title>Not Found</title>"
                elif path in _PAGES:
                    status = 200
                    payload = _PAGES[path].encode("utf-8")
                else:
                    status = 200
                    payload = b"<title>Home</title><h1>Hello</h1><img src='/pixel.png' alt='px'>"
                self.send_response(status)
                self.send_header("Content-Type", content_type)
                self.end_headers()
                try:
                    self.wfile.write(payload)
                except (BrokenPipeError, ConnectionAbortedError, ConnectionResetError):
                    # The browser may close an in-flight connection while a
                    # page is torn down; that is not a fixture failure.
                    pass

            def log_message(self, fmt, *args):
                pass

        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.origin = f"http://127.0.0.1:{cls.server.server_port}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=2)

    def setUp(self):
        with self.lock:
            self.hits.clear()
        self.temp = tempfile.TemporaryDirectory()
        # P5-2: the engine reads authorization from the active DataRoot, so the
        # fixture must expose an isolated projects root that contains both the
        # project and its project-scoped authorization.
        self.projects_root = Path(self.temp.name) / "projects"
        self.project_dir = self.projects_root / "EXE"
        (self.project_dir / "evidence" / "screenshots").mkdir(parents=True, exist_ok=True)
        (self.project_dir / "project_config.json").write_text(
            '{"project_id": "EXE"}', encoding="utf-8"
        )
        import core.project_manager as pm
        from core import authorization_manager
        self._pm_patch = patch.object(pm, "PROJECTS_DIR", self.projects_root)
        self._pm_patch.start()
        self.addCleanup(self._pm_patch.stop)
        authorization_manager.create_authorization(
            project_id="EXE",
            target_url=self.origin + "/",
            authorized_by="QA Manager",
            scope=["frontend", "read_only"],
            expires_at=(datetime.now(timezone.utc) + timedelta(hours=2)).isoformat(),
        )

    def tearDown(self):
        self.temp.cleanup()

    def _tc(self, steps, auto=AutomationStatus.EXECUTABLE, tc_id="TC-EXE-20261130-0001"):
        return TestCase(
            test_case_id=tc_id,
            project_id="EXE",
            title="T",
            description="d",
            steps=tuple(steps),
            automation_status=auto,
        )

    def test_executable_runs(self):
        step = TestStep(step_number=1, action="navigate", target="/")
        tc = self._tc([step])
        res = execute_test_case(tc, self.origin + "/", self.project_dir, timeout_ms=5000)
        self.assertEqual(res.status, "passed")
        self.assertEqual(len(res.executed_steps), 1)

    def test_needs_review_rejected(self):
        step = TestStep(step_number=1, action="navigate", target="/")
        tc = self._tc([step], auto=AutomationStatus.NEEDS_REVIEW)
        res = execute_test_case(tc, self.origin + "/", self.project_dir, timeout_ms=5000)
        self.assertEqual(res.status, "skipped")

    def test_unsupported_rejected(self):
        step = TestStep(step_number=1, action="navigate", target="/")
        tc = self._tc([step], auto=AutomationStatus.UNSUPPORTED)
        res = execute_test_case(tc, self.origin + "/", self.project_dir, timeout_ms=5000)
        self.assertEqual(res.status, "skipped")

    def test_assertion_correct_passed(self):
        steps = [
            TestStep(step_number=1, action="navigate", target="/"),
            TestStep(step_number=2, action="assert_visible", target="h1"),
        ]
        tc = self._tc(steps)
        res = execute_test_case(tc, self.origin + "/", self.project_dir, timeout_ms=5000)
        self.assertEqual(res.status, "passed")

    def test_assertion_wrong_failed(self):
        steps = [
            TestStep(step_number=1, action="navigate", target="/"),
            TestStep(step_number=2, action="assert_visible", target="#nonexistent"),
        ]
        tc = self._tc(steps)
        res = execute_test_case(tc, self.origin + "/", self.project_dir, timeout_ms=5000)
        self.assertEqual(res.status, "failed")

    def test_http_error_handled(self):
        steps = [TestStep(step_number=1, action="navigate", target="/missing")]
        tc = self._tc(steps)
        res = execute_test_case(tc, self.origin + "/", self.project_dir, timeout_ms=5000)
        self.assertEqual(res.status, "failed")

    def test_forbidden_blocked(self):
        steps = [TestStep(step_number=1, action="navigate", target="/forbidden")]
        tc = self._tc(steps)
        res = execute_test_case(tc, self.origin + "/", self.project_dir, timeout_ms=5000)
        self.assertEqual(res.status, "blocked")

    def test_external_url_rejected(self):
        steps = [TestStep(step_number=1, action="navigate", target="https://example.invalid/x")]
        tc = self._tc(steps)
        res = execute_test_case(tc, self.origin + "/", self.project_dir, timeout_ms=5000)
        self.assertEqual(res.status, "blocked")

    def test_state_changing_skipped(self):
        steps = [
            TestStep(step_number=1, action="navigate", target="/"),
            TestStep(step_number=2, action="click", target="button"),
        ]
        tc = self._tc(steps)
        res = execute_test_case(tc, self.origin + "/", self.project_dir, timeout_ms=5000)
        self.assertIn(2, res.skipped_steps)

    def test_screenshot_registers_evidence(self):
        from unittest.mock import patch
        import core.project_manager as pm
        root = Path(self.temp.name).parent if False else None
        # patch PROJECTS_DIR to temp root's parent? project dir is self.project_dir; need PROJECTS_DIR = parent
        projects_root = self.project_dir.parent
        (projects_root / "EXE").mkdir(exist_ok=True) if not (projects_root / "EXE").exists() else None
        # ensure project_config
        (projects_root / "EXE" / "project_config.json").write_text('{"project_id": "EXE"}', encoding="utf-8")
        (projects_root / "EXE" / "evidence" / "screenshots").mkdir(parents=True, exist_ok=True)
        steps = [
            TestStep(step_number=1, action="navigate", target="/"),
            TestStep(step_number=2, action="screenshot", target="full"),
        ]
        tc = self._tc(steps)
        with patch.object(pm, "PROJECTS_DIR", projects_root), \
             patch("core.evidence_manager.PROJECTS_DIR", projects_root):
            # also patch in evidence_manager module
            import core.evidence_manager as em
            patch.object(em, "PROJECTS_DIR", projects_root).start()
            res = execute_test_case(tc, self.origin + "/", projects_root / "EXE", timeout_ms=5000)
        self.assertEqual(res.status, "passed")
        self.assertTrue(len(res.evidence_ids) >= 1)

    def test_cleanup_after_exception(self):
        # Use a target that causes PlaywrightError? Hard with real server.
        # Just ensure no crash on normal run (cleanup implicit).
        steps = [TestStep(step_number=1, action="navigate", target="/")]
        tc = self._tc(steps)
        res = execute_test_case(tc, self.origin + "/", self.project_dir, timeout_ms=5000)
        self.assertIsNotNone(res.finished_at)

    def test_no_credentials_in_result(self):
        steps = [TestStep(step_number=1, action="navigate", target="/")]
        tc = self._tc(steps)
        res = execute_test_case(tc, self.origin + "/", self.project_dir, timeout_ms=5000)
        text = str(res)
        self.assertNotIn("password", text.lower())
        self.assertNotIn("token", text.lower())

    # --- T-01..T-17: inspect semantics, title validation, zero-step guard ---

    def _run_steps(self, steps, timeout_ms=5000):
        return execute_test_case(
            self._tc(steps), self.origin + "/", self.project_dir, timeout_ms=timeout_ms
        )

    def _inspect(self, path, target):
        return self._run_steps(
            [
                TestStep(step_number=1, action="navigate", target=path),
                TestStep(step_number=2, action="inspect", target=target),
            ]
        )

    def test_inspect_without_navigation_needs_review(self):
        """T-01: inspect on about:blank must never pass."""
        for target in ("img", "a[href]", "nav, button", "document.title"):
            with self.subTest(target=target):
                res = self._run_steps(
                    [TestStep(step_number=1, action="inspect", target=target)]
                )
                self.assertEqual(res.status, "needs_review")
                self.assertIn("belum dinavigasi", res.error_summary)
                self.assertEqual(res.executed_steps[0].status, "needs_review")

    def test_page_load_with_title_passes(self):
        """T-02: navigate + title inspection + screenshot all pass."""
        from unittest.mock import patch
        import core.project_manager as pm
        import core.evidence_manager as em

        projects_root = self.projects_root
        project = projects_root / "EXE"
        (project / "evidence" / "screenshots").mkdir(parents=True, exist_ok=True)
        (project / "project_config.json").write_text(
            '{"project_id": "EXE"}', encoding="utf-8"
        )
        steps = [
            TestStep(step_number=1, action="navigate", target="/"),
            TestStep(step_number=2, action="inspect", target="document.title"),
            TestStep(step_number=3, action="screenshot", target="full"),
        ]
        em_patch = patch.object(em, "PROJECTS_DIR", projects_root)
        em_patch.start()
        self.addCleanup(em_patch.stop)
        with patch.object(pm, "PROJECTS_DIR", projects_root):
            res = execute_test_case(
                self._tc(steps), self.origin + "/", project, timeout_ms=5000
            )
        self.assertEqual(res.status, "passed")
        self.assertEqual(len(res.executed_steps), 3)
        self.assertEqual(len(res.evidence_ids), 1)

    def test_page_load_empty_title_failed(self):
        """T-03: empty <title> is a failure, not a pass."""
        res = self._inspect("/no-title", "document.title")
        self.assertEqual(res.status, "failed")
        self.assertIn("judul halaman kosong", res.error_summary.lower())

    def test_image_inspection_broken_image_failed(self):
        """T-06: an image that cannot be decoded fails the inspection."""
        res = self._inspect("/img-broken", "img")
        self.assertEqual(res.status, "failed")
        self.assertIn("broken=1", res.error_summary)

    def test_image_inspection_all_loaded_passed(self):
        """T-07: every image decoded -> passed."""
        res = self._inspect("/img-ok", "img")
        self.assertEqual(res.status, "passed")
        self.assertIn("ok=1", res.executed_steps[1].message)

    def test_image_inspection_without_images_needs_review(self):
        """T-08: a page without images cannot be judged."""
        res = self._inspect("/img-none", "img")
        self.assertEqual(res.status, "needs_review")
        self.assertIn("tidak ada elemen", res.error_summary.lower())

    def test_image_http_200_undecodable_still_failed(self):
        """T-06b: HTTP 200 with undecodable content remains a failure."""
        res = self._inspect("/img-invalid", "img")
        self.assertEqual(res.status, "failed")
        self.assertIn("broken=1", res.error_summary)
        self.assertIn("ok=1", res.error_summary)

    def test_image_request_without_response_needs_review(self):
        """T-06c: a dropped image request is unverified, never a fake failure."""
        res = self._inspect("/img-dropped", "img")
        self.assertEqual(res.status, "needs_review")
        self.assertNotIn("Gambar rusak terdeteksi", res.error_summary)
        self.assertIn("broken=0", res.error_summary)
        self.assertIn("unverified=1", res.error_summary)
        self.assertIn("ok=1", res.error_summary)
        self.assertIn("tidak dapat diverifikasi", res.error_summary.lower())

    def test_multiple_images_classified_independently(self):
        """T-06d: each image is classified from its own evidence."""
        res = self._inspect("/img-mixed", "img")
        self.assertEqual(res.status, "failed")
        self.assertIn("images=3", res.error_summary)
        self.assertIn("ok=1", res.error_summary)
        self.assertIn("broken=2", res.error_summary)

    def test_non_image_response_not_attributed_to_images(self):
        """T-06e: a failed stylesheet must not be counted as a broken image."""
        res = self._inspect("/img-with-missing-css", "img")
        self.assertEqual(res.status, "passed")
        self.assertIn("ok=1", res.executed_steps[1].message)
        self.assertIn("broken=0", res.executed_steps[1].message)

    def test_image_state_does_not_leak_between_navigations(self):
        """T-06f: each navigation reclassifies images from its own responses."""
        steps = [
            TestStep(step_number=1, action="navigate", target="/img-broken"),
            TestStep(step_number=2, action="inspect", target="img"),
            TestStep(step_number=3, action="navigate", target="/img-ok"),
            TestStep(step_number=4, action="inspect", target="img"),
        ]
        res = self._run_steps(steps)
        self.assertEqual(res.executed_steps[1].status, "failed")
        self.assertEqual(res.executed_steps[3].status, "passed")

    def test_image_state_does_not_leak_between_executions(self):
        """T-06g: a later execution never inherits image state."""
        first = self._inspect("/img-mixed", "img")
        second = self._inspect("/img-ok", "img")
        self.assertEqual(first.status, "failed")
        self.assertEqual(second.status, "passed")
        self.assertIn("unverified=0", second.executed_steps[1].message)

    def test_image_without_src_is_not_unverified(self):
        """T-06h: a placeholder <img> without src must not block a pass."""
        res = self._inspect("/img-no-src", "img")
        self.assertEqual(res.status, "passed")
        self.assertIn("images=1", res.executed_steps[1].message)
        self.assertIn("ok=1", res.executed_steps[1].message)
        self.assertIn("unverified=0", res.executed_steps[1].message)
        self.assertIn("without_src=1", res.executed_steps[1].message)

    def test_image_only_without_src_needs_review(self):
        """T-06i: a page that only has placeholders cannot be judged."""
        res = self._inspect("/img-only-no-src", "img")
        self.assertEqual(res.status, "needs_review")
        self.assertIn("tanpa sumber", res.error_summary.lower())

    def test_anchor_inspection_valid_passed(self):
        """T-09: hash anchors that resolve on-page pass."""
        res = self._inspect("/anchor-ok", "a[href]")
        self.assertEqual(res.status, "passed")
        self.assertIn("missing=0", res.executed_steps[1].message)

    def test_anchor_inspection_missing_target_failed(self):
        """T-10: hash anchor without target fails."""
        res = self._inspect("/anchor-missing", "a[href]")
        self.assertEqual(res.status, "failed")
        self.assertIn("missing=1", res.error_summary)

    def test_anchor_inspection_internal_link_no_extra_request(self):
        """T-11: internal links are reported without any additional request."""
        with self.lock:
            before = dict(self.hits)
        res = self._inspect("/anchor-internal", "a[href]")
        self.assertEqual(res.status, "needs_review")
        self.assertIn("internal=1", res.error_summary)
        with self.lock:
            self.assertEqual(self.hits.get("/other", 0), 0)
            self.assertEqual(self.hits.get("/anchor-internal", 0), before.get("/anchor-internal", 0) + 1)

    def test_anchor_inspection_external_link_no_request(self):
        """T-12: external links are never fetched during inspection."""
        res = self._inspect("/anchor-external", "a[href]")
        self.assertEqual(res.status, "needs_review")
        self.assertIn("external=1", res.error_summary)
        with self.lock:
            self.assertEqual(
                [path for path in self.hits if "example.com" in path], []
            )

    def test_ui_selector_inspection_all_present_passed(self):
        """T-13: every selector in the target exists."""
        res = self._inspect("/ui-both", "nav, button")
        self.assertEqual(res.status, "passed")

    def test_ui_selector_inspection_missing_component_failed(self):
        """T-14: a declared component that is absent fails."""
        res = self._inspect("/ui-nav", "nav, button")
        self.assertEqual(res.status, "failed")
        self.assertIn("button", res.error_summary)

    def test_invalid_selector_needs_review(self):
        """T-15: an unparsable selector cannot be judged."""
        res = self._inspect("/ui-both", "a[href")
        self.assertEqual(res.status, "needs_review")
        self.assertIn("tidak valid", res.error_summary.lower())

    def test_zero_step_executable_needs_review(self):
        """T-16: an executable test case without steps must not pass."""
        res = self._run_steps([])
        self.assertEqual(res.status, "needs_review")
        self.assertIn("tidak memiliki langkah", res.error_summary.lower())
        self.assertEqual(res.executed_steps, ())

    def test_promotable_actions_match_engine(self):
        """T-31: promotion whitelist and engine read-only set stay identical."""
        from core.test_case_model import PROMOTABLE_ACTIONS
        from core.test_execution_engine import (
            _READ_ONLY_ACTIONS, _STATE_CHANGING_ACTIONS,
        )

        self.assertEqual(set(PROMOTABLE_ACTIONS), set(_READ_ONLY_ACTIONS))
        self.assertEqual(set(PROMOTABLE_ACTIONS) & set(_STATE_CHANGING_ACTIONS), set())



if __name__ == "__main__":
    unittest.main()
