# AI QA Assistant — Requirements & Test Matrix (v0.2)

- **Dokumen:** `REQUIREMENTS_TEST_MATRIX.md`
- **Tanggal:** 1 Desember 2026 (Asia/Jakarta)
- **Versi:** 0.2
- **Status:** Baseline kerja untuk roadmap v2.0. Bukan klaim hasil pengujian.
- **Scope:** 57 komponen utama (CMP-001–CMP-057), 16 extension terpisah (EXT-001–EXT-016), 16 Functional Requirements, 22 Planning Scenarios, 72 runtime scenarios, empat dokumen output, CMS U6, browser session, Security Assessment opsional, n8n opsional.

> Tidak ada source code, test code, konfigurasi, database, atau DataRoot yang diubah. Status implementasi berasal dari pemeriksaan file/struktur; status pengujian berasal dari checkpoint dan ditandai REPORTED bila tidak dijalankan ulang.

---

## 1. Tujuan dan prinsip

Dokumen ini menghubungkan requirement, katalog komponen, skenario, status implementasi, status discovery, status verifikasi perilaku, hasil aktual, dan evidence.

1. **Evidence first:** setiap deteksi dan hasil tes harus punya bukti yang dapat diperiksa.
2. **No invented findings:** jangan mengisi actual result, Pass, Fail, bug, atau evidence sebelum diamati.
3. **Empat dimensi terpisah:** implementasi source, discovery, verifikasi perilaku, dan status test adalah hal berbeda.
4. **Detection ≠ behavioral verification.**
5. **AI draft:** skenario/expected result AI wajib ditinjau; bukan sumber kebenaran.
6. **Adaptive:** website company profile tidak dipaksa memiliki skenario e-commerce/autentikasi.
7. **Safe execution:** hanya origin yang diizinkan; patuhi rate limit, redirect policy, dan 403 stop.
8. **Client isolation:** data, evidence, report, dan log terpisah per project/client.
9. **No destructive assumptions:** jangan submit form/checkout/ubah profil/hapus data tanpa izin.
10. **No mock:** fitur yang belum siap dilaporkan `Not Implemented`/`Blocked`, bukan hasil buatan.

---

## 2. Status vocabulary

### 2.1 Source implementation status

| Nilai | Makna |
|---|---|
| Implemented | Modul/fungsi tersedia dan dapat ditinjau di source |
| Partial | Sebagian tersedia atau belum lengkap |
| Not Implemented | Tidak ada implementasi |
| Unknown | Belum diaudit |

`Belum diaudit` bukan `Not Implemented`.

### 2.2 Discovery status

| Nilai | Makna |
|---|---|
| Detected | Ditemukan bukti pada halaman yang diperiksa |
| Not Detected | Tidak ditemukan bukti, dengan cakupan inspeksi yang cukup |
| Not Applicable | Tidak relevan untuk website/target tersebut |
| Unknown / Not Inspected | Cakupan belum cukup atau belum diperiksa |

`Not Detected` hanya boleh dipakai jika cakupan inspeksi cukup.

### 2.3 Behavioral verification status

| Nilai | Makna |
|---|---|
| Verified Pass | Perilaku diuji dan memenuhi expected result |
| Verified Fail | Perilaku diuji dan tidak memenuhi expected result |
| Not Tested | Belum diuji |
| Blocked | Tidak dapat diuji karena akses/guard/dependensi |
| Not Applicable | Tidak relevan |

### 2.4 Test status

`Not Run` / `Pass` / `Fail` / `Blocked` / `N/A`. `Pass` hanya setelah actual result diperiksa. `Blocked` bukan `Fail`. `N/A` wajib beralasan.

---

## 3. Requirement register

Kolom: Requirement ID, Requirement, Target, Source implementation status, Discovery status, Behavioral verification status, Test method, Evidence requirement, Dependencies, Priority, Acceptance criteria, Related milestone.

Prioritas: **P0** = demo 4 Desember / core; **P1** = CMS dan output CMS; **P2** = hardening; **P3** = opsional.

| Req ID | Requirement | Target | Source impl | Discovery | Behavioral | Test method | Evidence requirement | Dependencies | Priority | Acceptance criteria | Milestone |
|---|---|---|---|---|---|---|---|---|---|---|---|
| RQ-DISC-01 | Website discovery (halaman, link, komponen) | Website | Implemented | Detected pada target lokal (REPORTED) | Not Tested (alur demo) | Unit/Integration/E2E | Report discovery + URL tersanitasi | Request guard | P0 | Halaman/komponen aktual tercatat; guard/403 dipatuhi | J |
| RQ-DISC-02 | CMS discovery (menu, role, halaman) | CMS | Not Implemented | Unknown / Not Inspected | Not Tested | Integration/E2E | CMS report + evidence | U6.6 | P1 | Hanya halaman diizinkan; menu/role aktual | K |
| RQ-CMP-01 | Klasifikasi 57 kategori komponen | Shared | Partial (registry 21/19/17) | Unknown / Not Inspected per halaman | Not Tested | Unit/Integration | Detection record + selector aman | RQ-DISC-01 | P1 | Kandidat terklasifikasi dengan confidence/alasan | M |
| RQ-CMP-02 | Behavioral verification 57 kategori | Website | Partial | Per komponen | Not Tested | E2E/Manual | Evidence per komponen | RQ-CMP-01 | P2 | Hanya komponen yang diuji dicatat Pass/Fail | M |
| RQ-SCN-01 | Rule-based scenario generation | Shared | Implemented | N/A | Not Tested (demo flow) | Unit/Integration | Test case + source pages | RQ-DISC-01 | P0 | Skenario relevan; tanpa AI tetap berfungsi | J |
| RQ-SCN-02 | AI scenario generation (draft) | Shared | Implemented | N/A | Not Tested (live REPORTED) | Unit/Integration | Draft + provenance AI | RQ-SCN-01 | P0 | Semua hasil AI `needs_review`; gagal AI tidak merusak data | J |
| RQ-SCN-03 | Review/approval skenario | Shared | Partial | N/A | Not Tested | Integration/Manual | Status review + reviewer | RQ-SCN-01/02 | P0 | Tidak ada eksekusi tanpa review | J |
| RQ-EXE-01 | Read-only test execution | Shared | Implemented | N/A | Not Tested (demo flow) | Unit/Integration/E2E | Execution result + evidence | RQ-SCN-03 | P0 | Aksi state-changing di-skip; guard/403 dipatuhi | J |
| RQ-EXE-02 | Test Run lifecycle | Shared | Implemented | N/A | Not Tested | Unit/Integration | Run ID + status + result | RQ-EXE-01 | P0 | queued/running/completed/failed/skipped tercatat | J |
| RQ-EVD-01 | Evidence capture & verification | Shared | Implemented | N/A | Not Tested (re-run) | Unit/Integration | Evidence ID + SHA-256 | RQ-EXE-01 | P0 | Evidence terdaftar, path valid, hash cocok | J |
| RQ-RPT-01 | Report generation | Shared | Implemented | N/A | Not Tested (re-run) | Unit/Integration | Report JSON + project_id | RQ-EVD-01 | P0 | Report valid, terisolasi per project | J |
| RQ-DOC-01 | **Website UAT** | Website | Partial | Berdasarkan RQ-DISC-01 | Not Tested | Integration/E2E | Dokumen + evidence tertaut | RQ-EXE-02, RQ-EVD-01 | P0 | Struktur `Sample-UAT.docx`; status/evidence aktual; adaptif | J |
| RQ-DOC-02 | **CMS UAT** | CMS | Not Implemented | Berdasarkan RQ-DISC-02 | Not Tested | Integration/E2E | Dokumen + evidence CMS | RQ-CMS-06 | P1 | Menu/role/CRUD aktual; tanpa asumsi | L |
| RQ-DOC-03 | **Website User Guide** | Website | Partial | Berdasarkan RQ-DISC-01 | Not Tested | Integration/E2E | Dokumen + screenshot terverifikasi | RQ-DISC-01 | P0 | Hanya fitur yang diamati; tanpa instruksi fiktif | J |
| RQ-DOC-04 | **CMS User Guide** | CMS | Partial (kerangka) | Berdasarkan RQ-DISC-02 | Not Tested | Integration/E2E | Dokumen + evidence CMS | RQ-CMS-06 | P1 | Login/menu/field/tombol/role aktual | L |
| RQ-DOC-05 | Traceability dokumen → test → evidence | Shared | Partial | N/A | Not Tested | Integration | ID chain lengkap | RQ-DOC-01/03 | P0 | Setiap klaim dapat ditelusuri | J |
| RQ-SESS-01 | Persistent browser profile | Shared | Not Implemented | N/A | Not Tested | Integration/Security | Profil di DataRoot, tanpa secret | RQ-EXE-01 | P1 | Profil per project; tidak masuk Git | M |
| RQ-SESS-02 | Manual/authorized session reuse | Shared | Not Implemented | N/A | Not Tested | E2E/Security | Bukti izin + session state tersanitasi | RQ-SESS-01 | P1 | Hanya dengan izin; login manual diizinkan | M |
| RQ-SESS-03 | Session security & isolation | Shared | Not Implemented | N/A | Not Tested | Security | Log/evidence tanpa cookie/token | RQ-SESS-01/02 | P1 | Tidak ada secret di log/report/evidence | M |
| RQ-CMS-01 | CMS foundation (U6.1) | CMS | Not Implemented | N/A | Not Tested | Unit/Integration | Test login/session/route | D1, D6, D7 | P1 | Bind 127.0.0.1:8001; auth/session; route denial | K |
| RQ-CMS-02 | RBAC (U6.2) | CMS | Not Implemented | N/A | Not Tested | Unit/Integration | Matrix role + audit log | RQ-CMS-01 | P1 | Admin/Editor; admin terakhir terlindungi | K |
| RQ-CMS-03 | Page/banner/media (U6.3) | CMS | Not Implemented | N/A | Not Tested | Unit/Integration | CRUD + upload test | RQ-CMS-02, D8, D9 | P1 | CRUD/validasi/upload aman/pagination | K |
| RQ-CMS-04 | Articles/menus/API/frontend (U6.4) | CMS | Not Implemented | N/A | Not Tested | Integration/E2E | API test + frontend test | RQ-CMS-03, D2, D3 | P1 | Published tampil; draft tidak; CORS/fallback | K |
| RQ-CMS-05 | CMS test suite/seed (U6.5) | CMS | Not Implemented | N/A | Not Tested | Unit/Integration/E2E | Suite + reset test | RQ-CMS-04 | P1 | Suite lulus; reset aman | K |
| RQ-CMS-06 | CMS scanner integration (U6.6) | CMS | Not Implemented | Unknown / Not Inspected | Not Tested | Integration/E2E | `cms_exploration` report + evidence | RQ-CMS-05, D10, D11 | P1 | `cms_authenticate`+`cms_read`; tanpa mutation | K |
| RQ-CMS-07 | CMS hardening/regression (U6.7) | CMS | Not Implemented | N/A | Not Tested | Security/Regression | Security test + full suite | RQ-CMS-06 | P1 | Baseline tidak turun; acceptance U6 | K |
| RQ-SEC-01 | Security Assessment (opsional) | Optional | Not Implemented | N/A | Not Tested | Security | Security findings/report | Core stabil + izin | P3 | Scope `security_assessment` terpisah; tanpa bypass | Opsional |
| RQ-N8N-01 | n8n integration (opsional) | Optional | Not Implemented | N/A | Not Tested | Integration | API/audit test | API/auth stabil | P3 | Decoupled; lokal; tanpa bypass guard | Opsional |
| RQ-SAFE-01 | Request safety & 403 stop | Shared | Implemented | N/A | Verified (REPORTED) | Unit/Integration | Sanitized request log | — | P0 | Rate limit, redirect policy, 403 stop | Selesai |
| RQ-ISO-01 | Client/project isolation | Shared | Implemented | N/A | Verified (REPORTED) | Unit/Integration | Isolation test | — | P0 | Tidak ada kebocoran antar project | Selesai |
| RQ-PORT-01 | DataRoot & portability | Shared | Partial | N/A | Partially Verified | Manual/Integration | Fresh clone + DataRoot check | Installer | P0 | Data terpisah; update tidak menghapus data | D15 |
| RQ-REL-01 | Release validation | Shared | Partial | N/A | Not Tested | Full suite/Manual | Release checklist | Semua | P0 | Go/No-Go dengan bukti | D15 |

---

## 4. Functional Requirements

| ID | Requirement | Hasil yang diharapkan | Target |
|---|---|---|---|
| FR-001 | Page Inspection | URL, title, status navigasi, viewport, metadata aktual | Website/CMS |
| FR-002 | DOM Inventory | Elemen semantik, atribut, relasi, kandidat; tanpa nilai sensitif | Website/CMS |
| FR-003 | Component Classification | Memetakan kandidat ke 57 komponen + extension terpisah | Shared |
| FR-004 | Detection Evidence | Selector aman, ringkasan DOM, atribut, screenshot bila diizinkan | Shared |
| FR-005 | Confidence | Tingkat keyakinan + alasan; ambigu masuk review | Shared |
| FR-006 | Safe Interaction | Aksi non-destruktif: klik, expand, tab, modal, navigasi | Website |
| FR-007 | Responsive Inspection | Viewport desktop/tablet/mobile terkonfigurasi | Website |
| FR-008 | Accessibility Checks | Nama aksesibel, role, label, fokus, state; bukan WCAG penuh | Website |
| FR-009 | Negative Scenarios | Input kosong/invalid hanya pada form/sandbox aman | Website |
| FR-010 | Scenario Generation | Skenario berdasarkan komponen, risiko, prasyarat | Shared |
| FR-011 | Result Separation | detected/tested/passed/failed/blocked/not_applicable/needs_review | Shared |
| FR-012 | Evidence & Report | Requirement → test → hasil → evidence; path tidak ditebak | Shared |
| FR-013 | Safety Guard | Allowlist origin, rate limit, 403, redirect policy | Shared |
| FR-014 | Client Isolation | Data pada project/client yang benar | Shared |
| FR-015 | Regression Suite | Skenario terverifikasi dapat dijalankan ulang | Shared |
| FR-016 | Audit Trail | Waktu, versi, konfigurasi non-rahasia, hasil; tanpa secret | Shared |

---

## 5. Empat dokumen output

| ID | Dokumen | Target | Sumber | Template | Status |
|---|---|---|---|---|---|
| RQ-DOC-01 | Website UAT | Website | Discovery + skenario + eksekusi + evidence | `Sample-UAT.docx` | Partial |
| RQ-DOC-02 | CMS UAT | CMS | CMS discovery + role + eksekusi | `Sample-UAT.docx` | Not Implemented |
| RQ-DOC-03 | Website User Guide | Website | Discovery + observasi navigasi/fitur | Struktur User Guide | Partial |
| RQ-DOC-04 | CMS User Guide | CMS | CMS discovery + observasi | `Sample-User_Guide_CMS.docx` | Partial (kerangka) |

Aturan:
- Website UAT dan CMS UAT berbagi tipe konten `UAT` dengan konteks target berbeda; bukan duplikasi engine.
- Dokumen tidak boleh memuat hasil yang belum dijalankan.
- CRUD CMS hanya ditulis jika benar-benar tersedia dan terverifikasi.
- Website company profile tidak dipaksa memiliki skenario e-commerce/autentikasi.

---

## 6. Component Inventory — 57 komponen utama

**Snapshot implementasi 29 November 2026 (REPORTED):** 21 `Implemented`, 19 `Partial`, 17 `Not Implemented`.

Kolom Discovery dan Behavioral di bawah adalah status default karena belum ada catatan per-komponen yang diverifikasi ulang. Checkpoint J (16/16 E2E) dan L (41/41 QA Labs) adalah bukti cakupan agregat, bukan bukti behavioral per komponen.

| ID | Kategori | Nama | Requirement | Test dimension | Source impl | Discovery | Behavioral |
|---|---|---|---|---|---|---|---|
| CMP-001 | Navigation & Layout | Header | FR-002, FR-004 | Normal, Responsive, Accessibility | Implemented | Unknown / Not Inspected | Not Tested |
| CMP-002 | Navigation & Layout | Logo | FR-002, FR-004 | Normal | Implemented | Unknown / Not Inspected | Not Tested |
| CMP-003 | Navigation & Layout | Hamburger Menu | FR-002, FR-006, FR-008 | Normal, Accessibility, Responsive | Implemented | Unknown / Not Inspected | Not Tested |
| CMP-004 | Navigation & Layout | Expandable Sidebar | FR-002, FR-006, FR-008 | Normal, Accessibility, Responsive | Not Implemented | Unknown / Not Inspected | Not Tested |
| CMP-005 | Navigation & Layout | Overlay Navigation | FR-002, FR-006, FR-008 | Normal, Accessibility, Responsive | Partial | Unknown / Not Inspected | Not Tested |
| CMP-006 | Navigation & Layout | Bottom Navigation | FR-002, FR-006, FR-008 | Normal, Accessibility, Responsive | Not Implemented | Unknown / Not Inspected | Not Tested |
| CMP-007 | Navigation & Layout | Footer | FR-002, FR-004 | Normal | Implemented | Unknown / Not Inspected | Not Tested |
| CMP-008 | Navigation & Layout | Floating Go to Top | FR-002, FR-004 | Normal | Partial | Unknown / Not Inspected | Not Tested |
| CMP-009 | Homepage & Content | Hero Banner | FR-002, FR-004 | Normal | Implemented | Unknown / Not Inspected | Not Tested |
| CMP-010 | Homepage & Content | Image Carousel / Slider | FR-002, FR-004 | Normal, Responsive, Accessibility | Implemented | Unknown / Not Inspected | Not Tested |
| CMP-011 | Homepage & Content | Carousel Indicator | FR-002, FR-004 | Normal, Responsive, Accessibility | Implemented | Unknown / Not Inspected | Not Tested |
| CMP-012 | Homepage & Content | CTA Button | FR-002, FR-006, FR-008 | Normal, Accessibility, Responsive | Implemented | Unknown / Not Inspected | Not Tested |
| CMP-013 | Homepage & Content | What's On Section | FR-002, FR-004 | Normal | Implemented | Unknown / Not Inspected | Not Tested |
| CMP-014 | Homepage & Content | Event Card | FR-002, FR-004 | Normal, Responsive, Accessibility | Partial | Unknown / Not Inspected | Not Tested |
| CMP-015 | Homepage & Content | Winner Table | FR-002, FR-004 | Normal, Responsive, Accessibility | Implemented | Unknown / Not Inspected | Not Tested |
| CMP-016 | Homepage & Content | Horizontal Carousel | FR-002, FR-004 | Normal, Responsive, Accessibility | Not Implemented | Unknown / Not Inspected | Not Tested |
| CMP-017 | Homepage & Content | Highlights Section | FR-002, FR-004 | Normal | Implemented | Unknown / Not Inspected | Not Tested |
| CMP-018 | Homepage & Content | Category Card | FR-002, FR-004 | Normal, Responsive, Accessibility | Partial | Unknown / Not Inspected | Not Tested |
| CMP-019 | Homepage & Content | Latest Discussions | FR-002, FR-004 | Normal | Implemented | Unknown / Not Inspected | Not Tested |
| CMP-020 | Homepage & Content | Discussion Card | FR-002, FR-004 | Normal, Responsive, Accessibility | Partial | Unknown / Not Inspected | Not Tested |
| CMP-021 | Homepage & Content | Comment Input | FR-002, FR-006, FR-008, FR-009 | Normal, Negative, Accessibility | Not Implemented | Unknown / Not Inspected | Not Tested |
| CMP-022 | Homepage & Content | Comment Thread | FR-002, FR-004 | Normal | Not Implemented | Unknown / Not Inspected | Not Tested |
| CMP-023 | Homepage & Content | Nested Comments | FR-002, FR-004 | Normal | Not Implemented | Unknown / Not Inspected | Not Tested |
| CMP-024 | Homepage & Content | Like Button | FR-002, FR-006, FR-008 | Normal, Accessibility, Responsive | Not Implemented | Unknown / Not Inspected | Not Tested |
| CMP-025 | Homepage & Content | Comment Counter | FR-002, FR-004 | Normal | Partial | Unknown / Not Inspected | Not Tested |
| CMP-026 | Homepage & Content | View Counter | FR-002, FR-004 | Normal | Partial | Unknown / Not Inspected | Not Tested |
| CMP-027 | Homepage & Content | Reels Section | FR-002, FR-004 | Normal | Partial | Unknown / Not Inspected | Not Tested |
| CMP-028 | Homepage & Content | Video Card | FR-002, FR-004 | Normal, Responsive, Accessibility | Partial | Unknown / Not Inspected | Not Tested |
| CMP-029 | Homepage & Content | Video Play Button | FR-002, FR-006, FR-008 | Normal, Accessibility, Responsive | Partial | Unknown / Not Inspected | Not Tested |
| CMP-030 | Homepage & Content | Gallery Section | FR-002, FR-004 | Normal, Responsive, Accessibility | Implemented | Unknown / Not Inspected | Not Tested |
| CMP-031 | Homepage & Content | Masonry Grid | FR-002, FR-004 | Normal, Responsive, Accessibility | Not Implemented | Unknown / Not Inspected | Not Tested |
| CMP-032 | Homepage & Content | Infinite Scroll | FR-002, FR-004 | Normal, Responsive, Accessibility | Not Implemented | Unknown / Not Inspected | Not Tested |
| CMP-033 | Interactive Components | Hover Interaction | FR-002, FR-004 | Normal | Implemented | Unknown / Not Inspected | Not Tested |
| CMP-034 | Interactive Components | Tooltip | FR-002, FR-006, FR-008 | Normal, Accessibility, Responsive | Not Implemented | Unknown / Not Inspected | Not Tested |
| CMP-035 | Interactive Components | Expand / Collapse | FR-002, FR-006, FR-008 | Normal, Accessibility, Responsive | Partial | Unknown / Not Inspected | Not Tested |
| CMP-036 | Interactive Components | Scrollable Container | FR-002, FR-004 | Normal, Responsive, Accessibility | Partial | Unknown / Not Inspected | Not Tested |
| CMP-037 | Interactive Components | Horizontal Scroll | FR-002, FR-004 | Normal, Responsive, Accessibility | Partial | Unknown / Not Inspected | Not Tested |
| CMP-038 | Interactive Components | Vertical Scroll | FR-002, FR-004 | Normal, Responsive, Accessibility | Not Implemented | Unknown / Not Inspected | Not Tested |
| CMP-039 | Interactive Components | Modal / Popup | FR-002, FR-006, FR-008 | Normal, Accessibility, Responsive | Implemented | Unknown / Not Inspected | Not Tested |
| CMP-040 | Interactive Components | Floating Button | FR-002, FR-006, FR-008 | Normal, Accessibility, Responsive | Partial | Unknown / Not Inspected | Not Tested |
| CMP-041 | Interactive Components | Loading Indicator | FR-002, FR-004 | Normal | Not Implemented | Unknown / Not Inspected | Not Tested |
| CMP-042 | Content & Navigation | Category Label | FR-002, FR-004 | Normal | Partial | Unknown / Not Inspected | Not Tested |
| CMP-043 | Content & Navigation | Article Card | FR-002, FR-004 | Normal, Responsive, Accessibility | Partial | Unknown / Not Inspected | Not Tested |
| CMP-044 | Content & Navigation | Content Thumbnail | FR-002, FR-004 | Normal | Implemented | Unknown / Not Inspected | Not Tested |
| CMP-045 | Content & Navigation | Content Grid | FR-002, FR-004 | Normal, Responsive, Accessibility | Partial | Unknown / Not Inspected | Not Tested |
| CMP-046 | Content & Navigation | Pagination | FR-002, FR-006, FR-008 | Normal, Accessibility, Responsive | Not Implemented | Unknown / Not Inspected | Not Tested |
| CMP-047 | Content & Navigation | Load More / More Threads | FR-002, FR-006, FR-008 | Normal, Accessibility, Responsive | Not Implemented | Unknown / Not Inspected | Not Tested |
| CMP-048 | Content & Navigation | Gallery Image Viewer | FR-002, FR-006, FR-008 | Normal, Accessibility, Responsive | Implemented | Unknown / Not Inspected | Not Tested |
| CMP-049 | Responsive Components | Responsive Header | FR-002, FR-004 | Normal, Responsive, Accessibility | Implemented | Unknown / Not Inspected | Not Tested |
| CMP-050 | Responsive Components | Responsive Sidebar | FR-002, FR-004 | Normal, Responsive, Accessibility | Not Implemented | Unknown / Not Inspected | Not Tested |
| CMP-051 | Responsive Components | Responsive Bottom Navigation | FR-002, FR-006, FR-008 | Normal, Accessibility, Responsive | Not Implemented | Unknown / Not Inspected | Not Tested |
| CMP-052 | Responsive Components | Responsive Grid | FR-002, FR-004 | Normal, Responsive, Accessibility | Implemented | Unknown / Not Inspected | Not Tested |
| CMP-053 | Responsive Components | Responsive Carousel | FR-002, FR-004 | Normal, Responsive, Accessibility | Implemented | Unknown / Not Inspected | Not Tested |
| CMP-054 | Responsive Components | Responsive Card | FR-002, FR-004 | Normal, Responsive, Accessibility | Partial | Unknown / Not Inspected | Not Tested |
| CMP-055 | Responsive Components | Responsive Table | FR-002, FR-004 | Normal, Responsive, Accessibility | Partial | Unknown / Not Inspected | Not Tested |
| CMP-056 | Responsive Components | Responsive Gallery | FR-002, FR-004 | Normal, Responsive, Accessibility | Implemented | Unknown / Not Inspected | Not Tested |
| CMP-057 | Additional Main Component | Accordion | FR-002, FR-006, FR-008 | Normal, Negative, Accessibility, Responsive | Not Implemented | Unknown / Not Inspected | Not Tested |

Catatan: 57 adalah katalog universal, bukan jumlah minimum yang harus ditemukan pada setiap website. Jangan menghasilkan false positive untuk memenuhi jumlah.

---

## 7. Recommended Extensions — evaluasi terpisah

| ID | Nama | Fokus | Relasi baseline | Status evaluasi |
|---|---|---|---|---|
| EXT-001 | Form & Input Controls | Input, textarea, select, checkbox, radio, button, label | CMP-012, CMP-021 | Evaluation Pending |
| EXT-002 | Form Validation States | Required, invalid, error, disabled submit | CMP-021 | Evaluation Pending |
| EXT-003 | File Upload | File input, batas tipe/ukuran, state upload | Tidak identik | Evaluation Pending |
| EXT-004 | Search & Filter | Search field, filter, hasil, empty result | Navigasi/konten | Evaluation Pending |
| EXT-005 | Sorting Controls | Sort control dan perubahan urutan | CMP-015 | Evaluation Pending |
| EXT-006 | Tabs | Tablist, tab, panel, selected state | Tidak identik | Evaluation Pending |
| EXT-007 | Accordion | Panel buka-tutup | CMP-057 | Mapped to Main Component |
| EXT-008 | Breadcrumbs | Navigasi hierarkis | CMP-001/CMP-007 | Evaluation Pending |
| EXT-009 | Toast & Alert | Notifikasi, role/status, dismiss | Tidak identik | Evaluation Pending |
| EXT-010 | Skeleton Loading | Placeholder dan transisi | CMP-041 | Evaluation Pending |
| EXT-011 | Empty State | Tampilan tanpa data | CMP-019 | Evaluation Pending |
| EXT-012 | Error State | Error UI komponen | Tidak identik | Evaluation Pending |
| EXT-013 | Video Player | Kontrol, playback, accessibility | CMP-027/028/029 | Evaluation Pending |
| EXT-014 | Lazy Loading | Resource load mendekati viewport | CMP-032 | Evaluation Pending |
| EXT-015 | Sticky Elements | Sticky/fixed saat scroll | CMP-001/CMP-049 | Mapped to Existing Behavior |
| EXT-016 | Cookie Consent | Banner/dialog, pilihan, persistensi | Tidak identik | Evaluation Pending |

Kriteria evaluasi: keberadaan kebutuhan, overlap/gap, jenis (komponen/state/perilaku), sinyal deteksi, skenario, risiko, keputusan `Adopt`/`Defer`/`Covered by Baseline`/`Out of Scope`.

---

## 8. Test Scenario Matrix (22 Planning IDs)

22 ID ini adalah **Planning IDs**, bukan runtime execution IDs. Runtime registry berisi 72 skenario (15 fixed + 57 DOM inventory scans). Belum ada crosswalk satu-ke-satu yang disahkan.

| Scenario ID | Domain | Objective | Negative/variation | Minimum evidence | QA Lab |
|---|---|---|---|---|---|
| SCN-NAV-001 | Navigation & Layout | Aktifkan link/menu yang diizinkan | Menu tertutup, viewport sempit, tujuan gagal | URL sebelum/sesudah, screenshot | Normal, Responsive |
| SCN-HDR-001 | Header/Sticky | Amati header posisi awal | Scroll, breakpoint, overlap | Screenshot, computed position | Normal, Responsive |
| SCN-CAR-001 | Carousel | Next/prev/indicator | Batas slide, keyboard, swipe | Active slide/index, screenshot | Normal, Accessibility, Responsive |
| SCN-MOD-001 | Modal | Buka/tutup melalui kontrol | Escape, backdrop, fokus, scroll lock | Screenshot, modal state | Normal, Accessibility, Negative |
| SCN-ACC-001 | Accordion #57 | Trigger membuka panel | Tutup, beberapa panel, keyboard | aria-expanded, visibility | Normal, Accessibility, Negative |
| SCN-EXP-001 | Expand/Collapse #35 | Toggle konten generik | State awal, keyboard, label | State sebelum/sesudah | Normal, Accessibility |
| SCN-TAB-001 | Tabs EXT-006 | Pilih tab, panel aktif | Keyboard, selected state | aria-selected, panel | Normal, Accessibility |
| SCN-FORM-001 | Form EXT-001 | Inventaris kontrol dan fokus | Required kosong/invalid di sandbox | Metadata field, screenshot | Normal, Negative, Accessibility |
| SCN-VAL-001 | Validation EXT-002 | Input valid di sandbox | Kosong/format invalid | Pesan validasi, state | Normal, Negative |
| SCN-UPL-001 | File Upload EXT-003 | Deteksi input dan batas | Tipe/ukuran invalid di sandbox | Metadata input/state | Normal, Negative |
| SCN-SRCH-001 | Search/Filter | Query memperbarui hasil | Kosong/tanpa hasil | Query tersanitasi, jumlah hasil | Normal, Negative |
| SCN-SORT-001 | Sorting | Sort mengubah urutan | Dataset kosong/satu item | Urutan sebelum/sesudah | Normal, Negative |
| SCN-ALERT-001 | Toast/Alert | Notifikasi muncul | Dismiss/timeout | Role, teks tersanitasi | Normal, Accessibility |
| SCN-LOAD-001 | Loading/Skeleton | Placeholder → konten | Timeout/error | State, timing | Normal, Negative |
| SCN-EMPTY-001 | Empty State | Empty message pada fixture | Hasil kosong | Pesan dan state | Normal, Negative |
| SCN-ERR-001 | Error State | Error UI terkontrol | Hanya di sandbox | Pesan, status, screenshot | Negative Test |
| SCN-VID-001 | Video Player | Deteksi kontrol/playback | Tidak autoplay/unduh media | Metadata kontrol | Normal, Accessibility |
| SCN-LAZY-001 | Lazy Loading | Scroll mendekati viewport | Resource gagal/terlambat | Resource state, screenshot | Normal, Negative |
| SCN-CONSENT-001 | Cookie Consent | Amati dialog/opsi | Accept/reject sesuai izin | State dialog | Normal, Negative |
| SCN-RESP-001 | Responsive | Desktop/tablet/mobile | Overflow, overlap, clipping | Screenshot, dimensi | Responsive Lab |
| SCN-A11Y-001 | Accessibility | Nama, role, label, fokus, state | Keyboard-only, missing label | DOM snapshot, focus trace | Accessibility Lab |
| SCN-SEC-001 | Security Behavior | Guard pada fixture lokal | 403 threshold, redirect, blocked origin | Request log tersanitasi | Security Behavior Lab |

Security Behavior Lab bukan audit keamanan seluruh komponen.

---

## 9. Lima QA Lab

| QA Lab | Tujuan | Batas |
|---|---|---|
| Normal Scenarios | Perilaku normal sesuai requirement | Jangan memasukkan bug sengaja |
| Negative Test Lab | Input/kondisi tidak valid | Terisolasi; homepage normal tidak dirusak |
| Accessibility Lab | Pemeriksaan dasar | Bukan klaim WCAG penuh |
| Responsive Lab | Desktop/tablet/mobile | Simpan viewport dan evidence |
| Security Behavior Lab | Allowlist, redirect, 403, safe fixtures | Target berizin; tanpa bypass |

---

## 10. Detection pipeline dan evidence model

Pipeline: page inspection → DOM collection → candidate extraction → component classification → scenario planning → safe execution → evidence capture → result analysis → report/regression.

### 10.1 Detection record minimum

`component_id`, `component_name`, `page_url`, `element_reference`/selector tersanitasi, `detection_signals`, `confidence`, `detection_status`, `behavioral_status`, `evidence_refs`, `notes`, `scanner_version`, `detected_at`.

### 10.2 Test execution/evidence record minimum

Test Case ID, Requirement ID, Component ID, Execution ID, session/scenario/component references, actual result/result kind, timestamp, viewport, URL tersanitasi, evidence reference, scanner version, konfigurasi non-rahasia, Bug ID/severity bila terverifikasi, summary.

Evidence path tidak boleh ditebak. Masking dilakukan sebelum persistensi.

---

## 11. Result, test level, severity

- Test Status: `Not Run`, `Pass`, `Fail`, `Blocked`, `N/A`.
- Test Level: `Unit`, `Integration`, `E2E`, `Manual`.
- Severity hanya untuk bug terverifikasi dengan dampak yang dapat dijelaskan. Rubrik belum ditetapkan; jangan mengarang.

---

## 12. Scenario prioritization

- Tier 1 — Core smoke.
- Tier 2 — Component behavior.
- Tier 3 — Responsive & accessibility.
- Tier 4 — Negative/security behavior (aman/berizin).
- Tier 5 — Regression.

Bobot final belum ditetapkan.

---

## 13. Architecture mapping

| Modul | Tanggung jawab |
|---|---|
| Scanner Orchestrator | Urutan tahap inspeksi |
| Browser Session Manager | Lifecycle Playwright, context, viewport, persistent profile |
| Safety/Request Guard | Allowlist, rate limit, redirect, 403 |
| DOM Inspector | Metadata struktur, atribut, relasi |
| Component Detector | Aturan deteksi 57 + extension |
| Interaction Runner | Aksi non-destruktif dan verifikasi state |
| Scenario Planner | Memilih skenario dari katalog + discovery |
| Test Case Model | Model test case dan review |
| Execution Engine | Menjalankan test case read-only |
| Test Run Manager | Lifecycle run dan hasil |
| Evidence Manager | Screenshot, metadata, redaksi, hash |
| Result Analyzer | Actual vs expected |
| Report Generator | Report terstruktur |
| UAT Generator | Website/CMS UAT dari hasil aktual |
| User Guide Generator | Website/CMS guide dari observasi |
| Document Manager/Renderer | Versi konten + DOCX |
| Regression Manager | Menyimpan/menjalankan regresi |
| Project Data Boundary | Isolasi project/client |

---

## 14. Security, privacy, dan data isolation

1. Jangan merekam password, token, cookie, authorization header, session secret, atau nilai input sensitif.
2. Masking sebelum persistensi.
3. Jangan submit form/checkout/ubah profil/hapus data pada website nyata tanpa izin.
4. Pisahkan project, evidence, report, log, dan backup per client.
5. Simpan versi scanner, waktu, konfigurasi aman, hash evidence.
6. Hanya uji target yang diizinkan.
7. Jangan bypass CAPTCHA, Cloudflare, WAF.
8. Hentikan scan pada batas 403.
9. Update tidak boleh menghapus data.
10. `functional_scan` dan `security_assessment` adalah scope terpisah.
11. Browser profile disimpan di DataRoot, tidak masuk Git.
12. Session hanya dipakai dengan izin sah; challenge → `BLOCKED`.

---

## 15. Implementation roadmap & exit criteria

| Tahap | Deliverable | Exit criteria |
|---|---|---|
| D1 | Requirements & Test Matrix v0.2 | Requirement, katalog, status terpisah disetujui |
| D2 | Demo Website E2E | Discovery → skenario → review → eksekusi → UAT + User Guide |
| D3 | CMS foundation (U6.1) | Auth/session/route/dashboard dasar |
| D4 | CMS RBAC (U6.2) | Matrix role, audit log |
| D5 | CMS content (U6.3) | Page/banner/media |
| D6 | CMS API/frontend (U6.4) | Public API + fallback |
| D7 | CMS test suite (U6.5) | Suite + seed/reset |
| D8 | CMS scanner (U6.6) | `cms_authenticate` + `cms_read` |
| D9 | CMS hardening (U6.7) | Security + regression |
| D10 | CMS UAT + Guide | Dua dokumen CMS berbasis data aktual |
| D11 | Catalog + browser session | 57 status terpisah; session aman |
| D12 | Release validation | Full suite, fresh clone, Go/No-Go |

Belum boleh dianggap selesai: 57 behavioral testing menyeluruh, kalibrasi confidence, bobot prioritas, integrasi penuh Playground-CMS, deteksi seluruh pola custom, CMS UAT/Guide.

---

## 16. Test case record template

| Field | Nilai |
|---|---|
| Test Case ID | `TC-...` |
| Requirement ID | `RQ-...`/`FR-...` |
| Component ID | `CMP-...` |
| Extension ID | `EXT-...` |
| Scenario ID | `SCN-...` |
| Source | Baseline/Extension/Real Discovery |
| Objective | |
| Preconditions | |
| Test Steps | |
| Expected Result | |
| Actual Result | Belum dijalankan |
| Test Level | Unit/Integration/E2E/Manual |
| QA Lab | Normal/Negative/Accessibility/Responsive/Security |
| Test Status | Not Run |
| Evidence Reference | Belum tersedia |
| Bug ID/Severity | |
| Notes | |
| Last Verified | Belum diverifikasi |

---

## 17. Open decisions / review items

1. Audit source/runtime CMP-001–CMP-057 per komponen.
2. Keputusan extension: Adopt/Defer/Covered/Out of Scope.
3. Selector/evidence schema final dan retensi.
4. Rubrik severity dan prioritas.
5. Viewport target final.
6. Kriteria izin aksi interaktif pada website nyata.
7. Integrasi scenario registry/evidence ke Playground.
8. Acceptance criteria final CMS.
9. D8, D9, D11–D16 (U6).
10. Persetujuan bobot progress.

---

## 18. Development SOP & portability

- Satu checkpoint/batch pada satu waktu.
- Jangan klaim berhasil sebelum output/bukti diperiksa.
- Backup sebelum perubahan besar.
- Jalankan regression relevan.
- Jangan menambah dependency tanpa alasan.
- Jangan commit/push tanpa instruksi.
- Jangan gunakan `git add .`, `git reset`, `git checkout`, `git clean`, atau force push.
- Jangan memindahkan venv antarperangkat.
- Pisahkan data klien; jangan catat kredensial.
- Jangan bypass CAPTCHA/Cloudflare/WAF; stop pada 403.
- Jangan hapus data/evidence/log/backup tanpa izin.

### Script batch storage policy

Script sekali pakai disimpan di `Script_batch`, bukan root repository. Lokasi kantor yang tercatat: `C:\Users\RBZ-NB-0004\Projects\Script_batch`; backup: `C:\Users\RBZ-NB-0004\AI_QA_Assistant_Backups`. Pada laptop lain, verifikasi lokasi sendiri.

---

## 19. Change log

| Tanggal | Versi | Perubahan |
|---|---|---|
| 2026-11-28 | 0.1-draft | Penyusunan awal: 56 baseline + Accordion #57; 16 extension |
| 2026-12-01 | 0.2 | Rebaseline: requirement register dengan target/status terpisah, empat dokumen output, CMS U6, browser session, Security Assessment opsional, n8n opsional, milestone roadmap v2.0 |

---

## 20. Next checkpoint

Demo Website 2–4 Desember 2026: integrasi discovery → skenario → review → eksekusi → Website UAT + Website User Guide, dengan acceptance criteria Roadmap §5.6.

**Tidak ada source code yang diubah dalam penyusunan matriks ini.**
