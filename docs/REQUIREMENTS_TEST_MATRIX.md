# AI QA Assistant — Requirements & Test Matrix

- **Dokumen:** `REQUIREMENTS_TEST_MATRIX.md`
- **Tanggal:** 28 November 2026
- **Versi:** 0.1-draft
- **Status:** Draft kerja untuk review; source code tidak diubah.
- **Scope disepakati:** 56 komponen baseline + Accordion #57; 16 Recommended Extensions dicatat dan dievaluasi terpisah.

---

## 1. Tujuan dan prinsip

Dokumen ini menghubungkan kebutuhan, katalog komponen, test scenario, hasil aktual, dan evidence agar keputusan QA dapat ditelusuri.

1. **Evidence first:** setiap deteksi dan hasil tes harus memiliki bukti yang dapat diperiksa.
2. **No invented findings:** jangan mengisi actual result, Pass, Fail, bug, atau evidence sebelum benar-benar diamati.
3. **Detection ≠ test result:** keberadaan komponen, keberhasilan interaksi, dan temuan bug adalah status berbeda.
4. **Confidence-aware:** deteksi menggunakan `Confirmed`, `Probable`, `Needs Review`, atau `Not Detected`.
5. **Progressive enhancement:** hasil parsial tetap dapat diberikan bila teknik inspeksi tertentu tidak tersedia.
6. **Safe execution:** hanya URL/origin yang diizinkan; patuhi rate limit, redirect policy, dan stop threshold 403.
7. **Client isolation:** konfigurasi, log, report, dan evidence terpisah per project/client.
8. **Portable/local-first:** fungsi dasar diutamakan berjalan lokal tanpa layanan berbayar.
9. **Regression retention:** pola yang direproduksi dan diverifikasi dapat menjadi regression test.
10. **No destructive assumptions:** jangan submit form, checkout, mengubah profil, menghapus data, atau melakukan aksi berdampak nyata tanpa izin eksplisit.

### Status yang digunakan

| Field | Nilai | Makna |
|---|---|---|
| Implementation Status | Implemented / Partial / Not Implemented / Out of Scope | Status implementasi berdasarkan audit dan bukti |
| Test Status | Not Run / Pass / Fail / Blocked / N/A | Status eksekusi test case |
| Detection Status | Confirmed / Probable / Needs Review / Not Detected | Kekuatan bukti klasifikasi |

`Belum diaudit` bukan `Not Implemented`. `Pass` hanya setelah actual result diperiksa. `Blocked` bukan `Fail`. `N/A` wajib disertai alasan. Confidence bukan skor kualitas website.

## 2. Keputusan scope

- CMP-001 sampai CMP-056 adalah baseline wajib; nama dan kategorinya dipertahankan.
- Accordion adalah komponen utama terpisah `CMP-057`, tidak digabung dengan Expand / Collapse `CMP-035`.
- Sticky Elements diuji sebagai perilaku layout, terutama pada Header / Responsive Header; bukan komponen katalog tersendiri.
- Lima QA Lab merupakan dimensi pengujian, bukan pengganti baseline.
- EXT-001 sampai EXT-016 adalah daftar evaluasi terpisah. Tidak otomatis menjadi implementasi wajib saat ini.
- `EXT-007 Accordion` merujuk ke `CMP-057`, bukan komponen tambahan kedua.
- `EXT-015 Sticky Elements` merujuk ke perilaku CMP-001/CMP-049, bukan komponen katalog baru.

## 3. Functional Requirements

| ID | Requirement | Hasil yang diharapkan / acceptance notes |
|---|---|---|
| FR-001 | Page Inspection | Mengambil URL, title, status navigasi, viewport, metadata inspeksi aktual |
| FR-002 | DOM Inventory | Menginventaris elemen semantik, atribut penting, relasi parent-child, kandidat; hindari nilai input sensitif |
| FR-003 | Component Classification | Memetakan kandidat ke 57 komponen utama dan daftar extension terpisah; simpan alasan/sinyal |
| FR-004 | Detection Evidence | Menyimpan selector aman, ringkasan DOM, atribut relevan, screenshot bila diizinkan, alasan klasifikasi |
| FR-005 | Confidence | Memberi tingkat keyakinan dan alasan; kandidat ambigu masuk review |
| FR-006 | Safe Interaction | Menguji aksi non-destruktif: klik, expand/collapse, tab, modal, navigasi |
| FR-007 | Responsive Inspection | Memeriksa viewport desktop, tablet, mobile yang dikonfigurasi; simpan ukuran aktual |
| FR-008 | Accessibility Checks | Memeriksa nama aksesibel, role, label, fokus keyboard, state, struktur dasar; bukan otomatis audit WCAG penuh |
| FR-009 | Negative Scenarios | Menguji input kosong/tidak valid dan kondisi error hanya pada form/sandbox aman |
| FR-010 | Scenario Generation | Memilih skenario berdasarkan komponen terdeteksi, risiko, dan prasyarat |
| FR-011 | Result Separation | Memisahkan detected, tested, passed, failed, blocked, not_applicable, needs_review |
| FR-012 | Evidence & Report | Menghubungkan requirement, test case, hasil, evidence; path tidak boleh ditebak |
| FR-013 | Safety Guard | Mematuhi allowlist origin, rate limit, batas 403, kebijakan redirect |
| FR-014 | Client Isolation | Menyimpan hasil pada ruang data project/client yang benar |
| FR-015 | Regression Suite | Menyimpan skenario terverifikasi untuk dijalankan ulang |
| FR-016 | Audit Trail | Mencatat waktu, versi scanner, konfigurasi non-rahasia, hasil; tanpa password/token/cookie/secret |

## 4. Component Inventory — 57 komponen utama

**Status implementasi source berdasarkan registry pada snapshot 29 November 2026:** 21 `Implemented`, 19 `Partial`, dan 17 `Not Implemented`. Status per komponen di tabel disinkronkan dengan `qaComponents` pada `local_test_site/playground/assets/app.js`. Ini adalah klasifikasi source, bukan hasil browser runtime atau Test Status `Pass`; browser verification tetap dicatat terpisah.

| ID | Kategori | Nama | Requirement terkait | Test dimension awal | Implementation Status | Evidence / Notes |
|---|---|---|---|---|---|---|
| CMP-001 | Navigation & Layout | Header | FR-002, FR-004 | Normal, Responsive, Accessibility | Implemented | |
| CMP-002 | Navigation & Layout | Logo | FR-002, FR-004 | Normal | Implemented | |
| CMP-003 | Navigation & Layout | Hamburger Menu | FR-002, FR-006, FR-008 | Normal, Accessibility, Responsive | Implemented | |
| CMP-004 | Navigation & Layout | Expandable Sidebar | FR-002, FR-006, FR-008 | Normal, Accessibility, Responsive | Not Implemented | |
| CMP-005 | Navigation & Layout | Overlay Navigation | FR-002, FR-006, FR-008 | Normal, Accessibility, Responsive | Partial | |
| CMP-006 | Navigation & Layout | Bottom Navigation | FR-002, FR-006, FR-008 | Normal, Accessibility, Responsive | Not Implemented | |
| CMP-007 | Navigation & Layout | Footer | FR-002, FR-004 | Normal | Implemented | |
| CMP-008 | Navigation & Layout | Floating Go to Top | FR-002, FR-004 | Normal | Partial | |
| CMP-009 | Homepage & Content | Hero Banner | FR-002, FR-004 | Normal | Implemented | |
| CMP-010 | Homepage & Content | Image Carousel / Slider | FR-002, FR-004 | Normal, Responsive, Accessibility | Implemented | |
| CMP-011 | Homepage & Content | Carousel Indicator | FR-002, FR-004 | Normal, Responsive, Accessibility | Implemented | |
| CMP-012 | Homepage & Content | CTA Button | FR-002, FR-006, FR-008 | Normal, Accessibility, Responsive | Implemented | |
| CMP-013 | Homepage & Content | What's On Section | FR-002, FR-004 | Normal | Implemented | |
| CMP-014 | Homepage & Content | Event Card | FR-002, FR-004 | Normal, Responsive, Accessibility | Partial | |
| CMP-015 | Homepage & Content | Winner Table | FR-002, FR-004 | Normal, Responsive, Accessibility | Implemented | |
| CMP-016 | Homepage & Content | Horizontal Carousel | FR-002, FR-004 | Normal, Responsive, Accessibility | Not Implemented | |
| CMP-017 | Homepage & Content | Highlights Section | FR-002, FR-004 | Normal | Implemented | |
| CMP-018 | Homepage & Content | Category Card | FR-002, FR-004 | Normal, Responsive, Accessibility | Partial | |
| CMP-019 | Homepage & Content | Latest Discussions | FR-002, FR-004 | Normal | Implemented | |
| CMP-020 | Homepage & Content | Discussion Card | FR-002, FR-004 | Normal, Responsive, Accessibility | Partial | |
| CMP-021 | Homepage & Content | Comment Input | FR-002, FR-006, FR-008, FR-009 | Normal, Negative, Accessibility | Not Implemented | |
| CMP-022 | Homepage & Content | Comment Thread | FR-002, FR-004 | Normal | Not Implemented | |
| CMP-023 | Homepage & Content | Nested Comments | FR-002, FR-004 | Normal | Not Implemented | |
| CMP-024 | Homepage & Content | Like Button | FR-002, FR-006, FR-008 | Normal, Accessibility, Responsive | Not Implemented | |
| CMP-025 | Homepage & Content | Comment Counter | FR-002, FR-004 | Normal | Partial | |
| CMP-026 | Homepage & Content | View Counter | FR-002, FR-004 | Normal | Partial | |
| CMP-027 | Homepage & Content | Reels Section | FR-002, FR-004 | Normal | Partial | |
| CMP-028 | Homepage & Content | Video Card | FR-002, FR-004 | Normal, Responsive, Accessibility | Partial | |
| CMP-029 | Homepage & Content | Video Play Button | FR-002, FR-006, FR-008 | Normal, Accessibility, Responsive | Partial | |
| CMP-030 | Homepage & Content | Gallery Section | FR-002, FR-004 | Normal, Responsive, Accessibility | Implemented | |
| CMP-031 | Homepage & Content | Masonry Grid | FR-002, FR-004 | Normal, Responsive, Accessibility | Not Implemented | |
| CMP-032 | Homepage & Content | Infinite Scroll | FR-002, FR-004 | Normal, Responsive, Accessibility | Not Implemented | |
| CMP-033 | Interactive Components | Hover Interaction | FR-002, FR-004 | Normal | Implemented | |
| CMP-034 | Interactive Components | Tooltip | FR-002, FR-006, FR-008 | Normal, Accessibility, Responsive | Not Implemented | |
| CMP-035 | Interactive Components | Expand / Collapse | FR-002, FR-006, FR-008 | Normal, Accessibility, Responsive | Partial | |
| CMP-036 | Interactive Components | Scrollable Container | FR-002, FR-004 | Normal, Responsive, Accessibility | Partial | |
| CMP-037 | Interactive Components | Horizontal Scroll | FR-002, FR-004 | Normal, Responsive, Accessibility | Partial | |
| CMP-038 | Interactive Components | Vertical Scroll | FR-002, FR-004 | Normal, Responsive, Accessibility | Not Implemented | |
| CMP-039 | Interactive Components | Modal / Popup | FR-002, FR-006, FR-008 | Normal, Accessibility, Responsive | Implemented | |
| CMP-040 | Interactive Components | Floating Button | FR-002, FR-006, FR-008 | Normal, Accessibility, Responsive | Partial | |
| CMP-041 | Interactive Components | Loading Indicator | FR-002, FR-004 | Normal | Not Implemented | |
| CMP-042 | Content & Navigation Components | Category Label | FR-002, FR-004 | Normal | Partial | |
| CMP-043 | Content & Navigation Components | Article Card | FR-002, FR-004 | Normal, Responsive, Accessibility | Partial | |
| CMP-044 | Content & Navigation Components | Content Thumbnail | FR-002, FR-004 | Normal | Implemented | |
| CMP-045 | Content & Navigation Components | Content Grid | FR-002, FR-004 | Normal, Responsive, Accessibility | Partial | |
| CMP-046 | Content & Navigation Components | Pagination | FR-002, FR-006, FR-008 | Normal, Accessibility, Responsive | Not Implemented | |
| CMP-047 | Content & Navigation Components | Load More / More Threads | FR-002, FR-006, FR-008 | Normal, Accessibility, Responsive | Not Implemented | |
| CMP-048 | Content & Navigation Components | Gallery Image Viewer | FR-002, FR-006, FR-008 | Normal, Accessibility, Responsive | Implemented | |
| CMP-049 | Responsive Components | Responsive Header | FR-002, FR-004 | Normal, Responsive, Accessibility | Implemented | |
| CMP-050 | Responsive Components | Responsive Sidebar | FR-002, FR-004 | Normal, Responsive, Accessibility | Not Implemented | |
| CMP-051 | Responsive Components | Responsive Bottom Navigation | FR-002, FR-006, FR-008 | Normal, Accessibility, Responsive | Not Implemented | |
| CMP-052 | Responsive Components | Responsive Grid | FR-002, FR-004 | Normal, Responsive, Accessibility | Implemented | |
| CMP-053 | Responsive Components | Responsive Carousel | FR-002, FR-004 | Normal, Responsive, Accessibility | Implemented | |
| CMP-054 | Responsive Components | Responsive Card | FR-002, FR-004 | Normal, Responsive, Accessibility | Partial | |
| CMP-055 | Responsive Components | Responsive Table | FR-002, FR-004 | Normal, Responsive, Accessibility | Partial | |
| CMP-056 | Responsive Components | Responsive Gallery | FR-002, FR-004 | Normal, Responsive, Accessibility | Implemented | |
| CMP-057 | Additional Main Component | Accordion | FR-002, FR-006, FR-008 | Normal, Negative, Accessibility, Responsive | Not Implemented | Terpisah dari CMP-035; EXT-007 merujuk ke ID ini |

Pemetaan test dimension adalah rekomendasi relevansi awal, bukan klaim bahwa test telah tersedia atau harus dijalankan pada setiap website. Security tidak dipaksakan pada setiap komponen.

## 5. Recommended Extensions — evaluasi terpisah

| ID | Nama | Fokus | Potensi overlap / relasi baseline | Status evaluasi | Catatan |
|---|---|---|---|---|---|
| EXT-001 | Form & Input Controls | Input, textarea, select, checkbox, radio, button, label | CMP-012 CTA Button, CMP-021 Comment Input, kontrol lain | Evaluation Pending | Evaluasi cakupan kontrol secara menyeluruh |
| EXT-002 | Form Validation States | Required, invalid, error message, valid, disabled submit | CMP-021 Comment Input; perlu gap analysis | Evaluation Pending | |
| EXT-003 | File Upload | File input, batas tipe/ukuran, state upload | Tidak ada baseline khusus yang identik | Evaluation Pending | Jangan upload tanpa izin |
| EXT-004 | Search & Filter | Search field, filter, hasil, empty result | Relasi ke navigasi/konten; tidak identik | Evaluation Pending | |
| EXT-005 | Sorting Controls | Sort control dan perubahan urutan | CMP-015 Winner Table/list bila perilaku sorting ada | Evaluation Pending | |
| EXT-006 | Tabs | Tablist, tab, panel, selected state | Tidak ada baseline khusus yang identik | Evaluation Pending | |
| EXT-007 | Accordion | Panel yang dibuka-tutup oleh trigger | CMP-057 Accordion | Mapped to Main Component | Hindari hitung ganda |
| EXT-008 | Breadcrumbs | Navigasi hierarkis dan link ancestor | CMP-001/CMP-007 hanya navigasi umum | Evaluation Pending | |
| EXT-009 | Toast & Alert | Notifikasi, role/status, dismiss | Tidak identik dengan CMP-041 Loading Indicator | Evaluation Pending | |
| EXT-010 | Skeleton Loading | Placeholder dan transisi ke konten | CMP-041 Loading Indicator; evaluasi perbedaan state | Evaluation Pending | |
| EXT-011 | Empty State | Tampilan tanpa data/hasil | Dapat muncul pada CMP-019 dan daftar konten | Evaluation Pending | |
| EXT-012 | Error State | Error UI komponen, bukan HTTP error | Tidak identik dengan CMP-041 | Evaluation Pending | |
| EXT-013 | Video Player | Kontrol, playback state, accessibility | CMP-027 Reels, CMP-028 Video Card, CMP-029 Play Button | Evaluation Pending | Reels image preview bukan bukti video player |
| EXT-014 | Lazy Loading | Resource load saat mendekati viewport | CMP-032 Infinite Scroll bukan perilaku yang sama | Evaluation Pending | |
| EXT-015 | Sticky Elements | Sticky/fixed saat scroll dan breakpoint | CMP-001 Header dan CMP-049 Responsive Header | Mapped to Existing Behavior | Bukan komponen katalog baru |
| EXT-016 | Cookie Consent | Banner/dialog, pilihan, persistensi | Tidak ada baseline khusus yang identik | Evaluation Pending | Jangan ubah preferensi permanen tanpa izin |

### Kriteria evaluasi extension

Untuk setiap extension, catat keberadaan kebutuhan, overlap/gap baseline, apakah ia komponen/state/perilaku/test dimension, sinyal deteksi, skenario relevan, risiko interaksi, dan keputusan `Adopt`, `Defer`, `Covered by Baseline`, atau `Out of Scope` (alasan wajib).

## 6. Test Scenario Matrix

**Pemisahan planning dan runtime registry:** 22 ID pada tabel ini adalah **Planning IDs** untuk kebutuhan/perencanaan cakupan. ID tersebut bukan ID eksekusi dari aplikasi. Runtime registry pada `local_test_site/playground/assets/app.js` berisi 72 skenario: 15 fixed runtime scenarios + 57 component DOM inventory scans. Belum ada pemetaan satu-ke-satu yang disahkan antara 22 Planning IDs dan 72 runtime scenarios; jangan menganggap keduanya setara atau menggabungkan hasilnya. Mapping harus ditambahkan hanya setelah langkah, expected result, dan bukti runtime yang sesuai diverifikasi.


Matriks ini kerangka awal. Expected result wajib disesuaikan dengan requirement dan perilaku aktual target. Belum ada skenario yang dianggap lulus sebelum dieksekusi dan evidence diperiksa.

| Scenario ID | Domain / Component | Objective & core scenario | Negative / variation | Minimum evidence | QA Lab |
|---|---|---|---|---|---|
| SCN-NAV-001 | Navigation & Layout | Aktifkan link/menu yang diizinkan; periksa tujuan | Menu tertutup, viewport sempit, tujuan gagal | URL sebelum/sesudah, screenshot | Normal, Responsive |
| SCN-HDR-001 | Header / Sticky | Amati header pada posisi awal | Scroll, breakpoint, overlap konten | Screenshot sebelum/sesudah, computed position | Normal, Responsive |
| SCN-CAR-001 | Carousel / Slider | Next/prev/indicator memilih slide | Batas slide, keyboard, swipe bila didukung | Active slide/index, screenshot | Normal, Accessibility, Responsive |
| SCN-MOD-001 | Modal / Popup | Buka melalui trigger dan tutup melalui kontrol | Escape, backdrop, fokus, scroll lock | Screenshot, modal state, active element | Normal, Accessibility, Negative |
| SCN-ACC-001 | Accordion #57 | Trigger membuka panel yang terkait | Tutup kembali, beberapa panel, keyboard | aria-expanded, panel visibility, screenshot | Normal, Accessibility, Negative |
| SCN-EXP-001 | Expand / Collapse #35 | Toggle konten generik | State awal, keyboard, perubahan label | State sebelum/sesudah | Normal, Accessibility |
| SCN-TAB-001 | Tabs EXT-006 | Pilih tab dan periksa panel aktif | Keyboard, selected state, panel tersembunyi | aria-selected, panel aktif | Normal, Accessibility |
| SCN-FORM-001 | Form/Input EXT-001 | Inventaris kontrol dan fokus tanpa submit | Required kosong / tipe tidak sesuai hanya di sandbox | Metadata field, screenshot; nilai sensitif disamarkan | Normal, Negative, Accessibility |
| SCN-VAL-001 | Validation EXT-002 | Uji input valid di sandbox | Kosong/format invalid dan error clear di sandbox | Pesan validasi, state field | Normal, Negative |
| SCN-UPL-001 | File Upload EXT-003 | Deteksi input dan metadata batas | Tipe/ukuran invalid hanya di sandbox | Metadata input/state; tanpa persistensi file tanpa izin | Normal, Negative |
| SCN-SRCH-001 | Search/Filter EXT-004 | Query/filter memperbarui hasil | Query kosong/tanpa hasil | Query tersanitasi, jumlah hasil | Normal, Negative |
| SCN-SORT-001 | Sorting EXT-005 | Pilihan sort mengubah urutan | Dataset kosong/satu item | Urutan sebelum/sesudah | Normal, Negative |
| SCN-ALERT-001 | Toast/Alert EXT-009 | Notifikasi muncul dan terbaca | Dismiss/timeout | Role, teks tersanitasi, screenshot | Normal, Accessibility |
| SCN-LOAD-001 | Loading/Skeleton | Placeholder berubah menjadi konten | Timeout/error | State, timing, screenshot | Normal, Negative |
| SCN-EMPTY-001 | Empty State EXT-011 | Empty message tampil pada kondisi kosong fixture | Hasil kosong setelah query/filter | Pesan dan state | Normal, Negative |
| SCN-ERR-001 | Error State EXT-012 | Error UI sesuai kondisi uji terkontrol | Error hanya di sandbox | Pesan, status komponen, screenshot | Negative Test |
| SCN-VID-001 | Video Player EXT-013 | Deteksi kontrol dan playback state | Tidak autoplay; tidak mengunduh media | Metadata kontrol dan state | Normal, Accessibility |
| SCN-LAZY-001 | Lazy Loading EXT-014 | Scroll mendekati viewport dan amati resource | Resource gagal/terlambat pada fixture lokal | Resource state, screenshot | Normal, Negative |
| SCN-CONSENT-001 | Cookie Consent EXT-016 | Amati dialog dan opsi consent | Accept/reject hanya sesuai izin/fixture | State dialog dan tindakan terpilih | Normal, Negative |
| SCN-RESP-001 | Responsive | Jalankan pada desktop/tablet/mobile terkonfigurasi | Overflow, overlap, clipping | Screenshot dan dimensi viewport | Responsive Lab |
| SCN-A11Y-001 | Accessibility | Periksa nama, role, label, fokus, state | Keyboard-only, missing label, focus loss | DOM snapshot terpilih, focus trace | Accessibility Lab |
| SCN-SEC-001 | Security Behavior | Uji guard pada fixture lokal yang diizinkan | 403 threshold, redirect policy, blocked origin | Request log tersanitasi, status, stop reason | Security Behavior Lab |

Security Behavior Lab tidak berarti menguji keamanan semua komponen. Jalankan hanya bila relevan, aman, terisolasi, dan berizin.

## 7. Lima QA Lab

| QA Lab | Tujuan | Batas |
|---|---|---|
| Normal Scenarios | Memastikan perilaku normal sesuai requirement | Jangan memasukkan bug yang sengaja direproduksi |
| Negative Test Lab | Memeriksa input/kondisi tidak valid | Terisolasi; homepage normal tidak dibuat rusak |
| Accessibility Lab | Pemeriksaan aksesibilitas dasar | Bukan klaim audit WCAG penuh tanpa cakupan audit yang sesuai |
| Responsive Lab | Memeriksa desktop/tablet/mobile | Simpan viewport aktual dan evidence |
| Security Behavior Lab | Memeriksa allowlist, redirect, 403 stop threshold, safe error fixtures | Target berizin; tidak bypass CAPTCHA/WAF/Cloudflare |

Komentar HTML kondisi khusus: `NORMAL PLACEHOLDER`, `NEGATIVE TEST`, dan `INTENTIONAL BUG REPRODUCTION` harus menjelaskan kondisi yang dimaksud agar tidak disalahartikan sebagai bug tak sengaja.

## 8. Detection Pipeline & Evidence Model

Pipeline konseptual: Page inspection → DOM collection → candidate extraction → component classification → scenario planning → safe execution → evidence capture → result analysis → report/regression update.

Sinyal deteksi yang dapat dikombinasikan:
- Semantic HTML (`button`, `nav`, `form`, `input`, `table`, `dialog`, `video`, dll.).
- ARIA (`role`, `aria-label`, `aria-expanded`, `aria-selected`, `aria-controls`, `aria-live`).
- Relasi DOM (trigger-panel, label-control, tab-panel, parent-child, grouping).
- Atribut interaksi (`href`, `type`, `disabled`, `required`, `multiple`, `controls`).
- Computed style/layout (sticky/fixed, overflow, visibility, ukuran, breakpoint).
- Runtime behavior setelah aksi aman.
- Network metadata dalam batas kebijakan keamanan.

Satu sinyal lemah tidak membuktikan komponen. Contoh: `div` dengan event click tidak otomatis berarti tab atau accordion.

### Detection record minimum

`component_id`, `component_name`, `page_url`, `element_reference`/selector tersanitasi, `detection_signals`, `confidence`, `detection_status`, `evidence_refs`, `notes`, `scanner_version`, `detected_at`.

Selector bukan identitas permanen; simpan konteks evidence dan validasi selector sebelum replay.

### Test execution / evidence record minimum

Test Case ID, Requirement ID, Component ID bila relevan, Execution ID unik, session/scenario/component references, actual result/result kind, timestamp, viewport aktual, URL tersanitasi, evidence reference/bentuk evidence, scanner version, konfigurasi non-rahasia, Bug ID/severity bila terverifikasi, summary konsisten.

Evidence path tidak boleh ditebak. Masking data sensitif dilakukan sebelum evidence/log disimpan.

## 9. Result, Test Level, dan Severity

### Test Status
- `Not Run`: belum dieksekusi.
- `Pass`: actual result diperiksa dan memenuhi expected result.
- `Fail`: actual result diperiksa dan tidak memenuhi expected result.
- `Blocked`: tidak dapat dilanjutkan karena prasyarat/akses/guard; bukan Fail.
- `N/A`: tidak berlaku, dengan alasan.

### Detection Status
- `Confirmed`: bukti struktural/perilaku cukup kuat.
- `Probable`: beberapa sinyal, belum cukup pasti.
- `Needs Review`: sinyal ambigu/bertentangan.
- `Not Detected`: tidak ditemukan bukti pada halaman/kondisi yang diperiksa; bukan bukti fitur tidak ada di seluruh website.

Test Level: `Unit`, `Integration`, `E2E`, `Manual`.

Severity hanya diberikan untuk bug terverifikasi dengan dampak yang dapat dijelaskan. Dokumen sumber belum menetapkan bobot/threshold severity; jangan mengarang rubrik.

## 10. Scenario Prioritization

Gunakan tier bertingkat:
- **Tier 1 — Core smoke:** komponen utama, navigasi, error fatal, kontrol terlihat.
- **Tier 2 — Component behavior:** interaksi spesifik komponen terdeteksi.
- **Tier 3 — Responsive & accessibility:** viewport dan pemeriksaan aksesibilitas.
- **Tier 4 — Negative/security behavior:** hanya kondisi aman, sandbox, atau izin eksplisit.
- **Tier 5 — Regression:** skenario historis relevan dan masih valid.

Prioritas dapat mempertimbangkan dampak pengguna, frekuensi komponen, confidence deteksi, perubahan terbaru, dan biaya eksekusi. Bobot final belum ditetapkan; jangan dikarang sebelum ada data hasil uji.

## 11. Architecture Mapping (konseptual)

| Modul | Tanggung jawab |
|---|---|
| Scanner Orchestrator | Mengatur tahap inspeksi dan urutan modul |
| Browser Session Manager | Lifecycle Playwright, context, viewport |
| Safety / Request Guard | Allowlist origin, rate limit, redirect policy, batas 403 |
| DOM Inspector | Metadata struktur, atribut, relasi, kandidat |
| Component Detector | Aturan deteksi komponen dan extension |
| Interaction Runner | Aksi non-destruktif dan verifikasi state |
| Scenario Planner | Memilih skenario dari katalog dan hasil deteksi |
| Evidence Manager | Screenshot, metadata, redaksi, referensi file |
| Result Analyzer | Membandingkan actual dengan expected |
| Report Generator | Laporan terstruktur dan ringkasan |
| Regression Manager | Menyimpan dan menjalankan skenario regresi |
| Project Data Boundary | Memastikan hasil terikat pada project/client ID |

Desain ini konseptual; tidak semua modul harus dibuat sekaligus. Pertahankan modul scanner dan safety yang berfungsi. Modul baru hanya ditambahkan bila requirement dan test jelas.

## 12. Security, Privacy, dan Data Isolation

1. Jangan merekam password, token, cookie, authorization header, atau nilai input sensitif.
2. Masking dilakukan sebelum persistensi evidence/log.
3. Jangan submit form, checkout, mengubah profil, atau menghapus data pada website nyata.
4. Pisahkan project, evidence, report, log, dan backup per klien.
5. Simpan versi scanner, waktu, konfigurasi aman, dan hash evidence bila relevan.
6. Hanya uji website yang telah mendapat izin.
7. Jangan bypass CAPTCHA, Cloudflare, WAF, atau mekanisme keamanan.
8. Hentikan scan setelah batas 403 yang dikonfigurasi tercapai.
9. Update aplikasi tidak boleh menghapus data proyek, report, evidence, atau log.
10. Jangan hapus backup/evidence tanpa izin.

## 13. Implementation Roadmap & Exit Criteria

| Tahap | Deliverable | Exit criteria |
|---|---|---|
| D1 | Requirements & Test Matrix | Requirement ID, katalog, skenario direview/disetujui |
| D2 | Machine-readable Component Catalog | 57 komponen + 16 extension terpisah, tanpa duplikasi semantik |
| D3 | DOM Inventory & Evidence Schema | Kandidat dapat ditelusuri ke bukti |
| D4 | Baseline Detector | Deteksi awal dan confidence diuji pada QA Playground |
| D5 | Interaction Runner | Aksi aman dan verifikasi state berjalan |
| D6 | Scenario Planner | Skenario dipilih berdasarkan hasil deteksi |
| D7 | Responsive / Accessibility Modules | Matriks viewport dan keyboard teruji |
| D8 | Negative / Security Lab | Skenario negatif aman dan terisolasi |
| D9 | Reporting & Regression | Hasil/evidence tersusun dan dapat diulang |

Belum boleh dianggap selesai: deteksi otomatis 57 komponen dan extension belum terbukti; confidence belum dikalibrasi; bobot prioritas belum ditetapkan; integrasi penuh QA Playground dengan scanner belum dibuktikan; deteksi seluruh pola custom belum terbukti; status implementasi individual 57 komponen belum diisi.

## 14. Test Case Record Template

| Field | Nilai |
|---|---|
| Test Case ID | `TC-...` |
| Requirement ID | `FR-...` |
| Component ID | `CMP-...` / kosong bila tidak relevan |
| Extension ID | `EXT-...` / kosong bila tidak relevan |
| Scenario ID | `SCN-...` |
| Source | Baseline / Recommended Extension / Real Website Discovery |
| Objective | |
| Preconditions | |
| Test Steps | |
| Expected Result | |
| Actual Result | Belum dijalankan |
| Test Level | Unit / Integration / E2E / Manual |
| QA Lab | Normal / Negative / Accessibility / Responsive / Security |
| Test Status | Not Run |
| Evidence Reference | Belum tersedia |
| Bug ID / Severity | |
| Notes | |
| Last Verified | Belum diverifikasi |

## 15. Open Decisions / Review Items

1. Hasil source/runtime audit CMP-001 sampai CMP-057.
2. Keputusan Adopt / Defer / Covered by Baseline / Out of Scope untuk setiap extension.
3. Selector/evidence schema final dan retensi evidence.
4. Rubrik severity dan aturan prioritas skenario.
5. Viewport target final desktop/tablet/mobile.
6. Kriteria izin dan konfigurasi untuk aksi interaktif pada website nyata.
7. Integrasi scenario registry dan evidence manager ke QA Playground.
8. Acceptance criteria final CMS lokal dan keseluruhan roadmap Playground.

## 16. Development SOP & Portability

- Satu checkpoint/batch pada satu waktu; berikan perintah PowerShell siap salin dan tunggu hasil sebelum lanjut.
- Jangan menganggap langkah berhasil sebelum output/bukti diperiksa; jika error, diagnosis dahulu.
- Backup sebelum perubahan besar; pertahankan fitur/test yang sudah berfungsi.
- Jalankan regression test relevan; perbarui dokumentasi saat arsitektur, dependensi, konfigurasi, atau cara menjalankan berubah.
- Jangan menambah dependency tanpa alasan; utamakan gratis, lokal, ringan, portabel.
- Jangan commit kecuali diminta. Jangan gunakan `git add .`, `git reset`, `git checkout`, `git clean`, atau force push.
- Jangan memindahkan virtual environment antarperangkat; setiap laptop membuat environment sendiri.
- Pisahkan data klien; jangan mencatat kredensial.
- Jangan bypass CAPTCHA, Cloudflare, WAF, atau kontrol keamanan; hentikan scan pada threshold 403.
- Jangan menghapus data proyek, evidence, log, backup, atau report tanpa izin.

### Script Batch Storage Policy

Script sekali pakai untuk pengembangan, perbaikan, migrasi, audit, dan checkpoint disimpan di folder `Script_batch`, bukan Downloads atau root repository.

Lokasi yang tercatat pada laptop kantor:
`C:\Users\RBZ-NB-0004\Projects\Script_batch`

Lokasi backup yang tercatat:
`C:\Users\RBZ-NB-0004\AI_QA_Assistant_Backups`

Jika bekerja pada laptop lain (misalnya laptop rumah), verifikasi dan gunakan lokasi `Script_batch` serta backup yang sesuai pada laptop tersebut; jangan mengasumsikan path laptop kantor tersedia.

## 17. Change Log

| Tanggal | Versi | Perubahan |
|---|---|---|
| 2026-11-28 | 0.1-draft | Penyusunan awal berdasarkan Technical Design, Living QA Playground checkpoint, dan Checkpoint E; scope 56 baseline + Accordion #57; 16 extension dievaluasi terpisah |

## 18. Next Checkpoint

Audit source code dan struktur QA Playground yang tersedia untuk mengisi status implementasi 57 komponen dengan bukti.

1. Verifikasi repository root, branch, dan `git status`.
2. Jangan mengubah source code pada tahap inventory.
3. Identifikasi source ZIP/folder Playground dan server source yang benar-benar tersedia.
4. Bedakan source inspection, browser observation, automated test, dan manual test.
5. Catat bukti aktual dan gap; jangan simpulkan komponen belum ada hanya karena belum terlihat pada satu halaman.
6. Lakukan overlap/gap analysis 16 extension tanpa menaikkannya otomatis menjadi baseline.
7. Minta review pengguna sebelum scope implementasi dikunci.

**Tidak ada source code yang diubah dalam checkpoint penyusunan dokumen ini.**
