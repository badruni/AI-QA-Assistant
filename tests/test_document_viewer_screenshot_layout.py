"""Regression tests for screenshot orientation and UAT preview sizing (16C).

The pure layout tests need no display. The preview tests open the real
``DocumentViewer`` against a throwaway project so the reserved page slot and
the drawn image are checked together; they skip when Tk has no session.
"""
import atexit
import contextlib
import io
import os
import shutil
import struct
import tempfile
import unittest
import uuid
import zlib
from pathlib import Path

_ORIGINAL_DATA_DIR = os.environ.get("AI_QA_DATA_DIR")
_UNDER_RUNNER = os.environ.get("AI_QA_TEST_RUNNER_ACTIVE") == "1"
_OWN_TEMP = None
if not _UNDER_RUNNER:
    _OWN_TEMP = Path(tempfile.mkdtemp(prefix="document_viewer_16c_test_"))
    os.environ["AI_QA_DATA_DIR"] = str(_OWN_TEMP)


def _cleanup():
    if _UNDER_RUNNER:
        return
    if _ORIGINAL_DATA_DIR is None:
        os.environ.pop("AI_QA_DATA_DIR", None)
    else:
        os.environ["AI_QA_DATA_DIR"] = _ORIGINAL_DATA_DIR
    if _OWN_TEMP is not None:
        shutil.rmtree(_OWN_TEMP, ignore_errors=True)


atexit.register(_cleanup)

from core import document_viewer  # noqa: E402
from core.document_viewer import (  # noqa: E402
    CAPTION_RESERVE, CONTENT_BOTTOM, CONTENT_W, IMAGE_BOX_H, MARGIN_TOP, PAGE_W,
    PORTRAIT_IMAGE_W, image_layout,
)
from core.document_manager import create_document, get_document  # noqa: E402
from core.evidence_manager import register_evidence  # noqa: E402
from core.project_manager import PROJECTS_DIR, create_project  # noqa: E402

FIXTURES = (
    ("desktop", 1365, 768, {"viewport": "1365x768"}),
    ("mobile", 390, 844, {"viewport": "390x844"}),
    ("desktop_fullpage", 1365, 2400, {"viewport": "1365x768"}),
    ("portrait_unknown", 800, 1600, {}),
)


def make_png(path, width, height):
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


class ScreenshotLayoutTests(unittest.TestCase):
    """Pure orientation/layout decisions; no Tk session required."""

    def test_desktop_viewport_uses_landscape_layout(self):
        layout = image_layout({"viewport": "1365x768"}, 1365, 768)
        self.assertEqual(layout["orientation"], "landscape")
        self.assertGreater(layout["width"], layout["height"])
        self.assertGreaterEqual(layout["width"], 600)
        self.assertLessEqual(layout["width"], CONTENT_W)

    def test_browser_emulation_viewport_is_read_from_metadata(self):
        viewport = {"width": 390, "height": 844}
        for metadata in (
            {"viewport": viewport},
            {"viewport": (390, 844)},
            {"viewport": "390 x 844"},
            {"viewport_width": 390, "viewport_height": 844},
        ):
            with self.subTest(metadata=metadata):
                layout = image_layout(metadata, 1365, 768)
                self.assertEqual(layout["orientation"], "portrait")

    def test_mobile_viewport_uses_portrait_layout(self):
        layout = image_layout({"viewport": "390x844"}, 390, 844)
        self.assertEqual(layout["orientation"], "portrait")
        self.assertGreater(layout["height"], layout["width"])
        self.assertLessEqual(layout["width"], PORTRAIT_IMAGE_W)
        self.assertGreaterEqual(layout["height"], 600)

    def test_missing_metadata_falls_back_to_image_dimensions(self):
        landscape = image_layout(None, 1365, 768)
        portrait = image_layout({}, 800, 1600)
        self.assertEqual(landscape["orientation"], "landscape")
        self.assertEqual(portrait["orientation"], "portrait")
        self.assertEqual(landscape, image_layout({"viewport": "1365x768"}, 1365, 768))

    def test_malformed_metadata_does_not_invent_a_device(self):
        for metadata in (
            {"viewport": "not-a-size"},
            {"viewport": "0x900"},
            {"viewport": {"width": "x", "height": 1}},
            {"viewport": (390,)},
            "not-a-dict",
        ):
            with self.subTest(metadata=metadata):
                layout = image_layout(metadata, 1365, 768)
                self.assertEqual(layout["orientation"], "landscape")

    def test_square_image_is_not_classified_as_desktop_or_mobile(self):
        layout = image_layout(None, 500, 500)
        self.assertIsNone(layout["orientation"])
        self.assertEqual((layout["width"], layout["height"]), (500, 500))

    def test_aspect_ratio_is_preserved(self):
        for name, width, height, metadata in FIXTURES:
            with self.subTest(fixture=name):
                layout = image_layout(metadata, width, height)
                original = width / height
                drawn = layout["width"] / layout["height"]
                self.assertLess(abs(drawn - original) / original, 0.01)

    def test_layout_never_exceeds_the_page_content_box(self):
        for name, width, height, metadata in FIXTURES:
            with self.subTest(fixture=name):
                layout = image_layout(metadata, width, height)
                self.assertLessEqual(layout["width"], CONTENT_W)
                self.assertLessEqual(layout["height"], IMAGE_BOX_H)
                self.assertGreaterEqual(layout["width"], 1)

    def test_small_images_are_not_upscaled(self):
        layout = image_layout({}, 200, 120)
        self.assertEqual((layout["width"], layout["height"]), (200, 120))

    def test_tall_evidence_still_leaves_room_for_its_caption(self):
        layout = image_layout({"viewport": "390x844"}, 390, 8000)
        self.assertLessEqual(layout["height"], IMAGE_BOX_H)
        self.assertLessEqual(
            MARGIN_TOP + layout["height"] + CAPTION_RESERVE, CONTENT_BOTTOM
        )

    def test_preview_window_zoom_fits_small_screens(self):
        fit_zoom = document_viewer.DocumentViewer._fit_zoom
        self.assertEqual(fit_zoom(1100), 100)
        self.assertEqual(fit_zoom(1920), 100)
        for window_width in (640, 780, 900):
            with self.subTest(window_width=window_width):
                zoom = fit_zoom(window_width)
                self.assertGreaterEqual(zoom, 60)
                self.assertLessEqual(zoom * PAGE_W / 100, window_width - 60)


class DocumentViewerScreenshotTests(unittest.TestCase):
    """End-to-end preview layout with real evidence files in a temp project."""

    project_id = f"VIEWER16C_ISO_{uuid.uuid4().hex[:8]}"
    _project_dir = None
    _project_created = False

    @classmethod
    def setUpClass(cls):
        import tkinter as tk

        try:
            probe = tk.Tk()
            probe.destroy()
        except Exception as error:  # pragma: no cover - environment dependent
            raise unittest.SkipTest(
                f"Sesi Tk tidak tersedia untuk preview: {type(error).__name__}"
            )

        create_project(cls.project_id, "Checkpoint 16C preview",
                       "http://127.0.0.1:9999")
        cls._project_created = True
        cls._project_dir = PROJECTS_DIR / cls.project_id
        cls.evidence_dir = cls._project_dir / "evidence"
        cls.evidence_dir.mkdir(parents=True, exist_ok=True)
        cls.evidence = {}
        blocks = []
        for name, width, height, metadata in FIXTURES:
            path = cls.evidence_dir / f"{name}.png"
            make_png(path, width, height)
            record = register_evidence(
                project_id=cls.project_id,
                file_path=path,
                evidence_type="screenshot",
                source="checkpoint_16c_test",
                page_url=f"http://127.0.0.1:9999/{name}",
                title=name,
                metadata=metadata,
            )
            cls.evidence[name] = record["evidence_id"]
            blocks.append({"type": "paragraph", "text": f"Sebelum {name}"})
            blocks.append({
                "type": "image",
                "evidence_id": record["evidence_id"],
                "caption": f"Caption {name}",
                "alt": name,
            })
            blocks.append({"type": "paragraph", "text": f"Sesudah {name}"})

        record = create_document(
            project_id=cls.project_id,
            document_type="UAT",
            title="Checkpoint 16C preview",
            content={
                "schema_version": 1,
                "document_type": "UAT",
                "title": "Checkpoint 16C preview",
                "metadata": {},
                "page_settings": {"size": "A4", "orientation": "portrait"},
                "sections": [{"id": "s1", "title": "Evidence", "blocks": blocks}],
            },
        )
        cls.document_id = record["manifest"]["document_id"]

    @classmethod
    def tearDownClass(cls):
        # Hanya hapus direktori yang benar-benar dibuat oleh test ini,
        # dan hanya jika path berada di bawah PROJECTS_DIR aktif serta
        # bukan symlink/junction.
        if not cls._project_created or cls._project_dir is None:
            cls._project_dir = None
            cls._project_created = False
            return
        try:
            # Cek symlink/junction pada path asli sebelum resolusi,
            # agar tidak mengikuti symlink menuju target luar lingkungan test.
            if cls._project_dir.is_symlink() or getattr(
                cls._project_dir, "is_junction", lambda: False
            )():
                cls._project_dir = None
                cls._project_created = False
                return

            resolved = cls._project_dir.resolve()
            projects_root = PROJECTS_DIR.resolve()

            # Root itu sendiri tidak boleh menjadi target cleanup.
            if resolved == projects_root:
                cls._project_dir = None
                cls._project_created = False
                return

            # Containment harus divalidasi melalui operasi path,
            # bukan string prefix, untuk menghindari path traversal.
            try:
                resolved.relative_to(projects_root)
            except ValueError:
                cls._project_dir = None
                cls._project_created = False
                return

            # Setelah semua validasi lulus, hapus direktori yang dibuat test.
            shutil.rmtree(cls._project_dir, ignore_errors=True)
        except (OSError, ValueError):
            # Jika validasi gagal (path tidak valid, symlink, dll.),
            # jangan menghapus resource tersebut.
            pass
        finally:
            cls._project_dir = None
            cls._project_created = False

    def setUp(self):
        self.viewer = document_viewer.DocumentViewer(self.project_id, self.document_id)
        self.viewer.root.withdraw()

    def tearDown(self):
        try:
            self.viewer.root.destroy()
        except Exception:
            pass

    def _image_op(self, fixture):
        evidence_id = self.evidence[fixture]
        for index, operations in enumerate(self.viewer.pages):
            for op in operations:
                if op.get("kind") == "image" and op["evidence_id"] == evidence_id:
                    return index, op
        self.fail(f"Image block for {fixture} was not paginated.")

    def _drawn_size(self, page_index, zoom=100):
        self.viewer.zoom_percent = zoom
        self.viewer.page_index = page_index
        with contextlib.redirect_stdout(io.StringIO()):
            self.viewer._draw_page()
        sizes = []
        for item in self.viewer.canvas.find_all():
            if self.viewer.canvas.type(item) == "image":
                x1, y1, x2, y2 = self.viewer.canvas.bbox(item)
                sizes.append((x2 - x1, y2 - y1))
        return sizes

    def test_desktop_screenshot_gets_a_large_landscape_slot(self):
        _, op = self._image_op("desktop")
        self.assertEqual(op["orientation"], "landscape")
        self.assertGreater(op["width"], op["height"])
        self.assertGreaterEqual(op["width"], 600)
        self.assertLessEqual(op["width"], CONTENT_W)

    def test_mobile_screenshot_gets_a_portrait_slot(self):
        _, op = self._image_op("mobile")
        self.assertEqual(op["orientation"], "portrait")
        self.assertGreater(op["height"], op["width"])
        self.assertLessEqual(op["width"], PORTRAIT_IMAGE_W)
        self.assertGreaterEqual(op["height"], 600)

    def test_drawn_image_fills_its_reserved_slot_without_overflow(self):
        for fixture in ("desktop", "mobile", "desktop_fullpage"):
            with self.subTest(fixture=fixture):
                page_index, op = self._image_op(fixture)
                sizes = self._drawn_size(page_index)
                self.assertIn((op["width"], op["height"]), sizes)
                self.assertLessEqual(op["width"], CONTENT_W)
                self.assertLessEqual(op["height"], IMAGE_BOX_H)

    def test_preview_zoom_keeps_the_image_proportional(self):
        page_index, op = self._image_op("desktop")
        sizes = self._drawn_size(page_index, zoom=150)
        self.assertEqual(self.viewer.zoom_percent, 150)
        expected_ratio = 1365 / 768
        self.assertTrue(sizes)
        for width, height in sizes:
            self.assertLess(abs(width / height - expected_ratio) / expected_ratio, 0.02)

    def test_evidence_files_are_not_modified(self):
        import hashlib

        before = {}
        for path in sorted(self.evidence_dir.glob("*.png")):
            before[path.name] = hashlib.sha256(path.read_bytes()).hexdigest()

        page_index, _ = self._image_op("desktop")
        self._drawn_size(page_index)

        after = {}
        for path in sorted(self.evidence_dir.glob("*.png")):
            after[path.name] = hashlib.sha256(path.read_bytes()).hexdigest()
        self.assertEqual(before, after)

    def test_preview_does_not_modify_the_document(self):
        before = get_document(self.project_id, self.document_id)
        self._drawn_size(self._image_op("mobile")[0])
        after = get_document(self.project_id, self.document_id)

        self.assertEqual(
            before["version"]["content_sha256"],
            after["version"]["content_sha256"],
        )
        self.assertEqual(before["manifest"]["current_version"],
                         after["manifest"]["current_version"])

    def test_missing_evidence_still_renders_a_placeholder(self):
        blocks = [{"type": "image", "evidence_id": "EV-does-not-exist",
                   "caption": "Hilang", "alt": "missing"}]
        record = create_document(
            project_id=self.project_id,
            document_type="UAT",
            title="Checkpoint 16C missing evidence",
            content={
                "schema_version": 1,
                "document_type": "UAT",
                "title": "Checkpoint 16C missing evidence",
                "metadata": {},
                "page_settings": {"size": "A4", "orientation": "portrait"},
                "sections": [{"id": "s1", "title": "Evidence", "blocks": blocks}],
            },
        )
        viewer = document_viewer.DocumentViewer(
            self.project_id, record["manifest"]["document_id"]
        )
        try:
            viewer.root.withdraw()
            viewer.page_index = len(viewer.pages) - 1
            viewer._draw_page()
        finally:
            viewer.root.destroy()


if __name__ == "__main__":
    unittest.main()
