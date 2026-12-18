# Checkpoint B7-0 — Repair Prasyarat AI Workflow

| Field | Value |
|---|---|
| Document | `docs/AI_QA_ASSISTANT_CHECKPOINT_B7_0_PREREQUISITE_REPAIR_20261215.md` |
| Checkpoint | B7-0 — Perbaikan prasyarat (G-01, G-02, G-03, G-06) |
| Tanggal | 2026-12-15 |
| Status tugas | **COMPLETE (ruang lingkup B7-0) — self-verification PASS** (lihat catatan pada Section 1) |
| Protocol | `docs/OPENCODE_WORKING_PROTOCOL.md` v1.1 |
| Baseline desain | `docs/AI_QA_ASSISTANT_CHECKPOINT_AI_WORKFLOW_INTEGRATION_DESIGN_20261215.md` |
| Commit/push | Tidak ada (sesuai larangan) |
| AI live | Tidak dijalankan (provider tidak tersedia) |

---

## 1. Task Status

**COMPLETE untuk ruang lingkup B7-0; self-verification PASS.**

Empat cacat prasyarat sudah diperbaiki dan diverifikasi dengan eksekusi:

| Defect | Status | Bukti utama |
|---|---|---|
| G-01 — menu 7 `TypeError` (`client_id` tak dikenal) | **VERIFIED FIXED** | 3 test menu 7 nyata + reproduksi pra-perbaikan |
| G-02 — `KeyError` pada fallback `explain_findings` | **VERIFIED FIXED** | reproduksi `KeyError: 0` pada kode lama + test regresi |
| G-03 — metadata `http_status`/`test_status` yang tidak ada | **VERIFIED FIXED** | test anti-fabrikasi + reproduksi teks "HTTP 500" palsu pada kode lama |
| G-06 — `client_id` tidak diteruskan pada draft/list dokumen | **VERIFIED FIXED** | test isolasi dua klien, legacy, dan evidence klien |

> **Catatan kejujuran (wajib dibaca).** Daftar 11 kriteria penerimaan dari instruksi asli tidak dapat dipulihkan verbatim setelah kompresi konteks. Section 13 memuat rekonstruksi 11 kriteria yang diturunkan dari Section 18 design checkpoint (`B7-0` row) dan ruang lingkup perbaikan yang tercatat (G-01, G-02, G-03, G-06 + regression tests). Semua kriteria rekonstruksi terpenuhi dengan bukti eksekusi. Jika daftar asli memuat butir tambahan, status ini harus ditinjau ulang — jangan menaikkan status apa pun sebelum itu.

Yang **tidak** dikerjakan (sesuai batas instruksi): B7-1…B7-5, `modules/ai_workflow.py`, wiring AI ke menu 10/User Guide, live provider, perubahan persentase progres.

---

## 2. Ringkasan Eksekutif

B7-0 memperbaiki jalur yang selama ini membuat seluruh pengujian AI gagal karena sebab yang salah:

1. `agent.py` menu 7 memanggil `generate_document_draft(..., client_id=...)` dan `list_project_document_drafts(..., client_id=...)`, tetapi kedua fungsi tidak memiliki parameter tersebut (`TypeError`). Perbaikan dilakukan di **callee** (bukan di `agent.py`), dengan `client_id` opsional `None` agar kompatibel mundur.
2. `AIIntegrationManager.explain_findings` mengindeks **dict** hasil `_deterministic_findings()` dengan indeks integer, sehingga `KeyError: 0` muncul setiap kali explainer aktif dan provider tidak tersedia. Merge sekarang memakai kontrak `FindingExplanationResult` yang sebenarnya dan selalu menghasilkan daftar penjelasan sejajar dengan daftar finding.
3. Prompt dan fallback deterministik membaca `finding.http_status`, `finding.test_status`, dan `finding.evidence_id` yang **tidak ada** pada `core.findings.Finding`. Pembacaan dihapus; metadata nyata (`url`, `evidence_ids`) tetap dipakai; status HTTP tidak pernah dikarang.
4. `generate_document_draft`/`list_project_document_drafts` mengabaikan namespace klien sehingga draft klien masuk ke store legacy. Seluruh rantai (`get_project`, `_reports`, `list_evidence`, `verify_evidence`, `list_test_cases`, `create_document`, `list_documents`) sekarang meneruskan `client_id`; mode legacy tidak berubah.

Hasil eksekusi: modul test baru **20 test PASS**, targeted **190 test PASS**, full regression **1025 test PASS (1 skip)**. Tidak ada AI live, tidak ada network, tidak ada dependency baru, tidak ada commit/push, OFFICE-10 identik.

---

## 3. Protocol Version dan Aturan yang Diterapkan

- Protocol: `docs/OPENCODE_WORKING_PROTOCOL.md` **v1.1** (dibaca ulang penuh pada sesi ini), plus `AGENTS.md` dan `docs/PROJECT_WORKING_RULES.md` v1.1.
- Label status yang dipakai konsisten: **VERIFIED / REPORTED / NOT VERIFIED / BLOCKED / UNKNOWN**.
- Tidak ada klaim mock yang dinaikkan menjadi live. Tidak ada perubahan persentase progres karena kode ditulis.
- Larangan yang dipatuhi: commit, push, `git reset/clean/restore/checkout/stash`, `git add .`, operasi Git destruktif, penulisan ke DataRoot produksi, permintaan ke Ollama/OpenRouter/provider apa pun.

---

## 4. Baseline, Git Preflight, dan Kondisi Working Tree

Preflight (read-only) sebelum perubahan:

| Item | Nilai |
|---|---|
| Branch | `master` |
| HEAD | `cd5f2808e3e8181dac222fa2be92d3cad62e4c41` |
| Upstream | `origin/master` (HEAD == origin/master) |
| Remote | `https://github.com/badruni/AI-QA-Assistant.git` |
| Staged | 0 |
| Modified (preflight) | 13 tracked (pekerjaan pengguna): `agent.py`, `core/document_viewer.py`, `docs/DEVELOPMENT_BACKLOG.md`, `docs/MASTER_PROJECT_ROADMAP_ACCEPTANCE_CRITERIA.md`, `docs/V1_RELEASE_ACCEPTANCE_CRITERIA.md`, `modules/ai_finding_explainer.py`, `modules/ai_integration.py`, `modules/ai_user_guide_generator.py`, `tests/test_b2_5_document_viewer_path_safety.py`, `tests/test_demo_output_quality.py`, `tests/test_document_manager.py`, `tests/test_documentation_generator.py`, `tests/test_playground_server_backlog.py` |
| Untracked (preflight) | 205 |
| `core.autocrlf` | `true`, tanpa `.gitattributes` |

Catatan penting:

- `agent.py` sudah dimodifikasi pengguna (+173 baris) dan **tidak** menyentuh baris 1502/1504/1518/1520. Perubahan pengguna tidak direvert.
- `modules/documentation_generator.py` **bersih** terhadap HEAD sebelum B7-0; sekarang berubah karena perbaikan ini.
- `modules/ai_integration.py` dan `modules/ai_finding_explainer.py` sudah dimodifikasi pengguna; perbaikan B7-0 ditambahkan di atasnya tanpa menghapus perubahan mereka.
- `core/document_viewer.py` dan `tests/test_b2_5_document_viewer_path_safety.py` (OFFICE-10) tidak disentuh.

---

## 5. Files Inspected (Read-Only)

Dokumen:

- `AGENTS.md`, `docs/OPENCODE_WORKING_PROTOCOL.md`, `docs/PROJECT_WORKING_RULES.md`
- `docs/AI_QA_ASSISTANT_CHECKPOINT_AI_WORKFLOW_INTEGRATION_DESIGN_20261215.md`
- `docs/AI_QA_ASSISTANT_PROJECT_CONTROL_BASELINE.md` (B0–B8, BL-01…BL-17)
- `docs/V1_RELEASE_ACCEPTANCE_CRITERIA.md`
- `docs/MASTER_PROJECT_ROADMAP_ACCEPTANCE_CRITERIA.md`, `docs/DEVELOPMENT_BACKLOG.md`
- Laporan checkpoint B6/B7/B8 (pembanding struktur dan konflik baseline)

Source:

- `agent.py` (menu 7 `run_documentation_generator` ~1472–1545; dispatch ~2173; global handler ~2218)
- `modules/documentation_generator.py`, `modules/ai_integration.py`, `modules/ai_finding_explainer.py`
- `modules/ai_q_report_enhancer.py`, `modules/ai_user_guide_generator.py` (pembacaan metadata)
- `core/findings.py`, `core/document_manager.py`, `core/document_content_model.py`
- `core/evidence_manager.py`, `core/project_manager.py`, `core/data_paths.py`
- `core/client_registry.py`, `core/test_case_model.py`, `core/report_manager.py`
- `core/ai_provider.py`, `core/path_safety.py`, `core/security.py`
- `tools/run_tests_isolated.py`

Test (read-only, tidak diubah): `tests/test_documentation_generator.py`, `tests/test_document_generator.py`, `tests/test_document_manager.py`, `tests/test_document_content_model.py`, `tests/test_project_data_isolation.py`, `tests/test_ai_integration_manager.py`, `tests/test_ai_finding_explainer.py`, `tests/test_findings.py`, `tests/test_finding_classifier.py`, `tests/test_agent_menu_and_restriction.py`, `tests/test_agent_ai_scenario_menu.py`, `tests/test_report_manager.py`, `tests/test_evidence_manager.py`, `tests/test_isolated_runner.py`.

---

## 6. Files Changed

| File | Jenis | Perubahan |
|---|---|---|
| `modules/documentation_generator.py` | source | `client_id` opsional pada `generate_document_draft`, `list_project_document_drafts`, `_reports`, `_evidence_for_page`, `_make_uat_sections`, `_make_web_guide_sections`; helper `_projects_dir`; diteruskan ke `get_project`, `get_project_directory`, `list_evidence`, `verify_evidence`, `list_test_cases`, `create_document`, `list_documents` |
| `modules/ai_integration.py` | source | merge fallback `explain_findings` berbasis kontrak; `_deterministic_findings(findings, ai_error=None)`; hapus pembacaan `http_status` palsu; docstring kontrak |
| `modules/ai_finding_explainer.py` | source | hapus pembacaan `http_status`/`test_status`/`evidence_id` (tidak ada di `Finding`); prompt memakai `evidence_ids` tuple + `evidence_map`; docstring dikoreksi |
| `tests/test_b7_0_prerequisite_repair.py` | test (BARU) | 20 regression test: G-01, G-02, G-03, G-06, isolasi klien, legacy compatibility |
| `docs/AI_QA_ASSISTANT_CHECKPOINT_B7_0_PREREQUISITE_REPAIR_20261215.md` | dokumentasi (BARU) | laporan ini |

Tidak diubah: `agent.py`, OFFICE-10, `requirements*.txt`, dokumen baseline/roadmap/backlog.

Diff vs backup (perubahan B7-0 saja, bukan diff terhadap HEAD yang memuat pekerjaan pengguna):

| File | + | − |
|---|---|---|
| `modules/documentation_generator.py` | 65 | 21 |
| `modules/ai_integration.py` | 44 | 25 |
| `modules/ai_finding_explainer.py` | 26 | 25 |
| `agent.py` | 0 | 0 |

---

## 7. Backups

| Item | Nilai |
|---|---|
| Folder | `backups/before_b7_0_prerequisite_repair_20261215_094302/` |
| Manifest | `SHA256SUMS.txt` (hash asli + `MATCH`) |
| Lokasi | Di luar DataRoot; `backups/` di-`.gitignore` |
| Backup lama | Tidak ditimpa/dihapus |

Isi manifest (hash sebelum perubahan):

```text
5c825c3972e5d3c5dc7ecfa2842cc073146dac62038a72c62541aa7a65333796  MATCH  agent.py
d2305ca21ded460e79bf9f6154551011626dcad940b8e730084de72b27b01649  MATCH  modules\documentation_generator.py
86254667c4be2ca69eee8d648ff198543d11d8caa4308389aaa1ee3c92c63dcb  MATCH  modules\ai_integration.py
9fd85639ccd2666721d0603c9f61573185ac45c42d547e86da8a6f8c2b297ecb  MATCH  modules\ai_finding_explainer.py
```

`agent.py` di-backup sebagai pembanding meskipun tidak diubah; hash akhirnya tetap `5c825c39…3796`.

---

## 8. Perbaikan G-01 — Signature Menu 7

**Defect (VERIFIED pada kode pra-perbaikan):** `git show HEAD:agent.py` baris 1502/1518 (sekarang 1504/1520) mengirim `client_id=active_client_id`, sedangkan signature sebelum perbaikan adalah:

```text
generate_document_draft(project_id, document_type)
list_project_document_drafts(project_id, document_type=None)
```

Akibatnya opsi 1–4 selalu jatuh ke `except` dan mencetak `[INFO] Draft tidak dapat dibuat: ... unexpected keyword argument 'client_id'`; opsi 5 tidak memiliki `try` sehingga `TypeError` naik ke handler global.

**Perbaikan:** parameter `client_id=None` ditambahkan pada callee (bukan menghapus argumen di `agent.py`), sehingga:

- `agent.py` tidak perlu diubah dan tetap meneruskan namespace klien aktif;
- pemanggil lama tanpa `client_id` tetap berperilaku identik (legacy).

**Bukti eksekusi:**

- `inspect.signature` sekarang memuat `client_id` dengan default `None` (2 test).
- Menu 7 nyata (`agent.run_documentation_generator`) dengan input `1`, `n`, `6` mencetak `Draft dibuat:` dan **tidak** mencetak `[INFO] Draft tidak dapat dibuat`.
- Opsi `5` menampilkan draft yang baru dibuat.

---

## 9. Perbaikan G-06 — Propagasi client_id pada Draft

Rantai yang sebelumnya selalu legacy:

| Fungsi | Sebelum | Sesudah |
|---|---|---|
| `generate_document_draft` | `get_project(project_id)`, `_reports(project_id)`, `list_evidence(project_id)`, `create_document(...)` tanpa `client_id` | semua menerima `client_id` |
| `_reports` | `PROJECTS_DIR / project_id` | `get_project_directory(project_id, client_id=client_id)` |
| `_evidence_for_page` | `verify_evidence(project_id, evidence_id)` | `verify_evidence(..., client_id=client_id)` |
| `_make_uat_sections` | `list_test_cases(project_id, projects_dir=PROJECTS_DIR)` | `list_test_cases(project_id, projects_dir=_projects_dir(client_id), client_id=client_id)` |
| `list_project_document_drafts` | `list_documents(project_id, document_type)` | `list_documents(project_id, document_type, client_id=client_id)` |

Kompatibilitas dipertahankan secara eksplisit:

- `PROJECTS_DIR` tetap diimpor dan menjadi basis mode legacy, sehingga test lama yang mem-patch `modules.documentation_generator.PROJECTS_DIR` tetap bekerja (diverifikasi: 41 test dokumen lama PASS).
- `client_id=None` → perilaku lama tanpa perubahan struktur folder.

**Bukti eksekusi:** draft klien hanya muncul di `client_id` tersebut; klien kedua dan legacy melihat daftar kosong; evidence klien terpakai di section "Evidence observasi" hanya untuk namespace klien.

---

## 10. Perbaikan G-02 — KeyError pada Fallback explain_findings

**Root cause (VERIFIED pada backup kode lama):** `deterministic = self._deterministic_findings(findings)` mengembalikan **dict**, lalu diindeks `deterministic[i]` dengan `i` integer → `KeyError: 0` setiap kali `result.success is False` dan `fallback_to_deterministic` aktif.

Reproduksi pra-perbaikan (fake provider `is_available() == False`, explainer `enabled=True`):

```text
G-02: KeyError: 0
```

Test lama menyembunyikannya karena sub-config default `enabled=False` membuat explainer mengembalikan `success=True`.

**Perbaikan:** merge memakai kontrak `FindingExplanationResult`:

- ambil `enhanced_descriptions` yang benar-benar ada (termasuk hasil parsial);
- isi kekurangan per indeks dari `_simple_deterministic_findings()` (list), tanpa mengindeks dict;
- tidak pernah mengindeks melebihi panjang daftar;
- exception dari lapisan AI ditangkap dan diubah menjadi fallback deterministik dengan `ai_error` terisi;
- `explanations` selalu sepanjang `findings`; `requires_human_review` selalu `True`.

**Bukti eksekusi:** 9 test pada kelas `FindingExplanationFallbackTests` PASS (provider unavailable, partial coverage, crash, success, timeout, respons invalid, AI disabled, struktur return, non-mutasi findings).

---

## 11. Perbaikan G-03 — Metadata http_status yang Tidak Ada

**Kontrak aktual `core.findings.Finding`** (VERIFIED): field `finding_id, project_id, category, title, description, severity, confidence, status, source, url, evidence_ids, reproducibility, first_seen_at, last_seen_at, occurrence_count, fingerprint`. Tidak ada `http_status`, `test_status`, atau `evidence_id`.

**Defect:** `_build_evidence_context` dan `_deterministic_finding_explanation` (serta `_simple_deterministic_findings`) membaca atribut yang tidak ada. Pada objek normal hasilnya selalu kosong; pada objek yang dimonkey-patch, kode lama **mengarang** metadata:

```text
G-03 (kode lama): "Terdapat issue pada https://example.test/fail server memberikan respons HTTP 500 Halaman gagal dimuat."
```

**Perbaikan:** pembacaan dihapus (sesuai keputusan audit: tidak menambah field skema). Prompt hanya memakai metadata nyata: `URL` dan `Evidence ID` dari tuple `evidence_ids` + `Evidence File` dari `evidence_map`. Status HTTP yang tersedia di dalam `description` tetap ikut karena deskripsi diteruskan apa adanya — tidak ada derivasi atau rekonstruksi.

**Bukti eksekusi:**

- output deterministik untuk finding dengan phantom `http_status=500` tidak memuat `respons HTTP` maupun `status pengujian`;
- prompt tidak memuat `HTTP Status`/`Test Status`, tetapi memuat `Evidence ID: EV-001` dan `Evidence File (EV-001): evidence/shot.png`;
- `hasattr(finding, "http_status") == False` untuk objek normal.

---

## 12. Regression Tests yang Ditambahkan

File baru: `tests/test_b7_0_prerequisite_repair.py` (20 test, 4 kelas).

| Kelas | Test | Cakupan |
|---|---|---|
| `DocumentationDraftClientIdTests` (5) | signature `generate_document_draft`, signature `list_project_document_drafts`, legacy tanpa `client_id`, isolasi dua klien + legacy, evidence namespace klien | G-01, G-06, G-16 |
| `MenuDocumentationGeneratorTests` (3) | menu 7 membuat draft tanpa TypeError, menu 7 opsi 5 menampilkan draft, menu 7 menghormati `active_client_id` | G-01 (jalur nyata) |
| `FindingExplanationFallbackTests` (9) | provider unavailable, partial AI coverage, explainer crash, AI success, provider timeout, respons invalid, AI disabled, struktur return stabil, findings tidak dimutasi | G-02, G-05 |
| `FindingMetadataTruthfulnessTests` (3) | kontrak `Finding` tanpa field phantom, anti-fabrikasi HTTP status, prompt hanya metadata nyata | G-03 |

Catatan desain test:

- Menu 7 diuji dengan memanggil **fungsi menu asli** (bukan reimplementasi), sehingga regresi `TypeError` benar-benar tertangkap.
- Semua test storage memakai temporary DataRoot per test (patch `DATA_ROOT` + `PROJECTS_DIR` pada modul terkait) dan dijalankan melalui `tools/run_tests_isolated.py`.
- Provider AI selalu fake (`AIProvider` subclass); tidak ada network.
- Deviasi dari saran design (`tests/test_agent_documentation_menu.py` + tambahan di `tests/test_ai_integration_manager.py`): digabung dalam satu modul B7-0 agar bukti satu checkpoint berada di satu tempat dan file test milik pengguna tidak diubah. Tidak ada test lama yang dihapus/diubah.

---

## 13. Acceptance Criteria B7-0 (11 Kriteria)

Rekonstruksi dari Section 18 design checkpoint dan ruang lingkup perbaikan (lihat catatan Section 1).

| # | Kriteria | Status | Bukti |
|---|---|---|---|
| A1 | `generate_document_draft` menerima `client_id` opsional `None`; pemanggil legacy tidak berubah | **VERIFIED** | signature test, legacy test, 41 test dokumen lama PASS |
| A2 | `list_project_document_drafts` menerima `client_id` opsional `None` | **VERIFIED** | signature test, list test legacy/klien |
| A3 | Menu 7 opsi 1–4 tidak lagi `TypeError`; draft benar-benar dibuat | **VERIFIED** | `test_menu_7_creates_draft_without_typeerror`, output `Draft dibuat:` |
| A4 | Menu 7 opsi 5 menampilkan draft yang dibuat | **VERIFIED** | `test_menu_7_lists_created_draft` |
| A5 | Draft/evidence/test-case mengikuti namespace klien; dua klien dan legacy tidak saling bocor | **VERIFIED** | isolasi dua klien + evidence klien |
| A6 | `explain_findings` dengan explainer `enabled=True` + provider down tidak crash/`KeyError`; hasil sejajar | **VERIFIED** | reproduksi pra-perbaikan + test fallback |
| A7 | Fallback deterministik untuk crash/timeout/respons invalid/partial; `requires_human_review=True`; struktur return stabil; findings tidak dimutasi | **VERIFIED** | 9 test kelas fallback |
| A8 | Tidak ada pembacaan/fabrikasi `http_status`/`test_status`/`evidence_id` palsu; metadata nyata tetap dipakai | **VERIFIED** | 3 test metadata + reproduksi teks palsu kode lama |
| A9 | Regression test dijalankan dan PASS (modul baru, targeted, full suite) | **VERIFIED** | 20 / 190 / 1025 test PASS (1 skip) |
| A10 | OFFICE-10 identik dan `agent.py` tidak berubah | **VERIFIED** | SHA-256 identik; hash `agent.py` == backup |
| A11 | Tidak ada AI live/network, `AI_QA_AI_ENABLED` default False, tanpa dependency baru, temporary DataRoot, tanpa commit/push | **VERIFIED** | grep import jaringan, env default, status Git |

Tidak ada kriteria yang **BLOCKED** pada ruang lingkup B7-0. Verifikasi live AI (G17/G18) berada di luar B7-0 dan tetap **BLOCKED** (Section 19).

---

## 14. Tests Executed dan Hasil Aktual

Runner: `.venv-scanner\Scripts\python.exe tools\run_tests_isolated.py` (menetapkan `AI_QA_DATA_DIR` sementara dan `AI_QA_TEST_RUNNER_ACTIVE=1` sebelum import apa pun). `PYTHONDONTWRITEBYTECODE=1`.

| # | Perintah | Hasil |
|---|---|---|
| T1 | `python tools/run_tests_isolated.py tests.test_b7_0_prerequisite_repair -v` | **Ran 20 tests — OK**, 0.402s |
| T2 | `python tools/run_tests_isolated.py tests.test_b7_0_prerequisite_repair tests.test_documentation_generator tests.test_document_generator tests.test_document_manager tests.test_document_content_model tests.test_project_data_isolation tests.test_ai_integration_manager tests.test_ai_finding_explainer tests.test_findings tests.test_finding_classifier tests.test_agent_menu_and_restriction tests.test_agent_ai_scenario_menu tests.test_report_manager tests.test_evidence_manager` | **Ran 189 tests — OK**, 4.354s |
| T3 | `python tools/run_tests_isolated.py` (full suite) | **Ran 1025 tests — OK (skipped=1)**, 147.837s |
| T4 | Ulang setelah normalisasi baris kosong (whitespace-only) pada `documentation_generator.py`: T2 + `tests.test_isolated_runner` | **Ran 190 tests — OK**, 4.569s |
| T5 | `python -m py_compile` pada 3 source + 1 test baru | **OK** |
| T6 | Reproduksi pra-perbaikan memakai backup (script sementara di luar repo) | `G-01` signature tanpa `client_id`; `G-02` `KeyError: 0`; `G-03` teks "server memberikan respons HTTP 500" |

Urutan eksekusi yang jujur: T1 → T2 (189) → T3 (full) → edit whitespace-only → T4 (190). T3 dijalankan **sebelum** edit whitespace terakhir; edit tersebut tidak mengubah token/semantik dan T4 memverifikasi ulang seluruh area terdampak. Full suite tidak diulang setelah edit whitespace.

Tidak ada FAIL/ERROR pada eksekusi final. 1 skip pada full suite berasal dari mekanisme skip yang sudah ada (bukan test B7-0).

---

## 15. Verification Results (Hash, Diff, Format)

### 15.1 OFFICE-10 (harus identik)

| File | SHA-256 | Status |
|---|---|---|
| `core/document_viewer.py` | `71230de7a9f76f26eac55812744bb488c8773a22af6a37b5170ac8d72780faf2` | **IDENTIK** dengan nilai sebelum B7-0 |
| `tests/test_b2_5_document_viewer_path_safety.py` | `71976b010027e862a368bec13e543af611fe4d5d3afe7bf757c7f64168d42e65` | **IDENTIK** |

### 15.2 Hash file yang berubah (setelah perbaikan)

| File | SHA-256 |
|---|---|
| `agent.py` (tidak berubah) | `5c825c3972e5d3c5dc7ecfa2842cc073146dac62038a72c62541aa7a65333796` (= backup) |
| `modules/documentation_generator.py` | `ece8ea3b41641a33d2fbaa6baa5c2ce64c9b34b10170e029833b162e9ba74170` |
| `modules/ai_integration.py` | `7e3a9e468021fdff7d44c2a8a852b61aa05c36ce14b171276d17069bc3b533ca` |
| `modules/ai_finding_explainer.py` | `1476bbf88d8bfa0442b80aa09778ce3c6ca047dd0e6e8fd559b326b3076bd53d` |
| `tests/test_b7_0_prerequisite_repair.py` | `71dc57ea2b4e7d2cb8f499946e3363af54bf53b4738bb09d0d835a380d66cc4a` |

### 15.3 Git dan integritas

- HEAD tetap `cd5f2808e3e8181dac222fa2be92d3cad62e4c41`; branch `master`; upstream `origin/master`; **0 staged**.
- Modified akhir: **14** = 13 pekerjaan pengguna + `modules/documentation_generator.py` (B7-0). `modules/ai_integration.py` dan `modules/ai_finding_explainer.py` tetap terhitung modified karena memuat pekerjaan pengguna + B7-0.
- Untracked akhir: **207** = 205 sebelumnya + `tests/test_b7_0_prerequisite_repair.py` + laporan checkpoint ini.
- Tidak ada commit/push (`## master...origin/master`, tanpa commit baru).
- Backup diverifikasi dengan manifest `MATCH` sebelum edit; file backup tidak diubah setelahnya.

### 15.4 Secret scan

Pola yang dipindai pada 3 source yang berubah + test baru: `api_key=`, `sk-…`, `Bearer …`, `password=`, `token=…`, `OPENROUTER_API_KEY=…`. Hasil: **tidak ada hit**. Tidak ada kredensial, cookie, token, atau data klien di test/report.

---

## 16. Format Results

| File | Encoding | BOM | Line endings | Catatan |
|---|---|---|---|---|
| `modules/documentation_generator.py` | UTF-8 | Tidak | CRLF 615 / LF-only 0 | Konvensi CRLF dipertahankan |
| `modules/ai_integration.py` | UTF-8 | Tidak | CRLF 0 / LF-only 472 | Konvensi LF dipertahankan |
| `modules/ai_finding_explainer.py` | UTF-8 | Tidak | CRLF 0 / LF-only 448 | Konvensi LF dipertahankan |
| `tests/test_b7_0_prerequisite_repair.py` | UTF-8 | Tidak | LF-only | Konsisten dengan `tests/test_ai_integration_manager.py` (LF) |
| `agent.py` | UTF-8 | Tidak | CRLF 2252 | Tidak disentuh |

Tidak ada churn line-ending: jumlah CRLF pada `documentation_generator.py` bertambah hanya karena baris baru. `core.autocrlf=true` hanya menghasilkan peringatan normal Git untuk file LF; tidak ada konversi paksa yang dilakukan tool.

---

## 17. Security dan Regression Considerations

| Kontrol | Status | Bukti |
|---|---|---|
| AI default off | **VERIFIED** | `AI_QA_AI_ENABLED` default `False` (`modules/ai_integration.py:79`, `core/ai_provider.py:97`); env shell kosong |
| Tidak ada network call baru | **VERIFIED** | tidak ada import `requests`/`urllib`/`http.client`/`socket` pada file yang diubah; semua test memakai fake provider |
| Tidak ada dependency baru | **VERIFIED** | hanya stdlib + modul internal; tidak ada perubahan `requirements*.txt` |
| Isolasi klien | **VERIFIED** | test dua klien + legacy + evidence namespace klien |
| Temporary DataRoot | **VERIFIED** | `tools/run_tests_isolated.py`; `tests.test_isolated_runner` PASS di T4 |
| OFFICE-10 tidak berubah | **VERIFIED** | SHA-256 identik |
| Tidak ada operasi Git destruktif | **VERIFIED** | hanya perintah read-only + `--no-index` diff |
| Tidak ada rahasia di log/report | **VERIFIED** | secret scan bersih; output test hanya finding sintetis |

Regresi fungsional yang diperiksa: pembuatan draft legacy (UAT/UAT_Web/UAT_CMS/User_Guide_Web/User_Guide_CMS), approve/acknowledge/DOCX (test lama), menemukan evidence, test-case enrichment, dan struktur return `explain_findings` yang dipakai modul lain.

---

## 18. Out-of-Scope Findings (Ditemukan, Tidak Diperbaiki)

| ID | Lokasi | Temuan | Dampak | Tindakan |
|---|---|---|---|---|
| OOS-01 | `modules/ai_q_report_enhancer.py:178-179`, `:266-267` | Pembacaan `http_status` dengan `hasattr` — selalu `False` untuk `Finding`, jadi dead code/misinformatif | Tidak mengarang data karena dijaga `hasattr`, tetapi docstring/ekspektasi menyesatkan | Tidak diubah (di luar file B7-0); catat untuk B7-2/B7-3 |
| OOS-02 | `core/ai_provider.py:252, :270` | `OpenRouterProvider` memakai base URL hardcoded dan mengabaikan `AIConfig.endpoint`; docstring `modules/ai_integration.py:3` menyebut "No cloud requests" | Risiko kepatuhan/portabilitas | Sudah tercatat pada audit desain; tidak diubah |
| OOS-03 | `docs/AI_QA_ASSISTANT_PROJECT_CONTROL_BASELINE.md`, `docs/V1_RELEASE_ACCEPTANCE_CRITERIA.md` | Konflik baseline: jumlah regresi 1006 vs 980 vs 977; B4 NO-GO vs B8 COMPLETE; V1-C4.4 NOT VERIFIED vs VERIFIED | Perencanaan/status release membingungkan | Tidak diubah (dilarang mengubah histori diam-diam) |
| OOS-04 | `modules/documentation_generator.py` sebelum `_make_web_guide_sections` | Tidak ada baris kosong pemisah antar-fungsi (gaya, pre-existing) | Kosmetik | Tidak diubah agar diff minimal |
| OOS-05 | `modules/documentation_generator.py:445` | `_make_cms_guide_sections(project, records)` tidak menerima `client_id` | Aman: fungsi tidak mengakses storage/evidence | Tidak perlu diubah |
| OOS-06 | Design Section 19 menyebut `tests/test_agent_documentation_menu.py` | Nama file test berbeda dari saran design | Tidak ada dampak teknis | Digabung ke `tests/test_b7_0_prerequisite_repair.py`; dicatat di Section 12 |

---

## 19. Remaining Limitations, Label Policy, dan Dampak V1/B7

### 19.1 Label dan batas verifikasi

| Item | Label | Alasan |
|---|---|---|
| Perbaikan G-01/G-02/G-03/G-06 | **VERIFIED** | Diuji dengan eksekusi nyata pada kode sekarang |
| Pre-fix evidence | **VERIFIED** | Direproduksi dari backup kode pra-perbaikan |
| AI live (Ollama/OpenRouter) | **BLOCKED / NOT RUN** | Tidak ada runtime/model; tidak ada `OPENROUTER_API_KEY`; dilarang melakukan request provider |
| V1-C1.1 (AI analysis tanpa hasil buatan) | **NOT VERIFIED** | Butuh live + E2E (G17/G18); mock tidak boleh menutupnya |
| V1-C2.6 (User Guide Web by AI) | **NOT VERIFIED** | B7-1…B7-5 belum dikerjakan; definisi draft masih OD-02 |
| V1-C4.4 (full regression) | **REPORTED (B8) + VERIFIED (run ini)** | Run ini PASS, tetapi konflik baseline belum diselesaikan; jangan ubah histori |
| B7-1…B7-5 | **NOT STARTED** | Di luar instruksi |
| Progres B0–B8 | **Tidak berubah** | Menulis kode perbaikan bukan alasan menaikkan persentase |

### 19.2 Keterbatasan yang tersisa

1. Tidak ada verifikasi live provider; kualitas narasi AI tidak dinilai.
2. Menu 7 hanya diuji untuk jalur UAT_Web; UAT_CMS/User_Guide_CMS tercakup di test engine lama, bukan jalur menu baru.
3. Full suite dijalankan sekali, bukan matriks berulang/lingkungan lain.
4. `tests/test_b7_0_prerequisite_repair.py` membuat client registry di temporary DataRoot; belum diuji terhadap DataRoot produksi berisi banyak klien.
5. Konflik baseline dokumen (OOS-03) tetap ada dan harus diselesaikan oleh pemilik proyek, bukan oleh agen.

---

## 20. Pending Decisions, Next Checkpoint, dan Final Recommendation

### 20.1 Pending decisions (tidak berubah)

| ID | Keputusan | Status | Memblokir |
|---|---|---|---|
| OD-01 | Modul baru `modules/ai_workflow.py` vs memperluas `ai_integration.py` | Sudah dipilih A (design), belum diimplementasikan | B7-1 |
| OD-02 | Definisi "dokumen draft" untuk V1-C2.6 | Terbuka | B7-3, penutupan V1-C2.6 |
| OD-03 | Model/provider live untuk verifikasi | Terbuka (runtime tidak tersedia) | G17/G18 |
| OD-04 | Batas biaya/privasi provider cloud | Terbuka | B7-4/B7-5 |

### 20.2 Next checkpoint

**B7-1 — Kontrak AI-off** (`modules/ai_workflow.py`, skema `AIFindingAnalysisRecord`, mode deterministik) membutuhkan persetujuan eksplisit pengguna sebelum ada perubahan kode. Jangan mulai tanpa instruksi.

### 20.3 Final recommendation

- **B7-0 selesai** untuk ruang lingkup yang disetujui: empat prasyarat diperbaiki, 20 regression test ditambahkan, targeted + full suite PASS, OFFICE-10 dan pekerjaan pengguna utuh.
- **Jangan** menaikkan status V1-C1.1/V1-C2.6, persentase B7, atau progres proyek berdasarkan checkpoint ini.
- Langkah berikutnya yang aman: review laporan ini, lalu putuskan apakah B7-1 dimulai (membutuhkan izin mengubah kode dan penambahan `modules/ai_workflow.py`).
- Tidak ada commit/push yang dilakukan; seluruh perubahan tetap di working tree untuk direview.

---

### 20.4 Perintah verifikasi yang dapat diulang

```powershell
# 1. Isolasi DataRoot + full regression
$env:PYTHONDONTWRITEBYTECODE="1"
& .venv-scanner\Scripts\python.exe tools\run_tests_isolated.py

# 2. Hanya B7-0
& .venv-scanner\Scripts\python.exe tools\run_tests_isolated.py tests.test_b7_0_prerequisite_repair -v

# 3. OFFICE-10
(Get-FileHash core\document_viewer.py -Algorithm SHA256).Hash.ToLower()
(Get-FileHash tests\test_b2_5_document_viewer_path_safety.py -Algorithm SHA256).Hash.ToLower()

# 4. Status Git (read-only)
git status --porcelain -uall
git rev-parse HEAD
```
