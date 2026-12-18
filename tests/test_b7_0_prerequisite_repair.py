"""Regression tests for Checkpoint B7-0 prerequisite repairs.

Covers the four defects recorded in
``docs/AI_QA_ASSISTANT_CHECKPOINT_AI_WORKFLOW_INTEGRATION_DESIGN_20261215.md``:

* G-01 — menu 7 called ``generate_document_draft``/``list_project_document_drafts``
  with a ``client_id`` keyword that did not exist (TypeError).
* G-02 — ``AIIntegrationManager.explain_findings`` indexed the deterministic
  fallback *dict* by finding index, raising ``KeyError`` whenever the AI layer
  reported failure and fallback was enabled.
* G-03 — the AI prompt/fallback read ``http_status``/``test_status``/``evidence_id``
  attributes that ``core.findings.Finding`` does not define, so the reported
  technical metadata was always absent.
* G-06 — draft creation/listing ignored the client namespace, so client drafts
  landed in the legacy single-tenant store.

All storage tests use a temporary DataRoot. No AI provider, network call, or
production DataRoot is required.
"""

import contextlib
import io
import json
import os
import shutil
import tempfile
import unittest
from dataclasses import asdict
from inspect import signature
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

_TMP_ROOT = Path(tempfile.mkdtemp(prefix="b7_0_prereq_test_"))
_ORIGINAL_DATA_DIR = os.environ.get("AI_QA_DATA_DIR")
_UNDER_RUNNER = os.environ.get("AI_QA_TEST_RUNNER_ACTIVE") == "1"
if not _UNDER_RUNNER:
    (_TMP_ROOT / "projects").mkdir(parents=True, exist_ok=True)
    os.environ["AI_QA_DATA_DIR"] = str(_TMP_ROOT)

import atexit


def _cleanup_tmp_root():
    shutil.rmtree(_TMP_ROOT, ignore_errors=True)


atexit.register(_cleanup_tmp_root)

import agent
from core import (
    client_registry,
    data_paths,
    document_manager,
    evidence_manager,
    project_manager,
    report_manager,
    test_case_model,
)
from core.ai_provider import AIProvider
from core.evidence_manager import register_evidence
from core.findings import (
    Finding,
    FindingCategory,
    FindingConfidence,
    FindingSeverity,
    FindingSource,
    FindingStatus,
)
from modules import documentation_generator as generator
from modules.ai_finding_explainer import AIFindingExplainer, AIFindingExplainerConfig
from modules.ai_integration import AIIntegrationConfig, AIIntegrationManager

LEGACY_PROJECT = "B7-0-LEGACY"
MENU_PROJECT = "B7-0-MENU"
CLIENT_A = "b70_client_a"
CLIENT_B = "b70_client_b"
CLIENT_PROJECT = "B7-0-CLIENT"


class _FakeProvider(AIProvider):
    """Deterministic stand-in for a local/cloud AI provider."""

    def __init__(self, response="{}", available=True):
        self.response = response
        self.available = available
        self.prompts = []

    def is_available(self):
        return self.available

    def generate(self, prompt, response_format=None):
        self.prompts.append(prompt)
        if isinstance(self.response, Exception):
            raise self.response
        return self.response


class _StubExplainer:
    """Explainer stub implementing the full AIIntegrationManager contract.

    The manager requires four members on any injected explainer:
    ``explain_findings()``, ``is_available()``,
    ``get_last_call_trace()`` and ``_deterministic_finding_explanation()``.
    A sequence of results can be provided to simulate per-call behaviour
    such as partial AI coverage (first finding answered, later finding
    falling back). The call trace is rebuilt on every call so the manager
    reads metadata that matches the result it just received.
    """

    def __init__(self, result=None, results=None):
        if results is None:
            results = [result]
        if not results:
            raise ValueError("results must not be empty")
        self._results = list(results)
        self.calls = 0
        self._trace = None

    def explain_findings(self, findings, evidence_map=None):
        current = self._results[min(self.calls, len(self._results) - 1)]
        self.calls += 1
        provider_success = bool(
            getattr(current, "success", False)
            and not getattr(current, "fallback_used", True)
        )
        self._trace = {
            "finding_id": (
                getattr(findings[0], "finding_id", None) if findings else None
            ),
            "provider_called": True,
            "provider_success": provider_success,
            "ai_error": getattr(current, "ai_error", None),
        }
        return current

    def get_last_call_trace(self):
        return self._trace

    def is_available(self):
        return True

    def _deterministic_finding_explanation(self, finding):
        # Reuse the production template verbatim so the stub cannot drift
        # from the real explainer's deterministic fallback wording.
        return AIFindingExplainer._deterministic_finding_explanation(
            self, finding
        )


def _make_finding(
    finding_id="FND-B70-20261215-0001",
    url="https://example.test/fail",
    description="Halaman gagal dimuat.",
    project_id="TEST-PROJECT",
    evidence_ids=("EV-001",),
):
    return Finding(
        finding_id=finding_id,
        project_id=project_id,
        category=FindingCategory.STRUCTURE,
        title="Halaman gagal dimuat",
        description=description,
        severity=FindingSeverity.HIGH,
        confidence=FindingConfidence.HIGH,
        status=FindingStatus.NEEDS_REVIEW,
        source=FindingSource.GENERIC_UAT,
        url=url,
        evidence_ids=tuple(evidence_ids),
        first_seen_at="2026-12-15T08:00:00Z",
        last_seen_at="2026-12-15T08:00:00Z",
        occurrence_count=1,
        fingerprint="b70fingerprint",
    )


def _make_explainer(provider):
    config = AIFindingExplainerConfig(
        enabled=True,
        provider="ollama",
        model="b7-0-fake",
        endpoint="http://127.0.0.1:9",
    )
    with patch("modules.ai_finding_explainer.create_provider", return_value=provider):
        return AIFindingExplainer(config)


class _TempDataRootTestCase(unittest.TestCase):
    """Isolate every module-level data path for the duration of a test."""

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.data_root = Path(self.temp.name)
        self.legacy_projects = self.data_root / "projects"
        self.legacy_projects.mkdir(parents=True, exist_ok=True)

        self.patches = []
        for module in (
            project_manager,
            document_manager,
            evidence_manager,
            report_manager,
            generator,
            test_case_model,
        ):
            self._patch(module, "PROJECTS_DIR", self.legacy_projects)
        self._patch(data_paths, "DATA_ROOT", self.data_root)
        self._patch(data_paths, "PROJECTS_DIR", self.legacy_projects)

    def _patch(self, module, attribute, value):
        patcher = patch.object(module, attribute, value)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.patches.append(patcher)

    def make_project(self, projects_dir, project_id, project_name="B7-0 Project"):
        project_dir = Path(projects_dir) / project_id
        (project_dir / "reports").mkdir(parents=True, exist_ok=True)
        (project_dir / "evidence").mkdir(parents=True, exist_ok=True)
        (project_dir / "project_config.json").write_text(
            json.dumps(
                {
                    "project_id": project_id,
                    "project_name": project_name,
                    "cms_url": "",
                }
            ),
            encoding="utf-8",
        )
        return project_dir

    def write_generic_uat(self, project_dir, project_id, page_url="https://example.test/"):
        payload = {
            "project_id": project_id,
            "inspection_type": "generic_uat",
            "result": {
                "status": "Needs Review",
                "pages": [
                    {
                        "page_url": page_url,
                        "title": "Home",
                        "http_status": 200,
                        "page_type": "page_load",
                        "component_summary": {"buttons": 2, "links": 1},
                        "internal_links": [],
                    }
                ],
                "findings": [],
            },
        }
        path = Path(project_dir) / "reports" / "generic_uat_test.json"
        path.write_text(json.dumps(payload), encoding="utf-8")
        return page_url


class DocumentationDraftClientIdTests(_TempDataRootTestCase):
    """G-01/G-06: draft creation and listing must accept and honor client_id."""

    def test_generate_document_draft_signature_accepts_client_id(self):
        params = signature(generator.generate_document_draft).parameters
        self.assertIn("client_id", params)
        self.assertIsNone(params["client_id"].default)

    def test_list_project_document_drafts_signature_accepts_client_id(self):
        params = signature(generator.list_project_document_drafts).parameters
        self.assertIn("client_id", params)
        self.assertIsNone(params["client_id"].default)

    def test_legacy_call_without_client_id_still_works(self):
        project_dir = self.make_project(self.legacy_projects, LEGACY_PROJECT)
        self.write_generic_uat(project_dir, LEGACY_PROJECT)

        record = generator.generate_document_draft(LEGACY_PROJECT, "UAT_Web")

        self.assertEqual(record["version"]["status"], "NEEDS_REVIEW")
        legacy_docs = generator.list_project_document_drafts(LEGACY_PROJECT)
        self.assertEqual(len(legacy_docs), 1)
        self.assertEqual(
            legacy_docs[0]["document_id"], record["manifest"]["document_id"]
        )

    def test_client_draft_is_stored_in_client_namespace_only(self):
        # Same project ID exists in the legacy and in both client namespaces so
        # listing never fails on a missing project; only the draft must differ.
        self.make_project(self.legacy_projects, CLIENT_PROJECT)
        client_registry.create_client(CLIENT_A, "Client A")
        client_registry.create_client(CLIENT_B, "Client B")
        projects_a = data_paths.get_projects_dir(CLIENT_A)
        projects_b = data_paths.get_projects_dir(CLIENT_B)
        dir_a = self.make_project(projects_a, CLIENT_PROJECT)
        self.make_project(projects_b, CLIENT_PROJECT)
        self.write_generic_uat(dir_a, CLIENT_PROJECT)

        record = generator.generate_document_draft(
            CLIENT_PROJECT, "UAT_Web", client_id=CLIENT_A
        )

        docs_a = generator.list_project_document_drafts(
            CLIENT_PROJECT, client_id=CLIENT_A
        )
        docs_b = generator.list_project_document_drafts(
            CLIENT_PROJECT, client_id=CLIENT_B
        )
        docs_legacy = generator.list_project_document_drafts(CLIENT_PROJECT)

        self.assertEqual(len(docs_a), 1)
        self.assertEqual(docs_a[0]["document_id"], record["manifest"]["document_id"])
        self.assertEqual(docs_b, [])
        self.assertEqual(docs_legacy, [])

    def test_client_draft_uses_client_evidence_not_legacy_evidence(self):
        client_registry.create_client(CLIENT_A, "Client A")
        dir_a = self.make_project(
            data_paths.get_projects_dir(CLIENT_A), CLIENT_PROJECT
        )
        page_url = self.write_generic_uat(dir_a, CLIENT_PROJECT)

        shot = dir_a / "evidence" / "shot.png"
        shot.write_bytes(b"\x89PNG\r\n\x1a\nclient-a")
        evidence = register_evidence(
            CLIENT_PROJECT,
            shot,
            "screenshot",
            source="b7-0-test",
            page_url=page_url,
            client_id=CLIENT_A,
        )

        record = generator.generate_document_draft(
            CLIENT_PROJECT, "UAT_Web", client_id=CLIENT_A
        )
        serialized = json.dumps(record["version"]["content"])
        self.assertIn(evidence["evidence_id"], serialized)


class MenuDocumentationGeneratorTests(_TempDataRootTestCase):
    """G-01: the real menu 7 handler must not hit the dropped-keyword path."""

    def _run_menu(self, project_id, active_client_id, inputs):
        buffer = io.StringIO()
        with patch.object(agent, "active_client_id", active_client_id):
            with patch("builtins.input", side_effect=inputs):
                with contextlib.redirect_stdout(buffer):
                    agent.run_documentation_generator(project_id)
        return buffer.getvalue()

    def test_menu_7_creates_draft_without_typeerror(self):
        project_dir = self.make_project(self.legacy_projects, MENU_PROJECT)
        self.write_generic_uat(project_dir, MENU_PROJECT)

        output = self._run_menu(MENU_PROJECT, None, ["1", "n", "6"])

        self.assertIn("Draft dibuat:", output)
        self.assertNotIn("[INFO] Draft tidak dapat dibuat", output)
        self.assertEqual(
            len(generator.list_project_document_drafts(MENU_PROJECT)), 1
        )

    def test_menu_7_lists_created_draft(self):
        project_dir = self.make_project(self.legacy_projects, MENU_PROJECT)
        self.write_generic_uat(project_dir, MENU_PROJECT)

        output = self._run_menu(MENU_PROJECT, None, ["1", "n", "5", "", "6"])

        self.assertIn("Dokumen User Acceptance Testing", output)
        self.assertNotIn("[INFO] Draft tidak dapat dibuat", output)

    def test_menu_7_honors_active_client_namespace(self):
        client_registry.create_client(CLIENT_A, "Client A")
        dir_a = self.make_project(
            data_paths.get_projects_dir(CLIENT_A), CLIENT_PROJECT
        )
        self.write_generic_uat(dir_a, CLIENT_PROJECT)

        output = self._run_menu(CLIENT_PROJECT, CLIENT_A, ["1", "n", "5", "", "6"])

        self.assertIn("Draft dibuat:", output)
        self.assertNotIn("[INFO] Draft tidak dapat dibuat", output)
        self.assertEqual(
            len(generator.list_project_document_drafts(
                CLIENT_PROJECT, client_id=CLIENT_A
            )),
            1,
        )


class FindingExplanationFallbackTests(_TempDataRootTestCase):
    """G-02: deterministic fallback must never break explain_findings().

    Fixture contract (Evidence Validation Gate): every finding that must
    reach the AI layer carries a real evidence ID registered through
    ``register_evidence()`` inside a temporary project evidence folder,
    and the matching ``evidence_map`` is passed to ``explain_findings()``.
    Findings with missing, unregistered, or unprovided evidence are
    asserted separately in the metadata tests below.
    """

    PROJECT_ID = "B7-0-EXPLAIN"

    def setUp(self):
        super().setUp()
        self.project_dir = self.make_project(
            self.legacy_projects, self.PROJECT_ID
        )
        self.evidence_path = self.project_dir / "evidence" / "shot.png"
        self.evidence_path.write_bytes(b"\x89PNG\r\n\x1a\nb70")
        record = register_evidence(
            self.PROJECT_ID,
            self.evidence_path,
            "screenshot",
            source="b7-0-test",
            page_url="https://example.test/fail",
        )
        self.evidence_id = record["evidence_id"]
        self.evidence_map = {self.evidence_id: record}

    def _finding(
        self,
        finding_id="FND-B70-20261215-0001",
        url="https://example.test/fail",
    ):
        return _make_finding(
            finding_id=finding_id,
            url=url,
            project_id=self.PROJECT_ID,
            evidence_ids=(self.evidence_id,),
        )

    def _manager_with(self, explainer):
        manager = AIIntegrationManager(AIIntegrationConfig(ai_enabled=False))
        manager._finding_explainer = explainer
        return manager

    def _assert_aligned(self, result, findings):
        self.assertIn("explanations", result)
        self.assertEqual(len(result["explanations"]), len(findings))
        for text in result["explanations"]:
            self.assertIsInstance(text, str)
            self.assertTrue(text.strip())
        self.assertTrue(result["requires_human_review"])

    def test_provider_unavailable_returns_deterministic_explanations(self):
        findings = [
            self._finding(),
            self._finding("FND-B70-20261215-0002", url=None),
        ]
        provider = _FakeProvider(available=False)
        explainer = _make_explainer(provider)
        manager = self._manager_with(explainer)

        result = manager.explain_findings(
            findings, evidence_map=self.evidence_map
        )

        self._assert_aligned(result, findings)
        self.assertFalse(result["ai_used"])
        self.assertTrue(result["fallback"])
        self.assertIsNotNone(result["provider_unavailable"])
        self.assertIn("https://example.test/fail", result["explanations"][0])

    def test_partial_ai_coverage_is_merged_per_finding(self):
        findings = [
            self._finding(),
            self._finding("FND-B70-20261215-0002"),
        ]
        stub = _StubExplainer(
            results=[
                SimpleNamespace(
                    success=True,
                    fallback_used=False,
                    enhanced_descriptions=["Hanya penjelasan pertama."],
                    ai_error=None,
                    provider_unavailable=None,
                ),
                SimpleNamespace(
                    success=False,
                    fallback_used=True,
                    enhanced_descriptions=[],
                    ai_error="partial failure",
                    provider_unavailable=None,
                ),
            ]
        )
        manager = self._manager_with(stub)

        result = manager.explain_findings(
            findings, evidence_map=self.evidence_map
        )

        self._assert_aligned(result, findings)
        self.assertEqual(result["explanations"][0], "Hanya penjelasan pertama.")
        self.assertIn("https://example.test/fail", result["explanations"][1])
        self.assertTrue(result["ai_used"])
        self.assertTrue(result["fallback"])
        self.assertEqual(result["ai_error"], "partial failure")

    def test_explainer_crash_uses_manager_fallback(self):
        findings = [self._finding()]

        class _CrashingExplainer:
            def explain_findings(self, findings, evidence_map=None):
                raise RuntimeError("AI layer crashed")

            def get_last_call_trace(self):
                return None

            def is_available(self):
                return True

        manager = self._manager_with(_CrashingExplainer())

        result = manager.explain_findings(
            findings, evidence_map=self.evidence_map
        )

        self._assert_aligned(result, findings)
        self.assertFalse(result["ai_used"])
        self.assertTrue(result["fallback"])
        self.assertEqual(result["ai_error"], "AI layer crashed")

    def test_ai_success_returns_ai_explanations(self):
        findings = [self._finding()]
        provider = _FakeProvider(
            response="Halaman gagal dimuat karena kesalahan server."
        )
        manager = self._manager_with(_make_explainer(provider))

        result = manager.explain_findings(
            findings, evidence_map=self.evidence_map
        )

        self._assert_aligned(result, findings)
        self.assertTrue(result["ai_used"])
        self.assertFalse(result["fallback"])
        self.assertIn("kesalahan server", result["explanations"][0])

    def test_provider_timeout_still_returns_aligned_explanations(self):
        findings = [
            self._finding(),
            self._finding("FND-B70-20261215-0002"),
        ]
        provider = _FakeProvider(response=TimeoutError("provider timed out"))
        manager = self._manager_with(_make_explainer(provider))

        result = manager.explain_findings(
            findings, evidence_map=self.evidence_map
        )

        self._assert_aligned(result, findings)
        self.assertIn("https://example.test/fail", result["explanations"][0])
        self.assertFalse(result["ai_used"])
        self.assertTrue(result["fallback"])
        self.assertIsNotNone(result["ai_error"])

    def test_invalid_provider_response_still_returns_aligned_explanations(self):
        findings = [self._finding()]
        provider = _FakeProvider(response="{}")
        manager = self._manager_with(_make_explainer(provider))

        result = manager.explain_findings(
            findings, evidence_map=self.evidence_map
        )

        self._assert_aligned(result, findings)

    def test_ai_disabled_uses_deterministic_path(self):
        findings = [self._finding()]
        manager = AIIntegrationManager(AIIntegrationConfig(ai_enabled=False))

        with patch.dict(os.environ, {"AI_QA_AI_ENABLED": "0"}):
            result = manager.explain_findings(
                findings, evidence_map=self.evidence_map
            )

        self._assert_aligned(result, findings)
        self.assertFalse(result["ai_used"])
        self.assertTrue(result["fallback"])

    def test_return_structure_is_stable(self):
        findings = [self._finding()]
        manager = AIIntegrationManager(AIIntegrationConfig(ai_enabled=False))

        with patch.dict(os.environ, {"AI_QA_AI_ENABLED": "0"}):
            result = manager.explain_findings(
                findings, evidence_map=self.evidence_map
            )

        self.assertEqual(
            set(result),
            {
                "explanations",
                "ai_used",
                "fallback",
                "ai_error",
                "provider_unavailable",
                "requires_human_review",
                "evidence_validation_metadata",
            },
        )

    def test_original_findings_are_not_mutated(self):
        findings = [
            self._finding(),
            self._finding("FND-B70-20261215-0002"),
        ]
        snapshot = [asdict(finding) for finding in findings]
        manager = self._manager_with(_make_explainer(_FakeProvider(available=False)))

        manager.explain_findings(findings, evidence_map=self.evidence_map)

        self.assertEqual([asdict(finding) for finding in findings], snapshot)

    # --- Evidence validation metadata (Evidence Validation Gate) ---

    def _ai_stub_result(self):
        return SimpleNamespace(
            success=True,
            fallback_used=False,
            enhanced_descriptions=["Penjelasan AI berbasis bukti."],
            ai_error=None,
            provider_unavailable=None,
        )

    def test_valid_evidence_metadata_marks_finding_ai_safe(self):
        findings = [self._finding()]
        stub = _StubExplainer(result=self._ai_stub_result())
        manager = self._manager_with(stub)

        result = manager.explain_findings(
            findings, evidence_map=self.evidence_map
        )

        self.assertEqual(stub.calls, 1)
        self.assertEqual(
            result["explanations"][0], "Penjelasan AI berbasis bukti."
        )
        metadata = result["evidence_validation_metadata"][0]
        self.assertEqual(metadata["finding_id"], findings[0].finding_id)
        self.assertEqual(metadata["evidence_validation_status"], "VALID")
        self.assertTrue(metadata["ai_safe"])
        self.assertTrue(metadata["ai_called"])
        self.assertEqual(metadata["ai_execution_status"], "SUCCESS")
        self.assertEqual(metadata["valid_evidence_ids"], (self.evidence_id,))
        self.assertEqual(metadata["invalid_evidence_ids"], {})
        self.assertFalse(metadata["fallback_used"])
        self.assertFalse(metadata["review_required"])

    def test_unregistered_evidence_blocks_ai_and_is_reported_invalid(self):
        findings = [
            _make_finding(
                project_id=self.PROJECT_ID,
                evidence_ids=("EV-UNREGISTERED",),
            )
        ]
        stub = _StubExplainer(result=self._ai_stub_result())
        manager = self._manager_with(stub)

        result = manager.explain_findings(
            findings, evidence_map=self.evidence_map
        )

        # Security gate: the AI layer must never be invoked for findings
        # whose evidence cannot be verified.
        self.assertEqual(stub.calls, 0)
        self.assertFalse(result["ai_used"])
        self.assertTrue(result["fallback"])
        metadata = result["evidence_validation_metadata"][0]
        self.assertEqual(metadata["evidence_validation_status"], "INVALID")
        self.assertFalse(metadata["ai_safe"])
        self.assertEqual(
            metadata["invalid_evidence_ids"],
            {"EV-UNREGISTERED": "not_registered"},
        )
        self.assertTrue(metadata["review_required"])

    def test_registered_evidence_missing_from_map_is_rejected(self):
        findings = [self._finding()]
        stub = _StubExplainer(result=self._ai_stub_result())
        manager = self._manager_with(stub)

        # Evidence is registered and physically valid, but the caller did
        # not supply it in evidence_map: the gate must still reject it.
        result = manager.explain_findings(findings, evidence_map={})

        self.assertEqual(stub.calls, 0)
        metadata = result["evidence_validation_metadata"][0]
        self.assertEqual(metadata["evidence_validation_status"], "INVALID")
        self.assertEqual(
            metadata["invalid_evidence_ids"],
            {self.evidence_id: "not_registered"},
        )
        self.assertFalse(metadata["ai_safe"])
        self.assertTrue(result["fallback"])

    def test_finding_without_evidence_is_not_provided_and_review_required(self):
        findings = [
            _make_finding(project_id=self.PROJECT_ID, evidence_ids=())
        ]
        stub = _StubExplainer(result=self._ai_stub_result())
        manager = self._manager_with(stub)

        result = manager.explain_findings(
            findings, evidence_map=self.evidence_map
        )

        self.assertEqual(stub.calls, 0)
        self.assertTrue(result["fallback"])
        metadata = result["evidence_validation_metadata"][0]
        self.assertEqual(metadata["evidence_validation_status"], "NOT_PROVIDED")
        self.assertFalse(metadata["ai_safe"])
        self.assertTrue(metadata["review_required"])
        self.assertEqual(metadata["valid_evidence_ids"], ())


class FindingMetadataTruthfulnessTests(unittest.TestCase):
    """G-03: no phantom metadata is read, invented, or echoed."""

    def test_finding_contract_has_no_http_status_or_test_status(self):
        finding = _make_finding()
        self.assertFalse(hasattr(finding, "http_status"))
        self.assertFalse(hasattr(finding, "test_status"))
        self.assertFalse(hasattr(finding, "evidence_id"))
        self.assertEqual(finding.evidence_ids, ("EV-001",))

    def test_phantom_attributes_do_not_inject_http_status(self):
        finding = _make_finding(description="Halaman gagal dimuat.")
        # Simulate the pre-B7-0 test fixture that monkey-patched attributes the
        # dataclass does not declare.
        object.__setattr__(finding, "http_status", 500)
        object.__setattr__(finding, "test_status", "failed")

        manager = AIIntegrationManager(AIIntegrationConfig(ai_enabled=False))
        with patch.dict(os.environ, {"AI_QA_AI_ENABLED": "0"}):
            result = manager.explain_findings([finding])

        text = result["explanations"][0]
        self.assertEqual(
            text,
            "Terdapat issue pada https://example.test/fail Halaman gagal dimuat.",
        )
        self.assertNotIn("respons HTTP", text)
        self.assertNotIn("status pengujian", text)

    def test_prompt_context_uses_only_real_finding_metadata(self):
        finding = _make_finding(description="Halaman gagal dimuat.")
        object.__setattr__(finding, "http_status", 500)
        provider = _FakeProvider(response="Halaman gagal dimuat pada server.")
        explainer = _make_explainer(provider)

        explainer.explain_findings(
            [finding], evidence_map={"EV-001": {"file_path": "evidence/shot.png"}}
        )

        self.assertTrue(provider.prompts)
        prompt = provider.prompts[0]
        self.assertIn("URL: https://example.test/fail", prompt)
        self.assertIn("Evidence ID: EV-001", prompt)
        self.assertIn("Evidence File (EV-001): evidence/shot.png", prompt)
        self.assertNotIn("HTTP Status", prompt)
        self.assertNotIn("Test Status", prompt)


if __name__ == "__main__":
    unittest.main()
