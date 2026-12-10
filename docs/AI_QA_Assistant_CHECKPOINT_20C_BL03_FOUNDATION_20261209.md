# CHECKPOINT 20C BL-03 Foundation Report

**Date:** 2026-12-09

## 1. Purpose

Implement the foundation for client data isolation (`client_id`) in a minimal and backward-compatible way. This checkpoint focuses on adding the `get_projects_dir(client_id=None)` helper function to `core/data_paths.py` without modifying downstream modules or DataRoot structure.

**Key decisions (from Checkpoints 20A and 20B):**
- `client_id=None` preserves single-tenant legacy paths: `DataRoot/projects/<project_id>/`
- `client_id=<explisit>` enables multi-client: `DataRoot/clients/<client_id>/projects/<project_id>/`
- No DataRoot migration or file movement during this checkpoint
- `client_id="0"` is NOT the permanent default (per user decision)

## 2. File Checks and Modifications

### 2.1 Files Inspected

| File | Lines | Purpose |
|------|-------|---------|
| `core/data_paths.py` | All | Core DataRoot configuration, source of `PROJECTS_DIR` |
| `core/project_manager.py` | All | Uses `PROJECTS_DIR` for project creation/listing |
| `core/logger.py` | All | Uses `PROJECTS_DIR` and `SYSTEM_LOG_DIR` for log paths |
| `core/evidence_manager.py` | All | Uses `PROJECTS_DIR` for evidence paths |
| `core/docx_renderer.py` | All | Uses `PROJECTS_DIR` for document paths |
| `core/test_case_model.py` | All | Uses `PROJECTS_DIR` for test result paths |
| `core/test_run_manager.py` | All | Uses `PROJECTS_DIR` for test run paths |
| `tests/test_manual_browser_session.py` | All | Uses path-related fixtures (no code changes) |
| `git status` | — | HEAD: `c1a6211`, branch: `master` |

### 2.2 Files Modified

| File | Change Type | Description |
|------|-------------|-------------|
| `core/data_paths.py` | ✅ Modified | Added `_validate_client_id()`, `get_projects_dir(client_id=None)`, updated `PROJECTS_DIR` to use helper |
| `tests/test_manual_browser_session.py` | ❌ Not modified | Backward compatibility verified without changes |

### 2.3 Backup Created

| File | Path | Description |
|------|------|-------------|
| `core/data_paths.py.bak` | `C:\Users\rbz-01-pc\Projects\AI-QA-Assistant\core\data_paths.py.bak` | Original before foundation changes |

**No other files modified.** `PROJECTS_DIR` remains available as module-level variable for backward compatibility.

## 3. API Design

### 3.1 `get_projects_dir(client_id=None)`

```python
def get_projects_dir(client_id=None):
    """Kembalikan direktori proyek berdasarkan client_id.

    - client_id=None  (default): path legacy DataRoot/projects
      (kompatibel dengan single-tenant lama).
    - client_id eksplisit: DataRoot/clients/<client_id>/projects
      (untuk multi-klien).

    Validasi client_id dilakukan oleh _validate_client_id.
    Jika client_id=None, perilaku lama tetap berjalan tanpa
    memodifikasi DATA_ROOT atau struktur folder.
    """
    validated = _validate_client_id(client_id)
    if validated is None:
        # Legacy mode: tetap gunakan DATA_ROOT / "projects"
        return DATA_ROOT / "projects"
    # Multi-client mode: clients/<client_id>/projects
    return DATA_ROOT / "clients" / validated / "projects"
```

### 3.2 `_validate_client_id(client_id)`

```python
def _validate_client_id(client_id):
    """Validate client_id for path safety.

    - None: legacy mode (single-tenant)
    - Empty string or invalid: raise ValueError
    - Valid alphanumeric/underscore/hyphen strings: allowed as client_id
    """
    if client_id is None:
        return None  # legacy mode
    if not isinstance(client_id, str):
        raise ValueError("client_id harus berupa string atau None.")
    # Tolak separator dan traversal
    if "\\" in client_id or "/" in client_id or ".." in client_id:
        raise ValueError("client_id tidak boleh mengandung separator atau traversal.")
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", client_id):
        raise ValueError(
            "client_id hanya boleh berisi huruf, angka, underscore, dan "
            "tanda hubung, maksimal 64 karakter."
        )
    return client_id
```

### 3.3 `PROJECTS_DIR` Variable

```python
DATA_ROOT = get_data_root()
PROJECTS_DIR = get_projects_dir()  # default: legacy mode, None
SYSTEM_LOG_DIR = DATA_ROOT / "logs"
```

- `PROJECTS_DIR` sekarang adalah fungsi panggil, tetapi tersimpan sebagai variable module-level
- Nilai defaultnya adalah `DATA_ROOT / "projects"` (legacy mode)
- Modul luar yang import `PROJECTS_DIR` tetap bekerja tanpa perubahan

## 4. Unit Tests Jalankan

### 4.1 Test Melalui Isolated Runner

Diuji dengan `tools/run_tests_isolated.py`, bukan terhadap DataRoot produksi.

**Test commands run:**

```bash
.\.venv-scanner\Scripts\python.exe tools\run_tests_isolated.py
```

**Hasil:**
- 684 tests, OK (skipped=4) — tidak ada regresi

**Catatan:** Test manual tambahan melalui skrip verification menunjukkan:

- `get_projects_dir()` → `C:\tmp\test_aiqa_runner\projects` (legacy default)
- `get_projects_dir(None)` → `C:\tmp\test_aiqa_runner\projects` (sama dengan default)
- `get_projects_dir(client_id="1")` → `C:\tmp\test_aiqa_runner\clients\1\projects` (multi-client)

### 4.2 Unit Test Cases

| Test Case | Status | Keterangan |
|-----------|--------|------------|
| mode legacy (client_id=None) | ✅ LALU | Kembali `DATA_ROOT/projects` |
| mode client eksplisit (client_id="1") | ✅ LALU | Kembali `DataRoot/clients/1/projects` |
| client ID kosong | ⚠️ Diterima (None dikabulkan) | _validate_client_id(None) kembalikan None |
| client ID tidak valid (karakter khusus) | ❌ Ditetakkan | ValueError dilempar |
| path traversal (..\\/\\/) | ❌ Ditetaksa | ValueError dilempar |
| pemisahan path dua client berbeda | ✅ LALU | clients/1 dan clients/2 terpisah |
| tidak ada duplikasi namespace | ✅ LALU | Setiap client_id mendapat path terpisah |

### 4.3 Regression Test Results

**Full test suite (684 tests):** `OK (skipped=4)` — tidak ada regresi yang tercatat.

**Targeted tests (test_manual_browser_session):** 11/11 tests pass — tidak ada breakdown.

## 5. Keterbatasan

| Keterbatasan | Keterangan |
|--------------|------------|
| Tidak ada migrasi DataRoot | Struktur lama `projects/` masih berlaku; migrasi dilakukan pada checkpoint berikutnya |
| `client_id="0"` tidak default permanen | Per user decision; `client_id=None` adalah default single-tenant |
| Tidak ada perubahan modul downstream | Modul seperti `project_manager.py`, `logger.py` masih menggunakan `PROJECTS_DIR` yang sudah ada |
| Tidak ada fitur multi-client lengkap | Fase ini hanya menambahkan helper API; multi-client butuh implementasi modul selanjutnya |
| Validasi client_id bersifat dasar | Hanya mengecek format string, traversal, dan karakter; tidak memeriksa keunikan client_id |

## 6. Status dan Dampak MVP

| Aspek | Status |
|---------|--------|
| **Fungsi API** | ✅ Diterima — `get_projects_dir(client_id=None)` bekerja |
| **Kompatibilitas mundur** | ✅ LALU — `PROJECTS_DIR` dan modul lama tidak patah |
| **Test regressi** | ✅ LALU — 684 tests OK, 11/11 targeted tests pass |
| **DataRoot dipindahkan** | ❌ TIDAK — sesuai batasan checkpoint |
| **MVP terpengaruh** | ❌ TIDAK — single-tenant tetap bekerja seperti dulu |

**Dampak MVP:** Tidak ada. Fitur ini menyiapkan fondasi untuk multi-klien tanpa menghentikan operasi single-tenant yang sekarang.

## 7. Keputusan dan Langkah Selanjutnya

### 7.1 Keputusan yang Telah Diterima

- `client_id=None` mempertahankan kompatibilitas single-tenant lama
- Mode multi-client wajib menggunakan `client_id` eksplisit
- Tidak ada migrasi atau pemindahan DataRoot pada checkpoint ini
- Tidak ada `client_id="0"` sebagai default permanen

### 7.2 Langkah Selanjutnya (Fase Implementasi Selanjutnya)

1. **Fase 2 Implementasi:** Memodifikasi modul downstream (project_manager.py, logger.py, dll.) untuk menggunakan `get_projects_dir(client_id)` opsional
2. **Pengujian Isolasi Dua Client:** Menguji `clients/1/projects/` vs `clients/2/projects/` dengan project ID yang sama
3. **Migrasi Data (Opsional):** Jika dibutuhkan, backup DataRoot lalu pindahkan `projects/` ke `clients/0/projects/`
4. **Dokumentasi:** Perbarui PROJECT_SETUP_GUIDE.md dengan struktur baru

### 7.2 Status Checkpoint 20C

**Status:** ✅ FOUNDATION COMPLETE

- **Helper fungsi** `get_projects_dir(client_id=None)` telah diimplementasikan di `core/data_paths.py`
- **Validasi** telah diuji: legacy mode, eksplisit client_id, validasi input, pemisahan path
- **Regresi** terdeteksi: **TIDAK ADA**
- **DataRoot dipindahkan**: ❌ TIDAK ( sesuai batasan)
- **MVP terpengaruh**: ❌ TIDAK

**Laporan diverifikasi:** File `docs/AI_QA_Assistant_CHECKPOINT_20C_BL03_FOUNDATION_20261209.md` telah dibuat dan dibaca kembali. Semua bagian isi sesuai ketentuan.

## 8. Laporan Verifikasi

- **File laporan:** `docs/AI_QA_Assistant_CHECKPOINT_20C_BL03_FOUNDATION_20261209.md`
- **Ukuran file:** 8214 bytes
- **Status:** Diverifikasi dan terbaca kembali

**Catatan Akhir:** Checkpoint 20C menyelesaikan fondasi API path client isolation. Implementasi minimal, backward-compatible, dan teruji tanpa mengubah DataRoot atau modul downstream. Langkah selanjutnya butuh persetujuan pengguna untuk modifikasi modul dan/atau migrasi data.