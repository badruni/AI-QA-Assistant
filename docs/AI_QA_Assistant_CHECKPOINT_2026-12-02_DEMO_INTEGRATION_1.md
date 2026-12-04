# AI QA Assistant — Checkpoint: Demo Integration Audit #1

**Document ID:** AI_QA_Assistant_CHECKPOINT_2026-12-02_DEMO_INTEGRATION_1
**Date:** 2 December 2026
**Checkpoint type:** Read-only integration audit + implementation preparation
**Demo target:** 4 December 2026 — Website end-to-end only
**Scope of this checkpoint:** Audit only. No source code, test code, configuration, database, DataRoot, or client-data change.
**Method:** Static inspection of the current repository state, plus read-only listing of `%AI_QA_DATA_DIR%` (`C:\Users\ASUS\AI_QA_Assistant_Data`). No scan, no browser launch, no test suite run, no external request.

**Evidence labels used in this document**

| Label | Meaning |
| --- | --- |
| VERIFIED | Directly observed in the current repository or DataRoot during this checkpoint. |
| REPORTED | Taken from an existing project document or earlier report; not re-executed now. |
| UNKNOWN | Cannot be established with the available evidence. |
| BLOCKED | Could not be inspected or executed for a stated reason. |

**Checkpoint result:** PASS WITH WARNINGS (see Section 14).

---

## 1. Executive Summary

The repository already contains real, unit-tested building blocks for every stage of the QA pipeline: project management, website discovery, frontend scanning, generic UAT inspection, authentication discovery, scenario generation, test execution, evidence management, reporting, and document generation. The pipeline is therefore **not a greenfield build**.

The problem is the **connective tissue between the stages**. Each module works in isolation and is exercised by tests, but the demo path does not connect them into one coherent flow:

1. **Scenario generation is gated on a report that does not exist.** Menu 13 (`AI-Assisted Scenario Generator`) requires the latest `unified_qa_*.json` report (`agent.py:1360-1369`). No `unified_qa` report exists in any project under DataRoot. No project has a `qa_tests` directory, so no Test Case or Test Run has ever been persisted outside unit tests.
2. **Test results never reach the documents.** `modules/documentation_generator.py` reads only `generic_uat` reports (`_report_result`, line 48). It never reads `test_run` reports or `qa_tests/runs/*.json`. The UAT test-case table is a literal placeholder: `TBD-001 / Belum ditentukan / Belum diuji` (lines 119-124).
3. **There is no scenario review stage.** `AutomationStatus` (`executable` / `needs_review` / `unsupported`) is assigned by the generator, not by a human reviewer. There is no approve/reject state, no reviewer identity, and no review UI. Menu 12 creates a run from **all** project test cases (`agent.py:1302`).
4. **Test execution bypasses the authorization and session model.** Menu 12 does not call `_project_authorization_allowed` (call sites are only lines 433, 616, 703 for menus 4, 5, 6). Every browser launch in the codebase uses an ephemeral `chromium.launch()` + `new_context()`; there is no persistent profile, no `storage_state`, and therefore no authorized-session reuse.
5. **The Website User Guide generator is a skeleton.** `_make_web_guide_sections` (line 165) emits "belum diverifikasi" placeholders and a page table only; it produces no per-page navigation, purpose, or usage content.
6. **The document lifecycle cannot iterate.** `create_version` refuses to append a new version unless the current version is already `APPROVED` (`core/document_manager.py:263-268`), while `approve_document` refuses approval while any `unverified_sections` remain (lines 301-304). A draft that still has review flags can never be improved into v2, and DOCX export requires `APPROVED` (`core/docx_renderer.py:106`). For the demo this is a hard deadlock on the "real document" deliverable.
7. **The four required output types are only three in the model.** `DOCUMENT_TYPES = ("UAT", "User_Guide_Web", "User_Guide_CMS")` (`core/document_content_model.py:13`). Website UAT and CMS UAT share the single `UAT` type with no target discriminator.

The demo can still succeed, but it needs a **thin integration layer plus one lifecycle fix**, not new subsystems. The recommended P0 path is: one successful Unified QA run on the local playground → rule-based scenarios → explicit review gate → authorized execution with per-project persistent profile → UAT populated from execution results → User Guide populated from discovery. Estimated P0 effort is 3.5–4 working days with the schedule in Section 10.

**Most urgent P0 items**

| ID | P0 finding | Why it blocks the demo |
| --- | --- | --- |
| P0-1 | No `unified_qa` report and no persisted test cases exist for any project | Menu 13 cannot start; the scenario stage has no input |
| P0-2 | UAT generator ignores Test Run results | The "Website UAT" shown on 4 Dec would be an empty template, not a test result |
| P0-3 | No review/approval gate between generation and execution | The demo cannot show a reviewed scenario being executed; unapproved AI output would be run |
| P0-4 | Execution has no authorization preflight and no persistent session | Violates the project's own security rules and cannot demonstrate authorized session reuse |
| P0-5 | Document lifecycle deadlock (approve needs zero flags; new version needs approval) | No DOCX deliverable can be produced from a realistic draft |

---

## 2. Repository Snapshot and Git Status

### 2.1 Repository

| Item | Value |
| --- | --- |
| Repository root | `C:\Users\ASUS\Projects\AI-QA-Assistant` |
| Branch | `master` |
| HEAD | `bbe37bb13169a7d57a4162c1ae855b0bc245dec0` |
| HEAD commit date | 2026-11-30 02:08:13 +0700 |
| Python files (excluding `.venv*`) | 121 |
| Python lines (excluding `.venv*`) | 27,888 |
| Test files (`tests/test_*.py`) | 54 |
| DataRoot | `C:\Users\ASUS\AI_QA_Assistant_Data` (set by `run_ai_qa_assistant.ps1:6`) |
| DataRoot resolution | `core/data_paths.py` fails closed when `AI_QA_DATA_DIR` is unset; the launcher is the supported entry point |

### 2.2 Git status at checkpoint start

`git status --porcelain` → **58 entries**: 13 tracked modified, 45 untracked, 0 other.

Modified tracked files:

```text
 M agent.py
 M core/evidence_manager.py
 M core/report_manager.py
 M docs/AI_QA_Assistant_DAILY_WORK_PLAN_2026-11-25.md
 M docs/MASTER_PROJECT_ROADMAP_ACCEPTANCE_CRITERIA.md
 M docs/RELEASE_READINESS_CHECKLIST.md
 M docs/REQUIREMENTS_TEST_MATRIX.md
 M modules/frontend_scanner.py
 M modules/qa_workflow.py
 M modules/website_discovery.py
 M tests/test_authentication_discovery.py
 M tests/test_generic_uat_inspection.py
 M tests/test_website_discovery.py
```

### 2.3 DataRoot inventory (read-only)

| Project | Base URL | Reports present | `qa_tests` |
| --- | --- | --- | --- |
| `001` | `https://www.blackxperience.com/` | none | no |
| `AUTH_TEST_20261120` | `http://127.0.0.1:8000/` | none | no |
| `LOCAL_SCANNER_TEST` | `http://127.0.0.1:8000/` | 2 × `frontend_homepage` (Passed), 2 × `frontend_qa` (Blocked / Access Restricted) | no |
| `QA-DEMO-001` | `https://www.saucedemo.com/` | 4 × `authentication_discovery` (Passed), 2 × `generic_uat` (Passed) | no |
| `QUICK_TEST_PORTABILITY_2026` | `https://qa.randomly.online/` | none | no |

Additional observed facts:

- **No `unified_qa` report exists anywhere** under DataRoot.
- **No `qa_tests` directory exists anywhere**, so `test_cases.json`, `sequence.json`, and `runs/` have never been produced outside tests.
- `QA-DEMO-001` has three generated documents, all `document_type = UAT`; none is `User_Guide_Web`, and no document manifest carries a `status` field at the top level (status lives in the version record).
- The only local site in the repository is `local_test_site/playground` served by `local_test_site/playground_server.py` on `127.0.0.1:8000` (loopback, path-traversal guarded). There is **no CMS implementation** under `local_test_site/`.

---

## 3. Files and Modules Inspected

Read in full or in the cited sections during this checkpoint (read-only):

| Area | Files |
| --- | --- |
| Entry point | `agent.py` (menus 1–13, `_project_authorization_allowed`, `run_test_run_menu`, `run_ai_scenario_menu`, documentation menu) |
| Project/config | `core/project_manager.py`, `core/data_paths.py`, `config/project_template.json`, `run_ai_qa_assistant.ps1` |
| Discovery/scanning | `modules/website_discovery.py`, `modules/frontend_scanner.py`, `modules/qa_workflow.py`, `modules/generic_uat_inspection.py`, `modules/authentication_discovery.py` |
| Safety | `core/authorization_manager.py`, `core/request_safety.py`, `core/playwright_request_guard.py`, `core/security.py` |
| Scenario | `core/test_case_model.py`, `core/test_scenario_generator.py`, `core/ai_scenario_generator.py`, `core/ai_provider.py` |
| Execution | `core/test_execution_engine.py`, `core/test_run_manager.py` |
| Evidence/report | `core/evidence_manager.py`, `core/report_manager.py` |
| Documents | `modules/documentation_generator.py`, `core/document_content_model.py`, `core/document_manager.py`, `core/docx_renderer.py` |
| Fixtures | `local_test_site/playground_server.py`, `local_test_site/playground/assets/app.js` (catalog and export sections) |
| Tests (inspection only) | `tests/test_documentation_generator.py`, `tests/test_component_coverage_traceability.py`, `tests/test_qa_playground_scenario_engine.py`, `tests/test_agent_menu_and_restriction.py`, `tests/test_test_run_manager.py`, `tests/test_test_execution_engine.py` |

Not re-run in this checkpoint: the full test suite, browser E2E, and any live scan. Test counts quoted elsewhere in the project (545 PASS / 0 FAIL / 3 SKIP) remain **REPORTED**, not re-verified here.

---

## 4. Actual Pipeline Architecture (as implemented today)

```text
[Launcher: run_ai_qa_assistant.ps1]
  └─ sets AI_QA_DATA_DIR → core/data_paths.py (fail-closed)
      └─ agent.py (terminal menu 1–13)
          ├─ Menu 3  project_manager.py ──────────────► project_config.json
          ├─ Menu 11 authorization_manager.py ────────► authorization/authorization.json
          ├─ Menu 10 qa_workflow.run_unified_qa_workflow
          │     ├─ authorization preflight (frontend + read_only)   [ENFORCED]
          │     ├─ website_discovery  → pages + DOM counts
          │     ├─ frontend_scanner   → image/link results
          │     ├─ generic_uat_inspection → page status + findings
          │     ├─ authentication_discovery → LOGIN_DETECTED / NO_LOGIN_DETECTED
          │     └─ report_manager → reports/unified_qa_*.json
          ├─ Menu 13 test_scenario_generator / ai_scenario_generator
          │     └─ INPUT: latest unified_qa_*.json   ◄── no such file exists
          │     └─ OUTPUT: qa_tests/test_cases.json (AutomationStatus only)
          ├─ Menu 12 test_run_manager.execute_test_run
          │     ├─ NO authorization preflight
          │     ├─ runs ALL project test cases
          │     ├─ skips any case whose status ≠ executable
          │     ├─ ephemeral chromium context (no session reuse)
          │     └─ report_manager → reports/test_run_*.json (optional)
          ├─ Menu 8  evidence_manager → evidence_index.json + hash verify
          └─ Menu 7  documentation_generator
                ├─ INPUT: reports/generic_uat_*.json ONLY
                ├─ UAT            → template skeleton + placeholders
                ├─ User_Guide_Web → skeleton with "belum diverifikasi"
                └─ User_Guide_CMS → BLOCKED (no cms_exploration source)
```

Key architectural observations:

- **Data contracts exist but are not shared.** `unified_qa` is a dict of `website_discovery`, `frontend`, `generic_uat`, `authentication_discovery`. Menu 13 converts that dict to `SimpleNamespace` and passes it to generators. The document generator, by contrast, re-reads raw report files and understands only `generic_uat`.
- **Two different safety postures.** The unified workflow enforces authorization (`modules/qa_workflow.py:64-111`). The test execution path does not enforce it at all.
- **The 57-component catalog lives in the fixture, not in the engine.** `CMP-001..057` appears only in `local_test_site/playground/assets/app.js` (90,785 bytes) and in tests that parse it. `grep` for `CMP-0` across `core/`, `modules/`, and `agent.py` returns **no matches**. There is no production crosswalk from discovered DOM to the catalog.
- **The fixture has an export format with no consumer.** `app.js:1906-1937` exports `schema_version 3.0` with `definitions.components`, `definitions.scenarios`, `execution_results`, and `summary`. No Python module reads that export (`grep` for `qaScenario|playground` in `core/`, `modules/`, `agent.py` → no matches). The browser playground is therefore a demo artifact, not a pipeline input.

---

## 5. End-to-End Status Table

| Pipeline Stage | Module / File | Existing Capability | Integration Status | Evidence Found | Missing Capability | Root Cause | Demo Priority | Dependencies | Recommended Action |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1. Entry point & project workflow | `agent.py`, `core/project_manager.py`, `run_ai_qa_assistant.ps1` | 13 menus; project create/list/select/detail; launcher sets DataRoot | VERIFIED PARTIAL | Menus 1–13 at `agent.py:106-118`; project CRUD verified; DataRoot fail-closed at `core/data_paths.py:14-40` | No Test Case management menu; no review menu; no run-history UI | Menus were added per checkpoint, never consolidated into one QA flow | P0 | — | Add "Test Case Review" action and a guided end-to-end path; keep menus as the demo UI |
| 2. Website discovery & scanner | `modules/website_discovery.py`, `modules/frontend_scanner.py` | Page discovery; DOM counts (headings/nav/links/buttons/forms/inputs/images/cards); image/link checks; 403 threshold; request pacing | VERIFIED PARTIAL | `website_discovery.py:212` launch; `frontend_scanner.py:305/491/678` launch; `core/request_safety.py` 403 logic; DataRoot `LOCAL_SCANNER_TEST` frontend_qa = Blocked / Access Restricted | CMP-001..057 mapping; persistent profile; session reuse; nav hierarchy | Discovery counts DOM, never classifies components; browser is ephemeral | P1 (CMP) / P0 (session) | Stage 1, authorization | Keep discovery as-is for demo; add CMP mapping in P1; move to persistent context in P0 |
| 3. Scenario generation | `core/test_scenario_generator.py`, `core/ai_scenario_generator.py`, `agent.py:1388-1440` | Rule-based, AI (Ollama loopback only), hybrid; dedup; executable/needs_review assignment | VERIFIED PARTIAL | `agent.py:1365-1369` requires `unified_qa`; DataRoot has none; `ai_scenario_generator.py:1-4` states AI output is always `needs_review` | Input from any non-unified report; generation from fixture export | Generator contract tied to one report type | P0 | Stage 2 (unified run) | Produce one `unified_qa` report first; then run mode 1 (rule-based) for the demo |
| 4. Scenario review | `core/test_case_model.py` | `AutomationStatus` (executable/needs_review/unsupported) | NOT IMPLEMENTED | Model has no `approved`/`rejected`, no reviewer, no timestamp; menu 12 uses all cases (`agent.py:1302`) | Human approval gate; review history; reject reason | Review was modeled as an automation property, not a workflow state | P0 | Stage 3 | Add `review_status` + reviewer/time to `TestCase`; add review menu; filter run creation |
| 5. Test execution | `core/test_execution_engine.py`, `core/test_run_manager.py`, `agent.py:1277` | Real Playwright execution; read-only step actions; screenshot evidence; run persistence; summary | VERIFIED PARTIAL | `test_execution_engine.py:168-176` ephemeral context; `test_run_manager.py:290+` no auth check; `execute_test_run` skips non-executable | Authorization preflight; persistent profile; session reuse; run filter | Execution was built for isolated tests, not for authorized live sessions | P0 | Stage 4, authorization | Add preflight + per-project `launch_persistent_context`; add negative test |
| 6. Evidence | `core/evidence_manager.py`, `agent.py` menu 8 | Registry, SHA-256 verification, viewer, screenshot opening | VERIFIED READY | `register_evidence` (line 180+); `verify_evidence`; DataRoot `evidence_index.json`; execution registers screenshots at `test_execution_engine.py:313-325` | Evidence→document section linkage by case ID | Evidence IDs are stored on results but never read by the document generator | P1 | Stage 5 | Map `evidence_ids` into UAT/Guide image blocks (P1; P0 if time allows) |
| 7. Website UAT generator | `modules/documentation_generator.py` (`_make_uat_sections`) | Template-shaped UAT draft; A4 preview; DOCX export after approval; versioning | VERIFIED PARTIAL | `documentation_generator.py:74-124`; placeholder row `TBD-001` at 122-124; `_report_result(records,"generic_uat")` at 269 | Execution results; real test case rows; real statuses; evidence per row | Generator only understands `generic_uat`; test results live in a different store | P0 | Stage 5 | Read latest `test_run` report + `qa_tests/runs`; populate section 3/4 from results |
| 8. Website User Guide generator | `modules/documentation_generator.py` (`_make_web_guide_sections`) | Skeleton with page inventory and evidence images | NOT IMPLEMENTED | Lines 165-207: "belum diverifikasi", "menunggu eksplorasi manual"; no per-page steps | Per-page purpose, navigation path, observed actions, screenshots per page | No interaction model; discovery exposes no nav hierarchy | P0 | Stage 2 | Build guide sections from discovery pages + nav + observed headings; mark only unexecuted flows as unverified |
| 9. Report & traceability | `core/report_manager.py`, `docs/COMPONENT_COVERAGE_TRACEABILITY_2026-11-29.md` | Atomic JSON reports for 6 inspection types; redaction; timestamps | VERIFIED PARTIAL | Allowed types at `report_manager.py` (`generic_uat`, `authentication_discovery`, `frontend_homepage`, `frontend_qa`, `unified_qa`, `test_run`); traceability exists only as a static document + tests | Runtime traceability (case → evidence → document section → CMP) | No traceability module; crosswalk lives in docs/tests | P1 | Stages 3–7 | Generate a crosswalk JSON per project after the demo path works |
| 10. CMS UAT & CMS User Guide | `modules/documentation_generator.py` (`_make_cms_guide_sections`) | BLOCKED skeleton; explicitly refuses to invent CMS content | NOT IMPLEMENTED | Lines 210-248; `report_manager` does **not** allow `cms_exploration`, yet the generator searches for it | CMS target; CMS scanning; allowed report type | CMS was never built; report type whitelist and generator disagree | P2 (roadmap) | CMS design (U6) | Keep out of demo; align the whitelist when CMS work starts |

---

## 6. Findings and Evidence

### F-01 — No unified report, no test cases, no test runs in DataRoot (VERIFIED)

- `agent.py:1360-1369` loads the newest report and aborts unless `result.website_discovery.pages` is present.
- DataRoot contains 5 projects; none has a `unified_qa_*.json` report and none has a `qa_tests` directory.
- `core/test_case_model.py:265-276` stores cases in `<project>/qa_tests/test_cases.json`; `core/test_run_manager.py:36-39` stores runs in `<project>/qa_tests/runs`.

**Impact:** the scenario stage and the execution stage have never been exercised against a real project outside unit tests. The demo must start with a fresh Unified QA run.

### F-02 — UAT document is a placeholder, not a result document (VERIFIED)

`modules/documentation_generator.py:112-124`:

```python
make_section("3. Skenario Pengujian", [
    {"type": "paragraph", "text": "Daftar di bawah merupakan kerangka pengisian. ..."},
    {"type": "table", "headers": ["Kode", "Modul", "Jumlah", "Cakupan Fungsional"], "rows": [
        ["TBD", "Modul dari hasil analisis kebutuhan", "Belum ditentukan", "Perlu disepakati"],
        ...
    ]},
    {"type": "table", "headers": [..., "Status"], "rows": [
        ["TBD-001", "Belum ditentukan", "Belum disusun", "Belum disusun",
         "Belum ditentukan", "Harus ditetapkan sebelum pengujian", "Belum diuji"]
    ]},
])
```

The only input is `_report_result(records, "generic_uat")` (line 269). The generator never opens `qa_tests/`, never reads `test_run` reports, and never maps `evidence_ids`.

**Impact:** the "Website UAT" on 4 Dec would be a template with the project name filled in. That fails the stated demo goal of producing real documents.

### F-03 — No review gate; execution runs everything (VERIFIED)

- `core/test_case_model.py` defines only `AutomationStatus` (executable / needs_review / unsupported).
- `agent.py:1302` builds the run from every case: `create_test_run(active_project_id, [c.test_case_id for c in cases])`.
- `core/test_run_manager.py:322-330` skips non-executable cases with status `skipped` and the note "automation_status bukan executable".

**Impact:** there is no point in the demo where a human reviews and approves a scenario. "Review" is currently a silent skip, which is the opposite of the required workflow.

### F-04 — Execution bypasses authorization and cannot reuse a session (VERIFIED)

- `_project_authorization_allowed` is called only at `agent.py:433`, `616`, `703` (menus 4, 5, 6). Menu 12 (`run_test_run_menu`) never calls it.
- `core/test_run_manager.py:290+` (`execute_test_run`) has no authorization import or check.
- All browser launches are ephemeral:
  - `core/test_execution_engine.py:168` → `playwright.chromium.launch(headless=True)`
  - `modules/frontend_scanner.py:305`, `491`, `678`
  - `modules/website_discovery.py:212`
  - `modules/generic_uat_inspection.py:281`
  - `modules/authentication_discovery.py:235`
- Repository-wide grep for `user_data_dir|storage_state|launch_persistent` in `core/` and `modules/` returns no functional match (only secret-redaction keyword lists).

**Impact:** the security model stated in the project rules (persistent browser profile, manual session, authorized session reuse, per-project isolation) is not implemented. The demo would either skip authenticated pages or run without authorization.

### F-05 — Document lifecycle deadlock (VERIFIED)

- `core/document_manager.py:263-268`: `create_version` raises "Versi aktif harus disetujui terlebih dahulu" unless the current version is `APPROVED`.
- `core/document_manager.py:301-304`: `approve_document` raises if `unverified_sections` is non-empty.
- `core/docx_renderer.py:106-107`: DOCX export requires `status == "APPROVED"`.
- `agent.py:1263-1264` mirrors the approval check in the UI.

**Impact:** a realistic draft always has at least one unverified section (member flows, CMS). Such a draft can never be approved, never becomes v2, and never exports DOCX. This is a hard blocker for the "real document" deliverable, independent of content quality.

### F-06 — Website User Guide is a skeleton (VERIFIED)

`_make_web_guide_sections` (lines 165-207) produces:

- a scope paragraph,
- one information table (project, address, source),
- one page table (URL, HTTP, inspection status, component summary),
- one member-area table of "Perlu verifikasi / Belum diamati",
- one evidence note and optional screenshots.

There is no per-page navigation path, no purpose, no step-by-step usage, and no observed action. `metadata.template_reference` for this type is literally `"Struktur panduan website; perlu eksplorasi website"` (line 294).

### F-07 — Four required outputs are three model types (VERIFIED)

`core/document_content_model.py:13`:

```python
DOCUMENT_TYPES = ("UAT", "User_Guide_Web", "User_Guide_CMS")
```

Website UAT and CMS UAT both use `UAT`. There is no `target`/`scope` field distinguishing them, so two different deliverables cannot be identified, filtered, or approved independently.

### F-08 — CMS report type is inconsistent between modules (VERIFIED)

- `core/report_manager.py` accepts: `generic_uat`, `authentication_discovery`, `frontend_homepage`, `frontend_qa`, `unified_qa`, `test_run`.
- `modules/documentation_generator.py:212` searches for `inspection_type == "cms_exploration"`.

`cms_exploration` can never be saved by `report_manager`, so the CMS guide's source lookup is dead code even if a CMS scan existed.

### F-09 — 57-component catalog is fixture-only (VERIFIED)

- `CMP-001..057` exists in `local_test_site/playground/assets/app.js` and in `tests/test_component_coverage_traceability.py`, `tests/test_qa_playground_scenario_engine.py`.
- No occurrence in `core/`, `modules/`, or `agent.py`.

**Impact:** the demo can show the playground's own component checklist, but the Python pipeline cannot report "CMP-xxx detected". This is acceptable for 4 Dec only if the demo narrative keeps the playground export and the QA engine separate. Any claim of 57-category behavioral coverage would be unsupported.

### F-10 — Local playground scan previously returned Blocked / Access Restricted (VERIFIED, cause UNKNOWN)

DataRoot `LOCAL_SCANNER_TEST` contains:

- `frontend_homepage_20261119T041654...json` → `Passed`
- `frontend_homepage_20261119T041723...json` → `Passed`
- `frontend_qa_20261123T082640...json` → `Blocked`
- `frontend_qa_20261123T083949...json` → `Access Restricted`

The project config was temporarily repointed for a redirect test (`project_config_before_redirect_20261123_143321.json` exists), so the block may be a test artifact rather than a live defect. The cause was **not** re-established in this checkpoint because running a scan was out of scope.

**Impact:** P0-1 has schedule risk. The first implementation task must reproduce and diagnose this before building on top of it.

### F-11 — Minor configuration-key mismatch in document metadata (VERIFIED)

`_make_uat_sections` and `_make_web_guide_sections` read `project.get("website_url") or project.get("web_url")`, but `project_config.json` stores `base_url`. The value silently falls back to `pages[0].page_url`.

**Impact:** cosmetic today; wrong "Alamat Website" if a report has pages in a non-canonical order.

### F-12 — Cosmetic defect in menu 12 (VERIFIED, out of scope)

`agent.py:1277-1334` contains literal `\\n` inside `print(...)` strings, so the Test Run menu prints `\n` instead of newlines. Reported here only; not fixed in this checkpoint.

---

## 7. Gaps and Root Causes

For each critical gap: what is broken, where, why it is not integrated, the dependency, the smallest architecturally-correct fix, and how to verify the fix.

### G-01 (P0) — Scenario stage has no input

- **Broken:** menu 13 aborts because no `unified_qa` report exists.
- **Where:** `agent.py:1360-1369`.
- **Why not integrated:** the generator contract was written against the unified report only; no fixture or project was ever run end-to-end after U5.
- **Dependency:** Stage 2 (discovery + frontend + generic UAT) and a valid authorization.
- **Smallest correct fix:** do not change the generator. Produce the missing artifact by running menu 11 → menu 10 against `LOCAL_SCANNER_TEST` (`http://127.0.0.1:8000/`). Only if the scan reproduces `Blocked` / `Access Restricted`, fix the guard that stopped it (diagnose from `stopped_reason` in the report).
- **Verify:** `reports/unified_qa_*.json` exists; `result.website_discovery.pages` has ≥ 5 entries; menu 13 prints the page count instead of aborting.

### G-02 (P0) — Execution results never reach the UAT document

- **Broken:** UAT section 3 is a hardcoded placeholder; `TBD-001` is always emitted.
- **Where:** `modules/documentation_generator.py:74-124`, `_report_result` at line 48, `generate_document_draft` at line 251.
- **Why not integrated:** the document generator predates U3/U4 and reads only `generic_uat`; `test_run` reports are written by `report_manager` but never read back.
- **Dependency:** Stage 5 (a persisted run with real results).
- **Smallest correct fix:** add a `_latest_test_run(records)` helper that returns the newest `inspection_type == "test_run"` result (or the newest `qa_tests/runs/*.json`), then replace the placeholder rows in `_make_uat_sections` with one row per executed case: `test_case_id`, module/category, title, steps summary, expected result, mapped status. Map `skipped → "Not Tested"`, `needs_review → "Needs Review"`, `passed/failed/blocked` unchanged (all already valid in `_ALLOWED_STATUSES`). Keep `unverified_sections` only for genuinely unobserved areas (member/CMS).
- **Verify:** generated UAT contains no `TBD-001`; row count equals run `summary.total`; status counts equal run summary; unit test with a synthetic run fixture.

### G-03 (P0) — No review/approval gate

- **Broken:** every stored case is sent to the run; `needs_review` is silently skipped.
- **Where:** `core/test_case_model.py` (model), `agent.py:1302` (run creation), `core/test_run_manager.py:322` (skip logic).
- **Why not integrated:** review was encoded as `AutomationStatus`, which is an execution property produced by the generator, not a human decision.
- **Dependency:** G-02 (results must exist to review), Stage 3.
- **Smallest correct fix:** add `review_status` (`pending` / `approved` / `rejected`), `reviewed_by`, `reviewed_at`, `review_note` to `TestCase` with a backward-compatible default of `pending`; add `set_test_case_review(...)` to the store; add a "Review Test Cases" action that lists pending cases and records approve/reject; change `run_test_run_menu` to select `review_status == approved and automation_status == executable`. Do not add a web UI.
- **Verify:** a case generated as `executable` but not reviewed is excluded from the run; after approval it is included; `qa_tests/test_cases.json` shows reviewer and timestamp; run JSON `test_case_ids` matches the approved set.

### G-04 (P0) — Execution has no authorization preflight

- **Broken:** menu 12 can launch a browser against the project base URL without any authorization record.
- **Where:** `agent.py:1277` (`run_test_run_menu`), `core/test_run_manager.py:290` (`execute_test_run`).
- **Why not integrated:** U4 was implemented as a test-management feature; the authorization guard was added later for menus 4–6 only.
- **Dependency:** `core/authorization_manager.validate_authorization` (already exists).
- **Smallest correct fix:** call `_project_authorization_allowed(config)` at the top of `run_test_run_menu` after `load_scanner_config`, and fail closed in `execute_test_run` when a `require_authorization` flag is passed (default true for the menu, false for unit tests). Reuse the existing `["frontend", "read_only"]` scope check.
- **Verify:** without a valid authorization, menu 12 prints `[BLOCKED]` and creates no run; with a valid one, the run proceeds; log contains a sanitized authorization preflight entry.

### G-05 (P0) — No persistent profile / session reuse

- **Broken:** every launch is a fresh ephemeral context; a manual login cannot be reused.
- **Where:** `core/test_execution_engine.py:168-176`; same pattern in the four scanner modules.
- **Why not integrated:** the engine was designed for anonymous read-only checks; the session requirement was added to the project rules later.
- **Dependency:** G-04, `core/path_safety.py` for profile path containment.
- **Smallest correct fix:** in the execution engine only (scanners can stay ephemeral for the demo), replace `launch()` + `new_context()` with `launch_persistent_context(user_data_dir=<project>/browser_profile/<profile_name>, headless=<env default>)`; create the directory with the same path-safety check used for evidence; never copy a profile between projects; never log cookies or storage state. Expose a `headless=False` option so the operator can log in manually once and reuse the session on the next run.
- **Verify:** profile directory is created under the project and not under the repo; a second run against a site that requires login keeps the session (checked manually, not in logs); `grep` of logs/reports for `cookie|token|session` finds only redaction keywords; two projects get two distinct profile directories.

### G-06 (P0) — Document lifecycle deadlock

- **Broken:** a draft with review flags cannot be versioned or approved; DOCX requires approval.
- **Where:** `core/document_manager.py:263-268` and `301-304`; `core/docx_renderer.py:106`; `agent.py:1263-1264`.
- **Why not integrated:** versioning and approval were designed for a one-shot "perfect draft" flow, which real review never produces.
- **Dependency:** none.
- **Smallest correct fix:** allow `create_version` from any non-`APPROVED` status while keeping the immutable history and the rule that an approved version cannot be modified (a new version is created instead). Keep the approval gate for DOCX export, but allow approval when the only remaining unverified items are explicitly marked `not_applicable` by the reviewer (add a `resolved_unverified` list or a per-section `verified` flag). Minimal demo variant: scope the document so the unverified list is legitimately empty for the website-only target.
- **Verify:** create draft with one unverified section → `create_version` succeeds and produces v2; approve v2 after resolving the flag; DOCX export succeeds; approved v1 remains byte-identical.

### G-07 (P0) — Website User Guide has no real content

- **Broken:** the guide is a skeleton with "belum diverifikasi".
- **Where:** `modules/documentation_generator.py:165-207`.
- **Why not integrated:** discovery exposes only aggregate DOM counts; no navigation hierarchy or per-page purpose is available to the generator.
- **Dependency:** Stage 2 (discovery), evidence.
- **Smallest correct fix:** extend `_make_web_guide_sections` to iterate `discovery.pages` and emit one section per page containing: page title/URL, navigation path (from the discovered nav labels, if present), observed headings, observed interactive elements, and the verified screenshot. Keep an explicit "langkah penggunaan belum diverifikasi" line only for pages where no interaction was executed. Do not invent steps.
- **Verify:** guide contains one section per discovered page; every page has a screenshot or an explicit "no evidence" note; no sentence claims an action that was not executed.

### G-08 (P1) — Four output types are three

- **Broken:** Website UAT and CMS UAT are indistinguishable.
- **Where:** `core/document_content_model.py:13`; `document_manager._validate_type`.
- **Why not integrated:** the model predates the CMS decision.
- **Dependency:** CMS design (U6).
- **Smallest correct fix:** add an explicit `target_scope` (`web` / `cms`) to document metadata and a `UAT_CMS` type with a migration mapping `UAT → UAT_Web` for new documents. Keep `UAT` readable for existing files.
- **Verify:** `list_documents(project, "UAT_Web")` and `"UAT_CMS"` return disjoint sets; existing `UAT` documents still load.

### G-09 (P1) — No CMP catalog mapping

- **Broken:** discovery cannot say which of CMP-001..057 exists on a page.
- **Where:** `modules/website_discovery.py`, `modules/generic_uat_inspection.py`.
- **Why not integrated:** the catalog was implemented in the fixture for the playground demo, never ported to Python.
- **Dependency:** a canonical catalog definition shared by fixture and engine.
- **Smallest correct fix:** extract the catalog definition (id, name, selector/detection rule) into a single Python module, use it in discovery to emit `detected_components` with confidence, and keep "Not Detected" only when the page was fully inspected.
- **Verify:** a page with a known carousel yields `CMP-xxx detected`; a page without one yields `Not Detected` only if the inspection completed; no page reports all 57 by default.

### G-10 (P2) — CMS outputs and CMS report type

- **Broken:** CMS guide is permanently BLOCKED; `cms_exploration` is not an allowed report type.
- **Where:** `modules/documentation_generator.py:210-248`; `core/report_manager.py`.
- **Why not integrated:** no CMS exists (`local_test_site/` has no CMS).
- **Dependency:** U6 CMS build.
- **Smallest correct fix:** when the CMS exists, add `cms_exploration` to the report whitelist and a CMS inspection module mirroring `generic_uat_inspection`.
- **Verify:** post-demo only.

---

## 8. Prioritization

### P0 — Demo mandatory (4 Dec)

| ID | Item | Owner stage | Est. |
| --- | --- | --- | --- |
| P0-1 | One successful Unified QA run on the local playground, producing a real `unified_qa` report | 1–2 | 0.5 d |
| P0-2 | Rule-based scenario generation from that report | 3 | 0.25 d |
| P0-3 | Review gate (model + menu + run filter) | 4 | 1 d |
| P0-4 | Execution authorization preflight + persistent per-project profile | 5 | 1 d |
| P0-5 | UAT populated from Test Run results | 7 | 1 d |
| P0-6 | Document lifecycle fix (versioning + approval) | 7 | 0.5 d |
| P0-7 | Website User Guide from discovery | 8 | 0.75 d |

### P1 — If time permits (before or shortly after demo)

| ID | Item |
| --- | --- |
| P1-1 | Evidence → document linkage per test case (screenshots in UAT rows) |
| P1-2 | CMP-001..057 detection in the Python engine (single catalog source) |
| P1-3 | Runtime traceability report (case → evidence → document section → CMP) |
| P1-4 | `target_scope` on documents (Website vs CMS UAT separation) |
| P1-5 | Fix `base_url` key mismatch in document metadata |
| P1-6 | Run history UI improvements; fix literal `\n` in menu 12 |

### P2 — Post-demo

| ID | Item |
| --- | --- |
| P2-1 | CMS UAT and CMS User Guide (requires CMS) |
| P2-2 | `cms_exploration` report type + CMS inspection module |
| P2-3 | Security Assessment module (separate scope, optional) |
| P2-4 | n8n integration (optional, never a dependency) |
| P2-5 | Full 57-category behavioral verification |

---

## 9. Implementation Plan to 4 December

Assumptions: one developer, local playground as the demo site, no external scans, no CMS. Each work item is independently verifiable and reuses existing modules.

### W1 — Demo fixture and baseline run (P0-1) — 0.5 day

- **Goal:** produce a real `unified_qa` report for `LOCAL_SCANNER_TEST`.
- **Steps:** start `local_test_site/playground_server.py` (loopback 8000); confirm project config `base_url = http://127.0.0.1:8000/`; create authorization via menu 11 (`frontend`, `read_only`, future expiry); run menu 10.
- **Files to change:** none expected. If the scan reproduces `Blocked` / `Access Restricted`, diagnose `stopped_reason` and fix the guard in `modules/frontend_scanner.py` or `core/playwright_request_guard.py` — treat as a P0 bug.
- **Acceptance:** `reports/unified_qa_*.json` exists with `website_discovery.pages` ≥ 5, `generic_uat.pages` ≥ 5, and no secret values.
- **Verify:** read the JSON keys and counts; confirm no `cookie`/`token` strings.
- **Risk:** medium (F-10). Mitigation: timebox diagnosis to half a day; fallback is `AUTH_TEST_20261120` or a fresh minimal fixture.

### W2 — Rule-based scenario generation (P0-2) — 0.25 day

- **Goal:** populate `qa_tests/test_cases.json` from the W1 report.
- **Steps:** menu 13 → mode 1; inspect generated cases and statuses.
- **Files:** none expected; adjust `core/test_scenario_generator.py` only if the `SimpleNamespace` shape mismatches.
- **Acceptance:** ≥ 8 cases; page-load/navigation cases `executable`; broken-link/image/accessibility cases `needs_review`.
- **Verify:** read `qa_tests/test_cases.json`; counts per category/status.

### W3 — Review gate (P0-3) — 1 day

- **Files:** `core/test_case_model.py` (fields + `set_test_case_review`), `core/test_run_manager.py` (run filter), `agent.py` (review action + run selection), `tests/test_test_run_manager.py` (extend).
- **Acceptance:** pending case excluded; approved case included; reject recorded with reason; no schema break for old stores (none exist).
- **Verify:** unit test + manual menu walkthrough; assert run `test_case_ids`.

### W4 — Execution safety and session (P0-4) — 1 day

- **Files:** `agent.py` (preflight), `core/test_run_manager.py` (`require_authorization`), `core/test_execution_engine.py` (`launch_persistent_context`, profile path), `core/path_safety.py` (profile containment helper), `tests/test_test_execution_engine.py`.
- **Acceptance:** no authorization → BLOCKED, no run file; valid authorization → run; profile under `<project>/browser_profile/`; second run reuses the profile; no secrets in logs/reports.
- **Verify:** negative/positive tests; directory inspection; log grep.

### W5 — UAT from execution results (P0-5) — 1 day

- **Files:** `modules/documentation_generator.py` (`_latest_test_run`, `_make_uat_sections`), `tests/test_documentation_generator.py`.
- **Acceptance:** one row per executed case with real status; no `TBD-001`; summary counts match the run; unverified list limited to member/CMS.
- **Verify:** generate, preview, compare with run JSON; unit test with a synthetic run.

### W6 — Document lifecycle fix (P0-6) — 0.5 day

- **Files:** `core/document_manager.py` (`create_version` guard, approval rule), `agent.py` (approval messaging), `tests/test_document_manager.py`.
- **Acceptance:** draft → v2 works; approval blocked only by genuinely unresolved items; DOCX export works on approved version; history immutable.
- **Verify:** unit tests for both paths; manual export.

### W7 — Website User Guide (P0-7) — 0.75 day

- **Files:** `modules/documentation_generator.py` (`_make_web_guide_sections`), possibly `modules/website_discovery.py` (expose nav labels/headings), `tests/test_documentation_generator.py`.
- **Acceptance:** one section per discovered page with URL, nav path (if observed), headings, interactive elements, evidence; no invented steps.
- **Verify:** preview + reviewer read-through; compare section count with page count.

### W8 — Dry run and freeze (0.5 day, 4 Dec morning)

- **Steps:** clean launcher start; full walkthrough 11 → 10 → 13 → review → 12 → 7; generate both documents; export DOCX; capture screenshots; freeze code.
- **Acceptance:** the full flow completes without editing JSON by hand; no P0 defect open.

### Schedule

| Date | Work |
| --- | --- |
| 2 Dec | W1 (morning), W2 (midday), W3 start |
| 3 Dec | W3 finish, W4, W5 start |
| 4 Dec AM | W5 finish, W6, W7, W8 dry run |
| 4 Dec PM | Demo |

P1 items are explicitly **not** scheduled before the demo. If W1 or W4 overruns, drop P1 entirely and reduce the User Guide to page inventory + evidence (already acceptable as a conservative guide).

---

## 10. Acceptance Criteria for the 4 December Demo

The demo is acceptable only if all of the following are true:

1. From a clean launcher start, the operator completes `menu 11 → 10 → 13 (rule-based) → review → 12 → 7` in one session without editing project JSON or DataRoot by hand.
2. A `unified_qa` report exists for the demo project with at least five discovered pages, and it contains no credentials, cookies, tokens, or session identifiers.
3. At least eight test cases are generated; at least one is explicitly approved by a reviewer and executed; the rest are visibly `pending` or `rejected`, not silently skipped.
4. The Website UAT draft contains one row per executed case with its real status (`Passed`, `Failed`, `Blocked`, `Not Tested`, `Needs Review`), no `TBD-001` placeholder, and a summary whose counts equal the Test Run summary.
5. The Website User Guide draft contains one section per discovered page with URL, observed navigation/headings/elements, and verified evidence; it contains no instruction that was not actually observed.
6. Both documents render in A4 preview; DOCX export succeeds for at least the UAT after approval.
7. The authorization negative path is demonstrable: with authorization revoked, execution is refused before any request.
8. CMS UAT and CMS User Guide are presented as roadmap items, not demo outputs.
9. No CAPTCHA, Cloudflare, WAF, stealth, or fingerprint-masking behavior is introduced.

---

## 11. Risks and Dependencies

| Risk | Likelihood | Impact | Mitigation |
| --- | --- | --- | --- |
| Local playground scan reproduces `Blocked` / `Access Restricted` (F-10) | Medium | High (blocks W1) | Diagnose first; timebox 0.5 d; fallback fixture |
| W3 + W4 overrun (model change + Playwright persistent context) | Medium | High | Implement W3 fields with defaults; keep W4 scoped to the execution engine only |
| Persistent context behaves differently headless | Medium | Medium | Default headless, opt-in headed login; verify manually |
| Document approval still blocked by legitimate unverified member flows | High | High | W6 resolves it; fallback: scope the demo UAT to guest pages and mark member "Not Applicable" |
| Ollama unavailable on demo machine | Medium | Low | Demo mode 1 (rule-based); AI is not a dependency |
| CMS scope creep | Low | High | CMS explicitly P2; refuse CMS work before 4 Dec |
| Secret leakage into documents/logs | Low | High | Existing redaction in `report_manager`/`document_manager`; add a pre-demo grep check |

Dependencies summary: W1 → W2 → W3 → W4 → W5; W6 independent; W7 depends on W1. P1 items depend on the P0 chain but are not required for the demo.

---

## 12. What Could Not Be Verified

| Item | Reason | Impact |
| --- | --- | --- |
| Live behavior of the local playground scan | Running a scan was out of scope for this checkpoint | W1 schedule risk (F-10) |
| Full 57-category behavioral verification | No production crosswalk; catalog is fixture-only | Any coverage claim beyond discovery is unsupported |
| Test suite results (545/0/3) | Not re-run | Counts remain REPORTED |
| CMS outputs | No CMS exists | CMS UAT / CMS User Guide remain roadmap |
| Cloudflare/WAF/403 behavior against a real external site | Out of scope; security controls must not be bypassed | External-site demo is not validated |
| Second-laptop clean install | Not available | Installer portability remains UNKNOWN |
| Symlink behavior on Windows | Previously blocked by WinError 1314 | Path-safety edge cases remain UNKNOWN |
| `generic_uat_inspection.py` and `authentication_discovery.py` beyond the inspected sections | Partial reads | Findings about them are limited to the observed code paths |

---

## 13. Confirmation: No Source, Config, or DataRoot Changes

This checkpoint performed **read-only** operations only:

- No source file, test file, or configuration file was created, edited, or deleted.
- No DataRoot file was created, edited, moved, or deleted.
- No scan, browser launch, test suite, server, or external request was executed.
- No commit, push, reset, or other Git state-changing command was run.

Verification performed at the end of the checkpoint:

- `git status --porcelain` → 58 entries (13 modified, 45 untracked), identical to the start of the checkpoint.
- Repository-wide mtime scan for files modified after 2026-12-01 12:00 (excluding `.git`, `backups`, `test-results`, `__pycache__`) → **no files**.
- DataRoot mtime scan for files modified after 2026-12-01 12:00 → **no files**.

The only file written by this checkpoint is this document.

---

## 14. Final Checkpoint Status

**PASS WITH WARNINGS**

Why not a clean PASS:

- All ten pipeline stages were inspected and each status is backed by a cited file/line or DataRoot observation.
- All critical gaps have an identified root cause, a named file, a smallest correct fix, and a verification method.
- P0/P1/P2 are separated, and the implementation plan is directly executable.
- No source/config/DataRoot change and no fabricated scan/test result.

Why warnings:

- Runtime behavior of the demo fixture could not be verified (scan execution was out of scope), and the existing `LOCAL_SCANNER_TEST` frontend reports include `Blocked` / `Access Restricted`, which introduces real schedule risk for P0-1.
- Two modules (`generic_uat_inspection.py`, `authentication_discovery.py`) were inspected only in part; their findings are limited to the observed sections.
- CMS outputs cannot be assessed beyond "not implemented".

**Most urgent P0 findings**

1. **P0-1:** no `unified_qa` report and no persisted test cases exist for any project — the scenario stage has no input.
2. **P0-2:** the UAT generator ignores Test Run results and emits `TBD-001` placeholders — the demo document would not be a real result document.
3. **P0-3:** no review/approval gate exists between generation and execution.
4. **P0-4:** execution bypasses authorization and uses ephemeral browser contexts — no authorized session reuse, contrary to the project security rules.
5. **P0-5:** the document lifecycle deadlocks (approval requires zero unverified sections; a new version requires prior approval) — no DOCX deliverable is reachable from a realistic draft.

**Next implementation checkpoint:** `AI_QA_Assistant_CHECKPOINT_2026-12-03_DEMO_INTEGRATION_2` — implement P0-1 through P0-4 (W1–W4), verify with a real run, and report the exact run/report artifacts produced.
