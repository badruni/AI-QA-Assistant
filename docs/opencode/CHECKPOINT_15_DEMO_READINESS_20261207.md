# CHECKPOINT 15 — DEMO READINESS FINALIZATION — 7 December 2026

| Field | Value |
|---|---|
| Date and time | 2026-12-07 11:35 WIB (Asia/Jakarta, +07:00) |
| Phase and active task | Checkpoint 15 — finalisasi kesiapan demo MVP (Tahap A–H) |
| Repository | `C:\Users\rbz-01-pc\Projects\AI-QA-Assistant` |
| Branch / HEAD | `master` / `c2f1f6dda83cd6961f3faff557455ce89b5c7e42` |
| Python | 3.14.10 (`.venv-scanner\Scripts\python.exe`) |
| Protocol | `docs/OPENCODE_WORKING_PROTOCOL.md` v1.1, `docs/PROJECT_WORKING_RULES.md` v1.1 |
| Target demo | `http://127.0.0.1:8000/` (loopback) |
| Overall status | **VERIFIED — DEMO READY WITH STATED LIMITATIONS** |

---

## 1. Ringkasan Eksekutif

Checkpoint 15 menyelesaikan kesiapan demo MVP berdasarkan bukti Checkpoint 14A,
14B, dan 14C. Tiga dokumen demo dibuat: panduan operator, troubleshooting, dan
readiness checklist. Data/evidence contoh dari 14C disalin secara byte-identik ke
`docs/demo_samples/` beserta SHA-256, dan contoh QA report DOCX diringkas dari file
aktual.

BL-17 diputuskan dengan **Opsi A (perbaikan minimal)**: `_inspect_images` tidak lagi
menghitung `<img>` tanpa sumber sebagai `unverified`. Perbaikan diverifikasi dengan
35 test modul (termasuk 2 test baru) dan probe read-only ke Playground yang
menghasilkan `images=11 ok=11 ... without_src=1` serta status langkah `passed`.

Tidak ada demo E2E penuh baru yang dijalankan pada Checkpoint 15. Bukti alur
end-to-end tetap berasal dari 14C; perbaikan BL-17 diverifikasi pada tingkat langkah
dan test. Playground PID 2984 tetap berjalan dan tidak dihentikan.

---

## 2. Baseline dan Audit Artefak

### 2.1 Git

| Pemeriksaan | Hasil | Status |
|---|---|---|
| Branch | `master` | VERIFIED |
| HEAD | `c2f1f6dda83cd6961f3faff557455ce89b5c7e42` | VERIFIED |
| Tracked modified | 3 — `core/test_execution_engine.py`, `tests/test_test_execution_engine.py`, `local_test_site/playground_server.py` | VERIFIED |
| Staged | 0 | VERIFIED |
| Deleted tracked | 36 — file `docs/opencode/*` lama | VERIFIED |
| Untracked | 154 sebelum pekerjaan 15; 159 setelah 5 path deliverable baru | VERIFIED |
| Python | 3.14.10 | VERIFIED |

Catatan penting: 36 file `docs/opencode/*` berstatus deleted, dan **semuanya memiliki
salinan byte-identik di `docs/`**. Keadaan ini sudah ada sebelum Checkpoint 15
(merupakan pemindahan working tree, bukan akibat 15). Tidak ada `git restore`,
`checkout`, `reset`, `clean`, atau penghapusan yang dilakukan. Keadaan ini dicatat
sebagai temuan out-of-scope dan bukti tambahan BL-08.

### 2.2 Playground

| Item | Nilai | Status |
|---|---|---|
| Listener | `127.0.0.1:8000`, PID 2984 | VERIFIED (read-only) |
| `GET /` | HTTP 200, 22.971 B | VERIFIED |
| Source | `local_test_site/playground_server.py`, SHA-256 `B40ADC40…29B8EE` | VERIFIED |
| `request_queue_size` | 64 | VERIFIED (14B/14C) |
| Tindakan 15 | tidak dihentikan, tidak diubah, tidak di-restart | VERIFIED |

### 2.3 Artefak 14C

Folder `C:\Users\rbz-01-pc\AppData\Local\Temp\cp14c_run_20261207_105932\` masih ada
(52 file). Hash kunci dihitung ulang dan cocok dengan laporan 14C:

| Artefak | Ukuran | SHA-256 (awal) |
|---|---:|---|
| `work/results.json` | 39.076 B | `8271401e2a5aae1c65e720a3f784504d77406c5ad6b02772d440fbf519a1cfa4` |
| `work/audit_checks.json` | 7.673 B | `e9dcdd645896162b16a1fd956644edd6ee9b2ac11da7fea1030697846c369b7a` |
| `findings/findings.json` | 1.051 B | `7bfe0b3fb14e9013169ebb0eb35a227d945835e629ea01f7260251e8b16d096d` |
| `qa_tests/test_cases.json` | 5.338 B | `080766bb678484e43c956c50fb1524f3169c45cb232ef2f1a2309d06278c37e2` |
| DOCX v0002 | 1.047.858 B | `9062e2270e890f128af872f237d43954b981ab1f6dc2a768a0da5f173c0e8cb0` |

DOCX dibuka ulang dengan `python-docx`: 40 paragraf, 6 tabel, status akhir
`APPROVED`.

---

## 3. Keputusan BL-17 — Opsi A (Perbaikan Minimal)

### 3.1 Masalah

`_inspect_images` menghitung semua elemen `<img>`. Placeholder
`<img id="modalImage" alt="Pratinjau gambar">` tanpa `src` memiliki `complete=true`,
`naturalWidth=0`, dan tanpa respons HTTP, sehingga masuk `unverified` dan membuat
langkah `needs_review` meskipun 11 gambar nyata termuat (`images=12 ok=11
unverified=1`). Scanner frontend sudah mengabaikan gambar tanpa `currentSrc`;
engine belum, sehingga terjadi inkonsistensi.

### 3.2 Alternatif

| Opsi | Isi | Penilaian |
|---|---|---|
| **A (dipilih)** | Saring elemen tanpa `src`/`currentSrc`/`srcset` sebelum klasifikasi; hitung sebagai `without_src`; tetap `needs_review` bila tidak ada gambar bersumber | Perbaikan kecil, satu fungsi, sesuai perilaku scanner, dapat diuji |
| B | Terima sebagai keterbatasan; dokumentasikan `needs_review` | Tidak salah secara keamanan, tetapi menghalangi `passed` dan mempertahankan inkonsistensi |

Opsi A dipilih karena lingkupnya kecil (satu fungsi + satu blok JS), tidak mengubah
kontrak keamanan (HTTP error tetap `failed`; request tanpa respons tetap
`unverified`), dan menutup temuan yang sudah dikonfirmasi.

### 3.3 Perubahan

`core/test_execution_engine.py`:

- `_IMAGE_STATE_JS` menambahkan `has_srcset: !!image.srcset`.
- `_inspect_images` menyaring gambar tanpa `src`/`currentSrc`/`srcset`.
- `without_src` dicantumkan pada ringkasan hanya bila lebih dari 0.
- Bila semua `<img>` adalah placeholder, hasil tetap `needs_review` dengan pesan
  "Tidak ada elemen `<img>` dengan sumber (src)".

Kontrak klasifikasi setelah perubahan:

| Kondisi | Status |
|---|---|
| HTTP >= 400 | `failed` (broken) |
| HTTP 2xx tetapi tidak dapat didekode | `failed` (broken) |
| Lengkap dan `naturalWidth > 0` | `passed` (ok) |
| Belum lengkap | `needs_review` (pending) |
| Lengkap, lebar 0, tanpa respons HTTP | `needs_review` (unverified) |
| Tanpa `src`/`currentSrc`/`srcset` | tidak dihitung; `without_src` |
| Semua elemen tanpa sumber | `needs_review` |

### 3.4 Bukti verifikasi

| Bukti | Hasil |
|---|---|
| `tests/test_test_execution_engine.py` | 35 test OK (33 lama + 2 baru: T-06h, T-06i) |
| Probe read-only Playground | `STATUS passed`; `images=11 ok=11 broken=0 unverified=0 pending=0 without_src=1` |
| Test gambar rusak/404/200-invalid | Tetap `failed` (test lama lulus) |
| Test request tanpa respons | Tetap `needs_review` (test lama lulus) |

Probe memakai DataRoot sementara `…\bl17_dataroot_20261207_112159` dan proyek
sementara `…\bl17_probe_g15h5w9m`; tidak menulis ke repository atau DataRoot asli.

---

## 4. Deliverable Dokumentasi

| File | Isi | Status |
|---|---|---|
| `docs/DEMO_GUIDE.md` | Prosedur demo pemula: prasyarat, DataRoot, Playground, 10 langkah menu, hasil yang diharapkan, traceability, keterbatasan | VERIFIED |
| `docs/DEMO_TROUBLESHOOTING.md` | 16 gejala + penyebab + tindakan aman, stop conditions, diagnostik | VERIFIED |
| `docs/DEMO_READINESS_CHECKLIST.md` | Checklist A–H dengan status VERIFIED-15 / VERIFIED-14C / TO-VERIFY, regression, Go/No-Go, sign-off | VERIFIED |
| `docs/demo_samples/README.md` | Provenance dan hash salinan artefak 14C | VERIFIED |
| `docs/demo_samples/project_config.14c.json` | Salinan byte-identik | VERIFIED |
| `docs/demo_samples/authorization.14c.json` | Salinan byte-identik | VERIFIED |
| `docs/demo_samples/test_cases.14c.json` | Salinan byte-identik (keadaan akhir 14C) | VERIFIED |
| `docs/demo_samples/evidence_index.14c.json` | Salinan byte-identik | VERIFIED |
| `docs/demo_samples/qa_report_14c_excerpt.md` | Ringkasan struktur/isi DOCX 14C | VERIFIED |

Semua salinan memiliki hash yang sama dengan sumber 14C (lihat §6).

---

## 5. Perubahan Source dan Backup

### 5.1 File source yang diubah

| File | Sebelum | Sesudah | Perubahan |
|---|---:|---:|---|
| `core/test_execution_engine.py` | 31.520 B, `95541B30…A927083` | 32.224 B, `FD165FEF…21F936` | filter placeholder + `without_src` |
| `tests/test_test_execution_engine.py` | 21.352 B, `0A3FAE2F…EE6E10` | 22.391 B, `2CCEBC30…88885E` | fixture + 2 test |

Tidak ada perubahan baru pada 15 untuk `modules/frontend_scanner.py`,
`local_test_site/playground_server.py`, `agent.py`, atau guard keamanan.

### 5.2 Backup

| Item | Nilai |
|---|---|
| Folder | `backups\before_bl17_img_without_src_20261207_112038\` |
| Isi | 2 file source + `SHA256SUMS.txt` |
| Verifikasi | hash salinan = hash source sebelum edit (keduanya MATCH) |
| Backup lama | tidak ditimpa/dihapus |

---

## 6. Test dan Verifikasi yang Dijalankan

### 6.1 Regression (satu modul per proses)

| Perintah | Hasil |
|---|---|
| `…\python.exe tools\run_tests_isolated.py tests\test_test_execution_engine.py` | **35 test, OK**, 29,578 s |
| `…\python.exe tools\run_tests_isolated.py tests\test_playground_server_backlog.py` | **8 test, OK**, 6,865 s |
| `…\python.exe tools\run_tests_isolated.py tests\test_image_inspection.py` | **3 test, OK**, 2,770 s |
| `…\python.exe tools\run_tests_isolated.py tests\test_qa_playground_browser_e2e.py` | **16 test, OK**, 15,309 s |
| **Total** | **62 test, OK** |

### 6.2 Probe Playground

```text
STATUS passed
STEP 1 passed HTTP 200.
STEP 2 passed Semua gambar termuat. images=11 ok=11 broken=0 unverified=0 pending=0 without_src=1.
```

### 6.3 Format file

| File | Encoding | Akhir baris | Trailing whitespace |
|---|---|---|---|
| Source/test yang diubah | UTF-8 tanpa BOM (dipertahankan) | CRLF (dipertahankan) | tidak ada yang baru |
| Dokumen baru `docs/*.md`, `docs/demo_samples/*` | UTF-8 tanpa BOM | LF | tidak ada |

Pemeriksaan trailing whitespace dan final newline dilakukan secara read-only setelah
penulisan.

### 6.4 Hash deliverable

| File | Ukuran | SHA-256 |
|---|---:|---|
| `docs/DEMO_GUIDE.md` | 14.028 B | `9C8CAF61B58A488B3E35EFFBA013B93B8972A106CA729D739F76FCB9A4A3AFA1` |
| `docs/DEMO_TROUBLESHOOTING.md` | 10.390 B | `08DF6E09D1B098D60A349C64128E324F7613DC97A3C2D825C3B0FD204C37B5E8` |
| `docs/DEMO_READINESS_CHECKLIST.md` | 8.262 B | `1B5054109E83D321062786BB25423C88ABB333C4C3A74235C64F304C73FF11AE` |
| `docs/DEVELOPMENT_BACKLOG.md` | 14.695 B | `C70D915CD8395D429D0953642833B3CD721BF00EB8448935F3B997B6B73B34FE` |
| `docs/demo_samples/README.md` | 2.479 B | `E9FA5AAAA59EB86BE41EC23067E1D6897CA6EA748D7BCC728703985A5D9150F5` |
| `docs/demo_samples/qa_report_14c_excerpt.md` | 3.362 B | `FFC4598E079EF8732F3B60785D585DEBD7776FCA09BA9DF69B16B2C4AAAAC573` |
| `docs/demo_samples/project_config.14c.json` | 427 B | `D065E0F900A29DE8AC2590CFFD795A59E6E5A2DFCD5D4D0B2DA0CFF7C8737242` |
| `docs/demo_samples/authorization.14c.json` | 845 B | `E81FBB916252399B4C970809F14845A0854150B19E012A8FADC0E50EC2C43456` |
| `docs/demo_samples/test_cases.14c.json` | 5.338 B | `080766BB678484E43C956C50FB1524F3169C45CB232EF2F1A2309D06278C37E2` |
| `docs/demo_samples/evidence_index.14c.json` | 3.367 B | `3CA9621D2961818B7285678949FC7B140988CEE9CD3EE40D79F7CD052C11F90A` |

Catatan: hash dokumen dihitung setelah penulisan terakhir. Bila dokumen diedit lagi,
hash harus dihitung ulang.

---

## 7. Status Readiness Checklist

Checklist memakai tiga status agar tidak mencampur bukti:

| Kelompok | Ringkasan |
|---|---|
| VERIFIED-15 | Git baseline, Python, Playground HTTP 200, source/backlog, BL-17 image step, dokumen dan sample |
| VERIFIED-14C | Alur UI lengkap, scanner 11/11 + 12/12, 4 skenario, evidence, DOCX (tidak dijalankan ulang pada 15) |
| TO-VERIFY | DataRoot baru, otorisasi aktif, approval gate, run aktual, verifikasi evidence, export DOCX saat demo |

Tidak ada item "TO-VERIFY" yang ditandai lulus tanpa eksekusi. Go/No-Go dan sign-off
disiapkan untuk diisi operator.

---

## 8. Sinkronisasi Backlog

| Item | Status 15 | Bukti |
|---|---|---|
| BL-01 Playground backlog | VERIFIED (tetap) | 14B |
| BL-15 Demo E2E | VERIFIED (tetap) | 14C |
| BL-16 Fixture server | OPEN (tetap) | — |
| **BL-17 `<img>` tanpa `src`** | **VERIFIED (15)** | §3 laporan ini; 35 test; probe Playground |
| BL-02/03/04/06/07/08/10/11/12 | OPEN (tetap) | — |
| BL-05 | DEFERRED (tetap) | — |
| BL-09/13/14 | BLOCKED (tetap) | — |

BL-08 mendapat bukti drift tambahan (belum diperbaiki):

1. `PORTABLE_SETUP_GUIDE.md` menyebut fallback legacy, sedangkan kode berhenti
   dengan `RuntimeError` bila `AI_QA_DATA_DIR` tidak diset.
2. Roadmap tidak memiliki penomoran "Checkpoint 10–15", tetapi laporan 14C merujuk
   "Roadmap Checkpoint 15".
3. 36 file `docs/opencode/*` dipindahkan ke `docs/` pada working tree.

Laporan historis 14A/14B/14C tidak diubah. Angka `images=12 ... unverified=1` di 14C
tetap benar sebagai catatan historis; perilaku baru dicatat di laporan ini dan di
backlog.

---

## 9. Sinkronisasi Roadmap

`docs/MASTER_PROJECT_ROADMAP_ACCEPTANCE_CRITERIA.md` **tidak diubah** pada
Checkpoint 15. Alasannya:

- Roadmap tidak memuat penomoran Checkpoint 10–15; menambahkannya adalah keputusan
  pemilik dokumen.
- Roadmap §12 (Security Assessment) dan §13 (n8n) tetap **Not Implemented /
  Optional** dan tidak boleh ditandai selesai karena demo 14C/15.
- Demo 14C/15 hanya membuktikan alur Website lokal, bukan CMS, bukan Security
  Assessment, dan bukan n8n.

Status yang dilaporkan: alur Website lokal **VERIFIED** untuk demo; CMS, AI,
Security Assessment, dan n8n tetap di luar cakupan.

---

## 10. Keamanan dan Regresi

| Kontrol | Status |
|---|---|
| Target hanya loopback | VERIFIED (probe dan 14C) |
| Otorisasi tidak diubah | VERIFIED (source guard tidak disentuh) |
| Request guard/rate limit/403 stop | VERIFIED (0 perubahan source guard; 16 E2E OK) |
| Kredensial/cookie | tidak digunakan |
| DataRoot asli | tidak dibaca/ditulis |
| CAPTCHA/WAF bypass | tidak dilakukan |
| Commit/push/fetch/pull/merge/checkout/reset/stash/clean | tidak dilakukan |
| Dependency baru | tidak ada |
| File historis | tidak diubah |

Risiko perbaikan BL-17: placeholder yang justru seharusnya dilaporkan (misalnya
`<img>` yang gagal karena `src` dihapus oleh JavaScript) kini tidak dihitung. Dampak
rendah; gambar dengan `src`/`currentSrc`/`srcset` tetap diklasifikasi, dan halaman
tanpa gambar bersumber tetap `needs_review`.

---

## 11. Keterbatasan

1. Demo E2E penuh tidak dijalankan ulang pada Checkpoint 15; bukti alur berasal dari
   14C. Perbaikan BL-17 diverifikasi pada tingkat langkah dan test.
2. DOCX tidak dirender ulang setelah BL-17; contoh report tetap memuat status
   historis `Needs Review` untuk gambar.
3. Roadmap tidak diedit; penomoran checkpoint belum diselaraskan.
4. 36 file `docs/opencode/*` yang dipindahkan masih menjadi keadaan working tree yang
   belum diselesaikan.
5. Fresh-clone/perangkat kedua, CMS, AI/Ollama, Security Assessment, dan n8n tidak
   diuji.
6. Demo hanya membuktikan Playground lokal, bukan situs klien.

---

## 12. Pekerjaan yang Tidak Dilakukan

- Tidak menjalankan demo baru atau membuat proyek demo baru selain probe read-only.
- Tidak menghentikan/mengubah Playground PID 2984.
- Tidak mengubah laporan 14A/14B/14C, roadmap, setup guide, atau release checklist.
- Tidak memperbaiki drift dokumentasi BL-08.
- Tidak menyentuh DataRoot asli, ASUS, atau archive.
- Tidak commit, push, atau operasi Git destruktif.
- Tidak menambah dependency.

---

## 13. Keputusan dan Pekerjaan Berikutnya

| ID | Status | Isi |
|---|---|---|
| D-15-01 | CONFIRMED | BL-17 memakai Opsi A (perbaikan minimal) |
| D-15-02 | CONFIRMED | Tiga dokumen demo dibuat tanpa menduplikasi dokumen lain |
| D-15-03 | CONFIRMED | Roadmap tidak diubah; drift dicatat |
| D-15-04 | PENDING | Apakah hasil 15 akan di-commit dan dengan pesan apa |
| D-15-05 | PENDING | Apakah demo E2E penuh dijalankan ulang setelah BL-17 |
| D-15-06 | PENDING | Keputusan pemilik untuk 36 file `docs/opencode/*` dan drift BL-08 |

Langkah berikutnya, setelah persetujuan:

1. Jalankan demo baru memakai `docs/DEMO_GUIDE.md` dan isi checklist.
2. Bandingkan hasil dengan 14C; catat perbedaan (gambar sekarang `passed`).
3. Tinjau diff 15, lalu putuskan commit.
4. Jadwalkan BL-08 untuk menyelaraskan roadmap/setup guide.

---

## 14. Status Akhir

**VERIFIED untuk ruang lingkup Checkpoint 15**, dengan keterbatasan di §11.

| # | Kriteria penerimaan (Tahap A–H) | Status |
|---:|---|---|
| 1 | Baseline dan artefak 14C diaudit | VERIFIED |
| 2 | BL-17 diputuskan eksplisit (A/B) | VERIFIED — Opsi A |
| 3 | Perbaikan BL-17 + regression test | VERIFIED — 35 test OK, probe passed |
| 4 | Panduan demo pemula | VERIFIED — `docs/DEMO_GUIDE.md` |
| 5 | Data/evidence contoh dengan sumber + hash | VERIFIED — `docs/demo_samples/` |
| 6 | Contoh QA report | VERIFIED — ringkasan DOCX 14C |
| 7 | Troubleshooting | VERIFIED — `docs/DEMO_TROUBLESHOOTING.md` |
| 8 | Readiness checklist | VERIFIED — `docs/DEMO_READINESS_CHECKLIST.md` |
| 9 | Backlog dan roadmap disinkronkan | VERIFIED — backlog diperbarui; roadmap tidak diubah dan drift dicatat |
| 10 | Tidak ada klaim tanpa bukti | VERIFIED — status VERIFIED/REPORTED/TO-VERIFY dipisahkan |

**Lokasi laporan:**
`C:\Users\rbz-01-pc\Projects\AI-QA-Assistant\docs\opencode\CHECKPOINT_15_DEMO_READINESS_20261207.md`

**Playground:** PID 2984, `127.0.0.1:8000`, HTTP 200, masih berjalan.

Pekerjaan dihentikan di sini. Tidak ada demo baru yang dimulai dan tidak ada
commit/push. Menunggu persetujuan pengguna untuk langkah berikutnya.
