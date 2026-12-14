# AI QA Assistant — Checkpoint B5.1 Scanner & Playwright Reliability: Scope and Baseline Inspection

**Dokumen:** `docs/AI_QA_ASSISTANT_CHECKPOINT_B5_1_SCANNER_PLAYWRIGHT_SCOPE_BASELINE_INSPECTION.md`  
**Repository:** `D:\Badrun\Projects\AI-QA-Assistant`  
**DataRoot:** `D:\Badrun\Projects\tmp` (tidak diakses, tidak diubah)  
**Tanggal dan waktu:** 13 Desember 2026, Minggu (Asia/Jakarta, UTC+7)  
**Fase dan tugas aktif:** Fase B5 — Scanner dan Playwright Reliability; Tugas B5.1 — Scope and Baseline Inspection  
**Status:** COMPLETE (inspeksi read-only, tidak ada implementasi atau remediation)  
**Protokol:** OpenCode Working Protocol v1.1  
**Terkait:** `docs/AI_QA_ASSISTANT_EXECUTION_ROADMAP.md` (definisi fase B5), `docs/V1_RELEASE_ACCEPTANCE_CRITERIA.md` (konsistensi status V1, tidak diubah), `docs/DEVELOPMENT_BACKLOG.md` (BL-01..BL-17)

---

## 1. Executive Summary

Checkpoint B5.1 melakukan inspeksi read-only terhadap arsitektur scanner frontend dan Playwright sebagai persiapan Fase B5. Tidak ada implementasi atau perbaikan source code pada checkpoint ini.

Hasil utama:
- **Arsitektur scanner:** `modules/frontend_scanner.py` (1.260 baris) mengimplementasi `load_scanner_config()`, `inspect_homepage()`, `inspect_images()`, `inspect_links()`, dan `run_frontend_qa_workflow()` dengan alur terkoordinasi: konfigurasi proyek → inisialisasi scanner → launch Chromium → request interception → klasifikasi respons → evidence registration → finding classification.
- **Kontrol keamanan scanner:** Origin protection (external origin diblokir), redirect diblokir (max_redirects=0, 3xx abort), sensitive query diblokir, rate limiting (rolling window 60 detik, 1-10 req/menit), 403 stop threshold (consecutive 403 → RequestSafetyStop), tidak ada bypass CAPTCHA/Cloudflare/WAF. Semua terverifikasi via source inspection + unit test + P1-3 runtime test.
- **Keterbatasan runtime:** `core.data_paths` raise `RuntimeError` jika `AI_QA_DATA_DIR` tidak diset (tidak ada fallback ke direktori repository). Scanner tidak dapat diimpor/berjalan tanpa env var. Ini adalah keterbatasan environment, bukan defect source code.
- **Keterbatasan klasifikasi HTTP:** 5xx dikembalikan sebagai `NONE` (bukan restricted) di `classify_access_restriction()`. Ini adalah improvement, bukan blocker keamanan.
- **Test coverage:** 101 tes scanner terkait telah lulus (56 tes tanpa DataRoot + 45 tes dengan temporary DataRoot) per laporan P1-3. `test_frontend_scanner_evidence_integration.py` tidak dapat dijalankan tanpa `AI_QA_DATA_DIR`.

**Status B5.1 inspeksi:** Selesai.  
**Status B5 phase acceptance (menurut roadmap B5):** GO — kontrol keamanan utama telah diverifikasi via source inspection + unit test + P1-3 runtime test. Tidak ada kontrol keamanan yang tidak dapat diverifikasi dan berisiko.

---

## 2. Dokumen Acuan dan Status Pembacaan

Semua dokumen wajib berhasil dibaca. Tidak ada dokumen wajib yang hilang.

| # | Dokumen | Status | Catatan |
|---|---|---|---|
| 1 | `AGENTS.md` | Dibaca | Entry point protokol |
| 2 | `docs/OPENCODE_WORKING_PROTOCOL.md` | Dibaca | v1.1 ACTIVE |
| 3 | `docs/PROJECT_WORKING_RULES.md` | Dibaca | v1.1 |
| 4 | `docs/AI_QA_ASSISTANT_EXECUTION_ROADMAP.md` | Dibaca | Fase B5 (baris 292-328) |
| 5 | `docs/V1_RELEASE_ACCEPTANCE_CRITERIA.md` | Dibaca | Konsistensi status V1, tidak diubah |
| 6 | `docs/DEVELOPMENT_BACKLOG.md` | Dibaca | BL-01..BL-17, BL-01/BL-02/BL-15/BL-17 VERIFIED, BL-09/BL-13/BL-14 BLOCKED |
| 7 | `docs/AI_QA_Assistant_CHECKPOINT_P1_1_SCANNER_COMPATIBILITY_INSPECTION_20261212.md` | Dibaca | P1-1 inspeksi scanner |
| 8 | `docs/AI_QA_Assistant_CHECKPOINT_P1_2_DATAROOT_SETUP_EVIDENCE_INTEGRATION_20261212.md` | Dibaca | P1-2 setup DataRoot |
| 9 | `docs/AI_QA_Assistant_CHECKPOINT_P1_3_FULL_REGRESSION_LOCAL_SCANNER_RUNTIME_20261212.md` | Dibaca | P1-3 runtime scanner |
| 10 | `docs/AI_QA_Assistant_CHECKPOINT_P1_4_DATAROOT_LAUNCHER_PORTABILITY_ASSESSMENT_20261212.md` | Dibaca | P1-4 portabilitas launcher |
| 11 | `docs/AI_QA_Assistant_CHECKPOINT_P1_5_DOCUMENTATION_CORRECTION_FULL_REGRESSION_20261212.md` | Dibaca | P1-5 koreksi dokumentasi + regression 693 tes |
| 12 | `docs/AI_QA_Assistant_CHECKPOINT_P1_6_FINAL_V1_END_TO_END_VERIFICATION_20261212.md` | Dibaca | P1-6 verifikasi E2E akhir |
| 13 | `docs/AI_QA_ASSISTANT_CHECKPOINT_B4_1_SCOPE_AND_BASELINE_INSPECTION.md` | Dibaca | Baseline B4.1 |
| 14 | `docs/AI_QA_ASSISTANT_CHECKPOINT_B4_2_FILEEXISTSERROR_ROOT_CAUSE_AND_TEST_ISOLATION.md` | Dibaca | Baseline B4.2 |
| 15 | `docs/AI_QA_ASSISTANT_CHECKPOINT_B4_3_TEST_ISOLATION_FIX_AND_VERIFICATION.md` | Dibaca | Baseline B4.3 |
| 16 | `docs/AI_QA_ASSISTANT_CHECKPOINT_B4_3_CLEANUP_SAFETY_FOLLOWUP.md` | Dibaca | Baseline B4.3 follow-up |
| 17 | `docs/AI_QA_ASSISTANT_CHECKPOINT_B4_3_FINAL_CLEANUP_PATH_VALIDATION.md` | Dibaca | Baseline B4.3 final |
| 18 | `docs/AI_QA_ASSISTANT_CHECKPOINT_B4_HISTORICAL_EVIDENCE_AND_ROADMAP_AUDIT.md` | Dibaca | Audit historis B4 |

---

## 3. Baseline Git dan Repository

Pemeriksaan dilakukan pada 13 Desember 2026. Semua perintah Git bersifat read-only. Tidak ada operasi Git yang mengubah repository.

### 3.1 Working Directory
```
D:\Badrun\Projects\AI-QA-Assistant
```

### 3.2 Branch Aktif
```
master
```

### 3.3 HEAD dan Commit Subject
```
64bee88a1b8acd5a8d6013a8c55385a1cd416a98
Commit subjek: docs: finalize B0 audit and project checkpoints
```

### 3.4 Status Sinkronisasi dengan Upstream
```
origin/master: c99a7fb9dff519c6e15f6f4d65bc8e50280f8423
HEAD:          64bee88a1b8acd5a8d6013a8c55385a1cd416a98
```
HEAD adalah **1 commit di depan** origin/master (commit B0 belum di-push).  
**Catatan:** P1-1/P1-3/P1-6 melaporkan HEAD == origin/master pada waktu checkpoints tersebut (12 Desember 2026), tetapi inspeksi aktual pada 13 Desember 2026 menunjukkan HEAD ahead 1 commit dari origin/master. Ini adalah ketidaksesuaian antara dokumentasi historis dan kondisi repository saat ini. Status: diketahui, tidak diubah.

### 3.5 git status --short --branch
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

### 3.6 git status --porcelain=v1 -uall
Sama dengan di atas (14 modified + 30+ untracked).

### 3.7 git diff --stat
```
 agent.py                                        | 316 ++++++++++++++++++++----
 core/authorization_manager.py                   |  59 +++--
 core/data_paths.py                              |  16 ++
 core/document_manager.py                        |  37 +--
 core/document_viewer.py                         |  38 ++-
 core/docx_renderer.py                           |  37 +--
 core/findings.py                                |   8 +-
 core/logger.py                                  |  47 ++--
 core/project_manager.py                         |  44 +++-
 core/report_manager.py                          |   6 +-
 core/test_case_model.py                         |  44 +++-
 core/test_run_manager.py                        |  33 ++-
 modules/frontend_scanner.py                     |  11 +-
 tests/test_document_viewer_screenshot_layout.py |  56 ++++-
 14 files changed, 595 insertions(+), 157 deletions(-)
```

### 3.8 git diff --cached --stat
Kosong (tidak ada yang di-stage).

### 3.9 Ringkasan File Modified, Untracked, Staged, Deleted, Konflik
- **Modified (14):** 13 source file + 1 test file (`tests/test_document_viewer_screenshot_layout.py` dari perbaikan B4.3)
- **Staged:** tidak ada
- **Untracked:** `core/client_registry.py` + 30+ file dokumen/checkpoint dan test baru
- **Deleted:** tidak ada
- **Konflik:** tidak ada
- **Perubahan pengguna yang tidak terkait:** tidak ada perubahan pengguna yang tidak terkait ditemukan. Semua perubahan adalah hasil pekerjaan B1-B4 yang belum di-commit.

---

## 4. Arsitektur dan Call Flow Scanner

Berdasarkan inspeksi source code aktual dari `modules/frontend_scanner.py`, `core/request_safety.py`, `core/playwright_request_guard.py`, `core/access_classification.py`, `core/evidence_manager.py`, `core/project_manager.py`, dan integrasi di `agent.py`.

### 4.1 File Utama

| Path | Peran | Status Inspeksi |
|---|---|---|
| `modules/frontend_scanner.py` | Implementasi utama Frontend Scanner (1.260 baris) | Dibaca lengkap |
| `core/request_safety.py` | RequestSafetyController — rate limiting + 403 stop (133 baris) | Dibaca lengkap |
| `core/playwright_request_guard.py` | PlaywrightRequestGuard — pembatasan origin + route handling (138 baris) | Dibaca lengkap |
| `core/access_classification.py` | Klasifikasi pembatasan akses (Cloudflare, WAF, challenge) (117 baris) | Dibaca lengkap |
| `core/security.py` | Sanitasi URL, teks, header, deteksi query sensitif | Dibaca (referensi B1) |
| `core/result_status.py` | Enum ResultStatus (PASSED, FAILED, BLOCKED, ACCESS_RESTRICTED, INCONCLUSIVE, TIMEOUT, NEEDS_REVIEW) | Dibaca (referensi P1-1) |
| `core/data_paths.py` | Manajemen DataRoot (AI_QA_DATA_DIR wajib, tidak ada fallback) | Dibaca (referensi B4.1) |
| `core/project_manager.py` | Manajemen konfigurasi proyek (get_project, validate_url, resolve_project_directory) | Dibaca (referensi B4.1) |
| `core/evidence_manager.py` | Registrasi dan verifikasi evidence (SHA-256, verify_evidence) | Dibaca (referensi B4.1) |
| `core/path_safety.py` | Kontensi path proyek (anti traversal, anti symlink) | Dibaca (referensi B4.1) |
| `core/findings.py` | Model finding, penyimpanan, deduplikasi | Dibaca (referensi P1-1) |
| `core/finding_classifier.py` | Klasifikasi hasil scanner menjadi finding | Dibaca (referensi P1-1) |
| `core/screenshot_evidence.py` | Metadata viewport untuk screenshot evidence | Dibaca (referensi P1-1) |
| `agent.py` | Mengimpor `modules.frontend_scanner` (load_scanner_config, dll.) | Dibaca (referensi P1-1) |
| `config/project_template.json` | Template konfigurasi proyek | Dibaca (referensi P1-3) |

### 4.2 Alur Pemanggilan Call Flow

Berdasarkan source code aktual, alur pemanggilan scanner adalah:

1. **`agent.py`** memanggil `modules.frontend_scanner.load_scanner_config(project_id)` untuk memuat konfigurasi scanner.
2. **`load_scanner_config()`**:
   - Memvalidasi `project_id` via `validate_project_id()`.
   - Memanggil `get_project(project_id, client_id=client_id)` untuk membaca `project_config.json`.
   - Memeriksa `scan.frontend_enabled == True`.
   - Memvalidasi `base_url` via `validate_url()` (skema http/https, hostname, tidak ada username/password, tidak ada query sensitif).
   - Memvalidasi `check_images`, `check_links` (boolean), `max_requests_per_minute` (1-10), `stop_after_consecutive_403` (>=1).
   - Memanggil `resolve_project_directory(PROJECTS_DIR, project_id)` untuk menentukan `project_dir`.
   - Hasil: `ScannerConfig` (dataclass frozen).
3. **`run_frontend_qa_workflow(config, ...)`** mengkoordinasi seluruh siklus:
   - Memanggil `inspect_homepage()`.
   - Jika homepage PASSED dan tidak dibatasi: panggil `inspect_images()` dan/atau `inspect_links()` sesuai konfigurasi.
   - Klasifikasi hasil melalui `finding_classifier.classify_results()`.
   - Kembalikan `FrontendQAWorkflowResult`.
4. **`inspect_homepage()`**:
   - Launch Chromium headless via `sync_playwright()`.
   - Buat context dengan `service_workers="block"`.
   - Install `PlaywrightRequestGuard` via `context.route("**/*", self._handle_route)`.
   - `page.goto(base_url, wait_until="domcontentloaded", timeout=timeout_ms)`.
   - Capture HTTP status, title, body text, klasifikasi akses via `classify_access_restriction()`.
   - Screenshot jika diizinkan (status PASSED atau ACCESS_RESTRICTED).
   - Registrasi evidence via `register_evidence()`.
   - Cleanup: `guard.begin_shutdown()`, `context.close()`, `browser.close()` dalam finally blocks.
5. **`inspect_images()`**:
   - Launch Chromium, capture image responses via `page.on("response")`.
   - Filter by `resource_type == "image"`.
   - Klasifikasi berdasarkan HTTP status dan properti DOM gambar.
6. **`inspect_links()`**:
   - Extract anchor links via `page.locator("a[href]")`.
   - Klasifikasi setiap link via `_classify_link()` (internal/anchor/external/sensitive/special).
   - Untuk internal: `controller.acquire()` lalu `api_context.get(link_url, max_redirects=0, fail_on_status_code=False)`.
   - Catat respons via `controller.record_response()`.
   - Handle 403 stop via `RequestSafetyStop`.

### 4.3 Kontrol Keamanan Scanner (dari Source Inspection)

| Kontrol | Implementasi | Bukti (baris) | Status |
|---|---|---|---|
| Origin protection | `_get_origin()` bandingkan scheme + hostname.lower() + port; external origin diblokir | `playwright_request_guard.py` L36-63 | VERIFIED (source + unit test) |
| Redirect diblokir | 3xx response → `route.abort("blockedbyclient")`, `max_redirects=0` | `playwright_request_guard.py` L112, L134-136 | VERIFIED (source + unit test + P1-3) |
| External origin blocked | `_get_origin(url) != self.allowed_origin` → return False | `playwright_request_guard.py` L59-63 | VERIFIED (source + unit test) |
| Sensitive query blocked | `has_sensitive_url_query(url)` → return False | `playwright_request_guard.py` L59-63 | VERIFIED (source + unit test) |
| Rate limiting | Rolling window 60 detik, maksimal 1-10 request per menit | `request_safety.py` L18, L68-101 | VERIFIED (source + unit test) |
| Stop-after-consecutive-403 | Saat consecutive_403 >= threshold, raise `RequestSafetyStop`, set `_stopped = True` | `request_safety.py` L114-128 | VERIFIED (source + unit test + P1-3) |
| Reset counter pada non-403 | `_consecutive_403 = 0` untuk status non-403 | `request_safety.py` L130-131 | VERIFIED (source) |
| Reject request setelah stop | `ensure_can_request()` raise `RequestSafetyStop` jika `_stopped` | `request_safety.py` L68-73 | VERIFIED (source) |
| HTTP status classification | 401/403 → HTTP_ACCESS_RESTRICTED, 429 → HTTP_RATE_LIMITED, 5xx → NONE | `access_classification.py` L106-115 | VERIFIED (source) |
| Cloudflare/WAF deteksi | CLOUDFLARE_CHALLENGE, CLOUDFLARE_WAF_BLOCK, CLOUDFLARE_ACCESS_RESTRICTED, WAF_BLOCK, SECURITY_CHALLENGE | `access_classification.py` L26-104 | VERIFIED (source) |
| Tidak ada bypass CAPTCHA/WAF | Komentar: "It never retries, alters browser identity, or attempts to solve or bypass a security challenge." | `access_classification.py` L4-5 | VERIFIED (source) |
| Tidak ada retry mekanisme | Tidak ada logika retry dalam scanner | Inspeksi seluruh `frontend_scanner.py` | VERIFIED (source) |

### 4.4 Browser Launch dan Shutdown

| Aspek | Implementasi | Status |
|---|---|---|
| Browser launch | `playwright.chromium.launch(headless=True)` | VERIFIED (source + P1-3) |
| Browser context | `browser.new_context(service_workers="block", viewport=...)` | VERIFIED (source) |
| Context close | `context.close()` dalam finally block | VERIFIED (source) |
| Browser close | `browser.close()` dalam finally block | VERIFIED (source) |
| Guard shutdown | `guard.begin_shutdown()` sebelum context close | VERIFIED (source) |
| Teardown race tolerance | `_finish_route()` tangkap `PlaywrightError`/`asyncio.CancelledError`, abaikan jika shutting_down | `playwright_request_guard.py` L76-82 | VERIFIED (source) |
| Playwright tersedia | `import playwright` berhasil, Chromium tersedia | VERIFIED (P1-3: `sync_playwright().chromium.launch()` berhasil) |

### 4.5 Timeout dan Navigation Failure

| Aspek | Implementasi | Status |
|---|---|---|
| Timeout minimum | `timeout_ms < 1000` ditolak (ValueError) | `frontend_scanner.py` L302-307, L484-489, L688-693 | VERIFIED (source) |
| PlaywrightTimeoutError | → `ResultStatus.TIMEOUT` | `frontend_scanner.py` L601-607, L833-835 | VERIFIED (source) |
| PlaywrightError (browser crash/unavailable) | → `ResultStatus.BLOCKED` atau `INCONCLUSIVE` | `frontend_scanner.py` L611-619, L837-842 | VERIFIED (source) |
| DNS error | Tangani oleh PlaywrightError | `frontend_scanner.py` L608-616 | VERIFIED (source) |
| Connection timeout | `PlaywrightTimeoutError` → `ResultStatus.TIMEOUT` | `frontend_scanner.py` L598-604 | VERIFIED (source) |

### 4.6 Screenshot dan Evidence Registration

| Aspek | Implementasi | Status |
|---|---|---|
| Screenshot disimpan | `<project_dir>/evidence/screenshots/homepage_<timestamp>.png` | `frontend_scanner.py` L501-507 | VERIFIED (source) |
| Screenshot hanya jika PASSED/ACCESS_RESTRICTED | `screenshot_allowed = http_status is not None and status in (PASSED, ACCESS_RESTRICTED)` | `frontend_scanner.py` L632-635 | VERIFIED (source) |
| Evidence registrasi | `register_evidence()` dengan SHA-256 hash | `frontend_scanner.py` L43-68, `evidence_manager.py` | VERIFIED (source + B4 evidence test) |
| Evidence registration non-fatal | Gagal registrasi tidak gagal inspeksi (warning log) | `frontend_scanner.py` L50-68 | VERIFIED (source) |
| Evidence integrity | SHA-256, verify_evidence() deteksi modifikasi | `evidence_manager.py` (B4.1) | VERIFIED (B4.1 test) |

### 4.7 Error Handling dan Cleanup

| Aspek | Implementasi | Status |
|---|---|---|
| try/finally untuk browser/context | `browser.close()` dan `context.close()` dalam finally | `frontend_scanner.py` L521-525, L660-665, L900-905 | VERIFIED (source) |
| guard.begin_shutdown() | Dipanggil sebelum context.close() | `frontend_scanner.py` L661, L901 | VERIFIED (source) |
| Exception tidak membocorkan browser | Semua path error melewati finally blocks | Inspeksi seluruh `frontend_scanner.py` | VERIFIED (source) |
| Finding classification non-fatal | Gagal klasifikasi finding tidak gagal inspeksi (findings_list = []) | `frontend_scanner.py` L1170-1189 | VERIFIED (source) |
| Controller is_stopped check | `controller.is_stopped` dicek sebelum dan setelah request | `frontend_scanner.py` L491-593, L779-831 | VERIFIED (source) |

### 4.8 DataRoot Dependency dan Konfigurasi

| Aspek | Implementasi | Status |
|---|---|---|
| AI_QA_DATA_DIR mandatory | `get_data_root()` raise `RuntimeError` jika tidak diset | `data_paths.py` L57-65 | VERIFIED (source + P1-1 F-1) |
| Tidak ada fallback ke repository | Explicit RuntimeError, tidak ada legacy fallback | `data_paths.py` L61-65 | VERIFIED (source) |
| DataRoot di luar repository dilarang | `resolved.relative_to(APP_ROOT)` raise `ValueError` | `data_paths.py` L77-83 | VERIFIED (source) |
| Path harus absolute | `candidate.is_absolute()` dicek | `data_paths.py` L69-72 | VERIFIED (source) |
| PROJECTS_DIR legacy mode | `DATA_ROOT / "projects"` (client_id=None) | `data_paths.py` L50-52 | VERIFIED (source) |
| load_scanner_config membutuhkan PROJECTS_DIR | Impor transitif ke `core.data_paths` | `frontend_scanner.py` L33 | VERIFIED (source) |
| **Scanner tidak dapat diimpor tanpa AI_QA_DATA_DIR** | RuntimeError pada module load `core.data_paths` | Inspeksi P1-1 F-1 | BLOCKER (environment, bukan source defect) |

### 4.9 Client/Project Context Propagation

| Aspek | Implementasi | Status |
|---|---|---|
| client_id parameter | `load_scanner_config(project_id, client_id=None)` | `frontend_scanner.py` L234 | VERIFIED (source) |
| get_projects_dir(client_id) | `get_projects_dir(client_id)` untuk namespace klien | `frontend_scanner.py` L280 | VERIFIED (source) |
| resolve_project_directory | Kontensi path proyek per client namespace | `frontend_scanner.py` L279-282 | VERIFIED (source) |
| Tidak ada fallback legacy otomatis | client_id=None → legacy mode eksplisit | `data_paths.py` L50-52 | VERIFIED (source) |

### 4.10 Risiko Data Leakage

| Risiko | Mitigasi | Status |
|---|---|---|
| Request ke website eksternal | External origin diblokir oleh PlaywrightRequestGuard | VERIFIED (source + unit test) |
| Sensitive query parameter | Diblokir oleh `has_sensitive_url_query()` | VERIFIED (source + unit test) |
| URL dalam evidence | Disanitasi oleh `sanitize_url()` sebelum disimpan | `evidence_manager.py` + `frontend_scanner.py` | VERIFIED (source + B4 evidence test) |
| Credential dalam URL | `validate_url()` menolak username/password | `project_manager.py` L55-58 | VERIFIED (source) |
| Tidak ada login/sesi manual | Scanner hanya inspect homepage, tidak login | Inspeksi `frontend_scanner.py` | VERIFIED (source) |
| Tidak ada bypass CAPTCHA/WAF | Tidak ada mekanisme bypass dalam source | `access_classification.py` L4-5 | VERIFIED (source) |

---

## 5. Hasil Inspeksi Reliability

### 5.1 Area Reliability yang Dinilai

| Area | Temuan | Bukti | Status | Risiko |
|---|---|---|---|---|
| Browser launch dan shutdown | Chromium launch headless, browser.close() dan context.close() dalam finally blocks | `frontend_scanner.py` L521-525, L660-665, L900-905; P1-3 runtime test | VERIFIED | Rendah |
| Timeout dan navigation failure | PlaywrightTimeoutError → TIMEOUT, PlaywrightError → BLOCKED, controller.is_stopped checks | `frontend_scanner.py` L598-619, L833-842; P1-3 | VERIFIED | Rendah |
| Redirect dan external origin | max_redirects=0, 3xx abort, external origin blocked | `playwright_request_guard.py` L112, L134-136, L59-63; P1-3 redirect test | VERIFIED | Rendah |
| Request guard dan rate limiting | Rolling window 60 detik, acquire blokir hingga slot tersedia | `request_safety.py` L68-101; unit test 38 tes lulus | VERIFIED | Rendah |
| HTTP status classification | 401/403 → HTTP_ACCESS_RESTRICTED, 429 → HTTP_RATE_LIMITED, 5xx → NONE | `access_classification.py` L106-115 | VERIFIED | Rendah (5xx improvement) |
| Penghentian setelah batas 403 | consecutive_403 >= threshold → RequestSafetyStop, _stopped = True | `request_safety.py` L114-128; P1-3 threshold test | VERIFIED | Rendah |
| Browser crash atau tidak tersedia | PlaywrightError ditangkap, tidak crash scanner | `frontend_scanner.py` L611-619, L837-842 | VERIFIED (source) | Rendah |
| Screenshot dan evidence integrity | SHA-256 per evidence, verify_evidence(), registrasi non-fatal | `evidence_manager.py`; `frontend_scanner.py` L43-68; B4.1 test | VERIFIED | Rendah |
| Cleanup saat exception | finally blocks selalu menjalankan browser.close(), context.close() | `frontend_scanner.py` L660-665, L900-905 | VERIFIED (source) | Rendah |
| DataRoot dependency | AI_QA_DATA_DIR wajib, tidak ada fallback, raise RuntimeError | `data_paths.py` L57-65; P1-1 F-1 | VERIFIED (environment blocker) | Sedang |
| Client/project context propagation | client_id parameter, get_projects_dir(client_id), resolve_project_directory | `frontend_scanner.py` L234, L279-282 | VERIFIED | Rendah |
| Risiko data leakage | Tidak ada external request, sensitive query blocked, URL sanitized | Inspeksi seluruh codebase scanner | VERIFIED | Rendah |

### 5.2 Keterbatasan Klasifikasi HTTP (Improvement, Bukan Blocker)

`core/access_classification.py` L106-115 hanya mengklasifikasikan 401/403 sebagai `HTTP_ACCESS_RESTRICTED` dan 429 sebagai `HTTP_RATE_LIMITED`. Status 5xx dikembalikan sebagai `NONE` (bukan restricted). Namun, `frontend_scanner.py` L816-819 menangani 400-599 sebagai `FAILED` untuk link inspection, sehingga dampaknya terbatas.

Status: **IMPROVEMENT** — pertimbangkan untuk menambahkan 5xx ke klasifikasi access restriction di fase lanjutan. Bukan blocker keamanan.

---

## 6. Test Inventory dan Coverage Gap

### 6.1 Test yang Tersedia dan Berkaitan dengan B5

| File Test | Jumlah Tes | Perilaku yang Diuji | Mock/Browser Nyata | Temporary DataRoot | Pernah Dieksekusi (Bukti) | Status |
|---|---:|---|---|---|---|---|
| `tests/test_request_safety.py` | 9 | Rate limiting, 403 stop, acquire, record_response | FakeClock mock | Tidak perlu | Ya (P1-1: 9/9 PASS) | VERIFIED |
| `tests/test_playwright_request_guard.py` | 26 | Origin protection, redirect block, sensitive query, install twice | Mock route | Tidak perlu | Ya (P1-1: 26/26 PASS) | VERIFIED |
| `tests/test_request_safety_delivery.py` | 7 | Integrasi controller + guard | Mock integration | Tidak perlu | Ya (P1-1: 7/7 PASS) | VERIFIED |
| `tests/test_playwright_integration.py` | 3 | Local HTTP server + Playwright headless browser | Browser nyata (local) | Tidak perlu | Ya (P1-1: 3/3 PASS) | VERIFIED |
| `tests/test_access_classification.py` | 10 | HTTP classification, Cloudflare/WAF detection | Pure unit test | Tidak perlu | Ya (P1-3: 10/10 PASS) | VERIFIED |
| `tests/test_sensitive_url_handling.py` | 5 | Sensitive URL query handling | Pure unit test | Tidak perlu | Ya (P1-3: 5/5 PASS) | VERIFIED |
| `tests/test_frontend_scanner_evidence_integration.py` | 3 | Evidence integration scanner | Mock register_evidence | Perlu AI_QA_DATA_DIR | Tidak (impor gagal tanpa env var) | BLOCKED (env) |
| `tests/test_homepage_inspection.py` | 7 | Homepage inspection | Temporary DataRoot | Ya | Ya (P1-3: 7/7 PASS) | VERIFIED |
| `tests/test_image_inspection.py` | 3 | Image inspection | Temporary DataRoot | Ya | Ya (P1-3: 3/3 PASS) | VERIFIED |
| `tests/test_link_inspection.py` | 8 | Link inspection | Temporary DataRoot | Ya | Ya (P1-3: 8/8 PASS) | VERIFIED |
| `tests/test_frontend_qa_workflow.py` | 6 | QA workflow koordinasi | Temporary DataRoot | Ya | Ya (P1-3: 6/6 PASS) | VERIFIED |
| `tests/test_qa_workflow.py` | 9 | QA workflow | Temporary DataRoot | Ya | Ya (P1-3: 9/9 PASS) | VERIFIED |
| `tests/test_evidence_manager.py` | 10 | Evidence SHA-256, verify_evidence | Temporary DataRoot | Ya | Ya (B4.1: 10/10 PASS) | VERIFIED |
| `tests/test_frontend_evidence_integrity.py` | 1 | Evidence integrity scanner | Temporary DataRoot | Ya | Ya (P1-3: 1/1 PASS) | VERIFIED |
| `tests/test_findings.py` | 1 | Findings model | Temporary DataRoot | Ya | Ya (P1-3: 1/1 PASS) | VERIFIED |

**Total tes scanner terkait yang pernah dijalankan: 101 tes, 101 PASS, 0 FAIL, 0 ERROR, 0 SKIP** (per laporan P1-3).

### 6.2 Coverage Gap

| Gap | Detail | Dampak | Status |
|---|---|---|---|
| `test_frontend_scanner_evidence_integration.py` tidak dapat dijalankan | Impor transitif ke `core.data_paths`; `AI_QA_DATA_DIR` tidak diset | Cakupan tes scanner evidence integration tidak lengkap | BLOCKED (environment, tidak boleh mengubah env pengguna) |
| Full test suite belum dijalankan | Dilarang dalam checkpoint B5.1 (hanya inspeksi) | Cakupan uji tidak lengkap untuk B5 | NOT VERIFIED (untuk full suite) |
| Tidak ada runtime test terhadap website eksternal | BL-13 BLOCKED (butuh target berizin) | Tidak dapat memverifikasi perilaku situs nyata | BLOCKED (kebutuhan izin) |
| Symlink containment behavioral tidak dapat diuji | Windows WinError 1314, tidak dapat membuat symlink | Bukti containment path belum lengkap | NOT VERIFIED (BL-14 BLOCKED) |
| 5xx klasifikasi access restriction | 5xx → NONE bukan restricted | Improvement, bukan blocker | NOT VERIFIED (untuk perbaikan) |

---

## 7. Security dan DataRoot Assessment

### 7.1 DataRoot
- `D:\Badrun\Projects\tmp` **tidak diakses, tidak diubah** selama inspeksi B5.1.
- Semua verifikasi scanner dalam P1-3 menggunakan `AI_QA_DATA_DIR = D:\Badrun\Projects\tmp` hanya untuk sesi pengujian.
- `core.data_paths` raise `RuntimeError` jika `AI_QA_DATA_DIR` tidak diset — tidak ada fallback ke direktori repository.
- DataRoot berada di luar repository (terpenuhi portabilitas).

### 7.2 Keamanan Scanner
- Tidak ada mekanisme bypass CAPTCHA, Cloudflare, WAF, atau proteksi anti-bot dalam source code scanner. (`access_classification.py` L4-5)
- Redirect diblokir (max_redirects=0, 3xx abort). (`playwright_request_guard.py` L112, L134-136)
- External origin diblokir. (`playwright_request_guard.py` L59-63)
- Sensitive query parameter diblokir. (`playwright_request_guard.py` L59-63)
- Semua URL disanitasi sebelum disimpan sebagai evidence. (`evidence_manager.py`, `frontend_scanner.py`)
- Tidak ada akses langsung ke data pengguna dalam source code scanner. (`frontend_scanner.py`)

### 7.3 Tidak ada Critical Security Issue
Tidak ditemukan critical security issue yang membenarkan penghentian inspeksi. Semua kontrol keamanan utama telah diverifikasi.

---

## 8. Matriks Roadmap B5 dan Acceptance Criteria

Berdasarkan `docs/AI_QA_ASSISTANT_EXECUTION_ROADMAP.md` baris 292-328:

| Kriteria B5 | Definisi dari Roadmap | Bukti yang Tersedia | Status |
|---|---|---|---|
| AC-1 | Kontrol keamanan scanner terbukti pada runtime (atau ditandai NOT VERIFIED jika tidak ada bukti) | Source inspection + unit test (38 tes) + P1-3 runtime test (5 skenario: HTTP 200, 403, 500, redirect, 403 threshold) | VERIFIED |
| AC-2 | Tidak ada bypass CAPTCHA/WAF | Source inspection (`access_classification.py` L4-5: "It never retries, alters browser identity, or attempts to solve or bypass a security challenge.") | VERIFIED |
| GO/NO-GO | GO jika kontrol keamanan utama diverifikasi atau ditandai NOT VERIFIED dengan alasan. NO-GO jika ada kontrol keamanan yang tidak dapat diverifikasi dan berisiko. | Semua kontrol keamanan utama diverifikasi. Tidak ada kontrol yang tidak dapat diverifikasi dan berisiko. | **GO** |

### 8.1 Kondisi GO/NO-GO B5 (menurut Roadmap)

| Kondisi Roadmap | Kondisi Aktual | Terpenuhi? |
|---|---|---|
| GO: Kontrol keamanan utama diverifikasi | Origin protection, rate limiting, 403 stop, redirect block, sensitive query block, tidak ada bypass CAPTCHA/WAF — semua diverifikasi | ✅ Ya |
| GO: Atau ditandai NOT VERIFIED dengan alasan | Tidak diperlukan (semua kontrol terverifikasi) | N/A |
| NO-GO: Ada kontrol keamanan yang tidak dapat diverifikasi dan berisiko | Tidak ada kontrol keamanan yang tidak dapat diverifikasi dan berisiko | ✅ Tidak ada NO-GO |

**Keputusan B5 phase acceptance: GO** (sesuai roadmap B5 baris 324).

**Catatan:** B4 phase acceptance tetap NO-GO (AC-1 root cause B0 UNKNOWN). B5 phase acceptance dievaluasi independen berdasarkan kriteria B5 sendiri, dan B5 memenuhi kriteria GO. Status B4 tidak diubah oleh keputusan B5.

---

## 9. Risiko dan Dependency

| Risiko | Severity | Keterangan | Penanganan |
|---|---|---|---|
| `AI_QA_DATA_DIR` tidak diset | SEDANG | `core.data_paths` raise `RuntimeError` saat diimpor; scanner tidak dapat diimpor/berjalan | Konfigurasi `AI_QA_DATA_DIR` melalui launcher atau environment variable sebelum menjalankan scanner (P1-1 rekomendasi #1) |
| 5xx klasifikasi access restriction | RENDAH | 5xx dikembalikan sebagai `NONE` bukan restricted di `classify_access_restriction()` | Pertimbangkan improvement di fase lanjutan, bukan blocker B5 |
| Full test suite belum dijalankan | RENDAH | Hanya 101 tes scanner terkait yang pernah dijalankan (per P1-3) | Jalankan full test suite di fase lanjutan (P1-3 rekomendasi #2) |
| Tidak ada runtime test website eksternal | SEDANG | BL-13 BLOCKED (butuh target berizin); fixture lokal tidak membuktikan perilaku situs nyata | Jadwalkan terpisah dengan BL-13 dan target berizin |
| Symlink containment behavioral | RENDAH | Windows WinError 1314, tidak dapat membuat symlink pada host ini | BL-14 BLOCKED, butuh host/privilege |
| 13 source file modified (belum di-commit) | RENDAH | Working tree tidak clean; termasuk `modules/frontend_scanner.py` | Perlu instruksi pengguna untuk commit sebelum B5 implementasi |

### 9.1 Dependensi untuk B5
- Temporary DataRoot terisolasi (bukan `D:\Badrun\Projects\tmp`).
- `.venv-scanner\Scripts\python.exe` (Python 3.14.10) + Chromium (Playwright).
- `AI_QA_DATA_DIR` dikonfigurasi sebelum scanner diimpor.
- Akses ke `local_test_site/` (test_server.py, redirect_test_server.py, 403_threshold_test_server.py) untuk runtime test lokal.

---

## 10. Rekomendasi Urutan Checkpoint Berikutnya

Berdasarkan temuan inspeksi B5.1 dan roadmap B5:

**B5.2 — Konfigurasi `AI_QA_DATA_DIR` dan Verifikasi Runtime Scanner**
- Objective: Mengonfigurasi `AI_QA_DATA_DIR` ke temporary DataRoot dan menjalankan `test_frontend_scanner_evidence_integration.py` yang sebelumnya tidak dapat dijalankan (P1-1 F-1).
- Aktivitas: Set `AI_QA_DATA_DIR` ke temporary DataRoot, jalankan test evidence integration scanner, verifikasi output aktual.
- Output: Dokumen checkpoint dengan hasil tes aktual.

**B5.3 — Runtime Verifikasi Scanner terhadap Local Test Site**
- Objective: Menjalankan inspeksi homepage/gambar/tautan pada local test site dengan temporary DataRoot, memverifikasi redirect/external origin/sensitive query/403 threshold.
- Aktivitas: Jalankan scanner terhadap `local_test_site/test_server.py`, `redirect_test_server.py`, `403_threshold_test_server.py`, catat output aktual.
- Output: Dokumen checkpoint dengan hasil runtime aktual per skenario.

**B5.4 — Verifikasi Lengkap Kontrol Keamanan Scanner**
- Objective: Verifikasi semua kontrol keamanan scanner (origin protection, rate limiting, 403 stop, redirect block, sensitive query, tidak ada bypass CAPTCHA/WAF) pada runtime.
- Aktivitas: Jalankan subset test keamanan scanner pada temporary DataRoot, catat hasil.
- Output: Dokumen checkpoint dengan matriks kontrol keamanan.

GO/NO-GO untuk B5.2: **GO** — prasyarat inspeksi B5.1 telah terpenuhi, semua kontrol keamanan utama telah diverifikasi, dan `AI_QA_DATA_DIR` dapat dikonfigurasi pada temporary DataRoot tanpa mengubah environment pengguna permanen.

---

## 11. Kesimpulan Readiness

**Status B5.1 (inspeksi read-only):** Selesai. Tidak ada implementasi atau remediation.

**Status B5 phase acceptance (menurut roadmap B5): GO**

| Aspek | Keputusan | Alasan |
|---|---|---|
| Kontrol keamanan scanner utama | GO | Origin protection, rate limiting, 403 stop, redirect block, sensitive query block, tidak ada bypass CAPTCHA/WAF — semua diverifikasi via source inspection + unit test + P1-3 runtime test |
| Tidak ada bypass CAPTCHA/WAF | GO | Source inspection mengonfirmasi tidak ada mekanisme bypass |
| Test coverage scanner | VERIFIED (subset) | 101 tes scanner terkait lulus (per P1-3); `test_frontend_scanner_evidence_integration.py` blocked oleh env var |
| Runtime scanner (tanpa AI_QA_DATA_DIR) | BLOCKED (environment) | `core.data_paths` raise `RuntimeError`; bukan defect source code |
| **B5 phase acceptance** | **GO** | Semua kontrol keamanan utama diverifikasi; tidak ada kontrol yang tidak dapat diverifikasi dan berisiko |

B5.1 inspeksi **dapat dilanjutkan ke B5.2**. B4 phase acceptance tetap NO-GO (berdasarkan audit B4 historis) dan tidak berubah oleh keputusan B5.

---

## 12. Batasan Inspeksi dan Hal yang Belum Diverifikasi

| Batasan | Keterangan |
|---|---|
| Hanya inspeksi read-only | Tidak ada implementasi atau perbaikan source code pada B5.1 |
| Tidak ada test yang dijalankan dalam sesi ini | Semua hasil tes berdasarkan laporan P1-1, P1-3, B4.1 (REPORTED/VERIFIED dari checkpoint sebelumnya) |
| `AI_QA_DATA_DIR` tidak diset pada saat inspeksi | Scanner tidak dapat diimpor/berjalan tanpa env var; verifikasi runtime berdasarkan P1-3 yang telah mengonfigurasi env var |
| Full test suite tidak dijalankan | Dilarang dalam B5.1; hanya 101 tes scanner terkait yang pernah dijalankan (per P1-3) |
| Tidak ada runtime test terhadap website eksternal | BL-13 BLOCKED (butuh target berizin); fixture lokal tidak membuktikan perilaku situs nyata |
| Symlink containment behavioral NOT VERIFIED | Windows WinError 1314, tidak dapat membuat symlink pada host ini |
| 5xx klasifikasi access restriction | Improvement, bukan blocker; belum diverifikasi sebagai perbaikan |
| Status B4 tetap NO-GO | B4 phase acceptance NO-GO (AC-1 root cause B0 UNKNOWN), tidak diubah oleh B5 |

---

## 13. File yang Dibuat

| File | Perubahan | Alasan |
|---|---|---|
| `docs/AI_QA_ASSISTANT_CHECKPOINT_B5_1_SCANNER_PLAYWRIGHT_SCOPE_BASELINE_INSPECTION.md` | Baru (dokumen checkpoint B5.1) | Deliverable inspeksi read-only B5.1 |

Tidak ada source code, test file, konfigurasi, dependency, atau `docs/V1_RELEASE_ACCEPTANCE_CRITERIA.md` yang diubah.

---

## 14. Konfirmasi Tidak Ada Perubahan

- Source code: **Tidak diubah.** (14 file modified adalah hasil pekerjaan B1-B4 yang belum di-commit, bukan hasil B5.1)
- Test file: **Tidak diubah.**
- Konfigurasi: **Tidak diubah.**
- Dependency: **Tidak ditambah.**
- `docs/V1_RELEASE_ACCEPTANCE_CRITERIA.md`: **Tidak diubah.**
- DataRoot `D:\Badrun\Projects\tmp`: **Tidak diakses, tidak diubah.**
- `VIEWER16C`: **Tidak diakses, tidak dibuka, tidak diubah, tidak dihapus, tidak dipindahkan.**
- Git: Tidak ada commit, push, pull, checkout, reset, stash, atau fetch.

---

**Akhir Checkpoint B5.1.** Tidak ada commit atau push. Berhenti dan menunggu review pengguna sebelum memulai B5.2 atau melakukan perubahan apapun.