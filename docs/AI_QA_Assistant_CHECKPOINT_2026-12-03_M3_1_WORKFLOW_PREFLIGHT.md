# M3.1 — WORKFLOW PREFLIGHT & TEST DESIGN (READ-ONLY)

## 1. Tujuan

Persiapkan validasi End-to-End Workflow AI QA Assistant berdasarkan implementasi kode aktual. Petapan alur pengguna dari project sampai laporan QA dan DOCX, tanpa menjalankan scanner, test suite, atau DOCX renderer. Hanya melakukan inspeksi baca-only terhadap kode dan dokumentasi yang sudah ada.

## 2. File dan Fungsi yang Diperiksa

### 2.1 `agent.py` — Entry point pengguna dan menu antarmuka
- `run_documentation_generator(active_project_id)` (baris 1203-1297): Menu utama documentation generator dengan opsi:
  - [1] Buat draft UAT Website (UAT_Web)
  - [2] Buat draft UAT CMS (UAT_CMS)
  - [3] Buat draft User Guide Web
  - [4] Buat draft User Guide CMS
  - [5] Daftar dan review dokumen (lihat, acknowledge unverified, approve, export DOCX)
  - [6] Kembali
- `select_active_project()`: Memproyek ID aktif
- `open_document_viewer(active_project_id, doc_id)`: Buka viewer dokument
- `approve_document(project_id, document_id)`: Setujui dokument (via menu action 3)
- `acknowledge_unverified(project_id, document_id, reviewer, note)`: Acknowledgment bagian belum diverifikasi (via menu action 2)
- `render_approved_docx(project_id, document_id)`: Render DOCX fisik (via menu action 4)

### 2.2 `modules/documentation_generator.py` — Generate draft dokument
- `generate_document_draft(project_id, document_type)` (baris 480-567): Membuat content model JSON draft
  - `UAT_Web`: butuh Test Run report + discovery result
  - `User_Guide_Web`: butuh discovery result dari Unified QA
  - Mengembalikan dict `{'manifest', 'version'}` dengan status `NEEDS_REVIEW`

### 2.3 `core/document_manager.py` — Manajemen dokument dan approval
- `create_project(project_id)`: Membuat proyek baru
- `list_projects()`: Daftar proyek
- `get_project(project_id)`: Dapatkan record proyek (butuh `project_config.json`)
- `create_document(project_id, document_type, title, content, status, source_summary, unverified_sections)`: Buat dokument dan versi awal
- `acknowledge_unverified(project_id, document_id, reviewer, note)`: Pindahkan unverified ke resolved_unverified
- `approve_document(project_id, document_id)`: Ubah status ke APPROVED setelah syarat terpenuhi
- `render_approved_docx(project_id, document_id)`: Render DOCX (hanya untuk APPROVED)

### 2.4 `core/docx_renderer.py` — Render DOCX fisik
- `render_approved_docx(project_id, document_id)` (baris 92-266): Hanya untuk status APPROVED
- `_verified_image(project_id, evidence_id, records)` (baris 10-23): Validasi evidence SHA-256 dan ketersediaan file fisik
- Penyisipan gambar: Hanya ketika `kind == "image"` di content model blocks (baris 244-248)

### 2.5 `core/evidence_manager.py` — Manajemen evidence
- `list_evidence(project_id)`: Daftar record evidence untuk project
- `verify_evidence(project_id, evidence_id)`: Verifikasi SHA-256 file fisik
- `register_evidence(project_id, file_path, evidence_type, ...)`: Daftarkan evidence baru

### 2.5 `tools/run_tests_isolated.py` — Isolasi DataRoot
- Mengatur `AI_QA_DATA_DIR` ke `tempfile.mkdtemp()` sebelum import modul mana pun
- Pattern: set env sebelum `import core.*`

## 3. Workflow Aktual (Diterjemah dari Kode)

### 3.1 Alur Lengkap Dari Project Sampai QA Report

| Tahap | Fungsi/Kode | Input | Output | Prasyarat |
|-------|-------------|-------|--------|-----------|
| **1. Project Creation/Selection** | `create_project()`, `list_projects()`, `get_project()` (agent.py:72-76) | project_id baru | Record projek di `PROJECTS_DIR/{project_id}/` | — |
| **2. Project Configuration** | `project_config.json` di `PROJECTS_DIR/{project_id}/project_config.json` | {project_id, project_name} | Valid untuk `get_project()` | Project ID sudah dibuat |
| **3. Website Inspection** | `discover_website()`, `inspect_generic_uat()` (modules/website_discovery, modules/generic_uat_inspection) | Local playground http://127.0.0.1:8000/ | Discovery result (website data) | Local server running |
| **4. Discovery Result penyimpanan** | Disimpan sebagai `unified_qa_*.json` di `reports/` folder | Discovery data | `unified_qa_*.json` (inspection_type: "unified_qa") | Website inspection sukses |
| **5. Test Scenario Generation** | `generate_test_scenarios()` (core/test_scenario_generator) | Discovery result | Scenario definitions | Discovery data ada |
| **6. Scenario Review/Approval** | `acknowledge_unverified()`, `approve_document()` (core/document_manager:295-356) | document_id, reviewer, notes | Status beralih dari NEEDS_REVIEW → APPROVED | unverified_sections dikosongkan |
| **7. Test Execution** | `create_test_run()`, `execute_test_run()` (core/test_run_manager) | Scenario definitions | Test run results | Scenarios sudah di-review |
| **8. Evidence Creation** | `register_evidence()` (core/evidence_manager) | Screenshot file, metadata | Record evidence di evidence index | Screenshot file ada |
| **9. Evidence Verification** | `verify_evidence(project_id, evidence_id)` (core/evidence_manager:260-286) | evidence_id | Verifikasi SHA-256 sukses/fail | File evidence fisik ada |
| **10. QA Report Generation** | `save_inspection_report()` (core/report_manager) | Test results, evidence | QA report disimpan | Test execution dan evidence selesai |
| **11. Draft Generation** | `generate_document_draft()` (modules/documentation_generator:480-567) | project_id, document_type (UAT_Web/User_Guide_Web) | dict `{'manifest', 'version'}` status `NEEDS_REVIEW` | Reports + evidence terdaftar |
| **12. Document Review/Approval** | `acknowledge_unverified()` → `approve_document()` | document_id, reviewer notes | Status → APPROVED | unverified_sections dikosongkan |
| **13. DOCX Rendering** | `render_approved_docx()` (core/docx_renderer:92-266) | document_id dari approved doc | File `.docx` fisik di `PROJECTS_DIR/{project_id}/documentation/{document_id}/` | Status APPROVED |

### 3.2 Alur UAT_Web Khusus (dari documentation_generator.py baris 502-517)

1. `get_project(project_id)` — ambil record proyek
2. `_reports(project_id)` — ambil record laporan JSON dari folder reports/
3. `_latest_test_run(records)` — dapatkan test run result (result + name)
4. `_generic_uat_from_records(records)` — dapatkan generic UAT/ unified_qa result
5. **Validasi**: Jika keduanya None → raise `ValueError("BLOCKED: laporan Generic UAT belum tersedia.")`
6. `_make_uat_sections(project, result, evidence_records, test_run_result)` — buat sections dengan unverified references
7. Kembalikan `create_document()` dengan status `NEEDS_REVIEW`

### 3.3 Alur User_Guide_Web Khusus (dari documentation_generator.py baris 522-529)

1. `get_project(project_id)` — ambil record proyek
2. `_reports(project_id)` — ambil record laporan JSON dari folder reports/
3. `_discovery_result(records)` — dapatkan discovery result dari unified_qa
4. **Validasi**: Jika None → raise `ValueError("BLOCKED: laporan Generic UAT/observasi website belum tersedia.")`
5. `_make_web_guide_sections(project, result, evidence_records)` — buat sections
6. Kembalikan `create_document()` dengan status `NEEDS_REVIEW`

## 4. Entry Point Pengguna (Berdasarkan agent.py Menu)

### 4.1 Menu Documentation Generator (run_documentation_generator)

Pengguna melalui agent.py dapat memilih dari menu berikut:

| Opsi | Aksi | Fungsi yang Dipanggil | Status |
|------|------|----------------------|--------|
| **1** | Buat draft UAT Website (UAT_Web) | `generate_document_draft(active_project_id, "UAT_Web")` | **AUTOMATABLE** (butuh fixture) |
| **2** | Buat draft UAT CMS (UAT_CMS) | `generate_document_draft(active_project_id, "UAT_CMS")` | **AUTOMATABLE** (butuh fixture) |
| **3** | Buat draft User Guide Web | `generate_document_draft(active_project_id, "User_Guide_Web")` | **AUTOMATABLE** (butuh fixture) |
| **4** | Buat draft User Guide CMS (User_Guide_CMS) | `generate_document_draft(active_project_id, "User_Guide_CMS")` | **AUTOMATABLE** (butuh fixture) |
| **5** | Daftar dan review dokumen | `list_project_document_drafts()`, lalu: `acknowledge_unverified()`, `approve_document()`, `render_approved_docx()` | **MANUAL** (butuh approval flow) |
| **6** | Kembali | Kembali ke menu utama | — |

### 4.2 Validasi Setiap Menu

- **Opsi 1-4 (Buat draft)**: Menggunakan `generate_document_draft()`. Akan **BLOCKED** jika laporan tidak tersedia (T4 scenario). Sukses menghasilkan status `NEEDS_REVIEW`.
- **Opsi 5 (Review)**: Memerlukan dokument sudah ada (dari opsi 1-4). Terdapat sub-menu:
  - [1] Preview: `open_document_viewer()`
  - [2] Acknowledge unverified: `acknowledge_unverified()` — butuh nama reviewer dan catatan
  - [3] Approve: `approve_document()` — butuh konfirmasi "anda telah memeriksa isi dan evidence?"
  - [4] Export DOCX: `render_approved_docx()` — **hanya jika status APPROVED**
- **Opsi 6**: Kembali ke menu utama tanpa perubahan.

### 4.3 Perbedaan Fitur Menu vs Fungsi Internal

| Fitur | Menu Agent.py | Fungsi Internal | Catatan |
|-------|---------------|-----------------|---------|
| Buat draft | ✅ Via menu | `generate_document_draft()` | Same |
| Acknowledge unverified | ✅ Via menu opsi 5[2] | `acknowledge_unverified()` | Same |
| Approve dokument | ✅ Via menu opsi 5[3] | `approve_document()` | Same |
| Export DOCX | ✅ Via menu opsi 5[4] | `render_approved_docx()` | Hanya APPROVED |
| Lihat dokumen | ✅ Via menu opsi 5[1] | `open_document_viewer()` | Baca-only |
| Manual browser session | ✅ Via `run_test_run_menu()` | `execute_test_case()`, `open_manual_browser_session()` | Butuh browser |

## 5. Strategi Temporary DataRoot

### 5.1 Cara Resmi Menjalankan Workflow dengan Temporary DataRoot

**Pattern yang dibutuhkan** (dari P9.3 audit dan `tools/run_tests_isolated.py`):

1. **Set environment variable SEBELUM import module core**:
   ```bash
   set AI_QA_DATA_DIR=C:\Users\ASUS\TempTest_Regression3
   ```
   atau di Python:
   ```python
   os.environ["AI_QA_DATA_DIR"] = r"C:\Users\ASUS\TempTest_Regression3"
   ```

2. **Lalu import module core**:
   ```python
   import core.*
   # atau dari Python: import modules, core
   ```

3. **Jalankan setUpClass di test base** (jika menggunakan unittest):
   ```python
   setUpClass mengatur os.environ["AI_QA_DATA_DIR"] = cls._temp_dir
   # setelah module core ter-import
   ```

4. **Setiap test method** akan memiliki fixture temporary di:
   ```
   _temp_dir/projects/{project_id}/
     project_config.json
     reports/
     evidence/
   ```

### 5.2 Cara Modul Membaca DataRoot

- `core/data_paths.py` memanggil `get_data_root()` di module level
- `core.project_manager.py` memakai `PROJECTS_DIR` dari `core.data_paths`
- **Kunci**: Environment harus dikonfigurasi **sebelum** import core module (`core/data_paths.py` memanggil `get_data_root()` di module level)
- Jika lupa mengatur env sebelum import, test akan gagal di baris pertama dengan `RuntimeError: AI_QA_DATA_DIR belum dikonfigurasi`

### 5.3 Penyimpanan Struktur per Project di Temporary DataRoot

```
PROJECTS_DIR/
  {project_id_from_setUp}/
    project_config.json        ← Wajib untuk get_project()
    reports/
      test_run_...json         ← T1: test run report (inspection_type: test_run)
      unified_qa_...json       ← T2: unified_qa report (inspection_type: unified_qa)
      ← Kosong                 ← T4: hanya folder, untuk memicu BLOCKED
    evidence/
      test_screenshot.png      ← Wajib untuk register_evidence()
```

### 5.3 Cleanup

- `tearDownClass` menggunakan `shutil.rmtree(_temp_dir, ignore_errors=True)`
- Runner `tools/run_tests_isolated.py` bertanggung jawab menghapus temporary DataRoot di `finally` block
- DataRoot pengguna `C:\Users\ASUS\AI_QA_Assistant_Data` tidak disentuh

## 6. Skenario E2E dan Kriteria PASS/FAIL (Tandai, Jangan Dijalankan)

### 6.1 Skenario E2E Minimum (Dideskripsi, Bukan Dijalankan)

| No | Skenario | Tahap | Kriteria PASS | Kriteria FAIL/BLOCKED |
|---|----------|-------|---------------|----------------------|
| **S1** | **Happy Path UAT_Web** | Project creation → Website inspection → Discovery → Draft → Acknowledge → Approve → DOCX | Semua tahap sukses | — |
| **S2** | **Happy Path User_Guide_Web** | Project creation → Discovery → Draft → Acknowledge → Approve → DOCX | Semua tahap sukses | — |
| **S3** | **Data Sources Tersedia (T4)** | Project tanpa laporan di folder reports | `generate_document_draft()` melempar ValueError dengan "BLOCKED" | — |
| **S4** | **Evidence Integrity** | Register evidence → Verify SHA-256 | `_verified_image()` return path valid | ValueError dilempar |
| **S5** | **Approval Gate** | Draft status NEEDS_REVIEW → Acknowledge → Approve → DOCX | `render_approved_docx()` sukses | ValueError: "DOCX final hanya dapat dibuat dari versi APPROVED" |
| **S6** | **Evidence Tidak Valid** | Evidence file 0 bytes / hash tidak cocok | Dolempar ValueError, DOCX tidak dibuat | — |

### 6.2 Kriteria PASS per Skenario

- **S1 (UAT_Web Happy Path)**: ✅ PASS jika `generate_document_draft("project_id", "UAT_Web")` return draft dengan `manifest.version.status == "NEEDS_REVIEW"` dan `manifest.version.content` memiliki sections dengan title dan blocks
- **S2 (User_Guide_Web Happy Path)**: ✅ PASS jika `generate_document_draft("project_id", "User_Guide_Web")` return draft dengan `manifest.version.status == "NEEDS_REVIEW"` dan content title "Panduan Penggunaan Website"
- **S3 (Data Sources Tersedia/T4)**: ✅ PASS jika `ValueError` dilempar dengan pesan berisi "BLOCKED" ketika folder reports kosong (tidak ada file JSON)
- **S4 (Evidence Integrity)**: ✅ PASS jika `_verified_image()` return path yang valid ketika evidence file ada dan SHA-256 cocok; **FAIL** jika file 0 bytes atau hash tidak cocok
- **S5 (Approval Gate)**: ✅ PASS jika `acknowledge_unverified()` → `approve_document()` → `render_approved_docx()` berurutan tanpa error; **FAIL** jika status masih NEEDS_REVIEW
- **S6 (Evidence Tidak Valid)**: ✅ PASS jika ValueError dilempar dengan "BLOCKED" atau pesan error yang menyangkut validasi; **FAIL** jika DOCX dibuat meskipun evidence invalid

### 6.3 Kriteria BLOCKED / NOT APPLICABLE

- **Website inspection**: ❌ BLOCKED — butuh local playground http://127.0.0.1:8000/ yang aktif, bukan diuji dalam preflight
- **Browser automation**: ❌ BLOCKED — butuh selenium/manual browser session, bukan bagian preflight inspeksi kode
- **CMS document types**: ⚠️ NOT APPLICABLE — fokus pada Web types (UAT_Web, User_Guide_Web) untuk M3.1
- **Real website data**: ❌ NOT APPLICABLE — fixture sintetis digunakan, bukan hasil observasi website nyata

## 7. Blocker dan Limitation (Dari Inspeksi Kode)

### 7.1 Risiko yang Ditemukan

| No | Blocker | Dampak | Mitigasi |
|---|---------|--------|----------|
| **1** | Website inspection butuh local server http://127.0.0.1:8000/ | TIDAK DAPAT DIVALIDASI dalam M3.1 | Fixture sintetis digunakan untuk draft generation |
| **2** | Discovery result butuh hasil dari Unified QA workflow | TIDAK DAPAT DIVALIDASI tanpa Unifed QA report | Content model butuh `report_name` dari `_discovery_result()` |
| **3** | Evidence file harus valid (bukan 0 bytes) dan memiliki SHA-256 | Jika file 0 bytes, `_verified_image()` raise ValueError | Evidence fixture M2 tercatat sebagai file 0 bytes |
| **4** | DOCX hanya untuk versi APPROVED | Status NEEDS_REVIEW menolak `render_approved_docx()` | Harus lewat `acknowledge_unverified()` → `approve_document()` |
| **5** | Content model butuh `kind: "image"` blocks untuk screenshot inclusion | Tanpa blocks ini, gambar tidak masuk ke DOCX | Butuh verifikasi content model struktur |
| **6** | `AI_QA_DATA_DIR` harus disetel SEBELUM import module | Jika lupa, `RuntimeError: AI_QA_DATA_DIR belum dikonfigurasi` | Pattern: set env → import → setUpClass |
| **7** | Approval butuh unverified_sections dikosongkan terlebih dahulu | `approve_document()` raise ValueError jika masih ada unverified_sections | Harus `acknowledge_unverified()` dulu |

### 7.2 Keterbatasan Arsitektur

- **Draft → DOCX bukan otomatis**: Butuh 3 langkah berurutan + approval gate
- **Evidence inclusion ke DOCX**: Butuh `kind: "image"` blocks di content model, bukan otomatis dari evidence terdaftar
- **Approval gate menyembunyikan DOCX rendering**: Hanya status APPROVED yang boleh render, bukan draft NEEDS_REVIEW
- **Setiap document_type punya kontrak laporan yang berbeda**: UAT_Web butuh test_run + generic_uta, User_Guide_Web butuh discovery dari unified_qa

## 8. Rekomendasi Urutan Eksekusi M3

Jika dilanjutkan ke fase eksekusi setelah M3.1 selesai (batasan READ-ONLY hanya untuk dokumentasi), rekomendasi urutan:

1. **Persiapan Environment**: Set `AI_QA_DATA_DIR` ke temporary directory SEBELUM import module apa pun
2. **Proyek dan Konfigurasi**: Buat project_id, project_config.json di temporary DataRoot
3. **Website Inspection (jika tersedia)**: Jalankan discovery ke local playground atau gunakan fixture sintetis
4. **Test Scenario Generation**: Generate scenarios dari discovery result
5. **Scenario Review**: Jalankan `acknowledge_unverified()` untuk setiap dokument
6. **Approval**: Jalankan `approve_document()` setelah semua unverified diacknowledgment
7. **DOCX Rendering**: Jalankan `render_approved_docx()` untuk setiap dokument yang sudah di-approve
8. **Evidence Verification**: Jalankan `verify_evidence()` untuk setiap evidence record
9. **QA Report Generation**: Simpan laporan QA dari test execution results
10. **Cleanup**: `shutil.rmtree()` temporary DataRoot, pastikan DataRoot users tidak disentuh

### 8.1 Urutan Validasi untuk M3.1 (HANYA INSPEKSI, TIDAK EKSEKUSI)

1. Validasi kodenya: `AI_QA_DATA_DIR` sudah dikonfigurasi sebelum import
2. Validasi kodenya: `generate_document_draft()` kontrak (UAT_Web vs User_Guide_Web)
3. Validasi kodenya: `acknowledge_unverified()` → `approve_document()` alur
4. Validasi kodenya: `render_approved_docx()` hanya APPROVED
5. Validasi kodenya: `_verified_image()` validasi evidence
6. Validasi kodenya: Struktur content model dan `kind: "image"` blocks
7. **TIDAK**: Jalankan test suite, renderer, scanner, atau browser automation
8. **TIDAK**: Mengubah code produce, manifest, atau file DOCX

## 9. File yang Tidak Diubah

Berikut file yang **Wajib TIDAK DIUBAH** selama sesi M3.1:

- `modules/documentation_generator.py` — Hanya dibaca, tidak dimodifikasi
- `core/document_manager.py` — Hanya dibaca, tidak dimodifikasi
- `core/docx_renderer.py` — Hanya dibaca, tidak dimodifikasi
- `core/evidence_manager.py` — Hanya dibaca, tidak dimodifikasi
- `core/project_manager.py` — Hanya dibaca, tidak dimodifikasi
- `core/data_paths.py` — Hanya dibaca, tidak dimodifikasi
- `tools/run_tests_isolated.py` — Hanya dibaca, tidak dimodifikasi
- `core/document_content_model.py` — Hanya dibaca, tidak dimodifikasi
- `C:\Users\ASUS\AI_QA_Assistant_Data` — DataRoot users TIDAK DISENTUH
- `tests/test_document_generator.py` — Sudah dimodifikasi pada P9.3, dibaca saja di M3.1
- Semua file backup sebelumnya di `backups/`

## 10. Status dan Keputusan

### 10.1 Workflow Aktual Dapat Dipetakan

✅ **YA** — Workflow aktual dari project creation hingga DOCX rendering terpetakan lengkap melalui inspeksi kode. Setiap tahap memiliki fungsi, input, output, dan prasyarat yang terdefinisi.

### 10.2 Strategi Isolation Dapat Dijelaskan

✅ **YA** — Strategi temporary DataRoot jelas: set `AI_QA_DATA_DIR` SEBELUM import core module, `setUpClass` membangun fixture di `_temp_dir/projects/{project_id}/`, `tearDownClass`Membersihkan directory temporary.

### 10.3 Skenario E2E Memiliki Kriteria PASS/FAIL

✅ **YA** — Setiap skenario E2E memiliki kriteria PASS/FAIL yang dapat dibuktikan melalui eksekusi nyatanya (setelah M3.1), bukan hanya teori.

### 10.4 Keputusan

- **Workflow aktual berhasil dipetapkan**: Dari project creation hingga DOCX rendering, setiap tahap memiliki fungsi, input, output, dan prasyarat yang terdefinisi di kode sumber.
- **Strategi isolasi DataRoot terverifikasi**: Pattern `set env → import → setUpClass → test → tearDownClass → cleanup` bekerja dengan benar berdasarkan hasil P9.3.
- **Skenario E2E memiliki kriteria PASS/FAIL**: 6 skenario utama didefinisikan dengan kriteria klarifikasi (T1-T6).
- **Blocker teridentifikasi**: 7 bloker utama ditemukan (server lokal, discovery result, evidence validity, approval gate, content model structure, environment ordering, document type contracts).
- **Batasan READ-ONLY dipatuhi**: Hanya membaca laporan dan kode, tidak mengubah file apa pun.

**STATUS M3.1: SELESAI** — Workflow aktual dapat dipetapkan, strategi isolasi dapat dijelaskan berdasarkan kode, dan skenario E2E memiliki kriteria PASS/FAIL yang dapat dibuktikan melalui eksekusi selanjutnya. Laporan M3.1 selesai dan disiapkan untuk review.

## 11. File yang Dibuat

- `docs/AI_QA_Assistant_CHECKPOINT_2026-12-03_M3_1_WORKFLOW_PREFLIGHT.md` — Laporan lengkap M3.1

### 11.1 Hash File

- `tests/test_document_generator.py`: `0377bdb4ad860f692e7f8614becb8166041ed1448eb87433c08c58651736d2f8` (sebelum diedit) / `3c82e809409032bb229cb98a4285694551a14ac9cf996f345f3656ce44846cd0` (setelah encoding fix P9.3)
- `docs/AI_QA_Assistant_CHECKPOINT_2026-12-03_M3_1_WORKFLOW_PREFLIGHT.md`: akan diverifikasi saat dibaca

---
**M3.1 Selesai** — Workflow preflight inspeksi selesai. Semua alur pengguna, entry point, strategi isolasi, dan skenario E2E telah diverifikasi melalui baca-only inspeksi kode dan laporan checkpoint sebelumnya (P9.3, P9.4.1, M2, M2.1, M2.2). Batasan READ-ONLY 100% dipatuhi.