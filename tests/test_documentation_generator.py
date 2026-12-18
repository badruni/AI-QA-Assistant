import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from modules import documentation_generator as generator
from core import project_manager, document_manager, evidence_manager
from core.document_manager import approve_document, acknowledge_unverified
from core.docx_renderer import render_approved_docx


class DocumentationGeneratorTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.project_id = "QA-GEN-001"
        self.project_dir = self.root / self.project_id
        (self.project_dir / "reports").mkdir(parents=True)
        (self.project_dir / "evidence").mkdir()
        (self.project_dir / "project_config.json").write_text(json.dumps({
            "project_id": self.project_id, "project_name": "Generator Test", "cms_url": ""
        }), encoding="utf-8")
        for module in (generator, project_manager, document_manager, evidence_manager):
            patcher = patch.object(module, "PROJECTS_DIR", self.root)
            patcher.start()
            self.addCleanup(patcher.stop)

    def write_report(self, kind, result):
        path = self.project_dir / "reports" / f"{kind}.json"
        path.write_text(json.dumps({"project_id": self.project_id, "inspection_type": kind, "result": result}), encoding="utf-8")

    def test_uat_draft_uses_observations_without_pass_fail_inference(self):
        self.write_report("generic_uat", {"status": "Passed", "pages": [{
            "page_url": "https://example.test/", "http_status": 200,
            "status": "Passed", "component_summary": {"buttons": 2}
        }], "findings": []})
        result = generator.generate_document_draft(self.project_id, "UAT")
        self.assertEqual(result["version"]["status"], "NEEDS_REVIEW")
        content = result["version"]["content"]
        serialized = json.dumps(content)
        self.assertIn("Needs Review", serialized)
        self.assertNotIn('"status": "Passed"', serialized)

    def test_web_guide_requires_generic_uat_source(self):
        with self.assertRaisesRegex(ValueError, "BLOCKED"):
            generator.generate_document_draft(self.project_id, "User_Guide_Web")

    def test_web_guide_draft_from_discovery_data(self):
        """User Guide Web by Engine generates draft from actual discovery data."""
        self.write_report("generic_uat", {
            "status": "Needs Review",
            "pages": [
                {
                    "page_url": "https://example.test/home",
                    "title": "Home",
                    "http_status": 200,
                    "page_type": "page_load",
                    "component_summary": {"buttons": 2, "links": 3},
                    "internal_links": ["https://example.test/about"],
                },
                {
                    "page_url": "https://example.test/about",
                    "title": "About",
                    "http_status": 200,
                    "page_type": "page_load",
                    "component_summary": {"buttons": 1},
                    "internal_links": [],
                },
            ],
            "findings": [],
        })
        result = generator.generate_document_draft(self.project_id, "User_Guide_Web")
        self.assertEqual(result["version"]["status"], "NEEDS_REVIEW")
        content = result["version"]["content"]
        serialized = json.dumps(content)
        self.assertIn("Panduan Penggunaan Website", serialized)
        self.assertIn("https://example.test/home", serialized)
        self.assertIn("https://example.test/about", serialized)
        self.assertIn("Home", serialized)
        self.assertIn("About", serialized)
        # Versioning: manifest should have current_version 1, single version
        self.assertEqual(result["manifest"]["current_version"], 1)
        self.assertEqual(len(result["manifest"]["versions"]), 1)
        # SHA-256 integrity
        self.assertIn("content_sha256", result["version"])
        self.assertTrue(result["version"]["content_sha256"])
        # Source summary references the discovery report
        self.assertTrue(any("generic_uat" in f for f in result["version"]["source_summary"]["report_files"]))
        # Unverified sections are documented (no auto-approval)
        self.assertTrue(result["version"]["unverified_sections"])

    def test_web_guide_full_e2e_approval_and_docx(self):
        """User Guide Web by Engine: draft → acknowledge → approve → DOCX."""
        self.write_report("generic_uat", {
            "status": "Needs Review",
            "pages": [
                {
                    "page_url": "https://example.test/home",
                    "title": "Home",
                    "http_status": 200,
                    "page_type": "page_load",
                    "component_summary": {"buttons": 2},
                    "internal_links": [],
                },
            ],
            "findings": [],
        })
        # 1. Generate draft (NEEDS_REVIEW)
        draft = generator.generate_document_draft(self.project_id, "User_Guide_Web")
        document_id = draft["manifest"]["document_id"]
        self.assertEqual(draft["manifest"]["current_version"], 1)
        self.assertEqual(draft["version"]["status"], "NEEDS_REVIEW")
        self.assertTrue(draft["version"]["unverified_sections"])

        # 2. Acknowledge unverified sections (reviewer sign-off)
        acknowledged = acknowledge_unverified(
            self.project_id, document_id, reviewer="Penilai UAT", note="Disetujui untuk render"
        )
        self.assertEqual(acknowledged["manifest"]["current_version"], 2)
        self.assertEqual(acknowledged["version"]["status"], "NEEDS_REVIEW")
        self.assertEqual(acknowledged["version"]["unverified_sections"], [])
        self.assertEqual(len(acknowledged["manifest"]["versions"]), 2)

        # 3. Approve document
        approved = approve_document(self.project_id, document_id)
        self.assertEqual(approved["manifest"]["current_version"], 2)
        self.assertEqual(approved["version"]["status"], "APPROVED")
        self.assertIsNotNone(approved["version"].get("approved_at"))

        # 4. Render DOCX (only APPROVED versions may be rendered)
        docx_path = render_approved_docx(self.project_id, document_id)
        self.assertTrue(docx_path.exists())
        self.assertEqual(docx_path.suffix, ".docx")

        # 5. All versions remain intact (immutable)
        final = document_manager.get_document(self.project_id, document_id)
        self.assertEqual(final["manifest"]["current_version"], 2)
        self.assertEqual(len(final["manifest"]["versions"]), 2)
        versions = final["manifest"]["versions"]
        self.assertEqual(versions[0]["version"], 1)
        self.assertEqual(versions[0]["status"], "NEEDS_REVIEW")
        self.assertEqual(versions[1]["version"], 2)
        self.assertEqual(versions[1]["status"], "APPROVED")
        # SHA-256 integrity on all versions
        for v in versions:
            self.assertIn("content_sha256", v)
            self.assertTrue(v["content_sha256"])

    def test_cms_guide_is_blocked_without_cms_exploration(self):
        result = generator.generate_document_draft(self.project_id, "User_Guide_CMS")
        self.assertEqual(result["version"]["status"], "BLOCKED")
        self.assertTrue(result["version"]["unverified_sections"])

    def test_invalid_document_type_rejected(self):
        with self.assertRaises(ValueError):
            generator.generate_document_draft(self.project_id, "UNKNOWN")

    def test_uat_rows_show_new_generated_steps(self):
        """T-36: documents reflect navigate + inspect title steps of new cases."""
        from core.test_case_model import create_test_case

        create_test_case(
            project_id=self.project_id,
            title="Page load: https://example.test/",
            category="page_load",
            steps=[
                {"step_number": 1, "action": "navigate", "target": "https://example.test/"},
                {"step_number": 2, "action": "inspect", "target": "document.title"},
                {"step_number": 3, "action": "screenshot", "target": ""},
            ],
            expected_result="Halaman merespons HTTP 2xx dan judul tersedia.",
            automation_status="executable",
            projects_dir=self.root,
        )
        self.write_report("generic_uat", {"status": "Needs Review", "pages": [{
            "page_url": "https://example.test/", "http_status": 200,
            "status": "needs_review", "component_summary": {"buttons": 2}
        }], "findings": []})
        self.write_report("test_run", {
            "status": "passed",
            "summary": {"total": 1, "passed": 1, "failed": 0},
            "execution_results": [{
                "test_case_id": self._case_id(),
                "status": "passed",
                "actual_result": "selesai",
                "evidence_ids": [],
            }],
        })
        result = generator.generate_document_draft(self.project_id, "UAT")
        serialized = json.dumps(result["version"]["content"])
        self.assertIn("document.title", serialized)
        self.assertIn("navigate", serialized)

    def _case_id(self):
        from core.test_case_model import list_test_cases

        cases = list_test_cases(self.project_id, projects_dir=self.root)
        return cases[0].test_case_id


if __name__ == "__main__":
    unittest.main()
