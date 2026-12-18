# AI QA Assistant - Checkpoint Desain Integrasi AI Workflow (V1-C1.1 dan V1-C2.6)

**Dokumen:** `docs/AI_QA_ASSISTANT_CHECKPOINT_AI_WORKFLOW_INTEGRATION_DESIGN_20261215.md`
**Repository:** `C:\Users\rbz-01-pc\Projects\AI-QA-Assistant`
**DataRoot:** Tidak diubah. Shell sesi ini memakai direktori uji sementara (bukan DataRoot produksi). Launcher default `%USERPROFILE%\AI_QA_Assistant_Data`.
**Tanggal:** 15 Desember 2026, Selasa (Asia/Jakarta, UTC+7)
**Jenis pekerjaan:** DESIGN ONLY - tidak ada perubahan source code, test, konfigurasi, dependency, launcher, atau environment.
**Status:** DESAIN SELESAI (lengkap, terverifikasi isinya); implementasi TIDAK dilakukan.
**Protokol:** OpenCode Working Protocol v1.1
**Terkait:** `docs/AI_QA_ASSISTANT_EXECUTION_ROADMAP.md` (B0-B8), `docs/DEVELOPMENT_BACKLOG.md` (BL-01-BL-17), `docs/V1_RELEASE_ACCEPTANCE_CRITERIA.md`, `docs/AI_QA_ASSISTANT_PROJECT_CONTROL_BASELINE.md`, `docs/AI_QA_ASSISTANT_CHECKPOINT_B7_AI_INTEGRATION_AND_PORTABILITY_20261214.md`, `docs/AI_QA_ASSISTANT_CHECKPOINT_B8_FULL_REGRESSION_RELEASE_READINESS_20261214.md`

---

## 0. Cara Membaca Dokumen Ini

Setiap klaim diberi label sesuai protokol:

| Label | Arti | Contoh pemakaian di dokumen ini |
|---|---|---|
| **VERIFIED** | Diamati langsung pada source/test/artifact oleh agen pada sesi ini | Signature fungsi dibaca, hash file dihitung, defect direproduksi |
| **REPORTED** | Diklaim dokumen/checkpoint lain atau eksekusi sebelumnya, tidak diulang pada sesi ini | Hasil full regression B8 (1006 test), hasil 96 test AI |
| **NOT VERIFIED** | Belum ada bukti pada level yang disyaratkan | V1-C1.1, V1-C2.6 runtime |
| **BLOCKED** | Tidak dapat diverifikasi karena prasyarat eksternal tidak tersedia | Tidak ada Ollama/model, tidak ada izin situs klien |
| **UNKNOWN** | Tidak diperiksa sama sekali | Perilaku provider AI di lingkungan operator lain |
| **PROPOSED DESIGN** | Usulan desain, belum diimplementasikan dan belum diuji | Semua arsitektur target, kontrak data baru, rencana uji |

Aturan penting:

1. Label **PROPOSED DESIGN** tidak boleh dibaca sebagai fitur yang sudah ada.
2. **REPORTED** tidak boleh dinaikkan menjadi **VERIFIED** tanpa eksekusi ulang.
3. Dokumen ini **tidak** menaikkan persentase progres B0-B8 dan **tidak** mengubah status V1 manapun.

---

## 1. Executive Summary (Ringkasan Eksekutif)

### 1.1 Tujuan checkpoint

Menyatukan desain dua kriteria V1 yang masih terbuka ke dalam roadmap resmi B0-B8 dan backlog BL-01-BL-17:

- **V1-C1.1** - AI analysis dapat dijalankan tanpa menghasilkan hasil buatan (hallucination).
- **V1-C2.6** - Website User Guide dapat dihasilkan melalui AI.

Keduanya saat ini berstatus **NOT VERIFIED** di `docs/V1_RELEASE_ACCEPTANCE_CRITERIA.md:53` dan `:68`.

### 1.2 Temuan inti

| # | Temuan | Label |
|---|---|---|
| 1 | Modul AI sudah lengkap secara library (provider, explainer, user guide, report enhancer, integration manager) dan lulus 96 test mock | REPORTED (test) / VERIFIED (source ada) |
| 2 | `AIIntegrationManager` tidak dipanggil oleh `agent.py`; hanya dipakai 7 file test. Satu-satunya jalur AI di aplikasi adalah menu 13 (AI Scenario Generator) yang memakai `OllamaProvider` langsung, bukan manager | VERIFIED |
| 3 | Menu 7 (Documentation Generator) **rusak karena mismatch signature**: `agent.py:1504` dan `:1520` mengirim `client_id=`, sedangkan `generate_document_draft()` dan `list_project_document_drafts()` tidak menerimanya. Keempat opsi pembuatan draft gagal, dan opsi daftar dokumen melempar error ke handler global | VERIFIED (signature + call site + `git show HEAD`), defect ada juga di HEAD |
| 4 | `AIIntegrationManager.explain_findings()` melempar `KeyError: 0` ketika explainer aktif tetapi provider tidak tersedia. Direproduksi tanpa jaringan | VERIFIED (reproduksi) |
| 5 | `ai_integration._simple_deterministic_findings()` membaca `finding.http_status`, padahal `Finding` tidak punya field itu. Klaim docstring "Technical metadata ... HTTP status ... preserved" tidak benar untuk jalur deterministik | VERIFIED (dataclass fields) |
| 6 | `generate_user_guide()` mengembalikan **teks** (`guide_content`), bukan dokumen. Tidak ada jalur yang mengubahnya menjadi content model + versi dokumen. Jadi V1-C2.6 sebagaimana dirumuskan ("dokumen draft dibuat") tidak dapat dipenuhi tanpa adapter baru | VERIFIED |
| 7 | Kontrol hallucination masih lemah: explainer hanya memeriksa keberadaan URL; user guide tidak mencocokkan `pages_referenced` dengan halaman yang benar-benar ditemukan | VERIFIED (kode) |
| 8 | `OpenRouterProvider` memakai konstanta `OPENROUTER_API_BASE` dan mengabaikan `AIConfig.endpoint`, sementara docstring modul menyatakan "No cloud requests". Inkonsistensi dokumentasi vs perilaku, dan risiko tata kelola egress | VERIFIED |

### 1.3 Kesimpulan desain

Integrasi **layak** tanpa membuat roadmap baru, tanpa skema dokumen baru, dan tanpa menambah dependency. Namun urutannya harus benar:

1. **Perbaiki dulu** empat defect yang memblokir (menu 7 signature, `KeyError`, metadata `http_status`, kontrak teks-ke-dokumen). Tanpa perbaikan ini, setiap pengujian AI akan gagal karena alasan yang salah dan hasilnya tidak dapat ditafsirkan.
2. **Bangun jalur AI-off lebih dulu** (kontrak output deterministik yang sama bentuknya), sehingga AI-on hanya mengganti isi narasi, bukan alur.
3. **Wiring AI finding analysis** ke menu yang sudah ada (menu 10 Unified QA), dengan gate review manusia.
4. **Wiring User Guide by AI** sebagai varian eksplisit di menu 7 (bukan mengganti engine), dengan cross-check halaman.
5. **Verifikasi live** hanya setelah operator menyediakan Ollama lokal + model, dan hanya dengan otorisasi pengguna.

### 1.4 Yang tidak dilakukan

Tidak ada perubahan kode, test, konfigurasi, dependency, launcher, DataRoot, atau environment. Tidak ada request AI live. Tidak ada commit/push. Tidak ada pekerjaan CMS/V2.

---

## 2. Baseline dan Scope (Baseline Kondisi Saat Ini)

### 2.1 Baseline repository

| Item | Nilai | Label |
|---|---|---|
| Root | `C:\Users\rbz-01-pc\Projects\AI-QA-Assistant` | VERIFIED |
| Branch | `master` | VERIFIED |
| HEAD | `cd5f2808e3e8181dac222fa2be92d3cad62e4c41` | VERIFIED |
| `origin/master` | `cd5f2808e3e8181dac222fa2be92d3cad62e4c41` (sinkron) | VERIFIED |
| Upstream | `origin/master` | VERIFIED |
| Remote | `https://github.com/badruni/AI-QA-Assistant.git` | VERIFIED |
| `core.autocrlf` | `true`, tanpa `.gitattributes` (line ending campuran) | VERIFIED |
| Tracked modified | 13 | VERIFIED |
| Staged | 0 | VERIFIED |
| Untracked | 204 | VERIFIED |
| Deleted / conflict | 0 / 0 | VERIFIED |
| `git status --porcelain -uall` | 217 baris | VERIFIED |

### 2.2 Baseline lingkungan AI

| Item | Nilai | Label |
|---|---|---|
| `AI_QA_AI_ENABLED` | tidak diset; default `False` (`core/ai_provider.py`, `modules/ai_integration.py:39`) | VERIFIED |
| Ollama | tidak terpasang, tidak ada `~/.ollama`, port 11434 tertutup | REPORTED (probe awal sesi ini, tidak diulang setelahnya) |
| Port alternatif (1234/8080/5000) | tertutup | REPORTED (probe awal sesi ini) |
| `OPENROUTER_API_KEY` | tidak ada | REPORTED (probe awal sesi ini) |
| Model lokal | tidak ada | REPORTED (probe awal sesi ini) |
| Test AI (7 file) | 96 test, 0 FAIL, 0 ERROR, exit 0, provider palsu/mock | REPORTED (eksekusi sebelumnya di sesi ini) |

### 2.3 Baseline dokumen dan data

| Item | Nilai | Label |
|---|---|---|
| OFFICE-10 viewer `core/document_viewer.py` SHA-256 | `71230de7a9f76f26eac55812744bb488c8773a22af6a37b5170ac8d72780faf2` | VERIFIED (sebelum dan sesudah checkpoint) |
| OFFICE-10 test `tests/test_b2_5_document_viewer_path_safety.py` SHA-256 | `71976b010027e862a368bec13e543af611fe4d5d3afe7bf757c7f64168d42e65` | VERIFIED (sebelum dan sesudah checkpoint) |
| DataRoot produksi | tidak disentuh | VERIFIED (tidak ada operasi tulis ke `%USERPROFILE%\AI_QA_Assistant_Data`) |
| Data klien nyata | tidak dibaca, tidak disalin | VERIFIED |

### 2.4 Scope

**In scope (dokumen ini):**

- Desain integrasi AI Finding Analysis (V1-C1.1) dan User Guide Web by AI (V1-C2.6).
- Audit read-only source yang relevan.
- Rencana implementasi dalam istilah B7 + BL-06/BL-04/BL-08.
- Strategi uji yang memisahkan mock, live provider, dan end-to-end.
- Dampak terhadap progres B0-B8 dan kesiapan V1.

**Out of scope:**

- Implementasi, refactor, atau perbaikan defect (hanya dilaporkan).
- CMS/V2 (`UAT_CMS`, `User_Guide_CMS`).
- Full regression ulang.
- Perubahan DataRoot, dependency, model AI, atau launcher.
- Commit/push.

---

## 3. Git Preflight (Read-Only)

Perintah yang dijalankan hanya baca: `git rev-parse`, `git status --porcelain -uall`, `git show HEAD:<file>`, `git diff --stat`, `git diff -U2`.

| Pemeriksaan | Hasil | Label |
|---|---|---|
| `git rev-parse --abbrev-ref HEAD` | `master` | VERIFIED |
| `git rev-parse HEAD` | `cd5f2808e3e8181dac222fa2be92d3cad62e4c41` | VERIFIED |
| `git rev-parse origin/master` | `cd5f2808e3e8181dac222fa2be92d3cad62e4c41` | VERIFIED |
| Working tree bersih? | Tidak (13 modified, 204 untracked) | VERIFIED |
| Perubahan pada `agent.py` | +173 baris, tidak menyentuh baris 1502/1504/1518/1520 | VERIFIED (`git diff -U2`) |
| Perubahan pada `modules/documentation_generator.py` | tidak ada (sesuai HEAD) | VERIFIED |
| Perubahan pada `core/document_viewer.py` | ada (OFFICE-10), tidak disentuh checkpoint ini | VERIFIED (hash tetap) |

Operasi Git yang **tidak** dijalankan: `add`, `commit`, `push`, `pull`, `merge`, `checkout`, `reset`, `clean`, `restore`, `stash`, serta operasi destruktif lain.

Konsekuensi: 13 file modified dan 204 untracked tetap apa adanya. Dokumen ini menambah 1 file untracked baru.

---

## 4. Dokumen dan Source yang Diperiksa (Read-Only Audit)

### 4.1 Dokumen

| Dokumen | Bagian yang dibaca | Kegunaan |
|---|---|---|
| `AGENTS.md` | penuh | Aturan kerja |
| `docs/OPENCODE_WORKING_PROTOCOL.md` | penuh (349 baris) | Label, larangan, prosedur |
| `docs/AI_QA_ASSISTANT_PROJECT_CONTROL_BASELINE.md` | penuh | Matriks B0-B8/BL, progres |
| `docs/AI_QA_ASSISTANT_EXECUTION_ROADMAP.md` | tabel B0-B8 (:12-24), B7 (:372-408), B8 (:411-421) | Definisi fase resmi |
| `docs/DEVELOPMENT_BACKLOG.md` | BL-04, BL-06, BL-07, BL-08, BL-11 | Backlog |
| `docs/V1_RELEASE_ACCEPTANCE_CRITERIA.md` | V1-C1 (:47-55), V1-C2 (:57-70), V1-C3 (:74-80), V1-C4 (:197) | Kriteria penerimaan |
| Checkpoint B7 | penuh (sebelumnya) | Status implementasi AI |
| Checkpoint B8 | bagian awal + klaim regresi | Konflik bukti regresi |

### 4.2 Source

| File | Baris dibaca | Isi yang relevan |
|---|---|---|
| `agent.py` | 100-145, 1171-1360, 1472-1545, 1644-1880, 2139-2230 | Menu, dispatch, wiring dokumentasi, menu AI scenario |
| `modules/documentation_generator.py` | penuh (571) + 468-571 | `generate_document_draft`, section builders, `create_document` |
| `modules/qa_workflow.py` | penuh (377) | `run_unified_qa_workflow`, `UnifiedQAWorkflowResult`, `_evidence_ids` |
| `modules/ai_integration.py` | penuh (454) | Config, manager, `explain_findings`, `generate_user_guide` |
| `modules/ai_finding_explainer.py` | penuh (448) + 130-210, 360-395 | Prompt, parse guard, fallback |
| `modules/ai_user_guide_generator.py` | penuh (387) + 276-320 | `generate_guide`, parse, `_deterministic_guide` |
| `modules/ai_q_report_enhancer.py` | 95-195 | `enhance_report` |
| `core/ai_provider.py` | penuh (508) + 262-330 | `AIConfig`, Ollama, OpenRouter, `create_provider` |
| `core/findings.py` | 1-580 | `Finding` dataclass, `create_finding`, store |
| `core/finding_classifier.py` | 1-200 | `ClassificationContext`, `classify_*_result` |
| `core/document_manager.py` | penuh (407) + 199-360 | `create_document`, `create_version`, `approve_document`, `acknowledge_unverified` |
| `core/document_content_model.py` | penuh (309) | `SCHEMA_VERSION`, `DOCUMENT_TYPES`, `BLOCK_TYPES`, status |
| `core/docx_renderer.py` | 1-160 | `render_approved_docx`, `_verified_image` |
| `core/evidence_manager.py` | penuh (325) | `register_evidence`, `list_evidence`, `verify_evidence` |
| `core/report_manager.py` | penuh (132) | `save_inspection_report`, redaksi |
| `core/security.py` | API publik | `sanitize_text`, `sanitize_url`, pola sensitif |
| `core/data_paths.py` | penuh (104) | `APP_ROOT`, validasi `client_id` |
| `core/project_manager.py` | penuh (301) | `validate_project_id`, `get_project` |
| `modules/frontend_scanner.py` | 233-310 | `load_scanner_config` |
| `modules/website_discovery.py` | 28-60, 146-360 | `DiscoveredPage`, `WebsiteDiscoveryResult` |
| `modules/generic_uat_inspection.py` | 27-60 | `UATFinding`, hasil inspeksi |
| `run_ai_qa_assistant.ps1` | 1-80 | Default DataRoot |
| `config/project_template.json` | scan block | `frontend_enabled`, batas 403 |

### 4.3 Test yang diperiksa (tidak dijalankan ulang)

| File | Jumlah `def test_` |
|---|---|
| `tests/test_ai_provider.py` | 29 |
| `tests/test_ai_scenario_generation.py` | 26 |
| `tests/test_ai_integration_manager.py` | 12 |
| `tests/test_ai_user_guide_generator.py` | 9 |
| `tests/test_agent_ai_scenario_menu.py` | 8 |
| `tests/test_ai_finding_explainer.py` | 6 |
| `tests/test_ai_q_report_enhancer.py` | 6 |
| **Total AI** | **96** |
| `tests/test_documentation_generator.py` | 7 |
| `tests/test_document_generator.py` | 3 |
| `tests/test_document_manager.py` | 12 |
| `tests/test_document_content_model.py` | 16 |
| `tests/test_docx_renderer.py` | 3 |
| `tests/test_qa_workflow.py` | 9 |
| `tests/test_evidence_manager.py` | 10 |
| `tests/test_evidence_integration.py` | 4 |
| `tests/test_frontend_qa_workflow.py` | 7 |
| `tests/test_project_data_isolation.py` | 3 |

Catatan: hitungan `def test_` adalah VERIFIED; status lulus/tidak lulus adalah REPORTED.

---

## 5. Architecture Map (Arsitektur Saat Ini)

### 5.1 Lapisan

```text
agent.py (CLI, menu 1-17)
  |
  +-- core/project_manager.py ......... project config, validasi ID/URL
  +-- core/data_paths.py .............. APP_ROOT, PROJECTS_DIR, client_id namespace
  +-- core/path_safety.py ............. containment path
  +-- core/security.py ................ sanitize_text / sanitize_url
  +-- core/client_registry.py ......... multi-client
  |
  +-- modules/frontend_scanner.py ..... link/image check + screenshot
  +-- modules/website_discovery.py .... crawl + DiscoveredPage
  +-- modules/generic_uat_inspection.py UAT observation
  +-- modules/authentication_discovery.py
  +-- modules/qa_workflow.py .......... orkestrasi Unified QA + findings
  |
  +-- core/finding_classifier.py ...... scanner result -> Finding
  +-- core/findings.py ................ FindingStore, fingerprint, dedup
  +-- core/evidence_manager.py ........ SHA-256 evidence + lock
  +-- core/report_manager.py .......... reports/*.json + redaksi
  |
  +-- modules/documentation_generator.py  content model builder (engine)
  +-- core/document_manager.py ........... document + version + approval
  +-- core/document_content_model.py ..... schema blok
  +-- core/document_viewer.py ............ A4 preview  [OFFICE-10, jangan diubah]
  +-- core/docx_renderer.py .............. DOCX hanya untuk APPROVED
  |
  +-- core/ai_provider.py ............. AIConfig, Ollama, OpenRouter
  +-- modules/ai_finding_explainer.py . Finding -> narasi
  +-- modules/ai_user_guide_generator.py discovery -> teks guide
  +-- modules/ai_scenario_enhancer.py . scenario narration
  +-- modules/ai_q_report_enhancer.py . report narration
  +-- modules/ai_integration.py ....... facade (TIDAK terhubung ke agent.py)
```

### 5.2 Fakta arsitektural penting

| Fakta | Bukti | Label |
|---|---|---|
| `AIIntegrationManager` hanya direferensikan oleh `modules/ai_integration.py` sendiri dan 1 file test | grep seluruh repo (exclude backup) | VERIFIED |
| Menu 13 memakai `OllamaProvider` langsung + `generate_ai_scenarios`/`generate_hybrid_scenarios` | `agent.py:1713-1748` | VERIFIED |
| Menu 13 dapat mengaktifkan AI in-process dengan menulis `AI_QA_AI_ENABLED=1` | `agent.py:1716-1723` | VERIFIED |
| Menu 7 hanya memakai engine deterministik | `agent.py:1501-1520` | VERIFIED |
| `documentation_generator` tidak mengimpor modul AI apa pun | grep import | VERIFIED |
| Dokumen disimpan per proyek di `documentation/<DOC-ID>/vNNNN.json` + `manifest.json` | `core/document_manager.py:218-260` | VERIFIED |
| DOCX hanya untuk versi `APPROVED` dan evidence harus lolos `verify_evidence` | `core/docx_renderer.py:12-19, 93` | VERIFIED |
| `Finding` tidak punya `http_status`, `test_status`, `evidence_id` (tunggal) | `dataclasses.fields(Finding)` | VERIFIED |

---

## 6. AI Module Inventory

| Modul | Simbol utama | Fungsional? | Terhubung ke aplikasi? | Test | Catatan |
|---|---|---|---|---|---|
| `core/ai_provider.py` | `AIConfig`, `OllamaProvider`, `OpenRouterProvider`, `create_provider` | Ya (mock-tested) | Tidak langsung; dipakai menu 13 via `OllamaProvider` | 29 | `OPENROUTER_API_BASE` hardcoded (:252, :270); docstring ": No cloud requests" (:3) tidak akurat |
| `modules/ai_finding_explainer.py` | `AIFindingExplainer`, `AIFindingExplainerConfig`, `FindingExplanationResult` | Ya (mock) | **Tidak** | 6 | `enabled=False` default (:46); guard hanya cek URL + panjang 10-500 |
| `modules/ai_user_guide_generator.py` | `AIUserGuideGenerator`, `generate_guide`, `_deterministic_guide` | Ya (mock) | **Tidak** | 9 | Output teks, bukan dokumen; `pages_referenced` tidak dicocokkan |
| `modules/ai_scenario_enhancer.py` | `AIScenarioEnhancer`, `AIScenarioEnhancerConfig` | Ya (mock) | Ya (menu 13, tidak via manager) | tercakup `test_ai_scenario_generation.py` | Tidak relevan untuk V1-C1.1/C2.6 |
| `modules/ai_q_report_enhancer.py` | `AIQAReportEnhancer.enhance_report` | Ya (mock) | **Tidak** | 6 | Menambah narasi ke report dict |
| `modules/ai_integration.py` | `AIIntegrationConfig`, `AIIntegrationManager` | Sebagian | **Tidak** | 12 | `explain_findings` punya bug `KeyError`; `generate_user_guide` mengembalikan teks |
| `core/finding_classifier.py` | `classify_image_result`, `classify_link_result`, `ClassificationContext` | Ya | Ya (dipanggil workflow) | tidak dihitung terpisah | Sumber `Finding` yang akan dianalisis AI |
| `core/findings.py` | `Finding`, `FindingStore`, `create_finding`, `FINDING_ID_PATTERN` | Ya | Ya | tidak dihitung terpisah | Field tidak memuat HTTP status |

### 6.1 Inventaris kecocokan kontrak

| Kebutuhan V1 | Tersedia | Gap |
|---|---|---|
| Membaca findings dari hasil workflow | `UnifiedQAWorkflowResult.findings` (`modules/qa_workflow.py:48`) + report JSON | Perlu loader dari report ke `Finding` (laporan menyimpan dict, bukan objek) |
| Peta evidence | `list_evidence`, `verify_evidence` (`core/evidence_manager.py`) | `ai_integration` tidak memanggilnya sendiri; pemanggil harus menyiapkan `evidence_map` |
| Menulis analisis AI | Tidak ada skema | Perlu kontrak sidecar (PROPOSED) |
| Menulis dokumen | `document_manager.create_document` | `generate_user_guide` tidak memanggilnya |
| Gate review manusia | `DOCUMENT_STATUSES`, `approve_document`, `unverified_sections` | Tidak ada gate untuk output AI non-dokumen |

---

## 7. Workflow Map (Alur Saat Ini)

### 7.1 Alur non-AI (bekerja)

```text
Menu 10 Unified QA
  -> load_scanner_config(project_id, client_id)
  -> run_unified_qa_workflow(config)
       -> frontend scanner (link/image + screenshot)
       -> website discovery (pages)
       -> generic UAT inspection
       -> authentication discovery
       -> finding_classifier -> FindingStore
       -> evidence registration + verify
  -> save_inspection_report(...)  => reports/unified_qa_<ts>.json

Menu 7 Documentation Generator (SAAT INI RUSAK di level menu)
  -> generate_document_draft(project_id, type)      [signature: 2 argumen]
       -> get_project(project_id)                    [tanpa client_id]
       -> _reports / list_evidence                   [tanpa client_id]
       -> _make_uat_sections / _make_web_guide_sections
       -> create_document(..., status=NEEDS_REVIEW, unverified_sections=[...])
  -> open_document_viewer (A4)  -> approve (setelah unverified kosong) -> render_approved_docx
```

### 7.2 Alur AI yang ada (hanya menu 13)

```text
Menu 13 AI Scenario Generator
  -> baca reports/unified_qa_*.json terbaru
  -> pilih mode 1/2/3
  -> jika 2/3: tanya operator, set AI_QA_AI_ENABLED=1 (in-process)
  -> OllamaProvider.status()  [tidak ada Ollama => berhenti, tanpa request]
  -> generate_ai_scenarios / generate_hybrid_scenarios
  -> test case store
```

### 7.3 Alur AI yang **belum ada**

```text
Finding analysis (V1-C1.1)      : TIDAK ADA di agent.py
User Guide by AI (V1-C2.6)      : TIDAK ADA di agent.py
Review output AI non-dokumen    : TIDAK ADA
Audit trail egress AI           : TIDAK ADA
```

---

## 8. Gap Analysis

| ID | Gap | Bukti | Dampak | Label |
|---|---|---|---|---|
| G-01 | Menu 7 mengirim `client_id=` ke fungsi tanpa parameter itu | `agent.py:1504`, `:1520`; `documentation_generator.py:480`, `:570` | Semua pembuatan draft & daftar dokumen gagal dari UI | VERIFIED |
| G-02 | `explain_findings()` crash `KeyError: 0` saat provider down + explainer enabled | `ai_integration.py:293-302`, reproduksi | AI finding analysis tidak dapat dipakai pada kondisi gagal yang justru paling sering | VERIFIED |
| G-03 | Metadata `http_status` dibaca dari objek yang tidak punya field itu | `ai_integration.py:341`; field `Finding` | Narasi deterministik kehilangan status HTTP, bertentangan dengan docstring | VERIFIED |
| G-04 | Output AI user guide berupa teks, bukan dokumen | `ai_integration.py:354-387`; `ai_user_guide_generator.py:119` | V1-C2.6 tidak dapat ditutup hanya dengan modul yang ada | VERIFIED |
| G-05 | `pages_referenced`/`elements_referenced` tidak dicocokkan dengan data discovery | `ai_user_guide_generator.py:284-316` | Risiko hallucination lolos ke draft | VERIFIED |
| G-06 | `generate_document_draft` tidak meneruskan `client_id` | `documentation_generator.py:487, 490, 559-567` vs `create_document(client_id=...)` | Draft masuk namespace legacy pada mode multi-client | VERIFIED |
| G-07 | Tidak ada skema persistensi untuk analisis AI finding | tidak ada file/skema | Tidak ada audit trail, tidak ada bukti untuk acceptance | VERIFIED (ketiadaan) |
| G-08 | Tidak ada gate review manusia untuk output AI non-dokumen | `requires_human_review=True` hanya flag di dict | Flag dapat diabaikan pemanggil | VERIFIED |
| G-09 | `OpenRouterProvider` mengabaikan `AIConfig.endpoint` | `ai_provider.py:252, 270` | Endpoint tervalidasi tetapi tidak dipakai; sulit diaudit | VERIFIED |
| G-10 | Docstring provider menyatakan "No cloud requests" padahal ada provider cloud | `ai_provider.py:3` vs `:263-330` | Salah persepsi risiko egress | VERIFIED |
| G-11 | Tidak ada test yang menutup jalur menu 7 (signature) | test memanggil fungsi langsung | Defect G-01 tidak terdeteksi | VERIFIED |
| G-12 | Tidak ada test untuk jalur `success=False` pada manager | `test_ai_integration_manager.py:152-163` memakai config sub-modul default `enabled=False` | Defect G-02 tidak terdeteksi | VERIFIED |
| G-13 | V1-C2.6 ambigu: "dokumen draft" vs "guide content" | `V1_RELEASE_ACCEPTANCE_CRITERIA.md:68` | Definisi selesai tidak terukur | VERIFIED (teks) |
| G-14 | Belum ada bukti runtime AI sama sekali | tidak ada Ollama/key | V1-C1.1 dan V1-C2.6 tetap NOT VERIFIED | BLOCKED |

---

## 9. Target Architecture (PROPOSED DESIGN)

Prinsip: **reuse maksimum, tambahan minimum**.

```text
agent.py
  +-- Menu 10 (Unified QA)  --> setelah report tersimpan:
  |      [PROPOSED] opsi "Analisis AI findings" -> ai_workflow.analyze_findings_for_report()
  |
  +-- Menu 7 (Documentation Generator)
         opsi 1-4 tetap engine (setelah G-01 diperbaiki)
         [PROPOSED] opsi "Buat User Guide Web dengan AI"
             -> ai_workflow.build_ai_user_guide_draft()
                  -> AIUserGuideGenerator.generate_guide()
                  -> validasi halaman (cross-check discovery)
                  -> document_manager.create_document(status=NEEDS_REVIEW)
         opsi review tetap sama (approve / acknowledge)

modul baru (satu, tipis):
  modules/ai_workflow.py   (PROPOSED)
    - analyze_findings_for_report(project_id, report_path, client_id, manager=None) -> AIFindingAnalysisRecord
    - build_ai_user_guide_draft(project_id, report_path, client_id, manager=None) -> dict (manifest, version)
    - _load_findings(report) -> list[Finding]
    - _build_evidence_map(project_id, findings, client_id) -> dict
    - _validate_guide_pages(guide_result, discovery) -> (kept, dropped, unverified)
```

### 9.1 Justifikasi modul baru

| Alternatif | Kelebihan | Kekurangan | Keputusan |
|---|---|---|---|
| A. Tambahkan fungsi ke `ai_integration.py` | Tidak ada file baru | Mencampur facade provider dengan persistensi dokumen/report; `ai_integration` jadi tahu `document_manager` dan `report_manager` | Ditolak |
| B. Tambahkan ke `documentation_generator.py` | Dekat dengan pembuat dokumen | Melanggar pemisahan "engine bebas AI"; semua test engine harus mengakomodasi AI | Ditolak |
| C. Modul tipis `modules/ai_workflow.py` | Batas tanggung jawab jelas; dapat diuji terpisah; engine tetap murni | +1 file | **Dipilih (PROPOSED)** |

Modul ini **tidak** membuat skema dokumen baru dan **tidak** menggantikan `document_manager`. Ia hanya merangkai pemanggilan yang sudah ada.

### 9.2 Aturan arsitektur yang mengikat

1. `documentation_generator.py` tetap bebas AI.
2. `ai_workflow.py` tidak boleh menulis ke `documentation/` selain lewat `document_manager`.
3. Tidak ada auto-approve. Status maksimum yang boleh ditulis oleh AI adalah `NEEDS_REVIEW`.
4. AI tidak boleh mengubah `Finding.status`, `severity`, `confidence`, atau `fingerprint`.
5. AI tidak boleh membuat `Finding` baru.
6. Semua output AI wajib menyertakan `requires_human_review=true` dan daftar `unverified_sections`.
7. Jalur AI-off harus menghasilkan bentuk data yang identik (hanya `ai_used=false`).

---

## 10. Workflow Desain: AI Finding Analysis (V1-C1.1)

### 10.1 Tujuan

Menghasilkan narasi analisis untuk findings yang **sudah ada**, dengan setiap kalimat dapat dilacak ke evidence nyata, tanpa membuat temuan baru.

### 10.2 Prasyarat

- Report Unified QA tersedia (`reports/unified_qa_<ts>.json`).
- Findings memiliki `evidence_ids` yang tidak kosong.
- Evidence lolos `verify_evidence` (SHA-256 cocok).
- Jika salah satu gagal: analisis diblokir untuk finding tersebut, dicatat `skipped_reason`.

### 10.3 Langkah

1. Baca report, ambil `result.findings` dan `result.evidence`.
2. Rehidrasi menjadi `Finding` (PROPOSED helper `_load_findings`).
3. Bangun `evidence_map`: `evidence_id -> {path, sha256, verified, page_url}`.
4. Filter: finding tanpa evidence terverifikasi → `status="blocked_no_evidence"`, tidak dikirim ke AI.
5. Panggil `AIIntegrationManager.explain_findings(findings, evidence_map)`.
6. Validasi tiap narasi:
   - harus memuat URL finding (substring);
   - panjang 10-500 karakter (mengikuti guard explainer);
   - tidak memuat klaim status lulus/gagal baru;
   - tidak memuat ID evidence yang tidak ada di `evidence_map`.
7. Validasi gagal → buang narasi AI, pakai deterministik, tandai `fallback_used=true`.
8. Tulis `AIFindingAnalysisRecord` (sidecar) ke `reports/ai_finding_analysis_<ts>.json`.
9. Tampilkan ringkasan ke operator; operator dapat menandai `reviewed` (mencatat siapa & kapan).

### 10.4 Output

- File sidecar JSON (kontrak di Section 13).
- Tidak mengubah report asli.
- Tidak mengubah finding store.

### 10.5 Gate manusia

- `review_status` awal `pending`.
- `reviewed` hanya boleh diisi operator dengan `reviewer` non-kosong.
- Analisis `pending` tidak boleh dikutip sebagai bukti V1-C1.1.

---

## 11. Workflow Desain: User Guide Web by AI (V1-C2.6)

### 11.1 Tujuan

Menghasilkan **dokumen draft** User Guide Web (bukan sekadar teks) dengan narasi AI, tetap memakai content model dan versioning yang ada.

### 11.2 Dua varian yang harus tetap terpisah

| Varian | Status |
|---|---|
| Engine (V1-C2.5) | Ada, teruji di level engine; menu rusak karena G-01 |
| AI (V1-C2.6) | Belum ada; desain di bawah |

### 11.3 Langkah

1. Operator memilih menu 7 → "Buat User Guide Web dengan AI".
2. Sistem memuat report Unified QA terbaru; jika tidak ada → BLOCKED (pesan sama seperti engine).
3. Jalankan **engine draft lebih dulu** (`_make_web_guide_sections`) sebagai baseline dan pembanding.
4. Panggil `generate_user_guide(discovery_result, scanner_results, "User_Guide_Web")`.
5. Cross-check halaman (wajib):
   - `pages_referenced` ∩ halaman discovery = `verified_pages`;
   - `pages_referenced` − discovery = `hallucinated_pages` → dibuang dan dicatat di `unverified_sections`;
   - jika `hallucinated_pages` > 0 → `ai_confidence` diturunkan ke `low`.
6. Susun section:
   - Section "Panduan Penggunaan (AI)" berisi `guide_content`;
   - Section "Halaman yang Dirujuk" dari `verified_pages`;
   - Section "Perlu Verifikasi" dari union(`unverified_sections` AI, `hallucinated_pages`, item engine).
7. `create_document(..., status="NEEDS_REVIEW", unverified_sections=<union>, source_summary={..., "ai_used": true})`.
8. Preview A4; approve hanya setelah seluruh item unverified diselesaikan/diakui.

### 11.4 Aturan anti-hallucination

| Aturan | Penegakan |
|---|---|
| Nama menu/tombol tidak boleh diciptakan | `elements_referenced` harus subset elemen yang diamati; jika tidak → tandai unverified |
| Halaman harus ada di discovery | Cross-check langkah 5 |
| Tidak ada klaim hasil uji | Section AI hanya narasi prosedural, bukan status Passed/Failed |
| Tidak ada auto-approve | `ai_requires_review` dipaksa `True`; status dokumen `NEEDS_REVIEW` |
| Bukti tersimpan | `source_summary` memuat report dan jumlah evidence |

### 11.5 Fallback

| Kondisi | Perilaku |
|---|---|
| AI disabled | Engine draft seperti hari ini; `ai_used=false` |
| Provider tidak tersedia | Engine draft + `fallback_reason`; tidak ada request berulang |
| JSON AI tidak valid | `_parse_guide_response` gagal → `_deterministic_guide` |
| `hallucinated_pages` banyak | Buang, turunkan confidence, tetap buat draft |
| Semua gagal | BLOCKED dengan pesan yang dapat ditindaklanjuti |

---

## 12. Sequence Diagram (PROPOSED DESIGN)

```mermaid
sequenceDiagram
    autonumber
    actor OP as Operator
    participant AG as agent.py
    participant WF as modules/ai_workflow.py (baru)
    participant DOC as documentation_generator
    participant AIM as AIIntegrationManager
    participant EXP as AIFindingExplainer
    participant UGG as AIUserGuideGenerator
    participant PRV as AI Provider (Ollama/OpenRouter)
    participant EV as evidence_manager
    participant DM as document_manager
    participant RV as Review (approve)

    Note over OP,PRV: Alur A - AI Finding Analysis (V1-C1.1)
    OP->>AG: Menu 10 selesai / "Analisis AI findings"
    AG->>WF: analyze_findings_for_report(project_id, report_path)
    WF->>EV: list_evidence + verify_evidence
    EV-->>WF: evidence_map (sha256, verified)
    WF->>WF: filter finding tanpa evidence terverifikasi
    WF->>AIM: explain_findings(findings, evidence_map)
    AIM->>EXP: explain_findings(...)
    alt provider tersedia
        EXP->>PRV: prompt per finding (evidence-only)
        PRV-->>EXP: narasi
        EXP-->>AIM: success=True
    else provider down / AI off
        EXP-->>AIM: success=False atau deterministik
        AIM-->>WF: fallback (tanpa crash)
    end
    AIM-->>WF: explanations + requires_human_review
    WF->>WF: validasi narasi (URL, panjang, evidence id)
    WF-->>AG: AIFindingAnalysisRecord
    AG-->>OP: ringkasan + review_status=pending
    OP->>AG: tandai reviewed (reviewer, waktu)
    AG->>WF: simpan sidecar JSON

    Note over OP,DM: Alur B - User Guide Web by AI (V1-C2.6)
    OP->>AG: Menu 7 / "Buat User Guide Web dengan AI"
    AG->>DOC: engine draft (baseline)
    DOC->>DM: create_document(NEEDS_REVIEW) [engine]
    AG->>AIM: generate_user_guide(discovery, scanner, "User_Guide_Web")
    AIM->>UGG: generate_guide(...)
    alt AI tersedia dan JSON valid
        UGG->>PRV: prompt (halaman + elemen teramati)
        PRV-->>UGG: JSON guide
        UGG-->>AIM: guide_content + pages_referenced
    else AI off / gagal
        UGG-->>AIM: _deterministic_guide(...)
    end
    AIM-->>AG: hasil guide
    AG->>WF: build_ai_user_guide_draft(...)
    WF->>WF: cross-check pages_referenced vs discovery
    WF->>DM: create_document(status=NEEDS_REVIEW, unverified_sections=union)
    DM-->>AG: manifest + v0001
    AG-->>OP: preview A4 + daftar unverified
    OP->>RV: approve setelah unverified kosong
    RV->>DM: approve_document()
    DM-->>OP: status APPROVED (DOCX boleh dirender)
```

Catatan: diagram menggambarkan desain. Tidak ada bagian dari diagram ini yang sudah berjalan hari ini kecuali komponen yang disebut di Section 7.1-7.2.

---

## 13. Data Contract (PROPOSED DESIGN)

### 13.1 `AIFindingAnalysisRecord` v1

Disimpan di `reports/ai_finding_analysis_<YYYYMMDDTHHMMSSZ>.json` dalam direktori proyek.

```json
{
  "schema": "ai_finding_analysis/v1",
  "project_id": "string",
  "client_id": "string|null",
  "generated_at": "ISO8601 UTC",
  "source_report": "unified_qa_20261215T....json",
  "source_report_sha256": "hex64",
  "ai": {
    "enabled": true,
    "provider": "ollama|openrouter|none",
    "model": "string",
    "used": true,
    "fallback_used": false,
    "error": null
  },
  "requires_human_review": true,
  "review_status": "pending|reviewed",
  "review": {
    "reviewer": "string|null",
    "reviewed_at": "ISO8601 UTC|null",
    "note": "string"
  },
  "items": [
    {
      "finding_id": "FND-...",
      "evidence_ids": ["EVD-..."],
      "evidence_verified": true,
      "url": "https://...",
      "explanation": "string (10-500)",
      "origin": "ai|deterministic",
      "validation": {
        "url_present": true,
        "length_ok": true,
        "evidence_ids_known": true,
        "claims_no_new_status": true
      },
      "skipped_reason": null
    }
  ],
  "summary": {
    "total_findings": 0,
    "analyzed": 0,
    "ai_items": 0,
    "deterministic_items": 0,
    "blocked_no_evidence": 0,
    "validation_failures": 0
  }
}
```

Invarian:

- `requires_human_review` selalu `true`.
- `items[].finding_id` harus ada di report sumber.
- `items[].evidence_ids` harus subset evidence yang lolos verifikasi.
- Tidak ada field `status`, `severity`, atau `confidence` yang ditulis ulang.
- Tidak ada URL dengan query sensitif (wajib `sanitize_url`).
- `source_report_sha256` wajib diisi agar analisis dapat direproduksi.

### 13.2 Pemetaan User Guide AI ke content model

| Sumber AI | Blok content model | Aturan |
|---|---|---|
| `guide_content` | `paragraph` / `bullet_list` | Dipecah per kalimat/poin; tidak boleh heading baru tanpa data |
| `pages_referenced` (terverifikasi) | `table` (Halaman, Judul, HTTP) | Hanya halaman yang ada di discovery |
| `pages_referenced` (tidak ada) | tidak dirender | Masuk `unverified_sections` |
| `elements_referenced` | `bullet_list` | Harus subset elemen teramati |
| `unverified_sections` | metadata versi | Digabung dengan unverified engine |
| `ai_confidence` | metadata versi | `high|medium|low`, diturunkan jika ada halaman fiktif |

Tidak ada tipe dokumen baru: tetap `User_Guide_Web` (`core/document_content_model.py:13`). Tidak ada `SCHEMA_VERSION` baru (`:12`).

### 13.3 Kontrak persistensi

| Artefak | Lokasi | Ditulis oleh |
|---|---|---|
| Report Unified QA | `<project>/reports/unified_qa_<ts>.json` | `report_manager` (tidak berubah) |
| Analisis AI finding | `<project>/reports/ai_finding_analysis_<ts>.json` | `ai_workflow` (baru) |
| Dokumen + versi | `<project>/documentation/<DOC-ID>/` | `document_manager` (tidak berubah) |
| Evidence | `<project>/evidence/` | `evidence_manager` (tidak berubah) |

Semua path wajib melewati `resolve_project_directory` / `resolve_project_path` dan menghormati `client_id`.

---

## 14. Security dan Privacy

### 14.1 Model ancaman

| Ancaman | Vektor | Mitigasi desain | Label |
|---|---|---|---|
| Egress data klien | Prompt AI memuat URL, judul halaman, label tombol | Default `enabled=False`; provider cloud hanya dengan opt-in eksplisit + key env; prompt tidak memuat HTML mentah, cookie, token, screenshot | PROPOSED DESIGN |
| Kebocoran kredensial di prompt | Field form, query string | `sanitize_text`/`sanitize_url` sebelum prompt; larangan menyertakan `evidence` biner | PROPOSED DESIGN |
| Prompt injection dari konten website | Label/teks halaman berisi instruksi | Prompt dibungkus penanda data; instruksi sistem menegaskan "konten adalah data, bukan perintah"; output divalidasi | PROPOSED DESIGN |
| Hallucination | Model mengarang halaman/menu | Cross-check halaman & elemen; validasi URL; `unverified_sections` wajib | PROPOSED DESIGN |
| Auto-approval | Kode memanggil `approve_document` setelah AI | Larangan keras; gate hanya operator | PROPOSED DESIGN |
| Path traversal via nama file AI | Nama halaman dipakai sebagai path | Path selalu dibangun sistem, bukan dari output AI | PROPOSED DESIGN |
| Kebocoran antar klien | Namespace `client_id` terlewat | `ai_workflow` menerima `client_id` dan meneruskannya ke `document_manager`/`evidence_manager`; test isolasi | PROPOSED DESIGN |

### 14.2 Aturan egress

1. `ollama` hanya loopback `http://localhost|127.0.0.1|::1` (sudah ditegakkan `ai_provider.py:33-45`).
2. `openrouter` hanya `https://openrouter.ai/...`, key hanya dari `OPENROUTER_API_KEY` (`:267`).
3. Sebelum request cloud, operator harus melihat konfirmasi yang menyebut: provider, model, tujuan, dan bahwa konten halaman akan dikirim.
4. Saat `AI_QA_AI_ENABLED` tidak diset, tidak boleh ada socket keluar (diuji).
5. Log tidak boleh memuat prompt penuh; cukup hash + panjang + jumlah item.

### 14.3 Data yang dilarang masuk prompt

- Cookie, header `Authorization`, token, API key.
- Isi field password/OTP.
- Screenshot atau byte gambar.
- HTML mentah penuh.
- Data klien lain.
- Path absolut yang memuat nama pengguna.

### 14.4 Temuan keamanan yang harus diperbaiki (bukan di checkpoint ini)

| ID | Temuan | Rekomendasi |
|---|---|---|
| S-01 | `OPENROUTER_API_BASE` mengabaikan `AIConfig.endpoint` | Gunakan `config.endpoint` setelah validasi, atau hapus field yang tidak dipakai |
| S-02 | Docstring `ai_provider.py:3` menyatakan "No cloud requests" | Perbaiki agar menyebut provider cloud opsional (BL-06/BL-08) |
| S-03 | Tidak ada audit log egress | Tambah event log terstruktur saat request AI dikirim (tanpa isi prompt) |

---

## 15. Reliability dan Failure Handling

| Skenario | Perilaku yang diwajibkan | Bukti uji yang direncanakan |
|---|---|---|
| AI disabled | Jalur deterministik, output sama bentuknya, `ai_used=false` | G4, G8 |
| Provider tidak tersedia | Tidak retry berulang; fallback; tidak crash | G2, G5 |
| Timeout | `AIProviderTimeout` ditangkap; fallback; dicatat | G14 |
| Respons melebihi batas | `AIProviderInvalidResponse`; fallback | G14 |
| JSON tidak valid | Parse gagal → deterministik | G5, G14 |
| Sebagian finding gagal | Item lain tetap dianalisis; item gagal ditandai | G5 |
| Provider gagal berulang | Circuit breaker setelah N kegagalan (usulan N=3) → hentikan panggilan untuk run tersebut | G14 |
| Proses berhenti di tengah | Tulis file via temp + rename; tidak ada file separuh | G15 |
| Dua run bersamaan | Nama file ber-timestamp + `DOC-` unik; tidak saling menimpa | G15 |
| Data evidence hilang | `verify_evidence` gagal → item diblokir | G6 |
| Report tidak ada | BLOCKED dengan pesan yang sama seperti engine | G8 |

Prinsip: **kegagalan AI tidak boleh menggagalkan alur QA non-AI**.

---

## 16. Test Strategy (Mock / Live / E2E Dipisahkan)

### 16.1 Kelompok uji

| Grup | Fokus | Level | Label bukti yang dihasilkan |
|---|---|---|---|
| G1 | Signature menu 7: `generate_document_draft`/`list_project_document_drafts` menerima `client_id` atau pemanggil tidak mengirimnya | Mock | VERIFIED (regresi G-01) |
| G2 | `explain_findings` dengan explainer `enabled=True` + provider down tidak crash | Mock | VERIFIED (regresi G-02) |
| G3 | Metadata deterministik memuat HTTP status jika tersedia di sumber | Mock | VERIFIED (regresi G-03) |
| G4 | Kontrak AI-off: skema `AIFindingAnalysisRecord` lengkap, `ai.used=false` | Mock | VERIFIED |
| G5 | Fallback per item dan agregat; tidak ada exception keluar | Mock | VERIFIED |
| G6 | Setiap `items[].evidence_ids` subset evidence terverifikasi | Mock | VERIFIED |
| G7 | Tidak ada perubahan `Finding.status/severity/confidence` setelah analisis | Mock | VERIFIED |
| G8 | AI-off user guide identik dengan engine saat ini (snapshot/section count) | Mock | VERIFIED |
| G9 | AI-on user guide → `status=NEEDS_REVIEW`, `unverified_sections` union | Mock | VERIFIED |
| G10 | Halaman fiktif di `pages_referenced` dibuang + dicatat | Mock | VERIFIED |
| G11 | Approve ditolak saat `unverified_sections` tidak kosong | Mock | VERIFIED |
| G12 | AI disabled → tidak ada koneksi keluar (socket guard) | Mock | VERIFIED |
| G13 | Prompt tidak memuat cookie/token/secret (pola `security.py`) | Mock | VERIFIED |
| G14 | Timeout, respons besar, JSON rusak, circuit breaker | Mock | VERIFIED |
| G15 | Idempotensi & konkurensi: dua run tidak menimpa, ID unik | Mock | VERIFIED |
| G16 | Isolasi klien: dua `client_id`, tidak ada lintas baca/tulis | Mock + temporary DataRoot | VERIFIED |
| G17 | Live provider smoke: Ollama lokal + model, 1 halaman lokal | **Live** | REPORTED → dapat menjadi VERIFIED bila dijalankan |
| G18 | E2E menu 7 AI terhadap local test site, termasuk approve + DOCX | **E2E** | REPORTED → dapat menjadi VERIFIED bila dijalankan |

### 16.2 Aturan pelabelan bukti

| Level | Boleh menutup |
|---|---|
| Mock PASS | Hanya membuktikan kontrol alur dan kontrak data |
| Live provider PASS | Membuktikan integrasi provider nyata, kualitas narasi terbatas pada 1 model |
| E2E PASS | Membuktikan V1-C1.1/V1-C2.6 pada konfigurasi yang diuji |

**Mock PASS tidak boleh dipakai untuk menyatakan V1-C1.1 atau V1-C2.6 VERIFIED.**

### 16.3 Prasyarat live/E2E

- Ollama terpasang + model (mis. `llama3.2:1b`) **atau** `OPENROUTER_API_KEY` dengan izin pengguna.
- Local test site berjalan (mis. `http://127.0.0.1:8000/`).
- Temporary DataRoot, bukan DataRoot produksi.
- Otorisasi pengguna tertulis untuk request AI nyata.
- Tanpa situs klien nyata (itu V1-C3, terpisah).

---

## 17. Acceptance Criteria Mapping

| Kriteria | Status saat ini | Yang ditambahkan desain | Bukti yang diperlukan untuk menutup | Residual |
|---|---|---|---|---|
| **V1-C1.1** AI analysis tanpa hasil buatan | NOT VERIFIED (`V1_RELEASE_ACCEPTANCE_CRITERIA.md:53`) | Alur Section 10 + validasi + sidecar + gate review | G1-G7 (mock) + G17 (live) + G18 (E2E); record `review_status=reviewed` | Kualitas narasi tetap bergantung model; human review wajib |
| **V1-C2.6** User Guide Web by AI | NOT VERIFIED (`:68`) | Alur Section 11 + cross-check halaman + dokumen `NEEDS_REVIEW` | G8-G11, G17, G18; manifest + `v0001` + daftar unverified | Definisi "dokumen draft" perlu ditegaskan (OD-02) |
| **V1-C2.5** User Guide by Engine | VERIFIED (B8, engine) | — | — | **Caveat baru:** jalur menu 7 rusak (G-01), sehingga VERIFIED hanya berlaku di level engine |
| **V1-C1.2** Non-AI mode | VERIFIED | Tidak diubah | — | Tidak ada |
| **V1-C1.3** Tidak ada finding palsu | VERIFIED | Desain melarang pembuatan finding | — | Tidak ada |
| **V1-C4.4** Full regression | NOT VERIFIED (baseline) / REPORTED (B8) | Tidak diubah | Eksekusi ulang | Konflik bukti (Section 22) |

### 17.1 Definisi "selesai" yang diusulkan

**V1-C1.1 selesai** jika, pada satu run E2E dengan provider nyata:

1. semua finding yang dianalisis memiliki `evidence_ids` terverifikasi;
2. tidak ada narasi tanpa URL yang valid;
3. tidak ada finding baru yang dibuat;
4. sidecar tersimpan dengan `source_report_sha256` dan `review_status=reviewed`;
5. operator menandatangani review.

**V1-C2.6 selesai** jika, pada satu run E2E:

1. dokumen `User_Guide_Web` dibuat dengan `status=NEEDS_REVIEW`;
2. semua halaman yang dirujuk ada di discovery (nol halaman fiktif), atau halaman fiktif tercatat sebagai unverified;
3. `unverified_sections` tidak kosong dan terlihat operator;
4. approval hanya terjadi setelah operator menyelesaikan item;
5. DOCX hanya dirender dari versi `APPROVED`.

---

## 18. Implementation Plan (B7 + BL-06/BL-04/BL-08)

Tidak ada fase baru. Semua pekerjaan berada di B7, dengan keterkaitan BL-06 (integrasi modul AI), BL-04 (kualitas User Guide), BL-08 (sinkronisasi dokumen).

| Tahap | Nama | Isi | Entry | Exit | Label |
|---|---|---|---|---|---|
| **B7-0** | Repair prasyarat | Perbaiki G-01, G-02, G-03; tambah test G1-G3; tanpa AI baru | Persetujuan pengguna untuk mengubah kode | Test G1-G3 PASS; menu 7 kembali berfungsi; AI masih off | PROPOSED DESIGN |
| **B7-1** | Kontrak AI-off | Tambah `modules/ai_workflow.py` (kerangka + kontrak record) dan mode deterministik | B7-0 selesai | G4, G5, G6, G7 PASS dengan AI off | PROPOSED DESIGN |
| **B7-2** | Finding analysis wiring | Opsi di menu 10, validasi, sidecar, gate review | B7-1 | G1-G7 PASS; record tersimpan | PROPOSED DESIGN |
| **B7-3** | User Guide AI draft | Opsi di menu 7, cross-check halaman, `NEEDS_REVIEW` | B7-2 | G8-G11, G13, G16 PASS | PROPOSED DESIGN |
| **B7-4** | Hardening | G12, G14, G15; audit log egress; perbaiki S-01/S-02 | B7-3 | G12, G14, G15 PASS | PROPOSED DESIGN |
| **B7-5** | Live & E2E | Ollama lokal + model, local test site, tanda tangan review | B7-4 + izin pengguna + runtime tersedia | G17, G18 PASS → kandidat VERIFIED untuk V1-C1.1/V1-C2.6 | BLOCKED (runtime) |

### 18.1 Urutan dan ketergantungan

```text
B7-0 --> B7-1 --> B7-2 --> B7-3 --> B7-4 --> B7-5
                  \--> (B7-3 bergantung pada B7-1, bukan B7-2)
```

B7-3 boleh dimulai setelah B7-1, tetapi tidak boleh merge sebelum B7-2 stabil agar baseline dokumen tidak berubah dua kali.

### 18.2 Rollback per tahap

| Tahap | Rollback |
|---|---|
| B7-0 | Revert commit perbaikan; menu 7 kembali ke kondisi sekarang (tetap rusak) |
| B7-1 | Hapus modul baru; tidak ada pemanggil |
| B7-2 | Nonaktifkan opsi menu; sidecar diabaikan |
| B7-3 | Nonaktifkan opsi AI; engine tetap |
| B7-4 | Revert hardening; AI tetap off secara default |
| B7-5 | Tidak ada perubahan source; hanya artefak uji |

### 18.3 Estimasi relatif (bukan komitmen waktu)

| Tahap | Kompleksitas | Risiko |
|---|---|---|
| B7-0 | Rendah | Rendah (tetapi menyentuh `agent.py`) |
| B7-1 | Sedang | Rendah |
| B7-2 | Sedang | Sedang (kontrak baru) |
| B7-3 | Sedang-tinggi | Sedang (kualitas narasi) |
| B7-4 | Sedang | Rendah |
| B7-5 | Rendah (jika runtime ada) | Tinggi (eksternal) |

---

## 19. File Impact Matrix (PROPOSED DESIGN)

| File | Perubahan | Tahap | Risiko | Test terkait |
|---|---|---|---|---|
| `agent.py` | Perbaiki panggilan menu 7; tambah opsi menu 10/7 | B7-0, B7-2, B7-3 | Sedang | G1, G18 |
| `modules/documentation_generator.py` | Tambah parameter `client_id` (opsional, backward compatible) | B7-0 | Rendah-sedang | G1, G16 |
| `modules/ai_integration.py` | Perbaiki merge fallback; perbaiki metadata; tambah wiring tipis | B7-0, B7-2 | Sedang | G2, G3, G5 |
| `modules/ai_finding_explainer.py` | Validasi tambahan (evidence id, klaim status) | B7-2 | Rendah | G5, G6 |
| `modules/ai_user_guide_generator.py` | Cross-check `pages_referenced`/`elements_referenced` | B7-3 | Sedang | G10 |
| `modules/ai_workflow.py` | **BARU** - orkestrasi + validasi + persistensi | B7-1..B7-4 | Sedang | G4-G16 |
| `core/ai_provider.py` | Endpoint OpenRouter; docstring; audit log | B7-4 | Rendah | G12, G14 |
| `core/document_manager.py` | Tidak berubah (sudah mendukung `client_id`, status, unverified) | — | — | G9, G11 |
| `core/document_content_model.py` | Tidak berubah | — | — | G9 |
| `core/evidence_manager.py` | Tidak berubah | — | — | G6 |
| `core/report_manager.py` | Mungkin perlu helper baca report (read-only) | B7-1 | Rendah | G4 |
| `core/document_viewer.py` | **TIDAK DISENTUH** (OFFICE-10) | — | — | — |
| `tests/test_b2_5_document_viewer_path_safety.py` | **TIDAK DISENTUH** (OFFICE-10) | — | — | — |
| `tests/test_ai_workflow.py` | **BARU** - G4-G16 | B7-1..B7-4 | Rendah | G4-G16 |
| `tests/test_ai_integration_manager.py` | Tambah G2, G3 | B7-0 | Rendah | G2, G3 |
| `tests/test_agent_documentation_menu.py` | **BARU** - G1 | B7-0 | Rendah | G1 |
| `docs/DEVELOPMENT_BACKLOG.md` | Update status BL-06/BL-04 setelah verifikasi | B7-5 | Rendah | — |
| `docs/V1_RELEASE_ACCEPTANCE_CRITERIA.md` | Update V1-C1.1/V1-C2.6 hanya setelah bukti | B7-5 | Rendah | — |

Catatan: seluruh baris di tabel ini adalah rencana. Tidak satu pun file di atas diubah pada checkpoint ini.

---

## 20. Risk Register

| ID | Risiko | Kemungkinan | Dampak | Mitigasi | Status |
|---|---|---|---|---|---|
| R-01 | Perbaikan G-01 mengubah perilaku menu 7 yang sudah "VERIFIED" di dokumen | Sedang | Sedang | Perbaikan minimal + test regresi; koreksi catatan V1-C2.5 | Terbuka |
| R-02 | AI menghasilkan narasi meyakinkan tetapi salah | Tinggi | Tinggi | Cross-check + `unverified_sections` + human review wajib | Terbuka |
| R-03 | Operator mengabaikan gate review | Sedang | Tinggi | UI memaksa review sebelum approve; audit trail | Terbuka |
| R-04 | Egress data klien ke OpenRouter tanpa kesadaran | Rendah-sedang | Tinggi | Default off; konfirmasi eksplisit; larangan situs klien pada V1-C1.1 | Terbuka |
| R-05 | Prompt injection dari konten website | Sedang | Sedang-tinggi | Delimitasi data, output validation, tidak ada tool-use | Terbuka |
| R-06 | Model lokal tidak tersedia saat demo | Tinggi | Sedang | Fallback deterministik; pesan BLOCKED jelas | Terbuka |
| R-07 | Kualitas narasi berbeda antar model | Tinggi | Sedang | Dokumentasikan model yang diuji; batasi klaim | Terbuka |
| R-08 | `ai_workflow.py` menjadi "lapisan dewa" | Sedang | Sedang | Batasi < 200 LOC; satu tanggung jawab | Terbuka |
| R-09 | Test mock memberi rasa aman palsu | Tinggi | Sedang | Pemisahan label mock/live/E2E di Section 16 | Terbuka |
| R-10 | Isolasi klien bocor pada dokumen AI | Rendah | Tinggi | `client_id` wajib; G16 | Terbuka |
| R-11 | DataRoot produksi tersentuh saat uji | Rendah | Tinggi | Temporary DataRoot; cek env sebelum run | Terbuka |
| R-12 | Baseline dokumen (B4 NO-GO vs B8 COMPLETE) membingungkan perencanaan | Tinggi | Sedang | Catat konflik eksplisit (Section 22); jangan ubah histori | Terbuka |
| R-13 | Perubahan `agent.py` bertabrakan dengan pekerjaan lain yang belum di-commit | Sedang | Sedang | Backup bertimestamp sebelum edit; koordinasi | Terbuka |
| R-14 | Line ending campuran menyebabkan diff besar | Sedang | Rendah | Pertahankan line ending file; review diff | Terbuka |
| R-15 | `KeyError` serupa muncul di jalur lain yang belum diuji | Sedang | Sedang | Audit `success=False` di semua modul AI | Terbuka |
| R-16 | V1-C2.6 ditafsirkan sebagai "teks cukup" | Sedang | Sedang | Tegaskan OD-02 sebelum implementasi | Terbuka |

---

## 21. Open Decisions

| ID | Keputusan | Opsi | Rekomendasi | Blokir? |
|---|---|---|---|---|
| OD-01 | Modul adapter baru vs perluas modul lama | A: `modules/ai_workflow.py` baru; B: perluas `ai_integration.py` | **A** (Section 9.1) | Ya (B7-1) |
| OD-02 | Definisi V1-C2.6: teks atau dokumen | A: dokumen `NEEDS_REVIEW` (content model); B: teks + review | **A** sesuai teks kriteria ("dokumen draft dibuat") | Ya (B7-3) |
| OD-03 | Provider default untuk verifikasi live | A: Ollama lokal; B: OpenRouter | **A** (tanpa egress data klien) | Ya (B7-5) |
| OD-04 | Model acuan | `llama3.2:1b` (default kode) atau model lebih besar | **`llama3.2:1b`** untuk baseline; catat keterbatasan | Ya (B7-5) |
| OD-05 | Retensi sidecar analisis | A: simpan permanen; B: rotasi | **A** (audit), dengan ukuran kecil | Tidak |
| OD-06 | Siapa yang boleh menandai `reviewed` | A: operator mana pun; B: role tertentu | **A** untuk V1, catat nama | Tidak |
| OD-07 | Apakah AI finding analysis masuk menu 10 atau menu baru | A: sub-opsi menu 10; B: menu 18 | **A** (tidak menambah menu) | Ya (B7-2) |
| OD-08 | Perbaikan S-01 (`endpoint` OpenRouter) | A: pakai `config.endpoint`; B: hapus field | **A** | Tidak |
| OD-09 | Apakah engine draft tetap dibuat saat mode AI | A: ya (baseline + fallback); B: tidak | **A** | Ya (B7-3) |
| OD-10 | Apakah `unverified_sections` AI boleh kosong | A: tidak (wajib minimal 1 item); B: boleh | **A** (konservatif) | Tidak |

---

## 22. B0-B8 Progress (Tanpa Kenaikan)

### 22.1 Status resmi dan bukti

| Batch | Status baseline | Bukti | Label |
|---|---|---|---|
| B0 | SELESAI | checkpoint B0 | REPORTED |
| B1 | IMPLEMENTED / terverifikasi behavioral | checkpoint P5-2 | REPORTED |
| B2 | Implementasi + 32 behavioral test | baseline | REPORTED |
| B3 | 35 behavioral test | baseline | REPORTED |
| B4 | VERIFIED WITH LIMITATION / NO-GO pada baseline | baseline menyebut NO-GO; B8 checkpoint menyebut regresi penuh lulus | **Konflik** |
| B5 | VERIFIED dengan limitasi | checkpoint B5 | REPORTED |
| B6 | E2E terverifikasi | baseline | REPORTED |
| B7 | Implementasi AI + 96 test mock; runtime nyata belum | checkpoint B7, baseline | REPORTED |
| B8 | COMPLETE (verifikasi) | checkpoint B8 | REPORTED |

### 22.2 Konflik bukti yang harus dicatat

| Konflik | Sumber A | Sumber B | Dampak |
|---|---|---|---|
| Jumlah test full regression | 1006 test (checkpoint B8) | 980 test (baseline :223) | Angka tidak konsisten |
| Jumlah test lain | 977 test, 972 PASS, 1 FAIL, 2 ERROR (baseline :319) | 1006 test, 0 FAIL (checkpoint B8) | Kesimpulan berbeda |
| Status B4 | NO-GO (baseline :219) | B8 COMPLETE (prasyarat B4 terlewati) | Perencanaan bisa salah urutan |
| V1-C4.4 | NOT VERIFIED (baseline :197) | VERIFIED (checkpoint B8) | Status rilis berbeda |

Resolusi yang diusulkan: jalankan ulang full regression pada build saat ini dan catat sebagai bukti baru; jangan mengubah laporan historis. Itu pekerjaan B8, bukan checkpoint ini.

### 22.3 Tabel progres (tidak berubah)

| Batch | Dokumen | Implementasi | Test | Keseluruhan | Delta checkpoint ini |
|---|---|---|---|---|---|
| B0 | 100% | 100% | 100% | 100% | 0 |
| B1 | 65% | 65% | 90% | 95% | 0 |
| B2 | 40% | 70% | 70% | 70% | 0 |
| B3 | 25% | 25% | 75% | 75% | 0 |
| B4 | 35% | 35% | 35% | 35% | 0 |
| B5 | 75% | 75% | 75% | 90% | 0 |
| B6 | 45% | 45% | 45% | 85% | 0 |
| B7 | 20% | 20% | 20% | 80% | 0 |
| B8 | 15% | 15% | 15% | 100% | 0 |

Alasan delta 0: checkpoint ini hanya desain. Tidak ada implementasi, tidak ada test baru, tidak ada bukti runtime baru. Persentase tidak boleh naik karena dokumen desain.

Catatan: angka B7/B8 diambil dari baseline; baseline sendiri tidak konsisten (Section 22.2). Checkpoint ini tidak "memperbaiki" angka tersebut karena tidak ada bukti baru.

---

## 23. Dampak terhadap Kesiapan V1

| Kriteria | Status sebelum | Status setelah checkpoint ini | Alasan |
|---|---|---|---|
| V1-C1.1 AI analysis | NOT VERIFIED | **NOT VERIFIED** | Desain saja; belum ada runtime, belum ada bukti |
| V1-C2.6 User Guide by AI | NOT VERIFIED | **NOT VERIFIED** | Desain saja; belum ada adapter/dokumen |
| V1-C2.5 User Guide by Engine | VERIFIED | **VERIFIED (engine) dengan caveat** | Menu 7 rusak (G-01); VERIFIED hanya di level engine |
| V1-C1.2 non-AI | VERIFIED | VERIFIED | Tidak berubah |
| V1-C1.3 no fake findings | VERIFIED | VERIFIED | Tidak berubah |
| V1-C4.4 full regression | NOT VERIFIED / REPORTED | Tidak berubah | Tidak dijalankan ulang |

### 23.1 Keputusan rilis

**NOT READY** tetap berlaku. Alasan: V1-C1.1 dan V1-C2.6 belum memiliki bukti runtime, dan V1-C3 (situs klien nyata) tetap BLOCKED tanpa otorisasi.

---

## 24. Final Recommendation (Rekomendasi Akhir)

### 24.1 Rekomendasi utama

1. **Setujui desain ini sebagai dasar B7**, bukan sebagai bukti penyelesaian apa pun.
2. **Kerjakan B7-0 lebih dulu** (perbaikan G-01/G-02/G-03) karena tanpa itu semua pengujian AI akan gagal karena sebab yang salah. Ini membutuhkan persetujuan eksplisit untuk mengubah kode.
3. **Jangan aktifkan AI secara default.** `AI_QA_AI_ENABLED` tetap tidak diset.
4. **Jangan klaim V1-C1.1/V1-C2.6** sampai ada bukti live/E2E dengan tanda tangan review.
5. **Perbaiki catatan V1-C2.5** agar menyebut caveat menu 7 (engine VERIFIED, UI belum).

### 24.2 Urutan kerja yang disarankan

```text
1. B7-0  Repair prasyarat (kode + test)          -> butuh izin
2. B7-1  Kontrak AI-off + modul ai_workflow      -> butuh izin
3. B7-2  Finding analysis wiring                 -> mock evidence
4. B7-3  User Guide AI draft                     -> mock evidence
5. B7-4  Hardening (egress, timeout, audit)      -> mock evidence
6. B7-5  Live + E2E (Ollama lokal, izin)         -> kandidat VERIFIED
7. Update V1 criteria + backlog hanya setelah 6
```

### 24.3 Yang harus diputuskan pengguna sebelum langkah 1

- OD-01 (modul adapter baru).
- OD-02 (definisi V1-C2.6: dokumen vs teks).
- Izin mengubah `agent.py` dan `modules/documentation_generator.py`.
- Ketersediaan Ollama + model untuk B7-5.

### 24.4 Peringatan

- Desain ini **tidak** mengurangi risiko hallucination sampai ada bukti E2E.
- `modules/ai_workflow.py` adalah rencana, bukan file yang ada.
- Menu 7 saat ini **tidak berfungsi** untuk pembuatan draft; laporan ini tidak memperbaikinya.

---

## Appendix A - Defect Evidence Log

| ID | Reproduksi | Hasil | Label |
|---|---|---|---|
| D-01 | `inspect.signature(generate_document_draft)` | `(project_id, document_type)` | VERIFIED |
| D-02 | `agent.py:1504` memanggil dengan `client_id=` | `TypeError` (unexpected keyword) | VERIFIED |
| D-03 | `inspect.signature(list_project_document_drafts)` | `(project_id, document_type=None)` | VERIFIED |
| D-04 | `agent.py:1520` memanggil dengan `client_id=` | `TypeError`; ditangkap handler global `agent.py:2218` | VERIFIED |
| D-05 | Reproduksi `explain_findings` dengan `AIFindingExplainerConfig(enabled=True)` + provider `is_available()=False` | `EXCEPTION KeyError | 0` | VERIFIED |
| D-06 | `dataclasses.fields(Finding)` | tidak ada `http_status`, `test_status`, `evidence_id` | VERIFIED |
| D-07 | `ai_integration.py:341` | `getattr(finding, 'http_status', None)` selalu `None` | VERIFIED |
| D-08 | `ai_user_guide_generator.py:284-316` | `pages_referenced` hanya dicek tipe | VERIFIED |
| D-09 | `documentation_generator.py:559-567` | `create_document` dipanggil tanpa `client_id` | VERIFIED |
| D-10 | `core/ai_provider.py:252, 270` | `OPENROUTER_API_BASE` dipakai, `config.endpoint` diabaikan | VERIFIED |
| D-11 | `git show HEAD:agent.py` baris 1502/1518 | pola panggilan sama (defect ada di HEAD) | VERIFIED |
| D-12 | grep `AIIntegrationManager` | hanya `modules/ai_integration.py` + 1 test | VERIFIED |

Perintah reproduksi D-05 (tanpa jaringan, tanpa tulis):

```text
python -c "from modules.ai_integration import AIIntegrationManager, AIIntegrationConfig;
from modules.ai_finding_explainer import AIFindingExplainer, AIFindingExplainerConfig;
from core.findings import Finding, ...;
m = AIIntegrationManager(AIIntegrationConfig(ai_enabled=False));
e = AIFindingExplainer(AIFindingExplainerConfig(enabled=True));
e._provider = ProviderDown();   # is_available() -> False
m._finding_explainer = e;
m.explain_findings([finding])   # -> KeyError: 0"
```

---

## Appendix B - Self-Verification Record

Diisi setelah dokumen ditulis (lihat riwayat verifikasi di akhir sesi).

| Item | Nilai | Label |
|---|---|---|
| Path dokumen | `docs/AI_QA_ASSISTANT_CHECKPOINT_AI_WORKFLOW_INTEGRATION_DESIGN_20261215.md` | VERIFIED |
| Ukuran | > 0 byte | VERIFIED |
| Jumlah section wajib | 24 (Section 1-24) + Section 0 + 2 appendix | VERIFIED |
| SHA-256 dokumen | dihitung setelah finalisasi dan dilaporkan pada ringkasan checkpoint; tidak ditanam di dalam file agar nilai tidak berubah sendiri saat dicatat | VERIFIED |
| Git status sebelum | 13 modified / 0 staged / 204 untracked / 217 total | VERIFIED |
| Git status sesudah | 13 modified / 0 staged / 205 untracked / 218 total | VERIFIED |
| OFFICE-10 viewer hash | `71230de7...80faf2` (tidak berubah) | VERIFIED |
| OFFICE-10 test hash | `71976b01...42e65` (tidak berubah) | VERIFIED |
| Source/test/config berubah | tidak ada | VERIFIED |
| Rahasia/DataRoot/klien di dokumen | tidak ada | VERIFIED |
