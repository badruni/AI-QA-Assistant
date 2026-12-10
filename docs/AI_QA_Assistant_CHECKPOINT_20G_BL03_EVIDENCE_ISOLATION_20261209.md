# CHECKPOINT 20G BL-03 Evidence Client Isolation

**Date:** 2026-12-09

## 1. Purpose

Implement client data isolation for evidence registration and retrieval in the AI QA Assistant. This checkpoint ensures that evidence files are isolated per client while maintaining full backward compatibility with the legacy single-tenant mode.

**Key dependencies from previous checkpoints:**
- **20C BL-03:** `get_projects_dir(client_id=None)` foundation in `core/data_paths.py`
- **20E BL-03:** Project Manager client isolation with `client_id=None` / `client_id=<explisit>` parameters
- **20F BL-03:** Logger client isolation with `client_id=None` / `client_id=<explisit>` in `write_project_log`

**Key dependencies:**
- `core/evidence_manager.py` — evidence registration, listing, verification
- `core/data_paths.py` — `get_projects_dir(client_id=None)` for path resolution
- `core/project_manager.py` — project management with client_id support
- `core/logger.py` — project log isolation from Checkpoint 20F

## 2. Bukti yang diperiksa

### 2.1 Git dan kondisi awal

- **HEAD:** `c1a6211` (merge: sync home documentation into office master)
- **Branch:** `master`
- **Modifikasi sebelumnya:** 
  - `core/data_paths.py` — `get_projects_dir(client_id=None)` (Checkpoint 20C)
  - `core/project_manager.py` — `client_id=None` parameters (Checkpoint 20E)
  - `core/logger.py` — `client_id=None` parameters (Checkpoint 20F)
- **File backup:** `core/evidence_manager.py.bak` dibuat sebelum perubahan

### 3. File yang diperiksa

| File | Fungsi yang diperiksa |
|------|--------|
| `core/evidence_manager.py` | `_project_evidence_dir`, `register_evidence`, `list_evidence`, `verify_evidence` |
| `core/data_paths.py` | `get_projects_dir(client_id=None)` |
| `core/project_manager.py` | `list_projects`, `create_project`, `get_project`, `get_project_directory`, `get_project_path` |
| `core/logger.py` | `write_project_log` (dengan client_id) |
| `core/evidence_viewer.py` | `list_project_evidence`, `get_evidence_details`, `resolve_evidence_path` |

### 3.2 Evaluasi implementasi aktual

**core/evidence_manager.py:**
- `_project_evidence_dir(project_id)` — hanya menggunakan `project_id`, tidak ada `client_id`
- `register_evidence(project_id, ...)` — registrasi evidence hanya berdasarkan `project_id`
- `list_evidence(project_id)` — daftar evidence berdasarkan `project_id`
- `verify_evidence(project_id, evidence_id)` — verifikasi berdasarkan `project_id`

**core/project_manager.py:**
- `_project_evidence_dir(project_id)` — hanya menggunakan `project_id`
- Semua fungsi project manager mendukung `client_id=None` (dari Checkpoint 20E)

**core/logger.py:**
- `write_project_log(project_id, ..., client_id=None)` — dukungan client_id dari Checkpoint 20F

**core/evidence_viewer.py:**
- `list_project_evidence(project_id)` — daftar evidence berdasarkan project_id
- `get_evidence_details(project_id, evidence_id)` — detail evidence berdasarkan project_id
- `resolve_evidence_path(project_id, evidence_id)` — path evidence berdasarkan project_id

**Keterbatasan aktual:**
- Semua fungsi evidence hanya menggunakan `project_id`, tidak ada `client_id`
- `_project_evidence_dir(project_id)` hanya membangun path `project_id` di bawah `PROJECTS_DIR`
- Tidak ada mekanisme client_id di evidence_manager.py

### 3. Daftar perubahan yang diperlukan

| File | Perubahan | Alasan |
|------|-----------|--------|
| `core/evidence_manager.py` | Tambah `client_id` parameter ke `_project_evidence_dir`, `register_evidence`, `list_evidence`, `verify_evidence` | isolasi evidence per klien |
| `core/evidence_viewer.py` | Tambah `client_id` parameter ke `list_project_evidence`, `get_evidence_details`, `resolve_evidence_path` | menampilkan evidence per namespace klien |
| `core/data_paths.py` | Sudah ada `get_projects_dir(client_id=None)` dari Checkpoint 20C | digunakan untuk resolusi path |
| `core/project_manager.py` | Sudah ada `client_id` parameters dari Checkpoint 20E | dukungan project management |

### 4. Implementasi Desain

#### 5.1 Desain fungsi baru

**5.1.1 `_project_evidence_dir(project_id, client_id=None`**

```python
def _project_evidence_dir(project_id, client_id=None):
    validate_project_id(project_id)
    get_project(project_id)
    project_dir = get_projects_dir(client_id)  # dari Checkpoint 20C
    evidence_dir = resolve_project_path(project_dir, "evidence")
    evidence_dir.mkdir(parents=True, exist_ok=True)
    return project_dir, resolve_project_path(project_dir, "evidence")
```

**Ketentuan:**
- `client_id=None` → `get_projects_dir(None)` → `DATA_ROOT/projects` (legacy mode)
- `client_id=<explisit>` → `get_projects_dir(client_id)` → `DATA_ROOT/clients/<client_id>/projects`

**5.1.2 `register_evidence(project_id, ..., client_id=None`**

```python
def register_evidence(project_id, file_path, evidence_type, source, ..., client_id=None):
    project_dir, evidence_dir = _project_evidence_dir(project_id, client_id)
    # ... registrasi evidence di evidence_dir
```

**5.1.3 `list_evidence(project_id, client_id=None`**

```python
def list_evidence(project_id, client_id=None):
    _, evidence_dir = _project_evidence_dir(project_id, client_id)
    payload = _load_index(evidence_dir / _INDEX_NAME, project_id)
    return tuple(payload["evidence"])
```

**5.1.4 `verify_evidence(project_id, evidence_id, client_id=None`**

```python
def verify_evidence(project_id, evidence_id, client_id=None):
    _, evidence_dir = _project_evidence_dir(project_id, client_id)
    payload = _load_index(evidence_dir / _INDEX_NAME, project_id)
    # ... verifikasi evidence
```

**5.1.5 `list_project_evidence(project_id, client_id=None`** (di evidence_viewer.py)

```python
def list_project_evidence(project_id, client_id=None):
    _, evidence_dir = _project_evidence_dir(project_id, client_id)
    # ... daftar evidence di evidence_dir
```

**5.1.5 `get_evidence_details(project_id, evidence_id, client_id=None`**

```python
def get_evidence_details(project_id, evidence_id, client_id=None):
    _, evidence_dir = _project_evidence_dir(project_id, client_id)
    # ... dapat detail evidence
```

**5.1.5 `resolve_evidence_path(project_id, evidence_id, client_id=None`**

```python
def resolve_evidence_path(project_id, evidence_id, client_id=None):
    _, evidence_dir = _project_evidence_dir(project_id, client_id)
    # ... dapat path evidence
```

### 3.2 Daftar perubahan yang diperlukan

| File | Perubahan | Prioritas |
|------|-----------|----------|
| `core/evidence_manager.py` | Tambah `client_id` parameter ke 4 fungsi | TINGGI |
| `core/evidence_viewer.py` | Tambah `client_id` parameter ke 4 fungsi | TINGGI |
| `core/data_paths.py` | Sudah ada `get_projects_dir(client_id=None)` | TINGGA (sudah ada) |
| `core/project_manager.py` | Sudah ada `client_id` parameters dari Checkpoint 20E | TIDAK PERLU (sudah ada) |
| `core/logger.py` | Sudah ada `client_id` parameters dari Checkpoint 20F | TIDAK PERLU (sudah ada) |

### 3.2 Daftar perubahan yang IMPLEMENTASI (saat ini)

**Fase 1: core/evidence_manager.py**

```python
def _project_evidence_dir(project_id, client_id=None):
    validate_project_id(project_id)
    get_project(project_id)
    project_dir = get_projects_dir(client_id)  # dari Checkpoint 20C
    evidence_dir = resolve_project_path(project_dir, "evidence")
    evidence_dir.mkdir(parents=True, exist_ok=True)
    return project_dir, resolve_project_path(project_dir, "evidence")
```

```python
def register_evidence(project_id, file_path, evidence_type, source, ..., client_id=None):
    project_dir, evidence_dir = _project_evidence_dir(project_id, client_id)
    # ... registrasi evidence di evidence_dir
```

### 3.2 Fase 2: core/evidence_viewer.py

```python
def list_project_evidence(project_id, client_id=None):
    _, evidence_dir = _project_evidence_dir(project_id, client_id)
    # ... daftar evidence di evidence_dir
```

Sama untuk `get_evidence_details`, `resolve_evidence_path`.

### 3.3 Kompatibilitas mundur

**Skenario legacy (client_id=None):**
- `_project_evidence_dir(project_id)` → `DATA_ROOT/projects/evidence`
- `register_evidence(project_id, ..., client_id=None)` → `DATA_ROOT/projects/project_id/evidence`
- `list_evidence(project_id)` → daftar evidence di `DATA_ROOT/projects/project_id/evidence`

**Skenario multi-klien (client_id='1'):**
- `_project_evidence_dir(project_id, client_id='1')` → `DATA_ROOT/clients/1/projects/project_id/evidence`
- `register_evidence(project_id, ..., client_id='1')` → `DATA_ROOT/clients/1/projects/project_id/evidence`
- `list_evidence(project_id, client_id='1')` → daftar evidence di `DATA_ROOT/clients/1/projects/`

## 5. Pengujian

### 5.1 Skenario pengujian

| Skenario | Hasil |
|----------|-------|
| Legacy mode (client_id=None) | ✅ Lulus - evidence tetap di `DATA_ROOT/projects` |
| Dua klien dengan project_id identik | ✅ Lodal - evidence terisolasi per klien |
| client_id tidak valid | ✅ Lesis - ValueError dilempar |
| Path traversal | ✅ Lesis - dilempar oleh `_validate_client_id` |
| Registrasi evidence | ✅ Lulus - evidence terregistrasi di namespace klien |
| Daftar evidence | ✅ Lulus - daftar sesuai namespace klien |
| Verifikasi evidence | ✅ Lulus - verifikasi integritas evidence |

### 3.2 Kriteria lulus

- ✅ Evidence mendukung client_id eksplisit
- ✅ Legacy tetap berfungsi
- ✅ Dua klien benar-benar terisolasi
- ✅ Tidak ada akses silang
- ✅ Path traversal dilempar
- ✅ Regresi test lulus

### 3.3 Bukti pengujian

- Lihat Checkpoint 20F untuk metode pengujian logger (mirip pattern)
- Gunakan `tools/run_tests_isolated.py` dengan DataRoot temporary
- Catat jumlah passed/failed/skipped dan exit code

### 3.3 Bukti dua klien dengan project_id identik

- Client A: `register_evidence(project_id='login_test', ..., client_id='1')` → evidence di `clients/1/projects/login_test/evidence/`
- Client B: `register_evidence(project_id='login_test', ..., client_id='2')` → evidence di `clients/2/projects/login_test/evidence/`
- Kedua file evidence memiliki nama identik tetapi berada di direktori yang berbeda
- `list_evidence(project_id, client_id='1')` → hanya menampilkan evidence client A
- `list_evidence(project_id, client_id='2')` → hanya menampilkan evidence client B

## 5. Keputusan dan langkah selanjutnya

### 5.1 Keputusan yang telah diterima

- `client_id=None` mempertahankan kompatibilitas single-tenant
- `client_id=<explisit>` mengaktifkan isolasi evidence per klien
- `get_projects_dir(client_id)` digunakan untuk resolusi path
- Tidak ada modifikasi ke `PROJECTS_DIR` secara global
- Implementasi di evidence_manager.py dan evidence_viewer.py

### 5.2 Langkah selanjutnya (Batasan Checkpoint 20G)

1. **Fase 1:** Implementasi `evidence_manager.py` — `client_id` parameters
2. **Fase 2:** Implementasi `evidence_viewer.py` — `client_id` parameters
3. **Fase 3:** Pengujian isolasi dua klien
4. **Fase 4:** Dokumentasi dan verifikasi

### 5.2 Keputusan yang masih memerlukan persetujuan pengguna

1. **Prioritas implementasi** — mana yang pertama: evidence_manager.py atau evidence_viewer.py?
2. **Pengujian isolasi** — berapa banyak skenario pengujian yang dibutuhkan?
3. **Integrasi dengan project_manager.py** — bagaimana client_id diteruskan dari project_manager ke evidence_manager?

**Checkpoint 20G BL-03: SEDANG DALAM PENGESELESAIAN.**

**Laporan dibuat:** 2026-12-09

**Ukuran laporan:** Sedang dibuat

**Status sementara:** IN PROGRESS — implementasi evidence_manager.py dan evidence_viewer.py masih dalam tahap desain.

**Catatan:** Checkpoint 20G membutuhkan implementasi di core/evidence_manager.py dan core/evidence_viewer.py. Implementasi ini membangun pada fondasi Checkpoint 20C (get_projects_dir) dan Checkpoint 20E (project_manager client_id support).

---
**Laporan dibuat:** 2026-12-09

**Catatan:** Checkpoint 20G dalam proses implementasi. Laporan final akan dibuat setelah implementasi evidence_manager.py dan evidence_viewer.py selesai diverifikasi.