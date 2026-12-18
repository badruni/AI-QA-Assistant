# AI QA Assistant — Checkpoint V1-C4.3 Rollback Inspection & Test Design

| Field | Value |
|---|---|
| Date | 2026-12-16 (Asia/Jakarta) |
| Phase / task | V1-C4.3 Rollback Inspection & Test Design |
| Mode | READ-ONLY INSPECTION & TEST DESIGN — tidak ada implementasi source, tidak menjalankan restore/rollback |
| Status | **PASS** — inspeksi dan rancangan didukung bukti source/test |
| Protocol | OpenCode Working Protocol v1.1 |
| Repository | `C:\Users\rbz-01-pc\Projects\AI-QA-Assistant` |
| Branch / HEAD | `master` / `f2e4d11299ff3f06ece3efc547153def8253db44` (sama dengan `origin/master`) |
| Dokumen yang diinspeksi | `core/app_backup.py`, `tests/test_app_backup.py`, `core/document_manager.py`, `tests/test_document_manager.py`, `tests/test_backup_restore.py`, `core/data_paths.py`, `docs/V1_RELEASE_ACCEPTANCE_CRITERIA.md`, `docs/AI_QA_ASSISTANT_PROJECT_CONTROL_BASELINE.md` |
| File output | `docs/AI_QA_ASSISTANT_CHECKPOINT_V1_C4_3_ROLLBACK_INSPECTION_DESIGN_20261216.md` (baru) |
| Files changed | **0** (read-only; laporan baru saja) |
| Files deliberately not changed | Source code, test, konfigurasi, dokumen resmi, DataRoot, OFFICE-10, D-2 |

---

## 1. Git dan Safety Preflight

| Pemeriksaan | Nilai | Label |
|---|---|---|
| Branch aktif | `master` | VERIFIED |
| HEAD | `f2e4d11299ff3f06ece3efc547153def8253db44` | VERIFIED |
| origin/master | `f2e4d11299ff3f06ece3efc547153def8253db44` | VERIFIED |
| Ahead / behind | 0 / 0 | VERIFIED |
| Staged changes | 0 | VERIFIED |
| `core/document_viewer.py` hash | `71230DE7A9F76F26EAC55812744BB488C8773A22AF6A37B5170AC8D72780FAF2` | TIDAK BERUBAH |
| `tests/test_b2_5_document_viewer_path_safety.py` hash | `71976B010027E862A368BEC13E543AF611FE4D5D3AFE7BF757C7F64168D42E65` | TIDAK BERUBAH |
| Source code diubah | Tidak (read-only inspeksi) | VERIFIED |
| Test file diubah | Tidak | VERIFIED |
| Konfigurasi / dokumen resmi diubah | Tidak | VERIFIED |
| DataRoot produksi disentuh | Tidak | VERIFIED |
| Restore / rollback data pengguna dijalankan | Tidak | VERIFIED |
| Downgrade aplikasi dijalankan | Tidak | VERIFIED |
| Full regression dijalankan | Tidak | VERIFIED |
| Git commit / push | Tidak dilakukan | VERIFIED |

---

## 2. Arsitektur Backup / Restore Saat Ini

### 2.1 Pemisahan Aplikasi vs DataRoot

`core/app_backup.py` (baris 1-21) secara eksplisit memisahkan dua domain:

| Domain | Lokasi | Diacu oleh app_backup? |
|---|---|---|
| Aplikasi (kode) | `APP_ROOT` = parent of `core/` (repository) | **YA** — dibackup dan dirollback |
| Data (pengguna) | `DATA_ROOT` = `AI_QA_DATA_DIR` (eksternal, di luar repo) | **TIDAK** — disentuh secara tegas |

`core/data_paths.py` (baris 73-99): `get_data_root()` gagal closed jika `AI_QA_DATA_DIR` tidak diset, dan menolak DataRoot di dalam direktori repository.

### 2.2 Mekanisme Pembuatan Backup (`create_backup`)

| Aspek | Implementasi | Bukti |
|---|---|---|
| File yang di-backup | `agent.py`, `requirements.txt`, direktori `core/`, `modules/`, `config/`, file `*.ps1` | `app_backup.py:38-40`, `_collect_app_files()` baris 111-137 |
| File yang dikecualikan | `.venv`, `__pycache__`, `.git`, `backups/`, `logs/`, suffix `.pyc/.tmp/.bak` | `app_backup.py:43-50`, `_is_excluded()` baris 95-108 |
| Symlink | Dikecualikan (tidak di-backup) | `app_backup.py:119` |
| Format backup | Folder timestamped `app-YYYYMMDDTHHMMSSffff` di luar repositori | `app_backup.py:175-176` |
| Manifest | `manifest.json` dengan `backup_id`, `timestamp`, `app_root`, `git_revision`, `file_count`, `files` (sha256 + size per file) | `app_backup.py:193-200` |
| Hash per file | SHA-256 streaming (chunk 64 KB) | `app_backup.py:69-75`, `_sha256_file()` |
| Git revision | `git rev-parse HEAD` atau `None` jika tidak tersedia | `app_backup.py:78-92`, `_get_git_revision()` |
| Safety backup_root | Tidak boleh di dalam DataRoot; boleh di dalam `APP_ROOT/backups/` (dikecualikan dari daftar) | `app_backup.py:163-173` |
| Duplikasi folder | Setiap panggil menghasilkan `backup_id` unik (presisi mikrodetik) | `app_backup.py:177-178` |

### 2.3 Verifikasi Backup (`verify_backup`)

| Aspek | Implementasi | Bukti |
|---|---|---|
| Manifest ada | Cek `manifest.json` adalah file | `app_backup.py:220-227` |
| Manifest valid JSON | Parse JSON, gagal jika rusak | `app_backup.py:229-239` |
| Struktur manifest | Harus berupa dict dengan key `"files"` | `app_backup.py:241-248` |
| File ada | Setiap file dalam manifest harus ada di backup folder | `app_backup.py:256-258` |
| Bukan symlink | File yang merupakan symlink ditolak | `app_backup.py:259-261` |
| SHA-256 cocok | Hash aktual dibandingkan `entry["sha256"]` | `app_backup.py:262-267` |
| Hasil | `valid`, `errors`, `file_count`, `verified_files`, `manifest` | `app_backup.py:269-275` |

### 2.4 Mekanisme Rollback (`rollback`)

| Tahap | Implementasi | Bukti |
|---|---|---|
| 1. Verifikasi backup | `verify_backup()` harus lolos sebelum apa pun diubah | `app_backup.py:313-323` |
| 2. Target bukan DataRoot | Cek via `get_data_root()` | `app_backup.py:329-347` |
| 3. Tidak ada path traversal | Setiap `rel` dalam manifest harus resolve di dalam `backup_dir` | `app_backup.py:350-362` |
| 4. Pre-rollback backup | Saat ini dicadangkan ke `.pre-rollback-{backup_id}` di dalam `target_root` | `app_backup.py:365-389` |
| 5. Restore dengan verifikasi | Setiap file dicopy, lalu SHA-256 diverifikasi setelah restore | `app_backup.py:394-422` |
| File di luar daftar backup | Tidak disentuh atau dihapus | `app_backup.py:394`, catatan desain baris 294 |
| Dry-run | Hanya melaporkan, tidak memodifikasi | `app_backup.py:281, 409-411` |
| Hasil | `ok`, `errors`, `restored_files`, `dry_run`, `pre_backup_dir`, `manifest_backup_id`, `stage` | `app_backup.py:424-432` |

### 2.5 Rollback Versi Dokumen (`core/document_manager.py`)

| Aspek | Implementasi | Bukti |
|---|---|---|
| Model versi | Append-only, setiap versi dalam file sendiri (`v0001.json`, `v0002.json`, …) | `create_version()` baris 386-388 |
| Immutable | Versi lama tidak pernah ditimpa | `test_document_manager.py:136-139` |
| "Rollback" dokumen | Buat versi baru dengan konten versi lama (current_version berubah) | `test_document_manager.py:157-166` |
| Tidak ada fungsi revert | Tidak ada `rollback_document()` atau `restore_version()` | Tidak ditemukan di `document_manager.py` |
| Idempotensi | `idempotency_key` mencegah duplikasi versi | `create_version()` baris 363-366 |
| Locking concurrency | `_manifest_locks` untuk read-modify-write | `document_manager.py:30-47, 370-378` |

---

## 3. Matriks Kemampuan dan Bukti

| Kemampuan V1-C4.3 | Status | Bukti (source / test) | Catatan |
|---|---|---|---|
| Document version rollback | VERIFIED (terbatas) | `test_document_manager.py::test_rollback_creates_new_version_with_previous_content` (11) | Hanya "buat versi baru dengan konten lama", bukan revert ke versi sebelumnya sebagai current |
| Application backup | VERIFIED | `core/app_backup.py::create_backup()`, `tests/test_app_backup.py` (9 tes create_backup) | Backup kode aplikasi, bukan DataRoot |
| Application backup verify | VERIFIED | `core/app_backup.py::verify_backup()`, `tests/test_app_backup.py` (4 tes verify) | Cek manifest, SHA-256, file hilang, symlink |
| Application rollback | VERIFIED (terbatas) | `core/app_backup.py::rollback()`, `tests/test_app_backup.py` (8 tes rollback) | Rollback kode aplikasi ke folder target sintetis, bukan produksi |
| Application dry-run rollback | VERIFIED | `tests/test_app_backup.py::test_rollback_dry_run_does_not_modify` | Tidak memodifikasi file |
| Pre-rollback backup | VERIFIED | `tests/test_app_backup.py::test_rollback_creates_pre_backup` | Cadangan state sebelum restore |
| Reject corrupt backup | VERIFIED | `tests/test_app_backup.py::test_rollback_rejects_corrupt_backup` | Target tidak disentuh |
| Reject path traversal | VERIFIED | `tests/test_app_backup.py::test_rollback_rejects_path_traversal_in_backup` | Stage `path_safety_check` |
| Reject DataRoot target | VERIFIED | `tests/test_app_backup.py::test_rollback_rejects_dataroot_target` | Stage `safety_check` |
| Reject missing backup file | VERIFIED | `tests/test_app_backup.py::test_rollback_missing_backup_file` | Stage `verify_backup` |
| List backups | VERIFIED | `core/app_backup.py::list_backups()`, `tests/test_app_backup.py` (2 tes) | Lewati backup invalid |
| **Runtime rollback (produksi)** | **NOT VERIFIED** | Tidak ada tes | Tidak ada simulasi rollback aplikasi yang rusak di produksi |
| **Application downgrade** | **NOT VERIFIED** | Tidak ada mekanisme | Tidak ada cara menginstal versi lama |
| **DataRoot restoration** | **NOT VERIFIED** | Tidak ada mekanisme | `app_backup.py` secara tegas tidak menyentuh DataRoot |
| **DataRoot backup** | **NOT VERIFIED** | Tidak ada mekanisme | Tidak ada fungsi backup DataRoot |

**Total tes terkait rollback/backup:** 23 tes di `tests/test_app_backup.py`, 1 tes di `tests/test_document_manager.py` (rollback versi), 2 tes di `tests/test_backup_restore.py` (sintetis, tidak melalui `app_backup`).

---

## 4. Risiko Kehilangan atau Kerusakan Data

| Risiko | Tingkat | Analisis | Bukti |
|---|---|---|---|
| DataRoot tidak memiliki backup | TINGGI | Tidak ada fungsi backup DataRoot sama sekali. Jika data pengguna (project, evidence, report, log) rusak atau hilang, tidak ada cara memulihkannya melalui aplikasi. | `app_backup.py:6` ("User data lives in DataRoot and is never touched"), tidak ada fungsi backup DataRoot |
| Tidak ada application downgrade | SEDANG | Tidak ada mekanisme untuk menginstal versi aplikasi yang lebih lama. `git_revision` hanya dicatat di manifest, tidak pernah digunakan untuk checkout versi lama. | Tidak ada fungsi downgrade di `app_backup.py` atau mana pun |
| Pre-rollback folder tersisa di target_root | RENDAH | `.pre-rollback-{id}` dibuat di dalam `target_root` dan tidak dibersihkan otomatis. Folder ini tidak cocok pola include (`INCLUDE_NAMES`, `INCLUDE_DIRS`, `INCLUDE_EXTENSIONS`), jadi tidak akan di-backup lagi, tetapi tetap menempati ruang. | `app_backup.py:367-369` |
| Rollback menimpa file aplikasi | RENDAH | Hanya file dalam daftar backup manifest yang ditimpa. File di luar daftar tidak disentuh. | `app_backup.py:294, 394` |
| Checksum mismatch setelah restore | RENDAH | Diverifikasi setelah restore; jika tidak cocok, dicatat sebagai error tetapi file tetap telah ditimpa. | `app_backup.py:417-422` |
| Rollback ke target DataRoot ditolak | — | Ditangani oleh safety check. | `app_backup.py:329-347` |
| Path traversal dalam backup ditolak | — | Ditangani oleh safety check. | `app_backup.py:350-362` |

---

## 5. Gap Pengujian

| Gap | Detail | Dampak pada V1-C4.3 |
|---|---|---|
| Tidak ada tes rollback pada APP_ROOT nyata | Semua tes `app_backup` menggunakan `synthetic_app` di temporary directory, bukan repositori asli | Tidak bukti rollback bekerja pada aplikasi sebenarnya |
| Tidak ada tes runtime rollback | Tidak ada simulasi "aplikasi rusak, lalu rollback, lalu aplikasi berfungsi lagi" | Runtime rollback NOT VERIFIED |
| Tidak ada tes downgrade aplikasi | Tidak ada mekanisme atau tes untuk menginstal versi aplikasi lama | Downgrade NOT VERIFIED |
| Tidak ada tes backup DataRoot | Tidak ada fungsi backup DataRoot, tidak ada tes | DataRoot backup NOT VERIFIED |
| Tidak ada tes restore DataRoot | Tidak ada fungsi restore DataRoot, tidak ada tes | DataRoot restoration NOT VERIFIED |
| Tidak ada tes pre-backup cleanup | Folder `.pre-rollback-{id}` tidak dibersihkan setelah tes | Potensi sisa file di target_root |
| Tidak ada tes "restore tidak membahayakan file non-backup" | Kode memiliki safety, tetapi tidak ada tes yang secara sengaja menambahkan file di luar daftar backup lalu memverifikasi file tersebut tidak tersentuh setelah rollback | Risiko tidak terbukti |
| Tidak ada tes integritas backup + DataRoot bersama | Tidak ada tes yang memverifikasi backup aplikasi dan data pengguna konsisten satu sama lain | Konsistensi tidak terbukti |
| `test_backup_restore.py` tidak melalui `app_backup` | Menggunakan `shutil.copytree` langsung, bukan `core.app_backup` | Tidak validasi mekanisme resmi |

---

## 6. Rancangan Pengujian Rollback pada Temporary Directory

Rancangan berikut adalah **desain hanya**, tidak diimplementasikan dan tidak dijalankan dalam checkpoint ini. Semua pengujian akan menggunakan temporary directory di luar repository dan DataRoot produksi.

### 6.1 Lingkungan Uji

| Komponen | Nilai |
|---|---|
| Temp root | `tempfile.TemporaryDirectory()` (dilakukan per test case) |
| Sinthetic app root | Replika tata letak `APP_ROOT` (`agent.py`, `requirements.txt`, `core/`, `modules/`, `config/`, `*.ps1`) |
| Backup root | Temporary directory terpisah dari app root |
| Target app root | Replika terpisah yang akan dirollback |
| AI_QA_DATA_DIR | Diatur ke temporary directory (bukan DataRoot produksi) |
| Cleanup | `tempfile.TemporaryDirectory.cleanup()` via `addCleanup()` |

### 6.2 Skenario Pengujian yang Direkomendasikan

| # | Skenario | Metode | Kriteria Keberhasilan |
|---|---|---|---|
| 1 | Rollback aplikasi ke versi sebelumnya | Buat backup → modifikasi target → rollback → verifikasi file kembali seperti backup | `result["ok"] == True`, SHA-256 file target cocok manifest |
| 2 | Rollback tidak menyentuh file di luar daftar backup | Tambahkan file di luar daftar di target → rollback → verifikasi file utuh | File non-backup tidak dimodifikasi atau dihapus |
| 3 | Rollback gagal pada backup rusak | Korus manifest → rollback → verifikasi target tidak berubah | `result["ok"] == False`, `stage == "verify_backup"`, target tidak berubah |
| 4 | Rollback gagal pada path traversal | Manifest berisi `../../escape.txt` → rollback → ditolak | `result["ok"] == False`, `stage == "path_safety_check"` |
| 5 | Rollback gagal jika target adalah DataRoot | `target_root` = DataRoot (via mock `get_data_root`) → rollback → ditolak | `result["ok"] == False`, error menyebut "DataRoot" |
| 6 | Dry-run tidak memodifikasi | `rollback(dry_run=True)` → verifikasi file target tidak berubah | Hash file target sebelum dan sesudah sama |
| 7 | Pre-rollback dibuat | Rollback → verifikasi `.pre-rollback-{id}` ada dan berisi state sebelum restore | `pre_backup_dir` tidak None, folder ada, berisi file yang dimodifikasi |
| 8 | Verifikasi checksum setelah restore | Rollback → verifikasi setiap file restored SHA-256 cocok manifest | Semua file restored lolos verifikasi checksum |
| 9 | List backups melewati invalid | Tambah folder invalid di backup root → `list_backups()` → hanya valid yang muncul | Invalid folder tidak dalam hasil |
| 10 | Backup tidak boleh ke DataRoot | `backup_root` = DataRoot → `create_backup()` → `AppBackupSafetyError` | Exception dilemparkan |

### 6.3 Skenario yang Belum Dapat Diuji (Perlu Implementasi Baru)

| # | Skenario | Alasan Belum Dapat Diuji |
|---|---|---|
| 11 | Runtime rollback produksi | Tidak ada mekanisme rollback aplikasi yang sedang berjalan |
| 12 | Application downgrade | Tidak ada mekanisme untuk menginstal versi aplikasi lama |
| 13 | DataRoot backup | Tidak ada fungsi backup DataRoot |
| 14 | DataRoot restoration | Tidak ada fungsi restore DataRoot |
| 15 | Backup aplikasi + DataRoot konsisten | Tidak ada mekanisme yang mencakup keduanya |

### 6.4 Kriteria Keberhasilan

| Aspek | Kriteria |
|---|---|
| Backup dibuat | `manifest.json` ada, `file_count > 0`, semua file dalam manifest memiliki SHA-256 yang cocok |
| Backup verifikasi | `verify_backup()` mengembalikan `valid == True`, `errors == []` |
| Rollback berhasil | `rollback()` mengembalikan `ok == True`, `stage == "complete"`, `restored_files` tidak kosong |
| Integritas restore | Setiap file restored SHA-256 cocok `manifest["files"][rel]["sha256"]` |
| Tidak ada file non-backup yang tersentuh | File di luar daftar manifest tidak dimodifikasi atau dihapus |
| Target bukan DataRoot | Rollback ke DataRoot ditolak dengan error yang jelas |
| Tidak ada path traversal | File dengan path keluar dari `backup_dir` ditolak |
| Pre-rollback ada | `.pre-rollback-{id}` dibuat sebelum restore, berisi state sebelum rollback |
| Dry-run aman | `rollback(dry_run=True)` tidak memodifikasi file apa pun |

### 6.5 Cleanup yang Aman

| Aspek | Implementasi yang Direkomendasikan |
|---|---|
| Temp directory | `tempfile.TemporaryDirectory()` dengan `addCleanup(self.temp.cleanup)` |
| Pre-rollback folder | Dihapus setelah verifikasi (opsional, karena berada di dalam target_app yang juga bersifat temporary) |
| Backup folder | Dihapus bersama temp root saat cleanup |
| Tidak ada akses DataRoot produksi | Semua tes menggunakan `AI_QA_DATA_DIR` ke temporary directory |
| Tidak ada file yang ditinggal | Semua resource dalam `tempfile.TemporaryDirectory` dibersihkan otomatis |

---

## 7. Evaluasi terhadap V1-C4.3

Berdasarkan `docs/V1_RELEASE_ACCEPTANCE_CRITERIA.md` Section 3.4, Section 5, dan Section 6:

| Aspek V1-C4.3 | Status Saat Ini | Bukti | Gap |
|---|---|---|---|
| Document version rollback | VERIFIED (terbatas) | `test_document_manager.py` — versi baru dengan konten lama | Tidak ada fungsi revert ke versi sebelumnya |
| Application backup / rollback | VERIFIED | `core/app_backup.py` + `tests/test_app_backup.py` (23 tes) | Hanya kode aplikasi, bukan DataRoot |
| Runtime rollback | **NOT VERIFIED** | Tidak ada tes | Tidak ada simulasi rollback produksi |
| Application downgrade | **NOT VERIFIED** | Tidak ada mekanisme | Tidak ada cara menginstal versi lama |
| DataRoot restoration | **NOT VERIFIED** | Tidak ada mekanisme | `app_backup.py` tidak menyentuh DataRoot |

**Kesimpulan V1-C4.3: NOT VERIFIED.** Karena runtime rollback, application downgrade, dan DataRoot restoration belum teruji. Hanya document version rollback (terbatas) dan application backup/rollback (kode saja) yang terverifikasi.

---

## 8. Rekomendasi Implementasi atau Pengujian Berikutnya

### Prioritas Tinggi (untuk menutup V1-C4.3)

| # | Rekomendasi | Alasan | Dependensi |
|---|---|---|---|
| 1 | **Implementasi fungsi backup DataRoot** | DataRoot tidak memiliki backup sama sekali — risiko kehilangan data pengguna tertinggi | `core/data_paths.py`, `AI_QA_DATA_DIR` |
| 2 | **Implementasi fungsi restore DataRoot** | Sebagai pasangan backup, untuk memulihkan data pengguna | Fungsi backup DataRoot (rekomendasi 1) |
| 3 | **Implementasi application downgrade** | Memungkinkan kembali ke versi aplikasi sebelumnya | `git_revision` di manifest, mekanisme checkout/patch |
| 4 | **Tes rollback pada APP_ROOT nyata** | Semua tes saat ini menggunakan synthetic app root | Repositori asli (read-only, tidak diubah) |

### Prioritas Menengah

| # | Rekomendasi | Alasan |
|---|---|---|
| 5 | Tes "restore tidak membahayakan file non-backup" | Validasi safety secara eksplisit |
| 6 | Tes pre-backup cleanup | Memastikan tidak ada sisa folder |
| 7 | Tes integritas backup aplikasi + DataRoot | Konsistensi kedua domain |

### Tidak Perlu Dilakukan (sudah cakup)

- Unit test `create_backup`, `verify_backup`, `rollback` (sudah ada di `test_app_backup.py`)
- Unit test document version rollback (sudah ada di `test_document_manager.py`)
- Safety check path traversal, DataRoot target, corrupt backup (sudah ada)

---

## 9. Ringkasan

Inspeksi read-only terhadap `core/app_backup.py`, `tests/test_app_backup.py`, `core/document_manager.py`, dan `tests/test_document_manager.py` menunjukkan bahwa:

1. **Application backup/rollback** sudah terimplementasi dengan baik (manifest, SHA-256, verifikasi, pre-rollback, dry-run, safety checks) dan teruji dengan 23 tes di `test_app_backup.py`, tetapi semua menggunakan synthetic app root, bukan repositori asli.

2. **Document version rollback** tersedia dalam bentuk "buat versi baru dengan konten lama" (append-only immutable), tidak ada fungsi revert ke versi sebelumnya.

3. **Runtime rollback, application downgrade, dan DataRoot restoration** tidak memiliki mekanisme maupun tes. Ini adalah alasan utama V1-C4.3 berstatus NOT VERIFIED.

4. **DataRoot tidak memiliki backup sama sekali** — ini merupakan risiko kehilangan data pengguna yang paling tinggi.

Rancangan pengujian di Section 6 menggunakan temporary directory secara eksklusif, tidak menyentuh DataRoot produksi, dan tidak memodifikasi source code. Tidak ada implementasi yang dilakukan dalam checkpoint ini.

**Status checkpoint: PASS.** Inspeksi dan rancangan didukung bukti source/test yang tersedia.