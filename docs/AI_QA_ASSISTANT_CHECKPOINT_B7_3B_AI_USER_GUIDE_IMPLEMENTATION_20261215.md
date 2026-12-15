# AI QA Assistant - Checkpoint B7-3B: AI User Guide Web Implementation

**Date:** 2026-12-15 (Asia/Jakarta)
**Phase:** B7-3B - Integration of `modules/ai_user_guide_generator.py` with `core/document_manager.py`, `core/evidence_manager.py`, `core/report_manager.py` (read path) and `agent.py` (menu only)
**Status:** **PASS** - targeted tests green, official isolated full suite green; 2 out-of-scope defects found and REPORTED (1 fixed in scope, 1 not touched)
**Protocol:** OpenCode Working Protocol v1.1 / `docs/PROJECT_WORKING_RULES.md`
**Related:**
- `docs/AI_QA_ASSISTANT_CHECKPOINT_B7_3A_AI_USER_GUIDE_INSPECTION_DESIGN_20261215.md` (design source of truth)
- `docs/AI_QA_ASSISTANT_CHECKPOINT_B7_2B_WORKFLOW_INTEGRATION_TEST_20261215.md`
- `docs/AI_QA_ASSISTANT_CHECKPOINT_B7_2A_MENU_INTEGRATION_20261215.md`
- `docs/AI_QA_ASSISTANT_CHECKPOINT_B7_1_AI_OFF_CONTRACT_20261215.md`
- `docs/AI_QA_ASSISTANT_CHECKPOINT_B7_0_PREREQUISITE_REPAIR_20261215.md`

---

## 1. Objective

Mengintegrasikan `modules/ai_user_guide_generator.py` yang sudah ada dengan manager inti agar **User Guide Web menghasilkan dokumen nyata**, selalu berstatus `NEEDS_REVIEW`, AI OFF secara default (tanpa panggilan jaringan/provider), bukti divalidasi lewat evidence manager (SHA-256), isolasi proyek/klien terjaga, tidak ada konten karangan, lalu menjalankan test tertulis dan menulis laporan checkpoint ini.

---

## 2. Initial Git Baseline (TAHAP 1) - VERIFIED

| Item | Value |
|------|-------|
| Branch | `master` |
| HEAD | `cd5f2808e3e8181dac222fa2be92d3cad62e4c41` (`cd5f280 feat(security): add project identity and authorization gates (P5-2)`) |
| Staged files | none (`git diff --cached --name-only` kosong) |
| Modified tracked files before B7-3B | 14 files (semua pekerjaan pre-existing B7-0/B7-2A; tidak ada satupun di-revert) |
| Pekerjaan B7-3B sebelumnya | Tidak ada (tidak ada file/checkpoint/test B7-3B) |
| Backups sebelumnya | Tidak ada direktori `backups/` - backup wajib dibuat baru |

Semua file untracked dipertahankan (tidak ada `git clean/restore/checkout/stash/reset`). Tidak ada `git add/commit/push` dilakukan.

---

## 3. Backups (sebelum perubahan) - VERIFIED

Direktori: `backups/before_b7_3b_20261215_171450/` (tercatat di `.gitignore` baris 29 `/backups/`, sehingga tidak muncul di `git status`, tetapi file fisik terverifikasi ada).

| File backup | SHA-256 backup | SHA-256 sumber saat backup | Match |
|---|---|---|---|
| `agent.py` | `7ef98b112019d0ebf12d8a3c5c00740ec38bd52c5c5edae8525198bc116f1105` | sama | **True** |
| `ai_user_guide_generator.py` | `a6496076d19a724c4e42ccf257f27684cbebd31203ac4ad65d55a417762e3568` | sama | **True** |

Manifest: `backups/before_b7_3b_20261215_171450/SHA256_MANIFEST.txt`.

---

## 4. Changed Files (oleh B7-3B)

| File | Status | SHA-256 setelah | Perubahan B7-3B |
|---|---|---|---|
| `modules/ai_user_guide_generator.py` | modified | `b4e8f5a84b5879c2bcbaeb7d53b1a121da7aa77812f8fa50bcc50ca2cdab747e` | import manager, anti-fabrication wording, section integrasi baru (~280 baris) |
| `agent.py` | modified | `749824be0ca898c63cdd3381c5b599bca100ada1d548a90a0615a25752112f1a` | menu 7 opsi baru, 3 fix menu 18 (lihat §12) |
| `tests/test_b7_3b_ai_user_guide_integration.py` | **new (untracked)** | `10c0bac734612ddd7ff752c30f2715f023ed463136c5307bad0b34de0f119be1` | 26 test penerimaan |

**Tidak diubah:** `modules/ai_workflow.py` (skema B7-2), `core/document_viewer.py` + `tests/test_b2_5_document_viewer_path_safety.py` (OFFICE-10), `core/report_manager.py`, `core/evidence_manager.py`, `core/document_manager.py` (hanya dipakai), `modules/documentation_generator.py`, semua file pre-existing modified lainnya.

Catatan: diff `agent.py` juga memuat wiring menu B7-2A + menu 17/18 yang sudah ada sebelumnya (pre-existing, tidak diutak-atik); diff `modules/ai_user_guide_generator.py` juga memuat remediasi B7 2026-12-14 (`import re`, fix `from_env()`, `_parse_guide_response`) yang sudah ada sebelumnya (tidak diulang/diundo). Bagian pre-existing tersebut dipertahankan persis.

Perubahan kecil yang juga dilakukan di generator (anti-fabrication, sesuai syarat TAHAP 2):
1. Kalimat deterministik `f"Pilih menu {section} untuk navigasi ke halaman ini."` diganti fakta deskriptif: `"Halaman {section} ({url}) tercatat pada laporan discovery; nama menu dan instruksi pengguna pada halaman ini belum diverifikasi."`
2. Baris prompt AI `- Gunakan format: "Pilih menu [nama] untuk [aksi]"` dihapus; daftar larangan mengarang diperluas (menu, tombol, field, prosedur, hak akses, instruksi pengguna).
3. Duplikat key dict `"ai_available"` pada hasil deterministik dihapus (duplikat pre-existing).

---

## 5. Implementation & Data Flow

```
Menu 7 pilihan 7 (agent.py)  /  pemanggilan API
  └─ create_user_guide_web_draft(project_id, client_id=None, document_id=None, generator=None)
       1. validate_project_id(project_id)
       2. get_project(project_id, client_id)              -> project_config.json (read-only)
       3. _load_project_reports()                        -> <project>/reports/*.json (read-only)
            - file symlink / bukan JSON -> dilewati
            - payload["project_id"] != project_id -> DITOLAK (catat rejected_report_files)
       4. _discovery_source()                            -> prioritas:
            a) generic_uat dengan pages tidak kosong
            b) unified_qa -> result.generic_uat.pages
            c) unified_qa -> result.website_discovery.pages
            - tidak ada sumber -> ValueError("BLOCKED: laporan Generic UAT/discovery ...")
            - pages kosong    -> ValueError("BLOCKED: laporan discovery tidak berisi halaman.")
            - dokumen TIDAK dibuat pada BLOCKED
       5. _normalize_pages()                             -> bentuk halaman generator (tanpa mengarang data)
       6. AIUserGuideGenerator.generate_guide(discovery, document_type="User_Guide_Web")
            - AI OFF (default): fallback deterministik, TANPA provider/jaringan
            - AI ON: provider lokal/diizinkan saja; error/timeout/JSON invalid -> fallback deterministik
       7. _evidence_state()                              -> core.evidence_manager
            - list_evidence() lalu verify_evidence() per record (existence + SHA-256)
            - hilang/invalid/hash berubah -> evidence_unverified, tidak pernah "verified"
            - halaman tanpa bukti screenshot tervalidasi -> unverified_sections
       8. gabung unverified_sections:
            - dari generator (deterministik/AI)
            - catatan bukti per halaman
            - catatan "dihasilkan AI ... belum diverifikasi reviewer" (bila ai_available)
            - catatan wajib "belum ditinjau reviewer" (selalu)
       9. core.document_manager.create_document(...)  / create_version(...) bila document_id diberikan
            - status = "NEEDS_REVIEW" (dipaksa, tanpa pengecualian)
            - source_summary: report_files, rejected_report_files, discovery_pages,
              evidence_total/verified/unverified, ai_available
            - TANPA reviewer, timestamp review, atau approval palsu
```

Append-only versioning terjadi di `document_manager` (v0001.json tidak pernah diubah; versi baru ditambahkan). Approval gate tetap milik `document_manager`: `approve_document` menolak selama ada bagian unverified yang belum diakui reviewer.

---

## 6. AI OFF - No Network / No Provider Proof - VERIFIED

Bukti kode:
- `AIUserGuideConfig.from_env()` membaca `AI_QA_AI_ENABLED` (default **False**) via `AIConfig.from_env()`; `AIUserGuideGenerator._initialize_provider()` hanya membuat provider bila `enabled=True`.
- `create_user_guide_web_draft` tidak pernah memaksa AI ON dan tidak pernah memanggil provider bila OFF.

Bukti test (`tests/test_b7_3b_ai_user_guide_integration.py::AiOffAndFallbackTests::test_ai_off_creates_no_provider_and_makes_no_network_call`):
- `AI_QA_AI_ENABLED=""` -> `AIUserGuideConfig.from_env().enabled is False`, `generator._provider is None`
- `patch.object(guide_module, "create_provider", side_effect=AssertionError(...))` -> **tidak pernah terpanggil** (`assert_not_called`)
- `patch("urllib.request.urlopen", side_effect=AssertionError(...))` -> **tidak pernah terpanggil** (`assert_not_called`)
- Hasil dokumen tetap terbuat, `ai_available=False`, status `NEEDS_REVIEW`.

Tidak ada instalasi Ollama, tidak ada panggilan OpenRouter hidup, tidak ada permintaan jaringan apa pun selama test (provider digantikan fake/synthetic).

---

## 7. NEEDS_REVIEW Proof - VERIFIED

- Kode: `create_document(..., status="NEEDS_REVIEW")` dan `create_version(..., status="NEEDS_REVIEW")` **tanpa pengecualian**, termasuk fallback deterministik.
- Test yang mengassert:
  - `test_valid_generic_uat_creates_needs_review_draft` (deterministik) -> `NEEDS_REVIEW`, `approved_at is None`, `resolved_unverified == []`
  - `test_deterministic_fallback_document_is_needs_review` -> `NEEDS_REVIEW`
  - `test_ai_output_is_always_needs_review_and_marked_unverified` (AI mencoba `ai_requires_review=False` -> dipaksa True, `NEEDS_REVIEW`, `approved_at is None`)
  - `test_provider_error_timeout_and_invalid_response_fall_back` (3 subtest) -> selalu `NEEDS_REVIEW`
  - `test_versioning_is_append_only` -> v1 dan v2 sama-sama `NEEDS_REVIEW`
  - `test_approval_gate_requires_explicit_reviewer` -> `approve_document` melepas `ValueError` sebelum akui reviewer; akui dengan reviewer kosong ditolak; approval hanya setelah seluruh bagian diakui reviewer nyata
- Field generator `ai_requires_review: False` pada output deterministik dipertahankan (kontrak test lama), tetapi **dokumen selalu disimpan dengan `content["ai_requires_review"] = True` dan status `NEEDS_REVIEW`** - tidak ada auto-approval dan tidak ada penghapusan otomatis bagian unverified.

---

## 8. Evidence & Provenance Validation - VERIFIED

- Setiap record dari `list_evidence()` diverifikasi lewat `verify_evidence()` (existence + SHA-256); exception ditangani menjadi "unverified", tidak pernah "verified".
- Test:
  - `test_missing_evidence_marks_page_unverified` -> `evidence_total=0`, halaman ditandai unverified
  - `test_valid_evidence_is_reported_verified` -> `evidence_verified=[id]`, halaman tanpa bukti tetap unverified
  - `test_tampered_evidence_is_not_verified` (isi file diubah) -> `evidence_verified=[]`, id masuk `evidence_unverified`
  - `test_deleted_evidence_is_not_verified` (file dihapus) -> sama
- Provenance: `source_summary.report_files` hanya memuat laporan yang lolos validasi `project_id`; laporan lintas proyek masuk `rejected_report_files` dan tidak pernah jadi sumber (`test_report_of_another_project_is_rejected`, `test_foreign_report_only_is_blocked`).

## 9. Source Immutability - VERIFIED

`test_source_report_and_evidence_are_not_modified`: SHA-256 laporan sumber, file evidence, dan `evidence_index.json` diukur sebelum dan sesudah `create_user_guide_web_draft` -> **identik**. Tidak ada kode penulisan ke folder `reports/` atau `evidence/` di seluruh jalur baru.

## 10. Project / Client Isolation - VERIFIED

- `test_document_is_isolated_per_client_namespace`: dokumen di namespace `client_a` tidak terlihat dari legacy namespace maupun `client_b` (`get_document` lintas namespace melepas error).
- `test_source_report_is_namespace_scoped`: laporan legacy tidak bisa memberi makan draft klien; draft klien hanya membaca folder proyek di namespace kliennya (BLOCKED bila sumbernya kosong).
- Validasi `project_id` + `get_project` + `get_project_directory(project_id, client_id)` berjalan sebelum membaca laporan (fail-closed bila klien tidak aktif/terdaftar).

## 11. No Fabricated Content - VERIFIED

- `test_deterministic_content_contains_no_invented_urls_or_menus`: tidak ada string "Pilih menu"; setiap URL di `guide_content` ada di `source_pages`; setiap `pages_referenced` berasal dari laporan sumber.
- `test_ai_output_claims_are_covered_by_unverified_sections`: klaim AI apa pun selalu disertai catatan "dihasilkan AI ... belum diverifikasi reviewer" dan bagian unverified tetap tersimpan.
- Prompt AI kini melarang eksplisit mengarang nama menu/tombol/field/prosedur/hak akses/instruksi pengguna (§4).

---

## 12. Menu Integration (Menu 7 & Menu 18)

### Menu 7 (dokumentasi) - VERIFIED
- Opsi **"7. Buat draft User Guide Web (AI User Guide Generator)"` ditambahkan secara aditif; nomor opsi 1-6 tidak berubah sehingga input lama `["1","n","6"]` dan `["1","n","5","","6"]` tetap berfungsi (terbukti test lama + baru).
- Handler memanggil `create_user_guide_web_draft(active_project_id, client_id=active_client_id)`, menampilkan document_id, status, dan daftar bagian perlu ditinjau; kegagalan (mis. BLOCKED) dicetak `[INFO] ...` tanpa membuat dokumen.

### Menu 18 (AI Finding Analysis) - VERIFIED (3 defect pre-existing diperbaiki)

Defect yang terbukti (dijalankan dari **backup sebelum perubahan**):

```
PRE-FIX OUTPUT (backups/before_b7_3b_20261215_171450/agent.py):
[ERROR] AI Finding Analysis gagal:
Detail: cannot import name 'load_scanner_config' from 'core' (unknown location)
```

1. **Import rusak**: `from core import load_scanner_config` di dalam `ai_finding_analysis_menu` selalu melepas `ImportError` (tidak ada `core/__init__.py`); padahal import modul-level sudah ada di `agent.py:81`. -> import inner dihapus.
2. **Tipe argumen salah**: `analyze_findings_for_report(active_project_id, report)` menerima dict hasil `json.load`, sedangkan kontrak fungsi menerima `str|os.PathLike` (`isinstance({}, (str, os.PathLike)) -> False`, sehingga melepas `AIWorkflowError("report_outside_project")`). -> diganti `reports[0]` (path file) + `client_id=active_client_id`.
3. **Return hilang**: fungsi tidak punya `return`, sehingga `active_project_id` akan jadi `None` setelah menu 18. -> `return active_project_id` ditambahkan.

Bukti sesudah fix: `tests/test_b7_3b_ai_user_guide_integration.py::MenuRegressionTests::test_menu_18_runs_ai_finding_analysis` (return value == project aktif, analisis berjalan, output `AI OFF: ai_enabled=False, ai_used=False`) dan `test_menu_18_without_report_is_handled` -> **PASS**.

---

## 13. Test Results (aktual, tanpa klaim regresi palsu)

Runner: `.\.venv-scanner\Scripts\python.exe` (Python 3.14.10, pytest 9.2.0). DataRoot: temp/hanya patch - **tidak ada DataRoot produksi dan tidak ada data klien yang disentuh**.

### 13.1 Test baru B7-3B (targeted)

```
.\.venv-scanner\Scripts\python.exe -m pytest tests/test_b7_3b_ai_user_guide_integration.py --no-header -q
-> 26 passed, 3 subtests passed in 1.60s
```

Cakupan skenario TAHAP 3 (semua PASS):

| Skenario wajib | Test |
|---|---|
| Generic UAT tersedia | `UserGuideDraftEngineTests::test_valid_generic_uat_creates_needs_review_draft` |
| Generic UAT tidak tersedia (BLOCKED, tanpa dokumen) | `test_missing_source_report_is_blocked_and_creates_nothing` |
| Discovery kosong (BLOCKED) | `test_empty_discovery_is_blocked_and_creates_nothing` |
| Sumber unified_qa diterima | `test_unified_qa_discovery_is_accepted_as_source` |
| Laporan proyek lain ditolak | `test_report_of_another_project_is_rejected`, `test_foreign_report_only_is_blocked` |
| Evidence hilang | `test_missing_evidence_marks_page_unverified` |
| Evidence invalid/hash berubah | `test_tampered_evidence_is_not_verified` |
| Evidence dihapus | `test_deleted_evidence_is_not_verified` |
| Evidence valid terverifikasi | `test_valid_evidence_is_reported_verified` |
| AI OFF tanpa provider/jaringan | `test_ai_off_creates_no_provider_and_makes_no_network_call` |
| Fallback deterministik tetap NEEDS_REVIEW | `test_deterministic_fallback_document_is_needs_review` |
| Provider error/timeout/invalid response | `test_provider_error_timeout_and_invalid_response_fall_back` (3 subtest) |
| Output AI selalu NEEDS_REVIEW + ditandai unverified | `test_ai_output_is_always_needs_review_and_marked_unverified` |
| Tidak ada klaim AI tanpa bukti | `ContentTruthfulnessTests` (2 test) |
| Laporan/evidence tidak dimodifikasi | `test_source_report_and_evidence_are_not_modified` |
| Isolasi project/client | `test_document_is_isolated_per_client_namespace`, `test_source_report_is_namespace_scoped` |
| Append-only versioning | `test_versioning_is_append_only` |
| Approval gate | `test_approval_gate_requires_explicit_reviewer` |
| Menu 7 tetap berfungsi | `MenuRegressionTests` (3 test: opsi lama, opsi baru, BLOCKED) |
| Menu 18 tetap berfungsi | `MenuRegressionTests` (2 test) |

### 13.2 Regresi targeted (file terkait)

| Perintah (ringkas) | Hasil |
|---|---|
| `pytest tests/test_ai_user_guide_generator.py tests/test_b7_0_prerequisite_repair.py tests/test_documentation_generator.py tests/test_document_manager.py` | **48 passed** in 2.08s |
| `pytest tests/test_b7_1_ai_off_contract.py tests/test_b2_5_document_viewer_path_safety.py tests/test_agent_menu_and_restriction.py tests/test_evidence_manager.py` | **94 passed, 9 subtests passed** in 3.99s |
| `pytest tests/test_ai_provider.py tests/test_ai_integration_manager.py tests/test_ai_finding_explainer.py tests/test_report_manager.py tests/test_project_manager.py tests/test_documentation_generator.py` | **79 passed, 14 subtests passed** in 1.31s |

Total targeted: **247 test PASS + 26 subtests** (26 baru + 221 regresi).

### 13.3 Full suite

**(a) Official isolated runner (runner resmi proyek):**

```
.\.venv-scanner\Scripts\python.exe tools\run_tests_isolated.py
-> Ran 1091 tests in 130.141s
-> OK (skipped=1)
```

**VERIFIED - seluruh suite resmi hijau**, termasuk 26 test B7-3B, test menu 7/18, `test_b2_5_document_viewer_path_safety` (OFFICE-10), dan `test_isolated_runner`.

**(b) Ad-hoc full run dengan `pytest tests/` (di luar runner resmi):**

```
AI_QA_TEST_RUNNER_ACTIVE=1 AI_QA_DATA_DIR=C:\tmp\ai_qa_runner_b73b pytest tests/ -q
-> 6 failed, 1093 passed, 1 skipped, 166 subtests passed in 143.52s
```

Klasifikasi 6 kegagalan (semua **bukan regresi B7-3B**):

| # | Test | Klasifikasi | Bukti |
|---|---|---|---|
| 1 | `test_isolated_runner::test_runner_isolated_dataroot` | **Environment artifact** ad-hoc run | Test ini mensyaratkan marker `runner_marker.txt` yang hanya dibuat `tools/run_tests_isolated.py`; pada ad-hoc run env `AI_QA_TEST_RUNNER_ACTIVE=1` diset manual. Lolos pada runner resmi (§13.3a). |
| 2-6 | `test_manual_browser_session` (5 test pytest-only) | **Defect pre-existing OUT-OF-SCOPE - dilaporkan, TIDAK diperbaiki** | Lihat §15. |

Catatan collector: `tools/run_tests_isolated.py` memakai `unittest discover`; kelas gaya pytest di `tests/test_manual_browser_session.py` (bukan `unittest.TestCase`) tidak dikumpulkannya, sehingga 5 kegagalan tersebut tidak muncul di runner resmi. Ad-hoc `pytest` mengumpulkannya sehingga terlihat gagal.

---

## 14. OFFICE-10 Hash Verification - VERIFIED

| File | Hash sebelum B7-3A/B7-3B | Hash sesudah B7-3B |
|---|---|---|
| `core/document_viewer.py` | `71230de7a9f76f26eac55812744bb488c8773a22af6a37b5170ac8d72780faf2` | **sama (tidak berubah)** |
| `tests/test_b2_5_document_viewer_path_safety.py` | `71976b010027e862a368bec13e543af611fe4d5d3afe7bf757c7f64168d42e65` | **sama (tidak berubah)** |

---

## 15. Out-of-Scope Defects (dilaporkan, tidak diperbaiki tanpa izin)

**D-1 (FIXED, dalam scope): Menu 18 selalu gagal** - 3 defect di `agent.py::ai_finding_analysis_menu` (import rusak, tipe argumen salah, return hilang). Diperbaiki karena kriteria penerimaan B7-3B mensyaratkan "menu 18 tetap berfungsi". Bukti pre-fix di §12.

**D-2 (REPORTED, di luar scope - TIDAK disentuh): Validasi profile browser terbalik di `core/test_execution_engine.py:899-905`.**

```python
try:
    profile_path.resolve().relative_to(APP_ROOT.resolve())
except ValueError:
    raise ValueError("Browser profile tidak boleh berada di repository.")
```

Logika ini melepas "tidak boleh berada di repository" justru ketika profile berada **di luar** repo (kebalikan dari komentar fungsi dan dari ekspektasi test). Akibatnya 5 test `tests/test_manual_browser_session.py` gagal pada ad-hoc pytest run:

- `test_profile_outside_repo_allowed` -> `ValueError: '...Temp...\browser_profile' is not in the subpath of 'C:\Users\rbz-01-pc\Projects\AI-QA-Assistant'` lalu "Browser profile tidak boleh berada di repository."
- `test_profile_inside_repo_rejected_before_mkdir` -> validasi tidak melepas error, lalu browser sungguhan diluncurkan dan `Page.goto: net::ERR_FAILED at http://127.0.0.1:8000/` (tidak ada server lokal).
- `test_guard_installed_and_shutdown_called`, `test_session_parameters`, `test_validation_before_mkdir` -> `ValueError` sama untuk `C:/tmp/browser_profile`.

Klasifikasi pre-existing: `core/test_execution_engine.py` **tidak dimodifikasi** (tidak ada di `git status`), test tersebut tidak mengimpor modul yang diubah B7-3B (diperiksa: tidak ada `import agent`/`ai_user_guide`/`documentation_generator`), dan mekanisme kegagalan ada di kode yang tidak disentuh. Perbaikannya memerlukan keputusan user (mengubah kontrak keamanan path + kemungkinan test lain) - **tidak dilakukan di checkpoint ini**.

---

## 16. Compliance with Fixed User Decisions

| Keputusan | Status |
|---|---|
| User Guide Web menghasilkan dokumen nyata | **VERIFIED** (menu 7 opsi 7 + API `create_user_guide_web_draft`) |
| Dokumen awal selalu `NEEDS_REVIEW`, termasuk fallback deterministik | **VERIFIED** (§7) |
| AI OFF/offline default | **VERIFIED** (§6) |
| Ollama lokal ditunda | **VERIFIED** (tidak ada instalasi/panggilan) |
| OpenRouter hanya data sintetis + izin eksplisit | **VERIFIED** (tidak ada panggilan provider hidup sama sekali di test) |
| Data klien tidak pernah dikirim ke provider cloud | **VERIFIED** (AI OFF + tidak ada panggilan jaringan) |
| Tidak pernah auto-approve | **VERIFIED** (approval gate test) |
| Tidak ada dependensi baru | **VERIFIED** (hanya stdlib + modul proyek yang sudah ada) |
| OFFICE-10 tidak diubah | **VERIFIED** (§14) |
| `modules/ai_workflow.py` / skema B7-2 tidak diubah | **VERIFIED** (file tidak disentuh) |

---

## 17. Status Akhir

| Area | Status |
|---|---|
| TAHAP 1 baseline Git + backup | **VERIFIED** |
| TAHAP 2 implementasi integrasi | **VERIFIED** |
| TAHAP 3 test tertulis (26 test + 3 subtest) | **VERIFIED - PASS** |
| Regresi targeted (221 test + 26 subtest) | **VERIFIED - PASS** |
| Full suite runner resmi (1091 test) | **VERIFIED - OK (skipped=1)** |
| Full suite ad-hoc pytest (6 gagal) | **REPORTED** - 1 environment artifact, 5 pre-existing out-of-scope (§15 D-2) |
| OFFICE-10 hash | **VERIFIED** |
| Defect menu 18 | **VERIFIED** (diperbaiki + test) |
| Defect profile check `test_execution_engine` | **REPORTED** (tidak diperbaiki, menunggu keputusan user) |

**Kesimpulan B7-3B: PASS** dengan 1 defect out-of-scope yang dilaporkan (D-2). Checkpoint selanjutnya (B7-3C/B7-4) **belum dimulai** sesuai instruksi.

---

## 18. Limitations / Unknown

1. Jalur AI ON diuji hanya dengan provider palsu/sintetis; perilaku provider hidup (Ollama/OpenRouter) **UNKNOWN** dan sengaja tidak diuji (batasan tugas).
2. `test_manual_browser_session` tidak pernah berjalan pada checkpoint B8 sebelumnya (pytest tidak terinstal saat itu); status historisnya sebelum B7-3B **UNKNOWN**, namun bukti mekanistik §15 menunjukkan kegagalan berasal dari kode yang tidak dimodifikasi.
3. Menu 7 opsi 7 hanya menampilkan draft + daftar bagian perlu ditinjau; alur akui/approval tetap lewat opsi 5 yang sudah ada (tidak ada UI baru untuk approval).
4. Field `ai_requires_review` pada *content generator* deterministik tetap `False` (kontrak test lama) - jaminan review dokumen sepenuhnya ditentukan oleh status `NEEDS_REVIEW` dan `content["ai_requires_review"]=True` saat penyimpanan.
5. Tidak ada klaim "full regression hijau via pytest"; angka resmi yang dipakai adalah runner resmi (§13.3a) dengan kegagalan ad-hoc pytest diklasifikasi terbuka (§13.3b).
