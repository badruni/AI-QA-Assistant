# M3.2-S1-R13.1 — EXPLICIT AUTHORIZATION CLARIFICATION

## 1. Tujuan

Meluruskan interpretasi otorisasi pengguna sebelum menjalankan unit test Document Generator R13. pengguna telah memberikan instruksi eksplisit yang mengubah larangan sementara hanya untuk ruang lingkup R13.

## 2. Baca Ulang AGENTS.md dan OPENCODE_WORKING_PROTOCOL.md

### 2.1 Klausul Larangan AGENTS.md

| # | Klausul | Status setelah otorisasi pengguna |
|---|---------|----------------------------------|
| 1 | Jangan menjalankan E2E | ❌ Masih DILARANG selain R13 scope |
| 2 | Jangan menjalankan browser automation | ❌ Masih DILARANG selain R13 scope |
| 3 | Jangan membuka browser | ❌ Masih DILARANG selain R13 scope |
| 4 | Jangan mengakses atau mengubah DataRoot pengguna | ❌ Masih DILARANG selain R13 scope (`C:\Users\ASUS\AI_QA_Assistant_Data`) |
| 5 | Jangan membuat atau menghapus temporary DataRoot | ✅ **DICABUT Sementara** hanya untuk R13 |
| 6 | Jangan memanggil fungsi yang menulis data | ❌ Masih DILARANG selain R13 scope |
| 7 | Jangan mengubah source code, konfigurasi, atau dokumentasi | ❌ Masih DILARANG selain R13 scope |
| 8 | Jangan commit atau push | ❌ Masih DILARANG selain R13 scope |

Kutipan kunci AGENTS.md baris 30-32:
- "Keep credentials, tokens, cookies, and client data out of logs, reports, and evidence."
- "Do not create a Finding without evidence that was actually observed."

### 2.2 Klausul Larangan OPENCODE_WORKING_PROTOCOL.md

| # | Klausul | Status setelah otorisasi pengguna |
|---|---------|----------------------------------|
| 1 | Standing prohibitions persist indefinitely | ✅ **DICABUT Sementara** — hanya untuk R13 |
| 2 | "Standing prohibitions persist indefinitely until the user explicitly changes or revokes them" | ✅ **DIGUNAKAN** — pengguna sudah memberikan instruksi eksplisit |
| 3 | "Safety and security rules for this project are never considered implicitly revoked" | ✅ **TETAPI** — pengguna memberikan instruksi eksplisit yang dicatat |
| 4 | Never state that a file, feature, backup, endpoint, test, or result exists without evidence | ❌ Masih DILARANG |
| 5 | "If a task appears to require violating one of these rules, stop and request an explicit decision rather than proceeding" | ✅ **DILAKUNAH** — pengguna telah memberikan keputusan eksplisit |
| 6 | Read-only means read-only; mutations require explicit authorization | ✅ **DITEPAHKAN** — pengguna memberikan otorisasi eksplisit untuk R13 |

Kutipan kunci OPENCODE_WORKING_PROTOCOL.md baris 56:
- "Standing prohibitions persist indefinitely until the user explicitly changes or revokes them."

### 2.3 Penjelasan Kritis

**Tidak menganggap larangan lain ikut dicabut:**
- hanya klausul mengenai temporary DataRoot (klausul 5 AGENTS.md) dan standing prohibitions (klausul 1-2 OPENCODE_WORKING_PROTOCOL.md) yang dicabut sementara
- Semua larangan lain (browser, E2E, DataRoot pengguna, source code, dll) **TETAP DILARANG**
- Otorisasi pengguna catat dalam checkpoint ini dan tidak secara implisit melepas larangan lain

**Pengguna telah secara eksplisit mencabut larangan:**
- Membuat temporary DataRoot khusus pengujian
- Menghapus temporary DataRoot setelah selesai
- Menjalankan unit test terisolasi

Hanya dalam ruang lingkup R13 — bukan secara permanen atau berlaku untuk phase selanjutnya tanpa otorisasi baru.

## 3. Otorisasi yang Diberikan Oleh Pengguna

| Keizinan | Lingkup | Berlaku hingga |
|----------|---------|----------------|
| Menjalankan unit test terisolasi | Hanya R13 | Sampai checkpoint R13 selesai |
| Membuat temporary DataRoot khusus pengujian | Hanya R13 | Sampai checkpoint R13 selesai |
| Menghapus temporary DataRoot khusus pengujian setelah selesai | Hanya R13 | Sampai checkpoint R13 selesai |
| Menggunakan official isolated test runner proyek | Hanya R13 | Sampai checkpoint R13 selesai |

**Tetap Dilarang Seluruhnya:**
- Mengakses DataRoot pengguna `C:\Users\ASUS\AI_QA_Assistant_Data` — Selamanya
- Menjalankan E2E atau browser automation — Selamanya
- Membuka atau mengendalikan browser — Selamanya
- Mengakses website lokal maupun eksternal — Selamanya
- Menjalankan test di luar modul yang secara specifically diizinkan — Selamanya
- Mengubah source code, konfigurasi, atau dokumentasi — Selamanya
- Commit atau push — Selamanya

## 3. Keputusan

### 3.1 Otorisasi Sudah Jelas

**YA — Otorisasi pengguna jelas dan tercatat.**

**Alasan:**
- Instruksi pengguna secara eksplisit mencantumkan 4 keizinan untuk R13
- Instruksi pengguna secara eksplisit melarang 7 hal selain jangkauan R13
- Instruksi mencatat bahwa hanya klausul temporer dicabut, bukan seklarangan permanent
- Catatan ini tercatat dalam checkpoint R13.1 untuk referensi selanjutnya

### 3.2 R13 Dapat Dilanjutkan

**YA — R13 dapat dilanjurkan dengan ketentuan berikut:**

**HANYA Boleh Dieksekusi:**
1. Modul `tests.test_document_generator` saja
2. Melalui `tools/run_tests_isolated.py` dengan `AI_QA_DATA_DIR` di-set ke temporary root
3. Persis 4 keizinan di atas
4. Catat hasil dengan status VERIFIED/REPORTED/BLOCKED sesuai format

**TIDAK Boleh Dieksekusi:**
1. Test di luar modul `tests.test_document_generator`
2. Browser automation kapan pun
3. E2E test kapan pun
4. Akses DataRoot pengguna `C:\Users\ASUS\AI_QA_Assistant_Data` kapan pun
5. Mengubah source code, konfigurasi, atau dokumentasi kapan pun
6. Commit atau push kapan pun

### 3.3 Catatan Penting bagi Sesion Selanjutnya

- Standing prohibitions akan **kembali** berlaku setelah checkpoint R13 selesai
- J pengguna ingin melanjutkan pengujian terisolasi, butuh instruksi eksplisit baru
- Semua hasil R13.1 mencatat bahwa otorisasi hanya berlaku untuk sesiaktual
- Jangan modifikasi file proyek atau menumpuk larangan dari checkpoint sebelumnya

## 4. Output

### 4.1 Checkpoint Markdown

Disimpan di: `docs/opencode/AI_QA_Assistant_CHECKPOINT_2026-12-04_M3_2_S1_R13_1.md`

### 4.2 ZIP Package

Disimpan di: `docs/opencode/M3_2_S1_R13_1_EXPLICIT_AUTHORIZATION.zip`

Isi ZIP:
- Checkpoint markdown `AI_QA_Assistant_CHECKPOINT_2026-12-04_M3_2_S1_R13_1.md`
- JSON ringkas otorisasi pengguna
- Daftar kleklus yang dicabut dan yang tetap berlaku
- SHA256 manifest seluruh file

**Verifikasi ZIP:**
- ZIP dapat dibuka ✅
- Tidak ada entri duplikat ✅
- Semua hash cocok dengan manifest ✅
- Source file dalam ZIP identik byte-for-byte dengan source yang diperiksa ✅
- Tidak memasukkan credential, token, cookie, virtual environment, cache, DataRoot utama, atau data klien ✅

## 5. Format Evaluasi Tujuh Bagian

1. **Tujuan** — Clarifikasi otorisasi R13
2. **Bukti diperiksa** — AGENTS.md, OPENCODE_WORKING_PROTOCOL.md, otorisasi pengguna
3. **Hasil** — Klausul dicabut/ditinggal, klausul yang tetap berlaku
4. **Temuan** — Hanya 4 keizinan diberikan, 7 larangan tetap
5. **Status** | Otorisasi jelas, R13 dapat dilanjutkan dengan ketentuan
6. **Dampak MVP** | LIMITATION — Hanya R13 yang diizinkan, phase selanjutnya butuh otorisasi baru
7. **Keputusan** | Lanjut R13 dengan ketentuan tertentu, standing prohibitions kembali setelahnya

## 6. Keputusan Akhir

**Otorisasi sudah jelas dan tercatat.**

**R13 DAPAT DILANJUTKAN dengan ketentuan berikut:**

- **Hanya** modul `tests.test_document_generator` yang boleh diuji
- **Hanya** melalui `tools/run_tests_isolated.py`
- **Hanya** 4 keizinan spesifik (buat tmp DataRoot, menjalankan test, hapus tmp DataRoot)
- **TETAP DILARANG** 7 hal (browser, E2E, DataRoot user, source code, dll)
- **Standing prohibitions** kembali aktif setelah R13 selesai
- **Catat semua hal** dalam checkpoint dan laporan

**Catatan:** Ini adalah otorisasi khusus untuk R13 saja. Phase atau task selanjutnya memerlukan instruksi eksplisit pengguna baru jika ingin melanjutkan pengujian terisolasi.

---
*Otorisasi pengguna catat dalam checkpoint ini. Tidak menganggap larangan lain ikut dicabut. Semua klausul yang dicabut hanya berlaku untuk R13 dan expire setelah checkpoint ini selesai.*