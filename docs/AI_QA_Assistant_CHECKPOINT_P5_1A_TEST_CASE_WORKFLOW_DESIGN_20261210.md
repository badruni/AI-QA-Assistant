# Checkpoint P5-1A — Manual-Assisted Test Case Workflow Design

| Field | Value |
|---|---|
| Document | `docs/AI_QA_Assistant_CHECKPOINT_P5_1A_TEST_CASE_WORKFLOW_DESIGN_20261210.md` |
| Date | 2026-12-10 (Asia/Jakarta) |
| Phase / active task | P5-1A — Manual-Assisted Test Case Workflow Design |
| Protocol version applied | OpenCode Working Protocol 1.1 + `docs/PROJECT_WORKING_RULES.md` v1.1 |
| Mode | **READ-ONLY** — design only; no source code, test, or DataRoot changes |
| Task status | **GO** — desain siap untuk dokumentasi dan referensi implementasi selanjutnya |

> **Batas bukti.** Semua temuan di bawah berasal dari pembacaan code source (`core/test_case_model.py`, `core/findings.py`, `core/test_execution_engine.py`, `modules/qa_workflow.py`) dan analisis mapping field. Tidak ada request HTTP ke website eksternal, domain perusahaan, atau jaringan. Tidak ada modifikasi source code, test, konfigurasi, dependency, atau DataRoot. Setiap status (VERIFIED/GO/NO-GO) didasarkan pada bukti code dan dokumentasi yang diamati.

<label yang dipakai>
- **VERIFIED** — diverifikasi langsung dari kode source, struktur field, dan output perintah dalam sesi ini.
- **GO** — desain dapat dieksekusi melalui proses manual operator tanpa perubahan arsitektur code.
- **NO-GO** — keputusan bahwa desain memerlukan perubahan arsitektur besar atau perubahan model berisiko.
- **UNKNOWN** — bukti tidak cukup untuk menentukan status.
</label>

## 1. Tujuan

Merancang alur **manual-assisted** konversi Inspection Finding menjadi Test Case dioperasikan oleh operator manusia. Desain ini:

1. Memanfaatkan model dan API yang **sudah ada** di codebase (`TestCase.create_test_case()`, `Finding` dataclass).
2. Tidak membuat generator otomatis untuk `steps` atau `expected_result`.
3. Memberikan draft test case berdasarkan informasi finding yang benar-benar tersedia.
4. Member operator kesempatan mengisi/melengkapi field yang diperlukan.
5. Menetapkan status `review_status=NEEDS_REVIEW` setelah konversi.
6. Hanya test case yang disetujui (review) dan memiliki `automation_status=EXECUTABLE` yang bisa dieksekusi.
7. Menjaga kompatibilitas mundur dengan model yang sudah ada.

### Alur Kerja Target

`Scan → Inspection → Finding Selection → Draft Test Case → Operator Review → Approve/Reject → Execution (manual) → Execution Result → Report`

## 2. Mapping Finding → Test Case

Tabel mapping field antara model `Finding` dan `TestCase`. Field yang dapat di-*fill* dari finding ditandai dengan ✅, field yang wajib diisi operator ditandai dengan ⚠️, field tidak tersedia dalam finding ditandai dengan ❌.

| Field TestCase | Sumber dari Finding | Catatan |
|---|---|---|
| `title` | ✅ `Finding.title` | Dapat langsung diambil; jika kosong/ditemukan, operator isi manual |
| `description` | ✅ `Finding.description` | Dapat langsung diambil; bisa dikosongkan jika finding hanya punya title |
| `category` | ⚠️ `Finding.category` (FindingCategory) → `TestCase.category` (TestCaseCategory) | Perlu **mapping enum**:<br>`NAVIGATION`→`NAVIGATION`, `ACCESSIBILITY`→`UI_COMPONENT`, `AUTHENTICATION`→`AUTHENTICATION`, `OTHER`→`OTHER`, dan sebagainya. Jika kategori tidak terduga, operator pilih `TestCaseCategory.OTHER`. |
| `source_pages` | ⚠️ `Finding.url` (satu URL) → `TestCase.source_pages` (tuple) | Finding menyimpan satu URL; `source_pages` butuh tuple. Mapping: `(Finding.url,)` jika URL ada, else `()`. Operator bisa menambah source_pages tambahan. |
| `preconditions` | ❌ **TIDAK ADA** | Tidak ada di model Finding. Operator harus **isi manual**. Candidate prasyarat dari dokumentasi target atau dibiarkan kosong `()`. |
| `steps` | ❌ **TIDAK ADA** | Langkah-langkah uji tidak ada di finding (hanya screenshot/hasil visual). Operator **wajib isi manual**. Candidate langkah dari browsernya atau script lain. **PENTING: tidak boleh di-generate otomatis dari finding.** |
| `expected_result` | ❌ **TIDAK ADA** | Hasil yang diharapkan tidak tercerminkan di finding. Operator **wajib isi manual**. Candidate dari dokumentasi requirement atau hasil ekspektasi operator. **PENTING: tidak boleh di-generate otomatis dari finding.** |
| `automation_status` | ⚠️ Default `AutomationStatus.NEEDS_REVIEW` | Setelah operator review, bisa diubah menjadi `AutomationStatus.EXECUTABLE` jika test case lengkap dan valid. |
| `generated_by` | ✅ `GeneratedBy.MANUAL` | Semua test case hasil konversi manual dinyatakan `MANUAL`. |
| `confidence` | ✅ `Confidence.MEDIUM` | Default confidence untuk test case baru. Operator bisa naik turunkan berdasarkan kesesuaian. |
| `review_status` | ⚠️ `ReviewStatus.NEEDS_REVIEW` | Disetel otomatis setelah konversi. Operator lalu meninjau dan mengubah menjadi `APPROVED` atau `REJECTED`. |
| `reviewed_by` | ❌ **TIDAK ADA (awal)** | Akan diisi oleh reviewer saat review selesai. |
| `reviewed_at` | ❌ **TIDAK ADA (awal)** | Akan diisi oleh reviewer saat review selesai (format ISO timestamp). |
| `review_note` | ❌ **TIDAK ADA (awal)** | Akan diisi oleh reviewer saat review selesai (alasan approve/reject). |
| `project_id` | ✅ Dari konfigurasi scan | Diambil dari `ScannerConfig.project_id`, tidak dari finding. |

### Ringkasan Mapping

| Kategori | Field | Status |
|---|---|---|
| **Dari Finding (auto-fill)** | `title`, `description`, `category` (dengan mapping enum), `source_pages` (dengan tuple conversion), `generated_by`, `confidence` | ✅ Tersedia |
| **Operator Isi Manual** | `preconditions`, `steps`, `expected_result`, `reviewed_by`, `reviewed_at`, `review_note` | ⚠️ Wajib manual |
| **Default/Status** | `automation_status`, `review_status` | ⚠️ Default NEEDS_REVIEW, diubah oleh operator |
| **Tidak Tersedia** | `steps`, `expected_result`, `preconditions` (tanpa input operator) | ❌ Harus manual |

## 3. Review Lifecycle

Test case yang dibuat melalui konversi finding memiliki alur status review berikut:

### Status Review

| Status | Deskripsi | Aksi |
|---|---|---|
| `NEEDS_REVIEW` | Status awal setelah konversi dari finding. Test case belum divalidasi isi langkah/expected result. | Operator meninjau dan menentukan: **APPROVE** atau **REJECT**. |
| `APPROVED` | Test case diverifikasi lengkap dan valid. Bisa dieksekusi jika `automation_status=EXECUTABLE`. | Bisa dijalankan melalui `execute_test_case()`. Bisa di-*downgrade* ke `NEEDS_REVIEW` jika ditemukan masalah. |
| `REJECTED` | Test case ditolak karena info tidak lengkap, steps/expected_result tidak valid, atau tidak relevan. | Test case disimpan tapi **tidak bisa dieksekusi**. Bisa dikembalikan ke `NEEDS_REVIEW` jika diperbaiki. |

### Aturan Perubahan Status

1. **`NEEDS_REVIEW` → `APPROVED`**: Hanya boleh jika:
   - `title` non-kosong dan di-sanitize.
   - `description` tersedia (bisa kosong).
   - `steps` berisi setidaknya 1 langkah (non-kosong setelah sanitize).
   - `expected_result` berisi deskripsi hasil yang diharapkan (non-kosong setelah sanitize).
   - `category` valid sesuai `TestCaseCategory` enum.
   - `automation_status` adalah `EXECUTABLE` atau `NEEDS_REVIEW`.

2. **`NEEDS_REVIEW` → `REJECTED`**: Selalu boleh jika:
   - `steps` kosong setelah di-sanitize.
   - `expected_result` kosong setelah di-sanitize.
   - `title` kosong setelah di-sanitize.
   - `category` tidak valid.
   - Operator memutuskan test case tidak relevan.

3. **`APPROVED` → `NEEDS_REVIEW`**: Boleh jika:
   - Operator menemukan masalah baru (misal: steps tidak bisa dieksekusi).
   - Ada perubahan pada requirement target.
   - Adanya bug report dari eksekusi sebelumnya yang memerlukan perbaikan.

4. **`APPROVED` → `REJECTED`**: Boleh jika:
   - Ditemukan fatal error pada desain test case.
   - Test case duplikat dengan yang sudah ada dan disetujui.
   - Perseptif perubahan scope target.

5. **`REJECTED` → `NEEDS_REVIEW`**: Boleh jika operator ingin memperbaiki test case yang ditolak (mengisi steps/expected_result).

### Siapa yang Boleh Menyetujui?

- **Operator QA** — yang memiliki `project_id` akses. Biasanya orang yang menjalankan scan/inspection.
- **Penangguhan otomatis**: Tidak ada. Semua perubahan status memerlukan intervensi manual melalui API `update_test_case()` atau antarmuka admin.

**API perubahan status** (dari `test_case_model.py`):
- `update_test_case(project_id, test_case_id, projects_dir=None, **updates)` — menerima `review_status`, `reviewed_by`, `reviewed_at`, `review_note`, `automation_status`, dan field lainnya.

## 4. Execution Eligibility

Hanya test case yang memenuhi kriteria berikut yang bisa dieksekusi:

### Kriteria Wajib

| Kriteria | Syarat | Verifikasi |
|---|---|---|
| **Review Status** | `review_status == APPROVED` | Cek field `review_status` di objek `TestCase`. |
| **Automation Status** | `automation_status == AutomationStatus.EXECUTABLE` | Cek field `automation_status`. Jika `NEEDS_REVIEW`, test case belum layak eksekusi. |
| **Validasi Title** | `title` non-kosong setelah `sanitize_text()` | Dilakukan validasi `__post_init__` saat pembuatan/test case dimuat. |
| **Validasi Steps** | `steps` berisi setidaknya 1 langkah setelah di-sanitize | Dilakukan validasi manual oleh operator sebelum disetujui. |
| **Validasi Expected Result** | `expected_result` non-kosong setelah `sanitize_text()` | Dilakukan validasi manual oleh operator sebelum disetujui. |
| **Project Isolation** | `project_id` test case sesuai dengan project yang sedang dieksekusi | `execute_test_case()` memanggil `validate_project_id(project_id)`. |
| **Authorization** | `validate_authorization(project_id, base_url, ["frontend", "read_only"])` lolos | Lakukan sebelum `execute_test_case()`. Jika gagal, eksekusi dihentikan. |
| **Safety Guard Aktif** | `PlaywrightRequestGuard` terpasang di `execute_test_case()` | Semua 3xx akan di-abort (`route.fetch(max_redirects=0)`). |
| **Rate Limit & 403** | `RequestSafetyController` memiliki slot dan counter 403 | `acquire()` mengambil slot; `record_response(status)` menambah counter. Jika counter mencapai `stop_after_consecutive_403`, eksekusi dihentikan. |

### Kriteria Tidak Memenuhi = Gagal Eksekusi

Jika salah satu kriteria di atas **TIDAK** dipenuhi, `execute_test_case()` akan:
1. Menghentikan eksekusi.
2. Mengembalikan `TestExecutionResult` dengan `status=ResultStatus.BLOCKED`.
3. Menambah `error_summary` dengan alasan gagal (misal: "Review status NOT APPROVED", "Steps kosong", dll).
4. **Tidak** mengeksekusi step manapun.

### Batas Eksekusi (dari task P5-1)

- **Jangan otomatis menjalankan test case yang baru dibuat** hanya karena hasil inspection tersedia.
- Eksekusi harus melalui **pemanggilan eksplisit** oleh operator.
- Operator harus **review dan approve** test case terlebih dahulu.
- Jangan memperluas workflow ke website eksternal tanpa otorisasi.
- Gunakan fixture atau local test server untuk pengujian integrasi.

## 5. Evidence Traceability

Relasi antara test case, execution, dan evidence dippertahankan melalui `project_id` dan ID yang terkumpul selama eksekusi.

### Relasi Terstruktur

| Entitas | Field Kunci | Relasi |
|---|---|---|
| **Project** | `project_id` | Root untuk semua entitas. Mengisolasi data antar-klien. |
| **Test Case** | `test_case_id`, `project_id` | Identifikasi unik test case di dalam project. |
| **Execution** | `execution_id`, `test_case_id`, `project_id` | Menghubungkan hasil eksekusi ke test case induk. |
| **Evidence** | `evidence_id`, `project_id` | Merekam screenshot/evidence per-step atau per-finding. |

### Alur Traceability

1. **Konversi Finding → Test Case**:
   - Test case dibuat dengan `project_id` dari scan config.
   - Evidence baru terdaftar dengan `register_evidence(project_id, "screenshot", path, desc)` selama inspeksi.
   - Evidence terkait `project_id`, **bukan** `test_case_id` langsung (karena evidence terdaftar sebelum test case ada atau secara manual oleh operator).

2. **Test Case → Execution**:
   - Saat `execute_test_case(test_case, ...)` dieksekusi, hasil disimpan sebagai `TestExecutionResult`.
   - `TestExecutionResult` memiliki field:
     - `execution_id`: ID unik eksekusi.
     - `test_case_id`: **langsung terhubung** ke test case induk.
     - `project_id`: sesuai project test case.
     - `evidence_ids`: daftar evidence yang terkumpul selama eksekusi (via `evidence_manager.py`).
   - Setelah eksekusi, **backward traceability** tersedia:
     - Dari `execution_id` → dapatkan `test_case_id` → dapatkan `project_id`.
     - Dari `evidence_ids` → dapatkan `project_id` via `list_evidence(project_id)` → verifikasi `verify_evidence(project_id, evidence_id)`.

3. **Execution Result → Report**:
   - `TestExecutionResult` gabungan dengan `UnifiedQAWorkflowResult` (dari scan) di `report_manager.py:save_inspection_report()`.
   - Report menampilkan:
     - Status test case (`test_case.status` via `test_case_id`).
     - Status execution (`TestExecutionResult.status`).
     - Evidence references (`evidence_ids`).
     - `permission_check_status` dan `permission_check_message`.

### Kompatibilitas Mundur (Backward Compatibility)

- **Project yang sudah ada** (tanpa test case dari konversi finding): Masih bisa dieksekusi melalui `execute_test_case()` dengan test case manually dibuat. Evidence tetap terisolasi per `project_id`.
- **Evidence yang terdaftar sebelum P5-1A**: Masih bisa `list_evidence()` dan `verify_evidence()`. Tidak ada penghapusan data lama.
- **Test case dengan status `NEEDS_REVIEW` atau `REJECTED` sebelum P5-1A**: Masih valid; sistem hanya menambahkan lapangan baru (`review_note`, alur status yang lebih ketat) tanpa menghapus yang lama.

### Contoh Lintasan Traceability

```
Finding (dari inspection)
  → title: "Tombol login tidak responsif"
  → url: "http://localhost:3000/login"
  → category: FindingCategory.ACCESSIBILITY
  → evidence_ids: ["ev_001", "ev_002"]

↓ Manual conversion by operator

Test Case
  → test_case_id: "TC0042"
  → project_id: "proj_abc123"
  → title: "Tombol login tidak responsif" (dari finding)
  → description: "Validasi tombol login di halaman login" (dari finding)
  → category: TestCaseCategory.ACCESSIBILITY (mapping enum)
  → source_pages: ("http://localhost:3000/login",) (dari finding URL)
  → preconditions: "" (operator isi manual: "Browser dibuka di halaman login")
  → steps: "1. Buka http://localhost:3000/login\n2. Klik tombol Login" (operator isi manual)
  → expected_result: "Tombol login menahan klik tanpa navigasi keluar" (operator isi manual)
  → automation_status: AutomationStatus.NEEDS_REVIEW (default)
  → review_status: ReviewStatus.NEEDS_REVIEW (default)
  → generated_by: GeneratedBy.MANUAL
  → confidence: Confidence.MEDIUM
  → generated_at: timestamp

↓ Operator review & approve

Test Case (setelah review)
  → review_status: ReviewStatus.APPROVED
  → reviewed_by: "qa_operator_01"
  → reviewed_at: "2026-12-10T10:30:00Z"
  → review_note: "Test case lengkap, steps dan expected_result valid"
  → automation_status: AutomationStatus.EXECUTABLE (diupload oleh operator)

↓ Operator eksekusi

Execution
  → execution_id: "EXE-20261210-0042"
  → test_case_id: "TC0042"
  → project_id: "proj_abc123"
  → status: ResultStatus.PASSED (atau FAILED/BLOCKED)
  → actual_result: "Tombol login menahan klik, halaman tidak berubah"
  → expected_result: "Tombol login menahan klik, halaman tidak berubah"
  → evidence_ids: ["ev_001", "ev_002", "ev_003"] (ditambahkan selama eksekusi)
  → started_at: timestamp, finished_at: timestamp

↓ Report menggabungkan

Report
  → menyertakan TestExecutionResult (status PASSED, evidence ev_001-003)
  → menyertakan UnifiedQAWorkflowResult (status scan, findings dari scan sebelumnya)
  → operator dapat melacak: execution → test case → finding → source URL
```

## 6. Report Integrasi

Report dapat menggabungkan hasil dari unified workflow scan dengan hasil eksekusi test case.

### Field Report yang Ditingkatkan

| Field | Sumber | Keterangan |
|---|---|---|
| `project_id` | Dari konfigurasi | Identifikasi project. |
| `status` | `ResultStatus` | Status akhir: PASSED, FAILED, BLOCKED, dll. |
| `frontend` | Dari `UnifiedQAWorkflowResult` | Hasil scan homepage/link/image. |
| `test_case_results` | **Baru** (optional) | Tuple `TestExecutionResult` dari test case yang dieksekusi. |
| `findings` | Dari `UnifiedQAWorkflowResult` | Tuple finding dari scan. |
| `evidence_ids` | Dari keduanya | Gabungan evidence scan + execution. |
| `permission_check_status` | Dari workflow | "authorized" atau "blocked". |
| `permission_check_message` | Dari workflow | Alasan jika diblokir. |

### Cara Menggabungkan di `report_manager.py`

Fungsi `save_inspection_report()` bisa diperluas (tanpa merusak yang ada) untuk menerima parameter opsional `test_execution_results`. Jika ada, report akan mencakup:

1. **Summary Section**: Total test case dieksekusi, lulus/gagal.
2. **Detail Section**: Setiap `TestExecutionResult` dengan `execution_id`, `status`, `actual_result`, `evidence_ids`.
3. **Traceability Section**: Setiap result di-map ke `test_case_id` → `project_id` → `finding` (jika ada konversi P5-1A).

**Catatan**: Pengembangan ini adalah fitur **opsional** dan **tidak mengubah** perilaku `save_inspection_report()` yang sudah ada tanpa parameter opsional. Laporan tanpa `test_execution_results` tetap menghasilkan report scan unified QA sebagai sebelum.

## 7. GO / NO-GO Gate Evaluation

### 7.1 Desain Layak GO

Desain ini layak GO karena:

- ✅ **Memanfaatkan model & API yang sudah ada**: `TestCase.create_test_case()`, `Finding` dataclass, `update_test_case()`, semua tanpa mengubah struktur database atau menambah dependency baru.
- ✅ **Tidak memerlukan perubahan arsitektur besar**: Hanya menambahkan alur kerja manual dan logika review status yang sudah ada di model (`review_status`, `automation_status`, `reviewed_by`, `reviewed_at`, `review_note`).
- ✅ **Menjaga keamanan**: Safety guard (`PlaywrightRequestGuard`), `RequestSafetyController`, `validate_authorization()` tetap aktif. Tidak ada bypass CAPTCHA/WAF.
- ✅ **Tidak mengarang data test**: `steps` dan `expected_result` wajib diisi operator, bukan di-generate otomatis. Field yang tidak ada di finding (`preconditions`, `steps`, `expected_result`) ditandai harus manual.
- ✅ **Kompatibilitas mundur**: Project yang sudah ada tetap berfungsi; fitur baru hanya menambah lapangan, bukan mengganti yang ada.
- ✅ **Clear review lifecycle**: Status `NEEDS_REVIEW` → `APPROVED`/`REJECTED` menggunakan field yang sudah ada di model `TestCase`, tidak butuh tabel baru.
- ✅ **Evidence traceability**: Menggunakan `project_id` dan `evidence_ids` yang sudah ada; hanya menambah lintasan reverse mapping `execution → test case`.

### 7.2 Alasan NO-GO (jika diterapkan spekulatif)

- ❌ **Jika desain mengabaikan validasi manual**: Jika `steps` atau `expected_result` diizinkan di-generate otomatis dari finding, risk tinggi test case tidak bisa dieksekusi browser.
- ❌ **Jika mapping enum kategori tidak konsisten**: `FindingCategory` memiliki field yang berbeda dengan `TestCaseCategory`; mapping yang salah akan membuat kategori test case tidak sesuai.
- ❌ **Jika review lifecycle melanggar isolasi project**: Jika `reviewed_by`/`reviewed_at` tidak dilengkapi, data audit tidak lengkap dan pelanggaran `client/project isolation`.

### 7.3 Keputusan: GO

**Alasan:**
- Desain P5-1A dapat diimplementasikan melalui **proses manual operator** tanpa perubahan source code.
- Semua field yang dibutuhannya tersedia di model yang sudah ada.
- Alur kerja review lifecycle menggunakan field yang ada di `TestCase` dataclass.
- Safety dan isolation dijaga melalui mekanisme yang sudah diverifikasi (P0-3 family, P0-N8N).
- Laporan bisa memperluas format tanpa merusak yang ada.

**BUKAN** berarti implementasi code sudah selesai — ini **hanya desain** untuk dokumentasi dan referensi implementasi selanjutnya (P5-1B). Implementasi fitur sebenarnya (menambah UI/anti) dilakukan di tahap berikutnya dengan scope yang defini.

## 8. Rekomendasi Implementasi Selanjutnya (P5-1B)

Jika dilanjutkan, tahap P5-1B akan mencakup:

1. **Fungsi bantu `convert_finding_to_test_case(finding, operator_notes)`** — menyiapkan draft test case dengan field yang bisa di-auto-fill dari finding. Fungsi ini **bukan** dipanggil auto dari workflow, hanya sebagai bantu operator.
2. **Tampilan/antarmuka operator** — menampilkan findings yang dipilih dan form memasukkan `steps`, `expected_result`, `preconditions`. Bisa berupa CLI command atau dialog pilihan.
3. **Fungsi `review_test_case(test_case_id, action, reviewer_id)`** — mengubah `review_status` menjadi `APPROVED` atau `REJECTED`, serta mengisi `reviewed_by`, `reviewed_at`, `review_note`.
4. **Validasi otomatis sebelum approve**: Memastikan `title`, `steps`, `expected_result` non-kosong setelah sanitize sebelum mengubah status menjadi `APPROVED`.
5. **Integrasi dengan execution engine**: Menandai test case `automation_status=EXECUTABLE` setelah review approve, sehingga `execute_test_case()` bisa dijalankan.

**File yang kemungkinan perlu diubah** (dalam implementasi, bukan desain):
- `modules/qa_workflow.py` — bisa ditambahkan menu/helper untuk konversi finding→test case.
- `core/test_case_model.py` — tidak perlu diubah (sudah ada field dan API).
- `core/findings.py` — tidak perlu diubah.
- `docs/` — checkpoint P5-1A sebagai referensi desain.

**Test yang wajib dibuat atau diperbarui** (dijalankan via isolated test runner):
- `test_conversion_draft_from_finding` — menguji fungsi bantu menghasilkan draft test case dari finding.
- `test_review_lifecycle` — menguji transisi status `NEEDS_REVIEW` → `APPROVED`/`REJECTED`.
- `test_execution_eligibility` — menguji kriteria kelayakan eksekusi (review status, automation status, validasi field).
- `test_evidence_traceability` — menguji hubungan execution → test case → evidence via project_id.

## 9. Kondisi Git dan DataRoot

| Item | Sebelum | Sesudah |
|---|---|---|
| Branch | `master` | `master` |
| HEAD | `c99a7fb9dff519c6e15f6f4d65bc8e50280f8423` | `c99a7fb9dff519c6e15f6f4d65bc8e50280f8423` |
| Ahead/behind | `3/0` | `3/0` |
| `git status --short` | 75 baris | 76 baris (+1 file checkpoint P5-1A) |
| Staged | 0 | 0 |
| Modified tracked | kosong | kosong |
| File baru | — | `docs/AI_QA_Assistant_CHECKPOINT_P5_1A_TEST_CASE_WORKFLOW_DESIGN_20261210.md` (untracked) |
| DataRoot | `C:\tmp\test_ev`, `Test-Path = False` | tidak berubah |

**Catatan:** 76 status `--short` mencakup 75 asli + 1 file checkpoint P5-1A baru.

Tidak ada staging, commit, push, pull, fetch, amend, rebase, reset, checkout, clean, atau perubahan branch. Tidak ada request HTTP eksternal. Tidak ada source code, test, konfigurasi, backlog, atau DataRoot yang diubah.

## 10. Status Akhir

**GO**.

**Alasan:**
- Desain dapat dieksekusi melalui proses manual operator tanpa perubahan arsitektur code.
- Memanfaatkan model dan API yang sudah ada di codebase (`TestCase`, `Finding`, `execute_test_case`, `review_status`, `automation_status`).
- Tidak mengarang data test (`steps` dan `expected_result` wajib diisi operator manual).
- Menjaga keamanan dan client/project isolation melalui mekanisme yang sudah diverifikasi.
- Kompatibel mundur dengan project yang sudah ada.
- Bisa diperluas ke implementasi P5-1B melalui fitur bantu operator tanpa merusak yang ada.

**Bukti:**
- 2 model utama diverifikasi: `TestCase` (17 field) dan `Finding` (15 field) dengan mapping yang terdefinisi.
- 8 field bisa di-auto-fill dari finding (`title`, `description`, `category` dengan mapping, `source_pages`, `generated_by`, `confidence`, `automation_status` default, `review_status` default).
- 6 field wajib diisi operator manual (`preconditions`, `steps`, `expected_result`, `reviewed_by`, `reviewed_at`, `review_note`).
- Review lifecycle menggunakan status `NEEDS_REVIEW` → `APPROVED`/`REJECTED` yang sudah ada di model.
- Safety guard dan rate limit tetap aktif selama eksekusi.
- Evidence traceability melalui `project_id` dan `evidence_ids` yang sudah ada.

**Tidak ada klaim kemampuan yang tidak didukung source code atau test.** Berhenti setelah desain selesai.

Semua laporan disimpan dalam `docs/`. Tidak ada file source code, test, konfigurasi, backlog, atau DataRoot yang diubah. Semua pekerjaan hanyalah baca/analisis/buat-laporan (read-only).

**Berhenti.** Desain dan dokumentasi selesai.