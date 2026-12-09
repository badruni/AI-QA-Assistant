# Checkpoint 20G-R2 — Minimal Recovery: evidence_manager Legacy Import

| Field | Value |
|---|---|
| Document | `docs/AI_QA_Assistant_CHECKPOINT_20G_R2_MINIMAL_RECOVERY_20261209.md` |
| Date | 2026-12-09 (Asia/Jakarta) |
| Phase / active task | BL-03 Evidence Client Isolation — 20G-R2 Minimal Recovery |
| Related checkpoints | R1: `docs/AI_QA_Assistant_CHECKPOINT_20G_RECOVERY_INSPECTION_20261209.md`; 20G: `docs/AI_QA_Assistant_CHECKPOINT_20G_BL03_EVIDENCE_ISOLATION_20261209.md` (tidak ditimpa) |
| Protocol version applied | OpenCode Working Protocol 1.1 |
| Task status | **PASS** (perbaikan terkecil terpasang & teruji terisolasi; lihat §13 untuk batasan) |

---

## 1. Tujuan

Memperbaiki kerusakan jalur legacy pada `core/evidence_manager.py` sesuai laporan R1, dengan perubahan **minimal satu baris import**:

- Jalur legacy `client_id=None` tidak lagi NameError.
- Atribut `evidence_manager.PROJECTS_DIR` tersedia kembali untuk test lama yang memakai `patch.object`.
- Jalur eksplisit `client_id` tetap memakai `get_projects_dir(client_id)`.

**Di luar scope:** regresi 20E `project_manager`, full test suite, 20H, perubahan file lain, commit/push.

## 2. Bukti Diperiksa

| # | Bukti | Cara |
|---|---|---|
| B1 | Protocol kerja 470 baris | dibaca penuh pada task ini (2 sesi baca) |
| B2 | `git branch/rev-parse/status` sebelum perubahan | shell |
| B3 | `core/evidence_manager.py` L1–L20 (import) + seluruh referensi `PROJECTS_DIR` | shell (sebelum edit) |
| B4 | `tools/run_tests_isolated.py` (63 baris, dibaca penuh sebelum memanggil test) | baca |
| B5 | Kondisi DataRoot (`AI_QA_DATA_DIR` + `Test-Path`, read-only) | shell |
| B6 | Compile check + import check + diff-vs-backup + format file | shell (Tahap D) |
| B7 | Empat run test terisolasi (42 test) dengan output aktual | shell (Tahap E) |
| B8 | `git status`, mtime file scope, hash file OC-01, HEAD | shell (Tahap F) |

## 3. Hasil

- **Tahap A (kondisi awal):** cocok dengan laporan R1 — branch `master` @ `c1a6211`, 6 file modified, L13 tanpa `PROJECTS_DIR`, L70 memakai `PROJECTS_DIR`, backup lama & test 20G ada, DataRoot `C:\tmp\test_ev` (tidak ada). **Tidak ada perbedaan material → lanjut.** (VERIFIED)
- **Tahap B (backup):** `core/evidence_manager.py.pre_20g_r2_20261209_154258.bak` dibuat; byte-identical dengan file aktif pra-edit. (VERIFIED)
- **Tahap C (perbaikan):** satu baris import diubah persis ke target konseptual; tidak ada bagian lain disentuh. (VERIFIED)
- **Tahap D (verifikasi statis):** compile OK; atribut `PROJECTS_DIR` = `WindowsPath` tersedia; diff vs backup = tepat 1 baris; format BOM+CRLF+final-newline utuh. **Compile check TIDAK dianggap bukti pemulihan runtime** — pemulihan runtime dibuktikan oleh test Tahap E. (VERIFIED)
- **Tahap E (test terisolasi):** 4 run, **42 test dijalankan, semua OK, exit 0** (rincian §10). Isolasi DataRoot: runner menyetel `AI_QA_DATA_DIR` ke direktori temporer **sebelum** child process mengimpor modul apa pun, lalu menghapusnya (`tools/run_tests_isolated.py` L26–L43, L55–L59 — dibaca pada task ini). (VERIFIED)
- **Tahap F (pemeriksaan akhir):** hanya `core/evidence_manager.py` yang berubah; backup & SHA256 cocok; HEAD `c1a6211`; file OC-01 utuh; DataRoot tidak ada/tidak berubah; tanpa commit/push. (VERIFIED)
- **Tahap G (laporan ini):** ditulis, lalu diverifikasi ulang (§13 akhir). (VERIFIED)

## 4. Temuan

1. **Perbaikan bekerja untuk yang dijanjikan:** jalur legacy evidence kembali berfungsi (dibuktikan `test_legacy_mode_without_client_id_still_works` lolos), dan 15 situs patch `evidence_manager.PROJECTS_DIR` kembali valid (dibuktikan `test_evidence_manager`, `test_evidence_checkpoint_s`, `test_evidence_viewer` — semuanya lolos).
2. **Regresi 20E TIDAK terbukti pulih dan memang di luar scope (NOT VERIFIED):** ketiga modul test lama lolos karena jalur legacy `_resolve_project_dir` **tidak memanggil** `get_project` (ia membaca `project_config.json` langsung dari modul `PROJECTS_DIR`) — analisis statis; artinya fungsi `project_manager` yang terdampak 20E tidak dijalankan oleh 42 test ini. Jangan menganggap suite penuh hijau.
3. Tidak ada kegagalan yang berkaitan dengan 20E pada checkpoint ini → syarat STOP "kegagalan terkait 20E" tidak terpicu.
4. `test_evidence_checkpoint_s` lolos meski menambal `project_manager.PROJECTS_DIR` — konsisten dengan temuan 2: patch itu tidak relevan bagi jalur yang diuji.
5. Side effect yang disengaja & dicatat: satu file backup baru (§9) dan pyc sementara di `%TEMP%` (compile check; bukan di repo).

## 5. Status

| Item | Status | Dasar |
|---|---|---|
| Tahap A–D (inspeksi, backup, edit 1 baris, verifikasi statis) | **VERIFIED** | perintah & output sesi ini |
| Pemulihan jalur legacy (runtime) | **VERIFIED** | test fokus 20G lolos, termasuk test legacy |
| Test fokus 20G (9/9) | **VERIFIED** | `Ran 9 … OK`, exit 0 |
| Test evidence lama (10 + 5 + 18) | **VERIFIED** | output aktual §10 |
| Kondisi suite penuh | **NOT VERIFIED** | full suite dilarang di checkpoint ini |
| Regresi 20E project_manager | **NOT VERIFIED** (tidak diuji, tidak diperbaiki) | di luar scope; lihat temuan 2 |
| Klaim angka suite lama (686/5F/72E) | **REPORTED** | laporan R1/R2 sebelumnya, tidak dijalankan ulang |
| DataRoot & file di luar scope tidak berubah | **VERIFIED** | §11, §12 |
| Pekerjaan lanjutan (20H, remediasi 20E) | **BLOCKED** | menunggu instruksi |

## 6. Dampak MVP

- **Pulih:** operasi evidence single-tenant (`register_evidence` / `list_evidence` / `verify_evidence` tanpa `client_id`) — komponen inti MVP yang sebelumnya rusak NameError — kembali berfungsi dan teruji.
- **Pulih:** kontrak patch test lama terhadap `evidence_manager.PROJECTS_DIR` (15 situs/7 file) kembali sah.
- **Belum berubah:** jalur multi-tenant sudah lolos 9 test isolasi (termasuk uji silang antar-client) → klaim isolasi client kini **TERVERIFIKASI pada level unit test terisolasi** (sebelumnya NOT VERIFIED di R1).
- **Belum berubah:** kesehatan suite penuh tetap tidak diketahui; regresi 20E masih menghalangi sinyal regresi menyeluruh.

## 7. Keputusan

**CONFIRMED:**

- Target import `from core.project_manager import PROJECTS_DIR, get_project, validate_project_id` — instruksi pengguna pada checkpoint ini; sesuai bukti R1; diterapkan persis.
- Pendekatan "minimal 1 baris, legacy tetap memakai modul `PROJECTS_DIR` sebagai jangkar patch" — konsisten dengan desain 20G yang tercatat di docstring.
- Runner resmi `tools/run_tests_isolated.py` dengan sintaks modul dotted (`tests.test_x`) — diverifikasi dari kode runner sebelum dipakai.

**PENDING:**

- P-1 (dari R1): opsi remediasi regresi 20E — Opsi A (legacy path project_manager kembali ke modul `PROJECTS_DIR`) vs Opsi B (perbarui patch test ke `data_paths.DATA_ROOT`).
- P-2 (dari R1): kapan full suite dijalankan untuk memverifikasi angka 686/5F/72E.
- P-3 (dari R1): pengembalian format CRLF/final-newline `project_manager.py`, `logger.py`.

## 8. Perubahan Kode dan Diff

Satu file diubah: `core/evidence_manager.py` — **tepat satu baris**.

```diff
--- a/core/evidence_manager.py (pra-edit / backup R2)
+++ b/core/evidence_manager.py (aktif)
@@ -10,7 +10,7 @@
 from pathlib import Path
 import tempfile
 from uuid import uuid4

-from core.project_manager import get_project, validate_project_id
+from core.project_manager import PROJECTS_DIR, get_project, validate_project_id
 from core.path_safety import resolve_project_directory, resolve_project_path
 from core.data_paths import get_projects_dir
 from core.security import sanitize_text, sanitize_url
```

- Sumber diff: `git diff --no-index` backup R2 → file aktif (Tahap D); diff vs HEAD tetap `50 insertions(+), 11 deletions(-)` (stat tidak berubah karena hanya isi baris import yang kembali).
- **Tidak diubah:** `_resolve_project_dir`, jalur `get_projects_dir(client_id)`, signature, metadata evidence, path safety, dan semua file lain (`project_manager`, `data_paths`, `evidence_viewer`, `logger` dilarang & terverifikasi tidak tersentuh).
- Format: BOM UTF-8 + CRLF (325) + final newline dipertahankan; tanpa perubahan EOL/encoding (protocol §4.3).

## 9. Backup dan SHA256

| File | Size | SHA256 | Verifikasi |
|---|---:|---|---|
| `core/evidence_manager.py.pre_20g_r2_20261209_154258.bak` (BARU) | 12266 | `FE415072018BE599598C36AA85BB19EF448D94116CFBDDBAE00E1AFD4EDC47DE` | byte-identical dengan file aktif **sebelum** edit (`SequenceEqual=True`, hash sama) |
| `core/evidence_manager.py` (aktif, sesudah edit) | 12266 | berbeda dari backup (hanya 1 baris) | lihat §8 |

- Backup lama `core/evidence_manager.py.bak` (10425 B, 30/11) **tidak ditimpa/dihapus**.
- Nama backup unik, tidak ada file overwrite; tidak ada backup lain yang dibuat/dihapus.

## 10. Hasil Test Aktual

Runner: `& .\.venv-scanner\Scripts\python.exe .\tools\run_tests_isolated.py <modul>` (sintaks diverifikasi dari kode runner: `tests` positional → `python -m unittest <modul>`; `AI_QA_DATA_DIR` temporer disetel sebelum import child).

| # | Modul | Perintah (argumen runner) | Hasil aktual | Exit |
|---|---|---|---|---|
| 1 | Fokus 20G | `tests.test_evidence_client_isolation_20g` | **Ran 9 tests in 0.339s — OK** | 0 |
| 2 | Evidence lama | `tests.test_evidence_manager` | **Ran 10 tests in 0.207s — OK** | 0 |
| 3 | Evidence lama | `tests.test_evidence_viewer` | **Ran 5 tests in 0.015s — OK** | 0 |
| 4 | Evidence lama | `tests.test_evidence_checkpoint_s` | **Ran 18 tests in 3.821s — OK** | 0 |

- Total: **42 test dijalankan, 0 failed, 0 errors, 0 skipped** (output `OK` tanpa penanda skip), **bukan `Ran 0 tests`**.
- Full suite: **tidak dijalankan** (dilarang checkpoint ini).
- Test dijalankan hanya lewat isolated runner; tidak ada test langsung di luar runner.

## 11. Git Status dan HEAD

- Branch `master`, HEAD **`c1a6211`** — sama seperti sebelum checkpoint ini; **tidak ada commit/push**.
- File modified: **6** (daftar sama seperti sebelumnya; `core/evidence_manager.py` sudah modified sejak 20G — isi bertambah 1 baris import).
- Untracked baru akibat checkpoint ini: **1** — `core/evidence_manager.py.pre_20g_r2_20261209_154258.bak` (+ laporan ini setelah Tahap G).
- File OC-01 `.opencode/opencode-fallback.jsonc`: **481 byte, mtime 09/12/2026 15:04:28 — tidak berubah**.
- Pemeriksaan mtime: hanya `core/evidence_manager.py` (15:43:19) yang berubah setelah jam mulai checkpoint (15:42) di antara `core/*.py` dan `tests/*.py`.

## 12. Konfirmasi DataRoot Tidak Berubah

- `AI_QA_DATA_DIR` = `C:\tmp\test_ev` — **tetap, tidak dimodifikasi**; `Test-Path` = False (direktori tidak ada) sehingga mustahil ada tulisan ke sana.
- Test berjalan dengan DataRoot temporer milik runner (`ai_qa_test_*`), yang dibuat **sebelum** child import dan dihapus di `finally` runner — terpisah penuh dari DataRoot pengguna dan dari environment variable sesi ini.
- Tidak ada environment variable yang diubah pada sesi ini. **VERIFIED.**

## 13. Batasan dan Pekerjaan Tersisa

**Batasan:**

1. Pemulihan runtime diverifikasi untuk 42 test evidence — **bukan** untuk suite penuh; klaim "suite hijau" = **NOT VERIFIED**.
2. Regresi 20E (`project_manager` → `get_projects_dir`) **belum disentuh dan belum teruji** oleh checkpoint ini (di luar scope; lihat P-1).
3. Compile/import check bukan bukti runtime (diperlakukan demikian sejak Tahap D).
4. Tidak ada pengujian performa, multi-thread, atau Windows-junction nyata di luar yang sudah dicakup test.

**Pekerjaan tersisa (menunggu instruksi):**

- P-1: remediasi 20E (Opsi A/B) → checkpoint terpisah.
- P-2: full suite terisolasi untuk memverifikasi/mengoreksi angka 686/5F/72E lama.
- P-3: format `project_manager.py` / `logger.py` (CRLF + final newline).
- 20H dan kelanjutan BL-03 setelah R2.

**Verifikasi laporan:** file ini dibaca ulang setelah penulisan; ukuran, 13 seksi wajib, dan pemisahan status (VERIFIED/REPORTED/NOT VERIFIED/NOT PASSED/BLOCKED) diperiksa; lokasi ditampilkan di akhir sesi.
