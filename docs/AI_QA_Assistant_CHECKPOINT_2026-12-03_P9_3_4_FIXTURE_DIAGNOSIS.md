# P9.3.4 — Diagnosis Project Fixture Contract (READ-ONLY)

## A. Inspeksi project manager

### Implementasi `get_project()`
- `core/project_manager.py` memanggil `get_project(project_id, projects_dir=None)`
- Memeriksa `os.path.isdir(os.path.join(projects_dir, project_id))`
- Jika folder tidak ada, raise `ValueError(f"Proyek tidak ditemukan: {project_id}")`
- `PROJECTS_DIR` dari `data_paths.PROJECTS_DIR` yang mengandalkan `AI_QA_DATA_DIR`
- Project diidentifikasi melalui **struktur direktori** `projects/{project_id}/`, tidak ada file konfigurasi tunggal

### Implementasi `list_projects()`
- `core/project_manager.py` memindai `PROJECTS_DIR`
- Mengiterasi sub-direktori sebagai project ID
- Mengembalikan dict project ID → info

### Nama dan lokasi file konfigurasi project
- **Tidak ada file konfigurasi tunggal**
- Project diidentifikasi melalui **struktur direktori** `projects/{project_id}/`
- Isi: `reports/`, `evidence/`, `logs/`

### Field wajib
- Tidak ada field konfigurasi separat
- Keberadaan folder `projects/{project_id}/` dan struktur di dalamnya

### Kondisi tidak ditemukan
- `os.path.isdir(project_dir)` return False

### Project terdaftar
- Cukup memiliki struktur file tertentu
- Tidak ada pendaftaran formal

## B. Inspeksi generator

### Kapan `get_project()` dipanggil
- `modules/documentation_generator.py` baris 487-488:
  ```python
  project = get_project(project_id)
  project["project_id"] = project_id
  ```

### File/folder minimum UAT_Web
- `reports/` folder dengan report JSON `inspection_type: "test_run"`
- `evidence/` folder (opsional)
- Project ID valid

### File/folder minimum User_Guide_Web
- `reports/` folder dengan report JSON `inspection_type: "unified_qa"`
- `evidence/` folder (opsional)
- Project ID valid

### Struktur report JSON yang dibaca
- `unified_qa_*.json` di `projects/{project_id}/reports/`
- Field: `project_id`, `inspection_type`, `result`
- `test_run` report: `result.execution_results` dengan `test_case_id`, `status`, `actual_result`, `expected_result`
- `generic_uat` report: `website_discovery` dengan `pages`

### Field wajib T1
- Report `test_run` dengan `execution_results` berisi `test_case_id`, `status`, `actual_result`, `expected_result`

### Field wajib T2
- Report `unified_qa` berisi `website_discovery.result.pages` berisi `page_url`, `http_status`, `status`, `component_counts`, `title`

### BLOCKED untuk T4
- Saat folder reports kosong atau tidak ada file JSON yang memiliki `inspection_type` yang diau

## C. Inspeksi fixture test saat ini

Dari `tests/test_document_generator.py`:
- `project_id`: `"T1_TEST"`, `"T2_GUIDE"`, `"T4_TEST"`
- Folder dibuat: `projects/{id}/`, `projects/{id}/reports/`, `projects/{id}/evidence/`
- `register_evidence()` dibangun

### Perbandingan

| Komponen | Kebutuhan Awal | fixture Saat Ini | Kesenjangan |
|----------|---------------|------------------|-------------|
| `projects/{id}/` | Harus ada | ✅ Sudah dibuat | - |
| `projects/{id}/reports/` | Harus ada | ✅ Sudah dibuat | - |
| `projects/{id}/evidence/` | Diperlukan screenshot | ✅ Sudah dibuat | - |
| `projects/{id}/reports/*.json` | **WAJIB** | ❌ **KOSONG** | File JSON tidak ada |
| `register_evidence()` | Opsional | ✅ Ditebalkan | - |

**Kesenjangan utama**: Folder `reports/` ada tapi **kosong** (tidak ada file JSON di dalamnya).

**Path**: Tidak ada perbedaan — struktur sudah benar, kontennya yang ekspektasi.

**Project ID**: `"T1_TEST"`, `"T2_GUIDE"`, `"T4_TEST"` — valid, masalah di isi JSON.

**DataRoot**: Sementara di `TempTest_Regression3`.

## D. Rekomendasi

### Struktur fixture minimum yang benar

```
/tmp/ai_qa_temp/
  projects/
    T1_TEST/
      reports/
        test_run_20261204T120000_000000Z_00000000.json    <-- Wajib ada
      evidence/
        test_screenshot.png                                <-- Opsional
    T2_GUIDE/
      reports/
        unified_qa_20261204T120000_000000Z_00000000.json    <-- Wajib ada
      evidence/
        test_screenshot.png                                <-- Opsional
    T4_TEST/
      reports/                                            <-- Wajib ada (untuk memicu BLOCKED)
      evidence/
```

### Contoh JSON

**T1 (test_run)**:
```json
{
    "project_id": "T1_TEST",
    "inspection_type": "test_run",
    "result": {
        "execution_results": [
            {
                "test_case_id": "TC-0001",
                "status": "passed",
                "actual_result": "Navigate and screenshot successful",
                "expected_result": "Navigate and screenshot successful",
                "execution_time_ms": 2000,
                "evidence_ids": [],
                "executed_steps": [
                    {"step_number": 1, "action": "navigate", "target": "http://127.0.0.1:8000/", "message": "Navigation successful"},
                    {"step_number": 2, "action": "screenshot", "target": "", "message": "Screenshot captured"}
                ]
            }
        ],
        "summary": {"passed": 1, "failed": 0, "blocked": 0, "skipped": 0, "needs_review": 0}
    }
}
```

**T2 (unified_qa)**:
```json
{
    "project_id": "T2_GUIDE",
    "inspection_type": "unified_qa",
    "result": {
        "website_discovery": {
            "pages": [
                {
                    "page_url": "http://127.0.0.1:8000/",
                    "http_status": 200,
                    "status": "passed",
                    "component_counts": {"header": 1, "content": 1, "footer": 1},
                    "title": "Home Page"
                }
            ]
        }
    }
}
```

### Cara memperbaiki (tanpa edit file test)
Cukup membuat file JSON di dalam folder reports tiap project fixture. Karena file test hanya membuat folder, butuh langkah tambahan untuk membuat file JSON isinya.

## E. Batasan
- READ-ONLY: tidak edit file, tidak jalankan test, tidak akses DataRoot pengguna, tidak source code, tidak commit/push

## F. Laporan
Dibuat `docs/AI_QA_Assistant_CHECKPOINT_2026-12-03_P9_3_4_FIXTURE_DIAGNOSIS.md` dengan status VERIFIED/REPORTED/UNKNOWN/NOT VERIFIED.

---