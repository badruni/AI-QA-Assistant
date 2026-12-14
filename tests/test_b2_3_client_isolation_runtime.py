"""Runtime behavioral verification untuk isolasi multi-klien B2.3.

Membuktikan isolasi lintas klien melalui alur aplikasi yang sebenarnya,
bukan hanya unit test terpisah. Semua tes menggunakan temporary DataRoot
terisolasi (tidak menyentuh DataRoot utama).
"""

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from core import data_paths
from core.client_registry import (
    create_client, get_client, list_clients, update_client_status,
)
from core.project_manager import create_project, get_project, list_projects
from core.data_paths import get_projects_dir
from core.authorization_manager import (
    create_authorization, validate_authorization,
)
from core.logger import _get_client_log_dir, write_project_log
from core.evidence_manager import (
    register_evidence, list_evidence, verify_evidence,
)
from core.evidence_viewer import (
    list_project_evidence, get_evidence_details, resolve_evidence_path,
)
from core.document_manager import (
    create_document, get_document, list_documents,
)
from core import docx_renderer
from core.test_case_model import create_test_case, list_test_cases
from core.test_run_manager import create_test_run, list_test_runs
from core.report_manager import save_inspection_report


class ClientRegistryRuntimeTests(unittest.TestCase):
    """Client registry melalui alur aplikasi nyata."""

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.data_patch = patch.object(data_paths, "DATA_ROOT", self.root)
        self.data_patch.start()
        self.addCleanup(self.data_patch.stop)
        import core.project_manager as project_manager
        self.projects_patch = patch.object(
            project_manager, "PROJECTS_DIR", self.root / "projects"
        )
        self.projects_patch.start()
        self.addCleanup(self.projects_patch.stop)

    def test_create_and_retrieve_client(self):
        c = create_client("alpha", "Client Alpha")
        self.assertEqual(c["status"], "active")
        c2 = get_client("alpha")
        self.assertEqual(c2["client_id"], "alpha")

    def test_duplicate_client_id_rejected(self):
        create_client("alpha", "Client Alpha")
        with self.assertRaises(FileExistsError):
            create_client("alpha", "Client Alpha Lagi")

    def test_invalid_client_id_rejected(self):
        for bad in ("../alpha", "alpha/beta", "alpha\\beta", "", "a b"):
            with self.subTest(client_id=bad):
                with self.assertRaises(ValueError):
                    create_client(bad, "X")

    def test_unknown_client_rejected(self):
        with self.assertRaises(FileNotFoundError):
            get_client("tidak-terdaftar")

    def test_suspended_client_rejected(self):
        create_client("alpha", "Client Alpha")
        update_client_status("alpha", "suspended")
        with self.assertRaises(ValueError):
            _get_client_log_dir("alpha")


class ProjectIsolationRuntimeTests(unittest.TestCase):
    """Isolasi project lintas klien melalui alur aplikasi nyata."""

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.data_patch = patch.object(data_paths, "DATA_ROOT", self.root)
        self.data_patch.start()
        self.addCleanup(self.data_patch.stop)
        import core.project_manager as project_manager
        self.projects_patch = patch.object(
            project_manager, "PROJECTS_DIR", self.root / "projects"
        )
        self.projects_patch.start()
        self.addCleanup(self.projects_patch.stop)

    def _make_project(self, client_id, project_id="SHARED_PROJ"):
        create_client(client_id, f"Klien {client_id}")
        return create_project(
            project_id, f"Project {project_id}", "https://example.com",
            client_id=client_id,
        )

    def test_same_project_id_on_two_clients(self):
        pa = self._make_project("alpha", "SHARED_PROJ")
        pb = self._make_project("beta", "SHARED_PROJ")
        self.assertNotEqual(pa, pb)
        self.assertEqual(Path(pa).parts[-4:], ("clients", "alpha", "projects", "SHARED_PROJ"))
        self.assertEqual(Path(pb).parts[-4:], ("clients", "beta", "projects", "SHARED_PROJ"))

    def test_cross_client_project_lookup_rejected(self):
        self._make_project("alpha", "SHARED_PROJ")
        # Project milik alpha tidak boleh diakses dengan konteks beta.
        with self.assertRaises((FileNotFoundError, ValueError)):
            get_project("SHARED_PROJ", client_id="beta")

    def test_project_not_found_no_legacy_fallback(self):
        self._make_project("alpha", "SHARED_PROJ")
        # client_id yang tidak terdaftar tidak boleh fallback ke legacy.
        with self.assertRaises((FileNotFoundError, ValueError)):
            get_project("SHARED_PROJ", client_id="gamma")

    def test_legacy_project_still_works(self):
        project_dir = create_project("LEGACY", "Legacy", "https://example.com")
        config = get_project("LEGACY")
        self.assertIsNone(config.get("client_id"))
        self.assertEqual(Path(project_dir).parts[-2:], ("projects", "LEGACY"))

    def test_list_projects_per_client(self):
        self._make_project("alpha", "PROJ_A")
        self._make_project("beta", "PROJ_B")
        alpha_projects = list_projects(client_id="alpha")
        beta_projects = list_projects(client_id="beta")
        self.assertEqual(len(alpha_projects), 1)
        self.assertEqual(len(beta_projects), 1)
        self.assertEqual(alpha_projects[0]["project_id"], "PROJ_A")
        self.assertEqual(beta_projects[0]["project_id"], "PROJ_B")


class AuthorizationRuntimeTests(unittest.TestCase):
    """Autorisasi terikat client_id dan project_id."""

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.data_patch = patch.object(data_paths, "DATA_ROOT", self.root)
        self.data_patch.start()
        self.addCleanup(self.data_patch.stop)
        import core.project_manager as project_manager
        self.projects_patch = patch.object(
            project_manager, "PROJECTS_DIR", self.root / "projects"
        )
        self.projects_patch.start()
        self.addCleanup(self.projects_patch.stop)

    def _setup(self):
        create_client("alpha", "A")
        create_client("beta", "B")
        create_project("PROJ", "P", "https://example.com", client_id="alpha")
        create_authorization(
            "PROJ", "https://example.com", "admin", ["frontend", "read_only"],
            "2099-12-31T00:00:00+00:00", admin_access_confirmed=True,
            client_id="alpha",
        )

    def test_cross_client_authorization_rejected(self):
        self._setup()
        allowed, reason = validate_authorization(
            "PROJ", "https://example.com", client_id="beta",
        )
        self.assertFalse(allowed)
        self.assertIn("project_not_found", reason)

    def test_same_client_authorization_allowed(self):
        self._setup()
        allowed, reason = validate_authorization(
            "PROJ", "https://example.com", client_id="alpha",
        )
        self.assertTrue(allowed)

    def test_unknown_client_authorization_rejected(self):
        self._setup()
        allowed, reason = validate_authorization(
            "PROJ", "https://example.com", client_id="gamma",
        )
        self.assertFalse(allowed)
        self.assertEqual(reason, "client_not_found")

    def test_suspended_client_authorization_rejected(self):
        self._setup()
        update_client_status("alpha", "suspended")
        allowed, reason = validate_authorization(
            "PROJ", "https://example.com", client_id="alpha",
        )
        self.assertFalse(allowed)
        self.assertEqual(reason, "client_inactive")


class EvidenceRuntimeTests(unittest.TestCase):
    """Evidence tidak boleh lintas klien."""

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.data_patch = patch.object(data_paths, "DATA_ROOT", self.root)
        self.data_patch.start()
        self.addCleanup(self.data_patch.stop)
        import core.project_manager as project_manager
        self.projects_patch = patch.object(
            project_manager, "PROJECTS_DIR", self.root / "projects"
        )
        self.projects_patch.start()
        self.addCleanup(self.projects_patch.stop)

    def _setup(self):
        create_client("alpha", "A")
        create_client("beta", "B")
        create_project("PROJ", "Project PROJ", "https://example.com", client_id="alpha")
        proj_dir = Path(get_projects_dir("alpha")) / "PROJ"
        evidence_dir = proj_dir / "evidence" / "screenshots"
        evidence_dir.mkdir(parents=True, exist_ok=True)
        img = evidence_dir / "shot.png"
        img.write_bytes(b"alpha-image-data")
        record = register_evidence(
            "PROJ", img, "screenshot", "test_fixture", client_id="alpha",
        )
        return img, record

    def test_cross_client_evidence_list_rejected(self):
        self._setup()
        # Evidence alpha tidak boleh terlihat dari konteks beta
        # (project tidak ada di namespace beta sama sekali).
        alpha_records = list_evidence("PROJ", client_id="alpha")
        with self.assertRaises((FileNotFoundError, KeyError)):
            list_evidence("PROJ", client_id="beta")
        self.assertEqual(len(alpha_records), 1)

    def test_cross_client_evidence_verify_rejected(self):
        img, record = self._setup()
        # Verifikasi evidence alpha dengan client_id beta harus gagal
        # (project tidak ada di namespace beta).
        with self.assertRaises((FileNotFoundError, KeyError)):
            verify_evidence("PROJ", record["evidence_id"], client_id="beta")

    def test_cross_client_evidence_viewer_rejected(self):
        img, record = self._setup()
        with self.assertRaises((FileNotFoundError, KeyError)):
            get_evidence_details("PROJ", record["evidence_id"], client_id="beta")
        with self.assertRaises((FileNotFoundError, KeyError)):
            resolve_evidence_path("PROJ", record["evidence_id"], client_id="beta")

    def test_evidence_integrity_hash_intact(self):
        img, record = self._setup()
        # Hash SHA-256 harus tetap valid.
        self.assertTrue(
            verify_evidence("PROJ", record["evidence_id"], client_id="alpha")
        )
        self.assertEqual(record["sha256"], __import__("hashlib").sha256(b"alpha-image-data").hexdigest())

    def test_path_traversal_rejected(self):
        create_client("alpha", "A")
        create_project("PROJ", "Project PROJ", "https://example.com", client_id="alpha")
        proj_dir = Path(get_projects_dir("alpha")) / "PROJ"
        evidence_dir = proj_dir / "evidence" / "screenshots"
        evidence_dir.mkdir(parents=True, exist_ok=True)
        img = evidence_dir / "shot.png"
        img.write_bytes(b"data")
        record = register_evidence("PROJ", img, "screenshot", "test_fixture", client_id="alpha")
        records = list_evidence("PROJ", client_id="alpha")
        # Manipulasi path ke ../outside.png harus ditolak.
        bad_record = dict(record)
        bad_record["file_path"] = "../outside.png"
        with self.assertRaises(ValueError):
            docx_renderer._verified_image(
                "PROJ", record["evidence_id"], [bad_record], client_id="alpha",
            )


class DocumentRuntimeTests(unittest.TestCase):
    """Dokumen harus berada di namespace klien yang benar."""

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.data_patch = patch.object(data_paths, "DATA_ROOT", self.root)
        self.data_patch.start()
        self.addCleanup(self.data_patch.stop)
        import core.project_manager as project_manager
        self.projects_patch = patch.object(
            project_manager, "PROJECTS_DIR", self.root / "projects"
        )
        self.projects_patch.start()
        self.addCleanup(self.projects_patch.stop)

    def _setup(self):
        create_client("alpha", "A")
        create_project("PROJ", "Project PROJ", "https://example.com", client_id="alpha")

    def test_document_in_client_namespace(self):
        self._setup()
        record = create_document(
            "PROJ", "UAT_Web", "Test Doc",
            {"page_settings": {"orientation": "portrait", "margin_top_mm": 20,
                              "margin_bottom_mm": 20, "margin_left_mm": 20,
                              "margin_right_mm": 20},
             "sections": []},
            client_id="alpha",
        )
        doc_id = record["manifest"]["document_id"]
        # Dokumen harus bisa diambil dengan client_id yang sama.
        fetched = get_document("PROJ", doc_id, client_id="alpha")
        self.assertEqual(fetched["manifest"]["document_id"], doc_id)
        # Dokumen tidak boleh bisa diambil dengan client_id lain.
        with self.assertRaises((FileNotFoundError, ValueError)):
            get_document("PROJ", doc_id, client_id="beta")

    def test_list_documents_per_client(self):
        self._setup()
        create_document(
            "PROJ", "UAT_Web", "Doc Alpha",
            {"page_settings": {"orientation": "portrait", "margin_top_mm": 20,
                              "margin_bottom_mm": 20, "margin_left_mm": 20,
                              "margin_right_mm": 20},
             "sections": []},
            client_id="alpha",
        )
        alpha_docs = list_documents("PROJ", client_id="alpha")
        self.assertEqual(len(alpha_docs), 1)


class TestCaseAndRunRuntimeTests(unittest.TestCase):
    """Test case dan test run harus terisolasi per klien."""

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.data_patch = patch.object(data_paths, "DATA_ROOT", self.root)
        self.data_patch.start()
        self.addCleanup(self.data_patch.stop)
        import core.project_manager as project_manager
        self.projects_patch = patch.object(
            project_manager, "PROJECTS_DIR", self.root / "projects"
        )
        self.projects_patch.start()
        self.addCleanup(self.projects_patch.stop)

    def _setup(self):
        create_client("alpha", "A")
        create_project("PROJ", "Project PROJ", "https://example.com", client_id="alpha")

    def test_test_case_in_client_namespace(self):
        self._setup()
        tc = create_test_case(
            "PROJ", "Test Case Alpha", "Description",
            client_id="alpha",
        )
        self.assertEqual(tc.project_id, "PROJ")
        cases = list_test_cases("PROJ", client_id="alpha")
        self.assertEqual(len(cases), 1)

    def test_test_run_in_client_namespace(self):
        self._setup()
        tc = create_test_case(
            "PROJ", "Test Case Alpha", "Description",
            automation_status="executable", client_id="alpha",
        )
        # Set review status via separate call
        from core.test_case_model import set_test_case_review
        set_test_case_review("PROJ", tc.test_case_id, "approved", reviewer="reviewer", client_id="alpha")
        run = create_test_run("PROJ", [tc.test_case_id], client_id="alpha")
        self.assertEqual(run.project_id, "PROJ")
        runs = list_test_runs("PROJ", client_id="alpha")
        self.assertEqual(len(runs), 1)


class LoggerRuntimeTests(unittest.TestCase):
    """Project log harus masuk ke namespace klien yang benar."""

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.data_patch = patch.object(data_paths, "DATA_ROOT", self.root)
        self.data_patch.start()
        self.addCleanup(self.data_patch.stop)
        import core.project_manager as project_manager
        self.projects_patch = patch.object(
            project_manager, "PROJECTS_DIR", self.root / "projects"
        )
        self.projects_patch.start()
        self.addCleanup(self.projects_patch.stop)

    def test_project_log_in_client_namespace(self):
        create_client("alpha", "A")
        create_project("PROJ", "Project PROJ", "https://example.com", client_id="alpha")
        write_project_log(
            "PROJ", "INFO", "aktivitas", "penjelasan", client_id="alpha",
        )
        log_dir = _get_client_log_dir("alpha") / "PROJ" / "logs"
        self.assertTrue(any(log_dir.glob("project_log_*.txt")))

    def test_logger_rejects_invalid_client(self):
        with self.assertRaises(ValueError):
            write_project_log("PROJ", "INFO", "aktivitas", "penjelasan", client_id="../alpha")

    def test_logger_rejects_suspended_client(self):
        create_client("alpha", "A")
        update_client_status("alpha", "suspended")
        with self.assertRaises(ValueError):
            write_project_log("PROJ", "INFO", "aktivitas", "penjelasan", client_id="alpha")


class ReportRuntimeTests(unittest.TestCase):
    """Laporan inspeksi harus disimpan di namespace klien yang benar."""

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.data_patch = patch.object(data_paths, "DATA_ROOT", self.root)
        self.data_patch.start()
        self.addCleanup(self.data_patch.stop)
        import core.project_manager as project_manager
        self.projects_patch = patch.object(
            project_manager, "PROJECTS_DIR", self.root / "projects"
        )
        self.projects_patch.start()
        self.addCleanup(self.projects_patch.stop)

    def test_report_in_client_namespace(self):
        create_client("alpha", "A")
        create_project("PROJ", "Project PROJ", "https://example.com", client_id="alpha")
        result = type("R", (), {
            "project_id": "PROJ", "status": type("S", (), {"value": "completed"})(),
            "homepage": type("H", (), {"http_status": 200, "page_title": "Test", "final_url": "https://example.com", "status": type("SS", (), {"value": "ok"})(), "message": "ok", "screenshot_path": None})(),
            "image_status": None, "image_results": [], "image_message": "",
            "link_status": None, "link_results": [], "link_message": "",
            "stopped_reason": None, "evidence_ids": [],
        })()
        report_path = save_inspection_report(
            "PROJ", "frontend_qa", result, client_id="alpha",
        )
        path_parts = Path(report_path).parts
        self.assertIn("clients", path_parts)
        self.assertIn("alpha", path_parts)
        self.assertIn("projects", path_parts)
        self.assertIn("PROJ", path_parts)
        self.assertIn("reports", path_parts)
        self.assertTrue(report_path.exists())


class RuntimeApplicationFlowTests(unittest.TestCase):
    """Alur aplikasi lengkap: pilih klien → pilih project → operasi project."""

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.data_patch = patch.object(data_paths, "DATA_ROOT", self.root)
        self.data_patch.start()
        self.addCleanup(self.data_patch.stop)
        import core.project_manager as project_manager
        self.projects_patch = patch.object(
            project_manager, "PROJECTS_DIR", self.root / "projects"
        )
        self.projects_patch.start()
        self.addCleanup(self.projects_patch.stop)

    def test_full_client_isolation_flow(self):
        """Alur: buat klien alpha dan beta → project sama ID → isolasi terjamin."""
        # 1. Buat klien alpha dan beta
        create_client("alpha", "Client Alpha")
        create_client("beta", "Client Beta")

        # 2. Buat project hanya di namespace alpha (bukan di beta)
        proj_alpha = create_project(
            "SAME_ID", "Project Alpha", "https://alpha.example.com",
            client_id="alpha",
        )

        # 3. Project alpha tidak boleh diakses dengan konteks beta
        # (project tidak ada di namespace beta sama sekali)
        with self.assertRaises((FileNotFoundError, ValueError)):
            get_project("SAME_ID", client_id="beta")

        # 4. Buat project dengan ID yang sama di namespace beta (project terpisah)
        proj_beta = create_project(
            "SAME_ID", "Project Beta", "https://beta.example.com",
            client_id="beta",
        )
        self.assertNotEqual(proj_alpha, proj_beta)

        # 5. Authorization alpha tidak boleh digunakan oleh beta
        create_authorization(
            "SAME_ID", "https://alpha.example.com", "admin",
            ["frontend", "read_only"], "2099-12-31T00:00:00+00:00",
            admin_access_confirmed=True, client_id="alpha",
        )
        allowed, reason = validate_authorization(
            "SAME_ID", "https://alpha.example.com", client_id="beta",
        )
        self.assertFalse(allowed)

        # 7. Authorization beta tidak boleh digunakan oleh alpha
        create_authorization(
            "SAME_ID", "https://beta.example.com", "admin",
            ["frontend", "read_only"], "2099-12-31T00:00:00+00:00",
            admin_access_confirmed=True, client_id="beta",
        )
        allowed, reason = validate_authorization(
            "SAME_ID", "https://beta.example.com", client_id="alpha",
        )
        self.assertFalse(allowed)

        # 8. Evidence di namespace alpha tidak boleh dilihat oleh beta
        proj_dir_alpha = Path(get_projects_dir("alpha")) / "SAME_ID"
        evidence_dir = proj_dir_alpha / "evidence" / "screenshots"
        evidence_dir.mkdir(parents=True, exist_ok=True)
        img = evidence_dir / "shot.png"
        img.write_bytes(b"alpha-evidence")
        record = register_evidence(
            "SAME_ID", img, "screenshot", "test_fixture", client_id="alpha",
        )
        with self.assertRaises(KeyError):
            verify_evidence("SAME_ID", record["evidence_id"], client_id="beta")

        # 9. Client suspended tidak boleh menjalankan operasi path resolution
        update_client_status("alpha", "suspended")
        from core.project_manager import get_project_directory
        with self.assertRaises(ValueError):
            get_project_directory("SAME_ID", client_id="alpha")


if __name__ == "__main__":
    unittest.main()
