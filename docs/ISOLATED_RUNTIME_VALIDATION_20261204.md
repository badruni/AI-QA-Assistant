# ISOLATED RUNTIME VALIDATION — 4 December 2026

**Objective:** Melengkapi audit pascamigrasi dengan pengujian runtime nyata untuk memutuskan apakah AI QA Assistant aman melanjutkan pengembangan.
**Mode:** READ ONLY terhadap repository dan DataRoot asli. Semua penulisan diarahkan ke DataRoot sementara yang dibuat audit.
**Interpreter:** `.venv-scanner\Scripts\python.exe` (Python 3.14.10)
**Status akhir:** SAFE TO CONTINUE DEVELOPMENT (dengan limitation pada 2 modul test)

---

## 1. Runtime Environment

| Item | Nilai | Status |
|---|---|---|
| OS | Microsoft Windows 10 Pro 64-bit | PASS (dibaca) |
| Python | 3.14.10 (MSC v.1944 64-bit) | PASS |
| Interpreter uji | `C:\Users\rbz-01-pc\Projects\AI-QA-Assistant\.venv-scanner\Scripts\python.exe` | PASS |
| DataRoot sementara | `C:\Users\rbz-01-pc\AppData\Local\Temp\opencode\ai_qa_runtime_audit_20261204` | PASS |
| DataRoot asli | `C:\Users\rbz-01-pc\AI_QA_Assistant_Data` — **tidak dibaca, tidak dipakai, tidak diubah** | PASS (tidak disentuh) |
| Env var permanen Windows | `AI_QA_DATA_DIR` User = kosong, Machine = kosong | PASS (tidak diubah) |

**Bukti:** `core.data_paths` membaca `AI_QA_DATA_DIR` yang di-set per-perintah shell:
```
DATA_ROOT: C:\Users\rbz-01-pc\AppData\Local\Temp\opencode\ai_qa_runtime_audit_20261204
ENV_READ_OK: True
```
DataRoot sementara memenuhi syarat: absolut, di luar repository, dan berbeda dari DataRoot asli.

**Dependency terpasang (venv):** `playwright 1.65.1`, `python-docx 1.2.0`, `lxml 6.2.1`, `greenlet 3.5.6`, `typing_extensions 4.16.0`, `pip 26.2.2` — cocok dengan `requirements.txt` (playwright==1.65.1, python-docx==1.2.0).

---

## 2. Import Validation

Perintah: `.\.venv-scanner\Scripts\python.exe -c "import <modul>"` dengan `AI_QA_DATA_DIR` menunjuk DataRoot sementara.

| Modul | Hasil | Status |
|---|---|---|
| core.data_paths | IMPORT_OK | PASS |
| core.project_manager | IMPORT_OK | PASS |
| core.document_manager | IMPORT_OK | PASS |
| core.test_run_manager | IMPORT_OK | PASS |
| core.test_execution_engine | IMPORT_OK | PASS |
| core.ai_provider | IMPORT_OK | PASS |
| core.ai_scenario_generator | IMPORT_OK | PASS |
| core.findings | IMPORT_OK | PASS |
| core.finding_classifier | IMPORT_OK | PASS |
| core.test_case_model | IMPORT_OK | PASS |
| core.test_scenario_generator | IMPORT_OK | PASS |
| core.evidence_manager | IMPORT_OK | PASS |
| core.report_manager | IMPORT_OK | PASS |
| core.logger | IMPORT_OK | PASS |
| core.security | IMPORT_OK | PASS |

**Hasil: 15/15 modul PASS.** Modul yang sebelumnya gagal karena `AI_QA_DATA_DIR` dan `playwright` kini berhasil diimpor ketika environment sementara dan interpreter `.venv-scanner` dipakai. Ini membuktikan kegagalan import sebelumnya adalah murni karena konfigurasi environment, bukan kerusakan kode.

---

## 3. Unit Test Results

**Runner resmi:** `tools/run_tests_isolated.py` (membuat DataRoot sementara sendiri sebelum import, lalu menghapusnya).
**Perintah per modul:**
```
.\.venv-scanner\Scripts\python.exe tools\run_tests_isolated.py <module> -v
```
Setiap modul dijalankan terpisah untuk menghindari kontaminasi state antar-modul dalam satu proses.

| # | Modul | Ran | Hasil | Status |
|---:|---|---:|---|---|
| 1 | tests.test_document_content_model | 16 | OK | PASS |
| 2 | tests.test_document_manager | 11 | OK | PASS |
| 3 | tests.test_test_run_manager | 12 | OK | PASS |
| 4 | tests.test_ai_scenario_generation | 26 | FAILED (errors=6) | FAIL |
| 5 | tests.test_security | 18 | OK | PASS |
| 6 | tests.test_logger_security | 6 | OK | PASS |
| 7 | tests.test_findings | 28 | OK | PASS |
| 8 | tests.test_finding_classifier | 22 | OK | PASS |
| 9 | tests.test_evidence_manager | 10 | OK | PASS |
| 10 | tests.test_evidence_integration | 4 | OK | PASS |
| 11 | tests.test_evidence_checkpoint_s | 18 | FAILED (errors=2) | FAIL |
| 12 | tests.test_report_manager | 13 | OK | PASS |
| 13 | tests.test_report_finding_integration | 3 | OK | PASS |
| 14 | tests.test_project_data_isolation | 3 | OK | PASS |
| 15 | tests.test_project_manager | 12 | OK | PASS |
| 16 | tests.test_test_case_model | 32 | OK | PASS |
| 17 | tests.test_test_scenario_generator | 25 | OK | PASS |
| 18 | tests.test_path_safety | 5 | OK | PASS |
| 19 | tests.test_sensitive_url_handling | 4 | OK | PASS |
| 20 | tests.test_requirements_test_matrix_consistency | 2 | OK | PASS |
| 21 | tests.test_docx_renderer | 3 | OK | PASS |
| 22 | tests.test_documentation_generator | 5 | OK | PASS |
| 23 | tests.test_document_generator | 3 | OK | PASS |
| 24 | tests.test_demo_integration_checkpoint4 | 12 | OK | PASS |
| 25 | tests.test_demo_output_quality | 11 | OK | PASS |
| 26 | tests.test_progress_tracking | 3 | OK | PASS |
| 27 | tests.test_advanced_progress | 3 | OK | PASS |
| 28 | tests.test_access_classification | 11 | OK | PASS |
| 29 | tests.test_authorization_manager | 15 | OK | PASS |
| 30 | tests.test_backup_restore | 2 | OK | PASS |
| 31 | tests.test_request_safety | 9 | OK | PASS |
| 32 | tests.test_request_safety_delivery | 7 | OK | PASS |
| 33 | tests.test_isolated_runner | 1 | OK | PASS |

**Total:** 355 test dijalankan; **347 PASS, 0 FAIL (assertion), 8 ERROR, 0 SKIP**.
**Rasio test yang dijalankan dan lulus:** 347 / 355 = **97.7%** (angka aktual dari output, bukan perkiraan).

### 3.1 Detail 2 modul yang FAIL

**(a) tests.test_ai_scenario_generation — 6 ERROR**
```
AttributeError: <class 'core.ai_provider.OllamaProvider'> does not have the attribute '_open'
```
Penyebab: test mem-`patch` atribut internal `OllamaProvider._open`, tetapi implementasi `core/ai_provider.py` saat ini memakai `urllib.request.build_opener(ProxyHandler({}))`, bukan `_open`. Ini **test drift** (test usang terhadap refactor provider), bukan kegagalan runtime aplikasi. Perilaku provider aktual diverifikasi manual di Bagian 6 (PASS).

**(b) tests.test_evidence_checkpoint_s — 2 ERROR**
```
File "...tests\test_evidence_checkpoint_s.py", line 330, in test_active_holder_not_stolen
    holder = subprocess.Popen([...], cwd=r"C:\Users\ASUS\Projects\AI-QA-Assistant")
NotADirectoryError: [WinError 267] The directory name is invalid
```
Penyebab: `cwd` di-hardcode ke path laptop rumah (`C:\Users\ASUS\...`) yang tidak ada di laptop kantor. Ini **defect portabilitas pada file test**, bukan pada source aplikasi.

### 3.2 Catatan isolasi test
Saat semua modul dijalankan dalam **satu** proses gabungan, `tests.test_document_generator` sempat ERROR (`FileNotFoundError: Proyek tidak ditemukan`) karena kontaminasi state global antar-modul. Ketika dijalankan **terpisah**, modul tersebut lulus 3/3 (OK). Temuan: beberapa test tidak sepenuhnya aman dijalankan gabungan dalam satu proses; runner per-modul (atau proses terpisah) lebih andal. Tidak diperbaiki dalam checkpoint ini.

---

## 4. Chromium Smoke Test

**Metode:** script Playwright (`page.set_content`, bukan `python -m playwright smoke`), halaman HTML in-memory, tanpa jaringan eksternal.

**Output aktual:**
```
TITLE: AI QA Local Smoke
HEADING: Hello Local Page
MSG: No external network
BROWSER_SMOKE_OK
EXIT=0
```
**Status: PASS** — Chromium berhasil launch (headless), membuat page, memuat HTML lokal, membaca title/elemen, dan menutup browser dengan benar.

---

## 5. Application Startup

**Keputusan isolasi:** Launcher `run_ai_qa_assistant.ps1` **tidak dijalankan apa adanya**, karena launcher meng-hardcode `$env:AI_QA_DATA_DIR` ke `%USERPROFILE%\AI_QA_Assistant_Data` (DataRoot asli). Menjalankannya tanpa modifikasi akan menulis log ke DataRoot asli — melanggar aturan. Launcher tidak diubah.

Sebagai gantinya, startup diuji langsung dengan interpreter `.venv-scanner` dan `AI_QA_DATA_DIR` sementara, lalu keluar via menu 9:
```
"9" | .\.venv-scanner\Scripts\python.exe agent.py
EXIT=0
```
**Output aktual:** menu utama tampil lengkap (15 menu, judul "AI QA ASSISTANT", "Proyek aktif: Belum dipilih"), lalu "AI QA Assistant ditutup." dengan exit code 0.

**Bukti isolasi tulis:** setelah startup, hanya `logs\system_log_2026-12-04.txt` (774 byte) muncul di DataRoot **sementara**; folder `projects\` tetap kosong. Tidak ada penulisan ke DataRoot asli.

| Pemeriksaan | Hasil |
|---|---|
| Interpreter `.venv-scanner` | PASS |
| `AI_QA_DATA_DIR` sementara terbaca | PASS |
| Menu utama tampil | PASS |
| Exit normal (kode 0) | PASS |
| Log menuju DataRoot sementara | PASS |
| Launcher E2E (apa adanya) | BLOCKED (akan menulis ke DataRoot asli) |

---

## 6. AI Fallback Validation

Perintah: script sementara dengan `OPENROUTER_API_KEY` dihapus dan tanpa env AI.

| Skenario | Hasil aktual | Status |
|---|---|---|
| Default (AI disabled) `AIConfig.from_env()` | enabled=False; `create_provider()` → `None` | PASS |
| Ollama enabled, tak tersedia (loopback) | `{'available': False, 'reason': 'Ollama tidak dapat dihubungi.'}`; `generate()` → `AIProviderUnavailable` | PASS |
| OpenRouter enabled tanpa API key | `{'available': False, 'reason': 'API key OpenRouter tidak ditemukan...'}`; `generate()` → `AIProviderUnavailable` | PASS |
| Sanitasi teks rahasia | `password=[REDACTED] token=[REDACTED] [REDACTED AUTH TOKEN]`; `secret_leaked: False` | PASS |

**Kesimpulan:** Aplikasi berjalan tanpa AI; provider yang tidak tersedia **tidak** dianggap sukses (raise `AIProviderUnavailable`); tidak ada kredensial bocor di output sanitasi. Tidak ada provider eksternal dihubungi (Ollama hanya loopback; OpenRouter berhenti sebelum request karena tanpa key).

---

## 7. Data Isolation

| Pemeriksaan | Hasil | Status |
|---|---|---|
| `core.data_paths` menolak DataRoot di dalam repo | Kode memvalidasi `relative_to(APP_ROOT)` → raise ValueError | PASS (inspeksi kode + import) |
| Startup menulis hanya ke DataRoot sementara | log 774 byte di temp; projects kosong | PASS |
| Env var permanen tidak berubah | User/Machine `AI_QA_DATA_DIR` kosong | PASS |
| DataRoot asli tidak diakses | Tidak ada perintah yang menunjuk DataRoot asli; launcher tidak dijalankan | PASS (by design) |
| Source aplikasi bebas path laptop rumah | grep `Users\ASUS` di `core/`, `modules/`, `agent.py` → **no matches** | PASS |
| Test `test_project_data_isolation` | 3/3 OK | PASS |

**Temuan portabilitas (bukan source aplikasi):** path `C:\Users\ASUS\...` masih ada di:
- `tests/test_evidence_checkpoint_s.py` (cwd hardcoded) → menyebabkan 2 ERROR.
- `tests/test_test_case_model.py` (hanya assertion bahwa DataRoot ASUS tidak tersentuh — aman).
- `tests/test_scenario_generator_ui_type.py` (referensi path DataRoot ASUS).
- Banyak script sementara root (`audit_approval*.py`, `debug_*.py`, `create_*.py`) dan dokumen historis.

---

## 8. Error dan Risiko

### Critical
- Tidak ada.

### High
- Tidak ada (aplikasi dapat startup, import, browser, AI fallback, dan isolasi data berjalan).

### Medium
- **M1 — Test drift `test_ai_scenario_generation` (6 ERROR):** test mem-patch `OllamaProvider._open` yang tidak ada lagi. Menurunkan kepercayaan pada cakupan unit AI provider, meski perilaku runtime diverifikasi manual. Lokasi: `tests/test_ai_scenario_generation.py`.
- **M2 — Hardcoded path laptop rumah di `test_evidence_checkpoint_s.py` (2 ERROR):** `cwd=r"C:\Users\ASUS\Projects\AI-QA-Assistant"`. Membuat regression suite tidak hijau di laptop kantor. Bukan defect runtime.

### Low
- **L1 — Kontaminasi state antar-modul** saat banyak modul dijalankan dalam satu proses (`test_document_generator` ERROR gabungan, OK terpisah). Rekomendasi: jalankan per-modul/proses terpisah.
- **L2 — `requirements.txt` hanya mencantumkan 2 paket utama** (transitif lxml/greenlet/typing_extensions tidak eksplisit) — sesuai prinsip ringan, bukan masalah.
- **L3 — 105 file untracked** (backup/archive) dari audit sebelumnya — bukan blocker fungsional.

---

## 9. Pemeriksaan yang Belum Dilakukan (dan alasannya)

| Pemeriksaan | Status | Alasan |
|---|---|---|
| Browser/E2E test nyata (`test_playwright_integration`, `test_qa_playground_browser_e2e`, `test_checkpoint_k_component_behavior`, `test_qa_playground_*`) | BLOCKED | Aturan: jangan lakukan browser E2E; sebagian butuh playground server lokal |
| Scanner/inspection test (`test_frontend_qa_workflow`, `test_homepage_inspection`, `test_image_inspection`, `test_link_inspection`, `test_generic_uat_inspection`, `test_authentication_discovery`, `test_website_discovery`, `test_qa_workflow`, `test_frontend_*`, `test_playwright_request_guard`, `test_scenario_generator_ui_type`) | NOT RUN | Di luar prioritas isolated runtime; sebagian browser/inspection dan/atau bergantung path DataRoot asli |
| Launcher E2E `run_ai_qa_assistant.ps1` | BLOCKED | Launcher meng-hardcode DataRoot asli; menjalankannya akan melanggar aturan tanpa mengubah launcher |
| Akses DataRoot asli | BLOCKED | Dilarang oleh aturan audit |
| Website eksternal / kredensial asli | BLOCKED | Dilarang oleh aturan audit |

---

## 10. Keputusan

**Aman melanjutkan pengembangan: YA — SAFE TO CONTINUE DEVELOPMENT.**

Dasar keputusan (berbasis hasil aktual):
- 15/15 import modul PASS dengan environment sementara.
- 33 modul unit test dijalankan; 31 PASS penuh, 2 FAIL karena defect test (drift + path portabilitas), bukan defect runtime aplikasi.
- 347/355 test lulus (97.7%).
- Chromium smoke test PASS.
- Startup aplikasi PASS (menu utama tampil, exit 0) dengan DataRoot sementara.
- AI fallback PASS (tanpa AI, tanpa key, tidak salah klaim sukses, tanpa kebocoran rahasia).
- Isolasi data PASS (tidak menyentuh DataRoot asli; tidak mengubah env permanen).

**Limitation yang harus ditangani sebelum menyatakan regression suite "hijau penuh":**
1. Perbaiki `test_ai_scenario_generation` agar sesuai implementasi `ai_provider` saat ini (test drift).
2. Hilangkan hardcoded `C:\Users\ASUS\...` di `test_evidence_checkpoint_s.py` (portabilitas test).
3. Pertimbangkan menjalankan test per-modul/proses terpisah untuk menghindari kontaminasi state.

**Persentase:** 97.7% unit test lulus (347/355) — angka ini murni dari hasil eksekusi. 7 dari 8 area runtime yang diuji berstatus PASS; 1 area (launcher E2E) BLOCKED karena alasan keamanan.

---

## Ringkasan Tabel

| Area | Pemeriksaan | Hasil | Bukti | Risiko |
|---|---|---|---|---|
| Runtime | DataRoot sementara terbaca Python | PASS | `ENV_READ_OK: True` | Low |
| Runtime | Env permanen tidak berubah | PASS | User/Machine kosong | Low |
| Import | 15 modul core | PASS | 15/15 IMPORT_OK | Low |
| Unit Test | 33 modul (355 test) | 31 PASS / 2 FAIL | 347 PASS, 8 ERROR | Medium |
| Browser | Chromium in-memory smoke | PASS | BROWSER_SMOKE_OK | Low |
| Startup | agent.py + menu + exit | PASS | menu tampil, EXIT=0 | Low |
| Startup | Launcher E2E | BLOCKED | hardcode DataRoot asli | Medium |
| AI | Fallback tanpa key/AI | PASS | provider None / Unavailable | Low |
| Data | Isolasi tulis saat startup | PASS | log hanya di temp | Low |
| Portabilitas | Path ASUS di source app | PASS (tidak ada) | grep core/modules/agent | Low |
| Portabilitas | Path ASUS di test | FAIL | 2 ERROR NotADirectory | Medium |

---

## Rekomendasi Checkpoint Berikutnya

**`TEST PORTABILITY & REGRESSION HARDENING`** — perbaiki dua modul test yang gagal (drift `_open` dan hardcoded `C:\Users\ASUS`), lalu jalankan ulang regression per-modul dengan isolated runner. Setelah hijau, lanjut ke validasi demo end-to-end lokal (dengan server playground lokal, otorisasi baru).

**Lokasi laporan:** `docs/opencode/ISOLATED_RUNTIME_VALIDATION_20261204.md`

**Catatan:** DataRoot sementara audit berada di `C:\Users\rbz-01-pc\AppData\Local\Temp\opencode\ai_qa_runtime_audit_20261204` dan hanya berisi artefak audit (log startup, output test, script smoke). Tidak ada file proyek yang diubah, dihapus, dipindah, atau di-commit.
