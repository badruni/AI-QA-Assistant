# AI QA Assistant — Checkpoint V1-C4.3 Restore Safety Design Review

| Field | Value |
|---|---|
| Date | 2026-12-16 (Asia/Jakarta) |
| Phase / task | V1-C4.3 Restore Safety Design Review |
| Mode | READ-ONLY DESIGN REVIEW — tidak ada implementasi source, tidak menjalankan backup/restore/rollback/downgrade |
| Status | **PASS** — review dan desain keamanan restore didukung bukti source/test |
| Protocol | OpenCode Working Protocol v1.1 |
| Repository | `C:\Users\rbz-01-pc\Projects\AI-QA-Assistant` |
| Branch / HEAD | `master` / `f2e4d11299ff3f06ece3efc547153def8253db44` (sama dengan `origin/master`) |
| Dokumen yang direview | `docs/V1_RELEASE_ACCEPTANCE_CRITERIA.md`, `docs/AI_QA_ASSISTANT_CHECKPOINT_V1_C4_3_REMEDIATION_DESIGN_20261216.md`, `core/app_backup.py`, `core/data_paths.py`, `tests/test_app_backup.py` |
| File output | `docs/AI_QA_ASSISTANT_CHECKPOINT_V1_C4_3_RESTORE_SAFETY_DESIGN_REVIEW_20261216.md` (baru) |
| Files changed | **0** (read-only review; laporan baru saja) |
| Files deliberately not changed | Source code, test, konfigurasi, dokumen resmi, DataRoot, OFFICE-10, D-2 |

---

## 1. Executive Summary

Laporan ini merupakan review lanjutan terhadap `docs/AI_QA_ASSISTANT_CHECKPOINT_V1_C4_3_REMEDIATION_DESIGN_20261216.md`. Fokus utama:

1. **Menentukan batas acceptance criteria resmi V1-C4.3** — memisahkan persyaratan yang tertulis secara eksplisit dari interpretasi teknis dan rekomendasi keselamatan.
2. **Menyempurnakan desain keamanan DataRoot backup/restore** — mengevaluasi 15 skenario kegagalan restore dan menentukan strategi yang aman.
3. **Memastikan strategi restore tidak berisiko merusak data pengguna** — membandingkan direct overwrite, staging directory, dan per-file atomic replacement dengan recovery journal.
4. **Menyiapkan desain implementasi yang dapat diuji secara terisolasi** — semua pengujian menggunakan temporary directory, tidak menyentuh DataRoot produksi.

Kesimpulan utama: V1-C4.3 acceptance criteria secara eksplisit hanya mensyaratkan "Rollback dapat dilakukan jika diperlukan" dengan metode "Verifikasi bahwa backup dapat dipulihkan". DataRoot backup/restore adalah **rekomendasi keselamatan**, bukan persyaratan acceptance criteria yang tertulis secara eksplisit. Pemilik proyek harus menyetujui apakah DataRoot backup/restore menjadi release gate V1.

Tidak ada source code yang diubah. Tidak ada implementasi yang dilakukan.

---

## 2. Acceptance Criteria Adjudication

### 2.1 Tabel Adjudikasi V1-C4.3

| Kriteria Resmi | Referensi Section | Persyaratan Eksplisit (A) | Interpretasi Teknis (B) | Rekomendasi Keselamatan (C) | Bukti Tersedia | Gap | Keputusan yang Perlu Persetujuan |
|---|---|---|---|---|---|---|---|
| V1-C4.3 Rollback dapat dilakukan jika diperlukan | 3.4 | Verifikasi bahwa backup dapat dipulihkan; dokumentasikan prosedur rollback | "Runtime rollback" dan "DataRoot restoration" diartikan sebagai bagian dari "rollback dapat dilakukan" | DataRoot backup/restore sebagai safety requirement | Document version rollback: `test_document_manager.py`; Application backup/rollback: `core/app_backup.py` + `tests/test_app_backup.py` (26 test PASS) | Runtime rollback NOT VERIFIED; DataRoot restoration NOT VERIFIED | Apakah DataRoot backup/restore wajib V1 atau POST-V1? |
| Section 5 Backup dan rollback | 5 | Backup harus dibuat sebelum perubahan; rollback harus dapat dilakukan jika diperlukan | "Belum ada uji rollback runtime" diartikan sebagai gap V1 | Runtime rollback test sebagai safety requirement | NOT VERIFIED (belum ada uji rollback runtime) | Tidak ada uji rollback runtime | Apakah runtime rollback test cukup untuk memenuhi Section 5? |
| Section 6 Downgrade and rollback | 6 | Prosedur rollback dapat dilakukan jika diperlukan | "Belum ada uji rollback runtime" diartikan sebagai gap V1 | Application downgrade sebagai safety requirement | NOT VERIFIED (belum ada uji rollback runtime) | Tidak ada uji rollback runtime | Apakah application downgrade wajib V1 atau POST-V1? |

### 2.2 Pemisahan Eksplisit vs Interpretasi

**Persyaratan yang tertulis secara eksplisit (A):**
- V1-C4.3: "Rollback dapat dilakukan jika diperlukan" dengan metode "Verifikasi bahwa backup dapat dipulihkan, dokumentasikan prosedur rollback" dan bukti "Dokumen prosedur rollback, bukti pemulihan".
- Section 5: "Backup dan rollback: Backup harus dibuat sebelum perubahan; rollback harus dapat dilakukan jika diperlukan".
- Section 6: "Downgrade and rollback: Prosedur rollback dapat dilakukan jika diperlukan".

**Interpretasi teknis (B) — bukan persyaratan eksplisit:**
- "Runtime rollback" —Section 5 dan Section 6 menyebutkan "belum ada uji rollback runtime", tetapi tidak secara eksplisit mendefinisikan apa yang merupakan "runtime rollback".
- "DataRoot restoration" — tidak disebutkan secara eksplisit dalam V1-C4.3, Section 5, atau Section 6.
- "Application downgrade" — Section 6 menyebutkan "Downgrade and rollback" tetapi tidak secara ekslikit mendefinisikan apa yang dimaksud dengan "downgrade".

**Rekomendasi keselamatan (C) — bukan release gate:**
- DataRoot backup/restore sebagai safety requirement — direkomendasikan karena DataRoot adalah lokasi semua data pengguna, tetapi **tidak tercantum secara eksplisit** sebagai acceptance criterion V1-C4.3.
- Application downgrade — direkomendasikan untuk perlindungan kode aplikasi, tetapi application backup/rollback yang sudah ada dapat dianggap mencakup kebutuhan ini.

### 2.3 Keputusan Adjudikasi

| Aspek | Keputusan | Alasan |
|---|---|---|
| V1-C4.3 explicit requirement | **TERPENUHI (parsial)** | Application backup/rollback sudah terimplementasi dan teruji (26 test PASS). Document version rollback sudah teruji. |
| DataRoot backup/restore | **REKOMENDASI KESELAMATAN, BUKTI PERSYARATAN EKSPLISIT** | Tidak disebutkan secara eksplisit dalam V1-C4.3, Section 5, atau Section 6. Pemilik proyek harus menyetujui apakah ini wajib V1. |
| Runtime rollback | **GAP TERDOKUMENTASI** | Section 5 dan Section 6 menyebutkan "belum ada uji rollback runtime" sebagai status NOT VERIFIED. |
| Application downgrade | **REKOMENDASI KESELAMATAN** | Section 6 menyebutkan "Downgrade and rollback" tetapi tidak secara eksplisit mendefinisikan downgrade. |

**Kesimpulan adjudikasi:** DataRoot backup/restore **tidak boleh** disimpulkan sebagai wajib V1 hanya karena dianggap solusi terbaik secara teknis. Ini adalah rekomendasi keselamatan yang membutuhkan persetujuan pemilik proyek sebelum ditetapkan sebagai release gate V1.

---

## 3. DataRoot Structure and Safety Findings

### 3.1 Struktur DataRoot yang Ada

Berdasarkan `core/data_paths.py`:

| Komponen | Path | Keterangan |
|---|---|---|
| `APP_ROOT` | `Path(__file__).resolve().parent.parent` | Repository root (di tempat `core/` berada) |
| `DATA_ROOT` | `AI_QA_DATA_DIR` environment variable | Harus diatur, harus absolute, tidak boleh di dalam APP_ROOT |
| `PROJECTS_DIR` | `DATA_ROOT / "projects"` (legacy) atau `DATA_ROOT / "clients" / <client_id> / "projects"` (multi-client) | Lokasi project pengguna |
| `SYSTEM_LOG_DIR` | `DATA_ROOT / "logs"` | Log sistem |
| Evidence | `<projects_dir>/<project_id>/evidence/screenshots/`, `<projects_dir>/<project_id>/evidence/attachments/` | File evidence dengan SHA-256 index |
| Dokumen | `<projects_dir>/<project_id>/documentation/<document_id>/` | File versi dokumen dengan manifest |
| Reports | `<projects_dir>/<project_id>/reports/` | File laporan inspeksi |

### 3.2 Temuan Keamanan

| Aspek | Temuan | Implikasi untuk Backup/Restore |
|---|---|---|
| `get_data_root()` | Gagal closed jika `AI_QA_DATA_DIR` tidak diset; menolak DataRoot di dalam APP_ROOT | Backup/restore harus memastikan `AI_QA_DATA_DIR` dikonfigurasi dan valid sebelum operasi |
| Isolasi client | `client_id=None` (legacy) atau `clients/<client_id>/projects` (multi-client) | Backup harus mencakup semua client_id; restore tidak boleh mencampur data antar klien |
| Path safety | `validate_project_id()` menolak traversal (`..`), absolute, drive, UNC, symlink | Restore harus menggunakan validasi path yang sama untuk mencegah path traversal |
| Evidence integrity | SHA-256 per evidence, `verify_evidence()` membuka ulang berkas dan menghitung ulang hash | Restore harus memverifikasi SHA-256 setelah pemulihan file evidence |
| Dokumen immutable | Setiap versi dalam file sendiri (`v0001.json`, `v0002.json`, …); tidak ada versi yang ditimpa | Restore dokumen harus menghormati model append-only; tidak boleh menimpa versi yang sudah ada |
| File yang sedang digunakan | Tidak ada mekanisme locking file dalam `document_manager.py` atau `app_backup.py` | File yang sedang digunakan oleh proses lain mungkin tidak dapat dibackup atau di-restor dengan aman |

### 3.3 Aturan Aman untuk Backup DataRoot

| Aturan | Implementasi yang Direkomendasikan | Alasan |
|---|---|---|
| Sumber DataRoot | `get_data_root()` dari `core/data_paths.py` | Konsisten dengan aplikasi; gagal closed jika tidak dikonfigurasi |
| Backup root | Tidak boleh di dalam APP_ROOT; tidak boleh di dalam DATA_ROOT itu sendiri | Mencegah campur aduk kode dan data; mencegah backup rekursif |
| File yang di-backup | Seluruh isi DATA_ROOT (projects, evidence, reports, logs, documents) | Semua data pengguna perlu dilindungi |
| File yang dikecualikan | `.venv`, `__pycache__`, `.git`, file temporer (`.pyc`, `.tmp`, `.bak`) | Konsisten dengan `app_backup.py`; tidak mencadangkan cache dan environment |
| Symlink | Ditolak (tidak di-backup) | Mencegah backup mengikuti symlink ke luar DataRoot |
| Path traversal | Ditolak menggunakan `relative_to()` untuk validasi containment | Mencegah restore ke luar target directory |
| Manifest | `manifest.json` dengan SHA-256 per file, timestamp, data_root path, file_count | Konsisten dengan `app_backup.py`; memungkinkan verifikasi integritas |
| File besar | SHA-256 streaming (chunk 64 KB) | Konsisten dengan `app_backup.py`; tidak memuat seluruh file ke memori |
| Atomicity manifest | Tulis manifest via temporary file + `os.replace` | Mencegah manifest parsial jika proses terhenti |
| Backup ID | Unik per panggilan (timestamp + mikrodetik) | Mencegah kolisi folder backup |
| Isolasi client | Backup mencakup semua `client_id`; tidak ada campur aduk data antar klien | Mempertahankan isolasi multi-client yang sudah ada |
| Portabilitas | Path relatif; tidak ada hardcoded absolute path laptop | Backup dapat dipulihkan pada mesin lain dengan `AI_QA_DATA_DIR` yang berbeda |

---

## 4. Backup Architecture

### 4.1 Arsitektur yang Direkomendasikan (Desain Hanya)

```
core/
  app_backup.py        (sudah ada — application backup/rollback)
  data_backup.py       (BARU — DataRoot backup/restore, DESAIN HANYA)
tests/
  test_app_backup.py   (sudah ada)
  test_data_backup.py  (BARU — DataRoot backup/restore test, DESAIN HANYA)
```

### 4.2 Pemisahan Domain

| Domain | Fungsi | File Sumber | Status |
|---|---|---|---|
| Aplikasi (kode) | `create_backup`, `verify_backup`, `rollback` | `core/app_backup.py` | Sudah ada, teruji |
| Data (pengguna) | `create_data_backup`, `verify_data_backup`, `restore_data_backup` | `core/data_backup.py` | Baru (desain hanya) |

Pemisahan ini mempertahankan prinsip desain yang sudah ada: aplikasi dan DataRoot adalah domain yang terpisah dan tidak boleh dicampur. Integrated backup (satu operasi untuk keduanya) **tidak direkomendasikan** untuk V1 karena kompleksitas tinggi dan pelanggaran prinsip pemisahan domain.

### 4.3 Desain Fungsi `create_data_backup`

| Aspek | Desain |
|---|---|
| Input | `backup_root: Path` — tempat backup folder, di luar repository dan di luar DataRoot itu sendiri |
| Output | Manifest dengan `backup_id`, `timestamp`, `data_root`, `file_count`, `files` (sha256 + size per file) |
| File yang di-backup | Seluruh isi DATA_ROOT, dengan pengecualian `.venv`, `__pycache__`, `.git`, file temporer |
| Symlink | Ditolak (tidak di-backup) |
| Path traversal | Ditolak menggunakan `relative_to()` |
| Hash | SHA-256 streaming (chunk 64 KB) |
| Format | Folder timestamped `data-YYYYMMDDTHHMMSSffff` |
| Atomicity manifest | Tulis via temporary file + `os.replace` |
| Safety | Backup tidak boleh di dalam repository; backup tidak boleh di dalam DataRoot itu sendiri |

### 4.4 Desain Fungsi `verify_data_backup`

| Aspek | Desain |
|---|---|
| Input | `backup_dir: Path` |
| Output | Dict dengan `valid`, `errors`, `file_count`, `verified_files`, `manifest` |
| Pemeriksaan | Manifest ada dan valid JSON; struktur manifest benar; setiap file ada; bukan symlink; SHA-256 cocok |
| Konsisten dengan | `app_backup.verify_backup()` |

---

## 5. Restore Architecture

### 5.1 Desain Fungsi `restore_data_backup`

| Aspek | Desain |
|---|---|
| Input | `backup_dir: Path`, `target_root: Path`, `dry_run: bool = False` |
| Output | Dict dengan `ok`, `errors`, `restored_files`, `dry_run`, `pre_backup_dir`, `manifest_backup_id`, `stage` |
| Safety checks (SEBELUM apa pun diubah) | 1. Verify backup manifest (checksum cocok); 2. Target bukan repository (APP_ROOT); 3. Target bukan DataRoot yang berbeda (untuk mencegah overwrite data yang salah); 4. Tidak ada path traversal; 5. Pre-restore backup state saat ini |
| Safety checks (SELAMA restore) | 6. Setiap restored file verifikasi checksum setelah restore; 7. File di luar manifest tidak disentuh atau dihapus; 8. Resolved dest harus tetap dalam target_root |

### 5.2 Perbandingan Strategi Restore

| Strategi | Kelebihan | Kekurangan | Atomicity | Cocok untuk Windows? |
|---|---|---|---|---|
| **Direct overwrite** | Sederhana, cepat | Tidak atomic; jika gagal di tengah, data target sudah berubah sebagian | Per-file saja (setiap file atomic, seluruh operasi tidak) | Ya, tetapi berisiko jika gagal di tengah |
| **Staging directory lalu atomic swap** | Atomic untuk seluruh direktori | Membutuhkan duplikasi seluruh DataRoot di staging; mahal untuk data besar | Seluruh direktori (jika filesystem mendukung atomic rename direktori) | Tidak sepenuhnya (Windows tidak mendukung atomic rename direktori yang sedang digunakan) |
| **Per-file atomic replacement dengan recovery journal** | Seimbang; setiap file atomic; journal untuk recovery | Lebih kompleks; perlu manajemen journal | Per-file; journal memungkinkan recovery parsial | Ya (direkomendasikan) |

### 5.3 Batas Atomicity yang Realistis

| Aspek | Batas | Alasan |
|---|---|---|
| Keseluruhan operasi restore | **TIDAK ATOMIC** | Tidak ada transaksi filesystem atomic untuk seluruh direktori di Windows |
| Per-file replacement | **ATOMIC** | `shutil.copy2` ke temporary + `os.replace` atomic pada file yang sama (Windows mendukung ini untuk file yang tidak dibuka oleh proses lain) |
| Manifest penulisan | **ATOMIC** | Tulis via temporary file + `os.replace` |
| Pre-restore backup | **BUKAN ATOMIC** | Dibuat file per file; jika gagal di tengah, backup parsial |
| Recovery journal | **DIPERLUKAN** | Untuk memulihkan state jika restore gagal di tengah |

**Kesimpulan:** Jangan mengklaim seluruh restore atomic. Hanya per-file replacement dan penulisan manifest yang atomic. Perlu recovery journal untuk memulihkan dari partial restore.

### 5.4 Recovery Journal Design

```
Journal entry:
  {
    "journal_id": "...",
    "timestamp": "...",
    "backup_id": "...",
    "target_root": "...",
    "files_planned": [...],
    "files_completed": [...],
    "files_failed": [...],
    "stage": "pre_backup | restoring | completed | failed"
  }
```

- Journal ditulis SEBELUM restore dimulai (stage: `pre_backup`).
- Setiap file selesai di-restor: update journal (tambahkan ke `files_completed`).
- Jika gagal di tengah: journal menunjukkan file mana yang sudah selesai dan mana yang gagal.
- Recovery: baca journal, verifikasi file yang sudah selesai, hapus atau perbaiki file yang gagal, tandai stage sebagai `failed`.

---

## 6. Failure Recovery Strategy

### 6.1 15 Skenario Kegagalan dan Tanggung Jawab

| # | Skenario | Tanggung Jawab | Stage Gagal |
|---|---|---|---|
| 1 | Backup valid dan restore berhasil | Restore berhasil; semua file cocok SHA-256 | `complete` |
| 2 | Manifest rusak | Restore ditolak; target tidak disentuh | `verify_backup` |
| 3 | File backup hilang | Restore ditolak; target tidak disentuh | `verify_backup` |
| 4 | SHA-256 tidak cocok | Restore ditolak; target tidak disentuh | `verify_backup` |
| 5 | Path traversal | Restore ditolak; target tidak disentuh | `path_safety_check` |
| 6 | Symlink berbahaya | Restore ditolak; target tidak disentuh | `verify_backup` (symlink dicek) |
| 7 | Target adalah repository | Restore ditolak; target tidak disentuh | `safety_check` |
| 8 | Target adalah DataRoot yang salah | Restore ditolak; target tidak disentuh | `safety_check` |
| 9 | Disk penuh saat restore | Restore dihentikan; file yang sudah di-restor tetap; journal mencatat status | `restoring` |
| 10 | Proses terhenti di tengah | Journal memungkinkan recovery parsial; file yang sudah di-restor tetap | `restoring` |
| 11 | File target sedang digunakan | `shutil.copy2` gagal; error dicatat per file; file lain terus diproses | `restoring` |
| 12 | Pre-restore backup gagal dibuat | Restore ditolak; target tidak disentuh | `pre_backup` |
| 13 | Verifikasi checksum setelah restore gagal | File dicatat sebagai error; restore tidak diteandai sukses sepenuhnya | `complete` (dengan errors) |
| 14 | Rollback dari partial restore | Gunakan journal untuk mengidentifikasi file yang sudah di-restor; hapus atau perbaiki | `failed` (dari journal) |
| 15 | File target yang tidak tercantum dalam manifest | Tidak disentuh atau dihapus | N/A (tidak ada aksi) |

### 6.2 Prinsip Keamanan Restore

| Prinsip | Implementasi |
|---|---|
| Verifikasi sebelum memulai | `verify_data_backup()` harus lolos sebelum apa pun diubah |
| Target safety | Target tidak boleh repository atau DataRoot yang berbeda |
| Path containment | Setiap file restore harus tetap dalam `target_root` |
| Pre-restore backup | State target dicadangkan sebelum restore (kecuali dry-run) |
| Checksum setelah restore | Setiap file diverifikasi setelah ditulis |
| File di luar manifest | Tidak disentuh atau dihapus |
| Journal recovery | Journal memungkinkan recovery dari partial restore |
| Dry-run | Tidak ada file yang dimodifikasi |

---

## 7. Atomicity Limitations

| Aspek | Status | Alasan |
|---|---|---|
| Keseluruhan operasi restore | TIDAK ATOMIC | Tidak ada transaksi filesystem atomic untuk seluruh direkt di Windows |
| Per-file replacement | ATOMIC | `os.replace` atomic untuk file yang sama (Windows mendukung jika file tidak dibuka proses lain) |
| Penulisan manifest | ATOMIC | Temporary file + `os.replace` |
| Pre-restore backup | BUKAN ATOMIC | File per file; jika gagal di tengah, backup parsial |
| Recovery journal | PERLU DIIMPLEMENTASI | Belum ada di `app_backup.py` atau desain `data_backup.py` |
| File yang sedang digunakan | TIDAK DAPAT DIATOMIKAN | `shutil.copy2` gagal jika file dibuka oleh proses lain |

**Jangan mengklaim seluruh restore atomic.** Hanya per-file replacement dan penulisan manifest yang atomic. Perlu recovery journal untuk recovery dari partial restore.

---

## 8. Runtime Rollback Test Design

### 8.1 Lingkungan Uji (Semua Temporary Directory)

| Komponen | Nilai |
|---|---|
| Temp root | `tempfile.TemporaryDirectory()` per test case |
| Synthetic app root | Replika tata letak `APP_ROOT` (`agent.py`, `requirements.txt`, `core/`, `modules/`, `config/`, `*.ps1`) |
| Backup root | Temporary directory terpisah dari app root |
| Target app root | Replika terpisah yang akan dirollback |
| AI_QA_DATA_DIR | Diatur ke temporary directory (bukan DataRoot produksi) |
| Cleanup | `tempfile.TemporaryDirectory.cleanup()` via `addCleanup()` |

### 8.2 Skenario Pengujian Runtime Rollback

| # | Skenario | Metode | Kriteria Keberhasilan |
|---|---|---|---|
| 1 | Aplikasi dapat dibackup | `create_backup()` berhasil pada synthetic app root | `manifest.json` ada; `file_count > 0` |
| 2 | Salinan aplikasi dapat dimodifikasi | File di target diubah sebelum rollback | File target berbeda dari backup |
| 3 | Rollback memulihkan file sesuai manifest | Rollback dieksekusi; file target cocok SHA-256 backup | Setiap file restored SHA-256 cocok manifest |
| 4 | File di luar manifest tidak berubah | Tambahkan file non-manifest di target; rollback; verifikasi file utuh | File non-manifest tidak dimodifikasi atau dihapus |
| 5 | Integrity verification berhasil | Semua file restored lolos verifikasi SHA-256 | `verify_backup()` atau verifikasi manual lolos |
| 6 | Smoke test aplikasi berhasil | Aplikasi hasil rollback dapat diimpor; fungsi dasar berjalan | Tidak ada exception saat impor; fungsi dasar dapat dijalankan |
| 7 | Dry-run tidak memodifikasi | `rollback(dry_run=True)`; hash file target sebelum dan sesudah sama | Tidak ada perubahan file |
| 8 | Pre-rollback dibuat | `.pre-rollback-{id}` ada setelah rollback; berisi state sebelum restore | `pre_backup_dir` tidak None; folder ada |
| 9 | Restore gagal pada backup rusak | Manifest rusak; rollback ditolak; target tidak berubah | `ok == False`; `stage == "verify_backup"` |
| 10 | Restore gagal pada path traversal | Manifest berisi path traversal; rollback ditolak | `ok == False`; `stage == "path_safety_check"` |

### 8.3 Keterbatasan Pengujian

| Keterbatasan | Alasan |
|---|---|
| Tidak ada tes pada APP_ROOT nyata | Semua tes menggunakan synthetic app root di temporary directory, bukan repositori asli |
| Tidak ada tes runtime sebenarnya | Tidak ada simulasi "aplikasi yang sedang berjalan, lalu rollback, lalu aplikasi berfungsi lagi" |
| Tidak ada tes DataRoot restore | Perlu implementasi `data_backup.py` terlebih dahulu |

---

## 9. Scope Recommendation

### 9.1 Keputusan Terpisah

| Aspek | Rekomendasi | Alasan | Membutuhkan Persetujuan Pemilik Proyek? |
|---|---|---|---|
| V1-C4.3 release gate | **NOT VERIFIED** (tetap) | Runtime rollback, application downgrade, dan DataRoot restoration belum teruji | Tidak (status sudah ada) |
| DataRoot backup/restore sebagai safety requirement | **REKOMENDASI, BUKTI PERSYARATAN** | Tidak disebutkan secara eksplisit dalam V1-C4.3, Section 5, atau Section 6; direkomensikan karena DataRoot adalah lokasi semua data pengguna | **YA** |
| Runtime rollback integration test | **REKOMENDASI** | Section 5 dan Section 6 menyebutkan "belum ada uji rollback runtime"; tes dapat ditambahkan tanpa source change | Tidak (tes saja) |
| Application downgrade | **POST-V1 / NOT RECOMMENDED** | Application backup/rollback sudah cukup untuk proteksi kode; downgrade versi aplikasi adalah peningkatan operasi | **YA** (jika ingin dibuat release gate) |
| Integrated backup (app + DataRoot) | **POST-V1** | Kompleksitas tinggi; pelanggaran prinsip pemisahan domain | **YA** |

### 9.2 Keputusan yang Membutuhkan Persetujuan Pemilik Proyek

| Keputusan | Opsi | Rekomendasi | Alasan |
|---|---|---|---|
| Apakah DataRoot backup/restore wajib V1? | Ya / Tidak | **Tidak (rekomendasi keselamatan saja)** | Tidak disebutkan secara eksplisit dalam acceptance criteria; adalah interpretasi teknis |
| Apakah application downgrade wajib V1? | Ya / Tidak | **Tidak** | Application backup/rollback sudah melindungi kode |
| Apakah integrated backup wajib V1? | Ya / Tidak | **Tidak** | Kompleksitas tinggi; POST-V1 |
| Apakah runtime rollback test cukup untuk Section 5? | Ya / Tidak | **Ya** | Section 5 menyebutkan "belum ada uji rollback runtime"; tes memenuhi keterbatasan ini |

---

## 10. Recommended Implementation Sequence

Tidak ada file yang diubah dalam checkpoint ini. Urutan berikut adalah rekomendasi untuk implementasi di masa apresi.

### Tahap 1: DataRoot Backup (Hanya jika disetujui pemilik proyek)

| Aspek | Detail |
|---|---|
| Tujuan | Membuat fungsi backup DataRoot untuk melindungi data pengguna |
| File yang perlu diubah | `core/data_backup.py` (baru) |
| File test yang diperlukan | `tests/test_data_backup.py` (baru) |
| Risiko | Implementasi baru; perlu validasi safety; perlu tes isolasi |
| Test isolation | Temporary directory untuk DataRoot dan backup root |
| Rollback plan jika gagal | Hapus file baru; repository kembali ke keadaan sebelum implementasi |

### Tahap 2: DataRoot Restore (Hanya jika Tahap 1 disetujui)

| Aspek | Detail |
|---|---|
| Tujuan | Membuat fungsi restore DataRoot dengan safety check dan recovery journal |
| File yang perlu diubah | `core/data_backup.py` (perluasan) |
| File test yang diperlukan | `tests/test_data_backup.py` (perluasan) |
| Risiko | Restore dapat menimpa data; perlu safety check ketat; pre-restore backup |
| Rollback plan jika gagal | Pre-restore backup dapat mengembalikan state sebelum restore |

### Tahap 3: Runtime Rollback Test

| Aspek | Detail |
|---|---|
| Tujuan | Memverifikasi rollback dapat dilakukan pada runtime |
| File yang perlu diubah | Tidak ada (tes baru saja) |
| File test yang diperlukan | `tests/test_rollback_runtime.py` (baru) |
| Risiko | Rendah (tes pada temporary directory, tidak menyentuh produksi) |

### Tahap 4: Application Downgrade Evaluation (Hanya jika disetujui)

| Aspek | Detail |
|---|---|
| Tujuan | Dokumentasi keputusan apakah downgrade diperlukan untuk V1 |
| File yang perlu diubah | Tidak ada (dokumentasi saja) |

---

## 11. Final Safety Verification

| Pemeriksaan | Hasil | Label |
|---|---|---|
| Branch aktif | `master` | VERIFIED |
| HEAD | `f2e4d11299ff3f06ece3efc547153def8253db44` | VERIFIED |
| origin/master | `f2e4d11299ff3f06ece3efc547153def8253db44` | VERIFIED |
| Ahead / behind | 0 / 0 | VERIFIED |
| Source code diubah | Tidak | VERIFIED |
| Test file diubah | Tidak | VERIFIED |
| Konfigurasi diubah | Tidak | VERIFIED |
| Dokumen resmi diubah | Tidak | VERIFIED |
| DataRoot produksi diakses | Tidak | VERIFIED |
| Backup / restore / rollback / downgrade dijalankan | Tidak | VERIFIED |
| Git commit / push | Tidak dilakukan | VERIFIED |
| OFFICE-10 `core/document_viewer.py` | `71230DE7A9F76F26EAC55812744BB488C8773A22AF6A37B5170AC8D72780FAF2` (tidak berubah) | VERIFIED |
| OFFICE-10 `tests/test_b2_5_document_viewer_path_safety.py` | `71976B010027E862A368BEC13E543AF611FE4D5D3AFE7BF757C7F64168D42E65` (tidak berubah) | VERIFIED |
| HEAD vs origin/master | `f2e4d11` == `f2e4d11` (sinkron) | VERIFIED |

**Status checkpoint: PASS.** Review dan desain keamanan restore didukung bukti source/test yang tersedia. Tidak ada implementasi yang dilakukan.

---

**STOP.** Tidak ada implementasi, pengujian restore/rollback, commit, atau push yang dilakukan. Laporan selesai.