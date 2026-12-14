# AI QA Assistant — Checkpoint B2.1 Client Isolation Architecture Inspection & Design

**Dokumen:** `docs/AI_QA_ASSISTANT_CHECKPOINT_B2_1_CLIENT_ISOLATION_ARCHITECTURE_INSPECTION.md`  
**Repository:** `D:\Badrun\Projects\AI-QA-Assistant`  
**DataRoot:** `D:\Badrun\Projects\tmp` (dilindungi, tidak diubah)  
**Tanggal dan waktu:** 13 Desember 2026, Minggu (Asia/Jakarta, UTC+7)  
**Fase dan tugas aktif:** Fase B2.1 — Client Isolation Architecture Inspection & Design  
**Status:** COMPLETE (inspeksi dan desain saja, tidak ada implementasi)  
**Protokol:** OpenCode Working Protocol v1.1  
**Terkait:** `docs/AI_QA_ASSISTANT_CHECKPOINT_B1_6_SECURITY_GAP_ASSESSMENT.md`, `docs/AI_QA_ASSISTANT_CHECKPOINT_B1_6_3_1_EVIDENCE_ARTIFACT_AUDIT.md`, `docs/AI_QA_ASSISTANT_EXECUTION_ROADMAP.md` (definisi B2)

---

## 1. Ringkasan Arsitektur Saat Ini

Aplikasi menyimpan data eksternal di `DATA_ROOT` (`%AI_QA_DATA_DIR%`, wajib diatur, gagal tertutup jika tidak ada atau berada di dalam repo). Manajemen project berkaitan dengan dua direktori utama:

- `DATA_ROOT/projects` — namespace legacy (single-tenant), default.
- `DATA_ROOT/clients/<client_id>/projects` — namespace multi-klien (sudah disiapkan di `data_paths.py`, belum digunakan runtime).

### Alur kunci saat ini (baca saja, tidak diubah)

| Modul | Peran dalam project/client |
|---|---|
| `core/data_paths.py` | Sumber kebenaran `DATA_ROOT`, `PROJECTS_DIR`, `SYSTEM_LOG_DIR`. `get_projects_dir(client_id)` mengembalikan legacy jika `None`, atau `clients/<client_id>/projects` jika diberikan. `_validate_client_id` menolak separator/traversal, hanya alfanumerik underscore strip 1–64 karakter. |
| `core/project_manager.py` | `list_projects`, `create_project`, `get_project`, `get_project_directory`, `get_project_path` — semua menerima `client_id=None` (default legacy). Validasi project ID, pembuatan folder standar (`logs`, `documentation`, `reports`, `evidence/...`). |
| `core/authorization_manager.py` | Authorization per project (target URL, scope, masa berlaku, admin confirmation). **Tidak menerima `client_id`** — path otorisasi selalu di namespace legacy. |
| `core/path_safety.py` | `resolve_project_directory` / `resolve_project_path` — penahanan symlink/junction/traversal. Digunakan oleh project_manager, evidence_manager, logger, evidence_viewer. |
| `core/logger.py` | `write_log` → `SYSTEM_LOG_DIR` (shared, tanpa client_id). `write_project_log(project_id, client_id=None)` → namespaced. `_get_client_log_dir` fallback ke legacy saat `client_id` tidak valid (fail-open). |
| `core/evidence_manager.py` | `register_evidence`, `list_evidence`, `verify_evidence` — terima `client_id=None`, tanpa fallback ke legacy untuk namespace eksplisit. Lock file per evidence dir, SHA-256 index. |
| `core/evidence_viewer.py` | `_projects_root(client_id)` — tidak fallback ke legacy untuk client_id eksplisit. |
| `core/report_manager.py` | `save_inspection_report(project_id)` — **tidak menerima `client_id`**, selalu legacy. |
| `core/docx_renderer.py` | `project_root = (PROJECTS_DIR / project_id).resolve()` — **tidak menerima `client_id` dan tidak melalui `path_safety`** (lewat langsung, potensi bypass penahanan path). |
| `core/test_run_manager.py`, `core/test_case_model.py`, `core/findings.py` | Terima `projects_dir` opsional (default `PROJECTS_DIR`), **tidak ada parameter `client_id`**. |
| `agent.py` | Antarmuka CLI. Tidak pernah melewatkan `client_id` ke mana pun. `create_client_project()` memanggil `create_project()` tanpa `client_id`. Semua menu scanner/workflow hanya mengenal `active_project_id`. Runtime sekarang: **single-tenant legacy penuh**. |

---

## 2. File dan Fungsi yang Diperiksa

File yang dibaca secara utuh dalam inspeksi ini:

1. `core/data_paths.py`
2. `core/project_manager.py`
3. `core/authorization_manager.py`
4. `core/path_safety.py`
5. `core/logger.py`
6. `core/report_manager.py`
7. `core/evidence_manager.py`
8. `core/evidence_viewer.py`
9. `core/docx_renderer.py`
10. `agent.js` → `agent.py` (CLI, semua menu terkait project)
11. `core/test_run_manager.py`, `core/test_case_model.py`, `core/findings.py` (dilihat melalui grep penggunaan `PROJECTS_DIR`)

Seluruh penggunaan `client_id`, `project_id`, `DATA_ROOT`, `PROJECTS_DIR`, `get_data_root()`, `get_projects_dir()` telah diidentifikasi via grep di seluruh repositori.

---

## 3. Data Flow Client/Project (Saat Ini)

```
USER (agent.py CLI)
  └─ pilih/buat project (active_project_id saja, tanpa client_id)
       └─ create_project / get_project / list_projects
            └─ PROJECTS_DIR = DATA_ROOT/projects (legacy, satu namespace)
       └─ validate_authorization(project_id, ...)
            └─ authorization.json di DATA_ROOT/projects/<project_id>/authorization/
            (tidak ada client_id, tidak ada validasi hubungan client-project)
       └─ scanner/workflow → save_inspection_report(project_id)
            └─ DATA_ROOT/projects/<project_id>/reports/ (legacy)
       └─ write_project_log(project_id, client_id=None)
            └─ DATA_ROOT/projects/<project_id>/logs/ (legacy; system log shared)
       └─ register_evidence(...)
            └─ DATA_ROOT/projects/<project_id>/evidence/ (legacy)
```

**Observasi utama:** `client_id` tersedia sebagai parameter opsi di lapisan data (`data_paths`, `project_manager`, `evidence_manager`, `logger`, `evidence_viewer`) tetapi **tidak pernah diisi oleh `agent.py` pada runtime**. Semua alur runtime adalah single-tenant legacy di `DATA_ROOT/projects`.

---

## 4. Temuan dan Risiko

| # | Temuan | Lokasi | Risiko |
|---|--------|--------|--------|
| T1 | Runtime tidak pernah menggunakan `client_id` (selalu `None` → legacy). | `agent.py` seluruh menu | Tidak ada isolasi multi-klien pada runtime. Semua project berbagi satu namespace `DATA_ROOT/projects`. |
| T2 | `authorization_manager.py` tidak menerima `client_id` dan tidak memvalidasi hubungan client-project. | `core/authorization_manager.py` | Otorisasi tidak terikat klien; tidak dapat menegaskan "project ini milik klien X". |
| T3 | `docx_renderer.py` membangun path via `(PROJECTS_DIR / project_id).resolve()` tanpa `client_id` dan tanpa melalui `core.path_safety`. | `core/docx_renderer.py` | Potensi bypass penahanan path (symlink/traversal tidak dicek di sini). |
| T4 | System log (`write_log`) shared tanpa `client_id`. | `core/logger.py` | Log sistem mencampur entri dari semua project/klien (tidak terisolasi). |
| T5 | `_get_client_log_dir` fallback ke legacy secara diam saat `client_id` tidak valid. | `core/logger.py` | Perilaku fail-open: klien salah tetap menulisi log ke legacy alstatt ditolak. |
| T6 | `report_manager.py`, `test_run_manager.py`, `test_case_model.py`, `findings.py` tidak memiliki parameter `client_id`. | Beberapa modul core | Banyak alur menulis tidak dapat di-arahkan ke namespace klien. |
| T7 | Tidak ada registry/metadata klien, tidak ada daftar klien yang dikenal, tidak ada tabel relasi client-project. | (belum ada) | Tidak dapat mengelola atau mencabut akses per klien secara terpusat. |
| T8 | `get_project(project_id)` tanpa `client_id` hanya mencari legacy; tidak bisa mencari project di namespace klien eksplisit kecuali caller memberikan `client_id` (tetapi tidak ada caller yang melakukannya). | `core/project_manager.py` | Namespace klien eksplisit secara efektif mati pada runtime. |

Peringatan (sesuai instruksi tugas): **Jangan menganggap client isolation sudah aman hanya berdasarkan source inspection.** Source inspection menunjukkan plumbing parsial sudah ada, tetapi wiring runtime belum ada. Isolasi belum diverifikasi pada runtime.

---

## 5. Hasil Evaluasi Client Isolation

Pertanyaan evaluasi (Section C) vs. fakta teramati:

| Pertanyaan | Hasil | Alasan |
|---|---|---|
| Setiap project memiliki identitas client yang konsisten? | **Tidak** | Runtime tidak mengeset `client_id` sama sekali. Semua project legacy tanpa identitas klien. |
| Project tanpa client ditangani fail-closed? | **Parsial** | `_validate_client_id` menolak `client_id` tidak valid, tetapi `_get_client_log_dir` fallback ke legacy (fail-open), dan authorization tidak memeriksa client. |
| Project dapat diakses melalui klien lain? | **Tidak dapat ditolak** | Hanya satu namespace legacy pada runtime; tidak ada pembatasan lintas klien. Tidak ada bukti isolasi. |
| Authorization memvalidasi hubungan client-project? | **Tidak** | `authorization_manager.py` tidak memiliki parameter `client_id` dan tidak memeriksa kepemilikan project oleh klien. |
| Logger dan evidence berpotensi mencampur data antar-client? | **Ya (logger)** | System log shared. Project log dan evidence namespaced tapi tidak digunakan runtime. |
| Ada path traversal atau akses lintas direktori? | **Potensial di `docx_renderer`** | Bypass `path_safety` (bangun path langsung). Sisa modul melalui `resolve_project_directory`/`resolve_project_path`. |
| Data project lama ditangani bagaimana? | **Dipertahankan** | `DATA_ROOT/projects` tetap digunakan default; tidak ada logika migrasi/arsip. |
| Perubahan bisa dilakukan tanpa memindahkan/menghapus data lama? | **Ya** | Namespace baru `clients/<client_id>/projects` aditif, tidak menyentuh legacy. |

**Kesimpulan evaluasi:** Arsitektur memiliki fondasi plumbing isolasi (parameter `client_id` di lapisan data) tetapi **belum diwiring pada runtime**. Client isolation saat ini adalah **NOT VERIFIED** (sedangkan pada runtime efektifnya single-tenant legacy). Ini konsisten dengan gap G2 dan RB-1 dari B1.6.

---

## 6. Usulan Arsitektur Target

Prinsip: fail-closed, kompatibel dengan legacy, klien baru isolated, tidak memindahkan data lama.

### 6.1 Struktur direktori yang direkomendasikan

```
<DATA_ROOT>/
├── projects/                      # Legacy single-tenant (tahan, read-only kompatibel)
│   └── <project_id>/
│       ├── project_config.json
│       ├── logs/
│       ├── documentation/
│       ├── reports/
│       └── evidence/
├── clients/                       # Namespace multi-klien baru
│   └── <client_id>/               # Satu folder per klien
│       ├── clients.json           # Metadata klien (nama, kontak, created_at, status)
│       └── projects/
│           └── <project_id>/
│               ├── project_config.json   (masukkan field "client_id")
│               ├── logs/
│               ├── documentation/
│               ├── reports/
│               └── evidence/
└── logs/                          # System log (shared, tanpa data klien sensitif)
```

Aturan penamaan: `client_id` dan `project_id` patuhi `[A-Za-z0-9_-]{1,64}`, tidak ada separator/traversal (sudah ada di `_validate_client_id` dan `PROJECT_ID_PATTERN`).

### 6.2 Identitas dan validasi client

- Tambahkan `clients/<client_id>/clients.json` sebagai registry klien: `client_id`, `client_name`, `created_at`, `status` ("active"/"suspended").
- Validasi `client_id` melalui `_validate_client_id` (sudah ada) — **fail-closed**: `client_id` tidak valid atau tidak dikenali → ditolak, tidak ada fallback ke legacy.
- Fungsi baru: `get_client(client_id)` → mengembalikan metadata atau raises `KeyError`/`FileNotFoundError` jika klien tidak terdaftar.
- Pendaftaran klien baru melalui fungsi terpisah (bukan di alur project biasa), dengan validasi keunikan `client_id`.

### 6.3 Relasi client-project

- `project_config.json` ditambah field `client_id` (nullable untuk legacy).
- `create_project(project_id, ..., client_id)` wajib `client_id` untuk project baru; jika diberikan, validasi bahwa klien aktif, lalu buat di `clients/<client_id>/projects/<project_id>/`.
- `get_project(project_id, client_id)` — jika `client_id` diberikan, validasi bahwa project berada dalam namespace klien tersebut (tidak boleh mencari project klien A menggunakan `client_id` B).
- Project legacy (tanpa `client_id`) tetap dapat diakses dengan `client_id=None` untuk kompatibilitas, tetapi tidak dapat dicampur dalam alur multi-klien baru.

### 6.4 Aturan authorization

- `authorization_manager.py` terima `client_id` opsional.
- Path otorisasi: `clients/<client_id>/projects/<project_id>/authorization/authorization.json` jika `client_id` diberikan; legacy jika `None`.
- Sebelum membuat/memvalidasi otorisasi, konfirmasi project exists dalam namespace klien tersebut (relasi client-project divalidasi).
- `validate_authorization(project_id, client_id, target_url, ...)` — gagal jika project tidak milik klien.

### 6.5 Aturan fail-closed

- `client_id` yang tidak diberikan atau tidak valid → operasi ditolak (kecuali mode legacy disengaja untuk project lama).
- `_get_client_log_dir`: hilangkan fallback diam ke legacy; kembalikan `None` atau raise saat klien tidak valid.
- System log tetap shared tetapi **tidak boleh menyimpan identitas klien sensitif** (sanitasi sudah ada via `sanitize_text`).
- Semua alur menulis baru harus menargetkan namespace klien yang valid; tidak ada "silent fallback" ke legacy.

### 6.6 Strategi kompatibilitas project lama

- `DATA_ROOT/projects/<project_id>` tetap utuh; tidak dipindahkan, tidak dihapus.
- Alur existing (agent.py menu scanner, report, evidence) tetap bekerja untuk project legacy dengan `client_id=None`.
- Project baru diwajibkan `client_id` dan ditempatkan di namespace klien.
- Tidak ada project yang "hilang" saat beralih ke multi-klien.

### 6.7 Strategi migrasi yang aman dan dapat di-rollback

- Migrasi opsional: alat pindah project dari legacy ke klien tertentu (copy, tidak move; verifikasi SHA-256 evidence; update `project_config.json` dengan `client_id`).
- Rollback: karena aslinya di-copy, folder legacy tetap ada; hapus hanya setelah verifikasi sukses dan konfirmasi pengguna.
- Tidak ada migrasi otomatis pada awal fase B2; migrasi dilakukan secara eksplisit dan terpisah.

### 6.8 Pemisahan evidence, logs, reports, metadata

| Jenis data | Lokasi legacy | Lokasi multi-klien baru | Pemisahan |
|---|---|---|---|
| System log | `DATA_ROOT/logs/` | sama (shared, tidak ada data klien sensitif) | Tidak perlu pisah per klien |
| Project log | `projects/<pid>/logs/` | `clients/<cid>/projects/<pid>/logs/` | Per klien+project |
| Evidence | `projects/<pid>/evidence/` | `clients/<cid>/projects/<pid>/evidence/` | Per klien+project |
| Reports | `projects/<pid>/reports/` | `clients/<cid>/projects/<pid>/reports/` | Per klien+project |
| Dokumentasi/DOCX | `projects/<pid>/documentation/` | `clients/<cid>/projects/<pid>/documentation/` | Per klien+project |
| Authorization | `projects/<pid>/authorization/` | `clients/<cid>/projects/<pid>/authorization/` | Per klien+project |
| Project config | `projects/<pid>/project_config.json` | `clients/<cid>/projects/<pid>/project_config.json` (+ field client_id) | Per klien+project |
| Client metadata | (belum ada) | `clients/<cid>/clients.json` | Per klien |

---

## 7. Perbandingan dengan Arsitektur Saat Ini dan Perubahan yang Diperlukan

| Aspek | Saat ini | Target | Perubahan yang diperlukan (checkpoint berikutnya) |
|---|---|---|---|
| `client_id` runtime | Tidak pernah digunakan (selalu None) | Wajib untuk project baru, diwire melalui agent.py | `agent.py`: kumpulkan dan lewatkan `client_id` ke semua fungsi project |
| `data_paths.py` | Sudah mendukung namespace | Tidak perlu perubahan inti | Tidak ada (sudah baik) |
| `project_manager.py` | Sudah terima `client_id` | Tidak perlu perubahan inti | Tidak ada |
| `authorization_manager.py` | Tidak ada `client_id` | Tambahkan parameter, validasi relasi client-project | Ubah `_authorization_path`, `create_authorization`, `get_authorization`, `validate_authorization`, `revoke_authorization` |
| `logger.py` | Fallback diam pada `_get_client_log_dir` | Fail-closed, tidak ada fallback | Ubah `_get_client_log_dir` |
| `report_manager.py` | Tidak ada `client_id` | Tambahkan parameter | Ubah `save_inspection_report` |
| `docx_renderer.py` | Bypass `path_safety`, tidak ada `client_id` | Gunakan `resolve_project_directory`, tambah `client_id` | Ubah `_verified_image`, `render_approved_docx` |
| `test_run_manager/test_case_model/findings` | Tidak ada `client_id` | Tambahkan parameter opsional | Ubah tanda tangan fungsi |
| Registry klien | Tidak ada | `clients/<cid>/clients.json` + `get_client()` | File/fungsi baru |

Perubahan yang **dilarang** dalam inspeksi ini (dan semua checkpoint B2.1): tidak ada perubahan source code sama sekali. Daftar di atas adalah usulan untuk checkpoint berikutnya (B2.2 implementasi), bukan tindakan yang sudah dilakukan.

---

## 8. Test Plan untuk B2

Test harus dijalankan dengan temporary DataRoot terisolasi, tidak mengubah `D:\Badrun\Projects\tmp`.

1. **Namespace isolation:** Buat project ID yang sama di dua klien berbeda (`alpha` dan `beta`). Konfirmasi `get_project(PID, client_id="alpha")` tidak mengembalikan project klien beta, dan sebaliknya. (Terkait: `tests/test_evidence_client_isolation_20g.py` sudah ada dan dapat diacu.)
2. **Cross-client access denied:** Coba daftar/memasukkan project klien A menggunakan `client_id` klien B → harus ditolak.
3. **Authorization client-scoped:** Buat otorisasi untuk project di klien alpha, lalu coba `validate_authorization` dengan `client_id="beta"` → harus ditolak.
4. **Fail-closed invalid client_id:** Operasi dengan `client_id` tidak valid → error, tidak fallback ke legacy.
5. **Legacy compatibility:** Project legacy (`client_id=None`) tetap dapat dibaca/ditulis sesuai perilaku saat ini.
6. **Path safety:** Coba traversal/simbolik link pada path klien → harus ditolak oleh `resolve_project_directory`/`resolve_project_path` (termasuk `docx_renderer` setelah diperbaiki).
7. **Evidence isolation:** `register_evidence`/`verify_evidence` dengan `client_id` berbeda → tidak saling terlihat.

Semua test dijalankan individual dengan temporary DataRoot, output disimpan ke file evidence (pola B1.6.3).

---

## 9. Daftar Perubahan yang Diperlukan pada Checkpoint Berikutnya

1. `agent.py`: kumpulkan `client_id` saat pembuatan project dan lewatkan ke seluruh alur project (create, get, list, authorization, report, evidence).
2. `core/authorization_manager.py`: tambahkan parameter `client_id`, validasi relasi client-project, path otorisasi namespaced.
3. `core/logger.py`: hilangkan fallback diam di `_get_client_log_dir` (fail-closed).
4. `core/report_manager.py`: tambahkan parameter `client_id` pada `save_inspection_report`.
5. `core/docx_renderer.py`: gunakan `resolve_project_directory` (bukan `PROJECTS_DIR / project_id` langsung), tambahkan parameter `client_id`.
6. `core/test_run_manager.py`, `core/test_case_model.py`, `core/findings.py`: tambahkan parameter `client_id` opsional.
7. Registry klien: `clients/<client_id>/clients.json` dan fungsi `get_client(client_id)`.
8. Test B2 baru berdasarkan Section 8, dijalankan dengan temporary DataRoot terisolasi.

---

## 10. Git Status dan Konfirmasi DataRoot Tidak Berubah

**Git status (seperti teramati, tidak ada perubahan baru dari inspeksi B2.1):**

```
 M core/authorization_manager.py   ← B1.4 fix (predating B2.1, tidak diubah tugas ini)
 M core/logger.py                  ← B1.2 fix (predating B2.1, tidak diubah tugas ini)
?? docs/AI_QA_ASSISTANT_CHECKPOINT_B1_1_SECURITY_BASELINE_INSPECTION.md
?? docs/AI_QA_ASSISTANT_CHECKPOINT_B1_2_LOGGER_BUG_REMEDIATION.md
?? docs/AI_QA_ASSISTANT_CHECKPOINT_B1_3_SECURITY_BEHAVIORAL_VERIFICATION.md
?? docs/AI_QA_ASSISTANT_CHECKPOINT_B1_4_AUTHORIZATION_BEHAVIORAL_VERIFICATION.md
?? docs/AI_QA_ASSISTANT_CHECKPOINT_B1_5_PATH_SAFETY_BEHAVIORAL_VERIFICATION.md
?? docs/AI_QA_ASSISTANT_CHECKPOINT_B1_6_SECURITY_GAP_ASSESSMENT.md
?? docs/AI_QA_ASSISTANT_CHECKPOINT_B1_6_1_EVIDENCE_RECONCILIATION.md
?? docs/AI_QA_ASSISTANT_CHECKPOINT_B1_6_2_FINAL_TEST_COUNT_RECONCILIATION.md
?? docs/AI_QA_ASSISTANT_CHECKPOINT_B1_6_3_AUTHORITATIVE_TEST_EVIDENCE.md
?? docs/AI_QA_ASSISTANT_CHECKPOINT_B1_6_3_1_EVIDENCE_ARTIFACT_AUDIT.md
?? docs/AI_QA_ASSISTANT_CHECKPOINT_B2_1_CLIENT_ISOLATION_ARCHITECTURE_INSPECTION.md  ← baru (dokumen ini)
?? tests/test_authorization_behavioral.py
?? tests/test_logger_exception.py
?? tests/test_path_safety_behavioral.py
?? tests/test_security_behavioral.py
```

- `git diff --check`: tidak ada whitespace error (exit 0).
- Tidak ada commit atau push yang dilakukan.
- B2.2 belum dimulai (hanya inspeksi dan desain).

**DataRoot:**
- `D:\Badrun\Projects\tmp\projects`: 14 folder intact (termasuk `VIEWER16C`).
- Tidak ada file baru, tidak ada file diubah di DataRoot utama.
- Tidak ada folder yang dipindahkan atau dihapus.
- Tidak ada konfigurasi keamanan yang diubah.
- Tidak ada dependency yang ditambah.
- Tidak ada migrasi data yang dilakukan.

---

## 11. Rekomendasi GO/NO-GO B2.2

**Rekomendasi: GO (dengan catatan)** untuk melanjutkan ke B2.2 (implementasi Client Isolation), dengan syarat:

1. Arsitektur target (Section 6) disetujui sebelum implementasi.
2. Semua perubahan dalam Section 9 dilakukan sebagai source code change (di luar inspeksi ini).
3. Test plan Section 8 dijalankan dan lulus dengan temporary DataRoot terisolasi sebelum dikatakan VERIFIED.
4. `docx_renderer.py` path-safety bypass (T3) dan logger fail-open (T5) diperbaiki sebagai bagian prioritas B2.2.
5. Client isolation **belum** dapat dikatakan VERIFIED pada tahap inspeksi ini; statusnya adalah NOT VERIFIED pada runtime, mencerminkan gap G2/RB-1 dari B1.6.

Tidak ada source code, konfigurasi, DataRoot, VIEWER16C, dependency yang diubah dalam tugas ini. Tidak ada commit atau push. Berhenti dan menunggu review pengguna sebelum B2.2.
