"""B7-3B acceptance tests: AI User Guide Web draft integration.

Covers the B7-3B checklist:

* Generic UAT source available, unavailable, and empty discovery.
* Source report belonging to another project is rejected.
* Evidence missing, invalid, or hash-changed is never reported as verified.
* AI OFF: no provider construction and no network call.
* Deterministic fallback and AI output are both stored as NEEDS_REVIEW.
* Provider error, timeout, and invalid response fall back safely.
* No unsupported AI claims in the generated content.
* Source report and evidence files are not modified.
* Project/client isolation, append-only versioning, approval gate.
* Menu 7 and menu 18 still work.

All storage tests use a temporary DataRoot. No live AI provider, no
OpenRouter request, no Ollama, no production DataRoot, no client data.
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

_TMP_ROOT = Path(tempfile.mkdtemp(prefix="b7_3b_user_guide_test_"))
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
from core.findings import (  # noqa: E402
    Finding,
    FindingCategory,
    FindingConfidence,
    FindingSeverity,
    FindingSource,
    FindingStatus,
)
from core.ai_provider import AIProvider  # noqa: E402
from modules import ai_user_guide_generator as guide_module  # noqa: E402
from modules import frontend_scanner  # noqa: E402
from modules.ai_user_guide_generator import (  # noqa: E402
    AIUserGuideConfig,
    AIUserGuideGenerator,
    create_user_guide_web_draft,
)

PROJECT = "B7-3B-GUIDE"
OTHER_PROJECT = "B7-3B-OTHER"
CLIENT_A = "b73b_client_a"
CLIENT_B = "b73b_client_b"
PAGE_HOME = "https://example.test/home"
PAGE_ABOUT = "https://example.test/about"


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
            frontend_scanner,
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
                     project_name="B7-3B Project", with_scan=False):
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
                          filename="generic_uat_b73b.json"):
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
        shot = Path(project_dir) / "evidence" / "b73b_shot.png"
        shot.write_bytes(content or b"\x89PNG\r\n\x1a\nb7-3b-evidence")
        return register_evidence(
            project_id,
            shot,
            "screenshot",
            source="b7-3b-test",
            page_url=page_url,
            client_id=client_id,
        )

    @staticmethod
    def sha256(path):
        return hashlib.sha256(Path(path).read_bytes()).hexdigest()


# ---------------------------------------------------------------------------
# Engine: source selection, NEEDS_REVIEW status, provenance
# ---------------------------------------------------------------------------


class UserGuideDraftEngineTests(_TempDataRootTestCase):
    def test_valid_generic_uat_creates_needs_review_draft(self):
        project_dir = self.make_project(self.legacy_projects, PROJECT)
        report_path = self.write_generic_uat(project_dir, PROJECT)

        record = create_user_guide_web_draft(PROJECT)

        manifest, version = record["manifest"], record["version"]
        self.assertEqual(manifest["document_type"], "User_Guide_Web")
        self.assertEqual(version["status"], "NEEDS_REVIEW")
        self.assertEqual(manifest["current_version"], 1)
        self.assertEqual(len(manifest["versions"]), 1)
        self.assertIsNone(manifest["versions"][0]["approved_at"])
        self.assertTrue(version["content"]["guide_content"])
        self.assertTrue(version["unverified_sections"])
        self.assertEqual(version["resolved_unverified"], [])
        self.assertTrue(version["content_sha256"])
        summary = version["source_summary"]
        self.assertIn(report_path.name, summary["report_files"])
        self.assertEqual(summary["rejected_report_files"], [])
        self.assertEqual(summary["discovery_pages"], 2)
        self.assertFalse(summary["ai_available"])
        self.assertFalse(version["content"]["ai_available"])
        self.assertTrue(version["content"]["ai_requires_review"])

    def test_missing_source_report_is_blocked_and_creates_nothing(self):
        self.make_project(self.legacy_projects, PROJECT)

        with self.assertRaisesRegex(ValueError, "BLOCKED"):
            create_user_guide_web_draft(PROJECT)

        self.assertEqual(list_documents(PROJECT), [])

    def test_empty_discovery_is_blocked_and_creates_nothing(self):
        project_dir = self.make_project(self.legacy_projects, PROJECT)
        self.write_generic_uat(project_dir, PROJECT, pages=[])

        with self.assertRaisesRegex(ValueError, "BLOCKED"):
            create_user_guide_web_draft(PROJECT)

        self.assertEqual(list_documents(PROJECT), [])

    def test_unified_qa_discovery_is_accepted_as_source(self):
        project_dir = self.make_project(self.legacy_projects, PROJECT)
        report_path = self.write_report(project_dir, "unified_qa_b73b.json", {
            "schema_version": 1,
            "project_id": PROJECT,
            "inspection_type": "unified_qa",
            "generated_at": "2026-12-15T00:00:00+00:00",
            "result": {
                "website_discovery": {
                    "pages": [
                        {"url": PAGE_HOME, "title": "Home", "http_status": 200},
                    ]
                },
                "findings": [],
            },
        })

        record = create_user_guide_web_draft(PROJECT)

        self.assertEqual(record["version"]["status"], "NEEDS_REVIEW")
        self.assertIn(
            report_path.name,
            record["version"]["source_summary"]["report_files"],
        )
        self.assertIn(PAGE_HOME, record["version"]["content"]["source_pages"])

    def test_report_of_another_project_is_rejected(self):
        project_dir = self.make_project(self.legacy_projects, PROJECT)
        valid = self.write_generic_uat(project_dir, PROJECT)
        foreign = self.write_report(project_dir, "generic_uat_foreign.json", {
            "schema_version": 1,
            "project_id": OTHER_PROJECT,
            "inspection_type": "generic_uat",
            "result": {"pages": [self.page("https://foreign.test/")]},
        })

        record = create_user_guide_web_draft(PROJECT)

        summary = record["version"]["source_summary"]
        self.assertEqual(summary["report_files"], [valid.name])
        self.assertEqual(summary["rejected_report_files"], [foreign.name])
        serialized = json.dumps(record["version"]["content"])
        self.assertNotIn("foreign.test", serialized)

    def test_foreign_report_only_is_blocked(self):
        project_dir = self.make_project(self.legacy_projects, PROJECT)
        self.write_report(project_dir, "generic_uat_foreign.json", {
            "schema_version": 1,
            "project_id": OTHER_PROJECT,
            "inspection_type": "generic_uat",
            "result": {"pages": [self.page("https://foreign.test/")]},
        })

        with self.assertRaisesRegex(ValueError, "BLOCKED"):
            create_user_guide_web_draft(PROJECT)

        self.assertEqual(list_documents(PROJECT), [])


# ---------------------------------------------------------------------------
# Evidence verification (existence + SHA-256 through evidence manager)
# ---------------------------------------------------------------------------


class EvidenceVerificationTests(_TempDataRootTestCase):
    def test_missing_evidence_marks_page_unverified(self):
        project_dir = self.make_project(self.legacy_projects, PROJECT)
        self.write_generic_uat(project_dir, PROJECT)

        record = create_user_guide_web_draft(PROJECT)

        version = record["version"]
        summary = version["source_summary"]
        self.assertEqual(summary["evidence_total"], 0)
        self.assertEqual(summary["evidence_verified"], [])
        joined = " ".join(version["unverified_sections"])
        self.assertIn(f"Bukti screenshot untuk halaman {PAGE_HOME}", joined)
        self.assertEqual(version["status"], "NEEDS_REVIEW")

    def test_valid_evidence_is_reported_verified(self):
        project_dir = self.make_project(self.legacy_projects, PROJECT)
        self.write_generic_uat(project_dir, PROJECT)
        evidence = self.register_page_evidence(project_dir, PROJECT, PAGE_HOME)

        record = create_user_guide_web_draft(PROJECT)

        summary = record["version"]["source_summary"]
        self.assertEqual(summary["evidence_total"], 1)
        self.assertEqual(summary["evidence_verified"], [evidence["evidence_id"]])
        self.assertEqual(summary["evidence_unverified"], [])
        joined = " ".join(record["version"]["unverified_sections"])
        self.assertNotIn(f"Bukti screenshot untuk halaman {PAGE_HOME}", joined)
        # The page without evidence stays unverified.
        self.assertIn(f"Bukti screenshot untuk halaman {PAGE_ABOUT}", joined)

    def test_tampered_evidence_is_not_verified(self):
        project_dir = self.make_project(self.legacy_projects, PROJECT)
        self.write_generic_uat(project_dir, PROJECT)
        evidence = self.register_page_evidence(project_dir, PROJECT, PAGE_HOME)
        (project_dir / "evidence" / "b73b_shot.png").write_bytes(
            b"\x89PNG\r\n\x1a\ntampered"
        )

        record = create_user_guide_web_draft(PROJECT)

        summary = record["version"]["source_summary"]
        self.assertEqual(summary["evidence_verified"], [])
        self.assertEqual(summary["evidence_unverified"], [evidence["evidence_id"]])
        joined = " ".join(record["version"]["unverified_sections"])
        self.assertIn(f"Bukti screenshot untuk halaman {PAGE_HOME}", joined)
        self.assertEqual(record["version"]["status"], "NEEDS_REVIEW")

    def test_deleted_evidence_is_not_verified(self):
        project_dir = self.make_project(self.legacy_projects, PROJECT)
        self.write_generic_uat(project_dir, PROJECT)
        evidence = self.register_page_evidence(project_dir, PROJECT, PAGE_HOME)
        (project_dir / "evidence" / "b73b_shot.png").unlink()

        record = create_user_guide_web_draft(PROJECT)

        summary = record["version"]["source_summary"]
        self.assertEqual(summary["evidence_verified"], [])
        self.assertEqual(summary["evidence_unverified"], [evidence["evidence_id"]])
        joined = " ".join(record["version"]["unverified_sections"])
        self.assertIn(f"Bukti screenshot untuk halaman {PAGE_HOME}", joined)

    def test_source_report_and_evidence_are_not_modified(self):
        project_dir = self.make_project(self.legacy_projects, PROJECT)
        report_path = self.write_generic_uat(project_dir, PROJECT)
        self.register_page_evidence(project_dir, PROJECT, PAGE_HOME)
        evidence_file = project_dir / "evidence" / "b73b_shot.png"
        index_file = project_dir / "evidence" / "evidence_index.json"

        before = {
            "report": self.sha256(report_path),
            "evidence": self.sha256(evidence_file),
            "index": self.sha256(index_file),
        }

        create_user_guide_web_draft(PROJECT)

        after = {
            "report": self.sha256(report_path),
            "evidence": self.sha256(evidence_file),
            "index": self.sha256(index_file),
        }
        self.assertEqual(before, after)


# ---------------------------------------------------------------------------
# AI OFF contract, deterministic fallback, provider failures
# ---------------------------------------------------------------------------


class AiOffAndFallbackTests(_TempDataRootTestCase):
    def test_ai_off_creates_no_provider_and_makes_no_network_call(self):
        project_dir = self.make_project(self.legacy_projects, PROJECT)
        self.write_generic_uat(project_dir, PROJECT)

        with patch.dict(os.environ, {"AI_QA_AI_ENABLED": ""}):
            self.assertFalse(AIUserGuideConfig.from_env().enabled)
            with patch.object(
                guide_module, "create_provider",
                side_effect=AssertionError("provider must not be created"),
            ) as provider_mock, patch(
                "urllib.request.urlopen",
                side_effect=AssertionError("network call must not happen"),
            ) as network_mock:
                generator = AIUserGuideGenerator()
                self.assertIsNone(generator._provider)
                record = create_user_guide_web_draft(PROJECT, generator=generator)

        provider_mock.assert_not_called()
        network_mock.assert_not_called()
        self.assertFalse(record["version"]["content"]["ai_available"])
        self.assertEqual(record["version"]["status"], "NEEDS_REVIEW")

    def test_deterministic_fallback_document_is_needs_review(self):
        project_dir = self.make_project(self.legacy_projects, PROJECT)
        self.write_generic_uat(project_dir, PROJECT)
        generator = AIUserGuideGenerator(AIUserGuideConfig(enabled=False))

        record = create_user_guide_web_draft(PROJECT, generator=generator)

        content = record["version"]["content"]
        self.assertFalse(content["ai_available"])
        self.assertEqual(record["version"]["status"], "NEEDS_REVIEW")
        self.assertTrue(record["version"]["unverified_sections"])

    def test_provider_error_timeout_and_invalid_response_fall_back(self):
        project_dir = self.make_project(self.legacy_projects, PROJECT)
        self.write_generic_uat(project_dir, PROJECT)
        scenarios = [
            RuntimeError("provider error"),
            TimeoutError("provider timeout"),
            "bukan json yang valid",
        ]

        for scenario in scenarios:
            with self.subTest(scenario=repr(scenario)):
                with patch.object(guide_module, "create_provider", return_value=None):
                    generator = AIUserGuideGenerator(AIUserGuideConfig(
                        enabled=True, provider="ollama", model="b7-3b-fake",
                    ))
                fake = _FakeProvider(response=scenario)
                generator._provider = fake

                record = create_user_guide_web_draft(PROJECT, generator=generator)

                content = record["version"]["content"]
                self.assertFalse(content["ai_available"])
                self.assertTrue(content["guide_content"])
                self.assertEqual(record["version"]["status"], "NEEDS_REVIEW")
                self.assertTrue(record["version"]["unverified_sections"])

    def test_ai_output_is_always_needs_review_and_marked_unverified(self):
        project_dir = self.make_project(self.legacy_projects, PROJECT)
        self.write_generic_uat(project_dir, PROJECT)
        with patch.object(guide_module, "create_provider", return_value=None):
            generator = AIUserGuideGenerator(AIUserGuideConfig(
                enabled=True, provider="ollama", model="b7-3b-fake",
            ))
        # The model attempts to skip review and reports no unverified section.
        generator._provider = _FakeProvider(response=json.dumps({
            "guide_content": "Panduan pengguna untuk halaman Home.",
            "pages_referenced": [PAGE_HOME],
            "elements_referenced": [],
            "unverified_sections": [],
            "ai_confidence": "high",
            "ai_requires_review": False,
        }))

        record = create_user_guide_web_draft(PROJECT, generator=generator)

        manifest, version = record["manifest"], record["version"]
        self.assertTrue(version["content"]["ai_available"])
        self.assertTrue(version["content"]["ai_requires_review"])
        self.assertEqual(version["status"], "NEEDS_REVIEW")
        self.assertIsNone(manifest["versions"][0]["approved_at"])
        self.assertEqual(version["resolved_unverified"], [])
        joined = " ".join(version["unverified_sections"])
        self.assertIn("dihasilkan AI", joined)
        self.assertIn("belum ditinjau reviewer", joined)


# ---------------------------------------------------------------------------
# Truthfulness of generated content
# ---------------------------------------------------------------------------


class ContentTruthfulnessTests(_TempDataRootTestCase):
    def test_deterministic_content_contains_no_invented_urls_or_menus(self):
        project_dir = self.make_project(self.legacy_projects, PROJECT)
        self.write_generic_uat(project_dir, PROJECT)
        generator = AIUserGuideGenerator(AIUserGuideConfig(enabled=False))

        record = create_user_guide_web_draft(PROJECT, generator=generator)

        content = record["version"]["content"]
        text = content["guide_content"]
        self.assertTrue(text)
        self.assertNotIn("Pilih menu", text)
        source_pages = set(content["source_pages"])
        for url in re.findall(r"https?://[^\s\)\"',]+", text):
            self.assertIn(url.rstrip(").,"), source_pages)
        # Every referenced page comes from the source report.
        for url in content["pages_referenced"]:
            self.assertTrue(
                url in source_pages or url.startswith(tuple(source_pages))
            )
        self.assertTrue(record["version"]["unverified_sections"])

    def test_ai_output_claims_are_covered_by_unverified_sections(self):
        project_dir = self.make_project(self.legacy_projects, PROJECT)
        self.write_generic_uat(project_dir, PROJECT)
        with patch.object(guide_module, "create_provider", return_value=None):
            generator = AIUserGuideGenerator(AIUserGuideConfig(
                enabled=True, provider="ollama", model="b7-3b-fake",
            ))
        generator._provider = _FakeProvider(response=json.dumps({
            "guide_content": "Gunakan menu laporan untuk mengunduh hasil.",
            "pages_referenced": [PAGE_HOME],
            "elements_referenced": [],
            "unverified_sections": ["alur laporan belum diverifikasi"],
            "ai_confidence": "medium",
            "ai_requires_review": True,
        }))

        record = create_user_guide_web_draft(PROJECT, generator=generator)

        unverified = record["version"]["unverified_sections"]
        self.assertIn("alur laporan belum diverifikasi", unverified)
        self.assertTrue(
            any("dihasilkan AI" in item for item in unverified)
        )
        self.assertEqual(record["version"]["status"], "NEEDS_REVIEW")


# ---------------------------------------------------------------------------
# Isolation, versioning, approval gate
# ---------------------------------------------------------------------------


class IsolationVersioningApprovalTests(_TempDataRootTestCase):
    def test_document_is_isolated_per_client_namespace(self):
        self.make_project(self.legacy_projects, PROJECT)
        client_registry.create_client(CLIENT_A, "Client A")
        client_registry.create_client(CLIENT_B, "Client B")
        dir_a = self.make_project(
            data_paths.get_projects_dir(CLIENT_A), PROJECT
        )
        dir_b = self.make_project(
            data_paths.get_projects_dir(CLIENT_B), PROJECT
        )
        self.write_generic_uat(dir_a, PROJECT)

        record = create_user_guide_web_draft(PROJECT, client_id=CLIENT_A)
        document_id = record["manifest"]["document_id"]

        docs_a = list_documents(PROJECT, client_id=CLIENT_A)
        self.assertEqual(len(docs_a), 1)
        self.assertEqual(docs_a[0]["document_id"], document_id)

        self.assertEqual(list_documents(PROJECT, client_id=CLIENT_B), [])
        self.assertEqual(list_documents(PROJECT), [])

        with self.assertRaises((FileNotFoundError, ValueError)):
            get_document(PROJECT, document_id, client_id=CLIENT_B)
        with self.assertRaises((FileNotFoundError, ValueError)):
            get_document(PROJECT, document_id)

    def test_source_report_is_namespace_scoped(self):
        # A report in the legacy namespace must not feed a client draft.
        legacy_dir = self.make_project(self.legacy_projects, PROJECT)
        self.write_generic_uat(legacy_dir, PROJECT)
        client_registry.create_client(CLIENT_A, "Client A")
        dir_a = self.make_project(
            data_paths.get_projects_dir(CLIENT_A), PROJECT
        )
        self.write_generic_uat(dir_a, PROJECT, pages=[])

        with self.assertRaisesRegex(ValueError, "BLOCKED"):
            create_user_guide_web_draft(PROJECT, client_id=CLIENT_A)

        self.assertEqual(list_documents(PROJECT, client_id=CLIENT_A), [])
        self.assertEqual(list_documents(PROJECT, client_id=CLIENT_A), [])

    def test_versioning_is_append_only(self):
        project_dir = self.make_project(self.legacy_projects, PROJECT)
        self.write_generic_uat(project_dir, PROJECT)

        first = create_user_guide_web_draft(PROJECT)
        document_id = first["manifest"]["document_id"]
        doc_dir = (
            project_dir / "documentation" / document_id
        )
        v1_path = doc_dir / "v0001.json"
        v1_bytes = v1_path.read_bytes()
        v1_sha = hashlib.sha256(v1_bytes).hexdigest()

        second = create_user_guide_web_draft(PROJECT, document_id=document_id)
        manifest = second["manifest"]

        self.assertEqual(manifest["current_version"], 2)
        self.assertEqual(len(manifest["versions"]), 2)
        self.assertTrue(v1_path.exists())
        self.assertEqual(hashlib.sha256(v1_path.read_bytes()).hexdigest(), v1_sha)
        self.assertEqual(second["version"]["status"], "NEEDS_REVIEW")
        self.assertEqual(manifest["versions"][0]["status"], "NEEDS_REVIEW")
        self.assertTrue((doc_dir / "v0002.json").is_file())

    def test_approval_gate_requires_explicit_reviewer(self):
        project_dir = self.make_project(self.legacy_projects, PROJECT)
        self.write_generic_uat(project_dir, PROJECT)

        record = create_user_guide_web_draft(PROJECT)
        document_id = record["manifest"]["document_id"]

        # No reviewer, review timestamp, or approval is fabricated at creation.
        self.assertTrue(record["version"]["unverified_sections"])
        self.assertEqual(record["version"]["resolved_unverified"], [])
        self.assertIsNone(record["manifest"]["versions"][0]["approved_at"])

        with self.assertRaises(ValueError):
            approve_document(PROJECT, document_id)

        with self.assertRaisesRegex(ValueError, "reviewer"):
            acknowledge_unverified(PROJECT, document_id, reviewer="", note="")

        acknowledged = acknowledge_unverified(
            PROJECT, document_id, reviewer="QA Reviewer",
            note="Bagian divergence diperiksa manual.",
        )
        self.assertEqual(acknowledged["version"]["status"], "NEEDS_REVIEW")
        self.assertEqual(acknowledged["version"]["unverified_sections"], [])

        approved = approve_document(PROJECT, document_id)
        self.assertEqual(approved["version"]["status"], "APPROVED")
        self.assertTrue(approved["version"].get("approved_at"))


# ---------------------------------------------------------------------------
# Menu 7 and menu 18 regression
# ---------------------------------------------------------------------------


class MenuRegressionTests(_TempDataRootTestCase):
    def _run_menu7(self, project_id, inputs, active_client_id=None):
        buffer = io.StringIO()
        with patch.object(agent, "active_client_id", active_client_id), \
                patch("builtins.input", side_effect=inputs), \
                contextlib.redirect_stdout(buffer):
            agent.run_documentation_generator(project_id)
        return buffer.getvalue()

    def _run_menu18(self, project_id, active_client_id=None):
        buffer = io.StringIO()
        with patch.object(agent, "active_client_id", active_client_id), \
                contextlib.redirect_stdout(buffer):
            result = agent.ai_finding_analysis_menu(project_id)
        return result, buffer.getvalue()

    @staticmethod
    def _finding(project_id):
        return Finding(
            finding_id="FND-B73B-20261215-0001",
            project_id=project_id,
            category=FindingCategory.STRUCTURE,
            title="Halaman gagal dimuat",
            description="Halaman gagal dimuat.",
            severity=FindingSeverity.HIGH,
            confidence=FindingConfidence.HIGH,
            status=FindingStatus.NEEDS_REVIEW,
            source=FindingSource.GENERIC_UAT,
            url=PAGE_HOME,
            evidence_ids=(),
            first_seen_at="2026-12-15T08:00:00Z",
            last_seen_at="2026-12-15T08:00:00Z",
            occurrence_count=1,
            fingerprint="b73bfingerprint",
        )

    def test_menu_7_existing_options_still_work(self):
        project_dir = self.make_project(self.legacy_projects, PROJECT)
        self.write_generic_uat(project_dir, PROJECT)

        output = self._run_menu7(PROJECT, ["1", "n", "5", "", "6"])

        self.assertIn("Draft dibuat:", output)
        self.assertNotIn("[INFO] Draft tidak dapat dibuat", output)
        self.assertEqual(len(list_documents(PROJECT)), 1)

    def test_menu_7_ai_user_guide_option_creates_needs_review_draft(self):
        project_dir = self.make_project(self.legacy_projects, PROJECT)
        self.write_generic_uat(project_dir, PROJECT)

        output = self._run_menu7(PROJECT, ["7", "6"])

        self.assertIn("Draft dibuat:", output)
        self.assertIn("Status: NEEDS_REVIEW", output)
        self.assertNotIn("[INFO] Draft AI User Guide tidak dapat dibuat", output)
        docs = list_documents(PROJECT, document_type="User_Guide_Web")
        self.assertEqual(len(docs), 1)
        self.assertEqual(docs[0]["status"], "NEEDS_REVIEW")

    def test_menu_7_reports_blocked_source_without_creating_document(self):
        self.make_project(self.legacy_projects, PROJECT)

        output = self._run_menu7(PROJECT, ["7", "6"])

        self.assertIn("[INFO] Draft AI User Guide tidak dapat dibuat", output)
        self.assertIn("BLOCKED", output)
        self.assertEqual(list_documents(PROJECT), [])

    def test_menu_18_runs_ai_finding_analysis(self):
        project_dir = self.make_project(
            self.legacy_projects, PROJECT, with_scan=True
        )
        self.write_report(project_dir, "unified_qa_b73b_menu18.json", {
            "schema_version": 1,
            "project_id": PROJECT,
            "inspection_type": "unified_qa",
            "generated_at": "2026-12-15T00:00:00+00:00",
            "result": {
                "findings": [self._finding(PROJECT).to_dict()],
                "generic_uat": {"pages": []},
            },
        })

        returned, output = self._run_menu18(PROJECT)

        self.assertEqual(returned, PROJECT)
        self.assertIn("=== AI Finding Analysis ===", output)
        self.assertIn("AI OFF: ai_enabled=False, ai_used=False", output)
        self.assertIn("Review Status: pending", output)
        self.assertNotIn("[ERROR] AI Finding Analysis gagal", output)

    def test_menu_18_without_report_is_handled(self):
        self.make_project(self.legacy_projects, PROJECT, with_scan=True)

        returned, output = self._run_menu18(PROJECT)

        self.assertEqual(returned, PROJECT)
        self.assertIn("Belum ada laporan Unified QA.", output)
        self.assertNotIn("[ERROR] AI Finding Analysis gagal", output)


if __name__ == "__main__":
    unittest.main()
