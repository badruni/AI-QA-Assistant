"""Regression tests for ``agent.run_ai_scenario_menu`` (menu 13).

These tests call the real menu function with a synthetic Unified QA report and a
temporary project directory. They deliberately do not re-implement the
dict-to-SimpleNamespace conversion: the older
``test_scenario_generator_ui_type.py`` did that and therefore could not detect
the real menu defect fixed in Checkpoint 15C.

No Ollama instance, external network, or user DataRoot is required.
"""
import contextlib
import io
import json
import os
import re
import shutil
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

_TMP_ROOT = Path(tempfile.mkdtemp(prefix="menu13_agent_test_"))
(_TMP_ROOT / "projects").mkdir(parents=True, exist_ok=True)
_ORIGINAL_DATA_DIR = os.environ.get("AI_QA_DATA_DIR")
_UNDER_RUNNER = os.environ.get("AI_QA_TEST_RUNNER_ACTIVE") == "1"
if not _UNDER_RUNNER:
    os.environ["AI_QA_DATA_DIR"] = str(_TMP_ROOT)

import atexit


def _cleanup():
    if not _UNDER_RUNNER:
        if _ORIGINAL_DATA_DIR is None:
            os.environ.pop("AI_QA_DATA_DIR", None)
        else:
            os.environ["AI_QA_DATA_DIR"] = _ORIGINAL_DATA_DIR
    shutil.rmtree(_TMP_ROOT, ignore_errors=True)


atexit.register(_cleanup)

import agent
from core.test_case_model import (
    AutomationStatus,
    Confidence,
    GeneratedBy,
    ReviewStatus,
    TestCase,
    TestCaseCategory,
    TestCaseStore,
    TestStep,
    TestStepAction,
)
from modules.ai_scenario_enhancer import EnhancementResult

PROJECT_ID = "M13TEST"
BASE_URL = "https://example.test"


class _FakeAIConfigEnabled:
    enabled = True

    @classmethod
    def from_env(cls):
        return cls()


class _FakeAIConfigDisabled:
    enabled = False

    @classmethod
    def from_env(cls):
        return cls()


class _FakeOllamaProviderUnavailable:
    def __init__(self, config):
        self.config = config

    def status(self):
        return {"available": False, "reason": "Ollama tidak dapat dihubungi."}

    def is_available(self):
        return False


class _FakeOllamaProviderAvailable(_FakeOllamaProviderUnavailable):
    def status(self):
        return {"available": True, "reason": "Ollama siap."}

    def is_available(self):
        return True


class _ProviderCheck:
    def __init__(self, available):
        self._available = available

    def is_available(self):
        return self._available


class _FakeEnhancerConfig:
    enabled = True
    provider = "ollama"
    endpoint = "http://localhost:11434"
    model = "llama3.2:1b"

    @classmethod
    def from_env(cls):
        return cls()


class _FakeEnhancer:
    received = []

    def __init__(self, config=None):
        self.config = config

    def enhance_scenarios(self, scenarios):
        _FakeEnhancer.received = list(scenarios)
        return EnhancementResult(
            success=True,
            enhanced_scenarios=[
                dict(
                    scenario,
                    enhancement_notes="Narasi AI uji",
                    ai_confidence="high",
                    ai_observations="observasi uji",
                    # Deliberately attempt to override review state; menu 13
                    # must ignore these keys.
                    automation_status="executable",
                    review_status="approved",
                )
                for scenario in scenarios
            ],
        )


class _RaisingEnhancer:
    def __init__(self, config=None):
        self.config = config

    def enhance_scenarios(self, scenarios):
        raise RuntimeError("provider enhancement gagal")


class _PartialEnhancer:
    """Return only the first scenario to simulate enhancer truncation."""

    received = []

    def __init__(self, config=None):
        self.config = config

    def enhance_scenarios(self, scenarios):
        _PartialEnhancer.received = list(scenarios)
        return EnhancementResult(
            success=True,
            enhanced_scenarios=[
                dict(
                    scenarios[0],
                    enhancement_notes="Narasi parsial",
                    ai_confidence="high",
                    automation_status="executable",
                    review_status="approved",
                )
            ],
        )


def _report():
    return {
        "project_id": PROJECT_ID,
        "result": {
            "website_discovery": {
                "pages": [
                    {
                        "url": BASE_URL + "/",
                        "final_url": BASE_URL + "/",
                        "title": "Home",
                        "http_status": 200,
                        "status": "Passed",
                        "component_counts": {
                            "navigation": 1,
                            "buttons": 2,
                            "forms": 1,
                            "links": 3,
                            "images": 1,
                        },
                        "internal_links": [BASE_URL + "/about"],
                    },
                    {
                        "url": BASE_URL + "/about",
                        "final_url": BASE_URL + "/about",
                        "title": "About",
                        "http_status": 200,
                        "status": "Passed",
                        "component_counts": {
                            "navigation": 1,
                            "buttons": 0,
                            "forms": 0,
                        },
                        "internal_links": [],
                    },
                ],
                "internal_links": [BASE_URL + "/about"],
            },
            "frontend": {
                "image_results": [
                    {"status": "Failed", "image_url": BASE_URL + "/broken.png"}
                ],
                "link_results": [
                    {
                        "status": "Failed",
                        "link_url": BASE_URL + "/missing",
                        "link_type": "internal",
                    }
                ],
            },
            "generic_uat": {
                "findings": [
                    {
                        "page_url": BASE_URL + "/",
                        "issue": "Input tanpa label",
                        "element": "input[1]",
                    }
                ],
                "pages": [],
            },
            "authentication_discovery": {
                "classification": "LOGIN_DETECTED",
                "pages": [{"page_url": BASE_URL + "/login"}],
            },
        },
    }


def _case(number, title, description="Deskripsi rule-based."):
    return TestCase(
        test_case_id=f"TC-{PROJECT_ID}-20261207-{number:04d}",
        project_id=PROJECT_ID,
        title=title,
        description=description,
        category=TestCaseCategory.NAVIGATION,
        source_pages=(BASE_URL + "/",),
        preconditions=("Halaman dapat diakses.",),
        steps=(
            TestStep(
                step_number=1,
                action=TestStepAction.NAVIGATE,
                target=BASE_URL + "/",
                expected="Halaman dimuat.",
            ),
        ),
        expected_result="Halaman dimuat.",
        automation_status=AutomationStatus.NEEDS_REVIEW,
        review_status=ReviewStatus.NEEDS_REVIEW,
        generated_by=GeneratedBy.RULE_BASED,
        confidence=Confidence.MEDIUM,
        created_at="2026-12-07T00:00:00+00:00",
        updated_at="2026-12-07T00:00:00+00:00",
    )


def _hybrid_output(cases):
    return {
        "test_cases": list(cases),
        "created": len(cases),
        "skipped": 0,
        "duplicates": 0,
        "refreshed": 0,
        "errors": [],
        "error": None,
    }


class AgentAIScenarioMenuTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.project_dir = self.root / "projects" / PROJECT_ID
        self.project_dir.mkdir(parents=True)
        (self.project_dir / "project_config.json").write_text(
            json.dumps({"project_id": PROJECT_ID}), encoding="utf-8"
        )
        reports = self.project_dir / "reports"
        reports.mkdir(parents=True)
        (reports / "unified_qa_20261207_120000_test.json").write_text(
            json.dumps(_report(), ensure_ascii=False), encoding="utf-8"
        )
        self.config = SimpleNamespace(
            project_id=PROJECT_ID,
            project_name="Menu 13 Test",
            project_dir=str(self.project_dir),
            base_url=BASE_URL + "/",
        )
        _FakeEnhancer.received = []

    def _run_menu(self, answers, replacements=()):
        output = io.StringIO()
        with contextlib.ExitStack() as stack:
            stack.enter_context(
                patch.object(
                    agent, "load_scanner_config", return_value=self.config
                )
            )
            log_info = stack.enter_context(patch.object(agent, "log_info"))
            log_warning = stack.enter_context(patch.object(agent, "log_warning"))
            for name, replacement in replacements:
                stack.enter_context(patch.object(agent, name, new=replacement))
            stack.enter_context(patch("builtins.input", side_effect=list(answers)))
            stack.enter_context(contextlib.redirect_stdout(output))
            returned = agent.run_ai_scenario_menu(PROJECT_ID)
        return returned, output.getvalue(), log_info, log_warning

    def _store(self):
        return TestCaseStore(self.project_dir, PROJECT_ID)

    def _created_from_output(self, text):
        match = re.search(r"Dibuat\s+:\s+(\d+)", text)
        self.assertIsNotNone(match, "Output menu 13 tidak memuat baris 'Dibuat'.")
        return int(match.group(1))

    def test_mode1_rule_based_creates_and_persists_scenarios(self):
        returned, text, log_info, log_warning = self._run_menu(["1"])

        self.assertEqual(returned, PROJECT_ID)
        created = self._created_from_output(text)
        self.assertGreater(created, 0)
        cases = self._store().list_test_cases()
        self.assertEqual(len(cases), created)
        self.assertTrue(all(case.project_id == PROJECT_ID for case in cases))
        self.assertTrue(
            all(case.review_status is ReviewStatus.NEEDS_REVIEW for case in cases)
        )
        self.assertTrue(self.project_dir.is_relative_to(self.root))
        self.assertNotIn("[ERROR]", text)
        log_info.assert_called_once()
        log_warning.assert_not_called()

    def test_mode1_discovery_conversion_does_not_call_get(self):
        returned, text, _log_info, _log_warning = self._run_menu(["1"])

        self.assertEqual(returned, PROJECT_ID)
        self.assertRegex(text, r"Halaman\s+:\s+2")
        self.assertNotIn("object has no attribute 'get'", text)
        self.assertNotIn("AttributeError", text)
        self.assertNotIn("Traceback", text)

    def test_mode2_provider_unavailable_stops_without_exception(self):
        replacements = (
            ("AIConfig", _FakeAIConfigEnabled),
            ("OllamaProvider", _FakeOllamaProviderUnavailable),
        )
        returned, text, _log_info, log_warning = self._run_menu(["2"], replacements)

        self.assertEqual(returned, PROJECT_ID)
        self.assertIn("Tidak ada request pembuatan skenario", text)
        self.assertNotIn("[ERROR]", text)
        self.assertNotIn("NameError", text)
        self.assertNotIn("Traceback", text)
        self.assertEqual(self._store().list_test_cases(), [])
        log_warning.assert_not_called()

    def test_mode3_ai_disabled_keeps_rule_based_result(self):
        replacements = (("AIConfig", _FakeAIConfigDisabled),)
        returned, text, _log_info, log_warning = self._run_menu(
            ["3", "n"], replacements
        )

        self.assertEqual(returned, PROJECT_ID)
        self.assertIn("AI tidak diaktifkan", text)
        self.assertGreater(self._created_from_output(text), 0)
        self.assertGreater(len(self._store().list_test_cases()), 0)
        self.assertNotIn("[ERROR]", text)
        self.assertNotIn("Scenario generation tidak dapat diselesaikan", text)
        log_warning.assert_not_called()

    def test_mode3_ai_enabled_provider_unavailable_keeps_rule_based_result(self):
        replacements = (
            ("AIConfig", _FakeAIConfigEnabled),
            ("OllamaProvider", _FakeOllamaProviderUnavailable),
            ("AIScenarioEnhancerConfig", _FakeEnhancerConfig),
            ("create_provider", lambda *args, **kwargs: _ProviderCheck(False)),
        )
        returned, text, _log_info, log_warning = self._run_menu(["3"], replacements)

        self.assertEqual(returned, PROJECT_ID)
        self.assertIn("Tidak ada request pembuatan skenario", text)
        self.assertGreater(self._created_from_output(text), 0)
        cases = self._store().list_test_cases()
        self.assertGreater(len(cases), 0)
        self.assertTrue(
            all(case.review_status is ReviewStatus.NEEDS_REVIEW for case in cases)
        )
        self.assertNotIn("[ERROR]", text)
        self.assertNotIn("Scenario generation tidak dapat diselesaikan", text)
        self.assertNotIn("NameError", text)
        log_warning.assert_not_called()

    def _enhancement_replacements(self, enhancer):
        return (
            ("AIConfig", _FakeAIConfigEnabled),
            ("OllamaProvider", _FakeOllamaProviderAvailable),
            ("AIScenarioEnhancerConfig", _FakeEnhancerConfig),
            ("create_provider", lambda *args, **kwargs: _ProviderCheck(True)),
            ("AIScenarioEnhancer", enhancer),
        )

    def test_enhancement_preserves_cases_and_review_state(self):
        originals = [_case(1, "Page load: home"), _case(2, "Page load: about")]
        captured = {}

        def fake_hybrid(**kwargs):
            output = _hybrid_output(originals)
            captured["output"] = output
            return output

        replacements = self._enhancement_replacements(_FakeEnhancer) + (
            ("generate_hybrid_scenarios", fake_hybrid),
        )
        returned, text, _log_info, log_warning = self._run_menu(["3"], replacements)

        self.assertEqual(returned, PROJECT_ID)
        self.assertNotIn("[ERROR]", text)
        enhanced = captured["output"]["test_cases"]
        self.assertEqual(len(enhanced), len(originals))
        self.assertTrue(all(isinstance(case, TestCase) for case in enhanced))
        self.assertEqual(
            [case.test_case_id for case in enhanced],
            [case.test_case_id for case in originals],
        )
        for enhanced_case, original in zip(enhanced, originals):
            self.assertEqual(enhanced_case.title, original.title)
            self.assertEqual(enhanced_case.steps, original.steps)
            self.assertEqual(enhanced_case.source_pages, original.source_pages)
            self.assertEqual(enhanced_case.review_status, ReviewStatus.NEEDS_REVIEW)
            self.assertEqual(
                enhanced_case.automation_status, AutomationStatus.NEEDS_REVIEW
            )
            self.assertEqual(enhanced_case.confidence, Confidence.HIGH)
            self.assertIn("Catatan AI: Narasi AI uji", enhanced_case.description)
        self.assertEqual(len(_FakeEnhancer.received), len(originals))
        self.assertTrue(
            all(isinstance(item, dict) for item in _FakeEnhancer.received)
        )
        log_warning.assert_not_called()

    def test_partial_enhancement_keeps_unreturned_scenarios(self):
        originals = [
            _case(1, "Page load: home"),
            _case(2, "Page load: about"),
            _case(3, "Page load: contact"),
        ]
        captured = {}

        def fake_hybrid(**kwargs):
            output = _hybrid_output(originals)
            captured["output"] = output
            return output

        replacements = self._enhancement_replacements(_PartialEnhancer) + (
            ("generate_hybrid_scenarios", fake_hybrid),
        )
        returned, text, _log_info, log_warning = self._run_menu(["3"], replacements)

        self.assertEqual(returned, PROJECT_ID)
        self.assertNotIn("[ERROR]", text)
        enhanced = captured["output"]["test_cases"]
        self.assertEqual(len(enhanced), len(originals))
        self.assertEqual(
            [case.test_case_id for case in enhanced],
            [case.test_case_id for case in originals],
        )
        self.assertEqual(
            len({case.test_case_id for case in enhanced}), len(originals)
        )
        first = enhanced[0]
        self.assertIn("Catatan AI: Narasi parsial", first.description)
        self.assertEqual(first.confidence, Confidence.HIGH)
        self.assertEqual(first.review_status, ReviewStatus.NEEDS_REVIEW)
        self.assertEqual(first.automation_status, AutomationStatus.NEEDS_REVIEW)
        self.assertEqual(first.title, originals[0].title)
        self.assertEqual(first.steps, originals[0].steps)
        self.assertEqual(first.source_pages, originals[0].source_pages)
        for enhanced_case, original in zip(enhanced[1:], originals[1:]):
            self.assertEqual(enhanced_case, original)
            self.assertEqual(enhanced_case.review_status, ReviewStatus.NEEDS_REVIEW)
            self.assertEqual(
                enhanced_case.automation_status, AutomationStatus.NEEDS_REVIEW
            )
        self.assertEqual(len(_PartialEnhancer.received), len(originals))
        self.assertTrue(
            all(isinstance(item, dict) for item in _PartialEnhancer.received)
        )
        log_warning.assert_not_called()

    def test_enhancement_failure_does_not_cancel_rule_based_result(self):
        originals = [_case(1, "Page load: home"), _case(2, "Page load: about")]
        captured = {}

        def fake_hybrid(**kwargs):
            output = _hybrid_output(originals)
            captured["output"] = output
            return output

        replacements = self._enhancement_replacements(_RaisingEnhancer) + (
            ("generate_hybrid_scenarios", fake_hybrid),
        )
        returned, text, _log_info, log_warning = self._run_menu(["3"], replacements)

        self.assertEqual(returned, PROJECT_ID)
        self.assertIn("Hasil Scenario Generation", text)
        self.assertNotIn("[ERROR]", text)
        cases = captured["output"]["test_cases"]
        self.assertEqual(len(cases), len(originals))
        self.assertEqual(
            [case.test_case_id for case in cases],
            [case.test_case_id for case in originals],
        )
        self.assertEqual(
            [case.description for case in cases],
            [case.description for case in originals],
        )
        self.assertTrue(
            all(case.review_status is ReviewStatus.NEEDS_REVIEW for case in cases)
        )
        log_warning.assert_called_once()
        self.assertEqual(log_warning.call_args.args[0], "AI Scenario Enhancement")


if __name__ == "__main__":
    unittest.main()
