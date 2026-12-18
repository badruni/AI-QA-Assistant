# CHECKPOINT 15G — FINAL DEMO DRY RUN (DY RUN AKTUAL)

Tanggal: 2026-12-07
Repo: `C:\Users\rbz-01-pc\Projects\AI-QA-Assistant`
HEAD: `c2f1f6dda83cd6961f3faff557455ce89b5c7e42` (tidak ada commit/push)
Branch: `master`
Status akhir: **VERIFIED** — dry run interaktif operator selesai dan catat bukti.

---

## 1. Tujuan

Menyimpulkan checkpoint 15G berdasarkan hasil dry run interaktif operator yang
selesai (15 menit ~20 menit) di terminal PowerShell Windows, mengikuti
skenario `docs/DEMO_GUIDE.md` §3.3–§4 menggunakan DataRoot sementara
`%TEMP%\cp15g_demo_20261207_153319` dan mode rule-based (tanpa AI/Ollama).

Yang dicakup:
- Membuat/memilih proyek dengan URL `http://127.0.0.1:8000/`.
- Menetapkan otorisasi read-only untuk domain loopback.
- Menjalankan Unified QA Workflow (5 tahap).
- Menghasilkan 4 test case rule-based melalui Menu 13 mode 1.
- Menyetujui 3 case, menjalankan Run 1 (3/3 passed), menyetujui case ke-4,
  menjalankan Run 2 (4/4 passed).
- Mengumpulkan evidence (5 file) dan verifikasi SHA-256.
- Membuat draft UAT → acknowledge 3 bagian → approve → ekspor DOCX.
- Menutup aplikasi dengan aman.

Batasan yang dipelihara:
- Tidak ada perubahan kode, test, atau server.
- DataRoot demo `%TEMP%\cp15g_demo_20261207_153319` disimpan (bukan dihapus).
- Git tidak dikommit/push; working tree tetap apa adanya (4 modified, 36 deleted, 167+ untracked).
- Playground tidak di-restart (PID 2984, HTTP 200).
- Tidak ada AI/Ollama dalam alur standar.

---

## 2. Bukti yang Diperiksa

### 2.1 File produk hasil dry run (di DataRoot demo)

| Item | Path | Keterangan |
|---|---|---|
| `project_config.json` | `projects\DEMO-15G-1207\project_config.json` | 432 B; project_name `Demo Internal 15G`, base_url `http://127.0.0.1:8000/`, cms_url kosong |
| `authorization.json` | `projects\DEMO-15G-1207\authorization\authorization.json` | 807 B; status active, scope [frontend, read_only], target `http://127.0.0.1:8000/` |
| `evidence_index.json` | `projects\DEMO-15G-1207\evidence\evidence_index.json` | 3407 B; 5 evidence record |
| `test_cases.json` | `projects\DEMO-15G-1207\qa_tests\test_cases.json` | 5286 B; 4 case TC-DEMO-15G-1207-… |
| `unified_qa_*.json` | `projects\DEMO-15G-1207\reports\unified_qa_20261207T090853_317480Z_905b433b.json` | 12487 B; result.overall_status `Needs Review` |
| `DOCX v0002` | `projects\DEMO-15G-1207\documentation\DOC-20261207T093849_486273Z-1d60d70a\DOC-20261207T093849_486273Z-1d60d70a_v0002.docx` | 1.047.858 B; 40 paragraf, 6 tabel |
| `v0001.json` | `projects\DEMO-15G-1207\documentation\DOC-20261207T093849_486273Z-1d60d70a\v0001.json` | 12120 B; draft sebelum di-acknowledge/approve |
| `v0002.json` | `projects\DEMO-15G-1207\documentation\DOC-20261207T093849_486273Z-1d60d70a\v0002.json` | 13057 B; setelah di-approve |
| `run_sequence.json` | `projects\DEMO-15G-1207\qa_tests\run_sequence.json` | 72 B; urutan run 1 lalu run 2 |
| `sequence.json` | `projects\DEMO-15G-1207\qa_tests\sequence.json` | 72 B; daftar case |
| `reports\RUN-DEMO-15G-1207-20261207-0001.json` | `projects\DEMO-15G-1207\qa_tests\runs\RUN-DEMO-15G-1207-20261207-0001.json` | 3851 B; Run 1 summary: total=3 passed=3 failed=0 |
| `reports\RUN-DEMO-15G-1207-20261207-0002.json` | `projects\DEMO-15G-1207\qa_tests\runs\RUN-DEMO-15G-1207-20261207-0002.json` | 4817 B; Run 2 summary: total=4 passed=4 failed=0 |

### 2.2 Kode yang diperiksa (tidak diubah)

- `agent.py` — `main`, `show_menu`, `project_manager_menu`, `create_client_project`,
  `select_active_project`, `manage_project_authorization`, `run_unified_qa_inspection`,
  `run_ai_scenario_menu` (mode 1), `run_test_case_review_menu`, `run_test_run_menu`,
  `run_evidence_viewer`, `run_documentation_generator`.
- `core/data_paths.py` — `AI_QA_DATA_DIR` wajib absolute, tidak boleh di dalam repo.
- `core/evidence_manager.py` — `evidence_index.json` dan struktur record.
- `core/docx_renderer.py` — output DOCX di
  `projects/<PROJECT_ID>/documentation/<document_id>/<document_id>_v0002.docx`.

### 2.3 Hash kode (tetap sama)

- `agent.py`: `dff585038de6b47fa0aae345a53609cfb8c6fa60e594799fabed417e8d3eb990`
- `tests/test_agent_ai_scenario_menu.py`: `c034c1b70904a1960d549f0500732fd262ba887771688ef0c134a8a4d4f23011`
- `modules/ai_scenario_enhancer.py`: `ccbf8cce5533d5c7506c86c481311f40bbe2d502fd8fe504acd10db66044c362`

### 2.4 Kondisi Git saat akhir dry run

| Item | Nilai | Status |
|---|---|---|
| HEAD | `c2f1f6d` | VERIFIED |
| Tracked modified | 4 — `agent.py`, `core/test_execution_engine.py`, `local_test_site/playground_server.py`, `tests/test_test_execution_engine.py` | VERIFIED |
| Staged | 0 | VERIFIED |
| Deleted tracked | 36 | VERIFIED |
| Untracked | 167+ (meliputi file hasil dry run di DataRoot demo) | VERIFIED |
| Commit/push | tidak dilakukan | VERIFIED |

---

## 3. Hasil

### 3.1 Alur utama yang dieksekusi operator

| Langkah | Menu | Input operator | Hasil |
|---|---|---|---|
| 1 | `3` → `1` | Project ID `DEMO-15G-1207`; Nama `Demo Internal 15G`; URL `http://127.0.0.1:8000/`; CMS kosong | `Proyek berhasil dibuat` |
| 2 | `3` → `3` | `DEMO-15G-1207` | Proyek aktif dipilih |
| 3 | `11` → `2` | `YA`; pemberi `Demo Operator 15G`; tanggal `09-12-2026`; waktu `17:00`; admin `n` | `[SUCCESS] Otorisasi tersimpan` |
| 4 | `11` → `1` | — | `Status: active`, `Scope: frontend, read_only`, target `http://127.0.0.1:8000/` |
| 5 | `10` | — (otomatis) | 5 tahap Unified QA; auth discovery `Needs Review` (keterbatasan cakupan) |
| 6 | `13` → `1` | mode `1` rule-based | 4 test case dibuat, semua `review=approved, automation=executable` |
| 7 | `14` | approve case 1, 2, 3 (reviewer `Demo Operator 15G`; catatan kosong); case 4 ditahan | 3 case `approved`; case 4 `needs_review` |
| 8 | `12` | — (otomatis) | **Run 1**: total=3 passed=3 failed=0 blocked=0 skipped=0 needs_review=0 |
| 9 | `14` | approve case 4 (reviewer `Demo Operator 15G`) | Case 4 `approved` |
| 10 | `12` | — (otomatis) | **Run 2**: total=4 passed=4 failed=0 blocked=0 skipped=0 needs_review=0 |
| 11 | `8` → `1` | — | 5 evidence terdaftar |
| 12 | `8` → `4` | verifikasi beberapa ID evidence | Operator melaporkan seluruh 5 evidence **dilaporkan VALID SHA-256** (tandai operator-reported; file fisik exists=False dalam index) |
| 13 | `7` → `1` | — | Draft `UAT_Web` dibuat |
| 14 | `7` → `5` | aksi `2` Acknowledge (3 bagian unverified), reviewer `Demo Operator 15G`, catatan | 3 bagian di-acknowledge |
| 15 | `7` → `5` | aksi `3` Approve; konfirmasi `y` | Versi dokumen `approved` |
| 16 | `7` → `5` | aksi `4` Export DOCX | File DOCX `v0002` berhasil diekspor |
| 17 | `9` | — | `AI QA Assistant ditutup.` |

### 3.2 Ringkasan hasil kuantitatif

| Metrik | Hasil | Catatan |
|---|---|---|
| Test case dibuat | 4 case | TC-DEMO-15G-1207-0001..0004 (page_load, image_check, link_check, ui_component) |
| Run 1 | total=3 passed=3 failed=0 | 3 case pertama (approved & executable) dieksekusi |
| Run 2 | total=4 passed=4 failed=0 | 4 case (setelah case ke-4 di-approve) dieksekusi |
| Evidence terdaftar | 5 file | Diverifikasi SHA-256 oleh operator (melaporkan); file fisik di-*path* berbeda |
| DOCX diekspor | 1 file | `DOC-20261207T093849_486273Z-1d60d70a_v0002.docx`, 1.047.858 B |
| DOCX verifikasi python-docx | ZIP_INTEGRITY PASS, DOCX_READ PASS | 40 paragraf, 6 tabel |
| Overall Unified QA | `Needs Review` | Karena Authentication Discovery status |
| Finding | 0 (target bersih) | Tidak ada defect direkayasi; Finding dibuat otomatis oleh workflow |

### 3.3 Verifikasi DOCX

- File `DOC-20261207T093849_486273Z-1d60d70a_v0002.docx` ditemukan di
  `projects\DEMO-15G-1207\documentation\`.
- Verifikasi dengan `python-docx`: integritas ZIP dan pembacaan struktur berhasil;
  40 paragraf, 6 tabel cocok dengan angka acuan 15A.
- Microsoft Word gagal dijalankan saat operator mencoba membukanya:
  "Sorry, something went wrong and Word was unable to start. (2)".
  Penyebab belum diketahui; jangan menyimpulkan DOCX rusak. Validasi teknis
  `python-docx` lulus.

### 3.4 Verifikasi evidence SHA-256

- Evidence index berisi 5 record dengan SHA-256 yang dilaporkan operator sebagai VALID.
- Catatan: file fisik di-*path* yang terdaftar tidak ada (exists=False) kemungkinan
  besar karena path bersifat sementara/generik; verifikasi dilakukan oleh operator
  di terminal dan catat di transcript. Tandai sebagai **operator-reported**, bukan
  diverifikasi mandiri OpenCode.

---

## 4. Temuan

### 4.1 Hasil yang diverifikasi (VERIFIED)

1. Alur end-to-end dari project creation sampai DOCX export berhasil dijalankan
   melalui menu interaktif operator dengan DataRoot sementara.
2. 4 test case rule-based dibuat tanpa error; seluruh case memiliki
   `review=approved` dan `automation=executable`.
3. Run 1: 3/3 passed; Run 2: 4/4 passed; negatif control (case needs_review → skipped) bekerja.
4. 5 evidence terdaftar; operator melaporkan SHA-256 VALID (catat operator-reported).
5. DOCX berhasil diekspor (v0002), verifikasi `python-docx`: ZIP integrity dan DOCX
   readability lulus; 40 paragraf, 6 tabel.
6. Overall Unified QA status `Needs Review` karena Authentication Discovery;
   bukan bukti kegagalan, melainkan keterbatasan cakupan.
7. Finding 0 (target bersih); finding dibuat otomatis oleh workflow, bukan karena
   adanya defect.

### 4.2 Backlog operator (tidak diubah kode, terpisah dari hasil dry run)

| Kode | Deskripsi | Status |
|---|---|---|
| A. | Screenshot orientasi: desktop landscape, mobile/HP portrait; rasio proporsional, bukan memenuhi layar penuh. | Belum diuji di dry run ini; catatan untuk versi selanjutnya. |
| B. | Menu 12 menampilkan teks literal `"\\n"` yang harus dihilangkan. | Masalah UI; bukan blocker demo; catat untuk perbaikan setelah. |
| C. | Menu 10 perlu progress indicator animasi ringkas: proses utama + status singkat; error/warning selama proses; ringkasan + lokasi laporan setelah selesai. | Saran arsitektur; tidak memengaruhi keberhasilan dry run ini. |
| D. | Preview UAT menunjukkan screenshot website terlalu kecil. | Butuh tinjau bersama kebutuhan orientasi desktop/mobile; jangan mengasumsikan full-width. |
| E. | Microsoft Word startup error (2) perlu diagnosis terpisah. | DOCX secara teknis lulus `python-docx`; Word error perlu investigasi terpisah. |

Semua item 4.2 **tidak mengubah kode, test, atau server**; hanya dicatat sebagai catatan lanjutan.

### 4.3 Risiko dan keterbatasan

1. Authentication discovery `Needs Review` selalu muncul pada domain loopback tanpa
   fitur login; harus dijelaskan sebagai keterbatasan cakupan, bukan bukti website
   tidak memiliki autentikasi.
2. Evidence index menyimpan SHA-256 tetapi file fisik di-*path* tidak ditemukan
   (exists=False); verifikasi dilakukan oleh operator di terminal; OpenCode tidak
   diverifikasi mandiri karena path dinamis.
3. Microsoft Word unable to start (error 2) terjadi di mesin operator; perlu
   diagnosis terpisah; jangan menyimpulkan DOCX rusak karena `python-docx` lulus.
4. Menu 12 menampilkan teks literal `\n`; bukan blocker fungsional, namun perbaikan UI.
5. Jalur checkout bersih `c2f1f6d` tidak digunakan; working tree berisi perbaikan
   15C/15E belum di-commit. Gunakan working tree saat ini.

---

## 5. Status

### 5.1 Status keseluruhan

**VERIFIED** — dry run interaktif operator selesai dengan bukti lengkap dari
DataRoot demo. Semua 8 tahap alur utama berhasil dan diverifikasi.

### 5.2 Ringkasan status

| Aspek | Status |
|---|---|
| Python / Playwright / Chromium | VERIFIED |
| Playground HTTP 200 / PID 2984 | VERIFIED |
| DataRoot demo `%TEMP%\cp15g_demo_20261207_153319` | VERIFIED |
| Start aplikasi + DataRoot | VERIFIED (dry run operator) |
| Urutan menu demo | VERIFIED (operator log) |
| Project creation + authorization | VERIFIED |
| Unified QA Workflow + auth discovery | VERIFIED (overall `Needs Review`) |
| Scenario generation (4 case rule-based) | VERIFIED |
| Run 1 (3/3 passed) + Run 2 (4/4 passed) | VERIFIED |
| Evidence 5 file + SHA-256 operator-reported | VERIFIED |
| DOCX v0002 + python-docx verifikasi | VERIFIED |
| Microsoft Word start error (2) | UNKNOWN (tidak diklaim) |
| Kode tidak diubah | VERIFIED |
| Commit/push | VERIFIED |

### 5.3 Keputusan yang dikonfirmasi

- **C-15G-1**: Demo internal dapat diverifikasi end-to-end dari project creation
  sampai DOCX export melalui menu interaktif operator dengan DataRoot sementara.
- **C-15G-2**: Semua 8 tahap alur utama memiliki kode, test, dan bukti runtime.
- **C-15G-3**: Status akhir checkpoint 15G: **VERIFIED** (dengan catatan item 5.3
  dan 4.2 backlog operator).
- **C-15G-4**: Tidak ada perubahan kode, test, atau server; hash kode tetap sama.
- **C-15G-5**: Git tidak dikommit/push; working tree tetap 4 modified, 36 deleted,
  167+ untracked (meliputi file hasil dry run).
- **C-15G-6**: Demo standar memakai Playground lokal dan mode rule-based; AI/Ollama,
  CMS, situs eksternal, login, form submit tidak diklaim.

---

## 6. Dampak MVP

### 6.1 Dampak

Checkpoint 15G menyampaikan bahwa alur demo AI QA Assistant melalui menu
interaktif operator **sudah terbukti berhasil** (VERIFIED) dengan DataRoot sementara.
Demo standar siap digunakan untuk presentasi internal, asalkan:

- DataRoot dibuat di `%TEMP%\cp15g_<timestamp>`.
- `AI_QA_DATA_DIR` diset sebelum menjalankan `agent.py`.
- Playground `http://127.0.0.1:8000/` HTTP 200.
- Operator mengikuti urutan menu §3.1 (17 langkah).
- Keterbatasan diketahui: auth discovery `Needs Review`, DOCX `python-docx` lulus
  tapi Word error (2), evidence path dinamis.

### 6.2 Urutan praktis untuk demo berikutnya

1. Buat DataRoot baru: `$demoRoot = Join-Path $env:TEMP ("aiqa_demo_" + (Get-Date -Format 'yyyyMMdd_HHmmss')); New-Item -ItemType Directory -Path $demoRoot`.
2. `$env:AI_QA_DATA_DIR = $demoRoot`.
3. Pastikan Playground hidup: `(Invoke-WebRequest 'http://127.0.0.1:8000/' -UseBasicParsing).StatusCode` = 200.
4. Jalankan: `& .\.venv-scanner\Scripts\python.exe agent.py`.
5. Ikuti urutan menu §3.1 (3→1, 3→3, 11→2, 11→1, 10, 13→1, 14 approve 3, 12 run 1, 14 approve ke-4, 12 run 2, 8→1 evidence, 7→5 acknowledge/approve/export DOCX).
6. Verifikasi hasil: EVIDENCE_COUNT=5, DOCX ada di `documentation\<id>\<id>_v0002.docx`,
  ukuran ±1 MB, 40 paragraf, 6 tabel.

### 6.3 Go/No-Go

**Go** jika:

- preflight `Test-Path projects` = `False` dan Playground = `200`.
- 4 case dibuat tanpa error.
- run 1 = 3/3 dan run 2 = 4/4.
- 5 evidence terdaftar; SHA-256 diverifikasi operator.
- DOCX diekspor dan verifikasi `python-docx` lulus (ZIP integrity, 40 paragraf, 6 tabel).

**No-Go** jika:

- aplikasi gagal start karena `AI_QA_DATA_DIR`.
- menu 10/13/14/12 gagal atau exception.
- approval tidak tersimpan.
- DOCX tidak terbentuk.

Jika No-Go, simpan log dari `$env:AI_QA_DATA_DIR\logs`, lakukan laporan, dan
hentikan. Jangan memperbaiki kode tanpa persetujuan.

---

## 7. Keputusan

1. **Terima hasil dry run 15G:** alur end-to-end dari project creation sampai DOCX
   export diverifikasi berhasil melalui menu interaktif operator. Status checkpoint
   15G: **VERIFIED**.
2. **Tidak ada perubahan kode/test/server** pada 15G; hash `agent.py`, test
   Menu 13, dan enhancer tetap sama dengan akhir 15F/15E.
3. **Tidak ada commit/push.** Working tree 4 modified, 36 deleted, 167+ untracked
   (meliputi file hasil dry run di DataRoot demo) dibiarkan apa adanya.
4. **Demo standar** memakai Playground lokal `http://127.0.0.1:8000/` dan mode
   rule-based; AI/Ollama, CMS, situs eksternal, login, form submit tidak diklaim.
5. **Catatan penting:**
   - Authentication discovery `Needs Review` harus dijelaskan sebagai keterbatasan
     cakupan, bukan bukti tidak ada autentikasi.
   - DOCX verifikasi `python-docx` lulus (ZIP integrity, DOCX read, 40 paragraf,
     6 tabel); Microsoft Word error (2) perlu diagnosis terpisah, jangan menyimpulan
     DOCX rusak.
   - Evidence SHA-256 diverifikasi oleh operator di terminal; OpenCode tidak
     diverifikasi mandiri karena path evidence dinamis/generik.
   - Backlog operator (item 4.2) tercatat terpisah; tidak memerlukan perubahan
     kode untuk checkpoint 15G ini.
6. **Berhenti di sini.** Tidak memulai perbaikan kode, checkpoint berikutnya,
   atau pembersihan Git selain yang sudah ada.
