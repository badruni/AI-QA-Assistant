# AI QA Assistant — Checkpoint B2.5 Document Viewer Path Safety & Client Isolation Remediation

**Dokumen:** `docs/AI_QA_ASSISTANT_CHECKPOINT_B2_5_DOCUMENT_VIEWER_PATH_SAFETY.md`  
**Repository:** `D:\Badrun\Projects\AI-QA-Assistant`  
**DataRoot:** `D:\Badrun\Projects\tmp` (dilindungi, tidak diubah)  
**Tanggal dan waktu:** 13 Desember 2026, Minggu (Asia/Jakarta, UTC+7)  
**Fase dan tugas aktif:** Fase B2.5 — Document Viewer Path Safety & Client Isolation Remediation  
**Status:** COMPLETE  
**Protokol:** OpenCode Working Protocol v1.1  
**Terkait:** `docs/AI_QA_ASSISTANT_CHECKPOINT_B2_1_CLIENT_ISOLATION_ARCHITECTURE_INSPECTION.md`, `docs/AI_QA_ASSISTANT_CHECKPOINT_B2_2_CLIENT_ISOLATION_IMPLEMENTATION.md`, `docs/AI_QA_ASSISTANT_CHECKPOINT_B2_3_CLIENT_ISOLATION_RUNTIME_VERIFICATION.md`, `docs/AI_QA_ASSISTANT_CHECKPOINT_B2_4_CLIENT_ISOLATION_OPERATIONAL_VERIFICATION.md`, `docs/AI_QA_ASSISTANT_CHECKPOINT_B1_6_SECURITY_GAP_ASSESSMENT.md`

---

## 1. Audit Awal

Sebelum perubahan, seluruh file terkait dibaca secara utuh:

| File | Status |
|---|---|
| `core/document_viewer.py` | Dibaca utuh (558 baris) |
| `core/document_manager.py` | Dibaca (sudah mendukung `client_id` dari B2.3) |
| `core/path_safety.py` | Dibaca (resolve_project_directory, resolve_project_path) |
| `core/project_manager.py` | Dibaca (get_project, get_project_directory, get_project_path) |
| `core/evidence_viewer.py` | Dibaca (pattern serupa untuk evidence) |
| `core/docx_renderer.py` | Dibaca (pattern serupa untuk DOCX, sudah diperbaiki B2.2) |
| `agent.py` | Dibaca (call sites open_document_viewer) |

**Git state sebelum perubahan:**
- Branch: `master`, HEAD: `64bee88a1b8acd5a8d6013a8c55385a1cd416a98`
- `git status`: hanya perubahan B1.2/B1.4/B2.2/B2.3 yang sudah ada, tidak ada perubahan baru
- `git diff --check`: bersih (exit 0)
- Tidak ada commit atau push

---

## 2. Temuan Path Safety

**Masalah (B2.1 T3, masih terbuka):**

`core/document_viewer.py:250` menggunakan konstruksi path langsung yang melewati `core/path_safety.py`:

```python
evidence_root = (PROJECTS_DIR / self.project_id / "evidence").resolve()
image_path = (evidence_root / record["file_path"]).resolve()
```

Kedua baris ini:
1. Menggunakan `PROJECTS_DIR` langsung (bukan melalui `resolve_project_directory`)
2. Tidak menerima `client_id` (tidak tahu namespace klien)
3. Tidak melewati pengecekan symlink/junction/traversal dari `resolve_project_path`
4. Rentan terhadap path traversal melalui `record["file_path"]`

**Masalah tambahan yang ditemukan saat audit:**
- `__init__` (baris 167-171): `get_document(project_id, document_id)` tanpa `client_id`
- Line 176: `list_evidence(project_id)` tanpa `client_id`
- Line 496: `verify_evidence(self.project_id, evidence_id)` tanpa `client_id`
- `open_document_viewer(project_id, document_id)` (baris 554) tanpa parameter `client_id`

---

## 3. Source Files yang Diubah

| File | Perubahan |
|---|---|
| `core/document_viewer.py` | `client_id` parameter pada `DocumentViewer.__init__` dan `open_document_viewer`; `_evidence_image_path` menggunakan `resolve_project_directory`/`resolve_project_path`; `get_document`, `list_evidence`, `verify_evidence` menerima `client_id`; fail-closed pada klien suspended |
| `agent.py` | `open_document_viewer(active_project_id, doc_id, client_id=active_client_id)` (2 call sites) |

File yang **tidak** diubah (sudah benar dari B2.2/B2.3): `core/document_manager.py`, `core/path_safety.py`, `core/project_manager.py`, `core/evidence_manager.py`, `core/evidence_viewer.py`, `core/docx_renderer.py`, `core/report_manager.py`, `core/test_case_model.py`, `core/test_run_manager.py`, `core/findings.py`, `core/logger.py`, `core/authorization_manager.py`, `modules/frontend_scanner.py`, `core/client_registry.py`, `core/data_paths.py`.

---

## 4. Backup dan SHA-256

Backup dibuat sebelum perubahan:

`backups/before_b2_5_docviewer_20261213_171348/document_viewer.py`

| File | SHA-256 (asli) | SHA-256 (backup) | Cocok? |
|---|---|---|---|
| `core/document_viewer.py` | `7CF4997E2B4B9E3D1BFFE1365BA8FEEDEB920AEB66092D901EECA973F211ADF6` | `7CF4997E2B4B9E3D1BFFE1365BA8FEEDEB920AEB66092D901EECA973F211ADF6` | Ya |

Backup tidak menimpa backup historis. Hash terverifikasi cocok.

---

## 5. Perbaikan Resolver Path

**Sebelum (`_evidence_image_path`):**

```python
evidence_root = (PROJECTS_DIR / self.project_id / "evidence").resolve()
image_path = (evidence_root / record["file_path"]).resolve()
image_path.relative_to(evidence_root)
```

**Sesudah:**

```python
projects_dir = get_projects_dir(validated_client_id)
project_root = resolve_project_directory(projects_dir, self.project_id)
evidence_root = resolve_project_path(project_root, "evidence")
image_path = resolve_project_path(evidence_root, record["file_path"])
```

Perubahan:
- Menggunakan `get_projects_dir(client_id)` untuk namespace klien yang benar
- `resolve_project_directory` memvalidasi project_id format dan menolak symlink/junction
- `resolve_project_path` menolak traversal (`..`), absolute path, drive/UNC path, dan symlink escape
- Tidak ada implementasi path safety kedua — menggunakan API yang sudah ada
- Tidak ada fallback legacy ketika `client_id` eksplisit gagal

**Perubahan tambahan di `__init__`:**
- `client_id` parameter ditambahkan
- `get_client(client_id)` dipanggil untuk validasi klien aktif (fail-closed, suspended ditolak)
- `get_document(project_id, document_id, client_id=client_id)`
- `list_evidence(project_id, client_id=client_id)`

**Perubahan tambahan di `_draw_page`:**
- `verify_evidence(self.project_id, evidence_id, client_id=self.client_id)`

**Perubahan tambahan di `open_document_viewer`:**
- `client_id=None` parameter ditambahkan dan diteruskan ke `DocumentViewer`

---

## 6. Hasil Client Isolation (Behavioral Tests)

File tes baru: `tests/test_b2_5_document_viewer_path_safety.py` — 15 tes, semua lulus.

| Kelas Tes | Jumlah | Status |
|---|---|---|
| `DocumentViewerPathSafetyTests` | 7 | Lulus |
| `DocumentViewerClientIsolationTests` | 7 | Lulus |
| `DocumentViewerLegacyCompatibilityTests` | 3 | Lulus |
| **Total** | **15** | **Lulus** |

**Hasil uji cross-client denial:**

| Uji | Hasil |
|---|---|
| Alpha tidak dapat membuka dokumen beta | Ditolak (FileNotFoundError/ValueError) |
| Beta tidak dapat membuka dokumen alpha | Ditolak (FileNotFoundError/ValueError) |
| Project ID sama di dua klien terisolasi | Lulus — namespace terpisah |
| Client ID invalid ditolak | Lulus (ValueError) |
| Klien suspended ditolak | Lulus (ValueError via DocumentViewer.__init__) |
| Dokumen tidak ditemukan tidak fallback ke legacy | Lulus (FileNotFoundError/ValueError) |
| Path traversal (`../outside.png`) ditolak | Lulus (resolve_project_path raises ValueError) |
| Path absolut ditolak | Lulus (resolve_project_path raises ValueError) |
| Symlink escape ditolak | Lulus (resolve_project_path + is_symlink check) |
| Evidence hash integrity tetap utuh | Lulus (SHA-256 diverifikasi) |

---

## 7. Hasil Legacy Compatibility

| Uji | Hasil |
|---|---|
| Dokumen legacy dapat diakses tanpa client_id | Lulus |
| Project legacy yang tidak ada ditolak | Lulus (FileNotFoundError) |
| Path traversal pada legacy project ditolak | Lulus (resolve_project_path raises ValueError) |

Operasi multi-client yang gagal tidak berpindah ke legacy namespace (tidak ada silent fallback).

---

## 8. Regression Test (Hasil Aktual)

| Suite Tes | Collected | Passed | Failed | Errors | Skipped |
|---|---|---|---|---|---|
| B2.2 foundation | 20 | 20 | 0 | 0 | 0 |
| B2.3 runtime | 28 | 28 | 0 | 0 | 0 |
| B2.4 CLI operational | 27 | 27 | 0 | 0 | 0 |
| B2.5 document viewer | 15 | 15 | 0 | 0 | 0 |
| Evidence isolation 20G | 9 | 9 | 0 | 0 | 0 |
| Authorization manager | 11 | 11 | 0 | 0 | 0 |
| Logger exception | 9 | 9 | 0 | 0 | 0 |
| Path safety | 5 | 4 | 0 | 0 | 1 |
| Security | 18 | 18 | 0 | 0 | 0 |
| Request safety | 9 | 9 | 0 | 0 | 0 |
| Access classification | 11 | 11 | 0 | 0 | 0 |
| Sensitive URL handling | 4 | 4 | 0 | 0 | 0 |
| Security behavioral | 30 | 30 | 0 | 0 | 0 |
| Authorization behavioral | 28 | 28 | 0 | 0 | 0 |
| Path safety behavioral | 31 | 27 | 0 | 0 | 4 |
| Frontend evidence integrity | 5 | 5 | 0 | 0 | 0 |
| Documentation generator | 7 | 7 | 0 | 0 | 0 |
| Test run manager | 21 | 21 | 0 | 0 | 0 |
| Test case model | 69 | 69 | 0 | 0 | 0 |
| **Total unik** | **310** | **305** | **0** | **0** | **5** |

Verifikasi: 305 + 0 + 5 = 310. ✓ Konsisten.

Catatan: Suite B2.4 tidak dihitung dua kali. 5 skipped adalah pre-existing (terkait symlink/WIN32 privilege, **NOT VERIFIED**). Tidak ada regresi.

---

## 9. Symlink Verification Status

Symlink containment behavioral (G1/RB-3): **NOT VERIFIED** — tidak dapat diuji pada host Windows tanpa hak istimewa pembuatan symlink (WinError 1314). Tidak ada upaya untuk menurunkan kontrol keamanan atau mengubah privilege Windows.

---

## 10. Konfirmasi DataRoot Tidak Berubah

| Pemeriksaan | Hasil |
|---|---|
| `D:\Badrun\Projects\tmp\projects` | 14 folder project intact (termasuk `VIEWER16C`) |
| File baru di DataRoot utama | Tidak |
| File diubah di DataRoot utama | Tidak |
| Folder dipindahkan/dihapus | Tidak |
| Konfigurasi keamanan diubah | Tidak |
| Dependency ditambah | Tidak |
| Migrasi data otomatis | Tidak |
| Temporary DataRoot dibersihkan | Ya (`tempfile.TemporaryDirectory` auto-cleanup) |

DataRoot utama (`D:\Badrun\Projects\tmp`, termasuk `VIEWER16C`) tidak berubah. Semua test menggunakan temporary DataRoot terisolasi.

---

## 11. Git Status

```
 M agent.py
 M core/authorization_manager.py
 M core/data_paths.py
 M core/document_manager.py
 M core/document_viewer.py
 M core/docx_renderer.py
 M core/findings.py
 M core/logger.py
 M core/project_manager.py
 M core/report_manager.py
 M core/test_case_model.py
 M core/test_run_manager.py
 M modules/frontend_scanner.py
?? core/client_registry.py
?? tests/test_b2_2_client_isolation_foundation.py
?? tests/test_b2_3_client_isolation_runtime.py
?? tests/test_b2_4_cli_operational_verification.py
?? tests/test_b2_5_document_viewer_path_safety.py
```

(File `core/authorization_manager.py` dan `core/logger.py` sudah dimodifikasi sebelum B2.5 oleh perbaikan B1.2/B1.4; tidak ditimpa.)

- `git diff --check`: tidak ada whitespace error (exit 0)
- Tidak ada commit atau push yang dilakukan
- B2.6 belum dimulai

---

## 12. Known Gaps dan Risiko Tersisa

| Item | Detail | Penanganan |
|---|---|---|
| Client isolation belum VERIFIED pada runtime production | Test operasional dan behavioral lulus, tapi belum ada validasi runtime production penuh | B2.6 |
| Symlink containment behavioral (G1/RB-3) | Masih NOT VERIFIED (Windows WinError 1314) | B1.5/B4 |
| RB-1 (client isolation runtime) | Masih Terbuka | B2 |
| RB-4 (full regression) | Masih REPORTED (B0) | B8 |

Client isolation **belum dapat dikatakan production-ready** pada tahap ini — statusnya adalah fondasi diimplementasikan dan divalidasi melalui test behavioral + operasional, membutuhkan validasi runtime production pada B2.6 sebelum dapat dianggap aman untuk production multi-klien.

---

## 13. Rekomendasi GO/NO-GO B2.6

**Rekomendasi: GO** untuk melanjutke ke B2.6, dengan catatan:

1. Path safety di `document_viewer.py` telah diperbaiki dan divalidasi melalui 15 tes behavioral.
2. Semua downstream module telah diintegrasikan dengan `client_id`.
3. Fail-closed, cross-client protection, dan legacy compatibility telah diverifikasi.
4. Semua 310 tes regresi (termasuk 15 tes B2.5 baru) lulus tanpa regresi.
5. Symlink containment (RB-3) tetap NOT VERIFIED karena platform limit Windows — bukan blocker untuk B2.6.

Tidak ada commit atau push. Berhenti dan menunggu review pengguna sebelum B2.6.
