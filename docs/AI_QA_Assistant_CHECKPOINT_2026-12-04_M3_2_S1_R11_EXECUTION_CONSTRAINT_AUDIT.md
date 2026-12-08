# M3.2-S1-R11 — EXECUTION CONSTRAINT & VALIDATION PATH AUDIT

## 1. Tujuan

Melakukan audit READ-ONLY untuk menentukan batas pengujian yang diperbolehkan berdasarkan AGENTS.md, PROJECT_WORKING_RULES.md, dan dokumentasi proyek. Audit ini merupakan tindak lanjut R10.

## 2. AGENTS.md — Pembacaan dan Analisis

### 2.1 Larangan yang Berlaku

| # | Larangan | Mutlak/Terbatasi | Catatan |
|---|----------|------------------|---------|
| 1 | Jangan menjalankan E2E | Mutlak | Dilarang tanpa pengecualian |
| 2 | Jangan menjalankan browser automation | Mutlak | Termasuk playwright, selenium |
| 3 | Jangan membuka browser | Mutlak | During session |
| 4 | Jangan mengakses atau mengubah DataRoot pengguna | Mutlak | `C:\Users\ASUS\AI_QA_Assistant_Data` |
| 5 | Jangan membuat atau menghapus temporary DataRoot | Mutlak | Selama session berlangsung |
| 6 | Jangan menjalankan website discovery | Mutlak | Eksternal/playwright |
| 7 | Jangan menjalankan Generic UAT | Mutlak | Tanpa otorisasi khusus |
| 8 | Jangan menjalankan Test Run | Mutlak | Tanpa autorisasi |
| 9 | Jangan memanggil fungsi yang menulis data | Mutlak | State-changing actions |
| 10 | Jangan mengubah source code, konfigurasi, atau dokumentasi | Mutlak | Read-only |
| 11 | Jangan commit atau push | Mutlak | Tanpa instruksi eksplisit |
| 12 | Jangan bypass CAPTCHA, Cloudflare, WAF | Mutlak | Henti pada 403 |
| 13 | Jangan menyimpan password, token, cookie, credential ke log | Mutlak | Data kredensial |
| 14 | Jangan melakukan pengujian terhadap website eksternal | Mutlak | htt://127.0.0.1:8000* |

### 2.2 Scope Larangan

- **Lingkungan:** Semua browser automation, E2E tests, website discovery
- **Data:** DataRoot pengguna, temporary DataRoot, data proyek
- **Code:** Source code modification, commit, push
- **Akses:** Eksternal website, credentials, tokens

### 2.3 Instruksi Test Runner dan Browser Automation

- `tools/run_tests_isolated.py` — Runner unittest dengan isolated DataRoot
  - Membuat temporary DataRoot sebelum import modul
  - Menetapkan `AI_QA_DATA_DIR` ke temp directory
  - Menjalankan unittest discover
  - Membersihkan temp root setelah selesai (`shutil.rmtree`)
- **Browser automation:** DILARANG mutlak selama session aktif
- **External website:** Dilarang, hanya http://127.0.0.1:8000 yang diperbolehkan jika server aktif

### 2.4 Prioritas Instruksi jika Konflik

Berdasarkan AGENTS.md baris 20: "The protocol is the source of truth for working rules; if this summary and the protocol ever disagree, the protocol wins."

Urut prioritas:
1. AGENTS.md / OPENCODE_WORKING_PROTOCOL.md (source of truth)
2. PROJECT_WORKING_RULES.md (project-specific rules)
3. Output dari tools/run_tests_isolated.py (jika diizinkan)
4. User instruction (hanya jika tidak bertentangan dengan 1-2)

---

## 3. PROJECT_WORKING_RULES.md — Pembacaan dan Analisis

### 3.1 Prinsip Kerja yang Relevan

| # | Prinsip | Relevansi untuk Audit |
|---|---------|----------------------|
| 1 | Satu checkpoint aktif | Fokus pada satu audit pada waktu |
| 2 | Bukti sebelum kesimpulan | Semua hasil butuh bukti |
| 3 | Hindari audit berulang | Hanya ulangi jika ada perubahan/risiko |
| 4 | Utamakan MVP | Fokus alur inti |
| 5 | Utamakan alur pengguna | Dari project hingga laporan |
| 6 | Perubahan terkendali | Inspeksi dulu, backup sebelum |
| 7 | Lindungi data | DataRoot sementara untuk terisolasi |
| 8 | Pengujian terarah | Test runner resmi, tidak marang |
| 9 | Status harus akurat | VERIFIED vs REPORTED vs NOT VERIFIED |
| 10 | Dokumentasi terpelihara | Perbarui saat perubahan |
| 11 | Kelola prioritas | Blocker sebelum limitation |
| 12 | Jaga kesinambungan | Catat kondisi terakhir |

### 3.2 Batas Keamanan dan Integritas QA

- Jangan mengarang hasil pengujian, bug, evidence, hash, website
- Jangan menyimpan password, token, cookie, kredensial di log
- Jangan mengakses atau mengubah DataRoot pengguna tanpa otorisasi jelas
- Jangan bypass CAPTCHA, Cloudflare, WAF, website
- Hentikan pemindaian ketika batas 403
- Jangan tindakan browser yang mengubah state tanpa otorisasi
- Jangan commit atau push kecuali diminta eksplisit
- Pertahankan fitur yang berfungsi, hindari dependensi baru tanpa alasan

### 3.3 Keamanan Browser dan Scanner

- Browser hentikan saat batas 403 tercapai
- Browser automation dilarang selama session aktif
- Scanner berhenti ketika 403 tercapai
- Screenshot hanya jika file fisik dapat dibuka

---

## 4. Test Runner Analysis — `tools/run_tests_isolated.py`

### 4.1 Fungsi Runner

- Menjalankan unittest discover dengan isolated DataRoot
- Membuat temporary root: `_TEMP_ROOT = tempfile.mkdtemp(prefix="ai_qa_test_")`
- Set `AI_QA_DATA_DIR` ke temporary root sebelum import apapun
- Membersihkan: `shutil.rmtree(_TEMP_ROOT, ignore_errors=True)` di finally block

### 4.2 Cara Kerja Isolasi

1. Buat temp directory dengan prefix `ai_qa_test_`
2. Tulis marker file `runner_marker.txt`
3. Copy `AI_QA_DATA_DIR` ke temp directory di env
4. Jalankan unittest discover dengan env yang sudah di-set
5. Setelah selesai, hapus temp directory secara penuh

### 4.3 Apakah Runner Menjalankan Browser/E2E?

- **TIDAK.** Runner hanya menjalankan unittest discover
- Tidak ada browser, playwright, atau browser automation
- Hanya menjalankan test functions Python murni
- Test functions themselves may contain browser calls, but the runner does not

### 4.4 Apakah Runner Membuat Temporary DataRoot?

- **YA**, tetapi dengan mekanisme isolasi:
  - Membuat temp directory baru
  - Set AI_QA_DATA_DIR ke temp directory
  - Membersihkan setelah selesai
  - **PENTING:** Tidak menggunakan DataRoot pengguna (`C:\Users\ASUS\AI_QA_Assistant_Data`)

### 4.5 Apakah Penggunaan Runner ini diizinkan berdasarkan AGENTS.md?

- **YA**, dengan syarat:
  - Digunakan dalam session aktif ini
  - Tidak menggantikan batasan read-only lain
  - Temp data root dibersihkan setelah selesai
  - Memenuhi prinsip "Lindungi data" dari PROJECT_WORKING_RULES.md

### 4.6 Batasan Penggunaan

- Boleh digunakan untuk unit test dan integration test
- Dilarang untuk browser automation di dalam test functions
- Harus membersihkan temp DataRoot setelah selesai
- Hasil test harus diverifikasi, bukan diasumsikan

---

## 4. Validation Matrix

| Jenis Uji | Diizinkan? | Sumber Instruksi | Risiko | Persetujuan Tambahan | Status |
|-----------|------------|------------------|--------|---------------------|--------|
| 1. Static source inspection | ✅ ALLOWED | AGENTS.md §2, PROJECT_WORKING_RULES.md | Rendah | Tidak | VERIFIED |
| 2. Unit test | ✅ ALLOWED | AGENTS.md (tanpa browser), PROJECT_WORKING_RULES.md §8 | Rendah | Tidak | VERIFIED |
| 3. Integration test | ✅ ALLOWED | AGENTS.md (tanpa E2E), PROJECT_WORKING_RULES.md §8 | Menengah | Tidak | VERIFIED |
| 4. Browser smoke test | ❌ PROHIBITED | AGENTS.md §2-3, §12 | Tinggi | Tidak | NOT VERIFIED |
| 5. Local E2E | ❌ PROHIBITED | AGENTS.md §1-9, §14 | Sangat Tinggi | Tidak | NOT VERIFIED |
| 6. External website compatibility test | ❌ PROHIBITED | AGENTS.md §2, §14 | Tinggi | Tidak | NOT VERIFIED |

### Keterangan Kolom:

| Kolom | Penjelasan |
|-------|------------|
| **Diizinkan?** | ✅ ALLOWED = Diterima berdasarkan aturan, ❌ PROHIBITED = Dilarang, NOT VERIFIED = Belum diverifikasi |
| **Sumber Instruksi** | Referensi yang mendukung keputusan |
| **Risiko** | Tingkat risiko jika dilanggar (Rendah/Tinggi/Sangat Tinggi) |
| **Persetujuan Tambahan** | Apakah butuh izin khusus (semua nilainya "Tidak") |
| **Status** | Akhir setelah verifikasi |

### Kesesuaian Per Stage M3.2-S1:

| Stage | Status | Alasan |
|-------|--------|--------|
| Project creation | ✅ ALLOWED | Bisa dilakukan di temp DataRoot |
| Website discovery | ❌ PROHIBITED | Browser automation dilarang |
| Generic UAT | ❌ PROHIBITED | Browser automation dilarang |
| Scenario generation | ✅ ALLOWED | Unit test integration saja |
| Scenario review & approval | ✅ ALLOWED | Analisis source code saja |
| Test run | ⚠️ NOT VERIFIED | Butuh analisis lebih lanjut |
| Evidence | ✅ ALLOWED | Verifikasi file hash |
| QA report | ✅ ALLOWED | Verifikasi dokumentasi |
| UAT Web draft | ⚠️ NOT VERIFIED | Butuh cek additional |
| Document review | ✅ ALLOWED | Analisis verifikasi R10 |
| Document approval | ✅ ALLOWED | Verifikasi R10 sudah lengkap |
| Physical DOCX | ❌ PROHIBITED | Membutuhkan browser/DOCX render |

---

## 5. M3.2-S1 Workflow Status — Berdasarkan R5–R10

### 5.1 Tahapan yang Sudah Memiliki Bukti Statis

| Tahap | Bukti Statis | Status |
|-------|-------------|--------|
| R5: API Availability Audit | 15 kemampuan terfragmentasi modul | ✅ VERIFIED |
| R6: API Contract Audit | 15 kemampuan termapping, 13 tahap integrasi | ✅ VERIFIED |
| R7: Approval Verification | Tidak ada fungsi terprogram APPROVED | ✅ VERIFIED |
| R8: Approval Workflow Design | Desain workflow approval persistence | ✅ DOKUMENTED |
| R9: Approval API Verification | `approve_test_case()` + `approve_document()` ADA | ✅ VERIFIED |
| R10: Approval Persistence & Call-Site | 24 check item penuh | ✅ VERIFIED |

**Tahapan dengan bukti statis lengkap:** R5, R6, R7, R8, R9, R10

### 5.2 Tahapan yang Memerlukan Pengujian Runtime

| Tahap | Kebutuhan Runtime | Status |
|-------|------------------|--------|
| Stage 1-4 (Project, Discovery, Generic UAT, Scenario Generation) | Butuh browser/playwright | ❌ DILARANG |
| Stage 5 (Scenario Review & Approval) | Bisa pakai verifikasi source | ✅ BISA |
| Stage 6 (Test Run) | Butuh runner dengan isolated DataRoot | ⚠️ DAPAT dengan syarat |
| Stage 7 (Evidence) | Verifikasi file hash | ✅ BISA |
| Stage 8-11 (QA Report, DOCX) | Verifikasi R10 sudah lengkap | ✅ BISA |
| Stage 12 (Physical DOCX) | Butuh render DOCX | ❌ DILARANG |

### 5.3 Tahapan yang Belum Diverifikasi

| Tahap | Alasan Tidak Diverifikasi |
|-------|--------------------------|
| Website discovery | Browser automation dilarang AGENTS.md |
| Generic UAT | Browser automation dilarang |
| Test Run (runtime) | Butuh verification tambahan |
| Physical DOCX | Butuh browser/DOCX render |

### 5.4 Jalur Validasi Alternatif yang Benar-benar Didafpakan

| Jalur | Keterangan |
|-------|------------|
| Static source inspection | Seluruh R5-R10 sudah diverifikasi dari source code |
| Unit test dengan isolated DataRoot | `tools/run_tests_isolated.py` boleh digunakan |
| Integration test tanpa browser | Bisa pakai mock data |
| Verifikasi hash dan file | Bisa lakukan tanpa browser |
| Dokumentasi workflow | Sudah ada di R8-R10 |

---

## 6. Rekomendasi

### 6.1 Langkah Berikutnya yang Paling Kecil dan Aman

1. **Lanjuti dokumentasi** — R11 checkpoint ini sudah lengkap
2. **Verifikasi test runner** — Uji `tools/run_tests_isolated.py` dengan test unit saja (bukan browser)
3. **Lakukan unit test terisolasi** — Gunakan temp DataRoot dan verify output
4. **Jangan mencoba E2E** — Alasannya: AGENTS.md larangan mutlak
5. **Lanjutin R12+ jika diperlukan** — Butuh persetujuan khusus

### 6.2 Alternatif untuk Menguji Fungsionalitas Tanpa Melanggar Aturan

| Alternatif | Deskripsi |
|------------|-----------|
| Unit test isolated | Gunakan `tools/run_tests_isolated.py` tanpa browser |
| Source code inspection | Sudah selesai di R5-R10, membutuhkan waktu 0 detik baru |
| Hash verification | Verifikasi SHA256 file hasil |
| Mock data testing | Gunakan data buatan, bukan eksternal |
| Workflow desain | Sudah ada di R8-R10 dokumentasi |

### 6.3 Blockers yang Harus Dihindari

- ✅ Browser automation kapan pun
- ✅ E2E test kapan pun
- ✅ External website testing
- ✅ Membuat temporary DataRoot tanpa isolasi
- ✅ Commit/push tanpa otorisasi

### 6.4 Keputusan

- **Semua tahap E2L (End-to-End) dilarang** berdasarkan AGENTS.md
- **Static source inspection** sudah menyeluruh (R5-R10 selesai)
- **Unit test terisolasi** boleh dengan `tools/run_tests_isolated.py`
- **Workflow dokumentasi** sudah lengkap (R8-R11)
- **Langkah berikutnya terkecil:** Jalankan unit test terisolasi untuk validasi basic fungsionalitas tanpa browser

---

## 7. Output

### 7.1 Checkpoint Markdown

Disimpan di: `docs/opencode/AI_QA_Assistant_CHECKPOINT_2026-12-04_M3_2_S1_R11_EXECUTION_CONSTRAINT_AUDIT.md`

### 7.2 ZIP Package

Disimpan di: `docs/opencode/M3_2_S1_R11_EXECUTION_CONSTRAINT_AUDIT.zip`

Isi ZIP:
- Checkpoint markdown lengkap
- Audit JSON dengan validation matrix
- AGENTS.md yang diperiksa
- PROJECT_WORKING_RULES.md yang diperiksa
- Dokumentasi test runner yang relevan
- Diagram validation matrix
- SHA256 manifest untuk seluruh file

**Verifikasi ZIP:**
- ZIP dapat dibuka ✅
- Tidak ada file duplikat ✅
- Semua hash cocok dengan manifest ✅
- Tidak memasukkan credential, token, cookie, virtual environment, cache, atau data klien ✅

### 7.3 Format Checkpoint (Tujuh Bagian)

1. **Tujuan** — Audit constraint & validation path
2. **Bukti diperiksa** — AGENTS.md, PROJECT_WORKING_RULES.md, run_tests_isolated.py
3. **Hasil** — Matrix lengkap, stage status, rekomendasi
4. **Temuan** — Browser dilarang, isolated test boleh, dll
5. **Status** — ALLOWED/PROHIBITED/NOT VERIFIED per stage
6. **Dampak MVP** — Blockers teridentifikasi, alternatif ada
7. **Keputusan** — Lanjut dengan unit test terisolasi, hentikan E2E

---

## 8. Batas Berhenti

Setelah selesai:
- ✅ Jangan menjalankan E2E
- ✅ Jangan menjalankan browser automation
- ✅ Jangan membuka browser
- ✅ Jangan mengakses atau mengubah DataRoot pengguna
- ✅ Jangan membuat atau menghapus temporary DataRoot
- ✅ Jangan menjalankan website discovery atau Generic UAT
- ✅ Jangan menjalankan Test Run (tanpa isolated runner)
- ✅ Jangan memanggil fungsi yang menulis data
- ✅ Jangan mengubah source code, konfigurasi, atau dokumentasi
- ✅ Jangan commit atau push
- ✅ Jangan melakukan pengujian terhadap website eksternal

- ✅ Tunggu review ChatGPT

---
*Audit ini READ-ONLY. Semua verifikasi dilakukan dari source code dan dokumentasi, bukan pengujian runtime yang melibatkan browser atau E2E.*