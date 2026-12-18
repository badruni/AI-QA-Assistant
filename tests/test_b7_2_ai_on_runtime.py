"""B7-2 AI-on runtime path tests (V1-C1.1 prerequisite).

The B7-2 checkpoint verified AI-on at schema and provider level with
mock-based tests, but never executed ``analyze_findings_for_report`` with
``ai_enabled=True`` end to end. These tests close that gap fully offline:
``_ai_on_explanations`` is patched so no live provider is contacted.

Covered contracts:
1. AI-on analysis builds a valid v2 record with provider-origin items
   (regression for the missing ``_build_ai_on_items`` symbol).
2. Provider fallback is reported honestly (``ai.used`` / ``ai.fallback_used``
   / ``ai.error`` per B7-2 design table).
3. Explanation validation failures are counted instead of crashing
   (regression for the undefined ``failures`` counter).
4. Menu 18 forwards the environment AI configuration while remaining
   AI-off by default (B7-2 design: "AI-off by default, AI-on if configured").
"""

import io
import contextlib
import os
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

_TMP_ROOT = Path(tempfile.mkdtemp(prefix="b7_2_ai_on_runtime_"))
if os.environ.get("AI_QA_TEST_RUNNER_ACTIVE") != "1":
    (_TMP_ROOT / "projects").mkdir(parents=True, exist_ok=True)
    os.environ["AI_QA_DATA_DIR"] = str(_TMP_ROOT)

import atexit


def _cleanup_tmp_root():
    shutil.rmtree(_TMP_ROOT, ignore_errors=True)


atexit.register(_cleanup_tmp_root)

from core import (  # noqa: E402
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
from modules import ai_workflow  # noqa: E402
from modules import ai_finding_explainer  # noqa: E402
from modules import frontend_scanner  # noqa: E402
from modules.ai_integration import AIIntegrationConfig  # noqa: E402
from modules.ai_workflow import (  # noqa: E402
    ANALYSIS_MODE_AI_ON,
    SCHEMA_VERSION_V2,
    analyze_findings_for_report,
    load_analysis_record,
    save_analysis_record,
)

PROJECT = "B72R-PROJECT"
FINDING_1 = "FND-B72R-20261218-0001"
FINDING_2 = "FND-B72R-20261218-0002"
AI_EXPLANATION = (
    "Temuan ini menunjukkan halaman gagal dimuat berdasarkan bukti "
    "screenshot yang terlampir pada laporan inspeksi."
)

AI_CFG = AIIntegrationConfig(
    ai_enabled=True,
    ai_provider="ollama",
    ai_model="qwen2.5:3b",
    ai_endpoint="http://localhost:11434",
)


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
        first_seen_at="2026-12-18T08:00:00Z",
        last_seen_at="2026-12-18T08:00:00Z",
        occurrence_count=1,
        fingerprint=f"fingerprint-{finding_id}",
    )


class _FlakyProvider:
    """Deterministic stand-in: first call succeeds, later calls fail.

    Exercises the REAL partial-fallback path of AIFindingExplainer
    (``_explain_with_ai`` catches per-finding errors and substitutes the
    deterministic template while still returning ``success=True``).
    """

    def __init__(self):
        self.calls = 0

    def is_available(self):
        return True

    def generate(self, prompt, response_format=None):
        self.calls += 1
        if self.calls > 1:
            raise RuntimeError("simulated provider failure on finding 2")
        return "Halaman gagal dimuat sehingga pengguna tidak dapat melanjutkan tugas."


class _AiOnTestCase(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.data_root = Path(self.temp.name)
        self.legacy_projects = self.data_root / "projects"
        self.legacy_projects.mkdir(parents=True, exist_ok=True)
        for module in (
            project_manager, report_manager, evidence_manager, frontend_scanner,
        ):
            self._patch(module, "PROJECTS_DIR", self.legacy_projects)
        self._patch(data_paths, "DATA_ROOT", self.data_root)
        self._patch(data_paths, "PROJECTS_DIR", self.legacy_projects)

    def _patch(self, module, attribute, value):
        patcher = patch.object(module, attribute, value)
        patcher.start()
        self.addCleanup(patcher.stop)

    def create_project(self, project_id=PROJECT):
        return project_manager.create_project(
            project_id, "B7-2R Project", "https://example.test"
        )

    def write_report(self, project_id=PROJECT, findings=()):
        result = {
            "status": "Needs Review",
            "findings": [finding.to_dict() for finding in findings],
            "evidence_ids": [eid for f in findings for eid in f.evidence_ids],
        }
        return report_manager.save_inspection_report(
            project_id, "unified_qa", result
        )

    def register_evidence(self, project_id, finding_id, page_url,
                          content=b"fake-png-bytes"):
        project_dir = project_manager.get_project_directory(project_id)
        shot = project_dir / "evidence" / "screenshots" / f"{finding_id}.png"
        shot.parent.mkdir(parents=True, exist_ok=True)
        shot.write_bytes(content)
        return evidence_manager.register_evidence(
            project_id, str(shot), "screenshot", source="b72r-test",
            page_url=page_url, related_finding_ids=[finding_id],
        )

    def verified_setup(self):
        self.create_project()
        record = self.register_evidence(PROJECT, FINDING_1,
                                        "https://example.test/fail")
        finding = _finding(FINDING_1, PROJECT, (record["evidence_id"],))
        path = self.write_report(PROJECT, [finding])
        return path, finding, record

    def verified_setup_two(self):
        self.create_project()
        rec1 = self.register_evidence(PROJECT, FINDING_1,
                                      "https://example.test/fail")
        rec2 = self.register_evidence(PROJECT, FINDING_2,
                                      "https://example.test/second")
        f1 = _finding(FINDING_1, PROJECT, (rec1["evidence_id"],),
                      url="https://example.test/fail")
        f2 = _finding(FINDING_2, PROJECT, (rec2["evidence_id"],),
                      url="https://example.test/second")
        path = self.write_report(PROJECT, [f1, f2])
        return path


class AiOnAnalyzeTests(_AiOnTestCase):
    """AI-on analyze_findings_for_report runtime path."""

    def test_ai_on_analyze_builds_v2_record_with_ai_items(self):
        path, _, _ = self.verified_setup()
        with patch.object(
            ai_workflow, "_ai_on_explanations",
            return_value=([AI_EXPLANATION], None),
        ) as mocked:
            record = analyze_findings_for_report(PROJECT, path, ai_config=AI_CFG)

        mocked.assert_called_once()
        data = record.to_dict()

        self.assertEqual(data["schema_version"], SCHEMA_VERSION_V2)
        self.assertEqual(data["analysis_mode"], ANALYSIS_MODE_AI_ON)
        self.assertIs(data["ai_enabled"], True)
        self.assertIs(data["ai_used"], True)
        self.assertIs(data["ai"]["enabled"], True)
        self.assertIs(data["ai"]["used"], True)
        self.assertIs(data["ai"]["fallback_used"], False)
        self.assertIsNone(data["ai"]["error"])
        self.assertEqual(data["ai"]["provider"], "ollama")
        self.assertEqual(data["ai"]["model"], "qwen2.5:3b")

        self.assertEqual(len(data["items"]), 1)
        item = data["items"][0]
        self.assertEqual(item["origin"], "ai")
        self.assertEqual(item["evidence_status"], "verified")
        self.assertIs(item["evidence_verified"], True)
        self.assertEqual(item["analysis_status"], "ai_pending_review")
        self.assertEqual(item["explanation"], AI_EXPLANATION)
        self.assertTrue(item["validation"]["claims_no_new_status"])
        self.assertTrue(item["validation"]["length_ok"])

        summary = data["summary"]
        self.assertEqual(summary["total_findings"], 1)
        self.assertEqual(summary["ai_items"], 1)
        self.assertEqual(summary["deterministic_items"], 0)
        self.assertEqual(summary["evidence_verified_findings"], 1)
        self.assertEqual(summary["validation_failures"], 0)

        self.assertIs(data["requires_human_review"], True)
        self.assertEqual(data["review_status"], "pending")

        # v2 sidecar persistence round-trip.
        sidecar = save_analysis_record(record)
        loaded = load_analysis_record(PROJECT, sidecar.name)
        self.assertEqual(loaded.schema_version, SCHEMA_VERSION_V2)
        self.assertEqual(loaded.analysis_id, record.analysis_id)

    def test_ai_on_fallback_is_reported_honestly(self):
        path, _, _ = self.verified_setup()
        with patch.object(
            ai_workflow, "_ai_on_explanations",
            return_value=([AI_EXPLANATION], "provider_unavailable"),
        ):
            record = analyze_findings_for_report(PROJECT, path, ai_config=AI_CFG)

        data = record.to_dict()
        self.assertEqual(data["schema_version"], SCHEMA_VERSION_V2)
        self.assertEqual(data["analysis_mode"], ANALYSIS_MODE_AI_ON)
        self.assertIs(data["ai_enabled"], True)
        self.assertIs(data["ai_used"], False)
        self.assertIs(data["ai"]["enabled"], True)
        self.assertIs(data["ai"]["used"], False)
        self.assertIs(data["ai"]["fallback_used"], True)
        self.assertEqual(data["ai"]["error"], "provider_unavailable")

        # Fallback records must still persist and reload as valid v2.
        sidecar = save_analysis_record(record)
        loaded = load_analysis_record(PROJECT, sidecar.name)
        self.assertEqual(loaded.schema_version, SCHEMA_VERSION_V2)

    def test_ai_on_empty_findings_reports_provider_not_used(self):
        self.create_project()
        path = self.write_report(PROJECT, [])
        record = analyze_findings_for_report(PROJECT, path, ai_config=AI_CFG)
        data = record.to_dict()
        self.assertEqual(data["schema_version"], SCHEMA_VERSION_V2)
        self.assertEqual(data["analysis_mode"], ANALYSIS_MODE_AI_ON)
        self.assertIs(data["ai_used"], False)
        self.assertIs(data["ai"]["fallback_used"], True)
        self.assertEqual(data["ai"]["error"], "no_findings")
        self.assertEqual(data["items"], [])

    def test_ai_on_partial_provider_fallback_is_reported_honestly(self):
        """B7-2 design lines 80/81/127: partial fallback must be visible.

        The explainer's per-finding error handling substitutes the
        deterministic template for a failed finding while still returning
        ``success=True, fallback_used=False``. The record must not claim a
        clean provider run in that case: ``ai.fallback_used`` must be true,
        ``ai.error`` must be set, and the substituted item must carry
        ``origin="deterministic"``.
        """
        path = self.verified_setup_two()
        flaky = _FlakyProvider()
        with patch.object(ai_finding_explainer, "create_provider",
                          return_value=flaky):
            record = analyze_findings_for_report(PROJECT, path, ai_config=AI_CFG)

        data = record.to_dict()
        self.assertEqual(flaky.calls, 2, "provider harus dicoba untuk kedua temuan")
        self.assertEqual(len(data["items"]), 2)

        # Per-item provenance (design line 127 / 619).
        self.assertEqual(data["items"][0]["origin"], "ai")
        self.assertEqual(data["items"][1]["origin"], "deterministic")
        self.assertEqual(data["summary"]["ai_items"], 1)
        self.assertEqual(data["summary"]["deterministic_items"], 1)

        # Record-level honesty (design lines 77/80/81).
        self.assertIs(data["ai"]["used"], True)
        self.assertIs(data["ai"]["fallback_used"], True)
        self.assertEqual(data["ai"]["error"], "provider_partial_fallback")

        # Persistable as valid v2.
        sidecar = save_analysis_record(record)
        loaded = load_analysis_record(PROJECT, sidecar.name)
        self.assertEqual(loaded.schema_version, SCHEMA_VERSION_V2)

    def test_ai_on_items_counts_validation_failures_without_crash(self):
        finding = _finding(FINDING_1, PROJECT, ("EV-1",))
        states = {"EV-1": {"present": True, "verified": True}}
        # Too-short explanation fails length_ok -> must be counted, not crash.
        items, summary = ai_workflow._ai_on_items(
            [finding], states, {}, ["pendek"], AI_CFG,
        )
        self.assertEqual(len(items), 1)
        self.assertEqual(summary["validation_failures"], 1)
        self.assertEqual(summary["ai_items"], 1)
        self.assertEqual(summary["evidence_verified_findings"], 1)
        self.assertFalse(items[0]["validation"]["length_ok"])


class Menu18ConfigTests(_AiOnTestCase):
    """Menu 18 must forward env AI config while staying AI-off by default."""

    def _run_menu18(self, env):
        self.create_project()
        path = self.write_report(
            PROJECT, [_finding(FINDING_1, PROJECT, ())],
        )
        self.assertTrue(Path(path).is_file())
        real_record = analyze_findings_for_report(PROJECT, path)
        buffer = io.StringIO()
        with patch.dict(os.environ, env, clear=False), \
                patch.object(
                    ai_workflow, "analyze_findings_for_report",
                    return_value=real_record,
                ) as mocked, \
                contextlib.redirect_stdout(buffer):
            import agent
            returned = agent.ai_finding_analysis_menu(PROJECT)
        return mocked, returned, buffer.getvalue()

    def test_menu_18_forwards_enabled_ai_config_from_env(self):
        mocked, returned, output = self._run_menu18({
            "AI_QA_AI_ENABLED": "true",
            "AI_QA_AI_PROVIDER": "ollama",
            "AI_QA_AI_MODEL": "qwen2.5:3b",
        })

        self.assertEqual(returned, PROJECT)
        kwargs = mocked.call_args
        self.assertIsNotNone(kwargs, "menu tidak memanggil analyze: " + output)
        self.assertIsNotNone(
            kwargs.kwargs.get("ai_config"), "ai_config tidak diteruskan: " + output
        )
        self.assertIs(kwargs.kwargs["ai_config"].ai_enabled, True)
        self.assertEqual(kwargs.kwargs["ai_config"].ai_model, "qwen2.5:3b")
        self.assertNotIn("[ERROR] AI Finding Analysis gagal", output)

    def test_menu_18_defaults_to_ai_off_without_env(self):
        env = {key: os.environ.get(key) for key in (
            "AI_QA_AI_ENABLED", "AI_QA_AI_PROVIDER", "AI_QA_AI_MODEL",
            "AI_QA_AI_ENDPOINT",
        )}
        for key, value in list(env.items()):
            if value is None:
                env.pop(key)
        mocked, returned, output = self._run_menu18(env)

        self.assertEqual(returned, PROJECT)
        kwargs = mocked.call_args
        self.assertIsNotNone(kwargs, "menu tidak memanggil analyze: " + output)
        self.assertIsNotNone(
            kwargs.kwargs.get("ai_config"), "ai_config tidak diteruskan: " + output
        )
        self.assertIs(kwargs.kwargs["ai_config"].ai_enabled, False)
        self.assertIn("AI OFF: ai_enabled=False, ai_used=False", output)
        self.assertNotIn("[ERROR] AI Finding Analysis gagal", output)

    def test_menu_18_does_not_claim_sidecar_saved(self):
        """R-2 (option B): the menu never writes a sidecar, so it must not
        claim that one was saved (design step 4 was documentation-only)."""
        _, _, output = self._run_menu18({})
        self.assertNotIn("Sidecar disimpan", output)
        self.assertIn("Sidecar analisis tidak disimpan", output)


if __name__ == "__main__":
    unittest.main()
