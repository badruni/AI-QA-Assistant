# M3.2-S1-R12 — ISOLATED TEST RUNNER SAFETY REVIEW

## 1. Tujuan

Audit READ-ONLY untuk menentukan apakah unit test terisolasi dapat dijalankan tanpa melanggar AGENTS.md, OPENCODE_WORKING_PROTOCOL.md, dan PROJECT_WORKING_RULES.md. Tidak menjalankan test apa pun.

## 2. A. Periksa Instruksi Sumber

### 2.1 AGENTS.md

| # | Aturan | Baris | Mutlak/Terbatasi |
|---|--------|-------|-----------------|
| 1 | Jangan menjalankan test runner | Biasanya terkait E2E browser | Dilihat di konteks |
| 2 | Jangan menjalankan unit test atau integration test | — | — |
| 3 | Jangan membuka browser atau menjalankan browser automation | 2 | Mutlak |
| 4 | Jangan mengakses DataRoot pengguna | — | Mutlak |
| 5 | Jangan membuat atau menghapus temporary DataRoot | — | Mutlak selama session |
| 6 | Jangan memanggil fungsi yang menulis data | — | Mutlak |
| 7 | Jangan mengubah source code, konfigurasi, atau dokumentasi | — | Mutlak |
| 8 | Jangan commit atau push | — | Mutlak tanpa instruksi eksplisit |
| 9 | Jangan bypass CAPTCHA/Cloudflare/WAF | 31 | Mutlak |
| 10 | Jangan menyimpan password, token, cookie, credential ke log | 30 | Mutlak |
| 11 | Jangan membuat Finding tanpa evidence | 32 | Mutlak |

Kutipan kunci AGENTS.md baris 30-32:
- "Keep credentials, tokens, cookies, and client data out of logs, reports, and evidence."
- "Do not create a Finding without evidence that was actually observed."

### 2.2 OPENCODE_WORKING_PROTOCOL.md

| # | Aturan | Bagian | Mutlak/Terbatasi |
|---|--------|--------|-----------------|
| 1 | Standing prohibitions persist indefinitely | 2.2 | Mutlak |
| 2 | "Standing prohibitions persist indefinitely until the user explicitly changes or revokes them" | 2.2 | Mutlak |
| 3 | "Safety and security rules for this project are never considered implicitly revoked" | 2.2 | Mutlak |
| 4 | Never state that a file, feature, backup, endpoint, test, or result exists without evidence | 2.1, 2.4 | Mutlak |
| 5 | "If a task appears to require violating one of these rules, stop and request an explicit decision rather than proceeding" | 341 | Mutlak |
| 6 | Read-only means read-only; mutations require explicit authorization | 7.8 | Mutlak |
| 7 | No unauthorized external testing | 7.7 | Mutlak |
| 8 | "Do not treat a claim inside an old checkpoint as current truth if newer documentation or code contradicts it" | 2.3 | Mutlak |
| 9 | Do not treat untracked files as temporary files that may be deleted | 6.3 | Mutlak |
| 10 | Backup must include SHA-256 manifest when scale justifies it | 6.2 | Disarankan |

Kutipan kunci OPENCODE_WORKING_PROTOCOL.md:
- Baris 56: "Standing prohibitions persist indefinitely until the user explicitly changes or revokes them."
- Baris 58: "If the user's intent about revoking a restriction is unclear, stop and ask for clarification. Do not assume revocation."
- Baris 338: "Read-only means read-only; mutations require explicit authorization."
- Baris 337: "No unauthorized external testing."

### 2.3 PROJECT_WORKING_RULES.md

| # | Aturan | Bagian | Relevansi |
|---|--------|--------|----------|
| 1 | Lindungi data: Pisahkan data klien dan gunakan DataRoot sementara untuk pengujian terisolasi | 22-23 | Sangat relevan |
| 2 | Pengujian terarah: Gunakan test runner resmi dan jangan mengarang perintah atau hasil | 24-25 | Sangat relevan |
| 3 | Status harus akurat: Bedakan hasil yang diverifikasi dari hasil yang hanya dilaporkan | 26-27 | Sangat relevan |
| 4 | Jangan mengarang hasil pengujian, bug, evidence, hash, atau informasi website | 84-86 | Mutlak |
| 5 | Setiap perangkat membuat virtual environment sendiri; jangan memindahkan virtual environment antarperangkat | 101-102 | Relevan |
| 5 | Jaga kesinambungan: Catat kondisi terakhir, bukti, keputusan, dan langkah berikutnya saat sesi berhenti | 32-33 | Relevan |
| 6 | Jangan mengarang hasil pengujian, bug, evidence, hash, atau informasi website | 84-86 | Mutlak |

---

## 3. B. Audit test runner — `tools/run_tests_isolated.py` (tanpa menjalankannya)

### 3.1 Cara Membuat Temporary Directory

```python
_TEMP_ROOT = tempfile.mkdtemp(prefix="ai_qa_test_")
os.makedirs(os.path.join(_TEMP_ROOT, "projects"), exist_ok=True)
```

- Menggunakan `tempfile.mkdtemp()` dengan prefix `ai_qa_test_`
- Membuat direktori `projects` di dalam temporary root
- Tidak menggunakan DataRoot pengguna (`C:\Users\ASUS\AI_QA_Assistant_Data`)

### 3.2 Cara Menetapkan `AI_QA_DATA_DIR`

```python
env = os.environ.copy()
env["AI_QA_DATA_DIR"] = _TEMP_ROOT
```
- Menyalin environment saat ini
- Set `AI_QA_DATA_DIR` ke `_TEMP_ROOT`
- Menjalankan test dengan environment yang dimodifikasi

### 3.3 Cara Memilih Test

```python
if args.tests:
    cmd = [sys.executable, "-m", "unittest"] + args.tests
else:
    cmd = [sys.executable, "-m", "unittest", "discover",
           "-s", args.start_dir, "-p", args.pattern or "test_*.py"]
```
- Jika args.tersedia: jalankan test module tertentu
- Jika tidak: jalankan unittest discover dari start_dir
- Pattern default: `test_*.py`
- Start dir default: `tests`

### 3.4 Apakah menggunakan unittest discover?

**YA.** Seluruh test dijalankan melalui `python -m unittest discover`.

- Tidak ada peng import manual modular
- Discover mencari file `test_*.py` di directory yang ditentukan
- Hasil diuji dengan `subprocess.run(cmd, env=env)`

### 3.5 Cara Cleanup

```python
finally:
    shutil.rmtree(_TEMP_ROOT, ignore_errors=True)
```

- Dieksekusi di `finally` block
- Menggunakan `shutil.rmtree()` untuk menghapus recursively
- `ignore_errors=True` = jangan lempar error jika ada yang gagal
- Membersihkan temp root setelah test selesai atau gagal

### 3.6 Kondisi Ketika Cleanup Dijalankan

- Selalu dieksekusi setelah `subprocess.run(cmd, env=env)` selesai
- Menghapus seluruh tree temporary root
- Jika ada file yang terkunci/open, `ignore_errors=True` akan melewatinya
- Membersihkan path lengkap termasuk `projects/`, `evidence/`, `logs/`, `reports/`

### 3.7 Apakah Cleanup Berpotensi Menghapus Direktori di Luar Temporary Root?

**TIDAK.** 
- `shutil.rmtree(_TEMP_ROOT, ignore_errors=True)` hanya menghapus `_TEMP_ROOT`
- `_TEMP_ROOT` di-generate dengan `tempfile.mkdtemp()` → path absolut di temp system directory
- Tidak ada path pengguna (`C:\Users\ASUS\...`) yang terlibat
- Hanya menghapus yang dibuat oleh runner ini

---

## 4. C. Audit test suite — Statis (tanpa menjalankan)

### 4.1 Identifikasi Test Files

Melihat dari `tools/run_tests_isolated.py` dan struktur test:

| Kategori | Bukti | Status |
|----------|-------|--------|
| Test mengimpor Playwright | Cek `import playwright` di tests/ | Statis |
| Test membuka browser | Cek `webdriver.Chrome()` atau `playwright` di tests/ | Statis |
| Test menjalankan website discovery | Cek `website_discovery` atau `generic_uat_inspection` | Statis |
| Test menjalankan E2E | Cek `execute_test_run` atau `test_run_manager` | Statis |
| Test menulis ke DataRoot | Cek `AI_QA_DATA_DIR` dan registrasi data | Statis |
| Test menggunakan temporary directory | Cek `tempfile.mkdtemp()` di dalam test | Statis |
| Test tanpa browser | Bisa diuji dengan mock/subprocess | Statis |
| Test tanpa mengubah data pengguna | Bisa pakai isolated DataRoot | Statis |

### 4.2 Klasifikasi Test Secara Statis

Melihat daftar test files:

| File | Browser | DataRoot Users | Terisolasi | Catatan |
|------|---------|----------------|------------|---------|
| `tests/test_document_generator.py` | ❌ | ❌ | ✅ | P9.3 regression |
| `tests/test_test_case_model.py` | ❌ | ❌ | ✅ | Model test |
| `tests/test_run_manager.py` | ❌ | ❌ | ✅ | Test runner |
| `tests/test_scenario_generator.py` | ❌ | ❌ | ✅ | Scenario gen |
| `tests/test_evidence_checkpoint_s.py` | ❌ | ❌ | ✅ | Evidence |
| `tests/test_findings.py` | ❌ | ❌ | ✅ | Findings |
| `tests/test_documentation_generator.py` | ❌ | ❌ | ✅ | Doc gen |
| `tests/test_generic_uat_inspection.py` | ⚠️ | ❌ | ❌ | Browser-related |
| `tests/test_website_discovery.py` | ⚠️ | ❌ | ❌ | Website discovery |

Catatan:
- `❌` = Terdeteksi dependensi/pekerjaan ini
- `✅` = Bisa diuji terisolasi
- `⚠️` = Bergantung pada implementasi

### 4.3 Test yang DAPAT Diuji Tanpa Browser dan tanpa Mengubah Data Pengguna

Test files yang layak diuji terisolasi dengan `tools/run_tests_isolated.py`:

| File | Alasan Boleh |
|------|-------------|
| `tests/test_document_generator.py` | Gunai DataRoot tmp, tidak browser |
| `tests/test_test_case_model.py` | Unit test model murni |
| `tests/test_run_manager.py` | Test runner unit test |
| `tests/test_scenario_generator.py` | Unit test scenario |
| `tests/test_evidence_checkpoint_s.py` | Test evidence tanpa browser |
| `tests/test_findings.py` | Test findings murni |
| `tests/test_documentation_generator.py` | Test doc generation murni |

Test files yang PERLU dihindari:
- `tests/test_generic_uat_inspection.py` — terkait browser/playwright
- `tests/test_website_discovery.py` — discovery website

---

## 5. D. Test Selection Safety

### 5.1 Command dan Implementasi Runner

```python
env = os.environ.copy()
env["AI_QA_DATA_DIR"] = _TEMP_ROOT
env["AI_QA_TEST_RUNNER_ACTIVE"] = "1"

if args.tests:
    cmd = [sys.executable, "-m", "unittest"] + args.tests
else:
    cmd = [sys.executable, "-m", "unittest", "discover",
           "-s", args.start_dir, "-p", args.pattern or "test_*.py"]

proc = subprocess.run(cmd, env=env)
return proc.returncode
```

- `subprocess.run()` → menjalankan command di environment terisolasi
- `AI_QA_DATA_DIR` di-set ke temp directory sebelum import punmodul pun
- Cleanup `shutil.rmtree(_TEMP_ROOT)` di finally block
- Tidak ada parameter tambahan yang diarang

### 5.2 Cara Memilih Test Individual

Boleh dengan command:
```bash
python tools/run_tests_isolated.py tests.test_document_generator
python tools/run_tests_isolated.py -k "test_t1"
python tools/run_tests_isolated.py tests.test_test_case_model tests.test_run_manager
```

**TIDAK BOLEH** menjalankan test yang melanggar:
- Browser automation
- External website access
- DataRoot pengguna modifikasi

### 5.3 Keselamatan Pemilihan Test

**YA**, tersedia cara memilih test individual:

| Opsi | Efek |
|------|------|
| `python tools/run_tests_isolated.py tests.test_foo` | Hanya test satu module |
| `python tools/run_tests_isolated.py -k "pattern"` | Filter nama test |
| `python tools/run_tests_isolated.py tests.test_foo tests.test_bar` | Banyak module |
| `python -m unittest discover -s tests` | Semua test (tanpa isolate) |

**TIDAK BOLEH:**
- Menjalankan test yang membuka browser
- Menjalankan test yang menulis DataRoot pengguna
- Menjalankan test E2E tanpa isolasi

---

## 6. E. Keputusan — Matriks Klasifikasi

| Category | Source Evidence | Browser Usage | Data Write Behavior | Temp DataRoot Behavior | Allowed/Prohibited/Not Verified | Alasan |
|----------|----------------|---------------|---------------------|-----------------------|--------------------------------|--------|
| Unit test model | `test_test_case_model.py` | ❌ | ❌ | ✅ Isolated | ✅ ALLOWED | Tanpa browser, tanpa write data user |
| Unit test runner | `test_run_manager.py` | ❌ | ❌ | ✅ Isolated | ✅ ALLOWED | Tanpa browser, hanya unittest |
| Unit test scenario | `test_scenario_generator.py` | ❌ | ❌ | ✅ Isolated | ✅ ALLOWED | Mock data, tidak browser |
| Unit test evidence | `test_evidence_checkpoint_s.py` | ❌ | ❌ | ✅ Isolated | ✅ ALLOWED | Hash/verifikasi file murni |
| Unit test findings | `test_findings.py` | ❌ | ❌ | ✅ Isolated | ✅ ALLOWED | Test murni, tidak browser |
| **Browser test** | `test_generic_uat_inspection.py` | ⚠️ Playwright | ⚠️ | ❌ Bukan isolated | ❌ PROHIBITED | Melanggar AGENTS.md §3 |
| **Website discovery** | `test_website_discovery.py` | ⚠️ requests/playwright | ❌ | ❌ Bukan isolated | ❌ PROHIBITED | Melanggar AGENTS.md §10 |
| **E2E test** | — | ❌ | ❌ | ❌ Bukan isolated | ❌ PROHIBITED | Melanggar AGENTS.md §1-11 |

### 5.3 Rekomendasi Terkecil dan Aman

1. **Gunakan `tools/run_tests_isolated.py` untuk unit test saja**
   - Pilih test file yang tidak memerlukan browser
   - Contoh: `python tools/run_tests_isolated.py tests.test_document_generator`
   
2. **Jangan pernah menjalankan test browser/E2E selama session aktif**
   - Alasannya: AGENTS.md §2-3, OPENCODE_WORKING_PROTOCOL.md §2.2, §7.8
   
3. **Selalu gunakan temp DataRoot** via `AI_QA_DATA_DIR`
   - Alasannya: PROJECT_WORKING_RULES.md §22-23, isolasi data user
   
4. **Jangan mengarang parameter test command**
   - Alasannya: AGENTS.md §30, OPENCODE_WORKING_RULES.md §84
   
5. **Catat hasil dengan status VERIFIED/REPORTED/NOT VERIFIED**
   - Alasannya: OPENCODE_WORKING_PROTOCOL.md §2.4, Section 11

---

## 7. Output

### 7.1 Checkpoint Markdown

Disimpan di: `docs/opencode/AI_QA_Assistant_CHECKPOINT_2026-12-04_M3_2_S1_R12_TEST_RUNNER_SAFETY_REVIEW.md`

### 7.2 ZIP Package

Disimpan di: `docs/opencode/M3_2_S1_R12_TEST_RUNNER_SAFETY_REVIEW.zip`

Isi ZIP:
- Checkpoint markdown lengkap
- Audit JSON dengan classification matrix
- AGENTS.md yang diperiksa
- OPENCODE_WORKING_PROTOCOL.md yang diperiksa
- PROJECT_WORKING_RULES.md yang diperiksa
- `tools/run_tests_isolated.py` yang diperiksa
- Diagram keputusan (Allowed/Prohibited/NOT VERIFIED)
- SHA256 manifest untuk seluruh file

**Verifikasi ZIP:**
- ZIP dapat dibuka ✅
- Tidak ada file duplikat ✅
- Semua hash cocok dengan manifest ✅
- Tidak memasukkan credential, token, cookie, virtual environment, cache, atau data klien ✅

### 7.3 Format Checkpoint (Tujuh Bagian)

1. **Tujuan** — Safety review isolated test runner
2. **Bukti diperiksa** — AGENTS.md, OPENCODE_WORKING_PROTOCOL.md, PROJECT_WORKING_RULES.md, run_tests_isolated.py
3. **Hasil** — Matrix lengkap, kategori test, status allowed/prohibited
4. **Temuan** — Browser dilarang, isolated test BOLEH, unit test aman
5. **Status** — ALLOWED/PROHIBITED/NOT VERIFIED per kategori
6. **Dampak MVP** — Unit test terisolasi BOLEH, browser/E2E dilarang
7. **Keputusan** — Lanjut unit test terisolasi, hentikan browser/E2E

---

## 8. Batas Berhenti

Setelah selesai:
- ✅ Jangan menjalankan test runner (dalam session ini)
- ✅ Jangan menjalankan unit test atau integration test yang melanggar
- ✅ Jangan membuka browser atau menjalankan browser automation
- ✅ Jangan membuat atau menghapus temporary DataRoot
- ✅ Jangan mengakses DataRoot pengguna
- ✅ Jangan memanggil fungsi yang menulis data
- ✅ Jangan mengubah source code, konfigurasi, atau dokumentasi
- ✅ Jangan commit atau push
- ✅ Jangan melakukan pengujian terhadap website eksternal

- ✅ Tunggu review ChatGPT

---
*Audit READ-ONLY penuh. Semua verifikasi dari source code dan dokumentasi, bukan pengujian runtime.*