"""Local AI provider abstraction for optional Ollama integration.

Only loopback Ollama endpoints are permitted. No cloud requests or model downloads.
"""

from __future__ import annotations

import json
import os
import re
import urllib.error
import urllib.request
from dataclasses import dataclass
from urllib.parse import urlsplit


class AIProviderError(Exception):
    """Base error for AI provider failures."""


class AIProviderUnavailable(AIProviderError):
    """Provider is not reachable or configured model is not installed."""


class AIProviderTimeout(AIProviderError):
    """Provider request timed out."""


class AIProviderInvalidResponse(AIProviderError):
    """Provider returned invalid or oversized response."""


def _is_loopback_endpoint(endpoint: str) -> bool:
    try:
        parsed = urlsplit(endpoint)
        return (
            parsed.scheme == "http"
            and parsed.hostname in {"localhost", "127.0.0.1", "::1"}
            and parsed.username is None
            and parsed.password is None
            and not parsed.query
            and not parsed.fragment
            and parsed.path in ("", "/")
        )
    except (TypeError, ValueError):
        return False


# ---------- AI Configuration ----------

@dataclass(frozen=True)
class AIConfig:
    """Konfigurasi AI yang bisa diisi dari environment variable atau default.

    - enabled: False secara default --> app selalu berjalan tanpa AI.
    - provider: "ollama" | "openrouter" -- hanya provider yang terdaftar di allowed_providers
      digunakan; string lain dilempar ValueError.
    - endpoint -- hanya endpoint loopback (localhost) yang dibolehkan untuk Ollama;
      untuk OpenRouter endpoint harus https://openrouter.ai/api/v1/chat.
    - model -- nama model Ollama maupun model OpenRouter.
    - timeout -- detik (1-120).
    - max_input_chars / max_output_chars -- batas karakter respons AI.
    """

    enabled: bool = False
    provider: str = "ollama"
    endpoint: str = "http://localhost:11434"
    model: str = "llama3.2:1b"
    timeout: int = 30
    max_input_chars: int = 8000
    max_output_chars: int = 8000

    # Judul file .env.example; isi sebenarnya tidak disimpan di repo.
    # Gunakan: OPENROUTER_API_KEY=sk-...
    #         AI_QA_AI_ENABLED=true
    #         AI_QA_AI_PROVIDER=openrouter
    #         AI_QA_AI_ENDPOINT=https://openrouter.ai/api/v1/chat
    #         AI_QA_AI_MODEL=claude-3-haiku

    def __post_init__(self):
        _validate_ai_config(self)

    @classmethod
    def from_env(cls):
        def _bool(value, default=False):
            if value is None:
                return default
            return value.strip().lower() in ("1", "true", "yes", "on")

        def _int(value, default):
            try:
                return int(value)
            except (TypeError, ValueError):
                return default

        return cls(
            enabled=_bool(os.environ.get("AI_QA_AI_ENABLED"), False),
            provider=os.environ.get("AI_QA_AI_PROVIDER", "ollama").strip().lower(),
            endpoint=os.environ.get("AI_QA_AI_ENDPOINT", "http://localhost:11434").strip(),
            model=os.environ.get("AI_QA_AI_MODEL", "llama3.2:1b").strip(),
            timeout=_int(os.environ.get("AI_QA_AI_TIMEOUT"), 30),
            max_input_chars=_int(os.environ.get("AI_QA_AI_MAX_INPUT"), 8000),
            max_output_chars=_int(os.environ.get("AI_QA_AI_MAX_OUTPUT"), 8000),
        )


# ---------- Provider registry ----------

_ALLOWED_PROVIDERS = {"ollama", "openrouter"}


def _validate_ai_config(cfg: AIConfig) -> None:
    if cfg.provider not in _ALLOWED_PROVIDERS:
        raise ValueError(
            f"Provider AI tidak dikenali: '{cfg.provider}'. "
            f"Dizinkan: {', '.join(_ALLOWED_PROVIDERS)}"
        )
    if cfg.provider == "ollama" and not _is_loopback_endpoint(cfg.endpoint):
        raise ValueError(
            "Endpoint AI Ollama harus loopback (http://localhost atau 127.0.0.1). "
            "Tidak ada layanan cloud yang diizinkan."
        )
    if cfg.provider == "openrouter" and not cfg.endpoint.startswith("https://openrouter.ai"):
        raise ValueError(
            "Endpoint OpenRouter harus https://openrouter.ai/api/v1/chat (atau sesuai spesifikasi OpenRouter)."
        )
    if not isinstance(cfg.model, str) or not re.fullmatch(r"[A-Za-z0-9_.:/-]{1,100}", cfg.model):
        raise ValueError("Nama model AI tidak valid.")
    if isinstance(cfg.timeout, bool) or not isinstance(cfg.timeout, int) or not 1 <= cfg.timeout <= 120:
        raise ValueError("Timeout AI harus antara 1-120 detik.")
    if isinstance(cfg.max_input_chars, bool) or not isinstance(cfg.max_input_chars, int) or not 1000 <= cfg.max_input_chars <= 50000:
        raise ValueError("Batas input AI harus antara 1000-50000 karakter.")
    if isinstance(cfg.max_output_chars, bool) or not isinstance(cfg.max_output_chars, int) or not 1000 <= cfg.max_output_chars <= 20000:
        raise ValueError("Batas output AI harus antara 1000-20000 karakter.")


# ---------- Provider base-class ----------

class AIProvider:
    """Base class for AI providers."""

    def status(self):
        raise NotImplementedError

    def is_available(self) -> bool:
        raise NotImplementedError

    def generate(self, prompt: str, response_format: dict | None = None) -> str:
        raise NotImplementedError


# ---------- Ollama provider (loopback-only) ----------

class OllamaProvider(AIProvider):
    def __init__(self, config: AIConfig):
        self.config = config

    def status(self):
        if not self.config.enabled:
            return {"available": False, "reason": "AI dinonaktifkan."}
        if not _is_loopback_endpoint(self.config.endpoint):
            return {
                "available": False,
                "reason": "Endpoint AI Ollama harus loopback (http://localhost atau 127.0.0.1). "
                "Tidak ada layanan cloud yang diizinkan.",
            }
        try:
            request = urllib.request.Request(self.config.endpoint.rstrip("/") + "/api/tags", method="GET")
            # Hard-proxy-free: gunakan ProxyHandler kosong agar request loopback tidak lewat proxy luar.
            opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
            with opener.open(request, timeout=min(self.config.timeout, 5)) as response:
                raw = response.read(1024 * 1024 + 1)
            if len(raw) > 1024 * 1024:
                return {"available": False, "reason": "Respons daftar model terlalu besar."}
            payload = json.loads(raw.decode("utf-8"))
            models = payload.get("models", [])
            names = {item.get("name", "") for item in models if isinstance(item, dict)}
            installed = self.config.model in names
            return {
                "available": bool(installed),
                "reason": "Model tersedia." if installed else "Model belum terpasang di Ollama.",
            }
        except Exception:
            return {"available": False, "reason": "Ollama tidak dapat dihubungi."}

    def is_available(self) -> bool:
        return self.status()["available"]

    def generate(self, prompt: str, response_format: dict | None = None) -> str:
        if not self.config.enabled:
            raise AIProviderUnavailable("AI dinonaktifkan.")
        if not isinstance(prompt, str) or not prompt.strip():
            raise ValueError("Prompt AI kosong.")
        if response_format is not None and not isinstance(response_format, dict):
            raise ValueError("Format respons AI harus berupa JSON Schema object.")
        if len(prompt) > self.config.max_input_chars:
            prompt = prompt[: self.config.max_input_chars]

        status = self.status()
        if not status["available"]:
            raise AIProviderUnavailable(status["reason"])

        payload = {
            "model": self.config.model,
            "prompt": prompt,
            "stream": False,
            "options": {
                "num_predict": min(4096, max(1024, self.config.max_output_chars // 4)),
            },
        }
        if response_format is not None:
            payload["format"] = response_format
        request = urllib.request.Request(
            self.config.endpoint.rstrip("/") + "/api/generate",
            data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        max_bytes = self.config.max_output_chars * 4 + 8192
        try:
            # Gunakan ProxyHandler kosong agar request loopback tidak lewat proxy luar.
            opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
            with opener.open(request, timeout=self.config.timeout) as response:
                raw = response.read(max_bytes + 1)
        except urllib.error.HTTPError as exc:
            raise AIProviderError(f"Ollama mengembalikan HTTP {exc.code}.") from None
        except urllib.error.URLError as exc:
            if isinstance(exc.reason, TimeoutError) or "timed out" in str(exc.reason).lower():
                raise AIProviderTimeout("Permintaan ke Ollama melewati batas waktu.") from None
            raise AIProviderUnavailable("Ollama tidak dapat dihubungi.") from None
        except TimeoutError:
            raise AIProviderTimeout("Permintaan ke Ollama melewati batas waktu.") from None
        except OSError:
            raise AIProviderUnavailable("Ollama tidak dapat dihubungi.") from None

        if len(raw) > max_bytes:
            raise AIProviderInvalidResponse("Respons Ollama melebihi batas ukuran.")
        try:
            result = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            raise AIProviderInvalidResponse("Respons Ollama bukan JSON valid.") from None
        text = result.get("response") if isinstance(result, dict) else None
        if not isinstance(text, str) or not text.strip():
            raise AIProviderInvalidResponse("Field response Ollama kosong atau tidak valid.")
        if len(text) > self.config.max_output_chars:
            raise AIProviderInvalidResponse("Output Ollama melebihi batas karakter.")
        return text


# ---------- OpenRouter provider (https-only, API-key) ----------

OPENROUTER_API_BASE = "https://openrouter.ai/api/v1"


def _is_openrouter_endpoint(endpoint: str) -> bool:
    try:
        parsed = urlsplit(endpoint)
        return parsed.scheme == "https" and parsed.hostname == "openrouter.ai"
    except (TypeError, ValueError):
        return False


class OpenRouterProvider(AIProvider):
    def __init__(self, config: AIConfig, api_key: str | None = None):
        self.config = config
        # Ambil API key dari parameter atau environment; jangan pernah log/kirmatikan kredensial.
        self._api_key = api_key or os.environ.get("OPENROUTER_API_KEY", "").strip()

    def _request(self, method: str, path: str, json_payload: dict | None = None) -> urllib.request.http.HttpResponse:
        url = f"{OPENROUTER_API_BASE}{path}"
        headers = {
            "Authorization": f"Bearer {self._api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "http://localhost",
            "X-Title": "AI QA Assistant",
        }
        data = json.dumps(json_payload).encode("utf-8") if json_payload else None
        req = urllib.request.Request(url, data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=self.config.timeout) as response:
                return response
        except urllib.error.HTTPError as exc:
            body = exc.read().decode("utf-8", errors="replace")
            raise AIProviderError(f"OpenRouter HTTP {exc.code}: {body[:200]}") from None
        except urllib.error.URLError as exc:
            if isinstance(exc.reason, TimeoutError) or "timed out" in str(exc.reason).lower():
                raise AIProviderTimeout("Permintaan ke OpenRouter melewati batas waktu.") from None
            raise AIProviderUnavailable("OpenRouter tidak dapat dihubungi.") from None
        except OSError:
            raise AIProviderUnavailable("OpenRouter tidak dapat dihubungi.") from None

    def status(self):
        if not self.config.enabled:
            return {"available": False, "reason": "AI dinonaktifkan."}
        if not self._api_key:
            return {
                "available": False,
                "reason": "API key OpenRouter tidak ditemukan. Set environment variable OPENROUTER_API_KEY.",
            }
        try:
            resp = self._request("GET", "/models")
            raw = resp.read(4096 + 1)
            if len(raw) > 4096:
                return {"available": False, "reason": "Respons terlalu besar."}
            payload = json.loads(raw.decode("utf-8", errors="replace"))
            models = payload.get("data", [])
            model_names = {item.get("id", "") for item in models if isinstance(item, dict)}
            has_model = self.config.model in model_names
            return {
                "available": bool(has_model),
                "reason": "Model tersedia di OpenRouter." if has_model else "Model tidak ditemukan di OpenRouter.",
            }
        except AIProviderError:
            raise
        except Exception:
            return {"available": False, "reason": "OpenRouter tidak dapat dihubungi."}

    def is_available(self) -> bool:
        return self.status()["available"]

    def generate(self, prompt: str, response_format: dict | None = None) -> str:
        if not self.config.enabled:
            raise AIProviderUnavailable("AI dinonaktifkan.")
        if not self._api_key:
            raise AIProviderUnavailable("API key OpenRouter tidak dikonfigurasi.")
        if not isinstance(prompt, str) or not prompt.strip():
            raise ValueError("Prompt AI kosong.")
        if response_format is not None and not isinstance(response_format, dict):
            raise ValueError("Format respons AI harus berupa JSON Schema object.")
        if len(prompt) > self.config.max_input_chars:
            prompt = prompt[: self.config.max_input_chars]

        # Cek ketersediaan model dulu
        if not self.status()["available"]:
            raise AIProviderUnavailable(self.status()["reason"])

        # Bangun payload sesuai spesifikasi OpenRouter chat completions
        messages = [{"role": "user", "content": prompt}]
        payload = {
            "model": self.config.model,
            "messages": messages,
            "temperature": 0.0,
        }
        if response_format is not None:
            # Jika response_format berisi "strict": true atau schema JSON, sisipkan ke payload.
            # OpenRouter mendukung response_format dengan schema JSON.
            payload["response_format"] = response_format

        try:
            resp = self._request("POST", "/chat/completions", payload)
            raw = resp.read(max(self.config.max_output_chars * 4 + 2048, 8192 + 1))
        except urllib.error.HTTPError as exc:
            raise AIProviderError(f"OpenRouter HTTP {exc.code}") from None
        except urllib.error.URLError as exc:
            if isinstance(exc.reason, TimeoutError) or "timed out" in str(exc.reason).lower():
                raise AIProviderTimeout("Permintaan ke OpenRouter melewati batas waktu.") from None
            raise AIProviderUnavailable("OpenRouter tidak dapat dihubungi.") from None
        except OSError:
            raise AIProviderUnavailable("OpenRouter tidak dapat dihubungi.") from None

        try:
            raw_text = raw.decode("utf-8", errors="replace")
        except Exception:
            raise AIProviderInvalidResponse("Tidak dapat mendecode respons OpenRouter.") from None
        if len(raw_text) > self.config.max_output_chars:
            raise AIProviderInvalidResponse("Respons OpenRouter melebihi batas karakter.")

        try:
            parsed = json.loads(raw_text)
        except json.JSONDecodeError:
            raise AIProviderInvalidResponse("Respons OpenRouter bukan JSON valid.") from None

        # Extract the assistant message content
        choices = parsed.get("choices", [])
        if not choices:
            raise AIProviderInvalidResponse("Respons OpenRouter kosong (tidak ada choices).") from None
        choice = choices[0]
        text = choice.get("message", {}).get("content")
        if not isinstance(text, str) or not text.strip():
            raise AIProviderInvalidResponse("Field content respons OpenRouter kosong atau tidak valid.")
        if len(text) > self.config.max_output_chars:
            raise AIProviderInvalidResponse("Output OpenRouter melebihi batas karakter.")
        return text


# ---------- Factory ----------

def create_provider(config=None):
    """Factory: return an AIProvider instance according to config.

    - Jika AI dinonaktifkan (config.enabled == False) --> return None
    - Jika provider "ollama" --> return OllamaProvider (loopback-only, tidak butuh API key)
    - Jika provider "openrouter" --> return OpenRouterProvider (butuh OPENROUTER_API_KEY env)
    - Jika provider tidak dikenal --> raise AIProviderError
    """
    config = config or AIConfig.from_env()
    if not config.enabled:
        # Tidak raise error; caller bisa cek config.enabled sebelum membuat provider.
        # Kembalikan None agar caller bisa memilih jalur tanpa AI.
        return None
    cfg_provider = config.provider.strip().lower()
    if cfg_provider == "ollama":
        return OllamaProvider(config)
    if cfg_provider == "openrouter":
        return OpenRouterProvider(config)
    raise AIProviderError("Provider AI tidak dikenal.")


# ---------- Helper ---------------------------------------------------

def _supports_response_format(provider) -> bool:
    """Return True when the provider's generate() accepts a response_format kwarg."""
    try:
        parameters = inspect.signature(provider.generate).parameters.values()
    except (TypeError, ValueError):
        return False
    return any(
        parameter.name == "response_format"
        or parameter.kind == inspect.Parameter.VAR_KEYWORD
        for parameter in parameters
    )


def _generate_with_schema(provider, prompt):
    if _supports_response_format(provider):
        return provider.generate(prompt, response_format=_SCENARIO_JSON_SCHEMA)
    return provider.generate(prompt)


# ---- SCENARIO JSON SCHEMA (tidak berubah) ----
_SCENARIO_JSON_SCHEMA = {
    "type": "array",
    "minItems": 1,
    "maxItems": 5,
    "items": {
        "type": "object",
        "properties": {
            "title": {"type": "string"},
            "description": {"type": "string"},
            "category": {
                "type": "string",
                "enum": [
                    "page_load",
                    "navigation",
                    "link_check",
                    "image_check",
                    "form_structure",
                    "ui_component",
                    "responsive",
                    "accessibility",
                    "authentication",
                    "security",
                    "other",
                ],
            },
            "source_pages": {
                "type": "array",
                "minItems": 1,
                "maxItems": 5,
                "items": {"type": "string"},
            },
            "preconditions": {
                "type": "array",
                "maxItems": 10,
                "items": {"type": "string"},
            },
            "steps": {
                "type": "array",
                "minItems": 1,
                "maxItems": 4,
                "items": {
                    "type": "object",
                    "properties": {
                        "step_number": {"type": "integer"},
                        "action": {
                            "type": "string",
                            "enum": [
                                "navigate",
                                "assert_visible",
                                "assert_text",
                                "screenshot",
                                "wait",
                                "inspect",
                            ],
                        },
                        "target": {"type": "string"},
                        "value": {"type": "string"},
                        "expected": {"type": "string"},
                    },
                    "required": ["step_number", "action", "target"],
                },
            },
            "expected_result": {"type": "string"},
            "confidence": {
                "type": "string",
                "enum": ["high", "medium", "low"],
            },
        },
        "required": [
            "title",
            "category",
            "source_pages",
            "steps",
            "expected_result",
            "confidence",
        ],
    },
}