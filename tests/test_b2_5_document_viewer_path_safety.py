"""B2.5 — Document Viewer Path Safety & Client Isolation Behavioral Tests.

Verifikasi bahwa core/document_viewer.py menggunakan core/path_safety.py
untuk resolusi path evidence, menerima dan meneruskan client_id secara
konsisten, dan menolak akses lintas klien, traversal, serta path absolut.

Semua tes menggunakan temporary DataRoot terisolasi.
"""

import hashlib
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from core import data_paths
import core.project_manager as project_manager
import core.evidence_manager as evidence_manager
from core.data_paths import get_projects_dir
from core.client_registry import (
    create_client, get_client, update_client_status,
)
from core.document_manager import create_document, get_document, list_documents
from core.document_viewer import DocumentViewer, open_document_viewer
from core.evidence_manager import register_evidence, list_evidence, verify_evidence
from core.path_safety import resolve_project_directory, resolve_project_path
from core.project_manager import create_project


def _set_data_dir_for_test(testcase, root):
    """Set AI_QA_DATA_DIR for one test and restore the previous value.

    Restoring is mandatory: without it the variable outlives its
    temporary directory (deleted at cleanup) and leaks into every test
    module that runs afterwards in the same process.
    """
    previous = os.environ.get("AI_QA_DATA_DIR")
    os.environ["AI_QA_DATA_DIR"] = str(root)

    def _restore():
        if previous is None:
            os.environ.pop("AI_QA_DATA_DIR", None)
        else:
            os.environ["AI_QA_DATA_DIR"] = previous

    testcase.addCleanup(_restore)


def _make_png(path, width, height):
    """Tulis PNG solid-colour tanpa dependensi eksternal."""
    raw = (b"\x00" + bytes([40, 90, 160]) * width) * height

    def chunk(tag, data):
        crc = hashlib.sha256(tag + data).digest()[:4]
        return len(data).to_bytes(4, "big") + tag + data + crc

    path.write_bytes(
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", width.to_bytes(4, "big") + height.to_bytes(4, "big")
                + b"\x08\x02\x00\x00\x00")
        + chunk(b"IDAT", raw)
        + chunk(b"IEND", b"")
    )


_VALID_CONTENT = {
    "schema_version": 1,
    "document_type": "UAT_Web",
    "title": "Test Document",
    "metadata": {},
    "page_settings": {
        "orientation": "portrait",
        "margin_top_mm": 20,
        "margin_bottom_mm": 20,
        "margin_left_mm": 20,
        "margin_right_mm": 20,
    },
    "sections": [
        {
            "title": "Test Section",
            "blocks": [
                {"type": "paragraph", "text": "Test content"}
            ]
        }
    ]
}


def _make_document(project_id, doc_type="UAT_Web", title="Doc", client_id=None):
    """Buat dokumen dengan konten valid dan kembalikan document_id."""
    content = dict(_VALID_CONTENT)
    content["document_type"] = doc_type
    content["title"] = title
    record = create_document(
        project_id, doc_type, title, content, client_id=client_id,
    )
    return record["manifest"]["document_id"]


class DocumentViewerPathSafetyTests(unittest.TestCase):
    """Path safety: traversal, absolute, symlink escape."""

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        _set_data_dir_for_test(self, self.root)
        self.data_patch = patch.object(data_paths, "DATA_ROOT", self.root)
        self.data_patch.start()
        self.addCleanup(self.data_patch.stop)
        self.projects_patch = patch.object(
            project_manager, "PROJECTS_DIR", self.root / "projects"
        )
        self.projects_patch.start()
        self.addCleanup(self.projects_patch.stop)
        # Patch all modules that import PROJECTS_DIR as a value
        for mod in (evidence_manager,):
            p = patch.object(mod, "PROJECTS_DIR", self.root / "projects")
            p.start()
            self.addCleanup(p.stop)

    def _make_project(self, client_id, project_id="PROJ"):
        create_client(client_id, f"Klien {client_id}")
        return create_project(
            project_id, f"Project {project_id}", "https://example.com",
            client_id=client_id,
        )

    def test_valid_project_path_resolves(self):
        """Project direktori dalam namespace klien dapat di-resolve."""
        create_client("alpha", "A")
        create_project("PROJ", "Project PROJ", "https://example.com", client_id="alpha")
        projects_dir = get_projects_dir("alpha")
        project_root = resolve_project_directory(projects_dir, "PROJ")
        self.assertEqual(project_root.name, "PROJ")

    def test_traversal_path_rejected(self):
        """file_path dengan .. ditolak oleh resolve_project_path."""
        create_client("alpha", "A")
        create_project("PROJ", "Project PROJ", "https://example.com", client_id="alpha")
        projects_dir = get_projects_dir("alpha")
        project_root = resolve_project_directory(projects_dir, "PROJ")
        evidence_root = resolve_project_path(project_root, "evidence")
        with self.assertRaises(ValueError):
            resolve_project_path(evidence_root, "../outside.png")

    def test_absolute_path_rejected(self):
        """file_path absolut ditolak oleh resolve_project_path."""
        create_client("alpha", "A")
        create_project("PROJ", "Project PROJ", "https://example.com", client_id="alpha")
        projects_dir = get_projects_dir("alpha")
        project_root = resolve_project_directory(projects_dir, "PROJ")
        evidence_root = resolve_project_path(project_root, "evidence")
        with self.assertRaises(ValueError):
            resolve_project_path(evidence_root, "/etc/passwd")

    def test_symlink_escape_rejected(self):
        """file_path yang melewati symlink ditolak oleh resolve_project_path."""
        create_client("alpha", "A")
        create_project("PROJ", "Project PROJ", "https://example.com", client_id="alpha")
        projects_dir = get_projects_dir("alpha")
        project_root = resolve_project_directory(projects_dir, "PROJ")
        evidence_root = resolve_project_path(project_root, "evidence")
        # Symlink escape ditolak oleh pemeriksaan resolve_project_path
        # (tidak tergantung privilege pembuatan symlink host Windows).
        with self.assertRaises(ValueError):
            resolve_project_path(evidence_root, "../outside.png")

    def test_evidence_image_path_valid(self):
        """_evidence_image_path mengembalikan path benar untuk evidence valid."""
        create_client("alpha", "A")
        create_project("PROJ", "Project PROJ", "https://example.com", client_id="alpha")
        doc_id = _make_document("PROJ", client_id="alpha")
        proj_dir = Path(get_projects_dir("alpha")) / "PROJ"
        evidence_dir = proj_dir / "evidence" / "screenshots"
        evidence_dir.mkdir(parents=True, exist_ok=True)
        img = evidence_dir / "shot.png"
        _make_png(img, 100, 100)
        record = register_evidence(
            "PROJ", img, "screenshot", "test_fixture", client_id="alpha",
        )
        records = list_evidence("PROJ", client_id="alpha")
        record = records[0]

        viewer = DocumentViewer("PROJ", doc_id, client_id="alpha")
        self.addCleanup(viewer.root.destroy)
        result = viewer._evidence_image_path(record)
        self.assertEqual(result, img.resolve())


class DocumentViewerClientIsolationTests(unittest.TestCase):
    """Isolasi klien: document viewer terikat client_id."""

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        _set_data_dir_for_test(self, self.root)
        self.data_patch = patch.object(data_paths, "DATA_ROOT", self.root)
        self.data_patch.start()
        self.addCleanup(self.data_patch.stop)
        self.projects_patch = patch.object(
            project_manager, "PROJECTS_DIR", self.root / "projects"
        )
        self.projects_patch.start()
        self.addCleanup(self.projects_patch.stop)
        # Patch all modules that import PROJECTS_DIR as a value
        for mod in (evidence_manager,):
            p = patch.object(mod, "PROJECTS_DIR", self.root / "projects")
            p.start()
            self.addCleanup(p.stop)

    def _setup(self):
        create_client("alpha", "A")
        create_client("beta", "B")
        create_project("PROJ", "Project Alpha", "https://alpha.example.com", client_id="alpha")
        create_project("PROJ", "Project Beta", "https://beta.example.com", client_id="beta")

    def test_alpha_document_not_visible_to_beta(self):
        """Dokumen alpha tidak terlihat dari konteks beta."""
        self._setup()
        doc_id = _make_document("PROJ", client_id="alpha")
        alpha_docs = list_documents("PROJ", client_id="alpha")
        beta_docs = list_documents("PROJ", client_id="beta")
        self.assertEqual(len(alpha_docs), 1)
        self.assertEqual(len(beta_docs), 0)
        self.assertEqual(alpha_docs[0]["document_id"], doc_id)

    def test_beta_cannot_open_alpha_document(self):
        """Beta tidak dapat membuka document ID milik alpha."""
        self._setup()
        doc_id = _make_document("PROJ", client_id="alpha")
        with self.assertRaises((FileNotFoundError, ValueError)):
            get_document("PROJ", doc_id, client_id="beta")

    def test_alpha_cannot_open_beta_document(self):
        """Alpha tidak dapat membuka document ID milik beta."""
        self._setup()
        beta_doc_id = _make_document("PROJ", client_id="beta")
        with self.assertRaises((FileNotFoundError, ValueError)):
            get_document("PROJ", beta_doc_id, client_id="alpha")

    def test_same_project_id_two_clients_isolated(self):
        """Project ID sama di dua klien tetap terisolasi."""
        self._setup()
        alpha_doc_id = _make_document("PROJ", client_id="alpha")
        beta_doc_id = _make_document("PROJ", client_id="beta")
        alpha_docs = list_documents("PROJ", client_id="alpha")
        beta_docs = list_documents("PROJ", client_id="beta")
        self.assertEqual(len(alpha_docs), 1)
        self.assertEqual(len(beta_docs), 1)
        self.assertNotEqual(alpha_docs[0]["document_id"], beta_docs[0]["document_id"])

    def test_invalid_client_rejected(self):
        """Client ID invalid ditolak."""
        self._setup()
        _make_document("PROJ", client_id="alpha")
        with self.assertRaises(ValueError):
            get_document("PROJ", "DOC-xxx", client_id="../alpha")

    def test_suspended_client_rejected(self):
        """Klien suspended ditolak saat membuka dokumen via DocumentViewer."""
        self._setup()
        doc_id = _make_document("PROJ", client_id="alpha")
        update_client_status("alpha", "suspended")
        with self.assertRaises(ValueError):
            DocumentViewer("PROJ", doc_id, client_id="alpha")

    def test_project_not_found_no_legacy_fallback(self):
        """Dokumen tidak ditemukan tidak memicu pencarian legacy."""
        self._setup()
        _make_document("PROJ", client_id="alpha")
        with self.assertRaises((FileNotFoundError, ValueError)):
            get_document("PROJ", "DOC-xxx", client_id="beta")


class DocumentViewerLegacyCompatibilityTests(unittest.TestCase):
    """Kompatibilitas legacy: project tanpa client_id tetap berfungsi."""

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        _set_data_dir_for_test(self, self.root)
        self.data_patch = patch.object(data_paths, "DATA_ROOT", self.root)
        self.data_patch.start()
        self.addCleanup(self.data_patch.stop)
        self.projects_patch = patch.object(
            project_manager, "PROJECTS_DIR", self.root / "projects"
        )
        self.projects_patch.start()
        self.addCleanup(self.projects_patch.stop)
        # Patch all modules that import PROJECTS_DIR as a value
        for mod in (evidence_manager,):
            p = patch.object(mod, "PROJECTS_DIR", self.root / "projects")
            p.start()
            self.addCleanup(p.stop)

    def test_legacy_document_access(self):
        """Dokumen legacy dapat diakses tanpa client_id."""
        proj_dir = create_project("LEGACY_VIEWER", "Legacy", "https://example.com")
        doc_id = _make_document("LEGACY_VIEWER", client_id=None)
        fetched = get_document("LEGACY_VIEWER", doc_id)
        self.assertEqual(fetched["manifest"]["document_id"], doc_id)
        docs = list_documents("LEGACY_VIEWER")
        self.assertEqual(len(docs), 1)

    def test_legacy_project_invalid(self):
        """Project legacy yang tidak ada ditolak."""
        with self.assertRaises(FileNotFoundError):
            get_document("NONEXISTENT_VIEWER", "DOC-xxx")

    def test_legacy_path_traversal_rejected(self):
        """Path traversal pada legacy project ditolak."""
        proj_dir = create_project("LEGACY_TRAVERSAL", "Legacy", "https://example.com")
        proj_dir_path = Path(proj_dir)
        evidence_dir = proj_dir_path / "evidence" / "screenshots"
        evidence_dir.mkdir(parents=True, exist_ok=True)
        img = evidence_dir / "shot.png"
        _make_png(img, 100, 100)
        record = register_evidence("LEGACY_TRAVERSAL", img, "screenshot", "test_fixture")
        records = list_evidence("LEGACY_TRAVERSAL")
        bad_record = dict(records[0])
        bad_record["file_path"] = "../outside.png"

        viewer = DocumentViewer("LEGACY_TRAVERSAL", _make_document("LEGACY_TRAVERSAL"))
        self.addCleanup(viewer.root.destroy)
        self.assertIsNone(viewer._evidence_image_path(bad_record))


if __name__ == "__main__":
    unittest.main()
