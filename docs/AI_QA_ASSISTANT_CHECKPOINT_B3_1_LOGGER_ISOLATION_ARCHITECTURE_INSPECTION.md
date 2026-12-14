# AI QA Assistant — Checkpoint B3.1 Logger Isolation Architecture Inspection & Threat Assessment

**Dokumen:** `docs/AI_QA_ASSISTANT_CHECKPOINT_B3_1_LOGGER_ISOLATION_ARCHITECTURE_INSPECTION.md`  
**Repository:** `D:\Badrun\Projects\AI-QA-Assistant`  
**DataRoot:** `D:\Badrun\Projects/tmp` (dilindungi, tidak diubah)  
**Tanggal dan waktu:** 13 Desember 2026, Minggu (Asia/Jakarta, UTC+7)  
**Fase dan tugas aktif:** Fase B3.1 — Logger Isolation Architecture Inspection & Threat Assessment  
**Status:** COMPLETE (inspeksi dan desain saja, tidak ada implementasi)  
**Protokol:** OpenCode Working Protocol v1.1  
**Terkait:** `docs/AI_QA_ASSISTANT_CHECKPOINT_B1_2_LOGGER_BUG_REMEDIATION.md`, `docs/AI_QA_ASSISTANT_CHECKPOINT_B2_1_CLIENT_ISOLATION_ARCHITECTURE_INSPECTION.md` s.d. `B2_6_CLIENT_ISOLATION_FINAL_VERIFICATION.md`, `docs/AI_QA_ASSISTANT_EXECUTION_ROADMAP.md` (definisi B3)

---

## 1. Audit Awal

### 1.1 Git State

| Pemeriksaan | Nilai |
|---|---|
| Branch | `master` |
| HEAD | `64bee88a1b8acd5a8d6013a8c55385a1cd416a98` |
| origin/master | `c99a7fb9dff519c6e15f6f4d65bc8e50280f8423` |
| Working tree | Perubahan B1.2-B2.6 — tidak ada perubahan baru di B3.1 |
| `git diff --check` | Bersih (exit 0) |
| Commit / push | Tidak ada |

### 1.2 File yang Diperiksa

| File | Status |
|---|---|
| `core/logger.py` | Dibaca utuh (346 baris) |
| `core/security.py` | Dibaca utuh (166 baris) |
| `core/data_paths.py` | Dibaca (untuk `DATA_ROOT`, `PROJECTS_DIR`, `SYSTEM_LOG_DIR`) |
| `core/client_registry.py` | Dibaca (untuk validasi `client_id` dan status klien) |
| `core/project_manager.py` | Dibaca (untuk `get_project`, `resolve_project_directory`) |
| `tests/test_logger_security.py` | Dibaca utuh (6 test) |
| `tests/test_logger_exception.py` | Dibaca utuh (9 test) |
| `tests/test_security_behavioral.py` | Dibaca utuh (sanitization behavioral) |
| `tests/test_b2_2_client_isolation_foundation.py` | Dibaca (logger fail-closed) |
| `tests/test_b2_3_client_isolation_runtime.py` | Dibaca (logger client namespace) |
| `docs/AI_QA_ASSISTANT_CHECKPOINT_B1_2_LOGGER_BUG_REMEDIATION.md` | Dibaca (remediasi B1.2) |
| `docs/AI_QA_ASSISTANT_CHECKPOINT_B2_6_CLIENT_ISOLATION_FINAL_VERIFICATION.md` | Dibaca (audit final B2) |

### 1.3 File yang Sengaja Tidak Diubah

Tidak ada source code yang diubah dalam B3.1. Hanya dokumentasi inspeksi yang dibuat baru.

---

## 2. Arsitektur Logger Saat Ini

### 2.1 Komponen Logger

| Komponen | Lokasi | Peran |
|---|---|---|
| `write_log()` | `core/logger.py:145` | Menulis System Log ke `SYSTEM_LOG_DIR` |
| `write_project_log()` | `core/logger.py:188` | Menulis Project Log ke `logs/` di dalam direktori project |
| `log_info/warning/error()` | `core/logger.py:255-271` | Wrapper untuk `write_log()` (System Log) |
| `project_log_info/warning/error()` | `core/logger.py:299-318` | Wrapper untuk `write_project_log()` (Project Log) |
| `log_exception()` | `core/logger.py:274` | Menulis exception ke System Log dengan traceback |
| `project_log_exception()` | `core/logger.py:321` | Menulis exception ke Project Log dengan traceback |
| `_get_log_path()` | `core/logger.py:79` | Menentukan file log harian dengan rotasi ukuran (5 MB) |
| `_write_record()` | `core/logger.py:106` | Menulis satu catatan dengan sanitasi dan file lock |
| `_get_client_log_dir()` | `core/logger.py:62` | Resolusi direktori log berdasarkan `client_id` |
| `sanitize_text()` | `core/logger.py:48` | Delegasi ke `core.security.sanitize_text()` |
| `sanitize_url()` | `core/security.py:44` | Menyamarkan URL dengan parameter sensitif dan fragment |
| `get_client()` | `core/client_registry.py:124` | Validasi klien terdaftar dan active (fail-closed) |
| `resolve_project_directory()` | `core/path_safety.py:18` | Penghalang symlink/junction/traversal |

### 2.2 Lokasi Log

| Jenis Log | Lokasi (Legacy, client_id=None) | Lokasi (Multi-client, client_id diset) |
|---|---|---|
| System Log | `SYSTEM_LOG_DIR` = `DATA_ROOT/logs/` | Sama (shared, tidak ada namespace klien) |
| Project Log | `PROJECTS_DIR/<project_id>/logs/` | `clients/<client_id>/projects/<project_id>/logs/` |

### 2.3 Alur Penulisan Log

```
Pemanggil (agent.py / modul)
    └─ write_log() / write_project_log()
         └─ _write_record()
              ├─ sanitize_sensitive_text(content)  [sanitasi]
              ├─ _get_log_path(folder, prefix, size)  [rotasi 5 MB]
              ├─ _WRITE_LOCK  [thread safety]
              └─ tulis ke file project_log_YYYY-MM-DD.txt / system_log_YYYY-MM-DD.txt
```

---

## 3. Pemisahan Namespace (Client Isolation)

### 3.1 Tiga Tingkat Pemisahan

| Tingkat | Lokasi | `client_id` | Isolasi |
|---|---|---|---|
| System Log | `DATA_ROOT/logs/` | Tidak ada (shared) | Tidak terisolasi — semua klien berbagi satu berkas log sistem |
| Project Log Legacy | `DATA_ROOT/projects/<project_id>/logs/` | `None` (eksplisit legacy) | Terisolasi per project, tetapi semua dalam satu namespace legacy |
| Project Log Multi-client | `DATA_ROOT/clients/<client_id>/projects/<project_id>/logs/` | Diisi | Terisolasi per klien dan per project |

### 3.2 Validasi `client_id` di Logger

`_get_client_log_dir()` (baris 62-76):
- `client_id=None` → mengembalikan `PROJECTS_DIR` (legacy mode, eksplisit)
- `client_id` disediakan → memanggil `get_client(client_id)` dari `core.client_registry`
  - Jika klien tidak terdaftar → `FileNotFoundError` (fail-closed)
  - Jika klien suspended → `ValueError` (fail-closed)
  - Jika klien active → mengembalikan `get_projects_dir(client_id)` → `clients/<client_id>/projects/`

**Tidak ada fallback diam ke legacy.** Jika `client_id` eksplisit diberikan tetapi klien tidak valid/tidak terdaftar/suspended, operasi ditolak.

### 3.3 Project Ownership

`write_project_log()` memanggil `resolve_project_directory(projects_dir, project_id, require_exists=False)` setelah mendapatkan `projects_dir` dari `_get_client_log_dir(client_id)`. Ini memastikan:
- Project ID valid (format `[A-Za-z0-9_-]{1,64}`)
- Project berada dalam direktori proyek yang diizinkan (tidak ada traversal)
- Project tidak perlu sudah ada (`require_exists=False` karena log dapat ditulis sebelum project folder dibuat)

Namun, **tidak ada verifikasi ownership project terhadap client_id di dalam `write_project_log()`**. `get_project(project_id, client_id=client_id)` **tidak dipanggil** di `write_project_log()`. Artinya:
- Jika `client_id="alpha"` dan project `"PROJ"` ada di namespace beta, `write_project_log("PROJ", ..., client_id="alpha")` masih akan menulis ke `clients/alpha/projects/PROJ/logs/` (folder dibuat jika belum ada), meskipun project tersebut sebenarnya milik beta.
- Hal ini adalah **kemungkinan kebocoran namespace** karena tidak ada pemeriksaan kepemilikan project terhadap client.

---

## 4. Threat Assessment

### 4.1 Temuan Utama

| ID | Temukan | Lokasi | Risiko | Severity |
|---|---|---|---|---|
| L1 | Tidak ada verifikasi ownership project di `write_project_log()` | `core/logger.py:188-252` | Klien A dapat menulis log ke project milik klien B jika mengetahui project ID | MEDIUM |
| L2 | System log (`write_log()`) shared tanpa namespace klien | `core/logger.py:145-185` | Semua klien berbagi satu berkas log sistem; Client ID, project ID, URL internal dapat muncul di log bersama | MEDIUM |
| L3 | Traceback/exception dapat mencakup credential dan sensitive data | `core/logger.py:274-296, 321-346` | `traceback.format_exception()` ditulis ke dalam `DETAIL TEKNIS`; meskipun melalui `sanitize_text`, beberapa bentuk credential (opaque token, nested dict, URL fragment) mungkin tidak terdeteksi | HIGH |
| L4 | `sanitize_text()` tidak menjamin deteksi seluruh rahasia | `core/security.py:121-165` | URL fragment (opaque token), token tanpa nama field, credential dalam nested exception yang tidak pola key=value, credential yang ditulis melalui system log langsung | HIGH |
| L5 | `_get_client_log_dir` fail-closed sudah benar, tetapi tidak ada verifikasi ownership project | `core/logger.py:62-76` | Klien suspended/tidak terdaftar ditolak, tetapi project ownership tidak dicek | MEDIUM |

### 4.2 Detail Threat: System Log

System log (`write_log()`) ditulis ke `SYSTEM_LOG_DIR` = `DATA_ROOT/logs/` tanpa `client_id`. Berikut data yang dapat muncul dalam system log:

| Data | Ada dalam System Log? | Risiko | Tindakan |
|---|---|---|---|
| Aktivitas umum (mis. "Memeriksa konfigurasi template") | Ya | Rendah | Tidak perlu tindakan |
| Project ID | Ya (jika disertakan dalam explanation) | Rendah-Medium | Tidak sensitif secara sendiri |
| Client ID | Ya (jika disengaja dalam explanation) | Medium | Jangan mencatat client ID dalam system log kecuali diperlukan |
| URL internal klien | Ya (jika disengaja) | Medium | Gunakan `sanitize_url()` sebelum logging |
| Exception payload / traceback | Ya (lewat `log_exception()`) | HIGH | Harus melalui `sanitize_text()`; tetap ada risiko opaque token |
| File path sensitif | Ya (jika disengaja) | Medium | Jangan mencatat path absolut sensitif |
| Credential / token | Ya (jika disengaja dalam explanation atau exception) | HIGH | Harus ditangani oleh `sanitize_text()`; namun opaque token dalam fragment tidak terdeteksi |

**Kesimpulan:** System log adalah tempat yang paling berisiko karena shared antar klien dan dapat mencakup exception payload yang mengandung traceback dengan credential.

### 4.3 Detail Threat: Sanitasi Teks

`sanitize_text()` (di `core/security.py:121`) menggunakan pola berikut:
- `SENSITIVE_HEADER_PATTERN`: Cookie, Set-Cookie, Authorization, Proxy-Authorization
- `URL_CREDENTIAL_PATTERN`: `user:pass@host` dalam URL
- `AUTH_TOKEN_PATTERN`: Bearer, Basic token
- `JWT_PATTERN`: JWT-shaped token
- `URL_SECRET_PATTERN`: Query parameter sensitif (`password`, `token`, `secret`, dll.)
- `KEY_VALUE_PATTERN`: `key=value` atau `key:value` untuk kunci sensitif

**Keterbatasan sanitasi (dokumentasi dalam code):**
1. **URL fragments tidak diparsing.** Token opaque dalam fragment (`#opaque_token_xxx`) tidak terdeteksi oleh `sanitize_text`. Hanya JWT-shaped fragment yang tertangkap oleh `JWT_PATTERN`.
2. **Token tanpa nama field.** Arbitrary token yang tidak dalam pola `key=value` atau header tidak terdeteksi.
3. **Credential dalam nested exception.** Jika exception message adalah string mentah yang mengandung credential dalam bentuk JSON nested, pola key-value mungkin tidak cocok jika struktur tidak konvensional.
4. **Credential dalam URL URL-encoded.** Token yang di-URL-encode mungkin tidak cocok pola.
5. **System log tanpa sanitasi URL terstruktur.** `sanitize_url()` tidak dipanggil secara otomatis di `write_log()`; caller harus menyanitasi URL sebelum logging.

---

## 5. Sensitive Data Sanitization Coverage

| Jenis Sensitif | Pola Deteksi | Terjadi dalam System Log? | Terjadi dalam Project Log? | Status |
|---|---|---|---|---|
| Password (`password=xxx`) | KEY_VALUE_PATTERN | Ya (jika dicatat) | Ya | Terdeteksi |
| Access Token (`access_token=xxx`) | KEY_VALUE_PATTERN | Ya | Ya | Terdeteksi |
| Refresh Token (`refresh_token=xxx`) | KEY_VALUE_PATTERN | Ya | Ya | Terdeteksi |
| API Key (`api_key=xxx`) | KEY_VALUE_PATTERN | Ya | Ya | Terdeteksi |
| Bearer Token (`Bearer xxx`) | AUTH_TOKEN_PATTERN | Ya | Ya | Terdeteksi |
| Cookie (`Cookie: sessionid=xxx`) | SENSITIVE_HEADER_PATTERN | Ya | Ya | Terdeteksi |
| Session ID (`sessionid=xxx`) | KEY_VALUE_PATTERN | Ya | Ya | Terdeteksi |
| Authorization Header | SENSITIVE_HEADER_PATTERN | Ya | Ya | Terdeteksi |
| URL Query Parameter (`?token=xxx`) | URL_SECRET_PATTERN / sanitize_url | Hanya jika melalui `sanitize_url()` | Hanya jika melalui `sanitize_url()` | Terbatas |
| URL Fragment (`#opaque_token_xxx`) | Tidak terdeteksi (kecuali JWT-shaped) | Tidak terdeteksi | Tidak terdeteksi | LIMITASI |
| Opaque Token (tanpa nama field) | Tidak terdeteksi | Tidak terdeteksi | Tidak terdeteksi | LIMITASI |
| Credential dalam Nested Exception | Tergantung pola string | Tidak terjamin | Tidak terjamin | LIMITASI |
| Database Connection String | KEY_VALUE_PATTERN (jika `password=xxx`) | Ya (jika dicatat) | Ya | Terdeteksi |

**Kesimpulan:** Sanitasi menangani pola umum (key=value, header, Bearer, JWT) dengan baik, tetapi tidak dapat menjamin deteksi seluruh rahasia, terutama opaque token dalam fragment dan credential dalam format non-konvensional.

---

## 6. Existing Test Coverage

### 6.1 Test yang Ada

| File Test | Jumlah Test | Cakupan |
|---|---|---|
| `tests/test_logger_security.py` | 6 | System log redact password/token/URL; sanitization failure; sanitize_text delegation |
| `tests/test_logger_exception.py` | 9 | log_exception / project_log_exception write technical details, sanitize sensitive data, invalid project ID rejected, authorization header sanitized, idempotency |
| `tests/test_security_behavioral.py` | Bagian dari 30 test | Password, access token, authorization header, cookie, sensitive URL query, exception traceback sanitized, opaque fragment limitation |
| `tests/test_b2_2_client_isolation_foundation.py` | Bagian dari 20 | Logger writes to client namespace; logger rejects suspended client |
| `tests/test_b2_3_client_isolation_runtime.py` | Bagian dari 28 | Project log in client namespace; logger rejects invalid/suspended client |
| `tests/test_b2_4_cli_operational_verification.py` | Bagian dari 27 | (Tidak ada tes logger spesifik) |
| `tests/test_b2_5_document_viewer_path_safety.py` | Bagian dari 15 | (Tidak ada tes logger spesifik) |
| `tests/test_b2_6_client_isolation_final_verification.py` | Bagian dari (B2.6) | (Tidak ada tes logger spesifik) |

### 6.2 Perilaku yang Sudah Diuji

| Perilaku | Teruji? | File Test |
|---|---|---|
| System log redact password | Ya | test_logger_security, test_security_behavioral |
| Project log redact token | Ya | test_logger_security |
| URL query parameter redacted | Ya | test_security_behavioral |
| Exception traceback sanitized | Ya | test_logger_exception, test_security_behavioral |
| Invalid project ID rejected | Ya | test_logger_exception |
| Authorization header redacted | Ya | test_logger_exception, test_security_behavioral |
| Placeholder idempotency | Ya | test_logger_exception, test_security_behavioral |
| Opaque fragment limitation documented | Ya | test_security_behavioral |
| Logger writes to client namespace | Ya | test_b2_2, test_b2_3 |
| Logger rejects suspended client | Ya | test_b2_2, test_b2_3 |
| Logger rejects invalid client | Ya | test_b2_3 |
| Sanitization failure does not write raw secret | Ya | test_logger_security |
| Write failure does not expose path/secret | Ya | test_logger_security |

### 6.3 Perilaku yang Belum Diuji

| Perilaku | Alasan Belum Diuji |
|---|---|
| System log dapat berisi client ID / project ID yang sensitif | Tidak ada tes yang memverifikasi apakah system log mencerminkan client ID sensitif |
| Project log untuk client yang berbeda tidak bercampur (lebih dari dua klien) | Hanya diuji dua klien (alpha/beta) |
| Log rotation (melebihi 5 MB) | Tidak diuji |
| Opaque token dalam URL fragment dalam log exception | Tidak diuji secara langsung (hanya dokumentasi limitation) |
| Credential dalam nested dictionary exception | Tidak diuji |
| Client ID dalam system log (boleh atau tidak boleh) | Tidak ada kebijakan yang jelas |
| Multiple clients writing to same project ID concurrently | Tidak diuji |

### 6.4 Test Duplikat

Tidak ada test duplikat yang signifikan. Setiap test memiliki cakupan yang berbeda.

### 6.5 Test yang Hanya Memeriksa Return Value

Beberapa test hanya memeriksa apakah fungsi tidak melempar exception atau return value tertentu, tanpa memverifikasi isi file log aktual. Namun, mayoritas test logger_security dan test_logger_exception **memuat isi file log aktual** dan memverifikasi kehadiran `[REDACTED]` serta kehadiran secret yang tidak boleh muncul.

---

## 7. Known Vulnerabilities dan Limitations

| ID | Temukan | Lokasi | Dampak | Rekomendasi |
|---|---|---|---|---|
| L1 | Tidak ada verifikasi ownership project di `write_project_log()` | `core/logger.py:188-252` | Klien A dapat menulis log ke project milik klien B | Tambahkan pemeriksaan `get_project(project_id, client_id=client_id)` |
| L2 | System log shared tanpa namespace klien | `core/logger.py:145-185` | Semua klien berbagi satu berkas log sistem | Pertimbangkan apakah client ID boleh dicatat di system log |
| L3 | Traceback/exception dapat mencakup credential | `core/logger.py:274-296, 321-346` | Credential dalam exception dapat bocor ke log melalui traceback | Pastikan semua exception melalui `sanitize_text()`; pertimbangkan redaction tambahan untuk traceback |
| L4 | `sanitize_text()` tidak deteksi opaque token dalam fragment | `core/security.py:121-165` | Token dalam `#fragment` tidak terdeteksi (kecuali JWT-shaped) | Dokumentasi limitation; pertimbangkan penambahan deteksi fragment |
| L5 | Credential dalam URL fragment | `core/security.py:44-74` (`sanitize_url` drops fragment) | `sanitize_url` drops fragment sepenuhnya (aman), tetapi `sanitize_text` tidak mem-parsing fragment | Dokumentasi bahwa `sanitize_url` harus digunakan untuk URL, bukan `sanitize_text` |
| L6 | Tidak ada kebijakan apakah client ID boleh dicatat di system log | `core/logger.py:145-185` | Tidak jelas apakah client ID boleh muncul di system log shared | Buat kebijakan penulisan client ID ke system log |

---

## 8. Target Architecture (B3.2)

### 8.1 Arsitektur Logger Target

| Komponen | Saat Ini | Target B3.2 |
|---|---|---|
| System Log | Shared, tanpa `client_id` | Tetap shared, tetapi **tidak boleh mencerminkan client ID atau project ID sensitif** tanpa persetujuan eksplisit |
| Project Log | Namespaced per klien (B2.2-B2.5) | Tetap namespaced; tambahkan verifikasi ownership project |
| `write_project_log()` | Tidak verifikasi ownership | Tambahkan `get_project(project_id, client_id=client_id)` untuk memverifikasi kepemilikan |
| `_get_client_log_dir()` | Fail-closed, sudah baik | Tetap fail-closed; tidak perlu perubahan |
| `sanitize_text()` | Deteksi pola umum | Pertimbangkan penambahan deteksi URL fragment opaque token (jika risiko dianggap tinggi) |
| `log_exception()` / `project_log_exception()` | Sudah melalui `sanitize_text()` | Tetap; pertimbangkan redaction tambahan untuk traceback frame (nama file, baris) jika mengandung path sensitif |

### 8.2 Perubahan yang Diperlukan (untuk B3.2)

1. `core/logger.py`: `write_project_log()` memanggil `get_project(project_id, client_id=client_id)` sebelum menulis, untuk memverifikasi bahwa project milik klien tersebut.
2. Dokumentasi kebijakan system log: apakah client ID boleh dicatat.
3. Tambahan test: cross-client project log access, system log tidak berisi client ID sensitif, log rotation, opaque fragment dalam exception.

### 8.3 Perubahan yang TIDAK Diperlukan (untuk sekarang)

- Tidak perlu memisahkan system log per klien (keputusan arsitektural, dapat ditunda).
- Tidak perlu mengubah `sanitize_text()` secara drastis (kecuali jika risiko opaque token dianggap tinggi).

---

## 9. Risiko Kompatibilitas

| Risiko | Dampak | Mitigasi |
|---|---|---|
| Menambahkan `get_project()` ke `write_project_log()` dapat menolak penulisan log untuk project yang dibuat secara manual di namespace klien (tanpa `client_id` di `project_config.json`) | Project yang dibuat secara manual mungkin tidak dapat menulis log | Pastikan `get_project()` dengan `client_id` tetap menerima project yang memiliki `config.client_id` yang cocok (soft check, sudah ada di B2.2) |
| Menambahkan verifikasi client aktif ke logger dapat menolak penulisan log untuk klien yang baru saja di-suspend | Log untuk klien suspended tidak ditulis (sengaja) | Dokumentasikan bahwa klien suspended tidak dapat menulis log |
| Perubahan pada `sanitize_text()` dapat mempengaruhi semua pemanggil di seluruh aplikasi | Risiko regresi di semua modul yang menggunakan `sanitize_text()` | Uji regresi seluruh suite sebelum menerapkan perubahan |

---

## 10. Test Plan B3.2

| # | Skenario | Hasil yang Diharapkan |
|---|---|---|
| 1 | `write_project_log()` dengan `client_id` yang bukan pemilik project | Ditolak (ValueError/FileNotFoundError) |
| 2 | `write_project_log()` dengan `client_id` yang adalah pemilik project | Berhasil, ditulis ke `clients/<cid>/projects/<pid>/logs/` |
| 3 | `write_project_log()` dengan `client_id` suspended | Ditolak (ValueError) |
| 4 | `write_project_log()` dengan `client_id` tidak terdaftar | Ditolak (FileNotFoundError) |
| 5 | `write_log()` (system log) tidak mencerminkan client ID sensitif | Tidak ada client ID dalam system log kecuali disengaja |
| 6 | Exception dengan password dalam message ditulis ke system log | Password di-redaksi (`[REDACTED]`) |
| 6b | Exception dengan password dalam message ditulis ke project log | Password di-redaksi (`[REDACTED]`) |
| 7 | URL fragment opaque token dalam exception log | Tidak terdeteksi (dokumentasi limitation) — atau dapat ditambahkan deteksi jika diinginkan |
| 8 | Log rotation (melebihi 5 MB) | Berkas baru dibuat (`_part2.txt`) |
| 9 | Sanitization failure (`sanitize_text` melempar exception) | Log tidak ditulis, `[LOG ERROR]` dicetak ke stdout |
| 10 | Write failure (folder tidak dapat dibuat) | `[LOG ERROR]` dicetak ke stdout, secret tidak bocor |
| 11 | Multiple clients writing to project logs secara bersamaan | Tidak ada campur aduk (file lock) |
| 12 | Legacy project log (`client_id=None`) tetap berfungsi | Berhasil, ditulis ke `projects/<pid>/logs/` |
| 13 | `log_exception()` dengan sensitive data dalam exception message | Data di-redaksi |
| 14 | `project_log_exception()` dengan sensitive data dalam exception message | Data di-redaksi |

---

## 11. Rekomendasi GO/NO-GO untuk B3.2

**Rekomendasi: GO** untuk melanjutke ke B3.2 (implementasi logger isolation), dengan catatan:

1. Arsitektur logger saat ini sudah mencakup fail-closed client validation (`_get_client_log_dir`) dan sanitasi teks (`sanitize_text()`), tetapi terdapat gap ownership project di `write_project_log()` (L1) dan system log shared (L2).
2. B3.2 sebaiknya fokus pada:
   a. Menambahkan verifikasi ownership project di `write_project_log()` (memperbaiki L1).
   b. Membuat keputusan kebijakan mengenai client ID di system log (L2).
   c. Menambah test untuk cross-client project log dan system log (L3).
3. Symlink containment (RB-3) dan full regression (RB-4) tetap terbuka, bukan blocker untuk B3.2.
4. Tidak ada source code yang diubah dalam B3.1 (hanya inspeksi dan desain).

Tidak ada commit atau push. Berhenti dan menunggu review pengguna sebelum B3.2.
