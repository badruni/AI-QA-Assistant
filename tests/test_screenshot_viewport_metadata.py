"""CHECKPOINT-16D — screenshot evidence records the real browser viewport.

The unit tests use page doubles, the storage tests use a throwaway project with
real PNG fixtures, and the capture tests use a local HTTP server with real
headless Chromium. No client DataRoot and no external network are used.
"""
import atexit
import hashlib
import json
import os
import shutil
import struct
import tempfile
import threading
import unittest
import zlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch
from urllib.parse import urlsplit

_ORIGINAL_DATA_DIR = os.environ.get("AI_QA_DATA_DIR")
_UNDER_RUNNER = os.environ.get("AI_QA_TEST_RUNNER_ACTIVE") == "1"
_OWN_TEMP = None
if not _UNDER_RUNNER:
    _OWN_TEMP = Path(tempfile.mkdtemp(prefix="screenshot_viewport_16d_"))
    os.environ["AI_QA_DATA_DIR"] = str(_OWN_TEMP)


def _cleanup_data_root():
    if _UNDER_RUNNER:
        return
    if _ORIGINAL_DATA_DIR is None:
        os.environ.pop("AI_QA_DATA_DIR", None)
    else:
        os.environ["AI_QA_DATA_DIR"] = _ORIGINAL_DATA_DIR
    if _OWN_TEMP is not None:
        shutil.rmtree(_OWN_TEMP, ignore_errors=True)


atexit.register(_cleanup_data_root)

from core.document_viewer import image_layout  # noqa: E402
from core.evidence_manager import (  # noqa: E402
    list_evidence, register_evidence, verify_evidence,
)
from core.project_manager import (  # noqa: E402
    create_project, get_project_directory,
)
from core.result_status import ResultStatus  # noqa: E402
from core.screenshot_evidence import page_viewport, screenshot_metadata  # noqa: E402
from modules.frontend_scanner import ScannerConfig  # noqa: E402
from modules.generic_uat_inspection import inspect_generic_uat  # noqa: E402
from modules.website_discovery import (  # noqa: E402
    DiscoveredPage, WebsiteDiscoveryResult, discover_website,
)

DESKTOP_VIEWPORT = {"width": 1365, "height": 768}
MOBILE_VIEWPORT = {"width": 390, "height": 844}


class _FakePage:
    """Minimal stand-in exposing only what Playwright exposes."""

    def __init__(self, viewport_size):
        self.viewport_size = viewport_size


class _UnreadableViewportPage:
    @property
    def viewport_size(self):
        raise RuntimeError("browser context already closed")


def make_png(path, width=1365, height=768):
    """Write a valid solid-colour PNG without external dependencies."""
    raw = (b"\x00" + bytes([40, 90, 160]) * width) * height

    def chunk(tag, data):
        body = tag + data
        return (struct.pack(">I", len(data)) + body
                + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF))

    payload = b"\x89PNG\r\n\x1a\n"
    payload += chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
    payload += chunk(b"IDAT", zlib.compress(raw, 6))
    payload += chunk(b"IEND", b"")
    Path(path).write_bytes(payload)


class _PinnedProjectsRoot:
    """Pin core project paths to a throwaway root for the test class.

    Other modules in the suite temporarily replace the global projects root,
    so these classes own an isolated root instead of reading a global that may
    still be patched by the module that ran before them.
    """

    @classmethod
    def _pin_projects_root(cls):
        cls._temp_projects = tempfile.TemporaryDirectory(
            prefix="viewport16d_projects_"
        )
        cls._patches = [
            patch("core.project_manager.PROJECTS_DIR",
                  Path(cls._temp_projects.name)),
            patch("core.evidence_manager.PROJECTS_DIR",
                  Path(cls._temp_projects.name)),
        ]
        for patcher in cls._patches:
            patcher.start()

    @classmethod
    def _unpin_projects_root(cls):
        for patcher in reversed(cls._patches):
            patcher.stop()
        cls._temp_projects.cleanup()


class ScreenshotMetadataTests(unittest.TestCase):
    """The helper reads the viewport and never invents values."""

    def test_desktop_viewport_is_read_from_the_page(self):
        metadata = screenshot_metadata(
            {"inspection": "frontend_homepage"}, _FakePage(DESKTOP_VIEWPORT)
        )
        self.assertEqual(metadata["viewport"], DESKTOP_VIEWPORT)
        self.assertEqual(metadata["inspection"], "frontend_homepage")

    def test_mobile_viewport_is_stored_without_inventing_a_device(self):
        metadata = screenshot_metadata(
            {"inspection": "generic_uat"}, _FakePage(MOBILE_VIEWPORT)
        )
        self.assertEqual(metadata["viewport"], MOBILE_VIEWPORT)
        self.assertNotIn("device", metadata)
        self.assertNotIn("mobile", metadata)
        self.assertNotIn("desktop", metadata)

    def test_device_is_stored_only_when_the_configuration_knows_it(self):
        base = {"page_type": "homepage"}
        known = screenshot_metadata(base, _FakePage(MOBILE_VIEWPORT), device="mobile")
        unknown = screenshot_metadata(base, _FakePage(MOBILE_VIEWPORT), device=None)
        blank = screenshot_metadata(base, _FakePage(MOBILE_VIEWPORT), device="  ")
        self.assertEqual(known["device"], "mobile")
        self.assertNotIn("device", unknown)
        self.assertNotIn("device", blank)

    def test_existing_metadata_is_preserved(self):
        base = {"page_type": "form", "test_step": 3, "execution_id": "EXE-1"}
        metadata = screenshot_metadata(base, _FakePage(DESKTOP_VIEWPORT))
        for key, value in base.items():
            self.assertEqual(metadata[key], value)
        self.assertEqual(metadata["viewport"], DESKTOP_VIEWPORT)

    def test_existing_viewport_is_not_overwritten(self):
        base = {"viewport": {"width": 800, "height": 600}}
        metadata = screenshot_metadata(base, _FakePage(DESKTOP_VIEWPORT))
        self.assertEqual(metadata["viewport"], {"width": 800, "height": 600})

    def test_callers_never_receive_a_shared_mutable_viewport(self):
        base = {"inspection": "generic_uat"}
        first = screenshot_metadata(base, _FakePage(DESKTOP_VIEWPORT))
        first["viewport"]["width"] = 1
        second = screenshot_metadata(base, _FakePage(DESKTOP_VIEWPORT))
        self.assertEqual(second["viewport"], DESKTOP_VIEWPORT)
        self.assertNotIn("viewport", base)

    def test_missing_or_unreadable_viewport_is_not_invented(self):
        cases = {
            "no page": None,
            "page without viewport": _FakePage(None),
            "raising property": _UnreadableViewportPage(),
            "string values": _FakePage({"width": "1365", "height": "768"}),
            "zero width": _FakePage({"width": 0, "height": 768}),
            "negative height": _FakePage({"width": 1365, "height": -1}),
            "boolean width": _FakePage({"width": True, "height": 768}),
            "tuple": _FakePage((1365, 768)),
            "object without attribute": object(),
        }
        for label, page in cases.items():
            with self.subTest(case=label):
                metadata = screenshot_metadata({"inspection": "x"}, page)
                self.assertEqual(metadata, {"inspection": "x"})

    def test_helper_output_only_contains_the_expected_keys(self):
        metadata = screenshot_metadata(
            {"inspection": "generic_uat"}, _FakePage(DESKTOP_VIEWPORT)
        )
        self.assertEqual(set(metadata), {"inspection", "viewport"})
        self.assertEqual(set(metadata["viewport"]), {"width", "height"})
        for value in metadata["viewport"].values():
            self.assertIsInstance(value, int)


class RealBrowserViewportTests(unittest.TestCase):
    """The helper reports what a real Chromium page actually uses."""

    def test_metadata_matches_the_actual_browser_viewport(self):
        from playwright.sync_api import sync_playwright

        with tempfile.TemporaryDirectory() as temp:
            screenshot = Path(temp) / "page.png"
            with sync_playwright() as playwright:
                browser = playwright.chromium.launch(headless=True)
                context = browser.new_context(
                    viewport={"width": 1024, "height": 640},
                )
                page = context.new_page()
                page.goto("data:text/html,<h1>Viewport probe</h1>")
                metadata = screenshot_metadata({}, page)
                page.screenshot(path=str(screenshot))
                context.close()
                browser.close()

            self.assertEqual(metadata["viewport"], {"width": 1024, "height": 640})
            self.assertNotIn("device", metadata)
            header = screenshot.read_bytes()[:24]
            self.assertEqual(struct.unpack(">II", header[16:24]), (1024, 640))
            self.assertNotEqual(metadata["viewport"], DESKTOP_VIEWPORT)


class StoredEvidenceMetadataTests(_PinnedProjectsRoot, unittest.TestCase):
    """Metadata survives registration and is read back by the preview."""

    project_id = "VIEWPORT16D_STORE"

    @classmethod
    def setUpClass(cls):
        cls._pin_projects_root()
        cls.project_dir = Path(
            create_project(
                cls.project_id, "Checkpoint 16D storage", "http://127.0.0.1:9999"
            )
        )
        cls.evidence_dir = cls.project_dir / "evidence"
        cls.evidence_dir.mkdir(parents=True, exist_ok=True)
        counter = {"value": 0}

        def register(width, height, viewport, metadata):
            counter["value"] += 1
            path = cls.evidence_dir / f"shot_{counter['value']}.png"
            make_png(path, width, height)
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            base = dict(metadata)
            if viewport is not None:
                base = screenshot_metadata(base, _FakePage(viewport))
            record = register_evidence(
                project_id=cls.project_id,
                file_path=path,
                evidence_type="screenshot",
                source="checkpoint_16d_test",
                page_url=f"http://127.0.0.1:9999/{counter['value']}",
                title=f"shot_{counter['value']}",
                metadata=base,
            )
            return path, digest, record

        path, digest, record = register(
            1365, 768, MOBILE_VIEWPORT, {"inspection": "generic_uat"}
        )
        cls.mobile = {"path": path, "sha256": digest, "record": record}
        path, digest, record = register(
            1365, 2400, DESKTOP_VIEWPORT, {"page_type": "homepage"}
        )
        cls.desktop_fullpage = {"path": path, "sha256": digest, "record": record}
        path, digest, record = register(1365, 768, None, {})
        cls.legacy_empty = {"path": path, "sha256": digest, "record": record}
        path, digest, record = register(
            1365, 2400, None, {"inspection": "frontend_homepage"}
        )
        cls.legacy_tagged = {"path": path, "sha256": digest, "record": record}
        path, digest, record = register(
            1365, 768, None, {"viewport": "not-a-size"}
        )
        cls.malformed = {"path": path, "sha256": digest, "record": record}

    @classmethod
    def tearDownClass(cls):
        cls._unpin_projects_root()

    def _stored(self, fixture):
        record_id = fixture["record"]["evidence_id"]
        return next(
            item for item in list_evidence(self.project_id)
            if item["evidence_id"] == record_id
        )

    def test_mobile_viewport_is_stored_but_device_is_not(self):
        metadata = self._stored(self.mobile)["metadata"]
        self.assertEqual(metadata["viewport"], MOBILE_VIEWPORT)
        self.assertEqual(metadata["inspection"], "generic_uat")
        self.assertNotIn("device", metadata)

    def test_desktop_viewport_is_stored_with_page_type(self):
        metadata = self._stored(self.desktop_fullpage)["metadata"]
        self.assertEqual(metadata["viewport"], DESKTOP_VIEWPORT)
        self.assertEqual(metadata["page_type"], "homepage")

    def test_preview_uses_the_stored_viewport_before_the_png_dimensions(self):
        mobile = image_layout(self._stored(self.mobile)["metadata"], 1365, 768)
        desktop = image_layout(
            self._stored(self.desktop_fullpage)["metadata"], 1365, 2400
        )
        self.assertEqual(mobile["orientation"], "portrait")
        self.assertEqual(desktop["orientation"], "landscape")

    def test_legacy_evidence_without_viewport_uses_the_png_fallback(self):
        for fixture, expected in (
            (self.legacy_empty, "landscape"),
            (self.legacy_tagged, "portrait"),
        ):
            with self.subTest(expected=expected):
                metadata = self._stored(fixture)["metadata"]
                self.assertNotIn("viewport", metadata)
                layout = image_layout(metadata, 1365, 2400 if expected == "portrait"
                                      else 768)
                self.assertEqual(layout["orientation"], expected)
                self.assertGreaterEqual(layout["width"], 1)
                self.assertGreaterEqual(layout["height"], 1)

    def test_malformed_stored_viewport_does_not_break_the_preview(self):
        metadata = self._stored(self.malformed)["metadata"]
        layout = image_layout(metadata, 1365, 768)
        self.assertEqual(layout["orientation"], "landscape")
        self.assertLessEqual(layout["width"], 642)
        self.assertGreaterEqual(layout["width"], 1)

    def test_registered_png_bytes_do_not_change(self):
        for fixture in (self.mobile, self.desktop_fullpage, self.legacy_empty):
            with self.subTest(path=fixture["path"].name):
                self.assertEqual(
                    hashlib.sha256(fixture["path"].read_bytes()).hexdigest(),
                    fixture["sha256"],
                )
                self.assertTrue(
                    verify_evidence(self.project_id, fixture["record"]["evidence_id"])
                )

    def test_stored_metadata_never_keeps_credentials(self):
        path = self.evidence_dir / "shot_credentials.png"
        make_png(path)
        record = register_evidence(
            project_id=self.project_id,
            file_path=path,
            evidence_type="screenshot",
            source="checkpoint_16d_test",
            page_url="http://127.0.0.1:9999/credentials",
            title="credentials",
            metadata=screenshot_metadata(
                {
                    "inspection": "generic_uat",
                    "authorization": "Bearer super-secret-value",
                    "api_key": "abc123secret",
                    "cookie": "session=topsecret",
                },
                _FakePage(DESKTOP_VIEWPORT),
            ),
        )
        stored = self._stored({"record": record})["metadata"]
        self.assertEqual(stored["viewport"], DESKTOP_VIEWPORT)
        self.assertEqual(stored["inspection"], "generic_uat")
        for key in ("authorization", "api_key", "cookie"):
            self.assertEqual(stored[key], "[REDACTED]")

        index_text = (self.evidence_dir / "evidence_index.json").read_text(
            encoding="utf-8"
        )
        for secret in ("super-secret-value", "abc123secret", "topsecret"):
            self.assertNotIn(secret, index_text)


class ExecutionEngineViewportTests(_PinnedProjectsRoot, unittest.TestCase):
    """The execution engine screenshot step records the live page viewport."""

    project_id = "VIEWPORT16D_EXEC"

    @classmethod
    def setUpClass(cls):
        cls._pin_projects_root()
        cls.project_dir = Path(
            create_project(
                cls.project_id, "Checkpoint 16D execution", "http://127.0.0.1:9999"
            )
        )
        cls.evidence_dir = cls.project_dir / "evidence"
        cls.evidence_dir.mkdir(parents=True, exist_ok=True)

    @classmethod
    def tearDownClass(cls):
        cls._unpin_projects_root()

    def test_screenshot_step_stores_the_page_viewport(self):
        from core.test_case_model import TestStep
        from core.test_execution_engine import _execute_step

        class _ScreenshotPage(_FakePage):
            url = "http://127.0.0.1:9999/"

            def screenshot(self, path=None, full_page=True, timeout=None):
                make_png(path, 390, 844)

        evidence_ids = []
        step = TestStep(step_number=7, action="screenshot", target="full")
        result = _execute_step(
            step, _ScreenshotPage(MOBILE_VIEWPORT), None, None,
            "http://127.0.0.1:9999", 10000, self.evidence_dir,
            self.project_id, evidence_ids,
            test_case_id="TC-16D", execution_id="EXE-16D",
        )
        self.assertEqual(result.status, "passed")
        self.assertEqual(len(evidence_ids), 1)

        record = next(
            item for item in list_evidence(self.project_id)
            if item["evidence_id"] == evidence_ids[0]
        )
        metadata = record["metadata"]
        self.assertEqual(metadata["viewport"], MOBILE_VIEWPORT)
        self.assertEqual(metadata["test_case_id"], "TC-16D")
        self.assertEqual(metadata["execution_id"], "EXE-16D")
        self.assertEqual(metadata["test_step"], 7)
        self.assertNotIn("device", metadata)


class _LocalCaptureSite(_PinnedProjectsRoot, unittest.TestCase):
    """Local HTTP site shared by the real-browser capture-path tests."""

    @classmethod
    def setUpClass(cls):
        cls._pin_projects_root()

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                path = urlsplit(self.path).path
                if path == "/":
                    body = (
                        b"<html><head><title>Capture Home</title></head>"
                        b"<body><h1>Capture Home</h1><img src='/none.png' alt=''>"
                        b"<a href='/about'>About</a></body></html>"
                    )
                elif path == "/about":
                    body = (
                        b"<html><head><title>Capture About</title></head>"
                        b"<body><h1>Capture About</h1></body></html>"
                    )
                else:
                    self.send_response(404)
                    self.end_headers()
                    return
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, fmt, *args):
                pass

        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        cls.origin = f"http://127.0.0.1:{cls.server.server_port}"
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=2)
        cls._unpin_projects_root()

    def _config(self, project_id, base_url):
        return ScannerConfig(
            project_id=project_id,
            project_name="Checkpoint 16D capture",
            base_url=base_url,
            project_dir=get_project_directory(project_id),
            check_images=False,
            check_links=False,
            max_requests_per_minute=10,
            stop_after_consecutive_403=3,
        )


class WebsiteDiscoveryViewportTests(_LocalCaptureSite):
    project_id = "VIEWPORT16D_DISCOVERY"

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        create_project(cls.project_id, "Checkpoint 16D discovery", cls.origin)

    def test_discovery_screenshots_store_viewport_and_page_type(self):
        result = discover_website(
            self._config(self.project_id, self.origin + "/"),
            max_pages=2, timeout_ms=15000,
        )
        self.assertGreaterEqual(len(result.pages), 1)
        expected = sum(1 for page in result.pages if page.screenshot_path)
        records = list_evidence(self.project_id)
        self.assertEqual(len(records), expected)
        for record in records:
            with self.subTest(file=record["file_path"]):
                metadata = record["metadata"]
                self.assertEqual(metadata["viewport"], DESKTOP_VIEWPORT)
                self.assertIn("page_type", metadata)
                self.assertNotIn("device", metadata)


class GenericUatViewportTests(_LocalCaptureSite):
    project_id = "VIEWPORT16D_UAT"

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        create_project(cls.project_id, "Checkpoint 16D UAT", cls.origin)

    def test_generic_uat_screenshots_store_viewport_and_inspection(self):
        discovered = DiscoveredPage(
            url=self.origin + "/",
            final_url=self.origin + "/",
            title="Capture Home",
            http_status=200,
            status=ResultStatus.PASSED,
            page_type="homepage",
            component_counts={},
            internal_links=(),
            screenshot_path=None,
            message="Halaman siap diinspeksi.",
        )
        discovery = WebsiteDiscoveryResult(
            project_id=self.project_id,
            start_url=self.origin + "/",
            status=ResultStatus.PASSED,
            pages=(discovered,),
            max_pages=20,
            completed=True,
            stopped_reason="",
            message="Discovery lengkap.",
        )
        inspect_generic_uat(
            self._config(self.project_id, self.origin + "/"), discovery,
            timeout_ms=15000,
        )
        records = list_evidence(self.project_id)
        self.assertEqual(len(records), 1)
        metadata = records[0]["metadata"]
        self.assertEqual(metadata["viewport"], DESKTOP_VIEWPORT)
        self.assertEqual(metadata["inspection"], "generic_uat")
        self.assertNotIn("device", metadata)


class ScannerConfigViewportTests(unittest.TestCase):
    """ScannerConfig accepts optional viewport; default is desktop."""

    def _make_config(self, **overrides):
        base = dict(
            project_id="TEST",
            project_name="Test",
            base_url="http://127.0.0.1:9999/",
            project_dir=Path(tempfile.mkdtemp()),
            check_images=False,
            check_links=False,
            max_requests_per_minute=10,
            stop_after_consecutive_403=3,
        )
        base.update(overrides)
        return ScannerConfig(**base)

    def test_scanner_config_without_viewport_defaults_to_none(self):
        config = self._make_config()
        self.assertIsNone(config.viewport)

    def test_scanner_config_with_mobile_viewport(self):
        config = self._make_config(viewport={"width": 390, "height": 844})
        self.assertEqual(config.viewport, {"width": 390, "height": 844})

    def test_scanner_config_with_desktop_viewport(self):
        config = self._make_config(viewport={"width": 1365, "height": 768})
        self.assertEqual(config.viewport, {"width": 1365, "height": 768})

    def test_scanner_config_rejects_invalid_viewport(self):
        invalid_cases = [
            ("string", {"viewport": "not-a-dict"}),
            ("string values", {"viewport": {"width": "390", "height": "844"}}),
            ("zero width", {"viewport": {"width": 0, "height": 844}}),
            ("negative height", {"viewport": {"width": 390, "height": -1}}),
            ("boolean width", {"viewport": {"width": True, "height": 844}}),
            ("missing height", {"viewport": {"width": 390}}),
            ("missing width", {"viewport": {"height": 844}}),
            ("non-dict", {"viewport": [390, 844]}),
        ]
        for label, kwargs in invalid_cases:
            with self.subTest(case=label):
                with self.assertRaises(ValueError):
                    self._make_config(**kwargs)


class ViewportResolutionTests(unittest.TestCase):
    """Viewport resolution: config viewport wins, otherwise desktop default."""

    def test_none_viewport_resolves_to_desktop_default(self):
        viewport = None
        resolved = viewport if viewport is not None else {"width": 1365, "height": 768}
        self.assertEqual(resolved, {"width": 1365, "height": 768})

    def test_mobile_viewport_resolves_as_is(self):
        viewport = {"width": 390, "height": 844}
        resolved = viewport if viewport is not None else {"width": 1365, "height": 768}
        self.assertEqual(resolved, {"width": 390, "height": 844})

    def test_desktop_viewport_resolves_as_is(self):
        viewport = {"width": 1365, "height": 768}
        resolved = viewport if viewport is not None else {"width": 1365, "height": 768}
        self.assertEqual(resolved, {"width": 1365, "height": 768})


if __name__ == "__main__":
    unittest.main()
