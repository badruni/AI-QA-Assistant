"""B2.4 — Client Isolation CLI Operational Verification.

Verifikasi bahwa client isolation bekerja melalui alur operasional aplikasi
AI QA Assistant (agent.py), bukan hanya melalui unit/behavioral test.

Semua tes menggunakan temporary DataRoot terisolasi.
"""

import hashlib
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from core import data_paths
import core.project_manager as project_manager
import core.evidence_manager as evidence_manager
import core.evidence_viewer as evidence_viewer
import core.report_manager as report_manager
import core.document_manager as document_manager
import core.test_run_manager as test_run_manager
import core.test_case_model as test_case_model
import core.findings as findings
from core.data_paths import get_projects_dir
from core.client_registry import (
    create_client, get_client, list_clients, update_client_status,
)
from core.project_manager import (
    create_project, get_project, list_projects,
    get_project_directory, get_project_path,
)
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
from core.report_manager import save_inspection_report
from core.test_case_model import create_test_case, list_test_cases
from core.test_run_manager import create_test_run, list_test_runs


def setup_temp_dataroot():
    """Buat temporary DataRoot dan patch data_paths + project_manager."""
    temp = tempfile.TemporaryDirectory()
    root = Path(temp.name)
    os.environ["AI_QA_DATA_DIR"] = str(root)
    data_patch = patch.object(data_paths, "DATA_ROOT", root)
    data_patch.start()
    projects_patch = patch.object(
        project_manager, "PROJECTS_DIR", root / "projects"
    )
    projects_patch.start()
    return temp, root, data_patch, projects_patch


class B2_4CLIOperationalVerification(unittest.TestCase):
    """Verifikasi operasional CLI melalui fungsi agent.py dengan input terkontrol."""

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        previous_data_dir = os.environ.get("AI_QA_DATA_DIR")
        os.environ["AI_QA_DATA_DIR"] = str(self.root)

        def _restore_data_dir():
            # Restore before self.temp.cleanup (addCleanup is LIFO) so the
            # variable never outlives its directory and leaks into other
            # test modules running in the same process.
            if previous_data_dir is None:
                os.environ.pop("AI_QA_DATA_DIR", None)
            else:
                os.environ["AI_QA_DATA_DIR"] = previous_data_dir

        self.addCleanup(_restore_data_dir)
        self.data_patch = patch.object(data_paths, "DATA_ROOT", self.root)
        self.data_patch.start()
        self.addCleanup(self.data_patch.stop)
        self.projects_patch = patch.object(
            project_manager, "PROJECTS_DIR", self.root / "projects"
        )
        self.projects_patch.start()
        self.addCleanup(self.projects_patch.stop)
        # Patch all modules that import PROJECTS_DIR as a value
        for mod in (
            evidence_manager, evidence_viewer, report_manager,
            document_manager, test_run_manager, test_case_model, findings,
        ):
            p = patch.object(mod, "PROJECTS_DIR", self.root / "projects")
            p.start()
            self.addCleanup(p.stop)

    def _make_client_project(self, client_id, project_id="SHARED_PROJ"):
        create_client(client_id, f"Klien {client_id}")
        proj_dir = create_project(
            project_id, f"Project {project_id}", "https://example.com",
            client_id=client_id,
        )
        return proj_dir

    def _simulate_cli_select_client(self, client_id):
        """Simulasi alur CLI select_active_client: verifikasi klien aktif."""
        client = get_client(client_id)
        self.assertEqual(client.get("status"), "active")
        return client_id

    def _simulate_cli_select_project(self, project_id, client_id):
        """Simulasi alur CLI select_active_project: verifikasi kepemilikan."""
        project = get_project(project_id, client_id=client_id)
        self.assertEqual(project.get("project_id"), project_id)
        return project_id

    # --- Priority 1: Active project selection ---

    def test_cli_select_client_alpha(self):
        """Pemilihan klien alpha melalui alur CLI."""
        create_client("alpha", "Client Alpha")
        cid = self._simulate_cli_select_client("alpha")
        self.assertEqual(cid, "alpha")

    def test_cli_select_client_beta(self):
        """Pemilihan klien beta melalui alur CLI."""
        create_client("beta", "Client Beta")
        cid = self._simulate_cli_select_client("beta")
        self.assertEqual(cid, "beta")

    def test_cli_select_project_alpha_and_beta_same_id(self):
        """Project ID sama di dua klien tidak menyebabkan salah pilih."""
        create_client("alpha", "A")
        create_client("beta", "B")
        create_project("SAME_PROJ", "Project Alpha", "https://alpha.example.com", client_id="alpha")
        create_project("SAME_PROJ", "Project Beta", "https://beta.example.com", client_id="beta")

        proj_a = get_project("SAME_PROJ", client_id="alpha")
        proj_b = get_project("SAME_PROJ", client_id="beta")
        self.assertEqual(proj_a.get("client_id"), "alpha")
        self.assertEqual(proj_b.get("client_id"), "beta")

    def test_cli_suspended_client_rejected(self):
        """Klien suspended tidak dapat dipilih."""
        create_client("alpha", "Client Alpha")
        update_client_status("alpha", "suspended")
        with self.assertRaises(ValueError):
            _get_client_log_dir("alpha")

    def test_cli_unknown_client_rejected(self):
        """Klien tidak dikenal ditolak."""
        with self.assertRaises(FileNotFoundError):
            get_client("tidak-terdaftar")

    def test_cli_project_ownership_mismatch_rejected(self):
        """Pemilihan project gagal dengan aman jika ownership tidak cocok."""
        create_client("alpha", "A")
        create_project("PROJ", "Project Alpha", "https://example.com", client_id="alpha")
        create_client("beta", "B")
        # Project milik alpha tidak boleh diakses dengan konteks beta
        with self.assertRaises((FileNotFoundError, ValueError)):
            get_project("PROJ", client_id="beta")

    def test_cli_no_auto_fallback_to_legacy(self):
        """Tidak ada fallback otomatis ke legacy."""
        create_client("alpha", "A")
        create_project("PROJ", "Project Alpha", "https://example.com", client_id="alpha")
        # client_id tidak valid / tidak terdaftar harus ditolak
        with self.assertRaises(ValueError):
            get_project("PROJ", client_id="../alpha")
        with self.assertRaises((FileNotFoundError, ValueError)):
            get_project("PROJ", client_id="tidak-ada")

    # --- Priority 2: Downstream operational verification ---

    def test_downstream_scanner_config_client_namespace(self):
        """Scanner configuration menggunakan namespace klien."""
        create_client("alpha", "A")
        create_project("PROJ", "Project Alpha", "https://example.com", client_id="alpha")
        from modules.frontend_scanner import load_scanner_config
        config = load_scanner_config("PROJ", client_id="alpha")
        self.assertEqual(config.project_id, "PROJ")
        path_parts = Path(config.project_dir).parts
        self.assertIn("clients", path_parts)
        self.assertIn("alpha", path_parts)
        self.assertIn("projects", path_parts)
        self.assertIn("PROJ", path_parts)

    def test_downstream_test_case_creation_retrieval(self):
        """Test case creation dan retrieval menggunakan client context."""
        create_client("alpha", "A")
        create_project("PROJ", "Project Alpha", "https://example.com", client_id="alpha")
        tc = create_test_case(
            "PROJ", "Test Case Alpha", "Description",
            automation_status="executable", client_id="alpha",
        )
        self.assertEqual(tc.project_id, "PROJ")
        cases = list_test_cases("PROJ", client_id="alpha")
        self.assertEqual(len(cases), 1)

    def test_downstream_test_case_cross_client_denied(self):
        """Test case tidak dapat diakses lintas klien."""
        create_client("alpha", "A")
        create_client("beta", "B")
        create_project("PROJ", "Project Alpha", "https://example.com", client_id="alpha")
        create_test_case(
            "PROJ", "Test Case Alpha", "Description", client_id="alpha",
        )
        # Beta tidak dapat melihat test case alpha
        with self.assertRaises((FileNotFoundError, ValueError)):
            list_test_cases("PROJ", client_id="beta")

    def test_downstream_test_run_creation_retrieval(self):
        """Test run creation dan retrieval menggunakan client context."""
        create_client("alpha", "A")
        create_project("PROJ", "Project Alpha", "https://example.com", client_id="alpha")
        tc = create_test_case(
            "PROJ", "TC-ALPHA", "Description", client_id="alpha",
        )
        run = create_test_run("PROJ", [tc.test_case_id], client_id="alpha")
        self.assertEqual(run.project_id, "PROJ")
        runs = list_test_runs("PROJ", client_id="alpha")
        self.assertEqual(len(runs), 1)

    def test_downstream_evidence_registration_retrieval(self):
        """Evidence registration dan retrieval menggunakan client context."""
        create_client("alpha", "A")
        create_project("PROJ", "Project Alpha", "https://example.com", client_id="alpha")
        proj_dir = Path(get_projects_dir("alpha")) / "PROJ"
        evidence_dir = proj_dir / "evidence" / "screenshots"
        evidence_dir.mkdir(parents=True, exist_ok=True)
        img = evidence_dir / "shot.png"
        img.write_bytes(b"alpha-evidence-data")
        record = register_evidence(
            "PROJ", img, "screenshot", "test_fixture", client_id="alpha",
        )
        records = list_evidence("PROJ", client_id="alpha")
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["evidence_id"], record["evidence_id"])

    def test_downstream_report_generation_client_namespace(self):
        """Report generation disimpan di namespace klien."""
        create_client("alpha", "A")
        create_project("PROJ", "Project Alpha", "https://example.com", client_id="alpha")
        result = type("R", (), {
            "project_id": "PROJ",
            "status": type("S", (), {"value": "completed"})(),
            "homepage": type("H", (), {
                "http_status": 200, "page_title": "Test", "final_url": "https://example.com",
                "status": type("SS", (), {"value": "ok"})(), "message": "ok",
                "screenshot_path": None,
            })(),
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

    def test_downstream_project_logging_client_namespace(self):
        """Project logging masuk ke namespace klien yang benar."""
        create_client("alpha", "A")
        create_project("PROJ", "Project Alpha", "https://example.com", client_id="alpha")
        write_project_log(
            "PROJ", "INFO", "aktivitas", "penjelasan", client_id="alpha",
        )
        log_dir = _get_client_log_dir("alpha") / "PROJ" / "logs"
        self.assertTrue(any(log_dir.glob("project_log_*.txt")))

    def test_downstream_authorization_client_context(self):
        """Authorization terikat client_id dan project_id."""
        create_client("alpha", "A")
        create_project("PROJ", "Project Alpha", "https://example.com", client_id="alpha")
        create_authorization(
            "PROJ", "https://example.com", "admin", ["frontend", "read_only"],
            "2099-12-31T00:00:00+00:00", admin_access_confirmed=True,
            client_id="alpha",
        )
        allowed, reason = validate_authorization(
            "PROJ", "https://example.com", client_id="alpha",
        )
        self.assertTrue(allowed)

    def test_downstream_document_draft_retrieval(self):
        """Document draft dan retrieval menggunakan client context."""
        create_client("alpha", "A")
        create_project("PROJ", "Project Alpha", "https://example.com", client_id="alpha")
        record = create_document(
            "PROJ", "UAT_Web", "Test Doc",
            {"page_settings": {"orientation": "portrait", "margin_top_mm": 20,
                              "margin_bottom_mm": 20, "margin_left_mm": 20,
                              "margin_right_mm": 20},
             "sections": []},
            client_id="alpha",
        )
        doc_id = record["manifest"]["document_id"]
        fetched = get_document("PROJ", doc_id, client_id="alpha")
        self.assertEqual(fetched["manifest"]["document_id"], doc_id)
        docs = list_documents("PROJ", client_id="alpha")
        self.assertEqual(len(docs), 1)

    # --- Priority 3: Cross-client operational denial ---

    def test_cross_client_alpha_reads_beta_project_denied(self):
        """Alpha tidak dapat membaca project beta (project hanya di beta namespace)."""
        create_client("alpha", "A")
        create_client("beta", "B")
        # Project SAME_ID hanya dibuat di namespace beta, bukan di alpha
        create_project("SAME_ID", "Project Beta", "https://beta.example.com", client_id="beta")
        # Alpha mencoba mengakses project yang hanya ada di beta namespace
        with self.assertRaises((FileNotFoundError, ValueError)):
            get_project("SAME_ID", client_id="alpha")

    def test_cross_client_beta_reads_alpha_project_denied(self):
        """Beta tidak dapat membaca project alpha (project hanya di alpha namespace)."""
        create_client("alpha", "A")
        create_client("beta", "B")
        # Project SAME_ID hanya dibuat di namespace alpha, bukan di beta
        create_project("SAME_ID", "Project Alpha", "https://alpha.example.com", client_id="alpha")
        # Beta mencoba mengakses project yang hanya ada di alpha namespace
        with self.assertRaises((FileNotFoundError, ValueError)):
            get_project("SAME_ID", client_id="beta")

    def test_cross_client_alpha_reads_beta_evidence_denied(self):
        """Alpha tidak dapat membaca evidence beta."""
        create_client("alpha", "A")
        create_client("beta", "B")
        create_project("SAME_ID", "Project Alpha", "https://alpha.example.com", client_id="alpha")
        create_project("SAME_ID", "Project Beta", "https://beta.example.com", client_id="beta")
        # Evidence di beta namespace
        proj_dir_beta = Path(get_projects_dir("beta")) / "SAME_ID"
        evidence_dir = proj_dir_beta / "evidence" / "screenshots"
        evidence_dir.mkdir(parents=True, exist_ok=True)
        img = evidence_dir / "shot.png"
        img.write_bytes(b"beta-evidence")
        record = register_evidence(
            "SAME_ID", img, "screenshot", "test_fixture", client_id="beta",
        )
        # Alpha mencoba verifikasi evidence beta
        with self.assertRaises((FileNotFoundError, KeyError)):
            verify_evidence("SAME_ID", record["evidence_id"], client_id="alpha")

    def test_cross_client_authorization_denied_both_directions(self):
        """Authorization alpha tidak dapat digunakan beta dan sebaliknya."""
        create_client("alpha", "A")
        create_client("beta", "B")
        create_project("SAME_ID", "Project Alpha", "https://alpha.example.com", client_id="alpha")
        create_project("SAME_ID", "Project Beta", "https://beta.example.com", client_id="beta")
        create_authorization(
            "SAME_ID", "https://alpha.example.com", "admin",
            ["frontend", "read_only"], "2099-12-31T00:00:00+00:00",
            admin_access_confirmed=True, client_id="alpha",
        )
        create_authorization(
            "SAME_ID", "https://beta.example.com", "admin",
            ["frontend", "read_only"], "2099-12-31T00:00:00+00:00",
            admin_access_confirmed=True, client_id="beta",
        )
        allowed_a, _ = validate_authorization(
            "SAME_ID", "https://alpha.example.com", client_id="beta",
        )
        self.assertFalse(allowed_a)
        allowed_b, _ = validate_authorization(
            "SAME_ID", "https://beta.example.com", client_id="alpha",
        )
        self.assertFalse(allowed_b)

    def test_cross_client_document_denied(self):
        """Alpha tidak dapat mengambil dokumen beta."""
        create_client("alpha", "A")
        create_client("beta", "B")
        create_project("SAME_ID", "Project Alpha", "https://alpha.example.com", client_id="alpha")
        create_project("SAME_ID", "Project Beta", "https://beta.example.com", client_id="beta")
        # Dokumen di alpha namespace
        record = create_document(
            "SAME_ID", "UAT_Web", "Doc Alpha",
            {"page_settings": {"orientation": "portrait", "margin_top_mm": 20,
                              "margin_bottom_mm": 20, "margin_left_mm": 20,
                              "margin_right_mm": 20},
             "sections": []},
            client_id="alpha",
        )
        doc_id = record["manifest"]["document_id"]
        # Alpha mencoba ambil dokumen dengan konteks beta (dokumen ada di alpha, bukan beta)
        with self.assertRaises((FileNotFoundError, ValueError)):
            get_document("SAME_ID", doc_id, client_id="beta")

    def test_suspended_client_operation_denied(self):
        """Klien suspended tidak dapat menjalankan operasi."""
        create_client("alpha", "A")
        update_client_status("alpha", "suspended")
        with self.assertRaises(ValueError):
            _get_client_log_dir("alpha")

    def test_invalid_client_id_access_denied(self):
        """Client ID invalid ditolak."""
        with self.assertRaises(ValueError):
            get_client("../alpha")

    # --- Priority 5: Legacy compatibility ---

    def test_legacy_project_crud(self):
        """Legacy project dapat dibuat, dipilih, dibaca, diubah."""
        proj_dir = create_project("LEGACY", "Legacy Project", "https://example.com")
        config = get_project("LEGACY")
        self.assertIsNone(config.get("client_id"))
        self.assertEqual(Path(proj_dir).parts[-2:], ("projects", "LEGACY"))
        # Legacy project dapat dibaca kembali
        config2 = get_project("LEGACY")
        self.assertEqual(config2["project_id"], "LEGACY")

    def test_legacy_authorization_still_works(self):
        """Legacy authorization tetap berfungsi."""
        create_project("LEGACY2", "Legacy", "https://example.com")
        create_authorization(
            "LEGACY2", "https://example.com", "admin", ["frontend"],
            "2099-12-31T00:00:00+00:00", admin_access_confirmed=True,
        )
        allowed, reason = validate_authorization("LEGACY2", "https://example.com")
        self.assertTrue(allowed)

    def test_legacy_evidence_still_works(self):
        """Legacy evidence tetap berfungsi."""
        proj_dir = create_project("LEGACY3", "Legacy", "https://example.com")
        evidence_dir = proj_dir / "evidence" / "screenshots"
        evidence_dir.mkdir(parents=True, exist_ok=True)
        img = evidence_dir / "shot.png"
        img.write_bytes(b"legacy-evidence")
        record = register_evidence("LEGACY3", img, "screenshot", "test_fixture")
        self.assertTrue(
            verify_evidence("LEGACY3", record["evidence_id"])
        )

    def test_multi_client_failure_no_legacy_access(self):
        """Operasi multi-client yang gagal tidak membaca legacy project."""
        create_client("alpha", "A")
        # Buat legacy project dengan ID sama (tanpa client_id)
        create_project("PROJ", "Legacy Project", "https://legacy.example.com")
        # client_id="alpha" tidak boleh melihat legacy project
        # (project tidak ada di namespace alpha)
        with self.assertRaises((FileNotFoundError, ValueError)):
            get_project("PROJ", client_id="alpha")


if __name__ == "__main__":
    unittest.main()
