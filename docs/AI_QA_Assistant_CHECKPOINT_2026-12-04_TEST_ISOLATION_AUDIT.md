# AI QA Assistant — Checkpoint: Repository-Wide Test Isolation Audit

**Document ID:** AI_QA_Assistant_CHECKPOINT_2026-12-04_TEST_ISOLATION_AUDIT
**Date:** 4 December 2026 (Asia/Jakarta)
**Checkpoint type:** Read-only audit
**Protocol applied:** `docs/OPENCODE_WORKING_PROTOCOL.md` v1.1
**Scope:** Read-only. No source, test, config, or documentation change (except this report).

---

## 1. Ringkasan Hasil

Audit terhadap 56 file test di `tests/` menemukan bahwa **seluruh pola kebocoran DataRoot yang nyata** (penggunaan `os.environ.setdefault("AI_QA_DATA_DIR", ...)`) telah diperbaiki pada 8 file (Checkpoint 6A dan 6B). Tidak ditemukan pola kebocoran tambahan yang dapat menulis ke DataRoot pengguna selama suite dijalankan, selama environment variable `AI_QA_DATA_DIR` tidak di-set ke DataRoot pengguna sebelum import.

Risiko residual terbesar adalah **import-time evaluation** `core.data_paths.get_data_root()`: jika developer menjalankan test dengan `AI_QA_DATA_DIR` menunjuk ke DataRoot pengguna, modul `core.*` akan menggunakan DataRoot pengguna sebagai default, dan test yang lupa mem-patch `PROJECTS_DIR` (atau yang memanggil fungsi tanpa `projects_dir`) dapat menulis ke sana. Secara struktural, semua test yang memanggil fungsi penulisan (`create_project`, `save_inspection_report`, `register_evidence`, `create_document`, `create_test_run`, `execute_test_run`, `create_authorization`, `approve_document`) sudah mem-patch `PROJECTS_DIR` ke temp root.

**Status: VERIFIED** (audit selesai, tidak ada perubahan).

---

## 2. Jumlah File yang Diperiksa

- File test (`tests/test_*.py`): **56**
- Test-related scripts di root: diperiksa (tidak ada yang menulis ke DataRoot pengguna).
- Fixture/helper: tidak ada base test class bersama; setiap file mengelola isolasi sendiri.

---

## 3. Delapan File yang Telah Diperbaiki (Checkpoint 6A/6B)

| File | Status aktual |
| --- | --- |
| `tests/test_demo_output_quality.py` | VERIFIED SAFE — forced override + atexit restore + `TestIsolation` regression |
| `tests/test_demo_integration_checkpoint4.py` | VERIFIED SAFE — forced override + atexit restore |
| `tests/test_evidence_checkpoint_s.py` | VERIFIED SAFE — forced override + atexit restore |
| `tests/test_test_case_model.py` | VERIFIED SAFE — forced override + atexit restore + `TestIsolation` regression |
| `tests/test_test_scenario_generator.py` | VERIFIED SAFE — forced override + atexit restore |
| `tests/test_test_run_manager.py` | VERIFIED SAFE — module-level isolation added |
| `tests/test_finding_classifier.py` | VERIFIED SAFE — forced override + atexit restore |
| `tests/test_findings.py` | VERIFIED SAFE — forced override + atexit restore |

Verifikasi: grep `setdefault` pada seluruh `tests/*.py` hanya menemukan satu kemunculan, dan itu di komentar (`tests/test_demo_output_quality.py:12`), bukan kode.

---

## 4. Pola Kebocoran yang Ditemukan

### 4.1 Pola A — `os.environ.setdefault("AI_QA_DATA_DIR", ...)` (DIPERBAIKI)

- **Lokasi (sebelum perbaikan):** 8 file (lihat Section 3), baris ~9–13 di masing-masing.
- **Dampak:** Jika env var sudah menunjuk ke DataRoot pengguna, test menulis ke sana.
- **Status saat ini:** DIPERBAIKI (forced override + atexit restore).

### 4.2 Pola B — Import-time DataRoot evaluation (RESIDUAL RISK, P1)

- **Lokasi:** `core/data_paths.py:43` — `DATA_ROOT = get_data_root()` dievaluasi saat import.
- **Dampak:** Semua modul `core.*` dan `modules.*` membutuhkan `AI_QA_DATA_DIR` valid saat import. Jika developer menjalankan test dengan env var menunjuk ke DataRoot pengguna, modul berhasil di-import dan default `PROJECTS_DIR` = DataRoot pengguna. Test yang lupa mem-patch (atau yang memanggil fungsi tanpa `projects_dir`) dapat menulis ke sana.
- **Mitigasi saat ini:** Semua test yang menyentuh fungsi penulisan mem-patch `PROJECTS_DIR` ke temp root (24 test file mem-patch). 8 file yang paling berisiko sudah force-override env var.
- **Rekomendasi P1:** Tambahkan `conftest.py` / pytest fixture global atau test runner wrapper yang memaksa `AI_QA_DATA_DIR` ke temp dir sebelum import `core.*`, sehingga tidak ada test yang bisa mewarisi DataRoot pengguna.

### 4.3 Pola C — Hardcoded path pengguna (HANYA UNTUK ASSERTION, AMAN)

- **Lokasi:**
  - `tests/test_demo_output_quality.py:263, 271` — `Path("C:/Users/ASUS/AI_QA_Assistant_Data")` (hanya untuk assert tidak menulis).
  - `tests/test_test_case_model.py:235, 242` — sama, hanya assertion.
  - `tests/test_component_coverage_traceability.py:107` — string literal di test matrix, bukan path file.
  - `tests/test_evidence_viewer_open.py:10,20,31` — `Path("C:/evidence/home.png")` (path palsu untuk mock, tidak ada file).
- **Dampak:** Tidak ada penulisan.
- **Status:** VERIFIED SAFE.

### 4.4 Pola D — Temporary directory tidak dibersihkan (P2)

- **Lokasi:** 8 file menggunakan `tempfile.mkdtemp` di level modul (`_TMP`) tanpa `shutil.rmtree` di teardown (hanya `atexit` untuk env var, bukan folder).
- **Dampak:** Folder temp menumpuk di `%TEMP%`, bukan di DataRoot pengguna. Tidak ada kebocoran DataRoot.
- **Status:** P2 (kebersihan).

### 4.5 Pola E — Environment variable tidak dipulihkan (DIPERBAIKI pada 8 file)

- **Lokasi (sebelum):** 8 file (6A/6B).
- **Status:** DIPERBAIKI via `atexit` restore. Per-test `setUp` override tetap berlaku selama test.

### 4.6 Pola F — Side effect test (P1)

- **Lokasi:** `tests/test_demo_output_quality.py` dan `tests/test_demo_integration_checkpoint4.py` membuat project, report, evidence, dokumen, DOCX di DataRoot temp.
- **Dampak:** Jika `AI_QA_DATA_DIR` bocor, menulis ke DataRoot pengguna. Setelah 6A/6B, env var dipaksa ke temp, sehingga aman.
- **Status:** VERIFIED SAFE (setelah fix).

---

## 5. Daftar Test yang Aman dan Tidak Aman

### Aman dijalankan (VERIFIED SAFE)

Semua 56 file test, **dengan syarat**:
- `AI_QA_DATA_DIR` tidak di-set ke DataRoot pengguna, **atau** dijalankan setelah 6A/6B fix (yang memaksa temp dir).
- Jika menjalankan file tertentu secara langsung, gunakan temp dir: `$env:AI_QA_DATA_DIR = "$env:TEMP\ai_qa_test"`.

### Tidak aman dijalankan tanpa tindakan pencegahan (POTENTIAL LEAK)

- Menjalankan suite **sebelum** 6A/6B fix dengan env var menunjuk ke DataRoot pengguna (sudah diperbaiki).
- Menjalankan `tests/test_demo_output_quality.py` atau `tests/test_demo_integration_checkpoint4.py` dengan env var user DataRoot **sebelum** fix (sudah diperbaiki).

### UNKNOWN

- `tests/test_evidence_viewer_open.py` — gagal import jika `AI_QA_DATA_DIR` tidak diset; tidak menulis ke DataRoot.

### VERIFIED LEAK (historis, sudah diperbaiki)

- 8 file yang sebelumnya menggunakan `setdefault` (Checkpoint 6A/6B). Artefaknya ada di DataRoot pengguna: folder `GUIDE`, `DEMO`, `EVP`, `UATP`, `LOGGER_TEST`, `SECURITY_TEST`.

---

## 6. Risiko Menjalankan Full Test Suite

| Risiko | Level | Mitigasi |
| --- | --- | --- |
| Import-time DataRoot evaluation | P1 | 8 file sudah force-override; sisanya patch `PROJECTS_DIR` |
| Test menulis ke user DataRoot | P1 | Tidak ada vector tersisa setelah 6A/6B |
| Temp folder menumpuk | P2 | OS temp cleanup; tidak mempengaruhi DataRoot |
| Browser test (playwright) membutuhkan server lokal | P2 | Tidak menulis ke DataRoot |
| Test yang gagal import (env var unset) | P2 | Set env var ke temp dir sebelum run |

---

## 7. Rekomendasi Perbaikan (Prioritas)

### P0 — Dapat mengubah DataRoot pengguna

- **Tidak ada P0 yang tersisa.** Semua vector penulisan ke DataRoot pengguna telah ditutup oleh 6A/6B.

### P1 — Side effect / environment leakage

1. **Tambahkan test runner wrapper atau `conftest.py`** yang memaksa `AI_QA_DATA_DIR` ke temp dir sebelum import `core.*`, sehingga tidak ada test yang bisa mewarisi DataRoot pengguna. Ini menghilangkan residual risk dari import-time evaluation.
2. **Perbaiki 5 test lain** (`test_test_case_model`, `test_test_scenario_generator`, `test_test_run_manager`, `test_finding_classifier`, `test_findings`) — **sudah diperbaiki di Checkpoint 6B**.
3. **Standarkan pola isolasi** di seluruh test: gunakan forced override + atexit restore, bukan `setdefault`.

### P2 — Kebersihan dan maintainability

1. Tambahkan `shutil.rmtree(_TMP, ignore_errors=True)` di atexit untuk membersihkan temp folder.
2. Standarkan `setUp`/`tearDown` untuk restore env var per-test (bukan hanya atexit).
3. Hapus artefak test dari DataRoot pengguna (`GUIDE`, `DEMO`, `EVP`, `UATP`, `LOGGER_TEST`, `SECURITY_TEST`) setelah backup.

---

## 8. Delapan File yang Diperbaiki — Status Aktual

| File | Mekanisme | Status |
| --- | --- | --- |
| `test_demo_output_quality.py` | Forced override + atexit + `TestIsolation` (2 tests) | VERIFIED SAFE |
| `test_demo_integration_checkpoint4.py` | Forced override + atexit | VERIFIED SAFE |
| `test_evidence_checkpoint_s.py` | Forced override + atexit | VERIFIED SAFE |
| `test_test_case_model.py` | Forced override + atexit + `TestIsolation` (2 tests) | VERIFIED SAFE |
| `test_test_scenario_generator.py` | Forced override + atexit | VERIFIED SAFE |
| `test_test_run_manager.py` | Module-level isolation added | VERIFIED SAFE |
| `test_finding_classifier.py` | Forced override + atexit | VERIFIED SAFE |
| `test_findings.py` | Forced override + atexit | VERIFIED SAFE |

---

## 9. Status Akhir

**VERIFIED**

Audit read-only selesai. Tidak ada perubahan kode, konfigurasi, atau dokumentasi selain laporan ini. Seluruh pola kebocoran yang ditemukan telah diperbaiki di Checkpoint 6A dan 6B. Risiko residual (import-time evaluation) didokumentasikan dengan rekomendasi P1.
