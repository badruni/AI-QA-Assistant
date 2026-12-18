"""B7-3D acceptance closure tests: G8, G10, G13 and AI response schema validation.

These tests are written TEST-FIRST: they reproduce the acceptance gaps found in
B7-3C before the implementation fixes are applied. They are expected to FAIL on
the current implementation and PASS after the B7-3D fixes.

Covers:
* G13 - Prompt must not leak cookie/token/secret (core/security.py patterns).
* G10 - Fictional/unknown pages and elements must be removed and recorded.
* G8  - AI-off User Guide Web output must match the existing engine content
        model (sections / section count).
* P4  - AI response schema validation must force safe deterministic fallback.

All storage tests use a temporary DataRoot. No live AI provider, no OpenRouter
request, no Ollama, no production DataRoot, no client data.
"""

import contextlib
import hashlib
import io
import json
import os
import re
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

_TMP_ROOT = Path(tempfile.mkdtemp(prefix="b7_3d_acceptance_"))
if os.environ.get("AI_QA_TEST_RUNNER_ACTIVE") != "1":
    (_TMP_ROOT / "projects").mkdir(parents=True, exist_ok=True)
    os.environ["AI_QA_DATA_DIR"] = str(_TMP_ROOT)

import atexit


def _cleanup_tmp_root():
    shutil.rmtree(_TMP_ROOT, ignore_errors=True)


atexit.register(_cleanup_tmp_root)

import agent  # noqa: E402
from core import (  # noqa: E402
    client_registry,
    data_paths,
    document_manager,
    evidence_manager,
    project_manager,
    report_manager,
)
from core.document_manager import (  # noqa: E402
    acknowledge_unverified,
    approve_document,
    get_document,
    list_documents,
)
from core.evidence_manager import register_evidence  # noqa: E402
from core.ai_provider import AIProvider  # noqa: E402
from modules import ai_user_guide_generator as guide_module  # noqa: E402
from modules import documentation_generator  # noqa: E402
from modules.ai_user_guide_generator import (  # noqa: E402
    AIUserGuideConfig,
    AIUserGuideGenerator,
    create_user_guide_web_draft,
)
from modules.documentation_generator import generate_document_draft  # noqa: E402

PROJECT = "B73D-GUIDE"
OTHER_PROJECT = "B73D-OTHER"
CLIENT_A = "b73d_client_a"
CLIENT_B = "b73d_client_b"
PAGE_HOME = "https://example.test/home"
PAGE_ABOUT = "https://example.test/about"
SECRET_TOKEN = "sk-test-synthetic-secret-abc123456"
SECRET_API_KEY = "api-key-synthetic-def789012"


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


class _TempDataRootTestCase(unittest.TestCase):
    """Isolate every module-level data path for the duration of a test."""

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.data_root = Path(self.temp.name)
        self.legacy_projects = self.data_root / "projects"
        self.legacy_projects.mkdir(parents=True, exist_ok=True)

        for module in (
            project_manager,
            document_manager,
            evidence_manager,
            report_manager,
            documentation_generator,
        ):
            self._patch(module, "PROJECTS_DIR", self.legacy_projects)
        self._patch(data_paths, "DATA_ROOT", self.data_root)
        self._patch(data_paths, "PROJECTS_DIR", self.legacy_projects)

    def _patch(self, module, attribute, value):
        patcher = patch.object(module, attribute, value)
        patcher.start()
        self.addCleanup(patcher.stop)

    # -- fixtures ---------------------------------------------------------

    def make_project(self, projects_dir, project_id,
                     project_name="B7-3D Project", with_scan=False):
        project_dir = Path(projects_dir) / project_id
        (project_dir / "reports").mkdir(parents=True, exist_ok=True)
        (project_dir / "evidence").mkdir(parents=True, exist_ok=True)
        config = {
            "project_id": project_id,
            "project_name": project_name,
            "cms_url": "",
            "web_url": "https://example.test/",
            "base_url": "https://example.test/",
        }
        if with_scan:
            config["scan"] = {
                "frontend_enabled": True,
                "check_images": True,
                "check_links": True,
                "max_requests_per_minute": 5,
                "stop_after_consecutive_403": 3,
            }
        (project_dir / "project_config.json").write_text(
            json.dumps(config), encoding="utf-8"
        )
        return project_dir

    @staticmethod
    def page(url, title="Home", http_status=200, components=None):
        return {
            "page_url": url,
            "title": title,
            "http_status": http_status,
            "page_type": "page_load",
            "component_summary": components or {"buttons": 2, "links": 1},
            "internal_links": [],
        }

    def write_report(self, project_dir, filename, payload):
        path = Path(project_dir) / "reports" / filename
        path.write_text(json.dumps(payload), encoding="utf-8")
        return path

    def write_generic_uat(self, project_dir, project_id, pages=None,
                          filename="generic_uat_b73d.json"):
        if pages is None:
            pages = [self.page(PAGE_HOME), self.page(PAGE_ABOUT, title="About")]
        return self.write_report(project_dir, filename, {
            "schema_version": 1,
            "project_id": project_id,
            "inspection_type": "generic_uat",
            "generated_at": "2026-12-15T00:00:00+00:00",
            "result": {
                "status": "Needs Review",
                "pages": pages,
                "findings": [],
            },
        })

    def register_page_evidence(self, project_dir, project_id, page_url,
                               client_id=None, content=None):
        shot = Path(project_dir) / "evidence" / "b73d_shot.png"
        shot.write_bytes(content or b"\x89PNG\r\n\x1a\nb7-3d-evidence")
        return register_evidence(
            project_id,
            shot,
            "screenshot",
            source="b7-3d-test",
            page_url=page_url,
            client_id=client_id,
        )

    @staticmethod
    def sha256(path):
        return hashlib.sha256(Path(path).read_bytes()).hexdigest()

    # -- AI generator helper ---------------------------------------------

    def _ai_generator_with_fake(self, response="{}", available=True):
        """Build a generator whose provider is a controlled fake.

        ``create_provider`` is stubbed so no real provider is constructed while
        the generator object is created; the fake provider is injected
        afterwards so the AI-on path is exercised without network calls.
        """
        with patch.object(guide_module, "create_provider", return_value=None):
            generator = AIUserGuideGenerator(AIUserGuideConfig(
                enabled=True, provider="ollama", model="b73d-fake",
            ))
        generator._provider = _FakeProvider(response=response, available=available)
        generator.config.enabled = True
        return generator


# ---------------------------------------------------------------------------
# G13 - Prompt sanitization
# ---------------------------------------------------------------------------


class G13PromptSanitizationTests(_TempDataRootTestCase):
    def test_prompt_excludes_secret_in_page_url_and_title(self):
        project_dir = self.make_project(self.legacy_projects, PROJECT)
        self.write_generic_uat(project_dir, PROJECT)
        token = SECRET_TOKEN
        pages = [
            {"url": "https://example.test/home?token=" + token,
             "title": "Home page", "http_status": 200,
             "element_counts": {"buttons": 2}},
            {"url": PAGE_ABOUT, "title": "About", "http_status": 200,
             "element_counts": {"links": 1}},
        ]
        generator = self._ai_generator_with_fake(json.dumps({
            "guide_content": "Panduan.", "pages_referenced": [PAGE_HOME],
            "elements_referenced": [], "unverified_sections": [],
            "ai_confidence": "low", "ai_requires_review": True,
        }))
        discovery = {"base_url": "https://example.test/", "pages": pages}
        generator.generate_guide(discovery, document_type="User_Guide_Web")

        prompts = "\n".join(generator._provider.prompts)
        self.assertNotIn(token, prompts)
        self.assertIn("[REDACTED]", prompts)
        # Non-sensitive URL information is still usable.
        self.assertIn("https://example.test/home", prompts)
        self.assertIn("Home page", prompts)

    def test_prompt_excludes_secret_from_scanner_internal_links(self):
        project_dir = self.make_project(self.legacy_projects, PROJECT)
        self.write_generic_uat(project_dir, PROJECT)
        pages = [
            {"url": PAGE_HOME, "title": "Home", "http_status": 200,
             "element_counts": {"buttons": 2}},
        ]
        generator = self._ai_generator_with_fake(json.dumps({
            "guide_content": "Panduan.", "pages_referenced": [PAGE_HOME],
            "elements_referenced": [], "unverified_sections": [],
            "ai_confidence": "low", "ai_requires_review": True,
        }))
        discovery = {"base_url": "https://example.test/", "pages": pages}
        scanner_results = {
            "internal_links": [
                "https://example.test/a?api_key=" + SECRET_API_KEY,
                "https://example.test/b",
            ],
            "component_counts": {"buttons": 2},
        }
        generator.generate_guide(discovery, scanner_results=scanner_results,
                                 document_type="User_Guide_Web")

        prompts = "\n".join(generator._provider.prompts)
        self.assertNotIn(SECRET_API_KEY, prompts)
        self.assertIn("[REDACTED]", prompts)
        self.assertIn("https://example.test/a", prompts)

    def test_prompt_sanitizes_component_counts_keys_and_values(self):
        project_dir = self.make_project(self.legacy_projects, PROJECT)
        self.write_generic_uat(project_dir, PROJECT)
        pages = [
            {"url": PAGE_HOME, "title": "Home", "http_status": 200,
             "element_counts": {"buttons": 2, "links": 1}},
        ]
        generator = self._ai_generator_with_fake(json.dumps({
            "guide_content": "Panduan.", "pages_referenced": [PAGE_HOME],
            "elements_referenced": [], "unverified_sections": [],
            "ai_confidence": "low", "ai_requires_review": True,
        }))
        discovery = {"base_url": "https://example.test/", "pages": pages}
        generator.generate_guide(discovery, document_type="User_Guide_Web")

        prompts = "\n".join(generator._provider.prompts)
        # Non-sensitive component information is preserved after sanitization.
        self.assertIn("buttons", prompts)
        self.assertIn("links", prompts)
        self.assertIn("2", prompts)
        self.assertIn("1", prompts)
        # Nothing sensitive here, so no redaction marker is expected.
        self.assertNotIn("[REDACTED]", prompts)


# ---------------------------------------------------------------------------
# G10 - Reject fictional pages and elements
# ---------------------------------------------------------------------------


class G10FictionalReferenceTests(_TempDataRootTestCase):
    def _ai_draft_with_references(self, pages_referenced, elements_referenced):
        project_dir = self.make_project(self.legacy_projects, PROJECT)
        self.write_generic_uat(project_dir, PROJECT)
        with patch.object(guide_module, "create_provider", return_value=None):
            generator = AIUserGuideGenerator(AIUserGuideConfig(
                enabled=True, provider="ollama", model="b73d-fake",
            ))
        generator._provider = _FakeProvider(response=json.dumps({
            "guide_content": "Panduan pengguna.",
            "pages_referenced": pages_referenced,
            "elements_referenced": elements_referenced,
            "unverified_sections": [],
            "ai_confidence": "medium",
            "ai_requires_review": True,
        }), available=True)
        generator.config.enabled = True
        return create_user_guide_web_draft(PROJECT, generator=generator)

    def test_valid_page_reference_preserved(self):
        record = self._ai_draft_with_references([PAGE_HOME], ["buttons"])
        content = record["version"]["content"]
        self.assertEqual(record["version"]["status"], "NEEDS_REVIEW")
        self.assertIn(PAGE_HOME, content["pages_referenced"])
        self.assertIn("buttons", content["elements_referenced"])
        self.assertNotIn("https://fictional.invalid", str(content))

    def test_fictional_page_removed_and_recorded(self):
        record = self._ai_draft_with_references(
            [PAGE_HOME, "https://fictional.invalid/ghost"], []
        )
        content = record["version"]["content"]
        self.assertNotIn("https://fictional.invalid/ghost",
                         content["pages_referenced"])
        self.assertIn(PAGE_HOME, content["pages_referenced"])
        self.assertIn("https://fictional.invalid/ghost",
                      content.get("discarded_pages_referenced", []))
        joined = " ".join(record["version"]["unverified_sections"])
        self.assertTrue(
            "fictional.invalid" in joined.lower() or "dibuang" in joined.lower()
        )

    def test_unknown_element_removed_and_recorded(self):
        record = self._ai_draft_with_references(
            [PAGE_HOME], ["buttons", "ghost_button"]
        )
        content = record["version"]["content"]
        self.assertNotIn("ghost_button", content["elements_referenced"])
        self.assertIn("buttons", content["elements_referenced"])
        self.assertIn("ghost_button",
                      content.get("discarded_elements_referenced", []))

    def test_mixed_valid_and_fictional_references(self):
        record = self._ai_draft_with_references(
            [PAGE_HOME, "https://fictional.invalid/x", PAGE_ABOUT],
            ["buttons", "ghost_element"],
        )
        content = record["version"]["content"]
        self.assertEqual(content["pages_referenced"], [PAGE_HOME, PAGE_ABOUT])
        self.assertEqual(content["elements_referenced"], ["buttons"])
        self.assertIn("https://fictional.invalid/x",
                      content.get("discarded_pages_referenced", []))
        self.assertIn("ghost_element",
                      content.get("discarded_elements_referenced", []))

    def test_malformed_reference_types_trigger_safe_fallback(self):
        project_dir = self.make_project(self.legacy_projects, PROJECT)
        self.write_generic_uat(project_dir, PROJECT)
        with patch.object(guide_module, "create_provider", return_value=None):
            generator = AIUserGuideGenerator(AIUserGuideConfig(
                enabled=True, provider="ollama", model="b73d-fake",
            ))
        generator._provider = _FakeProvider(response=json.dumps({
            "guide_content": "Panduan.",
            "pages_referenced": "bukan-list",  # malformed: string instead of list
            "elements_referenced": [],
            "unverified_sections": [],
            "ai_confidence": "low",
            "ai_requires_review": True,
        }), available=True)
        generator.config.enabled = True
        record = create_user_guide_web_draft(PROJECT, generator=generator)

        content = record["version"]["content"]
        # Malformed AI response must fall back to deterministic output.
        self.assertFalse(content["ai_available"])
        self.assertTrue(content["guide_content"])
        # No fictional/malformed reference survives; valid discovered pages kept.
        self.assertEqual(content["pages_referenced"], [PAGE_HOME, PAGE_ABOUT])
        self.assertEqual(record["version"]["status"], "NEEDS_REVIEW")


# ---------------------------------------------------------------------------
# G8 - AI-off output consistency with the existing engine
# ---------------------------------------------------------------------------


class G8ContentModelConsistencyTests(_TempDataRootTestCase):
    def test_ai_off_section_model_matches_engine(self):
        project_dir = self.make_project(self.legacy_projects, PROJECT)
        self.write_generic_uat(project_dir, PROJECT)

        # Existing engine path (User_Guide_Web via documentation generator).
        engine = generate_document_draft(PROJECT, "User_Guide_Web")
        engine_sections = engine["version"]["content"].get("sections", [])
        self.assertIsInstance(engine_sections, list)
        self.assertGreaterEqual(len(engine_sections), 8)
        self.assertEqual(engine["version"]["status"], "NEEDS_REVIEW")

        # AI-off path (B7-3B create_user_guide_web_draft, AI disabled).
        record = create_user_guide_web_draft(PROJECT)
        ai_sections = record["version"]["content"].get("sections", [])
        self.assertIsInstance(ai_sections, list)
        self.assertEqual(len(ai_sections), len(engine_sections))
        engine_titles = [section.get("title") for section in engine_sections]
        ai_titles = [section.get("title") for section in ai_sections]
        self.assertEqual(ai_titles, engine_titles)
        self.assertEqual(record["version"]["status"], "NEEDS_REVIEW")


# ---------------------------------------------------------------------------
# P4 - AI response schema validation
# ---------------------------------------------------------------------------


class P4ResponseSchemaValidationTests(_TempDataRootTestCase):
    def _discovery(self):
        return {"base_url": "https://example.test/", "pages": [
            {"url": PAGE_HOME, "title": "Home", "http_status": 200,
             "element_counts": {"buttons": 2}},
        ]}

    def _assert_fallback(self, result):
        self.assertFalse(result["ai_available"])
        self.assertTrue(result["guide_content"])
        self.assertFalse(result["ai_requires_review"])

    def test_non_string_guide_content_triggers_fallback(self):
        generator = self._ai_generator_with_fake(json.dumps({
            "guide_content": 12345,
            "pages_referenced": [],
            "elements_referenced": [],
            "unverified_sections": [],
            "ai_confidence": "low",
            "ai_requires_review": True,
        }))
        result = generator.generate_guide(
            self._discovery(), document_type="User_Guide_Web")
        self._assert_fallback(result)

    def test_non_list_pages_referenced_triggers_fallback(self):
        generator = self._ai_generator_with_fake(json.dumps({
            "guide_content": "Panduan.",
            "pages_referenced": "bukan-list",
            "elements_referenced": [],
            "unverified_sections": [],
            "ai_confidence": "low",
            "ai_requires_review": True,
        }))
        result = generator.generate_guide(
            self._discovery(), document_type="User_Guide_Web")
        self._assert_fallback(result)

    def test_non_list_elements_referenced_triggers_fallback(self):
        generator = self._ai_generator_with_fake(json.dumps({
            "guide_content": "Panduan.",
            "pages_referenced": [PAGE_HOME],
            "elements_referenced": "bukan-list",
            "unverified_sections": [],
            "ai_confidence": "low",
            "ai_requires_review": True,
        }))
        result = generator.generate_guide(
            self._discovery(), document_type="User_Guide_Web")
        self._assert_fallback(result)

    def test_non_list_unverified_sections_triggers_fallback(self):
        generator = self._ai_generator_with_fake(json.dumps({
            "guide_content": "Panduan.",
            "pages_referenced": [PAGE_HOME],
            "elements_referenced": [],
            "unverified_sections": "bukan-list",
            "ai_confidence": "low",
            "ai_requires_review": True,
        }))
        result = generator.generate_guide(
            self._discovery(), document_type="User_Guide_Web")
        self._assert_fallback(result)

    def test_invalid_ai_confidence_triggers_fallback(self):
        generator = self._ai_generator_with_fake(json.dumps({
            "guide_content": "Panduan.",
            "pages_referenced": [PAGE_HOME],
            "elements_referenced": [],
            "unverified_sections": [],
            "ai_confidence": "tidak-valid",
            "ai_requires_review": True,
        }))
        result = generator.generate_guide(
            self._discovery(), document_type="User_Guide_Web")
        self._assert_fallback(result)

    def test_empty_response_triggers_fallback(self):
        generator = self._ai_generator_with_fake(response="", available=True)
        result = generator.generate_guide(
            self._discovery(), document_type="User_Guide_Web")
        self._assert_fallback(result)

    def test_invalid_json_triggers_fallback(self):
        generator = self._ai_generator_with_fake(
            response="bukan json yang valid", available=True)
        result = generator.generate_guide(
            self._discovery(), document_type="User_Guide_Web")
        self._assert_fallback(result)

    def test_nested_json_response_is_parsed(self):
        # Secret-shaped nested braces inside a string value must not break
        # JSON extraction (the old regex stopped at the first "}").
        generator = self._ai_generator_with_fake(json.dumps({
            "guide_content": "Panduan.",
            "pages_referenced": ["a{b}c"],
            "elements_referenced": [],
            "unverified_sections": [],
            "ai_confidence": "low",
            "ai_requires_review": True,
        }))
        result = generator.generate_guide(
            self._discovery(), document_type="User_Guide_Web")
        self.assertTrue(result["ai_available"])
        self.assertTrue(result["ai_requires_review"])
        self.assertIn("a{b}c", result["pages_referenced"])

    def test_excessively_large_list_triggers_fallback(self):
        generator = self._ai_generator_with_fake(json.dumps({
            "guide_content": "Panduan.",
            "pages_referenced": ["item-%d" % i for i in range(2000)],
            "elements_referenced": [],
            "unverified_sections": [],
            "ai_confidence": "low",
            "ai_requires_review": True,
        }))
        result = generator.generate_guide(
            self._discovery(), document_type="User_Guide_Web")
        self._assert_fallback(result)


# ---------------------------------------------------------------------------
# AI OFF remains offline
# ---------------------------------------------------------------------------


class AIOfflinePreservedTests(_TempDataRootTestCase):
    def test_ai_off_does_not_initialize_provider(self):
        with patch.dict(os.environ, {"AI_QA_AI_ENABLED": ""}):
            self.assertFalse(AIUserGuideConfig.from_env().enabled)
            with patch.object(
                guide_module, "create_provider",
                side_effect=AssertionError("provider must not be created"),
            ) as provider_mock:
                generator = AIUserGuideGenerator()
                self.assertIsNone(generator._provider)
        provider_mock.assert_not_called()


if __name__ == "__main__":
    unittest.main()
