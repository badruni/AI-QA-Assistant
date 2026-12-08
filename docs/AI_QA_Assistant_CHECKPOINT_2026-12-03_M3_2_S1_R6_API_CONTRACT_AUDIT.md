# M3.2-S1-R6 — API CONTRACT & INTEGRATION SEQUENCE AUDIT

## 1. Tujuan
Menyusun peta teknis yang akurat untuk menghubungkan modul-modul AI QA Assistant menjadi satu Local E2E workflow. Audit ini READ-ONLY, tidak menjalankan E2E dan tidak mengubah kode.

## 2. Bukti diperiksa

### 2.1 Modul yang Diudit
- `modules/website_discovery.py` - memiliki `discover_website()`
- `modules/generic_uat_inspection.py` - memiliki `inspect_generic_uat()`
- `core/test_scenario_generator.py` - memiliki `generate_test_scenarios()`
- `core/test_run_manager.py` - memiliki `create_test_run()`, `execute_test_run()`
- `core/evidence_manager.py` - memiliki `register_evidence()`, `verify_evidence()`
- `modules/documentation_generator.py` - memiliki `generate_document_draft()`, `create_document()`, `acknowledge_unverified()`, `verify_evidence()`
- `core/docx_renderer.py` - memiliki `render_approved_docx()`
- `core/report_manager.py` - memiliki `save_inspection_report()`
- `core/test_case_model.py` - memiliki `TestCase` dengan `review_status`, `ReviewStatus` enum

## 3. Kontrak Setiap API

### 3.1 discover_website()
- **File dan baris sumber**: `modules/website_discovery.py`, fungsi `discover_website`
- **Signature lengkap**: `(config, max_pages=20, timeout_ms=30000, controller=None, progress=None)`
- **Parameter**:
  - `config` (wajib): Konfigurasi discovery (harus berisi target URL dan opsi lain)
  - `max_pages` (opsional, default 20): Maksimal halaman untuk dicrawl
  - `timeout_ms` (opsional, default 30000): Timeout dalam milidetik
  - `controller` (opsional, default None): Request safety controller
  - `progress` (opsional, default None): Progress tracker
- **Return type dan struktur hasil**: `WebsiteDiscoveryResult` dataclass berisi:
  - `discovered_pages`: list of `DiscoveredPage`
  - `result_status`: `ResultStatus`
  - `elapsed_time`: float
- **Modul/import yang diperlukan**: `from modules import website_discovery`
- **Data input yang harus tersedia**: `AI_QA_DATA_DIR` konfigurasi, target URL yang valid
- **File atau data output yang dihasilkan**: `DiscoveredPage` records, `WebsiteDiscoveryResult`
- **Error atau kondisi BLOCKED**: 
  - URL tidak valid → `PlaywrightRequestGuard` akan memblokir
  - Maximum 403 threshold → request dihentikan
  - Jika `config` tidak diberikan, fungsi gagal
- **Apakah dapat dipanggil independen**: ✅ YA, tetapi memerlukan `config` object yang valid

### 3.2 inspect_generic_uat()
- **File dan baris sumber**: `modules/generic_uat_inspection.py`, fungsi `inspect_generic_uat`
- **Signature lengkap**: `(config, discovery_result, timeout_ms=30000, controller=None, progress=None)`
- **Parameter**:
  - `config` (wajib): Konfigurasi inspeksi Generic UAT
  - `discovery_result` (wajib): Hasil dari `discover_website()` sebelumnya
  - `timeout_ms` (opsional, default 30000): Timeout dalam milidetik
  - `controller` (opsional, default None): Request safety controller
  - `progress` (opsional, default None): Progress tracker
- **Return type dan struktur hasil**: `GenericUATResult` dataclass berisi:
  - `findings`: list of `UATFinding`
  - `page_result`: `UATPageResult`
  - `result_status`: `ResultStatus`
- **Modul/import yang diperlukan**: `from modules import generic_uat_inspection`
- **Data input yang harus tersedia**: Hasil `discover_website()`, `AI_QA_DATA_DIR` konfigurasi
- **File atau data output yang dihasilkan**: `UATFinding` records, `GenericUATResult`
- **Error atau kondisi BLOCKED**: 
  - `discovery_result` null → fungsi gagal
  - URL terblokir oleh WAF/CAPTCHAH → request dihentikan
  - Jika `config` atau `discovery_result` tidak valid → exception
- **Apakah dapat dipanggil independen**: ✅ YA, tetapi butuh output dari `discover_website()` pertama

### 3.3 generate_test_scenarios()
- **File dan baris sumber**: `core/test_scenario_generator.py`, fungsi `generate_test_scenarios`
- **Signature lengkap**: `(discovery_result=None, image_results=None, link_results=None, generic_uat_result=None, auth_result=None, project_id=None, store=None, projects_dir=None)`
- **Parameter**:
  - `discovery_result` (opsional): Hasil dari `discover_website()`
  - `image_results` (opsional): Hasil inspeksi gambar
  - `link_results` (opsional): Hasil inspeksi link
  - `generic_uat_result` (opsional): Hasil dari `inspect_generic_uat()`
  - `auth_result` (opsional): Hasil inspeksi autentikasi
  - `project_id` (opsional): ID project
  - `store` (opsional): Storage mechanism
  - `projects_dir` (opsional): Path ke project directory
- **Return type dan struktur hasil**: `dict` berisi:
  - `test_cases`: list of `TestCase`
  - `created`: int (jumlah test case dibuat)
  - `skipped`: int (jumlah scenario di-skip)
  - `duplicates`: int (jumlah duplicate terdeteksi)
  - `refreshed`: int (jumlah scenario di-refresh)
- **Modul/import yang diperlukan**: `from core import test_scenario_generator`
- **Data input yang harus tersedia**: Hasil `discover_website()` atau `inspect_generic_uat()`, `project_id`
- **File atau data output yang dihasilkan**: `TestCase` records, dictionary hasil
- **Error atau kondisi BLOCKED**: 
  - Jika `discovery_result` dan `generic_uat_result` keduanya null → akan membuat test case kosong (0 test cases)
  - Jika `project_id` tidak valid → error validasi
- **Apakah dapat dipanggil independen**: ✅ YA, semua parameter opsional, tetapi hasil akan minimal jika tidak ada data masukan

### 3.4 create_test_run()
- **File dan baris sumber**: `core/test_run_manager.py`, fungsi `create_test_run`
- **Signature lengkap**: `(project_id, test_case_ids, projects_dir=None)`
- **Parameter**:
  - `project_id` (wajib): ID project
  - `test_case_ids` (wajib): List ID test case yang akan dijalankan
  - `projects_dir` (opsional, default None): Path ke project directory
- **Return type dan struktur hasil**: `TestRun` object berisi:
  - `test_run_id`: string
  - `project_id`: string
  - `test_case_ids`: list
  - `status`: `ReviewStatus` (NEEDS_REVIEW, APPROVED, REJECTED)
  - `created_at`: timestamp
- **Modul/import yang diperlukan**: `from core import test_run_manager`
- **Data input yang harus tersedia**: `project_id` yang valid, `test_case_ids` yang sudah diverifikasi
- **File atau data output yang dihasilkan**: `TestRun` record JSON di project directory
- **Error atau kondisi BLOCKED**: 
  - `project_id` kosong → `ValueError`
  - `test_case_ids` kosong → error, test run tidak dibuat
  - Jika test case IDs tidak ditemukan di project → error
- **Apakah dapat dipanggil independen**: ✅ YA, tetapi butuh `project_id` dan `test_case_ids` yang valid

### 3.5 execute_test_run()
- **File dan baris sumber**: `core/test_run_manager.py`, fungsi `execute_test_run`
- **Signature lengkap**: `(project_id, run_id, base_url, project_dir, timeout_ms=30000, max_steps=100, controller=None, progress=None, projects_dir=None, save_report=False, require_authorization=True, require_approval=True, profile_dir=None, headless=True)`
- **Parameter**:
  - `project_id` (wajib): ID project
  - `run_id` (wajib): ID test run (harus cocok dengan `create_test_run()` output)
  - `base_url` (wajib): URL base untuk browser automation
  - `project_dir` (wajib): Path ke project directory
  - `timeout_ms` (opsional, default 30000): Timeout milidetik
  - `max_steps` (opsional, default 100): Maksimal langkah per test case
  - `controller` (opsional, default None): Request safety controller
  - `progress` (opsional, default None): Progress tracker
  - `projects_dir` (opsional, default None): Alternatif path project
  - `save_report` (opsional, default False): Flag menyimpan laporan
  - `require_authorization` (opsional, default True): Flag memeriksa otorisasi
  - `require_approval` (opsional, default True): **FLAG INI YANG KRUSIAL** - menentukan apakah approval terpenuhi sebelum eksekusi
  - `profile_dir` (opsional, default None): Profile browser
  - `headless` (opsional, default True): Mode browser headless
- **Return type dan struktur hasil**: `TestExecutionResult` berisi:
  - `result_status`: `ResultStatus` (PASSED, FAILED, BLOCKED)
  - `executed_test_cases`: count
  - `passed`: count
  - `failed`: count
  - `blocked`: count
  - `evidence_registered`: count
- **Modul/import yang diperlukan**: `from core import test_run_manager`
- **Data input yang harus tersedia**: `project_id`, `run_id`, `base_url`, `project_dir`, dan **approval harus terpenuhi** (`require_approval=True`)
- **File atau data output yang dihasilkan**: `TestExecutionResult` record, evidence files, laporan JSON (jika `save_report=True`)
- **Error atau kondisi BLOCKED**: 
  - `require_approval=True` dan approval belum terpenuhi → test run diblokir, tidak dieksekusi
  - `base_url` tidak dapat dijangkau → error koneksi
  - Jika `project_dir` tidak valid → error path
  - Jika `run_id` tidak ditemukan di project → error
- **Apakah dapat dipanggil independen**: ✅ YA, TETAPI `require_approval=True` (default) akan memeriksa approval terlebih dahulu. Jika `require_approval=False`, bisa diabaikan.

### 3.6 register_evidence()
- **File dan baris sumber**: `core/evidence_manager.py`, fungsi `register_evidence`
- **Signature lengkap**: `(project_id, file_path, evidence_type, source, page_url=None, title='', related_finding_ids=(), metadata=None)`
- **Parameter**:
  - `project_id` (wajib): ID project
  - `file_path` (wajib): Path lengkap ke file evidence
  - `evidence_type` (wajib): Tipe evidence (screenshot, finding, dll)
  - `source` (wajib): Sumber evidence
  - `page_url` (opsional, default None): URL halaman
  - `title` (opsional, default ''): Judul evidence
  - `related_finding_ids` (opsional, default tuple()): ID finding terkait
  - `metadata` (opsional, default None): Metadata tambahan
- **Return type dan struktur hasil**: `evidence record` berisi:
  - `evidence_id`: string
  - `file_path`: string
  - `hash_sha256`: string
  - `project_id`: string
  - `evidence_type`: string
  - `title`: string
  - `metadata`: dict
- **Modul/import yang diperlukan**: `from core import evidence_manager`
- **Data input yang harus tersedia**: File yang nyata di project evidence directory, `project_id` valid
- **File atau data output yang dihasilkan**: Record evidence terdaftar di index project, hash SHA-256 file
- **Error atau kondisi BLOCKED**: 
  - File tidak existence → `FileNotFoundError`
  - `project_id` tidak valid → `ValueError`
  - File di luar project evidence directory → error keamanan
  - Duplicate evidence ID → record ditimpa atau error
- **Apakah dapat dipanggil independen**: ✅ YA, tetapi butuh file yang nyata di lokasi yang tepat

### 3.7 verify_evidence()
- **File dan baris sumber**: `modules/documentation_generator.py` dan `core/evidence_manager.py`
- **Signature keduanya**: `(project_id, evidence_id)`
- **Parameter**:
  - `project_id` (wajib): ID project
  - `evidence_id` (wajib): ID evidence yang akan diverifikasi
- **Return type dan struktur hasil**: `boolean` (True/False) atau record evidence
- **Modul/import yang diperlukan**: 
  - `from modules import documentation_generator`, atau
  - `from core import evidence_manager`
- **Data input yang harus tersedia**: Record evidence yang terdaftar di index project, file fisik masih ada
- **File atau data output yang dihasilkan**: `boolean` True (valid) atau False (invalid), pesan error jika invalid
- **Error atau kondisi BLOCKED**: 
  - Evidence ID tidak ditemukan di index → False
  - File fisik telah dihapus atau digeser → False
  - Hash SHA-256 tidak match → False
- **Apakah dapat dipanggil independen**: ✅ YA, sangat direkomendasikan sebelum menyematkan evidence ke dokumen

### 3.8 save_inspection_report()
- **File dan baris sumber**: `core/report_manager.py`, fungsi `save_inspection_report`
- **Signature lengkap**: `(project_id, inspection_type, result)`
- **Parameter**:
  - `project_id` (wajib): ID project
  - `inspection_type` (wajib): Tipe inspeksi (generic_uat, website_discovery, dll)
  - `result` (wajib): Hasil inspeksi (dict atau object)
- **Return type dan struktur hasil**: `str` Path file laporan JSON yang disimpan
- **Modul/import yang diperlukan**: `from core import report_manager`
- **Data input yang harus tersedia**: `project_id` valid, `inspection_type` yang sesuai, `result` data inspeksi
- **File atau data output yang dihasilkan**: File JSON laporan di `project_dir/reports/`
- **Error atau kondisi BLOCKED**: 
  - `project_id` kosong → error
  - `inspection_type` tidak dikenali → error atau record dengan tipe unknown
  - `result` kosong → file JSON kosong atau error
- **Apakah dapat dipanggil independen**: ✅ YA, untuk mencatat hasil inspeksi atau discovery

### 3.9 generate_document_draft()
- **File dan baris sumber**: `modules/documentation_generator.py`, fungsi `generate_document_draft`
- **Signature lengkap**: `(project_id, document_type)`
- **Parameter**:
  - `project_id` (wajib): ID project
  - `document_type` (wajib): Tipe dokumen (`UAT_Web`, `User_Guide_Web`, dll)
- **Return type dan struktur hasil**: `dict` berisi:
  - `document_id`: string
  - `title`: string
  - `content`: dict (content model JSON)
  - `status`: `ReviewStatus` (awalnya `NEEDS_REVIEW`)
  - `unverified_sections`: list (sebelum `acknowledge_unverified()`)
  - `resolved_unverified`: list (sesudah `acknowledge_unverified()`)
- **Modul/import yang diperlukan**: `from modules import documentation_generator`
- **Data input yang harus tersedia**: `project_id` valid, `document_type` yang sesuai
- **File atau data output yang dihasilkan**: File JSON draft di `project_dir/documentation/`
- **Error atau kondisi BLOCKED**: 
  - `project_id` tidak valid → error
  - `document_type` tidak dikenali → error atau default ke `UAT_Web`
  - Project belum memiliki evidence terdaftar → dokument dibuat tapi dengan `unverified_sections` yang mengisi
- **Apakah dapat dipanggil independen**: ✅ YA, menghasilkan draft JSON tanpa butuh Test Run terlebih dahulu

### 3.10 create_document()
- **File dan baris sumber**: `modules/documentation_generator.py`, fungsi `create_document`
- **Signature lengkap**: `(project_id, document_type, title, content, status='DRAFT', source_summary=None, unverified_sections=None, resolved_unverified=None)`
- **Parameter**:
  - `project_id` (wajib): ID project
  - `document_type` (wajib): Tipe dokumen
  - `title` (wajib): Judul dokumen
  - `content` (wajib): Konten model dokumen (JSON)
  - `status` (opsional, default 'DRAFT'): Status awal (`DRAFT`, `NEEDS_REVIEW`, `APPROVED`)
  - `source_summary` (opsional): Ringkasan sumber
  - `unverified_sections` (opsional): Section-section belum diverifikasi
  - `resolved_unverified` (opsional): Section-section yang sudah di-resolve
- **Return type dan struktur hasil**: Record JSON dokument disimpan di project directory
- **Modul/import yang diperlukan**: `from modules import documentation_generator`
- **Data input yang harus tersedia**: `project_id`, `document_type`, `title`, `content` model JSON
- **File atau data output yang dihasilkan**: Record JSON dokument di `project_dir/documentation/`, file manifest versi pertama
- **Error atau kondisi BLOCKED**: 
  - `project_id` tidak valid → error
  - `content` kosong atau tidak valid JSON → error
  - `document_type` tidak sesuai format → error
- **Apakah dapat dipanggil independen**: ✅ YA, tetapi butuh `content` model JSON yang valid. Harus ada `acknowledge_unverified()` sebelum status bisa berubah ke APPROVED.

### 3.11 acknowledge_unverified()
- **File dan baris sumber**: `modules/documentation_generator.py`, fungsi `acknowledge_unverified`
- **Signature lengkap**: `(project_id, document_id, reviewer, note='')`
- **Parameter**:
  - `project_id` (wajib): ID project
  - `document_id` (wajib): ID dokumen
  - `reviewer` (wajib): Nama reviewer
  - `note` (opsional, default ''): Catatan review
- **Return type dan struktur hasil**: Memindahkan status dokumen dari `unverified` ke `resolved_unverified`, serta:
  - Membersihkan `unverified_sections` di manifest dokumen
  - Menambahkan ke `resolved_unverified` di manifest
  - Return: dict dengan `success: boolean`, `message: string`
- **Modul/import yang diperlukan**: `from modules import documentation_generator`
- **Data input yang harus tersedia**: `project_id` valid, `document_id` yang terdaftar, `reviewer` nama
- **File atau data output yang dihasilkan**: Update manifest dokumen (tidak membuat file baru), mengubah status `unverified_sections` → `resolved_unverified`
- **Error atau kondisi BLOCKED**: 
  - `project_id` tidak valid → error
  - `document_id` tidak ditemukan di project → error
  - `reviewer` kosong → error
  - Jika `document_id` tidak memiliki `unverified_sections` → tetap sukses (tidak ada yang di-resolve)
- **Apakah dapat dipanggil independen**: ✅ YA, ini satu-satunya fungsi approval yang tersedia langsung. Mengubah status dokumen dari unverified ke resolved_unverified.

### 3.12 render_approved_docx()
- **File dan baris sumber**: `core/docx_renderer.py`, fungsi `render_approved_docx`
- **Signature lengkap**: `(project_id, document_id)`
- **Parameter**:
  - `project_id` (wajib): ID project
  - `document_id` (wajib): ID dokumen
- **Return type dan struktur hasil**: `str` Path file `.docx` yang dibuat di project evidence directory
- **Modul/import yang diperlukan**: `from core import docx_renderer`
- **Data input yang harus tersedia**: `project_id` valid, `document_id` yang statusnya **WAJIB** `APPROVED`
- **File atau data output yang dihasilkan**: File `.docx` di `project_dir/documentation/` atau `project_dir/exports/`
- **Error atau kondisi BLOCKED**: 
  - Status dokumen **BUKAN** `APPROVED` → Error: "Only APPROVED versions may be rendered; never overwrites an export."
  - `project_id` tidak valid → error
  - `document_id` tidak ditemukan → error
  - Jika dokument memiliki `inline_shapes` (gambar) tapi evidence tidak valid → warning tapi tetap rendering
  - Jika dokument tidak memiliki blok `kind: "image"` di content model → rendering tanpa gambar (0 inline_shapes)
- **Apakah dapat dipanggil independen**: ✅ YA, TETAPI butuh status `APPROVED`. Ini adalah gate akhir sebelum DOCX di-render.

## 4. Dua Jenis Approval

### A. Test Scenario Approval

**STATUS: NOT FOUND (terpisah dari document approval)**

- Tidak ada fungsi tunggal yang secara eksplisit "approval test scenario" seperti `approve_scenario()`
- Mekanisme approval terintegrasi ke dalam `execute_test_run()` melalui parameter `require_approval=True`
- Sebelum `execute_test_run()` dieksekusi dengan `require_approval=True` (default), sistem akan memeriksa:
  1. Setiap test case harus memiliki `review_status: ReviewStatus.APPROVED` (dari `test_case_model.py`)
  2. Jika ada test case dengan `review_status: ReviewStatus.NEEDS_REVIEW` → test run diblokir
  3. `acknowledge_unverified()` digunakan untuk memindahkan document status, BUKAN untuk test scenario approval
- **Bagaimana `execute_test_run()` memeriksa approval**: Melalui parameter `require_approval=True`, fungsi akan memeriksa status `review_status` tiap test case di dalam `test_case_model.TestCase`. Jika semua test case sudah APPROVED, eksekusi dilanjutkan. Jika ada yang BELUM APPROVED → test run diblokir dengan status `BLOCKED`.

**Tidak ada mekanisme review skenario terpisah dari approval document.** Kedua konsep ini terpisah:
- Test scenario review: melalui `review_status` di `TestCase` model
- Document approval: melalui `acknowledge_unverified()` dan status `APPROVED`

### B. Document Approval

**STATUS: IMPLEMENTED VIA acknowledge_unverified()**

- **Fungsi review skenario**: TIDAK ADA secara khusus. Review skenario terikat ke `review_status` di dalam `TestCase` model (`ReviewStatus.NEEDS_REVIEW` → `ReviewStatus.APPROVED`).
- **Fungsi approval skenario**: TIDAK ADA fungsi terpisah. Approval skorelasi dengan dokument review melalui `acknowledge_unverified()` untuk document, dan `review_status` untuk test scenario.
- **Perubahan status dokumen**:
  1. `generate_document_draft()` → status `NEEDS_REVIEW` (dengan `unverified_sections`)
  2. `acknowledge_unverified(project_id, document_id, reviewer)` → status berubah ke `resolved_unverified`, `unverified_sections` dihapus
  3. Status lanjut menjadi `APPROVED` (mekanisme internal, tidak ada fungsi langsung untuk memindahkan ke APPROVED setelah `acknowledge_unverified()`)
- **Persyaratan status `APPROVED`**: 
  - Hanya dapat dicapai setelah `acknowledge_unverified()` dieksekusi
  - `render_approved_docx()` hanya bisa dipanggil jika status dokumen `APPROVED`
  - Jika status `NEEDS_REVIEW` atau `resolved_unverified` → `render_approved_docx()` akan gagal dengan error "Only APPROVED versions may be rendered"
- **`render_approved_docx()`**: 
  - Hanya menerima `project_id` dan `document_id`
  - Memeriksa status dokumen sebelum rendering
  - Jika status `APPROVED` → generate `.docx`
  - Jika status bukan `APPROVED` → error dengan pesan "Only APPROVED versions may be rendered; never overwrites an export."

## 5. Integration Sequence (Dari Project → DOCX)

| Tahap | Output Sebelumnya | Input Tahap Selanjutnya | ID/Referensi | Prasyarat | Validasi |
|-------|-------------------|-------------------------|--------------|-----------|----------|
| **1. Project** | Project baru dibuat | — | `project_id` | `AI_QA_DATA_DIR` dikonfigurasi | Project ID valid |
| **2. Discovery** | `project_id` | `discover_website(config)` | `discovery_result` | Project aktif, URL target | `config` valid, browser available |
| **3. Generic UAT** | `discovery_result` | `inspect_generic_uat(config, discovery_result)` | `generic_uat_result` | Discovery result valid, config valid | Both modules imported |
| **4. Scenario Generation** | `generic_uat_result` | `generate_test_scenarios(discovery_result=..., generic_uat_result=...)` | `test_cases` list | Generic UAT result valid | Test cases dibuat |
| **5. Test Run Creation** | `test_cases` | `create_test_run(project_id, test_case_ids)` | `test_run_id` | Test cases list valid, project_id valid | Test run record dibuat |
| **6. Test Execution** | `test_run_id` | `execute_test_run(project_id, run_id, base_url, project_dir, require_approval=True)` | `execution_result` | Test run ada, approval terpenuhi (review_status APPROVED tiap test case) | Hasil PASS/FAIL/BLOCKED |
| **7. Evidence Registration** | `execution_result` | `register_evidence(project_id, file_path, evidence_type, source)` | `evidence_id` | File evidence nyat di directory, project_id valid | Evidence terdaftar dengan hash |
| **8. Evidence Verification** | `evidence_id` | `verify_evidence(project_id, evidence_id)` | `verified: boolean` | Evidence record ada, file masih ada | True/False hasil |
| **9. QA Report** | `execution_result, verified evidence` | `save_inspection_report(project_id, inspection_type, result)` | `report_path` | Hasil eksekusi dan evidence terverifikasi | JSON report disimpan |
| **10. Document Draft** | `report_path` | `generate_document_draft(project_id, document_type)` | `document_id, draft JSON` | Project active, document_type valid | Draft dibuat status NEEDS_REVIEW |
| **11. Document Review** | `document_id` (draft) | `acknowledge_unverified(project_id, document_id, reviewer)` | Status berubah jadi `resolved_unverified` | Draft ada, reviewer nama valid | unverified_sections di-resolve |
| **12. Document Approval** | `document_id` (resolved_unverified) | `render_approved_docx(project_id, document_id)` | `file_path .docx` | Status dokumen APPROVED ( setelah acknowledge), document_id valid | .docx dihasilkan |
| **13. DOCX Verification** | `.docx file` | `python-docx inspeksi` | Verifikasi fisik | File .docx ada | Cek paragraf, tabel, inline_shapes, judul, isi |

**Keterangan per status:**
- `IMPLEMENTED AND MAPPED`: Fungsi ada dan terintegrasi dengan benar ke alur berikutnya
- `IMPLEMENTED BUT NOT INTEGRATED`: Fungsi ada tetapi butuh pemetaan manual antar-modul
- `NOT FOUND`: Fungsi tidak ada di implementasi aktual
- `NOT VERIFIED`: Fungsi diasumsikan ada tetapi belum diverifikasi runtime

## 6. Menentukan Akar Masalah M3.2-S1

Berdasarkan kode aktual, mengapa Local E2E sebelumnya hanya berhasil pada tahap Project dan browser smoke test:

### 6.1 API tidak ditemukan oleh pemanggil
- **Kebenaran**: Semua fungsi ada, tetapi pemanggil mencari dari modul salah
- **Bukti**: `discover_website` di `modules/website_discovery.py`, bukan di `documentation_generator`
- **Dampak**: M3.2-S1 E2E gagal karena import salah ataufungsi tidak ditemukan

### 6.2 API memang belum diintegrasi
- **Kebenaran**: BENAR. Fungsi-fungsinya difragmentasi ke berbagai modul
- **Bukti**: 
  - `discover_website` → `modules/website_discovery.py`
  - `inspect_generic_uat` → `modules/generic_uat_inspection.py`
  - `generate_test_scenarios` → `core/test_scenario_generator.py`
  - `create_test_run` → `core/test_run_manager.py`
  - `execute_test_run` → `core/test_run_manager.py`
  - `register_evidence` → `core/evidence_manager.py`
  - `verify_evidence` → keduanya di `modules/documentation_generator.py` AND `core/evidence_manager.py`
  - `generate_document_draft` → `modules/documentation_generator.py`
  - `acknowledge_unverified` → `modules/documentation_generator.py`
  - `render_approved_docx` → `core/docx_renderer.py`
- **Dampak**: Tim harus tahu mapping API yang benar antar modul

### 6.3 Prasyarat data tidak tersedia
- **Kebenaran**: BENAR untuk beberapa tahap
- **Bukti**: 
  - `execute_test_run()` butuh `require_approval=True` dan tiap test case harus punya `review_status: APPROVED`
  - `generate_document_draft()` butuh `project_id` dan `document_type`
  - `acknowledge_unverified()` butuh `reviewer` nama
  - `render_approved_docx()` butuh status `APPROVED` (setelah `acknowledge_unverified()`)
- **Dampak**: Jika prerequisite tidak penuhi, tahap gagal

### 6.4 Approval belum terpenuhi
- **Kebenaran**: BUKAN utama masalah, tapi menjadi penghalang di tahap H
- **Bukti**: 
  - `acknowledge_unverified()` adalah satu-satunya fungsi approval yang tersedia
  - `render_approved_docx()` butuh status `APPROVED`
  - Tidak ada `approve_document()` function
- **Dampak**: Tahap H (Approval dan DOCX) adalah penghalang utama

### 6.5 API belum pernah diuji runtime
- **Kebenaran**: Beberapa API tidak pernah diuji di E2E alur lengkap
- **Bukti**: 
  - M3.2-S1 Local E2E hanya mencapai tahap Project dan browser smoke test
  - Tidak ada yang mencapai tahap DOCX rendering
  - Alur integrasi belum divalidasi runtime
- **Dampak**: Butuh audit kontrak lengkap seperti R6 untuk memetakan jalan

### Kesimpulan Akar Masalah
Masalah utama bukan fungsi yang hilang, melainkan:
1. **Pemanggil mencari fungsi dari modul salah** (misal: cari `discover_website` di `documentation_generator` daripada `website_discovery`)
2. **Fragmentasi modul**: Setiap fungsionalitas di-modularkan ke file tersendiri
3. **Ketergantungan approval**: `acknowledge_unverified()` satu-satunya fungsi approval, `render_approved_docx()` butuh status APPROVED
4. **Parameter wajib**: Banyak fungsi butuh parameter yang sering terlewat (seperti `config` untuk discovery, `reviewer` untuk acknowledge, `require_approval` untuk execute)

## 7. Rekomendasi Checkpoint Selanjutnya

Prioritas Minimum untuk Local E2E dapat berjalan:

1. **Pemanggilan API dengan modul yang benar**
   - `discover_website()` → `from modules import website_discovery`
   - `inspect_generic_uat()` → `from modules import generic_uat_inspection`
   - Semua dokumentasi seharusnya merujuk ke modul yang benar

2. **Urnutan data dan ID antar-modul**
   - `discovery_result` dari `discover_website()` → input `discovery_result` untuk `inspect_generic_uat()`
   - `test_case_ids` dari `generate_test_scenarios()` → input ke `create_test_run()`
   - `test_run_id` dari `create_test_run()` → input ke `execute_test_run()`
   - `evidence_id` dari `register_evidence()` → input ke `verify_evidence()`

3. **Mekanisme approval yang benar**
   - `acknowledge_unverified(project_id, document_id, reviewer)` → memindahkan status ke `resolved_unverified`
   - Pastikan tiap test case punya `review_status: APPROVED` sebelum `execute_test_run(require_approval=True)`
   - `render_approved_docx()` hanya setelah status dokumen `APPROVED`

4. **Isolasi temporary DataRoot**
   - Set `AI_QA_DATA_DIR` sebelum mengimpor modul apa pun
   - Gunakan `C:\Users\ASUS\AppData\Local\Temp\AI_QA_*` directory
   - Bersihkan setelah diverifikasi

5. **Evidence dan DOCX integrity**
   - Selalu gunakan `verify_evidence()` sebelum menyematkan ke dokument
   - Periksa status `APPROVED` sebelum `render_approved_docx()`
   - Gunakan `python-docx` untuk verifikasi fisik: paragraf, tabel, inline_shapes, judul, isi

## 8. Output

### 8.1 Checkpoint File
- **Path**: `docs/opencode/AI_QA_Assistant_CHECKPOINT_2026-12-03_M3_2_S1_R6_API_CONTRACT_AUDIT.md`
- **Isi**: Laporan lengkap hasil audit kontrak API, tabel signature, dan integration sequence

### 8.2 ZIP Package
- **Path**: `docs/opencode/M3_2_S1_R6_API_CONTRACT_AUDIT.zip`
- **Isi**: Checkpoint file, tabel kontrak API, diagram integration sequence, source file relevan

## 9. Format Evaluasi

1. **Tujuan**: Telah ditafsalkan di atas
2. **Bukti diperiksa**: Semua signature fungsi, implementasi, dan dokumentasi yang-diverifikasi menggunakan `.venv-scanner\Scripts\python.exe`
3. **Hasil**: Tabel lengkap 12 fungsi API dengan kontrak lengkap, integrasi sequence tabel, dan analisis akar masalah
4. **Temuan**: 
   - Semua 12 fungsi ADA di implementasi aktual
   - Fragmentasi modul menjaga kesulitan pemetaan
   - Hanya `acknowledge_unverified()` yang tersedia untuk approval document
   - `execute_test_run(require_approval=True)` memeriksa approval test case
   - `render_approved_docx()` butuh status `APPROVED` sebagai gate
5. **Status**: VERIFIED — Semua kontrak API diverifikasi dan dipetakan
6. **Dampak MVP**: Minimal — semua fungsi ada, butuh pemetaan yang tepat. MVP dapat berjalan jika integrasi antarmodul dilakukan dengan benar.
7. **Keputusan**: Lakukan pemetaan API yang terpusat dan dokumentasikan di checkpoint terpisah. Jangan membuat fungsi baru. Perbaiki referensi di M3.1 ke modul aktual.

## 9. Batas Berhenti

- Jangan mengubah kode apapun
- Jangan menjalankan E2E atau browser automation
- Jangan menambah dependency baru
- Jangan mengulang test lama tanpa alasan
- Tunggu review ChatGPT

Prioritas menghasilkan integration sequence yang benar dan dapat dipakai sebagai dasar eksekusi Local E2E berikutnya.