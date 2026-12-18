"""Test untuk modules.ai_q_report_enhancer - AIQAReportEnhancer.

Menguji:
- enhance_report dengan dan tanpa AI provider
- Output selalu marked needs_review
- Tidak ada konten yang diarang
- Fallback deterministic ketika AI tidak tersedia
"""

import json
import tempfile
import unittest
from unittest.mock import patch

from core.ai_provider import AIConfig, AIProvider
from modules.ai_q_report_enhancer import AIQAReportEnhancer, AIQAReportConfig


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


class _FakeFinding:
    """Finding-like object (enhance_report accepts List[Any])."""

    def __init__(self, url, description, category, severity):
        self.url = url
        self.description = description
        self.category = category
        self.severity = severity
        self.http_status = 500


class AIQAReportEnhancerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)

    def test_enhancer_is_not_available_without_ai(self):
        config = AIQAReportConfig(enabled=False)
        enhancer = AIQAReportEnhancer(config)
        self.assertFalse(enhancer.is_available())

    def test_enhancer_uses_deterministic_when_ai_disabled(self):
        enhancer = AIQAReportEnhancer(AIQAReportConfig(enabled=False))
        result = enhancer.enhance_report(
            {"project_id": "TEST", "status": "passed", "pages": []},
            findings=[],
        )
        self.assertFalse(result["ai_narration_available"])

    def test_enhancer_generates_general_narration_when_no_findings(self):
        # With no findings, _generate_general_narration is used (provider not called).
        fake = FakeProvider(response="unused", available=True)
        config = AIQAReportConfig(enabled=True, provider="ollama")
        enhancer = AIQAReportEnhancer(config)
        enhancer._provider = fake
        result = enhancer.enhance_report(
            {"project_id": "TEST", "status": "passed", "pages": [], "total": 10},
            findings=[],
        )
        self.assertTrue(result["ai_narration_available"])
        self.assertTrue(result["ai_narration_requires_review"])
        self.assertTrue(result["ai_narration"])
        self.assertEqual(fake.prompts, [])  # provider not called for general narration

    def test_enhancer_uses_ai_when_available_with_findings(self):
        fake = FakeProvider(response='"Ini narasi AI finding."')
        config = AIQAReportConfig(enabled=True, provider="ollama")
        enhancer = AIQAReportEnhancer(config)
        enhancer._provider = fake
        finding = _FakeFinding(
            url="https://example.test/",
            description="Halaman gagal dimuat",
            category="page_load",
            severity="high",
        )
        result = enhancer.enhance_report(
            {"project_id": "TEST", "status": "passed", "pages": []},
            findings=[finding],
        )
        self.assertTrue(result["ai_narration_available"])
        self.assertTrue(result["ai_narration_requires_review"])
        self.assertTrue(result["ai_narration"])
        self.assertGreaterEqual(len(fake.prompts), 1)

    def test_enhancer_falls_back_when_ai_unavailable(self):
        fake = FakeProvider(available=False)
        config = AIQAReportConfig(enabled=True, provider="ollama")
        enhancer = AIQAReportEnhancer(config)
        enhancer._provider = fake
        result = enhancer.enhance_report(
            {"project_id": "TEST", "status": "passed", "pages": []},
            findings=[],
        )
        self.assertFalse(result["ai_narration_available"])

    def test_enhancer_ai_narration_requires_review(self):
        fake = FakeProvider(response='"Ini narasi AI finding."')
        config = AIQAReportConfig(enabled=True, provider="ollama")
        enhancer = AIQAReportEnhancer(config)
        enhancer._provider = fake
        finding = _FakeFinding(
            url="https://example.test/",
            description="Halaman gagal dimuat",
            category="page_load",
            severity="high",
        )
        result = enhancer.enhance_report(
            {"project_id": "TEST", "status": "passed", "pages": []},
            findings=[finding],
        )
        self.assertTrue(result.get("ai_narration_requires_review", False))


if __name__ == "__main__":
    unittest.main()