# DOC/TEST DRIFT ALIGNMENT + PORTABILITY CLEANUP — 4 December 2026

**Task status:** PASS
**Protocol version applied:** 1.1
**Interpreter:** `.venv-scanner\Scripts\python.exe`
**Runner:** `tools/run_tests_isolated.py` (satu modul per proses)
**Scope:** Hanya file test. Tidak ada source aplikasi, dokumen requirements, requirements.txt, atau dependency yang diubah.

---

## Ringkasan

Test drift pada `tests/test_fr_scenario_evidence_crosswalk.py` diperbaiki dengan mencari section **berdasarkan judul**, bukan nomor section, sehingga perubahan penomoran dokumen tidak lagi memutus test. Validasi 22 Planning ID unik tetap dipertahankan. Satu contoh path laptop rumah di docstring `tests/test_document_generator.py` diganti dengan `%TEMP%`. Referensi `C:\Users\ASUS` yang merupakan assertion isolasi/historis dipertahankan.

Hasil akhir: kedua modul yang diubah PASS secara terisolasi; `test_fr_scenario_evidence_crosswalk` berubah dari **1 ERROR** menjadi **8/8 OK**. DataRoot asli tidak disentuh; tidak ada dependency baru.

---

## 1. File yang Diubah

| File | Jenis perubahan | Baris terdampak |
|---|---|---|
| `tests/test_fr_scenario_evidence_crosswalk.py` | Task A — heading lookup robust | 24–36 |
| `tests/test_document_generator.py` | Task B — contoh path portabel di docstring | 7 |
| `docs/opencode/DOC_TEST_DRIFT_PORTABILITY_FIX_20261204.md` | Laporan ini (baru) | — |

Tidak ada file lain yang diubah pada checkpoint ini.

---

## 2. Lokasi dan Identitas Backup

**Folder backup:** `backups/before_doc_test_drift_portability_20261204_171928/`

| File | Ukuran | SHA-256 sebelum |
|---|---:|---|
| `test_fr_scenario_evidence_crosswalk.py` | 3632 | `7FBEF577AEA652A759211B42FD606F6426F6E286DA4BC3DE3AA4A2A40263D8D7` |
| `test_document_generator.py` | 11473 | `3C82E809409032BB229CB98A4285694551A14AC9CF996F345F3656CE44846CD0` |

Manifest: `backups/before_doc_test_drift_portability_20261204_171928/SHA256SUMS.txt`.
Verifikasi: hash salinan backup identik dengan file sumber sebelum edit (`MATCH=True` untuk kedua file).

**SHA-256 sesudah edit (jejak):**
- `test_fr_scenario_evidence_crosswalk.py`: `19356C73B37FCDD05C6FB220662A732E98741B5F05AA90F15821A9C657505117`
- `test_document_generator.py`: `EF59FBDD345328878396AFF998AB23F6A8D921EBF73558F2158712A9DB435FC8`

---

## 3. Penjelasan Setiap Perubahan

### 3.1 Task A — `tests/test_fr_scenario_evidence_crosswalk.py`

**Sebelum:**
```python
block = self.matrix.split("## 6. Test Scenario Matrix", 1)[1].split("## 7.", 1)[0]
```

**Sesudah:**
```python
heading = re.search(
    r"^##\s+.*\bTest Scenario Matrix\b.*$", self.matrix, re.M
)
if heading is None:
    self.fail("Test Scenario Matrix section not found in REQUIREMENTS_TEST_MATRIX.md")
remainder = self.matrix[heading.end():]
next_heading = re.search(r"^##\s+", remainder, re.M)
block = remainder[:next_heading.start()] if next_heading else remainder
ids = re.findall(r"^\|\s*(SCN-[A-Z0-9]+-\d{3})\s*\|", block, re.M)
self.assertEqual(len(ids), 22)
self.assertEqual(len(set(ids)), 22)
```

Alasan:
- Heading aktual adalah `## 8. Test Scenario Matrix (22 Planning IDs)`. Nomor section dan suffix judul bisa berubah lagi; judul "Test Scenario Matrix" adalah penanda yang stabil.
- Batas akhir section ditentukan oleh heading `##` berikutnya, bukan nomor `## 7.` yang juga bisa berubah.
- Jika section tidak ditemukan, test **fail eksplisit** (`self.fail`), bukan lolos dengan block kosong.
- Assertion inti tidak dilonggarkan: tetap harus ada **22 ID** dan **22 ID unik**.

Verifikasi independen (read-only):
```text
HEADING= ## 8. Test Scenario Matrix (22 Planning IDs)
IDS= 22 UNIQUE= 22
```

Dokumen `docs/REQUIREMENTS_TEST_MATRIX.md` **tidak diubah**.

### 3.2 Task B — `tests/test_document_generator.py`

**Sebelum (docstring, bukan kode yang dieksekusi):**
```text
set AI_QA_DATA_DIR=C:/Users/ASUS/TempTest
```
**Sesudah:**
```text
set AI_QA_DATA_DIR=%TEMP%\ai_qa_test_dataroot
```
Alasan: contoh setup tidak lagi bergantung pada path laptop rumah. Ini hanya dokumentasi di dalam test; tidak mengubah perilaku test, karena `setUpClass` tetap membuat DataRoot sementara sendiri.

### 3.3 Task B — referensi `C:\Users\ASUS` yang dipertahankan

| File | Baris | Konteks aktual | Keputusan |
|---|---:|---|---|
| `tests/test_component_coverage_traceability.py` | 107 | Assertion bahwa report mempertahankan literal kode historis | Dipertahankan |
| `tests/test_demo_output_quality.py` | 266, 274 | Assertion isolasi: DataRoot test bukan DataRoot rumah, dan project test tidak muncul di sana | Dipertahankan (aturan 6) |
| `tests/test_fr_scenario_evidence_crosswalk.py` | 80, 81 | Assertion isi dokumen historis `FR_SCENARIO_EVIDENCE_CROSSWALK_2026-11-29.md` | Dipertahankan |
| `tests/test_isolated_runner.py` | 21, 31 | Assertion isolasi runner | Dipertahankan (aturan 6) |
| `tests/test_test_case_model.py` | 343, 350 | Assertion isolasi | Dipertahankan (aturan 6) |
| `tests/test_scenario_generator_ui_type.py` | 70 | Membaca report dari DataRoot ASUS **jika ada** | Dipertahankan; **tidak dijalankan** |

Tidak ada referensi yang benar-benar dipakai sebagai `cwd`/lokasi kerja tersisa. Satu-satunya hardcoded `cwd` sebelumnya sudah diperbaiki pada checkpoint TEST PORTABILITY & REGRESSION HARDENING.

---

## 4. Hasil Test Sebelum dan Sesudah

Perintah:
```powershell
.\.venv-scanner\Scripts\python.exe tools\run_tests_isolated.py <module> -v
```

| Modul | Sebelum (sweep 20261204) | Sesudah (checkpoint ini) | Status |
|---|---|---|---|
| `tests.test_fr_scenario_evidence_crosswalk` | Ran 8, **FAILED (errors=1)** | Ran 8, **OK** | PASS |
| `tests.test_document_generator` | Ran 3, OK | Ran 3, **OK** | PASS |

---

## 5. Output Aktual PASS/FAIL/ERROR

### 5.1 Sebelum — `test_fr_scenario_evidence_crosswalk`
```text
ERROR: test_matrix_has_22_unique_planning_scenarios
  File "...\tests\test_fr_scenario_evidence_crosswalk.py", line 25, in test_matrix_has_22_unique_planning_scenarios
    block = self.matrix.split("## 6. Test Scenario Matrix", 1)[1].split("## 7.", 1)[0]
IndexError: list index out of range

Ran 8 tests in 0.016s
FAILED (errors=1)
```

### 5.2 Sesudah — kedua modul
```text
tests.test_fr_scenario_evidence_crosswalk | exit=0 | Ran 8 tests in 0.005s | OK
tests.test_document_generator             | exit=0 | Ran 3 tests in 0.165s | OK
```

### 5.3 Syntax check
```text
.\.venv-scanner\Scripts\python.exe -m py_compile tests\test_fr_scenario_evidence_crosswalk.py tests\test_document_generator.py
PY_COMPILE_EXIT=0
```

---

## 6. Konfirmasi DataRoot Asli Tidak Disentuh

| Pemeriksaan | Hasil | Status |
|---|---|---|
| `AI_QA_DATA_DIR` permanen (User) | kosong `[]` | PASS |
| `AI_QA_DATA_DIR` permanen (Machine) | kosong `[]` | PASS |
| Setiap modul dijalankan dengan DataRoot sementara runner (`ai_qa_test_*`) | ya | PASS |
| Sisa direktori `ai_qa_test_*` | tidak ada | PASS |
| String `rbz-01-pc` di `tests/` | tidak ada (`NO_MATCH`) | PASS |
| `tests.test_scenario_generator_ui_type` | tidak dijalankan | PASS |
| Launcher / scan eksternal / browser E2E | tidak dijalankan | PASS |

DataRoot kantor `C:\Users\rbz-01-pc\AI_QA_Assistant_Data` tidak dibaca, tidak didaftar isinya, tidak dimodifikasi, dan tidak dipindahkan.

**Catatan:** referensi `C:/Users/ASUS/...` yang tersisa hanya berupa assertion isolasi/historis atau dibiarkan tanpa dieksekusi (`test_scenario_generator_ui_type`). Tidak ada akses ke DataRoot asli.

---

## 7. Konfirmasi Tidak Ada Dependency Baru

| Pemeriksaan | Hasil | Status |
|---|---|---|
| `git diff -- requirements.txt` | kosong | PASS |
| Perintah install/pip | tidak dijalankan | PASS |
| Interpreter | `.venv-scanner` yang sudah ada | PASS |
| Dependency baru | tidak ada | PASS |

---

## 8. Status Git dan Daftar Perubahan

```text
 M tests/test_ai_scenario_generation.py          # dari checkpoint sebelumnya
 M tests/test_document_generator.py              # checkpoint ini
 M tests/test_evidence_checkpoint_s.py           # dari checkpoint sebelumnya
 M tests/test_fr_scenario_evidence_crosswalk.py  # checkpoint ini
?? tests/test_document_generator.py.fixed        # sudah ada sebelumnya
?? docs/opencode/DOC_TEST_DRIFT_PORTABILITY_FIX_20261204.md
```

| Pemeriksaan | Hasil | Status |
|---|---|---|
| Diff source aplikasi (`core/`, `modules/`, `agent.py`, `config/`, `requirements.txt`) | kosong | PASS |
| Diff dokumen requirements (`docs/REQUIREMENTS_TEST_MATRIX.md`) | kosong | PASS |
| Perubahan terbatas pada file test yang diperlukan + laporan | ya | PASS |
| Commit / push / reset / clean / stash | tidak dilakukan | PASS |
| File untracked dihapus | tidak ada | PASS |

---

## 9. Hasil Verifikasi Format

| File | Encoding | Line endings | Final newline | Trailing whitespace |
|---|---|---|---|---|
| `test_fr_scenario_evidence_crosswalk.py` | UTF-8 | LF-only (83 LF), dipertahankan | Tidak ada (sama seperti asli) | Tidak ada |
| `test_document_generator.py` | UTF-8 | CRLF (256 CRLF), dipertahankan | Tidak ada (sama seperti asli) | Tidak ada |

Tidak ada normalisasi line ending. Backup menunjukkan kondisi final-newline yang sama sebelum edit, sehingga format asli dipertahankan.

---

## 10. Temuan yang Belum Terselesaikan

| Temuan | Lokasi | Status | Catatan |
|---|---|---|---|
| `test_scenario_generator_ui_type` masih membaca DataRoot ASUS jika tersedia | `tests/test_scenario_generator_ui_type.py:70` | NOT VERIFIED / BLOCKED | Tidak dijalankan sesuai aturan. Perlu fixture repo-relative atau env var eksplisit pada checkpoint terpisah. |
| Modul browser/scanner belum diverifikasi ulang | Kategori B/C pada sweep | NOT VERIFIED | Dilarang browser E2E pada checkpoint ini. |
| 13 modul memutasi `AI_QA_DATA_DIR`/state global | lihat sweep | NOT VERIFIED | Aman hanya jika dijalankan per proses; runner sudah melakukan itu. |
| Assertion historis `C:\Users\ASUS` | 4 file | ACCEPTED | Sengaja dipertahankan karena menguji isolasi/isi dokumen historis, bukan lokasi kerja. |

---

## 11. Out-of-Scope Findings (tidak diperbaiki)

- `tests/test_document_generator.py` masih menyebut `python -m pytest` di docstring, padahal proyek memakai `unittest`/isolated runner. Tidak diubah karena di luar scope dan tidak memengaruhi hasil.
- `tests/test_fr_scenario_evidence_crosswalk.py` masih mengunci 15 runtime scenario dan 3 relasi E2E; jika registry berubah, test perlu diselaraskan. Tidak diubah karena saat ini PASS dan masih sesuai dokumen.

---

## 12. Kesimpulan

| Item | Status |
|---|---|
| Task A — doc/test drift | PASS (8/8) |
| Task B — portability review/cleanup | PASS (1 contoh path diperbaiki; assertion sah dipertahankan) |
| Syntax check | PASS |
| Isolasi DataRoot | PASS |
| Tidak ada dependency baru | PASS |
| Source aplikasi tidak berubah | PASS |
| Dokumen requirements tidak diubah | PASS |
| Browser/E2E/scanner eksternal | Tidak dijalankan (sesuai aturan) |

**Rekomendasi checkpoint berikutnya:** `BROWSER-SAFE SCANNER VALIDATION` — dengan otorisasi eksplisit, jalankan modul Kategori B/C satu per satu terhadap server lokal, lalu lanjut ke validasi demo end-to-end lokal.

**Lokasi laporan:** `docs/opencode/DOC_TEST_DRIFT_PORTABILITY_FIX_20261204.md`
**Log test:** `C:\Users\rbz-01-pc\AppData\Local\Temp\opencode\doc_drift_fix_20261204\`
