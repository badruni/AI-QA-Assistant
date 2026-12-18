# AI QA Assistant — Checkpoint V1-C4.3 Remediation Design & Scope Adjudication

| Field | Value |
|---|---|
| Date | 2026-12-16 (Asia/Jakarta) |
| Phase / task | V1-C4.3 Remediation Design & Scope Adjudication |
| Mode | READ-ONLY DESIGN ONLY — tidak ada implementasi source, tidak menjalankan restore/rollback/downgrade/backup |
| Status | **PASS** — desain dan adjudikasi scope didukung bukti source/test |
| Protocol | OpenCode Working Protocol v1.1 |
| Repository | `C:\Users\rbz-01-pc\Projects\AI-QA-Assistant` |
| Branch / HEAD | `master` / `f2e4d11299ff3f06ece3efc547153def8253db44` (sama dengan `origin/master`) |
| Dokumen yang diinspeksi | `docs/V1_RELEASE_ACCEPTANCE_CRITERIA.md`, `docs/AI_QA_ASSISTANT_PROJECT_CONTROL_BASELINE.md`, `docs/AI_QA_ASSISTANT_CHECKPOINT_V1_C4_3_ROLLBACK_INSPECTION_DESIGN_20261216.md`, `core/app_backup.py`, `core/data_paths.py`, `core/document_manager.py`, `tests/test_app_backup.py` |
| File output | `docs/AI_QA_ASSISTANT_CHECKPOINT_V1_C4_3_REMEDIATION_DESIGN_20261216.md` (baru) |
| Files changed | **0** (read-only design; laporan baru saja) |
| Files deliberately not changed | Source code, test, konfigurasi, dokumen resmi, DataRoot, OFFICE-10, D-2 |

---

## 1. Executive Summary

V1-C4.3 (Rollback dapat dilakukan jika diperlukan) saat ini berstatus **NOT VERIFIED** karena tiga aspek belum teruji: runtime rollback, application downgrade, dan DataRoot restoration. Dokumen `V1_RELEASE_ACCEPTANCE_CRITERIA.md` Section 3.4, Section 5, dan Section 6 secara konsisten menandai keterbatasan ini.

Inspeksi sebelumnya (`AI_QA_ASSISTANT_CHECKPOINT_V1_C4_3_ROLLBACK_INSPECTION_DESIGN_20261216.md`) menemukan bahwa:
- Application backup/rollback sudah terimplementasi dengan baik di `core/app_backup.py` dan teruji oleh 23 tes di `tests/test_app_backup.py`, tetapi hanya mencakup kode aplikasi (`APP_ROOT`), bukan DataRoot.
- Document version rollback tersedia dalam bentuk "buat versi baru dengan konten lama" (append-only), tidak ada fungsi revert ke versi sebelumnya.
- Tidak ada fungsi backup DataRoot, restore DataRoot, atau application downgrade sama sekali.
- DataRoot tidak memiliki backup sama sekali — ini adalah risiko kehilangan data pengguna yang paling tinggi.

Laporan ini merancang solusi minimum, aman, dan portabel untuk memenuhi V1-C4.3 tanpa membahayakan aplikasi atau data pengguna. Tidak ada source code yang diubah dalam checkpoint ini.

---

## 2. Acceptance Criteria yang Relevan

### 2.1 V1-C4.3 (Section 3.4)

| Aspek | Kriteria Penerimaan | Metode Pengujian | Bukti yang Diperlukan | Status Saat Ini |
|---|---|---|---|---|
| V1-C4.3 | Rollback dapat dilakukan jika diperlukan | Verifikasi bahwa backup dapat dipulihkan, dokumentasikan prosedur rollback | Dokumen prosedur rollback, bukti pemulihan | **NOT VERIFIED** |

Detail status berdasarkan Section 3.4 (terakhir diperbarui):
- Document version rollback: VERIFIED via `test_document_manager.py`
- Application backup/rollback: VERIFIED via `core/app_backup.py` + `tests/test_app_backup.py` (26 test PASS)
- Runtime rollback: NOT VERIFIED
- Application downgrade: NOT VERIFIED
- DataRoot restoration: NOT VERIFIED

### 2.2 Section 5 (Portability and Data Protection)

| Aspek | Kriteria | Status |
|---|---|---|
| Backup dan rollback | Backup harus dibuat sebelum perubahan; rollback harus dapat dilakukan jika diperlukan | NOT VERIFIED (belum ada uji rollback runtime) |

### 2.3 Section 6 (Release Management)

| Aspek | Kriteria | Status |
|---|---|---|
| Downgrade and rollback | Prosedur rollback dapat dilakukan jika diperlukan | NOT VERIFIED (belum ada uji rollback runtime) |
| Backup before update | Backup dibuat sebelum perubahan apa pun | VERIFIED |
| User data preservation | Data pengguna, project, evidence, report, dan log harus terlindungi selama update | VERIFIED |

### 2.4 Prinsip Penting (dari Section 1 dan Section 10)

- Dokumen acceptance criteria **tidak boleh diubah tanpa persetujuan pemilik proyek**.
- Tidak ada asumsi, hipotesis, atau klaim tanpa bukti aktual.
- Jika salah satu kriteria wajib tidak terpenuhi dengan bukti aktual, V1 tidak dapat dinyatakan siap rilis.
- Semua pernyataan didasarkan pada bukti aktual dari eksekusi atau inspeksi yang telah dilakukan.

---

## 3. Temuan dari Inspeksi Sebelumnya

Inspeksi `AI_QA_ASSISTANT_CHECKPOINT_V1_C4_3_ROLLBACK_INSPECTION_DESIGN_20261216.md` telah membaca dan menganalisis semua file sumber terkait. Temuan utama:

### 3.1 Apa yang Sudah Terverifikasi

| Kemampuan | Status | File Sumber | File Test |
|---|---|---|---|
| Application backup (`create_backup`) | VERIFIED | `core/app_backup.py:140-207` | `tests/test_app_backup.py` (9 tes) |
| Backup verification (`verify_backup`) | VERIFIED | `core/app_backup.py:210-275` | `tests/test_app_backup.py` (4 tes) |
| Application rollback (`rollback`) | VERIFIED (terbatas — synthetic root) | `core/app_backup.py:278-432` | `tests/test_app_backup.py` (8 tes) |
| Document version rollback | VERIFIED (terbatas — versi baru) | `core/document_manager.py` | `tests/test_document_manager.py` (1 tes) |
| Dry-run rollback | VERIFIED | `core/app_backup.py:281, 409-411` | `tests/test_app_backup.py` |
| Pre-rollback backup | VERIFIED | `core/app_backup.py:365-389` | `tests/test_app_backup.py` |
| Safety: corrupt backup rejected | VERIFIED | `core/app_backup.py:313-323` | `tests/test_app_backup.py` |
| Safety: path traversal rejected | VERIFIED | `core/app_backup.py:350-362` | `tests/test_app_backup.py` |
| Safety: DataRoot target rejected | VERIFIED | `core/app_backup.py:329-347` | `tests/test_app_backup.py` |

### 3.2 Apa yang Belum Terdiuji / Tidak Ada Mekanisme

| Kemampuan | Status | Alasan |
|---|---|---|
| DataRoot backup | Tidak ada mekanisme | `app_backup.py` secara tegas tidak menyentuh DataRoot |
| DataRoot restoration | Tidak ada mekanisme | Tidak ada fungsi restore data pengguna |
| Application downgrade | Tidak ada mekanisme | `git_revision` hanya dicatat, tidak digunakan untuk checkout versi lama |
| Runtime rollback | Tidak ada mekanisme | Tidak ada simulasi rollback aplikasi yang sedang berjalan |

### 3.3 Risiko Tertinggi

DataRoot tidak memiliki backup sama sekali. Jika data pengguna (project, evidence, report, log) rusak atau hilang, tidak ada cara memulihkannya melalui aplikasi. Ini adalah risiko kehilangan data pengguna yang paling tinggi.

---

## 4. Scope Adjudication

### 4.1 Klasifikasi Pekerjaan

| Pekerjaan | Klasifikasi | Alasan | Referensi Acceptance Criteria |
|---|---|---|---|
| DataRoot backup (fungsi baru) | **REQUIRED FOR V1** | Section 5: "Backup dan rollback: Backup harus dibuat sebelum perubahan; rollback harus dapat dilakukan jika diperlukan — NOT VERIFIED (belum ada uji rollback runtime)". Section 6: "Downgrade and rollback: Prosedur rollback dapat dilakukan jika diperlukan — NOT VERIFIED". DataRoot adalah lokasi semua data pengguna; tanpa backup, rollback tidak bermakna untuk data. | V1-C4.3 Section 3.4; Section 5; Section 6 |
| DataRoot restoration (fungsi baru) | **REQUIRED FOR V1** | Sama di atas. Backup tanpa restore tidak memenuhi "rollback dapat dilakukan". | V1-C4.3 Section 3.4; Section 5; Section 6 |
| Application downgrade | **REQUIRED FOR PORTABILITY/SAFETY** | Section 6 menyebutkan "Downgrade and rollback" sebagai bagian bukti minimum rilis. Namun, application backup/rollback yang sudah ada dapat melindungi kode aplikasi. Downgrade versi aplikasi adalah peningkatan operasi, bukan keuntungan langsung bagi data pengguna. | Section 6; V1-C4.3 |
| Runtime rollback | **REQUIRED FOR PORTABILITY/SAFETY** | Section 6: "belum ada uji rollback runtime". Namun, ini adalah verifikasi operasional, bukan fitur baru. Tes dapat ditambahkan tanpa mengubah source. | Section 5; Section 6; V1-C4.3 |
| Integrated backup (app + DataRoot konsisten) | **POST-V1** | Tidak disebutkan secara eksplisit dalam acceptance criteria. Manfaat adalah konsistensi lintas domain, tetapi risiko kompleksitas tinggi. | Tidak ada |
| Versioned application package | **NOT RECOMMENDED** | Kompleksitas tinggi (build, distribusi, versi paket) tanpa manfaat yang sebanding untuk V1. Application backup/rollback sudah mencakup perlindungan kode. | Tidak ada |
| Git revision checkout untuk downgrade | **NOT RECOMMENDED** | Bergantung pada git terinstal di target, tidak portabel, dan beroperasi di luar cakupan aplikasi. | Tidak ada |

### 4.2 Keputusan Scope

Untuk memenuhi V1-C4.3 secara minimum dan aman, solusi harus mencakup:
1. **DataRoot backup** — fungsi baru untuk membackup data pengguna.
2. **DataRoot restoration** — fungsi baru untuk memulihkan data pengguna dari backup.
3. **Runtime rollback test** — pengujian operasional untuk memverifikasi rollback dapat dilakukan.
4. **Application downgrade evaluation** — dokumentasi bahwa application backup/rollback sudah cukup untuk proteksi kode, atau rekomendasi downgrade jika pemilik proyek menyetujui.

---

## 5. Perbandingan Opsi Desain

### 5.1 Opsi A: DataRoot Backup dan Restore (Terpisah dari Application Backup)

| Aspek | Deskripsi |
|---|---|
| Mekanisme | Fungsi baru di `core/data_backup.py` (atau perluasan `core/app_backup.py`) untuk backup/restore DataRoot. |
| File yang di-backup | Seluruh isi `DATA_ROOT` (projects, evidence, reports, logs, documents), dengan pengecualian `.venv`, `__pycache__`, dan file temporer. |
| Manifest | `manifest.json` dengan SHA-256 per file, timestamp, data_root path, file_count. |
| Safety | Backup tidak boleh di dalam repository; restore tidak boleh menimpa file di luar target; pre-restore backup state saat ini; verifikasi checksum setelah restore. |
| Keuntungan | Mempertahankan pemisahan aplikasi vs DataRoot; risiko kehilangan data pengguna dapat diatasi. |
| Risiko | Perlu implementasi baru; perlu tes baru; perlu validasi konsistensi lintas domain. |
| Klasifikasi | REQUIRED FOR V1 |

### 5.2 Opsi B: Integrated Backup (Aplikasi + DataRoot dalam Satu Operasi)

| Aspek | Deskripsi |
|---|---|
| Mekanisme | Satu fungsi yang melakukan backup aplikasi dan DataRoot sekaligus, dengan manifest terpadu. |
| Keuntungan | Konsistensi lintas domain terjamin dalam satu operasi. |
| Risiko | Kompleksitas tinggi; pelanggaran prinsip pemisahan aplikasi vs DataRoot yang sudah dirancang dengan sengkap; risiko mencampur kode dan data pengguna; lebih sulit diuji terisolasi. |
| Klasifikasi | POST-V1 (tidak direkomendasikan untuk V1) |

### 5.3 Opsi C: Application Downgrade via Git Checkout

| Aspek | Deskripsi |
|---|---|
| Mekanisme | Menggunakan `git rev-parse HEAD` dari manifest backup untuk checkout versi aplikasi yang lebih lama. |
| Keuntungan | Tidak perlu implementasi baru (git sudah tersedia). |
| Risiko | Bergantung pada git terinstal di target; tidak portabel; beroperasi di luar cakupan aplikasi; dapat membahas repository; tidak melindungi data pengguna. |
| Klasifikasi | NOT RECOMMENDED |

### 5.4 Opsi D: Application Downgrade via Versioned Package

| Aspek | Deskripsi |
|---|---|
| Mekanisme | Membangun paket rilis dengan versi aplikasi, dapat diinstal untuk downgrade. |
| Keuntungan | Portabel, dapat diinstal di mesin lain. |
| Risiko | Kompleksitas tinggi (build, distribusi, manajemen versi paket); tanpa manfaat yang sebanding untuk V1. |
| Klasifikasi | NOT RECOMMENDED |

### 5.5 Keputusan Desain

| Gap | Opsi Terpilih | Alasan |
|---|---|---|
| DataRoot backup | **Opsi A** | REQUIRED FOR V1; mempertahankan pemisahan domain; risiko terendah. |
| DataRoot restoration | **Opsi A** | REQUIRED FOR V1; pasangan backup; risiko terendah. |
| Application downgrade | **Tidak ada mekanisme baru** | Application backup/rollback sudah cukup untuk proteksi kode; downgrade versi aplikasi adalah POST-V1 atau NOT RECOMMENDED. |
| Runtime rollback | **Test baru** | REQUIRED FOR PORTABILITY/SAFETY; tes operasional tanpa source change. |
| Integrated backup | **POST-V1** | Kompleksitas tinggi tanpa manfaat V1. |
| Git checkout / versioned package | **NOT RECOMMENDED** | Tidak portabel / kompleksitas tinggi. |

---

## 6. Rekomendasi Arsitektur

### 6.1 Struktur File Baru (Direkomendasikan, Tidak Diimplementasikan Sekarang)

```
core/
  app_backup.py        (sudah ada — application backup/rollback)
  data_backup.py       (BARU — DataRoot backup/restore)
tests/
  test_app_backup.py   (sudah ada)
  test_data_backup.py  (BARU — DataRoot backup/restore test)
```

### 6.2 Desain Fungsi DataRoot Backup (`create_data_backup`)

| Aspek | Desain |
|---|---|
| Input | `backup_root: Path` (tempat backup folder akan dibuat, di luar repository dan di luar DataRoot itu sendiri) |
| Output | Manifest dengan `backup_id`, `timestamp`, `data_root`, `file_count`, `files` (sha256 + size per file) |
| File yang di-backup | Seluruh isi DataRoot, dengan pengecualian `.venv`, `__pycache__`, `.git`, file temporer |
| Safety | Backup tidak boleh di dalam repository; backup tidak boleh di dalam DataRoot itu sendiri |
| Hash | SHA-256 streaming per file |
| Format | Folder timestamped `data-YYYYMMDDTHHMMSSffff` |

### 6.3 Desain Fungsi DataRoot Restore (`restore_data_backup`)

| Aspek | Desain |
|---|---|
| Input | `backup_dir: Path`, `target_root: Path`, `dry_run: bool = False` |
| Safety checks | 1. Verify backup manifest; 2. Target bukan repository; 3. Tidak ada path traversal; 4. Pre-restore backup state saat ini; 5. Verifikasi checksum setelah restore; 6. File di luar manifest tidak disentuh |
| Output | Dict dengan `ok`, `errors`, `restored_files`, `dry_run`, `pre_backup_dir`, `manifest_backup_id`, `stage` |

### 6.4 Pemisahan Application Backup dan DataRoot Backup

| Domain | Fungsi | File Sumber |
|---|---|---|
| Aplikasi (kode) | `create_backup`, `verify_backup`, `rollback` | `core/app_backup.py` (sudah ada) |
| Data (pengguna) | `create_data_backup`, `verify_data_backup`, `restore_data_backup` | `core/data_backup.py` (baru) |

Pemisahan ini mempertahankan prinsip desain yang sudah ada: aplikasi dan DataRoot adalah domain yang terpisah dan tidak boleh dicampur.

---

## 7. Urutan Implementasi (Terkecil yang Aman)

Tidak ada file yang diubah dalam checkpoint ini. Urutan berikut adalah rekomendasi untuk implementasi di masa depan.

### Tahap 1: DataRoot Backup

| Aspek | Detail |
|---|---|
| Tujuan | Membuat fungsi backup DataRoot untuk melindungi data pengguna. |
| File yang kemungkinan perlu diubah | `core/data_backup.py` (baru) |
| File test yang diperlukan | `tests/test_data_backup.py` (baru) |
| Risiko | Implementasi baru; perlu validasi safety; perlu tes isolasi. |
| Backup yang diperlukan | Backup data sebelum implementasi (jika ada data produksi). |
| Test isolation | Temporary directory untuk DataRoot dan backup root. |
| Acceptance criteria | Backup berhasil dibuat; manifest valid; SHA-256 cocok; file yang dikecualikan tidak masuk; backup tidak ke repository/DataRoot. |
| Rollback plan jika gagal | Hapus file baru (`core/data_backup.py`, `tests/test_data_backup.py`); repository kembali ke keadaan sebelum implementasi. |

### Tahap 2: DataRoot Restore

| Aspek | Detail |
|---|---|
| Tujuan | Membuat fungsi restore DataRoot untuk memulihkan data pengguna dari backup. |
| File yang kemungkinan perlu diubah | `core/data_backup.py` (perluasan) |
| File test yang diperlukan | `tests/test_data_backup.py` (perluasan) |
| Risiko | Restore dapat menimpa data; perlu safety check ketat; pre-restore backup. |
| Backup yang diperlukan | Data cadang sebelum restore. |
| Test isolation | Temporary directory untuk target dan backup root. |
| Acceptance criteria | Restore berhasil; SHA-256 cocok; file di luar manifest tidak tersentuh; target bukan repository; dry-run tidak memodifikasi. |
| Rollback plan jika gagal | Pre-restore backup dapat mengembalikan state sebelum restore. |

### Tahap 3: Runtime Rollback Test

| Aspek | Detail |
|---|---|
| Tujuan | Memverifikasi rollback dapat dilakukan pada runtime (aplikasi yang sedang berjalan disimulasikan). |
| File yang kemungkinan perlu diubah | Tidak ada (tes baru saja) |
| File test yang diperlukan | `tests/test_data_backup.py` atau `tests/test_rollback_runtime.py` (baru) |
| Risiko | Rendah (tes pada temporary directory, tidak menyentuh produksi). |
| Backup yang diperlukan | Tidak ada (tes bersifat isolasi). |
| Test isolation | Temporary directory untuk aplikasi sintetis dan backup root. |
| Acceptance criteria | Aplikasi dapat dibackup; salinan aplikasi dapat diubah; rollback memulihkan file sesuai manifest; file di luar manifest tidak terhapus; integrity verification berhasil. |
| Rollback plan jika gagal | Tes bersifat isolasi; tidak ada dampak produksi. |

### Tahap 4: Application Downgrade Evaluation

| Aspek | Detail |
|---|---|
| Tujuan | Dokumentasi apakah application backup/rollback sudah cukup untuk proteksi kode, atau rekomendasi downgrade. |
| File yang kemungkinan perlu diubah | Tidak ada (dokumentasi saja) |
| File test yang diperlukan | Tidak ada |
| Risiko | Tidak ada (hanya evaluasi dokumentasi). |
| Backup yang diperlukan | Tidak ada. |
| Test isolation | Tidak ada. |
| Acceptance criteria | Keputusan pemilik proyek apakah downgrade diperlukan untuk V1. |
| Rollback plan jika gagal | Tidak ada. |

---

## 8. Test Strategy

### 8.1 Lingkungan Uji (Semua Temporary Directory)

| Komponen | Nilai |
|---|---|
| Temp root | `tempfile.TemporaryDirectory()` per test case |
| Synthetic DataRoot | Replika tata letak DataRoot (`projects/`, `evidence/`, `reports/`, `logs/`, `documents/`) |
| Backup root | Temporary directory terpisah dari DataRoot |
| Target DataRoot | Replika terpisah yang akan di-restore |
| AI_QA_DATA_DIR | Diatur ke temporary directory (bukan DataRoot produksi) |
| Cleanup | `tempfile.TemporaryDirectory.cleanup()` via `addCleanup()` |

### 8.2 Skenario Pengujian DataRoot Backup

| # | Skenario | Kriteria Keberhasilan |
|---|---|---|
| 1 | DataRoot backup dibuat dengan manifest | `manifest.json` ada; `file_count > 0`; semua file memiliki SHA-256 |
| 2 | DataRoot backup mencakup file pengguna | File project, evidence, report, log muncul dalam manifest |
| 3 | DataRoot backup mengecualikan file sistem | `.venv`, `__pycache__`, file temporer tidak dalam manifest |
| 4 | DataRoot backup folder unik | Setiap panggil menghasilkan `backup_id` unik |
| 5 | DataRoot backup SHA-256 cocok | Hash aktual file dalam backup cocok manifest |
| 6 | Backup tidak ke repository | `backup_root` di dalam repository → `AppBackupSafetyError` |
| 7 | Backup tidak ke DataRoot itu sendiri | `backup_root` == DataRoot → `AppBackupSafetyError` |

### 8.3 Skenario Pengujian DataRoot Restore

| # | Skenario | Kriteria Keberhasilan |
|---|---|---|
| 8 | DataRoot restore berhasil | `result["ok"] == True`; `stage == "complete"`; `restored_files` tidak kosong |
| 9 | Restore verifikasi checksum | Setiap file restored SHA-256 cocok manifest |
| 10 | Restore tidak menyentuh file di luar manifest | File di luar manifest tidak dimodifikasi atau dihapus |
| 11 | Restore gagal pada backup rusak | Manifest rusak → `result["ok"] == False`; target tidak berubah |
| 12 | Restore gagal pada path traversal | File dengan path keluar dari backup → ditolak |
| 13 | Restore gagal jika target adalah repository | Target di dalam repository → ditolak |
| 14 | Dry-run tidak memodifikasi | `restore(dry_run=True)` tidak mengubah file target |
| 15 | Pre-restore backup dibuat | `.pre-restore-{id}` ada sebelum restore; berisi state sebelum restore |

### 8.4 Skenario Pengujian Runtime Rollback (Integrasi)

| # | Skenario | Kriteria Keberhasilan |
|---|---|---|
| 16 | Aplikasi dapat dibackup | `create_backup()` berhasil pada synthetic app root |
| 17 | Salinan aplikasi dapat diubah | File di target dimodifikasi sebelum rollback |
| 18 | Rollback memulihkan file sesuai manifest | File target setelah rollback cocok SHA-256 backup |
| 19 | File di luar manifest tidak terhapus | File non-backup di target tetap utuh setelah rollback |
| 20 | Integrity verification berhasil | Semua file restored lolos verifikasi SHA-256 |
| 21 | Smoke test rollback | Aplikasi hasil rollback dapat diimpor dan fungsi dasar berjalan |

### 8.5 Kriteria Keberhasilan Keseluruhan

| Aspek | Kriteria |
|---|---|
| Backup berhasil | Manifest valid; SHA-256 per file cocok; file yang dikecualikan tidak masuk |
| Restore berhasil | Semua file restored cocok SHA-256; file di luar manifest tidak tersentuh |
| Safety aman | Corrupt backup ditolak; path traversal ditolak; repository/DataRoot target ditolak |
| Dry-run aman | Tidak ada file yang dimodifikasi |
| Pre-backup ada | State sebelum restore dicadangkan |
| Cleanup bersih | Semua temporary directory dibersihkan; tidak ada file yang ditinggal |

---

## 9. Data Safety dan Portability Impact

### 9.1 Data Safety

| Aspek | Analisis |
|---|---|
| Kehilangan data pengguna | Diatasi oleh DataRoot backup/restore. Tanpa ini, risiko tinggi. |
| Kerusakan data selama restore | Diatasi oleh pre-restore backup + verifikasi checksum setelah restore. |
| Restore ke lokasi salah | Diatasi oleh safety check (target bukan repository; tidak ada path traversal). |
| File yang sedang digunakan | Tidak ada mekanisme locking file dalam desain saat ini. Perlu catat sebagai keterbatasan. |
| Atomicity | `verify_backup` sebelum restore; verifikasi checksum setelah restore. Tidak ada transaksi atomic untuk seluruh operasi restore. |

### 9.2 Portability

| Aspek | Analisis |
|---|---|
| Portabilitas antar laptop | DataRoot berada di luar repository; backup/restore menggunakan path relatif dan `AI_QA_DATA_DIR`. Portabel selama `AI_QA_DATA_DIR` dikonfigurasi di setiap mesin. |
| Environment dibuat sendiri | Setiap perangkat membuat environment sendiri; tidak boleh memindahkan virtual environment antar mesin (Section 5). Backup/restore tidak mengubah hal ini. |
| Fresh-clone device | BL-09 masih BLOCKED (butuh izin perangkat kedua). Backup/restore tidak mengubah status ini. |
| DataRoot terpisah | DataRoot tetap di luar direktori repository (Section 5, VERIFIED). |

---

## 10. Risiko dan Mitigasi

| Risiko | Tingkat | Mitigasi |
|---|---|---|
| DataRoot tidak ada backup | TINGGI | Implementasi `create_data_backup` (Tahap 1). |
| Restore menimpa data yang tidak diinginkan | SEDANG | Pre-restore backup; verifikasi checksum; file di luar manifest tidak disentuh. |
| File yang sedang digunakan tidak dapat dibackup | SEDANG | Catat sebagai keterbatasan; pertimbangkan locking file di masa depan. |
| Restore gagal setengah jalan | RENDAH | Verifikasi checksum setelah restore; error dicatat per file. |
| Implementasi baru introduce bug | RENDAH | Tes terisolasi pada temporary directory; code review; tidak menyentuh produksi. |
| Kompleksitas lintas domain | RENDAH | Memisahkan application backup dan DataRoot backup (tidak integrated). |

---

## 11. Keputusan yang Membutuhkan Persetujuan Pemilik Proyek

| Keputusan | Opsi | Rekomendasi | Alasan |
|---|---|---|---|
| Apakah DataRoot backup/restore diperlukan untuk V1? | Ya / Tidak | **Ya** | Section 5 dan Section 6 secara eksplisit menuntut backup dan rollback; DataRoot adalah lokasi semua data pengguna. |
| Apakah application downgrade diperlukan untuk V1? | Ya / Tidak | **Tidak** | Application backup/rollback sudah melindungi kode; downgrade versi aplikasi adalah POST-V1 atau NOT RECOMMENDED. |
| Apakah integrated backup (app + DataRoot) diperlukan? | Ya / Tidak | **Tidak** | Kompleksitas tinggi; pelanggaran prinsip pemisahan domain; POST-V1. |
| Apakah runtime rollback test cukup untuk memenuhi V1-C4.3? | Ya / Tidak | **Ya, dengan DataRoot backup/restore** | Runtime rollback test tanpa DataRoot backup/restore tidak cukup; data pengguna tidak terlindungi. |
| Apakah V1-C4.3 dapat dinyatakan VERIFIED setelah implementasi dan tes? | Ya / Tidak | **Ya, jika semua sub-aspek teruji** | Document version rollback, application backup/rollback, DataRoot backup/restore, runtime rollback test. |

---

## 12. Rekomendasi Checkpoint Berikutnya

**Rekomendasi: Implementasi DataRoot Backup dan Restore (Tahap 1 dan 2)**

| Aspek | Detail |
|---|---|
| Tujuan | Implementasi fungsi backup dan restore DataRoot untuk memenuhi V1-C4.3. |
| File yang akan diubah | `core/data_backup.py` (baru), `tests/test_data_backup.py` (baru) |
| DataRoot | Temporary DataRoot untuk pengujian (bukan DataRoot produksi) |
| Output yang diharapkan | Fungsi backup/restore DataRoot yang aman; tes terisolasi; bukti verifikasi |
| Bloker | Persetujuan pemilik proyek untuk implementasi fungsi baru |
| DataRoot produksi | Tidak berubah, tidak disentuh |

**Catatan:** Tidak ada implementasi yang dilakukan dalam checkpoint ini. Laporan ini hanya merancang solusi dan mengadjudikasi scope. Pemilik proyek harus menyetujui scope sebelum implementasi dimulai.

---

## 13. Final Verification

| Pemeriksaan | Hasil | Label |
|---|---|---|
| Source code diubah | Tidak | VERIFIED |
| Test file diubah | Tidak | VERIFIED |
| Konfigurasi diubah | Tidak | VERIFIED |
| Dokumen resmi diubah | Tidak | VERIFIED |
| DataRoot produksi diakses | Tidak | VERIFIED |
| Restore / rollback / downgrade dijalankan | Tidak | VERIFIED |
| Git commit / push | Tidak dilakukan | VERIFIED |
| OFFICE-10 `core/document_viewer.py` | `71230DE7A9F76F26EAC55812744BB488C8773A22AF6A37B5170AC8D72780FAF2` (tidak berubah) | VERIFIED |
| OFFICE-10 `tests/test_b2_5_document_viewer_path_safety.py` | `71976B010027E862A368BEC13E543AF611FE4D5D3AFE7BF757C7F64168D42E65` (tidak berubah) | VERIFIED |
| HEAD vs origin/master | `f2e4d11` == `f2e4d11` (sinkron) | VERIFIED |

**Status checkpoint: PASS.** Desain dan adjudikasi scope didukung bukti source/test yang tersedia. Tidak ada implementasi yang dilakukan.

---

**STOP.** Tidak ada implementasi, pengujian rollback, commit, atau push yang dilakukan. Laporan selesai.