import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from core import evidence_manager, findings as findings_module, project_manager, report_manager
from core.findings import Finding, FindingCategory, FindingSeverity, FindingConfidence, FindingStatus, FindingSource
from core.result_status import ResultStatus
from modules.frontend_scanner import (
    FrontendQAWorkflowResult,
    HomepageInspectionResult,
)


class TestReportFindingIntegration(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.project_id = "REPORT-FINDING-TEST"
        self.project_dir = self.root / self.project_id
        (self.project_dir / "reports").mkdir(parents=True)
        (self.project_dir / "evidence" / "screenshots").mkdir(parents=True)
        (self.project_dir / "project_config.json").write_text(
            json.dumps({"project_id": self.project_id}), encoding="utf-8"
        )
        self.projects_patch = patch.object(report_manager, "PROJECTS_DIR", self.root)
        self.projects_patch.start()
        self.addCleanup(self.projects_patch.stop)
        self.pm_patch = patch.object(project_manager, "PROJECTS_DIR", self.root)
        self.pm_patch.start()
        self.addCleanup(self.pm_patch.stop)

    def _make_finding(self):
        store = findings_module.FindingStore(self.project_dir, self.project_id)
        return findings_module.create_finding(
            project_id=self.project_id,
            category=FindingCategory.BROKEN_IMAGE,
            title="Broken image",
            description="desc",
            severity=FindingSeverity.MEDIUM,
            confidence=FindingConfidence.HIGH,
            status=FindingStatus.CONFIRMED,
            source=FindingSource.FRONTEND_SCANNER,
            url="https://example.com/img.png",
            evidence_ids=("EV-TEST",),
            issue_key="missing",
            projects_dir=self.root,
        )

    def test_report_with_findings_roundtrip(self):
        finding = self._make_finding()
        homepage = HomepageInspectionResult(
            project_id=self.project_id,
            requested_url="https://example.com/",
            final_url="https://example.com/",
            status=ResultStatus.PASSED,
            http_status=200,
            page_title="T",
            screenshot_path=None,
            message="ok",
        )
        result = FrontendQAWorkflowResult(
            project_id=self.project_id,
            status=ResultStatus.PASSED,
            homepage=homepage,
            image_results=(),
            link_results=(),
            image_status=None,
            link_status=None,
            image_message="",
            link_message="",
            stopped_reason="",
            evidence_ids=(),
            findings=(finding,),
        )
        report_path = report_manager.save_inspection_report(
            self.project_id, "frontend_qa", result
        )
        payload = json.loads(report_path.read_text(encoding="utf-8"))
        self.assertEqual(payload["schema_version"], 1)
        self.assertEqual(payload["inspection_type"], "frontend_qa")
        findings = payload["result"]["findings"]
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0]["finding_id"], finding.finding_id)
        self.assertEqual(findings[0]["category"], "broken_image")
        self.assertEqual(findings[0]["status"], "confirmed")
        self.assertEqual(findings[0]["severity"], "medium")
        self.assertEqual(findings[0]["confidence"], "high")
        self.assertEqual(findings[0]["evidence_ids"], ["EV-TEST"])

    def test_report_without_findings_still_valid(self):
        homepage = HomepageInspectionResult(
            project_id=self.project_id,
            requested_url="https://example.com/",
            final_url="https://example.com/",
            status=ResultStatus.PASSED,
            http_status=200,
            page_title="T",
            screenshot_path=None,
            message="ok",
        )
        result = FrontendQAWorkflowResult(
            project_id=self.project_id,
            status=ResultStatus.PASSED,
            homepage=homepage,
            image_results=(),
            link_results=(),
            image_status=None,
            link_status=None,
            image_message="",
            link_message="",
            stopped_reason="",
            evidence_ids=(),
        )
        report_path = report_manager.save_inspection_report(
            self.project_id, "frontend_qa", result
        )
        payload = json.loads(report_path.read_text(encoding="utf-8"))
        self.assertEqual(payload["schema_version"], 1)
        # findings default empty
        self.assertEqual(payload["result"].get("findings", []), [])

    def test_finding_sanitization_in_report(self):
        finding = self._make_finding()
        # override title/description/url with sensitive values via new finding
        store = findings_module.FindingStore(self.project_dir, self.project_id)
        sensitive_finding = findings_module.create_finding(
            project_id=self.project_id,
            category=FindingCategory.BROKEN_LINK,
            title="password=secret title",
            description="token=secret desc",
            severity=FindingSeverity.LOW,
            confidence=FindingConfidence.LOW,
            status=FindingStatus.NEEDS_REVIEW,
            source=FindingSource.FRONTEND_SCANNER,
            url="https://example.com/x?token=secret",
            issue_key="sensitive",
            projects_dir=self.root,
        )
        homepage = HomepageInspectionResult(
            project_id=self.project_id,
            requested_url="https://example.com/",
            final_url="https://example.com/",
            status=ResultStatus.PASSED,
            http_status=200,
            page_title="T",
            screenshot_path=None,
            message="ok",
        )
        result = FrontendQAWorkflowResult(
            project_id=self.project_id,
            status=ResultStatus.PASSED,
            homepage=homepage,
            image_results=(),
            link_results=(),
            image_status=None,
            link_status=None,
            image_message="",
            link_message="",
            stopped_reason="",
            evidence_ids=(),
            findings=(sensitive_finding,),
        )
        report_path = report_manager.save_inspection_report(
            self.project_id, "frontend_qa", result
        )
        content = report_path.read_text(encoding="utf-8")
        self.assertNotIn("secret", content)
        self.assertIn("[REDACTED]", content)



if __name__ == "__main__":
    unittest.main()
