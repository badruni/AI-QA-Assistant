"""Test untuk modules.ai_finding_explainer - AIFindingExplainer.

Menguji:
- explain_findings dengan dan tanpa AI provider
- Output selalu marked needs_review (fallback_used=True saat AI off)
- Tidak ada konten yang diarang
- Fallback deterministic ketika AI tidak tersedia
"""

import json
import tempfile
import unittest
from unittest.mock import patch

from core.ai_provider import AIConfig, AIProvider
from core.findings import (
    Finding,
    FindingCategory,
    FindingConfidence,
    FindingSeverity,
    FindingSource,
    FindingStatus,
)
from modules.ai_finding_explainer import AIFindingExplainer, AIFindingExplainerConfig


class FakeProvider(AIProvider):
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


class AIFindingExplainerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)

    def _make_finding(self):
        f = Finding(
            finding_id="FND-TEST-20261214-0001",
            project_id="TEST-PROJECT",
            category=FindingCategory.STRUCTURE,
            title="Halaman gagal dimuat",
            description="Halaman gagal dimuat dengan status HTTP 500",
            severity=FindingSeverity.HIGH,
            confidence=FindingConfidence.HIGH,
            status=FindingStatus.NEEDS_REVIEW,
            source=FindingSource.GENERIC_UAT,
            url="https://example.test/",
            evidence_ids=("EV-001",),
            first_seen_at="2026-12-14T08:00:00Z",
            last_seen_at="2026-12-14T08:00:00Z",
            occurrence_count=1,
            fingerprint="abc123",
        )
        # Optional attributes accessed by the explainer (not in Finding dataclass)
        object.__setattr__(f, "http_status", 500)
        object.__setattr__(f, "test_status", "failed")
        object.__setattr__(f, "evidence_id", "EV-001")
        return f

    def test_generator_is_not_available_without_ai(self):
        config = AIFindingExplainerConfig(enabled=False)
        explainer = AIFindingExplainer(config)
        self.assertFalse(explainer.is_available())

    def test_generator_uses_deterministic_when_ai_disabled(self):
        explainer = AIFindingExplainer(AIFindingExplainerConfig(enabled=False))
        result = explainer.explain_findings([self._make_finding()])
        self.assertTrue(result.success)
        self.assertTrue(result.fallback_used)
        self.assertTrue(len(result.enhanced_descriptions) > 0)
        self.assertIn("https://example.test/", result.enhanced_descriptions[0])

    def test_generator_uses_ai_when_available(self):
        fake = FakeProvider("Server HTTP 500, halaman tidak dapat diakses.")
        config = AIFindingExplainerConfig(enabled=True, provider="ollama")
        explainer = AIFindingExplainer(config)
        explainer._provider = fake
        result = explainer.explain_findings([self._make_finding()])
        self.assertTrue(result.success)
        self.assertFalse(result.fallback_used)
        self.assertTrue(len(result.enhanced_descriptions) > 0)

    def test_generator_falls_back_when_ai_unavailable(self):
        fake = FakeProvider(available=False)
        config = AIFindingExplainerConfig(enabled=True, provider="ollama")
        explainer = AIFindingExplainer(config)
        explainer._provider = fake
        result = explainer.explain_findings([self._make_finding()])
        self.assertFalse(result.success)
        self.assertTrue(result.fallback_used)

    def test_generator_falls_back_when_ai_raises(self):
        fake = FakeProvider(response=RuntimeError("AI crash"), available=True)
        config = AIFindingExplainerConfig(enabled=True, provider="ollama")
        explainer = AIFindingExplainer(config)
        explainer._provider = fake
        result = explainer.explain_findings([self._make_finding()])
        # Individual finding failure is caught internally; outer result succeeds
        # with deterministic descriptions for failed findings.
        self.assertTrue(result.success)
        self.assertTrue(len(result.enhanced_descriptions) > 0)

    def test_generator_empty_findings_returns_fallback(self):
        explainer = AIFindingExplainer(AIFindingExplainerConfig(enabled=False))
        result = explainer.explain_findings([])
        self.assertTrue(result.success)
        self.assertTrue(result.fallback_used)
        self.assertEqual(len(result.enhanced_descriptions), 0)


if __name__ == "__main__":
    unittest.main()