# CHECKPOINT 13 — OFFICE REPOSITORY DEVELOPMENT READINESS & NEXT MVP PLANNING — 7 December 2026

| Field | Value |
|---|---|
| Task | Read-only audit of architecture, docs, implemented features, and remaining work to select one next development checkpoint |
| Repository | `C:\Users\rbz-01-pc\Projects\AI-QA-Assistant` |
| Branch / HEAD | `master` / `c2f1f6dda83cd6961f3faff557455ce89b5c7e42` (short `c2f1f6d`) |
| Python | 3.14.10 (`.venv-scanner\Scripts\python.exe`) |
| Protocol applied | `docs/OPENCODE_WORKING_PROTOCOL.md` v1.1, plus `docs/PROJECT_WORKING_RULES.md` v1.1 |
| Mode | Read-only. No app/test execution, no Git mutation, no dependency change, no DataRoot access |
| Overall status | **ACCEPTED WITH LIMITATIONS** |

---

## 1. Ringkasan Eksekutif

Repository kantor berada tepat pada baseline `c2f1f6d`, branch `master`, tanpa modifikasi tracked. Aplikasi sudah memiliki alur inti QA yang tersambung dari project → authorization → scanner/discovery → test case → approval → execution → evidence → findings → report → dokumen UAT/User Guide → DOCX.

Temuan utama audit:

1. **Alur inti sudah cukup matang untuk dilanjutkan**, tetapi belum seluruhnya terverifikasi ulang pada sesi ini. Bukti runtime terbaru berasal dari laporan 4 Desember 2026 dan berstatus **REPORTED**, bukan dijalankan ulang.
2. **Satu defect logika masih terbuka di execution engine**: `_inspect_images` menganggap gambar `complete && width==0` sebagai "rusak" tanpa mengetahui apakah ada respons HTTP. Request yang di-drop dapat menghasilkan langkah `failed` palsu. Ini bertentangan dengan prinsip bukti-sebelum-kesimpulan.
3. **Fitur manual browser session sudah ada di source dan menu 15, tetapi tidak memiliki satu pun test atau bukti runtime.** Roadmap 1 Desember masih menyebutnya "Not Implemented", sehingga dokumentasi tertinggal dari source.
4. **Isolasi data per klien (`client_id`) belum diimplementasikan** (0 referensi di `core/`, `modules/`, `agent.py`). Isolasi saat ini hanya per-project di dalam satu DataRoot.
5. **Beberapa modul AI hanya library dan tidak terhubung ke aplikasi** (`modules/ai_integration.py`, `ai_finding_explainer.py`, `ai_q_report_enhancer.py`, `ai_user_guide_generator.py`), dan tidak memiliki test. AI tetap opsional; alur deterministik adalah jalur utama.
6. **Dokumentasi portabilitas masih memuat path `C:\Users\ASUS`** di `docs/PROJECT_SETUP_GUIDE.md` (5 baris) dan `docs/TESTING.md` (1 baris), meskipun panduan menyatakan perangkat baru harus memakai path sendiri.
7. **Laporan Checkpoint 11F tidak ditemukan** di repository ini (sudah dicatat pada Checkpoint 12A).
8. Playground `127.0.0.1:8000` **tidak sedang listening** saat audit (`Test-NetConnection` = False). Ini bukan defect aplikasi, tetapi demo lokal memerlukan server dinyalakan lebih dulu.

Rekomendasi satu checkpoint berikutnya: **Execution Engine Response-Aware Image Classification + Local Playground Backlog Hardening** (Bagian 8).

---

## 2. Baseline dan Kondisi Repository

### 2.1 Verifikasi baseline

| Pemeriksaan | Hasil | Status |
|---|---|---|
| Path repository | ada (`Test-Path` = `True`) | VERIFIED |
| Git top-level | `C:/Users/rbz-01-pc/Projects/AI-QA-Assistant` | VERIFIED |
| Branch | `master` | VERIFIED |
| HEAD full | `c2f1f6dda83cd6961f3faff557455ce89b5c7e42` | VERIFIED |
| HEAD short | `c2f1f6d` | VERIFIED |
| Baseline diharapkan | `c2f1f6dda83cd6961f3faff557455ce89b5c7e42` | VERIFIED — cocok |
| Modified tracked files | **0** | VERIFIED |
| Staged files | **0** | VERIFIED |
| Untracked files | **112** | VERIFIED |
| `git status --short --branch` | `## master...origin/master` (tanpa ahead/behind) | VERIFIED |
| `.venv-scanner\Scripts\python.exe` | ada | VERIFIED |

Baseline sesuai; audit dilanjutkan.

### 2.2 Inventaris kode

| Area | Jumlah | Keterangan |
|---|---:|---|
| `core/*.py` tracked | **26** | modul domain/inti |
| `modules/*.py` tracked | **11** | scanner, discovery, UAT, auth, workflow, dokumentasi, AI opsional |
| `tests/test_*.py` tracked | **59** | 610 method `def test_` terdeteksi statis (bukan hasil eksekusi) |
| Tool | 2 | `run_tests_isolated.py`, `package_demo_bundle.py` |
| Fixture lokal | 5 | `local_test_site/` (playground, test server, 403, redirect) |
| `config/` | 1 | `project_template.json` |
| Dokumentasi | 158 file `.md` di `docs/` | termasuk 83 file di `docs/opencode/` |

Catatan: di dalam `core/` ada 5 file untracked duplikat/backup (`ai_provider.py.bak`, `ai_provider_backup.py`, `ai_scenario_generator_backup.py`, `findings_backup.py`, `test_run_manager_backup.py`). Tidak diimpor oleh source dan **tidak diubah/dihapus** sesuai aturan.

### 2.3 Environment

| Item | Nilai | Status |
|---|---|---|
| Python sistem / `py -0p` | 3.14.10 | VERIFIED (Checkpoint 12A) |
| `.venv-scanner` | Python 3.14.10; pip 26.2.2 | VERIFIED (Checkpoint 12A) |
| Playwright | 1.65.1 | VERIFIED (Checkpoint 12A) |
| python-docx | 1.2.0 | VERIFIED (Checkpoint 12A) |
| Playground `127.0.0.1:8000` | **tidak listening** saat audit | VERIFIED (bukan kegagalan aplikasi) |

---

## 3. Dokumentasi yang Dibaca

| Dokumen | Baris | Status baca | Catatan |
|---|---:|---|---|
| `docs/PROJECT_WORKING_RULES.md` | 128 | VERIFIED | Aturan kerja v1.1; wajib dibaca sebelum kerja teknis |
| `docs/PROJECT_SETUP_GUIDE.md` | 212 | VERIFIED | Setup, DataRoot wajib, Unified QA, report/evidence, batasan multi-klien |
| `docs/PORTABLE_SETUP_GUIDE.md` | 214 | VERIFIED | Setup portabel, backup/restore, installer, batasan |
| `docs/MASTER_PROJECT_ROADMAP_ACCEPTANCE_CRITERIA.md` | 553 | VERIFIED | Roadmap v2.0; fase A–H, U6, 57 kategori, browser session, security opsional |
| `docs/AI_QA_Assistant_CHECKPOINT_2026-12-01_ROADMAP_REBASELINE.md` | 337 | VERIFIED | Alasan rebaseline, status U1–U5, risiko |
| `docs/RELEASE_READINESS_CHECKLIST.md` | 92 | VERIFIED | Status rilis: **Not Ready for Release Candidate**; demo gate terpisah |
| `docs/TESTING.md` | 54 | VERIFIED | Runner terisolasi; satu contoh masih memakai path ASUS |
| `docs/opencode/BROWSER_SAFE_SCANNER_LOCAL_DEMO_VALIDATION_20261204.md` | 344 | VERIFIED | Bukti runtime terbaru (REPORTED): 26 B + 128 C + 156 security test, demo 13/13 |
| `docs/AI_QA_Assistant_CHECKPOINT_2026-12-04_DEMO_OUTPUT_QUALITY_FIX.md` | — | VERIFIED (header + ringkasan) | Status **PASS**; UAT memakai Test Run, evidence traceable, DOCX valid |
| `docs/AI_QA_Assistant_CHECKPOINT_2026-12-03_M3_2_S1_UAT_WEB_E2E.md` | — | VERIFIED (header) | Saat itu **BLOCKED**; kemudian diselesaikan pada 4 Desember |
| `README.md` | — | **NOT FOUND** | Tidak ada README di root repository |

Dokumen arsitektur khusus aplikasi saat ini **tidak ada**. Arsitektur pada laporan ini disusun dari source aktual (`agent.py`, `core/`, `modules/`), bukan dari dokumen desain. Dokumen desain yang ada berfokus pada CMS (`AI_QA_Assistant_U6_0_CMS_DESIGN.md`) dan blueprint Playground.

---

## 4. Arsitektur Aktual (berdasarkan source)

### 4.1 Lapisan aplikasi

```text
agent.py                     Menu CLI 1–15, orkestrasi alur, progress UI
  │
  ├── core/                  Domain services (26 modul tracked)
  │     ├── data_paths.py            DataRoot eksternal wajib, fail-closed
  │     ├── project_manager.py       Project ID/URL validation, folder proyek
  │     ├── path_safety.py           Containment + penolakan symlink/junction
  │     ├── authorization_manager.py Otorisasi per project (target, scope, expiry)
  │     ├── request_safety.py        Rate limit + ambang 403
  │     ├── playwright_request_guard.py  Same-origin, redirect block, sanitasi URL
  │     ├── access_classification.py Klasifikasi indikator WAF/challenge
  │     ├── test_case_model.py       TestCase/TestStep, review status, approval
  │     ├── test_scenario_generator.py  Rule-based scenario dari discovery
  │     ├── ai_provider.py           Provider AI (default disabled; Ollama loopback)
  │     ├── ai_scenario_generator.py AI/hybrid scenario (draft)
  │     ├── test_execution_engine.py Eksekusi read-only + screenshot/evidence
  │     ├── test_run_manager.py      Run, skip unapproved, lock, summary
  │     ├── findings.py              Model Finding, fingerprint, store, lock
  │     ├── finding_classifier.py    Klasifikasi hasil → Finding
  │     ├── evidence_manager.py      Registrasi + SHA-256 + verifikasi
  │     ├── report_manager.py        Report JSON baru, sanitasi
  │     ├── document_content_model.py / document_manager.py  Draft/approval
  │     ├── docx_renderer.py         DOCX hanya dari versi APPROVED
  │     ├── logger.py / security.py  Redaksi & sanitasi
  │     └── progress_tracking.py     Event progres tanpa persentase buatan
  │
  ├── modules/               Integrasi & scanner (11 modul tracked)
  │     ├── frontend_scanner.py      Homepage, image, link inspection
  │     ├── website_discovery.py     Crawl same-origin
  │     ├── generic_uat_inspection.py DOM/UAT observation
  │     ├── authentication_discovery.py  Observasi sinyal login (tanpa login)
  │     ├── qa_workflow.py           Unified QA + terminal status
  │     ├── documentation_generator.py  UAT/User Guide draft (dari Test Run)
  │     └── ai_*.py                  AI opsional (sebagian tidak terhubung)
  │
  ├── tests/                 59 modul (610 method test statis)
  ├── tools/                 Isolated runner, demo bundle packager
  └── local_test_site/       Playground + fixture 403/redirect/test server
```

### 4.2 Alur utama yang benar-benar tersambung

```text
project dibuat (core.project_manager)
  → authorization (core.authorization_manager; target + scope + expiry)
  → Unified QA (modules.qa_workflow)
      frontend → discovery → generic UAT → auth discovery
      evidence screenshot + SHA-256 (core.evidence_manager)
      report JSON baru (core.report_manager)
  → test case (core.test_scenario_generator / ai_scenario_generator)
  → review/approval manual (agent menu 14; core.test_case_model)
  → test run (core.test_run_manager → core.test_execution_engine)
  → findings (core.finding_classifier → core.findings)
  → report test run
  → document draft (modules.documentation_generator)
  → acknowledge/approve (core.document_manager)
  → DOCX (core.docx_renderer, hanya versi APPROVED)
```

### 4.3 Prinsip keamanan yang terlihat di source

- `core/data_paths.py` gagal tertutup bila `AI_QA_DATA_DIR` kosong, relatif, atau berada di dalam repository.
- `PlaywrightRequestGuard` menolak origin di luar base URL, menolak URL dengan query sensitif, dan meng-abort respons 3xx sehingga redirect tidak diikuti.
- `RequestSafetyController` membatasi request per menit (1–10) dan menghentikan scan setelah ambang 403.
- `test_execution_engine._READ_ONLY_ACTIONS` hanya mengizinkan `navigate`, `assert_visible`, `assert_text`, `screenshot`, `wait`, `inspect`; `click`, `fill`, `custom` selalu `skipped`.
- `PROMOTABLE_ACTIONS` di `test_case_model.py` mencerminkan daftar read-only yang sama (ada regression test yang menjaga kesetaraan).
- Dokumen hanya bisa menjadi `APPROVED` setelah acknowledgement reviewer; DOCX hanya dari versi `APPROVED` dan tidak menimpa file lama.

---

## 5. Matriks Status Fitur

Legenda status implementasi: **Implemented** (source ada dan tersambung), **Partial** (source ada, cakupan/penyambungan terbatas), **Library-only** (source ada, tidak dipakai aplikasi), **Absent**.
Status bukti: **VERIFIED** = diperiksa langsung sesi ini; **REPORTED** = tercatat di dokumen, tidak dijalankan ulang.

### 5.1 Project management dan pemisahan data klien

| Aspek | Isi |
|---|---|
| File utama | `core/project_manager.py`, `core/data_paths.py`, `core/path_safety.py` |
| Fungsi/class penting | `validate_project_id`, `validate_url`, `create_project`, `get_project`, `get_data_paths`; `get_data_root`; `resolve_project_path` |
| Status source | **Implemented** untuk project; **Absent** untuk `client_id` |
| Test terkait | `test_project_manager.py` (12 method), `test_project_data_isolation.py` (3), `test_path_safety.py` (5), `test_security.py` (18) |
| Bukti runtime | Demo 4 Des 2026: project `LOCALDEMO` dibuat di temporary DataRoot (REPORTED) |
| Gap | Tidak ada namespace `client_id`/`clients/{client_id}/projects/`. Isolasi hanya per-project dalam satu DataRoot. Dokumen sendiri menyatakan ini belum selesai. |

### 5.2 Frontend scanner dan browser automation

| Aspek | Isi |
|---|---|
| File utama | `modules/frontend_scanner.py`, `website_discovery.py`, `generic_uat_inspection.py`, `authentication_discovery.py`, `qa_workflow.py`; `core/playwright_request_guard.py`, `core/request_safety.py`, `core/access_classification.py` |
| Fungsi/class penting | `ScannerConfig`, `inspect_homepage`, `inspect_images`, `inspect_links`, `FrontendQAWorkflowResult`; `discover_website`; `inspect_generic_uat`; `inspect_authentication`; `run_unified_qa_workflow` |
| Status source | **Implemented** (read-only, same-origin) |
| Test terkait | `test_homepage_inspection` (7), `test_image_inspection` (3), `test_link_inspection` (9), `test_frontend_qa_workflow` (7), `test_website_discovery` (25), `test_generic_uat_inspection` (15), `test_authentication_discovery` (14), `test_qa_workflow` (9), `test_playwright_request_guard` (19), `test_playwright_integration` (3), `test_qa_playground_browser_e2e` (16) |
| Bukti runtime | 4 Des 2026 (REPORTED): homepage HTTP 200, 1 halaman discovery, 11 gambar (8 Passed/3 Inconclusive/0 Failed), 12 link Passed, auth `NO_LOGIN_DETECTED`, host audit hanya `127.0.0.1` |
| Gap | Klasifikasi gambar bisa *Inconclusive* akibat drop koneksi server lokal; redirect/WAF eksternal belum diuji (BLOCKED); tidak ada verifikasi ulang pada sesi ini |

### 5.3 Test case dan scenario generation

| Aspek | Isi |
|---|---|
| File utama | `core/test_case_model.py`, `core/test_scenario_generator.py`, `core/ai_scenario_generator.py`, `modules/ai_scenario_enhancer.py` |
| Fungsi/class penting | `TestCase`, `TestStep`, `TestCaseStore`, `create_test_case`, `approve_test_case`, `can_promote_to_executable`; `generate_test_scenarios`; `generate_ai_scenarios`, `generate_hybrid_scenarios` |
| Status source | **Implemented** untuk rule-based; **Implemented (opsional)** untuk AI/hybrid; AI default disabled |
| Test terkait | `test_test_case_model` (32), `test_test_scenario_generator` (25), `test_ai_scenario_generation` (26) |
| Bukti runtime | Demo 4 Des: 4 test case dibuat dari hasil scan (REPORTED). AI live 5 skenario hanya REPORTED dari checkpoint lama; tidak diverifikasi sesi ini |
| Gap | Cakupan 57 kategori behavioral belum lengkap; AI memerlukan Ollama lokal; modul `ai_scenario_enhancer` dipakai menu 13 tetapi tidak punya test langsung |

### 5.4 Test execution dan approval workflow

| Aspek | Isi |
|---|---|
| File utama | `core/test_execution_engine.py`, `core/test_run_manager.py`, `agent.py` (menu 12/14/15) |
| Fungsi/class penting | `execute_test_case`, `_execute_step`, `_inspect_images`, `open_manual_browser_session`; `create_test_run`, `execute_test_run`, `TestRun`, `FileLock`; `set_test_case_review`, `approve_test_case` |
| Status source | **Implemented** (read-only). Manual browser session **Implemented** tetapi **NOT VERIFIED** |
| Test terkait | `test_test_execution_engine` (27), `test_test_run_manager` (12), `test_demo_integration_checkpoint4` (12), `test_agent_menu_and_restriction.py` |
| Bukti runtime | 4 Des: case belum approved → `skipped`, browser tidak dipanggil; 3 approved → 2 passed / 1 failed (langkah gambar). Checkpoint output quality: 4 approved → 4/4 passed (REPORTED) |
| Gap | `_inspect_images` tidak response-aware (lihat 5.10 dan Bagian 6). `open_manual_browser_session` **tidak memiliki test** dan tidak punya bukti runtime |

### 5.5 Finding classification

| Aspek | Isi |
|---|---|
| File utama | `core/finding_classifier.py`, `core/findings.py` |
| Fungsi/class penting | `classify_image_result`, `classify_link_result`, `classify_uat_findings`, `classify_discovery_page`, `classify_authentication_result`, `classify_result(s)`; `Finding`, `FindingStore`, `compute_fingerprint` |
| Status source | **Implemented** (heuristik konservatif; banyak hasil `Needs Review`) |
| Test terkait | `test_finding_classifier` (22), `test_findings` (28), `test_report_finding_integration` (3) |
| Bukti runtime | 4 Des (REPORTED): finding `broken_image` severity `info` berjudul "Status gambar tidak dapat dipastikan" setelah perbaikan klasifikasi |
| Gap | Klasifikasi berbasis pola/heuristik; bukan bukti perilaku menyeluruh; tetap memerlukan review manusia |

### 5.6 Evidence capture dan integrity

| Aspek | Isi |
|---|---|
| File utama | `core/evidence_manager.py`, `core/evidence_viewer.py`, `core/path_safety.py` |
| Fungsi/class penting | `register_evidence` (SHA-256, tolak symlink, wajib di folder evidence proyek), `verify_evidence`, `list_evidence`, `EvidenceFileLock` |
| Status source | **Implemented** |
| Test terkait | `test_evidence_manager` (10), `test_evidence_integration` (4), `test_frontend_evidence_integrity` (6), `test_frontend_scanner_evidence_integration` (3), `test_evidence_viewer` (5), `test_evidence_viewer_open` (1), `test_evidence_checkpoint_s.py` |
| Bukti runtime | 4 Des (REPORTED): 4/4 evidence terverifikasi SHA-256; evidence test run 1 |
| Gap | Tidak ada; integritas adalah salah satu area paling matang |

### 5.7 QA report dan document generation

| Aspek | Isi |
|---|---|
| File utama | `core/report_manager.py`; `modules/documentation_generator.py`; `core/document_content_model.py`, `document_manager.py`, `docx_renderer.py`, `document_viewer.py` |
| Fungsi/class penting | `save_inspection_report`; `generate_document_draft`, `_latest_test_run`, `_make_uat_sections`, `_make_web_guide_sections`; `create_document`, `acknowledge_unverified`, `approve_document`; `render_approved_docx` |
| Status source | **Implemented**; UAT kini mengonsumsi hasil Test Run dan evidence terverifikasi. User Guide **Partial** (kerangka/konten terbatas) |
| Test terkait | `test_report_manager.py`, `test_report_finding_integration` (3), `test_document_content_model`, `test_document_manager` (test_document_manager.py 120 baris), `test_document_generator` (3), `test_documentation_generator` (5), `test_docx_renderer` (3), `test_demo_output_quality` (11), `test_demo_integration_checkpoint4` (12) |
| Bukti runtime | 4 Des (REPORTED): draft `NEEDS_REVIEW` → acknowledge → `APPROVED` → DOCX valid (997.267 byte, 20 entri OOXML). Checkpoint quality: DOCX 5 tabel/10 heading |
| Gap | User Guide Web belum kaya konten; User Guide/UAT CMS masih kerangka; traceability dokumen→eksekusi→evidence ada di UAT tetapi verifikasinya bergantung bukti REPORTED |

### 5.8 AI provider, AI integration, dan deterministic fallback

| Aspek | Isi |
|---|---|
| File utama | `core/ai_provider.py`, `core/ai_scenario_generator.py`; `modules/ai_scenario_enhancer.py`; `modules/ai_integration.py`, `ai_finding_explainer.py`, `ai_q_report_enhancer.py`, `ai_user_guide_generator.py` |
| Fungsi/class penting | `AIConfig` (default `enabled=False`), `OllamaProvider` (loopback-only), `OpenRouterProvider` (opt-in, `OPENROUTER_API_KEY`), `create_provider`; `generate_ai_scenarios`, `generate_hybrid_scenarios`; `rule_based_generate_fallback` |
| Status source | Core AI + scenario enhancer **Implemented**; modul AI lainnya **Library-only** (tidak diimpor `agent.py`) |
| Test terkait | `test_ai_scenario_generation` (26, mencakup provider/scenario core). **0 test** untuk `ai_integration`, `ai_finding_explainer`, `ai_q_report_enhancer`, `ai_scenario_enhancer`, `ai_user_guide_generator` |
| Bukti runtime | Hanya AI scenario (REPORTED, lama). Tidak ada bukti runtime untuk modul AI lain |
| Gap | Modul AI yang tidak terpakai/tidak teruji sebaiknya tidak diklaim sebagai fitur aplikasi. Jalur cloud OpenRouter bersifat opt-in dan membawa risiko egress data bila diaktifkan — harus disebut eksplisit, bukan default |

### 5.9 Security sanitization dan logging

| Aspek | Isi |
|---|---|
| File utama | `core/security.py`, `core/logger.py`, `core/request_safety.py`, `core/playwright_request_guard.py`, `core/access_classification.py` |
| Fungsi/class penting | `sanitize_text`, `sanitize_url`, `has_sensitive_url_query`, `is_sensitive_parameter_name`; `write_log`, `project_log_*`; `RequestSafetyController`, `PlaywrightRequestGuard` |
| Status source | **Implemented**; filter berbasis pola (bukan jaminan penuh) |
| Test terkait | `test_security` (18), `test_logger_security` (6), `test_request_safety` (9), `test_request_safety_delivery` (7), `test_sensitive_url_handling`, `test_playwright_request_guard` (19) |
| Bukti runtime | 4 Des (REPORTED): tidak ada pola secret di data demo; host audit loopback-only |
| Gap | Sanitasi pola tidak menangkap semua format rahasia (didokumentasikan); tidak ada audit secret menyeluruh pada sesi ini |

### 5.10 Portability dan konfigurasi runtime

| Aspek | Isi |
|---|---|
| File utama | `core/data_paths.py`, `run_ai_qa_assistant.ps1`, `Install_AI_QA_Assistant.ps1`, `requirements.txt`, `docs/PORTABLE_SETUP_GUIDE.md` |
| Fungsi/class penting | `get_data_root` (wajib absolut, di luar repo), launcher yang memilih `.venv-scanner` → `.venv` → Python sistem |
| Status source | **Implemented** |
| Test terkait | `test_project_data_isolation` (3), `test_isolated_runner` (1), `test_backup_restore` |
| Bukti runtime | Checkpoint 12A: Python 3.14.10, `.venv-scanner` siap, dependensi sesuai pin (VERIFIED). M4 backup/restore staging REPORTED |
| Gap | `PROJECT_SETUP_GUIDE.md` masih memakai path `C:\Users\ASUS` (5 baris) dan `TESTING.md` 1 baris; fresh-clone/second-laptop tetap NOT VERIFIED |

---

## 6. Gap, Risiko, dan Drift Dokumentasi

### 6.1 Defect terbuka — klasifikasi gambar di execution engine

- Lokasi: `core/test_execution_engine.py:466` (`_inspect_images`), perhitungan `broken` di baris 481, return `failed` di baris 491.
- Perilaku: gambar dengan `complete=True` dan `naturalWidth=0` dihitung "rusak" tanpa memeriksa apakah ada respons HTTP.
- Dampak: jika request gambar di-drop (mis. `ECONNREFUSED` karena backlog server Playground default 5), langkah eksekusi melaporkan `Gambar rusak terdeteksi` padahal tidak ada bukti kerusakan. Ini menghasilkan status test yang salah dan bertentangan dengan prinsip bukti-sebelum-kesimpulan.
- Konteks: `modules/frontend_scanner.py` sudah diperbaiki (kondisi tanpa respons → `Inconclusive`), tetapi execution engine belum.
- Mengapa belum diperbaiki: test `test_image_inspection_broken_image_failed` sengaja menguji gambar HTTP 200 yang benar-benar tidak dapat didekode dan harus tetap `failed`. Perbaikan benar memerlukan pelacakan respons per-gambar.
- Klasifikasi: **LIMITATION dengan dampak kredibilitas hasil** (bukan crash).

### 6.2 Fitur keamanan yang belum terverifikasi — manual browser session

- Lokasi: `core/test_execution_engine.py:610` (`open_manual_browser_session`), menu 15 di `agent.py:1655`.
- Source memvalidasi authorization (`frontend` + `read_only`), menolak profil di dalam repository, memakai `launch_persistent_context`, dan `service_workers="block"`.
- Tidak ada test yang menyebut `open_manual_browser_session`; tidak ada bukti runtime.
- Risiko: fitur yang menyentuh sesi/otentikasi dan profil browser belum dibuktikan perilakunya (termasuk tidak menulis profil ke repo dan tidak membocorkan cookie ke log).
- Klasifikasi: **NOT VERIFIED**, risiko keamanan sedang.

### 6.3 Isolasi multi-klien belum ada

- `client_id` = 0 kemunculan di `core/`, `modules/`, `agent.py`.
- Struktur DataRoot saat ini: `projects/<project_id>/` dan `logs/`; belum `clients/<client_id>/projects/`.
- Dampak: aman untuk satu klien per DataRoot, tetapi belum memenuhi prinsip "data setiap client terisolasi" untuk penggunaan multi-klien.
- Klasifikasi: **LIMITATION/BLOCKER untuk multi-klien**, bukan untuk demo single-tenant.

### 6.4 Drift dokumentasi vs source

| Hal | Dokumentasi | Source aktual |
|---|---|---|
| Manual browser session | Roadmap 1 Des: "Not Implemented" | Sudah ada menu 15 + `open_manual_browser_session` |
| Jumlah modul `modules/` | Roadmap: 6 | 11 tracked |
| UAT generator | Roadmap: "belum mengonsumsi Test Run" | `documentation_generator.py` sudah memakai `_latest_test_run` |
| Path setup | `PROJECT_SETUP_GUIDE.md`/`TESTING.md` memakai `C:\Users\ASUS` | Perangkat kantor memakai `C:\Users\rbz-01-pc` |

Klasifikasi: **dokumentasi tertinggal**, bukan kegagalan fitur. Perlu diselaraskan pada checkpoint dokumentasi berikutnya, tanpa mengubah checkpoint historis.

### 6.5 Lain-lain

- `docs/opencode/CHECKPOINT_11F_THREE_FOLDER_RECONCILIATION_20261207.md` **NOT FOUND** (dari Checkpoint 12A).
- 5 file `core/*.py` memakai UTF-8 BOM (`evidence_manager.py`, `playwright_request_guard.py`, `report_manager.py`, `request_safety.py`, `result_status.py`). Python menerimanya; ini catatan format, bukan defect.
- `.gitignore` memiliki baris yang tampak tidak rapi (`/batch_scripts/...zip/test-results/` dan `/test-results/` berulang). Tidak mengubah perilaku Git saat ini, tetapi perlu dirapikan saat ada checkpoint housekeeping.
- Playground tidak berjalan; demo lokal membutuhkan server dinyalakan lebih dulu.

---

## 7. Prioritas MVP

### 7.1 Fitur yang sudah cukup matang (berdasarkan source + test + bukti REPORTED)

1. Project & DataRoot eksternal (fail-closed, containment).
2. Frontend scanner + discovery + UAT + auth observation (read-only, loopback).
3. Evidence manager + SHA-256 + verifikasi.
4. Report JSON + sanitasi.
5. Rule-based scenario generation + test case model + approval.
6. Test execution read-only + run manager.
7. Finding model + classifier.
8. Document approval + DOCX renderer.

### 7.2 Fitur yang belum lengkap / belum terverifikasi

| Item | Status | Dampak |
|---|---|---|
| Response-aware image classification di execution engine | Belum | Hasil eksekusi bisa salah (`failed` palsu) |
| Manual browser session (source ada) | NOT VERIFIED | Risiko keamanan/regresi |
| Isolasi `client_id` | Belum | Blocker multi-klien |
| Website User Guide kaya konten | Partial | Kualitas output |
| UAT/User Guide CMS | Partial/kerangka | Menunggu CMS |
| AI finding/report/guide integration | Library-only, 0 test | Tidak boleh diklaim |
| Playground backlog / request drop | Belum | Demo lokal flaky |
| Fresh clone / second device | NOT VERIFIED | Portability |

### 7.3 Risiko teknis dan keamanan (ringkas)

| Risiko | Tingkat | Catatan |
|---|---|---|
| False `failed` pada langkah gambar | Sedang | Merusak kepercayaan hasil QA |
| Manual session tanpa test | Sedang | Menyentuh cookie/profil/otorisasi |
| Multi-klien tanpa namespace | Tinggi untuk multi-klien | Data bisa tercampur dalam satu DataRoot |
| Modul AI cloud (OpenRouter) opt-in | Rendah–sedang | Risiko egress data bila diaktifkan tanpa kebijakan |
| Dokumentasi path ASUS | Rendah | Membingungkan operator baru |
| Playground backlog 5 | Rendah | Flaky E2E lokal |

### 7.4 Dependensi antarfitur

- Perbaikan image classification **tidak** bergantung pada CMS/AI.
- Manual session verification membutuhkan authorization + guard (sudah ada).
- Client isolation menyentuh hampir semua modul path/report/evidence → harus dilakukan sebagai checkpoint tersendiri dengan backup dan migrasi.
- CMS U6 harus menunggu stabilitas core dan keputusan D8/D9/D11–D16.

---

## 8. Rekomendasi Checkpoint Berikutnya

### **Checkpoint 14A — Execution Engine Response-Aware Image Classification + Local Playground Backlog Hardening**

#### Tujuan

1. Membuat `_inspect_images` sadar-respons: gambar `complete && width==0` **tanpa respons HTTP** tidak lagi dilaporkan `failed`, melainkan `needs_review` (atau status inconclusive yang setara).
2. Tetap melaporkan `failed` untuk kondisi yang benar-benar terbukti: HTTP ≥ 400, atau HTTP 200 dengan konten yang tidak dapat didekode.
3. Menaikkan `request_queue_size` server Playground lokal agar burst aset tidak menghasilkan `ECONNREFUSED` pada pengujian end-to-end.

#### File/modul yang kemungkinan terlibat

| File | Perubahan yang diusulkan |
|---|---|
| `core/test_execution_engine.py` | Kumpulkan status respons per URL (mis. `page.on("response")` dan/atau `requestfailed`); teruskan ke `_inspect_images`; ubah klasifikasi dan pesan |
| `local_test_site/playground_server.py` | Subclass `ThreadingHTTPServer` dengan `request_queue_size = 64` (atau nilai wajar lain) |
| `tests/test_test_execution_engine.py` | Tambah kasus: aset tanpa respons → `needs_review`; HTTP 200 invalid → tetap `failed`; HTTP 404 → `failed` |
| `docs/opencode/...` | Checkpoint baru + catatan pembaruan `RELEASE_READINESS_CHECKLIST.md` bila perlu |

Tidak menyentuh `_READ_ONLY_ACTIONS`, `PlaywrightRequestGuard`, `RequestSafetyController`, otorisasi, atau dependensi.

#### Alasan prioritas

- Ini satu-satunya **defect logika yang diketahui** yang menghasilkan status QA salah pada alur inti.
- Melindungi prinsip inti produk: finding/status harus berasal dari bukti yang benar-benar teramati.
- Membuat demo lokal dan regression E2E lebih dapat diulang (mengurangi flaky).
- Ukuran perubahan kecil dan terisolasi; tidak memerlukan CMS/AI/fitur baru.

#### Risiko

| Risiko | Mitigasi |
|---|---|
| Execution engine menyentuh area keamanan read-only | Jangan ubah allowlist aksi; jalankan `test_test_execution_engine` + `test_test_run_manager` + `test_agent_menu_and_restriction` |
| Event respons dapat memperlambat/mengganggu test | Batasi pada halaman yang diinspeksi; gunakan koleksi ringan per eksekusi |
| Perubahan server Playground memerlukan restart | Minta izin pengguna sebelum menghentikan/menyalakan server; jangan mengubah proses yang sedang berjalan tanpa izin |
| Regresi pada test gambar 200-invalid | Pertahankan test tersebut; tambah kasus baru, jangan melemahkan kasus lama |

#### Rencana backup

- Backup ke `backups/before_execution_image_response_awareness_<yyyyMMdd_HHmmss>/`.
- Sertakan `core/test_execution_engine.py`, `local_test_site/playground_server.py`, `tests/test_test_execution_engine.py`.
- Buat `SHA256SUMS.txt`, verifikasi salinan identik dengan sumber.
- Jangan menimpa/menghapus backup lama.

#### Rencana pengujian

Satu modul per proses dengan `tools/run_tests_isolated.py`:

1. `tests.test_test_execution_engine`
2. `tests.test_image_inspection`
3. `tests.test_test_run_manager`
4. `tests.test_playwright_request_guard` (guard tidak berubah, harus tetap PASS)
5. `tests.test_qa_workflow`
6. `tests.test_frontend_qa_workflow`
7. `tests.test_security`, `tests.test_logger_security`, `tests.test_request_safety`
8. Demo end-to-end dengan temporary DataRoot baru di luar repository (setelah izin restart Playground).

#### Kriteria penerimaan

1. Gambar tanpa respons HTTP → langkah `needs_review`/inconclusive, bukan `failed`.
2. Gambar HTTP 200 yang benar-benar tidak dapat didekode → tetap `failed`.
3. Gambar HTTP ≥ 400 → tetap `failed`.
4. Tidak ada perubahan pada allowlist aksi read-only, guard, authorization, rate limit, atau ambang 403.
5. Tidak ada dependency baru; `requirements.txt` tidak berubah.
6. Seluruh modul uji di atas PASS (hasil aktual dicatat).
7. Demo lokal: tidak ada lagi `Gambar rusak terdeteksi` akibat drop; evidence tetap terverifikasi SHA-256.
8. Backup terverifikasi; DataRoot asli tidak disentuh; tidak ada commit/push tanpa instruksi.

#### Alternatif yang dipertimbangkan (tidak dipilih sekarang)

- **Manual browser session verification**: penting untuk keamanan, tetapi belum menjadi blocker alur demo; disarankan sebagai checkpoint berikutnya setelah perbaikan execution engine.
- **Client isolation (`client_id`)**: blocker multi-klien, tetapi perubahan arsitektural besar dan perlu desain/migrasi tersendiri.
- **CMS U6.1**: di luar prioritas MVP core saat ini.

---

## 9. Audit Keselamatan dan Batasan Sesi Ini

| Kontrol | Bukti | Status |
|---|---|---|
| DataRoot kantor/ASUS/DataRoot lain tidak diakses | tidak ada perintah yang menargetkan path tersebut | VERIFIED |
| Repository ASUS / folder archive tidak diakses | seluruh perintah di `C:\Users\rbz-01-pc\Projects\AI-QA-Assistant` | VERIFIED |
| 112 file untracked tidak diubah/dihapus | jumlah tetap; hanya laporan baru ditambahkan | VERIFIED |
| Commit/push/fetch/pull/merge/checkout/reset/stash/clean | tidak dijalankan | VERIFIED |
| Instalasi/pembaruan dependensi | tidak dijalankan | VERIFIED |
| Aplikasi / test suite dijalankan | tidak dijalankan | VERIFIED |
| Source/test/config diubah | tidak ada; hanya laporan ini | VERIFIED |
| Kredensial dibaca/ditampilkan | tidak ada | VERIFIED |
| Runtime/claim test | hanya REPORTED dari dokumen; tidak diklaim sebagai hasil sesi ini | VERIFIED |

Batasan:

- Semua angka test dan hasil runtime adalah **REPORTED** dari dokumen 4 Desember 2026, bukan hasil eksekusi ulang.
- Audit ini tidak membuktikan aplikasi berjalan pada sesi ini; Playground bahkan tidak listening.
- Analisis AI provider/library-only berdasarkan pencarian import statis, bukan uji runtime.
- Checkpoint 11F tetap NOT FOUND.

---

## 10. Status Akhir

**ACCEPTED WITH LIMITATIONS.**

| Komponen | Status |
|---|---|
| Baseline repository (`c2f1f6d`, `master`, 0 modified) | VERIFIED |
| Dokumentasi inti dibaca | VERIFIED |
| Arsitektur aktual dari source | VERIFIED |
| Keberadaan fitur & test (statis) | VERIFIED |
| Hasil test/runtime | REPORTED (tidak dijalankan ulang) |
| Execution engine response-aware image classification | Belum — defect terbuka |
| Manual browser session | NOT VERIFIED |
| Isolasi multi-klien (`client_id`) | Belum diimplementasikan |
| Checkpoint 11F | NOT FOUND |
| Rekomendasi next checkpoint | **Checkpoint 14A — Execution Engine Response-Aware Image Classification + Local Playground Backlog Hardening** |

Tidak ada implementasi yang dimulai. Menunggu persetujuan pengguna sebelum mengerjakan Checkpoint 14A.

**Lokasi laporan absolut:**
`C:\Users\rbz-01-pc\Projects\AI-QA-Assistant\docs\opencode\CHECKPOINT_13_DEVELOPMENT_READINESS_20261207.md`
