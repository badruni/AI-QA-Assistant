# P5-2.4 — Security Contract Decision & Test Evidence

**Tanggal:** 11 Desember 2026
**Phase:** P5-2.4
**Status:** VERIFIED
**Protocol:** `docs/OPENCODE_WORKING_PROTOCOL.md` v1.1
**Checkpoint terkait:** P5-2 (implementasi gate), P5-2.1 (verifikasi & remediasi), P5-2.2 (audit mandiri), P5-2.3 (binding & test)
**Scope:** Menutup gap P5-2.3: kontrak project identity, fail-closed execution engine, bukti browser/navigation protection, backup, regression.

---

## 1. Executive Summary

P5-2.4 menetapkan kontrak identitas proyek pada execution engine dan membuktikan
perilaku fail-closed dengan automated tests. Tiga temuan nyata ditemukan saat audit
source dan saat menjalankan test suite:

1. **Tidak ada `get_active_project_id()`.** Active project adalah state sesi CLI
   (`agent.py`), diteruskan eksplisit sebagai parameter. Membuat fungsi global baru
   akan menjadi mekanisme kedua, sehingga tidak dilakukan.
2. **Regresi nyata akibat gate P5-2.** Baseline test suite (official isolated runner,
   sebelum perubahan P5-2.4) menunjukkan `Ran 693 tests` dengan `failures=7, errors=33`.
   Semua 40 kegagalan berasal dari gate authorization: test lama tidak menyiapkan
   authorization dan `validate_authorization()` melempar `FileNotFoundError` alih-alih
   mengembalikan hasil `blocked`.
3. **Engine tidak memverifikasi `project_dir` terhadap `project_id`.** `project_dir`
   dari caller dipakai untuk menulis evidence/report tanpa dicek apakah direktori itu
   benar-benar milik proyek yang dieksekusi.

Remediasi minimal yang dilakukan:

- Gate identitas proyek baru di `execute_test_case()` (fail-closed, sebelum authorization).
- `validate_authorization()` dibungkus `try/except` → hasil `blocked`, bukan exception.
- `test_case.project_id` hilang/invalid → `blocked`, bukan `AttributeError`.
- Fixture authorization ditambahkan pada test yang memang mengeksekusi (test-only).
- 17 test gate baru dengan mock browser (tanpa browser sungguhan).

Hasil akhir: **`Ran 710 tests ... OK (skipped=1)`** — 0 failure, 0 error.

---

## 2. Arsitektur Active Project Aktual (VERIFIED)

| Komponen | Temuan | Bukti |
|---|---|---|
| `core/project_manager.py` | Tidak memiliki `get_active_project_id()`. API: `validate_project_id`, `get_project`, `get_project_directory`, `get_project_path`, `list_projects`, `create_project` | grep + baca source (baris 17, 74, 128, 207, 237, 251) |
| `agent.py` | Active project = variabel state sesi `active_project_id` di `main()`, diubah lewat `select_active_project()`, diteruskan ke setiap menu | baris 296, 1746, 1765–1812 |
| `agent.py` → test run | `run_test_run_menu` memuat `config = load_scanner_config(active_project_id)`, lalu memanggil `execute_test_run(active_project_id, run.run_id, config.base_url, config.project_dir, ...)` | baris 1357, 1386–1396 |
| `core/test_run_manager.py` | `execute_test_run()` memvalidasi authorization di level run dengan `try/except` → `status="blocked"` | baris 319–341 |
| `core/test_execution_engine.py` | `execute_test_case()` sebelumnya mengambil `test_case.project_id` tanpa verifikasi; `project_dir` dari caller tidak diverifikasi; `validate_authorization()` tanpa `try/except` | baris 123, 128–152 (pre-P5-2.4) |
| Caller `execute_test_case()` | Hanya `core/test_run_manager.py:396` di kode aplikasi (plus tests) | grep `execute_test_case` |

Kesimpulan arsitektur: project identity di lapisan eksekusi berasal dari
`test_case.project_id` (dibuat per proyek) dan `project_dir` yang diresolusikan caller
dari `project_manager` — bukan dari state global.

---

## 3. Keputusan Project Identity Contract (CONFIRMED untuk checkpoint ini)

Tidak membuat `get_active_project_id()` baru. Kontrak yang diberlakukan pada engine:

1. `test_case.project_id` wajib ada, bertipe teks, dan lolos `validate_project_id`.
2. `project_dir/project_config.json` harus dapat dibaca dan `project_id` di dalamnya
   harus sama dengan `test_case.project_id`.
3. `project_dir` harus sama dengan direktori kanonik proyek tersebut di DataRoot
   (`project_manager.get_project_directory(project_id, require_exists=False)`), karena
   evidence dan report ditulis di bawah `project_dir` (isolasi klien).
4. Authorization divalidasi dengan `project_id` yang sama, target URL, dan scope
   `["frontend", "read_only"]`.
5. Semua kondisi tidak terverifikasi → `status="blocked"` (fail-closed).

Urutan gate di `execute_test_case()` setelah perubahan:

```text
1. validasi tipe test_case / automation_status / timeout / max_steps
2. RAW project_id dibaca aman (getattr, tanpa AttributeError)
3. GATE A — project identity (project_config + canonical directory)   -> blocked
4. RequestSafetyController + PlaywrightRequestGuard dibuat (belum ada browser)
5. GATE B — validate_authorization dalam try/except                    -> blocked
6. GATE C — guard.is_allowed_url(base_url)                             -> blocked
7. with sync_playwright(): browser.launch(...)  (hanya jika A, B, C lolos)
8. per-step: navigate divalidasi guard.is_allowed_url(url) sebelum page.goto
```

---

## 4. Source Files Modified

| File | Perubahan | Status |
|---|---|---|
| `core/test_execution_engine.py` | `import json`, `from core import project_manager`; helper `_project_identity_reason()`; GATE A identitas proyek; pembacaan `project_id` aman (`getattr`); `validate_authorization` dalam `try/except` → `blocked` | VERIFIED |
| `tests/test_test_execution_engine.py` | Fixture: isolated `projects` root dipatch ke `project_manager.PROJECTS_DIR` + `create_authorization` per test; `projects_root` disamakan dengan fixture | VERIFIED |
| `tests/test_test_run_manager.py` | Helper `_authorize()` dan pemanggilan pada test yang mengeksekusi | VERIFIED |
| `tests/test_demo_output_quality.py` | Helper `_authorize()` dan pemanggilan pada test linkage e2e | VERIFIED |
| `tests/test_execution_engine_authorization_gate.py` | **Baru** — 17 test gate, mock browser (tanpa browser sungguhan) | VERIFIED |

Delta P5-2.4 saja (dibanding backup pre-P5-2.4):

- `core/test_execution_engine.py`: **+88 / −8**
- `tests/test_test_execution_engine.py`: **+19 / −2**
- `tests/test_test_run_manager.py`: **+18 / −0**
- `tests/test_demo_output_quality.py`: **+13 / −0**
- `tests/test_execution_engine_authorization_gate.py`: **baru, 324 baris**

Tidak ada perubahan pada `core/request_safety.py`, `core/playwright_request_guard.py`,
`core/authorization_manager.py`, `core/project_manager.py` (kebijakan 403 dan redirect
tidak disentuh).

---

## 5. Backup Verification

| Backup | Isi | Verifikasi |
|---|---|---|
| `backups/before_p5_2_4_security_contract_20261211_095446/` | `core/test_execution_engine.py`, `tests/test_test_execution_engine.py`, `core/authorization_manager.py`, `core/project_manager.py`, `core/test_run_manager.py`, `SHA256SUMS.txt` | Dibaca ulang; SHA-256 manifest tertera (mis. engine `7F4B9406...DB689`, 33,609 bytes) |
| `backups/before_p5_2_4_tests_supplemental_20261211_101750/` | `tests_test_test_run_manager.py`, `tests_test_demo_output_quality.py`, `SHA256SUMS.txt` | `git hash-object --path` menghasilkan hash identik dengan `HEAD:` untuk kedua file (`MATCH=True`) |

Catatan jujur: backup pertama tidak memuat dua file test yang kemudian diubah
(`test_test_run_manager.py`, `test_demo_output_quality.py`). Kedua file tersebut tidak
memiliki perubahan lokal sebelum P5-2.4 (git status awal hanya menunjukkan
`core/test_execution_engine.py`), sehingga isi `HEAD` adalah isi sebelum perubahan.
Backup suplemen dibuat dari `HEAD`, disimpan dengan CRLF (sesuai working tree), dan
diverifikasi dengan hash Git.

Tidak ada backup lama yang ditimpa atau dihapus.

---

## 6. Test Matrix & Hasil Aktual

### 6.1 Project identity (Bagian C)

| # | Skenario | Test | Hasil |
|---|---|---|---|
| C1 | Active A + test_case A + project_dir A + authorization valid → boleh lanjut | `TestProjectIdentityGate.test_matching_identity_with_valid_authorization_executes` | VERIFIED (status passed, `chromium.launch` dipanggil, 1 navigasi) |
| C2 | Active A + test_case B / project_dir B → blocked | `test_project_directory_of_other_project_blocks` | VERIFIED (`project_identity_mismatch`, tanpa browser) |
| C3 | project_dir bukan direktori kanonik proyek → blocked | `test_project_directory_outside_dataroot_blocks` | VERIFIED (`project_directory_mismatch`, tanpa browser) |
| C4 | Identitas proyek tidak tersedia (tanpa `project_config.json`) → blocked | `test_project_directory_without_config_blocks` | VERIFIED (`project_identity_unavailable`) |
| C5 | `test_case.project_id` hilang → blocked, bukan AttributeError | `test_missing_project_id_blocks_without_attribute_error`, `test_removed_project_id_attribute_blocks` | VERIFIED (`project_identity_missing`, tidak ada exception) |
| C6 | `test_case.project_id` invalid → blocked | `test_invalid_project_id_blocks` | VERIFIED (`project_identity_invalid`) |
| C7 | Authorization A tidak dapat dipakai saat proyek B | `test_other_project_authorization_is_not_usable` | VERIFIED (`authorization_missing` untuk B) |

### 6.2 Execution engine gate (Bagian D)

| # | Skenario | Test | Hasil |
|---|---|---|---|
| D1 | Authorization valid → browser launch boleh terjadi | `test_authorization_receives_project_id_and_target_url` | VERIFIED (`validate_authorization` dipanggil dengan `project_id`, `target_url`, `required_scope`; status passed; launch terjadi) |
| D2 | Authorization missing → tidak launch | `test_missing_authorization_blocks_before_browser_launch` | VERIFIED |
| D3 | Authorization expired → tidak launch | `test_expired_authorization_blocks_before_browser_launch` | VERIFIED |
| D4 | Authorization revoked → tidak launch | `test_revoked_authorization_blocks_before_browser_launch` | VERIFIED |
| D5 | Scope mismatch → tidak launch | `test_scope_mismatch_blocks_before_browser_launch` | VERIFIED |
| D6 | Target mismatch → tidak launch | `test_target_mismatch_blocks_before_browser_launch` | VERIFIED |
| D7 | Validasi melempar exception → blocked, bukan exception keluar | `test_authorization_exception_fails_closed` | VERIFIED (`authorization_check_failed:FileNotFoundError`, tanpa launch) |
| D8 | Gate 6 URL ditolak → `page.goto` tidak dipanggil | `test_gate6_rejected_url_never_launches_or_navigates`, `test_disallowed_step_url_never_navigates` | VERIFIED |
| D9 | Project identity mismatch → tidak launch | `test_project_directory_of_other_project_blocks`, `test_project_directory_outside_dataroot_blocks` | VERIFIED |

Setiap test blocked memakai assertion yang sama (`assertBlockedWithoutBrowser`):
`status == "blocked"`, alasan yang diharapkan ada pada `error_summary`/`actual_result`,
`sync_playwright()` tidak pernah dimasuki, `chromium.launch` tidak dipanggil, dan
`page.goto` tidak dipanggil.

Bukti bahwa mock tidak menguji dirinya sendiri: gate yang diuji adalah kode produksi
(`_project_identity_reason`, `authorization_manager.validate_authorization`,
`PlaywrightRequestGuard.is_allowed_url`); mock hanya menggantikan `sync_playwright`
sebagai recorder dan — pada satu test — guard untuk mensimulasikan URL yang ditolak.

---

## 7. Execution Engine Test Evidence

Command yang dijalankan (venv dengan Playwright):

```text
.\.venv-scanner\Scripts\python.exe -m unittest tests.test_execution_engine_authorization_gate -v
Ran 17 tests in 0.379s
OK
```

Test execution engine lama (browser nyata, setelah fixture authorization):

```text
.\.venv-scanner\Scripts\python.exe -m unittest tests.test_test_execution_engine -v
Ran 35 tests in 26.396s
OK
```

---

## 8. Regression Test Output

### 8.1 Baseline sebelum remediasi (official isolated runner)

```text
.\.venv-scanner\Scripts\python.exe tools\run_tests_isolated.py -v
Ran 693 tests in 91.689s
FAILED (failures=7, errors=33, skipped=1)
```

Rincian: 33 ERROR pada `tests.test_test_execution_engine` (`FileNotFoundError: Proyek
tidak ditemukan: EXE` dari gate authorization), 7 FAIL pada
`test_test_execution_engine` (2), `test_test_run_manager` (4),
`test_demo_output_quality` (1).

### 8.2 Setelah remediasi (official isolated runner)

```text
.\.venv-scanner\Scripts\python.exe tools\run_tests_isolated.py -v
Ran 710 tests in 144.499s
OK (skipped=1)
```

Dua run berturut-turut memberi hasil identik (`OK (skipped=1)`, 710 test; run
sebelumnya `Ran 710 tests in 129.604s`). 710 = 693 test lama + 17 test gate baru.
PASS, FAIL, ERROR, SKIPPED terpisah: PASS 709, FAIL 0, ERROR 0, SKIPPED 1.

### 8.3 Targeted

```text
.\.venv-scanner\Scripts\python.exe -m unittest tests.test_authorization_manager -v
Ran 15 tests in 0.217s
OK

.\.venv-scanner\Scripts\python.exe -m unittest tests.test_execution_engine_authorization_gate tests.test_authorization_manager tests.test_project_manager -v
Ran 44 tests in 0.693s
OK
```

### 8.4 Catatan lingkungan (dilaporkan, bukan disembunyikan)

- Playwright **tidak** tersedia di Python sistem (`ModuleNotFoundError`); semua test
  runtime memakai `.venv-scanner` (Python 3.14.10, Playwright terpasang). Tidak ada
  dependency baru yang dipasang.
- Menjalankan suite tanpa isolated runner (DataRoot ambient `C:\tmp\test_ev`) memunculkan
  2 error lingkungan dari `test_demo_output_quality.TestIsolation` dan
  `test_document_viewer_screenshot_layout` karena folder proyek `ISOTEST` dan
  `VIEWER16C` sudah ada di DataRoot. Folder tersebut dibuat oleh test itu sendiri pada
  run ambient pertama sesi ini. Ini **defect isolasi test yang sudah ada** (di luar
  scope P5-2.4) dan tidak dihapus tanpa persetujuan.

---

## 9. Git Status & Diff

| Item | Nilai |
|---|---|
| Branch | `master` |
| HEAD | `c99a7fb9dff519c6e15f6f4d65bc8e50280f8423` (`test(security): fix logger DataRoot isolation`) |
| Remote relation | ahead 3 dari `origin/master` |
| Modified (tracked) | `core/test_execution_engine.py`, `tests/test_test_execution_engine.py`, `tests/test_test_run_manager.py`, `tests/test_demo_output_quality.py` |
| Untracked baru (P5-2.4) | `tests/test_execution_engine_authorization_gate.py` |
| Staged | none (`git diff --cached` kosong) |
| Commit / Push | tidak dilakukan |
| `git diff --stat` | 4 files changed, 158 insertions(+), 5 deletions(-) (termasuk perubahan P5-2 yang belum di-commit) |

Tidak ada evidence, log, credential, token, cookie, data klien, atau virtual
environment yang disentuh atau distaging. Folder `backups/` tidak muncul di
`git status` (di-ignore).

Catatan: `git status` juga memuat ~100 file untracked lama yang sudah ada sebelum sesi
ini (checkpoint docs, file backup source, artefak test). Tidak ada yang diubah oleh
P5-2.4.

---

## 10. Remaining Risks

1. Identitas proyek bergantung pada `project_config.json` biasa; penyerang dengan akses
   tulis ke DataRoot dapat memalsukan isi folder, meskipun harus tetap berada di
   direktori kanonik proyek.
2. `execute_test_run(require_authorization=False)` masih ada (legacy, dipakai test).
   Ini **bukan** bypass: gate engine tetap berjalan dan tidak memiliki parameter bypass.
   Namun nama parameter berpotensi menyesatkan.
3. `open_manual_browser_session()` masih melempar `PermissionError`/exception bila
   authorization tidak dapat dibaca, bukan mengembalikan status `blocked`. Efeknya tetap
   fail-closed (browser tidak dibuka), tetapi bentuk hasilnya tidak seragam dengan
   `execute_test_case()`.
4. Defect isolasi test: dua test menulis ke DataRoot ambient dan gagal pada run kedua
   (`FileExistsError`). Tidak diperbaiki pada checkpoint ini.
5. Authorization masih berbasis file dengan `os.replace` atomik; race antara
   create/revoke dan eksekusi tetap mungkin (sama seperti catatan P5-2.2).
6. `test_execution_engine.py` tidak diakhiri newline sejak sebelum P5-2.4 (byte terakhir
   `s`); kondisi ini dipertahankan, tidak diubah.

---

## 11. GO/NO-GO Decision

| Kriteria | Status | Bukti |
|---|---|---|
| Kontrak project identity ditetapkan dari arsitektur aktual | VERIFIED | Bagian 2–3, source inspection |
| Tidak membuat mekanisme active project kedua | VERIFIED | Tidak ada fungsi baru di `project_manager` |
| `test_case.project_id` hilang/invalid → blocked (bukan AttributeError) | VERIFIED | 3 test gate |
| Project directory mismatch → blocked | VERIFIED | 2 test gate |
| Authorization valid → eksekusi dilanjutkan | VERIFIED | 1 test gate + 35 test engine lama |
| Authorization missing/expired/revoked/scope/target → tidak launch | VERIFIED | 5 test gate |
| Authorization exception → fail-closed | VERIFIED | 1 test gate |
| Gate 6 → tidak ada navigasi | VERIFIED | 2 test gate |
| Browser launch protection | VERIFIED | recorder `chromium.launch.assert` tidak dipanggil pada semua kasus blocked |
| Regression suite | VERIFIED | 710 test, OK (skipped=1), 0 failure/0 error |
| Backup | VERIFIED | Dua folder backup + hash |
| 403 threshold & redirect policy tidak berubah | VERIFIED | File terkait tidak dimodifikasi |
| Tanpa dependency baru | VERIFIED | Hanya modul standar + Playwright yang sudah ada |
| Tanpa staging/commit/push | VERIFIED | Bagian 9 |

**KEPUTUSAN: GO (VERIFIED).** Gap P5-2.3 tertutup: identitas proyek terikat pada
`test_case.project_id` + `project_dir` kanonik + authorization proyek, exception
authorization fail-closed, dan browser/navigation protection dibuktikan oleh test yang
benar-benar dijalankan.

---

## 12. STOP CONDITION

Laporan READ-ONLY. Tidak ada staging, commit, push, reset, checkout, atau perubahan
kebijakan keamanan. Tidak ada checkpoint berikutnya yang dimulai.
