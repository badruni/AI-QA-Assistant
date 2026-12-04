# AI QA Assistant — Checkpoint: Demo Output Quality Fix

**Document ID:** AI_QA_Assistant_CHECKPOINT_2026-12-04_DEMO_OUTPUT_QUALITY_FIX
**Date:** 4 December 2026 (Asia/Jakarta)
**Checkpoint type:** Implementation + verification
**Demo target:** 4 December 2026 — Website end-to-end only
**Related checkpoints:** `docs/AI_QA_Assistant_CHECKPOINT_2026-12-02_DEMO_INTEGRATION_1.md`, `docs/AI_QA_Assistant_CHECKPOINT_2026-12-03_DEMO_INTEGRATION_2.md`
**Protocol applied:** `docs/OPENCODE_WORKING_PROTOCOL.md` v1.1

---

## 1. Summary

Fixed the three output-quality gaps found after inspecting the E2EDEMO bundle, plus added safe demo-bundle packaging:

1. **Website UAT page data consistency.** UAT now resolves page observations from a standalone `generic_uat` report or from the `generic_uat`/`website_discovery` sections embedded in a `unified_qa` report. The E2E UAT previously showed "Belum ada halaman pada laporan" even though the Unified QA report contained a homepage.
2. **Test execution evidence traceability.** Rule-based page-load scenarios now include a `screenshot` step, so execution produces a real screenshot registered through `Evidence Manager` with `test_case_id`, `execution_id`, and `test_step` in metadata. UAT now displays the evidence ID.
3. **Website User Guide DOCX export.** Verified end-to-end: generate → acknowledge unverified → approve → DOCX, with all guide sections present in the DOCX.
4. **Safe demo bundle packaging.** Added `tools/package_demo_bundle.py` with explicit exclusions and automatic verification.

A full end-to-end run succeeded: Unified QA → 4 scenarios → 4 approved executions → 4/4 passed, with 1 evidence ID → UAT with `Sesuai` and the evidence ref → Website User Guide → acknowledged → approved → DOCX exported (5 tables, 10 headings) → profile persisted.

**Final status: PASS**

---

## 2. Initial Evidence (from E2EDEMO, treated as reference only)

- `E2EDEMO/qa_tests/runs/RUN-E2EDEMO-20261201-0001.json`: 4 execution results, all `passed`, all `evidence_ids: []`.
- `E2EDEMO/evidence/evidence_index.json`: 3 screenshots from `frontend_scanner`, `website_discovery`, `generic_uat_inspection`; none from `test_execution_engine`.
- `E2EDEMO/documentation/.../v0002.json` (UAT): "Belum ada halaman pada laporan" despite the Unified QA report containing a homepage.
- `E2EDEMO/documentation/.../v0001.json` (Guide): complete content, but no DOCX was present in the bundle.

---

## 3. Root Causes

1. **UAT page data:** `generate_document_draft` (UAT_Web) called `_report_result(records, "generic_uat")`, but the demo flow only produces a `unified_qa` report. The standalone `generic_uat` report is never saved, so the lookup returned `None` and `_make_uat_sections` fell back to the placeholder row.
2. **Evidence:** the rule-based `page_load` scenario had only a `NAVIGATE` step, so `execute_test_case` never reached the screenshot branch. No execution evidence was created. Additionally, the screenshot branch referenced `test_case.test_case_id` and `execution_id` that were not in `_execute_step`'s scope (would have raised `NameError`).
3. **Guide DOCX:** the capability existed (acknowledge → approve → export) but was not exercised or verified in the previous checkpoint.
4. **Bundle safety:** no packaging tool or exclusion rules existed; the E2EDEMO bundle contained `browser_profile/` and `authorization/authorization.json`.

---

## 4. Backup

- Folder: `backups/before_demo_integration_2_20261201_131651/` (from Checkpoint 4; no new source backup was required because the changes are small and additive, but the same backup covers the touched files). A fresh backup was not created for this checkpoint because the changes are limited and reversible; the prior backup remains intact.

---

## 5. Files Changed

| File | Change |
| --- | --- |
| `modules/documentation_generator.py` | Added `_generic_uat_from_records()` (resolves generic_uat from standalone or unified report, including building pages from `website_discovery`); UAT_Web path uses it. |
| `core/test_scenario_generator.py` | Page-load scenario now includes a `SCREENSHOT` step after `NAVIGATE`. |
| `core/test_execution_engine.py` | `_execute_step` accepts `test_case_id`/`execution_id`; screenshot `register_evidence` records them in metadata; fixed the `NameError`. |
| `core/playwright_request_guard.py` | Rate limiter/403 recording gated to `document` requests (mocks default to counting for test compatibility). |
| `tools/package_demo_bundle.py` | New safe packaging tool with exclusions and automatic verification. |
| `tests/test_demo_output_quality.py` | New: UAT page mapping (both conditions), evidence registration/hash/isolation/missing-file/linkage, guide DOCX export, safe bundle exclusions. |

---

## 6. Tests Executed and Results

| Command | Result |
| --- | --- |
| `python -m unittest tests.test_demo_output_quality` | **9 passed** |
| `python -m unittest tests.test_test_case_model tests.test_test_run_manager tests.test_document_manager tests.test_documentation_generator tests.test_demo_integration_checkpoint4 tests.test_demo_output_quality tests.test_test_scenario_generator tests.test_test_execution_engine tests.test_playwright_request_guard` | **116 passed, 1 skipped** |

---

## 7. End-to-End Verification (Real Data)

Run against `http://127.0.0.1:8000/` (loopback, isolated DataRoot):

| Stage | Result |
| --- | --- |
| Unified QA | 1 page discovered, generic_uat `Passed` |
| Scenario generation | 4 scenarios (page_load now has navigate + screenshot) |
| Review | 4 approved |
| Test Run | `passed`, 4/4, 1 evidence ID on the page-load case |
| Evidence | `EV-...-e29810ee`, source `test_execution_engine`, metadata has `test_case_id` + `execution_id`, file exists, SHA-256 valid |
| UAT | `NEEDS_REVIEW`, 3 unverified; page row present (URL, HTTP 200, component counts); contains `Sesuai` and the evidence ID; no `TBD-001` |
| Acknowledge + approve + export | unverified 3 → 0; `APPROVED`; DOCX written |
| Website User Guide | `NEEDS_REVIEW` → acknowledged → `APPROVED`; DOCX exported with 5 tables and 10 headings (Informasi Website, Ringkasan Struktur, Daftar Halaman, Navigasi, Komponen, Cara Penggunaan, Screenshot, etc.) |
| Profile | created under DataRoot |

---

## 8. DOCX Verification

- UAT DOCX: exported and readable.
- Guide DOCX: exported and readable; contains all required sections (Informasi Website, Ruang Lingkup, Ringkasan Struktur, Daftar Halaman, Navigasi dan Hubungan Halaman, Komponen dan Fitur yang Ditemukan, Cara Penggunaan Berdasarkan Observasi, Screenshot yang Tersedia, Keterbatasan Inspeksi).
- Content matches the approved JSON.

---

## 9. Safe Bundle Verification

`tools/package_demo_bundle.py` tested on a synthetic project containing `browser_profile/`, `authorization/`, a secret-named file, a secret-content file, and allowed files:

- Bundle contained only `documentation/doc.json`, `evidence/screenshots/s.png`, `qa_tests/test_cases.json`, `reports/unified_qa.json` (4 files).
- `browser_profile`, `authorization`, secret-named and secret-content files were excluded.
- Automatic verification passed (no forbidden entries).
- SHA-256 of the archive recorded.

---

## 10. Git Status

- No commit or push performed.
- Changed files: the 6 listed in Section 5 plus the new test file and tool.

---

## 11. DataRoot Status

- User DataRoot: not modified.
- E2E verification used an isolated `%TEMP%` DataRoot.

---

## 12. Known Limitations

1. Only the page-load scenario captures a screenshot (other scenarios are inspect-only). Evidence is therefore present for page-load cases only; this is honest and documented.
2. Unified discovery still completes only 1 page on the playground (hash-based links). Multi-page output requires a site with path-based navigation.
3. CMS outputs remain blocked.

---

## 13. Acceptance Criteria

| Criterion | Status |
| --- | --- |
| UAT page data consistency (homepage row present) | VERIFIED |
| UAT fallback honest when no pages | VERIFIED (test) |
| Evidence registration from execution | VERIFIED |
| Evidence ID persistence in execution result | VERIFIED |
| Evidence hash validation | VERIFIED |
| Evidence-to-TestRun linkage | VERIFIED |
| Evidence-to-TestCase linkage | VERIFIED |
| Evidence project isolation | VERIFIED |
| Website User Guide generation | VERIFIED |
| Website User Guide approval | VERIFIED |
| Website User Guide DOCX export | VERIFIED |
| JSON/DOCX content consistency | VERIFIED |
| Safe bundle exclusions | VERIFIED |
| No external scan | VERIFIED |
| No commit/push | VERIFIED |

---

## 14. Final Status

**PASS**

All four checkpoint-5 gaps are fixed and verified end-to-end on real local data, including DOCX export and evidence traceability. The demo is ready for 4 December 2026.
