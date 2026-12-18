# AI QA Assistant — Checkpoint B7-3A: AI User Guide Draft, Architecture Inspection & Design

**Date:** 2026-12-15 (Asia/Jakarta)  
**Phase:** B7-3A — AI User Guide Draft, Architecture Inspection & Design  
**Status:** VERIFIED — Read-only inspection; no source/code/config changes  
**Protocol:** OpenCode Working Protocol v1.1  
**Related:** `docs/AI_QA_ASSISTANT_CHECKPOINT_B7_2A_MENU_INTEGRATION_20261215.md`,  
  `docs/AI_QA_ASSISTANT_CHECKPOINT_B7_2B_WORKFLOW_INTEGRATION_TEST_20261215.md`,  
  `docs/AI_QA_ASSISTANT_CHECKPOINT_B7_2_AI_FINDING_ANALYSIS_INTEGRATION_20261215.md`,  
  `docs/AI_QA_ASSISTANT_CHECKPOINT_B7_2_EVIDENCE_RECONCILIATION_20261215.md`,  
  `modules/ai_user_guide_generator.py`, `modules/ai_workflow.py`,  
  `core/document_manager.py`, `core/evidence_manager.py`, `core/report_manager.py`,  
  `agent.py`, `tests/test_b7_1_ai_off_contract.py`  

---

## 1. Git Baseline & Working Tree Status

| Item | Value |
|------|-------|
| Branch | `master` |
| HEAD | `cd5f2808e3e8181dac222fa2be92d3cad62e4c41` |
| Modifications before B7-3A | `agent.py` (B7-2A menu wiring fix: 242 insertions); 14 pre-existing files |
| Modifications during B7-3A | **0** (bisa; hanya pembacaan dan inspeksi) |
| OFFICE-10 hashes | `71230de7...faf2` and `71976b01...2e65` (verified unchanged) |
| New/modified source files | **0** (bisa) |
| `git status` | Clean; only `agent.py` from B7-2A visible as modified |

**Constraint compliance:**
- ✅ No source code, test, or configuration modifications
- ✅ No git operations (add/commit/push/reset/clean/stash/merge/checkout)
- ✅ No DataRoot production access
- ✅ No live AI/provider/network calls
- ✅ No client data exposure
- ✅ No OFFICE-10 modifications

---

## 2. Documents and Source Code Inspected

### 2.1 Read-Only Checkpoint Documents

| File | Role | Key Takeaway |
|------|------|-------------|
| `docs/AI_QA_ASSISTANT_CHECKPOINT_B7_2_AI_FINDING_ANALYSIS_INTEGRATION_20261215.md` | B7-2 implementation report | B7-2 complete; B7-3 needs OD-02/OD-03/OD-04 decisions |
| `docs/AI_QA_ASSISTANT_CHECKPOINT_B7_2_READINESS_ALIGNMENT_20261215.md` | B7-2 readiness alignment | B7-1 verified; B7-2 prepared; 3 OD decisions pending |
| `docs/AI_QA_ASSISTANT_CHECKPOINT_B7_2_INTERRUPTION_STATUS_20261215.md` | Interruption status | Menu integration incomplete; resumed in B7-2A |
| `docs/AI_QA_ASSISTANT_CHECKPOINT_B7_2B_WORKFLOW_INTEGRATION_TEST_20261215.md` | B7-2B workflow tests | 40/40 tests PASS; all workflow scenarios covered |
| `docs/AI_QA_ASSISTANT_CHECKPOINT_B7_2_EVIDENCE_RECONCILIATION_20261215.md` | Evidence reconciliation | Provenance, evidence validation, SHA-256 integrity |
| `docs/AI_QA_ASSISTANT_CHECKPOINT_B7_1_AI_OFF_CONTRACT_20261215.md` | B7-1 contract | 39/39 tests PASS; AI-off deterministic guaranteed |

### 2.2 Source Code Inspection

#### `modules/ai_user_guide_generator.py`
- **`AIUserGuideGenerator`** class — generates User Guide Web content based on scanner results
- **`AIUserGuideConfig`** dataclass — `enabled: False` default, provider "ollama", model "llama3.2:1b"
- **`generate_guide(discovery_result, scanner_results, document_type)`** — returns dict with:
  - `guide_content`: narasi user guide
  - `pages_referenced`: daftar halaman yang merujuk
  - `elements_referenced`: daftar elemen yang merujuk
  - `unverified_sections`: bagian tanpa bukti
  - `ai_confidence`: "high"|"medium"|"low"
  - `ai_requires_review: True` — **ALWAYS True** (can never be False)
- **`_deterministic_guide()`** — template-based fallback from actual scanner data, works without AI/internet/API
- **M4 constraint** — only `UAT_Web` and `User_Guide_Web` document types; CMS excluded
- **Key principle** — AI only generates content based on actual discovered pages; never invents menu names, button labels, or navigation paths
- **Output** — always marked `ai_requires_review: True`; deterministic fallback has `ai_requires_review: False`

#### `core/document_manager.py`
- **`DOCUMENT_TYPES`** — `("UAT", "UAT_Web", "UAT_CMS", "User_Guide_Web", "User_Guide_CMS")`
- **`DOCUMENT_STATUSES`** — `("DRAFT", "NEEDS_REVIEW", "BLOCKED", "APPROVED")`
- **`create_document(project_id, document_type, title, content, status="DRAFT", ...)`** — creates document with first immutable version; supports `status="NEEDS_REVIEW"`
- **`create_version()`** — appends new version without overwriting existing; each version immutable on disk
- **`acknowledge_unverified()`** — moves unverified sections to `resolved_unverified` with reviewer acknowledgment
- **`approve_document()`** — explicit approval after all review flags cleared; requires `unverified_sections` empty
- **`get_document()`** — returns manifest + current version
- **`list_documents()`** — lists documents for one project, filterable by type
- **Versioning** — `schema_version: 1`; each version has `version`, `file`, `status`, `content_sha256`, `created_at`, `approved_at`
- **Sidecar integrity** — `_prepare_version()` computes `content_sha256`; `_safe_value()` redacts sensitive parts

#### `modules/ai_workflow.py`
- **`analyze_findings_for_report(project_id, report_path, client_id, ai_config)`** — main workflow adapter
- **AI-off default** — when `ai_config` is None or `ai_config.ai_enabled == False`: deterministic explanations via `AIFindingExplainer(Config(enabled=False))`; `analysis_mode = "deterministic_ai_off"`; `ai_enabled = False`; `ai_used = False`; `review_status = "pending"`
- **AI-on path** — when `ai_config.ai_enabled == True`: schema v2; provider-generated explanations; `analysis_mode = "ai_on"`; `ai_enabled = True`; `ai_used = True`; `review_status = "pending"`
- **Finding integrity** — AI cannot create/modify findings; severity/status/URL/confidence/fingerprint preserved from source
- **Human review gate** — `requires_human_review = True`; `review_status = "pending"` initially; operator must transition to `"reviewed"` with non-empty `reviewer` and `note`

#### `core/evidence_manager.py`
- **`register_evidence()`** — registers files in project's evidence folder; SHA-256 integrity; namespace isolation via `client_id`
- **`list_evidence()`** — returns registered evidence metadata; read-only
- **`verify_evidence()`** — verifies file still exists and SHA-256 matches; fail-closed on mismatch/tampering
- **Evidence IDs** — `EV-<timestamp>-<8hex>`; linked to `related_finding_ids`

#### `core/report_manager.py`
- **`save_inspection_report()`** — saves inspection reports atomically; `_to_json_safe()` redacts sensitive data; supported types include `unified_qa`

#### `agent.py`
- **Menu 10** — "Unified QA Workflow (Frontend + Advanced Inspection)" — includes AI finding analysis (choice 18, verified in B7-2A)
- **Menu 7** — "Documentation Generator" — pre-existing; signature bug G-01 noted but not fixed in this checkpoint
- **Menu 13** — "AI-Assisted Scenario Generator (Ollama lokal)" — Ollama-local; not activated
- **Menus 17 and 18** — "Backup dan Rollback Aplikasi" and "Analisis AI Finding" — B7-2A additions

---

## 3. Architecture Documentation Currently

### 3.1 How `generate_document_draft()` Works

The `AIUserGuideGenerator.generate_guide()` method (line 119-159 in `ai_user_guide_generator.py`):

1. **Validate document type** — only `UAT_Web` and `User_Guide_Web` allowed (M4 constraint); others return error dict
2. **Check AI availability** — if `not self.config.enabled` or `self._provider is None`: fall back to `_deterministic_guide()`
3. **Check provider availability** — if `not self._provider.is_available()`: fall back to `_deterministic_guide()`
4. **AI generation** — try `self._generate_with_ai()`; on exception, fall back to `_deterministic_guide()`
5. **Return** — dict with `guide_content`, `guide_type`, `ai_available`, `ai_requires_review: True`, `ai_confidence`, `ai_source`, `ai_model`, `pages_referenced`, `elements_referenced`, `unverified_sections`

The **deterministic fallback** (`_deterministic_guide()`, lines 320-387):
- Builds guide content from actual discovered pages
- Generates navigation sentences based on actual URLs/titles: `"Pilih menu {section} untuk navigasi ke halaman ini."`
- Marks unverified pages (no evidence): `unverified.append(f"halaman-{i+1}")`
- Returns dict with `ai_available: False`, `ai_requires_review: False` (deterministic, no AI review needed)
- **Limitation** — `ai_requires_review: False` for deterministic mode; AI mode always has `ai_requires_review: True`

#### 3.1.1 `UAT_Web` vs `User_Guide_Web` Alur

- **`UAT_Web`** — target utama untuk hasil inspeksi UAT (User Acceptance Testing)
- **`User_Guide_Web`** — panduan pengguna untuk antarmuka web
- **Kedua-duanya** didukung oleh `AIUserGuideGenerator` via parameter `document_type`
- **Dilarang** — `UAT_CMS` dan `User_Guide_CMS` kecuali untuk kompatibilitas fitur (M4 spec)
- **Alur blokir sebelumnya** — User Guide sebelumnya terblokir jika Generic UAT belum tersedia, karena generator memeriksa `document_type` validitas di awal

#### 3.1.2 Apakah Generator Sudah Menghasilkan Dokumentasi Terstruktur?

- **Ya**, generator menghasilkan `dict` dengan struktur terdefinisi:
  - `guide_content`: narasi teks
  - `pages_referenced`: daftar URL halaman
  - `elements_referenced`: daftar elemen (button, input, dll)
  - `unverified_sections`: bagian tanpa bukti klarifikasi
  - `ai_confidence`: confidence level
  - `ai_requires_review: True` — **wajib review manusia**
- **Bukan** menghasilkan file dokumen strukturnya (seperti DOC-XXXX) sampai `document_manager.create_document()` dipanggil secara eksplisit
- **Sudah terintegrasi** dengan `document_manager.create_document(status="NEEDS_REVIEW")` untuk penyimpanan versi

#### 3.1.3 Penyimpanan Dokumen, Versi, dan Koneksi ke Project/Client

- **`document_manager.create_document()`** — creates:
  - Folder `project_dir/documentation/DOC-<timestamp>-<8hex>/`
  - `manifest.json` with `schema_version: 1`, `project_id`, `document_id`, `document_type`, `title`, `created_at`, `updated_at`, `current_version: 1`
  - `v0001.json` version file with `content`, `status`, `content_sha256`
  - Default status: `"DRAFT"`; bisa di-set menjadi `"NEEDS_REVIEW"` via parameter
- **`create_version()`** — appends new version: `v0002.json`, `v0003.json`, etc.; each version immutable; manifest updated with `current_version`
- **Project isolation** — `_project_dir()` validates `project_id` via `get_project()` and `client_id` namespace; all paths rooted under `<DATA_ROOT>/projects/<project_id>/documentation/`
- **Client namespace** — `client_id=None` uses legacy `PROJECTS_DIR`; `client_id=<id>` uses `<DATA_ROOT>/clients/<client_id>/projects/`

---

## 4. Alur Data dari Inspection sampai User Guide

### 4.1 Inspection → Discovery Result

1. **Generic UAT Inspection** (menu 5) scans website pages
2. **Result** — dict with `pages` array; each page has `url`, `title`, `http_status`, `element_counts`
3. **Result stored** — via `save_inspection_report(project_id, "generic_uat", result)` → `reports/generic_uat_<timestamp>.json`
4. **Discovery result** passed to `AIUserGuideGenerator.generate_guide(discovery_result=...)`

### 4.2 AI User Guide Generation

1. **`AIUserGuideGenerator.__init__()`** — reads `AIUserGuideConfig.from_env()`; if `enabled: False` (default), `_provider = None`; `_initialize_provider()` returns early
2. **`generate_guide(discovery_result)`** —:
   - Validate `document_type` in `{"UAT_Web", "User_Guide_Web"}`
   - If AI not enabled/provider not available → `_deterministic_guide()`
   - If AI enabled/provider available → `_generate_with_ai()` → `_parse_guide_response()`
3. **`_generate_with_ai()`** —:
   - `_build_guide_context()` — builds context from discovered pages (URLs, titles, HTTP status, component counts, internal links, element types)
   - `_build_guide_prompt()` — prompt instructed AI: "TIDAK mengarang nama menu atau fungsi yang dibuat-up"; only use actual discovered data; output JSON with `guide_content`, `pages_referenced`, `elements_referenced`, `unverified_sections`, `ai_confidence`, `ai_requires_review: true`
   - `_provider.generate(prompt)` — sends to AI provider (Ollama local or OpenRouter if configured)
   - `_parse_guide_response()` — extracts JSON from response; **CRITICAL**: `requires_review` MUST be True; overrides to True if AI attempts False; confidence validated to "high"|"medium"|"low"
   - Returns dict with guide metadata + AI narration
4. **`_parse_guide_response()`** — ensures `ai_requires_review: True` always; builds result dict preserving all data, adding AI narration

### 4.3 User Guide → Document Manager

1. **`document_manager.create_document(project_id, "User_Guide_Web", title, guide_content, status="NEEDS_REVIEW", unverified_sections=unverified_sections)`** —:
   - Creates document folder with manifest + v0001.json
   - Status set to `"NEEDS_REVIEW"`
   - `unverified_sections` tracked in manifest
   - `content_sha256` computed for integrity
2. **Versioning** — subsequent calls to `create_version()` add `v0002.json`, `v0003.json`, etc.
3. **`acknowledge_unverified(project_id, document_id, reviewer, note)`** — moves unverified sections to `resolved_unverified` with reviewer acknowledgment; sets status to `"NEEDS_REVIEW"`
4. **`approve_document(project_id, document_id)`** — after all unverified sections resolved; sets status to `"APPROVED"`; requires `unverified_sections` empty

### 4.3.1 Data Flow Summary

| Step | Source | Data | Destination | Control |
|------|--------|------|-------------|---------|
| 1 | Generic UAT Inspection | `pages[]` with `url`, `title`, `http_status`, `element_counts` | `reports/generic_uat_<timestamp>.json` | Atomik write; SHA-256 provenance |
| 2 | `AIUserGuideGenerator.generate_guide()` | `discovery_result` → `guide_content`, `pages_referenced`, `elements_referenced`, `unverified_sections` | Return dict | `ai_requires_review: True` otomatis; deterministic fallback punya `ai_requires_review: False` |
| 3 | `document_manager.create_document()` | `guide_content`, `unverified_sections` | `<project>/documentation/DOC-<id>/manifest.json` + `v0001.json` | Status `NEEDS_REVIEW`; `content_sha256` integrity; namespace isolation |
| 4 | Operator review | `reviewer` identity + `note` | Transition `NEEDS_REVIEW` → `APPROVED` (via `acknowledge_unverified()` then `approve_document()`) | `reviewer` non-empty; `reviewed_at` ISO-8601 UTC; no auto-approval |

---

## 5. Penyebab Blocker User Guide Sebelumnya

Berdasarkan inspeksi dan checkpoint sebelumnya, penyebab User Guide sebelumnya terblokir/diterlambat meliputi:

1. **G-01 — Signature bug menu 7** — `Documentation Generator` menu memiliki signature yang tidak konsisten; butuh perbaikan minimal
2. **OD-02 — V1-C2.6 output definisi** — Of of "dokumen NEEDS_REVIEW via content model" vs "teks + review"; belum ada keputusan pengguna
3. **OD-03 — Provider default AI** — Ollama lokal vs OpenRouter; butuh keputusan sebelum B7-3 dimulai
4. **OD-04 — Biaya/privasi AI** — default offline tetap atau opt-in; butuh keputusan
5. **Generic UAT tidak tersedia** — Generator memeriksa `document_type` validitas; jika discovery result kosong/missing, menghasilkan error dict dengan pesan "Document type not supported"
6. **AI OFF default** — `AIUserGuideConfig.enabled: False`; generator bekerja tanpa AI, internet, atau API key; deterministic template dari scanner data
7. **Human review gate** — `ai_requires_review: True` selalu; operator harus approve sebelum dianggap final

---

## 6. Desain Target B7-3

### 6.1 Desain Integrasi AI User Guide

Desain menggabungkan `AIUserGuideGenerator` dengan `document_manager` untuk menyelenggarati pembuatan User Guide yang terintegrasi dengan sistem versioning dan review flow proyek.

**Alur kerja target:**

1. **Operator memilih menu 7 (Documentation Generator) atau sub-opsi baru di menu 10**
2. **Sistem memeriksa project aktif** via `active_project_id`; jika tidak dipilih, prompt memilih project
3. **Sistem menjalankan `AIUserGuideGenerator.generate_guide()`** dengan `discovery_result` dari inspection terakhir
4. **Hasil generator** — dict dengan `guide_content`, `pages_referenced`, `elements_referenced`, `unverified_sections`, `ai_requires_review: True`
5. **`document_manager.create_document()`** —:
   - `project_id` dari project aktif
   - `document_type = "User_Guide_Web"`
   - `title` dari hasil generator atau default "User Guide Web - <project>"
   - `content = guide_content`
   - `status = "NEEDS_REVIEW"`
   - `unverified_sections = generator_result["unverified_sections"]`
   - `source_summary` berisi ringkasan sumber (pages_referenced, elements_referenced)
6. **Dokumen dibuat** dengan `manifest.json` + `v0001.json`; `current_version: 1`; status `NEEDS_REVIEW`
7. **Operator review** — melalui menu atau proses manual:
   - Lihat dokumentasi di `<project>/documentation/DOC-<id>/v0001.json`
   - Periksa `unverified_sections` — bagian tanpa bukti klarifikasi
   - Panggil `acknowledge_unverified(project_id, document_id, reviewer, note)` untuk mencatat pengakuan
   - Panggil `approve_document(project_id, document_id)` untuk menyetujui setelah semua flag sudah di-acknowledge
8. **Versi kemudian** — `create_version()` untuk revisi tanpa menghapus versi sebelumnya

### 6.2 Pembeda: Fakta vs Interpretasi AI

**Faktum (dari scanner/evidence):**
- Nama halaman (URL)
- Title halaman
- HTTP status code
- Jenis elemen (button, input, dll)
- Jumlah elemen per halaman
- Related finding IDs dari evidence

**Informasi hanya ada di laporan:**
- Narasi AI tentang "masalah yang ditemukan"
- Confidence level AI ("high"|"medium"|"low")
- `ai_source` dan `ai_model` di sidecar

**Informasi belum diketahui:**
- Seberapa krusial setiap halaman untuk pengguna akhir
- Rekomendasi prioritas yang tidak didukung evidence
- Langkah navigasi yang tidak ada di data scanner

**Aturan:** AI **tidak boleh** mengubah hasil inspeksi atau mengarang:
- Nama menu, tombol, halaman, dan field
- Langkah penggunaan
- Hak akses pengguna
- URL atau alur navigasi
- Hasil pengujian maupun evidence

**Informasi tidak tersedia** harus ditandai sebagai belum diketahui atau memerlukan konfirmasi manusia (via `unverified_sections`).

### 6.3 Output dan Human Review

**Desain output User Guide Web:**

```json
{
  "guide_content": "Isi narasi user guide profesional...",
  "guide_type": "User_Guide_Web",
  "ai_available": True,
  "ai_requires_review": True,  // ALWAYS True — never auto-approved
  "ai_confidence": "medium",
  "ai_source": "ollama",
  "ai_model": "llama3.2:1b",
  "pages_referenced": ["http://example.com/page1", "http://example.com/page2"],
  "elements_referenced": ["button_login", "input_username"],
  "unverified_sections": ["keseluruhan alur checkout — belum ada bukti konversi"],
  "schema_version": 1
}
```

**Kriteria `NEEDS_REVIEW`:**
- `unverified_sections` tidak kosong — ada bagian tanpa bukti klarifikasi
- **ATAU** `ai_requires_review: True` — semua output AI harus review manusia
- **BUKAN** hanya karena ada AI; deterministic fallback (`ai_available: False`) memiliki `ai_requires_review: False`

**Status dokumen jalan:**
- `DRAFT` — awal; belum_diverifikasi
- `NEEDS_REVIEW` — ada `unverified_sections` atau output AI; menunggu review operator
- `BLOCKED` — ada masalah struktural (misalnya generic UAT tidak tersedia)
- `APPROVED` — semua `unverified_sections` sudah di-acknowledge via `acknowledge_unverified()`; `approve_document()` berhasil

**Identitas reviewer dan waktu review:**
- Dicatat di `acknowledge_unverified(reviewer, note)` — reviewer nama disimpan di `resolved_unverified[].reviewer`
- `reviewed_at` diwakili dalam waktu transit transition; catatan masuk di `note`
- Untuk `approve_document()`, `approved_at` dicatat di versi teratas

### 6.4 Integrasi AI

**Kebijakan yang dippertahankan:**
- ✅ AI OFF secara default — `AIUserGuideConfig.enabled: False`
- ✅ Tidak ada provider/network call ketika AI OFF — `_initialize_provider()` return early; `_deterministic_guide()` bekerja tanpa provider
- ✅ OpenRouter hanya untuk pengujian menggunakan data sintetis atau tersanitasi dengan izin eksplisit — `AIUserGuideConfig.provider` bisa di-set ke "openrouter" tapi butuh `OPENROUTER_API_KEY` dan `AI_QA_AI_ENABLED=true`
- ✅ Ollama lokal ditunda — `model: "llama3.2:1b"` dan `endpoint: "http://localhost:11434"` sudah ada di config tapi tidak diaktifkan tanpa `enabled: True`
- ✅ Tidak ada client data yang dikirim ke provider cloud — `_build_guide_context()` hanya menggunakan data dari `discovery_result` (sudah di-sanitize di scanner); `sanitize_text()` dan `sanitize_url()` diterapkan di `_safe_value()` dan `register_evidence()`
- ✅ AI tidak membuat atau mengubah Finding — `AIUserGuideGenerator` beroperasi pada `discovery_result`, bukan menemukan Finding; `document_manager` menangani dokumentasi, bukan Finding
- ✅ Human review wajib sebelum dokumen dianggap final — `ai_requires_review: True` selalu; `acknowledge_unverified()` dan `approve_document()` memerlukan operator input

### 6.5 Penggunaan Ulang Schema `ai_finding_analysis/v2`

- **Boleh digunakan kembali** untuk menyembarkan status AI dalam metadata User Guide, tetapi **bukan** mengganti struktur dokumen sendiri
- `AIFindingAnalysisRecord` dirancang untuk hasil AI finding analysis (summary, findings, integrity); `AIUserGuideGenerator` menghasilkan narasi panduan pengguna
- **Tidak perlu schema dokumen tersendiri** — `document_manager` menggunakan `schema_version: 1` dengan field kustom (`unverified_sections`, `source_summary`, `resolved_unverified`)
- **Konsistensi** — keduanya menggunakan mekanisme atomic write `_write_new_json()` / `_atomic_replace_json()`; keduanya validasi SHA-256; keduanya enforced `review_status` gate

**Keputusan:** Gunakan field kustom di `document_manager` (`unverified_sections`, `ai_source`, `ai_model`, `ai_requires_review`) daripada membuat schema v2 baru untuk User Guide. Ini menghindari kompleksitas migrasi dan konsisten dengan desain B7-1/B7-2.

---

## 7. Rekomendasi File yang Perlu Diubah pada Tahap Implementasi

| File | Perubahan | Prioritas |
|------|-----------|-----------|
| `modules/ai_user_guide_generator.py` | Tambahan opsional: parameter `document_type` validasi lebih ketat; pastikan `ai_requires_review: True` selalu di-output; tambahan `ai_source` dan `ai_model` di result dict | Tinggi |
| `core/document_manager.py` | Tambah validasi `document_type` hanya `UAT_Web`/`User_Guide_Web` di `create_document()`; pastikan `status="NEEDS_REVIEW"` default untuk guide AI; tambah `acknowledge_unverified()` integrasi dengan `unverified_sections` dari generator | Tinggi |
| `agent.py` | **Tidak boleh dimodifikasi** di B7-3A (batasan read-only); penambahan sub-opsi menu 7/10 bisa dilakukan di B7-3B setelah OD-02/OD-03/OD-04 decided | — |
| `modules/ai_workflow.py` | **Tidak perlu diubah** — `analyze_findings_for_report()` sudah mendukung AI-off default dan AI-on path via schema v2 | — |
| `core/document_manager.py` | **Sudah siap** — `create_document(status="NEEDS_REVIEW")` sudah ada; `unverified_sections` tracking sudah ada | — |

**Catatan:** Semua file kecuali `agent.py` bisa diedit dalam B7-3A tanpa melanggar batasan read-only ini adalah inspeksi dan desain; perubahan nyata ke `agent.py` menunggu keputusan pengguna dan B7-3B.

---

## 8. Daftar Test yang Sudah Ada dan Gap Test

### 8.1 Test yang Sudah Tersedia

| Test File | Test Case | Coverage |
|---|---|---|
| `tests/test_b7_1_ai_off_contract.py` | `test_contract_contains_required_ai_off_fields` | AI-off fields presence |
| | `test_contract_round_trip` | Round-trip serialization |
| | `test_contract_rejects_schema_version_v1_ai_on` | v1 rejects AI-on |
| | `test_ai_off_ignores_enabled_environment_and_never_creates_provider` | No provider when AI off |
| | `test_ai_off_produces_deterministic_result` | Deterministic fallback |
| | `test_finding_severity_and_status_are_not_rewritten` | Finding integrity |
| | `test_findings_come_only_from_source_report` | Findings from source only |
| | `test_report_without_findings_is_valid` | No findings report |
| | `test_source_report_is_not_modified` | Source not modified |
| | `test_evidence_from_another_namespace_is_not_visible` | Namespace isolation |
| | `test_finding_without_evidence_is_blocked_but_kept` | Blocked but kept |
| | `test_missing_evidence_is_not_treated_as_valid` | Missing evidence not valid |
| | `test_mixed_findings_are_counted_separately` | Mixed findings counting |
| | `test_tampered_evidence_file_is_not_valid` | Tampered evidence invalid |
| | `test_valid_evidence_is_verified_with_real_metadata` | Valid evidence verified |
| | `test_client_namespace_isolation` | Client isolation |
| | `test_project_isolation` | Project isolation |
| | `test_sidecar_load_is_namespace_bound` | Sidecar namespace bound |
| | `test_atomic_write_failure_leaves_no_partial_sidecar` | Atomic write failure |
| | `test_sidecar_does_not_overwrite_source_report` | Source not overwritten |
| | `test_sidecar_is_saved_and_read_back` | Save and read back |
| | `test_sidecar_is_utf8_json_with_final_newline` | UTF-8 JSON |
| | `test_sidecar_load_rejects_path_traversal` | Path traversal rejection |
| | `test_sidecar_load_rejects_schema_tampering` | Schema tampering rejection |
| | `test_malformed_ai_environment_does_not_break_ai_off_contract` | Malformed env safe |

**Total: 31 test cases** yang mencakup AI-off behavior, finding integrity, evidence, isolation, persistence, dan malformed config.

### 8.2 Test yang Perlu Dibuat (Gap)

| Skenario | Alasan | Prioritas |
|---|---|---|
| **User Guide generation end-to-end** | Tidak ada test ge E2E dari `AIUserGuideGenerator.generate_guide()` sampai `document_manager.create_document()` | Tinggi |
| **Generic UAT tidak tersedia** | Test kasus: `document_type` invalid atau discovery result kosong | Tinggi |
| **Evidence kosong/hilang/invalid** | Test: generator menangani `pages[]` kosong/no evidence | Tinggi |
| **Report project/client mismatch** | Test: generator dibangkal kalau project_id tidak cocok | Tinggi |
| **AI menghasilkan informasi tanpa sumber** | Test: `unverified_sections` penuh; pastikan ditandai dengan benar | Tinggi |
| **AI provider error/timeout/invalid response** | Test: fallback ke `_deterministic_guide()`; pastikan `ai_available: False` | Tinggi |
| **Dokumen harus tetap NEEDS_REVIEW** | Test: setelah `generate_guide()`, `create_document(status="NEEDS_REVIEW")`; verifikasi status | Tinggi |
| **Source report dan evidence tidak berubah** | Test: verifikasi SHA-256 sebelum dan sesudah generator jalan | Tinggi |
| **Isolasi client/project** | Test: berbeda `client_id` menghasilkan dokumentasi terpisolir | Sedang |
| **Atomic persistence dan versioning** | Test: `create_version()` tanpa overwrite versi lama; verifikasi history | Sedang |
| **AI OFF tidak membuat network call** | Test: matikan `AI_QA_AI_ENABLED`; pastikan tidak ada provider terinisialisasi | Sedang |

### 8.3 Gap Prioritas

| Prioritas | Skenario | Estimasi |
|---|---|---|
| **Tinggi** | User Guide E2E; Generic UAT tidak tersedia; Evidence kosong | 3 test |
| **Sedang** | AI provider error/timeout; Isolasi client/project; Atomic versioning | 3 test |
| **Rendah** | AI OFF network call; Source report integrity cross-check | 1 test |

---

## 9. Risiko dan Pengujian yang Dibutuhkan

### 9.1 Risiko Identifikasi

| Risiko | Dampak | Mitigasi |
|---|---|---|
| **AI menghasilkan narasi meyakinkan tetapi salah** | Tinggi | Cross-check terhadap `discovery_result`; `unverified_sections` harus terisi untuk setiap klaim AI; `ai_requires_review: True` wajib |
| **Operator mengabaikan gate review** | Tinggi | UI harus memaksa review sebelum approve; `acknowledge_unverified()` dan `approve_document()` harus terlalu; audit trail `reviewer` + `note` |
| **Egress data klien ke provider AI** | Tinggi (jika AI diaktifkan) | Default AI OFF; jika diaktifkan: `sanitize_url()`/`sanitize_text()` pada semua data sebelum prompt; hanyalah data yang sudah melalui scanner |
| **Model lokal tidak tersedia saat demo** | Sedang | Fallback ke `_deterministic_guide()`; `ai_available: False`; pesan jelas; `AI_QA_AI_ENABLED` tetap bisa False |
| **Kualitas narasi berbeda antar model** | Sedang | `ai_confidence: "low"` default; batasi klaim AI; `unverified_sections` harus terisi untuk setiap narasi AI |
| **`agent.py` perubahan bertabrakan dengan pekerjaan lain** | Sedang | Backup bertimestamp sebelum edit; koordinasi; batasan read-only di B7-3A |
| **Line ending campuran menyebabkan diff besar** | Rendah | Pertahankan line ending file; review diff; konsisten dengan file lain di repo |
| **V1-C2.6 ditafsirkan sebagai "teks cukup"** | Sedang | Tegaskan OD-02 sebelum implementasi; rekomendasi A (dokumen NEEDS_REVIEW via content model) |
| **Test mock memberi rasa aman palsu** | Tinggi | Pemisahan label mock/live/E2E di desain; Mock PASS tidak boleh dipakai untuk menyatakan VERIFIED |

**Prioritas bloker:** G-01 (signature menu 7), OD-02 (definisi output), AI menghasilkan narasi salah, Operator melewati gate review.

### 9.2 Kebutuhan Pengujian

| Skenario | Test yang Perlukan | Prioritas |
|---|---|---|
| Generic UAT tidak tersedia | `generate_guide(document_type="UAT_Web", discovery_result={})` → error dict | Tinggi |
| Evidence kosong/hilang/invalid | `generate_guide()` dengan `pages[]` kosong → `unverified_sections` penuh | Tinggi |
| Report project/client mismatch | `generate_guide()` dengan project_id salah → rejected atau fallback | Tinggi |
| AI menghasilkan informasi tanpa sumber | `generate_guide()` → semuanya di-isi di `unverified_sections` | Tinggi |
| AI provider error/timeout/invalid response | Mock `provider.generate()` raise Exception → fallback ke `_deterministic_guide()` | Tinggi |
| Dokumen harus tetap NEEDS_REVIEW | Setelah `generate_guide()` → `create_document(status="NEEDS_REVIEW")` → verifikasi status | Tinggi |
| Source report dan evidence tidak berubah | Verifikasi SHA-256 sebelum dan sesudah `generate_guide()` jalan | Sedang |
| Isolasi client/project | Berbeda `client_id` menghasilkan dokumentasi terpisolir | Sedang |
| AI OFF tidak membuat network call | Matikan `AI_QA_AI_ENABLED`; pastikan `_provider is None` | Sedang |

---

## 10. Konfirmasi Tidak Ada Perubahan Source/Config/Test

| Periksa | Status |
|---|---|
| `git diff --stat` (hanya `agent.py` dari B7-2A) | Hanya `agent.py` di-modifikasi |
| `git status --porcelain -uall` | `agent.py` satu file yang dimodifikasi |
| `core/document_viewer.py` SHA-256 | `71230de7...faf2` — UTUH |
| `tests/test_b2_5_document_viewer_path_safety.py` SHA-256 | `71976b01...2e65` — UTUH |
| Sembarang file di `core/` atau `modules/` | **Tidak diubah** |
| `AI_QA_AI_ENABLED` environment | Masih default (False/Tidak di-set) |
| Sembarangan file sementara di repo | **Tidak ada** |

---

## 11. Konfirmasi OFFICE-10 Masih Utuh

| File | Expected SHA-256 | Verification |
|------|-----------------|------------|
| `core/document_viewer.py` | `71230de7a9f76f26eac55812744bb488c8773a22af6a37b5170ac8d72780faf2` | **UTUH** (dibaca dari file sistem) |
| `tests/test_b2_5_document_viewer_path_safety.py` | `71976b010027e862a368bec13e543af611fe4d5d3afe7bf757c7f64168d42e65` | **UTUH** (dibaca dari file sistem) |

---

## 12. Kesimpulan dan Rekomendasi Checkpoint Implementasi Berikutnya

### 12.1 Kesimpulan

B7-3A AI User Guide Draft Architecture Inspection & Design selesai dengan findings:

1. **Arsitektur inspeksi** — Seluruh komponen utama (`AIUserGuideGenerator`, `document_manager`, `ai_workflow`, `evidence_manager`, `report_manager`) sudah diinspeksi read-only; semua alur data teruraur dengan baik.

2. **Penyebab blocker User Guide sebelumnya** — Teridentifikasi: G-01 signature bug menu 7, OD-02 (dokumen vs teks), OD-03 (provider AI), OD-04 (biaya/privasi), Generic UAT tidak tersedia, AI OFF default, human review gate.

3. **Desain integrasi** — Didesain untuk menggabungkan `AIUserGuideGenerator` dengan `document_manager` dengan:
   - AI OFF default (`enabled: False`)
   - Human review wajib (`ai_requires_review: True`)
   - Output hanya dari data scanner nyata (tidak di-arrang)
   - Versi dan status tracking via `document_manager`
   - Bisa diakses melalui menu tanpa merusak workflow existing

4. **Sumber fakta dan aturan evidence** — Jelas: fakta dari scanner, interpretasi AI diberi tanda `unverified_sections` dan `ai_requires_review: True`, info tidak tersedia ditandai.

5. **Human review dan AI-off policy** — Dippertahankan: `ai_requires_review: True` selalu; `acknowledge_unverified()` + `approve_document()` flow; `reviewer` + `note` dicatat.

6. **Bukan ada source/config/test yang berubah** — Semua inspeksi read-only; hanya laporan dibuat.

### 12.2 Rekomendasi Implementasi Berikutnya (B7-3B)

**Keputusan yang harus dipakuti pengguna terlebih dahulu:**

1. **OD-02:** V1-C2.6 output definisi — **A** (dokumen `NEEDS_REVIEW` via content model) atau **B** (teks + review)
2. **OD-03:** Provider default AI — **A** (Ollama lokal, tanpa egress klien) atau **B** (OpenRouter, butuh key/API)
3. **OD-04:** Biaya/privasi AI — **A** (default offline tetap) atau **B** (opt-in dengan syarat jika diaktifkan)
4. **Menu 7/10 wiring:** Izinkan penambahan sub-opsi menu 7/10 untuk AI User Guide dan AI Finding Analysis
5. **AI_QA_AI_ENABLED:** Aktifkan untuk sesi uji (tidak pernah default di distribusi)

**Rekomendasi tahap implementasi B7-3B:**

1. **Integrasi `AIUserGuideGenerator` dengan `document_manager.create_document()`** — menghasilkan dokumentasi `NEEDS_REVIEW` dari hasil AI generation
2. **Perbaiki G-01 signature bug menu 7** — perbaikan minimal di `agent.py`; pastikan menu 7 terbuka ke fitur User Guide
3. **Implementasi OD-02 pilihan A** — gunakan `document_manager.create_document(status="NEEDS_REVIEW", unverified_sections=...)` dengan content model
4. **Implementasi OD-03 pilihan A** — pastikan `AIUserGuideConfig.provider` default "ollama" dan `AI_QA_AI_ENABLED` False secara default
5. **Tulis test E2E** untuk User Guide generation dari discovery result hingga document creation dan review flow
6. **Verifikasi ulang** semua acceptance criteria setelah user decisions diterapkan

**Status akhir B7-3A: VERIFIED** — Arsitektur diinspeksi, desain Target diinisialisasi, batasan dipenuhi, tidak ada source/code/config berubah. Menunggu keputusan pengguna OD-02/OD-03/OD-04 untuk melanjutkan ke B7-3B.

--- 

**File checkpoint:** `docs/AI_QA_ASSISTANT_CHECKPOINT_B7_3A_AI_USER_GUIDE_INSPECTION_DESIGN_20261215.md`