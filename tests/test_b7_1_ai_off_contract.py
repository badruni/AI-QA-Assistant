"""B7-1 acceptance tests: deterministic AI-off contract and provenance.

All storage tests use an isolated temporary DataRoot. No AI provider is
constructed and no network call is made or mocked as successful.
"""

import hashlib
import json
import os
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

_TMP_ROOT = Path(tempfile.mkdtemp(prefix="b7_1_workflow_test_"))
_ORIGINAL_DATA_DIR = os.environ.get("AI_QA_DATA_DIR")
if os.environ.get("AI_QA_TEST_RUNNER_ACTIVE") != "1":
    (_TMP_ROOT / "projects").mkdir(parents=True, exist_ok=True)
    os.environ["AI_QA_DATA_DIR"] = str(_TMP_ROOT)

import atexit


def _cleanup_tmp_root():
    shutil.rmtree(_TMP_ROOT, ignore_errors=True)


atexit.register(_cleanup_tmp_root)

from core import (  # noqa: E402
    client_registry,
    data_paths,
    evidence_manager,
    project_manager,
    report_manager,
)
from core.findings import (  # noqa: E402
    Finding,
    FindingCategory,
    FindingConfidence,
    FindingSeverity,
    FindingSource,
    FindingStatus,
)
from core.result_status import ResultStatus  # noqa: E402
from modules import ai_workflow  # noqa: E402
from modules.qa_workflow import UnifiedQAWorkflowResult  # noqa: E402
from modules.ai_workflow import (  # noqa: E402
    ANALYSIS_MODE,
    SCHEMA_VERSION,
    AIWorkflowError,
    analyze_and_save_findings,
    analyze_findings_for_report,
    load_analysis_record,
    save_analysis_record,
)

PROJECT = "B71-PROJECT"
OTHER_PROJECT = "B71-OTHER"
CLIENT_A = "b71_client_a"
CLIENT_B = "b71_client_b"
FINDING_1 = "FND-B71-20261215-0001"
FINDING_2 = "FND-B71-20261215-0002"


def _finding(finding_id, project_id, evidence_ids=(), url="https://example.test/fail"):
    return Finding(
        finding_id=finding_id,
        project_id=project_id,
        category=FindingCategory.STRUCTURE,
        title="Halaman gagal dimuat",
        description="Halaman gagal dimuat.",
        severity=FindingSeverity.HIGH,
        confidence=FindingConfidence.HIGH,
        status=FindingStatus.NEEDS_REVIEW,
        source=FindingSource.GENERIC_UAT,
        url=url,
        evidence_ids=evidence_ids,
        first_seen_at="2026-12-15T08:00:00Z",
        last_seen_at="2026-12-15T08:00:00Z",
        occurrence_count=1,
        fingerprint=f"fingerprint-{finding_id}",
    )


class _WorkflowTestCase(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.data_root = Path(self.temp.name)
        self.legacy_projects = self.data_root / "projects"
        self.legacy_projects.mkdir(parents=True, exist_ok=True)
        self.patches = []
        for module in (project_manager, report_manager, evidence_manager):
            self._patch(module, "PROJECTS_DIR", self.legacy_projects)
        self._patch(data_paths, "DATA_ROOT", self.data_root)
        self._patch(data_paths, "PROJECTS_DIR", self.legacy_projects)

    def _patch(self, module, attribute, value):
        patcher = patch.object(module, attribute, value)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.patches.append(patcher)

    def create_project(self, project_id=PROJECT, client_id=None):
        return project_manager.create_project(
            project_id, "B7-1 Project", "https://example.test", client_id=client_id
        )

    def create_client(self, client_id):
        client_registry.create_client(client_id, client_id)
        return self.create_project(PROJECT, client_id=client_id)

    def write_report(self, project_id=PROJECT, findings=(), client_id=None,
                     inspection_type="unified_qa", result=None):
        result = result if result is not None else {
            "status": "Needs Review",
            "findings": [finding.to_dict() for finding in findings],
            "evidence_ids": [eid for f in findings for eid in f.evidence_ids],
        }
        return report_manager.save_inspection_report(
            project_id, inspection_type, result, client_id=client_id
        )

    def register_evidence(self, project_id, finding_id, page_url,
                          client_id=None, content=b"fake-png-bytes"):
        project_dir = project_manager.get_project_directory(
            project_id, client_id=client_id
        )
        shot = project_dir / "evidence" / "screenshots" / f"{finding_id}.png"
        shot.parent.mkdir(parents=True, exist_ok=True)
        shot.write_bytes(content)
        return evidence_manager.register_evidence(
            project_id, str(shot), "screenshot", source="b71-test",
            page_url=page_url, related_finding_ids=[finding_id],
            client_id=client_id,
        )

    def verified_setup(self, project_id=PROJECT, client_id=None,
                       evidence_ids=None, finding_id=FINDING_1, url="https://example.test/fail"):
        self.create_project(project_id, client_id=client_id)
        record = self.register_evidence(project_id, finding_id, url, client_id=client_id)
        ids = tuple(evidence_ids) if evidence_ids is not None else (record["evidence_id"],)
        finding = _finding(finding_id, project_id, ids, url=url)
        path = self.write_report(project_id, [finding], client_id=client_id)
        return path, finding, record

    def assert_error(self, code, function, *args, **kwargs):
        with self.assertRaises(AIWorkflowError) as caught:
            function(*args, **kwargs)
        self.assertEqual(caught.exception.code, code, str(caught.exception))
        return caught.exception


class ContractTests(_WorkflowTestCase):
    def _record(self):
        path, finding, _ = self.verified_setup()
        return analyze_findings_for_report(PROJECT, path)

    def test_contract_contains_required_ai_off_fields(self):
        data = self._record().to_dict()
        for key in (
            "schema_version", "analysis_id", "client_id", "project_id",
            "source_report_id", "source_report_path", "source_report_sha256",
            "created_at", "ai_enabled", "ai_used", "analysis_mode",
            "requires_human_review", "review_status", "items",
            "evidence_references", "summary",
        ):
            self.assertIn(key, data)
        self.assertEqual(data["schema_version"], SCHEMA_VERSION)
        self.assertEqual(data["schema"], SCHEMA_VERSION)
        self.assertEqual(data["analysis_mode"], ANALYSIS_MODE)
        self.assertFalse(data["ai_used"])
        self.assertFalse(data["ai_enabled"])
        self.assertFalse(data["ai"]["used"])
        self.assertTrue(data["requires_human_review"])
        self.assertEqual(data["review_status"], "pending")

    def test_contract_round_trip(self):
        record = self._record()
        rebuilt = ai_workflow.AIFindingAnalysisRecord.from_dict(record.to_dict())
        self.assertEqual(rebuilt.to_dict(), record.to_dict())

    def test_contract_rejects_schema_version_v1_ai_on(self):
        # v1 schema must still reject AI-on
        data = self._record().to_dict()
        data["schema_version"] = "ai_finding_analysis/v1"
        data["ai_enabled"] = True
        data["ai_used"] = True
        self.assert_error("record_ai_mode_invalid",
                          ai_workflow.AIFindingAnalysisRecord.from_dict, data)

    def test_contract_accepts_schema_version_v2(self):
        # v2 schema should be accepted for AI-on mode
        data = self._record().to_dict()
        data["schema_version"] = "ai_finding_analysis/v2"
        data["analysis_mode"] = "ai_on"
        data["ai_enabled"] = True
        data["ai_used"] = True
        data["ai"] = {"enabled": True, "provider": "ollama", "model": "llama3.2:1b",
                      "used": True, "fallback_used": False, "error": None}
        record = ai_workflow.AIFindingAnalysisRecord.from_dict(data)
        self.assertEqual(record.schema_version, "ai_finding_analysis/v2")

    def test_contract_rejects_missing_human_review(self):
        data = self._record().to_dict()
        data["requires_human_review"] = False
        self.assert_error("record_review_invalid",
                          ai_workflow.AIFindingAnalysisRecord.from_dict, data)

    def test_contract_rejects_invalid_sha256(self):
        data = self._record().to_dict()
        data["source_report_sha256"] = "not-a-hash"
        self.assert_error("record_provenance_invalid",
                          ai_workflow.AIFindingAnalysisRecord.from_dict, data)


class AIOffWorkflowTests(_WorkflowTestCase):
    def test_ai_off_produces_deterministic_result(self):
        path, finding, _ = self.verified_setup()
        record = analyze_findings_for_report(PROJECT, path)
        self.assertFalse(record.ai_used)
        self.assertEqual(record.analysis_mode, ANALYSIS_MODE)
        self.assertEqual(len(record.items), 1)
        item = record.items[0]
        self.assertEqual(item["origin"], "deterministic")
        self.assertTrue(item["explanation"])
        self.assertEqual(item["analysis_status"], "deterministic_pending_review")
        self.assertTrue(record.requires_human_review)

    def test_ai_off_ignores_enabled_environment_and_never_creates_provider(self):
        path, _, _ = self.verified_setup()
        env = {"AI_QA_AI_ENABLED": "true", "AI_QA_AI_PROVIDER": "openrouter"}
        with patch.dict(os.environ, env, clear=False):
            with patch("modules.ai_finding_explainer.create_provider",
                       side_effect=AssertionError("provider must not be created")):
                with patch("core.ai_provider.OllamaProvider.generate",
                           side_effect=AssertionError("no network")):
                    record = analyze_findings_for_report(PROJECT, path)
        self.assertFalse(record.ai_used)
        self.assertIsNone(record.ai["error"])

    def test_findings_come_only_from_source_report(self):
        self.create_project()
        ev1 = self.register_evidence(PROJECT, FINDING_1, "https://example.test/a")
        ev2 = self.register_evidence(PROJECT, FINDING_2, "https://example.test/b")
        first = _finding(FINDING_1, PROJECT, (ev1["evidence_id"],),
                         "https://example.test/a")
        second = _finding(FINDING_2, PROJECT, (ev2["evidence_id"],),
                          "https://example.test/b")
        path = self.write_report(PROJECT, [first, second])
        record = analyze_findings_for_report(PROJECT, path)
        self.assertEqual([i["finding_id"] for i in record.items],
                         [FINDING_1, FINDING_2])
        self.assertEqual(record.summary["total_findings"], 2)

    def test_source_report_is_not_modified(self):
        path, _, _ = self.verified_setup()
        before = path.read_bytes()
        analyze_and_save_findings(PROJECT, path)
        self.assertEqual(path.read_bytes(), before)
        self.assertEqual(hashlib.sha256(before).hexdigest(),
                         hashlib.sha256(path.read_bytes()).hexdigest())

    def test_report_without_findings_is_valid(self):
        self.create_project()
        path = self.write_report(PROJECT, [])
        record = analyze_findings_for_report(PROJECT, path)
        self.assertEqual(record.items, ())
        self.assertEqual(record.summary["total_findings"], 0)
        self.assertEqual(record.review_status, "pending")

    def test_finding_severity_and_status_are_not_rewritten(self):
        path, finding, _ = self.verified_setup()
        record = analyze_findings_for_report(PROJECT, path)
        payload = json.loads(path.read_text(encoding="utf-8"))
        stored = payload["result"]["findings"][0]
        self.assertEqual(stored["severity"], finding.severity.value)
        self.assertEqual(stored["status"], finding.status.value)
        self.assertNotIn("severity", record.items[0])
        self.assertNotIn("status", record.items[0])


class ProvenanceTests(_WorkflowTestCase):
    def test_provenance_fields_match_actual_file(self):
        path, _, _ = self.verified_setup()
        record = analyze_findings_for_report(PROJECT, path)
        self.assertEqual(record.source_report_id, path.name)
        self.assertEqual(record.source_report_path,
                         f"reports/{path.name}")
        self.assertEqual(record.source_report_sha256,
                         hashlib.sha256(path.read_bytes()).hexdigest())
        self.assertEqual(record.source_report_inspection_type, "unified_qa")

    def test_report_from_workflow_result_dataclass_is_supported(self):
        self.create_project()
        evidence = self.register_evidence(PROJECT, FINDING_1,
                                          "https://example.test/a")
        finding = _finding(FINDING_1, PROJECT, (evidence["evidence_id"],),
                           "https://example.test/a")
        result = UnifiedQAWorkflowResult(
            project_id=PROJECT,
            status=ResultStatus.NEEDS_REVIEW,
            frontend=None,
            website_discovery=None,
            generic_uat=None,
            authentication_discovery=None,
            stages=(),
            evidence_ids=(evidence["evidence_id"],),
            findings=(finding,),
        )
        path = report_manager.save_inspection_report(PROJECT, "unified_qa", result)
        record = analyze_findings_for_report(PROJECT, path.name)
        self.assertEqual([i["finding_id"] for i in record.items],
                         [finding.finding_id])
        self.assertTrue(record.items[0]["evidence_verified"])

    def test_absolute_report_path_is_accepted_when_inside_reports(self):
        path, _, _ = self.verified_setup()
        record = analyze_findings_for_report(PROJECT, str(path.resolve()))
        self.assertEqual(record.source_report_id, path.name)

    def test_missing_report_is_rejected(self):
        self.create_project()
        self.assert_error("report_not_found", analyze_findings_for_report,
                          PROJECT, "reports/unified_qa_missing.json")

    def test_invalid_json_report_is_rejected(self):
        project_dir = self.create_project()
        bad = project_dir / "reports" / "unified_qa_bad.json"
        bad.write_text("{not json", encoding="utf-8")
        self.assert_error("report_unreadable", analyze_findings_for_report,
                          PROJECT, bad.name)

    def test_wrong_inspection_type_is_rejected(self):
        project_dir = self.create_project()
        payload = {
            "schema_version": 1,
            "inspection_type": "frontend_qa",
            "project_id": PROJECT,
            "result": {"findings": []},
        }
        path = project_dir / "reports" / "unified_qa_wrongtype.json"
        path.write_text(json.dumps(payload), encoding="utf-8")
        self.assert_error("report_wrong_type", analyze_findings_for_report,
                          PROJECT, path.name)

    def test_report_project_mismatch_is_rejected(self):
        project_dir = self.create_project()
        payload = {
            "schema_version": 1,
            "inspection_type": "unified_qa",
            "project_id": "SOME-OTHER-PROJECT",
            "result": {"findings": []},
        }
        path = project_dir / "reports" / "unified_qa_mismatch.json"
        path.write_text(json.dumps(payload), encoding="utf-8")
        self.assert_error("report_project_mismatch",
                          analyze_findings_for_report, PROJECT, path.name)

    def test_invalid_finding_entry_is_rejected(self):
        self.create_project()
        path = self.write_report(PROJECT, [], result={"findings": [{"bad": 1}]})
        self.assert_error("report_finding_invalid",
                          analyze_findings_for_report, PROJECT, path.name)

    def test_duplicate_finding_ids_are_rejected(self):
        self.create_project()
        finding = _finding(FINDING_1, PROJECT)
        path = self.write_report(PROJECT, [finding, finding])
        self.assert_error("report_finding_duplicate",
                          analyze_findings_for_report, PROJECT, path.name)

    def test_path_traversal_is_rejected(self):
        self.create_project()
        for candidate in ("../project_config.json", "../../evil.json",
                          "sub/unified_qa_x.json"):
            self.assert_error("report_outside_project",
                              analyze_findings_for_report, PROJECT, candidate)

    def test_absolute_path_outside_project_is_rejected(self):
        project_dir = self.create_project()
        outside = project_dir.parent / "unified_qa_outside.json"
        outside.write_text("{}", encoding="utf-8")
        self.assert_error("report_outside_project",
                          analyze_findings_for_report, PROJECT, str(outside))

    def test_non_report_filename_is_rejected(self):
        self.create_project()
        self.assert_error("file_name_invalid", analyze_findings_for_report,
                          PROJECT, "project_config.json")


class EvidenceTests(_WorkflowTestCase):
    def test_valid_evidence_is_verified_with_real_metadata(self):
        path, _, evidence = self.verified_setup()
        record = analyze_findings_for_report(PROJECT, path)
        item = record.items[0]
        self.assertTrue(item["evidence_verified"])
        self.assertEqual(item["evidence_status"], "verified")
        self.assertIsNone(item["skipped_reason"])
        reference = record.evidence_references[0]
        self.assertTrue(reference["verified"])
        self.assertEqual(reference["evidence_id"], evidence["evidence_id"])
        self.assertEqual(reference["sha256"], evidence["sha256"])
        self.assertEqual(record.summary["evidence_verified_findings"], 1)

    def test_missing_evidence_is_not_treated_as_valid(self):
        self.create_project()
        finding = _finding(FINDING_1, PROJECT, ("EV-UNKNOWN-1",))
        path = self.write_report(PROJECT, [finding])
        record = analyze_findings_for_report(PROJECT, path)
        item = record.items[0]
        self.assertFalse(item["evidence_verified"])
        self.assertEqual(item["evidence_status"], "missing")
        self.assertEqual(item["analysis_status"], "blocked_unverified_evidence")
        self.assertIn("EV-UNKNOWN-1", item["skipped_reason"])
        self.assertFalse(record.evidence_references[0]["present_in_index"])
        self.assertEqual(record.summary["blocked_unverified_evidence"], 1)

    def test_tampered_evidence_file_is_not_valid(self):
        path, finding, evidence = self.verified_setup()
        project_dir = project_manager.get_project_directory(PROJECT)
        shot = project_dir / "evidence" / "screenshots" / f"{FINDING_1}.png"
        shot.write_bytes(b"tampered")
        record = analyze_findings_for_report(PROJECT, path)
        self.assertFalse(record.items[0]["evidence_verified"])
        self.assertEqual(record.items[0]["evidence_status"], "unverified")
        self.assertFalse(record.evidence_references[0]["verified"])

    def test_finding_without_evidence_is_blocked_but_kept(self):
        self.create_project()
        finding = _finding(FINDING_1, PROJECT)
        path = self.write_report(PROJECT, [finding])
        record = analyze_findings_for_report(PROJECT, path)
        self.assertEqual(len(record.items), 1)
        self.assertEqual(record.items[0]["evidence_status"], "no_evidence")
        self.assertEqual(record.items[0]["analysis_status"], "blocked_no_evidence")
        self.assertEqual(record.summary["blocked_no_evidence"], 1)

    def test_mixed_findings_are_counted_separately(self):
        self.create_project()
        present = self.register_evidence(PROJECT, FINDING_1, "https://example.test/a")
        first = _finding(FINDING_1, PROJECT, (present["evidence_id"],),
                         "https://example.test/a")
        second = _finding(FINDING_2, PROJECT, ("EV-MISSING",),
                          "https://example.test/b")
        path = self.write_report(PROJECT, [first, second])
        record = analyze_findings_for_report(PROJECT, path)
        self.assertEqual(record.summary["total_findings"], 2)
        self.assertEqual(record.summary["evidence_verified_findings"], 1)
        self.assertEqual(record.summary["blocked_unverified_evidence"], 1)

    def test_evidence_from_another_namespace_is_not_visible(self):
        self.create_project()
        self.create_client(CLIENT_A)
        legacy_evidence = self.register_evidence(
            PROJECT, FINDING_1, "https://example.test/a")
        finding = _finding(FINDING_1, PROJECT, (legacy_evidence["evidence_id"],))
        path = self.write_report(PROJECT, [finding], client_id=CLIENT_A)
        record = analyze_findings_for_report(PROJECT, path, client_id=CLIENT_A)
        self.assertEqual(record.items[0]["evidence_status"], "missing")


class IsolationTests(_WorkflowTestCase):
    def test_client_namespace_isolation(self):
        self.create_client(CLIENT_A)
        self.create_client(CLIENT_B)
        evidence = self.register_evidence(
            PROJECT, FINDING_1, "https://example.test/a", client_id=CLIENT_A)
        finding = _finding(FINDING_1, PROJECT, (evidence["evidence_id"],))
        path_a = self.write_report(PROJECT, [finding], client_id=CLIENT_A)

        record_a, sidecar = analyze_and_save_findings(
            PROJECT, path_a, client_id=CLIENT_A)
        self.assertEqual(record_a.client_id, CLIENT_A)
        self.assertIn(f"/clients/{CLIENT_A}/projects/", sidecar.as_posix())
        self.assertNotIn(f"/clients/{CLIENT_B}/", sidecar.as_posix())

        self.assert_error("report_not_found", analyze_findings_for_report,
                          PROJECT, path_a.name, client_id=CLIENT_B)

    def test_project_isolation(self):
        self.create_project(PROJECT)
        self.create_project(OTHER_PROJECT)
        finding = _finding(FINDING_1, PROJECT)
        path = self.write_report(PROJECT, [finding])
        self.assert_error("report_not_found", analyze_findings_for_report,
                          OTHER_PROJECT, path.name)

    def test_sidecar_load_is_namespace_bound(self):
        self.create_project()
        self.create_client(CLIENT_A)
        evidence = self.register_evidence(
            PROJECT, FINDING_1, "https://example.test/a", client_id=CLIENT_A)
        finding = _finding(FINDING_1, PROJECT, (evidence["evidence_id"],))
        path = self.write_report(PROJECT, [finding], client_id=CLIENT_A)
        _, sidecar = analyze_and_save_findings(PROJECT, path, client_id=CLIENT_A)
        copied = (project_manager.get_project_directory(PROJECT)
                  / "reports" / sidecar.name)
        shutil.copy2(sidecar, copied)
        self.assert_error("sidecar_namespace_mismatch", load_analysis_record,
                          PROJECT, copied.name)


class PersistenceTests(_WorkflowTestCase):
    def test_sidecar_is_saved_and_read_back(self):
        path, _, _ = self.verified_setup()
        record, sidecar = analyze_and_save_findings(PROJECT, path)
        self.assertTrue(sidecar.is_file())
        self.assertEqual(sidecar.parent, path.parent)
        self.assertTrue(sidecar.name.startswith("ai_finding_analysis_"))
        loaded = load_analysis_record(PROJECT, sidecar.name)
        self.assertEqual(loaded.to_dict(), record.to_dict())

    def test_atomic_write_failure_leaves_no_partial_sidecar(self):
        path, _, _ = self.verified_setup()
        record = analyze_findings_for_report(PROJECT, path)
        with patch("modules.ai_workflow.os.replace", side_effect=OSError("disk full")):
            self.assert_error("sidecar_write_failed", save_analysis_record, record)
        reports = path.parent
        self.assertEqual(list(reports.glob("ai_finding_analysis_*.json")), [])
        self.assertEqual(list(reports.glob(".ai_finding_analysis_tmp_*")), [])
        json.loads(path.read_text(encoding="utf-8"))  # source still intact

    def test_sidecar_does_not_overwrite_source_report(self):
        path, _, _ = self.verified_setup()
        before = hashlib.sha256(path.read_bytes()).hexdigest()
        _, sidecar = analyze_and_save_findings(PROJECT, path)
        self.assertNotEqual(sidecar, path)
        self.assertTrue(path.is_file())
        self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), before)

    def test_sidecar_load_rejects_schema_tampering(self):
        path, _, _ = self.verified_setup()
        _, sidecar = analyze_and_save_findings(PROJECT, path)
        payload = json.loads(sidecar.read_text(encoding="utf-8"))
        payload["schema_version"] = "ai_finding_analysis/v9"
        sidecar.write_text(json.dumps(payload), encoding="utf-8")
        self.assert_error("record_schema_mismatch", load_analysis_record,
                          PROJECT, sidecar.name)

    def test_sidecar_load_rejects_path_traversal(self):
        self.verified_setup()
        self.assert_error("sidecar_outside_project", load_analysis_record,
                          PROJECT, "../project_config.json")

    def test_sidecar_is_utf8_json_with_final_newline(self):
        path, _, _ = self.verified_setup()
        _, sidecar = analyze_and_save_findings(PROJECT, path)
        raw = sidecar.read_bytes()
        self.assertTrue(raw.endswith(b"\n"))
        raw.decode("utf-8")
        self.assertIsInstance(json.loads(raw), dict)


class ConfigurationRobustnessTests(_WorkflowTestCase):
    def test_malformed_ai_environment_does_not_break_ai_off_contract(self):
        path, _, _ = self.verified_setup()
        env = {
            "AI_QA_AI_ENABLED": "maybe",
            "AI_QA_AI_PROVIDER": "some-cloud",
            "AI_QA_AI_ENDPOINT": "not-a-url",
            "AI_QA_AI_TIMEOUT": "abc",
        }
        with patch.dict(os.environ, env, clear=False):
            record = analyze_findings_for_report(PROJECT, path)
        self.assertFalse(record.ai_used)
        self.assertEqual(record.analysis_mode, ANALYSIS_MODE)
        self.assertEqual(record.review_status, "pending")


if __name__ == "__main__":
    unittest.main()
