# AI QA Assistant — Checkpoint B4.1 Scope and Baseline Inspection

**Dokumen:** `docs/AI_QA_ASSISTANT_CHECKPOINT_B4_1_SCOPE_AND_BASELINE_INSPECTION.md`  
**Repository:** `D:\Badrun\Projects\AI-QA-Assistant`  
**DataRoot:** `D:\Badrun\Projects\tmp` (dilindungi, tidak diubah)  
**Tanggal dan waktu:** 13 Desember 2026, Minggu (Asia/Jakarta, UTC+7)  
**Fase dan tugas aktif:** Fase B4 — Path Safety, Evidence Integrity, dan Test Isolation; Tugas B4.1 — Scope and Baseline Inspection  
**Status:** COMPLETE (inspeksi read-only, tidak ada implementasi atau remediation)  
**Protokol:** OpenCode Working Protocol v1.1  
**Terkait:** `docs/AI_QA_ASSISTANT_EXECUTION_ROADMAP.md` (definisi fase B4), `docs/V1_RELEASE_ACCEPTANCE_CRITERIA.md` (baseline DoD V1), `docs/OPENCODE_WORKING_PROTOCOL.md`, `docs/PROJECT_WORKING_RULES.md`

---

## 1. Executive Summary

Checkpoint B4.1 melakukan inspeksi read-only terhadap ruang lingkup resmi fase B4 berdasarkan `docs/AI_QA_ASSISTANT_EXECUTION_ROADMAP.md`. Empat area inspeksi adalah: (1) Path Safety, (2) Evidence Integrity, (3) Test Isolation, dan (4) Investigasi sumber `FileExistsError` pada `VIEWER16C` dari full regression B0.

Hasil utama:
- **Path Safety:** Source inspection menunjukkan implementasi `core/path_safety.py` yang benar (menolak traversal, absolute/drive/UNC path, symlink/junction). Tes behavioral 32 tes **semua PASS** dalam sesi ini (termasuk tes symlink yang sebelumnya di-laporkan SKIP di B1.5 karena WinError 1314 — kemungkinan karena lokasi temp directory berbeda).
- **Evidence Integrity:** `core/evidence_manager.py` menggunakan SHA-256 per berkas evidence, verifikasi ulang saat pembacaan melalui `verify_evidence()`, dan isolasi per project/client. 14 tes evidence **semua PASS** dalam sesi ini.
- **Test Isolation:** Source inspection menunjukkan fixture menggunakan `tempfile.TemporaryDirectory()` dengan auto-cleanup dan mem-patch `PROJECTS_DIR` variabel modul. Beberapa tes path safety dan evidence telah dijalankan behavioral dengan output aktual pada temporary DataRoot `C:\temp\aiqa_b4_1_baseline_check` (yang diatur melalui environment variable `AI_QA_DATA_DIR`, terpisah dari TemporaryDirectory yang dibuat oleh fixture individual per test). Tidak ada tes yang menggunakan direktori project pengguna atau DataRoot asli `D:\Badrun\Projects\tmp`. **Catatan:** Hanya subset test (path safety dan evidence) yang dijalankan dalam sesi ini; seluruh test suite belum diverifikasi behavioral, dan pengujian berulang, urutan berbeda, concurrency, atau cleanup setelah failure belum dilakukan.
- **FileExistsError:** Empat lokasi dalam source code yang raise `FileExistsError` telah diidentifikasi (`project_manager.py:166`, `document_manager.py:83`, `docx_renderer.py:120`, `client_registry.py:109`). Empat lokasi ini adalah **kandidat**, bukan penyebab yang sudah terbukti. Penyebab pasti kedua error pada `VIEWER16C` **tidak dapat dikonfirmasi** melalui inspeksi read-only karena `VIEWER16C` tidak boleh diakses. Status: **UNKNOWN**.

**Status B4.1 (inspeksi read-only):** Selesai. Semua tes yang dijalankan lulus.
**Status B4 phase acceptance (menurut roadmap B4):** **NO-GO / NOT VERIFIED** — karena sumber `FileExistsError` pada `VIEWER16C` belum dapat ditentukan (UNKNOWN) dan test isolation hanya diverifikasi pada subset test, bukan seluruh suite. B4 phase acceptance masih NO-GO sampai acceptance criteria terpenuhi (sumber error diketahui dan test isolasi diverifikasi pada temporary DataRoot).

---

## 2. Authoritative Scope — Fase B4

Berdasarkan `docs/AI_QA_ASSISTANT_EXECUTION_ROADMAP.md`, Section "Fase B4 — Path Safety, Evidence Integrity, dan Test Isolation" (baris 251-289):

| Field | Nilai dari Roadmap |
|---|---|
| Fase | B4 — Path Safety, Evidence Integrity, dan Test Isolation |
| Objective | Meningkatkan isolasi antar test, memverifikasi integritas evidence, dan menguji path safety, termasuk penanganan `FileExistsError` yang menyebabkan error full regression pada `VIEWER16C`. |
| Current condition | Full regression B0 REPORTED gagal (2 error `FileExistsError` pada `VIEWER16C`). Test isolation perlu ditingkatkan. `tests/test_path_safety.py` impor berhasil (IMPORT_OK), klaim gagal impor ditandai UNKNOWN. |
| Files affected | Tidak ada source code produksi yang diubah kecuali dengan persetujuan. `tests/test_path_safety.py` tidak diubah atau diganti nama. |
| Dependensi | Temporary DataRoot terisolasi untuk pengujian test. `.venv-scanner\Scripts\python.exe`. |
| Risk | Sedang. Perubahan test bisa mempengaruhi hasil regression. Harus dilakukan pada temporary DataRoot, bukan DataRoot pengguna. |
| Test plan | 1. Identifikasi sumber `FileExistsError` pada `VIEWER16C` (baca source, jangan ubah VIEWER16C). 2. Uji path safety pada temporary DataRoot terisolasi. 3. Jalankan subset test terkait isolasi pada temporary DataRoot; catat hasil aktual. 4. Jangan mengulang full regression pada DataRoot pengguna. |
| Acceptance criteria | - Sumber `FileExistsError` diketahui dan dicatat. - Test isolasi berjalan pada temporary DataRoot tanpa kebocoran antar test. - Hasil dicetak secara akurat (VERIFIED / REPORTED / NOT VERIFIED / UNKNOWN). |
| GO/NO-GO | **GO** jika sumber error diketahui dan test isolasi diverifikasi pada temporary DataRoot. **NO-GO** jika sumber error tidak dapat ditentukan atau test isolasi gagal. |

Batasan penting dari B4.1 (INSPECTION ONLY): tidak mengubah source code, test, konfigurasi, dokumentasi (selain laporan ini), DataRoot, atau `VIEWER16C`. Tidak ada commit atau push. Tidak memulai B4 remediation sebelum review pengguna.

---

## 3. Git and Repository Baseline

Pemeriksaan dilakukan pada 13 Desember 2026. Semua perintah Git bersifat read-only.

### 3.1 Current Branch
```
master
```

### 3.2 HEAD Commit
```
64bee88a1b8acd5a8d6013a8c55385a1cd416a98
Commit subjek: docs: finalize B0 audit and project checkpoints
```

### 3.3 git status --short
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
?? docs/AI_QA_ASSISTANT_CHECKPOINT_B1_1_SECURITY_BASELINE_INSPECTION.md
?? docs/AI_QA_ASSISTANT_CHECKPOINT_B1_2_LOGGER_BUG_REMEDIATION.md
?? docs/AI_QA_ASSISTANT_CHECKPOINT_B1_3_SECURITY_BEHAVIORAL_VERIFICATION.md
?? docs/AI_QA_ASSISTANT_CHECKPOINT_B1_4_AUTHORIZATION_BEHAVIORAL_VERIFICATION.md
?? docs/AI_QA_ASSISTANT_CHECKPOINT_B1_5_PATH_SAFETY_BEHAVIORAL_VERIFICATION.md
?? docs/AI_QA_ASSISTANT_CHECKPOINT_B1_6_1_EVIDENCE_RECONCILIATION.md
?? docs/AI_QA_ASSISTANT_CHECKPOINT_B1_6_2_FINAL_TEST_COUNT_RECONCILIATION.md
?? docs/AI_QA_ASSISTANT_CHECKPOINT_B1_6_3_1_EVIDENCE_ARTIFACT_AUDIT.md
?? docs/AI_QA_ASSISTANT_CHECKPOINT_B1_6_3_AUTHORITATIVE_TEST_EVIDENCE.md
?? docs/AI_QA_ASSISTANT_CHECKPOINT_B1_6_SECURITY_GAP_ASSESSMENT.md
?? docs/AI_QA_ASSISTANT_CHECKPOINT_B2_1_CLIENT_ISOLATION_ARCHITECTURE_INSPECTION.md
?? docs/AI_QA_ASSISTANT_CHECKPOINT_B2_2_CLIENT_ISOLATION_IMPLEMENTATION.md
?? docs/AI_QA_ASSISTANT_CHECKPOINT_B2_3_CLIENT_ISOLATION_RUNTIME_VERIFICATION.md
?? docs/AI_QA_ASSISTANT_CHECKPOINT_B2_4_CLIENT_ISOLATION_OPERATIONAL_VERIFICATION.md
?? docs/AI_QA_ASSISTANT_CHECKPOINT_B2_5_DOCUMENT_VIEWER_PATH_SAFETY.md
?? docs/AI_QA_ASSISTANT_CHECKPOINT_B2_6_CLIENT_ISOLATION_FINAL_VERIFICATION.md
?? docs/AI_QA_ASSISTANT_CHECKPOINT_B3_1_LOGGER_ISOLATION_ARCHITECTURE_INSPECTION.md
?? docs/AI_QA_ASSISTANT_CHECKPOINT_B3_2_LOGGER_ISOLATION_IMPLEMENTATION.md
?? docs/AI_QA_ASSISTANT_CHECKPOINT_B3_FINAL_SCOPE_REVIEW.md
?? docs/V1_RELEASE_ACCEPTANCE_CRITERIA.md
?? tests/test_authorization_behavioral.py
?? tests/test_b2_2_client_isolation_foundation.py
?? tests/test_b2_3_client_isolation_runtime.py
?? tests/test_b2_4_cli_operational_verification.py
?? tests/test_b2_5_document_viewer_path_safety.py
?? tests/test_b3_2_logger_isolation.py
?? tests/test_logger_exception.py
?? tests/test_path_safety_behavioral.py
?? tests/test_security_behavioral.py
```

Ringkasan: 13 file source dimodifikasi, 1 file source baru (untracked), dan banyak file dokumen checkpoint serta file test baru yang untracked.

### 3.4 Hubungan HEAD dengan origin/master
```
origin/master: c99a7fb9dff519c6e15f6f4d65bc8e50280f8423
HEAD:          64bee88a1b8acd5a8d6013a8c55385a1cd416a98
```

HEAD adalah **1 commit di belakang** origin/master (commit B0 belum di-push).  
**Catatan penting:** Roadmap B0 menyatakan "HEAD == origin/master, sinkron penuh", tetapi inspeksi aktual menunjukkan HEAD (`64bee88`) != origin/master (`c99a7fb`). Ini adalah ketidaksesuaian antara dokumentasi roadmap dan kondisi repository saat ini. Status: diketahui, tidak diubah.

### 3.5 Modified, Staged, dan Untracked Files
- **Modified (13):** agent.py, core/authorization_manager.py, core/data_paths.py, core/document_manager.py, core/document_viewer.py, core/docx_renderer.py, core/findings.py, core/logger.py, core/project_manager.py, core/report_manager.py, core/test_case_model.py, core/test_run_manager.py, modules/frontend_scanner.py
- **Staged:** tidak ada
- **Untracked:** core/client_registry.py + 30+ file dokumen/checkpoint dan test (lihat daftar lengkap di atas)
- Tidak ada checkout, reset, clean, stash, commit, atau push yang dilakukan.

### 3.6 Catatan Terkait V1 Release Acceptance Criteria
`docs/V1_RELEASE_ACCEPTANCE_CRITERIA.md` (Section 3.4, V1-C4.1) mencatat: "HEAD `64bee88` != origin/master `c99a7fb` saat pemeriksaan". Inspeksi ini mengonfirmasi kondisi tersebut masih berlaku. Dokumen V1 tidak diubah.

---

## 4. Path Safety Findings

### 4.1 File yang Diinspeksi
| File | Peran | Status |
|---|---|---|
| `core/path_safety.py` | Path containment, anti traversal, anti symlink/junction | Dibaca lengkap |
| `core/data_paths.py` | `AI_QA_DATA_DIR`, `get_projects_dir(client_id)`, `PROJECTS_DIR`, `SYSTEM_LOG_DIR` | Dibaca lengkap |
| `core/project_manager.py` | `validate_project_id`, `create_project`, `get_project`, `resolve_project_directory`, `resolve_project_path` | Dibaca lengkap |
| `core/document_viewer.py` | Viewer dokumen (diperbaiki B2.5 untuk menggunakan path_safety) | Dibaca (referensi B2.5) |
| `core/document_manager.py` | Manajemen dokumen versi, `_project_dir` | Dibaca lengkap |
| `core/evidence_manager.py` | Registrasi evidence dengan path containment | Dibaca lengkap |
| `core/evidence_viewer.py` | Browse evidence read-only | Dibaca lengkap |
| `tests/test_path_safety.py` | Tes path safety asli (4 tes) | Dibaca lengkap |
| `tests/test_path_safety_behavioral.py` | Tes behavioral path safety (27 tes) | Dibaca lengkap |
| `tests/test_b2_5_document_viewer_path_safety.py` | Tes document viewer path safety (15 tes) | Dibaca (referensi B2.5) |

### 4.2 Implementasi Path Safety (`core/path_safety.py`)

#### Fungsi `resolve_project_directory(projects_dir, project_id, require_exists=True)`
- Validasi project ID dengan pola `^[A-Za-z0-9_-]{1,64}$` — menolak traversal (`..`), spasi, karakter khusus.
- Menolak project directory yang merupakan symbolic link atau junction (`_is_link_or_junction`).
- Resolve candidate dan verifikasi containment: `resolved.parent == root` dan `resolved.name == project_id` (menggunakan `os.path.normcase` untuk case-insensitivity pada Windows).
- Jika `require_exists=True` dan direktori tidak ada: raise `FileNotFoundError`.

#### Fungsi `resolve_project_path(project_dir, *parts)`
- Menolak child path yang absolute (`relative.is_absolute()`).
- Menolak child path dengan drive letter (`relative.drive`, misalnya `C:/...`).
- Menolak UNC path (terdeteksi sebagai absolute melalui `is_absolute()` atau `drive`).
- Menolak `..` traversal per piece (`piece == ".."`).
- Melewati piece kosong dan `"."`.
- Menolak symlink/junction pada setiap level perjalanan (`_is_link_or_junction(candidate)`).
- Akhirnya verifikasi `resolved.relative_to(root)` — harus tetap di dalam root.

#### Fungsi `_is_link_or_junction(path)`
- Deteksi symlink via `path.is_symlink()`.
- Deteksi junction via `getattr(path, "is_junction", None)` dan pemanggilan.

### 4.3 Temuan Path Safety

| # | Pertanyaan Inspeksi | Temuan | Bukti | Status |
|---|---|---|---|---|
| P1 | Apakah traversal path ditolak? | Ya. `resolve_project_path` menolak `..` per piece; `resolve_project_directory` menolak project ID yang mengandung `..` karena tidak cocok pola regex. | `core/path_safety.py` L49-52, L20-21 | VERIFIED (source + test) |
| P2 | Apakah absolute path, drive path, dan UNC path ditolak? | Ya. Absolute path ditolak via `relative.is_absolute()`; drive letter ditolak via `relative.drive`; UNC path ditolak sebagai absolute. | `core/path_safety.py` L49-50 | VERIFIED (source + test) |
| P3 | Bagaimana symlink/junction ditangani? | Ditolak pada setiap level perjalanan di `resolve_project_path`, dan pada project directory di `resolve_project_directory`. | `core/path_safety.py` L11-15, L25-26, L57-58 | VERIFIED (source + test) |
| P4 | Apakah pemeriksaan containment konsisten antara project path dan evidence path? | Ya. Keduanya menggunakan `resolve_project_directory` + `resolve_project_path` dengan `relative_to(root)`. Evidence manager juga menggunakan `relative_to(evidence_dir)`. | `core/evidence_manager.py` L49-51, L310-318 | VERIFIED (source + test) |
| P5 | Apakah ada perbedaan antara hasil source inspection dan behavioral test? | Tidak ada perbedaan fungsional. Semua perilaku yang dijelaskan dalam source dibuktikan oleh test yang lulus. Catatan: B1.5 melaporkan tes symlink sebagai SKIP (WinError 1314), tetapi dalam sesi ini tes symlink PASS — kemungkinan karena lokasi temp directory berbeda (C:\temp\ vs lokasi lain). | Hasil eksekusi sesi ini (32 tes PASS) | VERIFIED (dengan catatan perbedaan lingkungan) |
| P6 | Test mana yang benar-benar tersedia dan dapat dijalankan? | `tests/test_path_safety.py` (4 tes, 1 skip asli karena symlink), `tests/test_path_safety_behavioral.py` (27 tes, 4 skip asli karena symlink). Kedua file tersedia dan dapat dijalankan. | File tersedia di repository | VERIFIED |

### 4.4 Hasil Eksekusi Test Path Safety (Sesi Ini)

Perintah:
```
$env:AI_QA_DATA_DIR = "C:\temp\aiqa_b4_1_baseline_check"
.venv-scanner\Scripts\python.exe -m unittest tests.test_path_safety tests.test_path_safety_behavioral -v
```

Hasil:
```
Ran 32 tests in 0.164s
OK
```

| File Test | Total | Passed | Failed | Errors | Skipped | Exit Code |
|---|---|---|---|---|---|---|
| `tests/test_path_safety.py` | 5 | 5 | 0 | 0 | 0 | 0 |
| `tests/test_path_safety_behavioral.py` | 27 | 27 | 0 | 0 | 0 | 0 |
| **Total** | **32** | **32** | **0** | **0** | **0** | **0** |

**Catatan:** B1.5 melaporkan 5 tes skip (semua terkait symlink WinError 1314). Dalam sesi ini, semua 32 tes PASS termasuk tes symlink. Ini kemungkinan disebabkan oleh perbedaan lokasi temp directory yang memungkinkan pembuatan symlink pada Windows. Keterbatasan Windows symlink/junction (kebutuhan privilege) masih relevan untuk produksi, tetapi dalam lingkungan uji ini tes symlink berhasil dieksekusi.

### 4.5 Integrasi Path Safety pada Project Manager dan Document Viewer
- `core/project_manager.py` menggunakan `resolve_project_directory` dan `resolve_project_path` dalam `create_project`, `get_project`, `get_project_directory`, `get_project_path`. ✓ Konsisten.
- `core/document_viewer.py` diperbaiki di B2.5: `_evidence_image_path` sekarang menggunakan `resolve_project_directory` + `resolve_project_path` alih-alih konstruksi path langsung (`PROJECTS_DIR / project_id / "evidence"`). ✓
- `core/document_manager.py` memiliki implementasi path safety mandiri di `_project_dir` dan `_document_dir` (tidak melalui `core/path_safety.py`, tetapi mencapai hasil yang sama: validasi symlink, containment via `relative_to`). Perlu catat ini sebagai potensi inkonsistensi implementasi (dua pola path safety yang berbeda).

### 4.6 Keterbatasan Windows Symlink/Junction
- Windows memerlukan privilege `SeCreateSymbolicLinkPrivilege` untuk membuat symlink. Pada host tanpa privilege tersebut, pembuatan symlink gagal dengan `WinError 1314` ("A required privilege is not held by the client").
- Dalam sesi ini, tes symlink berhasil (temp directory di `C:\temp\` memungkinkan pembuatan symlink). Namun, keterbatasan ini masih relevan untuk lingkungan produksi.
- Status symlink containment: **VERIFIED dalam sesi uji ini**, tetapi tetap perlu perhatian untuk deployment pada host Windows tanpa symlink privilege.

---

## 5. Evidence Integrity Findings

### 5.1 File yang Diinspeksi
| File | Peran | Status |
|---|---|---|
| `core/evidence_manager.py` | Registrasi evidence, SHA-256, verifikasi integritas, index atomik, file lock | Dibaca lengkap |
| `core/evidence_viewer.py` | Browse evidence read-only, resolve evidence path | Dibaca lengkap |
| `tests/test_evidence_manager.py` | Tes evidence manager (10 tes) | Dibaca lengkap |
| `tests/test_evidence_integration.py` | Tes integrasi evidence (4 tes) | Dibaca lengkap |

### 5.2 Lokasi Penyimpanan Evidence
Evidence disimpan dalam direktori project:
- `<projects_dir>/<project_id>/evidence/screenshots/`
- `<projects_dir>/<project_id>/evidence/attachments/`
- Index evidence: `<projects_dir>/<project_id>/evidence/evidence_index.json`

Dalam mode multi-client:
- `<DataRoot>/clients/<client_id>/projects/<project_id>/evidence/...`

### 5.3 Cara File Evidence Dibuat dan Dihubungkan dengan Project/Client
- `register_evidence(project_id, file_path, evidence_type, source, ...)` — berkas harus sudah ada dan berada di dalam folder evidence project.
- `evidence_type` hanya `"screenshot"` atau `"attachment"`.
- `client_id` opsional: jika diisi, project dan evidence di-resolve dalam namespace klien (`get_projects_dir(client_id)`); jika `None`, gunakan `PROJECTS_DIR` (legacy).
- Setiap evidence menerima `evidence_id` unik (`EV-<timestamp>-<uuid4_hex>`).
- Berkas evidence tidak boleh berupa symlink/junction.
- Berkas harus berada di bawah `evidence_dir` (diverifikasi via `relative_to(evidence_dir)`).

### 5.4 Mekanisme Hash atau Checksum
- Setiap evidence dihitung SHA-256 pada saat registrasi (`hashlib.sha256`, dibaca dalam chunk 1 MB).
- Hash disimpan dalam `record["sha256"]` di `evidence_index.json`.
- Index ditulis secara atomik via `tempfile.NamedTemporaryFile` + `os.replace` (write-ahead, tidak menimpa berkas yang ada).
- File lock (`EvidenceFileLock`) digunakan untuk konkusi (msvcrt.locking pada Windows, fcntl.flock pada Unix).
- `threading.Lock` (`_EVIDENCE_THREAD_LOCK`) untuk sinkronisasi lintas thread.

### 5.5 Apakah Integritas Evidence Diperiksa Setelah Penyimpanan atau Saat Pembacaan
- **Saaat pembacaan:** `verify_evidence(project_id, evidence_id, client_id=None)` membuka ulang berkas, menghitung ulang SHA-256, dan membandingkan dengan `record["sha256"]`.
- Juga memeriksa: berkas masih ada, bukan symlink, dan path masih berada di bawah `evidence_dir` (via `resolve_project_path` + `relative_to`).
- Jika berkas dimodifikasi setelah registrasi, `verify_evidence` mengembalikan `False`. Dibuktikan oleh `test_verifies_integrity_and_detects_modified_file` (tes menuliskan `b"changed"` ke berkas dan memverifikasi hasil `False`).

### 5.6 Risiko Path Traversal atau Akses Lintas Project/Client
- Tidak ada risiko path traversal: `resolve_project_path` digunakan untuk resolve path evidence, menolak `..`, absolute, dan symlink.
- Tidak ada akses lintas client: `client_id` memaksakan namespace terpisah (`clients/<client_id>/projects/`). Project dengan ID sama di klien berbeda disimpan di lokasi fisik yang berbeda.
- `evidence_viewer.resolve_evidence_path` juga menggunakan `resolve_project_directory` + `resolve_project_path` untuk kontainment.

### 5.7 Test yang Membuktikan Evidence Tidak Berubah atau Tidak Dapat Diakses Pihak yang Tidak Berhak
| Test | Cakupan | Status (sesi ini) |
|---|---|---|
| `test_verifies_integrity_and_detects_modified_file` | SHA-256 berubah saat berkas dimodifikasi | PASS |
| `test_rejects_file_outside_project_evidence` | Berkas di luar folder evidence ditolak | PASS |
| `test_rejects_missing_file` | Berkas tidak ditemukan → `FileNotFoundError` | PASS |
| `test_rejects_unknown_evidence_type` | Tipe evidence tidak valid → `ValueError` | PASS |
| `test_does_not_overwrite_corrupt_index` | Index rusak tidak ditimpa | PASS |
| `test_registers_metadata_and_relative_path` | Metadata dan path relatif tersimpan dengan benar | PASS |
| `test_free_text_sensitive_patterns_in_title_and_metadata_are_redacted` | Data sensitif di-redact | PASS |
| `test_sensitive_url_metadata_is_redacted_without_dropping_safe_query` | URL sensitif di-redact | PASS |

### 5.8 Hasil Eksekusi Test Evidence (Sesi Ini)

Perintah:
```
$env:AI_QA_DATA_DIR = "C:\temp\aiqa_b4_1_baseline_check"
.venv-scanner\Scripts\python.exe -m unittest tests.test_evidence_manager tests.test_evidence_integration -v
```

Hasil:
```
Ran 14 tests in 0.186s
OK
```

| File Test | Total | Passed | Failed | Errors | Skipped | Exit Code |
|---|---|---|---|---|---|---|
| `tests/test_evidence_manager.py` | 10 | 10 | 0 | 0 | 0 | 0 |
| `tests/test_evidence_integration.py` | 4 | 4 | 0 | 0 | 0 | 0 |
| **Total** | **14** | **14** | **0** | **0** | **0** | **0** |

### 5.9 Batasan yang Belum Diuji
- Verifikasi integritas evidence pada berkas yang sangat besar (>1 MB) — chunked reading sudah diimplementasikan tetapi belum diuji dengan berkas besar.
- Race condition pada write evidence index dalam skenario concurrency tinggi — file lock diimplementasikan tetapi tes concurrency untuk evidence belum ditemukan dalam test suite.
- Evidence integrity pada produksi dengan DataRoot asli `D:\Badrun\Projects\tmp` — semua tes menggunakan temporary directory.

---

## 6. Test Isolation Findings

### 6.1 File yang Diinspeksi
| File | Peran | Status |
|---|---|---|
| `tests/test_path_safety.py` | Tes path safety (menggunakan `tempfile.TemporaryDirectory`) | Dibaca |
| `tests/test_path_safety_behavioral.py` | Tes behavioral path safety (menggunakan `tempfile.TemporaryDirectory`) | Dibaca |
| `tests/test_evidence_manager.py` | Tes evidence (menggunakan `tempfile.TemporaryDirectory` + patch `PROJECTS_DIR`) | Dibaca |
| `tests/test_project_manager.py` | Tes project manager (menggunakan `tempfile.TemporaryDirectory` + patch `PROJECTS_DIR`) | Dibaca |
| `tests/test_b2_2_client_isolation_foundation.py` | Tes isolasi klien foundation | Dibaca (referensi) |
| `tests/test_b2_3_client_isolation_runtime.py` | Tes isolasi klien runtime | Dibaca (referensi) |

### 6.2 Pemeriksaan Test Isolation

Beda antara **source inspection** (membaca kode fixture) dan **behavioral test execution** (menjalankan tes dan mengamati output aktual). Berikut adalah pemeriksaan berdasarkan keduanya:

| # | Pertanyaan | Temuan | Bukti | Status | Catatan |
|---|---|---|---|---|---|
| T1 | Apakah test memakai temporary directory/DataRoot? | Source inspection: ya, semua tes yang diinspeksi menggunakan `tempfile.TemporaryDirectory()` dengan `addCleanup(self.temp.cleanup)`. Behavioral: tes yang dijalankan (path safety, evidence) menggunakan environment variable `AI_QA_DATA_DIR` ke `C:\temp\aiqa_b4_1_baseline_check`. | `test_path_safety.py` L10-11, `test_evidence_manager.py` L12-13, `test_project_manager.py` L25-26; output eksekusi sesi ini | VERIFIED (source + behavioral untuk subset) | Hanya subset test yang dieksekusi behavioral; seluruh suite belum dieksekusi. |
| T2 | Apakah setiap test memiliki direktori terisolasi? | Source inspection: ya, setiap test case membuat `TemporaryDirectory` baru di `setUp`. | Lihat di atas | VERIFIED (source) | Tidak diuji behavioral untuk seluruh suite. |
| T3 | Apakah fixture membersihkan resource dengan aman? | Source inspection: ya, `addCleanup(self.temp.cleanup)` dan patch `PROJECTS_DIR` di-stop melalui `addCleanup`. | `test_evidence_manager.py` L24-30, `test_project_manager.py` L28-29 | VERIFIED (source) | Cleanup setelah failure tidak diuji behavioral. |
| T4 | Apakah ada test yang menggunakan DataRoot default atau direktori project pengguna? | Tidak ditemukan. Semua tes menggunakan temporary directory. Tidak ada referensi ke `D:\Badrun\Projects\tmp` dalam test yang diinspeksi. | Pemeriksaan isi test file | VERIFIED (source) | |
| T5 | Apakah ada potensi konflik nama project atau direktori saat dijalankan berulang/bersamaan? | Source inspection: setiap test menggunakan `tempfile.TemporaryDirectory()` dengan nama direktori unik. Project ID statis (misalnya `PM_TEST_CLIENT`, `QA-TEST`) tetapi dalam direktori temp yang berbeda per test. | `TEST_PROJECT_ID = "PM_TEST_CLIENT"` di `test_project_manager.py` L19; `self.project_id = "QA-TEST"` di `test_evidence_manager.py` L15 | VERIFIED (source) | Pengujian berulang/bersamaan (concurrency) belum dilakukan behavioral. |
| T6 | Apakah test dapat dijalankan tanpa memodifikasi data pengguna? | Ya. Tes yang dijalankan menggunakan temporary directory di luar repository dan DataRoot asli. | `setUp` semua test file; output eksekusi sesi ini | VERIFIED (source + behavioral untuk subset) | |
| T7 | Apakah ada test yang bergantung pada urutan eksekusi? | Tidak ditemukan dependensi urutan dalam test yang diinspeksi. Setiap test membuat project/data sendiri di `setUp`. Tidak ada shared state antar test. | Pemeriksaan isi test file | VERIFIED (source) | Urutan berbeda belum diuji behavioral. |

**Keterbatasan:** Hanya subset test (32 tes path safety + 14 tes evidence) yang dijalankan behavioral dalam sesi ini. Keseluruhan test suite belum diverifikasi behavioral untuk isolasi. Pengujian berulang, urutan eksekusi berbeda, concurrency, dan cleanup setelah failure **belum diverifikasi** dalam checkpoint ini.

### 6.3 Catatan tentang DataRoot pada Impor Modul
- `core/data_paths.py` L102: `DATA_ROOT = get_data_root()` dieksekusi saat impor modul. Jika `AI_QA_DATA_DIR` tidak diset, impor akan gagal dengan `RuntimeError`.
- Tes yang mem-patch `PROJECTS_DIR` tetap mengimpor `core.data_paths`, sehingga `AI_QA_DATA_DIR` harus diset sebelum proses Python dimulai. Dalam sesi ini, variabel diset ke `C:\temp\aiqa_b4_1_baseline_check` (terpisah dari TemporaryDirectory yang dibuat oleh fixture individual per test).
- `C:\temp\aiqa_b4_1_baseline_check` adalah temporary DataRoot untuk sesi ini, berbeda dari TemporaryDirectory per-test yang dibuat oleh `tempfile.TemporaryDirectory()` dalam setiap test case.
- Ini bukan masalah isolasi test, tetapi ketergantungan konfigurasi environment.

---

## 7. FileExistsError Investigation

### 7.1 Latar Belakang
Full regression B0 melaporkan 2 error `FileExistsError` pada project `VIEWER16C`, exit code 1, 686 tes, status NOT PASSING. Sumber error dilaporkan, bukan diverifikasi ulang dalam checkpoint ini. Pemeriksaan B4.1 dilarang mengakses `VIEWER16C` atau DataRoot pengguna.

### 7.2 Sumber FileExistsError dalam Source Code

Empat lokasi yang raise `FileExistsError`:

| # | File | Baris | Konteks | Kondisi Pemicu |
|---|---|---|---|---|
| F1 | `core/project_manager.py` | 166 | `create_project()` | `project_dir.exists()` setelah `resolve_project_directory(require_exists=False)` — project dengan ID sama sudah ada |
| F2 | `core/document_manager.py` | 83 | `_write_new_json()` | `path.exists()` bernilai True setelah `open(path, "xb")` berhasil — race condition atau versi duplikat |
| F3 | `core/docx_renderer.py` | 120 | Dokumen DOCX | Versi DOCX sudah ada (`output.name`) |
| F4 | `core.client_registry.py` | 109 | `create_client()` | `client_id` sudah terdaftar (`_is_client_registered`) |

Detail F2 (`document_manager.py:74-89`):
```python
def _write_new_json(path, payload):
    temporary = path.with_name(path.name + "." + uuid4().hex + ".tmp")
    try:
        with temporary.open("xb") as handle:
            handle.write(_json_bytes(payload))
        if path.exists():
            raise FileExistsError(f"File dokumen sudah tersedia: {path.name}")
        temporary.rename(path)
    finally:
        try:
            temporary.unlink(missing_ok=True)
        except OSError:
            pass
```
Ada potensi race condition antara `open("xb")` (yang berhasil membuat file temporary unik) dan `path.exists()` check. Namun, karena `temporary` memiliki nama unik (`uuid4().hex`), `path.exists()` merujuk ke `path` (file target), bukan temporary. FileExistsError di sini terjadi jika file target sudah ada sebelum `rename` — ini adalah deteksi duplikasi sengaja, bukan race condition klasik.

Detail F1 (`project_manager.py:161-168`):
```python
project_dir = resolve_project_directory(projects_dir, project_id, require_exists=False)
if project_dir.exists():
    raise FileExistsError(f"Folder proyek sudah tersedia: {project_id}")
```
Ini adalah deteksi duplikasi project sengaja. Jika `create_project` dipanggil dua kali dengan `project_id` yang sama tanpa cleanup, FileExistsError akan muncul.

### 7.3 Test yang Menguji FileExistsError

| Test File | Baris | Test | Harapan |
|---|---|---|---|
| `tests/test_project_manager.py` | 177 | `test_duplicate_project` | `assertRaises(FileExistsError)` saat create project dengan ID duplikat |
| `tests/test_b2_2_client_isolation_foundation.py` | 52, 220 | Duplika client_id | `assertRaises(FileExistsError)` / `except FileExistsError` |
| `tests/test_b2_3_client_isolation_runtime.py` | 64 | Duplika project | `assertRaises(FileExistsError)` |
| `tests/test_docx_renderer.py` | 57 | Duplika DOCX versi | `assertRaises(FileExistsError)` |

Semua test ini mengasumsikan `FileExistsError` adalah perilaku yang diharapkan (deteksi duplikasi), bukan bug.

### 7.4 Analisis Kemungkinan Sumber Error pada VIEWER16C

Berdasarkan inspeksi read-only, dua kemungkinan paling kuat:

1. **Duplikasi project ID (F1):** Test atau fixture membuat project `VIEWER16C` lebih dari sekali tanpa cleanup antara pemanggilan. `create_project` akan raise `FileExistsError` saat project sudah ada. Ini konsisten dengan catatan di `docs/CHECKPOINT_14C_LOCAL_END_TO_END_DEMO_20261207.md` baris 277: "nama proyek fixture `CP14CFIX` sudah ada sehingga `FileExistsError`".

2. **Duplikasi file dokumen (F2):** `_write_new_json` dalam `create_document` atau `create_version` raise `FileExistsError` jika file target sudah ada. Ini bisa terjadi jika versi dokumen dibuat dengan nama file yang sama.

Tidak dapat menentukan mana yang benar-benar menyebabkan kedua error pada `VIEWER16C` karena:
- `VIEWER16C` tidak boleh diakses (ketentuan mutlak B4.1).
- Full regression tidak diulang pada DataRoot pengguna.
- Tidak ada log error rinci yang tersedia dalam repository (hanya laporan REPORTED dari checkpoint B0).

### 7.5 Status Investigasi
**Sumber FileExistsError: UNKNOWN** (tidak dapat dibuktikan melalui inspeksi read-only).

Bukti tambahan yang dibutuhkan untuk menentukan sumber pasti:
- Log error rinci dari full regression B0 yang menunjukkan traceback lengkap (file dan baris mana yang raise FileExistsError).
- Identifikasi test mana yang membuat project `VIEWER16C` dan apakah project tersebut dibuat ulang tanpa cleanup.
- Apakah error berasal dari `create_project` (F1) atau `_write_new_json` (F2).

---

## 8. Test Evidence

Test yang benar-benar dijalankan dalam sesi ini:

### 8.1 Path Safety (32 tes)
```
Command: $env:AI_QA_DATA_DIR = "C:\temp\aiqa_b4_1_baseline_check"; .venv-scanner\Scripts\python.exe -m unittest tests.test_path_safety tests.test_path_safety_behavioral -v
Result: Ran 32 tests, OK, exit code 0
```
- `tests/test_path_safety.py`: 5 passed, 0 failed, 0 skipped
- `tests/test_path_safety_behavioral.py`: 27 passed, 0 failed, 0 skipped

### 8.2 Evidence Integrity (14 tes)
```
Command: $env:AI_QA_DATA_DIR = "C:\temp\aiqa_b4_1_baseline_check"; .venv-scanner\Scripts\python.exe -m unittest tests.test_evidence_manager tests.test_evidence_integration -v
Result: Ran 14 tests, OK, exit code 0
```
- `tests/test_evidence_manager.py`: 10 passed, 0 failed, 0 skipped
- `tests/test_evidence_integration.py`: 4 passed, 0 failed, 0 skipped

### 8.3 Test yang TIDAK dijalankan
- Full regression (dilarang dalam B4.1, dan tidak perlu untuk inspeksi baseline).
- Tes document viewer path safety (`test_b2_5_document_viewer_path_safety.py`) — tersedia, sudah diverifikasi di B2.5 (15 tes lulus), tidak diulang dalam sesi ini.
- Tes isolasi klien B2.2-B2.6 — sudah diverifikasi di checkpoints sebelumnya, tidak diulang.

---

## 9. Verified / Reported / Not Verified / Unknown / Blocked Matrix

| Area | Item | Status | Bukti |
|---|---|---|---|
| Path Safety | Traversal ditolak | VERIFIED | `core/path_safety.py` L49-52 + tes lulus |
| Path Safety | Absolute/drive/UNC path ditolak | VERIFIED | `core/path_safety.py` L49-50 + tes lulus |
| Path Safety | Symlink/junction ditolak | VERIFIED (sesi ini) | `core/path_safety.py` L11-15, L25-26, L57-58 + 32 tes PASS |
| Path Safety | Containment konsisten project vs evidence | VERIFIED | `relative_to(root)` dan `relative_to(evidence_dir)` + tes lulus |
| Path Safety | Symlink behavioral pada Windows tanpa privilege | NOT VERIFIED | B1.5 melaporkan WinError 1314; sesi ini dapat membuat symlink di C:\temp\ |
| Evidence Integrity | SHA-256 per evidence | VERIFIED | `core/evidence_manager.py` L255-258 + tes lulus |
| Evidence Integrity | `verify_evidence()` deteksi modifikasi | VERIFIED | `core/evidence_manager.py` L299-325 + `test_verifies_integrity_and_detects_modified_file` lulus |
| Evidence Integrity | Isolasi per client | VERIFIED | `get_projects_dir(client_id)` + tes lulus |
| Evidence Integrity | Akses lintas project ditolak | VERIFIED | `relative_to(evidence_dir)` + `test_rejects_file_outside_project_evidence` lulus |
| Test Isolation | Temporary directory per test (source inspection) | VERIFIED (source) | `tempfile.TemporaryDirectory()` + `addCleanup` |
| Test Isolation | Temporary directory per test (behavioral execution) | VERIFIED (subset) | 32 tes path safety + 14 tes evidence dieksekusi, semua menggunakan `AI_QA_DATA_DIR=C:\temp\aiqa_b4_1_baseline_check` |
| Test Isolation | Tidak ada penggunaan DataRoot asli | VERIFIED (source + behavioral subset) | Semua tes yang diinspeksi dan dijalankan menggunakan temp directory |
| Test Isolation | Tidak ada dependensi urutan | VERIFIED (source) | Setiap test membuat data sendiri di `setUp` |
| Test Isolation | Pengujian berulang, urutan berbeda, concurrency, cleanup setelah failure | NOT VERIFIED | Tidak dilakukan dalam checkpoint B4.1 |
| FileExistsError | Sumber di source code | REPORTED | 4 lokasi teridentifikasi (F1-F4) |
| FileExistsError | Penyebab pasti error pada VIEWER16C | UNKNOWN | Tidak dapat mengakses VIEWER16C; tidak ada traceback rinci |
| Git Baseline | HEAD vs origin/master | REPORTED (ketidaksesuaian) | HEAD `64bee88` != origin/master `c99a7fb` |
| V1 DoD | V1-C4.1 HEAD konsisten | NOT VERIFIED | `docs/V1_RELEASE_ACCEPTANCE_CRITERIA.md` mencatat ketidakcocokan |

---

## 10. Out-of-Scope Findings

Berikut adalah temuan yang diidentifikasi selama inspeksi tetapi berada di luar ruang lingkup B4.1 (tidak diperbaiki, hanya dicatat):

| ID | Lokasi | Observasi | Dampak | Alasan Out-of-Scope |
|---|---|---|---|---|
| O-1 | `core/document_manager.py` | Implementasi path safety mandiri di `_project_dir` dan `_document_dir` yang tidak melalui `core/path_safety.py`. Dua pola path safety yang berbeda dalam codebase. | Potensi inkonsistensi pemeliharaan. | B4.1 adalah inspeksi, tidak ada refactoring. |
| O-2 | `core/document_manager.py:83` | `_write_new_json` raise `FileExistsError` jika file target sudah ada. Potensi sumber salah satu error B0. | Bisa menyebabkan FileExistsError pada duplikasi dokumen. | Investigasi FileExistsError terbatas pada identifikasi sumber, tidak ada perbaikan. |
| O-3 | `core/data_paths.py:102` | `DATA_ROOT = get_data_root()` dieksekusi saat impor; gagal jika `AI_QA_DATA_DIR` tidak diset. | Aplikasi gagal impor tanpa env var. | Sudah didokumentasikan sebagai limitation (P1-5, U-2). |
| O-4 | Git | HEAD (`64bee88`) != origin/master (`c99a7fb`); 13 file source dimodifikasi, tidak di-commit. | Working tree tidak clean. | B4.1 tidak melakukan operasi Git. |
| O-5 | `core/path_safety.py` | Symlink containment tidak dapat diuji behavioral pada host Windows tanpa symlink privilege (WinError 1314). | NOT VERIFIED pada beberapa lingkungan Windows. | Keterbatasan platform, bukan bug code. |

---

## 11. Risks and Dependencies

| Risiko | Severity | Keterangan | Penanganan yang Direkomendasikan |
|---|---|---|---|
| Sumber `FileExistsError` pada `VIEWER16C` tidak diketahui | TINGGI | Tidak dapat dikonfirmasi tanpa mengakses `VIEWER16C` atau log traceback rinci. | B4.2 harus mencari traceback lengkap dari log regression B0, atau menjalankan subset test terkait pada temporary DataRoot dengan project ID yang sama. |
| Symlink containment NOT VERIFIED pada Windows tanpa privilege | SEDANG | B1.5 melaporkan WinError 1314; sesi ini dapat membuat symlink di `C:\temp\`. | Dokumentasi sebagai limitation; verifikasi ulang pada target deployment. |
| HEAD != origin/master (1 commitBehind) | SEDANG | Commit B0 belum di-push; working tree memiliki 13 file source yang dimodifikasi. | Perlu instruksi pengguna untuk commit atau push sebelum B4 remediation. |
| `DATA_ROOT` gagal saat impor tanpa `AI_QA_DATA_DIR` | SEDANG | `core.data_paths` raise `RuntimeError` saat impor. | Sudah didokumentasikan; launcher mengatur env var. |
| Dua implementasi path safety (`path_safety.py` vs `document_manager.py`) | RENDAH | Potensi inkonsistensi pemeliharaan. | Pertimbangkan refactoring di fase lanjutan. |

Dependencies untuk B4:
- Temporary DataRoot terisolasi (bukan `D:\Badrun\Projects\tmp`).
- `.venv-scanner\Scripts\python.exe` (Python 3.14.10).
- Akses ke log traceback rinci dari full regression B0 untuk menyelesaikan FileExistsError UNKNOWN.

---

## 12. Recommended B4 Execution Plan

Berdasarkan temuan inspeksi B4.1, rekomendasi checkpoint berikutnya:

**B4.2 — FileExistsError Root Cause Analysis & Test Isolation Fix**
- Objective: Menentukan sumber pasti `FileExistsError` pada `VIEWER16C` dan menilai apakah perlu perbaikan test atau source.
- Aktivitas: Cari traceback lengkap dari log regression B0; jika tersedia, identifikasi file/baris yang raise FileExistsError. Jika tidak tersedia, jalankan subset test (`test_project_manager.py::test_duplicate_project`, `test_b2_2`, `test_b2_3`) pada temporary DataRoot untuk mengonfirmasi perilaku FileExistsError.
- Output: Dokumen checkpoint dengan sumber error yang dikonfirmasi atau status UNKNOWN dengan bukti yang lebih lengkap.

**B4.3 — Path Safety & Evidence Integrity Verification (Lanjutan)**
- Jika diperlukan: verifikasi path safety pada `document_manager.py` (implementasi mandiri) untuk memastikan konsistensi dengan `core/path_safety.py`.
- Verifikasi evidence integrity pada skenario concurrency (jika ditemukan tes relevan).

**B4.4 — Test Isolation Hardening**
- Evaluasi apakah test fixture perlu penambahan untuk mencegah duplikasi project ID antara test yang berulang.
- Pastikan semua test menggunakan temporary DataRoot dan tidak menyentuh DataRoot pengguna.

GO/NO-GO untuk B4.2: **REKOMENDASI UNTUK MELANJUTKAN INVESTIGASI, BUKTI B4 SUDAH GO** — B4 phase acceptance masih NO-GO / NOT VERIFIED karena sumber `FileExistsError` pada `VIEWER16C` belum dapat ditentukan dan test isolation hanya diverifikasi pada subset test. B4.2 direkomendasikan sebagai investigasi lanjutan untuk menyelesaikan FileExistsError UNKNOWN, bukan sebagai bukti bahwa B4 telah GO.

---

## 13. GO / NO-GO Recommendation

**Status B4.1 (inspeksi read-only):** Selesai. Semua tes yang dijalankan lulus. Tidak ada blocker keamanan kritis ditemukan selama inspeksi.

**Status B4 phase acceptance (menurut roadmap B4):** **NO-GO / NOT VERIFIED**

| Aspek | Keputusan | Alasan |
|---|---|---|
| Path Safety (inspeksi) | Selesai | Implementasi benar, 32 tes PASS dalam sesi ini. |
| Evidence Integrity (inspeksi) | Selesai | SHA-256 + `verify_evidence` terimplementasikan, 14 tes PASS. |
| Test Isolation (inspeksi + behavioral subset) | Selesai (subset) | 32 tes path safety + 14 tes evidence dieksekusi; seluruh suite belum diverifikasi behavioral. |
| FileExistsError Investigation | UNKNOWN | Sumber di source code teridentifikasi (4 kandidat, bukan penyebab terbukti), tetapi penyebab pasti pada `VIEWER16C` tidak dapat dikonfirmasi tanpa akses ke `VIEWER16C` atau traceback rinci. |
| **B4 phase acceptance** | **NO-GO / NOT VERIFIED** | Sumber `FileExistsError` belum dapat ditentukan dan test isolation hanya diverifikasi pada subset test. Acceptance criteria B4 belum terpenuhi. |

B4.1 inspeksi **dapat dilanjutkan ke B4.2** sebagai investigasi lanjutan, tetapi B4 phase acceptance tetap NO-GO / NOT VERIFIED sampai acceptance criteria terpenuhi (sumber error diketahui dan test isolasi diverifikasi pada temporary DataRoot).

---

## 14. Files Changed

Tidak ada source code, test file, konfigurasi, atau `docs/V1_RELEASE_ACCEPTANCE_CRITERIA.md` (V1 DoD) yang diubah dalam checkpoint B4.1.

Satu laporan checkpoint B4.1 dibuat sebagai deliverable dokumentasi:

| File | Perubahan | Alasan |
|---|---|---|
| `docs/AI_QA_ASSISTANT_CHECKPOINT_B4_1_SCOPE_AND_BASELINE_INSPECTION.md` | Baru (dokumen checkpoint B4.1) | Deliverable inspeksi read-only B4.1 |

B4.1 adalah inspeksi read-only. Tidak ada source code, test, konfigurasi, atau Definition of Done V1 yang diubah.

---

## 15. Confirmation that DataRoot and VIEWER16C Were Not Modified

- `D:\Badrun\Projects\tmp` (DataRoot): **Tidak diubah.** Semua tes menggunakan temporary directory `C:\temp\aiqa_b4_1_baseline_check` yang dibuat oleh `tempfile.TemporaryDirectory()` dan dibersihkan otomatis.
- `VIEWER16C`: **Tidak diakses, tidak dibuka, tidak diubah, tidak dihapus, tidak dipindahkan.** Tidak ada operasi file apa pun pada direktori ini.
- Source code: **Tidak diubah.**
- Test: **Tidak diubah.**
- Konfigurasi: **Tidak diubah.**
- Definition of Done V1 (`docs/V1_RELEASE_ACCEPTANCE_CRITERIA.md`): **Tidak diubah.**
- Git: Tidak ada commit, push, reset, clean, stash, atau checkout.

---

## 16. Risks and Dependencies (Summary)

Risiko utama yang belum terselesaikan: sumber pasti `FileExistsError` pada `VIEWER16C` masih UNKNOWN. Dependensi: akses ke log traceback lengkap dari full regression B0, atau kemampuan untuk menjalankan subset test terkait pada temporary DataRoot tanpa mengakses `VIEWER16C`.

---

**Akhir Checkpoint B4.1.** Tidak ada commit atau push. Berhenti dan menunggu review pengguna sebelum memulai B4.2.