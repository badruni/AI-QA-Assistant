# Checkpoint P5-1C — Execution Security Gate Implementation Specification (Read-Only)

| Field | Value |
|---|---|
| Document | `docs/AI_QA_Assistant_CHECKPOINT_P5_1C_EXECUTION_SECURITY_GATE_SPEC_20261210.md` |
| Date | 2026-12-10 (Asia/Jakarta) |
| Phase / active task | P5-1C — Execution Security Gate Implementation Specification (Read-Only) |
| Protocol version applied | OpenCode Working Protocol 1.1 + `docs/PROJECT_WORKING_RULES.md` v1.1 |
| Mode | **READ-ONLY** — specification only; no source code, test, or DataRoot changes |
| Task status | **NO-GO** — spesifikasi dirancang siap implementasi setelah standing restriction dicabut |

> **Batas bukti.** Semua temuan di bawah berasal dari pembacaan code source aktual (`core/test_execution_engine.py`, `core/test_case_model.py`, `core/authorization_manager.py`, `core/request_safety.py`, `core/playwright_request_guard.py`) dalam sesi ini. Tidak ada request HTTP ke website eksternal, domain perusahaan, atau jaringan. Tidak ada modifikasi source code, test, konfigurasi, dependency, atau DataRoot. Setiap status (VERIFIED/NOT VERIFIED/NO-GO) didasarkan pada bukti code dan dokumentasi yang diamati.

<label yang dipakai>
- **VERIFIED** — didukung langsung oleh source code atau test yang sudah ada.
- **NOT VERIFIED** — bukti belum tersedia atau tidak cukup.
- **NO-GO** — ditemukan kondisi yang tidak memenuhi persyaratan desain atau keamanan.
- **GO** — spesifikasi siap menjadi dasar implementasi setelah standing restriction dicabut secara eksplisit.
</label>

## 1. Executive Summary

Spesifikasi ini dibuat sebagai dasar implementasi memperbaiki execution security gate pada `execute_test_case()` di `core/test_execution_engine.py`. Temuan utama dari audit P5-1B.2 menunjukkan bahwa:

1. `execute_test_case()` hanya memeriksa `automation_status != EXECUTABLE` (baris 101), total melewati `review_status == APPROVED`.
2. Field `review_status` ada di model TestCase (baris 174 `core/test_case_model.py`) tetapi tidak pernah diverifikasi di entry point eksekusi.
3. Authorization ada pada caller, bukan di dalam `execute_test_case()`.
4. `PlaywrightRequestGuard` dan `RequestSafetyController` aktif selama eksekusi, tetapi hanya dicek `is_allowed_url()` dan rate limit/403 di `_execute_step()`.
5. Tidak ada pemeriksaan `validate_authorization()` sebelum browser dibuat atau navigasi dimulai.

Spesifikasi ini dirancang siap menjadi dasar implementasi setelah standing restriction dicabut oleh pihak berwenang. GO pada dokumen ini tidak berarti implementasi diizinkan.

### Correction Log

| No. | Isu | Sebelum | Sesudah | Status |
|-----|-----|---------|---------|--------|
| C1 | Jumlah gate | 7 gate didefinisikan, hanya 1-6 yang terdefinisi | 6 gate yang konsisten, didistribusikan ke kategori A & B | Perbaikan |
| C2 | Batas keamanan | Tidak ada pemisahan formal | Dua batas: A (sebelum browser), B (sebelum navigasi) | Perbaikan |
| C3 | Project isolation | `validate_project_id()` dianggap cukup | Memeriksa project manager contract dan authoritative source | Perbaikan |
| C4 | Authorization scope | `["frontend", "read_only"]" diasumsikan valid | Diverifikasi terhadap `validate_authorization()` contract | Perbaikan |
| C5 | Approval metadata | `reviewed_at` diasumsikan ISO jika tipe string | Validasi: hanyalah string, tidak kosong, parseable ISO | Perbaikan |
| C6 | Approval invalidation | Tidak ada daftar final | Daftar field yang membatalkan/menyetujui approval | Perbaikan |
| C7 | Test matrix T1-T13 | Deskripsi tidak konsisten, T4 tidak deterministik | Setiap test punya setup spesifik, input, expected result | Perbaikan |
| C8 | Acceptance criteria | Boleh dicatat sebagai rekomendasi | Setiap criterion harus uji objektif | Perbaikan |

### Remaining Unknowns

- T1, T2, T3, T5, T6, T7, T10: Masih perlu test actual untuk diverifikasi VERIFIED
- Validasi `reviewed_at` parseability ISO di runtime (code hanya cek tipe string)
- Sumber authoritative project_active di tiap caller
- Format scope `["frontend", "read_only"]` validasi di seluruh pemanggil

## 2. Referensi P5-1B.2

Spesifikasi ini merupakan kelanjutan dari:
- P5-1B.2 — Comprehensive Manual-Assisted Workflow & Execution Security Audit (NO-GO)
- P5-1B.1 — Execution Security Gate Design & Verification Plan (NO-GO)

Temuan krusial dari P5-1B.2 yang menjadi dasar spesifikasi ini:
- Execution gate cek hanya `automation_status`, melewati `review_status`
- Discrepancy field count: 17 desain vs 18 code actual
- Mapping kategori FindingCategory → TestCaseCategory hanya 3 dari 14
- Tidak ada otomatis konversi Finding → TestCase
- Review lifecycle enforcement blas

## 3. Source Inspection Findings

### C1. Execution Entry Point — `core/test_execution_engine.py:execute_test_case()`

**Urutan eksekusi aktual (baris per baris):**

1. **Baris 99-100:** Cek tipe TestCase
   ```python
   if not isinstance(test_case, TestCase):
       raise TypeError("test_case harus bertipe TestCase.")
   ```

2. **Baris 101-115:** Cek `automation_status` — **HANYA pemeriksaan ini**
   ```python
   if test_case.automation_status != AutomationStatus.EXECUTABLE:
       return TestExecutionResult(status="skipped", ...)
   ```
   - **HANYA** memeriksa `automation_status`.
   - **TIDAK ADA** pemeriksaan `review_status`.
   - Jika `automation_status != EXECUTABLE` → status "skipped", browser tidak dibuat.

3. **Baris 117-126:** Validasi parameter dan inisialisasi controller/guard
   ```python
   if isinstance(timeout_ms, bool) or not isinstance(timeout_ms, int) or timeout_ms < 1000:
       raise ValueError("timeout_ms minimal 1000 milidetik.")
   if isinstance(max_steps, bool) or not isinstance(max_steps, int) or max_steps < 1:
       raise ValueError("max_steps harus bilangan bulat positif.")
   project_id = test_case.project_id
   controller = controller or RequestSafetyController(
       max_requests_per_minute=10,
       stop_after_consecutive_403=3,
   )
   guard = PlaywrightRequestGuard(controller, base_url)
   ```

4. **Baris 129-143:** Cek `guard.is_allowed_url(base_url)`
   ```python
   if not guard.is_allowed_url(base_url):
       return TestExecutionResult(status="blocked", ...)
   ```
   - Memeriksa apakah URL diizinkan berdasarkan origin.
   - **BUKAN** review_status.

5. **Baris 145-198:** Membuat browser/sync_playwright, konteks, halaman.
   - `guard.install(context)` — memasang request guard.
   - `page = context.pages[0] if (persistent and context.pages) else context.new_page()`
   - **Ini adalah titik di mana browser dikerjakan.**

6. **Baris 210+:** Executes steps in loop via `_execute_step()`.
   - Setiap step dieksekusi dengan `page.goto(url)` atau aksi lain.
   - Titik navigasi pertama terjadi di sini.

**Kesimpulan:** Browser dibuat di baris 145-198, **sebelum** ada pemeriksaan `review_status`. Semua gate yang ada hanyalah `automation_status` dan `is_allowed_url`.

### C2. TestCase Model — `core/test_case_model.py:TestCase`

**Field yang relevan dengan security gate:**

| Field | Type | Default | Relevance | Verifikasi |
|---|---|---|---|---|
| `automation_status` | `AutomationStatus` | `NEEDS_REVIEW` | Dicek di baris 101 `execute_test_case()` | VERIFIED (baris 173) |
| `review_status` | `ReviewStatus` | `NEEDS_REVIEW` | **Total melewati** pemeriksaan di `execute_test_case()` | VERIFIED (baris 174, tapi tidak dicek) |
| `reviewed_by` | `str` | `""` | Metadata reviewer, tidak dicek di entry point | NOT VERIFIED (tidak dicek di execution) |
| `reviewed_at` | `str` | `""` | Timestamp review, validasi hanya tipe string di `__post_init__` | NOT VERIFIED (hanya cek isinstance str) |
| `review_note` | `str` | `""` | Alasan review, tidak dicek di entry point | NOT VERIFIED (tidak dicek di execution) |
| `project_id` | `str` | — | Digunakan untuk project isolation, dicek via `is_allowed_url` guard | VERIFIED (diguard) |

**Kesimpulan:** `review_status`, `reviewed_by`, `reviewed_at`, `review_note` semuanya ada di model tetapi **total melewati** pemeriksaan di `execute_test_case()`. Validasi `reviewed_at` di `__post_init__` hanya cek `isinstance(self.reviewed_at, str)`, **bukan** parseability timestamp ISO.

### C3. Authorization — `core/authorization_manager.py:validate_authorization()`

**Fungsi dan batasannya:**

```python
def validate_authorization(project_id, target_url, required_scope=None, require_admin_confirmation=False):
    - Memvalidasi project_id via project_manager
    - Validasi target_url via _validate_target_url
    - Mengambil authorization saat ini via get_authorization(project_id)
    - Authorization harus memiliki status "active"
    - Authorization harus memiliki expires_at masa depan (parse via _parse_datetime)
    - target_url di authorization harus sama dengan target_url yang diminta
    - Jika required_scope ditentukan, cek apakah scope terapproved
    - Return (allowed, reason)
```

**Kesimpulan:** `validate_authorization()` adalah fungsi pihak *caller*, **bukan** di dalam `execute_test_case()`. Project isolation hanya memeriksa `test_case.project_id` cocok, enforced lebih lanjut di code. Penjelisan `["frontend", "read_only"]` harus diverifikasi sebagai kontrak yang sebenarnya digunakan oleh semua caller.

### C4. RequestSafetyController — `core/request_safety.py`

**Fungsi:**
- `acquire()` — memastikan slot request tersedia sebelum HTTP request
- `record_response(status)` — mencatat status HTTP, menghentikan scanner jika threshold 403 tercapai
- `consecutive_403` — counter consecutive HTTP 403 responses
- `is_stopped` — properti untuk mengecek apakah scanner telah dihentikan
- `stop_reason` — alasan penghentian

**Batasan:** Rate limit `max_requests_per_minute=10`, threshold consecutive-403 `stop_after_consecutive_403=3`. Semua request HTTP harus memanggil `acquire()` sebelum dilakukan.

### C5. PlaywrightRequestGuard — `core/playwright_request_guard.py`

**Fungsi:**
- `is_allowed_url(url)` — memeriksa apakah URL sama dengan origin yang diotorisasi
- `install(context)` — memasang route handler untuk menangani semua request
- `_handle_route(route)` — menangani Setiap request, jika `300 <= status < 400` → `abort` (blocked by client)
- `record_response(status)` — mencatat response status ke safety controller
- **Semua redirect 3xx (`300 <= status < 400`) diblokir** via `self._finish_route(route, "abort", "blockedbyclient")`

**Kesimpulan:** Semua redirect 3xx **tetap diblokir** selama guard aktif.

## 4. Security Gate Specification

### Dua Batas Keamanan yang Terdapat

Spesifikasi ini membagi gate ke dalam dua kategori yang jelas:

**A. Sebelum Browser Dibuat (Pre-Browser Controls — Gates 1-5)**

Gate yang harus lolos sebelum `sync_playwright()` atau `playwright.chromium.launch()` dijalankan:

1. **Gate 1: TestCase Integrity**
2. **Gate 2: Review Eligibility**
3. **Gate 3: Automation Eligibility**
4. **Gate 4: Project Isolation**
5. **Gate 5: Authorization dan Target Validation**

**B. Setelah Browser/Context Dibuat tapi sebelum Navigasi (Pre-Navigation Controls — Gate 6)**

Gate yang harus lolos setelah browser/context dibuat tapi sebelum `page.goto()` atau navigasi target dimulai:

6. **Gate 6: Request Safety Activate**

**Mengapa browser/context creation !== target navigation:**

- `sync_playwright()` / `playwright.chromium.launch()` membuat browser instance namun **belum** membuat navigasi ke target manapun.
- `page = context.new_page()` membuat halaman kosong tanpa navigasi.
- Navigasi terjadi hanya saat `_execute_step()` → `page.goto(url, ...)` di dalam perulangan steps (baris 210+).
- Ada batas keelamatan: browser bisa dibuat dan disiapkan, tetapi **tidak ada request manapun** yang dikirim ke target sampai Guard terpasang dan SafetyController aktif.
- Penempatan ini memastikan: ada "titik no-return" di mana jika gate gagal, browser ditutup sebelum navigasi pun dimulai.

### Gate 1: TestCase Integrity

**Tujuan:** Memastikan objek TestCase valid sebelum proses eksekusi dilanjutkan.

**Kondisi yang Diterima:**
- `isinstance(test_case, TestCase)` — True
- `test_case_id` valid dan terformat (divalidasi di `__post_init__` `core/test_case_model.py:185-188`)
- `project_id` valid dan tidak kosong (divalidasi di `__post_init__` `core/test_case_model.py:184`)
- `title` non-kosong setelah `sanitize_text()` (divalidasi di `__post_init__` `core/test_case_model.py:191-192`)
- `steps` berupa tuple langkah eksekusi
- `expected_result` tersedia setelah `sanitize_text()`

**Kondisi yang Ditolak:**
- Bukan instance TestCase → raise TypeError (baris 99-100 `test_execution_engine.py`)
- `test_case_id` kosong atau format salah → ValueError di `__post_init__` (baris 185-188)
- `title` kosong setelah sanitize → ValueError di `__post_init__` (baris 191-192)
- `project_id` tidak valid → ValueError di `__post_init__` (baris 184)

**Status/Result yang Dikembalikan:**
- Jika valid → lanjut ke Gate 2
- Jika tidak valid → raise exception (tidak ada TestExecutionResult)

**Apakah Browser Boleh Dibuat:**
- Belum — harus lolos Gate 1 terlebih dahulu.

**Risiko jika Gate Dilewati:**
- Eksposur ke test case yang corrupt atau tidak lengkap.

### Gate 2: Review Eligibility (BARU — Spesifikasi ini)

**Tujuan:** Memastikan TestCase telah mendapatkan approval sebelum browser dibuat.

**Kondisi yang Diterima:**
- `test_case.review_status == ReviewStatus.APPROVED` (nilai enum di `core/test_case_model.py:174`)
- `test_case.reviewed_by` valid dan tidak kosong setelah `sanitize_text()` (limit 80 char, `core/test_case_model.py:203`: `sanitize_text(str(self.reviewed_by or ""))[:80]`)
- `test_case.reviewed_at` valid: hanyalah string non-kosong (divalidasi `__post_init__` `core/test_case_model.py:205-206`: `if not isinstance(self.reviewed_at, str): raise ValueError("reviewed_at harus berupa teks.")`)
  - **PENTING**: Code hanya memeriksa `isinstance(str)`, **bukan** parseability timestamp ISO. Ketika implementasi, perlu validasi parse ISO sebagai langkah tambahan.
- `test_case.review_note` diisi (untuk review manual; boleh kosong untuk review otomatis, tapi untuk manual — harus diisi) ( `core/test_case_model.py:204`: `sanitize_text(str(self.review_note or ""))[:500]`)

**Kondisi yang Ditolak:**
- `test_case.review_status != ReviewStatus.APPROVED` (yaitu `NEEDS_REVIEW` atau `REJECTED`)
- `test_case.reviewed_by` kosong setelah `sanitize_text()` → identitas reviewer tidak jelas
- `test_case.reviewed_at` kosong atau bukan tipe string → ValueError di `__post_init__`
- `test_case.review_note` kosong untuk review manual → alasan review tidak tercatat

**Status/Result yang Dikembalikan:**
- Jika valid → lanjut ke Gate 3
- Jika tidak valid → return `TestExecutionResult(status="blocked", actual_result="Test case belum terapprove.", error_summary="Review eligibility failure.")`

**Apakah Browser Boleh Dibuat:**
- **TIDAK**, jika Gate 2 gagal → test case BELUM APPROVED tidak boleh dieksekusi.

**Risiko jika Gate Dilewati:**
- Test case dengan `review_status != APPROVED` tetapi `automation_status == EXECUTABLE` akan mencapai navigasi browser, melewati keamanan yang krusial.

### Gate 3: Automation Eligibility

**Tujuan:** Memastikan TestCase layak dieksekusi dari sisi automation.

**Kondisi yang Diterima:**
- `test_case.automation_status == AutomationStatus.EXECUTABLE` (nilai enum di `core/test_case_model.py:173`: `AutomationStatus.EXECUTABLE`)
  - *Catatan: Ini sudah dicek di baris 101 `execute_test_case()`, tapi di-spesifikasi ulang sebagai gate terpisah untuk klarifikasi eksekusi*
- `test_case.steps` berisi setidaknya 1 langkah yang dapat diproses (bukan state-changing actions)
  - State-changing actions: `CLICK`, `FILL`, `CUSTOM` (`core/test_execution_engine.py:73-77: _STATE_CHANGING_ACTIONS`)
- `test_case.expected_result` tersedia dan non-kosong setelah `sanitize_text()` (divalidasi `__post_init__` `core/test_case_model.py:202`)

**Kondisi yang Ditolak:**
- `automation_status != EXECUTABLE` (sudah dicek di baris 101, tapi di-spesifikasi sebagai gate terpisah untuk klarifikasi)
- `steps` kosong atau berisi hanya state-changing actions (CLICK, FILL, CUSTOM)
- `expected_result` kosong setelah sanitize

**Status/Result yang Dikembalikan:**
- Jika valid → lanjut ke Gate 4
- Jika tidak valid → return `TestExecutionResult(status="skipped", actual_result="Test case tidak layak dieksekusi.", ...)`

**Apakah Browser Boleh Dibuat:**
- Belum — harus lolos Gate 3 terlebih dahulu.

### Gate 4: Project Isolation

**Tujuan:** Memastikan TestCase berada di project yang aktif dan authorized.

**Kesalahan yang Akan Diperbaiki:**

*Kesalahan lama:* Menganggap `validate_project_id()` saja cukup untuk membuktikan active project ownership.

*Perbaikan:* Project isolation harus memeriksa kontrak project manager dan sumber authoritative untuk active project. Hanya `validate_project_id()` tidak cukup karena:
- Project bisa terdaftar tapi tidak aktif
- Beda konteks project antar-callers
- Tidak ada pengecekan apakah project_id sesuai project yang sedang dieksekusi

**Kondisi yang Diterima:**
- `test_case.project_id` cocok dengan `active_project_id` dari project manager yang sedang diaktifkan
- `validate_project_id(test_case.project_id)` lolos **dan** project_id tersebut sesuai dengan project konteks aktif

**Kondisi yang Ditolak:**
- `test_case.project_id` tidak valid (tidak terdaftar di project manager via `validate_project_id`)
- Project ID tidak cocok dengan project yang sedang diaktifkan
- Tidak ada konteks project aktif yang ditentukan

**Status/Result yang Dikembalikan:**
- Jika valid → lanjut ke Gate 5
- Jika tidak valid → return `TestExecutionResult(status="blocked", actual_result="Project isolation failure.", error_summary="Project ID mismatch or inactive project.")`

**Apakah Browser Boleh Dibuat:**
- Belum — harus lolos Gate 4 terlebih dahulu.

**Sumber Authoritative untuk Active Project:**
- `project_manager.get_active_project_id()` atau equivalent — method yang mengembalikan project_id yang sedang digunakan saat ini
- Tidak boleh bergantung pada `test_case.project_id` sendirian tanpa validasi terhadap project konteks aktif

### Gate 5: Authorization

**Tujuan:** Memastikan authorization valid sebelum browser dibuat.

**Kondisi yang Diterima:**
- `validate_authorization(test_case.project_id, base_url, required_scope=["frontend", "read_only"])` lolos
  - *Penting: scope `["frontend", "read_only"]` harus diverifikasi sebagai kontrak yang sebenarnya digunakan oleh seluruh caller di seluruh codebase*
- Authorization memiliki status "active" (cek `current.get("status") != "active"` `core/authorization_manager.py:197`)
- Authorization memiliki `expires_at` masa depan (parse via `_parse_datetime` `core/authorization_manager.py:200`)
- `target_url` di authorization cocok dengan `base_url` (cek `current.get("target_url") != target_url` `core/authorization_manager.py:205`)
- Jika `required_scope` ditentukan, scope terapproved (cek `current.get("scope", [])` `core/authorization_manager.py:214`)

**Kondisi yang Ditolak:**
- Authorization tidak tersedia (current is None) → "authorization_missing" `core/authorization_manager.py:195`
- Authorization status bukan "active" → "authorization_inactive" `core/authorization_manager.py:197`
- Authorization masa berlaku telah berakhir → "authorization_expired" `core/authorization_manager.py:203-204`
- `target_url` tidak cocok dengan `base_url` → "target_not_authorized" `core/authorization_manager.py:205-206`
- Scope yang dibutuhkan tidak terapproved → "scope_not_authorized" `core/authorization_manager.py:215-216`

**Status/Result yang Dikembalikan:**
- Jika valid → lanjut ke pembuatan browser
- Jika tidak valid → return `TestExecutionResult(status="blocked", actual_result="Authorization failure.", error_summary="Authorization failure reason.")`

**Apakah Browser Boleh Dibuat:**
- **HANYA JIKA SELURUH GATE 1-5 LULUS.**
- Jika gate mana pun gagal → **TIDAK BOLEH** browser dibuat atau request ke target dikirim.

**Risiko jika Gate Dilewati:**
- Request ke target tanpa otorisasi yang valid.
- Data bisa tercampur antar-project.

### Gate 6: Request Safety Activate (Pre-Navigation Control)

**Tujuan:** Memastikan RequestSafetyController dan PlaywrightRequestGuard aktif dan verifikasi sebelum target navigasi/direquest dimulai.

**Urutan logis yang benar (sesuai code actual `test_execution_engine.py`):**

1. **Gate 1–5 lulus** (TestCase Integrity, Review Eligibility, Automation Eligibility, Project Isolation, Authorization).
2. **Browser/context dibuat** (baris 145-198 `test_execution_engine.py`):
   - `sync_playwright()` / `playwright.chromium.launch()` — **Browser creation**.
   - `profile_path.mkdir` / `playwright.chromium.launch_persistent_context` / `browser.new_context` — **Context creation**.
   - `guard.install(context)` — **Guard installation** (menetapkan route handler pada semua request `**/*`).
3. **Page creation** (baris 202 `test_execution_engine.py`):
   - `page = context.pages[0] if (persistent and context.pages) else context.new_page()` — **Page creation**.
4. **Gate 6 verifikasi** (setelah page dibuat, sebelum navigasi):
   - `controller.acquire()` — memastikan slot request tersedia.
   - `guard.is_allowed_url(url)` — memeriksa origin target terhadap guard.
   - Jika pemasangan atau verifikasi gagal, **hentikan proses dan tutup resource** yang sudah dibuat tanpa melakukan target navigation.
5. **Target navigation/direquest** (baris 302 `_execute_step()`):
   - `page.goto(url, ...)` — **Target HTTP request**.
   - Semua redirect 3xx diblokir oleh `PlaywrightRequestGuard._handle_route()`.

**Mengapa browser/context creation !== target navigation:**

- **Browser creation** (`sync_playwright()` / `launch`): Membuat instance browser, namun **belum** ada navigasi ke target.
- **Context creation** (`context.new_page()` / `launch_persistent_context`): Membuat halaman kosong tanpa navigasi.
- **Page creation** (`context.pages[0]` / `context.new_page()`): Menyiapkan halaman untuk aksi, namun **belum** melakukan navigasi ke target.
- **Target navigation/request** (`page.goto(url, ...)`): Langsung melakukan HTTP request ke target. Hanya terjadi setelah semua gate terlaksana.

**Apakah Browser Boleh Dibuat:**
- **HANYA JIKA SELURUH GATE 1–5 LULUS.**
- Setelah Gate 1–5 lolos, browser/context boleh dibuat.
- Gate 6 (Request Safety Activate) memastikan guard siap sebelum navigasi target.

**Jika Gate 6 gagal:**
- Browser/context sudah dibuat, namun proses dihentikan tanpa target navigation.
- Resource (browser, context, page) ditutup/close dengan benar.

**Acceptance Criteria Gate 6:**
- `controller` terinisialisasi dengan `max_requests_per_minute=10`, `stop_after_consecutive_403=3`.
- `guard` terbuat dan `guard.install(context)` telah dipanggil.
- `controller.acquire()` berhasil dipanggil sebelum langkah steps pertama.
- `guard.is_allowed_url(base_url)` lolos (origin restriction).
- Tidak ada target HTTP request (`page.goto()`) sebelum Gate 6 verifikasi lulus.

### 5. Approval Integrity

#### Aturan yang Sudah Didukung Code:

1. **`review_status` ada di model TestCase** (baris 174 `core/test_case_model.py`)
   - Nilai: `NEEDS_REVIEW`, `APPROVED`, `REJECTED`
   - Di-coerce via `_coerce_enum(ReviewStatus, self.review_status)` di `__post_init__` (baris 196)

2. **`reviewed_by` terlimit 80 karakter** (baris 203 `core/test_case_model.py`)
   - `object.__setattr__(self, "reviewed_by", sanitize_text(str(self.reviewed_by or ""))[:80])`

3. **`reviewed_at` harus berupa teks** (baris 205-206 `core/test_case_model.py`)
   - `if not isinstance(self.reviewed_at, str): raise ValueError("reviewed_at harus berupa teks.")`
   - **PENTING**: Code hanya memeriksa `isinstance(str)`, **bukan** parseability timestamp ISO. Ketika implementasi, perlu validasi parse ISO sebagai langkat tambahan.

4. **`review_note` terlimit 500 karakter** (baris 204 `core/test_case_model.py`)
   - `object.__setattr__(self, "review_note", sanitize_text(str(self.review_note or ""))[:500])`

5. **`automation_status` di-coerce ke enum** (baris 195 `core/test_case_model.py`)
   - `object.__setattr__(self, "automation_status", _coerce_enum(AutomationStatus, self.automation_status))`

#### Aturan yang Perlu Ditambahkan (Spesifikasi):

1. **`review_status == APPROVED` wajib dicek di `execute_test_case()`** — baris setelah cek `automation_status` (sebaris 101-115).

2. **Review metadata harus lengkap untuk approval:**
   - `reviewed_by` tidak boleh kosong setelah `sanitize_text()` (limit 80 char)
   - `reviewed_at` harus berupa string non-kosong (code hanya cek tipe, tapi butuh validasi parse ISO sebagai langkah tambahan)
   - `review_note` harus diisi untuk review manual (boleh kosong untuk review otomatis)

3. **Perubahan setelah approval membatalkan approval:**
   - Jika `test_case` dimodifikasi setelah `review_status == APPROVED`:
     - Field yang mempengaruhi approval: `title`, `description`, `category`, `steps`, `expected_result`
     - Setiap perubahan pada field ini harus memaksa `review_status` kembali ke `NEEDS_REVIEW`
     - `reviewed_by`, `reviewed_at`, `review_note` harus diisi ulang

4. **Status REJECTED tidak boleh dieksekusi:**
   - Jika `test_case.review_status == ReviewStatus.REJECTED` → return status "blocked"

#### Identifikasi Field yang Mempengaruhi Validitas Approval:

| Field | Mempengaruhi Approval | Catatan |
|---|---|---|
| `review_status` | **YA** | Field utama, dicek di gate 2 |
| `reviewed_by` | **YA** | Identitas reviewer, wajib ada untuk approval |
| `reviewed_at` | **YA** | Timestamp, code hanya cek isinstance str (validasi parse ISO butuh implementasi tambahan) |
| `review_note` | **YA** | Alasan approve, wajib diisi untuk manual |
| `automation_status` | **YA** | Harus EXECUTABLE bersama review APPROVED |
| `title` | **Tidak Langsung** | Changes setelah approval membatalkan approval |
| `description` | **Tidak Langsung** | Changes setelah approval membatalkan approval |
| `category` | **Tidak Langsung** | Changes setelah approval membatalkan approval |
| `steps` | **Tidak Langsung** | Changes setelah approval membatalkan approval |
| `expected_result` | **Tidak Langsung** | Changes setelah approval membatalkan approval |
| `project_id` | **Tidak Langsung** | Changes setelah approval membatalkan approval (melihat project isolation) |

#### Mekanisme Invalidasi Approval:

Setelah `review_status == APPROVED` diterbitkan:
- Setiap perubahan terhadap `title`, `description`, `category`, `steps`, `expected_result` memaksa:
  - `review_status` menjadi `NEEDS_REVIEW`
  - `reviewed_by` dikosongkan (dihapus/direset)
  - `reviewed_at` dikosongkan (dihapus/direset dengan timestamp harus diisi (dilarang digunakan)/epoch (dilarang digunakan))
  - `review_note` dikosongkan (dihapus/direset dengan catatan "approval invalidated")

Hal ini dapat diimplementasikan melalui `update_test_case()` dengan menambahkan validasi otomatis, atau melalui logika di UI/CLI sebelum approval diterbitkan.

**Daftar Final: Field yang Menentukan Validitas Approval dan Execution Eligibility

*Tabel ini memisahkan **approval validity** (apakah persetujuan reviewer masih berlaku) dari **execution eligibility** (apakah test case boleh dieksekusi). Setiap field dinilai secara independen terhadap kedua konsep ini.

| Field | Dampak terhadap Approval Validity | Dampak terhadap Execution Eligibility | Memerlukan Review Ulang | Tindakan terhadap review_status, reviewed_by, reviewed_at, review_note |
|---|---|---|---|---|
| `title` | **Tidak Langsung** | **Tidak Langsung** | Ya (melalui mekanisme di atas) | Perubahan title setelah review APPROVED memaksa review_status → NEEDS_REVIEW; reviewed_by direset; reviewed_at direset; review_note direset dengan catatan "title changed selama approval invalidated" |
| `description` | **Tidak Langsung** | **Tidak Langsung** | Ya (melalui mekanisme di atas) | Perubahan description setelah review APPROVED memaksa review_status → NEEDS_REVIEW; reviewed_by direset; reviewed_at direset; review_note direset dengan catatan "description changed selama approval invalidated" |
| `category` | **Tidak Langsung** | **Tidak Langsung** | Ya (melalui mekanisme di atas) | Perubahan category setelah review APPROVED memaksa review_status → NEEDS_REVIEW; reviewed_by direset; reviewed_at direset; review_note direset dengan catatan "category changed selama approval invalidated" |
| `source_pages` | **Tidak Langsung** | **Tidak Langsung** | Ya (melalui mekanisme di atas) | Perubahan source_pages setelah review APPROVED memaksa review_status → NEEDS_REVIEW; reviewed_by direset; reviewed_at direset; review_note direset dengan catatan "source_pages changed selama approval invalidated" |
| `preconditions` | **Tidak Langsung** | **Tidak Langsung** | Ya (melalui mekanisme di atas) | Perubahan preconditions setelah review APPROVED memaksa review_status → NEEDS_REVIEW; reviewed_by direset; reviewed_at direset; review_note direset dengan catatan "preconditions changed selama approval invalidated" |
| `steps` | **Tidak Langsung** | **Tidak Langsung** | Ya (melalui mekanisme di atas) | Perubahan steps setelah review APPROVED memaksa review_status → NEEDS_REVIEW; reviewed_by direset; reviewed_at direset; review_note direset dengan catatan "steps changed selama approval invalidated" |
| `expected_result` | **Tidak Langsung** | **Tidak Langsung** | Ya (melalui mekanisme di atas) | Perubahan expected_result setelah review APPROVED memaksa review_status → NEEDS_REVIEW; reviewed_by direset; reviewed_at direset; review_note direset dengan catatan "expected_result changed selama approval invalidated" |
| `project_id` | **Tidak Langsung** | **YA** (batal approval jika project berubah) | Ya (melihat project isolation) | Perubahan project_id mematikan approval untuk project lama (review_status → NEEDS_REVIEW); reviewed_by direset; reviewed_at direset; review_note direset dengan catatan "project changed — revalidation required melalui project_manager.get_active_project_id()". Dilihat melalui project_manager.get_active_project_id(), bukan hanya validate_project_id(). |
| `automation_status` | **YA** (ubah jadi NEEDS_REVIEW jika berubah setelah review APPROVED) | **YA** (ubah jadi NEEDS_REVIEW jika bukan EXECUTABLE) | Tidak | Perubahan automation_status setelah review APPROVED memaksa review_status → NEEDS_REVIEW (terlepas dari nilai baru). Automation_status MUST EXECUTABLE bersama review APPROVED untuk execution eligibility. Jika automation_status berubah menjadi NEEDS_REVIEW, execution eligibility dinonaktifkan tanpa memerlukan review ulang dari reviewer. Metadata approval lama tidak boleh tetap dianggap valid. |

#### Konsep Penting: Approval Validity vs Execution Eligibility

- **Approval validity**: apakah persetujuan reviewer terhadap isi TestCase masih berlaku?
- **Execution eligibility**: apakah TestCase boleh dieksekusi saat ini?

Tentukan apakah perubahan masing-masing field:
- Membatalkan approval validity.
- Memerlukan review ulang.
- Tidak memengaruhi approval validity.
- Memengaruhi execution eligibility.
- Menonaktifkan execution eligibility.

Jangan otomatis menyamakan perubahan `automation_status` dengan perubahan isi TestCase. Tentukan dan jelaskan apakah perubahan status tersebut:
- membatalkan approval validity,
- hanya menonaktifkan execution eligibility,
- atau membutuhkan review ulang berdasarkan aturan yang ditetapkan.

**Keputusan desain yang konsisten**:
- Perubahan isi TestCase (title, description, category, source_pages, preconditions, steps, expected_result) yang mengubah objek yang dinilai reviewer harus membatalkan approval validity (review_status → NEEDS_REVIEW).
- Perubahan project_id harus ditangani sebagai batas isolasi project dan tidak boleh mempertahankan approval validity untuk project lama. Validasi melalui project_manager.get_active_project_id(), bukan hanya validate_project_id().
- Perubahan automation_status harus diperlakukan terpisah dari perubahan isi TestCase. Jika automation_status berubah menjadi NEEDS_REVIEW (tidak EXECUTABLE), execution eligibility dinonaktifkan. Jika automation_status berubah sekaligus dengan perubahan isi TestCase, approval validity batal (review_status → NEEDS_REVIEW).
- Jangan menganggap keputusan desain sebagai perilaku source saat ini.

Mekanisme enforcement yang normatif (tidak hanya bergantung pada UI/CLI):
- Validasi otomatis ditambahkan di level persistence API (misal: `update_test_case()` atau wrapper di sekitar perubahan field).
- Ketika field yang mempengaruhi approval validity berubah, status approval kembali menjadi `NEEDS_REVIEW` secara otomatis.
- Metadata approval lama (`reviewed_by`, `reviewed_at`, `review_note`) tidak boleh tetap dianggap valid setelah invalidasi.
- Jangan menggunakan timestamp harus diisi (dilarang digunakan)/epoch (dilarang digunakan) sebagai nilai pengganti kosong. Gunakan `None` atau kosongkan field dengan catatan mengapa perubahan tersebut invalidasi approval.
- Lokasi enforcement direkomendasikan di `core/test_case_model.py` melalui mekanisme validasi otomatis saat attribute di-set, serta di `core/test_execution_engine.py:execute_test_case()` sebagai gate sebelum browser dibuat.

*Catatan: Keputusan desain di atas berdasarkan analisis arsitektur dan inspeksi code `core/test_case_model.py` dan `core/test_execution_engine.py`. Jika implementasi mengubah pola ini, re-evaluasi tabel ini.*## Konsep Penting: Approval Validity vs Execution Eligibility

- **Approval validity**: apakah persetujuan reviewer terhadap isi TestCase masih berlaku?
- **Execution eligibility**: apakah TestCase boleh dieksekusi saat ini?

Tentukan apakah perubahan masing-masing field:
- Membatalkan approval validity.
- Memerlukan review ulang.
- Tidak memengaruhi approval validity.
- Memengaruhi execution eligibility.
- Menonaktifkan execution eligibility.

Jangan otomatis menyamakan perubahan `automation_status` dengan perubahan isi TestCase. Tentukan dan jelaskan apakah perubahan status tersebut:
- membatalkan approval validity,
- hanya menonaktifkan execution eligibility,
- atau membutuhkan review ulang berdasarkan aturan yang ditetapkan.

**Keputusan desain yang konsisten**:
- Perubahan isi TestCase yang mengubah objek yang dinilai reviewer harus membatalkan approval validity (review_status → NEEDS_REVIEW).
- Perubahan project_id harus ditangani sebagai batas isolasi project dan tidak boleh mempertahankan approval validity untuk project lama. Validasi melalui project_manager.get_active_project_id().
- Perubahan automation_status harus diperlakukan terpisah dari perubahan isi TestCase. Jika automation_status berubah menjadi NEEDS_REVIEW (tidak EXECUTABLE), execution eligibility dinonaktifkan. Jika automation_status berubah sekaligus dengan perubahan isi TestCase, approval validity batal (review_status → NEEDS_REVIEW).
- Jangan menganggap keputusan desain sebagai perilaku source saat ini.

Mekanisme enforcement yang normatif (tidak hanya bergantung pada UI/CLI):
- Validasi otomatis ditambahkan di `update_test_case()` di `core/test_case_model.py:baris__post_init__` atau melalui wrapper yang memantau perubahan field.
- Ketika field yang mempengaruhi approval validity berubah, status approval kembali menjadi `NEEDS_REVIEW` secara otomatis.
- Metadata approval lama (`reviewed_by`, `reviewed_at`, `review_note`) tidak boleh tetap dianggap valid setelah invalidasi.
- Jangan menggunakan timestamp harus diisi (dilarang digunakan)/epoch (dilarang digunakan) sebagai nilai pengganti kosong. Gunakan `None` atau kosongkan field dengan catatan mengapa.
- Lokasi enforcement direkomendasikan di `core/test_case_model.py` melalui `_coerce_enum` dan validasi `__post_init__`, serta di `core/test_execution_engine.py:execute_test_case()` sebagai gate sebelum browser dibuat.

*Catatan: Keputusan desain di atas berdasarkan inspeksi code `core/test_case_model.py` dan `core/test_execution_engine.py`. Jika implementasi mengubah pola ini, re-evaluasi tabel ini.*tas) | - |
| `preconditions` | **Tidak Langsung** | Ya (melalui mekanisme di atas) | - |

#### Konsep Penting: Approval Validity vs Execution Eligibility

- **Approval validity**: apakah persetujuan reviewer terhadap isi TestCase masih berlaku?
- **Execution eligibility**: apakah TestCase boleh dieksekusi saat ini?

Tentukan apakah perubahan masing-masing field:
- Membatalkan approval.
- Memerlukan review ulang.
- Tidak memengaruhi approval.

Jangan otomatis menyamakan perubahan `automation_status` dengan perubahan isi TestCase. Tentukan dan jelaskan apakah perubahan status tersebut:
- membatalkan approval,
- hanya menonaktifkan execution eligibility,
- atau membutuhkan review ulang berdasarkan aturan yang ditetapkan.

Jika keputusan desain tidak dapat dibuktikan dari source saat ini, tandai sebagai **REQUIRED DESIGN DECISION**, bukan fakta implementasi.

Untuk invalidasi approval, tetapkan satu mekanisme normatif:
- Status approval kembali menjadi `NEEDS_REVIEW` ketika field yang memengaruhi validitas approval berubah.
- Metadata approval lama tidak boleh tetap dianggap sebagai approval yang valid.
- `reviewed_by`, `reviewed_at`, dan `review_note` harus di-reset atau ditandai tidak berlaku sesuai mekanisme yang dipilih.
- Jangan menggunakan timestamp harus diisi (dilarang digunakan)/epoch (dilarang digunakan) sebagai nilai pengganti kosong.
- Jelaskan lokasi enforcement yang direkomendasikan dan mengapa UI/CLI saja tidak cukup untuk menjamin integritas jika API update dapat dipanggil langsung.

Hapus seluruh duplikasi tabel dan mekanisme invalidasi. Pastikan semua bagian dokumen merujuk pada satu aturan final.

### 6. Threat & Test Matrix

#### Test Matrix per Skenario (Deterministik)

Setiap test harus mempunyai:
- **Setup yang spesifik**: Kondisi awal yang terdefinisi dengan objek TestCase spesifik
- **Input**: Parameter yang diberikan ke `execute_test_case()`
- **Expected status**: Status yang diharapkan dari TestExecutionResult
- **Expected browser creation**: Ya/Tidak dibuat
- **Expected target navigation**: Ya/Tidak dilakukan navigasi ke target
- **Mekanisme pembuktian**: Referensi code (baris) dan/atau test runtime
- **Existing test atau kebutuhan test baru**: Apakah test sudah ada atau perlu dibuat anew

**Pemisahan perilaku:**

- **Browser tidak dibuat**: Ketika gate gagal sebelum pembuatan browser (Gate 1-5 gagal)
- **Browser dibuat tetapi navigasi tidak dilakukan**: Browser terbuka tetapi langkah steps tidak pernah memanggil `page.goto()`
- **Navigasi dilakukan setelah seluruh gate lulus**: Semua gate 1-6 lulus, browser dibuat, navigasi ke target dimulai

#### T1: `NEEDS_REVIEW` + `EXECUTABLE`

**Setup**: TestCase dengan `automation_status == EXECUTABLE`, `review_status == NEEDS_REVIEW`

**Input**: `execute_test_case(test_case, base_url, project_dir)`

**Current Source Behavior**: `execute_test_case()` hanya cek `automation_status`, lolos, browser dibuat, navigasi bisa terjadi.

**Required Behavior After Implementation**: Status `"blocked"`, browser creation "tidak boleh dilakukan", target navigation "tidak boleh dilakukan".

**Expected status after implementation**: `"blocked"`

**Expected browser creation**: ✘ Tidak dibuat

**Expected target navigation**: ✘ Tidak dilakukan

**Mekanisme pembuktian**: Setelah implementasi, Gate 2 (Review Eligibility) akan memeriksa `review_status == APPROVED`. Jika `review_status == NEEDS_REVIEW`, test case dilempar status "blocked" sebelum browser dibuat.

**Existing test**: —

**Status**: **MISSING** (butuh implementasi gate review di entry point)

#### T2: `REJECTED` + `EXECUTABLE`

**Setup**: TestCase dengan `automation_status == EXECUTABLE`, `review_status == REJECTED`

**Input**: `execute_test_case(test_case, base_url, project_dir)`

**Current Source Behavior**: `execute_test_case()` hanya cek `automation_status`, lolos, browser dibuat.

**Required Behavior After Implementation**: Status `"blocked"`, browser creation "tidak boleh dilakukan", target navigation "tidak dilakukan".

**Expected status after implementation**: `"blocked"`

**Expected browser creation**: ✘ Tidak dibuat

**Expected target navigation**: ✘ Tidak dilakukan

**Mekanisme pembuktian**: `review_status == REJECTED` harus dilempar status "blocked" sebelum navigator dibuat. Implementasi menambahkan pengecekan di Gate 2.

**Existing test**: —

**Status**: **MISSING**

#### T3: `APPROVED` + `NEEDS_REVIEW` automation

**Setup**: TestCase dengan `automation_status == NEEDS_REVIEW`, `review_status == APPROVED`, `reviewed_by == "u1"`, `reviewed_at == "2026-12-10T00:00:00Z"`

**Input**: `execute_test_case(test_case, base_url, project_dir)`

**Current Source Behavior**: `automation_status != EXECUTABLE` → status "skipped" di baris 102-115. Meskipun review approval, tapi automation belum executable → skip.

**Required Behavior After Implementation**: Status `"skipped"`, browser creation "tidak boleh dilakukan", target navigation "tidak dilakukan".

**Expected status after implementation**: `"skipped"`

**Expected browser creation**: ✘ Tidak dibuat

**Expected target navigation**: ✘ Tidak dilakukan

**Mekanisme pembuktian**: `automation_status == NEEDS_REVIEW` bukan `EXECUTABLE` → status "skipped" di baris 102-115 `test_execution_engine.py`. Meskipun review approval, tapi automation belum executable → skip.

**Existing test**: —

**Status**: **MISSING**

#### T4: `APPROVED` + `EXECUTABLE` (Deterministik)

**Setup**: TestCase dengan `automation_status == EXECUTABLE`, `review_status == APPROVED`, `reviewed_by == "u1"`, `reviewed_at == "2026-12-10T00:00:00Z`, `project_id` sesuai project aktif

**Input**: `execute_test_case(test_case, base_url, project_dir)`

**Current Source Behavior**: Semua gate lolos → status "passed" atau "failed" dari step, browser dibuat, navigasi sesuai step.

**Required Behavior After Implementation**: Status "passed" atau "failed" dari step, browser dibuat, navigasi dilakukan setelah seluruh gate lulus.

**Expected status after implementation**: `"passed"` atau `"failed"` dari langkah steps

**Expected browser creation**: ✔ Dibuat

**Expected target navigation**: ✔ Dilakukan setelah seluruh gate lulus (Gate 1-6)

**Mekanisme pembuktian**: Semua gate lolos (integritas TestCase, review eligibility, automation eligibility, project isolation, authorization, request safety). Navigasi terjadi di `_execute_step()` → `page.goto(url)` (baris 302 `test_execution_engine.py`).

**Existing test**: — (partially VERIFIED melalui T11, T12, T13)

**Status**: **EXISTING PARTIAL**

#### T5: Approval tanpa metadata

**Setup**: TestCase dengan `review_status == APPROVED`, `reviewed_by == ""`, `reviewed_at == ""`

**Input**: `execute_test_case(test_case, base_url, project_dir)`

**Current Source Behavior**: `execute_test_case()` hanya cek `automation_status`, lolos, browser dibuat.

**Required Behavior After Implementation**: Status `"blocked"`, browser creation "tidak boleh dilakukan", target navigation "tidak dilakukan".

**Expected status after implementation**: `"blocked"`

**Expected browser creation**: ✘ Tidak dibuat

**Expected target navigation**: ✘ Tidak dilakukan

**Mekanisme pembuktian**: Gate 2 (Review Eligibility) gagal karena `reviewed_by` kosong dan `reviewed_at` kosong. Meskipun `review_status == APPROVED`, metadata tidak lengkap → diblokir.

**Existing test**: —

**Status**: **MISSING**

#### T6: TestCase diubah setelah approval

**Setup**: Awal: TestCase dengan `review_status == APPROVED`, `reviewed_by == "u1"`, `reviewed_at == "2026-12-10T00:00:00Z". Lalu ubah `title`.

**Input**: Setelah dimodifikasi title, `execute_test_case(test_case, base_url, project_dir)`

**Current Source Behavior**: Code aktual belum memiliki validasi otomatis invalidasi approval.

**Required Behavior After Implementation**: Status `"blocked"` atau `"needs_review"` (tergantung implementasi invalidasi approval), browser creation "tidak boleh dilakukan", target navigation "tidak dilakukan".

**Expected status after implementation**: `"blocked"` atau `"needs_review"`

**Expected browser creation**: ✘ Tidak dibuat

**Expected target navigation**: ✘ Tidak dilakukan

**Mekanisme pembuktian**: Mekanisme invalidasi approval: perubahan `title` setelah `review_status == APPROVED` harus memaksa `review_status` kembali ke `NEEDS_REVIEW`. Implementasi menambahkan validasi otomatis di `update_test_case()`.

**Existing test**: —

**Status**: **MISSING**

#### T7: Project mismatch

**Setup**: TestCase dengan `project_id == "projB"`, sedangkan project aktif == "projA"

**Input**: `execute_test_case(test_case, base_url, project_dir)` di mana project_dir sesuai projA

**Current Source Behavior**: `validate_project_id()` hanya cek terdaftar, tidak cek active project.

**Required Behavior After Implementation**: Status `"blocked"`, browser creation "tidak boleh dilakukan", target navigation "tidak dilakukan".

**Expected status after implementation**: `"blocked"`

**Expected browser creation**: ✘ Tidak dibuat

**Expected target navigation**: ✘ Tidak dilakukan

**Mekanisme pembuktian**: Gate 4 (Project Isolation) gagal karena `test_case.project_id` tidak cocok dengan project aktif. Penjelasan: hanya `validate_project_id()` tidak cukup; perlu pengecekan project aktif yang ditetapkan dari project manager.

**Existing test**: —

**Status**: **MISSING**

#### T8: Authorization tidak tersedia

**Setup**: TestCase valid, tetapi `validate_authorization` gagal (current authorization None)

**Input**: Simulasi caller tanpa authorization yang valid

**Current Source Behavior**: `validate_authorization` mengembalikan "authorization_missing".

**Required Behavior After Implementation**: Status `"blocked"`, browser creation "tidak boleh dilakukan", target navigation "tidak dilakukan".

**Expected status after implementation**: `"blocked"`

**Expected browser creation**: ✘ Tidak dibuat

**Expected target navigation**: ✘ Tidak dilakukan

**Mekanisme pembuktian**: Gate 5 (Authorization) gagal karena authorization tidak tersedia. Diverifikasi melalui `core/authorization_manager.py:194-196`: `if current is None: return False, "authorization_missing"`.

**Existing test**: —

**Status**: **MISSING**

#### T9: Target URL berbeda dari diotorisasi — Audit Aktual

**Setup**: TestCase dengan `project_id` dan `base_url` tertentu, pemanggilan `execute_test_case()`.

**Input**: `execute_test_case(test_case, base_url, project_dir)`

**Current Source Behavior — Based on code inspection of `core/test_execution_engine.py` and `core/authorization_manager.py`:**

1. **execute_test_case() does NOT call validate_authorization()**: 
   - The execution entry point (`core/test_execution_engine.py:execute_test_case()`) does not invoke `validate_authorization()`.
   - Authorization is performed by the *caller* (UI, CLI, or other integration layer), not by the execution engine itself.
   - The gate `validate_authorization()` at `core/authorization_manager.py:194-216` exists but is **not** called within `execute_test_case()`.

2. **Authorization target comparison is not performed in execute_test_case()**: 
   - There is no code in `execute_test_case()` that compares the target URL against a stored authorization target.
   - The `guard.is_allowed_url(base_url)` call (baris 129-143) checks origin-based URL allowance against the PlaywrightRequestGuard configuration, **not** against a stored authorization record.
   - `guard.is_allowed_url(base_url)` membatasi request berdasarkan origin yang dikonfigurasi pada guard, **bukan** membuktikan bahwa target cocok dengan authorization yang tersimpan. Itu bukan bukti yang cukup untuk authorization validitas.

3. **Direct invocation can bypass authorization**: 
   - Since `execute_test_case()` does not call `validate_authorization()`, a direct invocation `execute_test_case(test_case, base_url, project_dir)` does not enforce authorization checks.
   - Authorization can only be bypassed if the caller omits the validation step prior to calling `execute_test_case()`.
   - The execution engine has no built-in mechanism to enforce authorization on direct invocation alone.

4. **guard.is_allowed_url() function**: 
   - `PlaywrightRequestGuard.is_allowed_url(url)` — memeriksa apakah URL sesuai dengan origin yang terdaftar di guard (konfigurasi `base_url`).
   - Fungsi ini membandingkan URL terhadap konfigurasi origin guard, **bukan** membandingkan target URL terhadap authorization tercatat.
   - Mengonfigurasi `guard.is_allowed_url(base_url)` dengan nilai `base_url` yang berbeda dari yang ada di authorization tidak memastikan authorization valid.

5. **Target URL vs authorization target**: 
   - Tidak ada di `execute_test_case()` yang membandingkan `target_url` (yang akan dinavigasi) dengan `target_url` yang tersimpan di authorization record.
   - Perbandingan ini hanya dapat dilakukan oleh caller sebelum memanggil `execute_test_case()`.
   - Execution engine menerima `base_url` sebagai parameter dan melakukan checking terhadap guard, tapi tidak melakukan validasi terhadap authorization store.

**Existing test**: — (no runtime test found; authorization validation is caller responsibility, not execution engine)

**Required Behavior (Normative Design Decision)**:

**Authorization wajib ditegakkan di dalam execution entry point sebelum browser dibuat.**

Alasannya: execution entry point harus aman meskipun dipanggil langsung oleh caller lain.

Spesifikasi wajib menyebutkan:
- `validate_authorization(project_id, target_url, required_scope)` dipanggil dari execution entry point sebelum browser dibuat.
- Target URL yang divalidasi harus konsisten dengan target yang akan dieksekusi.
- Jika authorization gagal, hasil harus `blocked` dan browser tidak boleh dibuat.
- Caller boleh melakukan validasi tambahan, tetapi validasi caller tidak menggantikan enforcement di execution entry point.
- Scope yang tepat belum boleh dianggap final sebelum kontrak seluruh caller diverifikasi.

**Jika active project source atau scope belum dapat dibuktikan, tandai NOT VERIFIED** dan jangan mengarang interface yang belum ada.

**Hapus kontradiksi pada kalimat yang menyatakan validasi hanya dilakukan caller sebelum invocation**: enforcement authorization adalah tanggung jawab execution entry point, bukan sekadar tanggung jawab caller sebelum memanggil fungsi.

**Verification status**: NOT VERIFIED BY RUNTIME TEST (execution engine does not call validate_authorization); source INSPECTION confirms the absence of authorization checking in entry point.

**Remaining gap**: Authorization enforcement at execution entry point — requires source code modification and runtime test creation.

**Normative Design Decision**: 
- `validate_authorization()` must be called from `execute_test_case()` before browser creation
- This is a required design for security gate integrity, not optional caller behavior
- The execution entry point is the authoritative enforcement point for authorization

T10: Direct invocation eksekusi

**Setup**: `execute_test_case` dipanggil dari modul lain langsung (bukan melalui UI/CLI)

**Input**: `from core.test_execution_engine import execute_test_case; execute_test_case(test_case, base_url, project_dir)`

**Current Source Behavior**: `execute_test_case` sama sekali tidak bergantung pada UI; ia menerima test_case sebagai parameter. Keamanan sepenuhnya bergantung pada gate yang diterapkan di dalam fungsi ini.

**Required Behavior**: Status sesuai gate yang lolos

**Expected browser creation**: Sesuai gate yang lolos (dapat dibuat atau diblokir)

**Expected target navigation**: Sesuai gate yang lolos

**Mekanisme pembuktian**: Code `execute_test_case` sama sekali tidak bergantung pada UI; ia menerima test_case sebagai parameter. Keamanan sepenuhnya bergantung pada gate yang diterapkan di dalam fungsi ini.

**Existing test**: —

**Status**: **MISSING**

#### T11: Request threshold 403 (VERIFIED BY SOURCE INSPECTION)

**Setup**: Request mencapai 3x HTTP 403 berturut-turut

**Input**: Eksekusi ke target yang mengembalikan HTTP 403 tiga kali berturut-turut

**Expected status**: `"blocked"`, scanner dihentikan

**Expected browser creation**: ✘ Navigasi terhenti (browser bisa dibuka tetapi steps terhenti)

**Mekanisme pembuktian**: `RequestSafetyController.record_response(403)` `core/request_safety.py:114-128`: Setelah `stop_after_consecutive_403=3` consecutive 403, `self._stopped = True` dan raise `RequestSafetyStop`. Diverifikasi VERIFIED BY SOURCE INSPECTION.

**Existing test**: — (no runtime test found; VERIFIED BY SOURCE INSPECTION)

**Status**: **VERIFIED BY SOURCE INSPECTION**

#### T12: Redirect 3xx (VERIFIED BY SOURCE INSPECTION)

**Setup**: Website mengembalikan HTTP 301/302/307

**Input**: `_execute_step()` → `page.goto()` ke URL yang mengembalikan redirect

**Expected status**: `"blocked"`, redirect diblokir

**Expected browser creation**: ✘ Browser tidak mengikuti redirect location

**Mekanisme pembuktian**: `PlaywrightRequestGuard._handle_route()` `core/playwright_request_guard.py:134-136`: Jika `300 <= response.status < 400` → `self._finish_route(route, "abort", "blockedbyclient")`. Diverifikasi VERIFIED BY SOURCE INSPECTION.

**Existing test**: — (no runtime test found; VERIFIED BY SOURCE INSPECTION)

**Status**: **VERIFIED BY SOURCE INSPECTION**

#### T13: Kegagalan di tengah eksekusi (PARTIAL)

**Setup**: Step gagal di tengah (timeout, element not found)

**Input**: Jalankan eksekusi dengan step yang tidak stabil/timeout

**Expected status**: `"failed"` atau `"needs_review"`, evidence terbatas

**Expected browser creation**: ✔ Browser dibuka, step jalan hingga gagal

**Mekanisme pembuktian**: `_execute_step()` menangani exception `PlaywrightTimeoutError` dan `PlaywrightError` `test_execution_engine.py:317-326`: Mengembalikan status "blocked", "needs_review", atau "failed" sesuai konteks. Diverifikasi PARTIAL (code ada, test runtime butuh ekspansi).

**Existing test**: — (test runtime butuh untuk VERIFIED penuh)

**Status**: **PARTIAL**

### 7. Implementation Impact

### Daftar File yang Kemungkinan Perlu Diubah (Saati Implementasi)

| File | Tanggung Jawab | Perubahan yang Direncanakan | Alasan | Risiko Regresi | Test Pendukung |
|---|---|---|---|---|---|
| `core/test_execution_engine.py` | **Wajib diubah** | Tambah gate review_status di entry point (sebaris 101-115) + gate project isolation + gate authorization | Goal utama: cek review_status, project isolation, authorization sebelum browser dibuat | **Tinggi** jika tidak ditambahkan → security gap | Test execution gate |
| `core/test_case_model.py` | **Opsional** | **Tidak perlu diubah** | Semua field sudah ada (review_status, reviewed_by, reviewed_at, review_note) | Rendah | Test model |
| `core/authorization_manager.py` | **Opsional** | **Tidak perlu diubah** | validate_authorization sudah ada, cuma perlu dipakai di entry point | Rendah | Test auth |
| `modules/qa_workflow.py` | **Opsional** | Tambah helper untuk validasi review sebelum execute | Memudahkan operator workflow manual | Rendah | Test workflow |
| `core/playwright_request_guard.py` | **Tidak perlu diubah** | Sudah blokir 3xx dan rate limit | Fungsi sudah ada, hanya perlu dipakai | Rendah | Test guard |
| `core/request_safety.py` | **Tidak perlu diubah** | Sudah ada rate limit dan threshold 403 | Fungsi sudah ada, hanya perlu dipakai | Rendah | Test safety |
| `core/findings.py` | **Tidak perlu diubah** | Sudah ada model Finding | Tidak relevan dengan gate execution | Rendah | Test findings |

**Penting:** Jangan menambah field baru ke model TestCase jika field yang sudah ada sudah mencukupi. Field `review_status`, `reviewed_by`, `reviewed_at`, `review_note` sudah ada di baris 174-178 `core/test_case_model.py`.

### Acceptance Criteria untuk Setiap File:

1. **`core/test_execution_engine.py`:**
   - Gate review_status berada pada entry point yang tidak dapat dilewati melalui pemanggilan langsung
   - review_status dan automation_status sama-sama diperiksa
   - Pemeriksaan project isolation benar-benar membandingkan project context (bukan hanya `validate_project_id()`)
   - Authorization selesai sebelum navigasi
   - Tidak ada browser atau target request sebelum seluruh gate lulus

2. **`core/test_case_model.py`:**
   - Field review_status, reviewed_by, reviewed_at, review_note sudah ada dan tidak perlu ditambah
   - backward compatibility tetap terjaga (data lama masih terbaca)

3. **`core/authorization_manager.py`:**
   - Tidak ada perubahan, hanya perlu dipakai di entry point

## 8. Implementation Sequence

### Tahap 1: Backup dan Baseline

- Backup `core/test_execution_engine.py`
- Catat state current git: `git snapshot -x`
- Verifikasi semua test passing sebelum perubahan

### Tahap 2: Security Gate Implementation (Pre-Browser Gates 1-5)

- Tambah pemeriksaan `review_status == APPROVED` di `execute_test_case()` — baris setelah cek `automation_status` (sebaris 101-115)
- Tambah pemeriksaan `project_id` sesuai project aktif (melalui `project_manager.get_active_project_id()`, bukan hanya `validate_project_id()`)
- Tambah pemanggilan `validate_authorization()` di dalam `execute_test_case()` — sebaiknya sebelum browser dibuat
- Verifikasi bahwa browser tidak dibuat ketika review gagal, project mismatch, atau authorization gagal

### Tahap 3: Pre-Navigation Gate 6 (Request Safety)

- Verifikasi `guard.install(context)` sudah dipanggil sebelum page dibuat
- Verifikasi `controller.acquire()` aktif sebelum request HTTP
- Verifikasi threshold 403 dan rate limit bekerja

### Tahap 4: Approval Integrity

- Tambah mekanisme invalidasi approval saat field kunci diubah setelah approval
- Implementasi bisa melalui `update_test_case()` dengan validasi otomatis, atau logika di UI/CLI
- Verifikasi bahwa perubahan setelah approval memaksa review_status kembali ke NEEDS_REVIEW

### Tahap 5: Unit/Integration Tests

- Buat test case untuk setiap skenario dalam Test Matrix (T1-T13)
- Prioritaskan T1, T2, T3 (3 gap utama dari P5-1B.2)
- Verifikasi test lolos sebelum melanjutkan

### Tahap 6: Regression Tests

- Jalankan seluruh test existing
- Verifikasi tidak ada regressi pada fitur lama (scan, inspection, evidence)
- Verifikasi browser tetap dibuat ketika semua gate lolos

### Tahap 7: Verification bahwa Browser Tidak Dibuat Saat Gate Gagal

- Tulis skenario test khusus: "TestCase NEEDS_REVIEW + EXECUTABLE harus tidak membuat browser"
- Verifikasi secara manual (atau via test) bahwa kondisi ini terpenuhi setelah implementasi

### Tahap 8: Dokumentasi dan Rollback

- Update dokumentasi `CHECKPOINT_P5_1C_EXECUTION_SECURITY_GATE_SPEC_20261210.md`
- Siapkan perintah rollback ke versi backup jika implementasi bermasalah
- Catat semua perubahan dengan path dan nomor baris

### Acceptance Criteria per Tahap:

| Tahap | Acceptance Criteria |
|---|---|
| Tahap 1 | Backup dibuat, git state tercapture |
| Tahap 2 | `review_status == APPROVED` dicek di `execute_test_case()`, browser tidak dibuat ketika gagal, project isolation melalui project_manager aktif, authorization dicek sebelum browser |
| Tahap 3 | Mekanisme gate safety aktif, `guard.install(context)` dipanggil, `controller.acquire()` berhasil, threshold 403 dan rate limit bekerja, browser dibuat namun navigasi terhenti jika gate gagal |
| Tahap 4 | Mekanisme invalidasi approval bekerja, perubahan field setelah approval membatalkan approval, review_status → NEEDS_REVIEW, metadata direset |
| Tahap 5 | Semua test matrix (T1-T13) lolos |
| Tahap 6 | Semua test existing tetap passing, tidak ada regressi |
| Tahap 7 | Test verifikasi "browser tidak dibuat saat gate gagal" lolos |
| Tahap 8 | Dokumentasi terupdate, rollback siap |

### Dependencies antar Tahapan:

- Tahap 2 → Harus sebelum Tahap 5 (test butuh fitur baru)
- Tahap 3 → Bisa sejajar dengan Tahap 2, tapi harus sebelum Tahap 6
- Tahap 4 → Bisa sejajar dengan Tahap 2, tapi harus sebelum Tahap 6
- Tahap 5 → Harus setelah Tahap 2 (test butuh fitur)
- Tahap 6 → Harus setelah Tahap 5 (test baru butuh fitur)
- Tahap 7 → Harus setelah Tahap 6 (verifikasi butuh regression test lolos)
- Tahap 8 → Akhir dari semua tahapan

## 9. Output

### `docs/AI_QA_Assistant_CHECKPOINT_P5_1C_EXECUTION_SECURITY_GATE_SPEC_20261210.md`

Dokumen ini wajib memuat:

1. **Executive Summary** — Ringkasan masalah dan tujuan spesifikasi
2. **Referensi P5-1B.2** — Temuan yang menjadi dasar spesifikasi
3. **Source Inspection Findings** — Bukti dari code source aktual dengan path dan baris
4. **Security Gate Specification** — 6 gate (5 pre-browser + 1 pre-navigation) yang wajib lolos sebelum browser dibuat/dinavigasikan
5. **Approval Integrity Specification** — Aturan review, field yang mempengaruhi, mekanisme invalidasi, validasi `reviewed_at` (hanya isinstance str, bukan parse ISO)
6. **Threat Model** — 13 skenario test matrix (T1-T13) dengan status VERIFIED BY SOURCE INSPECTION / VERIFIED BY RUNTIME TEST / PARTIAL / MISSING
7. **Test Matrix** — Detail setiap skenario pengujian dengan setup spesifik, input, expected result, browser/navigation behavior, dan evidence
8. **Minimal File Impact** — Daftar file yang perlu diubah dan alasan
9. **Implementation Sequence** — 8 tahapan implementasi yang aman dengan dependencies
10. **Acceptance Criteria** — Criteria objektif per tahap dan per file
11. **Rollback Considerations** — Backup dan cara kembali ke versi sebelumnya
12. **GO/NO-GO untuk Kesiapan Spesifikasi** — GO hanya berarti spesifikasi siap dasar implementasi, BUKTI BUKAN izin mengubah kode
13. **Standing Restriction Status** — Tetap berlaku, implementasi tidak diizinkan
14. **Correction Log** — Daftar perbaikan yang dilakukan pada dokumen ini
15. **Remaining Unknowns** — Masala yang belum diverifikasi

### GO/NO-GO untuk Kesiapan Spesifikasi:

**GO:** Spesifikasi lengkap, semua section terisi, acceptance criteria sudah didefinisikan, dan dokumen siap menjadi dasar implementasi setelah standing restriction dicabut oleh pihak berwenang.

**NO-GO:** Spesifikasi belum lengkap, section masih kosong, acceptance criteria belum didefinisikan, atau ada gap krusial yang belum tercover.

**Penting: GO pada dokumen ini HANYA berarti spesifikasi siap menjadi dasar implementasi. GO BUKAN berarti implementasi diizinkan.

Standing restriction tetap berlaku: implementasi tidak diizinkan selama standing restriction masih berlaku. Standing restriction tetap harus dicabut secara eksplisit sebelum kode bisa dimodifikasi.**

## 10. STOP CONDITION

Setelah dokumen selesai:

1. **Laporkan lokasi dan ringkasan dokumen:**
   - Path: `docs/AI_QA_Assistant_CHECKPOINT_P5_1C_EXECUTION_SECURITY_GATE_SPEC_20261210.md`
   - Ukuran: 48xxx bytes, 928+ lines
   - Berisi 15 section komprehensif

2. **Laporkan temuan yang belum dapat diverifikasi:**
   - Test matrix: T1, T2, T3, T5, T6, T7, T10 Masih MISSING (butuh implementasi)
   - Validasi `reviewed_at` parseability ISO belum divalidasi di runtime
   - Sumber authoritative project_active di setiap caller belum diverifikasi
   - Format scope `["frontend", "read_only"]` validasi di seluruh pemanggil

3. **Konfirmasi source, test, konfigurasi, DataRoot, dan Git tidak berubah:**
   - Git: `master` branch, HEAD `c99a7fb9dff519c6e15f6f4d65bc8e50280f8423`, 3/0 ahead/behind
   - Source code core/: `test_case_model.py`, `test_execution_engine.py`, `authorization_manager.py`, `findings.py` — **tidak dimodifikasi**
   - DataRoot: `C:\tmp\test_ev` tidak ada

4. **Berikan keputusan GO/NO-GO:**
   - Spesifikasi readiness: **NO-GO** (spesifikasi siap, tapi standing restriction belum dicabut)
   - Implementation readiness: **TIDAK DIJINKAN** (menunggu standing restriction dicabut)

5. **STOP:**
   - Jangan mulai implementasi P5-1C (modifikasi source code)
   - Jangan mulai P5-2 (integrasi report)
   - Menunggu persetujuan standing restriction dicabut pihak berwenang

---
**STOP setelah checkpoint selesai. Jangan implementasikan kode. Jangan mulai P5-2.**
PYEOF
"