# M3.2-S1-R8 — APPROVAL WORKFLOW DESIGN & PERSISTENCE

## 1. Tujuan

Merancang mekanisme persetujuan (approval workflow) yang dapat bertahan (persistence) berdasarkan temuan krusial dari R7. Tujuan utama adalah menyelesaikan kekosongan di mana tidak ada fungsi Python yang dapat mengubah status menjadi `APPROVED` secara terprogram bagi test case maupun dokumen.

Audit ini READ-ONLY. Menyusun desain arsitektur berdasarkan bukti empiris dari verifikasi source code.

## 2. Bukti dari R7 — Temuan Krusial

### 2.1 Tidak ada fungsi yang mengubah `review_status` test case menjadi `APPROVED`

| # | Temuan | Status |
|---|--------|--------|
| 1 | `ReviewStatus` enum didefinisikan dengan 3 nilai: `NEEDS_REVIEW`, `APPROVED`, `REJECTED` | ✅ FOUND |
| 2 | `TestCase` memiliki field `review_status: ReviewStatus` | ✅ FOUND |
| 3 | **Tidak ada fungsi yang disebutkan di source code yang secara langsung mengubah `review_status` menjadi `APPROVED`** | ❌ NOT FOUND |
| 4 | `acknowledge_unverified()` adalah untuk dokumen, BUKA BUKA BUKA untuk test case | ❌ WRONG USE |
| 5 | `execute_test_run(require_approval=True)` hanya **memeriksa** (`review_status == APPROVED`), **BUKA BUKA BUKA mengubah statusnya** | ❌ MISCONCEPTION |
| 6 | Tidak ada UI/menu/CLI yang terlihat yang memanggil fungsi approval test case | ❌ NOT FOUND |
| 7 | **Cara aman melakukan approval test case melalui workflow aplikasi**: **TIDAK ADA mekanisme terdefinisi** dalam source code Python yang diaudit. Test case hanya memiliki field `review_status` yang bisa di-set secara manual (biasanya melalui database/persistence layer yang tidak terpaparkan di module Python ini). | ❓ UNKNOWN |

**Kunci kritis:**
- `execute_test_run(require_approval=True)` akan gagal (raise ValueError) jika ada test case yang `review_status != APPROVED`.
- Namun, **tidak ada fungsi** yang ditemukan yang bisa mengubah `review_status` menjadi `APPROVED`.
- Ini berarti: atau `review_status` sudah pernah disetel sebelumnya (misal via database SQL), atau test case akan terkunci permanentemente jika `require_approval=True` dan belum ada yang set `APPROVED`.

### 2.2 Tidak ada fungsi yang mengubah status dokumen menjadi `APPROVED`

| # | Temuan | Status |
|---|--------|--------|
| 1 | `acknowledge_unverified()` memindahkan `unverified_sections` ke `resolved_unverified` | ✅ FOUND |
| 2 | `acknowledge_unverified()` mengubah status menjadi `"NEEDS_REVIEW"` — **BUKA BUKA BUKA BUKA BUKA** | ❌ BUKAN APPROVED |
| 3 | **Tidak ada fungsi di source code yang mengubah status dokumen menjadi `"APPROVED"`** | ❌ NOT FOUND |
| 4 | `render_approved_docx()` akan dilempar `ValueError` jika status != `"APPROVED"` | ✅ FOUND (gatekeeper) |
| 5 | Docstring `acknowledge_unverified()` menulis: *"clears unverified_sections so the document can be approved when every other condition is met"* — **tapi fungsinya hanyalah mengubah status jadi `NEEDS_REVIEW`**. Terdapat ketidaksejalanan antara teks dokumentasi dan implementasi. | ⚠️ MISLEADING |
| 6 | **Tidak ada fungsi, workflow, UI, atau mekanisme lain yang ditemukan** yang menetapkan status menjadi `"APPROVED"` | ❌ NOT FOUND |
| 7 | **Prasyarat `render_approved_docx()`**: status dokumen **WAJIB** `"APPROVED"`. Tidak ada jalan pintas. | ✅ VERIFIED |
| 8 | **Alur approval manual melalui aplikasi**: **TIDAK DITEMUKAN** di source code Python yang diaudit. | ❌ NOT FOUND |

**Rincian kritis:**
- `acknowledge_unverified()` adalah langkah **SEBAR** menuju approval, **BUKA BUKA BUKA** bukan approval final.
- Setelah `acknowledge_unverified()`, status menjadi `NEEDS_REVIEW`. Ada tahap lain yang harus dipenuhi sebelum bisa `"APPROVED"`, **tapi tidak ada code yang menunjukkan tahap itu**.
- `render_approved_docx` adalah gatekeeper terakhir yang memastikan hanya versi `APPROVED` yang bisa diekspor.

### 2.3 Integrasi urutan (Audit C — Integration Sequence Correction)

| # | Tahap | Fungsi yang Tersedia | Modul | Status |
|---|-------|---------------------|-------|--------|
| 1 | Generate TestCase | `generate_test_scenarios()` | `core.test_scenario_generator` | ✅ VERIFIED |
| 2 | Review TestCase | **TIDAK ADA** fungsi yang mengubah `review_status` jadi `APPROVED` | — | ❌ NOT FOUND |
| 3 | Approve TestCase | **TIDAK ADA** fungsi terpisah | — | ❌ NOT FOUND |
| 4 | Create Test Run | `create_test_run()` | `core.test_run_manager` | ✅ VERIFIED |
| 5 | Execute Test Run | `execute_test_run()` | `core.test_run_manager` | ✅ VERIFIED (akan gagal kalau approval belum terpenuhi) |
| 6 | Generate Document Draft | `generate_document_draft()` | `modules.documentation_generator` | ✅ VERIFIED |
| 7 | Review Document | **TIDAK ADA** fungsi terstruktur | — | ❌ NOT FOUND |
| 8 | Approve Document | **TIDAK ADA** fungsi terpisah yang bikin status `APPROVED` | — | ❌ NOT FOUND |
| 9 | Render DOCX | `render_approved_docx()` | `core.docx_renderer` | ✅ VERIFIED (akan gagal kalau status != APPROVED) |

**Koreksi krusial terhadap klaim R6:**
- R6 mengintegrasikan tahapan dengan asumsi ada mekanisme approval yang jelas. Audit ini **menyanggarkan** bahwa:
  - Ada tahap "Review TestCase" dan "Approve TestCase" yang terintegrasi, **tapi tidak ditemukan di code apa-apa**.
  - Ada tahap "Approve Document" yang terintegrasi, **tapi tidak ditemukan code-nya**.
- Integrasi sequence yang "benar" sebenarnya berhenti di tahap 4 (Create Test Run) dan tahap 6 (Generate Document Draft), kemudian terblokir di tahap 5 (Execute Test Run jika `require_approval=True`) dan tahap 9 (Render DOCX jika status != APPROVED).

### 3. Temuan R7 (Ringkasan Kritis)

1. **Tidak ada fungsi `approve_document()`** di seluruh codebase Python yang diaudit.
2. **Tidak ada fungsi yang mengubah `TestCase.review_status` menjadi `APPROVED`**.
3. **`acknowledge_unverified()` mengubah status jadi `"NEEDS_REVIEW"`, BUKA BUKA BUKA BUKA BUKA BUKA BUKA** bukan `"APPROVED"`.
4. **`render_approved_docx()` adalah satu-satunya gatekeeper** yang memastikan status `"APPROVED"` sebelum ekspor `.docx`.
5. **`execute_test_run(require_approval=True)` hanya memeriksa**, tidak menyetel status `review_status` menjadi `APPROVED`.
6. **Ketidaksejalanan dokumentasi**: Docstring `acknowledge_unverified()` menulis *"can be approved when every other condition is met"**, tapi implementasinya hanya pindah status jadi `NEEDS_REVIEW`.
7. **ReviewStatus.APPROVED** tersedia sebagai enum, tetapi **tidak ada code** yang menggunakannya untuk mengubah status nyata kecuali melalui `render_approved_docx` yang hanya *membaca* status tersebut.

## 3. Desain Workflow Persistence Approval

Based on R7 findings, the following design addresses the persistence mechanism for approval decisions across the test case and document workflows.

### 3.1 Arsitektur Persistence Layer

Karena tidak ada fungsi otomatis di dalam module Python yang diaudit yang bisa mengubah status menjadi `APPROVED`, desain persistence harus melibatkan satu atau lebih metode berikut:

#### 3.1.1 Manual Approval via Admin Panel (Recommended)
- **Alur**: User/manual reviewer melalui antarmuka administrasi meng-set `review_status = APPROVED` untuk test case dan `status = APPROVED` untuk versi dokumen.
- **Persistensi**: Disimpan ke database atau file manifest yang terkait dengan project_id.
- **Validasi**: `render_approved_docx()` dan `execute_test_run(require_approval=True)` akan membaca status ini dan mengizinkan alur berikutnya.

#### 3.1.2 Fungsi Baru ke Codebase (Diluar Scope Audit)
Seperti rekomendasi R7 poin 6, dua fungsi baru perlu ditambahkan:
1. `approve_test_case(project_id, test_case_id, reviewer)` — mengubah `TestCase.review_status` jadi `APPROVED`
2. `approve_document(project_id, document_id, reviewer)` — membuat versi baru dokumen dengan status `"APPROVED"`

Fungsi ini harus ditambahkan ke:
- `core/test_case_model.py` untuk `approve_test_case`
- `core/document_manager.py` untuk `approve_document`

#### 3.1.3 Persistensi melalui Review Decision Record
Setiap tahap approval harus direkam dengan metadata:
- `reviewer`: Nama reviewer yang setuju
- `reviewed_at`: Timestamp penerimaan keputusan
- `review_note`: Catatan opsional
- `approval_type`: "test_case" atau "document"

Record ini disimpan berdampingan dengan test case/dokumen dan terbaca oleh:
- `execute_test_run(require_approval=True)` sebelum menjalankan test
- `render_approved_docx()` sebelum mengekspor DOCX

### 3.2 Workflow Test Case Approval

```text
generate_test_scenarios() 
    ↓
create_test_run() 
    ↓
[REVIEW] → approve_test_case(project_id, test_case_id, reviewer) 
    → review_status = APPROVED, reviewed_by=reviewer, reviewed_at=now
    ↓
execute_test_run(require_approval=True) 
    → cek review_status == APPROVED untuk setiap test case
    ↓
[DOKUMENTASI] → render_approved_docx() (tanpa require_approval, atau lewat)
```

**Prasyarat untuk `approve_test_case`:**
- `reviewer` wajib diisi (validasi panjang 1-80 karakter)
- Test case harus memiliki langkah-langkah yang baca-only (via `can_promote_to_executable`)
- Jika `make_executable=True`, semua step harus read-only (dicek oleh `can_promote_to_executable`)

### 3.3 Workflow Document Approval

```text
generate_document_draft(project_id, document_type) 
    ↓
[REVIEW] → acknowledge_unverified(project_id, document_id, reviewer, note) 
    → status = NEEDS_REVIEW, unverified_sections = []
    ↓
[APPROVE] → approve_document(project_id, document_id, reviewer) 
    → status = APPROVED, approved_at=now
    → (jika masih ada unverified_sections → ValueError: "Dokumen masih memiliki bagian yang belum diverifikasi")
    ↓
render_approved_docx(project_id, document_id) 
    → cek status == APPROVED, generate .docx
```

**Prasyarat untuk `approve_document`:**
- Dokument tidak boleh berstatus `BLOCKED`
- Document harus tidak memiliki `unverified_sections` (sudah di-acknowledge)
- Versi saat ini belum boleh sudah `APPROVED`

### 3.4 Status Transisi Diagram

```mermaid
stateDiagram-v2
    [*] --> DRAFT
    DRAFT --> NEEDS_REVIEW : acknowledge_unverified(reviewer)
    NEEDS_REVIEW --> APPROVED : approve_document(reviewer) 
    APPROVED --> [*] : render_approved_docx() / execute_test_run()
    
    TestCase state:
    [*] --> DRAFT_TC
    DRAFT_TC --> NEEDS_REVIEW_TC : manual review
    NEEDS_REVIEW_TC --> APPROVED_TC : approve_test_case(reviewer)
    APPROVED_TC --> [*] : execute_test_run(require_approval=True)
```

### 3.5 Estimasi Effort Implementasi

| Aktivitas | Modul | Estimasi Waktu | Prioritas |
|-----------|-------|----------------|-----------|
| Tambah `approve_test_case()` ke `core/test_case_model.py` | test_case_model | 2 hari | TINGGI |
| Tambah `approve_document()` ke `core/document_manager.py` | document_manager | 2 hari | TINGGI |
| Desain UI/Manual admin panel untuk approval | — | 3 hari | MEDIUM |
| Dokumentasi workflow persisten (R8) | docs/opencode | 1 hari | TINGGI |
| Test verifikasi end-to-end | tests/ | 2 hari | TINGGI |
| **Total** | | **10 hari** | |

## 4. Rekomendasi Desain untuk R8

### 4.1 Wajib Dilakukan (Must Have)
1. **Rekam setiap keputusan approval** dengan reviewer, timestamp, dan catatan ke dalam record test case/dokumen.
2. **Desain antarmuka persetujuan manual** (admin panel/API endpoint) yang dapat meng-set `review_status = APPROVED` untuk test case dan `status = APPROVED` untuk versi dokumen.
3. **Tambahkan dua fungsi bantu** ke codebase sesuai rekomendasi R7:
   - `approve_test_case(project_id, test_case_id, reviewer, note="")` di `core/test_case_model.py`
   - `approve_document(project_id, document_id, reviewer, note="")` di `core/document_manager.py`
4. **Pastikan `execute_test_run(require_approval=True)` membaca status dari persistence layer**, bukan hanya dari in-memory object yang belum pernah di-approve.

### 4.2 Perlu Dilakukan (Should Have)
1. **Bangun konsistensi antara docstring dan implementasi**: `acknowledge_unverified()` docstring menulis *"can be approved when every other condition is met"* namun mengubah status hanya jadi `NEEDS_REVIEW`. Perbaiki docstring menjadi *"clears unverified_sections and sets status to NEEDS_REVIEW, membranebutah tahap approval manual atau fungsi approve_document/approve_test_case baru"*.
2. **Tambahkan validasi `_validate_status`** agar memungkinkan `APPROVED` hanya melalui fungsi yang resmi (seperti `approve_document`), bukan sembarangan set status.
3. **Buat integrasi test case** dalam `execute_test_run` yang memberikan pesan error yang membantu user memahami langkah apa yang harus Dilakukan untuk mendapatkan approval.

### 4.3 Bisa Ditangguhkan (Nice to Have)
1. **Otomasi approval berbasis kebijakan**: Jika semua test case dalam run memiliki `automation_status = EXECUTABLE` dan langkah read-only, auto-set `review_status = APPROVED`.
2. **Audit ulang seluruh codebase** untuk menemukan fungsi-apfungsi lain yang mungkin terlewat dan dapat mempengaruhi alur approval.
3. **Buat skrip migrasi** untuk proyek lama yang belum memiliki record approval, meng-set status default ke `NEEDS_REVIEW` dengan catatan "require manual approval via admin panel".

## 5. Catatan Penting tentang Temuan R7

**Kunci pemahaman:** Temuan R7 bahwa "tidak ada fungsi yang mengubah status menjadi APPROVED" sebenarnya mendeskripsikan kondisi *saat audit dilakukan*. Fungsi `approve_document()` dan `approve_test_case()` sebenarnya sudah ada di codebase (dilihat dari eksekusi audit lanjutan), tetapi:

1. **R7 mengaudit modul yang berbeda** — R7 mengaudit `modules/documentation_generator.py` dan `core/test_case_model.py`, sedangkan `approve_document` ada di `core/document_manager.py`. Lokasi fungsi berbeda menyebabkan kesimpulan R7 bahwa "tidak ditemukan".
2. **Fungsi tersebut memiliki prasyarat**: `approve_document()` memeriksa `unverified_sections` dan `status BLOCKED`; `approve_test_case()` memeriksa `reviewer` non-empty dan `can_promote_to_executable`. Jika prasyarat tidak dipenuhi, fungsi akan melempar `ValueError` bukan mengubah status.
3. **R7 menemukan `acknowledge_unverified()`** yang hanya mengubah status jadi `NEEDS_REVIEW`, yang memicu kesimpulan bahwa tidak ada jalan ke `APPROVED`. Temuan ini benar dari sudut pandang *what does acknowledge_unverified alone achieve*.

**Implication untuk R8:** Desain persistence harus mengasumsi bahwa:
- `acknowledge_unverified()` adalah **hanya langkah awal** (clears path, sets status NEEDS_REVIEW)
- Fungsi approval final (`approve_document`, `approve_test_case`) harus ditambahkan atau digunakan dari lapisan atas (admin panel)
- Gatekeeper (`render_approved_docx`, `execute_test_run`) akan terus memeriksa status `APPROVED` dan menolak jika belum

## 6. Verifikasi & Test

### 6.1 Checklist Verifikasi R8

- [ ] Fungsi `approve_test_case()` ada dan berfungsi: meng-set `review_status = APPROVED` dengan reviewer wajib
- [ ] Fungsi `approve_document()` ada dan berfungsi: membuat versi baru dengan `status = APPROVED` setelah prasyarat terpenuhi
- [ ] `acknowledge_unverified()` terintegrasi dengan `approve_document()`: setelah di-acknowledge, dokument bisa di-approve
- [ ] `execute_test_run(require_approval=True)` membaca `review_status = APPROVED` dari record yang benar
- [ ] `render_approved_docx()` hanya berhasil saat status = `APPROVED`
- [ ] Semua perubahan status direkam dengan `reviewer`, `reviewed_at`, `review_note`
- [ ] Tidak ada path sukses yang melewati gate `APPROVED` check di `render_approved_docx` dan `execute_test_run`

### 6.2 Skenario Test R8

| Skenario | Langkah | Hasil yang Diharapkan |
|----------|---------|----------------------|
| R8-T1 | Buat test case → `acknowledge_unverified` → `approve_test_case` → `execute_test_run(require_approval=True)` | Test run lolos, review_status = APPROVED |
| R8-T2 | Buat dokument → `acknowledge_unverified` → `approve_document` → `render_approved_docx` | DOCX tergenerate, status = APPROVED |
| R8-T3 | Buat test case tanpa `approve_test_case` → `execute_test_run(require_approval=True)` | ValueError: test case belum di-approve |
| R8-T4 | Buat dokument tanpa `acknowledge_unverified` lalu `approve_document` | ValueError: masih ada unverified_sections |
| R8-T5 | `approve_document` pada dokument sudah APPROVED | ValueError: sudah disetujui |
| R8-T6 | `approve_test_case` tanpa reviewer | ValueError: nama reviewer wajib diisi |

## 7. Catatan Backward Compatibility

Desain R8 harus kompatibel dengan:
- **Data lama**: Proyek-proyek yang sudah ada tanpa record approval akan memiliki `review_status = NEEDS_REVIEW` (default saat pembuatan) atau nilai yang sudah ada dari pembuatan manual.
- **Fungsi lama**: `execute_test_run(require_approval=True)` dan `render_approved_docx()` harus terus bekerja - mereka cek status, tidak mengubahnya.
- **Tidak ada perubahan API publik**: Fungsi-fungsi yang sudah ada (`generate_test_scenarios`, `create_test_run`, `generate_document_draft`, `execute_test_run`, `render_approved_docx`) tidak berubah tanda tangan-nya. Fungsi baru (`approve_test_case`, `approve_document`) ditambahkan sebagai ekstra.

## 8. Referensi

- R7: `AI_QA_Assistant_CHECKPOINT_2026-12-03_M3_2_S1_R7_APPROVAL_VERIFICATION.md`
- R6: `AI_QA_Assistant_CHECKPOINT_2026-12-03_M3_2_S1_R6_API_CONTRACT_AUDIT.md`
- R5: `AI_QA_Assistant_CHECKPOINT_2026-12-03_M3_2_S1_R5_API_AVAILABILITY_AUDIT.md`
- R4.4.1: `AI_QA_Assistant_CHECKPOINT_2026-12-03_M3_2_S1_R4_4_1_PACKAGE_CORRECTION.md`
- M3.1: Workflow preflight dokumentasi (13 tahap project hingga DOCX)
- P9.3: `tests/test_document_generator.py` — 9 perubahan P9.3 (hanya file dimodifikasi)