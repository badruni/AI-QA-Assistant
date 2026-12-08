# ISOLATED FULL REGRESSION SWEEP — 4 December 2026

**Objective:** Menjalankan seluruh test suite yang aman secara terisolasi untuk menemukan test drift, masalah portabilitas, dan regression sebelum melanjutkan demo.
**Mode:** READ ONLY. Tidak ada source aplikasi, file test, atau konfigurasi yang diubah.
**Interpreter:** `.venv-scanner\Scripts\python.exe`
**Runner:** `tools/run_tests_isolated.py` (satu modul per proses)
**Status keseluruhan:** SELESAI — 45 modul aman dijalankan; 44 modul PASS, 1 modul FAIL (1 error). Modul browser/playground/DataRoot asli tidak dijalankan sesuai aturan.

---

## 1. Jumlah Seluruh File Test yang Ditemukan

| Item | Nilai | Bukti |
|---|---:|---|
| File test di `tests/` (`test_*.py`) | **59** | `Get-ChildItem tests -Filter 'test_*.py'` |
| Modul yang dijalankan (Kategori A) | 45 | Tabel Bagian 3 |
| Modul yang tidak dijalankan | 14 | Bagian 7 |

Tidak diasumsikan bahwa semua file di `tests/` aman; setiap file diperiksa secara statis sebelum dijalankan.

---

## 2. Jumlah Modul per Kategori

| Kategori | Arti | Jumlah | Dijalankan? |
|---|---|---:|---|
| A | Aman dengan isolated runner: tanpa browser nyata, tanpa jaringan eksternal; server HTTP ephemeral 127.0.0.1 (jika ada) dibuat dan dimatikan di dalam proses test | **45** | Ya |
| B | Browser lokal nyata (Chromium) terhadap halaman/server lokal, tanpa website eksternal | **3** | Tidak — aturan melarang browser E2E |
| C | Menggerakkan scanner/execution engine nyata (Playwright) terhadap server lokal, atau memerlukan playground/server lokal | **10** | Tidak |
| D | Membutuhkan website eksternal atau kredensial | **0** | Tidak ada |
| E | Berpotensi membaca DataRoot asli | **1** | Tidak |
| F | Tidak dapat dijalankan karena dependency/prasyarat | **0** | Tidak ada |
| **Total** | | **59** | |

**Kategori B (3):** `test_checkpoint_k_component_behavior`, `test_playwright_integration`, `test_qa_playground_browser_e2e`.
**Kategori C (10):** `test_authentication_discovery`, `test_frontend_qa_workflow`, `test_generic_uat_inspection`, `test_homepage_inspection`, `test_image_inspection`, `test_link_inspection`, `test_qa_workflow`, `test_test_execution_engine`, `test_test_run_manager`, `test_website_discovery`.
**Kategori E (1):** `test_scenario_generator_ui_type`.

---

## 3. Daftar Setiap Modul yang Dijalankan (Kategori A)

Perintah per modul:

```powershell
.\.venv-scanner\Scripts\python.exe tools\run_tests_isolated.py <module> -v
```

| # | Modul | Ran | PASS | FAIL | ERROR | SKIP | Status |
|---:|---|---:|---:|---:|---:|---:|---|
| 1 | tests.test_access_classification | 11 | 11 | 0 | 0 | 0 | PASS |
| 2 | tests.test_advanced_progress | 3 | 3 | 0 | 0 | 0 | PASS |
| 3 | tests.test_agent_menu_and_restriction | 23 | 23 | 0 | 0 | 0 | PASS |
| 4 | tests.test_ai_scenario_generation | 26 | 26 | 0 | 0 | 0 | PASS |
| 5 | tests.test_authorization_manager | 15 | 15 | 0 | 0 | 0 | PASS |
| 6 | tests.test_backup_restore | 2 | 2 | 0 | 0 | 0 | PASS |
| 7 | tests.test_component_coverage_traceability | 8 | 8 | 0 | 0 | 0 | PASS |
| 8 | tests.test_demo_integration_checkpoint4 | 12 | 12 | 0 | 0 | 0 | PASS |
| 9 | tests.test_demo_output_quality | 11 | 11 | 0 | 0 | 0 | PASS |
| 10 | tests.test_document_content_model | 16 | 16 | 0 | 0 | 0 | PASS |
| 11 | tests.test_document_generator | 3 | 3 | 0 | 0 | 0 | PASS |
| 12 | tests.test_document_manager | 11 | 11 | 0 | 0 | 0 | PASS |
| 13 | tests.test_documentation_generator | 5 | 5 | 0 | 0 | 0 | PASS |
| 14 | tests.test_docx_renderer | 3 | 3 | 0 | 0 | 0 | PASS |
| 15 | tests.test_evidence_checkpoint_s | 18 | 18 | 0 | 0 | 0 | PASS |
| 16 | tests.test_evidence_integration | 4 | 4 | 0 | 0 | 0 | PASS |
| 17 | tests.test_evidence_manager | 10 | 10 | 0 | 0 | 0 | PASS |
| 18 | tests.test_evidence_viewer | 5 | 5 | 0 | 0 | 0 | PASS |
| 19 | tests.test_evidence_viewer_open | 3 | 3 | 0 | 0 | 0 | PASS |
| 20 | tests.test_finding_classifier | 22 | 22 | 0 | 0 | 0 | PASS |
| 21 | tests.test_findings | 28 | 28 | 0 | 0 | 0 | PASS |
| 22 | tests.test_fr_scenario_evidence_crosswalk | 8 | 7 | 0 | 1 | 0 | **FAIL** |
| 23 | tests.test_frontend_evidence_integrity | 6 | 6 | 0 | 0 | 0 | PASS |
| 24 | tests.test_frontend_scanner_evidence_integration | 3 | 3 | 0 | 0 | 0 | PASS |
| 25 | tests.test_isolated_runner | 1 | 1 | 0 | 0 | 0 | PASS |
| 26 | tests.test_logger_security | 6 | 6 | 0 | 0 | 0 | PASS |
| 27 | tests.test_path_safety | 5 | 5 | 0 | 0 | 0 | PASS |
| 28 | tests.test_playwright_request_guard | 19 | 19 | 0 | 0 | 0 | PASS |
| 29 | tests.test_progress_tracking | 3 | 3 | 0 | 0 | 0 | PASS |
| 30 | tests.test_project_data_isolation | 3 | 3 | 0 | 0 | 0 | PASS |
| 31 | tests.test_project_manager | 12 | 12 | 0 | 0 | 0 | PASS |
| 32 | tests.test_qa_playground_c2_1_evidence | 8 | 8 | 0 | 0 | 0 | PASS |
| 33 | tests.test_qa_playground_checkpoint_e | 4 | 4 | 0 | 0 | 0 | PASS |
| 34 | tests.test_qa_playground_component_detection | 7 | 7 | 0 | 0 | 0 | PASS |
| 35 | tests.test_qa_playground_scenario_assertions | 7 | 7 | 0 | 0 | 0 | PASS |
| 36 | tests.test_qa_playground_scenario_engine | 10 | 10 | 0 | 0 | 0 | PASS |
| 37 | tests.test_report_finding_integration | 3 | 3 | 0 | 0 | 0 | PASS |
| 38 | tests.test_report_manager | 13 | 13 | 0 | 0 | 0 | PASS |
| 39 | tests.test_request_safety | 9 | 9 | 0 | 0 | 0 | PASS |
| 40 | tests.test_request_safety_delivery | 7 | 7 | 0 | 0 | 0 | PASS |
| 41 | tests.test_requirements_test_matrix_consistency | 2 | 2 | 0 | 0 | 0 | PASS |
| 42 | tests.test_security | 18 | 18 | 0 | 0 | 0 | PASS |
| 43 | tests.test_sensitive_url_handling | 4 | 4 | 0 | 0 | 0 | PASS |
| 44 | tests.test_test_case_model | 32 | 32 | 0 | 0 | 0 | PASS |
| 45 | tests.test_test_scenario_generator | 25 | 25 | 0 | 0 | 0 | PASS |
| | **Total** | **454** | **453** | **0** | **1** | **0** | **44 PASS / 1 FAIL** |

Angka di atas diambil dari output aktual `unittest` setiap modul (`Ran N tests`, `OK` / `FAILED`). Log per modul: `C:\Users\rbz-01-pc\AppData\Local\Temp\opencode\full_regression_20261204\per_module\`.

---

## 4. Jumlah Test per Modul

Lihat kolom **Ran** pada tabel Bagian 3. Total test yang benar-benar dieksekusi: **454**.

---

## 5. PASS, FAIL, ERROR, SKIP

| Hasil | Jumlah |
|---|---:|
| Test PASS | **453** |
| Test FAIL (assertion) | **0** |
| Test ERROR | **1** |
| Test SKIP | **0** |
| Modul PASS penuh (`OK`) | **44** |
| Modul FAIL (`FAILED`) | **1** |

Tidak ada skip yang diklaim lulus. Satu-satunya kegagalan adalah error, bukan assertion failure.

---

## 6. Output Aktual Kegagalan

Modul: `tests.test_fr_scenario_evidence_crosswalk`
Test: `test_matrix_has_22_unique_planning_scenarios`

```text
======================================================================
ERROR: test_matrix_has_22_unique_planning_scenarios
(tests.test_fr_scenario_evidence_crosswalk.FRScenarioEvidenceCrosswalkTests.test_matrix_has_22_unique_planning_scenarios)
----------------------------------------------------------------------
Traceback (most recent call last):
  File "C:\Users\rbz-01-pc\Projects\AI-QA-Assistant\tests\test_fr_scenario_evidence_crosswalk.py", line 25, in test_matrix_has_22_unique_planning_scenarios
    block = self.matrix.split("## 6. Test Scenario Matrix", 1)[1].split("## 7.", 1)[0]
                                                   ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~^^^
IndexError: list index out of range

----------------------------------------------------------------------
Ran 8 tests in 0.016s

FAILED (errors=1)
```

**Penyebab (VERIFIED):** test mencari heading dokumen lama `## 6. Test Scenario Matrix`, tetapi `docs/REQUIREMENTS_TEST_MATRIX.md` sekarang memakai `## 8. Test Scenario Matrix (22 Planning IDs)` (baris 248). Section 6 sekarang berisi `## 6. Component Inventory - 57 komponen utama`. Ini **doc/test drift**: test mengunci nomor dan judul section yang sudah berubah. Tujuh test lain pada modul yang sama PASS, termasuk jumlah FR, jumlah Planning ID runtime, dan kebijakan backup.

**Klasifikasi:** defect pada test/doc consistency, **bukan** defect runtime aplikasi. Tidak diperbaiki pada checkpoint ini (aturan: jangan mengubah file test).

---

## 7. Test yang Tidak Dijalankan Beserta Alasannya

### Kategori B — browser lokal nyata (3 modul)

| Modul | Test (statis) | Alasan tidak dijalankan | Status |
|---|---:|---|---|
| tests.test_checkpoint_k_component_behavior | 7 | `sync_playwright().start()` + `chromium.launch(headless=True)` + server lokal; aturan melarang browser E2E | NOT VERIFIED |
| tests.test_playwright_integration | 3 | Chromium nyata + dua server lokal | NOT VERIFIED |
| tests.test_qa_playground_browser_e2e | 16 | Chromium nyata + playground lokal | BLOCKED (browser E2E) |

### Kategori C — scanner/execution engine nyata terhadap server lokal (10 modul)

| Modul | Test (statis) | Alasan tidak dijalankan | Status |
|---|---:|---|---|
| tests.test_authentication_discovery | 14 | `inspect_authentication` dijalankan tanpa patch pada sebagian test; modul memakai `sync_playwright` | NOT VERIFIED |
| tests.test_frontend_qa_workflow | 7 | Test end-to-end memanggil `scanner.run_frontend_qa_workflow` nyata (Chromium) | NOT VERIFIED |
| tests.test_generic_uat_inspection | 15 | `inspect_generic_uat` memakai `sync_playwright` | NOT VERIFIED |
| tests.test_homepage_inspection | 7 | `inspect_homepage` memakai Chromium | NOT VERIFIED |
| tests.test_image_inspection | 3 | `inspect_images` memakai Playwright request context | NOT VERIFIED |
| tests.test_link_inspection | 9 | `inspect_links` memakai Playwright | NOT VERIFIED |
| tests.test_qa_workflow | 9 | Test end-to-end memanggil `run_unified_qa_workflow` nyata (Chromium) | NOT VERIFIED |
| tests.test_test_execution_engine | 27 | `execute_test_case` menggerakkan Playwright | NOT VERIFIED |
| tests.test_test_run_manager | 12 | `execute_test_run` menggerakkan Playwright | NOT VERIFIED |
| tests.test_website_discovery | 25 | `discover_website` memakai `sync_playwright` | NOT VERIFIED |

### Kategori E — berpotensi membaca DataRoot asli (1 modul)

| Modul | Test (statis) | Alasan | Status |
|---|---:|---|---|
| tests.test_scenario_generator_ui_type | 2 | Baris 70–75 membaca `C:/Users/ASUS/AI_QA_Assistant_Data/projects/LOCAL_SCANNER_TEST/reports` jika ada | BLOCKED (DataRoot asli) |

### Kategori D/F

Tidak ada modul yang membutuhkan website eksternal, kredensial, atau dependency yang tidak tersedia. Semua URL pada test Kategori A adalah string fixture / `example.test` / `127.0.0.1` yang tidak dihubungi.

**Catatan cakupan:** `tests.test_test_run_manager` sebelumnya dijalankan pada checkpoint ISOLATED RUNTIME VALIDATION dan PASS. Pada sweep ini modul tersebut dikategorikan C karena menggerakkan execution engine/Chromium, sehingga tidak dijalankan sesuai aturan "jangan melakukan browser E2E". Perbedaan ini disengaja dan dicatat, bukan regression.

---

## 8. Temuan Portabilitas dan Test Drift

### 8.1 Test drift yang menyebabkan FAIL
- **M1 — Heading dokumen berubah.** `tests/test_fr_scenario_evidence_crosswalk.py:25` mengunci `## 6. Test Scenario Matrix`; dokumen kini `## 8. Test Scenario Matrix (22 Planning IDs)`. Menyebabkan 1 error. Bukan defect runtime.

### 8.2 Mock terhadap interface lama
- **Tidak ditemukan sisa mock `OllamaProvider._open`.** Enam test AI sekarang mem-patch `core.ai_provider.urllib.request.build_opener`, sesuai implementasi aktual. Modul `test_ai_scenario_generation` PASS 26/26.

### 8.3 Referensi path laptop rumah (`C:\Users\ASUS`)
Ditemukan di 9 file test:

| File | Baris | Sifat | Dampak |
|---|---:|---|---|
| test_scenario_generator_ui_type.py | 70 | Membaca report DataRoot ASUS jika ada | Kategori E (tidak dijalankan) |
| test_isolated_runner.py | 21, 31 | Assertion isolasi (`assertNotEqual`, `assertFalse(exists)`) | Aman; PASS |
| test_test_case_model.py | 343, 350 | Assertion isolasi | Aman; PASS |
| test_demo_output_quality.py | 266, 274 | Assertion isolasi | Aman; PASS |
| test_fr_scenario_evidence_crosswalk.py | 71, 72 | Assertion isi dokumen historis | Aman (7/8 PASS) |
| test_component_coverage_traceability.py | 107 | Assertion literal dokumen | Aman; PASS |
| test_document_generator.py | 7 | Komentar/docstring contoh | Tidak dieksekusi; PASS |
| test_fr_scenario_evidence_crosswalk.py | 71, 72 | (sama seperti di atas) | — |

Tidak ada test yang mereferensikan DataRoot kantor `C:\Users\rbz-01-pc\AI_QA_Assistant_Data`; pencarian `rbz-01-pc` di `tests/` tidak menghasilkan match.

### 8.4 Path absolut lain (bukan masalah portabilitas)
- `test_evidence_viewer_open.py`: `C:/evidence/home.png` hanya argumen mock; `os.startfile`/`Popen` di-patch, tidak menyentuh filesystem.
- `test_document_content_model.py`: `C:/private/file.png` adalah string data yang diuji sanitasi.
- `test_logger_security.py`: `C:\secret\path\...` adalah string uji redaksi log.

### 8.5 Global state yang dibagi
Sebanyak 13 modul mengubah `os.environ["AI_QA_DATA_DIR"]` pada level import dan/atau `setUp`, lalu memulihkannya lewat `atexit`/`tearDown`:

`test_demo_integration_checkpoint4`, `test_demo_output_quality`, `test_document_generator`, `test_evidence_checkpoint_s`, `test_finding_classifier`, `test_findings`, `test_scenario_generator_ui_type`, `test_test_case_model`, `test_test_run_manager`, `test_test_scenario_generator`, dan modul lain yang memakai `tempfile.TemporaryDirectory`.

**Risiko:** jika banyak modul dijalankan dalam satu proses, state `AI_QA_DATA_DIR`/`PROJECTS_DIR` dapat saling mengontaminasi. Mitigasi yang dipakai: satu modul per proses melalui runner. Tidak ada modul Kategori A yang bergantung pada DataRoot asli.

### 8.6 Kesesuaian runner
- Runner membuat `tempfile.mkdtemp(prefix="ai_qa_test_")`, menulis `runner_marker.txt`, dan men-set `AI_QA_DATA_DIR` + `AI_QA_TEST_RUNNER_ACTIVE=1` **sebelum** import (baris 27–44), lalu menghapusnya di `finally` (baris 59).
- `test_isolated_runner` bergantung pada marker tersebut dan PASS (1/1) hanya di bawah runner.
- Modul yang mengubah env saat import tetap aman karena runner sudah menetapkan DataRoot sementara lebih dulu.
- Modul browser/scanner tidak cocok untuk sweep ini karena alasan aturan, bukan karena runner.

---

## 9. Konfirmasi Source Aplikasi Tidak Berubah

```text
git diff --stat -- core modules agent.py config requirements.txt
(no output)
```

| Pemeriksaan | Hasil | Status |
|---|---|---|
| Diff source aplikasi (`core/`, `modules/`, `agent.py`, `config/`, `requirements.txt`) | kosong | PASS |
| File test diubah pada checkpoint ini | tidak ada | PASS |
| File yang diubah | hanya laporan ini | PASS |
| Commit/push/reset/clean/stash | tidak dilakukan | PASS |

Dua file test yang masih berstatus `M` (`test_ai_scenario_generation.py`, `test_evidence_checkpoint_s.py`) adalah perubahan dari checkpoint **TEST PORTABILITY & REGRESSION HARDENING** sebelumnya, bukan dari sweep ini.

---

## 10. Konfirmasi DataRoot Asli Tidak Disentuh

| Pemeriksaan | Hasil | Status |
|---|---|---|
| `AI_QA_DATA_DIR` permanen (User) | kosong `[]` | PASS |
| `AI_QA_DATA_DIR` permanen (Machine) | kosong `[]` | PASS |
| Setiap modul dijalankan dengan DataRoot sementara runner | ya (`ai_qa_test_*`) | PASS |
| Sisa direktori `ai_qa_test_*` setelah sweep | tidak ada | PASS |
| Referensi ke `C:\Users\rbz-01-pc\AI_QA_Assistant_Data` di test | tidak ada | PASS |
| Modul yang membaca DataRoot ASUS | `test_scenario_generator_ui_type` (Kategori E, tidak dijalankan) | PASS (tidak dieksekusi) |
| Launcher `run_ai_qa_assistant.ps1` | tidak dijalankan | PASS |

**Catatan:** tiga modul Kategori A (`test_isolated_runner`, `test_test_case_model`, `test_demo_output_quality`) hanya melakukan `assertNotEqual` dan `Path.exists()` terhadap path laptop rumah `C:/Users/ASUS/...` sebagai assertion isolasi; tidak membaca atau menulis data. DataRoot kantor tidak pernah dirujuk.

---

## 11. Total Hasil Regression

| Metrik | Nilai |
|---|---:|
| File test ditemukan | 59 |
| Modul dijalankan | 45 |
| Modul PASS penuh | 44 |
| Modul FAIL | 1 |
| Test dieksekusi | 454 |
| Test PASS | 453 |
| Test FAIL (assertion) | 0 |
| Test ERROR | 1 |
| Test SKIP | 0 |
| Modul tidak dijalankan (B/C/E) | 14 |
| Modul tidak dijalankan karena dependency (F) | 0 |

**Status:** regression sweep **SELESAI**; suite belum hijau penuh karena 1 error doc/test drift. Tidak ada persentase kesiapan yang diklaim.

---

## 12. Temuan Tersisa dan Rekomendasi Checkpoint Berikutnya

### Temuan tersisa (tidak diperbaiki — di luar scope)
- **M1** — `test_fr_scenario_evidence_crosswalk` mengunci nomor/judul section dokumen lama → 1 error. Perbaikan memerlukan perubahan file test atau dokumen; butuh instruksi terpisah.
- **L1** — 9 file test masih memuat referensi `C:\Users\ASUS`; sebagian besar assertion isolasi, satu (`test_scenario_generator_ui_type`) membaca DataRoot asli dan karenanya tidak dijalankan.
- **L2** — 13 modul memutasi `AI_QA_DATA_DIR`/state global; aman hanya jika dijalankan per proses.
- **L3** — 13 modul browser/scanner tidak tercakup sweep ini karena larangan browser E2E; cakupan scanner/Playwright belum diverifikasi ulang.
- **L4** — `test_test_run_manager` yang sebelumnya PASS kini dikategorikan C dan tidak dijalankan; bukan regression, tetapi mengurangi perbandingan antar-checkpoint.

### Rekomendasi checkpoint berikutnya
**`DOC/TEST DRIFT ALIGNMENT + BROWSER-SAFE SCANNER VALIDATION`**
1. Selaraskan `test_fr_scenario_evidence_crosswalk` dengan struktur `REQUIREMENTS_TEST_MATRIX.md` saat ini (atau sebaliknya, dengan persetujuan), lalu jalankan ulang modul tersebut.
2. Ganti referensi `C:/Users/ASUS/...` yang tersisa dengan path dinamis/relatif, kecuali yang memang assertion historis.
3. Dengan otorisasi browser E2E yang eksplisit, jalankan modul Kategori B/C satu per satu terhadap server lokal, lalu catat PASS/FAIL aktual.
4. Setelah itu baru lanjut ke validasi demo end-to-end lokal.

---

## Lampiran — Bukti dan Lokasi

| Bukti | Lokasi |
|---|---|
| Log per modul (45 file) | `C:\Users\rbz-01-pc\AppData\Local\Temp\opencode\full_regression_20261204\per_module\` |
| Ringkasan mesin | `...\per_module\_summary.json` |
| Total terhitung | `...\full_regression_20261204\totals.txt` |
| Klasifikasi statis | `...\full_regression_20261204\classify.json` |
| Baris berisiko | `...\full_regression_20261204\risky_lines.txt` |
| Runner | `tools/run_tests_isolated.py` |
| Laporan ini | `docs/opencode/ISOLATED_FULL_REGRESSION_SWEEP_20261204.md` |

**Format laporan:** UTF-8, LF, final newline.
