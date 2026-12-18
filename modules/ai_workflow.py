"""Deterministic AI-off workflow adapter for stored QA findings (B7-1).

Thin adapter only: it reads an existing Unified QA report, rehydrates the
findings that report already contains, verifies referenced evidence through the
evidence manager, builds deterministic explanations, and persists a validated
sidecar record. It never creates a finding, modifies a source report, or creates
an AI provider. AI-off is a valid mode, not an error.

B7-2 extended with AI-on capability via schema v2. AI-default-off remains
guaranteed: when AI config is absent or disabled, deterministic fallback is
used and no provider is constructed.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import tempfile
from typing import Any, Optional
from uuid import uuid4

from core.ai_provider import AIConfig, create_provider, AIProviderUnavailable
from core.evidence_manager import list_evidence, verify_evidence
from core.findings import Finding
from core.path_safety import resolve_project_path
from core.project_manager import get_project, get_project_directory, validate_project_id
from core.security import sanitize_url
from modules.ai_finding_explainer import AIFindingExplainer, AIFindingExplainerConfig

SCHEMA_VERSION = "ai_finding_analysis/v1"
SCHEMA_VERSION_V2 = "ai_finding_analysis/v2"
ANALYSIS_MODE = "deterministic_ai_off"
ANALYSIS_MODE_AI_ON = "ai_on"
SIDECAR_PREFIX = "ai_finding_analysis_"
MAX_EXPLANATION_CHARS = 500
_REPORT_NAME = re.compile(r"^unified_qa_[A-Za-z0-9_.-]+\.json$")
_SIDECAR_NAME = re.compile(r"^ai_finding_analysis_[A-Za-z0-9_.-]+\.json$")
_SHA256 = re.compile(r"^[0-9a-f]{64}$")
_STATUS_CLAIM = re.compile(r"(?i)\b(?:lulus|gagal|passed|failed|pass|fail|http\s*[1-5]\d{2})\b")
_RECORD_FIELDS = (
    "schema_version", "analysis_id", "client_id", "project_id", "source_report_id",
    "source_report_path", "source_report_sha256", "source_report_inspection_type",
    "source_report_generated_at", "created_at", "ai_enabled", "ai_used",
    "analysis_mode", "requires_human_review", "review_status", "ai", "review",
    "items", "evidence_references", "summary",
)


class AIWorkflowError(ValueError):
    """Deterministic rejection with a stable machine-readable ``code``."""

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code


def _require(condition, code, message):
    if not condition:
        raise AIWorkflowError(code, message)


# -- Data contract -----------------------------------------------------------

@dataclass(frozen=True)
class AIFindingAnalysisRecord:
    """Validated ``ai_finding_analysis/v1/v2`` sidecar contract.

    ``schema``, ``source_report``, and ``generated_at`` are serialization
    aliases kept identical to the canonical fields so the approved design
    contract and this record expose the same values under both names.
    """

    schema_version: str
    analysis_id: str
    client_id: Optional[str]
    project_id: str
    source_report_id: str
    source_report_path: str
    source_report_sha256: str
    source_report_inspection_type: str
    source_report_generated_at: Optional[str]
    created_at: str
    ai_enabled: bool
    ai_used: bool
    analysis_mode: str
    requires_human_review: bool
    review_status: str
    ai: dict
    review: dict
    items: tuple
    evidence_references: tuple
    summary: dict

    def to_dict(self) -> dict:
        data = {name: getattr(self, name) for name in _RECORD_FIELDS}
        data["items"] = [dict(item) for item in self.items]
        data["evidence_references"] = [dict(item) for item in self.evidence_references]
        data.update({
            "schema": self.schema_version,
            "source_report": self.source_report_id,
            "generated_at": self.created_at,
        })
        return data

    @classmethod
    def from_dict(cls, data: Any) -> "AIFindingAnalysisRecord":
        if not isinstance(data, dict):
            raise AIWorkflowError("record_invalid", "Record harus dictionary.")
        for key in _RECORD_FIELDS:
            if key not in data:
                raise AIWorkflowError("record_invalid", f"Field record wajib hilang: {key}.")

        schema_version = data["schema_version"]

        # --- v1: AI-off only (strict validation) ---
        if schema_version == SCHEMA_VERSION:
            _require(data["schema_version"] == SCHEMA_VERSION,
                     "record_schema_mismatch", "schema_version tidak didukung.")
            _require(data["analysis_mode"] == ANALYSIS_MODE,
                     "record_ai_mode_invalid", "analysis_mode bukan AI-off.")
            _require(data["ai_enabled"] is False and data["ai_used"] is False,
                     "record_ai_mode_invalid", "Record B7-1 harus mode AI-off.")
            _require(isinstance(data["ai"], dict) and data["ai"].get("used") is False
                     and data["ai"].get("enabled") is False,
                     "record_ai_mode_invalid", "Blok ai tidak konsisten dengan AI-off.")
            _require(data["requires_human_review"] is True,
                     "record_review_invalid", "requires_human_review harus true.")
            _require(data["review_status"] in ("pending", "reviewed"),
                     "record_review_invalid", "review_status tidak dikenal.")
            _require(_SHA256.match(str(data["source_report_sha256"])),
                     "record_provenance_invalid", "source_report_sha256 tidak valid.")
            _require(isinstance(data["items"], list), "record_invalid", "items harus list.")
            for item in data["items"]:
                if not isinstance(item, dict) or not isinstance(item.get("finding_id"), str):
                    raise AIWorkflowError("record_invalid", "Setiap item wajib memiliki finding_id.")
            if not isinstance(data["evidence_references"], list):
                raise AIWorkflowError("record_invalid", "evidence_references harus list.")
            # Enforce v1 defaults (override any AI-on values)
            values = {name: data[name] for name in _RECORD_FIELDS}
            values.update({
                "ai_enabled": False,
                "ai_used": False,
                "requires_human_review": True,
                "items": tuple(dict(item) for item in data["items"]),
                "evidence_references": tuple(dict(i) for i in data["evidence_references"]),
            })
            return cls(**values)

        # --- v2: AI-on supported ---
        elif schema_version == SCHEMA_VERSION_V2:
            _require(data["analysis_mode"] == ANALYSIS_MODE_AI_ON,
                     "record_ai_mode_invalid", "analysis_mode bukan ai_on.")
            _require(data["ai_enabled"] in (True, False),
                     "record_ai_mode_invalid", "ai_enabled harus boolean.")
            _require(isinstance(data["ai"], dict),
                     "record_ai_mode_invalid", "ai harus berupa dict.")
            # v2 does not enforce ai_enabled/ai_used values; let caller decide
            _require(data["requires_human_review"] is True,
                     "record_review_invalid", "requires_human_review harus true.")
            _require(data["review_status"] in ("pending", "reviewed"),
                     "record_review_invalid", "review_status tidak dikenal.")
            _require(_SHA256.match(str(data["source_report_sha256"])),
                     "record_provenance_invalid", "source_report_sha256 tidak valid.")
            _require(isinstance(data["items"], list), "record_invalid", "items harus list.")
            for item in data["items"]:
                if not isinstance(item, dict) or not isinstance(item.get("finding_id"), str):
                    raise AIWorkflowError("record_invalid", "Setiap item wajib memiliki finding_id.")
            if not isinstance(data["evidence_references"], list):
                raise AIWorkflowError("record_invalid", "evidence_references harus list.")
            # v2: preserve the values as-is (no forced override)
            values = {name: data[name] for name in _RECORD_FIELDS}
            # Ensure required v2 fields exist
            if "provider" not in values["ai"] or "model" not in values["ai"]:
                raise AIWorkflowError("record_invalid", "Field ai.provider dan ai.model wajib ada di v2.")
            return cls(**values)

        else:
            raise AIWorkflowError("record_schema_mismatch", "schema_version tidak didukung.")


# -- Public workflow ---------------------------------------------------------


def analyze_findings_for_report(project_id, report_path, client_id=None,
                                ai_config=None):
    """Build an AI analysis record from a stored Unified QA report.

    Args:
        project_id: project identifier
        report_path: path to the report file
        client_id: optional client identifier for namespace isolation
        ai_config: optional AIIntegrationConfig. If None or ai_enabled=False,
            deterministic AI-off mode is used (B7-1). If ai_enabled=True,
            AI-on mode with provider is used (B7-2).

    Returns:
        AIFindingAnalysisRecord with appropriate schema version and mode.
    """
    project_dir = _existing_project_dir(project_id, client_id)
    report_file = _resolve_reports_file(project_dir, report_path, _REPORT_NAME,
                                        "report_outside_project", "report_not_found")
    raw = _read_bytes(report_file, "report_unreadable")
    payload = _parse_json(raw, "report_unreadable")
    _validate_report(payload, project_id)
    findings = _rehydrate_findings(payload, project_id)
    records = _evidence_index(project_id, client_id)
    states = {
        eid: _evidence_state(project_id, eid, records, client_id)
        for eid in sorted({e for f in findings for e in (f.evidence_ids or ())})
    }

    # Determine mode: AI-on only if explicitly configured
    ai_error = None
    provider_flags = None  # per-item: True bila penjelasan berasal dari provider
    if ai_config is not None and ai_config.ai_enabled:
        # AI-on mode
        explanations, ai_error = _ai_on_explanations(findings, ai_config)
        analysis_mode = ANALYSIS_MODE_AI_ON
        ai_enabled = True
        if ai_error is None:
            # Deteksi partial fallback: AIFindingExplainer menyisipkan teks
            # deterministik untuk temuan yang gagal tanpa menaikkan flag
            # fallback_used-nya, sehingga teks yang identik dengan template
            # deterministik adalah satu-satunya sinyal jujur per-item.
            deterministic = _deterministic_explanations(findings)
            provider_flags = [
                text != template
                for text, template in zip(explanations, deterministic)
            ]
            if not all(provider_flags):
                ai_error = "provider_partial_fallback"
        if provider_flags is None:
            # Provider gagal penuh atau tidak ada temuan: nol penjelasan
            # berasal dari provider.
            provider_flags = [False] * len(findings)
        ai_used = any(provider_flags)
        # Build AI items with per-item provider provenance
        items, summary = _ai_on_items(findings, states, records, explanations,
                                      ai_config, provider_flags=provider_flags)
    else:
        # AI-off mode (B7-1 guaranteed): deterministic fallback, no provider
        explanations = _deterministic_explanations(findings)
        analysis_mode = ANALYSIS_MODE
        ai_enabled = False
        ai_used = False
        items, summary = _build_items(findings, states, records, explanations)

    now = datetime.now(timezone.utc)

    # Determine schema version
    if ai_config is not None and ai_config.ai_enabled:
        schema_version = SCHEMA_VERSION_V2
    else:
        schema_version = SCHEMA_VERSION

    # Build the AI dict
    if ai_enabled and ai_config is not None:
        # "Sukses penuh" hanya bila SEMUA penjelasan berasal dari provider.
        # Fallback parsial tetap dilaporkan: fallback_used=true + error terisi
        # (desain B7-2 baris 80/81), dengan used=true karena provider memang
        # menghasilkan sebagian penjelasan.
        full_success = bool(provider_flags) and all(provider_flags)
        ai_dict = {
            "enabled": True,
            "provider": ai_config.ai_provider,
            "model": ai_config.ai_model,
            "used": ai_used,
            "fallback_used": not full_success,
            "error": None if full_success else (ai_error or "provider_error"),
        }
    else:
        ai_dict = {
            "enabled": False,
            "provider": "none",
            "model": "",
            "used": False,
            "fallback_used": False,
            "error": None,
        }

    # Build review dict
    review_dict = {"reviewer": None, "reviewed_at": None, "note": ""}

    return AIFindingAnalysisRecord(
        schema_version=schema_version,
        analysis_id=f"AIA-{now.strftime('%Y%m%dT%H%M%S%fZ')}-{uuid4().hex[:8]}",
        client_id=client_id,
        project_id=project_id,
        source_report_id=report_file.name,
        source_report_path=report_file.relative_to(project_dir).as_posix(),
        source_report_sha256=hashlib.sha256(raw).hexdigest(),
        source_report_inspection_type=str(payload["inspection_type"]),
        source_report_generated_at=(payload.get("generated_at")
                                    if isinstance(payload.get("generated_at"), str)
                                    else None),
        created_at=now.isoformat(),
        ai_enabled=ai_enabled,
        ai_used=ai_used,
        analysis_mode=analysis_mode,
        requires_human_review=True,
        review_status="pending",
        ai=ai_dict,
        review=review_dict,
        items=tuple(items),
        evidence_references=tuple(
            _evidence_reference(eid, states[eid], records) for eid in sorted(states)
        ),
        summary=summary,
    )


def _ai_on_explanations(findings, ai_config):
    """Generate AI explanations using the provider.

    Returns ``(explanations, ai_error)``. ``ai_error`` is ``None`` only when
    the provider produced the explanations; otherwise it is a short,
    secret-free reason code and the deterministic fallback is used instead
    (B7-2 contract: ``ai.fallback_used`` must be true when fallback ran).
    """
    try:
        if not findings:
            # Nothing to explain: report honestly that the provider was not
            # used instead of claiming an AI run that never happened.
            return [], "no_findings"
        explainer = AIFindingExplainer(AIFindingExplainerConfig(
            enabled=True,
            provider=ai_config.ai_provider,
            model=ai_config.ai_model,
            endpoint=ai_config.ai_endpoint,
        ))
        if not explainer.is_available():
            return _deterministic_explanations(findings), "provider_unavailable"

        result = explainer.explain_findings(findings)
        if result.success and len(result.enhanced_descriptions) == len(findings):
            return list(result.enhanced_descriptions), None
        if getattr(result, "provider_unavailable", None):
            return _deterministic_explanations(findings), "provider_unavailable"
        return _deterministic_explanations(findings), "provider_error"

    except Exception:
        # Any error during AI provider usage falls back to deterministic.
        # Raw exception text is deliberately not copied into the record so
        # that no credential or endpoint detail can leak into the sidecar.
        return _deterministic_explanations(findings), "provider_error"


def _ai_on_items(findings, states, records, explanations, ai_config,
                 provider_flags=None):
    """Build AI-on mode items with provider-generated explanations.

    ``provider_flags`` carries one boolean per item: ``True`` when the
    explanation came from the AI provider, ``False`` when the deterministic
    fallback produced it (partial provider failure). ``None`` keeps the
    historical behaviour where every item is provider-originated.
    """
    items = []
    verified = no_evidence = unverified = failures = 0
    flags = ([True] * len(explanations) if provider_flags is None
             else list(provider_flags))

    for index, (finding, explanation) in enumerate(zip(findings, explanations)):
        origin = "ai" if index < len(flags) and flags[index] else "deterministic"
        ids = tuple(finding.evidence_ids or ())
        item_states = [states[eid] for eid in ids]
        if not ids:
            status, reason = "no_evidence", "no_evidence"
        elif any(not s["present"] for s in item_states):
            status = "missing"
            reason = _reason("evidence_not_registered", ids, item_states, "present")
        elif any(not s["verified"] for s in item_states):
            status = "unverified"
            reason = _reason("evidence_unverified", ids, item_states, "verified")
        else:
            status, reason = "verified", None

        if status == "verified":
            analysis_status, verified = "ai_pending_review", verified + 1
        elif status == "no_evidence":
            analysis_status, no_evidence = "blocked_no_evidence", no_evidence + 1
        else:
            analysis_status, unverified = "blocked_unverified_evidence", unverified + 1

        text = _clip_explanation(explanation)
        url = sanitize_url(finding.url) if finding.url else None
        validation = {
            "url_present": bool(url) and url != "[URL_REDACTED]",
            "length_ok": 10 <= len(text) <= MAX_EXPLANATION_CHARS,
            "evidence_ids_known": bool(ids) and all(s["present"] for s in item_states),
            "claims_no_new_status": _claims_no_new_status(text, finding),
        }
        if not (validation["url_present"] and validation["length_ok"]
                and validation["claims_no_new_status"]):
            failures += 1
        items.append({
            "finding_id": finding.finding_id,
            "evidence_ids": list(ids),
            "evidence_verified": status == "verified",
            "evidence_status": status,
            "analysis_status": analysis_status,
            "url": url,
            "explanation": text,
            "origin": origin,
            "validation": validation,
            "skipped_reason": reason,
        })

    ai_items = sum(1 for item in items if item["origin"] == "ai")
    summary = {
        "total_findings": len(findings),
        "analyzed": len(items),
        "ai_items": ai_items,
        "deterministic_items": len(items) - ai_items,
        "evidence_verified_findings": verified,
        "blocked_no_evidence": no_evidence,
        "blocked_unverified_evidence": unverified,
        "validation_failures": failures,
    }
    return items, summary


def analyze_and_save_findings(project_id, report_path, client_id=None,
                              ai_config=None):
    """Analyze a report and persist the resulting sidecar.

    If ai_config is None or ai_enabled=False: B7-1 AI-off mode.
    If ai_config is provided and ai_enabled=True: B7-2 AI-on mode.
    """
    record = analyze_findings_for_report(project_id, report_path, client_id, ai_config)
    return record, save_analysis_record(record)


def save_analysis_record(record):
    """Persist a validated record as an atomic sidecar inside the project."""
    _require(isinstance(record, AIFindingAnalysisRecord), "record_invalid",
             "Hanya AIFindingAnalysisRecord yang dapat disimpan.")
    payload = record.to_dict()
    # Re-validate - this will dispatch to v1 or v2 based on schema_version
    AIFindingAnalysisRecord.from_dict(payload)  # fail before touching disk
    project_dir = _existing_project_dir(record.project_id, record.client_id)
    _reports_dir(project_dir)
    name = (f"{SIDECAR_PREFIX}"
            f"{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}_"
            f"{uuid4().hex[:8]}.json")
    target = resolve_project_path(project_dir, "reports", name)
    _require(not _is_link_or_junction(target), "sidecar_path_invalid",
             "Sidecar tidak boleh berupa link.")
    _require(not target.exists(), "sidecar_exists", "Sidecar sudah ada.")
    _write_json_atomic(target, payload)
    return target


def load_analysis_record(project_id, sidecar_path, client_id=None):
    """Read back and validate a sidecar; reject cross-namespace records."""
    project_dir = _existing_project_dir(project_id, client_id)
    path = _resolve_reports_file(project_dir, sidecar_path, _SIDECAR_NAME,
                                 "sidecar_outside_project", "sidecar_not_found")
    record = AIFindingAnalysisRecord.from_dict(
        _parse_json(_read_bytes(path, "sidecar_unreadable"), "sidecar_unreadable"))
    _require(record.project_id == project_id and record.client_id == client_id,
             "sidecar_namespace_mismatch", "Sidecar bukan milik namespace ini.")
    return record


# -- Validation and resolution ----------------------------------------------


def _existing_project_dir(project_id, client_id):
    try:
        validate_project_id(project_id)
    except (TypeError, ValueError) as exc:
        raise AIWorkflowError("project_id_invalid", "Project ID tidak valid.") from exc
    try:
        get_project(project_id, client_id=client_id)
        return get_project_directory(project_id, client_id=client_id)
    except (FileNotFoundError, OSError, ValueError) as exc:
        raise AIWorkflowError("project_not_found",
                              "Proyek tidak ditemukan pada namespace ini.") from exc


def _reports_dir(project_dir):
    reports_dir = resolve_project_path(project_dir, "reports")
    _require(not _is_link_or_junction(reports_dir), "reports_dir_invalid",
             "Folder laporan tidak boleh berupa link.")
    _require(reports_dir.is_dir(), "reports_dir_missing",
             "Folder laporan proyek tidak ditemukan.")
    return reports_dir


def _resolve_reports_file(project_dir, value, pattern, outside_code, missing_code):
    reports_dir = _reports_dir(project_dir)
    _require(isinstance(value, (str, os.PathLike)), outside_code,
             "Path file harus berupa teks.")
    raw = str(value).strip()
    _require(raw and "\x00" not in raw, outside_code, "Path file tidak valid.")
    given = Path(raw)

    if given.is_absolute() or given.drive:
        _require(not _is_link_or_junction(given), outside_code,
                 "File tidak boleh berupa symbolic link.")
        try:
            relative = given.resolve().relative_to(reports_dir.resolve())
        except (OSError, ValueError) as exc:
            raise AIWorkflowError(outside_code, "File di luar folder laporan.") from exc
        candidate = reports_dir / relative
    else:
        _require(".." not in given.parts, outside_code,
                 "Path tidak boleh keluar dari folder proyek.")
        relative = (Path("reports") / given.name if len(given.parts) == 1
                    else given)
        try:
            candidate = resolve_project_path(project_dir, relative)
        except (OSError, ValueError) as exc:
            raise AIWorkflowError(outside_code, "File di luar folder laporan.") from exc

    _require(not _is_link_or_junction(candidate), outside_code,
             "File tidak boleh berupa symbolic link.")
    resolved = candidate.resolve()
    _require(resolved.parent == reports_dir.resolve(), outside_code,
             "File harus berada langsung di folder laporan proyek.")
    _require(bool(pattern.fullmatch(resolved.name)), "file_name_invalid",
             "Nama file tidak sesuai kontrak workflow.")
    _require(resolved.is_file(), missing_code, "File tidak ditemukan.")
    return resolved


def _read_bytes(path, code):
    try:
        return path.read_bytes()
    except OSError as exc:
        raise AIWorkflowError(code, "File tidak dapat dibaca.") from exc


def _parse_json(raw, code):
    try:
        return json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise AIWorkflowError(code, "File bukan JSON UTF-8 yang valid.") from exc


def _validate_report(payload, project_id):
    _require(isinstance(payload, dict), "report_invalid_format",
             "Laporan harus berupa objek JSON.")
    version = payload.get("schema_version")
    _require(version is None or (not isinstance(version, bool) and version == 1),
             "report_invalid_format", "schema_version laporan tidak didukung.")
    _require(payload.get("inspection_type") == "unified_qa", "report_wrong_type",
             "Hanya laporan unified_qa yang didukung B7-1.")
    _require(payload.get("project_id") == project_id, "report_project_mismatch",
             "Laporan bukan milik proyek yang diminta.")
    _require(isinstance(payload.get("result"), dict), "report_invalid_format",
             "Field result laporan tidak valid.")
    findings = payload["result"].get("findings")
    _require(findings is None or isinstance(findings, list), "report_invalid_format",
             "Field findings harus berupa list.")


def _rehydrate_findings(payload, project_id):
    findings, seen = [], set()
    for item in payload["result"].get("findings") or []:
        try:
            finding = Finding.from_dict(item)
        except (TypeError, ValueError) as exc:
            raise AIWorkflowError("report_finding_invalid",
                                  "Finding pada laporan tidak valid.") from exc
        _require(finding.project_id == project_id, "report_finding_mismatch",
                 "Finding bukan milik proyek yang diminta.")
        _require(finding.finding_id not in seen, "report_finding_duplicate",
                 "Finding ID duplikat pada laporan.")
        seen.add(finding.finding_id)
        findings.append(finding)
    return findings


def _evidence_index(project_id, client_id):
    try:
        records = list_evidence(project_id, client_id=client_id)
    except (OSError, ValueError) as exc:
        raise AIWorkflowError("evidence_index_unreadable",
                              "Evidence index tidak dapat dibaca.") from exc
    return {
        record["evidence_id"]: record for record in records
        if isinstance(record, dict) and isinstance(record.get("evidence_id"), str)
    }


def _evidence_state(project_id, evidence_id, records, client_id):
    if evidence_id not in records:
        return {"present": False, "verified": False}
    try:
        verified = bool(verify_evidence(project_id, evidence_id, client_id=client_id))
    except (KeyError, OSError, ValueError):
        verified = False
    return {"present": True, "verified": verified}


def _deterministic_explanations(findings):
    # Explicit disabled config: no provider is created even if AI_QA_AI_ENABLED
    # is set in the environment. This is the AI-off guarantee of B7-1.
    result = AIFindingExplainer(AIFindingExplainerConfig(enabled=False)).explain_findings(
        findings)
    explanations = list(result.enhanced_descriptions or [])
    _require(len(explanations) == len(findings), "deterministic_fallback_failed",
             "Fallback deterministik tidak sejajar dengan jumlah finding.")
    return explanations


def _build_items(findings, states, records, explanations):
    items, verified, no_evidence, unverified, failures = [], 0, 0, 0, 0
    for finding, explanation in zip(findings, explanations):
        ids = tuple(finding.evidence_ids or ())
        item_states = [states[eid] for eid in ids]
        if not ids:
            status, reason = "no_evidence", "no_evidence"
        elif any(not s["present"] for s in item_states):
            status = "missing"
            reason = _reason("evidence_not_registered", ids, item_states, "present")
        elif any(not s["verified"] for s in item_states):
            status = "unverified"
            reason = _reason("evidence_unverified", ids, item_states, "verified")
        else:
            status, reason = "verified", None

        if status == "verified":
            analysis_status, verified = "deterministic_pending_review", verified + 1
        elif status == "no_evidence":
            analysis_status, no_evidence = "blocked_no_evidence", no_evidence + 1
        else:
            analysis_status, unverified = "blocked_unverified_evidence", unverified + 1

        text = _clip_explanation(explanation)
        url = sanitize_url(finding.url) if finding.url else None
        validation = {
            "url_present": bool(url) and url != "[URL_REDACTED]",
            "length_ok": 10 <= len(text) <= MAX_EXPLANATION_CHARS,
            "evidence_ids_known": bool(ids) and all(s["present"] for s in item_states),
            "claims_no_new_status": _claims_no_new_status(text, finding),
        }
        if not (validation["url_present"] and validation["length_ok"]
                and validation["claims_no_new_status"]):
            failures += 1
        items.append({
            "finding_id": finding.finding_id,
            "evidence_ids": list(ids),
            "evidence_verified": status == "verified",
            "evidence_status": status,
            "analysis_status": analysis_status,
            "url": url,
            "explanation": text,
            "origin": "deterministic",
            "validation": validation,
            "skipped_reason": reason,
        })

    summary = {
        "total_findings": len(findings),
        "analyzed": len(items),
        "ai_items": 0,
        "deterministic_items": len(items),
        "evidence_verified_findings": verified,
        "blocked_no_evidence": no_evidence,
        "blocked_unverified_evidence": unverified,
        "validation_failures": failures,
    }
    return items, summary


def _reason(prefix, ids, states, key):
    return prefix + ":" + ",".join(
        eid for eid, state in zip(ids, states) if not state[key]
    )


def _evidence_reference(evidence_id, state, records):
    record = records.get(evidence_id) if state["present"] else None
    return {
        "evidence_id": evidence_id,
        "present_in_index": bool(state["present"]),
        "verified": bool(state["verified"]),
        "file_path": record.get("file_path") if record else None,
        "sha256": record.get("sha256") if record else None,
        "page_url": record.get("page_url") if record else None,
        "related_finding_ids": list(record.get("related_finding_ids") or ()) if record else [],
    }


def _clip_explanation(text):
    value = str(text or "").strip()
    if len(value) <= MAX_EXPLANATION_CHARS:
        return value
    return value[: MAX_EXPLANATION_CHARS - 3].rstrip() + "..."


def _claims_no_new_status(text, finding):
    source = "\n".join((finding.title, finding.description, finding.url or "")).lower()
    return all(m.group(0).lower() in source for m in _STATUS_CLAIM.finditer(text))


def _is_link_or_junction(path):
    return bool(path.is_symlink() or (
        getattr(path, "is_junction", None) and path.is_junction()))


def _write_json_atomic(target, payload):
    descriptor = None
    temporary = None
    try:
        descriptor, temp_name = tempfile.mkstemp(
            prefix=".ai_finding_analysis_tmp_", suffix=".tmp", dir=str(target.parent))
        temporary = Path(temp_name)
        with os.fdopen(descriptor, "w", encoding="utf-8", newline="\n") as file:
            descriptor = None
            json.dump(payload, file, indent=2, ensure_ascii=False)
            file.write("\n")
            file.flush()
            os.fsync(file.fileno())
        os.replace(temporary, target)
        temporary = None
    except Exception as exc:
        if descriptor is not None:
            try:
                os.close(descriptor)
            except OSError:
                pass
        if temporary is not None:
            try:
                temporary.unlink(missing_ok=True)
            except OSError:
                pass
        raise AIWorkflowError("sidecar_write_failed",
                              "Sidecar gagal ditulis secara atomik.") from exc


__all__ = [
    "ANALYSIS_MODE", "ANALYSIS_MODE_AI_ON", "AIFindingAnalysisRecord", "AIWorkflowError",
    "SCHEMA_VERSION", "SCHEMA_VERSION_V2", "analyze_and_save_findings", "analyze_findings_for_report",
    "load_analysis_record", "save_analysis_record",
]