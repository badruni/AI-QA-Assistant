"""Regression tests for modules/documentation_generator.py

Run via: python -m pytest tests/test_document_generator.py
or via: tools/run_tests_isolated.py

SETUP: Set AI_QA_DATA_DIR BEFORE importing this module:
  set AI_QA_DATA_DIR=%TEMP%\ai_qa_test_dataroot

The test module sets up its own temporary DataRoot in setUpClass.
Note: setUpClass runs after module imports, so we set the environment
at the top of the file before any core imports."""

import unittest
import os
import sys
import json
import tempfile
import shutil
from pathlib import Path

# Add repository root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.project_manager import PROJECTS_DIR, get_project, validate_project_id
from core.document_manager import create_document, list_documents, acknowledge_unverified
from core.document_content_model import create_document_content
from core.evidence_manager import list_evidence, register_evidence, verify_evidence
from core.test_case_model import get_test_case, list_test_cases
from core.data_paths import get_data_root, PROJECTS_DIR as CDATA_PROJECTS_DIR
from core import data_paths

# After core imports, now safe to import documentation generator modules
from modules.documentation_generator import generate_document_draft

# Configure temp directory base AFTER core imports but before test runtime
_TEMP_ROOT = os.environ.get("AI_QA_DATA_DIR") or tempfile.mkdtemp(prefix="ai_qa_test")


class DocumentGeneratorTestBase(unittest.TestCase):
    """Base class setting up temporary DataRoot for each test."""

    @classmethod
    def setUpClass(cls):
        """Set up isolated temporary DataRoot once for all tests.

        Always creates a fresh temp directory regardless of AI_QA_DATA_DIR
        environment state, so tests never depend on env values left by
        other test modules (e.g. test_test_case_model).
        Patches core.project_manager.PROJECTS_DIR so get_project() and
        register_evidence() find fixtures in the isolated temp dir.
        """
        global _TEMP_ROOT
        # Save original AI_QA_DATA_DIR for restoration only
        cls._original_data_dir = os.environ.get("AI_QA_DATA_DIR")
        # Always create an independent temp dir
        cls._temp_dir = tempfile.mkdtemp(prefix="ai_qa_test_")
        cls._externally_provided = False
        # Point AI_QA_DATA_DIR at our isolated temp dir
        os.environ["AI_QA_DATA_DIR"] = cls._temp_dir
        # Create project directory structure
        os.makedirs(os.path.join(cls._temp_dir, "projects"), exist_ok=True)
        os.makedirs(os.path.join(cls._temp_dir, "evidence"), exist_ok=True)
        os.makedirs(os.path.join(cls._temp_dir, "logs"), exist_ok=True)
        os.makedirs(os.path.join(cls._temp_dir, "reports"), exist_ok=True)
        # Patch PROJECTS_DIR so evidence/project lookups use our isolated dir
        from unittest.mock import patch
        import core.project_manager as _pm
        import modules.documentation_generator as _dg
        import core.evidence_manager as _em
        cls._patches = []
        for _mod in (_pm, _dg, _em):
            _p = patch.object(_mod, "PROJECTS_DIR",
                              Path(cls._temp_dir) / "projects")
            _p.start()
            cls._patches.append(_p)

    @classmethod
    def tearDownClass(cls):
        """Clean up temporary DataRoot after all tests."""
        global _TEMP_ROOT
        # Stop all PROJECTS_DIR patches
        for _p in getattr(cls, '_patches', []):
            _p.stop()
        shutil.rmtree(cls._temp_dir, ignore_errors=True)
        # Restore original AI_QA_DATA_DIR
        if cls._original_data_dir is not None:
            os.environ["AI_QA_DATA_DIR"] = cls._original_data_dir
        else:
            os.environ.pop("AI_QA_DATA_DIR", None)

    def setUp(self):
        """Set up project fixture for each test."""
        self.project_id = "TEST_GEN_%s" % self._testMethodName
        project_dir = os.path.join(self._temp_dir, "projects", self.project_id)
        os.makedirs(project_dir, exist_ok=True)
        os.makedirs(os.path.join(project_dir, "reports"), exist_ok=True)
        os.makedirs(os.path.join(project_dir, "evidence"), exist_ok=True)
        # Create project config file required by get_project()
        project_config = {
            "project_id": self.project_id,
        }
        with open(os.path.join(project_dir, "project_config.json"), "w", encoding="utf-8") as f:
            json.dump(project_config, f)
        # Create evidence file inside project's evidence dir
        evidence_file = os.path.join(project_dir, "evidence", "test_screenshot.png")
        # Touch/create the file so it exists for register_evidence
        with open(evidence_file, "w", encoding="utf-8") as f:
            f.write("")
        # Register a basic evidence record - file must be inside project's evidence dir
        register_evidence(
            project_id=self.project_id,
            file_path=evidence_file,
            evidence_type="screenshot",
            source="test_source",
            page_url="http://127.0.0.1:8000/",
            title="Test Screenshot",
            related_finding_ids=(),
            metadata={},
        )

    def tearDown(self):
        """Clean up project fixture after each test."""
        project_dir = os.path.join(self._temp_dir, "projects", self.project_id)
        shutil.rmtree(project_dir, ignore_errors=True)


class TestGenerateDocumentDraft(DocumentGeneratorTestBase):
    """Regression tests for generate_document_draft()"""

    def test_t1_uat_web_berhasil(self):
        """T1 — UAT_Web berhasil

        Siapkan fixture project di temporary DataRoot.
        Siapkan laporan Test Run dengan struktur sesuai kontrak aktual generator.
        Jalankan generate_document_draft(project_id, "UAT_Web").
        Pastikan dokumen berhasil dibuat.
        Pastikan status NEEDS_REVIEW.
        """
        from modules.documentation_generator import generate_document_draft

        # Setup: Create a mock test run report that _latest_test_run would find
        # _latest_test_run looks for inspection_type == "test_run" in _reports()
        mock_test_run = {
            "project_id": self.project_id,
            "inspection_type": "test_run",
            "result": {
                "execution_results": [
                    {
                        "test_case_id": "TC-0001",
                        "status": "passed",
                        "actual_result": "Navigate and screenshot successful",
                        "expected_result": "Navigate and screenshot successful",
                        "execution_time_ms": 2000,
                    }
                ],
                "summary": {"passed": 1, "failed": 0, "blocked": 0, "skipped": 0, "needs_review": 0},
            },
        }

        # Write mock test run report into the reports directory
        reports_dir = os.path.join(self._temp_dir, "projects", self.project_id, "reports")
        os.makedirs(reports_dir, exist_ok=True)
        with open(
            os.path.join(reports_dir, "test_run_20261203T120000_000000Z_00000000.json"),
            "w",
            encoding="utf-8",
        ) as f:
            json.dump(mock_test_run, f)

        # Jalankan generate_document_draft
        result = generate_document_draft(self.project_id, "UAT_Web")

        # Pastikan dokumen berhasil dibuat (result tidak None)
        self.assertIsNotNone(result)

        # Verifikasi struktur result memiliki manifest dan version
        self.assertIsNotNone(result.get("manifest"))
        self.assertIsNotNone(result.get("version"))

        # Konten draft ada di result.version.content — verifikasi tidak kosong
        self.assertIsNotNone(result["version"].get("content"))
        self.assertIsNotNone(result["version"]["content"].get("title"))

        # Verifikasi status NEEDS_REVIEW - nested di manifest.versions[0].status
        self.assertIsNotNone(result["manifest"].get("versions"))
        self.assertEqual(result["manifest"]["versions"][0].get("status"), "NEEDS_REVIEW")

    def test_t2_user_guide_web_berhasil(self):
        """T2 — User_Guide_Web berhasil

        Siapkan fixture discovery report dengan struktur sesuai kode aktual.
        Jalankan generate_document_draft(project_id, "User_Guide_Web").
        Pastikan dokumen berhasil dibuat.
        Pastikan status NEEDS_REVIEW.
        """
        from modules.documentation_generator import generate_document_draft

        # Setup: Create a mock discovery result that _discovery_result would find
        # _discovery_result looks for "unified_qa" or "generic_uat" in records
        mock_discovery = {
            "project_id": self.project_id,
            "inspection_type": "unified_qa",
            "result": {
                "website_discovery": {
                    "pages": [
                        {
                            "page_url": "http://127.0.0.1:8000/",
                            "http_status": 200,
                            "status": "passed",
                            "component_counts": {"header": 1, "content": 1, "footer": 1},
                            "title": "Home Page",
                        }
                    ]
                }
            },
        }

        # Setup: also provide reports list so _reports() doesn't return empty
        reports_dir = os.path.join(self._temp_dir, "projects", self.project_id, "reports")
        os.makedirs(reports_dir, exist_ok=True)
        with open(
            os.path.join(reports_dir, "unified_qa_20261203T120000_000000Z_00000000.json"),
            "w",
            encoding="utf-8",
        ) as f:
            json.dump(mock_discovery, f)

        # Jalankan generate_document_draft
        result = generate_document_draft(self.project_id, "User_Guide_Web")

        # Pastikan dokumen berhasil dibuat (result tidak None)
        self.assertIsNotNone(result)

        # Konten User Guide ada di result.version
        self.assertIsNotNone(result.get("version"))
        self.assertIsNotNone(result["version"].get("content"))
        self.assertIsNotNone(result["version"]["content"].get("title"))

        # Verifikasi status NEEDS_REVIEW - nested di manifest.versions[0].status
        self.assertIsNotNone(result["manifest"].get("versions"))
        self.assertEqual(result["manifest"]["versions"][0].get("status"), "NEEDS_REVIEW")

    def test_t4_data_sources_tidak_tersedia(self):
        """T4 — Data sumber tidak tersedia

        Siapkan project fixture valid tanpa laporan sumber.
        Jalankan generator untuk UAT_Web dan User_Guide_Web.
        Pastikan keduanya menghasilkan kondisi BLOCKED sesuai implementasi aktual.
        """
        from modules.documentation_generator import generate_document_draft

        # Pastikan TIDAK ada laporan di folder reports
        reports_dir = os.path.join(self._temp_dir, "projects", self.project_id, "reports")
        # Hapus apa saja yang ada (sekadar buat folder kosong)
        if os.path.exists(reports_dir):
            shutil.rmtree(reports_dir)
        os.makedirs(reports_dir, exist_ok=True)  # Kosongkan tapi jangan isi laporan

        # Jalankan generate_document_draft untuk UAT_Web — seharusnya BLOCKED
        with self.assertRaises(ValueError) as ctx:
            generate_document_draft(self.project_id, "UAT_Web")
        # Pesan error harus menyangkap blokir karena data tidak ada
        self.assertIn("BLOCKED", str(ctx.exception))

        # Jalankan generate_document_draft untuk User_Guide_Web — seharusnya BLOCKED
        with self.assertRaises(ValueError) as ctx:
            generate_document_draft(self.project_id, "User_Guide_Web")
        self.assertIn("BLOCKED", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()