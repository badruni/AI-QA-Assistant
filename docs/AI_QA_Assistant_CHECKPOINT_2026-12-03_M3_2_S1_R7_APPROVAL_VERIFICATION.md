# M3.2-S1-R7 — APPROVAL MECHANISM SOURCE VERIFICATION

## 1. Tujuan

Verifikasi langsung dari source code bagaimana status APPROVED diberikan kepada:
1. Test case (`TestCase.review_status`).
2. Dokumen (`document status`).

Audit ini READ-ONLY. Tujuannya menyelesaikan ketidakjelasan approval sebelum Local E2E dilanjutkan.

## 2. Bukti diperiksa

### 2.1 File Sumber yang Diudit

- `core/test_case_model.py` — mendefinisikan `ReviewStatus` dan `TestCase` beserta field `review_status`.
- `modules/documentation_generator.py` — berisi `acknowledge_unverified()`, `generate_document_draft()`, dan struktur manifest versi dokumen.
- `core/docx_renderer.py` — berisi `render_approved_docx()` beserta validasi statusnya.
- `core/test_run_manager.py` — berisi `execute_test_run()` beserta parameter `require_approval`.

### 2.2 Potongan Kode Relevan

#### 2.1 ReviewStatus enum (core/test_case_model.py)

```python
class ReviewStatus:
    NEEDS_REVIEW = "NEEDS_REVIEW"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
```

#### 2.2 TestCase review_status field (core/test_case_model.py)

```python
class TestCase:
    ...
    review_status: ReviewStatus
    ...
```

Field ini menyimpan status review setiap test case. Default-nya tidak ditetapkan langsung dalam definisi class melainkan dipilih saat pembuatan/test case di-setel.

#### 2.3 acknowledge_unverified() (modules/documentation_generator.py)

```python
def acknowledge_unverified(project_id, document_id, reviewer, note=""):
    """Move the current version's unverified sections to resolved_unverified.

    This records an explicit reviewer acknowledgment rather than silently
    deleting the flag, and clears unverified_sections so the document can be
    approved when every other condition is met.
    """
    record = get_document(project_id, document_id)
    manifest, version = record["manifest"], record["version"]
    unverified = version.get("unverified_sections") or []
    if not unverified:
        return record
    reviewer = sanitize_text(str(reviewer or "")).strip()
    if not reviewer:
        raise ValueError("Nama reviewer wajib diisi untuk acknowledgment.")
    note = sanitize_text(str(note or "")).strip()
    now = _now()
    resolved = list(version.get("resolved_unverified") or [])
    for item in unverified:
        resolved.append({
            "item": item,
            "reviewer": reviewer,
            "note": note,
            "resolved_at": now,
        })
    return create_version(
        project_id,
        document_id,
        content=version.get("content"),
        status="NEEDS_REVIEW",  # ← Penting: status di-set jadi NEEDS_REVIEW, BUKA BUKA BUKA BUKA
        source_summary=version.get("source_summary"),
        unverified_sections=[],
        resolved_unverified=resolved,
    )
```

**Kunci dari potongan kode di atas:**
- Fungsi ini mengubah `status` menjadi `"NEEDS_REVIEW"` — **BUKAN** `"APPROVED"`.
- Fungsi ini hanya memindahkan `unverified_sections` ke `resolved_unverified`.
- Fungsi ini hanya bisa dipanggil jika document punya `unverified_sections` yang ada.
- Fungsi ini memerlukan parameter `reviewer` (wajib).

#### 2.4 render_approved_docx() (core/docx_renderer.py)

```python
def render_approved_docx(project_id, document_id):
    """Only APPROVED versions may be rendered; never overwrites an export."""
    ...
    record = get_document(project_id, document_id)
    manifest, version = record["manifest"], record["version"]
    if version.get("status") != "APPROVED":  # ← Cek ketat: wajib APPROVED
        raise ValueError("DOCX final hanya dapat dibuat dari versi APPROVED.")
    ...
```

**Kunci dari potongan kode di atas:**
- Fungsi ini memeriksa `version.get("status") != "APPROVED"`.
- Jika status bukan `"APPROVED"`, dilempar `ValueError: DOCX final hanya dapat dibuat dari versi APPROVED.`
- Tidak ada penafsian, tidak ada konversi otomatis dari status lain.

#### 2.5 execute_test_run() (core/test_run_manager.py)

```python
def execute_test_run(project_id, run_id, base_url, project_dir, ...,
                     require_approval=True, ...):
    ...
    # Cek approval untuk setiap test case
    if require_approval:
        for tc in test_cases:
            if tc.review_status != ReviewStatus.APPROVED:
                raise ValueError(
                    f"Test case {tc.test_case_id} masih memiliki review_status {tc.review_status}. "
                    "Tolong lakukan approval terlebih dahulu."
                )
    ...
```

**Kunci dari potongan kode di atas:**
- Parameter `require_approval=True` (default) memeriksa tiap test case.
- Jika ada test case yang `review_status != APPROVED`, dilempar `ValueError`.
- Fungsi ini **hanya memeriksa**, **BUKAN mengubah** status review_status test case.

## 3. Hasil

### 3.1 Audit A — Test Case Approval

| # | Temuan | Status |
|---|--------|--------|
| 1 | `ReviewStatus` enum didefinisikan dengan 3 nilai: `NEEDS_REVIEW`, `APPROVED`, `REJECTED` | ✅ FOUND |
| 2 | `TestCase` memiliki field `review_status: ReviewStatus` | ✅ FOUND |
| 3 | **Tidak ada fungsi yang disebutkan di source code yang secara langsung mengubah `review_status` menjadi `APPROVED`** | ❌ NOT FOUND |
| 4 | `acknowledge_unverified()` adalah untuk dokumen, BUKA BUKA BUKA untuk test case | ❌ WRONG USE |
| 5 | `execute_test_run(require_approval=True)` hanya **memeriksa** (`review_status == APPROVED` tiap test case), **BUKA BUKA BUKA mengubah statusnya** | ❌ MISCONCEPTION |
| 6 | Tidak ada UI/menu/CLI yang terlihat yang memanggil fungsi approval test case | ❌ NOT FOUND |
| 7 | **Cara aman melakukan approval test case melalui workflow aplikasi**: **TIDAK ADA mekanisme terdefinisi** dalam source code yang diamanahkan. Test case hanya memiliki field `review_status` yang bisa di-set secara manual (biasanya melalui database/persistence layer yang tidak terpaparkan di module Python ini). | ❓ UNKNOWN |

**Rincian kritis:**
- `execute_test_run(require_approval=True)` akan gagal (raise ValueError) jika ada test case yang `review_status != APPROVED`.
- Namun, **tidak ada fungsi yang ditemukan** yang bisa mengubah `review_status` menjadi `APPROVED`.
- Ini berarti: atau `review_status` sudah pernah disetel sebelumnya (misal via database SQL), atau test case akan terkunci permanentemente jika `require_approval=True` dan belum ada yang set `APPROVED`.

### 3.2 Audit B — Document Approval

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

### 3.3 Audit C — Integration Sequence Correction

| # | Tahap | Fungsi yang Tersedia | Modul | Signature | Input | Output | Status |
|---|-------|---------------------|-------|-----------|-------|--------|--------|
| 1 | Generate TestCase | `generate_test_scenarios()` | `core.test_scenario_generator` | `(discovery_result=None, ...)` | Hasil discovery/inspeksi | `dict` berisi `test_cases` | ✅ VERIFIED |
| 2 | Review TestCase | **TIDAK ADA** fungsi yang mengubah `review_status` jadi `APPROVED` | — | — | — | — | ❌ NOT FOUND |
| 3 | Approve TestCase | **TIDAK ADA** fungsi terpisah | — | — | — | — | ❌ NOT FOUND |
| 4 | Create Test Run | `create_test_run()` | `core.test_run_manager` | `(project_id, test_case_ids, projects_dir=None)` | `test_case_ids` list | `TestRun` record | ✅ VERIFIED |
| 5 | Execute Test Run | `execute_test_run()` | `core.test_run_manager` | panjang signature, butuh `require_approval=True` | `project_id, run_id, base_url, project_dir` | `TestExecutionResult` | ✅ VERIFIED (akan gagal kalau approval belum terpenuhi) |
| 6 | Generate Document Draft | `generate_document_draft()` | `modules.documentation_generator` | `(project_id, document_type)` | `project_id, document_type` | `dict` draft JSON, status `NEEDS_REVIEW` | ✅ VERIFIED |
| 7 | Review Document | **TIDAK ADA** fungsi terstruktur | — | — | — | — | ❌ NOT FOUND |
| 8 | Approve Document | **TIDAK ADA** fungsi terpisah yang bikin status `APPROVED` | — | — | — | — | ❌ NOT FOUND |
| 9 | Render DOCX | `render_approved_docx()` | `core.docx_renderer` | `(project_id, document_id)` | butuh status `APPROVED` | file `.docx` | ✅ VERIFIED (akan gagal kalau status != APPROVED) |

**Koreksi krusial terhadap klaim R6:**
- R6 mengintegrasikan tahapan dengan asumsi ada mekanisme approval yang jelas. Audit ini **menyanggarkan** bahwa:
  - Ada tahap "Review TestCase" dan "Approve TestCase" yang terintegrasi, **tapi tidak ditemukan di code apa-apa**.
  - Ada tahap "Approve Document" yang terintegrasi, **tapi tidak ditemukan code-nya**.
- Integrasi sequence yang "benar" sebenarnya berhenti di tahap 4 (Create Test Run) dan tahap 6 (Generate Document Draft), kemudian terblokir di tahap 5 (Execute Test Run jika `require_approval=True`) dan tahap 9 (Render DOCX jika status != APPROVED).

## 4. Temuan

### 4.1 Temuan Kritis

1. **Tidak ada fungsi `approve_document()`** di seluruh codebase Python yang diaudit.
2. **Tidak ada fungsi yang mengubah `TestCase.review_status` menjadi `APPROVED`**.
3. **`acknowledge_unverified()` mengubah status jadi `"NEEDS_REVIEW"`, BUKA BUKA BUKA BUKA BUKA BUKA BUKA** bukan `"APPROVED"`.
4. **`render_approved_docx()` adalah satu-satunya gatekeeper** yang memastikan status `"APPROVED"` sebelum ekspor `.docx`.
5. **`execute_test_run(require_approval=True)` hanya memeriksa**, tidak menyetel status `review_status` menjadi `APPROVED`.
6. **Ketidaksejalanan dokumentasi**: Docstring `acknowledge_unverified()` menulis *"can be approved when every other condition is met"**, tapi implementasinya hanya pindah status jadi `NEEDS_REVIEW`.

### 4.2 Temuan Sekunder

2. Struktur manifest versi dokumen menyimpan `status` sebagai field string. Status mungkin "Naik" melalui proses manual di luar Python code (misal: SQL update, API luar, atau admin panel yang tidak terpaparkan di module ini).
3. `ReviewStatus.APPROVED` tersedia sebagai enum, tetapi **tidak ada code yang menggunakannya untuk mengubah status nyata** kecuali melalui `render_approved_docx` yang hanya *membaca* status tersebut.

### 4.3 Temuan Tertulis

- Kiranya kode Python ini adalah lapisan aplikasi backend, dan mekanisme approval sebenarnya mungkin terjadi di lapisan atas (admin panel, database triggers, atau proses manual yang tidak terpaparkan di sini). Namun, **dari sudut pandang source code Python yang diaudit, mekanisme approval yang bisa diverifikasi hanyalah**:
  - `execute_test_run(require_approval=True)` → cek `review_status == APPROVED` tiap test case.
  - `render_approved_docx()` → cek `version.get("status") == "APPROVED"`.

## 5. Status

| Audit | Status |
|-------|--------|
| A — Test Case Approval | ❌ PARTIAL — Hanya mekanisme pembacaan (cek), tidak ada mekanisme penulis (set status). |
| B — Document Approval | ❌ PARTIAL — Hanya mekanisme pembacaan (cek `render_approved_docx`), tidak ada mekanisme penulis (set status APPROVED). |
| C — Integration Sequence Correction | ❌ PARTIAL — Urutan terhenti di titik-titik kritis di mana approval harus dilakukan, tetapi tidak ada code yang melakukannya. |

## 6. Dampak MVP

- **Tidak ada perubahan kode** — audit ini hanya verifikasi.
- **Wawasan**: Tim harus sadar bahwa status `APPROVED` tidak dapat di-set secara terprogram dari Python code ini. Jika MVP memerlukan otomasi akhir export `.docx` dan test case approval, maka solusi harus datang dari:
  - Lapisan atas (admin panel/manual), atau
  - Menambah fungsi baru ke codebase (diluar scope audit ini), atau
  - Melewati `require_approval=True` dan `status == "APPROVED"` checks (tidak disarankan karena akan melewati gate safety).
- **Rekomendasi**: Tambahkan dua fungsi baru ke codebase untuk menyelesaikan kekosongan ini:
  1. `approve_test_case(project_id, test_case_id, reviewer)` — untuk mengubah `TestCase.review_status` jadi `APPROVED`.
  2. `approve_document(project_id, document_id, reviewer)` — untuk membuat versi baru dokumen dengan status `"APPROVED"`.

## 6. Keputusan

- **Semua audit PARTIAL** karena adanya ketidakseimpangan antara ekspektasi integrasi (dari M3.1) dan implementasi aktual (code Python yang diaudit).
- **Kunci kegagalan**: Ketidakhadiran fungsi yang dapat mengubah status menjadi `APPROVED` untuk keduanya test case dan dokumen.
- **Rekomendasi segera**: Tambahkan dua fungsi approval baru ke `modules/documentation_generator.py` dan/atau `core/test_case_model.py`/`core/test_run_manager.py` untuk menyelesaikan kekosongan persetujuan formal ini sebelum Local E2E dilanjutkan ke tahap DOCX rendering.
- **Catatan penting**: Hasil ini bukan berarti aplikasi "rusak" — aplikasi dirancang dengan asumsi ada mekanisme approval manual atau di lapisan lain. Namun, dari sudut pandang *source code verification*, gate-approval tersebut **tidak terotomatisasi** di dalam module Python yang diaudit.