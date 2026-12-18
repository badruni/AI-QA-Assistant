# AI QA Assistant — Application Backup and Rollback Procedure

| Field | Value |
|---|---|
| Document | `docs/APP_ROLLBACK_PROCEDURE.md` |
| Date | 2026-12-17 (Asia/Jakarta) |
| Protocol | OpenCode Working Protocol v1.1 |
| Repository | `C:\Users\rbz-01-pc\Projects\AI-QA-Assistant` |
| Branch | `master` |
| Source implementation | `core/app_backup.py` |
| Source tests | `tests/test_app_backup.py` (75 tes), `tests/test_rollback_runtime.py` (14 tes) |
| Status | ACTIVE — selaras dengan implementasi C4.3 pasca-remediasi 2026-12-17 |
| Scope | Application code backup dan rollback (APP_ROOT). User data di DataRoot TIDAK dicakup. |

---

## 1. Tujuan dan Ruang Lingkup

Dokumen ini adalah prosedur operasi untuk melakukan **application backup dan rollback** pada aplikasi AI QA Assistant. Prosedur ini menggunakan implementasi aktual dalam `core/app_backup.py` dan hanya mencakup kode aplikasi (APP_ROOT), bukan data pengguna di DataRoot.

### Cakupan

| Termasuk | Tidak termasuk |
|---|---|
| Kode aplikasi (`agent.py`, `requirements.txt`, direktori `core/`, `modules/`, `config/`, file `*.ps1`) | Data pengguna di DataRoot (project, evidence, report, log) |
| File konfigurasi aplikasi | DataRoot backup atau restore |
| Verifikasi integritas SHA-256 per file | Application downgrade ke versi lama |
| Pre-rollback backup otomatis | Rollback aplikasi yang sedang berjalan (runtime) |
| Dry-run sebelum eksekusi rollback | Pemulihan data pengguna |
| Restore atomik per file (temporary file + checksum + `os.replace()`) | Atomicity untuk seluruh operasi rollback |

### Prinsip Keamanan

- Aplikasi (kode) dan DataRoot (data pengguna) adalah domain yang terpisah. `core/app_backup.py` tidak menulis ke DataRoot. Semua pemeriksaan path dan DataRoot dijalankan **sebelum** operasi tulis.
- Lokasi backup (`backup_root`) harus berada **di luar APP_ROOT/repository aktif dan di luar DataRoot**. Pelanggaran ditolak sebelum direktori dibuat.
- Konfigurasi DataRoot yang hilang, relatif, tidak dapat diakses, tidak valid, atau gagal diimpor bersifat **fail-closed**. Pemeriksaan tidak pernah dilewati.
- Target rollback tidak boleh sama dengan atau berada di dalam APP_ROOT/repository aktif maupun DataRoot. Target rollback adalah salinan aplikasi eksternal/sintetik yang terpisah.
- Sebelum file backup dibaca atau di-hash, manifest divalidasi terlebih dahulu: struktur, `backup_id`, path relatif, duplikat casefold, dan containment path di dalam `backup_dir`.
- Setiap file dipulihkan secara atomik per file: salinan ke temporary file di direktori tujuan, `flush`/`fsync`, verifikasi SHA-256 temporary file terhadap manifest, lalu `os.replace()` ke tujuan.
- Jika restore sebuah file gagal, kebijakan yang digunakan adalah **fail-fast**: file yang gagal mempertahankan konten aslinya, temporary file dibersihkan, file berikutnya tidak dicoba, dan hasil terstruktur `stage="restore"` dikembalikan. File yang sudah berhasil dipulihkan sebelumnya tetap terpulihkan.
- Symlink dan Windows reparse point/junction tidak diikuti: diabaikan saat koleksi file backup, ditolak saat verifikasi manifest, dan ditolak saat preflight/restore tujuan.
- File di luar manifest tidak disentuh atau dihapus.
- Dry-run tersedia untuk memeriksa apa yang akan dilakukan tanpa mengubah file target.

---

## 2. Pemisahan APP_ROOT dan DataRoot

### 2.1 APP_ROOT (Aplikasi)

| Aspek | Nilai |
|---|---|
| Definisi | `APP_ROOT = Path(__file__).resolve().parent.parent` — direktori parent dari `core/` (repository root) |
| Isi | `agent.py`, `requirements.txt`, `core/`, `modules/`, `config/`, file `*.ps1` |
| Dicadangkan oleh | `core/app_backup.py::create_backup()` |
| Dipulihkan oleh | `core/app_backup.py::rollback()` ke target eksternal/sintetik, bukan ke APP_ROOT aktif |
| Ditolak sebagai lokasi backup | Ya — `backup_root` sama dengan atau berada di dalam APP_ROOT akan raise `AppBackupSafetyError` |
| Ditolak sebagai target rollback | Ya — target sama dengan atau berada di dalam APP_ROOT menghasilkan `stage="safety_check"` |

### 2.2 DataRoot (Data Pengguna)

| Aspek | Nilai |
|---|---|
| Definisi | `AI_QA_DATA_DIR` environment variable; harus absolute path ke direktori yang ada dan dapat diakses |
| Isi | `projects/`, `evidence/`, `reports/`, `logs/`, dan lainnya |
| Dicadangkan oleh `app_backup.py` | **Tidak** — DataRoot tidak ditulis atau diubah |
| Dipulihkan oleh `app_backup.py` | **Tidak** |
| Validasi | `core.data_paths.get_data_root()` dipanggil untuk backup dan rollback; error missing/relative/inside-APP_ROOT/import failure ditangani fail-closed |
| Ditolak sebagai lokasi backup | Ya — `backup_root` sama dengan atau berada di dalam DataRoot akan raise `AppBackupSafetyError` sebelum `mkdir` |
| Ditolak sebagai target rollback | Ya — target sama dengan atau berada di dalam DataRoot menghasilkan `stage="safety_check"` |

Pemisahan ini bersifat sengaja. Jangan menggunakan prosedur ini untuk memulihkan data pengguna di DataRoot.

---

## 3. Kapan Rollback Diperlukan

Rollback aplikasi dapat dilakukan dalam situasi berikut:

1. **Versi aplikasi baru menyebabkan kesalahan** — setelah deploy versi baru, aplikasi tidak berfungsi sebagaimana mestinya.
2. **File aplikasi rusak atau terhapus** — file aplikasi utama (`agent.py`, `core/*.py`, `modules/*.py`) tidak lengkap atau rusak.
3. **Konfigurasi aplikasi salah** — file di `config/` atau `requirements.txt` menyebabkan kegagalan aplikasi.
4. **Sebelum perubahan besar** — sebagai langkah pencegahan sebelum melakukan perubahan signifikan pada kode aplikasi.

Rollback **tidak** digunakan untuk:
- Memulihkan data pengguna yang hilang di DataRoot.
- Mengembalikan versi aplikasi yang sangat lama (downgrade versi).
- Memulihkan file yang tidak termasuk dalam backup manifest.
- Menimpa repository/APP_ROOT aktif secara langsung.

---

## 4. Prasyarat dan Peringatan Keselamatan

### 4.1 Prasyarat

Sebelum menjalankan rollback, pastikan:

1. **Backup tersedia** — setidaknya satu backup aplikasi telah dibuat dengan `create_backup()` di lokasi di luar APP_ROOT dan DataRoot.
2. **AI_QA_DATA_DIR dikonfigurasi dengan valid** — environment variable harus menunjuk ke absolute path direktori yang ada, dapat diakses, dan berada di luar APP_ROOT. Jika tidak, backup dan rollback gagal secara fail-closed.
3. **Target rollback terpisah** — target harus direktori aplikasi eksternal/sintetik yang berada di luar APP_ROOT/repository aktif dan di luar DataRoot. Jangan menargetkan repository aktif.
4. **Aplikasi tidak sedang berjalan** — hindari menjalankan rollback saat aplikasi menggunakan file aplikasi yang akan dipulihkan, karena file yang sedang digunakan dapat gagal diganti.
5. **Hak akses cukup** — pengguna memiliki izin menulis ke direktori target rollback dan lokasi backup.
6. **Ruang disk cukup** — ruang untuk menyimpan pre-rollback backup tambahan dan temporary file restore.

### 4.2 Peringatan Keselamatan

| Risiko | Penanganan |
|---|---|
| File sedang digunakan oleh aplikasi | `os.replace()` dapat gagal. Restore fail-fast: file gagal mempertahankan konten asli, temporary file dibersihkan, file berikutnya tidak dicoba. Tutup aplikasi sebelum rollback. |
| File di luar manifest | Tidak akan disentuh atau dihapus oleh rollback. |
| Restore gagal di tengah | Atomicity hanya per file. File yang sudah dipulihkan tetap ada; file berikutnya tidak dicoba; file yang gagal mempertahankan konten aslinya. Gunakan pre-rollback backup untuk pemulihan. |
| DataRoot tidak disentuh | `app_backup.py` tidak menulis ke DataRoot. Lokasi backup di dalam DataRoot ditolak sebelum `mkdir`; target rollback di dalam DataRoot ditolak sebelum operasi tulis. |
| Symlink/junction/reparse point | Diabaikan saat koleksi file backup dan ditolak saat verifikasi serta preflight/restore tujuan. Path yang tidak aman tidak diikuti. |
| Pre-rollback folder tersisa | Folder `.pre-rollback-{backup_id}` dibuat di dalam target_root dan sengaja dipertahankan sebagai sarana pemulihan. |
| Manifest rusak atau berbahaya | Ditolak oleh `verify_backup()` sebelum file backup dibaca/di-hash atau target disentuh. |

---

## 5. Audit Lokasi Backup

`create_backup(backup_root: Path)` menerima parameter `backup_root` yang ditentukan oleh pemanggilan. Perhatikan hal berikut:

| Aspek | Nilai |
|---|---|
| Lokasi backup_root | Ditentukan oleh parameter `backup_root` saat `create_backup()` dipanggil. Tidak ada lokasi default. |
| Lokasi boleh di dalam APP_ROOT | **TIDAK** — `create_backup()` raise `AppBackupSafetyError` sebelum `mkdir` jika `backup_root` sama dengan atau berada di dalam APP_ROOT/repository. |
| Lokasi di dalam DataRoot | **TIDAK DIBENARKAN** — `create_backup()` raise `AppBackupSafetyError` sebelum `mkdir` jika `backup_root` sama dengan atau berada di dalam DataRoot. |
| Urutan pemeriksaan | Resolusi `backup_root`, pemeriksaan APP_ROOT, validasi DataRoot fail-closed, pemeriksaan DataRoot, pemeriksaan file/direktori, baru kemudian `mkdir`. Tidak ada direktori yang dibuat sebelum semua pemeriksaan lolos. |
| Format folder backup | Folder timestamped `app-YYYYMMDDTHHMMSSffffff` (microsecond) di dalam backup_root. Validator manifest menerima format 6 digit (`app-YYYYMMDDTHHMMSS`) untuk contoh yang mudah dibaca dan format 12 digit yang dihasilkan. |
| File manifest | `manifest.json` di dalam setiap folder backup. |
| Isi manifest | `backup_id`, `timestamp`, `app_root`, `git_revision`, `file_count`, dan `files` (setiap entry berisi `sha256` dan `size`). |

Pilih `backup_root` yang:
- Berada di luar APP_ROOT/repository dan di luar DataRoot.
- Memiliki ruang disk cukup untuk menyimpan file backup.
- Dapat diakses oleh aplikasi untuk menulis dan membaca.

---

## 6. Cara Memeriksa Manifest dan Integritas SHA-256

Sebelum melakukan rollback, verifikasi integritas backup menggunakan `core/app_backup.py::verify_backup(backup_dir)`.

Urutan pemeriksaan:
1. `manifest.json` ada, bukan symlink/reparse point, dan dapat dibaca sebagai JSON UTF-8 tanpa key duplikat.
2. Root manifest adalah dictionary; `backup_id` cocok dengan pola aman `app-YYYYMMDDTHHMMSS[ffffff]`; `files` adalah dictionary.
3. Setiap key path adalah string relatif POSIX yang aman: tidak kosong, tanpa karakter kontrol, tanpa `\` atau `:`, bukan absolute/drive-qualified/UNC, tanpa segmen `..`/`.`/kosong, tidak berakhir spasi/titik, dan ternormalisasi. Path duplikat secara casefold ditolak.
4. Setiap entry adalah dictionary dengan `sha256` berupa 64 karakter hex; field opsional `size` harus integer non-negatif (bukan boolean).
5. Semua path manifest di-resolve dan dipastikan tetap berada di dalam `backup_dir` sebelum file backup diperiksa atau di-hash. Manifest dengan path traversal/escape ditolak tanpa membaca file di luar backup.
6. Untuk setiap file valid: komponen symlink/reparse point ditolak, path hasil resolve harus tetap di dalam `backup_dir`, file harus ada, ukuran harus cocok jika `size` ada, dan SHA-256 harus cocok dengan manifest.

Contoh output verifikasi berhasil:
```json
{
  "valid": true,
  "errors": [],
  "file_count": 7,
  "verified_files": 7,
  "manifest": { ... }
}
```

Jika `valid` adalah `False`, **jangan** melakukan rollback. Periksa pesan error dan pilih backup yang berbeda.

---

## 7. Cara Menjalankan Dry-Run

Dry-run memeriksa apa yang akan dilakukan oleh rollback tanpa mengubah file apa pun. Dry-run tetap menjalankan pemeriksaan keamanan target (APP_ROOT/DataRoot), verifikasi manifest, dan preflight seluruh path sumber/tujuan, tetapi tidak membuat pre-rollback backup dan tidak menulis ke target.

```python
from core import app_backup
from pathlib import Path

# 1. Tentukan paths.
# Ganti dengan path yang sesuai di sistem Anda.
backup_dir = Path("C:/path/to/backup/app-20261216T120000")
target_root = Path("C:/path/to/target/app")

# 2. Verifikasi backup
verification = app_backup.verify_backup(backup_dir)
if not verification["valid"]:
    print(f"Backup tidak valid: {verification['errors']}")
    raise SystemExit(1)

# 3. Dry-run
dry_run_result = app_backup.rollback(backup_dir, target_root, dry_run=True)
if not dry_run_result["ok"]:
    print(f"Dry-run gagal: {dry_run_result['errors']}")
    raise SystemExit(1)
print(f"Dry-run akan memulihkan {len(dry_run_result['restored_files'])} file")
```

Periksa hasil:
- `result["ok"]` — harus `True`
- `result["dry_run"]` — harus `True`
- `result["restored_files"]` — daftar file yang akan dipulihkan
- `result["errors"]` — harus kosong (`[]`)
- `result["pre_backup_dir"]` — harus `None`
- `result["stage"]` — harus `"complete"`

Jika `ok` adalah `False`, jangan lanjutkan ke rollback sebenarnya. Periksa pesan error.

---

## 8. Cara Menjalankan Rollback

Setelah memverifikasi backup dan dry-run berhasil, jalankan rollback:

```python
from core import app_backup
from pathlib import Path

backup_dir = Path("C:/path/to/backup/app-20261216T120000")
target_root = Path("C:/path/to/target/app")

result = app_backup.rollback(backup_dir, target_root)
```

### Langkah-langkah internal rollback:

1. **Resolusi dan pemeriksaan keamanan target** — `backup_dir` dan `target_root` di-resolve. Target ditolak (`stage="safety_check"`) jika sama dengan atau berada di dalam APP_ROOT/repository aktif, atau sama dengan/berada di dalam DataRoot. Konfigurasi DataRoot wajib valid dan fail-closed. Target yang ada tetapi bukan direktori ditolak.
2. **Verifikasi backup** — `verify_backup()` memvalidasi manifest dan path sebelum membaca/menghash file. Kegagalan menghasilkan `stage="verify_backup"` tanpa menyentuh target.
3. **Preflight path restore** — seluruh path sumber di backup dan path tujuan di target divalidasi sebelum operasi tulis apa pun: symlink/reparse point ditolak, path harus contained, file sumber harus ada, dan tujuan tidak boleh berupa direktori. Kegagalan menghasilkan `stage="restore"` tanpa membuat pre-rollback backup atau mengubah target.
4. **Pre-rollback backup** — kecuali dry-run, state aplikasi target saat ini dicadangkan ke `.pre-rollback-{backup_id}` langsung di bawah `target_root`. `backup_id` sudah tervalidasi; lokasi pre-rollback ditolak jika sudah ada atau berupa reparse point. Kegagalan pembuatan/penyalinan dibersihkan dan dikembalikan sebagai `stage="pre_backup"` tanpa mengubah file target.
5. **Restore setiap file secara atomik per file** — salin ke temporary file unik di direktori tujuan, `flush`/`fsync`, verifikasi SHA-256 temporary file terhadap manifest, lalu `os.replace()` ke tujuan. Pada kegagalan pertama, restore berhenti (fail-fast), file yang gagal mempertahankan konten aslinya, temporary file dibersihkan, dan hasil terstruktur `stage="restore"` dikembalikan. File berikutnya tidak dicoba; file yang sudah berhasil dipulihkan sebelumnya tetap terpulihkan.
6. **Hasil** — mengembalikan `ok`, `errors`, `restored_files`, `dry_run`, `pre_backup_dir`, `manifest_backup_id`, dan `stage` (`safety_check`, `verify_backup`, `pre_backup`, `restore`, atau `complete`).

### Contoh hasil rollback berhasil:
```json
{
  "ok": true,
  "errors": [],
  "restored_files": [
    "agent.py",
    "requirements.txt",
    "setup.ps1",
    "core/data_paths.py",
    "core/document_manager.py",
    "modules/documentation_generator.py",
    "config/project_template.json"
  ],
  "dry_run": false,
  "pre_backup_dir": "C:/path/to/target/app/.pre-rollback-app-20261216T120000",
  "manifest_backup_id": "app-20261216T120000",
  "stage": "complete"
}
```

---

## 9. Cara Memverifikasi Hasil Restore

Setelah rollback selesai, verifikasi:

1. **Setiap file yang dipulihkan memiliki SHA-256 yang cocok dengan manifest** — periksa `result["ok"]`, `result["stage"]`, `result["errors"]`, dan `result["restored_files"]` dari hasil `rollback()`. Untuk pemeriksaan tambahan, verifikasi manual SHA-256 setiap file pada `target_root`. Fungsi `verify_backup(backup_dir)` hanya memverifikasi integritas backup **sebelum** restore, bukan hasil restore pada `target_root`.
2. **File kunci aplikasi ada dan dapat dibaca** — `agent.py`, `requirements.txt`, `core/data_paths.py`, `modules/documentation_generator.py`, `config/project_template.json`.
3. **File di luar manifest tidak terubah** — file tambahan yang tidak ada dalam manifest harus tetap utuh.
4. **Pre-rollback backup ada** — folder `.pre-rollback-{backup_id}` di dalam target_root berisi state sebelum rollback (untuk rollback non-dry-run yang berhasil atau gagal setelah pre-rollback dibuat).

Jika SHA-256 tidak cocok saat penyalinan temporary file, `os.replace()` tidak dijalankan; file tujuan mempertahankan konten aslinya, temporary file dibersihkan, dan `result["ok"]` bernilai `False` dengan `stage="restore"`. Periksa `result["errors"]` dan gunakan pre-rollback backup untuk pemulihan bila diperlukan.

---

## 10. Cara Menangani Rollback Gagal atau Terhenti

| Skenario | Tanggung Jawab |
|---|---|
| Manifest rusak/tidak valid | Rollback ditolak pada `stage="verify_backup"`, target tidak disentuh. Pilih backup lain. |
| File backup hilang | Rollback ditolak pada `stage="verify_backup"`, target tidak disentuh. Pilih backup lain. |
| SHA-256 backup tidak cocok | Rollback ditolak pada `stage="verify_backup"`, target tidak disentuh. Pilih backup lain. |
| Path traversal/absolute/drive/UNC/manifest escape | Ditolak sebelum file di luar backup dibaca/di-hash; target tidak disentuh. |
| Target adalah APP_ROOT/repository aktif | Rollback ditolak pada `stage="safety_check"`, target tidak disentuh. |
| Target adalah DataRoot | Rollback ditolak pada `stage="safety_check"`, target tidak disentuh. |
| DataRoot hilang/relatif/tidak dapat diakses/tidak valid/gagal diimpor | Backup/rollback fail-closed. `create_backup()` raise `AppBackupSafetyError` sebelum `mkdir`; rollback mengembalikan `stage="safety_check"` tanpa menulis. |
| Tujuan restore symlink/reparse point atau direktori | Ditolak pada preflight `stage="restore"` sebelum pre-rollback backup dan tanpa menulis target. |
| Disk penuh/salinan sementara gagal/checksum temporary tidak cocok/file tujuan terkunci/read-only/`os.replace()` gagal | Restore fail-fast: file yang gagal mempertahankan konten aslinya, temporary file dibersihkan, file berikutnya tidak dicoba, hasil `stage="restore"` terstruktur. File yang sudah dipulihkan sebelumnya tetap ada. |
| Pre-rollback gagal dibuat/disalin | Rollback ditolak pada `stage="pre_backup"`, file target tidak diubah, partial pre-rollback dibersihkan bila memungkinkan. |
| Proses terhenti di tengah | Atomicity hanya per file: file yang sudah di-`os.replace()` tetap terpulihkan, file yang belum tidak tersentuh. Temporary file dapat tertinggal jika proses dihentikan paksa. |

Jika rollback gagal setelah pre-rollback backup dibuat, gunakan folder `.pre-rollback-{backup_id}` di dalam target_root untuk memulihkan state sebelum rollback sesuai Section 13.

---

## 11. Lokasi Backup dan Bukti/Log

| Item | Lokasi |
|---|---|
| Folder backup | Ditentukan oleh parameter `backup_root` saat `create_backup()` dipanggil. Harus di luar APP_ROOT/repository dan di luar DataRoot. |
| Manifest | `manifest.json` di dalam setiap folder backup. |
| Pre-rollback backup | `.pre-rollback-{backup_id}` di dalam target_root. |
| Log error | Dicetak ke stdout/stderr saat pemanggilan fungsi. Tidak ada file log terpisah. |
| Bukti pemulihan | Hasil `result` dari fungsi `rollback()` berisi daftar file yang dipulihkan, error, stage, dan lokasi pre-rollback. |

---

## 12. Batasan Prosedur

| Aspek | Keterangan |
|---|---|
| Hanya kode aplikasi | Prosedur ini hanya mencakup kode aplikasi (`APP_ROOT`), bukan DataRoot. |
| Target bukan APP_ROOT aktif | Rollback tidak dapat menargetkan APP_ROOT/repository aktif atau DataRoot; gunakan salinan aplikasi eksternal/sintetik yang terpisah. |
| Tidak ada application downgrade | Tidak ada mekanisme untuk menginstal versi aplikasi lama. `git_revision` hanya dicatat di manifest, tidak digunakan untuk checkout versi lama. |
| Tidak ada atomicity untuk seluruh operasi | Setiap file dipulihkan secara atomik per file (temporary file + verifikasi SHA-256 + `os.replace()`), tetapi seluruh operasi restore tidak bersifat atomic. Jika gagal atau proses terhenti di tengah, beberapa file mungkin telah dipulihkan dan beberapa belum. |
| File yang sedang digunakan | `os.replace()` dapat gagal jika file dibuka oleh proses lain. Restore fail-fast dan file yang gagal mempertahankan konten aslinya. Tutup aplikasi sebelum rollback. |
| Symlink/reparse point | Diabaikan saat koleksi backup dan ditolak saat verifikasi/restore. Pengujian host bergantung pada kemampuan host membuat junction/symlink; jika host tidak mendukung, tes terkait di-skip dan keterbatasan host dicatat. |
| Temporary file saat proses dihentikan paksa | Pembersihan temporary file berjalan pada penanganan exception normal; penghentian paksa proses dapat meninggalkan file `.*.tmp` di direktori tujuan. |
| Tidak ada CLI | Tidak ada command-line interface. Semua operasi dilakukan melalui pemanggilan fungsi Python. |
| Tidak ada DataRoot backup | DataRoot tidak dicadangkan atau dipulihkan oleh mekanisme ini. |

---

## 13. Pemulihan dari Pre-Rollback Backup

Gunakan langkah berikut jika rollback gagal setelah pre-rollback backup dibuat atau jika operator perlu mengembalikan target ke state sebelum rollback. Prosedur ini tidak mengubah DataRoot dan tidak boleh menargetkan APP_ROOT/repository aktif.

1. **Hentikan aplikasi** yang mungkin menggunakan file pada target.
2. **Periksa hasil rollback** — catat `stage`, `errors`, `restored_files`, dan `pre_backup_dir`. Pastikan `pre_backup_dir` berada langsung di bawah `target_root` dan bukan symlink/reparse point.
3. **Pastikan target aman** — `target_root` harus berada di luar APP_ROOT/repository aktif dan di luar DataRoot. Jangan menyalin pre-rollback ke APP_ROOT aktif atau DataRoot.
4. **Inventarisasi file** — bandingkan file dalam `pre_backup_dir` dengan file yang telah dipulihkan. Pre-rollback hanya berisi file aplikasi yang dikumpulkan dengan aturan include/exclude yang sama; `.venv`, `logs`, `__pycache__`, dan file di luar cakupan tidak pernah diubah oleh rollback.
5. **Salin kembali secara manual** — untuk setiap file yang ada di pre-rollback, salin ke path relatif yang sama di `target_root` setelah memverifikasi path tersebut tidak keluar dari target. Untuk file manifest yang sebelumnya tidak ada di target dan baru dibuat oleh rollback, hapus file tersebut hanya setelah dikonfirmasi tidak ada di pre-rollback dan memang bukan file non-manifest yang dilindungi.
6. **Verifikasi hasil** — hitung SHA-256 file hasil pemulihan dan bandingkan dengan pre-rollback. Perbaiki error sebelum menjalankan aplikasi.
7. **Verifikasi ulang backup** — sebelum mencoba rollback lagi, jalankan `verify_backup()` dan `rollback(..., dry_run=True)` terhadap backup yang dipilih.

---

## 14. Checklist Sebelum Rollback

- [ ] `AI_QA_DATA_DIR` dikonfigurasi sebagai absolute path ke direktori yang ada, dapat diakses, dan berada di luar APP_ROOT.
- [ ] Lokasi backup berada di luar APP_ROOT/repository dan di luar DataRoot.
- [ ] Backup tersedia — `list_backups()` mengembalikan setidaknya satu backup valid.
- [ ] Backup berasal dari sumber yang benar — `app_root` dalam manifest adalah sumber backup; target rollback adalah salinan aplikasi eksternal/sintetik yang terpisah.
- [ ] Backup diverifikasi — `verify_backup()` mengembalikan `valid: True`.
- [ ] Target rollback berada di luar APP_ROOT/repository aktif dan di luar DataRoot.
- [ ] Aplikasi tidak sedang berjalan — tidak ada proses yang menggunakan file aplikasi yang akan dipulihkan.
- [ ] Ruang disk cukup — untuk pre-rollback backup dan temporary file restore.
- [ ] Hak akses cukup — pengguna dapat menulis ke target_root.

---

## 15. Checklist Sesudah Rollback

- [ ] `result["ok"]` adalah `True`.
- [ ] `result["stage"]` adalah `"complete"`.
- [ ] `result["errors"]` kosong (`[]`).
- [ ] Setiap file kunci aplikasi ada dan dapat dibaca.
- [ ] SHA-256 setiap file yang dipulihkan cocok dengan manifest.
- [ ] File non-manifest tidak terubah.
- [ ] `.pre-rollback-{backup_id}` ada di dalam target_root.
- [ ] Aplikasi dapat diimpor atau dijalankan tanpa error (jika berlaku).

---

## 16. Contoh Penggunaan (Contoh Kode)

Contoh berikut menunjukkan cara menjalankan verifikasi, dry-run, rollback, dan verifikasi hasil restore. Semua operasi dilakukan melalui API publik `core/app_backup`. Tidak ada fungsi internal (misalnya `_sha256_file()`) yang dipanggil. Contoh ini ditulis untuk pengguna Windows dan harus disesuaikan dengan path pada sistem Anda.

```python
import hashlib
from pathlib import Path

from core import app_backup
from core.data_paths import get_data_root


def compute_sha256(path: Path) -> str:
    """Hitung SHA-256 file secara streaming.

    Ini adalah fungsi bantu lokal untuk contoh ini, bukan fungsi internal
    dari modul app_backup.
    """
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


# 1. Tentukan paths (ganti dengan path yang sesuai di sistem Anda).
#    Jalankan contoh ini dari direktori kerja yang berisi paket `core/`
#    (repository root), dan aktifkan virtual environment yang sesuai jika ada.
#    backup_root harus di luar APP_ROOT/repository dan DataRoot.
#    target_root adalah salinan aplikasi eksternal/sintetik, BUKAN APP_ROOT aktif.
backup_root = Path("C:/path/to/backups")       # folder induk yang berisi backup
target_root = Path("C:/path/to/target/app")    # target restore eksternal/sintetik

# 2. Pastikan target tidak menunjuk APP_ROOT aktif atau DataRoot.
active_app_root = app_backup.APP_ROOT.resolve()
data_root = get_data_root().resolve()
resolved_target = target_root.resolve()
if resolved_target == active_app_root or active_app_root in resolved_target.parents:
    print("Target rollback tidak boleh APP_ROOT/repository aktif.")
    raise SystemExit(1)
if resolved_target == data_root or data_root in resolved_target.parents:
    print("Target rollback tidak boleh berada di dalam DataRoot.")
    raise SystemExit(1)

# 3. Lihat daftar backup yang tersedia melalui API publik.
backups = app_backup.list_backups(backup_root)
if not backups:
    print("Tidak ada backup yang tersedia di backup_root.")
    raise SystemExit(1)

for b in backups:
    print(f"{b['backup_id']} | file={b['file_count']} | path={b['path']}")

# Pilih backup yang akan digunakan (contoh: backup terbaru dalam daftar).
selected = backups[-1]
backup_dir = Path(selected["path"])

# 4. Verifikasi integritas backup SEBELUM restore.
#    Catatan: verify_backup() memverifikasi backup, bukan hasil restore target_root.
verification = app_backup.verify_backup(backup_dir)
if not verification["valid"]:
    print(f"Backup tidak valid: {verification['errors']}")
    raise SystemExit(1)
print(
    f"Backup valid: {verification['verified_files']}/{verification['file_count']} file terverifikasi."
)

# 5. Dry-run: lihat apa yang akan dipulihkan tanpa mengubah file apa pun.
dry_run_result = app_backup.rollback(backup_dir, target_root, dry_run=True)
if not dry_run_result["ok"]:
    print(f"Dry-run gagal: {dry_run_result['errors']}")
    raise SystemExit(1)
print(f"Dry-run akan memulihkan {len(dry_run_result['restored_files'])} file.")

# 6. Rollback (tindakan eksplisit, tidak otomatis saat dokumentasi dibaca).
result = app_backup.rollback(backup_dir, target_root)

# 7. Verifikasi hasil restore menggunakan kembalian rollback().
if not result["ok"]:
    print(f"Rollback gagal: {result['errors']}")
    raise SystemExit(1)
if result["stage"] != "complete":
    print(f"Rollback tidak selesai (stage={result['stage']}).")
    raise SystemExit(1)
if result["errors"]:
    print(f"Peringatan: terdapat error saat restore: {result['errors']}")
    raise SystemExit(1)

# Verifikasi SHA-256 setiap file yang dipulihkan terhadap target_root.
# verify_backup() hanya memverifikasi backup, bukan hasil restore pada target_root.
all_match = True
for rel in result["restored_files"]:
    fpath = target_root / rel
    if not fpath.is_file():
        print(f"File hilang setelah restore: {rel}")
        all_match = False
        continue
    actual_sha = compute_sha256(fpath)
    expected_sha = verification["manifest"]["files"][rel]["sha256"]
    if actual_sha != expected_sha:
        print(f"SHA-256 tidak cocok: {rel}")
        all_match = False

if not all_match:
    print("Beberapa file tidak cocok setelah restore.")
    raise SystemExit(1)

print(f"Rollback selesai: {len(result['restored_files'])} file dipulihkan dan diverifikasi.")
```

**Catatan penting:**
- `backup_root` dan `target_root` harus diganti dengan path yang sesuai di sistem Anda.
- `backup_root` harus berada di luar APP_ROOT/repository dan di luar DataRoot.
- `target_root` harus merupakan salinan aplikasi eksternal/sintetik yang berada di luar APP_ROOT/repository aktif dan di luar DataRoot, bukan APP_ROOT aktif.
- Fungsi `verify_backup(backup_dir)` memverifikasi backup, **bukan** hasil restore pada `target_root`. Untuk memverifikasi hasil restore, periksa `result["ok"]`, `result["stage"]`, `result["errors"]`, `result["restored_files"]` dari `rollback()`, atau lakukan verifikasi SHA-256 manual pada file di `target_root`.
- Semua operasi tulis terjadi di `backup_root` dan `target_root` yang Anda tentukan. Pastikan direktori tersebut berada di luar DataRoot produksi.

---

## 17. Referensi

- `core/app_backup.py` — implementasi aplikasi backup dan rollback.
- `tests/test_app_backup.py` — 75 tes behavioral untuk backup dan rollback.
- `tests/test_rollback_runtime.py` — 14 tes integrasi rollback pada synthetic application root.
- `docs/V1_RELEASE_ACCEPTANCE_CRITERIA.md` — Section 3.4 (V1-C4.3), Section 5, Section 6.
- `docs/AI_QA_ASSISTANT_CHECKPOINT_C4_3_ROLLBACK_SOURCE_SAFETY_REVIEW_20261217.md` — audit keamanan sumber rollback C4.3.
- `docs/AI_QA_ASSISTANT_CHECKPOINT_C4_3_ROLLBACK_SOURCE_REMEDIATION_VERIFICATION_20261217.md` — laporan remediasi dan verifikasi C4.3.
- `docs/AI_QA_ASSISTANT_CHECKPOINT_V1_C4_3_ROLLBACK_INSPECTION_DESIGN_20261216.md` — inspeksi desain rollback.
- `docs/AI_QA_ASSISTANT_CHECKPOINT_V1_C4_3_RESTORE_SAFETY_DESIGN_REVIEW_20261216.md` — review desain keamanan restore.
- `docs/AI_QA_ASSISTANT_CHECKPOINT_V1_C4_3_RUNTIME_ROLLBACK_TEST_ISOLATION_REMEDIATION_20261216.md` — remediasi isolasi tes rollback runtime.
- `docs/AI_QA_ASSISTANT_CHECKPOINT_V1_C4_3_RUNTIME_ROLLBACK_TEST_20261216.md` — hasil eksekusi tes rollback runtime.
- `docs/AI_QA_ASSISTANT_CHECKPOINT_V1_C4_3_ROLLBACK_PROCEDURE_DOCUMENTATION_REVIEW_20261216.md` — review dokumentasi prosedur rollback.