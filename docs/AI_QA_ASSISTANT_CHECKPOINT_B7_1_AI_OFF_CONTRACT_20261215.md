# Checkpoint B7-1 — AI-Off Contract & Workflow Foundation

| Field | Value |
|---|---|
| Document | `docs/AI_QA_ASSISTANT_CHECKPOINT_B7_1_AI_OFF_CONTRACT_20261215.md` |
| Checkpoint | B7-1 — Kontrak AI-off deterministik dan fondasi workflow |
| Tanggal | 2026-12-15 (Asia/Jakarta) |
| Status tugas | **PASS — COMPLETE untuk ruang lingkup B7-1** |
| Protocol | `docs/OPENCODE_WORKING_PROTOCOL.md` v1.1 |
| Desain acuan | `docs/AI_QA_ASSISTANT_CHECKPOINT_AI_WORKFLOW_INTEGRATION_DESIGN_20261215.md` §9–§13, §18 |
| Baseline | Branch `master`, HEAD `cd5f2808e3e8181dac222fa2be92d3cad62e4c41` |
| Commit/push | Tidak ada (tidak diminta) |
| AI live | Tidak dijalankan; provider tidak dibuat |

---

## 1. Executive Summary

B7-1 membangun satu adapter tipis, `modules/ai_workflow.py`, yang membaca Unified QA Report yang sudah tersimpan, menghidrasi ulang finding yang memang ada di report tersebut, memverifikasi evidence melalui evidence manager, menghasilkan penjelasan **deterministik tanpa provider AI**, lalu menyimpan sidecar `ai_finding_analysis/v1` secara atomik di dalam namespace proyek/klien.

AI-off adalah mode operasional yang valid: `ai_enabled=False`, `ai_used=False`, `analysis_mode="deterministic_ai_off"`, `requires_human_review=True`, dan `review_status="pending"`. Workflow tidak membuat finding baru, tidak mengubah finding sumber, tidak mengubah report sumber, dan tidak mengubah evidence asli.

Hasil eksekusi: **39 test B7-1 PASS**, **221 test targeted PASS**, dan **1064 test full regression PASS (1 skip, exit code 0)**. Tidak ada file source/test lama yang diubah, OFFICE-10 identik, tidak ada AI live/network, dependency baru, commit, atau push. V1-C1.1, V1-C2.6, dan progres B7 tidak dinaikkan.

---

## 2. Scope dan Acceptance Criteria B7-1

### 2.1 In scope

1. Modul baru `modules/ai_workflow.py` sebagai adapter workflow.
2. Kontrak data `AIFindingAnalysisRecord` v1 yang eksplisit dan tervalidasi.
3. Workflow deterministik saat AI disabled (tanpa provider/network).
4. Validasi provenance report + SHA-256 dari file aktual.
5. Validasi evidence melalui `list_evidence`/`verify_evidence`.
6. Persistensi sidecar atomik, terisolasi per klien/proyek.
7. Metadata human review (`requires_human_review=true`, `review_status=pending`).
8. Regression test komprehensif dan full regression.

### 2.2 Out of scope (tidak dikerjakan)

B7-2 (wiring provider/menu), B7-3 (AI User Guide), B7-4 (hardening lanjutan), B7-5 (live AI/Ollama/OpenRouter E2E), menu 10/UI approval, perbaikan endpoint OpenRouter, CMS/V2, dan perubahan arsitektur lain.

### 2.3 Acceptance criteria dan hasil

| ID | Kriteria | Status | Bukti ringkas |
|---|---|---|---|
| B71-AC-01 | `modules/ai_workflow.py` dibuat, tidak menduplikasi parser/manager | **PASS** | Modul hanya mengimpor `report_manager`-independent readers, `Finding`, evidence manager, path safety, explainer deterministik |
| B71-AC-02 | Kontrak v1 eksplisit (`schema_version`, identitas, provenance, AI state, review, items, evidence, summary) | **PASS** | `AIFindingAnalysisRecord`, test kontrak + round-trip |
| B71-AC-03 | AI-off deterministik; `ai_used=false` di semua jalur | **PASS** | 39 test; test dengan `AI_QA_AI_ENABLED=true` + provider patched |
| B71-AC-04 | `requires_human_review=true`, `review_status=pending` | **PASS** | Test kontrak dan seluruh record |
| B71-AC-05 | Provenance report + SHA-256 file aktual | **PASS** | Test provenance; hash dibandingkan langsung |
| B71-AC-06 | Report hilang/invalid/di luar reports ditolak tanpa sidecar | **PASS** | 8 test penolakan + kode error stabil |
| B71-AC-07 | Finding hanya dari report; report/finding tidak diubah | **PASS** | Test ID/order, hash report sebelum-sesudah |
| B71-AC-08 | Evidence divalidasi lewat evidence manager; missing/invalid ditandai, finding tetap ada | **PASS** | 6 test evidence, termasuk file dimodifikasi |
| B71-AC-09 | Sidecar per proyek/klien; path traversal ditolak; source tidak tertimpa | **PASS** | Test isolasi, traversal, nama sidecar |
| B71-AC-10 | Atomic write; kegagalan tidak meninggalkan sidecar parsial | **PASS** | `os.replace` disimulasikan gagal; tidak ada file sisa |
| B71-AC-11 | Sidecar dapat dibaca kembali dan divalidasi | **PASS** | `load_analysis_record` + round-trip |
| B71-AC-12 | Modul tipis secara tanggung jawab (target ±200 LOC) | **PASS dengan catatan** | 506 baris fisik / 428 non-blank; lihat §18.4 |
| B71-AC-13 | Test komprehensif + targeted + full regression | **PASS** | 39 / 221 / 1064 |
| B71-AC-14 | OFFICE-10 utuh, tanpa commit/push/dependency baru, AI default off, config malformed aman | **PASS** | Hash, Git status, secret scan, test env |

Tidak ada kriteria **FAIL** atau **BLOCKED** pada ruang lingkup B7-1. Verifikasi live AI tetap **NOT VERIFIED** dan berada di luar B7-1.

---

## 3. Baseline Repository Sebelum Perubahan

Preflight read-only pada 2026-12-15 sebelum implementasi:

| Item | Nilai |
|---|---|
| Branch | `master` |
| HEAD | `cd5f2808e3e8181dac222fa2be92d3cad62e4c41` |
| `origin/master` | `cd5f2808e3e8181dac222fa2be92d3cad62e4c41` (sama) |
| Staged | 0 |
| Modified (pre-existing) | 14 file |
| Untracked (pre-existing) | 207 file |
| `core.autocrlf` | `true` |
| `.gitattributes` | tidak ada |
| `AI_QA_AI_ENABLED` | kosong / default `False` |
| Backup B7-0 | `backups/before_b7_0_prerequisite_repair_20261215_094302/` ada |

14 file modified adalah pekerjaan pengguna/B7-0 yang **tidak** direvert:

`agent.py`, `core/document_viewer.py`, `docs/DEVELOPMENT_BACKLOG.md`, `docs/MASTER_PROJECT_ROADMAP_ACCEPTANCE_CRITERIA.md`, `docs/V1_RELEASE_ACCEPTANCE_CRITERIA.md`, `modules/ai_finding_explainer.py`, `modules/ai_integration.py`, `modules/ai_user_guide_generator.py`, `modules/documentation_generator.py`, `tests/test_b2_5_document_viewer_path_safety.py`, `tests/test_demo_output_quality.py`, `tests/test_document_manager.py`, `tests/test_documentation_generator.py`, `tests/test_playground_server_backlog.py`.

Catatan konflik baseline (**REPORTED, tidak diubah**): dokumen kontrol menyebut full regression B8 **1006 / 980 / 977** test, sedangkan B7-0 melaporkan **1025**. B7-0 juga mencatat konflik B4 NO-GO vs B8 COMPLETE dan V1-C4.4 NOT VERIFIED vs VERIFIED. Konflik ini tidak diselesaikan diam-diam oleh B7-1.

---

## 4. Files Inspected (Read-Only)

Dokumen:

- `AGENTS.md`, `docs/OPENCODE_WORKING_PROTOCOL.md` (v1.1, dibaca penuh), `docs/PROJECT_WORKING_RULES.md` (v1.1)
- `docs/AI_QA_ASSISTANT_CHECKPOINT_AI_WORKFLOW_INTEGRATION_DESIGN_20261215.md` (§9–§13, §18)
- `docs/AI_QA_ASSISTANT_CHECKPOINT_B7_0_PREREQUISITE_REPAIR_20261215.md`
- `docs/AI_QA_ASSISTANT_PROJECT_CONTROL_BASELINE.md` (B0–B8, V1-C1.1, V1-C2.6, B7 progress)
- `docs/AI_QA_ASSISTANT_EXECUTION_ROADMAP.md` (Fase B7, baris 372–404)
- `docs/V1_RELEASE_ACCEPTANCE_CRITERIA.md` (V1-C1.1, V1-C2.5, V1-C2.6)
- `docs/DEVELOPMENT_BACKLOG.md`, `docs/MASTER_PROJECT_ROADMAP_ACCEPTANCE_CRITERIA.md`

Source dan test:

- `modules/ai_integration.py`, `modules/ai_finding_explainer.py`, `modules/qa_workflow.py`
- `modules/documentation_generator.py` (pola pembacaan report/evidence)
- `core/report_manager.py`, `core/findings.py`, `core/evidence_manager.py`
- `core/project_manager.py`, `core/data_paths.py`, `core/path_safety.py`, `core/security.py`
- `core/client_registry.py`, `core/result_status.py`, `core/ai_provider.py`
- `modules/ai_q_report_enhancer.py` (pembacaan metadata, read-only)
- `tests/test_b7_0_prerequisite_repair.py`, `tests/test_ai_integration_manager.py`, `tests/test_ai_finding_explainer.py`, `tests/test_report_manager.py`, `tests/test_evidence_manager.py`, `tests/test_project_manager.py`, `tests/test_project_data_isolation.py`
- `tools/run_tests_isolated.py`

Tidak ada file di atas yang diubah oleh B7-1.

---

## 5. Files Created / Changed

| File | Jenis | Keterangan |
|---|---|---|
| `modules/ai_workflow.py` | **BARU** | Adapter workflow, kontrak `AIFindingAnalysisRecord` v1, provenance, evidence validation, sidecar atomik |
| `tests/test_b7_1_ai_off_contract.py` | **BARU** | 39 regression test B7-1 |
| `docs/AI_QA_ASSISTANT_CHECKPOINT_B7_1_AI_OFF_CONTRACT_20261215.md` | **BARU** | Laporan checkpoint ini |

Tidak ada source lama, test lama, `agent.py`, OFFICE-10, `requirements*.txt`, atau dokumen baseline yang diubah. Perubahan B7-1 murni aditif.

---

## 6. Desain Data Contract `AIFindingAnalysisRecord` v1

### 6.1 Field kanonik

| Field | Tipe | Nilai B7-1 |
|---|---|---|
| `schema_version` | string | `ai_finding_analysis/v1` |
| `analysis_id` | string | `AIA-<UTC timestamp>-<8 hex>` |
| `client_id` | string \| null | namespace klien atau `null` (legacy) |
| `project_id` | string | proyek sumber |
| `source_report_id` | string | nama file report |
| `source_report_path` | string | path relatif aman, mis. `reports/unified_qa_....json` |
| `source_report_sha256` | string (64 hex) | SHA-256 byte file aktual |
| `source_report_inspection_type` | string | `unified_qa` |
| `source_report_generated_at` | string \| null | `generated_at` dari report bila ada |
| `created_at` | ISO-8601 UTC | waktu pembuatan record |
| `ai_enabled` | bool | `false` |
| `ai_used` | bool | `false` |
| `analysis_mode` | string | `deterministic_ai_off` |
| `requires_human_review` | bool | `true` |
| `review_status` | string | `pending` |
| `ai` | object | `{enabled:false, provider:"none", model:"", used:false, fallback_used:false, error:null}` |
| `review` | object | `{reviewer:null, reviewed_at:null, note:""}` |
| `items` | array | referensi finding + hasil deterministik |
| `evidence_references` | array | metadata evidence aktual dari index |
| `summary` | object | hitungan finding/evidence/validasi |

### 6.2 Item finding

Setiap item memuat: `finding_id`, `evidence_ids`, `evidence_verified`, `evidence_status`, `analysis_status`, `url`, `explanation`, `origin` (`deterministic`), `validation`, dan `skipped_reason`.

Status yang dipakai:

- `evidence_status`: `verified`, `no_evidence`, `missing`, `unverified`.
- `analysis_status`: `deterministic_pending_review`, `blocked_no_evidence`, `blocked_unverified_evidence`.

### 6.3 Invarian yang ditegakkan

1. `requires_human_review` selalu `true`; `review_status` awal `pending`.
2. `ai_used=false` dan blok `ai.used=false` selalu konsisten.
3. `items[].finding_id` harus ada di report sumber.
4. Evidence yang dianggap valid harus lolos `verify_evidence` (SHA-256 file aktual).
5. Tidak ada `status`, `severity`, atau `confidence` finding yang ditulis ulang.
6. `source_report_sha256` wajib 64 hex.
7. URL disanitasi dengan `sanitize_url`; query sensitif tidak disimpan.
8. `source_report_path` tidak boleh mengandung `..`.

### 6.4 Kompatibilitas dengan desain

Alias serialisasi berikut dipertahankan **identik** agar kontrak desain dan daftar field instruksi B7-1 sama-sama terpenuhi:

| Desain §13.1 | Field kanonik B7-1 |
|---|---|
| `schema` | `schema_version` |
| `source_report` | `source_report_id` |
| `generated_at` | `created_at` |

Tambahan B7-1 yang tidak ada di desain: `analysis_id`, `analysis_mode`, `source_report_path`, `source_report_inspection_type`, `evidence_references`, `items[].evidence_status`, `items[].analysis_status`. Semua berasal dari data aktual atau konstanta mode, bukan karangan.

`AIFindingAnalysisRecord.from_dict` saat ini **menolak** record AI-on (`ai_enabled=true`/`ai_used=true`/mode selain `deterministic_ai_off`). Ini disengaja untuk B7-1; B7-2 harus memperluas versi kontrak, bukan melonggarkan validasi secara diam-diam.

---

## 7. AI-Off Workflow

Urutan `analyze_findings_for_report(project_id, report_path, client_id=None)`:

1. Resolusi proyek gagal-tertutup melalui `get_project` + `get_project_directory(client_id)`.
2. Resolusi report melalui `resolve_project_path`; hanya file `.json` bernama `unified_qa_*.json` yang diterima.
3. Baca byte report dan hitung SHA-256 dari byte yang sama.
4. Parse JSON dan validasi: `inspection_type == unified_qa`, `project_id` cocok, `result` object, `findings` list.
5. Rehidrasi setiap finding dengan `Finding.from_dict`; tolak finding invalid, milik proyek lain, atau duplikat.
6. Bangun peta evidence dari `list_evidence` dan verifikasi setiap ID dengan `verify_evidence`.
7. Hasilkan penjelasan melalui `AIFindingExplainer(AIFindingExplainerConfig(enabled=False))`; tidak ada provider yang dibuat.
8. Bangun item + ringkasan; tidak ada finding yang dihapus.
9. Kembalikan `AIFindingAnalysisRecord` dengan review `pending`.

`analyze_and_save_findings` menjalankan langkah 1–9 lalu `save_analysis_record`. Jika langkah 1–8 gagal, **tidak ada sidecar** yang ditulis.

Catatan kejujuran: explainer deterministik internal melaporkan `fallback_used=True` dan `ai_error="AI disabled - using deterministic explanations"`. Record B7-1 menormalkan ini menjadi `ai.fallback_used=false` dan `ai.error=null` karena AI-off adalah **mode yang dikonfigurasi**, bukan kegagalan provider. Yang tidak dinormalkan adalah `ai_used` dan `ai.enabled`, yang tetap `false`.

---

## 8. Provenance dan Perilaku SHA-256

| Pemeriksaan | Perilaku | Bukti |
|---|---|---|
| Report ditemukan | Hanya file langsung di `reports/` proyek | `_resolve_reports_file` |
| Report dapat dibaca | Byte dibaca; error → `report_unreadable` | Test invalid JSON |
| Format valid | JSON object, `result` object, `findings` list | Test wrong type/mismatch/invalid finding |
| Identitas report | `inspection_type=unified_qa`, `project_id` cocok | Test mismatch |
| SHA-256 | Dihitung dari byte file aktual | Test membandingkan `hashlib.sha256(path.read_bytes())` |
| Finding ada di report | Rehidrasi hanya dari `result.findings` | Test ID/order |
| Report tidak berubah | Tidak ada operasi tulis ke report | Hash sebelum/sesudah identik |

Path safety:

- Path relatif `../...` ditolak (`report_outside_project`).
- Path absolut di luar `reports/` ditolak.
- File harus berada **langsung** di folder `reports/` (bukan subfolder).
- Symlink/junction ditolak pada level yang diperiksa.
- Nama file harus cocok `^unified_qa_[A-Za-z0-9_.-]+\.json$`.

Kode error deterministik: `report_not_found`, `report_unreadable`, `report_invalid_format`, `report_wrong_type`, `report_project_mismatch`, `report_finding_invalid`, `report_finding_duplicate`, `report_finding_mismatch`, `report_outside_project`, `file_name_invalid`.

---

## 9. Evidence Validation

Evidence **tidak** dianggap valid hanya karena ID tercantum di report.

1. Index evidence dibaca melalui `list_evidence(project_id, client_id=client_id)`.
2. Setiap ID finding dicek keberadaannya di index.
3. Jika ada, `verify_evidence(...)` menghitung ulang SHA-256 file dan membandingkan dengan index.
4. `KeyError`/`OSError`/`ValueError` diperlakukan sebagai tidak valid (fail closed).
5. Finding **tidak dihapus**; item tetap ada dengan status blocked dan `skipped_reason`.

| Kondisi | `evidence_status` | `analysis_status` | `evidence_verified` |
|---|---|---|---|
| Semua evidence ada dan hash cocok | `verified` | `deterministic_pending_review` | `true` |
| Tidak ada evidence | `no_evidence` | `blocked_no_evidence` | `false` |
| ID tidak ada di index | `missing` | `blocked_unverified_evidence` | `false` |
| File berubah / hash tidak cocok | `unverified` | `blocked_unverified_evidence` | `false` |

`evidence_references` hanya memuat metadata aktual dari index (`file_path`, `sha256`, `page_url`, `related_finding_ids`). Tidak ada `http_status`, `test_status`, atau `evidence_id` yang dikarang sebagai field Finding.

---

## 10. Sidecar Persistence dan Atomic Write

| Aspek | Implementasi |
|---|---|
| Lokasi | `<project_dir>/reports/ai_finding_analysis_<UTC>_<8hex>.json` |
| Namespace | `get_project_directory(project_id, client_id=record.client_id)` |
| Path construction | `resolve_project_path(project_dir, "reports", name)` |
| Nama unik | Timestamp UTC + 8 hex; tidak menimpa report/sidecar lain |
| Cek tabrakan | `target.exists()` → `sidecar_exists` |
| Atomic write | `tempfile.mkstemp` di folder yang sama → `json.dump` → `flush` + `fsync` → `os.replace` |
| Kegagalan tulis | Temp dihapus; `sidecar_write_failed`; target tidak dibuat |
| Format | JSON UTF-8, indent 2, final newline |
| Read-back | `load_analysis_record` memvalidasi skema, namespace, SHA-256 format, review metadata |
| Source report | Tidak pernah ditulis/ditimpa |

Sidecar tidak menggunakan struktur folder baru; ia berada di `reports/`, konsisten dengan `save_inspection_report`.

---

## 11. Client dan Project Isolation

| Lapisan | Mekanisme |
|---|---|
| Project lookup | `get_project(project_id, client_id)` + `get_project_directory(..., client_id)` |
| DataRoot | `core.data_paths` + temporary DataRoot pada seluruh test |
| Evidence | `list_evidence`/`verify_evidence` menerima `client_id` |
| Report resolution | Path di-resolve di dalam direktori proyek namespace tersebut |
| Sidecar | Ditulis di `reports/` namespace proyek tersebut |
| Cross-client load | `record.client_id` harus sama dengan `client_id` permintaan |
| Cross-project load | `record.project_id` harus sama dengan `project_id` permintaan |

Bukti test:

- Dua klien dengan `project_id` yang sama; report di klien A tidak ditemukan di klien B (`report_not_found`).
- Sidecar klien A berada di `.../clients/b71_client_a/projects/...`.
- Sidecar klien A yang disalin ke namespace legacy ditolak saat dibaca (`sidecar_namespace_mismatch`).
- Evidence klien A tidak terlihat dari klien B/legacy.

---

## 12. Security Review

| Kontrol | Status | Bukti |
|---|---|---|
| AI default off | **VERIFIED** | `AI_QA_AI_ENABLED` kosong; `ai_enabled=false` |
| Tidak ada provider dibuat | **VERIFIED** | Test dengan env `true` + `create_provider`/`generate` dipatch menjadi `AssertionError` |
| Tidak ada network call | **VERIFIED** | Tidak ada import `requests`/`urllib`/`socket`/`http.client` di modul baru; test provider tidak tersentuh |
| Tidak ada dependency baru | **VERIFIED** | Hanya stdlib + modul internal; `requirements*.txt` tidak berubah |
| Path traversal | **VERIFIED** | 4 test traversal (report dan sidecar) |
| Source report immutable | **VERIFIED** | Hash sebelum/sesudah; test khusus |
| Evidence immutable | **VERIFIED** | Hanya baca + hash; tidak ada tulis |
| Finding tidak dimutasi | **VERIFIED** | Report finding tetap; record tidak memuat severity/status yang ditulis ulang |
| Human review wajib | **VERIFIED** | `requires_human_review=true`, `review_status=pending` |
| Secret di log/report | **VERIFIED** | Secret scan modul/test bersih; data uji sintetis |
| Temporary DataRoot | **VERIFIED** | `tools/run_tests_isolated.py`; `tests.test_isolated_runner` PASS |
| OFFICE-10 | **VERIFIED** | SHA-256 identik |
| Git destruktif | **VERIFIED** | Tidak ada `reset/clean/restore/checkout/stash` |

### 12.1 Out-of-scope findings (tidak diperbaiki)

| ID | Lokasi | Temuan | Dampak |
|---|---|---|---|
| OOS-01 | `core/ai_provider.py:252,270` | `OpenRouterProvider` memakai base URL hardcoded dan mengabaikan `AIConfig.endpoint` | Risiko kepatuhan/portabilitas; sudah tercatat di B7-0 |
| OOS-02 | `modules/ai_q_report_enhancer.py:178-179,266-267` | Pembacaan `http_status` dengan `hasattr`; selalu false untuk `Finding` | Dead code/misinformatif; tidak mengarang data |
| OOS-03 | `core/report_manager.py:103,105` | `resolve_project_path(project_dir, "reports")` dipanggil dua kali | Duplikasi kecil, tanpa dampak fungsional |
| OOS-04 | Dokumen baseline/roadmap | Konflik angka regresi dan status B4/B8/V1-C4.4; roadmap resmi B7 belum memuat B7-1…B7-5 | Perencanaan membingungkan; tidak diubah tanpa instruksi |

---

## 13. Backup Location dan Manifest

| Item | Nilai |
|---|---|
| Folder | `backups/before_b7_1_ai_off_contract_20261215_100325/` |
| Manifest | `SHA256SUMS.txt` |
| Lokasi | Di luar DataRoot; `backups/` di-`.gitignore` |
| Backup lama | Tidak ditimpa/dihapus |

Isi manifest dan verifikasi terhadap source saat ini:

```text
MATCH  7e3a9e468021fdff7d44c2a8a852b61aa05c36ce14b171276d17069bc3b533ca  modules\ai_integration.py
MATCH  1476bbf88d8bfa0442b80aa09778ce3c6ca047dd0e6e8fd559b326b3076bd53d  modules\ai_finding_explainer.py
MATCH  bede5729d1a8ca336e85f51529db6f68df08eb6c235460338ffd6b3d144ca923  core\report_manager.py
MATCH  16f9bf58cfba271ee0ae3a59d5019b7691c54b2cee70744221031cee7291b473  core\project_manager.py
MATCH  4702bf29509bdb4bc797da121a1c0f051be2aba84e3489eafbf334dffa6f897b  core\evidence_manager.py
MATCH  b274e4a07dcb34586fcc324a609d0b697820309879e1f9642a2466a2376645e4  core\path_safety.py
```

File baru B7-1 tidak memiliki versi sebelumnya, sehingga tidak ada salinan backup yang relevan. Backup dibuat untuk dependency kritis yang dibaca dan berpotensi terdampak, bukan karena file tersebut diubah.

---

## 14. Test Commands dan Hasil Aktual

Runner: `& .venv-scanner\Scripts\python.exe tools\run_tests_isolated.py` dengan `PYTHONDONTWRITEBYTECODE=1`. Runner menetapkan `AI_QA_DATA_DIR` sementara dan `AI_QA_TEST_RUNNER_ACTIVE=1` sebelum import.

| # | Perintah | Hasil | Exit | Durasi |
|---|---|---|---|---|
| T1 | `run_tests_isolated.py tests.test_b7_1_ai_off_contract` | **Ran 39 tests — OK** | 0 | 1.907 s |
| T2 | `run_tests_isolated.py tests.test_b7_1_ai_off_contract tests.test_b7_0_prerequisite_repair tests.test_report_manager tests.test_report_finding_integration tests.test_evidence_manager tests.test_evidence_integration tests.test_project_manager tests.test_project_data_isolation tests.test_b2_2_client_isolation_foundation tests.test_b2_3_client_isolation_runtime tests.test_findings tests.test_finding_classifier tests.test_ai_integration_manager tests.test_ai_finding_explainer tests.test_isolated_runner` | **Ran 221 tests — OK** | 0 | 7.543 s |
| T3 | `run_tests_isolated.py` (full suite) | **Ran 1064 tests — OK (skipped=1)** | 0 | 127.894 s |
| T4 | `python -m py_compile modules/ai_workflow.py tests/test_b7_1_ai_off_contract.py` | **OK** | 0 | < 1 s |
| T5 | `python -c "import modules.ai_workflow"` | **OK** (`ai_finding_analysis/v1`, `deterministic_ai_off`) | 0 | < 1 s |

Tidak ada FAIL/ERROR. Satu skip adalah skip lama yang sudah ada, bukan test B7-1.

Aritmatika: **1064 − 39 = 1025**, konsisten dengan angka full regression B7-0 yang **REPORTED**. Baseline 1025 tidak dijalankan ulang tanpa test baru pada sesi ini, sehingga angka tersebut tetap berlabel REPORTED/DERIVED, bukan VERIFIED independen.

Cakupan 39 test (semua PASS):

- Kontrak: field wajib, round-trip, penolakan schema/review/SHA.
- AI-off: hasil deterministik, `ai_used=false` dengan env enabled, tidak ada provider, finding hanya dari report, report immutable, report tanpa finding, severity/status tidak ditulis ulang.
- Provenance: SHA file aktual, path absolut valid, report hilang/invalid/wrong-type/mismatch, finding invalid/duplikat, traversal, nama file salah.
- Evidence: valid + metadata nyata, missing, file dimodifikasi, tanpa evidence, campuran, evidence namespace lain.
- Isolasi: klien, proyek, sidecar namespace.
- Persistensi: save/read-back, kegagalan atomic write, source tidak tertimpa, schema tampering, traversal, UTF-8 + final newline.
- Robustness: environment AI malformed.
- Integrasi report writer nyata: `UnifiedQAWorkflowResult` dataclass → `save_inspection_report` → workflow.

---

## 15. Full Regression Result

Full regression **dijalankan** pada kode final B7-1:

```text
Ran 1064 tests in 127.894s
OK (skipped=1)
exit_code=0
```

Tidak ada test lama yang diubah untuk mencapai PASS. Tidak ada FAIL/ERROR. Full regression dijalankan setelah perubahan kode terakhir (validasi `from_dict` dan test tambahan), sehingga tidak ada edit pasca-regresi yang memerlukan pengulangan.

DataRoot: temporary yang dibuat `tools/run_tests_isolated.py`; bukan `C:\tmp\test_ev` dan bukan DataRoot produksi pengguna.

---

## 16. Perbandingan OFFICE-10

| File | SHA-256 sebelum B7-1 | SHA-256 sesudah B7-1 | Status |
|---|---|---|---|
| `core/document_viewer.py` | `71230de7a9f76f26eac55812744bb488c8773a22af6a37b5170ac8d72780faf2` | `71230de7a9f76f26eac55812744bb488c8773a22af6a37b5170ac8d72780faf2` | **IDENTIK** |
| `tests/test_b2_5_document_viewer_path_safety.py` | `71976b010027e862a368bec13e543af611fe4d5d3afe7bf757c7f64168d42e65` | `71976b010027e862a368bec13e543af611fe4d5d3afe7bf757c7f64168d42e65` | **IDENTIK** |

`agent.py` juga tidak disentuh: hash `5c825c3972e5d3c5dc7ecfa2842cc073146dac62038a72c62541aa7a65333796` sama dengan backup B7-0.

---

## 17. Git Status Akhir

Status setelah implementasi + test (sebelum laporan ini ditulis):

| Item | Nilai |
|---|---|
| Branch | `master` |
| HEAD | `cd5f2808e3e8181dac222fa2be92d3cad62e4c41` |
| `origin/master` | `cd5f2808e3e8181dac222fa2be92d3cad62e4c41` |
| Staged | 0 |
| Modified | 14 (pekerjaan pengguna/B7-0, tidak berubah oleh B7-1) |
| Untracked | 209 (207 pre-existing + `modules/ai_workflow.py` + `tests/test_b7_1_ai_off_contract.py`) |
| Commit baru | Tidak ada |
| Push | Tidak ada |

Setelah laporan ini ditambahkan, untracked menjadi **210**. Tidak ada `git add`, commit, atau push. Tidak ada operasi Git destruktif.

---

## 18. Known Limitations

1. **Live AI tidak diuji.** Tidak ada Ollama/model, tidak ada `OPENROUTER_API_KEY`, dan B7-1 melarang koneksi provider. Semua hasil adalah AI-off deterministik.
2. **Full scanner E2E tidak dijalankan.** Report diuji melalui `save_inspection_report` dengan `Finding` asli dan `UnifiedQAWorkflowResult` dataclass; scan website nyata berada di luar lingkup dan tidak dijalankan.
3. **Hanya `unified_qa`.** Report `generic_uat`, `test_run`, dan tipe lain ditolak (`report_wrong_type`). Ini sesuai tujuan B7-1.
4. **Ukuran modul melebihi target.** 506 baris fisik / 428 non-blank, bukan ±200 LOC. Tanggung jawab tetap tipis (tidak ada parser/manager duplikat), tetapi kontrak 20 field + validasi + path safety + atomic write membuat 200 LOC tidak realistis tanpa mengurangi keamanan. Ini dicatat sebagai deviasi, bukan klaim PASS tanpa syarat.
5. **Record AI-on belum didukung.** `from_dict` menolak `ai_enabled=true`/mode selain `deterministic_ai_off`; B7-2 harus menaikkan versi kontrak.
6. **`review_status="reviewed"` belum dapat ditulis.** B7-1 hanya menetapkan `pending`; transisi review manusia berada di checkpoint berikutnya.
7. **Sidecar belum memiliki rotasi.** OD-05 memilih retensi permanen; belum ada kebijakan rotasi/ukuran.
8. **Tidak ada menu/UI.** B7-1 tidak menyentuh menu 10, menu 7, atau approval UI.
9. **Evidence embedded di report tidak dipakai.** Validasi memakai index evidence manager (sesuai instruksi), bukan `result.evidence` yang mungkin tidak ada.
10. **Konflik baseline dokumen tetap ada.** Angka regresi 1006/980/977/1025 dan status B4/B8/V1-C4.4 tidak diselesaikan di sini.

Label status:

| Item | Label |
|---|---|
| Implementasi B7-1 dan seluruh test di atas | **VERIFIED** |
| Full regression 1064 PASS | **VERIFIED** (run ini) |
| Baseline 1025 test | **REPORTED** (B7-0) + arithmetic |
| Live AI / Ollama / OpenRouter | **BLOCKED / NOT VERIFIED** |
| V1-C1.1 | **NOT VERIFIED** |
| V1-C2.6 | **NOT VERIFIED** |
| B7-2…B7-5 | **NOT STARTED** |
| Progres B7 | **Tidak berubah** |

---

## 19. Acceptance Criteria: Status Akhir

| Kriteria utama | Status | Alasan |
|---|---|---|
| Modul adapter B7-1 | **PASS** | `modules/ai_workflow.py`, reuse manager yang ada |
| Kontrak `AIFindingAnalysisRecord` v1 | **PASS** | Field lengkap, tervalidasi, round-trip |
| AI-off deterministik tanpa provider | **PASS** | 39 test; env enabled tetap tidak membuat provider |
| `ai_used=false`, human review true, pending | **PASS** | Kontrak + test |
| Provenance + SHA-256 | **PASS** | Hash file aktual |
| Penolakan report invalid/missing | **PASS** | Kode error stabil, tanpa sidecar |
| Finding hanya dari report; immutable | **PASS** | Test ID/order + hash |
| Evidence validation aktual | **PASS** | `verify_evidence`, missing/invalid blocked |
| Sidecar atomik + read-back | **PASS** | Test write failure + load |
| Isolasi klien/proyek/traversal | **PASS** | Test isolasi |
| Test komprehensif + full regression | **PASS** | 39 / 221 / 1064 |
| OFFICE-10, no commit/push, no dependency | **PASS** | Hash + Git + scan |
| Target ±200 LOC | **PASS dengan deviasi** | 428 non-blank; lihat §18.4 |

**Kesimpulan:** B7-1 **PASS/COMPLETE** untuk ruang lingkup yang disetujui. Tidak ada acceptance criteria utama yang FAIL/BLOCKED. Verifikasi AI live tetap di luar lingkup dan **NOT VERIFIED**.

---

## 20. Rekomendasi Checkpoint Berikutnya

Berdasarkan desain B7 (§18) urutan berikutnya adalah **B7-2 — Finding analysis wiring** (opsi menu 10, pemanggilan provider, validasi narasi AI, gate review, sidecar `reviewed`). Namun:

1. **Roadmap resmi belum selaras.** `docs/AI_QA_ASSISTANT_EXECUTION_ROADMAP.md:372-404` mendefinisikan Fase B7 sebagai keputusan integrasi AI + portabilitas, bukan B7-1…B7-5. Dekomposisi B7-1…B7-5 berasal dari design checkpoint. Perbedaan ini harus dicatat/disetujui sebelum B7-2 dianggap "sesuai roadmap resmi".
2. **B7-2 membutuhkan izin eksplisit** karena akan menyentuh menu 10, provider, dan alur AI-on. Jangan mulai tanpa instruksi.
3. **OD-02 (definisi dokumen draft V1-C2.6) dan OD-03/OD-04 (provider/biaya/privasi)** masih terbuka dan memblokir B7-3/B7-5.
4. **Jangan menaikkan** V1-C1.1, V1-C2.6, persentase B7, atau progres proyek berdasarkan B7-1. B7-1 hanya fondasi kontrak AI-off.
5. Langkah aman berikutnya: review laporan ini dan putuskan apakah B7-2 dimulai, termasuk keputusan apakah roadmap resmi akan diperbarui agar memuat B7-1…B7-5.

Tidak ada commit/push. Seluruh perubahan tetap di working tree untuk direview.
