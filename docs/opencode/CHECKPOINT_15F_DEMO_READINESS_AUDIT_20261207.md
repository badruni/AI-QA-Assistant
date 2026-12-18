# CHECKPOINT 15F — Demo Readiness Audit

Tanggal: 2026-12-07
Repo: `C:\Users\rbz-01-pc\Projects\AI-QA-Assistant`
HEAD: `c2f1f6dda83cd6961f3faff557455ce89b5c7e42` (tidak ada commit/push)
Branch: `master`
Python verifikasi: `.venv-scanner\Scripts\python.exe` (3.14.10)
Playwright: 1.65.1
python-docx: 1.2.0
Target demo: `http://127.0.0.1:8000/` (loopback, Playground repository)
Status akhir audit: **SIAP DENGAN CATATAN**

---

## 1. Tujuan

Menentukan apakah AI QA Assistant siap untuk demo internal, dengan menilai delapan
tahap alur utama berdasarkan kode, test yang benar-benar dijalankan, dan bukti
runtime yang tersedia:

1. Membuat/memilih proyek.
2. Memasukkan URL website.
3. Website discovery.
4. Inspeksi halaman dan komponen.
5. Pembuatan test scenario.
6. Eksekusi pengujian.
7. Pengumpulan evidence.
8. Pembuatan temuan dan laporan QA.

Audit ini hanya membaca dan menjalankan verifikasi yang tidak mengubah produk.
Batasan yang dipegang:

- tidak mengubah kode, test, server, atau dokumen historis;
- tidak menambah dependensi;
- tidak memindai website eksternal;
- tidak menyentuh DataRoot pengguna;
- tidak menghentikan atau me-restart Playground port 8000;
- tidak commit atau push;
- tidak memulai perbaikan atau checkpoint berikutnya.

Klasifikasi status yang dipakai: **VERIFIED**, **REPORTED**, **UNKNOWN**,
**BLOCKED**, dan **ACCEPTED WITH LIMITATIONS**, sesuai
`docs/PROJECT_WORKING_RULES.md`.

---

## 2. Bukti yang Diperiksa

### 2.1 Dokumen

- `docs/PROJECT_WORKING_RULES.md`
- `docs/OPENCODE_WORKING_PROTOCOL.md`
- `docs/opencode/CHECKPOINT_15C_MENU13_AUDIT_FIX_20261207.md`
- `docs/opencode/CHECKPOINT_15D_MENU13_REGRESSION_TESTS_20261207.md`
- `docs/opencode/CHECKPOINT_15E_SCENARIO_ENHANCEMENT_TRUNCATION_FIX_20261207.md`
- `docs/opencode/CHECKPOINT_15_DEMO_READINESS_20261207.md`
- `docs/opencode/CHECKPOINT_15A_FINAL_DEMO_REHEARSAL_20261207.md`
- `docs/opencode/CHECKPOINT_15B_INTERACTIVE_MENU_DEMO_20261207.md`
- `docs/DEMO_GUIDE.md`
- `docs/DEMO_READINESS_CHECKLIST.md`
- `docs/DEMO_TROUBLESHOOTING.md`
- `docs/DEVELOPMENT_BACKLOG.md`

### 2.2 Kode yang diperiksa

- `agent.py` — menu utama, `project_manager_menu`, `manage_project_authorization`,
  `run_frontend_homepage_scanner`, `run_generic_uat_inspection`,
  `run_authentication_discovery`, `run_unified_qa_inspection`,
  `run_ai_scenario_menu`, `run_test_case_review_menu`, `run_test_run_menu`,
  `run_evidence_viewer`, `run_documentation_generator`.
- `core/project_manager.py`, `core/authorization_manager.py`,
  `core/test_scenario_generator.py`, `core/test_case_model.py`,
  `core/test_execution_engine.py`, `core/test_run_manager.py`,
  `core/evidence_manager.py`, `core/evidence_viewer.py`,
  `core/findings.py`, `core/finding_classifier.py`, `core/report_manager.py`,
  `core/documentation_generator.py`, `core/document_manager.py`,
  `core/docx_renderer.py`, `core/data_paths.py`.
- `modules/website_discovery.py`, `modules/frontend_scanner.py`,
  `modules/generic_uat_inspection.py`, `modules/authentication_discovery.py`,
  `modules/qa_workflow.py`, `modules/documentation_generator.py`,
  `modules/ai_scenario_enhancer.py`.

### 2.3 Test dan bukti regresi

- 61 modul test di `tests/`.
- Full isolated suite 15E:
  `%TEMP%\cp15e_full_tests_20261207_145401.log`
  (11.959 B, SHA-256 `4f4a2584f1f37d11659a1547e16b35eefba5d7bfbdb526578ae48057c3753922`).
  Hasil: 61 modul, 634 test, 633 PASS, 0 FAIL, 1 SKIP, 0 exit non-zero,
  0 `Traceback`, 0 `[ERROR]`.
- Modul kunci yang dijalankan ulang pada audit ini:
  `tests.test_agent_ai_scenario_menu` — 8 test, `OK`, exit 0 (1,409 s).

### 2.4 Bukti runtime 15A

- DataRoot: `C:\Users\rbz-01-pc\AppData\Local\Temp\cp15a_run_20261207_114624\`
- 30 file, 6.242.541 B.
- `work/results.json` (33.668 B, SHA-256
  `9dad7a93c060363542ddb5a18f4682ef348fe0297b332e53717d79bb6d64f51c`)
  berisi 18 entri PASS (17 tahap workflow + 1 penyimpanan laporan inspeksi).
- `unified_qa` report 12.487 B, SHA-256
  `dcea4cc3c4b2821298fe2fb0b602ad57285dbed0d550752b1c852a5810f0d9e9`.
- `evidence_index.json` 3.407 B, SHA-256
  `717111daca944e2fa368cac64d811708212d89c53f15399a5088f1657fc680b1`.
- DOCX 1.047.863 B, SHA-256
  `c863e2c88bc527431d80b316201ae8c73db1df815f6a53eb58d192444122af28`.

### 2.5 Kondisi Git dan lingkungan saat audit

| Item | Nilai | Status |
|---|---|---|
| Branch / HEAD | `master` / `c2f1f6dda83cd6961f3faff557455ce89b5c7e42` | VERIFIED |
| Tracked modified | 4 — `agent.py`, `core/test_execution_engine.py`, `local_test_site/playground_server.py`, `tests/test_test_execution_engine.py` | VERIFIED |
| Staged | 0 | VERIFIED |
| Deleted tracked | 36 (`docs/opencode/*`, salinan byte-identik di `docs/`) | VERIFIED |
| Untracked | 165 sebelum laporan ini; 166 setelah laporan ini dibuat | VERIFIED |
| `agent.py` | 73.374 B, SHA-256 `dff585038de6b47fa0aae345a53609cfb8c6fa60e594799fabed417e8d3eb990` | VERIFIED |
| `tests/test_agent_ai_scenario_menu.py` | 19.087 B, SHA-256 `c034c1b70904a1960d549f0500732fd262ba887771688ef0c134a8a4d4f23011` | VERIFIED |
| `modules/ai_scenario_enhancer.py` | 16.001 B, SHA-256 `ccbf8cce5533d5c7506c86c481311f40bbe2d502fd8fe504acd10db66044c362` | VERIFIED |
| Playground | PID 2984, `127.0.0.1:8000`, HTTP 200, 22.971 B | VERIFIED |
| Playground source | SHA-256 `b40adc402ebe96b0c7e8b8923170d77d1e1626381a3e4d14812fc6467529b8ee` | VERIFIED |
| `AI_QA_DATA_DIR` saat audit | `C:\Users\rbz-01-pc\AppData\Local\Temp\cp15b_operator_run_20261207_01` (folder temp, bukan DataRoot pengguna) | VERIFIED |

Catatan: `agent.py` dan test file saat audit sama persis dengan hash akhir 15E,
sehingga hasil full suite 15E berlaku untuk kode yang diaudit. Tidak ada perubahan
kode yang dilakukan pada 15F.

---

## 3. Hasil

### 3.1 Audit per tahap

| # | Tahap | Kode utama | Bukti test | Bukti runtime | Status |
|---:|---|---|---|---|---|
| 1 | Membuat/memilih proyek | `agent.create_client_project`, `agent.select_active_project`, `core.project_manager.create_project/list_projects/get_project` | `test_project_manager` 12 OK; `test_agent_menu_and_restriction` 23 OK; `test_isolated_runner` 1 OK | 15A tahap 01 PASS; `project_config.json` 433 B | **VERIFIED** |
| 2 | Memasukkan URL website | `core.project_manager.validate_url/create_project`; otorisasi target di `core.authorization_manager` | `test_project_manager` (valid/invalid/sensitive query) 12 OK; `test_authorization_manager` 15 OK; `test_sensitive_url_handling` 4 OK | 15A tahap 02 PASS; target `http://127.0.0.1:8000/`; target `:8001` dan scope `write` ditolak | **VERIFIED** |
| 3 | Website discovery | `modules.website_discovery.discover_website`; `modules.qa_workflow.run_unified_qa_workflow` | `test_website_discovery` 25 OK; `test_qa_workflow` 9 OK; `test_advanced_progress` 3 OK | 15A tahap 03 PASS; `discovery_pages=1`; report 12.487 B | **VERIFIED** |
| 4 | Inspeksi halaman dan komponen | `modules.frontend_scanner.run_frontend_qa_workflow`; `modules.generic_uat_inspection.inspect_generic_uat`; `modules.authentication_discovery.inspect_authentication` | `test_frontend_qa_workflow` 7 OK; `test_generic_uat_inspection` 15 OK; `test_image_inspection` 3 OK; `test_link_inspection` 9 OK; `test_homepage_inspection` 7 OK; `test_qa_playground_browser_e2e` 16 OK | 15A tahap 04–07 PASS; homepage HTTP 200; gambar 11/11; anchor scanner 12/12; anchor engine 45/45; generic UAT `Passed`; auth `Needs Review` | **VERIFIED** |
| 5 | Pembuatan test scenario | `agent.run_ai_scenario_menu`; `core.test_scenario_generator.generate_test_scenarios`; `core.ai_scenario_generator`; `modules.ai_scenario_enhancer`; `core.test_case_model` | `test_test_scenario_generator` 25 OK; `test_ai_scenario_generation` 26 OK; `test_agent_ai_scenario_menu` 8 OK; `test_test_case_model` 32 OK | 15A tahap 09 PASS; 4 case rule-based, 0 error; 15E memperbaiki truncation enhancement | **VERIFIED** (rule-based); AI/Ollama **UNKNOWN** |
| 6 | Eksekusi pengujian | `agent.run_test_run_menu`; `core.test_run_manager.create_test_run/execute_test_run`; `core.test_execution_engine.execute_test_case` | `test_test_execution_engine` 35 OK; `test_test_run_manager` 12 OK; `test_test_case_model` 32 OK | 15A tahap 10–14 PASS; negative control skip 1; run 1 `3/3 passed`; run 2 `4/4 passed` | **VERIFIED** |
| 7 | Pengumpulan evidence | `core.evidence_manager.register_evidence/list_evidence/verify_evidence`; `agent.run_evidence_viewer` | `test_evidence_manager` 10 OK; `test_evidence_integration` 4 OK; `test_evidence_viewer` 5 OK; `test_evidence_viewer_open` 3 OK; `test_frontend_evidence_integrity` 6 OK | 15A tahap 15 PASS; 5 evidence, 5/5 SHA-256 cocok; UI verifikasi 2 ID `VALID` | **VERIFIED** |
| 8 | Pembuatan temuan dan laporan QA | `core.findings`; `core.finding_classifier`; `modules.qa_workflow`; `core.report_manager.save_inspection_report`; `modules.documentation_generator.generate_document_draft`; `core.document_manager`; `core.docx_renderer` | `test_findings` 28 OK; `test_finding_classifier` 22 OK; `test_report_manager` 13 OK; `test_report_finding_integration` 3 OK; `test_documentation_generator` 5 OK; `test_document_manager` 11 OK; `test_docx_renderer` 3 OK; `test_demo_output_quality` 11 OK; `test_demo_integration_checkpoint4` 12 OK | 15A tahap 08 PASS (0 finding karena target bersih); tahap 16 PASS (draft `NEEDS_REVIEW` → `APPROVED`); tahap 17 PASS (DOCX 1.047.863 B, 40 paragraf, 6 tabel) | **VERIFIED** (pipeline); finding creation belum ditampilkan live karena tidak ada defect |

### 3.2 Rincian bukti per tahap

#### Tahap 1 — Proyek

- `create_project` memvalidasi Project ID, URL, dan konfigurasi; test mencakup
  create, duplicate, invalid config, dan partial cleanup.
- 15A membuat `DEMO-15A-1207` dengan `project_config.json` 433 B dan berhasil
  memilih proyek aktif.
- Menu 3 memetakan submenu buat/daftar/pilih/detail; test
  `test_agent_menu_and_restriction` memverifikasi label menu dan dispatch menu 11.

#### Tahap 2 — URL

- `validate_url` menolak URL tidak valid dan query sensitif; query operasional yang
  aman dipertahankan.
- 15A membuktikan otorisasi terikat pada target proyek: target `:8001` ditolak
  (`target_not_authorized`), scope `write` ditolak (`scope_not_authorized`), dan
  scope `frontend` + `read_only` diterima.
- Ini penting untuk demo: URL tidak hanya disimpan, tetapi juga menjadi dasar
  otorisasi read-only.

#### Tahap 3 — Discovery

- `test_website_discovery` mencakup homepage, produk, artikel, form, listing,
  normalisasi URL, batas `max_pages`, 403/429/500, Cloudflare challenge, dan
  cleanup.
- `test_qa_workflow.test_local_end_to_end_report_contains_all_results_and_verified_evidence`
  menjalankan workflow nyata terhadap server loopback sementara dan memverifikasi
  5 stage, 3 evidence, status `verified`, serta report `unified_qa`.
- 15A menemukan 1 halaman (`http://127.0.0.1:8000/`) dan menyimpan report
  12.487 B.

#### Tahap 4 — Inspeksi halaman/komponen

- Scanner frontend memeriksa homepage, gambar, dan tautan; generic UAT memeriksa
  DOM; authentication discovery memeriksa indikasi login.
- 15A: homepage HTTP 200, gambar 11/11, anchor scanner 12/12, anchor engine 45/45,
  generic UAT `Passed`, authentication discovery `Needs Review` dengan pesan
  eksplisit bahwa hasil itu bukan bukti tidak ada autentikasi.
- `Needs Review` pada authentication discovery adalah keterbatasan cakupan, bukan
  kegagalan demo.

#### Tahap 5 — Skenario

- Rule-based generator menghasilkan 4 case dari 1 halaman: page load, image
  inspection, link inspection, UI structure.
- 15C memperbaiki dua defect Menu 13: akses `.get()` pada `SimpleNamespace` dan
  blok enhancement yang memakai nama tidak terimpor.
- 15D menambahkan 7 test yang memanggil `agent.run_ai_scenario_menu()` asli.
- 15E memperbaiki truncation: enhancer parsial tidak lagi menghapus skenario yang
  tidak dikembalikan; regression test baru gagal sebelum fix (`1 != 3`) dan lulus
  sesudah fix.
- 15A: 4 case dibuat, 0 error, semua `needs_review`.
- Jalur AI/Ollama nyata tetap **UNKNOWN**; test memakai provider/enhancer mock.

#### Tahap 6 — Eksekusi

- Engine mengeksekusi langkah `navigate`, `inspect`, dan `screenshot`; hanya case
  `approved` + `executable` yang dijalankan.
- 15A negative control membuktikan gate approval: case `needs_review` → `skipped`,
  0 dieksekusi.
- Run 1: 3 case approved → `passed=3, failed=0`.
- Run 2: 4 case approved → `passed=4, failed=0`.
- Langkah gambar: `images=11 ok=11 broken=0 unverified=0 pending=0 without_src=1`.
- Langkah tautan: `anchors=45 ok=45 missing=0`.

#### Tahap 7 — Evidence

- Evidence didaftarkan dengan path relatif, ukuran, dan SHA-256; verifikasi
  mendeteksi file yang berubah/hilang.
- 15A: 5 evidence (3 inspeksi + 2 eksekusi), 5/5 hash cocok dengan rekalkulasi
  independen; API `verify_evidence` 5/5 true; UI Evidence Viewer memverifikasi
  2 ID sebagai `VALID (SHA-256 cocok)`.
- Kelima screenshot identik byte karena menangkap halaman statis yang sama; ini
  konsisten, bukan duplikasi palsu.

#### Tahap 8 — Temuan dan laporan

- `qa_workflow` mengklasifikasikan hasil discovery/UAT menjadi finding melalui
  `finding_classifier`; `frontend_scanner` juga membuat finding untuk gambar/tautan.
- `report_manager` menyimpan report JSON; `documentation_generator` membuat draft
  UAT; `document_manager` menangani acknowledge/approve; `docx_renderer` membuat
  DOCX.
- 15A: 0 finding karena Playground tidak memiliki defect yang direkayasa; report
  `unified_qa` tetap tersimpan; draft UAT `NEEDS_REVIEW` dengan 3 bagian
  unverified, lalu `APPROVED` setelah acknowledge; DOCX 1.047.863 B, 40 paragraf,
  6 tabel.
- Pembuatan finding sudah diuji unit/integration (28 + 22 + 3 test), tetapi tidak
  ditampilkan live pada 15A karena tidak ada defect. Ini bukan blocker demo, tetapi
  harus disampaikan sebagai keterbatasan skenario.

### 3.3 Regresi penuh

Ringkasan full isolated suite 15E (kode saat audit identik):

| Aspek | Nilai |
|---|---:|
| Modul | 61 |
| Total test | 634 |
| PASS | 633 |
| FAIL | 0 |
| SKIP | 1 |
| Modul exit non-zero | 0 |
| `Traceback` / `[ERROR]` | 0 |

Modul kunci:

| Modul | Tests | Status | Exit |
|---|---:|---|---:|
| `tests.test_project_manager` | 12 | OK | 0 |
| `tests.test_authorization_manager` | 15 | OK | 0 |
| `tests.test_website_discovery` | 25 | OK | 0 |
| `tests.test_frontend_qa_workflow` | 7 | OK | 0 |
| `tests.test_generic_uat_inspection` | 15 | OK | 0 |
| `tests.test_qa_workflow` | 9 | OK | 0 |
| `tests.test_test_scenario_generator` | 25 | OK | 0 |
| `tests.test_ai_scenario_generation` | 26 | OK | 0 |
| `tests.test_agent_ai_scenario_menu` | 8 | OK | 0 |
| `tests.test_test_case_model` | 32 | OK | 0 |
| `tests.test_test_execution_engine` | 35 | OK | 0 |
| `tests.test_test_run_manager` | 12 | OK | 0 |
| `tests.test_evidence_manager` | 10 | OK | 0 |
| `tests.test_evidence_integration` | 4 | OK | 0 |
| `tests.test_evidence_viewer` | 5 | OK | 0 |
| `tests.test_findings` | 28 | OK | 0 |
| `tests.test_finding_classifier` | 22 | OK | 0 |
| `tests.test_report_manager` | 13 | OK | 0 |
| `tests.test_report_finding_integration` | 3 | OK | 0 |
| `tests.test_documentation_generator` | 5 | OK | 0 |
| `tests.test_document_manager` | 11 | OK | 0 |
| `tests.test_docx_renderer` | 3 | OK | 0 |
| `tests.test_scenario_generator_ui_type` | 2 | OK (skip 1) | 0 |

Alasan skip:

- `tests.test_scenario_generator_ui_type` — path hardcoded
  `C:/Users/ASUS/AI_QA_Assistant_Data/...` pada test lama (BL-07). Skip ini sudah
  ada sebelum 15F, bukan akibat audit, dan bukan jalur demo.

Tabel lengkap 61 modul tersedia di
`docs/opencode/CHECKPOINT_15E_SCENARIO_ENHANCEMENT_TRUNCATION_FIX_20261207.md` §3.7.

### 3.4 Integritas lingkungan

| Pemeriksaan | Hasil | Status |
|---|---|---|
| Playground | PID 2984, HTTP 200, 22.971 B; tidak di-restart | VERIFIED |
| Source Playground | hash `b40adc40…29b8ee`; `request_queue_size = 64` | VERIFIED |
| DataRoot pengguna | tidak dibaca/ditulis; audit hanya memakai temp dan test runner | VERIFIED |
| Website eksternal | tidak dipindai; hanya `127.0.0.1:8000` | VERIFIED |
| Kode produk | tidak diubah; hash `agent.py` sama dengan akhir 15E | VERIFIED |
| Git | tidak ada commit/push; working tree tidak dibersihkan | VERIFIED |
| Artefak 15A | 30 file, 6.242.541 B; DOCX dan evidence hash tidak berubah | VERIFIED |

---

## 4. Temuan

### 4.1 Blocker demo

**Tidak ada blocker fungsional yang terbukti.**

Alasannya:

- Delapan tahap alur utama memiliki kode, test yang dijalankan, dan bukti runtime
  15A.
- Full suite 61 modul/634 test: 0 FAIL, 0 exit non-zero, 0 `Traceback`/`[ERROR]`.
- Playground sehat (HTTP 200) dan tidak di-restart.
- Menu 13 yang sebelumnya defect sudah diperbaiki dan memiliki regression test
  yang benar-benar menangkap kegagalan.
- Tidak ada test yang gagal pada jalur demo.

Satu hal yang **belum** terbukti bukanlah defect, melainkan celah verifikasi:
seluruh alur belum dijalankan end-to-end melalui menu interaktif dalam satu sesi
(15B **BLOCKED** karena harness tidak menyediakan terminal interaktif). Ini
diselesaikan dengan dry run operator sebelum demo, bukan dengan perbaikan kode.

### 4.2 Masalah non-blocker yang bisa ditunda

| # | Masalah | Bukti | Dampak demo | Status |
|---:|---|---|---|---|
| 1 | Request inspection tidak punya menu terpisah (GAP-1) | `agent.py` hanya menampilkan `stopped_reason`; kontrol rate limit/403 internal | Operator tidak dapat mendemokan request inspection sebagai langkah terpisah; jelaskan sebagai bagian scanner | ACCEPTED WITH LIMITATIONS |
| 2 | Finding review tidak punya menu (GAP-2) | `agent.py` hanya mencetak `result.findings` read-only di menu 5; `core.findings` tidak diimpor | Finding dibuat otomatis oleh workflow, tetapi tidak ada layar review/create; 15A 0 finding | ACCEPTED WITH LIMITATIONS |
| 3 | Tidak ada validasi DOCX di dalam aplikasi (GAP-3) | Menu 7 hanya draft/acknowledge/approve/export + A4 preview | Validasi DOCX dilakukan di luar aplikasi (`python-docx`/Word); jangan diklaim sebagai fitur menu | ACCEPTED WITH LIMITATIONS |
| 4 | Jalur AI/Ollama nyata belum diuji | 15C/15D/15E memakai provider/enhancer mock; tidak ada Ollama | Demo standar memakai mode 1 rule-based; jangan menjanjikan kualitas AI | UNKNOWN |
| 5 | Alur menu interaktif penuh belum direhearsal | 15B `BLOCKED`; hanya start-up dan peta menu yang diverifikasi | Risiko operator; mitigasi: dry run wajib sebelum demo | NOT VERIFIED THROUGH INTERACTIVE MENU |
| 6 | Drift dokumentasi baseline demo | `DEMO_GUIDE.md`/`DEMO_READINESS_CHECKLIST.md` menyebut `c2f1f6d + 14A/14B/BL-17`, belum menyebut 15C/15E | Operator perlu tahu kode yang dipakai sudah termasuk 15C/15E | REPORTED |
| 7 | `PORTABLE_SETUP_GUIDE.md` menyebut fallback DataRoot, sedangkan kode mewajibkan `AI_QA_DATA_DIR` (BL-08) | `core/data_paths.py` melempar `RuntimeError` bila variabel tidak diset | Dokumentasi menyesatkan; demo guide sudah benar | REPORTED |
| 8 | Path `ASUS` hardcoded pada test lama (BL-07) | `tests/test_scenario_generator_ui_type.py` L70 | 1 test skip; bukan jalur demo | REPORTED |
| 9 | DOCX bagian `4. Catatan Pengujian` masih placeholder | 15A DOCX tabel 3; identik dengan 14C | Kualitas dokumen, bukan kegagalan demo | ACCEPTED WITH LIMITATIONS |
| 10 | Console cp1252 menampilkan `—` sebagai `�` | Output menu dan judul `MyDreamZone � Cars` | Kosmetik | ACCEPTED WITH LIMITATIONS |
| 11 | Working tree berisi 36 dokumen tracked terhapus dan 165 untracked (166 setelah laporan ini) | `git status`; kondisi pra-15F | Bukan kegagalan demo; jangan dibersihkan saat demo | REPORTED |
| 12 | Fresh-clone/perangkat kedua belum diverifikasi (BL-09) | Backlog | Portabilitas belum terbukti | BLOCKED |
| 13 | Skenario dunia nyata (login, gambar rusak asli, redirect eksternal) belum diverifikasi (BL-13) | Backlog; fixture lokal | Demo hanya membuktikan loopback | BLOCKED |
| 14 | CMS, Security Assessment, n8n tidak termasuk | Demo guide §1 | Jangan diklaim | ACCEPTED WITH LIMITATIONS |
| 15 | Kelima screenshot 15A identik byte | Halaman statis yang sama | Bukan duplikasi palsu; jelaskan bila ditanya | ACCEPTED WITH LIMITATIONS |

### 4.3 Risiko yang perlu disampaikan saat demo

1. Demo hanya membuktikan perilaku pada Playground lokal, bukan situs nyata.
2. Authentication discovery `Needs Review` bukan bukti website tidak memiliki
   autentikasi.
3. Tautan Playground seluruhnya anchor dalam halaman; tidak ada tautan eksternal
   atau antar-halaman yang diuji.
4. DOCX divalidasi dengan OOXML/`python-docx`, bukan Microsoft Word.
5. Menu 15 (sesi browser manual) dan A4 Print Preview memerlukan sesi desktop
   interaktif; tidak diuji pada 15A/15B.
6. AI/Ollama tidak termasuk demo standar; kualitas narasi AI **UNKNOWN**.

---

## 5. Status

### 5.1 Kesimpulan

**SIAP DENGAN CATATAN.**

Demo internal dapat dijalankan untuk alur inti lokal (proyek → otorisasi →
unified QA → skenario rule-based → review → eksekusi → evidence → QA report DOCX)
berdasarkan bukti 15A dan regresi 15E. Demo belum boleh diklaim "terbukti penuh
melalui menu" sampai operator menyelesaikan dry run interaktif; ini adalah catatan
wajib, bukan blocker fungsional yang terbukti.

### 5.2 Ringkasan status

| Aspek | Status |
|---|---|
| Alur inti end-to-end (modul aplikasi) | **VERIFIED** — 15A, 18 entri PASS (17 tahap + report) |
| Regresi saat audit | **VERIFIED** — 61 modul, 634 test, 633 PASS, 0 FAIL, 1 SKIP |
| Menu 13 (rule-based/hybrid, enhancement) | **VERIFIED** — 15C/15D/15E, 8 test OK |
| Eksekusi dan approval gate | **VERIFIED** — negative control + run 3/3 + run 4/4 |
| Evidence dan SHA-256 | **VERIFIED** — 5/5 cocok, API dan UI |
| QA report dan DOCX | **VERIFIED** — draft → approve → DOCX 1.047.863 B |
| Playground | **VERIFIED** — HTTP 200, PID 2984, tidak di-restart |
| Alur menu interaktif penuh | **NOT VERIFIED THROUGH INTERACTIVE MENU** — 15B BLOCKED |
| AI/Ollama nyata | **UNKNOWN** — tidak diuji |
| Blocker demo | **Tidak ada** |
| Commit/push | **Tidak dilakukan** |

---

## 6. Dampak MVP

### 6.1 Skenario demo paling realistis

Gunakan alur standar `docs/DEMO_GUIDE.md` pada Playground lokal, dengan DataRoot
baru dan mode rule-based. Jangan memakai AI/Ollama, CMS, situs eksternal, login,
form submit, atau bypass keamanan.

Urutan yang disarankan (12–20 menit):

1. Siapkan DataRoot baru di `%TEMP%`, set `AI_QA_DATA_DIR`, pastikan Playground
   HTTP 200.
2. Menu 3 → 1: buat proyek `DEMO-20261207`, URL `http://127.0.0.1:8000/`,
   CMS kosong; menu 3 → 3: pilih proyek aktif.
3. Menu 11 → 2: otorisasi read-only, tanggal kedaluwarsa di masa depan, admin `n`;
   menu 11 → 1: tunjukkan `Status: active`, scope `frontend, read_only`.
4. Menu 10: Unified QA. Tunjukkan 5 tahap; authentication discovery
   `Needs Review` dijelaskan sebagai keterbatasan.
5. Menu 13 → 1: rule-based, 4 test case, 0 error.
6. Menu 14: approve case 1–3, tahan case 4.
7. Menu 12: run pertama, 3/3 passed; tunjukkan gate approval.
8. Menu 14: approve case 4.
9. Menu 12: run kedua, 4/4 passed.
10. Menu 8 → 1/4: daftar evidence dan verifikasi SHA-256; tunjukkan
    `VALID (SHA-256 cocok)`.
11. Menu 7 → 1: draft UAT Website; menu 7 → 5: acknowledge 3 bagian, approve,
    export DOCX; tunjukkan file DOCX.
12. Tutup dengan traceability: halaman → skenario → eksekusi → evidence → DOCX.

Angka acuan dari 15A: 4 case, 5 evidence, DOCX ±1 MB (1.047.863 B), 40 paragraf,
6 tabel, run 1 `3/3`, run 2 `4/4`, 0 finding karena target bersih.

### 6.2 Urutan pekerjaan minimum untuk mencapai demo

Tidak ada pekerjaan kode yang diperlukan untuk demo standar. Urutan minimum:

1. **Preflight lingkungan** — Python 3.14.10, Playwright 1.65.1, python-docx 1.2.0,
   Playground `127.0.0.1:8000` HTTP 200/PID 2984, DataRoot baru di `%TEMP%`.
2. **Dry run menu interaktif wajib** — jalankan alur §6.1 di terminal operator
   nyata dengan DataRoot baru; catat output aktual. Ini menutup celah 15B dan
   memastikan menu 3/7/8/10/11/12/13/14 bekerja end-to-end.
3. **Perbarui dokumentasi demo** (disarankan, bukan blocker) — sebutkan baseline
   sudah termasuk 15C/15E dan status dry run menu; selaraskan BL-08.
4. **Go/No-Go** — isi sign-off operator pada `DEMO_READINESS_CHECKLIST.md`
   berdasarkan hasil dry run, bukan menyalin angka 15A.
5. **Tunda** — BL-07/BL-08/BL-09/BL-13, GAP-1..GAP-3, smoke test Ollama, dan
   housekeeping Git sampai setelah demo.

Jika langkah 2 tidak dapat dilakukan, demo masih dapat dijalankan dengan catatan
bahwa klaim "melalui menu" tidak boleh dibuat; gunakan bukti 15A sebagai dasar
fungsional dan sampaikan keterbatasannya.

Catatan operasional penting: jalankan demo dari **working tree saat ini**
(`agent.py` SHA-256 `dff585038de6b47fa0aae345a53609cfb8c6fa60e594799fabed417e8d3eb990`),
bukan dari checkout bersih `c2f1f6d`, karena perbaikan 15C/15E belum di-commit.
Jika memakai checkout bersih, defect Menu 13 dan truncation enhancement akan
muncul kembali.

---

## 7. Keputusan

1. **Terima hasil audit:** status demo **SIAP DENGAN CATATAN**; tidak ada blocker
   fungsional yang terbukti.
2. **Tidak ada perubahan kode/test/server** pada 15F; tidak ada dependensi baru;
   tidak ada pemindaian eksternal; DataRoot pengguna tidak disentuh; Playground
   tidak dihentikan/di-restart.
3. **Tidak ada commit/push.** Working tree dengan 4 tracked modified, 36 deleted,
   dan 165 untracked (166 setelah laporan ini) dibiarkan apa adanya.
4. **Demo standar** memakai Playground lokal dan mode rule-based; AI/Ollama, CMS,
   situs eksternal, login, dan form submit tidak diklaim.
5. **Syarat sebelum presentasi:** dry run menu interaktif penuh oleh operator
   dengan DataRoot baru; tanpa itu, klaim "terbukti penuh melalui menu" tidak
   boleh dibuat.
6. **Tunda:** GAP-1..GAP-3, BL-07/BL-08/BL-09/BL-13, smoke test Ollama, dan
   housekeeping Git.
7. Pekerjaan dihentikan di sini. Tidak memulai perbaikan atau checkpoint
   berikutnya.
