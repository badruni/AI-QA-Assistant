import io
import json
import tempfile
import unittest
import urllib.error
from unittest.mock import patch

from core.ai_provider import (
    AIConfig, AIProviderError, AIProviderInvalidResponse, AIProviderTimeout,
    AIProviderUnavailable, OllamaProvider,
)
from core.ai_scenario_generator import (
    generate_ai_scenarios, generate_hybrid_scenarios,
)
from core.test_case_model import (
    AutomationStatus, GeneratedBy, TestCaseStore,
)


class FakeProvider:
    def __init__(self, response, available=True):
        self.response = response
        self.available = available
        self.prompts = []

    def is_available(self):
        return self.available

    def generate(self, prompt):
        self.prompts.append(prompt)
        if isinstance(self.response, Exception):
            raise self.response
        return self.response


class SchemaRecordingProvider(FakeProvider):
    """Fake provider that declares structured-output support like OllamaProvider."""

    def __init__(self, response, available=True):
        super().__init__(response, available)
        self.formats = []

    def generate(self, prompt, response_format=None):
        self.formats.append(response_format)
        return super().generate(prompt)


def valid_scenario(url):
    return [{
        "title": "Periksa halaman hasil discovery",
        "description": "Usulan pemeriksaan halaman.",
        "category": "page_load",
        "source_pages": [url],
        "preconditions": ["Halaman ditemukan oleh discovery."],
        "steps": [{
            "step_number": 1,
            "action": "navigate",
            "target": url,
            "value": "",
            "expected": "Halaman dapat dimuat.",
        }],
        "expected_result": "Halaman memberikan respons yang dapat diperiksa.",
        "confidence": "high",
    }]


class AIProviderTests(unittest.TestCase):
    def test_config_rejects_non_loopback_endpoint(self):
        with self.assertRaises(ValueError):
            AIConfig(enabled=True, endpoint="https://example.com")

    def test_config_rejects_invalid_model_name(self):
        with self.assertRaises(ValueError):
            AIConfig(model="model name with spaces")

    def test_disabled_provider_reports_unavailable(self):
        provider = OllamaProvider(AIConfig(enabled=False))
        self.assertFalse(provider.is_available())

    @patch("core.ai_provider.urllib.request.build_opener")
    def test_status_checks_installed_model(self, mocked_build):
        mocked_build.return_value.open.return_value = io.BytesIO(json.dumps({
            "models": [{"name": "llama3.2:1b"}]
        }).encode())
        provider = OllamaProvider(AIConfig(enabled=True))
        self.assertTrue(provider.is_available())

    @patch("core.ai_provider.urllib.request.build_opener")
    def test_generate_returns_response_after_model_check(self, mocked_build):
        tags = json.dumps({"models": [{"name": "llama3.2:1b"}]}).encode()
        result = json.dumps({"response": "[]"}).encode()
        mocked_build.return_value.open.side_effect = [
            io.BytesIO(tags), io.BytesIO(result),
        ]
        provider = OllamaProvider(AIConfig(enabled=True))
        self.assertEqual(provider.generate("prompt"), "[]")

    @patch("core.ai_provider.urllib.request.build_opener")
    def test_generate_sends_json_schema_as_format(self, mocked_build):
        tags = io.BytesIO(json.dumps({"models": [{"name": "llama3.2:1b"}]}).encode())
        result = io.BytesIO(json.dumps({"response": "[]"}).encode())
        mocked_build.return_value.open.side_effect = [tags, result]
        provider = OllamaProvider(AIConfig(enabled=True))
        schema = {"type": "array", "items": {"type": "object"}}
        provider.generate("prompt", response_format=schema)
        request = mocked_build.return_value.open.call_args_list[1].args[0]
        payload = json.loads(request.data.decode("utf-8"))
        self.assertEqual(payload["format"], schema)
        self.assertFalse(payload["stream"])

    @patch("core.ai_provider.urllib.request.build_opener")
    def test_generate_times_out_with_clear_error(self, mocked_build):
        tags = io.BytesIO(json.dumps({"models": [{"name": "llama3.2:1b"}]}).encode())
        mocked_build.return_value.open.side_effect = [tags, TimeoutError("timed out")]
        provider = OllamaProvider(AIConfig(enabled=True))
        with self.assertRaises(AIProviderTimeout):
            provider.generate("prompt")

    @patch("core.ai_provider.urllib.request.build_opener")
    def test_generate_http_error_is_reported(self, mocked_build):
        tags = io.BytesIO(json.dumps({"models": [{"name": "llama3.2:1b"}]}).encode())
        error = urllib.error.HTTPError(
            "http://localhost:11434/api/generate", 500, "boom", None, io.BytesIO(b""),
        )
        self.addCleanup(error.close)
        mocked_build.return_value.open.side_effect = [tags, error]
        provider = OllamaProvider(AIConfig(enabled=True))
        with self.assertRaises(AIProviderError):
            provider.generate("prompt")

    @patch("core.ai_provider.urllib.request.build_opener")
    def test_generate_rejects_non_object_response_format(self, mocked_build):
        provider = OllamaProvider(AIConfig(enabled=True))
        with self.assertRaises(ValueError):
            provider.generate("prompt", response_format=["not", "a", "schema"])
        mocked_build.assert_not_called()


class AIScenarioGeneratorTests(unittest.TestCase):
    def setUp(self):
        self.url = "https://example.test/"
        self.discovery = {"pages": [{"url": self.url, "title": "Home", "http_status": 200}]}
        self.config = AIConfig(enabled=True)

    def test_valid_ai_scenario_is_saved_needs_review(self):
        with tempfile.TemporaryDirectory() as temp:
            store = TestCaseStore(temp, "U5TEST")
            provider = FakeProvider(json.dumps(valid_scenario(self.url)))
            result = generate_ai_scenarios(
                discovery_result=self.discovery, project_id="U5TEST",
                store=store, provider=provider, config=self.config,
            )
            self.assertEqual(result["created"], 1)
            saved = store.list_test_cases()
            self.assertEqual(len(saved), 1)
            self.assertEqual(saved[0].generated_by, GeneratedBy.AI)
            self.assertEqual(saved[0].automation_status, AutomationStatus.NEEDS_REVIEW)

    def test_generator_sends_json_schema_to_provider(self):
        provider = SchemaRecordingProvider(json.dumps(valid_scenario(self.url)))
        result = generate_ai_scenarios(
            discovery_result=self.discovery, project_id="U5TEST",
            provider=provider, config=self.config,
        )
        self.assertEqual(result["created"], 1)
        schema = provider.formats[0]
        self.assertIsNotNone(schema)
        self.assertEqual(schema["type"], "array")
        step_schema = schema["items"]["properties"]["steps"]["items"]
        self.assertEqual(step_schema["properties"]["step_number"], {"type": "integer"})
        self.assertNotIn("click", step_schema["properties"]["action"]["enum"])
        self.assertIn("page_load", schema["items"]["properties"]["category"]["enum"])

    def test_string_step_number_is_rejected(self):
        item = valid_scenario(self.url)
        item[0]["steps"][0]["step_number"] = "1"
        provider = FakeProvider(json.dumps(item))
        result = generate_ai_scenarios(
            discovery_result=self.discovery, project_id="U5TEST",
            provider=provider, config=self.config,
        )
        self.assertEqual(result["created"], 0)
        self.assertEqual(result["skipped"], 1)

    def test_object_wrapper_response_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            store = TestCaseStore(temp, "U5TEST")
            provider = FakeProvider(json.dumps({"scenarios": valid_scenario(self.url)}))
            result = generate_ai_scenarios(
                discovery_result=self.discovery, project_id="U5TEST",
                store=store, provider=provider, config=self.config,
            )
            self.assertIsNotNone(result["error"])
            self.assertEqual(store.list_test_cases(), [])

    def test_empty_array_reports_no_scenarios(self):
        provider = FakeProvider("[]")
        result = generate_ai_scenarios(
            discovery_result=self.discovery, project_id="U5TEST",
            provider=provider, config=self.config,
        )
        self.assertEqual(result["created"], 0)
        self.assertIsNotNone(result["error"])

    def test_provider_error_is_reported_safely(self):
        provider = FakeProvider(AIProviderUnavailable("Ollama tidak dapat dihubungi."))
        result = generate_ai_scenarios(
            discovery_result=self.discovery, project_id="U5TEST",
            provider=provider, config=self.config,
        )
        self.assertEqual(result["created"], 0)
        self.assertIn("Ollama", result["error"])
        self.assertNotIn("Traceback", result["error"])

    def test_preconditions_are_sanitized_before_saving(self):
        item = valid_scenario(self.url)
        item[0]["preconditions"] = [
            "Gunakan token=abc123 untuk akses.",
            "Authorization: Bearer abc123",
        ]
        from core.security import sanitize_text as real_sanitize_text

        seen = []

        def spy(value):
            seen.append(value)
            return real_sanitize_text(value)

        with tempfile.TemporaryDirectory() as temp:
            store = TestCaseStore(temp, "U5TEST")
            provider = FakeProvider(json.dumps(item))
            with patch("core.ai_scenario_generator.sanitize_text", side_effect=spy):
                result = generate_ai_scenarios(
                    discovery_result=self.discovery, project_id="U5TEST",
                    store=store, provider=provider, config=self.config,
                )
            self.assertEqual(result["created"], 1)
            self.assertIn("Gunakan token=abc123 untuk akses.", seen)
            saved = store.list_test_cases()[0]
            self.assertEqual(saved.preconditions[0], "Gunakan token=[REDACTED] untuk akses.")
            self.assertEqual(saved.preconditions[1], "Authorization: [REDACTED]")
            self.assertNotIn("abc123", " ".join(saved.preconditions))

    def test_preconditions_limits_are_unchanged(self):
        item = valid_scenario(self.url)
        item[0]["preconditions"] = [f"Kondisi {index}" for index in range(11)]
        provider = FakeProvider(json.dumps(item))
        result = generate_ai_scenarios(
            discovery_result=self.discovery, project_id="U5TEST",
            provider=provider, config=self.config,
        )
        self.assertEqual(result["created"], 0)
        self.assertEqual(result["skipped"], 1)

        item = valid_scenario(self.url)
        item[0]["preconditions"] = ["x" * 301]
        provider = FakeProvider(json.dumps(item))
        result = generate_ai_scenarios(
            discovery_result=self.discovery, project_id="U5TEST",
            provider=provider, config=self.config,
        )
        self.assertEqual(result["created"], 0)
        self.assertEqual(result["skipped"], 1)

    def test_sensitive_query_url_is_not_sent_to_ai(self):
        sensitive = "https://example.test/?access_token=do-not-send"
        provider = FakeProvider("[]")
        result = generate_ai_scenarios(
            discovery_result={"pages": [{"url": sensitive}]},
            project_id="U5TEST", provider=provider, config=self.config,
        )
        self.assertEqual(provider.prompts, [])
        self.assertEqual(result["created"], 0)

    def test_unknown_source_url_is_rejected(self):
        item = valid_scenario("https://outside.test/")
        provider = FakeProvider(json.dumps(item))
        result = generate_ai_scenarios(
            discovery_result=self.discovery, project_id="U5TEST",
            provider=provider, config=self.config,
        )
        self.assertEqual(result["created"], 0)
        self.assertEqual(result["skipped"], 1)

    def test_state_changing_action_is_rejected(self):
        item = valid_scenario(self.url)
        item[0]["steps"][0]["action"] = "click"
        provider = FakeProvider(json.dumps(item))
        result = generate_ai_scenarios(
            discovery_result=self.discovery, project_id="U5TEST",
            provider=provider, config=self.config,
        )
        self.assertEqual(result["created"], 0)
        self.assertEqual(result["skipped"], 1)

    def test_navigate_target_must_be_discovered(self):
        item = valid_scenario(self.url)
        item[0]["steps"][0]["target"] = "https://outside.test/"
        provider = FakeProvider(json.dumps(item))
        result = generate_ai_scenarios(
            discovery_result=self.discovery, project_id="U5TEST",
            provider=provider, config=self.config,
        )
        self.assertEqual(result["created"], 0)

    def test_invalid_response_is_not_saved(self):
        with tempfile.TemporaryDirectory() as temp:
            store = TestCaseStore(temp, "U5TEST")
            provider = FakeProvider("not a JSON array")
            result = generate_ai_scenarios(
                discovery_result=self.discovery, project_id="U5TEST",
                store=store, provider=provider, config=self.config,
            )
            self.assertIsNotNone(result["error"])
            self.assertEqual(store.list_test_cases(), [])

    def test_duplicate_scenario_is_not_saved_twice(self):
        with tempfile.TemporaryDirectory() as temp:
            store = TestCaseStore(temp, "U5TEST")
            for _ in range(2):
                provider = FakeProvider(json.dumps(valid_scenario(self.url)))
                result = generate_ai_scenarios(
                    discovery_result=self.discovery, project_id="U5TEST",
                    store=store, provider=provider, config=self.config,
                )
            self.assertEqual(result["created"], 0)
            self.assertEqual(result["duplicates"], 1)
            self.assertEqual(len(store.list_test_cases()), 1)

    def test_provider_unavailable_returns_clear_status(self):
        provider = FakeProvider("[]", available=False)
        result = generate_ai_scenarios(
            discovery_result=self.discovery, project_id="U5TEST",
            provider=provider, config=self.config,
        )
        self.assertFalse(result["provider_available"])
        self.assertEqual(result["created"], 0)

    def test_empty_discovery_does_not_call_provider(self):
        provider = FakeProvider("[]")
        result = generate_ai_scenarios(
            discovery_result={"pages": []}, project_id="U5TEST",
            provider=provider, config=self.config,
        )
        self.assertEqual(provider.prompts, [])
        self.assertEqual(result["created"], 0)

    def test_hybrid_uses_rule_based_when_ai_disabled(self):
        config = AIConfig(enabled=False)
        result = generate_hybrid_scenarios(
            discovery_result={"pages": [{"url": self.url, "status": "passed"}]},
            project_id="U5TEST", config=config,
        )
        self.assertGreaterEqual(result["rule_based_count"], 1)
        self.assertEqual(result["ai_count"], 0)
        self.assertGreaterEqual(result["created"], 1)


if __name__ == "__main__":
    unittest.main()
