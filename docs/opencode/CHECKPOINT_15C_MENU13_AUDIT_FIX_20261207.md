# CHECKPOINT 15C - AUDIT DAN PERBAIKAN MENU 13 (AI SCENARIO GENERATOR) - 7 Desember 2026

| Field | Value |
|---|---|
| Date and time | 2026-12-07, 13:45-14:05 WIB (Asia/Jakarta, +07:00) |
| Phase and active task | Checkpoint 15C - audit teknis penuh menu 13 dan seluruh error verifikasi yang pernah terlihat |
| Repository | `C:\Users\rbz-01-pc\Projects\AI-QA-Assistant` |
| Branch / HEAD | `master` / `c2f1f6dda83cd6961f3faff557455ce89b5c7e42` |
| Machine | `RBZ-PC-0001`, Windows 10.0.19045, PowerShell 7.6.10 |
| Python (satu-satunya yang sah) | 3.14.10 (`.venv-scanner\Scripts\python.exe`) |
| Protocol | `docs/OPENCODE_WORKING_PROTOCOL.md` v1.1, `docs/PROJECT_WORKING_RULES.md` v1.1 |
| Related checkpoints | 15A (`CHECKPOINT_15A_FINAL_DEMO_REHEARSAL_20261207.md`), 15B (`CHECKPOINT_15B_INTERACTIVE_MENU_DEMO_20261207.md`) |
| Entry point | `agent.py` - menu 13 `run_ai_scenario_menu()` |
| Overall status | **VERIFIED** - 2 bug menu 13 diperbaiki dan diverifikasi live; 626 test lulus; 1 test skip karena konfigurasi environment (bukan bug kode) |

---

## 1. Ringkasan Eksekutif

Menu 13 gagal karena dua defect terpisah yang saling menutupi:

1. **Defect akses objek** - laporan JSON dikonversi menjadi `SimpleNamespace`, lalu
   kode masih memanggil `discovery.get("pages")`. Ini menghasilkan
   `'types.SimpleNamespace' object has no attribute 'get'` dan menghentikan menu
   sebelum mode dipilih. Perbaikan satu baris (`discovery.pages`) sudah diterapkan
   pengguna dan dipertahankan; tidak ada akses `.get()` lain pada objek hasil
   konversi.
2. **Defect blok M4 AI Scenario Enhancement** - blok yang berjalan saat AI aktif
   memakai nama yang tidak diimpor (`create_provider`, `logger`, `TestCase`) dan
   memutasi `TestCase` yang `frozen`. Saat provider tidak tersedia, blok ini tetap
   melempar `NameError: name 'logger' is not defined` dari dalam `except`, sehingga
   keseluruhan menu dilaporkan gagal **setelah** skenario rule-based sebenarnya
   sudah tersimpan.

Kedua defect diperbaiki. Verifikasi live: mode 1, 2, dan 3 (AI aktif/nonaktif,
Ollama tersedia/tidak) selesai tanpa `[ERROR]`. Seluruh 60 modul test (626 test)
lulus dengan interpreter yang benar; satu test di-skip karena path `ASUS`
hardcoded (BL-07).

**Klasifikasi hasil:**

| Item | Status |
|---|---|
| Root cause menu 13 | **VERIFIED** (reproduksi live pada salinan pra-perbaikan) |
| Perbaikan `agent.py` | **VERIFIED** (compile + live + test) |
| Jalur enhancement AI (provider tersedia) | **VERIFIED dengan provider palsu**; Ollama nyata **UNKNOWN** (tidak terpasang/aktif) |
| Suite regresi penuh | **VERIFIED** - 626 test, 0 FAIL, 1 SKIP |
| Playground sebagai penyebab | **DITOLAK** - playground HTTP 200; menu 13 tidak memanggil jaringan |
| Commit/push | Tidak dilakukan (sesuai instruksi) |

---

## 2. Lingkup, Batasan, dan yang Tidak Diubah

**Dalam lingkup:**

- `agent.py` fungsi `run_ai_scenario_menu()` (menu 13) dan blok M4 enhancement.
- Klasifikasi seluruh error verifikasi yang pernah terlihat: interpreter salah,
  konfigurasi test, bug kode, kebutuhan server lokal.
- Bukti backup, compile-check, live run, dan suite regresi.

**Di luar lingkup / tidak diubah:**

- Test tidak diubah, tidak dihapus, tidak di-skip secara artifisial.
- `core/ai_scenario_generator.py`, `core/test_scenario_generator.py`,
  `core/test_case_model.py`, `modules/ai_scenario_enhancer.py` tidak diubah
  (hanya diperiksa).
- Data proyek pengguna dan DataRoot tidak disentuh; semua uji live memakai
  DataRoot sementara di `%TEMP%`.
- Playground `127.0.0.1:8000` (PID 2984) tidak di-restart dan tidak diganggu.
- File tracked lain yang sudah dimodifikasi pengguna
  (`core/test_execution_engine.py`, `local_test_site/playground_server.py`,
  `tests/test_test_execution_engine.py`) dan 36 dokumen tracked yang terhapus
  **tidak** disentuh.
- BL-07 (path `ASUS` hardcoded) dan BL-08 (drift dokumentasi) hanya dilaporkan.

---

## 3. Metode Verifikasi

- Interpreter: hanya `.venv-scanner\Scripts\python.exe` (Python 3.14.10).
  `C:\Python315\python.exe` (3.15.2) dipakai **hanya** untuk membuktikan hipotesis
  "interpreter salah", bukan untuk verifikasi hasil.
- Test runner: `tools\run_tests_isolated.py <module>`, satu modul per proses,
  DataRoot sementara otomatis.
- Live menu 13: DataRoot sementara + laporan `unified_qa_*.json` sintetis
  (disalin dari artefak 15A, `project_id` diganti). Mode 1 bersifat rule-based
  sehingga tidak memerlukan AI atau approval.
- Jalur enhancement AI diuji dengan provider/enhancer palsu (monkeypatch
  terarah) untuk membuktikan kontrak data tanpa Ollama.
- Playground diverifikasi tetap hidup (HTTP 200, 22.971 B) dan tidak dipakai
  sebagai variabel uji.

---

## 4. Akar Masalah

### RC-1 - Akses `.get()` pada `SimpleNamespace` (menu 13)

- Lokasi: `agent.py` `run_ai_scenario_menu()`, baris 1424 mengonversi
  `discovery` menjadi `SimpleNamespace`, lalu baris lama
  `len(discovery.get("pages") or [])` memanggil method yang tidak ada.
- Bukti: menjalankan salinan pra-perbaikan
  (`backups\before_menu13_fix_20261207_133727\agent.py`) pada DataRoot sementara
  menghasilkan:
  `[ERROR] Scenario generation tidak dapat diselesaikan.`
  `Detail aman: 'types.SimpleNamespace' object has no attribute 'get'`
- Perbaikan: `discovery.pages` (baris 1435). Audit seluruh fungsi memastikan
  `.get()` yang tersisa hanya dipakai pada `report`, `result`, `frontend`, dan
  `output` yang masih berupa `dict` (baris 1405-1428, 1500-1560).
- Dampak turunan: karena menu berhenti sebelum `input("Pilih mode: ")`, input
  pipeline menjadi bergeser dan memicu pesan tak terkait
  `[ERROR] File konfigurasi template tidak ditemukan.` (menu 1) pada run
  non-interaktif. Ini gejala, bukan defect terpisah.

### RC-2 - Blok M4 enhancement memakai nama yang tidak ada

Blok M4 ada di HEAD (commit `30ab452`) tetapi tidak pernah dijalankan dengan AI
aktif. Empat defect independen:

| # | Kode lama | Kegagalan |
|---|---|---|
| 1 | `create_provider(...)` | `NameError` - `create_provider` tidak diimpor di `agent.py` |
| 2 | `logger.warning(...)` di `except` | `NameError` - tidak ada `logger` di `agent.py`; error ini menimpa error asli dan lolos ke handler luar |
| 3 | `TestCase(**new_tc)` | `NameError` (`TestCase` tidak diimpor) dan, jika diimpor, `TypeError` karena `new_tc` memuat key tambahan (`enhancement_notes`, `ai_confidence`, `ai_requires_review`, `ai_source`, `ai_observations`) |
| 4 | `orig_tc.enhancement_notes = ...` | `FrozenInstanceError` - `TestCase` adalah `@dataclass(frozen=True)` |

Bukti: run live mode 3 (AI diaktifkan, Ollama mati) pada kode pra-perbaikan:
`Tidak ada request pembuatan skenario...` lalu
`[ERROR] Scenario generation tidak dapat diselesaikan.`
`Detail aman: name 'logger' is not defined` - padahal 4 test case rule-based
sudah tersimpan.

### RC-3 - Kegagalan enhancement membatalkan alur yang sudah berhasil

Handler luar `run_ai_scenario_menu()` menangkap exception blok enhancement dan
mencetak "Scenario generation tidak dapat diselesaikan", menyesatkan operator
meskipun `created=4` sudah terjadi. Perbaikan membuat enhancement bersifat
aditif dan gagal secara senyap (tercatat sebagai warning), tanpa membatalkan
hasil rule-based.

### RC-4 - Interpreter salah (3.15) menghasilkan kegagalan palsu

- `C:\Python315\python.exe` (3.15.2) tidak memiliki `python-docx`, `playwright`,
  maupun `greenlet`.
- Bukti langsung: `tests.test_docx_renderer` di 3.15 -> `FAILED (errors=2)` dengan
  `RuntimeError: python-docx belum terpasang`; di `.venv-scanner` -> `OK`.
  `tests.test_qa_playground_browser_e2e` di 3.15 -> skip (Playwright tidak ada);
  di `.venv-scanner` -> 16 test lulus.
- Bukti sisa: 252 file `.pyc` bertag `cpython-315` vs 99 `cpython-314`.
- Kesimpulan: hasil test 3.15 **tidak valid** dan tidak boleh dipakai sebagai
  dasar perbaikan kode.

### RC-5 - Regression test menu 13 tidak menguji kode nyata

`tests/test_scenario_generator_ui_type.py`:

- Mendefinisikan ulang `_as_objects` sendiri dan **tidak pernah mengimpor
  `agent.py`**, sehingga tidak bisa menangkap RC-1 maupun RC-2.
- Test kedua memakai path hardcoded `C:/Users/ASUS/...` dan selalu `skipTest`
  di mesin ini (1 skip pada suite).
- Status: test tetap dipertahankan (tidak diubah); rekomendasi perbaikan ada di
  bagian 11.

### RC-6 - Path `ASUS` hardcoded pada beberapa test (BL-07)

Ditemukan di `test_demo_output_quality.py`, `test_fr_scenario_evidence_crosswalk.py`,
`test_isolated_runner.py`, `test_scenario_generator_ui_type.py`,
`test_test_case_model.py`, `test_component_coverage_traceability.py`. Sebagian
besar menjadi assertion/berkas opsional sehingga lulus, satu menjadi skip.
Ini backlog yang sudah tercatat (BL-07) dan tidak diperbaiki di 15C.

### RC-7 - Artefak formatting pada hotfix pengguna

- Baris kosong ekstra di EOF `agent.py` (sisa edit manual) dihapus agar diff
  minimal; file tetap berakhir dengan satu `\r\n`.
- Baris spasi-trailing di dalam fungsi (sekarang baris 1553) sudah ada sebelum
  15C dan tidak diubah.

### RC-8 - Klaim dokumentasi M4 tidak sesuai runtime

Dokumen `docs/AI_QA_Assistant_M4_WORKFLOW_INTEGRATION_2026-12-04.md` menyatakan
integrasi M4 terverifikasi, tetapi blok aktual tidak dapat berjalan (RC-2).
Ini contoh drift dokumentasi vs source (BL-08); dokumen tidak diubah di 15C.

---

## 5. Klasifikasi Error Verifikasi yang Pernah Terlihat

| Gejala | Klasifikasi | Bukti |
|---|---|---|
| `'types.SimpleNamespace' object has no attribute 'get'` | **Bug kode** (diperbaiki) | Reproduksi live pada backup pra-fix |
| `name 'logger' is not defined` (mode 3) | **Bug kode** (diperbaiki) | Reproduksi live; `logger` tidak ada di `agent.py` |
| `TestCase(**...)` / mutasi `frozen` | **Bug kode laten** (diperbaiki) | Statis: import tidak ada, field `frozen=True`, key tambahan |
| `python-docx belum terpasang` | **Interpreter salah** | 3.15 tidak punya `docx`; 3.14 lulus |
| Browser E2E error/skip | **Interpreter salah** | 3.15 tidak punya `playwright`; 3.14 lulus 16 test |
| Skip test `test_scenario_generator_ui_type` | **Konfigurasi test** | Path `C:/Users/ASUS/...` hardcoded (BL-07) |
| `File konfigurasi template tidak ditemukan` | **Efek samping** RC-1 | Input bergeser setelah menu 13 berhenti |
| Playground down / `ECONNREFUSED` | **Bukan penyebab** | Playground HTTP 200; menu 13 membaca laporan tersimpan, tanpa jaringan |
| Ollama tidak dapat dihubungi | **Kebutuhan eksternal** | Diharapkan; ditangani graceful (mode 2 berhenti, mode 3 lanjut rule-based) |

---

## 6. File yang Diperiksa

- `agent.py` - seluruh `run_ai_scenario_menu()` (1377-1574), import (1-100),
  pemanggilan `_as_objects`, dan seluruh akses objek hasil konversi.
- `core/ai_scenario_generator.py` - `_get`, `_allowed_urls`, `_build_prompt`,
  `generate_ai_scenarios`, `generate_hybrid_scenarios`.
- `core/test_scenario_generator.py` - `_discovery_pages`, `_internal_links`,
  `_page_url`, `_component_counts`, blok UAT/auth.
- `core/test_case_model.py` - `TestStep`, `TestCase`, `__post_init__`, `to_dict`,
  `TestCaseStore`, `Confidence`.
- `core/ai_provider.py` - `AIConfig`, `OllamaProvider`, `create_provider`.
- `modules/ai_scenario_enhancer.py` - `EnhancementResult`,
  `AIScenarioEnhancer.enhance_scenarios`, `_enhance_with_ai`.
- `core/logger.py`, `core/security.py` - `log_warning`, `sanitize_text`.
- `tools/run_tests_isolated.py` - mekanisme isolasi DataRoot.
- `tests/test_scenario_generator_ui_type.py`,
  `tests/test_agent_menu_and_restriction.py`,
  `tests/test_test_scenario_generator.py`,
  `tests/test_ai_scenario_generation.py`, `tests/test_test_case_model.py`.
- `docs/OPENCODE_WORKING_PROTOCOL.md`, `docs/PROJECT_WORKING_RULES.md`,
  `docs/DEVELOPMENT_BACKLOG.md`, roadmap/technical design, dokumen M4.
- `git log`/`git blame` untuk `_as_objects` dan blok M4 (commit `30ab452`).

---

## 7. Perubahan

Hanya satu file aplikasi yang diubah: `agent.py`.

| Lokasi | Perubahan |
|---|---|
| Baris 7 | Tambah `from dataclasses import replace` |
| Baris 90-93 | Import `Confidence` dari `core.test_case_model` |
| Baris 95 | Tambah `create_provider` pada import `core.ai_provider` |
| Baris 1435 | `discovery.get("pages")` -> `discovery.pages` (perbaikan pengguna, dipertahankan) |
| Baris 1483-1551 | Blok M4 enhancement ditulis ulang: guard `is_available()`, konversi aman, `dataclasses.replace`, sanitasi catatan AI, fallback senyap via `log_warning` |
| EOF | Hapus satu baris kosong berlebih |

Sifat perubahan pada blok M4:

- **Aditif** - hanya `description` dan `confidence` yang diperbarui.
- **Tidak auto-approve** - `review_status` dan `automation_status` tetap
  `needs_review`; `steps`, `source_pages`, `title`, `category` dipertahankan.
- **Batas panjang** - catatan AI dipotong agar `description` maksimal 1000 karakter.
- **Idempoten** - catatan tidak ditambahkan dua kali bila sudah ada.
- **Gagal aman** - exception apa pun hanya menghasilkan warning, hasil
  rule-based tetap disimpan dan dilaporkan.

Hash akhir `agent.py`:

```text
SHA-256 2ABE7C4F4465052ADECD7C434338144555DA41FBB90B660C611254C5C1D1E8AE
bytes   73368
```

---

## 8. Backup

Dibuat sebelum perubahan, hanya berisi file yang berpotensi diubah:

```text
backups\before_menu13_audit_20261207_135136\
    agent.py                          (73.585 B, SHA-256 e8907573...)
    core\ai_scenario_generator.py     (18.493 B, SHA-256 e4db3bf3...)
    tests\test_scenario_generator_ui_type.py (3.189 B, SHA-256 878a4166...)
    MANIFEST_SHA256.txt
```

Backup pengguna `backups\before_menu13_fix_20261207_133727\` **tidak diubah**
(`agent.py` 73.590 B, SHA-256 `AF0BA6B0...`). Tidak ada backup lama yang
ditimpa atau dihapus.

---

## 9. Hasil Verifikasi

### 9.1 Compile dan sintaks

| Pemeriksaan | Hasil |
|---|---|
| `py_compile agent.py` | **PASS** |
| `py_compile` 5 modul terkait | **PASS** |
| `ast.parse(agent.py)` | **PASS** (63 top-level node) |
| Referensi `logger`/`TestCase(` tersisa | Tidak ada |

### 9.2 Live menu 13 (DataRoot sementara)

| Skenario | Hasil | Catatan |
|---|---|---|
| Mode 1 (rule-based) | **PASS** | 4 dibuat, 0 dilewati, 0 duplikat, tanpa error |
| Mode 3, AI `y`, Ollama mati | **PASS** | 4 dibuat; AI dilewati; tanpa `[ERROR]` |
| Mode 3, AI `n` | **PASS** | 4 dibuat; tanpa request AI |
| Mode 2, AI `y`, Ollama mati | **PASS** | Berhenti sopan: "Tidak ada request pembuatan skenario" |
| Mode 2, AI `n` | **PASS** | Berhenti sopan, tanpa error |

Sebagai pembanding, salinan pra-perbaikan pada skenario yang sama menghasilkan
`AttributeError` (mode 1) dan `NameError: logger` (mode 3).

### 9.3 Jalur enhancement AI (provider palsu)

| Assertion | Hasil |
|---|---|
| Jumlah test case tetap 2 | **PASS** |
| Semua hasil tetap objek `TestCase` | **PASS** |
| `description` memuat "Catatan AI: ..." | **PASS** |
| `confidence` menjadi `high` | **PASS** |
| `review_status` tetap `needs_review` | **PASS** |
| `automation_status` tetap `needs_review` | **PASS** |
| `steps`, `source_pages`, `title` utuh | **PASS** |
| Enhancer melempar exception -> tidak ada `[ERROR]`, skenario utuh | **PASS** |

Catatan: ini verifikasi kontrak kode dengan provider palsu, bukan verifikasi
kualitas narasi Ollama nyata. Ollama tidak terpasang/aktif di mesin ini, sehingga
kualitas output AI tetap **UNKNOWN**.

### 9.4 Suite regresi penuh

Perintah: `.venv-scanner\Scripts\python.exe tools\run_tests_isolated.py <module>`
untuk seluruh 60 modul `tests/test_*.py`.

| Metrik | Hasil |
|---|---|
| Modul | 60 |
| Test dijalankan | 626 |
| Lulus | 625 |
| Gagal | 0 |
| Skip | 1 (`test_scenario_generator_ui_type.test_real_report_shape`, path ASUS) |
| Modul exit code != 0 | 0 |

Log: `%TEMP%\cp15c_after_tests_20261207_135744.log`.

Baseline pra-perubahan (log `%TEMP%\cp15c_baseline_tests_20261207_134918.log`)
juga 626 test/0 gagal, sehingga tidak ada regresi jumlah test.

### 9.5 Bukti interpreter salah

| Perintah | Hasil |
|---|---|
| `C:\Python315\python.exe -c "import docx"` | Gagal (tidak terpasang) |
| `C:\Python315\python.exe tools\run_tests_isolated.py tests.test_docx_renderer` | `FAILED (errors=2)` - `python-docx belum terpasang` |
| `C:\Python315\python.exe ... tests.test_qa_playground_browser_e2e` | Skip - Playwright tidak ada |
| `.venv-scanner` untuk kedua modul | Lulus |

---

## 10. Risiko Regresi dan Mitigasi

| Risiko | Tingkat | Mitigasi |
|---|---|---|
| Enhancement mengubah data yang di-approve | Rendah | Hanya `description`/`confidence`; status review tidak disentuh; diverifikasi assertion |
| `description` membengkak | Rendah | Dipotong 1000 karakter; `TestCase` men-sanitasi ulang |
| Provider check ganda (satu di menu, satu di enhancer) | Rendah | Hanya saat AI aktif; gagal cepat; tidak mengubah hasil |
| `create_provider` kini diimpor di level modul | Sangat rendah | Modul sudah diimpor sebelumnya; compile + suite lulus |
| Perilaku mode 3 saat Ollama mati berubah (tidak lagi error) | Diharapkan | Sesuai tujuan; output tetap memberi tahu AI dilewati |
| Test regresi menu 13 tetap lemah | Sedang | Dicatat sebagai rekomendasi; tidak diubah tanpa persetujuan |
| Path `ASUS` di test | Rendah | BL-07, tidak menambah kegagalan baru |

---

## 11. Isu Tersisa dan Dampak MVP

1. **Kualitas narasi AI nyata - UNKNOWN.** Ollama/model tidak tersedia. Jalur kode
   terbukti, tetapi kualitas dan latensi belum diukur.
2. **Test regresi menu 13 lemah (RC-5).** Rekomendasi: tambah test yang mengimpor
   `agent` dan memanggil `run_ai_scenario_menu()` dengan `input` di-patch serta
   laporan fixture, sehingga RC-1/RC-2 tertangkap otomatis. Perlu persetujuan
   karena menyentuh test.
3. **Path `ASUS` hardcoded (BL-07).** Menyebabkan 1 skip; perbaikan portabilitas
   test perlu checkpoint tersendiri.
4. **Drift dokumentasi M4 (BL-08/RC-8).** Dokumen menyatakan VERIFIED padahal
   runtime gagal. Perlu koreksi dokumentasi.
5. **`ai_enhanced` tidak dibaca.** Variabel status internal tidak dipakai untuk
   output; tidak berbahaya, dibiarkan agar diff minimal.
6. **Dampak MVP:** menu 13 kini dapat didemokan untuk mode rule-based dan hybrid
   tanpa Ollama, dan tidak lagi melaporkan kegagalan palsu. Untuk demo AI
   sesungguhnya tetap diperlukan Ollama + model lokal.

---

## 12. Rekomendasi Checkpoint Berikutnya

1. **15D - Penguatan regression test menu 13** (dengan persetujuan): test integrasi
   `agent.run_ai_scenario_menu` untuk mode 1/2/3 dan jalur enhancement.
2. **Housekeeping BL-07/BL-08**: portabilitas path test dan sinkronisasi dokumen
   M4 dengan perilaku aktual.
3. **Rehearsal AI nyata**: bila Ollama tersedia, jalankan mode 2/3 dan catat
   kualitas narasi, latensi, serta perilaku saat model tidak ada.
4. Lanjutkan 15B (rehearsal menu interaktif) hanya di terminal operator nyata;
   harness ini tidak memiliki TTY.

---

## 13. Lampiran

**Perintah verifikasi utama:**

```powershell
# compile
.\.venv-scanner\Scripts\python.exe -m py_compile agent.py

# satu modul
.\.venv-scanner\Scripts\python.exe tools\run_tests_isolated.py tests.test_agent_menu_and_restriction

# live menu 13 (DataRoot sementara)
$env:AI_QA_DATA_DIR = "<temp-root>"
'3','3','<PROJECT_ID>','5','13','1','9' | .\.venv-scanner\Scripts\python.exe agent.py
```

**Artefak sementara (boleh dihapus, bukan data pengguna):**

- `%TEMP%\cp15c_audit_20261207_134600\` - DataRoot uji + 7 proyek sintetis.
- `%TEMP%\cp15c_after_tests_20261207_135744.log` - log suite pasca-perbaikan.
- `%TEMP%\cp15c_baseline_tests_20261207_134918.log` - log suite baseline.

**Batasan yang diakui:** verifikasi live dilakukan non-interaktif (input
di-pipe); harness tidak memiliki TTY. Tidak ada commit/push. Tidak ada operasi
Git destruktif. Playground tidak disentuh.
