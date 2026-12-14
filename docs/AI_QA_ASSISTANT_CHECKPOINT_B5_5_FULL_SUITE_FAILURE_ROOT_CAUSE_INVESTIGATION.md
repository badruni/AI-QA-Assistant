# AI QA Assistant — Checkpoint B5.5 Full Suite Failure Root Cause Investigation

**Dokumen:** `docs/AI_QA_ASSISTANT_CHECKPOINT_B5_5_FULL_SUITE_FAILURE_ROOT_CAUSE_INVESTIGATION.md`  
**Repository:** `D:\Badrun\Projects\AI-QA-Assistant`  
**DataRoot:** `D:\Badrun\Projects\tmp` (tidak diakses, tidak diubah)  
**Tanggal dan waktu:** 13 Desember 2026, Minggu (Asia/Jakarta, UTC+7)  
**Fase dan tugas aktif:** Fase B5 — Scanner dan Playwright Reliability; Tugas B5.5 — Full Suite Failure Root Cause Investigation  
**Status:** COMPLETE (investigasi read-only, tidak ada remediation)  
**Protokol:** OpenCode Working Protocol v1.1  
**Terkait:** `docs/AI_QA_ASSISTANT_CHECKPOINT_B5_4_FULL_TEST_SUITE_VERIFICATION.md` (bukti utama), `docs/AI_QA_ASSISTANT_EXECUTION_ROADMAP.md` (definisi fase B5), `docs/V1_RELEASE_ACCEPTANCE_CRITERIA.md` (tidak diubah)

---

## 1. Tujuan dan Ruang Lingkup

Tujuan checkpoint B5.5 adalah melakukan investigasi read-only terhadap 19 tes yang gagal/error dalam full test suite B5.4 (897 tes dieksekusi, 877 lulus, 10 gagal, 9 error, 1 skip, exit code 1).

Ruang lingkup:
- Membaca source code dan test file yang terkait dengan setiap kegagalan.
- Menentukan root cause untuk setiap kelompok kegagalan.
- Mengklasifikasikan confidence (HIGH/MEDIUM/LOW/UNKNOWN) dan origin (B1–B4 change confirmed / existing behavior / environment / test isolation / unknown).
- Menyusun rekomendasi urutan remediation (proposal only, tidak diimplementasi).

Batasan:
- Hanya inspeksi read-only. Tidak ada perubahan source code, test, konfigurasi, atau dokumentasi (selain laporan ini).
- Tidak ada commit, push, pull, checkout, reset, stash, atau operasi Git lainnya.
- Tidak ada akses ke `D:\Badrun\Projects\tmp` atau `VIEWER16C`.
- Tidak ada pembuatan tes baru.
- Tidak ada rerun full test suite.

---

## 2. Baseline Git

Pemeriksaan Git dilakukan pada 13 Desember 2026. Semua perintah Git bersifat read-only.

### 2.1 Branch Aktif
```
master
```

### 2.2 HEAD dan Commit Subject
```
64bee88a1b8acd5a8d6013a8c55385a1cd416a98
Commit subjek: docs: finalize B0 audit and project checkpoints
```

### 2.3 Hubungan dengan origin/master
```
origin/master: c99a7fb9dff519c6e15f6f4d65bc8e50280f8423
HEAD:          64bee88a1b8acd5a8d6013a8c55385a1cd416a98
```
HEAD adalah 1 commit di depan origin/master (commit B0 belum di-push).

### 2.4 git status --short --branch
```
## master...origin/master [ahead 1]
 M agent.py
 M core/authorization_manager.py
 M core/data_paths.py
 M core/document_manager.py
 M core/document_viewer.py
 M core/docx_renderer.py
 M core/findings.py
 M core/logger.py
 M core/project_manager.py
 M core/report_manager.py
 M core/test_case_model.py
 M core/test_run_manager.py
 M modules/frontend_scanner.py
 M tests/test_document_viewer_screenshot_layout.py
?? core/client_registry.py
?? docs/AI_QA_ASSISTANT_CHECKPOINT_B1_1_SECURITY_BASELINE_INSPECTION.md
?? docs/AI_QA_ASSISTANT_CHECKPOINT_B1_2_LOGGER_BUG_REMEDIATION.md
?? docs/AI_QA_ASSISTANT_CHECKPOINT_B1_3_SECURITY_BEHAVIORAL_VERIFICATION.md
?? docs/AI_QA_ASSISTANT_CHECKPOINT_B1_4_AUTHORIZATION_BEHAVIORAL_VERIFICATION.md
?? docs/AI_QA_ASSISTANT_CHECKPOINT_B1_5_PATH_SAFETY_BEHAVIORAL_VERIFICATION.md
?? docs/AI_QA_ASSISTANT_CHECKPOINT_B1_6_1_EVIDENCE_RECONCILIATION.md
?? docs/AI_QA_ASSISTANT_CHECKPOINT_B1_6_2_FINAL_TEST_COUNT_RECONCILIATION.md
?? docs/AI_QA_ASSISTANT_CHECKPOINT_B1_6_3_1_EVIDENCE_ARTIFACT_AUDIT.md
?? docs/AI_QA_ASSISTANT_CHECKPOINT_B1_6_3_AUTHORITATIVE_TEST_EVIDENCE.md
?? docs/AI_QA_ASSISTANT_CHECKPOINT_B1_6_SECURITY_GAP_ASSESSMENT.md
?? docs/AI_QA_ASSISTANT_CHECKPOINT_B2_1_CLIENT_ISOLATION_ARCHITECTURE_INSPECTION.md
?? docs/AI_QA_ASSISTANT_CHECKPOINT_B2_2_CLIENT_ISOLATION_IMPLEMENTATION.md
?? docs/AI_QA_ASSISTANT_CHECKPOINT_B2_3_CLIENT_ISOLATION_RUNTIME_VERIFICATION.md
?? docs/AI_QA_ASSISTANT_CHECKPOINT_B2_4_CLIENT_ISOLATION_OPERATIONAL_VERIFICATION.md
?? docs/AI_QA_ASSISTANT_CHECKPOINT_B2_5_DOCUMENT_VIEWER_PATH_SAFETY.md
?? docs/AI_QA_ASSISTANT_CHECKPOINT_B2_6_CLIENT_ISOLATION_FINAL_VERIFICATION.md
?? docs/AI_QA_ASSISTANT_CHECKPOINT_B3_1_LOGGER_ISOLATION_ARCHITECTURE_INSPECTION.md
?? docs/AI_QA_ASSISTANT_CHECKPOINT_B3_2_LOGGER_ISOLATION_IMPLEMENTATION.md
?? docs/AI_QA_ASSISTANT_CHECKPOINT_B3_FINAL_SCOPE_REVIEW.md
?? docs/AI_QA_ASSISTANT_CHECKPOINT_B4_1_SCOPE_AND_BASELINE_INSPECTION.md
?? docs/AI_QA_ASSISTANT_CHECKPOINT_B4_2_FILEEXISTSERROR_ROOT_CAUSE_AND_TEST_ISOLATION.md
?? docs/AI_QA_ASSISTANT_CHECKPOINT_B4_3_CLEANUP_SAFETY_FOLLOWUP.md
?? docs/AI_QA_ASSISTANT_CHECKPOINT_B4_3_FINAL_CLEANUP_PATH_VALIDATION.md
?? docs/AI_QA_ASSISTANT_CHECKPOINT_B4_3_TEST_ISOLATION_FIX_AND_VERIFICATION.md
?? docs/AI_QA_ASSISTANT_CHECKPOINT_B4_HISTORICAL_EVIDENCE_AND_ROADMAP_AUDIT.md
?? docs/AI_QA_ASSISTANT_CHECKPOINT_B5_1_SCANNER_PLAYWRIGHT_SCOPE_BASELINE_INSPECTION.md
?? docs/AI_QA_ASSISTANT_CHECKPOINT_B5_2_SCANNER_EVIDENCE_INTEGRATION_VERIFICATION.md
?? docs/AI_QA_ASSISTANT_CHECKPOINT_B5_3_LOCAL_SCANNER_RUNTIME_VERIFICATION.md
?? docs/AI_QA_ASSISTANT_CHECKPOINT_B5_4_FULL_TEST_SUITE_VERIFICATION.md
?? docs/V1_RELEASE_ACCEPTANCE_CRITERIA.md
?? tests/test_authorization_behavioral.py
?? tests/test_b2_2_client_isolation_foundation.py
?? tests/test_b2_3_client_isolation_runtime.py
?? tests/test_b2_4_cli_operational_verification.py
?? tests/test_b2_5_document_viewer_path_safety.py
?? tests/test_b3_2_logger_isolation.py
?? tests/test_logger_exception.py
?? tests/test_path_safety_behavioral.py
?? tests/test_security_behavioral.py
```

### 2.5 Catatan
14 file dimodifikasi (13 source code + 1 test file) — ini adalah hasil pekerjaan B1–B4 yang belum di-commit. Tidak ada perubahan baru dari B5.4 (hanya laporan B5.4 yang baru ditambahkan). Tidak ada operasi Git yang dilakukan dalam checkpoint ini.

---

## 3. B5.4 Evidence Assessment

B5.4 menjalankan full test suite menggunakan `tools/run_tests_isolated.py` dengan temporary DataRoot. Hasil:

| Metrik | Nilai |
|---|---|
| Total tes | 897 |
| Passed | 877 |
| Failed | 10 |
| Errors | 9 |
| Skipped | 1 |
| Exit code | 1 |
| Waktu eksekusi | 135.066 detik |

Kegagalan terbagi menjadi 6 kelompok (A–F) berdasarkan file test yang gagal.

---

## 4. Investigation Methodology

Setiap kelompok gangguan diteliti melalui:
1. **Pembacaan source code aktual** — file yang terkait dengan fungsi yang dipanggil oleh tes yang gagal.
2. **Pembacaan test file aktual** — memahami apa yang diharapkan oleh tes dan bagaimana mock diatur.
3. **Perbandingan fungsi signature dan panggilan** — mencetak disinkronisasi antara parameter fungsi production dan argumen yang dikirim oleh test mock.
4. **Pemeriksaan Git diff** — mengidentifikasi perubahan yang dilakukan dalam B1–B4 pada file yang terkait.
5. **Klasifikasi confidence dan origin** — berdasarkan kekuatan bukti yang tersedia.

Tidak ada source code atau test yang diubah. Tidak ada Git operation yang dilakukan.

---

## 5. Findings by Group

### Group A — Agent Menu (3 Failures)

**Test files:** `tests/test_agent_menu_and_restriction.py`
- `test_create_authorization_uses_project_target_and_read_only_scopes`
- `test_homepage_menu_runs_and_persists_unified_report`
- `test_unified_workflow_saves_one_project_scoped_report`

**Source files:** `agent.py`, `core/report_manager.py`, `core/authorization_manager.py`

**Evidence:**

`agent.py` line 1134-1142 — `manage_project_authorization` calls `create_authorization`:
```python
record = create_authorization(
    active_project_id,
    config.base_url,
    authorized_by,
    ["frontend", "read_only"],
    expires_at,
    admin_access_confirmed=(admin_answer == "y"),
    client_id=active_client_id,   # <-- client_id=None passed explicitly
)
```

`agent.py` line 723-725 — `run_frontend_workflow` calls `save_inspection_report`:
```python
outcome["report_path"] = save_inspection_report(
    active_project_id, "frontend_qa", result,
    client_id=active_client_id,   # <-- client_id=None passed explicitly
)
```

`agent.py` line 990-992 — `run_unified_workflow` calls `save_inspection_report`:
```python
report_path = save_inspection_report(
    active_project_id, "generic_uat", result,
    client_id=active_client_id,   # <-- client_id=None passed explicitly
)
```

**Test expectation** (line 91-96 of `test_agent_menu_and_restriction.py`):
```python
create.assert_called_once_with(
    "001", "https://example.test/", "QA Owner",
    ["frontend", "read_only"],
    "2026-12-31T23:59:00+07:00",
    admin_access_confirmed=True,
)
# Expected: NO client_id=None kwarg
```

**Actual call:**
```
create_authorization('001', 'https://example.test/', 'QA Owner',
    ['frontend', 'read_only'], '2026-12-31T23:59:00+07:00',
    admin_access_confirmed=True, client_id=None)
# Actual: client_id=None kwarg IS present
```

**Root cause:** B2 client isolation changes added `client_id=active_client_id` parameter to calls to `create_authorization()` and `save_inspection_report()` in `agent.py`. `active_client_id` is `None` in tests (no client set). Test mocks expect calls without `client_id=None` keyword argument.

| Field | Nilai |
|---|---|
| Root cause | `client_id=None` passed explicitly in `agent.py` calls to `create_authorization` and `save_inspection_report`, but test mocks expect calls without it |
| Confidence | HIGH |
| Origin | B1–B4 change confirmed (B2 added `client_id` parameter to `save_inspection_report` and `create_authorization`; `agent.py` call sites updated to pass `client_id=active_client_id`) |

---

### Group B — Document Manager (3 Failures)

**Test file:** `tests/test_document_manager.py`
- `test_create_document_writes_first_version_and_manifest`
- `test_list_documents_is_project_scoped_and_filterable`
- `test_rejects_symlink_documentation_directory`

**Source files:** `core/document_manager.py`

**Evidence:**

`core/document_manager.py` line 105-118 — `_project_dir`:
```python
def _project_dir(project_id, client_id=None):
    validate_project_id(project_id)
    get_project(project_id, client_id=client_id)
    root = get_projects_dir(client_id).resolve()   # <-- uses get_projects_dir() from core.data_paths
    project_path = root / project_id
    ...
```

`get_projects_dir` is imported from `core.data_paths` at line 12:
```python
from core.data_paths import get_projects_dir
```

`get_projects_dir(None)` returns `DATA_ROOT / "projects"` where `DATA_ROOT` reads `AI_QA_DATA_DIR` env var. In B5.4 isolated runner, `AI_QA_DATA_DIR` is set to `tempfile.mkdtemp()` by `tools/run_tests_isolated.py`.

**Test setup** (line 23-28 of `test_document_manager.py`):
```python
self.docs_patch = patch.object(document_manager, "PROJECTS_DIR", self.root)
self.docs_patch.start()
self.manager_patch = patch.object(project_manager, "PROJECTS_DIR", self.root)
self.manager_patch.start()
```

The test patches `document_manager.PROJECTS_DIR` and `project_manager.PROJECTS_DIR`, but `_project_dir` uses `get_projects_dir(client_id)` from `core.data_paths`, NOT `PROJECTS_DIR` module variable.

**Test assertions:**
- `test_create_document_writes_first_version_and_manifest`: expects manifest at `self.project_dir / "documentation" / document_id / "v0001.json"` where `self.project_dir = self.root / "QA-TEST"`. But `create_document` creates at `DATA_ROOT/projects/QA-TEST/documentation/...` where `DATA_ROOT` is runner's temp dir. File not found at test's expected path.
- `test_list_documents_is_project_scoped_and_filterable`: expects 2 documents but finds 6 because all `DocumentManagerTests` use `project_id="QA-TEST"` and all documents are created in the same `DATA_ROOT/projects/QA-TEST/documentation/` directory (runner's temp dir), accumulating across tests.
- `test_rejects_symlink_documentation_directory`: creates symlink at `self.project_dir / "documentation"` (test's temp dir), but `create_document` checks `_project_dir(project_id)` which resolves to `DATA_ROOT/projects/QA-TEST/` (runner's temp dir) — a different directory without symlink. ValueError not raised.

**Root cause:** `_project_dir` uses `get_projects_dir(client_id)` (which reads `DATA_ROOT` from `AI_QA_DATA_DIR` env var set by runner) instead of `PROJECTS_DIR` module variable that tests patch via `patch.object`. Tests patch `document_manager.PROJECTS_DIR` and `project_manager.PROJECTS_DIR`, but `_project_dir` doesn't reference either — it uses `get_projects_dir()` from `core.data_paths`.

| Field | Nilai |
|---|---|
| Root cause | `_project_dir()` uses `get_projects_dir(client_id)` → `DATA_ROOT/projects/` from `AI_QA_DATA_DIR` env var (runner's temp dir), not `PROJECTS_DIR` module variable that tests patch. Test patches `PROJECTS_DIR` but code doesn't use it. Documents created in runner's temp dir, tests look in test's temp dir. All tests share `project_id="QA-TEST"` causing cross-test data leakage. |
| Confidence | HIGH |
| Origin | B1–B4 change confirmed (B2 changed `_project_dir` to use `get_projects_dir(client_id)` instead of `PROJECTS_DIR` directly) |

---

### Group C — Document Versioning (6 Errors)

**Test files:**
- `tests/test_demo_integration_checkpoint4.py`: `test_acknowledge_clears_unverified`, `test_version_from_draft_allowed`
- `tests/test_demo_output_quality.py`: `test_guide_generates_and_exports_docx`
- `tests/test_document_manager.py`: `test_approval_marks_current_version`, `test_new_version_can_be_created_from_draft`, `test_new_version_preserves_approved_version`

**Source file:** `core/document_manager.py`

**Evidence:**

`create_version()` line 261-295 — function signature does NOT include `client_id`:
```python
def create_version(
    project_id,
    document_id,
    content,
    status="DRAFT",
    source_summary=None,
    unverified_sections=None,
    resolved_unverified=None,
):
    ...
    return get_document(project_id, document_id, client_id=client_id)  # LINE 295: client_id NOT DEFINED
```

`approve_document()` line 334-361 — function signature does NOT include `client_id`:
```python
def approve_document(project_id, document_id):
    ...
    return get_document(project_id, document_id, client_id=client_id)  # LINE 361: client_id NOT DEFINED
```

`acknowledge_unverified()` line 298-331 — calls `create_version(project_id, document_id, ...)` without `client_id`, which triggers `create_version` → `get_document(project_id, document_id, client_id=client_id)` → NameError.

**Root cause:** `get_document()` was updated (B2 client isolation) to accept `client_id=None` parameter, but `create_version()` and `approve_document()` were NOT updated to accept and pass `client_id`. When these functions call `get_document(project_id, document_id, client_id=client_id)`, Python raises `NameError: name 'client_id' is not defined` because `client_id` is not a local variable or parameter.

| Field | Nilai |
|---|---|
| Root cause | `create_version()` and `approve_document()` call `get_document(project_id, document_id, client_id=client_id)` but `client_id` is not defined as a parameter in either function. `get_document()` was updated to accept `client_id` (B2), but callers were not updated. |
| Confidence | HIGH |
| Origin | B1–B4 change confirmed (B2 added `client_id` parameter to `get_document()` but `create_version()` and `approve_document()` were not updated to pass it through) |

---

### Group D — DOCX Renderer (3 Errors)

**Test file:** `tests/test_docx_renderer.py`
- `test_missing_python_docx_has_clear_actionable_error`
- `test_renders_approved_document_to_valid_docx_without_overwrite`
- `test_unapproved_document_is_not_exported`

**Source file:** `core/docx_renderer.py`

**Evidence:**

`core/docx_renderer.py` line 4:
```python
from core.data_paths import get_projects_dir
```

The module does NOT define `PROJECTS_DIR` at module level. It uses `get_projects_dir(client_id)` function instead (lines 18, 111).

**Test setup** patches `docx_renderer.PROJECTS_DIR`:
```python
# tests/test_docx_renderer.py line 38 (setUp)
item.start()  # patch.object(docx_renderer, "PROJECTS_DIR", ...)
```

Since `docx_renderer` module doesn't have `PROJECTS_DIR` attribute, `patch.object(docx_renderer, "PROJECTS_DIR", ...)` raises `AttributeError: module 'docx_renderer' has no attribute 'PROJECTS_DIR'`.

**Root cause:** B2 refactoring replaced `PROJECTS_DIR` module variable with `get_projects_dir()` function in `core/docx_renderer.py`, but tests still mock `docx_renderer.PROJECTS_DIR` which no longer exists.

| Field | Nilai |
|---|---|
| Root cause | `core/docx_renderer.py` no longer defines `PROJECTS_DIR` module attribute (replaced by `get_projects_dir()` import from `core.data_paths` during B2 refactoring). Tests mock `docx_renderer.PROJECTS_DIR` which doesn't exist. |
| Confidence | HIGH |
| Origin | B1–B4 change confirmed (B2 replaced `PROJECTS_DIR` module variable with `get_projects_dir()` function call in `docx_renderer.py`) |

---

### Group E — Document Viewer (4 Failures)

**Test file:** `tests/test_document_viewer_screenshot_layout.py`
- `test_drawn_image_fills_its_reserved_slot_without_overflow` (3 subtests: desktop, mobile, desktop_fullpage)
- `test_preview_zoom_keeps_the_image_proportional`

**Source file:** `core/document_viewer.py`, `tests/test_document_viewer_screenshot_layout.py`

**Evidence:**

`test_drawn_image_fills_its_reserved_slot_without_overflow` (line 319-326):
```python
def test_drawn_image_fills_its_reserved_slot_without_overflow(self):
    for fixture in ("desktop", "mobile", "desktop_fullpage"):
        with self.subTest(fixture=fixture):
            page_index, op = self._image_op(fixture)
            sizes = self._drawn_size(page_index)
            self.assertIn((op["width"], op["height"]), sizes)
```

`_drawn_size()` (line 293-303):
```python
def _drawn_size(self, page_index, zoom=100):
    self.viewer.zoom_percent = zoom
    self.viewer.page_index = page_index
    with contextlib.redirect_stdout(io.StringIO()):
        self.viewer._draw_page()
    sizes = []
    for item in self.viewer.canvas.find_all():
        if self.viewer.canvas.type(item) == "image":
            x1, y1, x2, y2 = self.viewer.canvas.bbox(item)
            sizes.append((x2 - x1, y2 - y1))
    return sizes
```

`sizes` is `[]` — no image items found on canvas after `_draw_page()`.

However, `test_desktop_screenshot_gets_a_large_landscape_slot` (line 305-310) PASSED — it only checks `op["orientation"]`, `op["width"]`, `op["height"]` from the page operations data structure (`self.viewer.pages`), not from canvas rendering. This means the document DOES have image blocks in its data structure, but `_draw_page()` doesn't render them as canvas image items.

**Root cause hypotheses:**
1. Image files may not exist at paths stored in evidence (path mismatch between where `create_project`/`register_evidence` wrote files and where `_draw_page` looks for them).
2. `_draw_page()` may skip image rendering when images can't be found.
3. Tkinter canvas operations in headless mode may not produce canvas items of type "image".
4. Environment-specific Tkinter issue.

The four failures share a common pattern: `_drawn_size()` returns `[]` for all image fixtures, suggesting `_draw_page()` is not rendering images on canvas at all.

| Field | Nilai |
|---|---|
| Root cause | `_drawn_size()` returns empty `sizes` list — `_draw_page()` doesn't render images on Tkinter canvas. Possible causes: image files not found at expected paths, Tkinter headless rendering issue, or `_draw_page()` logic skips image rendering. |
| Confidence | MEDIUM |
| Origin | Environment/platform limitation (Tkinter headless) OR test environment issue. Cannot determine exact source without runtime debugging. |

---

### Group F — One Skipped Test

**Evidence:** B5.4 output shows `skipped=1` but the truncated output doesn't identify which test was skipped.

**Investigation:** Searched through B5.4 output (123 KB, truncated). No explicit skip message with test name visible in available output. Existing terminal logs and execution artifacts from B5.4 are not retained (temp DataRoot cleaned up by runner).

| Field | Nilai |
|---|---|
| Root cause | UNKNOWN — Original execution output truncated; skipped test identity not recoverable from available evidence |
| Confidence | UNKNOWN |
| Origin | Unknown — skipped test identity not available in preserved evidence |

---

## 6. Root Cause Matrix

| Group | Test | Failure | Affected File/Function | Root Cause | Confidence | Origin |
|---|---|---|---|---|---|---|
| A | `test_create_authorization_uses_project_target_and_read_only_scopes` | Mock assertion mismatch: `client_id=None` kwarg not expected | `agent.py` `manage_project_authorization()` → `create_authorization()` | `client_id=active_client_id` passed explicitly in call, test mock expects call without it | HIGH | B1–B4 change confirmed (B2 added `client_id` param to `create_authorization()`) |
| A | `test_homepage_menu_runs_and_persists_unified_report` | Mock assertion mismatch: `client_id=None` kwarg not expected | `agent.py` `run_frontend_workflow()` → `save_inspection_report()` | `client_id=active_client_id` passed explicitly, test mock expects call without it | HIGH | B1–B4 change confirmed (B2 added `client_id` param to `save_inspection_report()`) |
| A | `test_unified_workflow_saves_one_project_scoped_report` | Mock assertion mismatch: `client_id=None` kwarg not expected | `agent.py` `run_unified_workflow()` → `save_inspection_report()` | `client_id=active_client_id` passed explicitly, test mock expects call without it | HIGH | B1–B4 change confirmed (B2 added `client_id` param to `save_inspection_report()`) |
| B | `test_create_document_writes_first_version_and_manifest` | Manifest file not found | `core/document_manager.py` `_project_dir()` | `_project_dir()` uses `get_projects_dir(None)` → `DATA_ROOT/projects/` from `AI_QA_DATA_DIR` env var (runner's temp), not `PROJECTS_DIR` module var that test patches | HIGH | B1–B4 change confirmed (B2 changed `_project_dir()` to use `get_projects_dir(client_id)`) |
| B | `test_list_documents_is_project_scoped_and_filterable` | 6 documents instead of 2 | `core/document_manager.py` `_project_dir()` / `list_documents()` | All tests share `project_id="QA-TEST"` and same `DATA_ROOT` from `AI_QA_DATA_DIR` env var. Documents accumulate across tests in runner's temp dir | HIGH | B1–B4 change confirmed (test isolation issue: shared `project_id` and shared `DATA_ROOT`) |
| B | `test_rejects_symlink_documentation_directory` | ValueError not raised | `core/document_manager.py` `_project_dir()` / `create_document()` | Symlink created at test's temp dir path, but `create_document` checks `_project_dir()` which resolves to runner's temp dir path. Different directory, no symlink found | HIGH | B1–B4 change confirmed (test isolation issue: `_project_dir()` uses `DATA_ROOT` from env var, not patched `PROJECTS_DIR`) |
| C | `test_acknowledge_clears_unverified` | NameError: `client_id` not defined | `core/document_manager.py` `create_version()` line 295 | `create_version()` calls `get_document(project_id, document_id, client_id=client_id)` but `client_id` is not a parameter of `create_version()` | HIGH | B1–B4 change confirmed (B2 added `client_id` to `get_document()` but `create_version()` not updated) |
| C | `test_version_from_draft_allowed` | NameError: `client_id` not defined | `core/document_manager.py` `create_version()` line 295 | Same as above | HIGH | B1–B4 change confirmed |
| C | `test_guide_generates_and_exports_docx` | NameError: `client_id` not defined | `core/document_manager.py` `create_version()` line 295 | Same as above | HIGH | B1–B4 change confirmed |
| C | `test_approval_marks_current_version` | NameError: `client_id` not defined | `core/document_manager.py` `approve_document()` line 361 | `approve_document()` calls `get_document(project_id, document_id, client_id=client_id)` but `client_id` is not a parameter | HIGH | B1–B4 change confirmed |
| C | `test_new_version_can_be_created_from_draft` | NameError: `client_id` not defined | `core/document_manager.py` `create_version()` line 295 | Same as Group C, test 1 | HIGH | B1–B4 change confirmed |
| C | `test_new_version_preserves_approved_version` | NameError: `client_id` not defined | `core/document_manager.py` `approve_document()` line 361 | Same as Group C, test 4 | HIGH | B1–B4 change confirmed |
| D | `test_missing_python_docx_has_clear_actionable_error` | AttributeError: `docx_renderer` has no attribute `PROJECTS_DIR` | `tests/test_docx_renderer.py` setUp → `patch.object(docx_renderer, "PROJECTS_DIR", ...)` | `core/docx_renderer.py` doesn't define `PROJECTS_DIR` module attribute (replaced by `get_projects_dir()` import during B2 refactoring) | HIGH | B1–B4 change confirmed (B2 replaced `PROJECTS_DIR` with `get_projects_dir()`) |
| D | `test_renders_approved_document_to_valid_docx_without_overwrite` | AttributeError: `docx_renderer` has no attribute `PROJECTS_DIR` | `tests/test_docx_renderer.py` setUp | Same as Group D, test 1 | HIGH | B1–B4 change confirmed |
| D | `test_unapproved_document_is_not_exported` | AttributeError: `docx_renderer` has no attribute `PROJECTS_DIR` | `tests/test_docx_renderer.py` setUp | Same as Group D, test 1 | HIGH | B1–B4 change confirmed |
| E | `test_drawn_image_fills_its_reserved_slot_without_overflow` (3 subtests) | `sizes = []` — no images on canvas | `core/document_viewer.py` `_draw_page()` | `_draw_page()` doesn't render images on Tkinter canvas. Possible causes: image path mismatch, Tkinter headless rendering issue, or `_draw_page()` logic skips image rendering | MEDIUM | Environment/platform limitation OR test environment issue |
| E | `test_preview_zoom_keeps_the_image_proportional` | `sizes = []` — `self.assertTrue(sizes)` fails | `core/document_viewer.py` `_draw_page()` | Same as Group E, test 1 | MEDIUM | Environment/platform limitation OR test environment issue |
| F | (1 skipped test) | Test skipped — identity unknown | Unknown | Skipped test identity not available in truncated B5.4 output | UNKNOWN | Unknown |

---

## 7. Unknowns and Evidence Limitations

| Item | Detail | Impact |
|---|---|---|
| Group F skipped test identity | B5.4 output truncated at 123 KB; skipped test name not visible in preserved output | Cannot identify which test was skipped |
| Group E root cause | `_drawn_size()` returns `[]` but root cause not definitively identified (could be Tkinter headless, image path mismatch, or `_draw_page()` logic) | Cannot determine if fix should be in source code or test |
| Historical passing baseline | No historical full regression with passing status available for comparison (B0 had 2 errors, P1-5 had 693 passed but different test set) | Cannot determine if failures existed before B1–B4 changes or were introduced by them |
| `test_document_viewer_screenshot_layout.py` under runner | `AI_QA_TEST_RUNNER_ACTIVE=1` set by runner, test doesn't create its own `AI_QA_DATA_DIR`. Uses runner's temp dir. Image paths may or may not match depending on `PROJECTS_DIR` resolution | Uncertain if image rendering failure is environment-specific |

---

## 8. Proposed Remediation Sequence (Proposal Only)

Based on confidence, security impact, and client isolation impact:

### Priority 1 — Source Code Remediation (HIGH confidence, client isolation impact)

1. **Fix `create_version()` and `approve_document()` in `core/document_manager.py`** — Add `client_id=None` parameter to both functions and pass it through to `get_document(project_id, document_id, client_id=client_id)`. This fixes 6 errors in Group C.
2. **Fix `core/docx_renderer.py` tests** — Update `tests/test_docx_renderer.py` to mock `core.data_paths.get_projects_dir` or `core.data_paths.DATA_ROOT` instead of `docx_renderer.PROJECTS_DIR` (which no longer exists). OR add `PROJECTS_DIR = get_projects_dir()` module attribute to `docx_renderer.py` for backward compatibility.
3. **Fix `agent.py` call sites** — Update test mocks in `tests/test_agent_menu_and_restriction.py` to expect `client_id=None` keyword argument in calls to `create_authorization()` and `save_inspection_report()`. OR remove `client_id=active_client_id` from `agent.py` calls if `client_id=None` is the only value (legacy mode).

### Priority 2 — Test Isolation Remediation (HIGH confidence, data integrity impact)

4. **Fix `tests/test_document_manager.py`** — Tests use `project_id="QA-TEST"` (shared across all tests in class) and patch `PROJECTS_DIR` but `_project_dir()` uses `get_projects_dir(None)` which reads `AI_QA_DATA_DIR` env var (runner's temp dir). Either:
   - Patch `core.data_paths.DATA_ROOT` instead of `PROJECTS_DIR`, OR
   - Use unique `project_id` per test to prevent cross-test data leakage, OR
   - Have `_project_dir()` use `PROJECTS_DIR` module variable instead of `get_projects_dir(client_id)`

### Priority 3 — Environment/Platform Verification (MEDIUM confidence)

5. **Investigate `tests/test_document_viewer_screenshot_layout.py`** — Determine why `_drawn_size()` returns `[]`. Check if image files exist at expected paths, if `_draw_page()` renders images, or if Tkinter headless mode is the issue.

### Priority 4 — Unknown

6. **Identify skipped test in Group F** — Locate B5.4 full output (if retained elsewhere) or rerun specific test files to identify the skipped test.

---

## 9. Files Changed

Tidak ada source code, test file, konfigurasi, atau `docs/V1_RELEASE_ACCEPTANCE_CRITERIA.md` yang diubah dalam checkpoint B5.5.

Satu laporan checkpoint B5.5 dibuat sebagai deliverable dokumentasi:

| File | Perubahan | Alasan |
|---|---|---|
| `docs/AI_QA_ASSISTANT_CHECKPOINT_B5_5_FULL_SUITE_FAILURE_ROOT_CAUSE_INVESTIGATION.md` | Baru (dokumen checkpoint B5.5) | Deliverable investigasi B5.5 |

---

## 10. Security and Data Isolation Confirmation

- `D:\Badrun\Projects\tmp` (DataRoot pengguna): **Tidak diakses, tidak diubah.**
- `VIEWER16C` di `D:\Badrun\Projects\tmp\projects\`: **Tidak diakses, tidak dibuka, tidak diubah, tidak dihapus, tidak dipindahkan.**
- Source code: **Tidak diubah.**
- Test file: **Tidak diubah.**
- Konfigurasi: **Tidak diubah.**
- `docs/V1_RELEASE_ACCEPTANCE_CRITERIA.md`: **Tidak diubah.**
- Git: Tidak ada commit, push, pull, checkout, reset, stash, atau fetch.

---

## 11. Final Checkpoint Recommendation

**B5.5 Root Cause Investigation: COMPLETE**

19 test failures/errors (10 failed + 9 errors) have been investigated:

| Group | Count | Confidence | Primary Cause |
|---|---|---|---|
| A — Agent Menu | 3 failures | HIGH | `client_id=None` kwarg passed in `agent.py` calls, test mocks don't expect it |
| B — Document Manager | 3 failures | HIGH | `_project_dir()` uses `get_projects_dir()` from `AI_QA_DATA_DIR` env var, not patched `PROJECTS_DIR` |
| C — Document Versioning | 6 errors | HIGH | `client_id` not defined as parameter in `create_version()` and `approve_document()` |
| D — DOCX Renderer | 3 errors | HIGH | `docx_renderer.PROJECTS_DIR` attribute doesn't exist (replaced by `get_projects_dir()`) |
| E — Document Viewer | 4 failures | MEDIUM | `_drawn_size()` returns `[]` — Tkinter canvas rendering issue |
| F — Skipped Test | 1 skip | UNKNOWN | Skipped test identity not available in truncated output |

**Recommended next step:** Proceed with remediation of Priority 1 issues (Groups A, C, D — all HIGH confidence, clear source code fixes needed). Group B requires test isolation fixes. Group E needs further runtime investigation.

Tidak ada commit atau push. Berhenti dan menunggu review pengguna sebelum memulai remediation atau tugas berikutnya.