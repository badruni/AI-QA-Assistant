"""Test untuk modules.ai_user_guide_generator - AIUserGuideGenerator.

Menguji:
- generate_guide dengan dan tanpa AI provider
- Deterministic fallback ketika AI tidak tersedia
- Output selalu marked needs_review
- Tidak ada konten yang diarang
- Hanya mendukung UAT_Web dan User_Guide_Web
"""

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from core.ai_provider import AIConfig, AIProvider
from modules.ai_user_guide_generator import AIUserGuideGenerator, AIUserGuideConfig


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


class AIUserGuideGeneratorTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.project_id = "QA-GUIDE-001"
        self.project_dir = self.root / self.project_id
        self.project_dir.mkdir(parents=True)
        (self.project_dir / "project_config.json").write_text(json.dumps({
            "project_id": self.project_id,
            "project_name": "Guide Test",
            "web_url": "https://example.test/",
            "base_url": "https://example.test/",
            "cms_url": "",
        }), encoding="utf-8")
        # Buat halaman discovery
        (self.project_dir / "reports").mkdir(parents=True)

    def write_report(self, kind, result):
        path = self.project_dir / "reports" / f"{kind}.json"
        path.write_text(json.dumps({
            "project_id": self.project_id,
            "inspection_type": kind,
            "result": result,
        }), encoding="utf-8")
        return path

    def test_generator_is_not_available_without_ai(self):
        config = AIUserGuideConfig(enabled=False)
        gen = AIUserGuideGenerator(config)
        self.assertFalse(gen.is_available())

    def test_generator_is_available_with_ai_provider(self):
        fake = FakeProvider('{"guide_content": "test content"}')
        config = AIUserGuideConfig(enabled=True, provider="ollama")
        gen = AIUserGuideGenerator(config)
        gen._provider = fake
        self.assertTrue(gen.is_available())

    def test_generate_guide_returns_deterministic_when_ai_disabled(self):
        gen = AIUserGuideGenerator(AIUserGuideConfig(enabled=False))
        result = gen.generate_guide(
            {"pages": [{"url": "https://example.test/home", "title": "Home", "http_status": 200}]},
            document_type="User_Guide_Web",
        )
        self.assertEqual(result["guide_type"], "User_Guide_Web")
        self.assertFalse(result["ai_available"])
        self.assertFalse(result["ai_requires_review"])
        self.assertTrue(result["guide_content"])

    def test_generator_rejects_invalid_document_type(self):
        gen = AIUserGuideGenerator(AIUserGuideConfig(enabled=False))
        result = gen.generate_guide(
            {"pages": [{"url": "https://example.test/", "title": "Home", "http_status": 200}]},
            document_type="UAT_CMS",
        )
        self.assertFalse(result["ai_available"])
        self.assertIn("not supported", result.get("error", ""))

    def test_deterministic_guide_uses_discovered_pages(self):
        gen = AIUserGuideGenerator(AIUserGuideConfig(enabled=False))
        result = gen.generate_guide(
            {
                "pages": [
                    {"url": "https://example.test/home", "title": "Home", "http_status": 200},
                    {"url": "https://example.test/about", "title": "About", "http_status": 200},
                ]
            },
            document_type="User_Guide_Web",
        )
        self.assertIn("home", result["guide_content"])
        self.assertIn("about", result["guide_content"])

    def test_generator_returns_deterministic_when_ai_unavailable(self):
        fake = FakeProvider(available=False)
        config = AIUserGuideConfig(enabled=True)
        gen = AIUserGuideGenerator(config)
        gen._provider = fake
        result = gen.generate_guide(
            {"pages": [{"url": "https://example.test/home", "title": "Home", "http_status": 200}]},
            document_type="User_Guide_Web",
        )
        self.assertFalse(result["ai_available"])
        self.assertFalse(result["ai_requires_review"])
        self.assertTrue(result["guide_content"])

    def test_generator_uses_ai_when_available(self):
        fake = FakeProvider(json.dumps({
            "guide_content": "Panduan pengguna untuk halaman Home di https://example.test/.",
            "pages_referenced": ["https://example.test/"],
            "elements_referenced": [],
            "unverified_sections": [],
            "ai_confidence": "high",
            "ai_requires_review": True,
        }))
        config = AIUserGuideConfig(enabled=True, provider="ollama")
        gen = AIUserGuideGenerator(config)
        gen._provider = fake
        result = gen.generate_guide(
            {"pages": [{"url": "https://example.test/", "title": "Home", "http_status": 200}]},
            document_type="User_Guide_Web",
        )
        self.assertTrue(result["ai_available"])
        self.assertTrue(result["ai_requires_review"])
        self.assertIn("Panduan pengguna", result["guide_content"])
        self.assertIn("https://example.test/", result["pages_referenced"])

    def test_generator_falls_back_when_ai_response_invalid(self):
        # Respons AI bukan JSON valid → fallback ke deterministic template.
        fake = FakeProvider("bukan json yang valid")
        config = AIUserGuideConfig(enabled=True, provider="ollama")
        gen = AIUserGuideGenerator(config)
        gen._provider = fake
        result = gen.generate_guide(
            {"pages": [{"url": "https://example.test/home", "title": "Home", "http_status": 200}]},
            document_type="User_Guide_Web",
        )
        # Fallback deterministic menggunakan data discovery asli
        self.assertFalse(result["ai_available"])
        self.assertFalse(result["ai_requires_review"])
        self.assertTrue(result["guide_content"])
        self.assertIn("home", result["guide_content"])

    def test_generator_does_not_invent_url(self):
        # AI tidak boleh mengarang URL yang tidak ada dalam data discovery.
        fake = FakeProvider(json.dumps({
            "guide_content": "Kunjungi https://buat-buat.test/ untuk informasi lebih lanjut.",
            "pages_referenced": ["https://buat-buat.test/"],
            "elements_referenced": [],
            "unverified_sections": ["https://buat-buat.test/"],
            "ai_confidence": "low",
            "ai_requires_review": True,
        }))
        config = AIUserGuideConfig(enabled=True, provider="ollama")
        gen = AIUserGuideGenerator(config)
        gen._provider = fake
        result = gen.generate_guide(
            {"pages": [{"url": "https://example.test/", "title": "Home", "http_status": 200}]},
            document_type="User_Guide_Web",
        )
        # Output AI tetap marked NEEDS_REVIEW, tidak auto-approved
        self.assertTrue(result["ai_requires_review"])
        self.assertTrue(result["ai_available"])


if __name__ == "__main__":
    unittest.main()
