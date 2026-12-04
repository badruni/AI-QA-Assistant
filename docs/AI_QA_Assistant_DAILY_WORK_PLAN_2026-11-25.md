# Jadwal Kerja Harian — AI QA Assistant + MyDreamZone (v2.0)

**Versi:** 2.0
**Tanggal efektif:** 1 Desember 2026 (Asia/Jakarta)
**Menggantikan:** v1.0 (25 November 2026)
**Acuan roadmap:** `MASTER_PROJECT_ROADMAP_ACCEPTANCE_CRITERIA.md` v2.0
**Target terdekat:** demo Website end-to-end, Jumat 4 Desember 2026
**Jam kerja:** 8–12 jam per hari, Senin–Jumat; Sabtu/Minggu libur
**Hari libur yang diasumsikan:** 25 Desember 2026 dan 1 Januari 2027

> Jadwal ini adalah rencana, bukan jaminan. Tanggal lama tidak dipertahankan hanya karena sudah tertulis. Beban kerja disusun ulang berdasarkan kondisi repository per 1 Desember 2026. CMS, Security Assessment, n8n, dan behavioral testing 57 kategori **tidak** dijanjikan selesai pada tanggal demo.

---

## 1. Posisi aktual terhadap Daily Plan v1.0

Plan v1.0 mulai Kamis 26 November 2026 dengan 25 hari kerja. Per 1 Desember 2026:

| Hari plan lama | Tanggal | Deliverable | Realisasi | Variance |
|---|---|---|---|---|
| Hari 1 | 26 Nov | Verifikasi dokumen + audit awal | Sebagian; fokus bergeser ke Living QA Playground | **PARTIAL** |
| Hari 2 | 27 Nov | Matriks requirement/test | Matriks bertanggal 28 Nov | **Terlambat 1 hari kerja** |
| Hari 3 | 30 Nov | Audit navigasi/layout | Tidak dikerjakan; hari dipakai checkpoint L/M/N | **Terlambat 1 hari kerja** |
| Hari 4 | 1 Des | Audit hero/carousel/CTA | Tidak dikerjakan; hari dipakai rebaseline dokumen | **Bergeser** |
| Hari 9 | 8 Des | Desain CMS | U6.0 selesai 1 Des (lebih cepat), tetapi implementasi belum | **Desain selesai; implementasi bergeser** |

Penyebab utama: realokasi ke pekerjaan U1–U5 (test management, execution, AI), findings, audit, dan desain U6. Tidak ada timesheet jam kerja aktual, sehingga proyeksi berbasis jam **UNKNOWN**.

**Kesimpulan:** rencana lama tidak lagi menjadi acuan. Jadwal v2.0 dimulai 1 Desember 2026.

---

## 2. Aturan pelaksanaan

1. Satu blok hari = satu checkpoint utama dengan hasil yang dapat diverifikasi.
2. Jangan menandai `Pass` tanpa hasil aktual dan evidence.
3. Jangan memakai mock result/evidence untuk menutupi fitur yang belum siap.
4. Jika acceptance criteria belum terpenuhi, catat `PARTIAL`/`BLOCKED` dan geser pekerjaan berikutnya.
5. Backup sebelum perubahan besar.
6. Perbarui matriks requirement pada setiap checkpoint yang mengubah status.
7. Jangan menambah scope baru untuk mengejar tanggal.
8. Jangan commit/push tanpa instruksi eksplisit.
9. Jangan menjalankan aksi destruktif pada target nyata.
10. Jangan bypass CAPTCHA/Cloudflare/WAF; catat `BLOCKED`.

### Pembagian waktu harian (10 jam, dapat disesuaikan)

| Aktivitas | Alokasi |
|---|---:|
| Review checkpoint, tujuan, audit kondisi | 1 jam |
| Implementasi/integrasi | 5 jam |
| Unit/integration test | 2 jam |
| E2E/pemeriksaan manual/evidence | 1 jam |
| Dokumentasi, matriks, backup, checkpoint | 1 jam |

---

## 3. Jadwal 1 Desember 2026 – 8 Januari 2027

### D0 — Selasa, 1 Desember 2026 — Rebaseline dokumen (checkpoint ini)

**Fokus:** menetapkan roadmap v2.0, daily plan v2.0, matriks v0.2, dan checkpoint.

**Pekerjaan:**
1. Periksa kondisi repository dan status Git.
2. Periksa dokumen roadmap, daily plan, matriks, release checklist, U1–U6, checkpoint.
3. Buat backup dokumen yang diubah.
4. Perbarui dokumen target.
5. Validasi konsistensi dan hash.

**Output:** Master Roadmap v2.0, Daily Work Plan v2.0, Requirements Test Matrix v0.2, Release Readiness Checklist yang diselaraskan, checkpoint rebaseline.

**Acceptance criteria:** seluruh dokumen target diperbarui; tidak ada source/test/config/DataRoot berubah; backup tersedia; tidak ada klaim tanpa bukti.

**Checkpoint:** `AI_QA_Assistant_CHECKPOINT_2026-12-01_ROADMAP_REBASELINE.md`.

---

### D1 — Rabu, 2 Desember 2026 — Integrasi demo 1

**Fokus:** discovery → skenario → review → eksekusi.

**Pekerjaan:**
1. Siapkan satu project demo dengan target Playground lokal yang diizinkan.
2. Jalankan website discovery dan catat halaman/komponen aktual.
3. Hubungkan hasil discovery ke rule-based scenario generator.
4. Jalankan AI scenario generator (opsional) dan pastikan status draft/review.
5. Tinjau skenario; tandai yang disetujui/ditolak.
6. Buat Test Run dari skenario yang didukung.
7. Jalankan execution engine dan catat status aktual.
8. Verifikasi evidence terdaftar dan hash valid.

**Output:** satu alur discovery → skenario → review → execution yang dapat diulang, dengan hasil dan evidence aktual.

**Acceptance criteria:**
- Tidak ada skenario yang dijalankan tanpa review.
- Skenario yang tidak didukung berstatus `Not Run`/`Blocked`, bukan `Pass`.
- Evidence terverifikasi.
- Tidak ada data sensitif pada log/evidence.

**Risiko:** integrasi scenario→execution belum pernah diuji end-to-end; siapkan waktu perbaikan.

**Checkpoint:** `AI_QA_Assistant_CHECKPOINT_2026-12-02_DEMO_INTEGRATION_1.md`.

---

### D2 — Kamis, 3 Desember 2026 — Integrasi demo 2

**Fokus:** hasil eksekusi → Website UAT; discovery → Website User Guide; traceability.

**Pekerjaan:**
1. Hubungkan Test Run result ke UAT draft: actual result, status, evidence.
2. Lengkapi bagian UAT sesuai struktur `Sample-UAT.docx`.
3. Hasilkan Website User Guide dari halaman/navigasi/fitur yang diamati.
4. Tambahkan referensi evidence yang sudah diverifikasi.
5. Uji traceability: dokumen → test case → execution → evidence.
6. Pastikan dokumen tidak memuat hasil yang belum dijalankan.

**Output:** draft Website UAT dan Website User Guide berbasis data aktual.

**Acceptance criteria:**
- UAT memuat status aktual, bukan template kosong untuk item yang sudah diuji.
- User Guide hanya memuat fitur yang diamati.
- Evidence yang disertakan lolos verifikasi.
- Tidak ada instruksi untuk fitur yang tidak ditemukan.

**Checkpoint:** `AI_QA_Assistant_CHECKPOINT_2026-12-03_DEMO_INTEGRATION_2.md`.

---

### D3 — Jumat, 4 Desember 2026 — Demo dan Go/No-Go

**Fokus:** acceptance run, render DOCX, demo, keputusan.

**Pekerjaan:**
1. Jalankan alur demo dari awal pada project bersih.
2. Hasilkan Website UAT dan Website User Guide.
3. Render DOCX dari versi konten yang disetujui.
4. Periksa acceptance criteria demo (Roadmap Bagian 5.6).
5. Catat known issues dan keputusan Go/No-Go.
6. Sisa waktu: perbaikan kecil yang tidak berisiko.

**Output:** dua dokumen demo, bukti eksekusi, checklist acceptance, keputusan Go/No-Go.

**Acceptance criteria demo:** seluruh 10 item Roadmap §5.6 terpenuhi. Jika tidak, hasilnya `PARTIAL`, bukan PASS.

**Checkpoint:** `AI_QA_Assistant_CHECKPOINT_2026-12-04_WEBSITE_DEMO.md`.

---

### D4 — Senin, 7 Desember 2026 — Stabilisasi pasca-demo

**Fokus:** perbaikan defect demo dan regression.

**Pekerjaan:**
1. Perbaiki defect blocker/major dari demo.
2. Jalankan test relevan.
3. Perbarui matriks requirement.
4. Catat pelajaran dan risiko untuk CMS.

**Output:** baseline demo stabil; daftar defect tersisa.

**Acceptance criteria:** tidak ada regresi pada alur demo; defect tersisa tercatat.

**Checkpoint:** `AI_QA_Assistant_CHECKPOINT_2026-12-07_DEMO_STABILIZATION.md`.

---

### D5 — Selasa 8 s/d Jumat 11 Desember 2026 — U6.1 Fondasi CMS

**Fokus:** server, config, SQLite, migrasi, seed, auth/session, security headers, role dasar, proteksi route, dashboard read-only, unit test.

**Output:** CMS lokal yang dapat dijalankan manual di `127.0.0.1:8001`, login/logout, session, route protection, seed interaktif.

**Acceptance criteria:**
- Login valid/invalid, logout, session expiry diuji.
- Route tanpa izin ditolak di server.
- Password di-hash (PBKDF2), tidak pernah dicetak.
- Seed non-interaktif gagal tertutup.
- Data di `%AI_QA_DATA_DIR%/playground_cms`.
- Unit test dasar lulus.

**Dependensi:** D1, D6, D7 (sudah final); D8/D9 belum menghambat U6.1.

**Checkpoint:** `AI_QA_Assistant_CHECKPOINT_2026-12-11_U6_1.md`.

---

### D6 — Senin 14 s/d Rabu 16 Desember 2026 — U6.2 RBAC

**Fokus:** users/roles/permissions CRUD, matrix permission, settings, audit log read-only.

**Acceptance criteria:** matrix role teruji; route denial teruji; admin terakhir terlindungi; audit log tidak dapat diubah dari UI.

**Checkpoint:** `AI_QA_Assistant_CHECKPOINT_2026-12-16_U6_2.md`.

---

### D7 — Kamis 17 s/d Senin 21 Desember 2026 — U6.3 Page, banner, media

**Fokus:** page management (SEO, konten ID/EN), banner, media library.

**Acceptance criteria:** CRUD + validasi + upload aman + pagination + konfirmasi hapus; SVG ditolak; path traversal dicegah; file disimpan di DataRoot.

**Dependensi:** D8 (bilingual), D9 (validasi gambar) harus diputuskan sebelum form final.

**Checkpoint:** `AI_QA_Assistant_CHECKPOINT_2026-12-21_U6_3.md`.

---

### D8 — Selasa 22 s/d Kamis 24 Desember 2026 — U6.4 Artikel, kategori, menu, Public API, integrasi frontend

**Fokus:** articles/categories, menus, Public JSON API (D2), integrasi frontend minimal + fallback (D3).

**Acceptance criteria:** konten published tampil di frontend; draft tidak; CORS exact-origin; fallback statis bekerja; 7 endpoint GET-only sesuai D2.

**Checkpoint:** `AI_QA_Assistant_CHECKPOINT_2026-12-24_U6_4.md`.

---

### D9 — Senin 28 s/d Selasa 29 Desember 2026 — U6.5 CMS test suite, seed/reset, User Guide CMS awal

**Fokus:** unit/integration/E2E CMS, reset dataset, kerangka User Guide CMS.

**Acceptance criteria:** suite CMS lulus; reset tidak menyentuh data klien; User Guide CMS awal hanya memuat fitur yang terverifikasi.

**Checkpoint:** `AI_QA_Assistant_CHECKPOINT_2026-12-29_U6_5.md`.

---

### D10 — Rabu 30 s/d Kamis 31 Desember 2026 — U6.6 Integrasi scanner (bagian 1)

**Fokus:** `cms_session`, multi-origin guard/authorization, scope `cms_authenticate` + `cms_read`, awal `cms_inspection`.

**Acceptance criteria sementara:** session aman; tidak ada `cms_mutation`; guard tetap berlaku; belum ada klaim CMS inspection selesai.

**Checkpoint:** `AI_QA_Assistant_CHECKPOINT_2026-12-31_U6_6_PART1.md`.

---

### D11 — Senin 4 s/d Rabu 6 Januari 2027 — U6.6 lanjutan + U6.7 hardening

**Fokus:** selesaikan `cms_inspection`, report `cms_exploration`, security test, session expiry, access restricted, full regression.

**Acceptance criteria:** CMS inspection hanya pada halaman diizinkan; evidence/report terhubung; baseline regression tidak turun; acceptance U6 terpenuhi.

**Checkpoint:** `AI_QA_Assistant_CHECKPOINT_2027-01-06_U6_7.md`.

---

### D12 — Kamis 7 s/d Jumat 8 Januari 2027 — Buffer CMS

**Fokus:** perbaikan blocker/major, retest, stabilisasi.

**Aturan:** buffer bukan scope baru. Jika tidak diperlukan, gunakan untuk regression dan dokumentasi.

**Checkpoint:** `AI_QA_Assistant_CHECKPOINT_2027-01-08_CMS_BUFFER.md`.

---

## 4. Jadwal 11 Januari – 5 Februari 2027

### D13 — Senin 11 s/d Jumat 15 Januari 2027 — CMS UAT + CMS User Guide

**Fokus:** integrasi hasil CMS scanning/test run ke CMS UAT dan CMS User Guide.

**Acceptance criteria:**
- CMS UAT mengikuti `Sample-UAT.docx`, memuat menu/role/CRUD yang benar-benar terverifikasi.
- CMS User Guide mengikuti `Sample-User_Guide_CMS.docx`, memuat login/dashboard/menu/field/tombol yang diamati.
- CRUD hanya ditulis jika benar-benar diuji.
- Evidence terverifikasi dan traceability tersedia.
- Tidak ada klaim untuk fitur yang tidak ditemukan.

**Prasyarat:** U6.6/U6.7 selesai dan data CMS test run tersedia. Jika belum, blok ini digeser; jangan membuat dokumen fiktif.

**Checkpoint:** `AI_QA_Assistant_CHECKPOINT_2027-01-15_CMS_DOCUMENTS.md`.

---

### D14 — Senin 18 s/d Jumat 22 Januari 2027 — Catalog coverage + browser session

**Fokus:**
1. Lengkapi status discovery/behavioral untuk 57 kategori berdasarkan pengujian aktual.
2. Implementasikan persistent browser profile, manual session, authorized session reuse.
3. Uji isolasi profile per project dan larangan secret di log/evidence.
4. Uji skenario `BLOCKED` saat challenge.

**Acceptance criteria:**
- Tidak ada klaim 57 behavioral pass tanpa bukti per komponen.
- Profile tersimpan di DataRoot, tidak masuk Git.
- Tidak ada bypass CAPTCHA/Cloudflare/WAF/stealth/proxy rotation.
- `functional_scan` dan `security_assessment` terpisah.

**Checkpoint:** `AI_QA_Assistant_CHECKPOINT_2027-01-22_CATALOG_SESSION.md`.

---

### D15 — Senin 25 s/d Jumat 29 Januari 2027 — Release validation + portability

**Fokus:** full suite, fresh clone, installer Playground/CMS, backup/restore, localhost binding, DataRoot separation, security checks, Go/No-Go.

**Acceptance criteria:**
- Full unit/integration/E2E tercatat.
- Fresh clone/folder bersih berhasil atau gagal terdokumentasi.
- Backup/restore tidak kehilangan data.
- Hanya bind localhost.
- Tidak ada secret pada artefak.
- Release checklist terisi dengan bukti.

**Checkpoint:** `AI_QA_Assistant_CHECKPOINT_2027-01-29_RELEASE_VALIDATION.md`.

---

### Buffer — Senin 1 s/d Jumat 5 Februari 2027

Hanya untuk:
- perbaikan blocker/major;
- regression flaky;
- pengulangan fresh clone/installer;
- final audit dan dokumentasi.

Bukan untuk fitur baru.

---

## 5. Setelah rilis core (opsional, tidak dijanjikan)

| Pekerjaan | Prasyarat | Status |
|---|---|---|
| Security Assessment (scope terpisah) | Core + CMS stabil; otorisasi teruji | Opsional |
| n8n integration (N0–N8) | API/auth/audit/boundary stabil | Opsional |
| Git Manager UI | Release core selesai | Tertunda |
| U6.8 CMS mutation | Persetujuan eksplisit; non-produksi | Opsional |

---

## 6. Dependensi utama

| Pekerjaan | Dependensi |
|---|---|
| Demo Website | U1–U5 modules; discovery; report/evidence; document generator |
| UAT Website | Test Run result + evidence terverifikasi |
| Website User Guide | Discovery + observasi navigasi/fitur |
| U6.1 | D1, D6, D7 |
| U6.3 | D8, D9 |
| U6.4 | U6.2, U6.3, D2, D3 |
| U6.6 | U6.5, D10, D11 |
| CMS UAT/Guide | U6.6/U6.7 + CMS test data |
| Browser session | Core stabil; kebijakan keamanan disetujui |
| Release | Seluruh milestone + fresh clone |

---

## 7. Risiko jadwal

| Risiko | Pemicu | Respons |
|---|---|---|
| Integrasi demo melebihi 2 hari | UAT generator butuh perubahan besar | Kurangi scope demo ke alur inti; laporkan PARTIAL |
| AI review belum siap | UI review belum terhubung | Gunakan rule-based + review manual; AI opsional |
| CMS U6.1 melebihi 4 hari | Schema/auth lebih kompleks | Gunakan buffer 7–8 Jan; jangan potong test |
| D8/D9 belum diputuskan | Menghambat U6.3 | Selesaikan sebelum 17 Des |
| CMS inspection melebihi estimasi | Multi-origin/session rumit | Geser dokumen CMS; jangan klaim selesai |
| Browser session berisiko secret | Profil menyimpan cookie | Isolasi DataRoot, audit log, test |
| WAF/CAPTCHA pada target | Scan terhenti | Catat BLOCKED; jangan bypass |
| Waktu habis | Banyak milestone bergeser | Gunakan buffer; kurangi scope opsional, bukan verifikasi |

---

## 8. Status dan definisi selesai

- **Belum dimulai:** belum ada pekerjaan.
- **Berjalan:** sedang dikerjakan.
- **Selesai:** deliverable + acceptance criteria + test/evidence terverifikasi.
- **PARTIAL:** deliverable ada, sebagian acceptance belum terpenuhi.
- **BLOCKED:** tidak dapat dilanjutkan karena dependensi/akses.
- **Tertunda:** sengaja digeser.

Satu blok dianggap selesai hanya jika:
1. Deliverable tersedia.
2. Acceptance criteria diperiksa.
3. Test relevan dijalankan dan hasil aktual dicatat.
4. Evidence tersedia untuk klaim yang membutuhkan bukti.
5. Matriks diperbarui.
6. Checkpoint mencatat selesai/belum/risiko/next.

---

## 9. Catatan scope

- Jadwal ini mengikuti Roadmap v2.0.
- Empat dokumen output adalah requirement wajib, tetapi CMS UAT/Guide bergantung pada CMS.
- Security Assessment dan n8n tidak menjadi syarat demo/rilis core.
- 57 kategori tidak dijanjikan lulus behavioral testing secara menyeluruh.
- Git Manager UI tetap tertunda.
- Tidak ada fitur baru di luar roadmap tanpa persetujuan.

---

## 10. Riwayat versi

| Versi | Tanggal | Perubahan |
|---|---|---|
| 1.0 | 2026-11-25 | Jadwal 25 hari kerja, target 31 Desember 2026, buffer 8 Januari 2027 |
| 2.0 | 2026-12-01 | Rebaseline: demo Website 4 Desember, CMS U6.1–U6.7 setelah demo, dokumen CMS, catalog/session, release, buffer 1–5 Februari 2027 |

Dokumen v1.0 utuh tersimpan di `backups/before_roadmap_rebaseline_20261201_114600/`.
