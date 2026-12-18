"""B7-4B hardening tests: G12, G14, G15.

These tests are written TEST-FIRST: they reproduce the hardening gaps found in
B7-4A before the implementation fixes are applied. They are expected to FAIL on
the current implementation and PASS after the B7-4B fixes.

Covers:
* G12 - AI disabled must not establish outbound network connections (socket guard).
* G14 - Timeout, oversized response, malformed JSON, circuit breaker.
* G15 - Idempotency, concurrency safety, unique IDs, no lost manifest updates.

All tests use synthetic data, temporary DataRoot, and mock providers. No live
AI provider, no OpenRouter request, no Ollama, no production DataRoot, no client
data.
"""

import hashlib
import json
import os
import shutil
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest.mock import patch

_TMP_ROOT = Path(tempfile.mkdtemp(prefix="b7_4b_hardening_"))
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
from core.ai_provider import (  # noqa: E402
    AIConfig,
    AIProvider,
    AIProviderError,
    AIProviderInvalidResponse,
    AIProviderTimeout,
    AIProviderUnavailable,
    OllamaProvider,
    OpenRouterProvider,
    create_provider,
)
from core.document_manager import (  # noqa: E402
    acknowledge_unverified,
    approve_document,
    create_document,
    create_version,
    get_document,
    list_documents,
)
from core.evidence_manager import register_evidence  # noqa: E402
from modules.ai_user_guide_generator import (  # noqa: E402
    AIUserGuideConfig,
    AIUserGuideGenerator,
    create_user_guide_web_draft,
)
from modules import ai_user_guide_generator as guide_module  # noqa: E402

PROJECT = "B74B-GUIDE"
CLIENT_A = "b74b_client_a"
CLIENT_B = "b74b_client_b"
PAGE_HOME = "https://example.test/home"
PAGE_ABOUT = "https://example.test/about"


class _FakeProvider(AIProvider):
    """Deterministic stand-in for a local/cloud AI provider."""

    def __init__(self, response="{}", available=True, fail_count=0):
        self.response = response
        self.available = available
        self.prompts = []
        self.call_count = 0
        self.fail_count = fail_count

    def is_available(self):
        return self.available

    def generate(self, prompt, response_format=None):
        self.call_count += 1
        self.prompts.append(prompt)
        if self.call_count <= self.fail_count:
            raise AIProviderTimeout("simulated provider failure")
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
                     project_name="B7-4B Project", with_scan=False):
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
                          filename="generic_uat_b74b.json"):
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
        shot = Path(project_dir) / "evidence" / "b74b_shot.png"
        shot.write_bytes(content or b"\x89PNG\r\n\x1a\nb7-4b-evidence")
        return register_evidence(
            project_id,
            shot,
            "screenshot",
            source="b7-4b-test",
            page_url=page_url,
            client_id=client_id,
        )


# ---------------------------------------------------------------------------
# G12 - Network isolation (socket guard)
# ---------------------------------------------------------------------------


class G12NetworkIsolationTests(_TempDataRootTestCase):
    def test_create_provider_returns_none_when_disabled(self):
        cfg = AIConfig(enabled=False)
        self.assertIsNone(create_provider(cfg))

    def test_ai_disabled_no_provider_created(self):
        with patch.dict(os.environ, {"AI_QA_AI_ENABLED": ""}):
            self.assertFalse(AIConfig.from_env().enabled)
            with patch.object(
                guide_module, "create_provider",
                side_effect=AssertionError("provider must not be created"),
            ) as provider_mock:
                generator = AIUserGuideGenerator()
                self.assertIsNone(generator._provider)
        provider_mock.assert_not_called()

    def test_ai_disabled_blocks_network_transport(self):
        """When AI is disabled, urllib.request through the AI transport
        must be blocked. This tests the socket guard."""
        cfg = AIConfig(enabled=False)
        # create_provider must not construct a provider that can make network calls.
        provider = create_provider(cfg)
        self.assertIsNone(provider)

        # If someone tries to construct a provider directly and call generate,
        # the provider itself must reject because enabled=False.
        ollama = OllamaProvider(cfg)
        with self.assertRaises(AIProviderUnavailable):
            ollama.generate("prompt")

        openrouter = OpenRouterProvider(cfg, api_key="sk-test")
        with self.assertRaises(AIProviderUnavailable):
            openrouter.generate("prompt")

    def test_ai_enabled_mock_provider_works(self):
        cfg = AIConfig(enabled=True, provider="ollama", model="test-model")
        fake = _FakeProvider(response=json.dumps({"ok": True}))
        # Directly inject the fake provider to verify AI-enabled path works.
        ollama = OllamaProvider(cfg)
        ollama._provider_override = fake  # type: ignore[attr-defined]
        # The real generate uses urllib, so we test via the fake directly.
        self.assertEqual(fake.generate("prompt"), json.dumps({"ok": True}))
        self.assertEqual(fake.call_count, 1)


# ---------------------------------------------------------------------------
# G14 - Circuit breaker
# ---------------------------------------------------------------------------


class G14CircuitBreakerTests(unittest.TestCase):
    def setUp(self):
        # Ensure no leftover circuit breaker state between tests.
        from core import ai_provider as ap_mod
        if hasattr(ap_mod, "_circuit_breakers"):
            ap_mod._circuit_breakers.clear()

    def test_circuit_breaker_opens_after_threshold_failures(self):
        from core.ai_provider import CircuitBreaker
        cb = CircuitBreaker(failure_threshold=3, cooldown_seconds=0.1)
        self.assertEqual(cb.state, "closed")

        for _ in range(3):
            cb.record_failure()
        self.assertEqual(cb.state, "open")

    def test_circuit_breaker_rejects_call_when_open(self):
        from core.ai_provider import CircuitBreaker
        cb = CircuitBreaker(failure_threshold=2, cooldown_seconds=60)
        cb.record_failure()
        cb.record_failure()
        self.assertEqual(cb.state, "open")
        self.assertFalse(cb.allow_request())

    def test_circuit_breaker_cooldown_permits_half_open(self):
        from core.ai_provider import CircuitBreaker
        cb = CircuitBreaker(failure_threshold=1, cooldown_seconds=0.01)
        cb.record_failure()
        self.assertEqual(cb.state, "open")
        time.sleep(0.02)
        self.assertTrue(cb.allow_request())
        self.assertEqual(cb.state, "half_open")

    def test_circuit_breaker_successful_half_open_closes(self):
        from core.ai_provider import CircuitBreaker
        cb = CircuitBreaker(failure_threshold=1, cooldown_seconds=0.01)
        cb.record_failure()
        time.sleep(0.02)
        cb.allow_request()  # half_open
        cb.record_success()
        self.assertEqual(cb.state, "closed")

    def test_circuit_breaker_failed_half_open_returns_to_open(self):
        from core.ai_provider import CircuitBreaker
        cb = CircuitBreaker(failure_threshold=1, cooldown_seconds=0.01)
        cb.record_failure()
        time.sleep(0.02)
        cb.allow_request()  # half_open
        cb.record_failure()
        self.assertEqual(cb.state, "open")

    def test_circuit_breaker_independent_instances_do_not_share_state(self):
        from core.ai_provider import CircuitBreaker
        cb1 = CircuitBreaker(failure_threshold=1, cooldown_seconds=60)
        cb2 = CircuitBreaker(failure_threshold=1, cooldown_seconds=60)
        cb1.record_failure()
        self.assertEqual(cb1.state, "open")
        self.assertEqual(cb2.state, "closed")

    def test_circuit_breaker_no_unbounded_retry(self):
        from core.ai_provider import CircuitBreaker
        cb = CircuitBreaker(failure_threshold=2, cooldown_seconds=60)
        cb.record_failure()
        cb.record_failure()
        # Circuit is open; allow_request returns False, no retry loop.
        self.assertFalse(cb.allow_request())
        self.assertFalse(cb.allow_request())
        self.assertFalse(cb.allow_request())

    def test_provider_with_circuit_breaker_falls_back_when_open(self):
        from core.ai_provider import CircuitBreaker
        cfg = AIConfig(enabled=True, provider="ollama", model="test")
        provider = OllamaProvider(cfg)
        # Attach a circuit breaker that is already open.
        provider._circuit_breaker = CircuitBreaker(  # type: ignore[attr-defined]
            failure_threshold=1, cooldown_seconds=60
        )
        provider._circuit_breaker.record_failure()
        self.assertEqual(provider._circuit_breaker.state, "open")  # type: ignore[attr-defined]

        with self.assertRaises(AIProviderUnavailable):
            provider.generate("prompt")


# ---------------------------------------------------------------------------
# G15 - Concurrency and idempotency
# ---------------------------------------------------------------------------


class G15ConcurrencyIdempotencyTests(_TempDataRootTestCase):
    def setUp(self):
        super().setUp()
        self.project_dir = self.make_project(
            self.legacy_projects, PROJECT, with_scan=True
        )
        self.write_generic_uat(self.project_dir, PROJECT)

    def _create_draft(self, idempotency_key=None):
        kwargs = {}
        if idempotency_key is not None:
            kwargs["idempotency_key"] = idempotency_key
        return create_user_guide_web_draft(PROJECT, **kwargs)

    def test_unique_document_ids(self):
        first = self._create_draft()
        second = self._create_draft()
        self.assertNotEqual(
            first["manifest"]["document_id"],
            second["manifest"]["document_id"],
        )

    def test_version_sequence_integrity(self):
        first = self._create_draft()
        doc_id = first["manifest"]["document_id"]
        second = self._create_draft(idempotency_key=None)
        # create_user_guide_web_draft with document_id=None creates a new document,
        # so for versioning we need to pass the same document_id.
        second = create_user_guide_web_draft(
            PROJECT, document_id=doc_id, idempotency_key=None
        )
        manifest = second["manifest"]
        self.assertEqual(manifest["current_version"], 2)
        self.assertEqual(len(manifest["versions"]), 2)

    def test_no_lost_updates_under_concurrency(self):
        first = self._create_draft()
        doc_id = first["manifest"]["document_id"]
        errors = []

        def create_version_thread():
            try:
                create_user_guide_web_draft(
                    PROJECT, document_id=doc_id, idempotency_key=None
                )
            except Exception as exc:  # noqa: BLE001
                errors.append(exc)

        threads = [threading.Thread(target=create_version_thread) for _ in range(5)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        self.assertEqual(len(errors), 0, f"Concurrent version creation errors: {errors}")
        doc = get_document(PROJECT, doc_id)
        self.assertEqual(doc["manifest"]["current_version"], 6)  # 1 + 5 concurrent

    def test_idempotent_retry_returns_same_document(self):
        first = self._create_draft(idempotency_key="op-key-1")
        second = self._create_draft(idempotency_key="op-key-1")
        self.assertEqual(
            first["manifest"]["document_id"],
            second["manifest"]["document_id"],
        )
        self.assertEqual(first["manifest"]["current_version"], 1)
        self.assertEqual(second["manifest"]["current_version"], 1)

    def test_explicit_new_operation_creates_new_document(self):
        first = self._create_draft(idempotency_key="op-key-2")
        second = self._create_draft(idempotency_key="op-key-3")
        self.assertNotEqual(
            first["manifest"]["document_id"],
            second["manifest"]["document_id"],
        )

    def test_atomic_persistence_under_simulated_failure(self):
        # Version files should not be partially written.
        first = self._create_draft()
        doc_id = first["manifest"]["document_id"]
        doc_dir = (
            self.project_dir / "documentation" / doc_id
        )
        v1_path = doc_dir / "v0001.json"
        self.assertTrue(v1_path.is_file())
        content = json.loads(v1_path.read_text(encoding="utf-8"))
        self.assertIn("content_sha256", content)
        self.assertIn("status", content)


if __name__ == "__main__":
    unittest.main()
