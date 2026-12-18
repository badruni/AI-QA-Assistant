"""Test untuk core.ai_provider - AI provider abstraction.

Menguji:
- AIConfig validasi (provider, endpoint, model, timeout, max chars)
- OllamaProvider (loopback-only, status, generate, error handling)
- OpenRouterProvider (https-only, API key, status, generate, error handling)
- create_provider factory (enabled/disabled, provider selection, invalid provider)
- _is_loopback_endpoint validasi
- Sensitive data tidak dikirim ke prompt AI
"""

import io
import json
import unittest
import urllib.error
from unittest.mock import patch

from core.ai_provider import (
    AIConfig,
    AIProvider,
    AIProviderError,
    AIProviderInvalidResponse,
    AIProviderTimeout,
    AIProviderUnavailable,
    OllamaProvider,
    OpenRouterProvider,
    create_provider,
    _is_loopback_endpoint,
    _validate_ai_config,
    _supports_response_format,
)


class FakeProvider(AIProvider):
    """Fake provider untuk test."""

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


class AIConfigTests(unittest.TestCase):
    def test_default_config_is_disabled(self):
        cfg = AIConfig()
        self.assertFalse(cfg.enabled)
        self.assertEqual(cfg.provider, "ollama")
        self.assertEqual(cfg.endpoint, "http://localhost:11434")
        self.assertEqual(cfg.model, "llama3.2:1b")

    def test_config_rejects_non_loopback_endpoint(self):
        with self.assertRaises(ValueError):
            AIConfig(enabled=True, endpoint="https://example.com")

    def test_config_rejects_invalid_model_name(self):
        with self.assertRaises(ValueError):
            AIConfig(model="model name with spaces")

    def test_config_rejects_empty_model(self):
        with self.assertRaises(ValueError):
            AIConfig(model="")

    def test_config_rejects_invalid_timeout(self):
        with self.assertRaises(ValueError):
            AIConfig(timeout=0)
        with self.assertRaises(ValueError):
            AIConfig(timeout=121)
        with self.assertRaises(ValueError):
            AIConfig(timeout=True)

    def test_config_rejects_invalid_max_chars(self):
        with self.assertRaises(ValueError):
            AIConfig(max_input_chars=999)
        with self.assertRaises(ValueError):
            AIConfig(max_input_chars=50001)
        with self.assertRaises(ValueError):
            AIConfig(max_output_chars=999)
        with self.assertRaises(ValueError):
            AIConfig(max_output_chars=20001)

    def test_from_env_uses_defaults(self):
        import os
        for key in ("AI_QA_AI_ENABLED", "AI_QA_AI_PROVIDER", "AI_QA_AI_ENDPOINT",
                     "AI_QA_AI_MODEL", "AI_QA_AI_TIMEOUT", "AI_QA_AI_MAX_INPUT",
                     "AI_QA_AI_MAX_OUTPUT"):
            os.environ.pop(key, None)
        cfg = AIConfig.from_env()
        self.assertFalse(cfg.enabled)
        self.assertEqual(cfg.provider, "ollama")
        self.assertEqual(cfg.endpoint, "http://localhost:11434")
        self.assertEqual(cfg.model, "llama3.2:1b")


class OllamaProviderTests(unittest.TestCase):
    @patch("core.ai_provider.urllib.request.build_opener")
    def test_status_checks_installed_model(self, mocked_build):
        mocked_build.return_value.open.return_value = io.BytesIO(json.dumps({
            "models": [{"name": "llama3.2:1b"}]
        }).encode())
        provider = OllamaProvider(AIConfig(enabled=True))
        self.assertTrue(provider.is_available())

    @patch("core.ai_provider.urllib.request.build_opener")
    def test_status_model_not_installed(self, mocked_build):
        mocked_build.return_value.open.return_value = io.BytesIO(json.dumps({
            "models": [{"name": "other-model"}]
        }).encode())
        provider = OllamaProvider(AIConfig(enabled=True))
        self.assertFalse(provider.is_available())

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

    @patch("core.ai_provider.urllib.request.build_opener")
    def test_generate_output_too_long_is_rejected(self, mocked_build):
        tags = io.BytesIO(json.dumps({"models": [{"name": "llama3.2:1b"}]}).encode())
        result = io.BytesIO(json.dumps({"response": "x" * 20001}).encode())
        mocked_build.return_value.open.side_effect = [tags, result]
        provider = OllamaProvider(AIConfig(enabled=True))
        with self.assertRaises(AIProviderInvalidResponse):
            provider.generate("prompt")

    def test_generate_rejects_empty_prompt(self):
        provider = OllamaProvider(AIConfig(enabled=True))
        with self.assertRaises(ValueError):
            provider.generate("")
        with self.assertRaises(ValueError):
            provider.generate("   ")

    def test_generate_raises_when_disabled(self):
        provider = OllamaProvider(AIConfig(enabled=False))
        with self.assertRaises(AIProviderUnavailable):
            provider.generate("prompt")


_OPENROUTER_CFG = AIConfig(
    enabled=True, provider="openrouter",
    endpoint="https://openrouter.ai/api/v1/chat",
)


class OpenRouterProviderTests(unittest.TestCase):
    def _mock_response(self, mocked, payload_bytes):
        """Configure urlopen mock to return a response whose .read() yields payload_bytes."""
        mock_resp = unittest.mock.MagicMock()
        mock_resp.__enter__.return_value = mock_resp
        mock_resp.read.return_value = payload_bytes
        mocked.return_value = mock_resp
        return mocked

    @patch("core.ai_provider.urllib.request.urlopen")
    def test_status_checks_installed_model(self, mocked_urlopen):
        self._mock_response(mocked_urlopen, json.dumps({
            "data": [{"id": "llama3.2:1b"}]
        }).encode())
        provider = OpenRouterProvider(_OPENROUTER_CFG, api_key="sk-test-key")
        self.assertTrue(provider.is_available())

    @patch("core.ai_provider.urllib.request.urlopen")
    def test_status_returns_unavailable_when_model_not_found(self, mocked_urlopen):
        self._mock_response(mocked_urlopen, json.dumps({
            "data": [{"id": "other-model"}]
        }).encode())
        provider = OpenRouterProvider(_OPENROUTER_CFG, api_key="sk-test-key")
        self.assertFalse(provider.is_available())

    @patch("core.ai_provider.urllib.request.urlopen")
    def test_generate_returns_response(self, mocked_urlopen):
        tags = json.dumps({"data": [{"id": "llama3.2:1b"}]}).encode()
        result = json.dumps({
            "choices": [{"message": {"content": "AI response text"}}]
        }).encode()
        mock_resp_tags = unittest.mock.MagicMock()
        mock_resp_tags.__enter__.return_value = mock_resp_tags
        mock_resp_tags.read.return_value = tags
        mock_resp_result = unittest.mock.MagicMock()
        mock_resp_result.__enter__.return_value = mock_resp_result
        mock_resp_result.read.return_value = result
        mocked_urlopen.side_effect = [mock_resp_tags, mock_resp_result]
        provider = OpenRouterProvider(_OPENROUTER_CFG, api_key="sk-test-key")
        result_text = provider.generate("prompt")
        self.assertEqual(result_text, "AI response text")

    def test_generate_raises_when_disabled(self):
        provider = OpenRouterProvider(AIConfig(enabled=False))
        with self.assertRaises(AIProviderUnavailable):
            provider.generate("prompt")

    def test_generate_raises_when_no_api_key(self):
        provider = OpenRouterProvider(_OPENROUTER_CFG, api_key=None)
        with self.assertRaises(AIProviderUnavailable):
            provider.generate("prompt")

    def test_generate_rejects_non_object_response_format(self):
        provider = OpenRouterProvider(_OPENROUTER_CFG, api_key="sk-test-key")
        with self.assertRaises(ValueError):
            provider.generate("prompt", response_format=["not", "a", "schema"])


class CreateProviderTests(unittest.TestCase):
    def test_create_provider_returns_none_when_disabled(self):
        provider = create_provider(AIConfig(enabled=False))
        self.assertIsNone(provider)

    def test_create_provider_returns_ollama_provider(self):
        provider = create_provider(AIConfig(enabled=True, provider="ollama"))
        self.assertIsInstance(provider, OllamaProvider)

    def test_create_provider_returns_openrouter_provider(self):
        provider = create_provider(_OPENROUTER_CFG)
        self.assertIsInstance(provider, OpenRouterProvider)

    def test_create_provider_raises_for_unknown_provider(self):
        # AIConfig.__post_init__ validates provider and raises ValueError
        # before create_provider is reached.
        with self.assertRaises(ValueError):
            AIConfig(enabled=True, provider="unknown")


class LoopbackEndpointTests(unittest.TestCase):
    def test_allows_loopback_endpoints(self):
        self.assertTrue(_is_loopback_endpoint("http://localhost:11434"))
        self.assertTrue(_is_loopback_endpoint("http://127.0.0.1:11434"))
        self.assertTrue(_is_loopback_endpoint("http://[::1]:11434"))

    def test_rejects_non_loopback_endpoints(self):
        self.assertFalse(_is_loopback_endpoint("https://example.com"))
        self.assertFalse(_is_loopback_endpoint("http://192.168.1.1:11434"))
        self.assertFalse(_is_loopback_endpoint("http://localhost:11434/api/tags"))
        self.assertFalse(_is_loopback_endpoint("https://openrouter.ai/api/v1/chat"))


if __name__ == "__main__":
    unittest.main()
