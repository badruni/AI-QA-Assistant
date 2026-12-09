# Checkpoint 20E-R3 — Demo Test Fixture Isolation Recovery

| Field | Value |
|---|---|
| Document | `docs/AI_QA_Assistant_CHECKPOINT_20E_R3_TEST_FIXTURE_RECOVERY_20261209.md` |
| Date | 2026-12-09 (Asia/Jakarta) |
| Phase / active task | BL-03 — 20E-R3 Demo Test Fixture Isolation Recovery |
| Related checkpoints | 20E-R2 (`…_20E_R2_PROJECT_MANAGER_RECOVERY_20261209.md`), 20G-R2 (`…_20G_R2_MINIMAL_RECOVERY_20261209.md`), 20G-R1 (`…_20G_RECOVERY_INSPECTION_20261209.md`) — tidak ditimpa |
| Protocol version applied | OpenCode Working Protocol 1.1 + `docs/PROJECT_WORKING_RULES.md` v1.1 |
| Task status | **PASS** — kedua modul test kembali lulus penuh dengan patch fixture; tanpa perubahan kode aplikasi; lihat §13 untuk batasan |

---

## 1. Tujuan

Memperbaiki isolasi fixture pada dua modul test yang gagal di 20E-R2 (`tests.test_demo_integration_checkpoint4`, `tests.test_demo_output_quality`) dengan **hanya mengubah setup test**: mengarahkan `evidence_manager.PROJECTS_DIR` ke root fixture yang sama dengan `project_manager`/`gen`. Tidak boleh mengubah implementasi aplikasi (`core/*.py`), assertion, atau cakupan test.

**Batas:** STOP bila diagnosis tidak cocok kondisi aktual, test masih gagal setelah perbaikan (laporkan traceback, tanpa perbaikan kedua), atau perubahan di luar scope diperlukan. Full suite dilarang; tanpa commit/push.

## 2. Bukti Diperiksa

| # | Bukti | Cara |
|---|---|---|
| B1 | Protocol 470 baris + `docs/PROJECT_WORKING_RULES.md` (204 baris) + laporan 20E-R2 (174 baris) | dibaca penuh pada task ini |
| B2 | `tests/test_demo_integration_checkpoint4.py` (288 baris) & `tests/test_demo_output_quality.py` (279 baris) — seluruh isi | baca penuh (Tahap A) |
| B3 | `core/evidence_manager.py` (325 baris) & `core/project_manager.py` (261 baris) — seluruh isi | baca penuh (Tahap A) |
| B4 | Binding `PROJECTS_DIR` di 8 modul (report_manager, documentation_generator, document_manager, test_execution_engine, docx_renderer, test_case_model, test_run_manager, package_demo_bundle) | grep (Tahap A) |
| B5 | Jalur pemakaian: `save_inspection_report` (report_manager L93–105), `documentation_generator` L12–20/L490/L506, `document_manager._project_dir` L104–116, `docx_renderer` L14/L110, engine L361, test_run_manager L437–442 | baca konteks (Tahap A) |
| B6 | Format 2 file test (BOM/CRLF/final-newline), git status, DataRoot, keberadaan laporan target | shell (Tahap A) |
| B7 | Backup baru: ukuran + SHA256 + byte-compare | shell (Tahap B) |
| B8 | Compile check, diff-vs-backup per file, format pasca-edit, mtime file scope | shell (Tahap D) |
| B9 | `tools/run_tests_isolated.py` — sudah dibaca penuh pada 20E-R2 (63 baris, sintaks `tests.test_x` terverifikasi); tidak berubah sejak | konteks R2 + dipakai ulang di Tahap D/E |
| B10 | 6 run test terisolasi (output & exit code aktual) | shell (Tahap D/E) |
| B11 | Tahap F: HEAD/status/diff/backup/fix 20G-R2 & 20E-R2/OC-01/DataRoot | shell |

## 3. Hasil

- **Tahap A:** diagnosis 20E-R2 **cocok dengan kondisi aktual** → lanjut. Detail: `evidence_manager.py` L13 mengikat `PROJECTS_DIR` saat import (binding sendiri) sehingga patch test terhadap `project_manager` tidak menjangkaunya; jalur legacy L70 (`projects_dir = PROJECTS_DIR`) membaca DataRoot proses, bukan fixture. **Satu-satunya komponen yang hilang di jalur gagal.** (VERIFIED)
- **Tahap B:** dua backup timestamped dibuat, byte-identical dengan file aktif pra-edit; tidak ada backup lama tertimpa. (VERIFIED)
- **Tahap C:** perbaikan hanya di 2 file test — 1 baris import + 4 blok `patch.object(evidence_manager, "PROJECTS_DIR", self.root)` (1 di checkpoint4, 3 di output_quality), mengikuti pola patch `gen` yang sudah ada, dengan `addCleanup(...stop)` (pulih otomatis, per-test, tanpa state global). Tidak ada assertion/dokumen aplikasi yang disentuh. (VERIFIED)
- **Tahap D:** compile OK kedua file; diff vs backup = tepat import + blok patch; format CRLF utuh (288→291, 279→285), tanpa BOM, final-newline utuh. **Run test: kedua modul LULUS penuh** — checkpoint4 `Ran 12 OK`, output_quality `Ran 11 OK`, exit 0; jumlah test identik dengan R2 (12/11) → tidak ada test hilang/terskip. Tidak ada kegagalan → kriteria STOP tidak terpicu. (VERIFIED)
- **Tahap E:** 4 modul regresi lulus semua (36 test, exit 0). (VERIFIED)
- **Tahap F:** semua pemeriksaan akhir bersih (§11–12); hanya 2 file test + 2 backup baru; `core/*.py` tidak berubah; fix 20G-R2 & 20E-R2 utuh. (VERIFIED)
- **Tahap G:** laporan ini. (VERIFIED setelah pembacaan ulang)

## 4. Temuan

1. **Akar masalah terkonfirmasi (VERIFIED):** `from core.project_manager import PROJECTS_DIR` di `evidence_manager.py` L13 membuat binding modul-sendiri; `patch.object(project_manager, "PROJECTS_DIR", …)` tidak mengubahnya. Akibatnya 7 test jalur evidence di 2 modul itu membaca DataRoot proses (root runner) sementara fixture ada di `self.root` per-test → `FileNotFoundError: Proyek tidak ditemukan: DEMO/UATP/EVP/GUIDE` (traceback 20E-R2).
2. **`report_manager` TIDAK perlu dipatch di jalur ini (VERIFIED):** `save_inspection_report` (satu-satunya pemakaian report_manager di path test) memakai `get_project()`/`get_project_directory()` dari `project_manager` yang sudah ter-patch → laporan `test_run` otomatis mendarat di fixture dan terbaca `gen` (yang juga ter-patch). Konsisten dengan lulusnya `test_uat_from_test_run` tanpa patch tambahan.
3. **`document_manager` & `docx_renderer` tidak dipatch (keputusan, lihat §7):** keduanya punya binding sendiri, tetapi konsisten writer+reader pada akar yang sama (runner root) — dibuktikan R2: 4 test dokumen non-evidence lolos dengan pengaturan itu. Menambahkan patch di sana akan memindahkan lokasi file test yang sekarang lolos → di luar kebutuhan.
4. **Kelas `TestReviewAndExecution` & `TestAuthorizationGuard` (checkpoint4) tidak dipatch evidence (VERIFIED dari output R2):** pola `...E.EE.....` menunjukkan ke-4+2 test mereka lolos; analisis langkah mengonfirmasi tidak ada panggilan `register_evidence` (test case tanpa langkah screenshot; test kedua diblokir sebelum eksekusi). Patch pada kelas itu akan inert — sengaja tidak ditambahkan (perubahan seminimal mungkin).
5. **Perubahan sampingan yang disengaja:** 2 file backup baru (§9) dan pyc sementara `r3_*.pyc` di `%TEMP%` (compile check; di luar repo).
6. **Temuan lama tetap berlaku, di luar scope, TIDAK diperbaiki:** `list_projects`/`create_project` hanya `mkdir` root legacy → mode `client_id` eksplisit latent `FileNotFoundError` (temuan 5, 20E-R2); pola `os.environ["AI_QA_DATA_DIR"]` di setUp tidak efektif (evaluasi import-time) — dibiarkan karena tak memengaruhi hasil.

## 5. Status

| Item | Status | Dasar |
|---|---|---|
| Tahap A (diagnosis vs kondisi aktual) | **VERIFIED cocok** | pembacaan penuh 5 file + grep 8 modul |
| Tahap B (2 backup, hash + byte-identical) | **VERIFIED** | output sesi ini |
| Tahap C (patch fixture, tanpa ubah aplikasi/assertion) | **VERIFIED** | diff-vs-backup §3 |
| Tahap D: compile + format | **VERIFIED** | output sesi ini |
| `tests.test_demo_integration_checkpoint4` (12 test) | **VERIFIED LULUS** (R2: errors=3) | `Ran 12 … OK`, exit 0 |
| `tests.test_demo_output_quality` (11 test) | **VERIFIED LULUS** (R2: failures=1+errors=6) | `Ran 11 … OK`, exit 0 |
| Regresi 4 modul prioritas (36 test) | **VERIFIED LULUS** | output Tahap E |
| Tidak ada test hilang/terskip | **VERIFIED** | jumlah identik R2 (12/11), tanpa penanda skip |
| Isolasi DataRoot runner | **VERIFIED** | runner dibaca penuh di R2; `AI_QA_TEST_RUNNER_ACTIVE` dipakai file test; env temporer sebelum import child |
| Fix 20G-R2 & 20E-R2 tetap ada | **VERIFIED** | §11 |
| Full suite | **NOT VERIFIED** | dilarang checkpoint ini |
| Baseline: 2 modul merah sebelum 20E/20G berubah | **NOT VERIFIED** | tanpa restore (dilarang); lihat 20E-R2 §4 temuan 3 |
| Pekerjaan lanjutan (P-2 full suite, 20H) | **BLOCKED** | menunggu instruksi |

## 6. Dampak MVP

- **Blocker teratasi:** sinyal regresi alur dokumen/evidence-integration kembali hijau — 23 test demo (12+11) yang sebelumnya merah kini lulus; alur MVP "project → eksekusi → evidence → dokumen" teruji utuh pada modul integrasi.
- **Improvement:** pola patch fixture yang konsisten (project_manager + evidence_manager + gen pada modul tempat dependency dipakai) menjadi contoh untuk test fixture berikutnya; tidak ada dependensi baru.
- **Limitation:** kesehatan suite penuh tetap tidak diketahui (P-2).

## 7. Keputusan

**CONFIRMED:**

- Diagnosis 20E-R2 divalidasi terhadap kode aktual sebelum edit → sesuai (Tahap A).
- Patch **hanya** `evidence_manager.PROJECTS_DIR` — komponen yang terbukti hilang di jalur gagal; pola identik dengan patch `gen` yang sudah ada (`patch.object` + `addCleanup(stop)`, per-test, otomatis pulih).
- Tidak mengubah `core/*.py`, assertion, jumlah test, atau cakupan test; tidak mengubah env permanen/DataRoot.
- `report_manager` tidak dipatch di output_quality/checkpoint4-class3 (temuan 2 — tidak dipakai di sana); `document_manager`/`docx_renderer` tidak dipatch (temuan 3); kelas checkpoint4 tanpa jalur evidence tidak dipatch (temuan 4).
- Backup file test dibuat sebelum edit (Tahap B) sesuai pola checkpoint sebelumnya (nama `.pre_20e_r3_<ts>.bak`).

**PENDING (menunggu instruksi Anda):**

- P-1 (selesai): resolusi 2 modul gagal → **diselesaikan checkpoint ini** (Opsi A perbaikan test fixture).
- P-2: kapan full suite dijalankan (masih dilarang sekarang).
- P-3 (dari R1): format CRLF/final-newline `project_manager.py`/`logger.py` — tidak disentuh.
- Temuan 6/20E-R2 temuan 5: `mkdir` root klien pada mode `client_id`, dan efektivitas pola env `AI_QA_DATA_DIR` di setUp lama.

## 8. Perubahan Test

Dua file diubah (tidak ada file aplikasi):

**`tests/test_demo_integration_checkpoint4.py`** (+4 baris efektif):

```diff
-from core import project_manager, report_manager
+from core import project_manager, report_manager, evidence_manager
...
 class TestDocumentLifecycleAndGuide(unittest.TestCase):   # satu-satunya kelas dengan jalur evidence
     def setUp(self):
         ...
         self.gm = patch.object(gen, "PROJECTS_DIR", self.root)
         self.gm.start()
         self.addCleanup(self.gm.stop)
+        self.em = patch.object(evidence_manager, "PROJECTS_DIR", self.root)
+        self.em.start()
+        self.addCleanup(self.em.stop)
```

**`tests/test_demo_output_quality.py`** (+9 baris efektif): baris import sama, plus blok patch identik di **tiga** setUp (`TestUATPageMapping`, `TestEvidenceTraceability`, `TestGuideDOCXExport`) dengan gaya satu-baris yang sudah ada:

```diff
         self.gm = patch.object(gen, "PROJECTS_DIR", self.root)
         self.gm.start(); self.addCleanup(self.gm.stop)
+        self.em = patch.object(evidence_manager, "PROJECTS_DIR", self.root)
+        self.em.start(); self.addCleanup(self.em.stop)
```

- Sumber diff: `git diff --no-index` backup → file aktif (Tahap D); diff vs HEAD: `2 files, 11 insertions(+), 2 deletions(-)`.
- **Tidak diubah:** assertion, jumlah test, setUp lain, blok `_TMP`/`atexit` modul, `core/*.py`, `modules/*.py`, `tools/*.py`.
- Format: CRLF dipertahankan (checkpoint4 288→291 CRLF; output_quality 279→285 CRLF), tanpa BOM, final-newline utuh, tanpa trailing-whitespace baru.

## 9. Backup dan SHA256

| File | Size | SHA256 | Verifikasi |
|---|---:|---|---|
| `tests/test_demo_integration_checkpoint4.py.pre_20e_r3_20261209_162540.bak` (BARU) | 13990 | `0CA4DC783D077B3E728422DCA69576E04CACD361DCFC0D9301711C63C8F9C896` | byte-identical dengan file aktif sebelum edit |
| `tests/test_demo_output_quality.py.pre_20e_r3_20261209_162540.bak` (BARU) | 13810 | `A92DA9E97B079B780538E0DE82675DB9152673444AEFCAB40BF2B9EB743F4991` | byte-identical dengan file aktif sebelum edit |

- Nama unik, tidak ada backup lama yang ditimpa/dihapus; tidak ada file yang di-reset/di-restore.

## 10. Hasil Test Aktual

Runner (sintaks terverifikasi dari kode runner): `& .\.venv-scanner\Scripts\python.exe .\tools\run_tests_isolated.py <modul>` — `AI_QA_DATA_DIR` temporer disetel sebelum import child, dihapus di `finally`.

**Tahap D (modul terdampak):**

| Modul | Hasil | Exit |
|---|---|---|
| `tests.test_demo_integration_checkpoint4` | **Ran 12 tests in 3.147s — OK** | 0 |
| `tests.test_demo_output_quality` | **Ran 11 tests in 2.131s — OK** | 0 |

**Tahap E (regresi):**

| Modul | Hasil | Exit |
|---|---|---|
| `tests.test_project_manager` | **Ran 12 — OK** | 0 |
| `tests.test_evidence_client_isolation_20g` | **Ran 9 — OK** | 0 |
| `tests.test_evidence_manager` | **Ran 10 — OK** | 0 |
| `tests.test_evidence_viewer` | **Ran 5 — OK** | 0 |

**Total: 6 modul, 59 test dijalankan — 59 lulus, 0 failed, 0 errors, 0 skipped, semua exit 0** (bukan `Ran 0 tests`). Semua lewat isolated runner; test langsung di luar runner tidak dijalankan. Full suite **tidak dijalankan** (dilarang).

## 11. Git Status dan HEAD

- Branch `master`, HEAD **`c1a6211`** — tidak berubah; **tidak ada commit/push.**
- Modified: **8** = 6 file core (dari checkpoint sebelumnya, tak tersentuh) + **2 file test** (checkpoint ini).
- Untracked baru akibat checkpoint ini: **2** — kedua file `.pre_20e_r3_*.bak` (+ laporan ini setelah Tahap G).
- Fix 20G-R2 (`evidence_manager.py` L13) **ada**; fix 20E-R2 (`project_manager.py` 5 baris resolusi) **ada** (dihitung ulang = 5).
- Tidak ada file `core/*.py`, `modules/*.py`, `tools/*.py` yang berubah setelah jam mulai (16:25) — VERIFIED NONE.
- File OC-01 `.opencode/opencode-fallback.jsonc`: **481 byte, mtime 09/12/2026 15:04:28 — utuh.**
- Laporan sebelumnya utuh: 20E-R2 14905 B, 20G-R2 11934 B.

## 12. Konfirmasi DataRoot Tidak Berubah

- `AI_QA_DATA_DIR` = `C:\tmp\test_ev` — **tidak diubah**; `Test-Path` = False (tidak ada) sehingga mustahil tertulis.
- Test berjalan dengan DataRoot temporer milik runner (`ai_qa_test_*`); patch `PROJECTS_DIR` bersifat atribut-modul per-test dan dipulihkan `addCleanup` — tidak menyentuh env var global aplikasi.
- Blok modul `_TMP`/`atexit` pada kedua file test tidak diubah (perilaku pra-ada dipertahankan). **VERIFIED.**

## 13. Batasan dan Langkah Berikutnya

**Batasan:**

1. Full suite **tidak dijalankan**; kesehatan suite penuh tetap **NOT VERIFIED** (P-2).
2. Baseline "2 modul ini merah sebelum 20E/20G" tetap **NOT VERIFIED** (tanpa restore yang dilarang) — tetapi tidak relevan lagi untuk status: kini keduanya hijau pada kode saat ini (VERIFIED).
3. `document_manager`/`docx_renderer` tetap membaca root legacy-nya sendiri (konsisten writer+reader, terbukti lolos) — dibiarkan; jika suatu saat ada test yang mencampur keduanya dengan fixture, patch serupa mungkin diperlukan.
4. Mode `client_id` pada fungsi project_manager belum teruji test (temuan lama); pola env `AI_QA_DATA_DIR` di setUp lama tetap tak efektif (tak memengaruhi hasil).

**Langkah berikutnya (menunggu instruksi):** P-2 (full suite terisolasi untuk memverifikasi angka historis 686/5F/72E), P-3 (format file lama), lalu 20H. **STOP setelah laporan ini — tidak melanjutkan 20E-R4.**

**Verifikasi laporan:** file ini dibaca ulang setelah penulisan; ukuran, 13 seksi wajib, dan pemisahan status (VERIFIED / REPORTED / NOT VERIFIED / NOT PASSED / BLOCKED) diperiksa; lokasi & ringkasan ditampilkan di akhir sesi.
