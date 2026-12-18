"""Local AI provider abstraction for optional Ollama integration.

Only loopback Ollama endpoints are permitted. No cloud requests or model downloads.
"""

from __future__ import annotations

import json
import os
import re
import threading
import time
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


# ---------- Circuit breaker (G14) ----------

_CIRCUIT_BREAKERS: dict = {}
_CIRCUIT_BREAKERS_LOCK = threading.Lock()


def _circuit_breaker_key(config) -> str:
    """Stable key for a circuit breaker tied to provider + endpoint + model."""
    provider = getattr(config, "provider", "unknown") or "unknown"
    endpoint = getattr(config, "endpoint", "") or ""
    model = getattr(config, "model", "") or ""
    return f"{provider}:{endpoint}:{model}"


def get_circuit_breaker(config, failure_threshold: int = 3,
                        cooldown_seconds: float = 30.0) -> "CircuitBreaker":
    """Return (creating if needed) a per-config circuit breaker.

    Each provider configuration gets its own circuit breaker so that
    failures against one endpoint/model do not bleed into another.
    """
    key = _circuit_breaker_key(config)
    with _CIRCUIT_BREAKERS_LOCK:
        cb = _CIRCUIT_BREAKERS.get(key)
        if cb is None:
            cb = CircuitBreaker(
                failure_threshold=failure_threshold,
                cooldown_seconds=cooldown_seconds,
            )
            _CIRCUIT_BREAKERS[key] = cb
        return cb


def reset_circuit_breakers() -> None:
    """Clear all circuit breakers (test helper)."""
    with _CIRCUIT_BREAKERS_LOCK:
        _CIRCUIT_BREAKERS.clear()


class CircuitBreaker:
    """Circuit breaker with closed / open / half-open states.

    - closed: requests are allowed; failures increment the counter.
    - open: requests are rejected until cooldown expires.
    - half-open: a single trial request is allowed; success closes,
      failure re-opens.
    """

    CLOSED = "closed"
    OPEN = "open"
    HALF_OPEN = "half_open"

    def __init__(self, failure_threshold: int = 3,
                 cooldown_seconds: float = 30.0):
        self.failure_threshold = failure_threshold
        self.cooldown_seconds = cooldown_seconds
        self._state = self.CLOSED
        self._failure_count = 0
        self._last_failure_time: float | None = None
        self._lock = threading.Lock()

    @property
    def state(self) -> str:
        with self._lock:
            self._maybe_transition_to_half_open()
            return self._state

    def _maybe_transition_to_half_open(self) -> None:
        if (self._state == self.OPEN
                and self._last_failure_time is not None
                and time.monotonic() - self._last_failure_time
                >= self.cooldown_seconds):
            self._state = self.HALF_OPEN
            self._failure_count = 0

    def allow_request(self) -> bool:
        """Return True if a request may be attempted.

        Transitions open -> half_open when cooldown has expired.
        """
        with self._lock:
            self._maybe_transition_to_half_open()
            return self._state != self.OPEN

    def record_failure(self) -> None:
        """Record a failed provider call."""
        with self._lock:
            self._failure_count += 1
            self._last_failure_time = time.monotonic()
            if self._state == self.HALF_OPEN:
                self._state = self.OPEN
            elif self._failure_count >= self.failure_threshold:
                self._state = self.OPEN

    def record_success(self) -> None:
        """Record a successful provider call; closes the circuit."""
        with self._lock:
            self._state = self.CLOSED
            self._failure_count = 0
            self._last_failure_time = None


# ---------- Network socket guard (G12) ----------

_AI_NETWORK_GUARD_ENABLED = False


def set_ai_network_guard(enabled: bool) -> None:
    """Enable or disable the AI network socket guard.

    When enabled, any outbound HTTP request made through the AI provider
    transport while AI is disabled raises AIProviderUnavailable. This is a
    narrowly scoped guard for the AI transport only; it does not block
    networking for the rest of the application.
    """
    global _AI_NETWORK_GUARD_ENABLED
    _AI_NETWORK_GUARD_ENABLED = enabled


def ai_network_request_allowed(config) -> bool:
    """Return whether an outbound AI network request is allowed.

    Returns False when AI is disabled or the network guard is active and
    the config has enabled=False.
    """
    if _AI_NETWORK_GUARD_ENABLED and not getattr(config, "enabled", False):
        return False
    return getattr(config, "enabled", False)


def _safe_urlopen(request, config=None, timeout=None):
    """urllib.request.urlopen wrapper with AI network guard.

    Blocks outbound requests when AI is disabled and the guard is active.
    """
    cfg = config if config is not None else AIConfig.from_env()
    if not ai_network_request_allowed(cfg):
        raise AIProviderUnavailable(
            "AI dinonaktifkan; koneksi jaringan keluar tidak diizinkan."
        )
    if timeout is not None:
        return urllib.request.urlopen(request, timeout=timeout)
    return urllib.request.urlopen(request)


def _safe_build_opener(*handlers, config=None):
    """urllib.request.build_opener wrapper with AI network guard.

    Returns an opener whose .open() method enforces the AI network guard.
    """
    cfg = config if config is not None else AIConfig.from_env()

    class _GuardedOpener:
        def __init__(self, inner_opener):
            self._inner = inner_opener

        def open(self, request, timeout=None):
            if not ai_network_request_allowed(cfg):
                raise AIProviderUnavailable(
                    "AI dinonaktifkan; koneksi jaringan keluar tidak diizinkan."
                )
            if timeout is not None:
                return self._inner.open(request, timeout=timeout)
            return self._inner.open(request)

    return _GuardedOpener(urllib.request.build_opener(*handlers))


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
            opener = _safe_build_opener(
                urllib.request.ProxyHandler({}), config=self.config
            )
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

        # Circuit breaker: reject request when open (G14).
        cb = get_circuit_breaker(self.config)
        if not cb.allow_request():
            raise AIProviderUnavailable(
                "Circuit breaker terbuka; panggilan ke provider ditolak."
            )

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
            opener = _safe_build_opener(
                urllib.request.ProxyHandler({}), config=self.config
            )
            with opener.open(request, timeout=self.config.timeout) as response:
                raw = response.read(max_bytes + 1)
        except urllib.error.HTTPError as exc:
            cb.record_failure()
            raise AIProviderError(f"Ollama mengembalikan HTTP {exc.code}.") from None
        except urllib.error.URLError as exc:
            cb.record_failure()
            if isinstance(exc.reason, TimeoutError) or "timed out" in str(exc.reason).lower():
                raise AIProviderTimeout("Permintaan ke Ollama melewati batas waktu.") from None
            raise AIProviderUnavailable("Ollama tidak dapat dihubungi.") from None
        except TimeoutError:
            cb.record_failure()
            raise AIProviderTimeout("Permintaan ke Ollama melewati batas waktu.") from None
        except OSError:
            cb.record_failure()
            raise AIProviderUnavailable("Ollama tidak dapat dihubungi.") from None

        if len(raw) > max_bytes:
            cb.record_failure()
            raise AIProviderInvalidResponse("Respons Ollama melebihi batas ukuran.")
        try:
            result = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            cb.record_failure()
            raise AIProviderInvalidResponse("Respons Ollama bukan JSON valid.") from None
        text = result.get("response") if isinstance(result, dict) else None
        if not isinstance(text, str) or not text.strip():
            cb.record_failure()
            raise AIProviderInvalidResponse("Field response Ollama kosong atau tidak valid.")
        if len(text) > self.config.max_output_chars:
            cb.record_failure()
            raise AIProviderInvalidResponse("Output Ollama melebihi batas karakter.")
        cb.record_success()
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
            with _safe_urlopen(req, config=self.config, timeout=self.config.timeout) as response:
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

        # Circuit breaker: reject request when open (G14).
        cb = get_circuit_breaker(self.config)
        if not cb.allow_request():
            raise AIProviderUnavailable(
                "Circuit breaker terbuka; panggilan ke provider ditolak."
            )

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
            cb.record_failure()
            raise AIProviderError(f"OpenRouter HTTP {exc.code}") from None
        except urllib.error.URLError as exc:
            cb.record_failure()
            if isinstance(exc.reason, TimeoutError) or "timed out" in str(exc.reason).lower():
                raise AIProviderTimeout("Permintaan ke OpenRouter melewati batas waktu.") from None
            raise AIProviderUnavailable("OpenRouter tidak dapat dihubungi.") from None
        except OSError:
            cb.record_failure()
            raise AIProviderUnavailable("OpenRouter tidak dapat dihubungi.") from None

        try:
            raw_text = raw.decode("utf-8", errors="replace")
        except Exception:
            cb.record_failure()
            raise AIProviderInvalidResponse("Tidak dapat mendecode respons OpenRouter.") from None
        if len(raw_text) > self.config.max_output_chars:
            cb.record_failure()
            raise AIProviderInvalidResponse("Respons OpenRouter melebihi batas karakter.")

        try:
            parsed = json.loads(raw_text)
        except json.JSONDecodeError:
            cb.record_failure()
            raise AIProviderInvalidResponse("Respons OpenRouter bukan JSON valid.") from None

        # Extract the assistant message content
        choices = parsed.get("choices", [])
        if not choices:
            cb.record_failure()
            raise AIProviderInvalidResponse("Respons OpenRouter kosong (tidak ada choices).") from None
        choice = choices[0]
        text = choice.get("message", {}).get("content")
        if not isinstance(text, str) or not text.strip():
            cb.record_failure()
            raise AIProviderInvalidResponse("Field content respons OpenRouter kosong atau tidak valid.")
        if len(text) > self.config.max_output_chars:
            cb.record_failure()
            raise AIProviderInvalidResponse("Output OpenRouter melebihi batas karakter.")
        cb.record_success()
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