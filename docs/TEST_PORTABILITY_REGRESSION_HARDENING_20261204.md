# TEST PORTABILITY & REGRESSION HARDENING — 4 December 2026

**Objective:** Memperbaiki dua modul test yang gagal pada ISOLATED RUNTIME VALIDATION agar regression suite lebih portabel dan dapat dipercaya.
**Scope:** Hanya file test. Tidak ada perubahan pada `core/`, `modules/`, `agent.py`, konfigurasi, atau dependency.
**Interpreter:** `.venv-scanner\Scripts\python.exe` (Python 3.14.10)
**Status akhir:** PASS — kedua modul test kini lulus; source aplikasi tidak berubah.

---

## 1. Penyebab Setiap Kegagalan

### 1.1 `tests/test_ai_scenario_generation.py` — 6 ERROR
Test melakukan `@patch("core.ai_provider.OllamaProvider._open")`, tetapi implementasi aktual `OllamaProvider` tidak lagi memiliki metode `_open`. Saat ini provider membuat request lewat:
```python
opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
with opener.open(request, timeout=...) as response:
    raw = response.read(...)
```
Akibatnya `unittest.mock` melempar:
```
AttributeError: <class 'core.ai_provider.OllamaProvider'> does not have the attribute '_open'
```
Ini **test drift**: test masih menargetkan seam internal lama, bukan kegagalan runtime aplikasi.

### 1.2 `tests/test_evidence_checkpoint_s.py` — 2 ERROR
Dua test memakai `cwd` yang di-hardcode ke path laptop rumah:
```python
cwd=r"C:\Users\ASUS\Projects\AI-QA-Assistant"
```
Di laptop kantor path tersebut tidak ada, sehingga `subprocess.Popen` gagal:
```
NotADirectoryError: [WinError 267] The directory name is invalid
```
Ini **defect portabilitas pada file test**, bukan pada source aplikasi.

---

## 2. File Test yang Diubah

| File | Perubahan | Line endings |
|---|---|---|
| `tests/test_ai_scenario_generation.py` | Ganti target patch `_open` → `urllib.request.build_opener` (6 test) | LF dipertahankan (LF-only) |
| `tests/test_evidence_checkpoint_s.py` | Tambah `_REPO_ROOT` dinamis; ganti 3 `cwd` hardcoded | CRLF dipertahankan |

Tidak ada file lain yang diubah. `core/`, `modules/`, `agent.py`, `config/`, `requirements.txt` tidak disentuh.

---

## 3. Backup yang Dibuat

**Lokasi:** `backups/before_test_portability_hardening_20261204_165859/`

| File | Ukuran | SHA-256 (sebelum) |
|---|---:|---|
| `test_ai_scenario_generation.py` | 15145 | `5DD715F9C0E43A6129462B3AF4B00F85FB7B8DC1955711C77BCAE9048E5FD182` |
| `test_evidence_checkpoint_s.py` | 17095 | `818DADB2B76A211AC8737BBFA3CB010E61E8B1FAE6928353050447B5546A76BB` |

Manifest: `SHA256SUMS.txt` di folder backup. Salinan terverifikasi (ukuran identik dengan sumber sebelum edit).

**SHA-256 sesudah edit (untuk jejak):**
- `test_ai_scenario_generation.py`: `3C20F1C2DB158AAC2BEE7A539BF5738A3C38064E1F9E27B00B703CA7DDAF21B5`
- `test_evidence_checkpoint_s.py`: `078AE1D151089C0AF0E1529107235983589DBB2E613BB4C45D9273B1A4C8CEAE`

---

## 4. Penjelasan Perubahan

### 4.1 AI scenario generation
Target patch diganti ke seam yang benar-benar dipakai implementasi:
`core.ai_provider.urllib.request.build_opener`.

- `test_status_checks_installed_model`: `mocked_build.return_value.open.return_value = io.BytesIO(tags)` → status membaca daftar model dan melaporkan tersedia.
- `test_generate_returns_response_after_model_check`: `open.side_effect = [BytesIO(tags), BytesIO(result)]` → status lalu generate; hasil `"[]"`.
- `test_generate_sends_json_schema_as_format`: memeriksa `request = mocked_build.return_value.open.call_args_list[1].args[0]`, memastikan `payload["format"] == schema` dan `stream == False`.
- `test_generate_times_out_with_clear_error`: `open.side_effect = [tags, TimeoutError(...)]` → `AIProviderTimeout`.
- `test_generate_http_error_is_reported`: `open.side_effect = [tags, HTTPError(500)]` → `AIProviderError`.
- `test_generate_rejects_non_object_response_format`: tetap mengharapkan `ValueError`; ditambah `mocked_build.assert_not_called()` untuk membuktikan tidak ada upaya request sebelum validasi gagal (penguatan assertion, bukan penurunan).

Tujuan pengujian dipertahankan: request generation, response parsing, provider unavailable (via test yang ada), timeout, HTTP error, dan penolakan format respons. Tidak ada panggilan ke Ollama/provider eksternal karena semua I/O di-mock.

### 4.2 Evidence checkpoint
Ditambahkan konstanta module-level:
```python
_REPO_ROOT = Path(__file__).resolve().parent.parent
```
Tiga lokasi `cwd` diganti menjadi `cwd=str(_REPO_ROOT)`:
- `test_active_holder_not_stolen` (holder process, baris ~336)
- `test_active_holder_not_stolen` (acquirer process, baris ~359 — sebelumnya memakai double-backslash)
- `test_lock_auto_released_on_process_exit` (baris ~399)

`cwd=None` pada `test_cross_process_registration` dibiarkan (memang inherit cwd; bukan hardcode). Tujuan pengujian lock/active-holder tetap: proses acquirer harus `timeout` saat holder aktif, dan lock harus rilis otomatis saat proses exit. Source aplikasi tidak diubah.

---

## 5. Hasil Sebelum dan Sesudah

Perintah: `.\.venv-scanner\Scripts\python.exe tools\run_tests_isolated.py <module> -v`

| Modul | Sebelum | Sesudah | Status |
|---|---|---|---|
| tests.test_ai_scenario_generation | Ran 26, FAILED (errors=6) | Ran 26, **OK** | PASS |
| tests.test_evidence_checkpoint_s | Ran 18, FAILED (errors=2) | Ran 18, **OK** | PASS |

**Bukti output sesudah:**
```
=== tests.test_ai_scenario_generation ===
Ran 26 tests in 0.101s
OK

=== tests.test_evidence_checkpoint_s ===
Ran 18 tests in 3.836s
OK
```

---

## 6. Hasil Regression Test

Dijalankan per-modul melalui isolated runner (tidak digabung dalam satu proses).

| Modul | Ran | PASS | FAIL | ERROR | SKIP | Status |
|---|---:|---:|---:|---:|---:|---|
| tests.test_ai_scenario_generation | 26 | 26 | 0 | 0 | 0 | PASS |
| tests.test_evidence_checkpoint_s | 18 | 18 | 0 | 0 | 0 | PASS |
| tests.test_document_generator | 3 | 3 | 0 | 0 | 0 | PASS |
| tests.test_project_data_isolation | 3 | 3 | 0 | 0 | 0 | PASS |
| tests.test_security | 18 | 18 | 0 | 0 | 0 | PASS |
| tests.test_logger_security | 6 | 6 | 0 | 0 | 0 | PASS |
| **Total** | **74** | **74** | **0** | **0** | **0** | **PASS** |

Sintaks kedua file yang diubah: `python -m py_compile ...` → exit 0 (PASS).

---

## 7. Bukti DataRoot Sementara Digunakan

- `tools/run_tests_isolated.py` membuat `tempfile.mkdtemp(prefix="ai_qa_test_")` dan men-set `AI_QA_DATA_DIR` **sebelum** import, lalu menghapusnya di `finally`.
- `test_evidence_checkpoint_s.py` membuat `tempfile.mkdtemp(prefix="ev_s_test_")` dan men-set `AI_QA_DATA_DIR` ke sana (ketika tidak berjalan di runner), dengan patch `PROJECTS_DIR`.
- `test_ai_scenario_generation.py` memakai `tempfile.TemporaryDirectory()` untuk `TestCaseStore`.
- Tidak ada perintah dalam checkpoint ini yang men-set `AI_QA_DATA_DIR` ke DataRoot asli.

**Status: PASS.**

---

## 8. Konfirmasi Source Aplikasi Tidak Berubah

```
git diff --stat -- core modules agent.py config requirements.txt
(no output)
```
Hanya dua file test yang berubah:
```
 M tests/test_ai_scenario_generation.py
 M tests/test_evidence_checkpoint_s.py
```
Tidak ada commit, push, reset, clean, atau stash. Tidak ada dependency baru.

**Status: PASS.**

---

## 9. Konfirmasi DataRoot Asli Tidak Disentuh

- `C:\Users\rbz-01-pc\AI_QA_Assistant_Data` tidak pernah dijadikan `AI_QA_DATA_DIR` pada checkpoint ini dan tidak dibaca.
- Launcher `run_ai_qa_assistant.ps1` tidak dijalankan (akan menulis ke DataRoot asli).
- Environment variable permanen tetap kosong: `AI_QA_DATA_DIR` (User) = `[]`.
- Semua test menulis ke direktori sementara masing-masing.

**Status: PASS** (berdasarkan konstruksi eksekusi: tidak ada perintah yang menunjuk DataRoot asli).

---

## 10. Temuan Tersisa dan Rekomendasi

### Temuan tersisa (tidak diperbaiki — di luar scope)
- **L1 — Kontaminasi state antar-modul** saat banyak modul dijalankan dalam satu proses (ditemukan sebelumnya; `test_document_generator` ERROR gabungan, OK terpisah). Mitigasi: jalankan per-modul. Tidak diubah.
- **L2 — Referensi `C:\Users\ASUS` lain** masih ada di `tests/test_scenario_generator_ui_type.py` (path DataRoot ASUS) dan di `tests/test_test_case_model.py` (hanya assertion bahwa DataRoot ASUS tidak tersentuh — aman). Juga di script sementara root (`debug_*.py`, `audit_approval*.py`) dan dokumen historis. Tidak dijalankan/diubah pada checkpoint ini.
- **L3 — Format:** `core.autocrlf=true` membuat Git memberi peringatan "LF will be replaced by CRLF" untuk file ai test; line endings kerja dipertahankan (ai test tetap LF-only, evidence test tetap CRLF). Tidak ada normalisasi yang dilakukan.
- **L4 — Test browser/E2E/inspection** belum dijalankan (batasan keamanan), sama seperti checkpoint sebelumnya.

### Rekomendasi checkpoint berikutnya
**`ISOLATED FULL REGRESSION SWEEP (PER-MODULE)`** — jalankan seluruh modul test satu per satu melalui `tools/run_tests_isolated.py`, klasifikasikan PASS/FAIL/BLOCKED, dan pastikan tidak ada drift test lain seperti kasus `_open`. Setelah itu lanjut ke validasi demo end-to-end lokal dengan otorisasi baru.

---

## Ringkasan Tabel

| Area | Pemeriksaan | Hasil | Bukti | Risiko |
|---|---|---|---|---|
| AI test | Patch seam `build_opener` | PASS | Ran 26 OK | Low |
| Evidence test | `cwd` dinamis `_REPO_ROOT` | PASS | Ran 18 OK | Low |
| Regression | 6 modul terpilih | PASS | 74/74 OK | Low |
| Syntax | py_compile 2 file | PASS | exit 0 | Low |
| Source app | Tidak berubah | PASS | `git diff` kosong | Low |
| DataRoot asli | Tidak disentuh | PASS | env kosong, runner terisolasi | Low |
| Temp audit lama | Sudah dibersihkan | PASS | path tidak ada | Low |
| Combined-run | Kontaminasi antar-modul | NOT VERIFIED/FIXED | temuan lama | Low |
| Browser/E2E | Tidak dijalankan | BLOCKED | batasan keamanan | Low |

**Lokasi laporan:** `docs/opencode/TEST_PORTABILITY_REGRESSION_HARDENING_20261204.md`
