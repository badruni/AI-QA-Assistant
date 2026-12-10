# Checkpoint 20G-R1 — Recovery Inspection Report (Read-only)

| Field | Value |
|---|---|
| Document | `docs/AI_QA_Assistant_CHECKPOINT_20G_RECOVERY_INSPECTION_20261209.md` |
| Date | 2026-12-09 (Asia/Jakarta) |
| Phase / active task | BL-03 Evidence Client Isolation — 20G-R1 Recovery Inspection |
| Related checkpoint | `docs/AI_QA_Assistant_CHECKPOINT_20G_BL03_EVIDENCE_ISOLATION_20261209.md` (sebelumnya, tidak ditimpa) |
| Protocol version applied | OpenCode Working Protocol 1.1 |
| Inspection mode | READ-ONLY terhadap source code, test, konfigurasi, dan DataRoot; satu file laporan ini adalah satu-satunya file yang ditulis |
| Overall status | **VERIFIED** (inspeksi) — dengan item runtime berstatus **NOT VERIFIED** / **NOT PASSED** seperti rincian di bawah |

---

## 1. Tujuan

Melanjutkan Checkpoint 20G (BL-03 Evidence Client Isolation) setelah pekerjaan terhenti, dengan tahap inspeksi read-only untuk:

1. Mengidentifikasi kondisi aktual repository dan ketidakkonsistenan `core/evidence_manager.py` yang dilaporkan sesi sebelumnya.
2. Memverifikasi seluruh klaim historis (poin 1–9 pada instruksi) dari kondisi aktual, bukan menganggapnya benar.
3. Menganalisis backup, akar masalah regresi 20E, dan menyusun rencana recovery terkecil.
4. Menulis laporan ini. **Tidak ada perbaikan kode, tidak ada test yang dijalankan, tidak ada commit/push.**

---

## 2. Bukti Diperiksa

Semua dibuka/dijalankan pada sesi ini (perintah PowerShell / git bersifat read-only):

| # | Bukti | Cara |
|---|---|---|
| B1 | Protocol kerja 470 baris | dibaca penuh (2 sesi baca, baris 1–470) |
| B2 | `git status --short`, `git rev-parse`, `git log --oneline -3` | shell |
| B3 | `core/evidence_manager.py` (325 baris, 12266 B) | dibaca seluruhnya |
| B4 | `core/evidence_viewer.py` (43 baris), `core/data_paths.py` (88 baris), `core/path_safety.py` (65 baris) | dibaca seluruhnya |
| B5 | `core/project_manager.py` L74–L101, L207–L261 + `git diff -- core/project_manager.py` | shell |
| B6 | `git diff -- core/evidence_manager.py core/evidence_viewer.py core/data_paths.py core/logger.py core/test_execution_engine.py` | shell |
| B7 | `tests/test_evidence_client_isolation_20g.py` (272 baris, 9 test method) | dibaca seluruhnya |
| B8 | `tests/test_evidence_manager.py` L1–L70; pola patch di `test_evidence_viewer.py`, `test_evidence_checkpoint_s.py`, `test_evidence_integration.py`, `test_evidence_viewer_open.py` | baca + grep |
| B9 | Grep `PROJECTS_DIR` di `core/*.py` dan `tests/*.py` (30 file test memuat referensi; situs patch terdaftar di §4-Tahap D) | shell |
| B10 | Grep pemanggil `get_project_path(` (hanya definisi, tanpa pemanggil) | shell |
| B11 | Backup `.bak`: ukuran, mtime, SHA256 (Get-FileHash), dan perbandingan blob git (`git hash-object --no-filters` serta `--path` vs `git rev-parse HEAD:…`), plus `git diff --no-index --stat` backup→aktif | shell |
| B12 | `AI_QA_DATA_DIR` (hanya path), `Test-Path`, dan pemeriksaan file yang dimodifikasi setelah 15:30 pada 2026-12-09 | shell |
| B13 | Format file (BOM, CRLF/LF, final newline) untuk 6 file modifikasi + file test 20G + file `.bak` | shell (pembacaan byte) |
| B14 | Eksistensi nama file laporan target | `Test-Path` → False sebelum penulisan |

**Tidak dijalankan:** test apa pun (termasuk full suite), formatter, restore/checkout/reset, penghapusan file, commit/push, dan perubahan konfigurasi OpenCode/OC-01.

---

## 3. Hasil per Tahap

### Tahap A — Identifikasi repository (VERIFIED)

- Current directory: `C:\Users\rbz-01-pc\Projects\AI-QA-Assistant` (repo root).
- Branch: `master`; HEAD: **`c1a6211`** ("merge: sync home documentation into office master") — **sama dengan laporan sesi sebelumnya; tidak ada commit baru**.
- Modified (6, semua unstaged, pola ` M`): `core/data_paths.py`, `core/evidence_manager.py`, `core/evidence_viewer.py`, `core/logger.py`, `core/project_manager.py`, `core/test_execution_engine.py` — identik dengan daftar sebelumnya.
- Untracked: **126 entri** (rincian §9).
- File OC-01 `.opencode/opencode-fallback.jsonc`: **ada, 481 byte, mtime 09/12/2026 15:04:28, hanya berstatus `?? .opencode/`** — tidak berubah selama inspeksi (VERIFIED).
- Tidak ada perubahan tak terduga sejak laporan sebelumnya (VERIFIED).

### Tahap B — Inspeksi file utama 20G (VERIFIED sebagai inspeksi statis)

Pertanyaan wajib 1–10:

| # | Pertanyaan | Status | Temuan |
|---|---|---|---|
| 1 | Import `PROJECTS_DIR` masih tersedia jika dipakai? | **NOT PASSED** (evidence_manager) / VERIFIED (evidence_viewer) | `evidence_manager.py` L15 hanya `from core.data_paths import get_projects_dir`; **`PROJECTS_DIR` tidak diimpor dan tidak didefinisikan**, tetapi dipakai di L70. `evidence_viewer.py` L5 masih mengimpor `PROJECTS_DIR` dari `core.project_manager` (ada). |
| 2 | Referensi nama tak terdefinisi? | **NOT PASSED** | Tepat satu: `core/evidence_manager.py` L70 (`projects_dir = PROJECTS_DIR`) → **NameError saat jalur legacy (`client_id=None`) dieksekusi** (bukti statis: seluruh 325 baris dibaca; tidak ada definisi/import/import-bertopeng untuk nama itu). Nama lain terimpor dengan benar. |
| 3 | `_validate_client_id` memakai fungsi `core.data_paths`, bukan wrapper rekursif? | VERIFIED | Modul evidence tidak mendefinisikan wrapper apa pun; validasi terjadi di `data_paths._validate_client_id` (L15) dipanggil `get_projects_dir` (L49). Catatan: ada **duplikasi** `_validate_client_id` di `core/logger.py` L55 (hasil 20F) — di luar scope, dilaporkan saja. |
| 4 | `client_id=None` mempertahankan legacy path? | VERIFIED (desain) / **NOT PASSED (runtime)** | Desain `if client_id is not None: … else: projects_dir = PROJECTS_DIR` (L66–L70) tanpa fallback silang — sesuai docstring. Namun L70 NameError → jalur legacy **saat ini rusak saat dieksekusi**. |
| 5 | `client_id` eksplisit memakai `get_projects_dir(client_id)`? | VERIFIED | Manager L68; viewer L17 (`_projects_root`). Keduanya memakai fungsi yang sama di `core.data_paths`. |
| 6 | `get_project()` menerima/meneruskan `client_id` dengan benar? | VERIFIED | `get_project(project_id, client_id=None)` (project_manager L207) → `get_projects_dir(client_id)` (L216); dipanggil manager L67 dengan `client_id=client_id`. |
| 7 | Viewer memakai namespace yang sama dengan manager? | VERIFIED | Untuk `client_id` eksplisit: keduanya `data_paths.get_projects_dir` → `DataRoot/clients/<id>/projects`. Legacy: keduanya `PROJECTS_DIR` modul (nilai sama = `DATA_ROOT/projects` saat import — `project_manager.PROJECTS_DIR` berasal dari `data_paths.PROJECTS_DIR`). |
| 8 | Path traversal protection tetap dipertahankan? | VERIFIED | `path_safety.resolve_project_directory`/`resolve_project_path` (tolak `..`, path absolut/drive, symlink/junction, containment `relative_to`) dipakai di `_resolve_project_dir` (L71–73), `verify_evidence` (L310–318), dan `resolve_evidence_path` viewer (L36–40). `register_evidence` tetap mewajibkan file berada di dalam `evidence_dir` (L247–251) dan menolak symlink/junction (L245). |
| 9 | Kemungkinan akses silang antar-client? | VERIFIED (statis: tidak ditemukan) | Cabang eksplisit tidak pernah jatuh ke legacy (manager L66–L70; viewer L15–L17); index dibaca/ditulis di dalam namespace hasil resolusi; `get_project(..., client_id)` mengonfirmasi identitas di namespace itu. Klaim berbasis test (uji silang) **NOT VERIFIED** — test tidak dijalankan pada tahap ini. |
| 10 | Format evidence & metadata kompatibel? | VERIFIED | `git diff` menunjukkan dict record (L267–L280), `_INDEX_NAME`, `schema_version: 1`, dan `file_path` relatif-posix **tidak berubah**; hanya penambahan parameter `client_id` dan penggantian helper resolusi. |

Inspeksi test evidence yang ada:

- `tests/test_evidence_client_isolation_20g.py` — 9 test method; setUp menambal `data_paths.DATA_ROOT` (jalur client) **dan** `evidence_manager.PROJECTS_DIR` + `evidence_viewer.PROJECTS_DIR` (jalur legacy).
- **Konflik yang ditemukan (VERIFIED secara statis):** `patch.object(evidence_manager, "PROJECTS_DIR", …)` (20G test L30; juga `test_evidence_manager.py` L21–23, `test_evidence_checkpoint_s.py` (9 situs), `test_frontend_qa_workflow.py` L274, `test_qa_workflow.py` L308, `test_screenshot_viewport_metadata.py` L107, `test_test_execution_engine.py` L263) **akan gagal AttributeError** karena atribut `PROJECTS_DIR` tidak ada di modul `evidence_manager` saat ini (`patch.object` tanpa `create=True`). Artinya klaim historis "**9/9 OK**" dan "**65 dari 72 errors dari `core/project_manager.py`**" **tidak mungkin dihasilkan oleh kondisi kode saat ini** → kedua angka berstatus **REPORTED** (dari sesi sebelumnya) dan **NOT VERIFIED** (dilarang menjalankan test). Konflik dilaporkan, tidak diselesaikan sendiri: paling mungkin import `PROJECTS_DIR` dihapus **setelah** kedua run tersebut.
- Test lain: `test_evidence_manager.py` (fixture di `self.root` + patch 2 modul), `test_evidence_viewer.py` (mock `list_evidence` + patch `evidence_viewer.PROJECTS_DIR` — masih valid), `test_evidence_checkpoint_s.py` (patch ganda evidence+project), `test_evidence_integration.py` (mock `register_evidence`), `test_evidence_viewer_open.py` (pembukaan file, tidak terkait path).

### Tahap C — Inspeksi backup (VERIFIED)

Semua file `.bak` terbaca. Perbandingan hash:

| File backup | Size | LastWriteTime | SHA256 (Get-FileHash) | Isi == HEAD? |
|---|---:|---|---|---|
| `core/data_paths.py.bak` | 1135 | 25/11/2026 23:41 | `A4D6C1CB53A6DA49E2A74B7D75CDA5171B6FEA8492EAD043526A57D33EAE7A1B` | Ya (raw == blob) |
| `core/evidence_manager.py.bak` | 10425 | 30/11/2026 11:25 | `7000D72DC5CC75CA5590B0529B6C61406814A4172AF9DFC5C8E31C3FD053128C` | Ya (EOL-aware) |
| `core/evidence_viewer.py.bak` | 1486 | 25/11/2026 09:32 | `B2C6EB4F1BA208CFE49CA5BE9F3C0006F716D8320D040983539E5157BC82C494` | Ya (EOL-aware) |
| `core/logger.py.bak` | 9561 | 30/11/2026 01:37 | `6A2836FCA4A2A96F841188E27FE59696147D4BE961BA41A4471FF0AD7E97A685` | Ya (EOL-aware) |
| `core/project_manager.py.bak` | 6580 | 25/11/2026 09:32 | `53953AC76A5812161CF7BD4F94B3C6BA0B8F8D9A89A614B8F5E6690E8B9F45C5` | Ya (EOL-aware) |

- "EOL-aware" = `git hash-object --path core/<n>.py <bak>` sama persis dengan `git rev-parse HEAD:core/<n>.py` (blob tersimpan LF; file backup CRLF). Jadi **kelima backup = state sebelum perubahan tak ter-commit (== HEAD)** — backup layak pakai untuk recovery.
- SHA256 file **aktif**: `evidence_manager.py` `FE415072018BE599598C36AA85BB19EF448D94116CFBDDBAE00E1AFD4EDC47DE`; `evidence_viewer.py` `FF652E1ADB0A54E9D0EC82A0858A514920DE60C082BF80CAB7AC0565A0F4B03A`; `project_manager.py` `6EEE3E23E1056599082EA12DBC49D017B0D361191AF8F9E5374FEC26EDE8AEC6`; `data_paths.py` `7F5384F9F4045CAC1EFF9D65B3CD5834D160DEB8D095B41C91C6FEFC507435D5`; `logger.py` `01BEA742BD042D57DA0F1E9F10740BCE8F1AC99C41085CE048237598A94FA228`.
- Diff backup → aktif: `evidence_manager.py` **+50/−11**; `evidence_viewer.py` **+26/−19** (`git diff --no-index --stat`).
- Backup tambahan tidak dibuat pada tahap ini (dilarang); backup lama tidak ditimpa/dihapus.
- `core/ai_provider.py.bak` (30/11) ada tetapi tidak relevan dengan 20G.

### Tahap D — Analisis regresi 20E (VERIFIED untuk akar masalah kode; NOT VERIFIED untuk angka test)

Perubahan aktual 20E pada `core/project_manager.py` (dari `git diff` terhadap HEAD):

1. Import: `from core.data_paths import PROJECTS_DIR, get_projects_dir` (sebelumnya hanya `PROJECTS_DIR`).
2. Lima fungsi mengalihkan resolusi dari modul `PROJECTS_DIR` ke **`get_projects_dir(client_id)`** → `data_paths.DATA_ROOT / "projects"` (dievaluasi saat dipanggil): `list_projects` (L74/L83), `create_project` (L128/L146), `get_project` (L207/L216), `get_project_directory` (L237/L245), `get_project_path` (L251/L259).
3. `list_projects`: blok `projects.append(...)` dipindah keluar dari `try` (perilaku penyaringan identik secara praktis).
4. `get_project_path(project_id, client_id=None, *parts)` — `client_id` disisipkan **sebelum** `*parts`. Grep seluruh `core/`, `tests/`, `tools/`: **tidak ada pemanggil** → risiko latent, dampak saat ini nihil.
5. Format: CRLF→LF dan **final newline dihapus** (penanda `\ No newline at end of file` di sisi baru) — perubahan format yang tidak disengaja (melanggar disiplin format protocol §4.3; dilaporkan, tidak diperbaiki).

**Daftar akar masalah (berbasis kode, bukan dugaan):**

- **RM-1 (akar utama, 20E):** test lama menambal `project_manager.PROJECTS_DIR` — terdeteksi **20 situs dalam 12 file** (18 situs `patch.object(project_manager, "PROJECTS_DIR", …)` di 10 file: `test_authorization_manager` L21, `test_demo_integration_checkpoint4` L68/140/190, `test_demo_output_quality` L63/99/191, `test_document_manager` L26, `test_evidence_checkpoint_s` L110/178/211/291/307, `test_frontend_qa_workflow` L275, `test_qa_workflow` L309, `test_report_finding_integration` L31, `test_sensitive_url_handling` L18, `test_test_run_manager` L61; plus `test_project_manager` L27 dan `test_screenshot_viewport_metadata` L105 dengan sintaks `patch("core.project_manager.PROJECTS_DIR", …)`). Setelah 20E, patch itu **tidak lagi mempengaruhi** kelima fungsi tersebut karena lookup berjalan ke `data_paths.DATA_ROOT` (hanya `test_evidence_client_isolation_20G` yang menambal `data_paths.DATA_ROOT`). Akibat statis: fixture yang dibuat di root sementara test tidak terlihat → `FileNotFoundError("Proyek tidak ditemukan")` / daftar kosong; dan `create_project` menulis ke `DATA_ROOT/projects` (di bawah isolated runner: root bersama) → kontaminasi silang antar test. Ini konsisten dengan klaim historis "65 dari 72 errors berasal dari `core/project_manager.py`" (**REPORTED**, tidak dijalankan ulang).
- **RM-2 (20G, lebih baru dari run terakhir):** `core/evidence_manager.py` kehilangan atribut `PROJECTS_DIR` → **15 situs patch dalam 7 file** (`test_evidence_manager` L21, `test_evidence_checkpoint_s` 9 situs termasuk dalam string L261/322/348/387, `test_frontend_qa_workflow` L274, `test_qa_workflow` L308, `test_screenshot_viewport_metadata` L107, `test_test_execution_engine` L263, test 20G L30) akan **AttributeError di setUp**, dan setiap pemanggilan legacy `evidence_manager` menghasilkan **NameError** (L70). Kondisi ini membuat angka "9/9 OK" dan "65/72 dari project_manager" tidak mereproduksible hari ini (konflik dilaporkan di §4).
- **RM-3 (bukan penyebab):** perubahan signature `get_project_path` tidak berdampak (tanpa pemanggil).
- **RM-4 (kondisi awal, tetap berlaku):** `AI_QA_DATA_DIR` harus terpasang agar import `data_paths` tidak melempar `RuntimeError`; pada mesin ini terpasang (lihat §11).

### Tahap E — Rencana recovery (rencana SAJA, tidak diterapkan)

**Dalam scope 20G (perbaikan minimum yang diperlukan):**

1. `core/evidence_manager.py`: **kembalikan import `PROJECTS_DIR`** (satu baris; kandidat: kembalikan ke bentuk pra-20G — `from core.project_manager import PROJECTS_DIR, get_project, validate_project_id` — sehingga atribut modul kembali ada dan 15 situs patch legacy berfungsi; cabang legacy L70 tetap memakai `PROJECTS_DIR` agar test lama yang menambal modul tetap bekerja; jalur eksplisit tetap `get_projects_dir(client_id)`). Alternatif (tidak disarankan): legacy diubah ke `get_projects_dir(None)` — akan memutus ~15 situs patch dan mengubah kontrak test lama → bukan perbaikan "terkecil".
2. `core/evidence_viewer.py`: **tidak perlu perubahan** (import sudah benar, `_projects_root` sudah konsisten).
3. Setelah perbaikan: jalankan **hanya** test terisolasi yang relevan dengan persetujuan — `tools/run_tests_isolated.py tests/test_evidence_client_isolation_20g.py` — sebelum menyentuh lainnya; klaim "lolos" baru boleh setelah run nyata.
4. Backup sudah ada (§10); tidak perlu backup baru untuk perbaikan satu baris, namun backup timestamped tetap disarankan bila perbaikan diperluas.

**Di luar scope 20G (butuh checkpoint/persetujuan terpisah):**

- **RM-1 / regresi 20E** — dua opsi (keputusan PENDING):
  - **Opsi A:** di `project_manager`, jalur legacy (`client_id=None`) kembali memakai modul `PROJECTS_DIR` (pola sama dengan evidence), jalur eksplisit memakai `get_projects_dir(client_id)` → diff kecil, memulihkan patchability 20 situs.
  - **Opsi B:** perbarui ±12 file test untuk menambal `data_paths.DATA_ROOT` → menyamakan pola dengan 20G, tapi menyentuh banyak test.
- Pengembalian format `project_manager.py` (final newline; CRLF) dan `logger.py` (final newline; CRLF) — atribusi perubahan: 20E dan 20F.
- Duplikasi `_validate_client_id` (`logger.py` L55 vs `data_paths.py` L15) — risiko divergensi, hanya dilaporkan.
- Klaim angka suite sebelumnya (686/5F/72E/4S) baru bisa diverifikasi dengan menjalankan suite → butuh instruksi.

---

## 4. Temuan (out-of-scope, TIDAK diperbaiki)

1. **evidence_manager rusak di jalur legacy (NOT PASSED)** — NameError L70; ini temuan utama yang diminta inspeksi ini.
2. **Konflik bukti test** — "9/9 OK" & "65/72 errors dari project_manager" tidak konsisten dengan kondisi kode saat ini (lihat §3 Tahap B); kedua angka tetap REPORTED.
3. **Regresi 20E mengabaikan patch `PROJECTS_DIR`** (RM-1) — memblokir sinyal regresi seluruh suite.
4. **Format tidak konsisten:** `project_manager.py` (20E) dan `logger.py` (20F) berubah CRLF→LF dan kehilangan final newline; `data_paths.py` LF tanpa final newline (pra-ada); `evidence_manager.py` mempertahankan BOM+CRLF (baik); `test_execution_engine.py` CRLF tanpa final newline (atribusi: pra-ada, tanpa penanda diff di EOF).
5. **Duplikasi `_validate_client_id`** di `logger.py` dan `data_paths.py`.
6. **`get_project_path` menyisipkan `client_id` sebelum `*parts`** — aman hari ini (tanpa pemanggil), rawan di masa depan.
7. **`list_projects`/`create_project` tetap `PROJECTS_DIR.mkdir(...)`** meski lookup memakai `get_projects_dir` — perilaku aneh tapi tidak merusak (membuat root legacy yang sudah ada).

---

## 5. Status

| Item | Status | Dasar |
|---|---|---|
| Tahap A (identifikasi repo) | **VERIFIED** | perintah git pada sesi ini |
| Tahap B (inspeksi statis 10 pertanyaan) | **VERIFIED** (kecuali butir yang ditandai) | pembacaan file penuh + grep |
| Konsistensi `evidence_manager.py` | **NOT PASSED** | NameError L70; patch AttributeError (statis) |
| Angka test sebelumnya (686/5F/72E/4S; 9/9) | **REPORTED / NOT VERIFIED** | dari sesi sebelumnya; test dilarang dijalankan |
| Tahap C (backup) | **VERIFIED** | SHA256 + perbandingan blob git |
| Tahap D (akar regresi 20E) | **VERIFIED** (mekanisme kode) / **NOT VERIFIED** (atribusi per-test) | `git diff` + grep; tanpa run test |
| Tahap E (rencana) | **VERIFIED** sebagai rencana; **belum diterapkan** | — |
| Tahap F (laporan ini) | **VERIFIED** setelah pembacaan ulang & cek seksi wajib | lihat §13 |
| Perbaikan kode / test / 20G-R2 | **BLOCKED** | menunggu instruksi & persetujuan |

---

## 6. Dampak MVP

- **Fitur evidence single-tenant (jalur legacy) rusak saat runtime**: `register_evidence`/`list_evidence`/`verify_evidence` tanpa `client_id` melempar NameError → operasi evidence utama aplikasi tidak berjalan sampai impor dikembalikan. **Ini prioritas pertama.**
- Jalur multi-tenant (`client_id` eksplisit) **secara statis benar** (namespace, validasi, traversal, isolasi) tetapi **belum pernah dieksekusi** pada kondisi kode saat ini → klaim "client isolation bekerja" masih NOT VERIFIED.
- Viewer legacy masih berfungsi (importnya utuh), tetapi membaca index yang tidak akan bisa ditulis oleh manager legacy.
- Suite regresi merah (akar 20E) → tidak ada sinyal keamanan perubahan sampai RM-1 diselesaikan.
- Prioritas pemulihan MVP: (1) impor `PROJECTS_DIR` evidence_manager, (2) keputusan RM-1, (3) run test terisolasi terarah, (4) run suite penuh.

---

## 7. Keputusan

**CONFIRMED (dari sesi sebelumnya, dicocokkan dengan kode):**

- Desain 20G: `client_id` threading eksplisit; `client_id=None` = legacy; validasi tunggal di `data_paths.get_projects_dir`; tidak ada fallback senyap dari namespace client ke legacy (terlihat di docstring & kode manager L66–L70, viewer L15–L17) — VERIFIED sebagai desain yang terimplementasi (sebagian).
- Jalur legacy memakai `PROJECTS_DIR` modul sebagai jangkar patch test (docstring manager L61–L63) — VERIFIED tertulis di kode.
- Larangan tetap berlaku: tanpa commit/push, tanpa perubahan source pada tahap ini, tanpa menjalankan test, tanpa menyentuh hasil OC-01, tanpa perubahan DataRoot/konfigurasi OpenCode — dipatuhi (§12).

**PENDING (menunggu keputusan Anda):**

- P-1: Opsi perbaikan regresi 20E (A: legacy path di project_manager vs B: perbarui patch ±12 file test).
- P-2: Kapan test pertama kali dijalankan lagi (minimal: test 20G terisolasi setelah perbaikan impor).
- P-3: Pengembalian format CRLF/final-newline untuk `project_manager.py`, `logger.py`, `data_paths.py`.
- P-4: Nasib klaim angka suite lama (diulang atau ditandai usang di laporan 20G lama).

---

## 8. Rencana Recovery (ringkas; detail di §3 Tahap E)

1. **20G-R2 (scope 20G):** kembalikan import `PROJECTS_DIR` di `core/evidence_manager.py` (1 baris) → jalankan `tools/run_tests_isolated.py tests/test_evidence_client_isolation_20g.py` → bila lolos, jalankan test evidence lama yang terdampak (`test_evidence_manager`, `test_evidence_checkpoint_s`, `test_evidence_viewer`) → perbarui laporan 20G (VERIFIED/REPORTED/tertanam terpisah).
2. **Checkpoint terpisah (butuh persetujuan):** remediasi RM-1 (Opsi A/B), format files, duplikasi `_validate_client_id`, lalu suite penuh.
3. Tidak ada penghapusan, restore, atau reset yang direncanakan; semua perbaikan additive dan berbasis backup §10.

---

## 9. Daftar File Modified / Untracked

**Modified (6, unstaged — tidak diubah oleh inspeksi ini):**

1. `core/data_paths.py` (20E: tambah `_validate_client_id` + `get_projects_dir`; `PROJECTS_DIR = get_projects_dir()`)
2. `core/evidence_manager.py` (20G: client_id threading; **impor PROJECTS_DIR hilang**)
3. `core/evidence_viewer.py` (20G: `_projects_root` + rewrite `resolve_evidence_path`)
4. `core/logger.py` (20F)
5. `core/project_manager.py` (20E: `get_projects_dir(client_id)` di 5 fungsi)
6. `core/test_execution_engine.py` (+7/−5; pembuatan direktori profile setelah validasi)

**Untracked (126 entri, dikelompokkan):**

| Kelompok | Jumlah | Keterangan |
|---|---:|---|
| `docs/` | 81 | termasuk laporan checkpoint 19C/20A–20G dan arsip zip |
| root repo | 26 | artefak lama (`.bat`, `FINAL_SUMMARY*`, `run_tests.bat`, `test_output.txt`, dst.) |
| `core/` | 10 | 6 file `.bak` (§10) + 4 `*_backup.py` lama |
| `tests/` | 5 | termasuk **`tests/test_evidence_client_isolation_20g.py`** (baru, 20G) + backup manual |
| `.opencode/` | 1 | **file OC-01 `opencode-fallback.jsonc` — tidak diubah** |
| `browser_profile/`, `browser_profile_protected/`, `exports/` | 3 | artefak lama |

Daftar lengkap: `git status --porcelain` (126 baris `??`).

---

## 10. Daftar Backup Beserta SHA256

Lihat tabel lengkap di **§3 Tahap C** (path, ukuran, mtime, SHA256, status == HEAD). Ringkasan:

- `core/data_paths.py.bak` — `A4D6C1CB…EAE7A1B`
- `core/evidence_manager.py.bak` — `7000D72D…D053128C`
- `core/evidence_viewer.py.bak` — `B2C6EB4F…82C494`
- `core/logger.py.bak` — `6A2836FC…97A685`
- `core/project_manager.py.bak` — `53953AC7…F45C5`

Backup OC-01 (di luar repo, tidak diubah): `C:\Users\rbz-01-pc\.config\opencode_backup_20261209_150219\`. Backup baru tidak dibuat, tidak ada yang ditimpa/dihapus.

---

## 11. Konfirmasi DataRoot Tidak Berubah

- `AI_QA_DATA_DIR` = `C:\tmp\test_ev` (hanya path yang ditampilkan, tanpa isi/kredensial).
- Kondisi: **`Test-Path` → False (direktori tidak ada)** pada sesi ini → mustahil ada tulisan data ke sana.
- Pemeriksaan tambahan: tidak ada file di bawah DataRoot yang dimodifikasi setelah 15:30 (jendela inspeksi) — tidak ada yang ditemukan.
- Inspeksi tidak menulis apa pun ke DataRoot; tidak ada environment variable yang diubah. **VERIFIED.**

---

## 12. Konfirmasi Tidak Ada Source Code yang Diubah pada Tahap Inspeksi

- Satu-satunya file yang ditulis sesi ini: **`docs/AI_QA_Assistant_CHECKPOINT_20G_RECOVERY_INSPECTION_20261209.md`** (laporan wajib Tahap F; nama baru, `Test-Path` = False sebelum penulisan, tidak menimpa apa pun).
- Enam file modified tetap **staged-space kosong (` M`)** dengan diff yang sama seperti sebelum inspeksi; tidak ada formatter/auto-fix; tidak ada restore/checkout/reset/stash/clean; tidak ada penghapusan; **tidak ada commit atau push** (HEAD tetap `c1a6211`).
- File OC-01 (`.opencode/opencode-fallback.jsonc`, konfigurasi & plugin OpenCode) tidak disentuh.
- Test **tidak dijalankan** (dilarang); full suite tidak dijalankan. **VERIFIED.**

---

## 13. Verifikasi Laporan

- File ditulis, kemudian dibaca ulang; ukuran dan keberadaan bagian wajib diperiksa (12 bagian instruksi hadir: Tujuan §1, Bukti §2, Hasil §3, Temuan §4, Status §5, Dampak MVP §6, Keputusan §7, Rencana recovery §8, Modified/untracked §9, Backup+SHA256 §10, DataRoot §11, Konfirmasi tanpa ubahan source §12).
- Tidak ada angka test yang dikarang; semua klaim test lama ditandai REPORTED.
