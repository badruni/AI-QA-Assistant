# Checkpoint P5-1B.1 — Execution Security Gate Design & Verification Plan

| Field | Value |
|---|---|
| Document | `docs/AI_QA_Assistant_CHECKPOINT_P5_1B_1_EXECUTION_SECURITY_GATE_DESIGN_20261210.md` |
| Date | 2026-12-10 (Asia/Jakarta) |
| Phase / active task | P5-1B.1 — Execution Security Gate Design & Verification Plan (Read-Only) |
| Protocol version applied | OpenCode Working Protocol 1.1 + `docs/PROJECT_WORKING_RULES.md` v1.1 |
| Mode | **READ-ONLY** — design and analysis only; no source code, test, or DataRoot changes |
| Task status | **NO-GO** — design belum diverifikasi code aktual lengkap |

## 1. Tujuan

Tugas P5-1B.1 bertujuan membuat desain teknis dan verification plan untuk memperbaiki kelemahan execution security gate yang ditemukan pada audit P5-1B clarification.

Temuan sebelumnya:
- execute_test_case() hanya memeriksa automation_status.
- execute_test_case() belum memeriksa review_status == APPROVED.
- Test Case dengan automation_status == EXECUTABLE tetapi review_status != APPROVED berpotensi mencapai navigasi browser.
- Execution gate belum terbukti menegakkan seluruh persyaratan keamanan.

Tujuan akhirnya: menghasilkan desain yang dapat digunakan sebagai dasar implementasi setelah standing restriction dicabut oleh pihak berwenang.

## 2. Standing Restrictions — Tidak Boleh Dilanggar

Semua restriction berikut tetap berlaku:
1. Jangan mengubah source code.
2. Jangan menambah, mengubah, atau menghapus file test.
3. Jangan mengubah konfigurasi atau dependency.
4. Jangan mengubah DataRoot.
5. Jangan membuat, menghapus, atau mengubah data proyek, evidence, laporan, dan log.
6. Jangan melakukan staging, commit, push, pull, fetch, reset, checkout, clean, rebase, atau operasi Git lain yang mengubah state.
7. Jangan mengakses website eksternal atau mengirim HTTP request ke target.
8. Jangan membuat file di luar folder docs/.

Hanya diperbolehkan membaca source code, dokumentasi, dan test yang sudah ada serta membuat satu dokumen desain baru di docs/.

Jika verifikasi membutuhkan tindakan yang melanggar restriction, tandai NOT VERIFIED.


## 3. Audit Arsitektur Aktual

Baca source code aktual dan dokumentasi relevan sebelum membuat desain.

Minimal periksa:

- core/test_execution_engine.py
- core/test_case_model.py
- core/authorization_manager.py
- core/request_safety.py
- core/playwright_request_guard.py
- core/result_status.py
- Modul project manager yang relevan.
- Test existing untuk execution engine, authorization, request safety, dan project isolation.

Jangan mengasumsikan struktur atau nama fungsi. Ikuti implementasi aktual.

Catat:

- Path dan nomor baris.
- Entry point eksekusi.
- Urutan validasi.
- Titik pembuatan browser.
- Titik navigasi pertama.
- Titik pemanggilan authorization.
- Titik aktivasi request guard dan rate limit.
- Cara menentukan project aktif.
- Cara mengambil dan memvalidasi TestCase.


## 4. Desain Execution Gate

Rancang urutan pemeriksaan yang wajib diselesaikan sebelum browser dibuat atau request ke target dikirim.

Minimal mencakup:

### Gate 1 — TestCase Integrity

- TestCase tersedia.
- test_case_id valid.
- project_id valid.
- Field wajib tidak kosong.
- Data tidak berasal dari project lain.

### Gate 2 — Review Eligibility

- review_status == ReviewStatus.APPROVED.
- reviewed_by valid dan tidak kosong.
- reviewed_at valid.
- review_note sesuai kebijakan review.
- Jika isi penting TestCase berubah setelah approval, approval harus dianggap tidak berlaku sampai direview ulang.

### Gate 3 — Automation Eligibility

- automation_status == AutomationStatus.EXECUTABLE.
- TestCase memiliki steps yang dapat diproses.
- expected_result tersedia.

### Gate 4 — Project Isolation

- test_case.project_id harus cocok dengan project aktif.
- Jangan memperbolehkan caller mengganti project context untuk melewati pemeriksaan.
- Pastikan seluruh evidence dan execution result tetap berada pada project yang benar.

### Gate 5 — Authorization

- Otorisasi harus diperiksa untuk project dan base_url yang benar.
- Authorization wajib selesai sebelum navigasi browser.
- Tentukan scope yang tepat berdasarkan implementasi authorization aktual.
- Authorization gagal harus menghentikan eksekusi.

### Gate 6 — Request Safety

- Rate limit tetap berlaku.
- Ambang consecutive 403 tetap berlaku.
- Request guard tetap aktif.
- Semua redirect 3xx tetap diblokir sesuai kebijakan yang berlaku.
- Jangan mengusulkan bypass CAPTCHA, Cloudflare, WAF, atau mekanisme keamanan website.

### Gate 7 — Browser Execution

Browser hanya boleh dibuat setelah seluruh gate sebelumnya berhasil.

Tentukan urutan yang paling aman berdasarkan arsitektur aktual. Jangan menambahkan lapisan abstraksi atau dependency tanpa kebutuhan yang jelas.


## 5. Threat Model and Bypass Analysis

Analisis setidaknya skenario berikut:

1. TestCase NEEDS_REVIEW tetapi EXECUTABLE.
2. TestCase REJECTED tetapi EXECUTABLE.
3. TestCase APPROVED tetapi NEEDS_REVIEW automation.
4. TestCase project A dipanggil saat project B aktif.
5. TestCase diubah setelah approval.
6. Authorization tidak tersedia atau sudah dicabut.
7. base_url berbeda dari URL yang diotorisasi.
8. Fungsi execution dipanggil langsung tanpa melalui menu UI.
9. Caller memberikan TestCase object yang dimodifikasi.
10. Request mencapai ambang 403.
11. Website memberikan redirect 3xx.
12. Execution gagal di tengah proses dan menghasilkan evidence parsial.

Untuk setiap skenario tulis:

- Kondisi awal.
- Risiko.
- Gate yang harus menangani.
- Hasil yang diharapkan.
- Apakah sudah ditangani kode aktual.
- Bukti atau gap.

Jangan mengklaim mitigasi sudah tersedia jika hanya berupa rekomendasi.


## 6. Test Verification Matrix

Buat matriks test plan untuk memverifikasi desain.

Minimal mencakup:

| Test Scenario | Expected Result |
|---|---|
| NEEDS_REVIEW + EXECUTABLE | BLOCKED, tidak ada browser/navigation |
| REJECTED + EXECUTABLE | BLOCKED, tidak ada browser/navigation |
| APPROVED + NEEDS_REVIEW automation | BLOCKED, tidak ada browser/navigation |
| APPROVED + EXECUTABLE + project mismatch | BLOCKED, tidak ada target request |
| APPROVED + EXECUTABLE + authorization invalid | BLOCKED, tidak ada target request |
| APPROVED + EXECUTABLE + valid authorization | Eksekusi dapat dimulai |
| TestCase diubah setelah approval | Approval tidak berlaku sampai review ulang |
| Request mencapai ambang 403 | Eksekusi berhenti |
| Redirect 3xx | Diblokir |
| Evidence parsial | Tetap terikat pada project dan execution yang benar |

Untuk setiap test scenario tentukan:

- Test yang sudah ada atau test baru yang dibutuhkan.
- Modul relevan.
- Mock atau fixture yang dibutuhkan.
- Cara membuktikan tidak ada navigasi atau request ke target.
- Risiko false positive.

Jangan membuat atau mengubah test file.


## 7. Desain Hasil Eksekusi

Evaluasi penggunaan ResultStatus aktual.

Tentukan status yang tepat untuk:

- Review belum disetujui.
- Automation belum executable.
- Project mismatch.
- Authorization gagal.
- Request diblokir oleh safety guard.
- Execution berhasil dimulai tetapi gagal di tengah proses.

Jangan menambahkan enum baru kecuali ada alasan teknis yang kuat. Bedakan status hasil eksekusi dari alasan keamanan yang menyebabkan eksekusi dihentikan.


## 8. Analisis Scope dan File Impact

Buat daftar file yang kemungkinan perlu diubah pada implementasi mendatang.

Untuk setiap file tuliskan:

- Tujuan perubahan.
- Perubahan minimal yang diperlukan.
- Apakah perubahan bersifat wajib atau opsional.
- Risiko regresi.
- Test yang harus melindunginya.

Utamakan perubahan minimal. Jangan mengubah model atau schema jika field yang tersedia sudah mencukupi.


## 9. Acceptance Criteria

Desain dianggap siap implementasi hanya jika:

1. Execution gate berada pada entry point yang tidak dapat dilewati melalui pemanggilan langsung.
2. review_status dan automation_status sama-sama diperiksa.
3. Pemeriksaan project isolation benar-benar membandingkan project context.
4. Authorization selesai sebelum navigasi.
5. Tidak ada browser atau target request sebelum seluruh gate lulus.
6. Perubahan TestCase setelah approval ditangani.
7. RequestSafetyController dan PlaywrightRequestGuard tetap aktif.
8. Test matrix dapat membuktikan semua skenario penting.
9. Tidak ada pelanggaran standing restriction.

Jika ada persyaratan penting yang belum dapat dirancang secara meyakinkan, tandai NOT VERIFIED atau NO-GO.


## 10. GO / NO-GO

Berikan keputusan terpisah:

- Architecture readiness.
- Security gate design readiness.
- Project isolation readiness.
- Authorization readiness.
- Test verification readiness.
- Implementation readiness.

GO desain tidak berarti implementasi diizinkan.

Implementation readiness hanya berarti desain sudah cukup lengkap untuk menjadi dasar implementasi setelah standing restriction dicabut secara eksplisit oleh pihak berwenang.

Jangan melakukan implementasi dalam tugas ini.


## 11. Dokumen Output

Buat satu file:

docs/AI_QA_Assistant_CHECKPOINT_P5_1B_1_EXECUTION_SECURITY_GATE_DESIGN_20261210.md

Isi dokumen:

1. Tujuan dan batas audit.
2. Ringkasan arsitektur aktual.
3. Bukti entry point dan urutan eksekusi.
4. Desain execution gate.
5. Threat model dan bypass analysis.
6. Test verification matrix.
7. Desain ResultStatus.
8. Daftar file impact.
9. Acceptance criteria.
10. GO / NO-GO.
11. Kondisi Git dan DataRoot sebelum/sesudah.
12. Daftar source, docs, dan test yang diperiksa.

Semua temuan harus memiliki path dan nomor baris aktual.

Jangan menulis hasil pengujian yang tidak benar-benar dijalankan. Jangan mengklaim test lulus hanya karena test tersedia.


## 12. Final Response

Setelah dokumen selesai:

- Laporkan keputusan setiap area.
- Sebutkan apakah desain security gate siap implementasi.
- Sebutkan gap yang masih belum terverifikasi.
- Sebutkan lokasi checkpoint.
- Konfirmasi tidak ada perubahan source, test, konfigurasi, DataRoot, atau Git state.

STOP setelah dokumen selesai. Jangan implementasikan kode. Jangan mulai P5-2.
