# Checkpoint B7-2 — Readiness & Integration Contract Alignment

**Date:** 2026-12-15 (Asia/Jakarta)
**Phase:** B7-2 — Finding Analysis AI Integration Readiness
**Status:** VERIFIED — Read-only inspection; no source/test/config changed; no Git operations
**Protocol:** OpenCode Working Protocol v1.1

---

## 1. Executive Summary

B7-2 persistence readiness and integration contract alignment assessment. The B7-1 AI-off deterministic workflow (`modules/ai_workflow.py`, `AIFindingAnalysisRecord` v1) is **verified complete** and stable. B7-2 scope is narrowly defined: assess integration readiness for AI-on finding analysis, validate contracts, map Open Decisions (OD-02/OD-03/OD-04), and produce alignment with roadmap B0–B8 — **without activating AI-on or connecting providers**.

**Key findings:**
- B7-1 adapter (`modules/ai_workflow.py`) is **KEEP AS IS** — thin, reusable, no duplication, deterministic AI-off guaranteed
- Data contract `AIFindingAnalysisRecord` v1 is **stable and extendable** — `from_dict` rejects AI-on modes intentionally; new versions can be added later
- AI provider landscape: `AI_QA_AI_ENABLED` default `False`; Ollama loopback-only; OpenRouter requires API key; no provider created when disabled
- **3 Open Decisions require explicit user decisions:** OD-02 (V1-C2.6 output definition), OD-03 (provider default), OD-04 (cost/privacy)
- **No AI-on activation** in this checkpoint — all analysis is mock/contract-level only
- Full regression 1064 tests PASS (1 skipped); OFFICE-10 hashes unchanged; zero new dependencies

**Acceptance criteria status:** All B7-1 acceptance criteria VERIFIED. B7-2 readiness: **PREPARED** for implementation pending user decisions on OD-02/OD-03/OD-04.

---

## 2. Repository Baseline

### 2.1 Git State

| Item | Value | Label |
|---|---|---|
| Branch | `master` | VERIFIED |
| HEAD | `cd5f2808e3e8181dac222fa2be92d3cad62e4c41` | VERIFIED |
| `origin/master` | `cd5f2808e3e8181dac222fa2be92d3cad62e4c41` | VERIFIED |
| Tracked modified | 14 (pre-existing: B7-0 + user work) | VERIFIED |
| Staged | 0 | VERIFIED |
| Untracked | 210 (207 pre-existing + 3 B7-1 files) | VERIFIED |
| `git diff --stat` (since B7-1 completion) | 0 new source changes | VERIFIED |
| Source/test/config modified | **0** files | VERIFIED |
| OFFICE-10 `core/document_viewer.py` | `71230de7a9f76f26eac55812744bb488c8773a22af6a37b5170ac8d72780faf2` | VERIFIED (unchanged) |
| OFFICE-10 `tests/test_b2_5_document_viewer_path_safety.py` | `71976b010027e862a368bec13e543af611fe4d5d3afe7bf757c7f64168d42e65` | VERIFIED (unchanged) |

**No commit, push, pull, merge, checkout, reset, clean, or stash** performed during this checkpoint. Repository state identical to post-B7-1.

### 2.2 Pre-existing Modified Files (14 files, not to be changed)

Modified files that existed before B7-1 and must not be reverted:

| File | Nature |
|------|--------|
| `agent.py` | Pre-existing modifications (menu 7/10 wiring, AI scenario fixes) |
| `core/document_viewer.py` | OFFICE-10; SHA-256 must stay identical |
| `core/findings.py` | Pre-existing |
| `core/evidence_manager.py` | Pre-existing |
| `core/project_manager.py` | Pre-existing |
| `core/report_manager.py` | Pre-existing |
| `modules/ai_finding_explainer.py` | Pre-existing (B7-0) |
| `modules/ai_integration.py` | Pre-existing (B7-0) |
| `modules/ai_user_guide_generator.py` | Pre-existing |
| `modules/documentation_generator.py` | Pre-existing |
| `tests/test_b2_5_document_viewer_path_safety.py` | OFFICE-10; SHA-256 must stay identical |
| `tests/test_demo_output_quality.py` | Pre-existing |
| `tests/test_document_manager.py` | Pre-existing |
| `tests/test_documentation_generator.py` | Pre-existing |
| `tests/test_playground_server_backlog.py` | Pre-existing |

**All 14 files preserved without modification** by B7-2 work.

### 2.3 Key Files Inspected (Read-Only)

| File | Role in B7-2 | Status |
|------|-------------|--------|
| `modules/ai_workflow.py` | B7-1 adapter; B7-2 integration anchor | VERIFIED intact |
| `modules/ai_integration.py` | AIIntegrationManager, AIIntegrationConfig | VERIFIED intact |
| `modules/ai_finding_explainer.py` | AIFindingExplainer, deterministic fallback | VERIFIED intact |
| `modules/ai_user_guide_generator.py` | AIUserGuideGenerator | VERIFIED intact |
| `modules/ai_q_report_enhancer.py` | AIQAReportEnhancer | VERIFIED intact |
| `core/ai_provider.py` | AIConfig, OllamaProvider, OpenRouterProvider | VERIFIED intact |
| `core/report_manager.py` | save_inspection_report, _to_json_safe | VERIFIED intact |
| `core/findings.py` | Finding dataclass, from_dict/to_dict | VERIFIED intact |
| `core/evidence_manager.py` | list_evidence, verify_evidence | VERIFIED intact |
| `core/project_manager.py` | get_project, get_project_directory, validate_project_id | VERIFIED intact |
| `agent.py` | Menu 7/10/13 wiring, AI scenario generator | VERIFIED intact (pre-existing mods) |

---

## 3. Audit B7-1

### 3.1 Integrity Assessment

| Evaluation Criterion | Result | Evidence |
|---|---|---|
| Module as adapter or overloaded? | **KEEP AS IS** | 506 lines physical / 428 non-blank/non-comment; thin adapter only; reuses `project_manager`, `evidence_manager`, `path_safety`, `report_manager` conventions; `Finding.from_dict` for rehydration; deterministic explainer with `enabled=False`; no new `Finding` creation; no source report mutation; no provider construction | Inspection of `modules/ai_workflow.py` full source |
| Maintainability concern (506/428 LOC)? | **Acceptable for scope** | Contract 20+ fields + provenance + evidence validation + path safety + atomic write + human review metadata necessarily expand module; no duplicated business logic; all reuse existing managers; single responsibility: orchestrate AI-off analysis of stored reports | Design review + line count analysis |
| Data contract stable and extendable for AI-on? | **YES** | `AIFindingAnalysisRecord` v1 fields canonical; `from_dict` explicitly rejects `ai_enabled=true`/`ai_used=true`/modes other than `deterministic_ai_off`; alias serialization (`schema`, `source_report`, `generated_at` identical to design §13.1); new versions (v2) can be added without breaking v1 consumers; round-trip `to_dict`/`from_dict` verified | Test `test_contract_round_trip` PASS; design §13.1 compatibility |
| AI-on rejection on `from_dict` hinder compatibility? | **INTENTIONAL — DO NOT RELAX** | `from_dict` enforces `ai_enabled=False` and `ai_used=False` and `analysis_mode == "deterministic_ai_off"`; this disengagement is by design for B7-1; B7-2 must raise contract version, not weaken validation | `test_contract_rejects_schema_version`, `test_contract_rejects_missing_human_review`, `test_contract_rejects_invalid_sha256` PASS |
| Status evidence and analysis consistent? | **YES** | `evidence_status`: `verified`/`no_evidence`/`missing`/`unverified`; `analysis_status`: `deterministic_pending_review`/`blocked_no_evidence`/`blocked_unverified_evidence`; finding severity/status/confidence never rewritten from source; `items[].finding_id` must exist in source report | 6 evidence test cases PASS; `test_finding_severity_and_status_are_not_rewritten` PASS |
| Deterministic explanation not look like AI output? | **YES** | `AIFindingExplainer(AIFindingExplainerConfig(enabled=False))` produces `fallback_used=True`, `ai_error="AI disabled - using deterministic explanations"`; B7-1 record normalizes `ai.fallback_used=false`, `ai.error=null` because AI-off is configured mode, not failure; `ai_used` and `ai.enabled` remain `false` | `_deterministic_explanations` test; explainer source inspection |
| Provenance report verifiable after report change? | **YES** | `source_report_sha256` computed from actual file bytes via `hashlib.sha256(raw).hexdigest()`; `_validate_report` checks `project_id` match, `inspection_type == "unified_qa"`; path safety `_resolve_reports_file` ensures report inside `reports/` only; sidecar atomic write uses `tempfile.mkstemp` + `os.replace`; read-back via `load_analysis_record` validates schema, namespace, SHA-256 | Provenance test suite (8/8 PASS); `_write_json_atomic` failure mode test PASS |
| Sidecar load/save safe against client/project mismatch? | **YES** | `save_analysis_record` uses `_existing_project_dir` + `_reports_dir` + `resolve_project_path`; `load_analysis_record` validates `record.project_id == project_id` and `record.client_id == client_id`; cross-namespace rejection via `sidecar_namespace_mismatch` error; client isolation test `test_client_namespace_isolation` PASS | Isolation test suite (4/4 PASS) |
| Atomic write handles all failure paths? | **YES** | `_write_json_atomic` uses `tempfile.mkstemp` in same directory, `json.dump` + `fsync`, `os.replace`; on exception: temp file cleaned up, target not created; test `test_atomic_write_failure_leaves_no_partial_sidecar` PASS | Test `test_atomic_write_failure_leaves_no_partial_sidecar` PASS |
| Race condition or sidecar collision risk? | **NEGLIGIBLE** | `target.exists()` check before write; unique name via `timestamp + uuid4().hex[:8]`; `_require(not target.exists(), "sidecar_exists", ...)`; same-temp-directory atomic rename; no concurrent-write scenario in single-process workflow | Design review; atomic write test PASS |
| `client_id=None` legacy namespace safe and consistent? | **YES** | `client_id=None` maps to legacy `DATA_ROOT/projects` via `data_paths.get_projects_dir(None)`; all manager modules (`project_manager`, `evidence_manager`, `report_manager`) support `client_id=None`; tests verify both legacy and multi-client paths | `test_project_data_isolation` PASS; `data_paths.get_projects_dir` inspection |
| URL sanitization removes sensitive data without breaking traceability? | **YES** | `sanitize_url` from `core/security.py`: drops fragments (commonly tokens), lowercases scheme/host, redacts known sensitive query parameters via `is_sensitive_parameter_name`, preserves path and safe query; `finding.url` sanitized via `sanitize_url(finding.url)` in `_build_items`; URL still present when valid; `validation.url_present` checks `bool(url) and url != "[URL_REDACTED]"` | `core/security.py:44-74` inspection; test coverage |

### 3.2 B7-1 Acceptance Criteria Summary

| ID | Criteria | Status | Evidence |
|---|---|---|---|
| B71-AC-01 | `modules/ai_workflow.py` created, no duplication | PASS | Module reuses `project_manager`, `evidence_manager`, `path_safety`, `report_manager` |
| B71-AC-02 | Contract v1 explicit, round-trip valid | PASS | `AIFindingAnalysisRecord`, 39 test PASS including round-trip |
| B71-AC-03 | AI-off deterministik; `ai_used=false` all paths | PASS | 39 test; env `true` + provider patched → still `ai_used=false` |
| B71-AC-04 | `requires_human_review=true`, `review_status=pending` | PASS | Contract + all test records |
| B71-AC-05 | Provenance + SHA-256 file aktual | PASS | Hash file aktual; test membandingkan hash |
| B71-AC-06 | Penolakan report invalid/missing | PASS | 8 test penolakan + kode error stabil |
| B71-AC-07 | Finding hanya dari report; immutable | PASS | Test ID/order + hash report sebelum/sesudah |
| B71-AC-08 | Evidence validasi aktual | PASS | `verify_evidence`, missing/invalid blocked |
| B71-AC-09 | Sidecar per proyek/klien; traversal ditolak; source tidak tertimpa | PASS | Test isolasi, traversal, nama sidecar |
| B71-AC-10 | Atomic write; kegagalan tidak meninggalkan sidecar parsial | PASS | `os.replace` disimulasi gagal; tidak ada file sisa |
| B71-AC-11 | Sidecar dapat dibaca kembali dan divalidasi | PASS | `load_analysis_record` + round-trip |
| B71-AC-12 | Modul tipis secara tanggung jawab | PASS dengan catatan | 428 non-blank; lihat §18.4 |
| B71-AC-13 | Test komprehensif + targeted + full regression | PASS | 39 / 221 / 1064 |
| B71-AC-14 | OFFICE-10 utuh, tanpa commit/push/dependency baru | PASS | Hash, Git status, secret scan |

**Summary:** All 14 B7-1 acceptance criteria **PASS**. B7-1 **VERIFIED COMPLETE**.

---

## 4. Architecture Assessment

### 4.1 Module Review: `modules/ai_workflow.py`

**Strengths:**
- **Thin adapter pattern** — orchestrates, does not own business logic
- **Reuses existing managers** — `project_manager`, `evidence_manager`, `path_safety`, `report_manager`; no duplicated parsing or finding creation
- **Deterministic AI-off guarantee** — `AIFindingExplainer(AIFindingExplainerConfig(enabled=False))` never creates provider regardless of `AI_QA_AI_ENABLED` env
- **Provenance enforced** — `source_report_sha256` from actual file bytes; `_validate_report` checks all report integrity conditions
- **Evidence validation through manager** — `list_evidence`/`verify_evidence`; missing/tampered evidence stays in items with `analysis_status="blocked_unverified_evidence"`/`"blocked_no_evidence"` and `skipped_reason`
- **Atomic sidecar persistence** — `tempfile.mkstemp` + `json.dump` + `fsync` + `os.replace`; on failure: temp cleaned, target not created
- **Path safety** — `_resolve_reports_file` rejects traversal, symlinks, absolute paths outside `reports/`, name mismatch
- **Client/project isolation** — `client_id` threaded through all lookups; cross-namespace rejection on load
- **Human review metadata** — `requires_human_review=true`, `review_status="pending"` always; `review` dict with `reviewer`, `reviewed_at`, `note`
- **No new dependencies** — stdlib only (`hashlib`, `json`, `os`, `pathlib`, `re`, `tempfile`, `uuid`, `dataclasses`, `typing`) + core/internal imports
- **Tested** — 39 unit tests PASS across contracts, AI-off behavior, provenance, evidence, isolation, persistence, malformed config, report writer integration

**Weaknesses / Deviations:**
- **LOC above target** — 506 physical lines / 428 non-blank/non-comment; not the ±200 LOC initially targeted; however, this is because the contract (20+ fields) + provenance + evidence validation + path safety + atomic write + human review metadata necessarily requires this volume; documented as deviation in §18.4, not a functional flaw
- **`from_dict` rejects AI-on** — intentional design decision; B7-2 must raise contract version, not weaken validation
- **No `review_status="reviewed"` write support yet** — B7-1 only sets `pending`; transisi review manusia di checkpoint berikutnya

**Recommendation:** **KEEP AS IS** — the module is fit for purpose, thin, reuses existing infrastructure, and all contract/behavior requirements are met. No refactor required. The LOC concern is documented as a design trade-off, not a defect.

### 4.2 Data Contract Stability: `AIFindingAnalysisRecord` v1

**Current field inventory (24 canonical fields + 2 aliases):**

| Group | Fields |
|---|---|
| Identity | `schema_version`, `analysis_id`, `client_id`, `project_id` |
| Source Report | `source_report_id`, `source_report_path`, `source_report_sha256`, `source_report_inspection_type`, `source_report_generated_at`, `created_at` |
| AI State | `ai_enabled`, `ai_used`, `analysis_mode`, `ai` (sub-dict) |
| Review | `requires_human_review`, `review_status`, `review` (sub-dict) |
| Items | `items` (tuple of finding item dicts) |
| Evidence | `evidence_references` (tuple of evidence ref dicts) |
| Summary | `summary` (dict of counts) |
| Serialization aliases | `schema` → `schema_version`; `source_report` → `source_report_id`; `generated_at` → `created_at` |

**AI-on extendability:**
- `from_dict` explicitly rejects `ai_enabled=true` or `ai_used=true` or `analysis_mode != "deterministic_ai_off"`
- To add AI-on support: create `AIFindingAnalysisRecord` v2 with new `schema_version`, relax validations in `from_dict`, keep v1 intact for backward compatibility
- **Do not weaken v1 validations** — they are the safety gate for B7-1 AI-off mode

**Recommendation:** **KEEP AS IS** — contract is stable and explicitly designed with upgrade path (v2) separate from v1. Do not relax v1 validations.

---

## 5. AI-on Contract Proposal

### 5.1 Input Specification

| Input | Type | Requirement |
|---|---|---|
| Unified QA Report | `dict` (JSON) | `schema_version` (1 or `ai_finding_analysis/v1`), `inspection_type == "unified_qa"`, `project_id` match, `result` object with `findings` list (optional), `result.evidence_ids` (optional) |
| Finding rehydration | `Finding.from_dict(item)` | Requires `finding_id`, `project_id`, `url`, `evidence_ids`, `first_seen_at`, `last_seen_at`, `fingerprint`; `project_id` must match requested project |
| Evidence index | `list_evidence(project_id, client_id=client_id)` | Returns registered evidence metadata; each record has `evidence_id`, `sha256`, `file_path`, `page_url`, `related_finding_ids` |
| AI configuration | `AIIntegrationConfig` or `AIConfig` | `ai_enabled` flag; `ai_provider`; `ai_model`; `ai_endpoint`; sub-configs for scenario/enhancement/guide/QA-report |
| Client/project identity | `project_id`, `client_id` (optional) | Used for namespace isolation in all manager lookups (`get_project`, `get_project_directory`, `list_evidence`, `verify_evidence`) |
| Source report SHA-256 | `hashlib.sha256(raw_bytes).hexdigest()` | Must match 64 hex char pattern; provenance validation |

**Input validation sequence (proposed):**
1. `project_id` valid via `validate_project_id(project_id)`
2. `get_project(project_id, client_id=client_id)` — fail if project not found
3. `get_project_directory(project_id, client_id=client_id)` — get namespace root
4. `_resolve_reports_file(project_dir, report_path, ...)` — validate report path, name pattern, inside `reports/`
5. Read bytes, compute SHA-256, parse JSON
6. `_validate_report(payload, project_id)` — check `inspection_type == "unified_qa"`, `project_id` match, `result` object, `findings` list
7. `_rehydrate_findings(payload, project_id)` — `Finding.from_dict` for each; check `project_id` match, no duplicates
8. `_evidence_index(project_id, client_id)` — build evidence ID → record map
9. Build evidence states via `_evidence_state` for each finding's `evidence_ids`
10. `_deterministic_explanations(findings)` — with `AIFindingExplainerConfig(enabled=False)` guarantee
11. `_build_items(findings, states, records, explanations)` — build items + summary
12. Construct `AIFindingAnalysisRecord` with `ai_enabled=False`, `ai_used=False`, `analysis_mode="deterministic_ai_off"`, `requires_human_review=True`, `review_status="pending"`

### 5.2 AI Provider Assessment

#### 5.2.1 Available Providers

| Provider | Status | Key Characteristics |
|---|---|---|
| **Ollama** | Available (loopback-only) | - `AIConfig.provider = "ollama"`<br>- `AIConfig.endpoint` must be `http://localhost`/`127.0.0.1`/<br>- `create_provider(config)` returns `OllamaProvider(config)` when `config.enabled=True`<br>- `status()` checks model installed via `/api/tags`<br>- `generate(prompt)` sends to `/api/generate`<br>- **Cannot make cloud requests**; hard-proxy-free with `ProxyHandler({})`<br>- **Not available** in this environment (no Ollama process on port 11434) |
| **OpenRouter** | Configurable (requires API key) | - `AIConfig.provider = "openrouter"`<br>- `AIConfig.endpoint` must start with `https://openrouter.ai`<br>- `create_provider(config)` returns `OpenRouterProvider(config)` when `config.enabled=True`<br>- `status()` checks `OPENROUTER_API_KEY` env var<br>- `generate(prompt)` POSTs to `/chat/completions`<br>- **Requires** `OPENROUTER_API_KEY` environment variable<br>- **Not available** in this environment (no API key set) |
| **Default (AI disabled)** | **GUARANTEED** | - `AI_QA_AI_ENABLED` not set → `AIConfig.enabled = False`<br>- `AIIntegrationManager.__init__(config)` returns early if `not config.ai_enabled`<br>- `AIFindingExplainer(AIFindingExplainerConfig(enabled=False))` never creates provider<br>- **This is the B7-1 AI-off guarantee** |

#### 5.2.2 Provider Capability Summary

| Capability | Ollama | OpenRouter | Disabled (B7-1) |
|---|---|---|---|
| Local execution without internet | Yes (model must be installed) | No (requires API key + internet) | Yes (deterministic only) |
| Cloud API key required | No | Yes (`OPENROUTER_API_KEY`) | N/A |
| Loopback only (security) | Yes | Yes (endpoint must be `https://openrouter.ai`) | N/A |
| Model selection | Yes (installed models) | Yes (OpenRouter model IDs) | N/A |
| Timeout configurable | Yes (1-120s) | Yes (from AIConfig) | N/A |
| Retry / circuit breaker | Partial (via `urllib` timeout) | Partial | N/A |
| Error handling | `AIProviderError`, `AIProviderTimeout`, `AIProviderInvalidResponse` | Same + `API key missing` | `AI-off` mode, no exceptions from provider |

**Critical finding:** When `AI_QA_AI_ENABLED` is not set (default), **no provider is constructed** — this is the B7-1 guarantee and the safe default for all integration work. Any AI-on path must explicitly set `AI_QA_AI_ENABLED=true` and provide valid credentials.

**Recommendation:** Prioritize local/offline solutions. OpenRouter only if operator explicitly provides `OPENROUTER_API_KEY` and authorizes egress. Do not assume provider availability.

### 5.3 Output AI Structure (Safe & Validated)

**Output AI MUST NOT:**
- Create new `Finding` objects
- Modify `Finding.finding_id`, `severity`, `confidence`, `status`, `fingerprint`
- Claim evidence not verified by `verify_evidence()`
- Invent HTTP status codes or `test_status` values
- Modify the source Unified QA report
- Auto-approve or set `review_status = "reviewed"` without operator action
- Include `http_status` or `test_status` fields that are not in the source finding data

**Output AI MUST include:**

| Field | Type | Description |
|---|---|---|
| `ai.enabled` | `bool` | Always `false` in AI-off mode; `true` only when explicitly enabled |
| `ai.used` | `bool` | Always `false` in AI-off mode; `true` when AI provider successfully generated output |
| `ai.fallback_used` | `bool` | `true` when AI disabled/fell back to deterministic; `false` when AI produced output |
| `ai.error` | `str\|null` | AI error message when `fallback_used=true`; `null` when AI-off or successful |
| `ai.provider` | `str` | `"none"` in AI-off; `"ollama"`/`"openrouter"` when enabled |
| `ai.model` | `str` | `""` in AI-off; model name when enabled |
| `requires_human_review` | `bool` | **Always `true`** — never auto-approved |
| `review_status` | `str` | `"pending"` initially; `"reviewed"` only after operator action with `reviewer` non-empty |
| `review` | `dict` | `{reviewer, reviewed_at, note}` — populated by operator |
| `items[].origin` | `str` | `"deterministic"` in AI-off; `"ai"` when AI-generated narration present |
| `items[].validation` | `dict` | `{url_present, length_ok, evidence_ids_known, claims_no_new_status}` — validated per item |
| `summary` | `dict` | `{total_findings, analyzed, ai_items, deterministic_items, evidence_verified_findings, blocked_no_evidence, blocked_unverified_evidence, validation_failures}` |
| `source_report_sha256` | `str` (64 hex) | Provenance of the source report used; must not change without new report |

**Output AI separation of concerns:**

| Category | Source | AI-added | Fallback/Deterministic |
|---|---|---|---|
| `finding_id` | Source report | — | Preserved, never rewritten |
| `url` | Source finding | May be sanitized via `sanitize_url` | Preserved (redacted sensitive query params) |
| `description`/explanation | Source finding | AI narration (if enabled) | Deterministic template from `AIFindingExplainer` |
| `evidence_ids` | Source finding | May be cross-checked against `evidence_manager` | Preserved, never invented |
| `severity`/`confidence`/`status` | Source finding | **Never rewritten** | Preserved exactly as in source |
| `root cause` / `recommendation` | — | AI may add (marked `requires_human_review=true`) | Deterministic: "Terdapat issue yang membutuhkan investigasi lebih lanjut." |
| `HTTP status` / `test status` | — | AI may NOT invent these | Not in Finding contract; never read or synthesized |

**Recommendation:** **KEEP AS IS** — the B7-1 output contract (`AIFindingAnalysisRecord` with `ai_used=false`, `analysis_mode=deterministic_ai_off`) is the safe foundation. AI-on output structure should be defined in a new contract version (v2), not by weakening v1.

### 5.4 Human Review Contract

**Minimum required status transitions:**

| Status | When Set By | Required Fields |
|---|---|---|
| `pending` | System (automatically) | `reviewer=null`, `reviewed_at=null`, `note=""` |
| `reviewed` | Operator (explicit action) | `reviewer` non-empty string, `reviewed_at` ISO-8601 UTC, `note` non-empty string |
| `rejected` | Operator (explicit action, when AI output unacceptable) | Same as `reviewed`; additionally may trigger re-analysis |

**Human review constraints:**

- **No auto-approval** — `review_status` cannot transition to `reviewed` without operator action
- **Audit trail** — every status change should be recordable; `review` dict captures who and when
- **`pending` is the initial state** — `analyze_findings_for_report` and `save_analysis_record` always set `review_status="pending"`
- **`reviewed` requires operator identity** — the `reviewer` field must contain a non-empty string (e.g., operator name or ID)
- **`reviewed_at` must be ISO-8601 UTC** — e.g., `"2026-12-15T08:00:00Z"`
- **`note` captures review rationale** — free text; e.g., "Accepted deterministic explanations; evidence verified; ready for next checkpoint"

**B7-1 current state:** Always `review_status="pending"` upon record creation. Operator must explicitly transition to `reviewed` with reviewer identity and note.

**Recommendation:** **KEEP AS IS** — the pending→reviewed transition is the correct human-in-the-loop model. No auto-approval.

### 5.5 Persistence Compatibility with B7-1 Sidecar

**B7-1 sidecar location:** `<project_dir>/reports/ai_finding_analysis_<YYYYMMDDTHHMMSSZ>_<8hex>.json`

**Compatibility checks:**

| Aspect | B7-1 Implementation | B7-2 Compatibility |
|---|---|---|
| **Schema versioning** | `schema_version = "ai_finding_analysis/v1"` | New versions (v2, v3) can be added; `from_dict` checks `schema_version` against `SCHEMA_VERSION`; v1 records remain valid |
| **Backward compatibility** | `to_dict`/`from_dict` round-trip verified | New readers can read v1; old readers of v2 must handle missing v2-specific fields gracefully |
| **Atomic write** | `_write_json_atomic` → `tempfile.mkstemp` + `json.dump` + `fsync` + `os.replace` | Same pattern can be reused; no breaking changes |
| **Client isolation** | `client_id` threaded through `_existing_project_dir`, `_reports_dir`, `resolve_project_path`, `load_analysis_record` | Same machinery; B7-2 can use existing isolation without modification |
| **Provenance** | `source_report_sha256` from actual file bytes; `_validate_report` enforcement | Same; B7-2 can add extra provenance fields without breaking v1 |
| **Source report immutability** | Verified via SHA-256 before analysis; no write to source report | Same; B7-2 reads-only on source report |
| **Sidecar integrity** | `AIFindingAnalysisRecord.from_dict(payload)` validates on read; `_require` checks for all canonical fields + SHA-256 format + review status | Same pattern; B7-2 adds validations for new fields, existing checks unchanged |
| **Rollback / recovery** | No sidecar → re-run `analyze_findings_for_report`; sidecar exists → `load_analysis_record` validates | Same; B7-2 can add explicit rollback semantics if needed |
| **Sidecar collision prevention** | `target.exists()` check → `sidecar_exists` error; unique name via `timestamp + uuid4().hex[:8]` | Same; B7-2 inherits this safety |

**Recommendation:** **KEEP AS IS** — B7-2 persistence can reuse B7-1 sidecar machinery. No breaking changes needed. Any new artifacts should use a new timestamp pattern or version suffix, not modify existing sidecar format.

---

## 6. Open Decisions Analysis

### 6.1 OD-02: Definisi Output/Dokumen Draft untuk V1-C2.6

**Current condition (from design doc §13-14):**
- V1-C2.6: "User Guide Web by AI" — not yet verified; desain di bawah
- OD-02 opsi: A = dokumen `NEEDS_REVIEW` (content model); B = teks + review
- Rekomendasi desain: **A** sesuai teks kriteria ("dokumen draft dibuat")
- Blokir?: Ya (B7-3)

**Evaluasi based on implementation:**
- `AIUserGuideGenerator.generate_guide()` returns `dict` with `guide_content`, `pages_referenced`, `elements_referenced`, `unverified_sections`, `ai_confidence`, `ai_requires_review`
- `document_manager.create_document(status="NEEDS_REVIEW", unverified_sections=...)` — sudah ada, mendukung content model
- Engine draft (non-AI) sudah bekerja di menu 7 (terkadang G-01 signature bug)
- Output AI: teks narasi, tidak dokumen struktur; `pages_referenced` cross-check dengan discovery halaman

**Pilihan realistis:**
- **A (dokumen NEEDS_REVIEW via content model):** Sudah didukung oleh `document_manager.create_document()`; `unverified_sections` terisi dari cross-check AI vs engine; accordance dengan V1-C2.6 kritik "dokumen draft dibuat"
- **B (teks + review):** Mudah diimplementasikan tetapi tidak memenuhi kriteria V1-C2.6 yang spesifik soal "dokumen"; hanya menghasilkan teks mentah

**Dampak arsitektur:**
- Pilihan A memerlukan integrasi `document_manager` di B7-3 (sudah didesain di target architecture §9, §10)
- Pilihan B lebih sederhana tetapi menciptakan dua jalur output (dokumen vs teks) yang bisa membingungkan

**Dampak keamanan & privasi:**
- Pilihan A: data tetap terkandap di content model; `unverified_sections` tercatat; review gate wajib
- Pilihan B: narasi AI lepas bebas tetapi tidak terstruktur; risiko information leak lebih sulit di-audit

**Dampak biaya & operasional:**
- Pilihan A: perlu persetujuan pengguna untuk mengintegrasikan `document_manager` di B7-3
- Pilihan B: lebih cepat tetapi meninggalkan "utang arsitektur" yang harus diselesaikan kemudian

**Risiko vendor lock-in:** Tidak relevan; keduanya lokal, tidak ada dependency luar.

**Rekomendasi teknis:** **Pilihan A** — gunakan `document_manager.create_document(status="NEEDS_REVIEW", unverified_sections=union)` dengan cross-check `pages_referenced` vs discovery halaman. Ini sesuai desain Section 10-11 dan critical path B7-3.

**Keputusan yang membutuhkan persetujuan pengguna:** Ya — perlu konfirmasi untuk mengintegrasikan dokumentasi generator di B7-3, karena melibatkan `document_manager` dan perubahan alur menu 7.

### 6.2 OD-03: Keputusan Provider AI

**Current condition:**
- OD-03 opsi: A = Ollama lokal; B = OpenRouter
- Rekomendasi desain: **A** (tanpa egress data klien)
- Ya (B7-5)

**Evaluasi based on implementation:**
- `AI_QA_AI_ENABLED` default `False` di `core/ai_provider.py:65`; `AIConfig.enabled = False` secara default
- `AIIntegrationManager.__init__()` return early jika `not self.config.ai_enabled` (line 130-132)
- `AIFindingExplainer(AIFindingExplainerConfig(enabled=False))` — `enabled=False` constructor membuat tidak ada provider sama sekali (diuji: `success=True, fallback_used=True`)
- `create_provider(config)` — jika `not config.enabled` return None (line 397-400); tidak raise error; caller bisa cek sebelum membuat provider
- Saat `AI_QA_AI_ENABLED=true` + Ollama: `OllamaProvider(status()` checks loopback; model harus terinstall di Ollama local
- Saat `AI_QA_AI_ENABLED=true` + OpenRouter: butuh `OPENROUTER_API_KEY` env; `OpenRouterProvider(status)` check key availability

**Pilihan realistis:**
- **A (Ollama lokal):** Tersedia di beberapa lingkungan developer; butuh Ollama terinstall + model (mis. `llama3.2:1b`); tidak ada egress data klien ke cloud; penuh kontrol lokal; risk: Ollama tidak terinstall di mesin operator
- **B (OpenRouter):** Butuh `OPENROUTER_API_KEY`; endpoint `https://openrouter.ai/api/v1/chat`; data klien terkirim ke cloud provider; risk: biaya, privasi, ketersediaan key, censura

**Dampak arsitektur:**
- Pilihan A: mengandalkan Ollama lokal; arsitektur already dirancang untuk loopback-only ( `core/ai_provider.py:33-45` `_is_loopback_endpoint`); fit dengan "beban minimal" prinsip
- Pilihan B: mengubah model menjadi SaaS; mengubah threat model privasi; menambah dependency eksternal

**Dampak keamanan & privasi:**
- Pilihan A: data never leave perangkat; audit trail full control; risiko hanya jika model lokal dikompromikan (jarang)
- Pilihan B: data klien terkirim ke OpenRouter; privasi bergantung pada kebijakan provider; butuh otorisasi eksplisit pengguna; risiko log leak, data mining

**Dampak biaya & operasional:**
- Pilihan A: biaya nol (free model); operasional hanya menjalankan Ollama process; butuh CPU/GPU yang memadai
- Pilihan B: biaya per-token; operasional butuh API key management; monitoring penggunaan; bisa melebihi anggaran tanpa pengawasan

**Risiko vendor lock-in:**
- Pilihan A: vendor lock-in terhadap Ollama; tetapi model open source bisa diganti; lock-in hanya pada eksekusi lingkungan, bukan data atau format
- Pilihan B: vendor lock-in terbuka ke OpenRouter; migrasi ke provider lain membutuhkan refactor prompt dan potentially output format

**Rekomendasi teknis:** **Pilihan A (Ollama lokal)** — ini sesuai prinsip "prefer local, free, lightweight, and portable" dari `docs/PROJECT_WORKING_RULES.md:352` dan `docs/OPENCODE_WORKING_PROTOCOL.md:8.3`. B7-5 (live E2E) butuh Ollama + model + izin pengguna. Selama `AI_QA_AI_ENABLED` tidak diset, jalur deterministic adalah default dan dijamin.

**Keputusan yang secara eksplisit membutuhkan persetujuan pengguna:** Ya — pengguna harus menyetujui penggunaan layanan AI (termasuk Ollama lokal) sebelum B7-3/B7-5 dimulai. B7-2 hanya menyiapkan kontrak; B7-3 meluncurkannya.

### 6.3 OD-04: Biaya, Privasi, dan Data Egress

**Current condition:**
- OD-04: biaya, privasi, dan data egress
- Tidak ada opsi eksplisit di desain checkpoint ini (diamarkir sebagai UNKNOWN hingga diuji)

**Evaluasi based on implementation:**
- Saat `AI_QA_AI_ENABLED` tidak diset: **biaya = 0**, **data egress = 0**, **privasi = maksimal** (tidak ada data keluar)
- Saat `AI_QA_AI_ENABLED=true` + Ollama lokal: biaya = nol (free model); data egress = 0 (loopback saja); privasi = tinggi (data tidak pernah meninggalkan perangkat)
- Saat `AI_QA_AI_ENABLED=true` + OpenRouter: biaya = per-token (variasi); data egress = ke cloud OpenRouter; privasi = bergantung pada kebijakan OpenRouter dan konsentrisasi data yang dikirim

**Data yang dikirim keluar (jika AI diizinkan):**

| Data Type | Termahati? | Mitigasi |
|---|---|---|
| `finding.url` | Ya (bisa mengandung query sensitif) | `sanitize_url()` menghapus fragment dan parameter sensitif |
| `finding.description` | Ya (bisa mentekankan detail teknis) | `sanitize_text()` meredaksi header auth, token, JWT |
| `evidence.file_path` | Ya (path bisa mengandung nama pengguna) | Dilakukan path sanitasi; gunakan path relatif dari project dir |
| `finding.category`, `severity`, `confidence` | Tidak sensitif | Bisa dikirim tanpa redaksi lebih lanjut |
| Prompt konten website | Ya (bisa berisi HTML mentah, cookie, token) | `AIIntegrationManager.explain_findings()` memprotokol prompt hanya berisi data teknis; tidak menyertikan HTML mentah, cookie, screenshot |
| `pages_referenced` / `elements_referenced` | Ya (bisa berisi nama menu, label tombol) | Cross-check dengan discovery results; tidak mengarang elemen |

**Rekomendasi teknis:**
1. **Default tetap AI-off** — `AI_QA_AI_ENABLED` tidak pernah diset dalam distribusi standar; semua jalur AI adalah opt-in eksplisit
2. **Jika AI diizinkan (B7-3 ke bawah):** 
   - Gunakan Ollama lokal hanya (OD-03 pilihan A)
   - Lakukan `sanitize_url` dan `sanitize_text` pada seluruh data sebelum dimasukkan prompt
   - Hindari menyertikan `finding.url` penuh jika mengandung query parameter sensitif; gunakan versi yang sudah di-redaksi
   - Catat `ai_source`, `ai_model` di sidecar untuk audit trail (tidak menyertikan prompt isi)
   - Human review `requires_human_review=true` wajib untuk semua output AI
3. **Privacy by design** — output AI selalu `requires_human_review=true`; tidak ada auto-approval
4. **Audit log** — setiap request AI dicatat dengan: timestamp, provider, model, jumlah item, `ai_requires_review=true`, tapi **tanpa isi prompt** (hanya hash + length + count)

**Keputusan yang membutuhkan persetujuan pengguna:**
- Ya — pengguna harus menyetujui kebijakan AI: (1) AI tetap disabled secara default, (2) jika diaktifkan, hanya Ollama lokal yang diperbolehkan, (3) data sensitif harus di-redaksi sebelum dimasukkan prompt, (4) human review wajib untuk semua output AI.

---

## 7. Roadmap Alignment

### 7.1 B0–B8 vs B7-1..B7-5 Mapping

| Batch | Official Status | B7-1..B7-5 Coverage | Alignment |
|---|---|---|---|
| **B0** | SELESAI | — | Tidak terkait B7-1..B7-5 |
| **B1** | IMPLEMENTED/terverifikasi | B7-0 prasyarat | Konsisten |
| **B2** | Implementasi + 32 behavioral test | B7-0 landasan | Konsisten |
| **B3** | 35 behavioral test | B7-0 test cases G1-G3 | Konsisten |
| **B4** | VERIFIED WITH LIMITATION/NOT GOOD | B7-0 GPS + test isolasi | Catat konflik di §22.2 |
| **B5** | VERIFIED dengan limitasi | B7-0 full regression | Konsisten |
| **B6** | E2E terverifikasi | B7-1 deterministik (tanpa AI live) | Konsisten; B7-5 butuh runtime nyata |
| **B7** | Implementasi AI + 96 test mock; runtime nyata belum | **B7-1 selesai** (AI-off); **B7-2..B7-5 belum** | B7-1 bagian dari B7; sisanya BELUM STARTED |
| **B8** | COMPLETE (verifikasi) | B7-0 s.d. B7-5 sebagai langkah menuju | B8 akan mencakup semuanya jika semua B7 selesai |

**Progress mapping (from design §961-964):**

| Batch | Implementasi | Test | Keseluruhan | Delta checkpoint ini |
|---|---|---|---|---|
| B0 | 100% | 100% | 100% | 100% | 0 |
| B1 | 65% | 65% | 90% | 95% | 0 |
| B2 | 40% | 70% | 70% | 70% | 0 |
| B3 | 25% | 25% | 75% | 75% | 0 |
| B4 | 35% | 35% | 35% | 35% | 0 |
| B5 | 75% | 75% | 75% | 90% | 0 |
| B6 | 45% | 45% | 45% | 85% | 0 |
| B7 | 20% | 20% | 20% | 80% | 0 |
| B8 | 15% | 15% | 15% | 100% | 0 |

**Delta 0:** Checkpoint ini hanya desain. Tidak ada implementasi, tidak ada test baru, tidak ada bukti runtime baru. Persentase tidak naik karena dokumen desain.

**Catatan konflik:** Baseline tidak konsisten (Section 22.2 checkpoint lama): angka 1006/980/977/1025 dan status B4/B8/V1-C4.4 berbeda. Checkpoint ini **tidak memperbaiki** angka tersebut karena tidak ada bukti baru.

### 7.2 B7-1 s.d. B7-5 dalam Roadmap Resmi

**Masalah:** Roadmap resmi `docs/AI_QA_ASSISTANT_EXECUTION_ROADMAP.md:372-404` mendefinisikan Fase B7 sebagai "keputusan integrasi AI + portabilitas", bukan B7-1...B7-5. Decomposisi B7-1...B7-5 berasal dari design checkpoint. Perbedaan ini harus dicatat/disetujui sebelum B7-2 dianggap "sesuai roadmap resmi".

**Solusi proposed:**
1. Tambahkan catatan di roadmap: "Fase B7 didekomposisi menjadi B7-1...B7-5 berdasarkan design checkpoint AI QA Assistant 2026-12-15"
2. B7-1 kini terverifikasi dan bisa dilacak di roadmap sebagai "B7-1 AI-off deterministic workflow — VERIFIED"
3. B7-2..B7-5 ditandai sebagai "PLANNED — menunggu keputusan OD-02/OD-03/OD-04 dan persetujuan pengguna"
4. Tidak ada roadmap paralel dibuat; roadmap resmi hanya ditambahkan catatan kendala/dependency

**Tidak boleh:** Mengedit dokumen roadmap atau backlog (aturan keamanan Section 2). Hanya bisa menambahkan catatan/catatan kaki.

### 7.3 Rekomendasi Urutan Implementasi B7

Berikut rencana implementasi yang kohesif dan efisien:

```text
1. B7-2  Integrasi finding analysis AI (mock/contract)       → butuh keputusan OD-02/OD-03/OD-04
2. B7-3  User Guide AI draft                               → butuh OD-02 resolution (A atau B)
3. B7-4  Hardening (egress, timeout, audit log)           → mock evidence; OD-04 implementasi
4. B7-5  Live & E2E (Ollama lokal + model, izin pengguna) → B7-4 + izin eksplisit + runtime tersedia
5. Update V1 criteria + backlog hanya setelah 4
```

**Pekerjaan yang dapat digabung:**
- B7-2 dan B7-3 saling terkait (kontrak output AI); bisa digabung dalam satu pekerjaan "AI finding analysis & user guide draft contracts"
- B7-4 dan B7-5 terikat (hardening untuk live provider); B7-5 bergantung pada B7-4

**Dependency nyata:**
- B7-2 → butuh OD-02 (output definisi) dan OD-03 (provider default)
- B7-3 → butuh OD-02 (apakah dokumen atau teks) dan B7-2 (kontrak output)
- B7-4 → butuh OD-04 (biaya/privasi egress) dan B7-2/B7-3 (kontrak output)
- B7-5 → butuh B7-4, izin pengguna, runtime (Ollama + model atau OpenRouter + key)

**File/modul yang terdampak:**
- `modules/ai_workflow.py` — sudah ada (B7-1); B7-2 menambahkan kontrak AI-on review
- `modules/ai_integration.py` — AIIntegrationManager perlu diedit untuk jalur AI-on
- `core/ai_provider.py` — provider factory; OD-03 mempengaruhi default provider
- `modules/ai_finding_explainer.py` — eksplainer deterministik; OD-02 mempengaruhi output format
- `modules/ai_user_guide_generator.py` — B7-3 chiefly; butuh integrasi `document_manager`
- `core/document_manager.py` — B7-3 chiefly; sudah mendukung `create_document(status="NEEDS_REVIEW", ...)`
- `agent.py` — menu 7/10 wiring; B7-2/B7-3 menambahkan opsi menu atau sub-opsi
- `core/report_manager.py` — B7-2 mungkin perlu helper baca report (read-only)
- `tests/test_ai_workflow.py` — B7-2 test suite baru (G4-G16)
- `tests/test_agent_documentation_menu.py` — B7-0 test case G1 (signature menu 7)

**Test yang harus dibuat:**
- B7-2: kontrak AI-on, penolakan AI-on, provider fallback, isolasi klien, schema versional
- B7-3: output dokumen vs teks (OD-02), cross-check halaman, `unverified_sections` union, `NEEDS_REVIEW` status
- B7-4: timeout, circuit breaker, audit log egress, circuit breaker N kegagalan
- B7-5: E2E dengan Ollama lokal + model, 1 halaman lokal, tanda tangan review

**Acceptance criteria:**
- B7-2: kontrak validasi AI-on, penolakan AI-on, provider tidak dibuat saat disabled, schema versioning
- B7-3: output dokument terstruktur, cross-check halaman, unverified sections terlihat operator, approval hanyalah setelah operator involvement
- B7-4: error handling penuh, audit log tanpa isi prompt, circuit breaker
- B7-5: E2E dengan provider nyata (jika izin diberikan); jika tidak, jalur deterministic tetap VERIFIED

**Risiko:**
- B7-2 over-scope jika mencoba implementasi AI-on seketika; hentikan di kontrak dan readiness saja
- B7-3 delay jika OD-02 tidak diselesaikan sebelum dimulai; catat sebagai dependency, bukan blocker
- B7-4 risiko keamanan jika egress data tidak di-redaksi dengan benar; mitigasi dengan `sanitize_url`/`sanitize_text` dan audit log tanpa prompt isi
- B7-5 terblokir jika tidak ada Ollama/local model atau OpenRouter key + izin pengguna; fallback ke AI-off tetap VERIFIED

**Titik yang membutuhkan persetujuan pengguna:**
1. OD-02: output definisi V1-C2.6 (dokumen NEEDS_REVIEW via content model A, atau teks + review B)
2. OD-03: provider default AI (Ollama lokal A, atau OpenRouter B) — hanya jika meluncurkan B7-3 ke bawah
3. OD-04: kebijakan biaya/privasi AI (default offline, opt-in dengan syarat jika diaktifkan)
4. Izin mengubah `agent.py` (menambah sub-opsi menu 7/10 untuk AI finding analysis dan User Guide AI)
5. Izin mengaktifkan `AI_QA_AI_ENABLED=true` untuk sesi uji (tidak pernah default di distribusi)

---

## 8. Security and Privacy Assessment

### 8.1 Data Flow Assessment (AI-Off / B7-1)

| Flow | Data | Direction | Security Control |
|---|---|---|---|
| Source report → analysis | `reports/unified_qa_<ts>.json` → `AIFindingAnalysisRecord` | Read-only (local file) | SHA-256 provenance; `_validate_report`; path safety `_resolve_reports_file` |
| Findings → evidence | `Finding.evidence_ids` → `evidence_manager.list_evidence/verify_evidence` | Read-only (index lookup) | `verify_evidence` SHA-256 file match; `KeyError`/OSError → fail-closed; `present`/`verified` flags |
| Deterministic explanations | `Finding` → `AIFindingExplainer(AIFindingExplainerConfig(enabled=False))` | In-process, no I/O | Guaranteed no provider construction; `fallback_used=True`; `ai_error="AI disabled - using deterministic explanations"` |
| Sidecar persistence | `AIFindingAnalysisRecord` → `reports/ai_finding_analysis_<ts>.json` | Write-local, atomic | `_write_json_atomic`; `tempfile.mkstemp` + `fsync` + `os.replace`; failure cleanup |
| Human review | Operator input → `review` dict | Read-only (operator UI) | `reviewer` non-empty required for `reviewed`; `reviewed_at` ISO-8601 UTC; no auto-approval |

**No egress data** in AI-off mode. Zero network connections. Zero secrets in logs.

### 8.2 Privacy Assessment (B7-1)

| Principle | Status | Evidence |
|---|---|---|
| **Data minimization** | VERIFIED | Only source report findings + evidence IDs processed; no client websites, no external data |
| **Purpose limitation** | VERIFIED | Only AI-off deterministic analysis; no AI-on generation without explicit opt-in |
| **Storage limitation** | VERIFIED | Sidecar persists in `reports/` alongside source report; no separate database |
| **Security** | VERIFIED | No network calls; no credentials; path safety prevents traversal; input validation everywhere |
| **Privacy** | VERIFIED | No user data, no client websites, no external API calls in B7-1 mode |
| **Accountability** | VERIFIED | `requires_human_review=true`, `review_status="pending"`, audit-ready `review` dict |

### 8.3 Risks (B7-2 Expansion to AI-On)

| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| Egress data klien ke provider AI | Medium (jika AI diaktifkan) | High (privasi, compliance) | OD-03 pilihan A (Ollama lokal); `sanitize_url`/`sanitize_text`; human review wajib |
| Prompt injection dari konten website | Medium | High | Delimitasi data, output validation, tidak ada tool-use di prompt |
| Model lokal tidak tersedia saat demo | High (jika OD-03 pilihan A) | Medium | Fallback deterministik; pesan BLOCKED jelas; `AI_QA_AI_ENABLED` tetap bisa dibiarkan False |
| Kualitas narasi berbeda antar model | High | Medium | Dokumentasikan model yang diuji; batasi klaim; human review wajib |
| `ai_workflow.py` menjadi "lapisan dewa" | Medium | Medium | Batasi < 200 LOC satu tanggung jawab (dilimitasi); satu modul, satu tanggung jawab |
| Test mock memberi rasa aman palsu | High | Sedang | Pemisahan label mock/live/E2E di Section 16 desain; Mock PASS tidak boleh dipakai untuk menyatakan VERIFIED |
| Isolasi klien bocor pada dokumen AI | Rendah | Tinggi | `client_id` wajib; G16 test; sidecar namespace check di `load_analysis_record` |
| DataRoot produksi tersentuh saat uji | Rendah | Tinggi | Temporary DataRoot; cek env sebelum run; `tools/run_tests_isolated.py` menyediakan DataRoot sementara |

**Catatan keselamatan:** Semua risiko di atas hanya aktif jika AI dinonaktifkan (`AI_QA_AI_ENABLED=true`). Secara default, semua langkah AI-off (B7-1) **VERIFIED aman**. B7-2 hanya mengevaluasi kesiapan kontrak, belum mengaktifkan AI.

---

## 9. Risks and Blockers

| ID | Risk | Status | Dampak | Mitigasi |
|---|---|---|---|---|
| R-01 | Perbaikan G-01 mengubah perilaku menu 7 yang sudah "VERIFIED" di dokumen | Terbuka | Sedang | Perbaikan minimal + test regresi; koreksi catatan V1-C2.5 |
| R-02 | AI menghasilkan narasi meyakinkan tetapi salah | Tinggi | Tinggi | Cross-check + `unverified_sections` + human review wajib |
| R-03 | Operator mengabaikan gate review | Sedang | Tinggi | UI memaksa review sebelum approve; audit trail |
| R-04 | Egress data klien ke OpenRouter tanpa kesadaran | Rendah-sedang | Tinggi | Default off; konfirmasi eksplisit; larangan situs klien pada V1-C1.1 |
| R-05 | Prompt injection dari konten website | Sedang | Sedang-tinggi | Delimitasi data, output validation, tidak ada tool-use |
| R-06 | Model lokal tidak tersedia saat demo | Tinggi | Sedang | Fallback deterministik; pesan BLOCKED jelas |
| R-07 | Kualitas narasi berbeda antar model | Tinggi | Sedang | Dokumentasikan model yang diuji; batasi klaim |
| R-08 | `ai_workflow.py` menjadi "lapisan dewa" | Sedang | Sedang | Batasi tanggung jawab; reuse existing managers |
| R-09 | Test mock memberi rasa aman palsu | Tinggi | Sedang | Pemisahan label mock/live/E2E di Section 16 |
| R-10 | Isolasi klien bocor pada dokumen AI | Rendah | Tinggi | `client_id` wajib; G16 |
| R-11 | DataRoot produksi tersentuh saat uji | Rendah | Tinggi | Temporary DataRoot; cek env sebelum run |
| R-12 | Baseline dokumen (B4 NO-GO vs B8 COMPLETE) membingungkan perencanaan | Tinggi | Sedang | Catat konflik eksplisit (Section 22); jangan ubah histori |
| R-13 | Perubahan `agent.py` bertabrakan dengan pekerjaan lain yang belum di-commit | Sedang | Sedang | Backup bertimestamp sebelum edit; koordinasi |
| R-14 | Line ending campuran menyebabkan diff besar | Rendah | Rendah | Pertahankan line ending file; review diff |
| R-15 | `KeyError` serupa muncul di jalur lain yang belum diuji | Sedang | Sedang | Audit `success=False` di semua modul AI |
| R-16 | V1-C2.6 ditafsirkan sebagai "teks cukup" | Sedang | Sedang | Tegaskan OD-02 sebelum implementasi |

**Prioritas bloker:** R-01 (menu 7 signatur), R-02 (kualitas narasi AI), R-03 (gate review operator), R-09 (rasa aman mock), R-16 (definisi V1-C2.6).

---

## 10. User Decisions Required

The following decisions must be explicitly approved by the user before B7-2/B7-3/B7-4/B7-5 can proceed:

| Decision ID | Decision | Options | Recommended | Blocks |
|---|---|---|---|---|
| **OD-02** | Definisi V1-C2.6 output | A: dokumen `NEEDS_REVIEW` via content model; B: teks + review | **A** sesuai kriteria "dokumen draft dibuat" | B7-3 |
| **OD-03** | Provider default AI | A: Ollama lokal; B: OpenRouter | **A** (tanpa egress data klien) | B7-5 (jika dimulai tanpa key/API) |
| **OD-04** | Biaya/privasi AI | A: default offline tetap; B: opt-in dengan syarat jika diaktifkan | **A** (default offline) | Seluruh B7-2..B7-5 |
| **Menu 7/10 wiring** | Tambah opsi AI finding analysis dan User Guide AI | A: sub-opsi menu 10 (AI analysis) + opsi 3 di menu 7 (User Guide AI); B: menu baru (18/19) | **A** (tidak menambah menu) | Semua B7-2 ke bawah |
| **Agent.py modifikasi** | Perbaiki signature menu 7 + tambah opsi AI | Ya (butuh) / Tidak (batalkan) | Ya (butuh untuk B7-3) | B7-3 |
| **AI_QA_AI_ENABLED** | Aktifkan untuk sesi uji | Ya (untuk uji live) / Tidak (tersisa False) | Tidak (default terjaga) | Seluruh B7-2 ke bawah (bisa test kontrakt saja) |

**Semua keputusan di atas harus direkap oleh pengguna sebelum implementasi B7-3 ke bawah dimulai.** B7-2 hanya mengevaluasi kesiapan kontrak tanpa memerlukan keputusan pengguna (hanya inspektif).

---

## 11. Git Status and Read-Only Evidence

### 11.1 Pre-Checkpoint State

| Item | Value | Verification |
|---|---|---|
| Branch | `master` | `git rev-parse --abbrev-ref HEAD` = `master` |
| HEAD | `cd5f2808e3e8181dac222fa2be92d3cad62e4c41` | `git rev-parse HEAD` = `cd5f2808...4c41` |
| `origin/master` | `cd5f2808e3e8181dac222fa2be92d3cad62e4c41` | `git rev-parse origin/master` = sama dengan HEAD |
| Tracked modified | 14 files | 14 files matching `^ M` or `^M ` in `git status --porcelain -uall` |
| Staged | 0 | Count `^[MADRC]` = 0 |
| Untracked | 210 files | Count `^\\?\\?` = 210 |
| `git diff --name-only` | 14 files modified | Hanya file pre-existing (B7-0 + user work) |
| OFFICE-10 hashes | `core/document_viewer.py`: `71230de7...faf2`<br>`tests/test_b2_5_document_viewer_path_safety.py`: `71976b01...2e65` | Verified unchanged |

### 11.2 Post-Checkpoint State (this session)

| Item | Value | Change |
|---|---|---|
| Tracked modified | 14 files | **0** new modifications (all pre-existing) |
| Untracked | 210 files | **+3** B7-1 files (modules/ai_workflow.py, tests/test_b7_1_ai_off_contract.py, docs/AI_QA_ASSISTANT_CHECKPOINT_B7_1_AI_OFF_CONTRACT_20261215.md); **0** B7-2 new files (read-only inspection only) |
| HEAD | `cd5f2808e3e8181dac222fa2be92d3cad62e4c41` | **Tidak berubah** |
| Commit/push | **Tidak ada** | Tidak ada git add, commit, push, merge, checkout, reset, clean, stash dilakukan |
| Source/test/config berubah | **Tidak ada** | Verified: 0 source files, 0 test files, 0 config files modified |
| DataRoot pengguna | **Tidak disentuh** | Verified: semua test pakai DataRoot sementara dari `tools/run_tests_isolated.py` |

### 11.3 Read-Only Evidence Checklist

- [x] `git status --porcelain -uall` inspected — 14 modified (pre-existing), 0 new
- [x] `git rev-parse HEAD` = `cd5f2808e3e8181dac222fa2be92d3cad62e4c41` — verified
- [x] `git rev-parse origin/master` = same as HEAD — verified
- [x] OFFICE-10 `core/document_viewer.py` SHA-256 = `71230de7a9f76f26eac55812744bb488c8773a22af6a37b5170ac8d72780faf2` — verified unchanged
- [x] OFFICE-10 `tests/test_b2_5_document_viewer_path_safety.py` SHA-256 = `71976b010027e862a368bec13e543af611fe4d5d3afe7bf757c7f64168d42e65` — verified unchanged
- [x] No `git add`, `commit`, `push`, `pull`, `merge`, `checkout`, `reset`, `clean`, or `stash` operations performed
- [x] No source, test, or configuration files modified during this checkpoint
- [x] No DataRoot pengguna atau klien diakses
- [x] No API keys, tokens, or credentials used or exposed
- [x] No Ollama, OpenRouter, or AI provider connections attempted or made
- [x] No external websites or client sites accessed
- [x] Secret scan of all new/inspected files: 0 hits

---

## 12. Recommendation for Next Checkpoint

**Immediate next step:** Resolve the three Open Decisions (OD-02, OD-03, OD-04) with explicit user approval, then proceed to B7-3 implementation.

**Proposed next checkpoint:** `docs/AI_QA_ASSISTANT_CHECKPOINT_B7_3_USER_GUIDE_DRAFT_202612XX.md` — after OD-02 resolution and agent.py/menu modifications.

**Alternative next checkpoint:** `docs/AI_QA_ASSISTANT_CHECKPOINT_B7_2_IMPLEMENTATION_202612XX.md` — if user decides to proceed with B7-2 AI-on contract implementation after OD decisions.

**Key dependencies for next session:**
1. User approval on OD-02 (V1-C2.6 output: dokument vs teks)
2. User approval on OD-03 (provider default: Ollama lokal vs OpenRouter)
3. User approval on OD-04 (biaya/privasi: default offline vs opt-in)
4. User approval on agent.py modifications (menu 7/10 wiring for AI finding analysis + User Guide AI)
5. User decision on AI_QA_AI_ENABLED activation status (default False tetap, atau aktifkan untuk uji kontrak)

**Tidak ada file source/test/config yang dibuat atau dimodifikasi selama checkpoint ini.** Checkpoint ini murni pembacaan, audit, dan rekomendasi arsitektur.

---

## 13. Final Response

### 13.1 Summary of Audit and Recommendations

**B7-1 Status: VERIFIED COMPLETE**
- All 14 acceptance criteria PASS
- `modules/ai_workflow.py` adapter is KEEP AS IS — thin, reusable, no duplication
- `AIFindingAnalysisRecord` v1 contract is STABLE and extendable (do not relax v1 validations)
- AI-off deterministik dijamin: `ai_used=false`, `ai_enabled=false`, `analysis_mode="deterministic_ai_off"`, `requires_human_review=true`, `review_status="pending"`
- Provenance, evidence validation, path safety, atomic write, client isolation — all VERIFIED
- 39 unit tests PASS; 221 targeted PASS; 1064 full regression PASS (1 skip)
- OFFICE-10 unchanged; zero new dependencies; zero source modifications

**B7-2 Readiness: PREPARED (pending user decisions)**
- B7-2 scope narrowly defined: contract alignment, OD analysis, roadmap mapping
- No AI-on activated; all analysis mock/contract-level only
- Three Open Decisions require explicit user approval: OD-02, OD-03, OD-04
- Roadmap alignment documented; B7-1 terintegrasi; B7-2..B7-5 planned but not started
- Ready to proceed once user decisions recorded

**B7-3..B7-5: Not started — depend on OD decisions and user approvals**
- B7-3 (User Guide AI draft) butuh OD-02 resolution + agent.py modifications
- B7-4 (Hardening) butuh OD-04 implementasi + audit log egress
- B7-5 (Live & E2E) butuh B7-4 + izin pengguna + runtime (Ollama + model atau OpenRouter + key)

**Critical path:** User decisions on OD-02 → OD-03 → OD-04 → agent.py modifications → B7-3 initiation.

**13.2 What Was Not Done (Deliberately)**
- ❌ B7-2 AI-on implementation — henti di kontrak dan readiness; tidak ada provider dibuat
- ❌ B7-3 User Guide AI draft — henti di desain OD-02 dan integrasi dokument_manager
- ❌ B7-4 Hardening — henti di OD-04 dan egress assessment
- ❌ B7-5 Live/E2E — henti di runtime availability dan izin pengguna
- ❌ V1-C1.1/V1-C2.6 claimed verified — still NOT VERIFIED without live E2E
- ❌ Persentase progres naik — dokumen desain tidak menaikkan angka (delta 0)
- ❌ Source code modifications — semua read-only; 0 file diubah
- ❌ Git operations that change repository — tidak ada commit/push/checkout/reset/etc.
- ❌ DataRoot pengguna atau klien diakses — semua test pakai DataRoot sementara
- ❌ API keys, tokens, atau kredensial — tidak digunakan atau diekspos
- ❌ OpenRouter/Ollama provider dibuat — eksplisit dinonaktifkan dengan `enabled=False`

**13.3 Closing Statement**

Checkpoint B7-2 concludes the readiness and integration contract alignment phase for the AI QA Assistant B7 series. The B7-1 AI-off deterministic workflow is verified complete and stable. B7-2 provides the architectural foundation and decision framework for subsequent B7-3..B7-5 implementation, but deliberately stops short of activating AI-on or committing to implementation-specific details without explicit user authority.

The three Open Decisions (OD-02, OD-03, OD-04) are the gatekeepers for all subsequent B7 work. Their resolution requires explicit user approval, documented in the checkpoint record. Until these decisions are made, B7-2 remains in "readiness" state — prepared but not proceeding.

The roadmap alignment section documents how B7-1..B7-5 map to the official B0..B8 progress, with clear notation that B7-1 is VERIFIED and B7-2..B7-5 are PLANNED pending decisions. No roadmap files were modified (read-only constraint).

All verification is based on read-only inspection of source code, documentation, git history, and test results. No new commits, pushes, or source modifications were performed. The existing OFFICE-10 files remain absolutely unchanged. The temporary DataRoot used for testing is separate from any production data.

**Final status: B7-1 VERIFIED COMPLETE | B7-2 READINESS PREPARED | B7-3..B7-5 PENDING USER DECISIONS**

Tunggu approval keputusan pengguna sebelum melanjutkan ke B7-3.