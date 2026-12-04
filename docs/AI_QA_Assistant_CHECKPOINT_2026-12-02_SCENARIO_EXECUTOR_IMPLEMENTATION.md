# AI QA Assistant — Implementasi Perbaikan Scenario Generator → Review → Test Run

**Document ID:** AI_QA_Assistant_CHECKPOINT_2026-12-02_SCENARIO_EXECUTOR_IMPLEMENTATION
**Date:** 2 December 2026 (Asia/Jakarta)
**Type:** Implementation report (P0–P6)
**Protocol applied:** `docs/OPENCODE_WORKING_PROTOCOL.md` v1.1
**Basis:** `docs/AI_QA_Assistant_CHECKPOINT_2026-12-02_SCENARIO_EXECUTOR_REPAIR_PLAN.md`
**Keputusan yang disetujui:** D1–D8 (tanpa perubahan)

---

## 1. Status dan Ruang Lingkup

**Status: VERIFIED (implementasi dan pengujian P0–P6)**
**Status demo: UNKNOWN / BELUM SIAP** — P7 (regenerasi Test Case dan demo menggunakan DataRoot pengguna) **tidak dijalankan**, sesuai instruksi.

| Tahap | Pekerjaan | Status |
| --- | --- | --- |
| P0 | Backup bertimestamp + SHA256_BEFORE.txt | VERIFIED |
| P1 | `approve_test_case` + `can_promote_to_executable` + unit tests | VERIFIED |
| P2 | Executor: inspect per target, guard `about:blank`, guard zero-step, title, image, anchor, selector | VERIFIED |
| P3 | Generator: navigate, title step, selector UI, broken → UNSUPPORTED, refresh terbatas | VERIFIED |
| P4 | Menu 14 (Approve & executable) + output `refreshed` di menu 13 | VERIFIED (compile + test suite; menu tidak diuji interaktif) |
| P5 | Regression/integration tests | VERIFIED |
| P6 | Full isolated suite | VERIFIED (607 test, 1 error pre-existing) |
| P7 | Regenerasi + demo DataRoot pengguna | **TIDAK DIJALANKAN** (sesuai instruksi) |

Batasan yang dipatuhi: semua test memakai DataRoot sementara melalui `tools/run_tests_isolated.py`; tidak ada akses website eksternal; tidak ada perubahan origin guard, rate limit, batas 403, atau otorisasi `frontend, read_only`; tidak ada `click`/`fill`/`custom` yang diaktifkan; tidak ada commit/push; tidak ada Unified QA/Test Run terhadap DataRoot pengguna.

---

## 2. Backup (P0)

| Item | Nilai |
| --- | --- |
| Folder | `backups/before_scenario_executor_repair_20261202_110541/` |
| File | 9 file target (source + test) |
| Manifest | `SHA256_BEFORE.txt` |
| Verifikasi | 9/9 hash salinan backup cocok dengan manifest (**BACKUP_INTEGRITY_OK**) |
| Backup lama | Tidak ditimpa; folder baru bertimestamp |

File yang dibackup: `agent.py`, `core/test_case_model.py`, `core/test_execution_engine.py`, `core/test_scenario_generator.py`, `tests/test_test_case_model.py`, `tests/test_test_execution_engine.py`, `tests/test_test_scenario_generator.py`, `tests/test_test_run_manager.py`, `tests/test_documentation_generator.py`.

Perbandingan akhir terhadap backup menunjukkan **tepat 9 file** berubah; tidak ada file lain yang berubah karena tugas ini.

---

## 3. File yang Diubah

| File | Baris (+/− vs backup) | Ringkasan |
| --- | --- | --- |
| `core/test_case_model.py` | +94 / −0 | `PROMOTABLE_ACTIONS`, `can_promote_to_executable`, `approve_test_case`; `set_test_case_review` tidak diubah |
| `core/test_execution_engine.py` | +216 / −6 | inspect per target, guard `about:blank`, guard zero-step, helper image/anchor/selector |
| `core/test_scenario_generator.py` | +191 / −92 | navigate sebelum inspect, title step, selector UI dinamis, broken → UNSUPPORTED, refresh terbatas |
| `agent.py` | +26 / −10 | Menu 14: `Approve` dan `Approve & executable`; menu 13: `Diperbarui`; hint menu 12 |
| `tests/test_test_case_model.py` | +106 / −1 | 7 test approval/promotion |
| `tests/test_test_execution_engine.py` | +206 / −7 | 15 test inspect/executor + server fixture PNG |
| `tests/test_test_scenario_generator.py` | +143 / −0 | 9 test generator + refresh policy |
| `tests/test_test_run_manager.py` | +66 / −1 | 2 test integrasi approval → run |
| `tests/test_documentation_generator.py` | +42 / −0 | 1 test dokumentasi langkah baru |

Tidak ada perubahan pada: `core/test_run_manager.py`, `modules/frontend_scanner.py`, `core/playwright_request_guard.py`, `core/request_safety.py`, `core/authorization_manager.py`, skema `TestCase`/`TestStep`/`TestRun`/`TestExecutionResult`, dan format report.

---

## 4. Perilaku Sebelum vs Sesudah (terimplementasi)

### 4.1 Executor (`core/test_execution_engine.py`)

| Kasus | Sebelum | Sesudah |
| --- | --- | --- |
| `inspect` di `about:blank`/belum navigasi | `passed` | `needs_review` + "Halaman belum dinavigasi; langkah inspect tidak dapat dinilai." |
| `inspect document.title`, judul ada | `passed` (tanpa cek) | `passed` + judul (maks 120 karakter, disanitasi) |
| `inspect document.title`, judul kosong | `passed` | `failed` "Judul halaman kosong." |
| `inspect img`, ada gambar rusak (`naturalWidth=0`, `complete`) | `passed` | `failed` + `images=N ok=N broken=N pending=N` |
| `inspect img`, semua termuat | `passed` | `passed` + hitungan |
| `inspect img`, belum termuat/lazy atau timeout `load` | `passed` | `needs_review` + hitungan |
| `inspect img`, tidak ada `<img>` | `passed` | `needs_review` "Tidak ada elemen <img> pada halaman." |
| `inspect a[href]`, anchor `#id` valid / `#` | `passed` | `passed` |
| `inspect a[href]`, anchor `#id` tanpa target | `passed` | `failed` "Anchor tanpa target." |
| `inspect a[href]`, tautan internal/eksternal/special/`mailto:`/kosong | `passed` | `needs_review` (tanpa request tambahan) |
| `inspect a[href]`, tidak ada tautan | `passed` | `needs_review` |
| `inspect "nav, button"` semua ada | `passed` | `passed` + hitungan per selector |
| `inspect "nav, button"`, `button` tidak ada | `passed` | `failed` + selector yang hilang |
| `inspect` selector tidak valid | `passed` | `needs_review` |
| Test Case `executable` tanpa step | `passed` (vacuous pass) | `needs_review` "Test case tidak memiliki langkah yang dapat dieksekusi." |

Catatan teknis:
- Inspeksi **DOM-only**: tidak ada `page.request`, `fetch`, atau navigasi tambahan; tidak ada request keluar saat memeriksa anchor eksternal/internal.
- Evaluasi gambar/anchor memakai `evaluate_all` dengan fungsi JS statis di modul (tidak ada interpolasi nilai `href`/selector ke dalam string JS).
- `wait_for_load_state("load")` dibatasi `min(timeout_ms, 5000)` dan hanya untuk inspeksi gambar; timeout menjadi `needs_review`.
- Agregasi status keseluruhan tidak berubah: `blocked` > `failed` > `needs_review` > `passed`, lalu `skipped` bila tidak ada langkah tereksekusi.

### 4.2 Generator (`core/test_scenario_generator.py`)

| Kategori | Sebelum | Sesudah |
| --- | --- | --- |
| `page_load` | `navigate` → `screenshot` | `navigate` → `inspect document.title` → `screenshot` |
| `image_check` | `inspect img` di `about:blank` | `navigate` ke halaman discovery → `inspect img` |
| `link_check` | `inspect a[href]` di `about:blank` | `navigate` → `inspect a[href]`; ekspektasi menyebut anchor |
| `ui_component` | target tetap `"nav, button, form"`, ekspektasi AND | target/ekspektasi hanya komponen yang ada (mis. `"nav, button"`); halaman target = halaman yang memiliki komponen |
| Halaman tanpa komponen UI | tidak ada kasus | tidak ada kasus (tidak berubah) |
| `image_results`/`link_results` tanpa halaman discovery | kasus dibuat tanpa target navigasi | kasus tidak dibuat; `skipped` bertambah |
| Broken image/link (temuan discovery) | `needs_review` + step `inspect <url>` | `unsupported`, tanpa step, teks "Temuan discovery: … perlu ditinjau." |
| Regenerasi | duplikat selalu dilewati | kasus `rule_based` yang **belum pernah direview** di-refresh in-place; `refreshed` dilaporkan |
| Kasus approved/rejected | tidak disentuh | tetap tidak disentuh (tidak berubah) |

Refresh hanya berlaku bila seluruh kondisi terpenuhi: `generated_by=rule_based`, `review_status=needs_review`, `reviewed_by` kosong, `reviewed_at` kosong. Perubahan yang ditulis hanya `steps`, `expected_result`, `description`, dan `automation_status` bila berbeda; keputusan review manusia tidak pernah ditimpa.

### 4.3 Approval (`core/test_case_model.py` + `agent.py`)

| Skenario | Sebelum | Sesudah |
| --- | --- | --- |
| Approve kasus executable | approved, automation tetap | sama, lewat `approve_test_case(make_executable=False)` |
| Approve kasus `needs_review` dengan step read-only | approved tetapi tidak pernah dieksekusi | opsi `[2] Approve & executable` mempromosikan ke `executable` |
| Approve kasus dengan `click`/`fill`/`custom` | tidak ada jalur promosi | promosi ditolak `ValueError`, tidak ada penulisan |
| Approve kasus tanpa step | bisa menjadi executable lewat edit manual lalu "passed" | promosi ditolak; eksekusi menghasilkan `needs_review` |
| Approve kasus `unsupported` | — | promosi ditolak |
| Reviewer kosong | `ValueError` | tetap `ValueError` |
| Eksekusi menu 12 | filter `approved` + `executable` | tidak berubah (satu-satunya jalur eksekusi) |

`set_test_case_review` dipertahankan tanpa perubahan untuk kompatibilitas. `PROMOTABLE_ACTIONS` = `{navigate, assert_visible, assert_text, screenshot, wait, inspect}` dan dijaga identik dengan `_READ_ONLY_ACTIONS` oleh test T-31.

---

## 5. Kepatuhan Keputusan D1–D8

| ID | Keputusan | Implementasi | Bukti |
| --- | --- | --- | --- |
| D1 | `inspect` per target | `_execute_inspect` + helper title/image/anchor/selector | engine test T-01..T-15 |
| D2 | Tautan internal tidak diverifikasi ulang; `needs_review` | `_classify_anchor_href` tanpa request | T-11 (hits `/other` = 0), T-12 |
| D3 | Judul kosong = `failed`; judul tak terbaca = `needs_review` | `_inspect_title` | T-03 (+ jalur `PlaywrightError`) |
| D4 | `ui_component` AND hanya untuk komponen yang ada | `ui_selectors` dari `component_counts` | T-21..T-23 |
| D5 | Promosi hanya step non-kosong & read-only | `can_promote_to_executable` | T-27..T-30, T-31 |
| D6 | Broken image/link → `UNSUPPORTED` | generator blok 3 dan 4 | T-24 |
| D7 | Refresh hanya `rule_based` yang belum direview | `_is_refreshable` | T-25, T-26 |
| D8 | Tidak ada navigasi implisit di executor | guard `about:blank` → `needs_review` | T-01 |

Tidak ada keputusan yang diubah secara diam-diam.

---

## 6. Regression Test: Hasil Aktual

Semua test dijalankan dengan:

```text
.venv-scanner\Scripts\python.exe tools\run_tests_isolated.py <modul>
```

| ID | Test (aktual) | Hasil |
| --- | --- | --- |
| T-01 | `test_inspect_without_navigation_needs_review` | PASS |
| T-02 | `test_page_load_with_title_passes` | PASS |
| T-03 | `test_page_load_empty_title_failed` | PASS |
| T-04 | `test_http_error_handled` (404) | PASS (sudah ada) |
| T-05 | `test_forbidden_blocked` (403) | PASS (sudah ada) |
| T-06 | `test_image_inspection_broken_image_failed` | PASS |
| T-07 | `test_image_inspection_all_loaded_passed` | PASS |
| T-08 | `test_image_inspection_without_images_needs_review` | PASS |
| T-09 | `test_anchor_inspection_valid_passed` | PASS |
| T-10 | `test_anchor_inspection_missing_target_failed` | PASS |
| T-11 | `test_anchor_inspection_internal_link_no_extra_request` | PASS |
| T-12 | `test_anchor_inspection_external_link_no_request` | PASS |
| T-13 | `test_ui_selector_inspection_all_present_passed` | PASS |
| T-14 | `test_ui_selector_inspection_missing_component_failed` | PASS |
| T-15 | `test_invalid_selector_needs_review` | PASS |
| T-16 | `test_zero_step_executable_needs_review` | PASS |
| T-17 | `test_state_changing_skipped` | PASS (sudah ada) |
| T-18 | `test_page_load_has_navigate_title_screenshot` | PASS |
| T-19 | `test_image_check_navigates_before_inspect` | PASS |
| T-20 | `test_link_check_navigates_before_inspect` | PASS |
| T-21 | `test_ui_selector_matches_discovered_components` | PASS |
| T-22 | `test_ui_selector_form_only` | PASS |
| T-23 | `test_ui_selector_absent_when_no_components` | PASS |
| T-24 | `test_broken_findings_are_unsupported` | PASS |
| T-25 | `test_regeneration_refreshes_unreviewed_rule_based_case` | PASS |
| T-26 | `test_regeneration_does_not_touch_approved_case` | PASS |
| T-27 | `test_approve_and_promote_executable` | PASS |
| T-28 | `test_promotion_rejected_for_state_changing_step` | PASS |
| T-29 | `test_promotion_rejected_without_steps` | PASS |
| T-30 | `test_approval_requires_reviewer` | PASS |
| T-31 | `test_promotable_actions_match_engine` | PASS |
| T-32 | `test_approved_but_not_executable_is_not_run` | PASS |
| T-33 | `test_promoted_case_is_executed` | PASS |
| T-34 | Full isolated suite | 0 kegagalan baru; 1 error pre-existing (lihat §7) |
| T-35 | DataRoot pengguna | Tidak diakses/diubah; runner menetapkan `AI_QA_DATA_DIR` ke direktori temporer sebelum import |
| T-36 | `test_uat_rows_show_new_generated_steps` | PASS |

Tambahan test di luar daftar ID (tetap dalam scope): `test_approve_without_promotion_keeps_automation`, `test_promotion_rejected_for_unsupported`, `test_can_promote_reports_reason`.

---

## 7. Hasil Eksekusi Test

| Tahap | Perintah | Hasil |
| --- | --- | --- |
| P1 | `... run_tests_isolated.py tests.test_test_case_model` | Ran 32, OK |
| P2 | `... run_tests_isolated.py tests.test_test_execution_engine` | Ran 26, OK (setelah T-31 menjadi 27, OK) |
| P3 | `... run_tests_isolated.py tests.test_test_scenario_generator` | Ran 25, OK |
| P4 | `python -m py_compile` 8 file | COMPILE OK |
| P5 | `... run_tests_isolated.py tests.test_test_run_manager tests.test_test_execution_engine` | Ran 39, OK |
| P5 | `... run_tests_isolated.py tests.test_documentation_generator` | Ran 5, OK |
| **P6** | `... run_tests_isolated.py` (seluruh suite) | **Ran 607 tests — 603 passed, 0 failed, 1 error, 3 skipped** |

Error pada P6 **hanya** satu dan pre-existing, tidak terkait perubahan ini:

```text
ERROR: test_matrix_has_22_unique_planning_scenarios
       (test_fr_scenario_evidence_crosswalk.FRScenarioEvidenceCrosswalkTests)
IndexError: list index out of range
  tests/test_fr_scenario_evidence_crosswalk.py:25
```

Test tersebut membaca heading `## 6. Test Scenario Matrix` pada `docs/REQUIREMENTS_TEST_MATRIX.md`; berkas itu sudah berubah sebelum tugas ini (status Git `M`) dan tidak disentuh pada P0–P6.

Catatan kejujuran angka: baseline yang tercatat sebelumnya adalah **REPORTED 571 test** (rincian 570 pass + 1 error + 3 skipped tidak konsisten secara aritmetika). Pada pengukuran aktual sekarang: **607 test**. Jumlah test baru yang ditambahkan pada tugas ini adalah **34** (7 model, 15 executor, 9 generator, 2 run manager, 1 dokumentasi); selisih 2 test terhadap baseline REPORTED tidak dapat direkonstruksi tanpa mengembalikan working tree, sehingga dilaporkan sebagai perbedaan yang tidak dijelaskan, bukan diklaim sebagai nol.

---

## 8. Kriteria Penerimaan

| ID | Kriteria | Status | Bukti |
| --- | --- | --- | --- |
| AC-1 | Tidak ada inspect palsu | TERPENUHI | T-01; tidak ada jalur `passed` sebelum guard |
| AC-2 | Page load utuh (2xx+judul, judul kosong, 404, 403, timeout) | TERPENUHI | T-02..T-05; timeout navigasi sudah `needs_review` |
| AC-3 | Image/link/UI menavigasi dulu | TERPENUHI | T-18..T-20 |
| AC-4 | Hash link benar, tanpa request tambahan | TERPENUHI | T-09..T-12 |
| AC-5 | Halaman tanpa form benar | TERPENUHI | T-21..T-23 |
| AC-6 | Approval menggerakkan eksekusi tanpa melewati review | TERPENUHI | T-27..T-33 |
| AC-7 | Tidak ada pelebaran keamanan | TERPENUHI | Desain DOM-only; test T-11/T-12; guard/origin tidak diubah |
| AC-8 | Isolasi test | TERPENUHI | Runner temp DataRoot; P6 dijalankan dengan runner |
| AC-9 | Kejujuran status | TERPENUHI | Zero-step → `needs_review`; summary menu 12 tetap menampilkan needs_review |
| AC-10 | Dokumentasi | TERPENUHI | Dokumen ini |

---

## 9. Temuan di Luar Scope (dilaporkan, tidak diperbaiki)

1. **`agent.py` memakai string `"\\n"` literal** pada beberapa `print` (mis. `print("\\nTidak ada test case …")`, `print("\\nBelum ada proyek aktif.")`), sehingga pengguna melihat teks `\n` alih-alih baris baru. Ditemukan saat menyunting; baris tersebut tidak diubah karena berada di luar scope perbaikan ini.
2. **Duplikasi `_make_project`** di `tests/test_test_case_model.py` (dua definisi identik/berbeda minor, sudah ada sebelum tugas). Tidak dihapus agar diff tetap minimal; tidak memengaruhi hasil test.
3. **`update_test_case` diimpor di `agent.py` tetapi tidak dipakai** (pre-existing).
4. **Ekspektasi `expected_result` berbentuk teks bebas tetap tidak dijalankan executor**; hanya ekspektasi yang dipetakan ke langkah (`document.title`, `img`, `a[href]`, selector) yang benar-benar diuji.
5. **Screenshot tidak dinilai secara visual**; yang diverifikasi hanya bahwa file dibuat dan evidence terdaftar.

---

## 10. Batasan dan Sisa Gap

| Item | Status setelah implementasi |
| --- | --- |
| 4 Test Case lama di DataRoot pengguna | **Belum diregenerasi**; masih berisi langkah lama. Jika dieksekusi, `inspect` akan menghasilkan `needs_review` (bukan false-pass). Perlu P7. |
| Tautan internal: status HTTP tidak diverifikasi ulang saat eksekusi | Tetap (D2); hasil `needs_review` |
| Test Case accessibility/authentication (inspect tanpa navigasi) | Akan `needs_review` bila dipromosikan; tidak diubah |
| Test Case AI dengan `click/fill` | Tidak dapat dipromosikan (D5) |
| Menu 12/13/14 | Perubahan hanya diverifikasi via compile + unit/integration test, **bukan** uji interaktif TUI |
| Demo 4 Desember | **Belum diverifikasi**; membutuhkan P7 (regenerasi, review, run) dengan persetujuan DataRoot terpisah |
| DOCX final | Di luar tugas ini; `test_uat_rows_show_new_generated_steps` hanya memverifikasi langkah tampil di konten dokumen |

---

## 11. Pemeriksaan Scope Git

| Item | Nilai |
| --- | --- |
| Modifikasi tracked | 19 (sebelum tugas 18; +1 = `tests/test_documentation_generator.py`) |
| Untracked | 64 (sebelum tugas 64; tidak ada file baru dari implementasi) |
| File berubah vs backup | Tepat 9 file target |
| File di luar scope berubah | Tidak ada |
| Commit/push | Tidak dilakukan |

Enam file target (`core/test_case_model.py`, `core/test_execution_engine.py`, `core/test_scenario_generator.py`, `tests/test_test_case_model.py`, `tests/test_test_execution_engine.py`, `tests/test_test_scenario_generator.py`, `tests/test_test_run_manager.py`) berstatus **untracked** di repositori ini karena pekerjaan checkpoint sebelumnya belum pernah di-commit; karena itu file tersebut tidak muncul di daftar `M` Git meskipun isinya berubah. Perubahan diverifikasi dengan membandingkan hash terhadap `SHA256_BEFORE.txt`.

---

## 12. Penutup

Implementasi P0–P6 selesai. Seluruh 34 regression test baru lulus, tidak ada kegagalan baru pada suite penuh (607 test; satu-satunya error adalah pre-existing `test_fr_scenario_evidence_crosswalk`). P7 tidak dijalankan: DataRoot pengguna, Test Case, dan status approval tidak disentuh, dan demo belum dapat dinyatakan siap hanya berdasarkan unit test.

**Status akhir: VERIFIED** untuk implementasi dan hasil test P0–P6; **UNKNOWN** untuk kesiapan demo sampai P7 dijalankan dengan persetujuan terpisah.
