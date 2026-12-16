# Master Project Roadmap & Acceptance Criteria — v2.0

## AI QA Assistant + Built-in QA Playground (MyDreamZone)

**Versi:** 2.0
**Tanggal:** 1 Desember 2026 (Asia/Jakarta)
**Status:** Rebaseline aktif. Menggantikan v1.0 (25 November 2026) sebagai acuan perencanaan.
**Dokumen pendamping:** `AI_QA_Assistant_DAILY_WORK_PLAN_2026-11-25.md` (v2.0), `REQUIREMENTS_TEST_MATRIX.md` (v0.2), `RELEASE_READINESS_CHECKLIST.md`, `AI_QA_Assistant_U6_0_CMS_DESIGN.md`, `AI_QA_Assistant_U6_CMS_INSPECTION_ASSESSMENT.md`.
**Jam kerja rencana:** Senin–Jumat, 8–12 jam per hari; Sabtu dan Minggu libur.

> Dokumen ini adalah perencanaan. Tidak ada source code, test code, konfigurasi aplikasi, database, DataRoot, atau data klien yang diubah. Tidak ada scanner, server, atau test suite yang dijalankan untuk menyusun dokumen ini. Status implementasi di bawah dipisahkan menjadi VERIFIED, REPORTED, UNKNOWN, dan BLOCKED.

---

## 0. Ringkasan perubahan v2.0

1. Menetapkan **empat jenis dokumen output wajib**: Website UAT, CMS UAT, Website User Guide, CMS User Guide.
2. Menetapkan **prioritas demo 4 Desember 2026** pada alur end-to-end Website; CMS menjadi pekerjaan lanjutan.
3. Memasukkan pekerjaan yang sudah ada di repository (U1–U5) sebagai milestone historis, bukan sebagai rencana baru.
4. Mempertahankan keputusan U6 (D1–D7, D10) dan seluruh fase U6.1–U6.7 tanpa perubahan arsitektur.
5. Memisahkan **source implementation status**, **discovery status**, dan **behavioral verification status** untuk katalog 57 kategori.
6. Menambahkan **browser session support** dengan batas keamanan eksplisit.
7. Memisahkan **Security Assessment** sebagai modul opsional dengan authorization scope sendiri.
8. Mempertahankan **n8n** sebagai opsi workflow automation yang decoupled dan tidak menjadi dependency.
9. Menghapus ketergantungan pada tanggal lama yang tidak lagi realistis; jadwal baru ada di Daily Work Plan v2.0.
10. Mencatat perbedaan dokumen lama vs kondisi repository, termasuk roadmap drift dan checkpoint G yang tidak ditemukan.

---

## 1. Tujuan proyek

AI QA Assistant adalah aplikasi QA lokal/portabel yang membantu QA Engineer:

1. Melakukan discovery dan scanning website (frontend).
2. Memahami struktur halaman dan komponen website.
3. Mengklasifikasikan komponen berdasarkan katalog universal.
4. Menghasilkan skenario pengujian yang sesuai dengan isi website.
5. Menjalankan test case yang didukung execution engine.
6. Mengumpulkan evidence berdasarkan eksekusi nyata.
7. Menghasilkan dokumen UAT dan laporan pengujian (Website UAT Report).
8. Menghasilkan Website User Guide berdasarkan hasil scan website (melalui Engine dan AI).
9. Pada tahap V2, melakukan discovery/scanning CMS serta menghasilkan CMS UAT Report dan CMS User Guide (melalui Engine dan AI).

Aplikasi harus tetap berfungsi tanpa AI. AI hanya peningkatan kemampuan dan bukan sumber kebenaran. Skenario/expected result dari AI adalah draft yang wajib ditinjau. Status aktual, Finding, dan evidence hanya boleh berasal dari pengujian yang benar-benar dilakukan.

MyDreamZone tetap menjadi **Built-in QA Playground** lokal untuk dua target:
1. Frontend MyDreamZone (target V1).
2. CMS MyDreamZone yang belum dibangun (target V2).

Git Manager dipertahankan; penyempurnaan UI-nya tetap ditunda.

---

## 2. Prinsip, batasan, dan definisi status

### 2.1 Prinsip kerja

- Kerjakan satu checkpoint terukur pada satu waktu.
- Jangan mengklaim fitur/test lulus tanpa bukti aktual.
- Backup sebelum perubahan besar; verifikasi backup.
- Source code terpisah dari DataRoot.
- Data setiap client terisolasi.
- Update aplikasi tidak menghapus project data, report, evidence, atau log.
- Setiap perangkat membuat virtual environment sendiri.
- Jangan menambah dependency tanpa alasan dan keputusan.
- Gunakan kembali modul progress, logging, evidence, keamanan, request guard, report, dan data path yang ada.
- Playground/CMS bind ke `127.0.0.1` dan tidak berjalan otomatis.
- Tidak melakukan bypass CAPTCHA, Cloudflare, WAF, autentikasi, atau kontrol keamanan target.
- Hentikan pemindaian pada batas 403 yang dikonfigurasi.
- Jangan mencatat password, token, cookie, session secret, atau data sensitif ke log/report/evidence.
- Jangan membuat mock result atau evidence buatan untuk menutupi fitur yang belum siap.

### 2.2 Definisi status bukti

| Status | Makna |
|---|---|
| **VERIFIED** | Dibuktikan melalui artefak yang diperiksa langsung atau perintah yang dijalankan pada sesi ini |
| **REPORTED** | Dilaporkan oleh checkpoint/dokumen, tetapi tidak dijalankan ulang pada sesi ini |
| **UNKNOWN** | Belum ada bukti yang cukup |
| **BLOCKED** | Tidak dapat diselesaikan karena kondisi/dependensi yang belum tersedia |

### 2.3 Definisi status pekerjaan

- **Selesai**: implementasi dan verifikasi tercatat.
- **Berjalan**: sebagian dikerjakan.
- **Belum**: belum ada bukti penyelesaian.
- **Tertunda**: sengaja tidak diprioritaskan.
- **Opsional**: tidak menjadi syarat demo/rilis core.

Persentase proyek tidak boleh dihitung dari jumlah file atau tampilan. Lihat Bagian 14.

---

## 3. Kondisi repository aktual per 1 Desember 2026

Pemeriksaan dilakukan read-only terhadap struktur repository, `git status`, daftar modul, daftar test, menu `agent.py`, dan dokumen U1–U6.

### 3.1 Snapshot yang dapat dibuktikan

| Area | Kondisi | Status |
|---|---|---|
| Branch/commit | `master`, commit `bbe37bb` (Checkpoint N) | **VERIFIED** |
| Working tree | 9 file tracked modified, 43+ untracked; belum ada commit baru | **VERIFIED** |
| `core/` | 26 modul Python, termasuk `ai_provider`, `ai_scenario_generator`, `test_case_model`, `test_scenario_generator`, `test_execution_engine`, `test_run_manager`, `findings`, `finding_classifier` | **VERIFIED** (daftar file) |
| `modules/` | 6 modul: frontend scanner, discovery, generic UAT, authentication discovery, workflow, documentation generator | **VERIFIED** |
| `tests/` | 54 modul `test_*.py` | **VERIFIED** |
| Menu `agent.py` | 13 menu, termasuk Test Run Manager dan AI-Assisted Scenario Generator | **VERIFIED** |
| Document engine | `document_content_model` mendukung `UAT`, `User_Guide_Web`, `User_Guide_CMS`; `document_manager`, `docx_renderer`, dan `modules/documentation_generator.py` tersedia | **VERIFIED** |
| CMS source | Tidak ada CMS di `local_test_site`; U6.1 belum dimulai | **VERIFIED** (struktur folder) + **REPORTED** (assessment) |
| Dashboard | Tidak ada modul dashboard di `core/`/`modules/` | **VERIFIED** |
| n8n | Tidak ada implementasi; hanya usulan | **VERIFIED** (tidak ada kode) |
| Test counts | 545 PASS / 0 FAIL / 3 SKIP (U5 FINAL); 16/16 E2E; 41/41 QA Labs | **REPORTED** — tidak dijalankan ulang |
| Symlink tests | 3 test di-skip karena WinError 1314 | **REPORTED** + **BLOCKED** pada host ini |
| Second laptop | Belum divalidasi | **BLOCKED** (akses perangkat) |
| External WAF/Cloudflare | Hanya fixture lokal | **BLOCKED** (butuh target berizin) |

### 3.2 Perbedaan dokumen lama vs kondisi aktual

| Perbedaan | Dampak | Tindakan v2.0 |
|---|---|---|
| Roadmap v1.0 menyebut 56 kategori; matriks v0.1 memakai 57 (CMP-057 Accordion) | Definisi katalog tidak konsisten | v2.0 memakai **57 kategori utama** (CMP-001–CMP-057) + 16 extension terpisah |
| Roadmap v1.0 tidak memuat U1–U5 | Status proyek terlihat lebih rendah dari kenyataan | U1–U5 dimasukkan sebagai milestone selesai (REPORTED) |
| Checkpoint I mengunci urutan J–N, tetapi pekerjaan berlanjut ke O–T dan U1–U5 | Roadmap drift | v2.0 mencatat urutan aktual dan tidak mengklaim urutan lama masih berlaku |
| Daily Plan v1.0 menargetkan CMS selesai 16 Desember | Tidak realistis karena CMS belum dimulai | Jadwal CMS digeser; demo website diprioritaskan |
| Tidak ada Checkpoint G | Riwayat milestone tidak lengkap | Dicatat sebagai **UNKNOWN**; tidak diisi dengan asumsi |
| Tidak ada CHANGELOG khusus | Riwayat perubahan tersebar di checkpoint | Checkpoint tetap menjadi sumber riwayat; CHANGELOG dicatat sebagai gap dokumentasi |
| Roadmap v1.0 menyebut 4–7 minggu | Tidak sesuai dengan sisa scope CMS + dokumen + release | Estimasi diganti rentang per milestone dengan buffer |

---

## 4. Empat jenis dokumen output — requirement wajib

Keempat dokumen adalah **output berbeda**, tetapi tidak memerlukan empat engine terpisah. Arsitektur reusable:

- satu Scenario Generation Engine dengan konteks Website/CMS;
- satu TestCase Model dan Execution Engine;
- satu Evidence Manager dan Report Engine;
- satu User Guide Generator dengan template Website dan CMS;
- pemisahan konteks, data, evidence, konfigurasi, dan output.

### 4.1 Requirement output

| ID | Dokumen | Target | Versi Rilis | Sumber data | Template acuan | Acceptance criteria inti | Milestone |
|---|---|---|---|---|---|---|---|
| **RQ-DOC-01** | Website UAT | Website | V1 | Discovery + skenario + hasil eksekusi + evidence | `Sample-UAT.docx` | Hanya halaman/fitur yang ditemukan; langkah, data uji, expected result; status aktual; evidence tertaut; adaptif terhadap jenis website | J (demo) |
| **RQ-DOC-02** | CMS UAT | CMS | V2 | CMS discovery + role/permission + hasil eksekusi | `Sample-UAT.docx` | Menu/fitur/role yang benar-benar ditemukan; CRUD hanya jika tersedia dan terverifikasi; status aktual; evidence | L (setelah CMS) |
| **RQ-DOC-03** | Website User Guide | Website | V1 | Discovery + observasi navigasi/fitur | Struktur User Guide website | Menjelaskan struktur, halaman, navigasi, fitur yang diamati; tanpa instruksi untuk fitur yang tidak ditemukan | J (demo) |
| **RQ-DOC-04** | CMS User Guide | CMS | V2 | CMS discovery + observasi login/menu/field/tombol | `Sample-User_Guide_CMS.docx` | Login, dashboard, menu/submenu, field, tombol, role/permission; CRUD hanya jika terverifikasi; tanpa mengarang perilaku | L (setelah CMS) |

Website UAT dan Website User Guide adalah deliverable V1. CMS UAT dan CMS User Guide adalah deliverable V2 dan **tidak boleh** menjadi syarat rilis V1.

### 4.2 Aturan isi dokumen

1. Skenario AI adalah draft; reviewer wajib meninjau sebelum eksekusi.
2. Dokumen tidak boleh memuat hasil yang belum dijalankan.
3. Status `Not Run`, `Blocked`, dan `N/A` harus dibedakan.
4. Website company profile tidak boleh dipaksa memiliki skenario e-commerce/autentikasi jika fitur tidak ditemukan.
5. CMS tidak boleh diasumsikan memiliki menu/fitur yang sama dengan CMS lain.
6. Evidence yang disertakan harus terdaftar dan lolos verifikasi integritas.
7. Dokumen harus dapat ditelusuri ke halaman, skenario, eksekusi, dan evidence.

### 4.3 Pemetaan ke content model saat ini

`core/document_content_model.py` dan `core/document_manager.py` mendefinisikan tiga tipe: `UAT`, `User_Guide_Web`, `User_Guide_CMS`. Website UAT dan CMS UAT memakai tipe `UAT` dengan konteks target yang berbeda; ini bukan duplikasi engine. Empat output tetap wajib dibedakan pada metadata, template, dan acceptance criteria.

Status saat ini: **Partial** — draft generator dan DOCX renderer tersedia, tetapi UAT generator belum mengonsumsi hasil Test Run dan User Guide masih berbentuk kerangka. Lihat matriks v0.2.

---

## 5. Prioritas demo 4 Desember 2026 — alur Website end-to-end

### 5.1 Scope demo

Target demo adalah alur **Website**, bukan CMS:

1. User memasukkan URL website yang diizinkan.
2. Scanner melakukan discovery halaman dan komponen yang dapat diakses.
3. Sistem menghasilkan pemahaman/klasifikasi berdasarkan discovery aktual.
4. AI/rule-based menghasilkan skenario yang relevan.
5. QA meninjau skenario.
6. Execution Engine menjalankan skenario yang didukung.
7. Sistem mengumpulkan evidence aktual.
8. Sistem menghasilkan **Website UAT** mengikuti struktur `Sample-UAT.docx`.
9. Sistem menghasilkan **Website User Guide** berdasarkan hasil scan.
10. Hasil dapat ditelusuri ke halaman, skenario, eksekusi, dan evidence.

### 5.2 Status kesiapan komponen demo

| Komponen | Kondisi | Status |
|---|---|---|
| Website discovery | Modul tersedia | **VERIFIED** (file) / **REPORTED** (hasil) |
| Component classification | Sebagian, bukan 57 kategori penuh | **Partial** |
| Rule-based scenario generator | Tersedia | **VERIFIED** (file/test) |
| AI scenario generator (Ollama) | Tersedia, opsional | **VERIFIED** (file) / **REPORTED** (live 5 skenario) |
| Review skenario | Ada alur test case/status review | **Partial** — perlu dipastikan di UI |
| Execution engine | Tersedia, read-only | **VERIFIED** (file/test) |
| Evidence manager | Tersedia | **VERIFIED** (file/test) |
| Test run manager | Tersedia | **VERIFIED** (file/test) |
| Report engine | Tersedia | **VERIFIED** (file/test) |
| UAT draft generator | Tersedia, tetapi masih memakai laporan Generic UAT dan template | **Partial** |
| Website User Guide generator | Tersedia sebagai kerangka | **Partial** |
| DOCX renderer | Tersedia | **VERIFIED** (file/test) |
| End-to-end demo wiring | Belum dibuktikan | **UNKNOWN** |
| CMS | Belum dibangun | **Not Implemented** |

### 5.3 Yang harus diintegrasikan (bukan dibangun ulang)

1. Discovery → scenario generation (rule-based + AI) dengan review.
2. Skenario disetujui → Test Run.
3. Test Run result → UAT draft (actual result, status, evidence).
4. Discovery → Website User Guide yang memuat halaman/navigasi/fitur aktual.
5. Traceability: dokumen → test case → execution → evidence.
6. Satu alur demo yang dapat diulang pada Playground lokal.

### 5.4 Yang harus diperbaiki

1. UAT generator harus menerima hasil Test Run, bukan hanya laporan Generic UAT.
2. User Guide harus memuat konten yang diamati, bukan hanya tabel halaman.
3. Pastikan status `Blocked`/`Not Run` tidak berubah menjadi `Pass`.
4. Pastikan evidence yang disertakan sudah diverifikasi.
5. Pastikan tidak ada data sensitif pada dokumen.

### 5.5 Yang belum mungkin selesai sebelum demo

- CMS UAT dan CMS User Guide (CMS belum ada).
- Behavioral verification 57 kategori secara menyeluruh.
- Browser session support (persistent profile/manual session).
- Security Assessment.
- n8n.
- Visual regression dan CMS inspection.

### 5.6 Acceptance criteria demo

Demo dinyatakan **tercapai** hanya jika seluruh item berikut terpenuhi dan diperiksa:

1. Target lokal yang diizinkan berhasil di-discovery.
2. Halaman dan komponen aktual tercatat.
3. Skenario dihasilkan dan ditinjau; skenario AI berstatus draft/review.
4. Execution Engine menjalankan skenario yang didukung dan mencatat status aktual.
5. Evidence terdaftar dan terverifikasi.
6. Website UAT dihasilkan mengikuti struktur `Sample-UAT.docx`, dengan hasil aktual dan evidence.
7. Website User Guide dihasilkan dari hasil scan.
8. Traceability halaman → skenario → eksekusi → evidence → dokumen dapat ditunjukkan.
9. Tidak ada mock result/evidence.
10. Alur dapat diulang pada Playground lokal.

Jika salah satu tidak terpenuhi, demo dilaporkan **PARTIAL**, bukan PASS.

---

## 6. Roadmap fase A–H (dipertahankan, diperbarui)

### Fase A — Frontend MyDreamZone Playground

| ID | Requirement | Acceptance criteria | Status v2.0 | Bukti |
|---|---|---|---|---|
| A1 | Struktur, tema, layout responsif | Desktop/tablet/mobile; tanpa overflow kritis; tema terang/gelap | **Berjalan** | REPORTED (LP-3.1–3.3.3) |
| A2 | Hero carousel | Next/prev, indikator, swipe, keyboard, tema, responsive | **Selesai** | REPORTED (8 pemeriksaan manual) |
| A3 | 57 kategori komponen | Tiap kategori punya requirement, implementasi/keputusan scope, test case | **Belum** | Matriks v0.1: 21 Implemented, 19 Partial, 17 Not Implemented |
| A4 | Interaksi komponen | Positive/negative case relevan | **Berjalan** | Checkpoint K/L (REPORTED) |
| A5 | Aksesibilitas dasar | Keyboard, label, fokus, semantic, kontras dasar | **Belum menyeluruh** | Hanya smoke check |
| A6 | Frontend test suite | Unit/integration/E2E terdokumentasi dan dapat diulang | **Sebagian** | 16/16 E2E (REPORTED) |

### Fase B — CMS MyDreamZone lokal

Status: **Belum dibangun**. Desain U6.0 selesai; implementasi belum dimulai. Modul B1–B12 dipetakan ke U6.1–U6.7 pada Bagian 8.

| ID | Modul | Acceptance criteria minimum | Status |
|---|---|---|---|
| B1 | Login/logout dan sesi | Login valid/invalid, logout, proteksi route, session expiry | Belum |
| B2 | Dashboard | Data dari database; empty/error state | Belum |
| B3 | Artikel | CRUD, draft/publish, validasi, persistensi | Belum |
| B4 | Event | Ditunda (D16) | Tertunda |
| B5 | Galeri/media | Upload lokal, tipe/ukuran, preview, invalid ditolak | Belum |
| B6 | Komentar | Ditunda (D16) | Tertunda |
| B7 | Pengguna dan role | Admin/Editor; otorisasi server | Belum |
| B8 | Pengaturan | Tersimpan dan tervalidasi | Belum |
| B9 | Search/filter/pagination | Konsisten, empty state, batas input | Belum |
| B10 | Integrasi frontend | Published tampil; draft tidak; fallback | Belum |
| B11 | Reset/seed | Dataset dapat diinisialisasi ulang | Belum |
| B12 | CMS test suite | Unit/integration/E2E | Belum |

### Fase C — Ground truth

Status: **Belum**. Acceptance criteria tidak berubah: katalog bug, baseline sehat, seeded bug, reset, blind evaluation, precision/recall bila data memadai, evidence aktual.

### Fase D — Integrasi scanner frontend dan CMS

Status: **Sebagian**. Frontend scanner sudah terintegrasi; CMS belum. Acceptance criteria tetap: config target, autentikasi aman, guard/rate limit/403, isolasi, status access restricted/failed/passed, evidence/report terhubung.

### Fase E — Kemampuan scanner

Status: **Sebagian**. Page inspection, broken link/image, dan sebagian interaksi tersedia; CMS inspection, visual regression, dan behavioral coverage belum. Setiap kemampuan harus diaudit terhadap kode/test sebelum diklaim selesai.

### Fase F — Installer, portability, dokumentasi

Status: **Berjalan**. Installer aplikasi utama pernah diuji; integrasi Playground/CMS, fresh clone kedua, dan dokumentasi final belum. Acceptance criteria tetap.

### Fase G — Release validation

Status: **Belum** untuk rilis penuh. Dua gate:
- **G1 — Demo gate (4 Desember 2026):** hanya alur Website + dua dokumen output.
- **G2 — Release gate:** seluruh suite, CMS, portability, fresh clone, security, Go/No-Go.

### Fase H — Git Manager UI

**Tertunda, bukan dibatalkan.** Setelah G2.

---

## 7. Milestone aktual A–U5 dan U6.0

| Milestone | Isi | Aktual | Status | Bukti |
|---|---|---|---|---|
| A–E | Component detection, scenario engine, evidence integrity | 26–27 Nov | **Selesai** | REPORTED (checkpoint A–E) |
| F–I | Roadmap checkpoint, mapping 16 FR ↔ 22 skenario | 29 Nov | **Selesai** (31 Approved / 2 Rejected / 13 Pending) | REPORTED (Checkpoint I) |
| J | Browser E2E 16 metode | 29 Nov | **Selesai** | REPORTED (16/16) |
| K | Functional coverage 57 komponen | 29–30 Nov | **Selesai (analisis/desain test)** | REPORTED |
| L | Five QA Labs | 29–30 Nov | **PASS** (SCN-X-003 sengaja BLOCKED) | REPORTED |
| M | Evidence/reporting audit | 30 Nov | **PASS** (78 PASS, 0 FAIL, 3 WARN) | REPORTED |
| N | Full regression & release readiness | 30 Nov | **PASS lokal**; 2 validasi lintas perangkat terbuka | REPORTED |
| O | Release validation run | 30 Nov | **PASS** (369 tests, 3 skip) | REPORTED |
| P–T | Findings model, classifier, lock, report integration | 30 Nov | **PASS** | REPORTED |
| U1 | Test Case Model & Storage | 30 Nov | **PASS** (23 test) | REPORTED |
| U2 | Rule-Based Scenario Generator | 30 Nov | **PASS** (16 test) | REPORTED |
| U3 | Test Execution Engine | 30 Nov | **PASS** (12 test) | REPORTED |
| U4 | Test Run Manager & Report Integration | 30 Nov | **PASS** (10 test) | REPORTED |
| U5 | AI-Assisted Scenario Generation | 30 Nov–1 Des | **ACCEPTED/PASS** (26 test; 545 PASS/0 FAIL/3 SKIP; live Ollama 5 skenario) | REPORTED |
| U6.0 | CMS design & assessment | 1 Des | **Selesai (dokumen)**; implementasi belum | VERIFIED (dokumen) |
| U6.1–U6.7 | CMS implementation | — | **Belum dimulai** | VERIFIED (tidak ada source CMS) |

Catatan: angka test di atas berasal dari checkpoint dan tidak dijalankan ulang pada penyusunan roadmap ini.

---

## 8. CMS roadmap setelah demo Website (U6)

Keputusan desain U6 dipertahankan: D1, D2, D3, D4, D5, D6, D7, D10. Keputusan pending: D8, D9, D11–D16, ditambah 8 item operasional assessment.

| Fase | Isi | Acceptance criteria inti | Dependensi | Estimasi kerja |
|---|---|---|---|---|
| **U6.1** | Fondasi CMS: server, config, SQLite, migrasi, seed, auth/session, security headers, role/permission dasar, proteksi route, dashboard read-only, unit test dasar | Server bind `127.0.0.1:8001`; login/logout/session; route denial; seed interaktif; test dasar | D1, D6, D7 | 4 hari |
| **U6.2** | Administrasi RBAC: users/roles/permissions CRUD, matrix permission, settings, audit log | Matrix role teruji; route denial; admin terakhir terlindungi | U6.1, D5 | 3 hari |
| **U6.3** | Page management, banner, media library | CRUD + validasi + upload + pagination + konfirmasi hapus | U6.1, D8, D9 | 3 hari |
| **U6.4** | Articles/categories, menus, public API (D2), integrasi frontend minimal + fallback (D3) | Published tampil; draft tidak; CORS/fallback benar | U6.2, U6.3 | 3 hari |
| **U6.5** | CMS test suite, seed/reset, User Guide CMS awal | Unit/integration/E2E lulus; reset tidak menyentuh data klien | U6.4 | 2 hari |
| **U6.6** | Integrasi scanner: `cms_session`, multi-origin guard/authorization, scope `cms_authenticate` + `cms_read`, `cms_inspection`, report `cms_exploration` | Session aman; hanya halaman diizinkan; evidence/report terhubung; tidak ada `cms_mutation` | U6.5, D10, D11 | 4 hari |
| **U6.7** | Hardening dan regression: security test, session expiry, access restricted, full suite, dokumentasi final | Baseline regression tidak turun; acceptance U6 terpenuhi | U6.6 | 2 hari |
| **U6.8** | Opsional: alur administratif yang mengubah data | Hanya non-produksi; `cms_mutation` eksplisit | U6.7 + persetujuan | Tidak dijanjikan |

**Total estimasi U6.1–U6.7: 21 hari kerja**, belum termasuk buffer, dokumen output CMS, dan release. Ini estimasi perencanaan, bukan komitmen tanggal.

Pemisahan yang wajib dijaga:

- **CMS Playground lokal** = target pengembangan/pengujian internal.
- **CMS milik klien** = target eksternal yang hanya boleh diperiksa dengan izin.
- CMS Playground bukan bukti scanner mampu memeriksa semua CMS eksternal.

---

## 9. Empat dokumen output: roadmap setelah CMS

| Tahap | Deliverable | Versi Rilis | Dependensi | Acceptance criteria |
|---|---|---|---|---|
| L1 | CMS UAT generation | V2 | U6.6/U6.7 + CMS test run | Skenario/menu/role aktual; CRUD hanya jika terverifikasi; status dan evidence aktual |
| L2 | CMS User Guide generation | V2 | U6.6/U6.7 + observasi CMS | Login, dashboard, menu/submenu, field, tombol, role; tanpa mengarang |
| L3 | Traceability CMS | V2 | Evidence + report + test run | Dokumen → test case → execution → evidence |

CMS UAT dan CMS User Guide **tidak boleh** dinyatakan siap hanya karena desain CMS atau Playground selesai. Keduanya memerlukan hasil scanning dan pengujian aktual. Kedua deliverable ini adalah bagian V2 dan tidak merupakan prasyarat rilis V1.

Website UAT dan Website User Guide adalah deliverable V1 dan harus lulus acceptance criteria masing-masing sebelum V1 dapat dirilis.

---

## 10. Katalog universal 57 kategori

### 10.1 Pemisahan status

| Dimensi | Nilai | Sumber |
|---|---|---|
| **Source implementation** | Implemented / Partial / Not Implemented / Unknown | Audit source/registry, snapshot 29 Nov 2026 |
| **Discovery** | Detected / Not Detected / Not Applicable / Unknown / Not Inspected | Hasil inspeksi per halaman |
| **Behavioral verification** | Verified Pass / Verified Fail / Not Tested / Blocked / Not Applicable | Hasil eksekusi aktual |
| **Test status** | Not Run / Pass / Fail / Blocked / N/A | Hasil test case |

Aturan:

1. `Not Detected` hanya boleh dipakai jika cakupan inspeksi cukup; jika tidak, gunakan `Unknown / Not Inspected`.
2. Tidak semua komponen harus ditemukan pada setiap website.
3. Jangan menghasilkan false positive untuk memenuhi jumlah 57.
4. Discovery bukan verifikasi perilaku.
5. Keberhasilan sebagian E2E tidak membuktikan seluruh 57 kategori lulus behavioral testing.

### 10.2 Snapshot implementasi

Berdasarkan matriks v0.1 (snapshot 29 November 2026, **REPORTED**):

- 21 `Implemented`
- 19 `Partial`
- 17 `Not Implemented`
- 57 komponen utama: CMP-001–CMP-057
- 16 extension: EXT-001–EXT-016 (evaluasi terpisah, bukan baseline otomatis)

### 10.3 Crosswalk yang tidak boleh disamakan

| Artefak | Jumlah | Sifat |
|---|---:|---|
| Komponen utama | 57 | Katalog universal |
| Extension | 16 | Evaluasi terpisah |
| Functional Requirements | 16 | FR-001–FR-016 |
| Planning Scenarios | 22 | Perencanaan |
| Runtime scenarios | 72 | 15 fixed + 57 DOM inventory scans |

Belum ada pemetaan satu-ke-satu yang disahkan antara 22 Planning IDs dan 72 runtime scenarios. Jangan menyamakan ID atau jumlah tanpa crosswalk yang dapat dibuktikan.

---

## 11. Browser session dan akses website

Fungsionalitas yang disetujui:

- Persistent browser profile.
- Manual browser session.
- Authorized session reuse.

Tujuan: mendukung pengujian fungsional pada website yang membutuhkan login/sesi sah.

Batasan keamanan:

1. Password, token, cookie, session secret tidak boleh masuk log/report/evidence.
2. Browser profile dipisahkan per project/client dan tidak masuk Git.
3. Session hanya dipakai dengan izin sah.
4. Login/challenge boleh diselesaikan manual melalui browser normal jika diizinkan.
5. Tidak boleh CAPTCHA/Cloudflare/WAF bypass.
6. Tidak boleh stealth automation atau fingerprint masking.
7. Tidak boleh proxy/identity rotation untuk menghindari pembatasan.
8. Jika terhalang challenge/pembatasan, catat **BLOCKED**; jangan membuat hasil fiktif.
9. `functional_scan` dan `security_assessment` memiliki authorization scope terpisah.

Status: **Not Implemented** (tidak ada modul persistent profile/session di source saat ini).

---

## 12. Security Assessment — modul opsional

Security Assessment adalah modul tambahan, bukan fitur wajib demo dan bukan prasyarat core Functional QA Assistant.

- Authorization scope sendiri (`security_assessment`), terpisah dari `functional_scan`.
- Kemampuan yang dapat dipertimbangkan: security headers, HTTPS/TLS, observed WAF behavior, access control checks, authentication checks, rate-limit observation, origin exposure checks (jika diizinkan), Security Findings, Security Assessment report.
- Tidak ada fitur untuk melewati WAF/CAPTCHA/Cloudflare.
- Product security & multi-client hardening tetap bagian release readiness meskipun modul ini tidak aktif.

Status: **Not Implemented / Optional**. Prioritas setelah core dan CMS stabil.

---

## 13. n8n — opsional dan decoupled

n8n adalah opsi workflow automation masa depan:

- bukan dependency core;
- bukan syarat demo 4 Desember;
- tidak boleh menghambat scanner, execution, evidence, document generation;
- harus dapat dimatikan tanpa merusak core;
- self-hosted/local-first; akses lokal; tanpa public exposure;
- tidak boleh melewati authorization, origin guard, rate limit, atau 403 stop.

Proposal N0–N8 dipertahankan sebagai roadmap opsional. Implementasi hanya setelah API/auth/audit/boundary stabil.

Status: **Not Implemented / Optional**.

---

## 14. Pengukuran kemajuan

Jangan memakai persentase tanpa bobot yang disepakati. Gunakan:

- jumlah requirement yang disetujui;
- jumlah requirement dengan implementasi terverifikasi;
- jumlah test case Pass/Fail/Blocked/Not Run;
- severity dan jumlah defect terbuka;
- tingkat deteksi ground truth (precision/recall bila relevan);
- hasil regression dan fresh clone.

Jika bobot disetujui, gunakan metode effort-weighted:

`Progress = Σ (bobot fase × skor fase)`

Rubrik skor: 0 = belum; 0,25 = desain; 0,5 = implementasi parsial; 0,75 = implementasi + unit/integration; 1,0 = acceptance + E2E.

**Bobot belum disetujui, sehingga persentase proyek tidak dilaporkan sebagai angka final.**

---

## 15. Dependensi dan urutan kerja

1. Selesaikan keputusan U6 pending yang menghambat fase terkait (D8, D9, D11–D16).
2. Demo Website 2–4 Desember: integrasi U1–U5 + dokumen output Website.
3. Stabilisasi pasca-demo.
4. U6.1 → U6.2 → U6.3 → U6.4 → U6.5 → U6.6 → U6.7.
5. CMS UAT + CMS User Guide setelah CMS scanning stabil.
6. Catalog coverage 57 + browser session.
7. Release validation, portability, fresh clone.
8. Opsional: Security Assessment, n8n.

Alasan urutan: CMS adalah dependensi CMS UAT/Guide; browser session menyentuh keamanan dan perlu setelah core stabil; Security Assessment dan n8n membutuhkan authorization/audit yang sudah teruji.

---

## 16. Risiko dan buffer

| Risiko | Dampak | Mitigasi |
|---|---|---|
| Integrasi UAT generator memakan waktu lebih dari 2 hari | Demo tidak menghasilkan UAT | Fokus pada satu alur; siapkan fallback status PARTIAL; jangan mock |
| AI scenario review belum terhubung ke UI | Skenario tidak dapat disetujui | Gunakan alur test case/review yang ada; perbaiki wiring |
| Execution engine hanya read-only | Sebagian skenario tidak dapat dijalankan | Tandai Not Run/Blocked; jangan paksa aksi destruktif |
| Evidence tidak terverifikasi | Dokumen tidak dapat dipercaya | Verifikasi hash/path sebelum render |
| CMS scope membesar | Jadwal bergeser | Batasi v1; D16 menunda event/komentar |
| Browser session menimbulkan risiko secret | Kebocoran kredensial | Profil di DataRoot, tanpa log, izin eksplisit |
| 57 kategori dianggap selesai karena E2E sebagian | Klaim palsu | Pemisahan discovery/behavioral; larangan klaim |
| Perubahan satu modul merusak fitur lama | Regresi | Backup, unit/integration/E2E, regression |
| WAF/CAPTCHA menghalangi target | Scan tidak lengkap | Catat BLOCKED; jangan bypass |
| Waktu habis sebelum CMS | Rilis tertunda | Buffer dan prioritas; jangan memotong verifikasi |

Buffer: 20–30% dari estimasi; hari buffer eksplisit ada di Daily Work Plan v2.0.

---

## 17. Definition of Done

Proyek selesai sesuai scope rilis apabila:

1. Seluruh requirement yang disetujui memiliki status dan bukti.
2. Empat jenis dokumen output memenuhi acceptance criteria masing-masing.
3. Frontend Playground dan CMS lokal memenuhi acceptance criteria.
4. Scanner terintegrasi dan diuji pada kedua target.
5. Ground truth menunjukkan kemampuan deteksi terukur.
6. Unit, integration, dan E2E berjalan dengan hasil tercatat.
7. Regression lulus atau seluruh pengecualian diketahui dan disetujui.
8. Evidence dan laporan dapat ditelusuri dan tidak mengandung secret.
9. Security, isolasi data, rate limit, 403 stop, dan localhost binding diverifikasi.
10. Installer, fresh clone, portability, backup/restore divalidasi.
11. Browser session (jika diaktifkan) mematuhi batasan keamanan.
12. Dokumentasi dan checkpoint terbaru tersedia.
13. Known issues dan keputusan release dicatat.
14. Security Assessment dan n8n hanya dinilai jika diaktifkan; tidak menjadi blocker core.

---

## 18. Riwayat versi

| Versi | Tanggal | Perubahan | Alasan |
|---|---|---|---|
| 1.0 | 2026-11-25 | Baseline roadmap A–H, 56 kategori, estimasi 4–7 minggu | Perencanaan awal |
| 2.0 | 2026-12-01 | Rebaseline: 57 kategori, empat dokumen output, demo Website 4 Desember, CMS U6 pasca-demo, browser session, Security Assessment opsional, n8n opsional, status aktual A–U5, pemisahan discovery/behavioral | Menyesuaikan dengan kondisi repository dan keputusan terbaru |

Dokumen v1.0 utuh tersimpan di `backups/before_roadmap_rebaseline_20261201_114600/`.
