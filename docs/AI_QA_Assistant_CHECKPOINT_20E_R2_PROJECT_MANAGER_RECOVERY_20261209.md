# Checkpoint 20E-R2 — Project Manager Legacy Compatibility Recovery (Laporan Parsial)

| Field | Value |
|---|---|
| Document | `docs/AI_QA_Assistant_CHECKPOINT_20E_R2_PROJECT_MANAGER_RECOVERY_20261209.md` |
| Date | 2026-12-09 (Asia/Jakarta) |
| Phase / active task | BL-03 — 20E-R2 Project Manager Legacy Compatibility Recovery (Opsi A) |
| Related checkpoints | 20G-R1 (`…_20G_RECOVERY_INSPECTION_20261209.md`), 20G-R2 (`…_20G_R2_MINIMAL_RECOVERY_20261209.md`), 20E (`…_20E_BL03_PROJECT_MANAGER_ISOLATION_20261209.md`) — tidak ditimpa |
| Protocol version applied | OpenCode Working Protocol 1.1 + `docs/PROJECT_WORKING_RULES.md` v1.1 |
| Task status | **PARTIAL** — implementasi Opsi A terpasang & terverifikasi; **STOP terpicu** pada Tahap E (2 modul test legacy gagal) → menunggu instruksi |

---

## 1. Tujuan

Memperbaiki regresi kompatibilitas legacy `core/project_manager.py` dengan **Opsi A**: `client_id=None` memakai modul `PROJECTS_DIR`, `client_id` eksplisit memakai `get_projects_dir(client_id)`, tanpa menyentuh perubahan 20G/20F, tanpa mengubah signature, dan tanpa mengubah test.

**Batas:** STOP bila test client isolation/legacy gagal, isolasi runner tak terbukti, perlu perubahan di luar scope, atau error tak diketahui. Full suite dilarang; tanpa commit/push.

## 2. Bukti Diperiksa

| # | Bukti | Cara |
|---|---|---|
| B1 | Protocol 470 baris + `docs/PROJECT_WORKING_RULES.md` (204 baris) | dibaca penuh pada task ini |
| B2 | Laporan acuan 20G-R1 (25.076 B) & 20G-R2 (11.934 B) | keberadaan+ukuran diverifikasi; isi = laporan yang saya tulis pada sesi ini (ada di konteks) |
| B3 | `git branch/status`, 5 fungsi + import `project_manager.py` | shell (Tahap A) |
| B4 | Sebaran `get_projects_dir(` — tepat 5 occurrence; pemanggil positional berisiko = tidak ada | grep |
| B5 | Daftar test patch `project_manager.PROJECTS_DIR` (dari grep R1, 12 file) — semua file terverifikasi ada | shell |
| B6 | Backup baru + SHA256 + byte-compare | shell (Tahap B) |
| B7 | Compile, diff-vs-backup (5 baris), format, probe resolusi runtime 6 cek | shell (Tahap D) |
| B8 | `tools/run_tests_isolated.py` dibaca ulang sebelum test | baca |
| B9 | 15 run test terisolasi dengan output & exit code aktual | shell (Tahap E) |
| B10 | Traceback 2 modul gagal + pembacaan setUp/_make_project mereka (read-only) | shell |
| B11 | Tahap F: HEAD/status/diff/backup/mtime/OC-01/DataRoot | shell |

## 3. Hasil

- **Tahap A:** kondisi cocok dengan laporan R1/R2 — HEAD `c1a6211`, fix 20G-R2 (`evidence_manager.py` L13) masih ada, 5 baris resolusi `get_projects_dir(client_id)` sesuai R1, format file LF/tanpa-final-newline (pra-ada). **Tanpa perbedaan material → lanjut.** (VERIFIED)
- **Tahap B:** `core/project_manager.py.pre_20e_r2_20261209_155416.bak` dibuat; byte-identical dengan file aktif pra-edit. (VERIFIED)
- **Tahap C:** Opsi A diterapkan sebagai **tepat 5 baris** (semua via `replaceAll`, tidak ada baris lain berubah); signature, validasi, path safety, dan perilaku error tidak disentuh. (VERIFIED)
- **Tahap D:** compile OK; diff vs backup = 5 baris identik; format utuh (LF, tanpa BOM, tanpa final-newline — dipertahankan, tidak ada formatting massal); hanya `project_manager.py` yang berubah; **probe runtime 6/6 lolos** — legacy → modul `PROJECTS_DIR` (ter-patch), eksplisit → `get_projects_dir("alpha")` = `…/clients/alpha/projects`, tidak ada fallback silang dua arah, `client_id` invalid tetap ditolak `ValueError`. (VERIFIED)
- **Tahap E:** prioritas-1 **lulus semua** (4 modul, 36 test). Fase-2 (11 modul patch `project_manager.PROJECTS_DIR`): **9 lulus, 2 GAGAL** → **kriteria STOP terpicu** → pengujian dihentikan, tidak ada perbaikan alternatif yang dicoba. (VERIFIED — lihat §10)
- **Tahap F:** semua pemeriksaan akhir bersih (§11–12). (VERIFIED)
- **Tahap G:** laporan ini. (VERIFIED setelah pembacaan ulang)

## 4. Temuan

1. **[GAGAL — STOP] `tests.test_demo_integration_checkpoint4` (12 test: errors=3, exit 1)** dan **`tests.test_demo_output_quality` (11 test: failures=1, errors=6, exit 1)** — semua traceback berakhir di **`core/evidence_manager.py` → `FileNotFoundError: Proyek tidak ditemukan: DEMO/UATP/EVP/GUIDE`**, tanpa satu pun frame `project_manager`.
2. **Analisis penyebab (statis, dari kode test yang dibaca):** kedua modul itu **menambal `project_manager.PROJECTS_DIR` (dan `gen`/`report_manager`) tetapi TIDAK pernah menambal `evidence_manager.PROJECTS_DIR`**; fixture proyek dibuat manual oleh `_make_project(self.root, …)` (hanya di `self.root`); `os.environ["AI_QA_DATA_DIR"] = str(self.root)` di `setUp` **tidak berpengaruh** karena `data_paths` sudah di-import saat module-load. Akibatnya evidence legacy selalu mencari di DataRoot proses (root runner), sedangkan fixture di `self.root`.
3. **Atribusi terhadap perubahan 20E-R2:** jalur yang gagal **disjoint dari diff Opsi A** (diff = 5 baris di dalam fungsi `project_manager`; `evidence_manager.py` tidak diubah pada checkpoint ini — mtime 15:43:19/fix 20G-R2 utuh; file test tidak diubah; `_make_project` hanya menulis `self.root`). **VERIFIED** bahwa kegagalan bukan akibat 5 baris Opsi A. **NOT VERIFIED:** apakah 2 modul itu sudah gagal sebelum checkpoint ini (tidak pernah dijalankan pada R1/R2; komposisi "5 failures/72 errors" R1 = REPORTED) — baseline tidak tersedia tanpa restore yang dilarang.
4. **Konsekuensi aturan 6:** perbaikan yang konsisten untuk temuan 2 menuntut salah satu dari: (a) menambah patch `evidence_manager.PROJECTS_DIR` di 2 file test itu (**perubahan test — dilarang** tanpa instruksi), atau (b) mengubah cara `evidence_manager` membaca legacy root (**perubahan `evidence_manager.py` — aturan 6: STOP & laporkan**). Keduanya di luar otorisasi checkpoint ini → **BLOCKED menunggu keputusan**.
5. **Temuan sampingan (di luar scope, TIDAK diperbaiki):** `list_projects` L85 dan `create_project` L148 hanya `PROJECTS_DIR.mkdir(...)` (root legacy) — pada mode `client_id` eksplisit, root `DataRoot/clients/<id>/projects` tidak dibuat, sehingga `create_project(..., client_id=…)` akan gagal `FileNotFoundError` di `project_dir.mkdir()` (L184, tanpa `parents=True`) bila root klien belum ada. Tidak ada test yang memakai `client_id` pada fungsi project_manager (grep: hanya test 20G memakai `client_id=`, lewat jalur evidence) → latent, tak teruji.
6. **Temuan sampingan:** pola `os.environ["AI_QA_DATA_DIR"] = str(self.root)` di setUp beberapa test lama tidak efektif (evaluasi import-time) — sumber kebingungan diagnisis.

## 5. Status

| Item | Status | Dasar |
|---|---|---|
| Tahap A–D (inspeksi, backup, Opsi A 5 baris, verifikasi statis + probe) | **VERIFIED** | output sesi ini |
| Opsi A: legacy → modul `PROJECTS_DIR`; eksplisit → `get_projects_dir` | **VERIFIED** | probe runtime 6/6 + diff 5 baris |
| Test prioritas 1 (4 modul, 36 test) | **VERIFIED LULUS** | output aktual §10 |
| Test fase-2: 9 dari 11 modul | **VERIFIED LULUS** | output aktual §10 |
| `test_demo_integration_checkpoint4`, `test_demo_output_quality` | **NOT PASSED** (errors=3 / failures=1+errors=6) | output aktual §10 |
| Kegagalan bukan akibat diff 20E-R2 | **VERIFIED** (disjointness statis) | §4 temuan 3 |
| Baseline: status 2 modul itu sebelum checkpoint ini | **NOT VERIFIED** | tidak pernah dijalankan di R1/R2; restore dilarang |
| Client isolation (A tidak baca/tulis ke B) | **VERIFIED lulus** | test 20G 9/9 + probe tanpa fallback silang |
| Isolasi DataRoot runner | **VERIFIED** | kode runner dibaca ulang (env disetel sebelum import child, dihapus di `finally`) |
| Full suite | **NOT VERIFIED** | dilarang checkpoint ini |
| Pekerjaan lanjutan (keputusan atas2 modul gagal, 20H) | **BLOCKED** | menunggu instruksi |

## 6. Dampak MVP

- **Blocker teratasi:** regresi RM-1 (20E) — fungsi `project_manager` kembali menghormati patch/modul `PROJECTS_DIR` di jalur legacy; bukti: `test_project_manager` 12/12, `test_authorization_manager` 15/15, `test_evidence_checkpoint_s` 18/18, `test_test_run_manager` 12/12, `test_screenshot_viewport_metadata` 26/26, dst. **Lulus.**
- **Limitation (baru terlihat):** 2 modul integrasi demo bergantung pada evidence root yang tidak pernah mereka tambal — sinyal regresi untuk alur dokumen/evidence-integration masih merah pada modul tersebut; **belum dapat dipastikan apakah ini merah lama atau baru** (NOT VERIFIED).
- **Improvement:** probe membuktikan isolasi klien dua arah tanpa fallback pada level `project_manager`.

## 7. Keputusan

**CONFIRMED:**

- Opsi A sesuai instruksi diterapkan persis pada 5 fungsi (resolusi saja).
- Tidak mengubah signature `get_project_path` (tanpa pemanggil; dianalisis di R1).
- Tidak mengubah test, `evidence_manager`, `data_paths`, `logger`, `evidence_viewer`.
- STOP dilakukan begitu kriteria "legacy test gagal" terpenuhi; sisa modul/lanjutan tidak dikerjakan.

**PENDING (menunggu instruksi Anda):**

- P-1: Resolusi 2 modul gagal — (a) tambah patch `evidence_manager.PROJECTS_DIR` di setUp test (perubahan test), (b) ubah `evidence_manager` agar legacy root dibaca dinamis dari `project_manager` (perubahan file terlarang tanpa STOP — kini sudah STOP & dilaporkan), atau (c) tandai sebagai merah pra-ada & lanjut.
- P-2: Kapan full suite dijalankan (sekarang dilarang; 2 modul masih merah).
- P-3 (dari R1): format CRLF/final-newline `project_manager.py`/`logger.py` — sengaja TIDAK disentuh di sini.

## 8. Perubahan Kode dan Diff

Satu file diubah: `core/project_manager.py` — **tepat 5 baris identik**:

```diff
@@ list_projects / create_project / get_project / get_project_directory / get_project_path @@
-    projects_dir = get_projects_dir(client_id)
+    projects_dir = PROJECTS_DIR if client_id is None else get_projects_dir(client_id)
```

- Terjadi di L83, L146, L216, L245, L259 (verifikasi akhir menampilkan kelima baris identik).
- Diff vs HEAD: `95 baris berubah (66 insertions, 29 deletions)` = diff 20E lama + 5 baris ini (stat identik dengan sebelum edit karena jumlah baris tidak berubah).
- **Tidak diubah:** signature, `validate_project_id`, validasi client_id (tetap via `get_projects_dir` → `_validate_client_id`), `resolve_project_directory/resolve_project_path`, pesan error, struktur folder, template `project_config.json`, `get_projects_dir` sendiri, dan seluruh file lain.
- Format: LF tanpa BOM, tanpa final-newline — **dipertahankan persis** (state pra-ada; tidak ada formatting massal).

## 9. Backup dan SHA256

| File | Size | SHA256 | Verifikasi |
|---|---:|---|---|
| `core/project_manager.py.pre_20e_r2_20261209_155416.bak` (BARU) | 7922 | `6EEE3E23E1056599082EA12DBC49D017B0D361191AF8F9E5374FEC26EDE8AEC6` | byte-identical dengan file aktif **sebelum** edit (`SequenceEqual=True`, hash sama) |
| `core/project_manager.py.bak` (lama, 25/11) | 6580 | tidak berubah | tidak ditimpa |
| `core/project_manager.py` (aktif sesudah edit) | 7935 | berbeda (5 baris) | §8 |

Backup lama tidak ditimpa/hapus; tidak ada file yang di-reset/di-restore/dihapus.

## 10. Hasil Test Aktual

Runner (dibaca ulang sebelum dipakai): `& .\.venv-scanner\Scripts\python.exe .\tools\run_tests_isolated.py <module>` — menyetel `AI_QA_DATA_DIR` ke temporer sebelum import child dan menghapusnya setelah.

**Prioritas 1:**

| Modul | Hasil | Exit |
|---|---|---|
| `tests.test_project_manager` | **Ran 12 — OK** | 0 |
| `tests.test_evidence_client_isolation_20g` | **Ran 9 — OK** | 0 |
| `tests.test_evidence_manager` | **Ran 10 — OK** | 0 |
| `tests.test_evidence_viewer` | **Ran 5 — OK** | 0 |

**Fase 2 (modul patch `project_manager.PROJECTS_DIR` dari grep R1; nama diverifikasi ada):**

| Modul | Hasil | Exit |
|---|---|---|
| `test_authorization_manager` | Ran 15 — OK | 0 |
| `test_demo_integration_checkpoint4` | Ran 12 — **FAILED (errors=3)** | 1 |
| `test_demo_output_quality` | Ran 11 — **FAILED (failures=1, errors=6)** | 1 |
| `test_document_manager` | Ran 11 — OK (skipped=1) | 0 |
| `test_evidence_checkpoint_s` | Ran 18 — OK | 0 |
| `test_frontend_qa_workflow` | Ran 7 — OK | 0 |
| `test_qa_workflow` | Ran 9 — OK | 0 |
| `test_report_finding_integration` | Ran 3 — OK | 0 |
| `test_sensitive_url_handling` | Ran 4 — OK | 0 |
| `test_test_run_manager` | Ran 12 — OK | 0 |
| `test_screenshot_viewport_metadata` | Ran 26 — OK | 0 |

**Total: 15 modul, 164 test dijalankan — 153 lulus, 1 skipped, 1 failure, 9 errors; 13 modul OK, 2 modul gagal.** Semua lewat isolated runner (tidak ada test langsung). Full suite **tidak dijalankan**. Bukti kegagalan: traceback lengkap pada sesi ini (§4 temuan 1) — semuanya `FileNotFoundError` dari `core/evidence_manager.py`, tanpa frame `project_manager`.

## 11. Git Status dan HEAD

- Branch `master`, HEAD **`c1a6211`** — tidak berubah; **tidak ada commit/push.**
- Modified: **6** (daftar sama seperti awal checkpoint; `core/project_manager.py` bertambah 5 baris).
- Untracked baru akibat checkpoint ini: **1** — `core/project_manager.py.pre_20e_r2_20261209_155416.bak` (+ laporan ini).
- File OC-01 `.opencode/opencode-fallback.jsonc`: **481 byte, mtime 09/12/2026 15:04:28 — utuh.**
- Fix 20G-R2 di `core/evidence_manager.py` (L13) **masih ada & tidak berubah** (mtime 15:43:19).
- File di luar scope: hanya `core/project_manager.py` (15:54:23) yang berubah setelah jam mulai; tidak ada file test/module yang tersentuh.

## 12. Konfirmasi DataRoot Tidak Berubah

- `AI_QA_DATA_DIR` = `C:\tmp\test_ev` — tidak diubah; `Test-Path` = False (tidak ada) sehingga mustahil tertulis.
- Test memakai DataRoot temporer milik runner (`ai_qa_test_*`, dibuat sebelum import child, dihapus di `finally`); probe Tahap D hanya menulis ke `%TEMP%\oc20e_r2\…` dan temporer proses.
- Tidak ada environment variable yang diubah secara permanen. **VERIFIED.**

## 13. Batasan dan Pekerjaan Tersisa

**Batasan:**

1. Checkpoint berakhir **PARTIAL/STOP**: 2 modul test legacy gagal; penyebabnya teridentifikasi statis, tetapi **perbaikannya tidak boleh dikerjakan tanpa instruksi** (menyangkut test atau `evidence_manager.py` — keduanya terlarang pada checkpoint ini).
2. Baseline kegagalan 2 modul (sebelum/sesudah perubahan ini) **NOT VERIFIED** — tidak pernah dieksekusi di R1/R2; membuktikannya menuntut restore/salinan bayang yang tidak diizinkan.
3. Full suite **tidak dijalankan**; komposisi merah historis (686/5F/72E) tetap REPORTED.
4. Mode `client_id` pada fungsi project_manager **belum pernah dijalankan test** (grep: tanpa pemakai); probe hanya membuktikan resolusi path, bukan `create_project` mode klien (lihat temuan 5).

**Pekerjaan tersisa (menunggu instruksi):** P-1 (resolusi 2 modul), P-2 (full suite), P-3 (format), temuan 5 (mkdir root klien), lalu 20H.

**Verifikasi laporan:** file ini dibaca ulang setelah penulisan; ukuran, 13 seksi wajib, dan pemisahan status (VERIFIED / REPORTED / NOT VERIFIED / NOT PASSED / BLOCKED) diperiksa; lokasi & ringkasan ditampilkan di akhir sesi.
