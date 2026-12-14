"""Read-only Test Execution Engine (Checkpoint U3).

Executes TestCase (core/test_case_model.py) using Playwright.
Reuse PlaywrightRequestGuard and RequestSafetyController.
No AI, no browser state-changing actions.
"""

from __future__ import annotations

import json
import os
import sys
import tempfile
import time
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional
from urllib.parse import urlsplit

from playwright.sync_api import (
    Error as PlaywrightError,
    TimeoutError as PlaywrightTimeoutError,
    sync_playwright,
)

from core import project_manager
from core.test_case_model import (
    TestCase, TestStep, AutomationStatus, TestStepAction,
)
from core.result_status import ResultStatus
from core.request_safety import RequestSafetyController, RequestSafetyStop
from core.playwright_request_guard import PlaywrightRequestGuard
from core.evidence_manager import register_evidence
from core.screenshot_evidence import screenshot_metadata
from core.path_safety import resolve_project_path
from core.data_paths import APP_ROOT
from core.security import sanitize_text, sanitize_url
from core.authorization_manager import validate_authorization
from core.progress_tracking import emit_progress


@dataclass(frozen=True)
class TestStepResult:
    step_number: int
    action: str
    status: str
    message: str


@dataclass(frozen=True)
class TestExecutionResult:
    execution_id: str
    test_case_id: str
    project_id: str
    status: str
    started_at: str
    finished_at: str
    actual_result: str
    error_summary: str
    evidence_ids: tuple = ()
    executed_steps: tuple = ()
    skipped_steps: tuple = ()


_READ_ONLY_ACTIONS = {
    TestStepAction.NAVIGATE.value,
    TestStepAction.ASSERT_VISIBLE.value,
    TestStepAction.ASSERT_TEXT.value,
    TestStepAction.SCREENSHOT.value,
    TestStepAction.WAIT.value,
    TestStepAction.INSPECT.value,
}

_STATE_CHANGING_ACTIONS = {
    TestStepAction.CLICK.value,
    TestStepAction.FILL.value,
    TestStepAction.CUSTOM.value,
}


def _is_windows():
    return sys.platform == "win32"


def _project_identity_reason(project_id, project_dir):
    """Verify that this execution targets the project it claims to target.

    Returns None when the identity is verifiable and consistent, otherwise a
    stable reason code. The check is fail-closed: an identity that cannot be
    read or resolved is treated as a mismatch, so execution never continues
    on an unverified project identity.
    """
    if not isinstance(project_id, str) or not project_id.strip():
        return "project_identity_missing"
    try:
        project_manager.validate_project_id(project_id)
    except ValueError:
        return "project_identity_invalid"

    # The caller resolves the active project to a directory; that directory's
    # configuration is what identifies the project on disk.
    try:
        config_path = Path(project_dir) / "project_config.json"
        with config_path.open("r", encoding="utf-8") as file:
            config = json.load(file)
    except (OSError, TypeError, ValueError):
        return "project_identity_unavailable"
    if not isinstance(config, dict) or config.get("project_id") != project_id:
        return "project_identity_mismatch"

    # Evidence and reports are written under project_dir, so it must be the
    # canonical directory of this project in the active DataRoot.
    try:
        canonical = project_manager.get_project_directory(
            project_id, require_exists=False
        )
        supplied = Path(project_dir).resolve()
    except (OSError, TypeError, ValueError):
        return "project_identity_unavailable"
    if os.path.normcase(str(supplied)) != os.path.normcase(str(canonical)):
        return "project_directory_mismatch"
    return None


def execute_test_case(
    test_case,
    base_url,
    project_dir,
    timeout_ms=30000,
    max_steps=100,
    controller=None,
    progress=None,
    profile_dir=None,
    headless=True,
):
    """Execute a single TestCase in read-only mode.

    Returns TestExecutionResult. Does not raise on step failure.
    """
    if not isinstance(test_case, TestCase):
        raise TypeError("test_case harus bertipe TestCase.")
    raw_project_id = getattr(test_case, "project_id", None)
    reported_project_id = (
        raw_project_id
        if isinstance(raw_project_id, str) and raw_project_id
        else "UNKNOWN"
    )
    if test_case.automation_status != AutomationStatus.EXECUTABLE:
        now = datetime.now(timezone.utc).isoformat()
        return TestExecutionResult(
            execution_id=_new_execution_id(reported_project_id),
            test_case_id=test_case.test_case_id,
            project_id=reported_project_id,
            status="skipped",
            started_at=now,
            finished_at=now,
            actual_result="Test case tidak dieksekusi: automation_status bukan executable.",
            error_summary="",
            evidence_ids=(),
            executed_steps=(),
            skipped_steps=tuple(s.step_number for s in test_case.steps),
        )

    if isinstance(timeout_ms, bool) or not isinstance(timeout_ms, int) or timeout_ms < 1000:
        raise ValueError("timeout_ms minimal 1000 milidetik.")
    if isinstance(max_steps, bool) or not isinstance(max_steps, int) or max_steps < 1:
        raise ValueError("max_steps harus bilangan bulat positif.")

    project_id = raw_project_id

    # Project identity gate (P5-2.4): the project identity must be verifiable
    # and must match the project directory used for evidence and reports.
    # FAIL CLOSED: a missing, invalid, unreadable, or mismatched identity
    # blocks execution before the authorization check and before any browser
    # work. A missing project_id blocks instead of raising AttributeError.
    identity_reason = _project_identity_reason(project_id, project_dir)
    if identity_reason is not None:
        now = datetime.now(timezone.utc).isoformat()
        return TestExecutionResult(
            execution_id=_new_execution_id(reported_project_id),
            test_case_id=test_case.test_case_id,
            project_id=reported_project_id,
            status="blocked",
            started_at=now,
            finished_at=now,
            actual_result="Security gate: identitas proyek tidak dapat diverifikasi.",
            error_summary=f"Project identity check failed: {identity_reason}",
            evidence_ids=(),
            executed_steps=(),
            skipped_steps=tuple(s.step_number for s in test_case.steps),
        )

    controller = controller or RequestSafetyController(
        max_requests_per_minute=10,
        stop_after_consecutive_403=3,
    )
    guard = PlaywrightRequestGuard(controller, base_url)

    # Authorization security gate (P5-2): validate authorization before browser launch.
    # FAIL CLOSED: if authorization is missing, invalid, expired, revoked, or inconsistent,
    # execution must be rejected and browser must not be launched.
    # An authorization check that cannot be completed (broken file, missing
    # project folder, unexpected error) also blocks: only the exception type
    # is recorded so the reason stays visible without leaking paths or data.
    try:
        auth_allowed, auth_reason = validate_authorization(
            project_id=project_id,
            target_url=base_url,
            required_scope=["frontend", "read_only"],
        )
    except Exception as exc:
        auth_allowed, auth_reason = (
            False,
            f"authorization_check_failed:{type(exc).__name__}",
        )
    if not auth_allowed:
        now = datetime.now(timezone.utc).isoformat()
        return TestExecutionResult(
            execution_id=_new_execution_id(project_id),
            test_case_id=test_case.test_case_id,
            project_id=project_id,
            status="blocked",
            started_at=now,
            finished_at=now,
            actual_result="Security gate: authorization invalid or missing.",
            error_summary=f"Authorization validation failed: {auth_reason}",
            evidence_ids=(),
            executed_steps=(),
            skipped_steps=tuple(s.step_number for s in test_case.steps),
        )

    if not guard.is_allowed_url(base_url):
        now = datetime.now(timezone.utc).isoformat()
        return TestExecutionResult(
            execution_id=_new_execution_id(project_id),
            test_case_id=test_case.test_case_id,
            project_id=project_id,
            status="blocked",
            started_at=now,
            finished_at=now,
            actual_result="Base URL tidak diizinkan.",
            error_summary="Origin restriction.",
            evidence_ids=(),
            executed_steps=(),
            skipped_steps=tuple(s.step_number for s in test_case.steps),
        )

    started_at = datetime.now(timezone.utc).isoformat()
    execution_id = _new_execution_id(project_id)

    evidence_dir = Path(project_dir) / "evidence" / "screenshots"
    try:
        evidence_dir.mkdir(parents=True, exist_ok=True)
    except OSError:
        evidence_dir = None

    executed_steps = []
    skipped_steps = []
    evidence_ids = []
    overall_status = "passed"
    error_summary = ""
    stopped = False

    # Pre-skip state-changing steps
    safe_steps = []
    for step in test_case.steps[:max_steps]:
        if step.action.value in _STATE_CHANGING_ACTIONS:
            skipped_steps.append(step.step_number)
            continue
        if step.action.value not in _READ_ONLY_ACTIONS:
            skipped_steps.append(step.step_number)
            continue
        safe_steps.append(step)

    with sync_playwright() as playwright:
        context = None
        browser = None
        persistent = profile_dir is not None
        try:
            if persistent:
                profile_path = Path(profile_dir)
                profile_path.mkdir(parents=True, exist_ok=True)
                try:
                    profile_path.resolve().relative_to(APP_ROOT.resolve())
                    raise ValueError("Browser profile tidak boleh berada di repository.")
                except ValueError as exc:
                    if "tidak boleh berada" in str(exc):
                        raise
                context = playwright.chromium.launch_persistent_context(
                    user_data_dir=str(profile_path),
                    headless=bool(headless),
                    service_workers="block",
                    viewport={"width": 1365, "height": 768},
                )
            else:
                browser = playwright.chromium.launch(headless=True)
                context = browser.new_context(
                    service_workers="block",
                    viewport={"width": 1365, "height": 768},
                )

            # Install the request guard before any page is used, mirroring
            # the discovery flow; installing after page creation breaks navigation.
            guard.install(context)
            page = context.pages[0] if (persistent and context.pages) else context.new_page()

            # Observe image responses for the whole execution so an inspect
            # step can tell a dropped request apart from a broken image.
            image_monitor = _ImageResponseMonitor()
            image_monitor.attach(page)

            try:
                for step in safe_steps:
                    if stopped or controller.is_stopped:
                        skipped_steps.append(step.step_number)
                        continue
                    step_result = _execute_step(
                        step, page, guard, controller, base_url,
                        timeout_ms, evidence_dir, project_id, evidence_ids,
                        test_case.test_case_id, execution_id,
                        image_monitor=image_monitor,
                    )
                    executed_steps.append(step_result)
                    if step_result.status == "blocked":
                        overall_status = "blocked"
                        stopped = True
                        error_summary = step_result.message
                    elif step_result.status == "failed":
                        if overall_status not in ("blocked",):
                            overall_status = "failed"
                        if not error_summary:
                            error_summary = step_result.message
                    elif step_result.status == "needs_review":
                        if overall_status == "passed":
                            overall_status = "needs_review"
                        if not error_summary:
                            error_summary = step_result.message
            finally:
                guard.begin_shutdown()
                try:
                    if context is not None:
                        context.close()
                except Exception:
                    pass
                if browser is not None:
                    try:
                        browser.close()
                    except Exception:
                        pass
        except Exception:
            raise

    if not executed_steps and skipped_steps:
        overall_status = "skipped"
    elif not executed_steps:
        # A test case without any executable step must never report success.
        overall_status = "needs_review"
        error_summary = "Test case tidak memiliki langkah yang dapat dieksekusi."
    finished_at = datetime.now(timezone.utc).isoformat()
    actual_result = _summarize(test_case, executed_steps, skipped_steps, overall_status)

    return TestExecutionResult(
        execution_id=execution_id,
        test_case_id=test_case.test_case_id,
        project_id=project_id,
        status=overall_status,
        started_at=started_at,
        finished_at=finished_at,
        actual_result=actual_result,
        error_summary=error_summary,
        evidence_ids=tuple(evidence_ids),
        executed_steps=tuple(executed_steps),
        skipped_steps=tuple(skipped_steps),
    )


def _new_execution_id(project_id):
    ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    return f"EX-{project_id}-{ts}-{uuid.uuid4().hex[:6]}"


def _execute_step(step, page, guard, controller, base_url, timeout_ms, evidence_dir, project_id, evidence_ids, test_case_id="", execution_id="", image_monitor=None):

    action = step.action.value
    target = step.target or ""
    expected = step.expected or ""
    value = step.value or ""

    if action == TestStepAction.NAVIGATE.value:
        if image_monitor is not None:
            # Reset before navigation so image outcomes are never attributed
            # to a previous page load in the same execution.
            image_monitor.reset()
        url = target if target.startswith("http") else None
        if url is None:
            # treat target as path relative to base_url
            if target.startswith("/"):
                url = base_url.rstrip("/") + target
            else:
                url = base_url
        if not guard.is_allowed_url(url):
            return TestStepResult(step.step_number, action, "blocked", "URL tidak diizinkan (origin restriction).")
        try:
            controller.acquire()
            response = page.goto(url, wait_until="domcontentloaded", timeout=timeout_ms)
            if response is None:
                return TestStepResult(step.step_number, action, "needs_review", "Tidak ada respons HTTP.")
            http_status = response.status
            try:
                controller.record_response(http_status)
            except RequestSafetyStop as exc:
                return TestStepResult(step.step_number, action, "blocked", str(exc))
            if 200 <= http_status < 300:
                return TestStepResult(step.step_number, action, "passed", f"HTTP {http_status}.")
            if http_status in (401, 403, 429):
                return TestStepResult(step.step_number, action, "blocked", f"Akses dibatasi (HTTP {http_status}).")
            if http_status >= 400:
                return TestStepResult(step.step_number, action, "failed", f"HTTP {http_status}.")
            return TestStepResult(step.step_number, action, "needs_review", f"HTTP {http_status}.")
        except PlaywrightTimeoutError:
            if controller.is_stopped:
                return TestStepResult(step.step_number, action, "blocked", controller.stop_reason or "Dihentikan oleh keamanan.")
            return TestStepResult(step.step_number, action, "needs_review", "Timeout navigasi.")
        except PlaywrightError as exc:
            if controller.is_stopped:
                return TestStepResult(step.step_number, action, "blocked", controller.stop_reason or "Dihentikan oleh keamanan.")
            return TestStepResult(step.step_number, action, "failed", f"Navigasi gagal ({type(exc).__name__}).")
        except RequestSafetyStop as exc:
            return TestStepResult(step.step_number, action, "blocked", str(exc))

    if action == TestStepAction.ASSERT_VISIBLE.value:
        try:
            visible = page.locator(target).is_visible(timeout=timeout_ms)
        except PlaywrightError:
            visible = False
        if visible:
            return TestStepResult(step.step_number, action, "passed", f"Elemen '{target}' terlihat.")
        return TestStepResult(step.step_number, action, "failed", f"Elemen '{target}' tidak terlihat.")

    if action == TestStepAction.ASSERT_TEXT.value:
        try:
            text = page.locator(target).inner_text(timeout=timeout_ms)
        except PlaywrightError:
            return TestStepResult(step.step_number, action, "failed", f"Tidak dapat membaca teks dari '{target}'.")
        if expected and expected in (text or ""):
            return TestStepResult(step.step_number, action, "passed", "Teks ditemukan.")
        if expected:
            return TestStepResult(step.step_number, action, "failed", f"Teks '{expected}' tidak ditemukan.")
        return TestStepResult(step.step_number, action, "passed", f"Teks: {sanitize_text(text or '')[:200]}")

    if action == TestStepAction.SCREENSHOT.value:
        if evidence_dir is None:
            return TestStepResult(step.step_number, action, "failed", "Direktori evidence tidak tersedia.")
        ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S_%f")
        screenshot_path = evidence_dir / f"exec_{ts}_{step.step_number:02d}.png"
        try:
            page.screenshot(path=str(screenshot_path), full_page=True, timeout=10000)
        except PlaywrightError:
            return TestStepResult(step.step_number, action, "failed", "Screenshot gagal.")
        if not screenshot_path.is_file():
            return TestStepResult(step.step_number, action, "failed", "File screenshot tidak dibuat.")
        # register evidence (non-fatal)
        try:
            from core.evidence_manager import register_evidence
            rec = register_evidence(
                project_id=project_id,
                file_path=screenshot_path,
                evidence_type="screenshot",
                source="test_execution_engine",
                page_url=page.url,
                title=f"Execution screenshot step {step.step_number}",
                metadata=screenshot_metadata(
                    {
                        "test_case_id": test_case_id,
                        "execution_id": execution_id,
                        "test_step": step.step_number,
                    },
                    page,
                ),
            )
            evidence_ids.append(rec["evidence_id"])
            return TestStepResult(step.step_number, action, "passed", "Screenshot terdaftar.")
        except Exception:
            return TestStepResult(step.step_number, action, "needs_review", "Screenshot dibuat tetapi registrasi evidence gagal.")

    if action == TestStepAction.WAIT.value:
        try:
            ms = int(value) if value else 1000
        except ValueError:
            ms = 1000
        ms = max(0, min(ms, 10000))
        try:
            page.wait_for_timeout(ms)
        except PlaywrightError:
            pass
        return TestStepResult(step.step_number, action, "passed", f"Menunggu {ms} ms.")

    if action == TestStepAction.INSPECT.value:
        return _execute_inspect(step, page, timeout_ms, image_monitor)

    # Unsupported / state-changing
    return TestStepResult(step.step_number, action, "skipped", "Aksi tidak didukung dalam mode read-only.")


_INSPECT_TITLE_TARGETS = frozenset({"document.title", "title"})
_INSPECT_IMAGE_TARGETS = frozenset({"img", "img[src]"})
_INSPECT_LINK_TARGETS = frozenset({"a[href]"})

_IMAGE_STATE_JS = """elements => elements.map(image => ({
    src: image.currentSrc || image.src || '',
    has_srcset: !!image.srcset,
    complete: !!image.complete,
    width: image.naturalWidth || 0,
    height: image.naturalHeight || 0,
}))"""

_ANCHOR_STATE_JS = """elements => elements.map(anchor => {
    const raw = (anchor.getAttribute('href') || '').trim();
    let kind = 'link';
    if (!raw) {
        kind = 'empty';
    } else if (raw === '#') {
        kind = 'top';
    } else if (raw.startsWith('#')) {
        let id = raw.slice(1);
        try {
            id = decodeURIComponent(id);
        } catch (error) {
            id = raw.slice(1);
        }
        const present = !!document.getElementById(id)
            || document.getElementsByName(id).length > 0;
        kind = present ? 'hash_ok' : 'hash_missing';
    }
    return {href: raw, kind: kind};
})"""


def _normalize_resource_url(url):
    """Return a comparison key for a resource URL.

    Fragments and default ports are ignored so an ``<img>`` URL reported by the
    DOM matches the URL reported by the page response event.
    """
    if not isinstance(url, str) or not url:
        return ""
    try:
        parts = urlsplit(url)
        port = parts.port
    except ValueError:
        return url
    if not parts.scheme or not parts.netloc:
        return url
    scheme = parts.scheme.lower()
    host = (parts.hostname or "").lower()
    if (
        port is None
        or (scheme == "http" and port == 80)
        or (scheme == "https" and port == 443)
    ):
        netloc = host
    else:
        netloc = f"{host}:{port}"
    path = parts.path or "/"
    query = f"?{parts.query}" if parts.query else ""
    return f"{scheme}://{netloc}{path}{query}"


class _ImageResponseMonitor:
    """Collect image HTTP statuses and transport failures for one execution.

    The engine attaches the ``response`` and ``requestfailed`` listeners before
    the first navigation and resets them before every navigation, so an image
    outcome can never be attributed to a previous page load. Only ``image``
    resources are tracked; documents, scripts, styles and other resources are
    ignored so they cannot be mistaken for an ``<img>`` result. The listeners
    live on a page that is closed at the end of the execution, so no state
    leaks into the next test case or test run.
    """

    def __init__(self):
        self._statuses = {}
        self._failed = set()
        self._attached = False

    def attach(self, page):
        if self._attached:
            return
        page.on("response", self._on_response)
        page.on("requestfailed", self._on_request_failed)
        self._attached = True

    def reset(self):
        self._statuses.clear()
        self._failed.clear()

    def status_for(self, url):
        """Return the observed HTTP status for an image URL, or None."""
        return self._statuses.get(_normalize_resource_url(url))

    def failed_without_response(self, url):
        """True when the image request failed before any HTTP response."""
        key = _normalize_resource_url(url)
        return key in self._failed and key not in self._statuses

    @staticmethod
    def _resource_type(request):
        try:
            return getattr(request, "resource_type", None)
        except Exception:
            return None

    def _on_response(self, response):
        try:
            if self._resource_type(response.request) != "image":
                return
            self._statuses[_normalize_resource_url(response.url)] = int(response.status)
        except Exception:
            return

    def _on_request_failed(self, request):
        try:
            if self._resource_type(request) != "image":
                return
            self._failed.add(_normalize_resource_url(request.url))
        except Exception:
            return


def _execute_inspect(step, page, timeout_ms, image_monitor=None):
    """Read-only DOM inspection driven by the step target.

    The inspection never issues a network request: it only reads state that the
    already-executed navigation produced.
    """
    action = TestStepAction.INSPECT.value
    number = step.step_number
    target = (step.target or "").strip()
    if not target:
        return TestStepResult(number, action, "needs_review", "Target inspeksi kosong.")
    try:
        current_url = page.url or ""
    except PlaywrightError:
        current_url = ""
    if not current_url or current_url == "about:blank":
        return TestStepResult(
            number, action, "needs_review",
            "Halaman belum dinavigasi; langkah inspect tidak dapat dinilai.",
        )

    normalized = target.lower()
    if normalized in _INSPECT_TITLE_TARGETS:
        return _inspect_title(number, page)
    if normalized in _INSPECT_IMAGE_TARGETS:
        return _inspect_images(number, page, timeout_ms, image_monitor)
    if normalized in _INSPECT_LINK_TARGETS:
        return _inspect_anchors(number, page)
    return _inspect_selectors(number, page, target)


def _inspect_title(number, page):
    action = TestStepAction.INSPECT.value
    try:
        title = page.title()
    except PlaywrightError:
        return TestStepResult(number, action, "needs_review", "Judul halaman tidak dapat dibaca.")
    text = sanitize_text((title or "").strip())
    if text:
        return TestStepResult(
            number, action, "passed", f"Judul halaman tersedia: {text[:120]}"
        )
    return TestStepResult(number, action, "failed", "Judul halaman kosong.")


def _inspect_images(number, page, timeout_ms, image_monitor=None):
    action = TestStepAction.INSPECT.value
    load_timed_out = False
    try:
        page.wait_for_load_state("load", timeout=min(int(timeout_ms), 5000))
    except PlaywrightError:
        load_timed_out = True
    try:
        images = page.locator("img").evaluate_all(_IMAGE_STATE_JS)
    except PlaywrightError:
        return TestStepResult(number, action, "needs_review", "Status gambar tidak dapat dibaca.")

    total = len(images)
    if total == 0:
        return TestStepResult(number, action, "needs_review", "Tidak ada elemen <img> pada halaman.")
    # An <img> without a declared source is a placeholder, not a broken or
    # unverified image. The frontend scanner already ignores those elements.
    images = [
        image
        for image in images
        if (image.get("src") or "").strip() or image.get("has_srcset")
    ]
    without_src = total - len(images)
    if not images:
        return TestStepResult(
            number, action, "needs_review",
            f"Tidak ada elemen <img> dengan sumber (src) pada halaman; "
            f"{without_src} elemen tanpa sumber.",
        )
    total = len(images)
    counts = {"ok": 0, "broken": 0, "unverified": 0, "pending": 0}
    transport_failures = 0
    for image in images:
        url = image.get("src") or ""
        width = int(image.get("width") or 0)
        complete = bool(image.get("complete"))
        http_status = image_monitor.status_for(url) if image_monitor is not None else None

        if http_status is not None and http_status >= 400:
            # An HTTP error is direct evidence that the image did not load.
            counts["broken"] += 1
        elif complete and width > 0:
            # A decoded image is positive evidence, even when no response was
            # observed (for example a memory-cache hit).
            counts["ok"] += 1
        elif not complete:
            counts["pending"] += 1
        elif http_status is not None and 200 <= http_status < 300:
            # HTTP success but the browser could not decode the payload.
            counts["broken"] += 1
        else:
            # complete, zero natural width and no usable HTTP response: a
            # dropped or aborted request is not evidence of a broken image.
            counts["unverified"] += 1
            if (
                http_status is None
                and image_monitor is not None
                and image_monitor.failed_without_response(url)
            ):
                transport_failures += 1

    summary = (
        f"images={total} ok={counts['ok']} broken={counts['broken']} "
        f"unverified={counts['unverified']} pending={counts['pending']}"
        + (f" without_src={without_src}" if without_src else "")
        + "."
    )
    if counts["broken"]:
        return TestStepResult(number, action, "failed", f"Gambar rusak terdeteksi. {summary}")
    if counts["unverified"]:
        note = " Waktu tunggu load habis." if load_timed_out else ""
        detail = (
            f" {transport_failures} request gambar gagal tanpa respons HTTP."
            if transport_failures
            else ""
        )
        return TestStepResult(
            number, action, "needs_review",
            f"Sebagian gambar tidak dapat diverifikasi tanpa respons HTTP.{note}{detail} {summary}",
        )
    if counts["pending"] or load_timed_out:
        note = " Waktu tunggu load habis." if load_timed_out else ""
        return TestStepResult(
            number, action, "needs_review",
            f"Gambar belum termuat penuh.{note} {summary}",
        )
    return TestStepResult(number, action, "passed", f"Semua gambar termuat. {summary}")


def _classify_anchor_href(raw, page_url):
    """Classify an anchor href without issuing any request."""
    href = (raw or "").strip()
    if not href:
        return "empty"
    try:
        parts = urlsplit(href)
        page_host = urlsplit(page_url or "").netloc.lower()
    except ValueError:
        return "special"
    if parts.scheme:
        if parts.scheme.lower() in ("http", "https"):
            target_host = parts.netloc.lower()
            if target_host and page_host and target_host != page_host:
                return "external"
            return "internal"
        return "special"
    if parts.netloc:
        target_host = parts.netloc.lower()
        if page_host and target_host != page_host:
            return "external"
        return "internal"
    return "internal"


def _inspect_anchors(number, page):
    action = TestStepAction.INSPECT.value
    try:
        anchors = page.locator("a[href]").evaluate_all(_ANCHOR_STATE_JS)
        page_url = page.url or ""
    except PlaywrightError:
        return TestStepResult(number, action, "needs_review", "Status tautan tidak dapat dibaca.")

    total = len(anchors)
    if total == 0:
        return TestStepResult(number, action, "needs_review", "Tidak ada tautan a[href] pada halaman.")

    counts = {
        "hash_ok": 0, "top": 0, "hash_missing": 0,
        "empty": 0, "internal": 0, "external": 0, "special": 0,
    }
    for anchor in anchors:
        kind = anchor.get("kind") or "link"
        if kind == "link":
            kind = _classify_anchor_href(anchor.get("href"), page_url)
        counts[kind] = counts.get(kind, 0) + 1

    summary = (
        f"anchors={total} ok={counts['hash_ok'] + counts['top']} "
        f"missing={counts['hash_missing']} internal={counts['internal']} "
        f"external={counts['external']} special={counts['special']} "
        f"empty={counts['empty']}."
    )
    if counts["hash_missing"]:
        return TestStepResult(number, action, "failed", f"Anchor tanpa target. {summary}")
    if counts["internal"] or counts["external"] or counts["special"] or counts["empty"]:
        return TestStepResult(
            number, action, "needs_review",
            f"Sebagian tautan tidak diverifikasi tanpa request tambahan. {summary}",
        )
    return TestStepResult(
        number, action, "passed",
        f"Seluruh anchor memiliki target pada halaman. {summary}",
    )


def _inspect_selectors(number, page, target):
    action = TestStepAction.INSPECT.value
    selectors = [item.strip() for item in target.split(",") if item.strip()]
    if not selectors:
        return TestStepResult(number, action, "needs_review", "Selector inspeksi kosong.")

    missing = []
    found = []
    for selector in selectors:
        try:
            count = page.locator(selector).count()
        except PlaywrightError:
            return TestStepResult(
                number, action, "needs_review",
                f"Selector tidak valid: '{sanitize_text(selector)[:80]}'.",
            )
        if count <= 0:
            missing.append(selector)
        else:
            found.append(f"{selector}={count}")
    if missing:
        detail = ", ".join(found) if found else "-"
        return TestStepResult(
            number, action, "failed",
            "Komponen tidak ditemukan: " + ", ".join(missing) + f". Ditemukan: {detail}.",
        )
    return TestStepResult(
        number, action, "passed", "Komponen ditemukan: " + ", ".join(found) + "."
    )


def _summarize(test_case, executed_steps, skipped_steps, overall_status):
    passed = sum(1 for s in executed_steps if s.status == "passed")
    failed = sum(1 for s in executed_steps if s.status == "failed")
    blocked = sum(1 for s in executed_steps if s.status == "blocked")
    needs = sum(1 for s in executed_steps if s.status == "needs_review")
    return (
        f"Test case '{test_case.title}' selesai: "
        f"passed={passed}, failed={failed}, blocked={blocked}, "
        f"needs_review={needs}, skipped_steps={len(skipped_steps)}."
    )


def open_manual_browser_session(
    project_id,
    profile_dir,
    start_url,
    on_ready=None,
    timeout_ms=30000,
):
    """Open a headed persistent browser context for authorized manual login.

    Authorization is validated before navigation. The profile is stored in the
    supplied directory (caller must place it in the project's DataRoot folder).
    No secret is logged or returned.
    """
    from core.authorization_manager import validate_authorization

    allowed, reason = validate_authorization(
        project_id, start_url, required_scope=["frontend", "read_only"]
    )
    if not allowed:
        raise PermissionError(
            "Sesi browser manual diblokir: "
            + sanitize_text(str(reason or "authorization_invalid"))
        )

    profile_path = Path(profile_dir).resolve()

    # Validate that profile is not inside the application repository
    try:
        profile_path.resolve().relative_to(APP_ROOT.resolve())
    except ValueError:
        raise ValueError("Browser profile tidak boleh berada di repository.")

    # Create directory only after all validation passes
    profile_path.mkdir(parents=True, exist_ok=True)

    controller = RequestSafetyController(
        max_requests_per_minute=10, stop_after_consecutive_403=3
    )
    guard = PlaywrightRequestGuard(controller, start_url)

    with sync_playwright() as playwright:
        context = playwright.chromium.launch_persistent_context(
            user_data_dir=str(profile_path),
            headless=False,
            service_workers="block",
            viewport={"width": 1365, "height": 768},
        )
        try:
            guard.install(context)
            page = context.pages[0] if context.pages else context.new_page()
            page.goto(start_url, wait_until="domcontentloaded", timeout=timeout_ms)
            if on_ready is not None:
                on_ready()
            else:
                input("Selesai login? Tekan Enter untuk menutup sesi browser...")
        finally:
            guard.begin_shutdown()
            try:
                context.close()
            except Exception:
                pass