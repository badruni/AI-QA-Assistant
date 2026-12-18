# CHECKPOINT 15D — Menu 13 Regression Tests

Tanggal: 2026-12-07
Repo: `C:\Users\rbz-01-pc\Projects\AI-QA-Assistant`
HEAD: `c2f1f6dda83cd6961f3faff557455ce89b5c7e42` (tidak ada commit/push)
Python verifikasi: `.venv-scanner\Scripts\python.exe` (3.14.10)

---

## 1. Tujuan

Memperkuat cakupan regresi Menu 13 dengan menguji **fungsi asli** `agent.run_ai_scenario_menu()`:

- mode 1 (rule-based), mode 2 (AI-assisted), mode 3 (hybrid);
- enhancement AI dengan provider/enhancer di-mock (tanpa Ollama/network);
- regresi `SimpleNamespace.get` yang menjadi akar defect 15C.

Batasan yang dipegang: perubahan hanya pada file test, `agent.py` tidak diubah untuk mempermudah testing, tidak ada test lama yang dihapus/dilemahkan/di-skip, tidak memakai DataRoot pengguna, dan tidak commit/push.

---

## 2. Bukti yang Diperiksa

Dokumen dan kode yang dibaca penuh/sebagian sebelum perubahan:

- `docs/OPENCODE_WORKING_PROTOCOL.md`
- `docs/PROJECT_WORKING_RULES.md`
- `docs/opencode/CHECKPOINT_15C_MENU13_AUDIT_FIX_20261207.md`
- `agent.py` L1377–1574 (`run_ai_scenario_menu`), termasuk `discovery.pages` (L1435) dan blok enhancement (L1483–1551)
- `tests/test_scenario_generator_ui_type.py`
- `tests/test_agent_menu_and_restriction.py`
- `tests/test_ai_scenario_generation.py`
- `tests/test_test_scenario_generator.py`
- `tools/run_tests_isolated.py`
- `core/ai_scenario_generator.py`, `core/test_scenario_generator.py`, `core/test_case_model.py`, `core/path_safety.py`
- `modules/ai_scenario_enhancer.py`, `core/ai_provider.py`

Baseline: `agent.py` SHA-256 `2abe7c4f4465052adecd7c434338144555da41fbb90b660c611254c5c1d1e8ae` (73.368 B), tidak berubah sampai akhir checkpoint.

---

## 3. Hasil

### 3.1 File test baru

`tests/test_agent_ai_scenario_menu.py`

- 464 baris, 16.275 B
- SHA-256: `3eb777f1c3bd54689ee496d1c929371e2d1f3a9ef31e34f7a173e8124550e02d`
- Status git: `??` (untracked, file baru)

Desain isolasi:

- `AI_QA_DATA_DIR` diarahkan ke temporary directory sebelum `import agent` (kecuali saat dijalankan oleh `tools/run_tests_isolated.py`, yang sudah menyediakan DataRoot temporer).
- `load_scanner_config` di-patch ke konfigurasi proyek temporer.
- `builtins.input` di-patch per test.
- `create_provider`, `AIConfig`, `OllamaProvider`, `AIScenarioEnhancerConfig`, dan `AIScenarioEnhancer` di-mock; tidak ada panggilan Ollama/network.
- Fixture `unified_qa_*.json` sintetis dibuat di direktori proyek temporer.
- Cleanup `atexit` menghapus direktori temporer modul.

### 3.2 Test yang ditambahkan (7 test, semuanya memanggil fungsi asli)

| Test | Yang diverifikasi |
|---|---|
| `test_mode1_rule_based_creates_and_persists_scenarios` | Mode 1 membuat dan mempersist test case; `review_status` tetap `needs_review`; `log_info` sekali; tidak ada warning |
| `test_mode1_discovery_conversion_does_not_call_get` | Output `Halaman : 2`; tidak ada `AttributeError`, `.get`, atau traceback |
| `test_mode2_provider_unavailable_stops_without_exception` | Mode 2 dengan provider unavailable berhenti ramah; tidak ada test case dibuat; tidak ada exception |
| `test_mode3_ai_disabled_keeps_rule_based_result` | Jawaban `n`; hasil rule-based tetap dibuat; tidak ada error |
| `test_mode3_ai_enabled_provider_unavailable_keeps_rule_based_result` | Hybrid nyata dengan provider unavailable; fallback rule-based; status tetap `needs_review` |
| `test_enhancement_preserves_cases_and_review_state` | Mock enhancer mencoba mengubah `automation_status`/`review_status`; menu mengabaikannya; id/judul/steps/source_pages dipertahankan; confidence naik; deskripsi berisi `Catatan AI: ...` |
| `test_enhancement_failure_does_not_cancel_rule_based_result` | Enhancer melempar exception; hasil rule-based utuh; `log_warning` sekali dengan konteks `AI Scenario Enhancement` |

### 3.3 Perintah verifikasi dan hasil

Compile:

```text
.venv-scanner\Scripts\python.exe -m py_compile tests\test_agent_ai_scenario_menu.py
EXIT=0
```

Modul baru:

```text
.venv-scanner\Scripts\python.exe tools\run_tests_isolated.py tests.test_agent_ai_scenario_menu -v
Ran 7 tests ... OK
```

Modul terkait Menu 13:

```text
tests.test_scenario_generator_ui_type      Ran 2  OK (skipped=1)
tests.test_agent_menu_and_restriction      Ran 23 OK
tests.test_test_scenario_generator         Ran 25 OK
tests.test_ai_scenario_generation          Ran 26 OK
tests.test_test_case_model                 Ran 32 OK
```

Mutation check (di salinan repo temporer, bukan repo asli; salinan sudah dihapus):

- `discovery.pages` dikembalikan menjadi `discovery.get("pages")` → **7/7 test baru gagal**, dengan pesan `'types.SimpleNamespace' object has no attribute 'get'`.
- `logger` tak terdefinisi disisipkan pada jalur enhancement → test kegagalan enhancement **gagal**, membuktikan test mengikat perilaku asli.

### 3.4 Full isolated suite — 61 modul

Runner: `tools/run_tests_isolated.py`, satu modul per proses, log lengkap di `%TEMP%\cp15d_full_tests_20261207_142040.log`.

Ringkasan:

- Modul dijalankan: **61/61**
- Total test: **633**
- PASS: **632**
- FAIL: **0**
- SKIP: **1**
- Modul dengan `EXIT != 0`: **0**
- `Traceback` di log: **0**
- `[ERROR]` di log: **0**

| Modul | Tests | Status | Exit |
|---|---:|---|---:|
| `tests.test_access_classification` | 11 | OK | 0 |
| `tests.test_advanced_progress` | 3 | OK | 0 |
| `tests.test_agent_ai_scenario_menu` | 7 | OK | 0 |
| `tests.test_agent_menu_and_restriction` | 23 | OK | 0 |
| `tests.test_ai_scenario_generation` | 26 | OK | 0 |
| `tests.test_authentication_discovery` | 14 | OK | 0 |
| `tests.test_authorization_manager` | 15 | OK | 0 |
| `tests.test_backup_restore` | 2 | OK | 0 |
| `tests.test_checkpoint_k_component_behavior` | 7 | OK | 0 |
| `tests.test_component_coverage_traceability` | 8 | OK | 0 |
| `tests.test_demo_integration_checkpoint4` | 12 | OK | 0 |
| `tests.test_demo_output_quality` | 11 | OK | 0 |
| `tests.test_document_content_model` | 16 | OK | 0 |
| `tests.test_document_generator` | 3 | OK | 0 |
| `tests.test_document_manager` | 11 | OK | 0 |
| `tests.test_documentation_generator` | 5 | OK | 0 |
| `tests.test_docx_renderer` | 3 | OK | 0 |
| `tests.test_evidence_checkpoint_s` | 18 | OK | 0 |
| `tests.test_evidence_integration` | 4 | OK | 0 |
| `tests.test_evidence_manager` | 10 | OK | 0 |
| `tests.test_evidence_viewer_open` | 3 | OK | 0 |
| `tests.test_evidence_viewer` | 5 | OK | 0 |
| `tests.test_finding_classifier` | 22 | OK | 0 |
| `tests.test_findings` | 28 | OK | 0 |
| `tests.test_fr_scenario_evidence_crosswalk` | 8 | OK | 0 |
| `tests.test_frontend_evidence_integrity` | 6 | OK | 0 |
| `tests.test_frontend_qa_workflow` | 7 | OK | 0 |
| `tests.test_frontend_scanner_evidence_integration` | 3 | OK | 0 |
| `tests.test_generic_uat_inspection` | 15 | OK | 0 |
| `tests.test_homepage_inspection` | 7 | OK | 0 |
| `tests.test_image_inspection` | 3 | OK | 0 |
| `tests.test_isolated_runner` | 1 | OK | 0 |
| `tests.test_link_inspection` | 9 | OK | 0 |
| `tests.test_logger_security` | 6 | OK | 0 |
| `tests.test_path_safety` | 5 | OK | 0 |
| `tests.test_playground_server_backlog` | 8 | OK | 0 |
| `tests.test_playwright_integration` | 3 | OK | 0 |
| `tests.test_playwright_request_guard` | 19 | OK | 0 |
| `tests.test_progress_tracking` | 3 | OK | 0 |
| `tests.test_project_data_isolation` | 3 | OK | 0 |
| `tests.test_project_manager` | 12 | OK | 0 |
| `tests.test_qa_playground_browser_e2e` | 16 | OK | 0 |
| `tests.test_qa_playground_c2_1_evidence` | 8 | OK | 0 |
| `tests.test_qa_playground_checkpoint_e` | 4 | OK | 0 |
| `tests.test_qa_playground_component_detection` | 7 | OK | 0 |
| `tests.test_qa_playground_scenario_assertions` | 7 | OK | 0 |
| `tests.test_qa_playground_scenario_engine` | 10 | OK | 0 |
| `tests.test_qa_workflow` | 9 | OK | 0 |
| `tests.test_report_finding_integration` | 3 | OK | 0 |
| `tests.test_report_manager` | 13 | OK | 0 |
| `tests.test_request_safety_delivery` | 7 | OK | 0 |
| `tests.test_request_safety` | 9 | OK | 0 |
| `tests.test_requirements_test_matrix_consistency` | 2 | OK | 0 |
| `tests.test_scenario_generator_ui_type` | 2 | OK (skip 1) | 0 |
| `tests.test_security` | 18 | OK | 0 |
| `tests.test_sensitive_url_handling` | 4 | OK | 0 |
| `tests.test_test_case_model` | 32 | OK | 0 |
| `tests.test_test_execution_engine` | 35 | OK | 0 |
| `tests.test_test_run_manager` | 12 | OK | 0 |
| `tests.test_test_scenario_generator` | 25 | OK | 0 |
| `tests.test_website_discovery` | 25 | OK | 0 |

Alasan skip (satu-satunya):

- `tests.test_scenario_generator_ui_type` — path hardcoded `C:/Users/ASUS/...` pada test lama. Skip ini sudah ada sebelum 15D dan **bukan** akibat perubahan ini. Test lama tidak dihapus/diubah.

### 3.5 Backup dan SHA-256

Backup sebelum perubahan:

```text
backups\before_15d_menu13_tests_20261207_141735\
```

Manifest SHA-256:

```text
4ccae2dd3aab0eead4fc969fd8f9527fa132b28561082ca89cb228adde20e8df  MANIFEST_SHA256.txt
878a4166e2a045370af2b98bfcfd4475472c63857313c51f7fe1173e8713d7d7  tests/test_scenario_generator_ui_type.py
209fb2a977346391b4e9afa7c6364a6a3315cede9b11f1e289d71aa9b86035af  tests/test_agent_menu_and_restriction.py
```

Kedua file di backup tetap **byte-identik** dengan kondisi sekarang (tidak jadi diubah). Implementasi akhir memakai modul test baru, bukan mengubah test lama.

### 3.6 File yang berubah

Dari pekerjaan 15D:

- **Baru:** `tests/test_agent_ai_scenario_menu.py` (untracked).
- **Tidak berubah:** `agent.py`, `tests/test_scenario_generator_ui_type.py`, `tests/test_agent_menu_and_restriction.py`, dan seluruh kode produksi lain.

`agent.py` SHA-256 akhir: `2abe7c4f4465052adecd7c434338144555da41fbb90b660c611254c5c1d1e8ae` (sama dengan 15C).

### 3.7 Git status / diff (ringkas)

HEAD: `c2f1f6dda83cd6961f3faff557455ce89b5c7e42`. Tidak ada commit/push.

Status tracked (sudah ada sebelum 15D, bukan dari pekerjaan ini):

- `M agent.py`
- `M core/test_execution_engine.py`
- `M local_test_site/playground_server.py`
- `M tests/test_test_execution_engine.py`
- `D` 36 file dokumentasi di `docs/opencode/` (pemindahan/penghapusan yang sudah ada sebelumnya)

`git diff --stat` (tracked): 40 file, `+363 / -7663`; tidak ada satu pun perubahan tracked yang berasal dari 15D.

Untracked dari 15D: hanya `tests/test_agent_ai_scenario_menu.py`. File untracked lain (zip, skrip audit, backup `.bak`, `tests/test_document_generator.py.fixed`, `tests/test_playground_server_backlog.py`, dll.) sudah ada sebelumnya dan tidak disentuh.

### 3.8 Isolasi data dan lingkungan

- `AI_QA_DATA_DIR` pengguna: tidak ada direktori `M13TEST` yang dibuat.
- Tidak ada sisa `menu13_agent_test_*`, `cp15d_mut_*`, atau `cp15d_partial_*` di `%TEMP%`.
- Playground tetap berjalan: `HTTP 200`, 22.971 byte; tidak di-restart dan tidak ada server baru di port 8000.

---

## 4. Temuan

### 4.1 Latent defect baru (P3, dilaporkan — tidak diperbaiki)

**Judul:** Enhancement memotong `output["test_cases"]` di memori saat enhancer mengembalikan lebih sedikit skenario.

**Reproduksi (fakta, dijalankan):**

- 3 skenario rule-based, enhancer mengembalikan 1 skenario.
- Hasil: `ORIGINAL_COUNT 3`, `ENHANCED_COUNT 1`, `DROPPED 2`.

**Akar masalah (fakta kode):**

- `modules/ai_scenario_enhancer.py` L182: `rule_scenarios[: self.config.max_scenarios]` (default `max_scenarios=30`).
- `agent.py` L1512–1543: `enhanced_cases` hanya dibangun dari `enhanced_result.enhanced_scenarios`, lalu `output["test_cases"] = enhanced_cases`.

**Dampak (analisis):**

- Data yang sudah dipersist ke `TestCaseStore` **tidak** terhapus.
- Angka `created/skipped/duplicates` yang dicetak berasal dari key lain, sehingga tidak berubah.
- Saat ini dampak terbatas pada daftar `output["test_cases"]` di memori; belum terlihat oleh pengguna, tetapi berbahaya bagi konsumen output tersebut di masa depan (misalnya ekspor atau ringkasan berbasis `test_cases`).

**Usulan perbaikan (belum diterapkan, di luar scope 15D):**

- Inisialisasi `enhanced_cases = list(originals)`.
- Ganti item per indeks hanya untuk skenario yang dikembalikan enhancer.
- Pertahankan sisa item setelah indeks terakhir yang di-enhance.

### 4.2 Catatan test lama

`tests/test_scenario_generator_ui_type.py` tetap lemah (mereimplementasi konversi dict→`SimpleNamespace`, bukan memanggil menu asli) dan tetap skip karena path hardcoded. Tidak dihapus, tidak diubah, tidak di-skip ulang secara buatan.

---

## 5. Status

| Aspek | Status |
|---|---|
| Test baru (7 test) | **VERIFIED** — dijalankan dan lulus |
| Compile test baru | **VERIFIED** — `EXIT=0` |
| Modul terkait Menu 13 | **VERIFIED** — semua OK |
| Full 61-module isolated suite | **VERIFIED** — 633 test, 632 pass, 0 fail, 1 skip |
| Mutation check (test benar-benar menangkap regresi) | **VERIFIED** — di salinan temporer |
| Isolasi DataRoot dan cleanup | **VERIFIED** — tidak ada sisa data pengguna |
| Latent defect truncation enhancement | **REPORTED** — belum diperbaiki |
| Ollama end-to-end nyata | **UNKNOWN / tidak diuji** — sengaja tidak dipakai; tidak ada Ollama |
| Commit/push | **Tidak dilakukan** |

---

## 6. Dampak MVP

- Regresi Menu 13 kini menguji jalur nyata `run_ai_scenario_menu()`, bukan reimplementasi, sehingga defect tipe 15C (`SimpleNamespace.get`) dan kerusakan pada enhancement akan tertangkap.
- Tidak ada perubahan kode produksi dan tidak ada perubahan perilaku aplikasi.
- Tidak ada dependensi baru.
- Latent defect P3 tidak memblokir demo saat ini karena data persisten dan angka laporan tidak terpengaruh, tetapi perlu dijadwalkan perbaikannya.

---

## 7. Keputusan

1. Terima `tests/test_agent_ai_scenario_menu.py` sebagai bagian dari 15D.
2. Jangan mengubah `agent.py` pada checkpoint ini; latent defect truncation enhancement dipisahkan ke task perbaikan tersendiri dan menunggu persetujuan.
3. Tidak ada commit/push pada checkpoint ini.
4. Verifikasi berikutnya yang disarankan: perbaikan P3 (dengan test regresi baru) dan, bila Ollama tersedia, smoke test enhancement end-to-end di luar suite otomatis.
