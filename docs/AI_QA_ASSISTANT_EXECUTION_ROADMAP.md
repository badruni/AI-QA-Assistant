# AI QA Assistant — Execution Roadmap B0 sampai B8

**Dokumen:** `docs/AI_QA_ASSISTANT_EXECUTION_ROADMAP.md`  
**Repository:** `D:\Badrun\Projects\AI-QA-Assistant`  
**DataRoot:** `D:\Badrun\Projects\tmp` (di luar repository, tidak diubah dalam B0)  
**Tanggal:** 12 Desember 2026 (Asia/Jakarta, UTC+7)  
**Fase aktif:** B0 selesai; roadmap merencanakan B1 sampai B8  
**Status:** PLANNED — belum dieksekusi; butuh instruksi atau persetujuan pengguna untuk melanjutkan ke B1

---

## Definisi Batch Resmi (B0–B8)

| Batch | Definisi | Status |
|---|---|---|
| B0 | Baseline dan audit — selesai | SELESAI |
| B1 | Security hardening dan behavioral verification | PLANNED |
| B2 | Client isolation dan data management | PLANNED |
| B3 | Logger isolation dan sensitive data protection | PLANNED |
| B4 | Path safety, evidence integrity, dan test isolation | PLANNED |
| B5 | Scanner dan Playwright reliability | PLANNED |
| B6 | End-to-end workflow dan document generation | PLANNED |
| B7 | AI integration dan portability | PLANNED |
| B8 | Full regression, release readiness, dan final verification | PLANNED |

**Catatan penting:** Aktivitas Git commit dokumentasi (commit laporan checkpoint P0-P1 dan file B0) **bukan bagian dari B1**. Commit dokumentasi adalah aktivitas penutupan administrasi B0 / persiapan sebelum B1, dan hanya boleh dilakukan setelah instruksi eksplisit dari pengguna. B1 dimulai dengan security hardening dan behavioral verification.

---

## Pendahuluan

Roadmap ini merencanakan pelaksanaan fase B1 sampai B8 setelah penutupan fase B0 (finalisasi dokumentasi audit). Roadmap ini adalah **dokumen perencanaan saja**; tidak ada source code, konfigurasi, DataRoot, data proyek, evidence, report, atau log yang diubah sebagai bagian dari pembuatan roadmap ini.

Setiap fase mencakup: Objective, Current condition, Files affected, Dependencies, Risk, Backup, Test plan, Acceptance criteria, GO/NO-GO, dan Rollback.

Status verifikasi menggunakan kata kunci protokol: **VERIFIED**, **REPORTED**, **UNKNOWN**, **BLOCKED** (lihat `docs/OPENCODE_WORKING_PROTOCOL.md` §2.4).

Status NOT VERIFIED tidak boleh dinaikkan tanpa bukti aktual dari level verifikasi yang relevan.

---

## Level Verifikasi Keamanan (Definisi)

| Level | Definisi | Bukti yang diperlukan |
|---|---|---|
| Source inspection | Membaca source code untuk menentukan perilaku yang diinginkan | File source code dibaca |
| Unit test verification | Menjalankan unit test yang melintang | Output tes aktual (pass/fail/skip/error) |
| Behavioral verification | Mengamati perilaku runtime dalam kondisi terkontrol | Output runtime aktual |
| Runtime integration verification | Memverifikasi komponen bekerja bersama pada runtime | Output integrasi aktual |
| End-to-end verification | Verifikasi alur kerja menyeluruh dari awal hingga akhir | Output E2E aktual |

---

## Baseline B0 (sebelum B1)

| Item | Nilai |
|---|---|
| Branch | `master` |
| HEAD | `c99a7fb9dff519c6e15f6f4d65bc8e50280f8423` |
| origin/master | `c99a7fb9dff519c6e15f6f4d65bc8e50280f8423` (sinkron dengan HEAD) |
| Git status sebelum B0 | 1 modified (`docs/PORTABLE_SETUP_GUIDE.md`) + 10 untracked (9 laporan checkpoint P0-1D s.d. P1-6 + `docs/PROJECT_FULL_AUDIT.md`) |
| Git status setelah B0 | 1 modified (pre-B0) + 12 untracked (10 pre-B0 + 2 file baru B0) |
| Full regression P1-5 (sebelumnya, REPORTED) | 693 tests, 0 errors, skipped=2, exit 0 |
| Full regression B0 (terbaru, REPORTED) | 686 tests, errors=2, skipped=5, exit code=1 — **NOT PASSING** |
| Kedua error B0 | `FileExistsError` pada project `VIEWER16C` |
| Path safety | 5 tes, OK, skipped=1 — REPORTED |
| DataRoot | 14 project folder, di luar repository |
| `tests/test_path_safety.py` | Impor berhasil (`IMPORT_OK`); klaim gagal impor ditandai UNKNOWN; file tidak diubah |
| Client isolation | NOT VERIFIED (runtime masih `client_id=None`, mode legacy) |
| Logger isolation | NOT VERIFIED (tidak ada bukti runtime mencukupi) |

---

## Aktivitas Penutupan B0 (Bukan B1) — Commit Dokumentasi

Aktivitas ini dilakukan setelah B0 selesai dan **sebelum** B1 dimulai. Hanya boleh dilakukan setelah instruksi eksplisit dari pengguna.

### Objective
Membersihkan working tree dengan commit file dokumentasi yang terkait P0-P1 dan B0, sehingga working tree siap untuk fase berikutnya.

### Files affected
- `docs/AI_QA_Assistant_CHECKPOINT_P0_1D_*.md`
- `docs/AI_QA_Assistant_CHECKPOINT_P0_1E_*.md`
- `docs/AI_QA_Assistant_CHECKPOINT_P0_1F_*.md`
- `docs/AI_QA_Assistant_CHECKPOINT_P1_1_*.md` s.d. `P1_6_*.md`
- `docs/PORTABLE_SETUP_GUIDE.md` (perbaikan P1-5, pre-B0)
- `docs/PROJECT_FULL_AUDIT.md` (bagian 22 ditambahkan B0)
- `docs/AI_QA_ASSISTANT_EXECUTION_ROADMAP.md` (baru B0)
- `docs/AI_QA_ASSISTANT_CHECKPOINT_B0.md` (baru B0)

### Dependensi
Tidak ada (hanya operasi Git `git add` / `git commit`; perlu instruksi pengguna untuk commit).

### Risk
Rendah. Hanya dokumentasi dan laporan checkpoint. Tidak ada source code atau data pengguna yang berubah. Commit tidak boleh mencakup file di luar `docs/` atau file yang mengandung secret/kredensial.

### Backup
Tidak diperlukan (hanya dokumentasi; Git sendiri adalah riwayat perubahan). Jika pengguna ingin cadangan sebelum commit, salin folder `docs/` ke folder timestamped di luar repository.

### Test plan
Tidak ada eksekusi test. Verifikasi hanya `git status --short` sebelum dan setelah commit untuk memastikan hanya file `docs/` yang terlibat.

### Acceptance criteria
- Semua file dokumen/checkpoint di `docs/` yang terkait P0-P1 dan B0 telah di-commit.
- `git status --short` menunjukkan working tree clean (atau hanya file yang disengaja tidak di-commit).
- HEAD berubah; tidak ada source code yang diubah.

### GO/NO-GO
**GO** jika pengguna memberikan instruksi eksplisit untuk commit dan `git status` mengonfirmasi hanya file `docs/` yang terlibat.  
**NO-GO** jika ada source code, DataRoot, atau data pengguna yang secara tidak sengaja masuk staging.

### Rollback
`git reset` (mixed) pada commit untuk unstage, atau `git revert` untuk membatalkan commit. Tidak ada `git reset --hard` tanpa persetujuan pengguna.

---

## Fase B1 — Security Hardening dan Behavioral Verification

### Objective
Menguatkan kontrol keamanan dan melakukan verifikasi behavioral pada runtime untuk sanitization, request guard, authorization, dan path safety, menggunakan temporary DataRoot terisolasi (bukan DataRoot pengguna). B1 dapat mencatat indikasi masalah pada B2 (client isolation) dan B3 (logger isolation), tetapi **tidak mengambil alih acceptance test** dari keduanya — acceptance test client isolation adalah pemilik B2, dan acceptance test logger isolation serta sensitive data protection adalah pemilik B3.

### Current condition
- Sanitization: diverifikasi via source inspection, belum melalui behavioral verification pada runtime.
- Request guard: diverifikasi via source inspection dan unit test, belum melalui behavioral verification pada runtime.
- Authorization: diverifikasi via source inspection, belum melalui behavioral verification pada runtime.
- Path safety: impor `tests/test_path_safety.py` berhasil (IMPORT_OK); klaim gagal impor ditandai UNKNOWN. Behavioral verification path safety belum dilakukan.
- Client isolation NOT VERIFIED (runtime `client_id=None`) — ditangani B2, bukan B1.
- Logger isolation NOT VERIFIED — ditangani B3, bukan B1.
- Beberapa hasil runtime sebelumnya berstatus REPORTED, belum diverifikasi ulang.

### Files affected
Tidak ada source code yang diubah dalam B1 (hanya verifikasi). Jika ditemukan gap, dokumentasikan sebagai temuan.

### Dependensi
- Temporary DataRoot terisolasi (bukan `D:\Badrun\Projects\tmp`).
- `.venv-scanner\Scripts\python.exe` (Python 3.14.10).
- `core/security.py`, `core/playwright_request_guard.py`, `core/authorization_manager.py`, `core/path_safety.py`.

### Risk
Sedang. Verifikasi runtime menyentuh path dan log. Harus menggunakan DataRoot sementara agar data pengguna tidak tercemar.

### Backup
Tidak diperlukan (DataRoot sementara, dibuang setelah verifikasi).

### Test plan
1. Siapkan temporary DataRoot di luar repository.
2. Set `AI_QA_DATA_DIR` ke temporary DataRoot.
3. Verifikasi behavioral sanitization (tidak ada secret/kredensial yang bocor dalam log/output).
4. Verifikasi behavioral request guard (redirect blocked, external origin blocked, sensitive query blocked).
5. Verifikasi behavioral authorization (fail closed saat otorisasi tidak valid).
6. Verifikasi behavioral path safety dengan kasus traversal/absolute/symlink.
7. Catat indikasi masalah client isolation dan logger isolation sebagai temuan untuk B2/B3, tanpa mengambil alih acceptance test keduanya.
8. Catat output aktual per level verifikasi; jangan mengubah DataRoot pengguna.

### Acceptance criteria
- Setiap area B1 (sanitization, request guard, authorization, path safety) divalidasi dengan output aktual dan dicatat VERIFIED / NOT VERIFIED / BLOCKED / UNKNOWN.
- Tidak ada status yang dinaikkan tanpa bukti aktual.
- Indikasi masalah B2/B3 dicatat sebagai temuan, tidak diverifikasi sebagai bagian B1.
- DataRoot pengguna tidak berubah.

### GO/NO-GO
**GO** jika verifikasi behavioral mencakup sanitization, request guard, authorization, dan path safety dengan output aktual tercatat.  
**NO-GO** jika tidak ada bukti runtime mencukupi atau verifikasi tidak dapat dilakukan.

### Rollback
Hapus temporary DataRoot setelah verifikasi. Tidak ada perubahan repository yang perlu dikembalikan.

---

## Fase B2 — Client Isolation dan Data Management

### Objective
Membuktikan isolasi multi-klien (`clients/<client_id>/projects/`) pada runtime dan menentukan rencana migrasi DataRoot lama.

### Current condition
Client isolation NOT VERIFIED. Runtime masih `client_id=None` (mode legacy). Semua project P1-3/P1-6 menggunakan `client_id=None`.

### Files affected
Tidak ada (hanya verifikasi). `core/data_paths.py`, `core/project_manager.py` dibaca read-only.

### Dependensi
- Temporary DataRoot terisolasi.
- `core/data_paths.py`, `core/project_manager.py`.

### Risk
Sedang. Verifikasi runtime menyentuh struktur direktori data.

### Backup
Tidak diperlukan.

### Test plan
1. Siapkan temporary DataRoot.
2. Jalankan `create_project` / `get_projects_dir` dengan dua `client_id` berbeda.
3. Verifikasi namespace terpisah dan tidak ada kebocoran antar klien.
4. Verifikasi mode legacy `client_id=None` masih kompatibel.
5. Catat output aktual.

### Acceptance criteria
- Dua `client_id` berbeda menghasilkan folder terpisah; tidak ada kebocoran data.
- Status dicetak VERIFIED / NOT VERIFIED / BLOCKED sesuai bukti.

### GO/NO-GO
**GO** jika isolasi dua client terbukti pada temporary DataRoot.  
**NO-GO** jika runtime tetap `client_id=None` tanpa bukti isolasi.

### Rollback
Hapus temporary DataRoot. Tidak ada perubahan repository.

---

## Fase B3 — Logger Isolation dan Sensitive Data Protection

### Objective
Membuktikan isolasi log per project/client dan sanitasi data sensitif pada logger runtime.

### Current condition
Logger isolation NOT VERIFIED. `core/logger.py` mendelegasikan sanitasi ke `core.security.sanitize_text` (diverifikasi via source), tetapi tidak ada bukti runtime isolasi logger.

### Files affected
Tidak ada (hanya verifikasi). `core/logger.py`, `core/security.py` dibaca read-only.

### Dependensi
- Temporary DataRoot terisolasi.
- `core/logger.py`, `core/security.py`.

### Risk
Rendah. Verifikasi read-only pada logger dengan DataRoot sementara.

### Backup
Tidak diperlukan.

### Test plan
1. Siapkan temporary DataRoot.
2. Jalankan operasi logging untuk dua project berbeda.
3. Verifikasi file log terisolasi per project dan tidak ada secret/kredensial dalam log.
4. Catat output aktual.

### Acceptance criteria
- Log per project terpisah; tidak ada secret terdeteksi dalam log output.
- Status dicatat VERIFIED / NOT VERIFIED / BLOCKED sesuai bukti aktual.

### GO/NO-GO
**GO** jika isolasi logger dan sanitasi terbukti dengan output aktual.  
**NO-GO** jika tidak ada bukti runtime mencukupi.

### Rollback
Hapus temporary DataRoot. Tidak ada perubahan repository.

---

## Fase B4 — Path Safety, Evidence Integrity, dan Test Isolation

### Objective
Meningkatkan isolasi antar test, memverifikasi integritas evidence, dan menguji path safety, termasuk penanganan `FileExistsError` yang menyebabkan error full regression pada `VIEWER16C`.

### Current condition
Full regression B0 REPORTED gagal (2 error `FileExistsError` pada `VIEWER16C`). Test isolation perlu ditingkatkan. `tests/test_path_safety.py` impor berhasil (IMPORT_OK), klaim gagal impor ditandai UNKNOWN.

### Files affected
Tidak ada source code produksi yang diubah kecuali dengan persetujuan. `tests/test_path_safety.py` tidak diubah atau diganti nama.

### Dependensi
- Temporary DataRoot terisolasi untuk pengujian test.
- `.venv-scanner\Scripts\python.exe`.

### Risk
Sedang. Perubahan test bisa mempengaruhi hasil regression. Harus dilakukan pada temporary DataRoot, bukan DataRoot pengguna.

### Backup
Cadangkan file test yang akan diubah ke folder timestamped sebelum edit (jika ada).

### Test plan
1. Identifikasi sumber `FileExistsError` pada `VIEWER16C` (baca source, jangan ubah VIEWER16C).
2. Uji path safety pada temporary DataRoot terisolasi.
3. Jalankan subset test terkait isolasi pada temporary DataRoot; catat hasil aktual.
4. Jangan mengulang full regression pada DataRoot pengguna.

### Acceptance criteria
- Sumber `FileExistsError` diketahui dan dicatat.
- Test isolasi berjalan pada temporary DataRoot tanpa kebocoran antar test.
- Hasil dicetak secara akurat (VERIFIED / REPORTED / NOT VERIFIED / UNKNOWN).

### GO/NO-GO
**GO** jika sumber error diketahui dan test isolasi diverifikasi pada temporary DataRoot.  
**NO-GO** jika sumber error tidak dapat ditentukan atau test isolasi gagal.

### Rollback
Kembalikan file test dari backup timestamped. Jangan mengubah VIEWER16C.

---

## Fase B5 — Scanner dan Playwright Reliability

### Objective
Memverifikasi keandalan scanner frontend dan Playwright pada browser lokal, termasuk penanganan redirect, 403 threshold, dan sensitive query.

### Current condition
Scanner dan Playwright sudah diverifikasi via source inspection dan unit test (P1-3, P1-6). Beberapa area masih NOT VERIFIED pada runtime.

### Files affected
Tidak ada (hanya verifikasi). `modules/frontend_scanner.py`, `core/playwright_request_guard.py`, `core/request_safety.py` dibaca read-only.

### Dependensi
- Temporary DataRoot terisolasi.
- `.venv-scanner\Scripts\python.exe` + Chromium (Playwright).

### Risk
Rendah. Verifikasi read-only dengan DataRoot sementara.

### Backup
Tidak diperlukan.

### Test plan
1. Siapkan temporary DataRoot.
2. Jalankan inspeksi homepage/gambar/tautan pada local test site.
3. Verifikasi redirect blocked, external origin blocked, sensitive query blocked, 403 threshold.
4. Catat output aktual.

### Acceptance criteria
- Kontrol keamanan scanner terbukti pada runtime (atau ditandai NOT VERIFIED jika tidak ada bukti).
- Tidak ada bypass CAPTCHA/WAF.

### GO/NO-GO
**GO** jika kontrol keamanan utama diverifikasi atau ditandai NOT VERIFIED dengan alasan.  
**NO-GO** jika ada kontrol keamanan yang tidak dapat diverifikasi dan berisiko.

### Rollback
Hapus temporary DataRoot. Tidak ada perubahan repository.

---

## Fase B6 — End-to-End Workflow dan Document Generation

### Objective
Memverifikasi alur kerja menyeluruh (end-to-end) dan generate dokumen (UAT/User Guide) pada runtime.

### Current condition
Beberapa fitur E2E sudah diverifikasi (P1-6), tetapi dokumentasi User Guide masih bergantung pada Generic UAT inspection terlebih dahulu.

### Files affected
Tidak ada (hanya verifikasi). `modules/qa_workflow.py`, `modules/documentation_generator.py`, `agent.py` dibaca read-only.

### Dependensi
- Temporary DataRoot terisolasi.
- `.venv-scanner\Scripts\python.exe`.

### Risk
Rendah. Verifikasi read-only dengan DataRoot sementara.

### Backup
Tidak diperlukan.

### Test plan
1. Siapkan temporary DataRoot.
2. Jalankan alur unified QA dari awal hingga akhir (E2E).
3. Verifikasi generate dokumen dan penyimpanan report.
4. Catat output aktual.

### Acceptance criteria
- Alur E2E berjalan dengan benar atau ditandai NOT VERIFIED/BLOCKED.
- Hasil dicatat secara akurat.

### GO/NO-GO
**GO** jika alur E2E utama diverifikasi.  
**NO-GO** jika alur E2E tidak dapat diverifikasi.

### Rollback
Hapus temporary DataRoot. Tidak ada perubahan repository.

---

## Fase B7 — AI Integration dan Portability

### Objective
Memutuskan integrasi AI (default disabled), mengevaluasi keamanan egress data, dan memverifikasi portabilitas/fresh-clone pada perangkat kedua.

### Current condition
AI mode default disabled, tidak ada layanan Ollama eksternal. BL-09 (fresh-clone perangkat kedua) BLOCKED butuh izin akses.

### Files affected
Tidak ada (hanya verifikasi). `core/ai_provider.py`, `modules/ai_integration.py`, `Install_AI_QA_Assistant.ps1`, `run_ai_qa_assistant.ps1` dibaca read-only.

### Dependensi
- Akses perangkat kedua dan izin pengguna (untuk BL-09).
- Kebijakan AI/privasi.

### Risk
Sedang. Perlu izin pengguna dan perangkat eksternal. Tidak boleh dipaksa tanpa izin.

### Backup
Tidak diperlukan pada repository utama.

### Test plan
1. Evaluasi integrasi AI library-only (keputusan integrasi vs pemisahan).
2. Jika izin diberikan, jalankan instalasi bersih pada perangkat kedua dan verifikasi portabilitas.
3. Catat hasil aktual.

### Acceptance criteria
- Keputusan AI tercatat dengan alasan yang jelas.
- Portabilitas perangkat kedua VERIFIED atau BLOCKED (dengan alasan izin).

### GO/NO-GO
**GO** jika keputusan AI dan portabilitas tercatat.  
**NO-GO** (BLOCKED) jika tidak ada izin untuk perangkat kedua.

### Rollback
Tidak ada perubahan pada repository utama.

---

## Fase B8 — Full Regression, Release Readiness, dan Final Verification

### Objective
Menjalankan full regression pada build akhir, menentukan kesiapan rilis, dan melakukan verifikasi final sebelum release.

### Current condition
Belum ada full regression yang lulus penuh pada build saat ini (B0: 686 tests, errors=2, exit code=1, NOT PASSING). P1-5 sebelumnya melaporkan 693 tests OK.

### Files affected
Tidak ada (hanya verifikasi). Jika diperlukan perbaikan source code, dilakukan dengan persetujuan pengguna terpisah.

### Dependensi
- Hasil B1 sampai B7 harus dicetak secara akurat.
- Temporary DataRoot untuk pengujian (jangan gunakan DataRoot pengguna).

### Risk
Sedang. Full regression bisa menemukan error baru. Harus dilakukan pada temporary DataRoot.

### Backup
Cadangkan hasil test ke folder timestamped sebelum dibandingkan.

### Test plan
1. Jalankan full regression pada temporary DataRoot (jangan pada DataRoot pengguna).
2. Bandingkan hasil dengan P1-5 (693 OK) dan B0 (686, errors=2, NOT PASSING).
3. Tentukan GO/NO-GO rilis berdasarkan hasil verifikasi B1-B8.

### Acceptance criteria
- Full regression dijalankan dengan output aktual.
- Keputusan GO/NO-GO rilis dicatat dengan alasan yang jelas.
- Area NOT VERIFIED terisolasi dan dokumentasi dengan batasan jelas.

### GO/NO-GO
**GO** jika semua kontrol keamanan utama VERIFIED dan area NOT VERIFIED memiliki batasan yang jelas.  
**NO-GO** jika ada area kritis yang belum diverifikasi dan berisiko rilis.

### Rollback
Tidak ada (hanya dokumen keputusan). Keputusan dapat diubah ulang dengan bukti baru.

---

## Ringkasan GO/NO-GO untuk Memulai B1

Berdasarkan kondisi saat ini:
- Working tree masih memiliki file dokumen/checkpoint yang belum di-commit (10 untracked sebelum B0, ditambah 2 file B0; total 12 untracked + 1 modified pre-B0).
- HEAD == origin/master, sinkron penuh.
- Tidak ada source code yang diubah.
- DataRoot tidak diubah.
- Client isolation dan logger isolation NOT VERIFIED.

**Rekomendasi: GO untuk memulai B1** (security hardening dan behavioral verification), **setelah** aktivitas penutupan B0 (commit dokumentasi) diselesaikan jika pengguna memilih untuk melakukannya, dan hanya menggunakan temporary DataRoot untuk verifikasi runtime. B1 **tidak dimulai** tanpa instruksi baru atau persetujuan eksplisit dari pengguna.

---

**Akhir Roadmap.** Dokumentasi perencanaan saja; tidak ada source code, konfigurasi, DataRoot, data proyek, evidence, report, atau log yang diubah sebagai bagian dari dokumen ini.
