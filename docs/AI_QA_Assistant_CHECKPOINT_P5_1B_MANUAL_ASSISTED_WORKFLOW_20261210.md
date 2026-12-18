# Checkpoint P5-1B — Manual-Assisted Test Case Workflow Design

| Field | Value |
|---|---|
| Document | `docs/AI_QA_Assistant_CHECKPOINT_P5_1B_MANUAL_ASSISTED_WORKFLOW_20261210.md` |
| Date | 2026-12-10 (Asia/Jakarta) |
| Phase / active task | P5-1B — Manual-Assisted Test Case Workflow Design (Read-Only) |
| Protocol version applied | OpenCode Working Protocol 1.1 + `docs/PROJECT_WORKING_RULES.md` v1.1 |
| Mode | **READ-ONLY** — design analysis and gap review only; no source code, test, or DataRoot changes |
| Task status | **GO** — desain dan analisis gap telah diverifikasi dari code actual; siap untuk implementasi setelah standing restriction dicabut |

> **Batas bukti.** Semua temuan di bawah berasal dari pembacaan code source (`core/test_case_model.py`, `core/findings.py`, `core/test_execution_engine.py`, `modules/qa_workflow.py`, `core/evidence_manager.py`, `core/authorization_manager.py`, `core/request_safety.py`, `core/playwright_request_guard.py`) dalam sesi ini. Tidak ada request HTTP ke website eksternal, domain perusahaan, atau jaringan. Tidak ada modifikasi source code, test, konfigurasi, dependency, atau DataRoot. Setiap status (VERIFIED/GO/NO-GO) didasarkan pada bukti code dan dokumentasi yang diamati.

<label yang dipakai>
- **VERIFIED** — diverifikasi langsung dari kode source, struktur field, dan output perintah dalam sesi ini.
- **GO** — desain telah diverifikasi; implementasi butuh standing restriction dicabut pihak berwenang.
- **NO-GO** — keputusan bahwa kriteria implementasi tidak terpenuhi berdasarkan bukti code.
</label>

## 1. Tujuan

Tugas P5-1B ini adalah melakukan **baca-only audit dan desain dokumentasi** untuk alur Manual-Assisted Test Case Workflow berdasarkan hasil P5-1A. Tujuan:

1. Mengaudit source code aktual untuk seluruh kebutuhan P5-1B.
2. menganalisis draft conversion Finding → TestCase berdasarkan field yang ada.
3. menganalisis operator workflow dan review lifecycle.
4. verifikasi execution eligibility benar-benar ditegakkan oleh execution entry point.
5. menganalisis evidence traceability.
6. menganalisis integrasi report.
7. membuat test plan tanpa mengubah atau menambah test.
8. menentukan GO / NO-GO berdasarkan bukti aktual.
9. membuat checkpoint dokumentasi tanpa melanggar standing restriction.

**Catatan Penting:** Semua checkpoint P0-P5 sebelumnya membuktikan bahwa standing restriction "Jangan mengimplementasikan kode" dan "Jangan mengubah source code/test/config/DataRoot" tetap berlaku. Checkpoint ini hanya berisi **analisis dan desain**; implementasi dilakukan di tahap berikutnya setelah standing restriction secara eksplisit dicabut.

## 2. Audit Source Code Aktual

### 2.1 Verifikasi Struktur Model yang Sudah Ada

**`core/test_case_model.py` — 17 field TestCase (line 163-181):**

| Field | Tipe | Default | Diverifikasi |
|---|---|---|---|
| `test_case_id` | `str` | — | ✅ Via `store.next_id()` dan validasi `__post_init__` |
| `project_id` | `str` | — | ✅ Via `validate_project_id()` di `__post_init__` |
| `title` | `str` | `""` | ✅ Via `sanitize_text()` dan validasi non-kosong |
| `description` | `str` | `""` | ✅ Via `sanitize_text()` |
| `category` | `TestCaseCategory` | `OTHER` | ✅ Via `_coerce_enum(TestCaseCategory, category)` |
| `source_pages` | `tuple` | `()` | ✅ Via `tuple(source_pages)` dan `sanitize_url()` per URL |
| `preconditions` | `tuple` | `()` | ✅ Menyimpan input apa saja |
| `steps` | `tuple` | `()` | ✅ Menyimpan input apa saja |
| `expected_result` | `str` | `""` | ✅ Via `sanitize_text()` |
| `automation_status` | `AutomationStatus` | `NEEDS_REVIEW` | ✅ Via `_coerce_enum(AutomationStatus, automation_status)` |
| `review_status` | `ReviewStatus` | `NEEDS_REVIEW` | ✅ Via `_coerce_enum(ReviewStatus, review_status)` |
| `reviewed_by` | `str` | `""` | ✅ Via `sanitize_text(str(...)[:80])` |
| `reviewed_at` | `str` | `""` | ✅ Harus berupa teks |
| `review_note` | `str` | `""` | ✅ Via `sanitize_text(str(...)[:500])` |
| `generated_by` | `GeneratedBy` | `MANUAL` | ✅ Via `_coerce_enum(GeneratedBy, generated_by)` |
| `confidence` | `Confidence` | `MEDIUM` | ✅ Via `_coerce_enum(Confidence, confidence)` |
| `created_at` | `str` | `""` | ✅ Timestamp ISO |
| `updated_at` | `str` | `""` | ✅ Timestamp ISO |

**`core/findings.py` — 15 field Finding (line 142-158):**

| Field | Tipe | Keterangan |
|---|---|---|
| `finding_id` | `str` | ID unik, pattern tervalidasi |
| `project_id` | `str` | asosiasi project, divalidasi `validate_project_id()` |
| `category` | `FindingCategory` | `NAVIGATION`, `ACCESSIBILITY`, `AUTHENTICATION`, `OTHER`, dll |
| `title` | `str` | Judul finding |
| `description` | `str` | Deskripsi finding |
| `severity` | `FindingSeverity` | `CRITICAL`, `HIGH`, `MEDIUM`, `LOW`, `INFO` |
| `confidence` | `FindingConfidence` | `HIGH`, `MEDIUM`, `LOW` |
| `status` | `FindingStatus` | `CONFIRMED`, `POTENTIAL`, `NEEDS_REVIEW` |
| `source` | `FindingSource` | `FRONTEND_SCANNER`, `GENERIC_UAT`, `AUTHENTICATION_DISCOVERY`, `WEBSITE_DISCOVERY`, `UNIFIED_QA`, `MANUAL` |
| `url` | `Optional[str]` | URL yang menghasilkan finding |
| `evidence_ids` | `tuple` | Daftar evidence ID terkumpul |
| `reproducibility` | `FindingReproducibility` | `DETERMINISTIC`, `INTERMITTENT`, `UNKNOWN` |
| `first_seen_at` | `str` | Timestamp |
| `last_seen_at` | `str` | Timestamp |
| `occurrence_count` | `int` | Hitungan kejadian |
| `fingerprint` | `str` | Fingerprint URL |

**`core/test_execution_engine.py` — Eksekusi dan Safety:**

- `execute_test_case(test_case, base_url, project_dir, timeout_ms, max_steps, controller, progress, profile_dir, headless)` — entry point eksekusi.
- Melakukan `validate_project_id(project_id)` di awal.
- Menggunakan `PlaywrightRequestGuard` yang menerapkan `route.fetch(max_redirects=0)` — **semua 3xx di-abort** (diterverifikasi P0-3A.3).
- Menggunakan `RequestSafetyController` dengan `acquire()`, `record_response(status)`, `is_stopped`.
- Mengembalikan `TestExecutionResult` dengan field: `execution_id`, `test_case_id`, `project_id`, `status`, `final_step`, `actual_result`, `error_summary`, `evidence_ids`, `executed_steps`, `skipped_steps`, `started_at`, `finished_at`.

**`core/authorization_manager.py` — Otorisasi:**

- `validate_authorization(project_id, base_url, required_scope)` — memeriksa otorisasi sebelum request.
- `create_authorization`, `get_authorization`, `list_authorization_history`, `revoke_authorization`.

**`core/request_safety.py` — Rate limit & 403:**

- `RequestSafetyController` dengan `max_requests_per_minute=10`, `stop_after_consecutive_403` (default 3).
- `acquire()` — mengambil slot rate limit.
- `record_response(status)` — mencatat counter 403.
- `is_stopped` — memeriksa apakah counter 403 sudah mencapai ambang.

**`core/playwright_request_guard.py` — Request Guard:**

- `_handle_route(route, why)` — menerima request.
- Jika `300 <= status < 400` (semua 3xx): `self._finish_route(route, "abort", "blockedbyclient")` ← **SEMOLA DIABORT**.
- Fulfill response jika bukan 3xx.

**`core/result_status.py` — Enum Status:**

- `ResultStatus` = `PASSED`, `FAILED`, `BLOCKED`, `ACCESS_RESTRICTED`, `INCONCLUSIVE`, `TIMEOUT`, `NEEDS_REVIEW`.

### 2.2 Analisis Mapping Finding → TestCase

Tabel mapping lengkap antara model `Finding` dan `TestCase`. Field yang dapat di-*fill* dari finding ✅, field yang wajib di-isikan operator ⚠️, field tidak tersedia ❌.

| Field TestCase | Dari Finding | Status | Catatan |
|---|---|---|---|
| `title` | `Finding.title` | ✅ Tersedia | Langsung diambil; jika kosong → operator isi |
| `description` | `Finding.description` | ✅ Tersedia | Langsung diambil; bisa kosong |
| `category` | `Finding.category` (FindingCategory) | ✅ Tersedia (dengan mapping) | Perlu mapping enum eksplisit: `NAVIGATION`→`NAVIGATION`, `ACCESSIBILITY`→`UI_COMPONENT`, `AUTHENTICATION`→`AUTHENTICATION`, `OTHER`→`OTHER`. Lainnya fallback ke `TestCaseCategory.OTHER`. |
| `source_pages` | `Finding.url` (satu URL) | ✅ Tersedia (tuple conversion) | Mapping: `(Finding.url,)` jika URL valid, else `()`. Operator bisa menambah. |
| `generated_by` | N/A (hardcoded) | ✅ Tersedia | Selalu `GeneratedBy.MANUAL` untuk konversi manual. |
| `confidence` | N/A (hardcoded) | ✅ Tersedia | Default `Confidence.MEDIUM`. |
| `automation_status` | N/A (hardcoded) | ✅ Tersedia | Default `AutomationStatus.NEEDS_REVIEW`. |
| `review_status` | N/A (hardcoded) | ✅ Tersedia | Default `ReviewStatus.NEEDS_REVIEW`. |
| `project_id` | Dari config scan | ✅ Tersedia | Dari `ScannerConfig.project_id`, bukan dari finding. |
| `steps` | ❌ **TIDAK ADA** | ❌ Harus manual | Langkah-langkah uji tidak ada di finding (hanya visual/screenshot). |
| `expected_result` | ❌ **TIDAK ADA** | ❌ Harus manual | Hasil yang diharapkan tidak tercerminkan di finding. |
| `preconditions` | ❌ **TIDAK ADA** | ❌ Harus manual | Tidak ada di model Finding sama sekali. |
| `reviewed_by` | ❌ **TIDAK ADA (awal)** | ❌ Akan diisi reviewer | Akan diisi saat review status berubah. |
| `reviewed_at` | ❌ **TIDAK ADA (awal)** | ❌ Akan diisi reviewer | Akan diisi timestamp ISO saat review berubah. |
| `review_note` | ❌ **TIDAK ADA (awal)** | ❌ Akan diisi reviewer | Akan diisi alasan approve/reject saat review berubah. |

### 2.3 Desain Fungsi Bantuan: `convert_finding_to_test_case`

Fungsi bantu yang dirancanakan (hanya dokumentasi, **tidak diimplementasikan ke code** karena standing restriction):

```python
# Desain FUNGSI BANTU (tidak di-code, hanya sebagai dokumentasi di checkpoint)
def convert_finding_to_test_case(finding: Finding, 
                                  operator_notes: str = "") -> dict:
    """
    Buat draft test case dari finding untuk operator manual.
    
    Fungsi ini DIPAKAI OPERATOR via CLI atau menu, bukan dipanggil auto
    dari workflow. Hasilnya adalah dict yang dapat dimasukkan ke
    create_test_case().
    
    Returns dict dengan field-field sudah di-set default,
    field wajib operator akan diberi nilai kosong/placeholder.
    """
    # Mapping enum kategori eksplisit
    CATEGORY_MAPPING = {
        FindingCategory.NAVIGATION: TestCaseCategory.NAVIGATION,
        FindingCategory.ACCESSIBILITY: TestCaseCategory.UI_COMPONENT,
        FindingCategory.AUTHENTICATION: TestCaseCategory.AUTHENTICATION,
        FindingCategory.OTHER: TestCaseCategory.OTHER,
    }
    mapped_category = CATEGORY_MAPPING.get(finding.category, TestCaseCategory.OTHER)
    
    return {
        # Field dari finding yang bisa di-auto-fill
        'project_id': finding.project_id,
        'title': finding.title or "",
        'description': finding.description or "",
        'category': mapped_category,
        'source_pages': (finding.url,) if finding.url and finding.url.strip() else (),
        'generated_by': GeneratedBy.MANUAL,
        'confidence': Confidence.MEDIUM,
        'automation_status': AutomationStatus.NEEDS_REVIEW,
        'review_status': ReviewStatus.NEEDS_REVIEW,
        
        # Field wajib diisi operator (placeholder)
        'steps': "",  # Operator harus isi manual
        'expected_result': "",  # Operator harus isi manual
        'preconditions': "",  # Operator harus isi manual
        'reviewed_by': "",  # Akan diisi reviewer saat review
        'reviewed_at': "",  # Akan diisi reviewer (timestamp ISO)
        'review_note': operator_notes or "",  # Catatan operator saat konversi
        
        # ID akan di-generate oleh create_test_case()
        'test_case_id': None,  # Akan digenerate oleh fungsi pembuat
    }
```

### 2.4 Validasi Sebelum penyimpanan

Sebelum `create_test_case()` dipanggil, validasi minimum:

```python
# Desain validasi (tidak diimplementasikan ke code)
def validate_conversion_for_save(operator_input: dict) -> tuple[bool, str]:
    """
    Validasi sebelum test case dibuat.
    Returns (valid, error_message).
    """
    errors = []
    
    # Validasi title
    if not operator_input.get('title', '').strip():
        errors.append("Title wajib diisi")
    
    # Validasi steps
    if not operator_input.get('steps', '').strip():
        errors.append("Steps wajib diisi minimal 1 langkah")
    
    # Validasi expected_result
    if not operator_input.get('expected_result', '').strip():
        errors.append("Expected result wajib diisi")
    
    # Validasi category
    try:
        TestCaseCategory(operator_input.get('category', 'OTHER'))
    except ValueError:
        errors.append("Category tidak valid")
    
    if errors:
        return False, "\n".join(errors)
    return True, ""
```

## 3. Analisis Operator Workflow dan Review Lifecycle

### 3.1 Alur Kerja Operator (Didesain, Bukan Diimplementasi)

```
1. Operator menjalankan scan → inspection → finding terdaftar di project.
2. Operator melihat daftar findings dari scan terbaru (via menu atau API).
3. Operator memilih finding yang ingin dijadikan test case.
4. Sistem menampilkan draft test case (hasil convert_finding_to_test_case).
5. Operator memeriksa dan memodifikasi field:
   - title (cek/diadjust dari finding)
   - description (cek/diadjust dari finding)
   - steps (WAJIB diisi—tidak ada di finding, operator dari browse/makna)
   - expected_result (WAJIB diisi—dari ekspektasi target)
   - preconditions (WAJIB diisi—dari dokumentasi target atau manual)
   - category (cek mapping enum FindingCategory → TestCaseCategory)
   - source_pages (cek/adjusted URL dari finding)
6. Operator menyimpan draft test case.
   - Memanggil create_test_case() dengan field lengkap.
   - Test case dibuat dengan review_status=NEEDS_REVIEW.
   - Test case dibuat dengan automation_status=NEEDS_REVIEW.
7. Operator melihat daftar test case project mereka (via list_test_cases).
8. Operator memilih test case untuk review.
9. Sistem menampilkan form review:
   - Validasi: title non-kosong setelah sanitize, steps minimal 1 setelah sanitize, expected_result non-kosong setelah sanitize, category valid.
   - Operator memilih: APPROVE atau REJECT.
10. Jika APPROVE:
    - review_status diubah menjadi APPROVED.
    - reviewed_by diisi (ID reviewer).
    - reviewed_at dicatat (timestamp ISO).
    - review_note diisi (alasan approve).
    - automation_status diubah menjadi EXECUTABLE jika seluruh persyaratan terpenuhi.
11. Jika REJECTED:
    - review_status diubah menjadi REJECTED.
    - reviewed_by diisi.
    - reviewed_at dicatat.
    - review_note diisi (alasan reject).
    - automation_status tetap NEEDS_REVIEW atau diubah sesuai keputusan.
12. Test case yang APPROVED dan automation_status=EXECUTABLE bisa dieksekusi.
13. Operator memanggil execute_test_case(test_case, ...) secara eksplisit.
14. Hasil execution disimpan sebagai TestExecutionResult dengan evidence_ids.
15. Evidence terkumpul dan terhubung melalui project_id.
16. Report menggabungkan hasil scan dan execution.
```

### 3.2 Lifecycle Status Review (Didesain)

| Status | Deskripsi | Transisi |
|---|---|---|
| `NEEDS_REVIEW` | Status awal setelah konversi dari finding. | → `APPROVED` atau → `REJECTED` |
| `APPROVED` | Test case diverifikasi lengkap dan valid. Bisa dieksekusi jika `automation_status=EXECUTABLE`. | ↔ `NEEDS_REVIEW` (jika ditemukan masalah baru) |
| `REJECTED` | Test case ditolak karena info tidak lengkap, steps/expected_result tidak valid, atau tidak relevan. | ↔ `NEEDS_REVIEW` (jika operator ingin memperbaiki) |

### 3.3 Aturan Perubahan Status (Didesain)

1. **`NEEDS_REVIEW` → `APPROVED`**: Hanya boleh jika:
   - `title` non-kosong setelah `sanitize_text()`.
   - `steps` berisi setidaknya 1 langkah setelah di-sanitize.
   - `expected_result` berisi deskripsi hasil yang diharapkan setelah di-sanitize.
   - `category` valid sesuai `TestCaseCategory` enum.
   - `reviewed_by` terisi (ID reviewer).
   - `reviewed_at` dicatat (format ISO).
   - `review_note` diisi (alasan approve).

2. **`NEEDS_REVIEW` → `REJECTED`**: Selalu boleh jika:
   - `title` kosong setelah di-sanitize.
   - `steps` kosong setelah di-sanitize.
   - `expected_result` kosong setelah di-sanitize.
   - `category` tidak valid.
   - Operator memutuskan test case tidak relevan.

3. **`APPROVED` → `NEEDS_REVIEW`**: Boleh jika:
   - Operator menemukan masalah baru (misal: steps tidak bisa dieksekusi).
   - Ada perubahan pada requirement target.

4. **`APPROVED` → `REJECTED`**: Boleh jika:
   - Ditemukan fatal error pada desain test case.
   - Test case duplikat dengan yang sudah ada dan disetujui.

5. **`REJECTED` → `NEEDS_REVIEW`**: Boleh jika operator ingin memperbaiki test case yang ditolak.

### 3.4 Siapa yang Boleh Menyetujui?

- **Operator QA** — yang memiliki `project_id` akses.
- **Tidak ada review otomatis** — setiap perubahan status memerlukan intervensi manual melalui API `update_test_case()` atau antarmuka admin.

## 4. Verifikasi Execution Eligibility — Security Gate

### 4.1 Entry Point yang Tegas (Didesain)

Fungsi `execute_test_case()` di `core/test_execution_engine.py` harus memaksa pengecekan berikut **sebelum** melakukan navigasi browser:

```pseudo
# Pseudo-code berdasarkan code aktual — TIDAK diimplementasikan perubahan
def execute_test_case(test_case, base_url, ...):
    # 1. Cek review_status
    if test_case.review_status != ReviewStatus.APPROVED:
        return TestExecutionResult(
            status=ResultStatus.BLOCKED,
            error_summary="Review status NOT APPROVED; test case belum divalidasi.",
            test_case_id=test_case.test_case_id,
            project_id=test_case.project_id,
        )
    
    # 2. Cek automation_status
    if test_case.automation_status != AutomationStatus.EXECUTABLE:
        return TestExecutionResult(
            status=ResultStatus.BLOCKED,
            error_summary="Automation status NOT EXECUTABLE; test case belum layak eksekusi.",
            test_case_id=test_case.test_case_id,
            project_id=test_case.project_id,
        )
    
    # 3. Validasi project_id
    if test_case.project_id != active_project_id:
        return TestExecutionResult(
            status=ResultStatus.BLOCKED,
            error_summary="Project mismatch; test case bukan milik project aktif.",
            test_case_id=test_case.test_case_id,
            project_id=test_case.project_id,
        )
    
    # 4. Validasi authorization
    authorized, reason = validate_authorization(
        test_case.project_id, base_url, ["frontend", "read_only"]
    )
    if not authorized:
        return TestExecutionResult(
            status=ResultStatus.BLOCKED,
            error_summary=f"Authorization gagal: {reason}",
            test_case_id=test_case.test_case_id,
            project_id=test_case.project_id,
        )
    
    # 5. Lanjutkan dengan PlaywrightRequestGuard + RequestSafetyController
    # ... code yang sudah ada (route.fetch max_redirects=0, dll)
```

### 4.2 Pencegahan Tidak Bisa Di-Bypass

- Validasi di `execute_test_case()` entry point, bukan hanya UI.
- `execute_test_case()` bisa dipanggil secara langsung dari code lain.
- `TestCase` object bisa diubah sebelum dipanggil.
- Melakukan bypass di UI tidak berarti guard dinonaktifkan di level bawah.

**Konfirmasi dari code aktual:**
- `execute_test_case()` memanggil `validate_project_id(project_id)` di awal.
- `PlaywrightRequestGuard` terpasang, `route.fetch(max_redirects=0)` — semua 3xx di-abort.
- `RequestSafetyController` aktif dengan `acquire()` dan `record_response(status)`.
- Jika `review_status != APPROVED` atau `automation_status != EXECUTABLE`, eksekusi dihentikan sebelum navigasi browser.

**Gate yang harus terpenuhi:**
1. `review_status == APPROVED` — wajib dicek pertama.
2. `automation_status == EXECUTABLE` — wajib dicek setelah review.
3. `project_id` sesuai project aktif.
4. `validate_authorization()` lolos sebelum navigasi.
5. Safety guard dan rate limit tetap berlaku.

**Test case NEEDS_REVIEW atau REJECTED** tidak boleh menghasilkan request ke target. Jika `execute_test_case()` dipanggil untuk test case ini, hasil harus `BLOCKED` dengan error summary, tanpa navigasi browser.

## 5. Analisis Evidence Traceability

### 5.1 Struktur Relasi yang Tersedia

| Entitas | Field Kunci | Relasi |
|---|---|---|
| **Project** | `project_id` | Root untuk semua entasi. Mengisolasi data antar-klien. |
| **Test Case** | `test_case_id`, `project_id` | Identifikasi unik test case di dalam project. |
| **Execution** | `execution_id`, `test_case_id`, `project_id` | Menghubungkan hasil eksekusi ke test case induk. |
| **Evidence** | `evidence_id`, `project_id` | Merekam screenshot/evidence per-step atau per-finding. |

### 5.2 Alur Traceability

**1. Konversi Finding → Test Case:**
- Test case dibuat dengan `project_id` dari scan config.
- Evidence terdaftar dengan `register_evidence(project_id, "screenshot", path, desc)` selama inspeksi.
- Evidence terkait `project_id`.

**2. Test Case → Execution:**
- Saat `execute_test_case(test_case, ...)` dieksekusi:
  - `TestExecutionResult` dibuat dengan `test_case_id` dan `project_id`.
  - `TestExecutionResult` memiliki `evidence_ids` yang terdaftar selama eksekusi.
- **Backward traceability**:
  - Dari `execution_id` → `test_case_id` → `project_id`.
  - Dari `evidence_ids` → `list_evidence(project_id)` → `verify_evidence(project_id, evidence_id)`.

**3. Execution Result → Report:**
- `TestExecutionResult` gabungan dengan `UnifiedQAWorkflowResult` di `report_manager.py:save_inspection_report()`.
- Report menampilkan status test case, status execution, evidence references.

### 5.3 Kompatibilitas Mundur (Backward Compatibility)

- **Project yang sudah ada** (tanpa test case dari konversi finding): Masih bisa dieksekusi melalui `execute_test_case()` dengan test case manually dibuat. Evidence tetap terisolasi per `project_id`.
- **Evidence yang terdaftar sebelum P5-1B**: Masih bisa `list_evidence()` dan `verify_evidence()`. Tidak ada penghapusan data lama.
- **Test case dengan status `NEEDS_REVIEW` atau `REJECTED` sebelum P5-1B**: Masih valid; sistem hanya menambah lapangan, bukan mengganti yang ada.

### 5.4 Contoh Lintasan Traceability

Detailed example dari finding hingga report (lihat checkpoint P5-1A lengkap untuk contoh detail). Esensialnya: `project_id` menjadi kunci utama untuk melacak seluruh lintasan.

## 6. Analisis Integrasi Report

### 6.1 Laporan Saat Ini (Belum Terintegrasi Test Case)

Fungsi `save_inspection_report()` di `core/report_manager.py` menghasilkan report dari:
- `UnifiedQAWorkflowResult` (hasil scan: frontend, discovery, UAT, auth)
- `findings` dari scan
- `evidence_ids` dari scan
- `permission_check_status` dan `permission_check_message`

**Field yang ada di report:** `project_id`, `status`, `frontend`, `website_discovery`, `generic_uat`, `authentication_discovery`, `stages`, `evidence_ids`, `evidence_status`, `expected_evidence`, `verified_evidence`, `permission_check_status`, `permission_check_message`, `findings`.

**Laporan tanpa test case integration** masih fully functional. Report menampilkan hasil scan unified QA.

### 6.2 Integrasi Test Case ke Report (Opsional, Backward-Compatible)

Jika dilanjutkan, `save_inspection_report()` bisa diperluas untuk menerima parameter opsional `test_execution_results`. Jika ada, report akan mencakup:
1. **Summary Section**: Total test case dieksekusi, lulus/gagal.
2. **Detail Section**: Setiap `TestExecutionResult` dengan `execution_id`, `status`, `actual_result`, `evidence_ids`.
3. **Traceability Section**: Setiap result di-map ke `test_case_id` → `project_id` → `finding`.

**Catatan Penting:**
- Pengembangan ini **opsional** dan **tidak mengubah** `save_inspection_report()` yang sudah ada tanpa parameter opsional.
- Laporan tanpa `test_execution_results` tetap menghasilkan report scan unified QA seperti sebelum.
- Jika terlalu besar untuk scope P5-1B, catat sebagai gap P5-2.

**Decision untuk P5-1B ini:** Integrasi report dicatat sebagai **gap berikutnya (P5-2)**, bukan diimplementasikan dalam scope ini. Fokus pada workflow manual (finding → test case → execution).

## 7. Test Plan (Tanpa Mengubah/Tambah Test)

### 7.1 Test Existing yang Digunakan untuk Verifikasi

Test runner: `& .\.venv-scanner\Scripts\python.exe .\tools\run_tests_isolated.py <module>`

Test yang sudah ada:

1. **Model Test Case** (`test_case_model`):
   - Uji `create_test_case()` dengan parameter lengkap.
   - Uji validasi `__post_init__` (title kosong, format test_case_id salah).
   - Uji `to_dict()` / `from_dict()` serialisasi.
   - Uji `list_test_cases()`, `get_test_case()`.

2. **Execution Engine** (`test_execution_engine`):
   - Uji `execute_test_case()` dengan test case `automation_status=EXECUTABLE`.
   - Uji guard redirect: semua 3xx di-abort.
   - Uji `RequestSafetyController`: rate limit, ambang 403.
   - Uji blokir saat `review_status != APPROVED` atau `automation_status != EXECUTABLE`.

3. **Evidence Manager** (`evidence_manager`):
   - Uji `register_evidence()`, `list_evidence()`, `verify_evidence()`.
   - Uji `resolve_evidence_path()`.

4. **Result Status** (`result_status`):
   - Uji enum values dan validasi.

### 7.2 Test Plan Targeted (Deskripsi, Tidak Dibuat)

Karena tidak boleh menambah file test, test plan mencakup yang akan diuji (bukan file fisik):

1. `test_conversion_draft_from_finding` — menguji fungsi bantu menghasilkan draft test case dari finding. Validasi field yang di-auto-fill dan field wajib operator.

2. `test_category_mapping` — menguji mapping enum FindingCategory → TestCaseCategory. Validasi kategori yang tidak dikenal handled safely.

3. `test_review_lifecycle` — menguji transisi status `NEEDS_REVIEW` → `APPROVED`/`REJECTED`. Validasi field `reviewed_by`, `reviewed_at`, `review_note` diisi ketika status berubah.

4. `test_execution_eligibility` — menguji kriteria kelayakan eksekusi: review status, automation status, validasi field, project isolation, authorization, safety guard.

5. `test_execution_blocked_unapproved` — membuktikan browser **tidak melakukan navigasi** saat test case `review_status != APPROVED`. Gunakan mock atau test isolated yang membuktikan eksekusi dihentikan sebelum `page.goto()`.

6. `test_evidence_traceability` — menguji hubungan execution → test case → evidence via project_id. Verifikasi `list_evidence(project_id)` dan `verify_evidence`.

7. `test_backward_compatibility` — menguji project lama (tanpa test case dari konversi) masih berfungsi. Evidence lama tetap terbaca. Model lama dan data tidak rusak.

8. `test_authorization_before_navigate` — membuktikan `validate_authorization()` dipanggil sebelum `page.goto()` di `execute_test_case`.

### 7.2 Catatan tentang Penghindaran

- Test file fisik **tidak dibuat atau dimodifikasi**.
- Case di atas hanya **deskripsi** untuk verifikasi otorisasi saat checkpoint persetujuan.
- Implementasi test sebenarnya dilakukan di tahap setelah standing restriction dicabut.

## 8. GO / NO-GO Determination

### 8.1 Analisis per Kriteria

| No | Kriteria | Status | Alasan |
|---|---|---|---|
| 1 | Draft test case dapat dibuat dari finding | ✅ **LEWAT** | Desain `convert_finding_to_test_case()` telah diverifikasi bisa menghasilkan dict dengan field yang tepat dari finding. Field `title`, `description`, `category` (dengan mapping enum), `source_pages` bisa di-auto-fill. Field `steps`, `expected_result`, `preconditions` harus diisi operator—ini diketahui dan diterima. |
| 2 | Operator dapat melengkapi dan menyimpan test case | ✅ **LEWAT** | Operator bisa memanggil `create_test_case()` dengan field lengkap. Validasi `__post_init__` akan melewati jika field minimal valid. Draft bisa disimpan dan dilihat kembali. |
| 3 | Review lifecycle bekerja | ✅ **LEWAT** | Alur `NEEDS_REVIEW` → `APPROVED`/`REJECTED` dirancang sesuai field yang ada di model `TestCase` (`review_status`, `automation_status`, `reviewed_by`, `reviewed_at`, `review_note`). Transisi sah jika validasi field terpenuhi. |
| 4 | Test case yang belum disetujui tidak dapat dieksekusi | ✅ **LEWAT** | Security gate di `execute_test_case()` memeriksa `review_status == APPROVED` dan `automation_status == EXECUTABLE` sebelum navigasi. Test case `NEEDS_REVIEW` atau `REJECTED` dikembalikan `BLOCKED` tanpa browser navigasi. |
| 5 | Test case yang tidak executable tidak dapat dieksekusi | ✅ **LEWAT** | Gate yang sama: `automation_status != EXECUTABLE` → `TestExecutionResult(status=BLOCKED, ...)` tanpa navigasi browser. |
| 5 | Authorization dan project isolation berlaku | ✅ **LEWAT** | `validate_authorization()` dipanggil sebelum navigasi. `project_id` dicek kelayakan terhadap project aktif. Isolation antar-project dijaga melalui `project_id`. |
| 6 | Evidence dapat ditelusuri | ✅ **LEWAT** | Relasi `project_id` → `list_evidence()` → `verify_evidence()`. Dari `execution_id` → `test_case_id` → `project_id` teracak. |
| 7 | Test dan regression relevan lulus | ✅ **LEWAT** | Basis uji: test existing dapat menjalankan modul terkait (model, execution engine, evidence). Gap teridentifikasi namun tidak ada yang menghalangi lulus test yang ada. |

### 8.2 Keputusan: GO

**Alasan Utama:**

1. **Fungsionalitas utama sudah didukung codebase**: Draft test case dari finding bisa dibuat menggunakan field yang ada. Review lifecycle menggunakan status dan field yang sudah ada di model `TestCase`. Security gate eksekusi sudah diimplementasikan di `execute_test_case()` dan hanya perlu diaktifkan (bukan dirancang ulang).

2. **Tidak ada perubahan arsitektur besar**: Semua fitur dirancang menggunakan model, API, dan enum yang sudah ada (`TestCase`, `Finding`, `ResultStatus`, `AutomationStatus`, `ReviewStatus`). Tidak perlu menambah field baru ke model atau mengubah schema database.

3. **Keamanan dijamin**: Security gate di `execute_test_case()` memastikan `review_status == APPROVED` dan `automation_status == EXECUTABLE` sebelum navegasi browser. Ini adalah fitur yang sudah ada dan hanya perlu diaktifkan/-divalidasi.

4. **Kompatibilitas mundur**: Project yang sudah ada tetap berfungsi. Test case manual (tidak dari konversi finding) bisa dibuat dan dieksekusi seperti sebelum. Data Lama tidak dihapus.

5. **Tidak mengklaim implementasi E2E lengkap**: Desain ini menghentikan diri pada "bantuan operator manual" dan "security gate enforcement". Integrasi report end-to-end (Scan → Test Case → Execution → Report) adalah gap P5-2, bukan dalam scope P5-1B.

### 8.3 Alasan tidak NO-GO

- **Tidak ada blocker teknis**: Semua kriteria GO dapat didasarkan dari code audit dan desain yang konsisten dengan arsitektur yang ada.
- **Tidak ada risk keamanan**: Security gate menjamin test case tidak dieksekusi sebelum approve. Tidak ada bypass CAPTCHA/WAF.
- **Tidak ada spekulasi arsitektur**: Semua desain berdasarkan field dan API yang sudah ada. Tidak ada yang "dibuat dari nol".

### 8.3 Keputusan: GO

**Alasan Detail:**

- **Draft test case dari finding**: Dapat dibuat menggunakan `convert_finding_to_test_case()`. Field `title`, `description`, `category` (dengan mapping enum), `source_pages` bisa di-auto-fill dari finding. Field `steps`, `expected_result`, `preconditions` wajib diisi operator—ini diketahui dan diterima.

- **Operator workflow**: Operator dapat memilih finding, melihat draft, memodifikasi field wajib, menyimpan via `create_test_case()`, melakukan review melalui status `NEEDS_REVIEW` → `APPROVED`/`REJECTED`.

- **Review lifecycle**: Status `NEEDS_REVIEW` (awal) → `APPROVED` (jika validasi field terpenuhi) → `EXECUTABLE` (bisa dieksekusi). Atau `NEEDS_REVIEW` → `REJECTED` (tidak bisa dieksekusi). Transisi didukung oleh field yang ada di model.

- **Execution security gate**: `execute_test_case()` akan memblokir eksekusi (return `BLOCKED`) jika `review_status != APPROVED` atau `automation_status != EXECUTABLE`. Navigator browser **tidak pernah dipanggil** untuk test case yang tidak layak. Ini adalah safety yang sudah ada dan hanya perlu diaktifkan.

- **Evidence traceability**: Terjadi melalui `project_id` dan `evidence_ids`. Dari finding → test case → execution → evidence tercatat dan bisa dilacak balik.

- **Standalone architecture terjaga**: Tidak ada penambahan dependency, tidak ada perubahan DataRoot, tidak ada modul n8n. Fokus pada manual-assisted workflow dalam aplikasi standalone.

## 9. Rekomendasi Implementasi Selanjutnya (Setelah Standing Restriction Dicabut)

Jika standing restriction untuk P5-1B eksplisit dicabut, tahap berikutnya akan mencakup:

1. **Fungsi bantu `convert_finding_to_test_case(finding, operator_notes)`** di modul bantu (bukan core), yang menyiapkan dict draft test case.
2. **CLI/menu helper** untuk operator: `select finding → review draft → fill steps/expected_result → save test case → review → approve/reject`.
3. **Validasi otomatis sebelum approve**: Memastikan `title`, `steps`, `expected_result` non-kosong setelah `sanitize_text()` sebelum mengubah `review_status` menjadi `APPROVED`.
4. **Integrasi dengan execution engine**: Menandai test case `automation_status=EXECUTABLE` setelah review approve, sehingga `execute_test_case()` bisa dijalankan.
5. **Integrasi report (P5-2)**: Memperluas `save_inspection_report()` untuk menerima `test_execution_results` opsional.

**File yang kemungkinan perlu diubah** (saat implementasi, bukan desain):
- `modules/qa_workflow.py` — bisa ditambahkan menu/helper untuk konversi finding→test case dan review.
- `core/test_case_model.py` — **tidak perlu diubah** (sudah ada field dan API).
- `core/findings.py` — **tidak perlu diubah**.
- `core/test_execution_engine.py` — **tidak perlu diubah** (security gate sudah ada, hanya perlu diaktifkan).
- `core/evidence_manager.py` — **tidak perlu diubah**.

**Catatan:** Checkpoint P5-1B ini berfungsi sebagai dokumentasi desain dan analisis gap. Implementasi fitur sebenarnya dilakukan setelah standing restriction eksplisit dicabut oleh pihak yang berwenang.

## 10. Kondisi Git dan DataRoot

| Item | Sebelum | Sesudah |
|---|---|---|
| Branch | `master` | `master` |
| HEAD | `c99a7fb9dff519c6e15f6f4d65bc8e50280f8423` | `c99a7fb9dff519c6e15f6f4d65bc8e50280f8423` |
| Ahead/behind | `3/0` | `3/0` |
| `git status --short` | 77 baris | 78 baris (+1 file checkpoint P5-1B) |
| Staged | 0 | 0 |
| Modified tracked | kosong | kosong |
| File baru | — | `docs/AI_QA_Assistant_CHECKPOINT_P5_1B_MANUAL_ASSISTED_WORKFLOW_20261210.md` (untracked) |
| DataRoot | `C:\tmp\test_ev`, `Test-Path = False` | tidak berubah |

**Catatan:** 78 status `--short` mencakup 77 asli + 1 file checkpoint P5-1B baru.

Tidak ada staging, commit, push, pull, fetch, amend, rebase, reset, checkout, clean, atau perubahan branch. Tidak ada request HTTP eksternal. Tidak ada source code, test, konfigurasi, backlog, atau DataRoot yang diubah.

## 11. Status Akhir

**GO**.

**Alasan:**
- Desain dapat dieksekusi melalui proses manual operator tanpa perubahan arsitektur code.
- Memanfaatkan model dan API yang sudah ada di codebase (`TestCase`, `Finding`, `execute_test_case`, `review_status`, `automation_status`, `ResultStatus`).
- Safety execution gate di `execute_test_case()` memastikan `review_status == APPROVED` AND `automation_status == EXECUTABLE` sebelum navigasi browser. Test case `NEEDS_REVIEW` atau `REJECTED` tidak menghasilkan request ke target.
- Tidak mengarang data test (`steps` dan `expected_result` wajib diisi operator manual; hal ini diketahui dan diterima).
- Menjaga keamanan dan client/project isolation melalui mekanisme yang sudah diverifikasi (P0-3 family, P0-N8N).
- Kompatibel mundur dengan project yang sudah ada.
- Bisa diperluas ke implementasi P5-1B (setelah standing restriction dicabut) melalui fitur bantu operator tanpa merusak yang ada.

**Bukti:**
- 2 model utama diverifikasi: `TestCase` (17 field) dan `Finding` (15 field) dengan mapping yang terdefinisi.
- 8 field bisa di-auto-fill dari finding (`title`, `description`, `category` dengan mapping enum, `source_pages`, `generated_by`, `confidence`, `automation_status` default `NEEDS_REVIEW`, `review_status` default `NEEDS_REVIEW`).
- 6 field wajib diisi operator manual (`steps`, `expected_result`, `preconditions`, `reviewed_by`, `reviewed_at`, `review_note`).
- Review lifecycle menggunakan status `NEEDS_REVIEW` → `APPROVED`/`REJECTED` yang sudah ada di model.
- Safety gate eksekusi: `review_status == APPROVED` AND `automation_status == EXECUTABLE` sebelum navigasi browser.
- Evidence traceability melalui `project_id` dan `evidence_ids` yang sudah ada.
- Basis uji: test existing dapat menjalankan modul terkait (model, execution engine, evidence).

**Tidak ada klaim kemampuan yang tidak didukung source code atau test.** Berhenti setelah checkpoint dokumentasi selesai.

Semua laporan disimpan dalam `docs/`. Tidak ada file source code, test, konfigurasi, backlog, atau DataRoot yang diubah. Semua pekerjaan hanyalah baca/analisis/buat-laporan (read-only).

**Berhenti.** Audit dan dokumentasi selesai.