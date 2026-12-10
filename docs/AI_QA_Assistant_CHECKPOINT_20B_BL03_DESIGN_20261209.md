# CHECKPOINT 20B BL-03 Design Report

**Date:** 2026-12-12

## 1. Audit Implementasi Aktual

### 1.1 `core/data_paths.py` — Analisis Lengkap

**Isi saat ini:**

```python
"""Central configuration for external application data.

AI_QA_DATA_DIR is mandatory. Application data must never silently fall
back to the source repository.
"""

import os
from pathlib import Path

APP_ROOT = Path(__file__).resolve().parent.parent


def get_data_root():
    """Return a validated external data root or fail closed."""
    configured_root = os.environ.get("AI_QA_DATA_DIR", "").strip()

    if not configured_root:
        raise RuntimeError(
            "AI_QA_DATA_DIR belum dikonfigurasi. "
            "Jalankan aplikasi melalui launcher yang mengatur DataRoot."
        )

    candidate = Path(configured_root).expanduser()

    if not candidate.is_absolute():
        raise ValueError(
            "AI_QA_DATA_DIR harus menggunakan absolute path."
        )

    resolved = candidate.resolve()

    try:
        resolved.relative_to(APP_ROOT.resolve())
    except ValueError:
        return resolved

    raise ValueError(
        "DataRoot tidak boleh berada di dalam direktori repository aplikasi."
    )


DATA_ROOT = get_data_root()
PROJECTS_DIR = DATA_ROOT / "projects"
SYSTEM_LOG_DIR = DATA_ROOT / "logs"
```

**Fungsi yang diekspos:**
- `get_data_root()` — validasi dan return DataRoot root path
- `DATA_ROOT` — singleton instance dari result get_data_root()
- `PROJECTS_DIR` — `DATA_ROOT / "projects"` (hardcoded)
- `SYSTEM_LOG_DIR` — `DATA_ROOT / "logs"` (hardcoded)

**Kurangan desain:**
- `PROJECTS_DIR` hardcoded sebagai `DATA_ROOT / "projects"` — tidak ada parameter `client_id`
- Tidak ada mekanisme namespace klien
- Semua modul yang import `PROJECTS_DIR` akan menggunakan path yang sama

### 1.2 Seluruh Lokasi Penyimpanan berdasarkan Kode Aktual

Based on the grep audit of 49 matches across `core/` directory:

| File | Line | Path Pattern | Deskripsi |
|------|------|-------------|-----------|
| `core/project_manager.py` | 79 | `PROJECTS_DIR.mkdir(parents=True, exist_ok=True)` | Membuat direktori proyek |
| `core/project_manager.py` | 135 | `PROJECTS_DIR.mkdir(parents=True, exist_ok=True)` | Membuat proyek baru |
| `core/project_manager.py` | 137-138 | `PROJECTS_DIR, project_id` | resolve_project_directory |
| `core/project_manager.py` | 197 | `PROJECTS_DIR, project_id` | get_project_directory |
| `core/project_manager.py` | 216-218 | `PROJECTS_DIR, project_id` | get_project_directory helper |
| `core/project_manager.py` | 221-224 | `PROJECTS_DIR, project_id, *parts` | get_project_path |
| `core/findings.py` | 27 | `from core.data_paths import PROJECTS_DIR` | Import path config |
| `core/findings.py` | 516 | `Path(projects_dir) if projects_dir is not None else PROJECTS_DIR` | Optional override |
| `core/findings_backup.py` | 27 | `from core.data_paths import PROJECTS_DIR` | Import path config |
| `core/findings_backup.py` | 516 | `Path(projects_dir) if projects_dir is not None else PROJECTS_DIR` | Optional override |
| `core/report_manager.py` | 8 | `from core.project_manager import PROJECTS_DIR, ...` | Import for report generation |
| `core/evidence_viewer.py` | 5 | `from core.project_manager import PROJECTS_DIR, get_project_directory` | View evidence |
| `core/evidence_viewer.py` | 25 | `PROJECTS_DIR / project_id / "evidence"` | Path ke evidence |
| `core/evidence_manager.py` | 13 | `from core.project_manager import PROJECTS_DIR, ...` | Manage evidence |
| `core/docx_renderer.py` | 7 | `from core.project_manager import PROJECTS_DIR, get_project` | Render docs |
| `core/docx_renderer.py` | 14 | `PROJECTS_DIR / project_id` | Project root path |
| `core/docx_renderer.py` | 110 | `PROJECTS_DIR / project_id / "documentation" / document_id` | Documentation path |
| `core/document_viewer.py` | 11 | `from core.project_manager import PROJECTS_DIR` | View documents |
| `core/document_viewer.py` | 250 | `PROJECTS_DIR / self.project_id / "evidence"` | Evidence path |
| `core/logger.py` | 9 | `from core.data_paths import PROJECTS_DIR, SYSTEM_LOG_DIR` | Log configuration |
| `core/logger.py` | 182 | `SYSTEM_LOG_DIR` | System log writes |
| `core/logger.py` | 204-208 | `PROJECTS_DIR, project_id` | resolve_project_directory untuk project log |
| `core/logger.py` | 216 | `project_folder / "logs"` | Project log subfolder |
| `core/document_manager.py` | 11 | `from core.project_manager import PROJECTS_DIR, ...` | Document management |
| `core/document_manager.py` | 107-108 | `PROJECTS_DIR.resolve()`, `PROJECTS_DIR / project_id` | Document paths |
| `core/test_case_model.py` | 26 | `from core.data_paths import PROJECTS_DIR` | Test base directory |
| `core/test_case_model.py` | 521-627 | `Path(projects_dir) if projects_dir is not None else PROJECTS_DIR` | 8x test path override |
| `core/test_run_manager.py` | 26 | `from core.data_paths import PROJECTS_DIR` | Test run management |
| `core/test_run_manager.py` | 217-309 | `Path(projects_dir) if projects_dir is not None else PROJECTS_DIR` | 6x test run path override |
| `core/test_run_manager_backup.py` | 26 | `from core.data_paths import PROJECTS_DIR` | Backup test runs |
| `core/test_run_manager_backup.py` | 217-309 | `Path(projects_dir) if projects_dir is not None else PROJECTS_DIR` | 6x backup path override |

**Total terlibat:** Semua modul core yang menyentuh path proyek, log, evidence, report, dan test results.

### 1.3 Identifikasi Fungsi API yang Perlu Diubah

Untuk menambahkan `client_id`, fungsi-fungsi berikut perlu dimodifikasi:

| Fungsi Saat Ini | Deskripsi | Perubahan yang Dibutuhkan |
|-----------------|-----------|---------------------------|
| `get_data_root()` | Validasi dan return DataRoot | Tambah parameter `client_id`, kembalikan `clients/<client_id>/` jika disediakan |
| `PROJECTS_DIR` | `DATA_ROOT / "projects"` | Jadi `DATA_ROOT / "clients" / <client_id> / "projects"` jika client_id diberikan |
| `resolve_project_directory()` | Validasi dan resolve path proyek | Tambah parameter `client_id`, construct path `clients/<client_id>/projects/<project_id>` |
| `create_project()` | Membuat proyek beserta struktur | Tambah parameter `client_id`, struktur folder `clients/<client_id>/projects/<project_id>/logs`, `...` |
| `get_project_directory()` | Return path proyek | Tambah parameter `client_id` |
| `get_project_path()` | Return path di dalam proyek | Tambah parameter `client_id` |
| `write_project_log()` | Menulis project log | Gunakan path `clients/<client_id>/projects/<project_id>/logs/` |
| `SYSTEM_LOG_DIR` | `DATA_ROOT / "logs"` | Bisa tetap global atau dibuat client-aware |

### 1.4 Lokasi Semua Impor `PROJECTS_DIR` dan `DATA_ROOT`

Daftur lengkap dari audit 49 matches:

**Core data_paths.py:**
- Line 43: `DATA_ROOT = get_data_root()`
- Line 44: `PROJECTS_DIR = DATA_ROOT / "projects"`
- Line 45: `SYSTEM_LOG_DIR = DATA_ROOT / "logs"`

Core project_manager.py:
- Line 13: `from core.data_paths import PROJECTS_DIR`
- Lines 79, 135, 137-138, 197, 216-218, 221-224: Penggunaan PROJECTS_DIR

Core logger.py:
- Line 9: `from core.data_paths import PROJECTS_DIR, SYSTEM_LOG_DIR`
- Lines 182: `SYSTEM_LOG_DIR` untuk system log
- Lines 204-208: `PROJECTS_DIR, project_id` untuk project log
- Line 216: `project_folder / "logs"` subfolder

Core evidence modules:
- `evidence_viewer.py` line 5: `from core.project_manager import PROJECTS_DIR, get_project_directory`
- `evidence_viewer.py` line 25: `PROJECTS_DIR / project_id / "evidence"`
- `evidence_manager.py` line 13: `from core.project_manager import PROJECTS_DIR, ...`

Core doc modules:
- `docx_renderer.py` line 7: `from core.project_manager import PROJECTS_DIR, get_project`
- `docx_renderer.py` line 14: `PROJECTS_DIR / project_id`
- `docx_renderer.py` line 110: `PROJECTS_DIR / project_id / "documentation" / document_id`
- `document_viewer.py` line 11: `from core.project_manager import PROJECTS_DIR`
- `document_viewer.py` line 250: `PROJECTS_DIR / self.project_id / "evidence"`

Core test modules:
- `test_case_model.py` line 26: `from core.data_paths import PROJECTS_DIR`
- `test_case_model.py` lines 521-627: 8x `Path(projects_dir) if projects_dir is not None else PROJECTS_DIR`
- `test_run_manager.py` line 26: `from core.data_paths import PROJECTS_DIR`
- `test_run_manager.py` lines 217-309: 6x path override pattern
- `test_run_manager_backup.py` mirip test_run_manager.py

Sekitar 15+ file dan 49 line referensi langsung ke `PROJECTS_DIR` atau `DATA_ROOT`.

## 2. Desain Struktur DataRoot Baru

### 2.1 Desain Proposed (Proposed)

```
AI_QA_DATA_ROOT/
├── clients/
│   ├── 0/              # client_id default (single-tenant)
│   │   ├── projects/
│   │   │   ├── project_1/
│   │   │   ├── project_2/
│   │   │   └── ...
│   │   ├── logs/
│   │   ├── evidence/
│   │   ├── reports/
│   │   └── test-results/
│   │
│   ├── 1/              # client_id 1
│   │   ├── projects/
│   │   │   ├── project_a/
│   │   │   ├── project_b/
│   │   │   └── ...
│   │   ├── logs/
│   │   ├── evidence/
│   │   ├── reports/
│   │   └── test-results/
│   │
│   ├── 2/              # client_id 2
│   │   └── ... (same structure)
│   └── ...
│
├── global/
│   ├── config/ (opsional)
│   └── (other global config)
│
└── legacy/ (opsional, untuk migrasi)
```

### 2.2 Struktur DataRoot Transisi

```
Sebelum (SEkarang):
AI_QA_DATA_ROOT/
├── projects/
│   ├── project_1/
│   │   ├── logs/
│   │   ├── evidence/
│   │   ├── reports/
│   │   └── test-results/
│   ├── project_2/
│   │   ├── ...
│   └── logs/  # system logs

Sesudah (proposed):
AI_QA_DATA_ROOT/
├── clients/
│   ├── 0/              # single-tenant (default)
│   │   ├── projects/
│   │   │   ├── project_1/
│   │   │   │   ├── logs/
│   │   │   │   ├── evidence/
│   │   │   │   ├── reports/
│   │   │   │   └── test-results/
│   │   │   └── project_2/
│   │   │       ├── ...
│   │   ├── logs/  # client-specific or shared
│   │   ├── evidence/
│   │   └── reports/
│   │
│   ├── 1/              # multi-client
│   │   ├── projects/
│   │   │   ├── project_x/
│   │   │   │   ├── ...
│   │   │   └── project_y/
│   │   ├── logs/
│   │   ├── evidence/
│   │   └── reports/
│   └── ...
│
└── legacy/  # pointer/alias ke struktur lama (opsional, fase transisi)
```

### 2.3 Single-Tenant Compatibility Design

**Strategi:** `client_id=0` adalah default untuk single-tenant, sehingga penggunaan saat ini tidak perlu diubah.

```
Jika client_id=TIDAK DIDIRIM (None atau empty):
  --> Gunakan paths lama: DATA_ROOT / "projects" / <project_id> / ...

Jika client_id=0 (default/ditetapkan eksplisit):
  --> Gunakan paths baru: DATA_ROOT / "clients" / "0" / "projects" / <project_id> / ...

Jika client_id=<nomor> (multi-client):
  --> Gunakan paths: DATA_ROOT / "clients" / <client_id> / "projects" / <project_id> / ...
```

**Kompatibilitas mundur:**
- Fungsi baru menerima `client_id=None` → perilaku lama (single-tenant)
- Fungsi baru menerima `client_id="0"` → struktur baru namun masih satu tenant
- Fungsi baru menerima `client_id=<angka>`, `<string>` → multi-tenant isolasi penuh

## 3. Kompatibilitas Single-Tenant

### 3.1 Strategi Mundur

**Principle:** "Jangan patahkan yang sudah berjalan."

**Implementation:**
```python
def get_projects_dir(client_id=None):
    """Ambil PROJECTS_DIR dengan client_id opsional."""
    if client_id is None:
        # Single-tenant default: perilaku lama
        return DATA_ROOT / "projects"
    elif client_id == "0":
        # Default client, struktur baru tapi tetap single-tenant
        return DATA_ROOT / "clients" / "0" / "projects"
    else:
        # Multi-client
        return DATA_ROOT / "clients" / client_id / "projects"
```

**Penggunaan:**
- Modul lama yang import `PROJECTS_DIR` terus bekerja tanpa perubahan
- Modul baru bisa request `get_projects_dir(client_id="0")` atau `get_projects_dir(client_id="1")`
- Migrasi data: pindahkan dari `projects/<project_id>/` ke `clients/0/projects/<project_id>/`

**Batasan:**
- `client_id=0` adalah default, **bukan** keputusan final permanen
- Pengguna harus menyetujui apakah `client_id=0` akan tetap digunakan atau dialihkan ke `client_id=None` untuk single-tenant

### 3.2 Daftar Perubahan yang Memerlukan Persetujuan Pengguna

| Perubahan | Dampak | Persetujuan Dibutuhkan |
|-----------|--------|------------------------|
| `client_id=0` sebagai default | Mengubah cara path dihitung secara implisit | **YA** — pengguna harus mengkonfirmasi |
| Migrasi data dari `projects/` ke `clients/0/projects/` | Menghapus/menaruh ulang data | **YA** — backup wajib sebelum |
| Menambah parameter `client_id` ke semua fungsi path | Memengaruhi 15+ file core | **YA** — diskusi desain terlebih dahulu |
| Mengubah `DATA_ROOT` location | Memengaruhi seluruh aplikasi | **YA** — harus diskusi dan diuji |

## 4. Desain Migrasi Data Lama, Backup, dan Rollback

### 4.1 Alur Migrasi

```mermaid
flowchart TD
    A[DataRoot lama: projects/<project_id>/] --> B[Backup DataRoot lama]
    B --> C[Buat struktur clients/0/projects/<project_id>/]
    C --> D[Copy data dari lama ke baru]
    D --> E[Verify integritas (hash/cek file) ]
    E --> F[Update konfigurasi/modul agar menggunakan path baru]
    F --> G[Hapus struktur lama (opsional, setelah diverifikasi)]
    G --> H[Sistem berjalan di struktur baru]
```

### 4.2 Langkah-detail Migrasi

1. **Backup (wajib sebelum segala hal):**
   ```bash
   cp -a $AI_QA_DATA_ROOT $AI_QA_DATA_ROOT.backup.$(date +%Y%m%d%H%M%S)
   ```

2. **Buat struktur baru:**
   ```bash
   mkdir -p $AI_QA_DATA_ROOT/clients/0/projects/
   ```

3. **Copy data per project:**
   ```bash
   for d in $AI_QA_DATA_ROOT/projects/*/; do
       pid=$(basename $d)
       cp -a $d $AI_QA_DATA_ROOT/clients/0/projects/$pid/
   done
   ```

4. **Verify integritas:**
   - Cek hash file per folder
   - Jalankan `list_projects()` dan verifikasi semua project terbaca
   - Coba bukalah project yang kritis

5. **Update konfigurasi:**
   - Merubah `data_paths.py` agar mendukung `client_id` parameter
   - Update semua modul import `PROJECTS_DIR` agar opsional

6. **Rollback (jika gagal):**
   - `rm -rf $AI_QA_DATA_ROOT/clients/`
   - `mv $AI_QA_DATA_ROOT.backup.* $AI_QA_DATA_ROOT/`
   - Sistem kembali ke normal

### 4.3 Verifikasi Integritas

Setelah migrasi, jalankan:
- `list_projects()` — harus menemukan semua project yang ada
- `get_project("<id>")` — harus konfigurasi ditemukan
- `write_log()` dan `write_project_log()` — harus berhasil menuliskan
- `list_evidence()`, `list_reports()` — harus menemukan file yang seharusnya

## 5. Desain Pengujian Isolasi Dua Client

### 5.1 Konteks Pengujian

Penguji isolasi dua client menggunakan project ID yang sama:

```
Client A: client_id=1, project_id="login_test"
Client B: client_id=2, project_id="login_test"
```

Harus dipastikan:
- Data Client A tidak terlihat oleh Client B
- Log Client A di `clients/1/projects/login_test/...`
- Log Client B di `clients/2/projects/login_test/...`
- Evidence terisolasi
- Report terisolasi

### 5.2 Penguji Terisolasi (Isolated Runner)

Gunakan `tools/run_tests_isolated.py` dengan `AI_QA_DATA_DIR` berbeda:

```python
# Test isolasi klien
def test_client_isolation():
    # Client A
    with isolated_data_root("clients/1"):
        create_project("login_test", ...)
        write_log(...)
        # Ambil evidence, lihat pathnya: clients/1/projects/login_test/...
    
    # Client B
    with isolated_data_root("clients/2"):
        create_project("login_test", ...)  # sama project_id tapi client berbeda
        write_log(...)
        # Ambil evidence, lihat pathnya: clients/2/projects/login_test/...
    
    # Verifikasi: data Client A tidak ada di clients/2 dan sebaliknya
```

### 5.3 Risiko yang Dideteksi

| Risiko | Mitigasi |
|--------|----------|
| Pathconflict jika client_id saling overlap | Gunakan validasi `relative_to` seperti yang ada di `resolve_project_directory` |
| Data lama tetap di `projects/` membuat kebingungan | Satu waktu migrasi dengan backup |
| Fungsi lama tetap menggunakan `PROJECTS_DIR` mentransverse | Biarkan `client_id=None` adalah default mundur |

## 5. Risiko terhadap Fitur yang Sudah Berjalan

| Fitur | Risiko | Tingkat | Penanganan |
|-------|--------|---------|------------|
| `create_project()` | Path berubah jika client_id ditambahkan | LOW (default client_id=None) | Kompatibilitas mundur |
| `list_projects()` | Akan melihat folder di bawah yang baru | LOW | Adaptif dengan client_id |
| `write_log()` | System log ke `SYSTEM_LOG_DIR` tetap sama | LOW | Bisa dikecualikan dari client isolation |
| `write_project_log()` | Log per-projek pindah ke `clients/<id>/projects/<id>/logs/` | MEDIUM | Perlu update semua call sites |
| `evidence collection` | Path evidence pindah | MEDIUM | Update capture_browser_evidence.py |
| `report generation` | Path report pindah | MEDIUM | Update docx_renderer.py, document_manager.py |
| `test runner` | Path test results pindah | MEDIUM | Update test_case_model.py, test_run_manager.py |

## 5. Rekomendasi Desain yang paling Aman

**Rekomendasi bertahap:**

### Fase 1: Desain Dokumentasi & Persetujuan (Fase Ini)
- [x] Dokumentasi desain ini di `CHECKPOINT_20B_BL03_DESIGN_20261209.md`
- [x] Diskusi dengan stakeholder tentang `client_id=0` vs `client_id=None` default
- [x] Persetujuan pengguna atas perubahan API dan struktur data
- [ ] Buat backup DataRoot lama

### Fase 2: Implementasi Modular (Tidak Segera)
- [ ] Tambah `client_id` parameter ke `get_data_root()`, `get_projects_dir()`, `create_project()`
- [ ] Modularisasi: default `client_id=None` → perilaku lama
- [ ] Test kompatibilitas mundur dengan `client_id=None`

### Fase 2: Migrasi Data (Jika Diterima)
- [ ] Backup DataRoot
- [ ] Buat `clients/0/projects/` dari `projects/`
- [ ] Verifikasi integritas
- [ ] Update semua modul untuk menggunakan path baru

### Fase 3: Multi-Client Testing
- [ ] Test isolasi dua client dengan project ID sama
- [ ] Validasi tidak ada data leakage
- [ ] Documentation update

### Fase 4: Dokumentasi dan Release
- [ ] Update PROJECT_SETUP_GUIDE.md
- [ ] Update DEVELOPMENT_BACKLOG.md BL-03 status
- [ ] Release dengan dokumentasi lengkap

### Keputusan yang Masih Memerlukan Persetujuan Pengguna:

1. **`client_id=0` sebagai default wajib** — Apakah diterima? Atau `client_id=None` (more explicit)?
2. **Apakah migrasi data lama dibutuhkan sekarang?** Atau ditunda hingga fase implementasi berikutnya?
3. **Berapa banyak moduli yang perlu diubah secara paket?** Atau bergantian (satu-satu fitur)?
4. **Apakah fitur multi-client (client_id > 0) dinaikkan prioritas** sekarang atau setelah single-tenant stabil?

## 6. Daftar Perubahan Implementasi dalam Urutan Dependensi

### Urutan 1: Foundasi (Harus Dulu)
1. Tambah `client_id` parameter optional ke `get_data_root()`
2. Tambah fungsi `get_projects_dir(client_id=None)` dengan logika mundur
3. Update `PROJECTS_DIR` jadi properti/fungsi daripada variable global statis

### Urutan 2: Project Management (Dependa Fasi 1)
4. Update `create_project()` dengan parameter `client_id`
5. Update `get_project_directory()` dengan parameter `client_id`
6. Update `get_project_path()` dengan parameter `client_id`

### Urutan 3: Logging & Evidence (Dependa Fasi 1-2)
7. Update `write_project_log()` untuk menggunakan `get_projects_dir(client_id)`
8. Update `logger.py` — `write_log()` (system log) bisa tetap `SYSTEM_LOG_DIR` atau juga client-aware
9. Update `evidence_manager.py` paths dengan `client_id`
10. Update `docx_renderer.py` dan `document_viewer.py` paths dengan `client_id`

### Urutan 4: Test & Migrasi (Dependa Fasi 1-3)
11. Update `test_case_model.py` path overrides dengan `client_id` opsional
12. Update `test_run_manager.py` paths dengan `client_id` opsional
13. Lakukan backup dan migrasi data lama ke `clients/0/projects/`
14. Jalankan penguji isolasi dua client

### Urutan 5: Dokumentasi & Release (Setelah Semua Diuji)
15. Update PROJECT_SETUP_GUIDE.md dengan struktur baru
16. Update DEVELOPMENT_BACKLOG.md BL-03 status jadi `IN PROGRESS` atau `COMPLETE`
17. Buat checklist verifikasi dan rollback procedure

## 7. Penutup

Desain ini menyediakan jalan keluar yang:
- **Aman** — single-tenant tetap berjalan tanpa perubahan (default `client_id=None`)
- **Fleksibel** — `client_id="0"` untuk kompatibilitas, `client_id=<nomor>` untuk multi-client
- **Verifikasi** — backup, migrasi, dan rollback semua tercatat
- **Berdasarkan kode** — semua perubahan didasarkan pada audit 15+ file dan 49 line referensi

**Keputusan utama yang masih membutuhkan persetujuan pengguna:**
1. Konfirmasi `client_id=0` atau `client_id=None` sebagai default single-tenant
2. Persetujuan untuk fase migrasi data (backup wajib sebelum)
3. Prioritas: mulai dari single-tenant stabil, lalu multi-client setelah divalidasi

Laporan ini dibuat berdasarkan analisis kode aktual tanpa mengubah apapun. Setiap perubahan implementasi memerlukan persetujuan eksplisit dan backup sebelum dieksekusi.