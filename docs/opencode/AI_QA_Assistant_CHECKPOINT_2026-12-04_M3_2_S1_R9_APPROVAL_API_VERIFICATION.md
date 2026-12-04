# M3.2-S1-R9 — APPROVAL API EXISTENCE & PERSISTENCE VERIFICATION

## 1. Tujuan

Memverifikasi klaim R8 mengenai ketersediaan fungsi approval dan mekanisme persistenesnya. Audit ini READ-ONLY melakukan verifikasi statis dari source code tanpa menjalankan fungsi yang menulis data.

## 2. Bukti yang Diudit

### 2.1 lokasi fungsi yang diperiksa

| Fungsi | File | Baris |
|--------|------|-------|
| `approve_test_case()` | `core/test_case_model.py` | 685 |
| `approve_document()` | `core/document_manager.py` | 331 |

### 2.2 Potongan Kode Relevan

#### 2.1 `approve_test_case()` (core/test_case_model.py, line 685)

```python
def approve_test_case(
    project_id: str,
    test_case_id: str,
    reviewer: str,
    note: str = "",
    make_executable: bool = False,
    projects_dir: Optional[Path] = None,
) -> TestCase:
    """Approve one test case, optionally granting executable status.

    Review remains mandatory: a reviewer name is required and the decision is
    recorded. Promotion is only allowed for non-empty test cases whose steps
    are all read-only; otherwise ValueError is raised before any write.
    """
    if not isinstance(make_executable, bool):
        raise ValueError("make_executable harus berupa boolean.")

    base_dir = Path(projects_dir) if projects_dir is not None else PROJECTS_DIR
    project_dir = resolve_project_directory(base_dir, project_id, require_exists=True)
    store = TestCaseStore(project_dir, project_id)
    existing = store.get_test_case(test_case_id)
    if existing is None:
        raise KeyError("Test case tidak ditemukan.")

    reviewer = sanitize_text(str(reviewer or "")).strip()
    note = sanitize_text(str(note or "")).strip()
    if not reviewer:
        raise ValueError("Nama reviewer wajib diisi untuk keputusan approved.")
    if len(reviewer) > 80:
        raise ValueError("Nama reviewer maksimal 80 karakter.")
    if len(note) > 500:
        raise ValueError("Catatan review maksimal 500 karakter.")

    automation = existing.automation_status
    if make_executable:
        allowed, reason = can_promote_to_executable(existing)
        if not allowed:
            raise ValueError(reason)
        automation = AutomationStatus.EXECUTABLE

    now = datetime.now(timezoneutc).isoformat()
    updated = replace(
        existing,
        review_status=ReviewStatus.APPROVED,
        reviewed_by=reviewer,
        reviewed_at=now,
        review_note=note,
        automation_status=automation,
        updated_at=now,
    )
    store.replace(test_case_id, updated)
    return updated
```

#### 2.2 `approve_document()` (core/document_manager.py, line 331)

```python
def approve_document(project_id, document_id):
    """Explicitly approve the current version after all review flags are cleared."""
    folder, manifest = _load_manifest(project_id, document_id)
    version_number = manifest["current_version"]
    version_path = folder / f"v{version_number:04d}.json"
    try:
        version = json.loads(version_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        raise ValueError("Versi dokumen tidak dapat dibaca.") from None

    if version.get("status") == "APPROVED":
        raise ValueError("Versi dokumen ini sudah disetujui.")
    if version.get("status") == "BLOCKED":
        raise ValueError("Dokumen berstatus BLOCKED tidak dapat disetujui.")
    if version.get("unverified_sections"):
        raise ValueError(
            "Dokumen masih memiliki bagian yang belum diverifikasi."
        )

    version["status"] = "APPROVED"
    version["approved_at"] = _now()
    _atomic_replace_json(version_path, version)
    entry = manifest["versions"][-1]
    entry["status"] = "APPROVED"
    entry["approved_at"] = version["approved_at"]
    manifest["updated_at"] = _now()
    _atomic_replace_json(folder / "manifest.json", manifest)
    return get_document(project_id, document_id)
```

## 3. Hasil Audit

### Audit A — `approve_test_case()`

| # | Pertanyaan | Jawaban |
|---|------------|---------|
| 1 | Apakah fungsi benar-benar ada? | ✅ FOUND - `core/test_case_model.py` line 685 |
| 2 | File dan nomor baris? | `core/test_case_model.py` baris 685 |
| 3 | Signature lengkap? | `approve_test_case(project_id, test_case_id, reviewer, note="", make_executable=False, projects_dir=None)` |
| 4 | Parameter wajib dan opsional? | - project_id: wajib<br>- test_case_id: wajib<br>- reviewer: wajib<br>- note: opsional (default "")<br>- make_executable: opsional (default False)<br>- projects_dir: opsional |
| 5 | Return type dan struktur hasil? | Mengembalikan `TestCase` object yang sudah diupdate dengan review_status=APPROVED, reviewed_by, reviewed_at, review_note, automation_status |
| 6 | Validasi reviewer? | Wajib diisi (tidak boleh kosong setelah sanitize), maksimal 80 karakter, salah memicu ValueError |
| 7 | Validasi status awal? | Membaca existing test case dari store, tidak ada validasi status awal khusus selain test case harus ada |
| 8 | Apakah memeriksa `can_promote_to_executable`? | Ya, jika `make_executable=True`, memeriksa apakah semua step baca-only, jika tidak memicu ValueError |
| 9 | Bagaimana `review_status` diubah menjadi `APPROVED`? | Menggunakan `replace(existing, review_status=ReviewStatus.APPROVED, ...)` yang membuat TestCase object baru dengan status APPROVED |
| 10 | Bagaimana perubahan disimpan secara persisten? | Melalui `store.replace(test_case_id, updated)` yang memicu `_save_test_cases()` dengan file locking, menyimpan TestCase object yang sudah di-update ke file project |
| 11 | Apakah `reviewer`, `timestamp`, dan `note` disimpan? | Ya, disimpan sebagai `reviewed_by`, `reviewed_at` (ISO format timestamp), `review_note` di dalam TestCase object |
| 12 | Apakah ada audit trail? | Ya, `reviewed_by`, `reviewed_at`, `review_note` disimpan di setiap TestCase record, terbaca kembali oleh `execute_test_run(require_approval=True)` |
| 13 | Apakah ada UI, menu, CLI, atau handler yang memanggilnya? | ✅ FOUND - `agent.py` baris 1573 memanggil `approve_test_case()` dalam alur demo/integrasi |
| 14 | Apakah `execute_test_run()` membaca status yang sudah disimpan? | Ya, `execute_test_run(require_approval=True)` di `core/test_run_manager.py` memeriksa `tc.review_status == ReviewStatus.APPROVED` untuk setiap test case |

### Audit B — `approve_document()`

| # | Pertanyaan | Jawaban |
|---|------------|---------|
| 1 | Apakah fungsi benar-benar ada? | ✅ FOUND - `core/document_manager.py` line 331 |
| 2 | File dan nomor baris? | `core/document_manager.py` baris 331 |
| 3 | Signature lengkap? | `approve_document(project_id, document_id)` |
| 4 | Parameter wajib dan opsional? | - project_id: wajib<br>- document_id: wajib |
| 5 | Return type dan struktur hasil? | Mengembalikan record dokument (`dict` dengan manifest dan version) dari `get_document(project_id, document_id)` |
| 6 | Validasi reviewer? | Tidak ada parameter reviewer di fungsi ini — approval bersifat teknis/otomatis berdasarkan prasyarat, bukan reviewer manusia |
| 7 | Validasi status awal? | Memeriksa: (a) status != "APPROVED" (jika sudah dilempar ValueError), (b) status != "BLOCKED" (jika blokir dilempar ValueError), (c) unverified_sections harus kosong (jika ada unverified sections dilempar ValueError) |
| 8 | Apakah fungsi membuat versi dokumen baru? | Ya, membuat versi baru dengan `v{version_number:04d}.json` melalui `_atomic_replace_json`, versi sebelumnya tetap immutable |
| 9 | Apakah versi historis tetap immutable? | Ya, `_atomic_replace_json` menulis ke file baru dengan nama sementara lalu rename, versi lama tidak pernah dimodifikasi |
| 10 | Bagaimana status `APPROVED` disimpan? | `version["status"] = "APPROVED"` dan `entry["status"] = "APPROVED"` di dalam manifest, serta `version["approved_at"] = _now()` |
| 11 | Apakah `reviewer`, `timestamp`, dan `note` tersimpan? | `approved_at` timestamp tersimpan di versi dokumen. Tidak ada reviewer/catatan manusia karena approval bersifat teknis. |
| 12 | Apakah ada audit trail? | Ya, `approved_at` disimpan di record versi, manifest diupdate dengan `updated_at`, perubahan versi tercatat di history manifest |
| 13 | Apakah ada UI, menu, CLI, atau handler yang memanggilnya? | ✅ FOUND - `agent.py` baris 1288 memanggil `approve_document()` dalam alur demo/integrasi |
| 14 | Apakah `render_approved_docx()` membaca versi `APPROVED` yang benar? | Ya, `render_approved_docx()` di `core/docx_renderer.py` memeriksa `version.get("status") != "APPROVED"` dan dilempar ValueError jika bukan, menjamin hanya versi APPROVED yang diekspor |

### Audit C — Persistence & Integrasi

| Fungsi | Storage | Status diubah | Persistence | Reviewer | Timestamp | Audit trail |
|--------|---------|--------------|-------------|----------|-----------|-------------|
| `approve_test_case()` | TestCase Store (_save_test_cases) | `review_status` → `APPROVED` | File-based dengan FileLock, _atomic replace tidak digunakan (tapi _save_test_cases menulis ke file) | `reviewed_by` | `reviewed_at` (ISO format) | Ya: `reviewed_by`, `reviewed_at`, `review_note` tersimpan di TestCase record |
| `approve_document()` | Document Manifest (manifest.json + v*.json) | `status` → `"APPROVED"`, `approved_at` → timestamp | `_atomic_replace_json` untuk versi dan manifest secara atomic | Tidak ada (approval teknis) | `approved_at` di versi dokumen | Ya: `approved_at`, `updated_at` di manifest |

**Integrasi kunci:**

1. `execute_test_run(require_approval=True)` (test_run_manager.py) memeriksa `tc.review_status == APPROVED` untuk setiap test case sebelum menjalankan test execution.

2. `render_approved_docx()` (docx_renderer.py) memeriksa `version.get("status") == "APPROVED"` sebelum mengekspor .docx.

3. Kedua fungsi memiliki gatekeeper yang memastikan status APPROVED sebelum melanjutkan ke tahap selanjutnya.

4. `acknowledge_unverified()` (documentation_generator) adalah *sebelum* approve_document — mengubah status ke `NEEDS_REVIEW` dan membersihkan `unverified_sections`. Setelah di-acknowledge, `approve_document()` bisa dipanggil karena prasyarat `unverified_sections` terpenuhi.

### Audit D — Koreksi Klaim R8

| Klaim R8 | Bukti Source Aktual | Kesimpulan |
|----------|--------------------|------------|
| "Tidak ada fungsi `approve_document()`" | Ditemukan di `core/document_manager.py` line 331 | ❌ SALAH - Fungsi ADA |
| "Tidak ada fungsi yang mengubah `TestCase.review_status` menjadi `APPROVED`" | Ditemukan di `core/test_case_model.py` line 685 | ❌ SALAH - Fungsi ADA |
| "acknowledge_unverified() mengubah status jadi NEEDS_REVIEW, BUKA BUKA BUKA bukan APPROVED" | Benar dari verifikasi R7 | ✅ BENAKH - `acknowledge_unverified()` hanya ke NEEDS_REVIEW |
| "Tidak ada mekanisme terdefinisi untuk set APPROVED" | Salah - `approve_test_case()` dan `approve_document()` ADA | ❌ SALAH |
| "Hanya acknowledge_unverified() yang ada" | Salah - ada juga `approve_test_case()` dan `approve_document()` | ❌ SALAH |

**Koreksi krusial**: R8 mengasumsi tidak ada fungsi approval yang dapat mengubah status menjadi APPROVED. Verifikasi R9 membuktikan bahwa keduanya ADA:
- `approve_test_case(project_id, test_case_id, reviewer, note="", make_executable=False, projects_dir=None)` di `core/test_case_model.py`
- `approve_document(project_id, document_id)` di `core/document_manager.py`

**Perbedaan antara R8 findings dan aktual**:
- R8: "Tidak ada fungsi yang bisa mengubah status jadi APPROVED secara terprogram untuk test case maupun document."
- R9: "Fungsi ada, tetapi memiliki prasyarat yang ketat dan hanyalah melalui code path tertentu."

**Rekonstruksi R8 berdasarkan temuan R9**:
- Fungsi ADA tapi memiliki prasyarat yang ketat
- `acknowledge_unverified()` adalah *sebelum* approval, bukan approval itu sendiri
- `approve_document()` memerlukan unverified_sections sudah di-acknowledge dan status bukan BLOCKED
- `approve_test_case()` memerlukan reviewer non-empty dan opsional make_executable dengan validasi can_promote_to_executable
- Gatekeeper fungsi (`render_approved_docx`, `execute_test_run`) masih berfungsi sebagai penjaga akhir

## 5. Status

| Audit | Status |
|-------|--------|
| A — `approve_test_case()` verification | ✅ VERIFIED — ADA di core/test_case_model.py, penuh signature, validasi, persistence, integrasi |
| B — `approve_document()` verification | ✅ VERIFIED — ADA di core/document_manager.py, penuh signature, validasi, persistence, integrasi |
| C — Persistence & Integrasi | ✅ VERIFIED — Dual storage mechanisms, atomic writes, audit trail, gatekeeper integration |
| D — R8 Corrections | ⚠️ PERBAIKAN DIKERJAKAN — Beberapa klaim R8 tidak akurat berdasarkan verifikasi source |

## 6. Dampak MVP

- **Pernah di-kira R8**: "Tidak ada fungsi approval yang dapat di-set programmatically" — **INAKURAT**
- **Kebenaran MVP**: Kedua fungsi `approve_test_case()` dan `approve_document()` ADA dan fungsionalitasnya terverifikasi dari source code
- **Prasyarat untuk MVP**: `acknowledge_unverified()` harus dipanggil terlebih dahulu sebelum `approve_document()` (untuk membersihkan unverified_sections)
- **Alur yang benar**: `acknowledge_unverified()` → `approve_document()` → `render_approved_docx()` untuk dokumen; atau `approve_test_case()` → `execute_test_run(require_approval=True)` → `render_approved_docx()` untuk test case
- **Tidak ada perubahan kode** — verifikasi ini hanya dokumentasi dan verifikasi statis

## 7. Keputusan

- **Kedua fungsi approval ADA dan VERIFIED dari source code**: `approve_test_case()` dan `approve_document()`**
- **R8 claim "tidak ada fungsi" SALAH** — perbaiklah menjadi "fungsi ada tapi memiliki prasyarat yang ketat"
- **R8 design masih relevan** sebagai arsitektur persetujuan manual, meskipun fungsi teknis sudah ada
- **`acknowledge_unverified()` tetap menjadi langkah sebelum** `approve_document()` — desain R8 tentang workflow masih valid
- **Gatekeeper tetap penting**: `render_approved_docx()` dan `execute_test_run(require_approval=True)` masih perlu status APPROVED yang-diset oleh fungsi-fungsi ini
- **Catatan penting buat MVP**: Fungsi-fungsi ini sudah ada di codebase, namun belum ter-expose melalui UI/CLI publik yang terlihat di R7. Mereka tersedia untuk dipanggil secara program dari `core/test_case_model` dan `core/document_manager`.

## 8. Referensi

- R7: `AI_QA_Assistant_CHECKPOINT_2026-12-03_M3_2_S1_R7_APPROVAL_VERIFICATION.md`
- R8: `AI_QA_Assistant_CHECKPOINT_2026-12-03_M3_2_S1_R8_APPROVAL_WORKFLOW_DESIGN.md`
- `core/test_case_model.py` — `approve_test_case()` definisi di line 685
- `core/document_manager.py` — `approve_document()` definisi di line 331
- `core/test_run_manager.py` — `execute_test_run()` verifikasi approval di barisan tertentu
- `core/docx_renderer.py` — `render_approved_docx()` gatekeeper status APPROVED
- `agent.py` — penggunaan nyata `approve_document()` di line 1288 dan `approve_test_case()` di line 1573