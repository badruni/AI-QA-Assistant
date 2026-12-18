# CHECKPOINT 15A — FINAL MVP DEMO REHEARSAL — 7 December 2026

| Field | Value |
|---|---|
| Date and time | 2026-12-07, 11:46–11:55 WIB (Asia/Jakarta, +07:00) |
| Phase and active task | Checkpoint 15A — final rehearsal demo MVP (Tahap 1–10 instruksi) |
| Repository | `C:\Users\rbz-01-pc\Projects\AI-QA-Assistant` |
| Branch / HEAD | `master` / `c2f1f6dda83cd6961f3faff557455ce89b5c7e42` |
| Machine | `RBZ-PC-0001`, Windows 10.0.19045, PowerShell 7.6.10 |
| Python | 3.14.10 (`.venv-scanner`) |
| Protocol | `docs/OPENCODE_WORKING_PROTOCOL.md` v1.1, `docs/PROJECT_WORKING_RULES.md` v1.1 |
| Related checkpoint | `docs/opencode/CHECKPOINT_15_DEMO_READINESS_20261207.md` |
| Target | `http://127.0.0.1:8000/` (loopback) |
| Overall status | **VERIFIED — REHEARSAL PASSED WITH STATED LIMITATIONS** |

---

## 1. Ringkasan Eksekutif

Satu final rehearsal end-to-end dijalankan terhadap Playground lokal memakai
DataRoot sementara baru dan proyek baru `DEMO-15A-1207`. Seluruh pencatatan tahap
driver (18 entri: 17 tahap + penyimpanan laporan inspeksi) berstatus PASS: proyek,
otorisasi, unified QA, inspeksi halaman/gambar/tautan, klasifikasi temuan, review
manusia, penegakan approval, dua eksekusi, pengumpulan dan verifikasi evidence,
pembuatan QA report, serta validasi DOCX.

BL-17 terbukti bekerja pada rehearsal ini: langkah gambar melaporkan
`images=11 ok=11 broken=0 unverified=0 pending=0 without_src=1` dengan status
`passed`. Kontrak klasifikasi juga diuji langsung pada fixture loopback terpisah:
5/5 cabang sesuai (valid, HTTP 200 invalid, HTTP 404, request tanpa respons,
placeholder).

Tidak ada perubahan source, tidak ada Git mutation, dan Playground PID 2984 tetap
berjalan tanpa restart. Working tree identik sebelum dan sesudah rehearsal; satu-
satunya perubahan adalah dua dokumen laporan (checklist dan checkpoint ini).

---

## 2. Audit Awal

### 2.1 Identitas dan environment

| Pemeriksaan | Hasil | Status |
|---|---|---|
| Host | `RBZ-PC-0001` | VERIFIED |
| User | `rbz-01-pc` | VERIFIED |
| OS | Microsoft Windows NT 10.0.19045.0 | VERIFIED |
| Repository | `C:\Users\rbz-01-pc\Projects\AI-QA-Assistant` | VERIFIED |
| Branch | `master` | VERIFIED |
| HEAD | `c2f1f6dda83cd6961f3faff557455ce89b5c7e42` | VERIFIED |
| Python | `3.14.10`, executable `.venv-scanner\Scripts\python.exe` | VERIFIED |
| Playwright | `1.65.1` | VERIFIED |
| python-docx | `1.2.0` | VERIFIED |

### 2.2 Git sebelum rehearsal

| Item | Nilai | Status |
|---|---|---|
| Tracked modified | 3 — `core/test_execution_engine.py`, `local_test_site/playground_server.py`, `tests/test_test_execution_engine.py` | VERIFIED |
| Staged | 0 | VERIFIED |
| Deleted tracked | 36 (`docs/opencode/*`, salinan byte-identik di `docs/`) | VERIFIED |
| Untracked | 159 | VERIFIED |

Keadaan ini sama dengan baseline Checkpoint 15. Tidak ada pembersihan,
pemulihan, atau perubahan apa pun pada 36 file deleted dan 159 file untracked.

### 2.3 Playground

| Item | Nilai | Status |
|---|---|---|
| Listener | `127.0.0.1:8000`, PID 2984 | VERIFIED |
| Command line | `…\.venv-scanner\Scripts\python.exe .\local_test_site\playground_server.py` | VERIFIED |
| Process start | 2026-12-07 10:53:57 | VERIFIED |
| `GET /` | HTTP 200, 22.971 B, judul `MyDreamZone — Cars · Family · Passion` | VERIFIED |
| Source hash | `B40ADC402EBE96B0C7E8B8923170D77D1E1626381A3E4D14812FC6467529B8EE` | VERIFIED |
| Backlog | `request_queue_size = 64` (L21) | VERIFIED |
| Tindakan rehearsal | tidak dihentikan, tidak di-restart, tidak diubah | VERIFIED |

### 2.4 Source aktif

| Pemeriksaan | Hasil |
|---|---|
| BL-17 pada engine | `has_srcset` (L404), filter `src`/`srcset` (L585–589), `without_src` (L590, L632) |
| Source hash engine | `FD165FEFF0234CAF7C5C0F2F6B16F7D74F5DE852DC489D084253DE786A21F936` |
| Restart dibutuhkan | tidak |

### 2.5 DataRoot

| Item | Nilai |
|---|---|
| Folder | `C:\Users\rbz-01-pc\AppData\Local\Temp\cp15a_run_20261207_114624\data_root` |
| Absolut, di luar repo | ya (`Refusing to run` guard tidak terpicu) |
| `projects/` sebelum demo | tidak ada |
| DataRoot asli | tidak disentuh |
| Artefak | 29 file, 6.238.260 B |

---

## 3. Pelaksanaan Demo

Driver dijalankan dari `…\cp15a_run_20261207_114624\work\run_demo.py` (di luar
repository), memakai modul aplikasi sendiri: `project_manager`,
`authorization_manager`, `run_unified_qa_workflow`, `generate_test_scenarios`,
`TestCaseStore`, `create_test_run`/`execute_test_run`, `evidence_manager`,
`documentation_generator`, `document_manager`, `render_approved_docx`.

| # | Tahap | Hasil aktual | Status |
|---:|---|---|---|
| 1 | Project setup | `DEMO-15A-1207` / `Demo Rehearsal 15A` / `http://127.0.0.1:8000/`; config 433 B | PASS |
| 2 | Authorization | `active`, `frontend+read_only`, berlaku s.d. 2026-12-09; target salah dan scope `write` ditolak | PASS |
| 3 | Frontend scan | homepage HTTP 200, `Passed`; gambar 11/11; anchor 12/12 | PASS |
| 4 | Page inspection | `Passed`, judul halaman terbaca | PASS |
| 5 | Link inspection | 12 anchor internal `#home`…`#footer`, 0 failed, 0 respons HTTP | PASS |
| 6 | Image inspection | 11 gambar, semuanya HTTP 200 dan terdekode | PASS |
| 7 | Request inspection | 0 respons 403; rate limit 10/menit; stop threshold 3 | PASS |
| 8 | Finding classification | 0 finding dibuat (tidak ada temuan yang direkayasa) | PASS |
| 9 | Human review | 3 case `approved`, 1 ditahan `needs_review` | PASS |
| 10 | Approval enforcement | run berisi case belum approved → `skipped`, 0 dieksekusi | PASS |
| 11 | Test execution run 1 | 3 case approved: `passed=3 failed=0`, run `passed` | PASS |
| 12 | Approval case ke-4 + run 2 | 4 case: `passed=4 failed=0`, run `passed` | PASS |
| 13 | Evidence capture | 5 evidence (3 inspeksi + 2 eksekusi) | PASS |
| 14 | SHA-256 verification | 5/5 hash cocok; API `verify_evidence` = true | PASS |
| 15 | QA report generation | draft `NEEDS_REVIEW` (3 unverified) → acknowledge → `APPROVED` | PASS |
| 16 | DOCX validation | 1.047.863 B, 40 paragraf, 6 tabel, `word/document.xml` ada | PASS |
| 17 | Traceability | TC ID → actual result → status → evidence → dokumen | PASS |

### 3.1 Unified QA

| Tahap | Status |
|---|---|
| Authorization preflight | Passed |
| Frontend QA | Passed |
| Website discovery | Passed (1 halaman) |
| Generic UAT | Passed |
| Authentication discovery | Needs Review |
| **Keseluruhan** | **Needs Review** |

`Needs Review` berasal **hanya** dari authentication discovery, dengan pesan
"Tidak ditemukan indikasi login pada halaman yang diperiksa; ini bukan bukti bahwa
website tidak memiliki autentikasi." Status ini tidak disembunyikan dan tidak
diubah manual.

### 3.2 Jumlah objek yang diperiksa

| Kategori | Jumlah |
|---|---:|
| Halaman diperiksa (homepage) | 1 |
| Halaman ditemukan (discovery) | 1 |
| Gambar diperiksa | 11 |
| Anchor diperiksa (scanner) | 12 |
| Anchor diperiksa (engine) | 45 |
| Test case dihasilkan | 4 |
| Test run dibuat | 3 (1 negative control + 2 demo) |
| Eksekusi test case | 3 + 4 = 7 |
| Evidence | 5 |

Workflow tidak mengekspos penghitung request global; angka di atas adalah jumlah
objek per kategori yang benar-benar dilaporkan modul, bukan estimasi request HTTP.
Tautan pada Playground seluruhnya anchor dalam halaman sehingga tidak menghasilkan
request HTTP tambahan.

---

## 4. Hasil BL-17

### 4.1 Playground (rehearsal)

```text
Semua gambar termuat. images=11 ok=11 broken=0 unverified=0 pending=0 without_src=1.
```

- 11 gambar bersumber diperiksa; 11 HTTP 200, 11 terdekode.
- 1 placeholder `<img id="modalImage" alt="Pratinjau gambar">` tanpa `src`
  dilaporkan sebagai `without_src=1`, bukan `unverified`.
- Tidak ada false failure: run 1 dan run 2 `failed=0`, status langkah `passed`.

### 4.2 Kontrak klasifikasi (probe fixture loopback)

Fixture server dijalankan pada port ephemeral loopback, DataRoot terpisah
(`…\cp15a_probe2_20261207_114624\data_root`), 5 skenario, semuanya cocok
(status dan pesan):

| Skenario | Status langkah | Pesan |
|---|---|---|
| Gambar valid | `passed` | `Semua gambar termuat. images=1 ok=1 broken=0 unverified=0 pending=0.` |
| Campuran: valid + 200-invalid + 404 + dropped | `failed` | `Gambar rusak terdeteksi. images=4 ok=1 broken=2 unverified=1 pending=0.` |
| Hanya request tanpa respons | `needs_review` | `Sebagian gambar tidak dapat diverifikasi tanpa respons HTTP. 1 request gambar gagal tanpa respons HTTP. images=1 ok=0 broken=0 unverified=1 pending=0.` |
| Hanya placeholder tanpa sumber | `needs_review` | `Tidak ada elemen <img> dengan sumber (src) pada halaman; 1 elemen tanpa sumber.` |
| Valid + placeholder | `passed` | `Semua gambar termuat. images=1 ok=1 broken=0 unverified=0 pending=0 without_src=1.` |

Kesimpulan: HTTP 200 invalid dan HTTP 404 tetap `failed`; request tanpa respons
tetap `needs_review`; placeholder tidak lagi dihitung `unverified`.

Catatan prosedur: probe pertama memakai ekspektasi pesan tanpa prefix
("Semua gambar termuat." / "Gambar rusak terdeteksi.") sehingga `message_match`
bernilai false meski `status_match` benar untuk 5/5. Ekspektasi probe diperbaiki
(di file sementara di luar repo) dan dijalankan ulang pada DataRoot baru; hasil
kedua `all_match=True`. Tidak ada perubahan pada produk.

---

## 5. Approval dan Eksekusi

| Run | ID | Isi | Hasil |
|---|---|---|---|
| Negative control | `RUN-DEMO-15A-1207-20261207-0001` | 1 case belum approved | `total=1, skipped=1`, status `completed_with_warnings`, 0 dieksekusi |
| Run 1 | `RUN-DEMO-15A-1207-20261207-0002` | 3 case approved | `passed=3, failed=0`, status `passed` |
| Run 2 | `RUN-DEMO-15A-1207-20261207-0003` | 4 case approved | `passed=4, failed=0`, status `passed` |

Alasan skip pada negative control:
`Test case tidak dieksekusi: belum disetujui reviewer (review_status=needs_review).`
Ini membuktikan gate approval bekerja di engine, bukan hanya di menu.

Langkah eksekusi yang teramati:

| Case | Langkah | Hasil |
|---|---|---|
| Page load | navigate / inspect / screenshot | HTTP 200; judul tersedia; screenshot terdaftar |
| Image inspection | navigate / inspect img | `images=11 ok=11 … without_src=1` |
| Link inspection | navigate / inspect a[href] | `anchors=45 ok=45 missing=0 internal=0 external=0 special=0 empty=0` |
| UI structure | navigate / inspect nav, button | `nav=3, button=111` |

---

## 6. Evidence dan Integritas

| Evidence ID | Tipe | Source | Ukuran | SHA-256 (16) | Cocok |
|---|---|---|---:|---|---|
| `EV-20261207T044721654283Z-c0084ff2` | screenshot | frontend_scanner | 1.010.419 | `9ce087d35a9eb3c1` | ya |
| `EV-20261207T044725078117Z-36a3070d` | screenshot | website_discovery | 1.010.419 | `9ce087d35a9eb3c1` | ya |
| `EV-20261207T044726651215Z-d6babb9f` | screenshot | generic_uat_inspection | 1.010.419 | `9ce087d35a9eb3c1` | ya |
| `EV-20261207T044729192456Z-b06124cc` | screenshot | test_execution_engine | 1.010.419 | `9ce087d35a9eb3c1` | ya |
| `EV-20261207T044732651866Z-9018f9a7` | screenshot | test_execution_engine | 1.010.419 | `9ce087d35a9eb3c1` | ya |

- Hash dihitung ulang secara independen dengan PowerShell `Get-FileHash` dan
  dibandingkan dengan `evidence_index.json`: 5/5 cocok, ukuran 5/5 sama.
- API `verify_evidence`: 5/5 true. UI Evidence Viewer: 2 ID diverifikasi,
  keduanya `VALID (SHA-256 cocok)`.
- Kelima file identik byte karena menangkap halaman statis yang sama; ini
  konsisten, bukan duplikasi palsu.
- PNG tervalidasi: signature benar, dimensi 1365×1040.

---

## 7. QA Report dan DOCX

| Item | Nilai |
|---|---|
| Document ID | `DOC-20261207T044739_054639Z-7db4705c` |
| Draft | `NEEDS_REVIEW`, 3 bagian unverified |
| Setelah acknowledge | 0 unverified, `resolved_unverified` terisi |
| Status akhir | `APPROVED` |
| DOCX | `…_v0002.docx`, 1.047.863 B |
| SHA-256 | `C863E2C88BC527431D80B316201AE8C73DB1DF815F6A53EB58D192444122AF28` |
| Struktur | 40 paragraf, 6 tabel, `word/document.xml` ada |

Isi tabel DOCX (dibaca dengan `python-docx`) mencerminkan hasil aktual:

- Informasi dokumen: proyek `Demo Rehearsal 15A`, alamat `http://127.0.0.1:8000/`.
- Halaman terobservasi: HTTP 200, `Needs Review (status inspeksi sumber: Passed)`,
  komponen `button_count=16`.
- Skenario: 4 baris `TC-DEMO-15A-1207-…` dengan status **Sesuai**, actual result
  dari run 2, dan evidence `EV-…-9018f9a7` untuk case page load.
- Rekap: Sesuai 4, Tidak sesuai 0, Needs Review 0.
- Tanda tangan: masih placeholder `Diisi` (UAT formal belum dilakukan).

---

## 8. Git Sesudah Rehearsal

| Item | Sebelum | Sesudah |
|---|---|---|
| Branch / HEAD | `master` / `c2f1f6d` | `master` / `c2f1f6d` |
| Tracked modified | 3 | 3 (file sama) |
| Staged | 0 | 0 |
| Deleted tracked | 36 | 36 |
| Untracked | 159 | 160 (+1: laporan checkpoint 15A ini) |
| Source hash engine | `FD165FEF…` | `FD165FEF…` |
| Playground PID | 2984 | 2984 (start 10:53:57) |

`docs/DEMO_READINESS_CHECKLIST.md` sudah berstatus untracked sejak Checkpoint 15,
sehingga pembaruannya tidak mengubah jumlah untracked. Satu-satunya penambahan file
adalah laporan checkpoint ini.

Tidak ada commit, push, fetch, pull, merge, checkout, reset, stash, clean, atau
perubahan file source.

---

## 9. Error, Temuan, dan Keterbatasan

### 9.1 Error selama rehearsal

Tidak ada tahap yang gagal. Dua kejadian non-produk dicatat:

1. Script digest PowerShell sempat salah membaca struktur `evidence_index.json`
   (objek berisi array `evidence`), sehingga iterasi pertama menghasilkan 1 record
   dan galat path. Diperbaiki di perintah pemeriksaan (bukan di produk).
2. Ekspektasi pesan pada probe kontrak BL-17 awalnya tidak menyertakan prefix
   pesan engine. Status 5/5 sudah benar; setelah ekspektasi diperbaiki, probe
   diulang dan `all_match=True`.

### 9.2 Temuan di luar lingkup (tidak diperbaiki)

| # | Temuan | Bukti | Dampak |
|---:|---|---|---|
| 1 | Tabel `4. Catatan Pengujian` pada DOCX selalu berisi placeholder "Belum ada catatan / Belum diuji / Diisi saat UAT" meskipun rekap menunjukkan 4 Sesuai | DOCX 15A tabel 3; DOCX 14C tabel 3 identik | Rendah — kualitas dokumentasi, tidak menghalangi demo; perilaku lama |
| 2 | Console cp1252 menampilkan `—` sebagai `�` | Output menu dan hasil `MyDreamZone � Cars` | Kosmetik |
| 3 | `docs/PORTABLE_SETUP_GUIDE.md` masih menyebut fallback DataRoot (BL-08) | Tidak diubah pada 15/15A | Dokumentasi |

### 9.3 Keterbatasan

1. Tahap workflow dijalankan melalui modul aplikasi dari driver di luar repo
   (sama seperti 14C), bukan melalui penekanan menu satu per satu. Jalur menu
   interaktif diverifikasi untuk pemilihan proyek aktif dan Evidence Viewer
   (termasuk verifikasi SHA-256).
2. `Needs Review` pada authentication discovery adalah keterbatasan cakupan, bukan
   kegagalan.
3. Seluruh tautan Playground adalah anchor dalam halaman; tidak ada tautan
   eksternal atau antar-halaman yang diuji.
4. DOCX divalidasi dengan OOXML/`python-docx`, bukan Microsoft Word.
5. Kelima screenshot identik byte.
6. CMS, AI/Ollama, Security Assessment, n8n, fresh-clone/perangkat kedua tidak
   diuji.

---

## 10. Checklist Readiness

`docs/DEMO_READINESS_CHECKLIST.md` diperbarui ke versi 2.0:

| Kelompok | Status |
|---|---|
| A1–A11 environment | VERIFIED |
| A12 console | ACCEPTED WITH LIMITATIONS |
| B1–B10 keamanan/otorisasi | VERIFIED |
| C1–C19 alur fungsional | VERIFIED |
| D1–D10 bukti/laporan/dokumen | VERIFIED |
| E regression 62 test | VERIFIED |
| Go/No-Go | GO untuk rehearsal; sign-off operator masih kosong |

Status historis 14C dipindahkan ke §J sebagai referensi terpisah dan tidak dipakai
sebagai bukti rehearsal 15A.

---

## 11. Keamanan dan Regresi

| Kontrol | Status |
|---|---|
| Target hanya loopback | VERIFIED |
| Otorisasi aktif, target tepat, scope read-only | VERIFIED |
| Scope `write` dan target `:8001` ditolak | VERIFIED |
| Approval gate | VERIFIED (negative control) |
| Request guard / rate limit / 403 stop | VERIFIED (0 403; source guard tidak berubah) |
| Kredensial/cookie | tidak digunakan |
| DataRoot asli | tidak dibaca/ditulis |
| CAPTCHA/WAF bypass | tidak dilakukan |
| Dependency baru | tidak ada |
| Git mutation | tidak ada |

Regression dijalankan satu modul per proses: `test_test_execution_engine` 35 OK,
`test_playground_server_backlog` 8 OK, `test_image_inspection` 3 OK,
`test_qa_playground_browser_e2e` 16 OK — total **62 OK**.

---

## 12. File yang Diubah

| File | Perubahan |
|---|---|
| `docs/DEMO_READINESS_CHECKLIST.md` | ditulis ulang ke versi 2.0 dengan status rehearsal 15A dan §J referensi historis 14C |
| `docs/opencode/CHECKPOINT_15A_FINAL_DEMO_REHEARSAL_20261207.md` | dokumen ini (baru) |

Tidak ada file source, test, server, atau dokumen historis yang diubah. Tidak ada
backup baru diperlukan karena tidak ada perubahan source.

Format: kedua file UTF-8 tanpa BOM, LF, final newline, tanpa trailing whitespace.

---

## 13. Keputusan

| ID | Status | Isi |
|---|---|---|
| D-15A-01 | CONFIRMED | Rehearsal 15A dinyatakan lulus untuk alur workflow dengan keterbatasan §9.3 |
| D-15A-02 | CONFIRMED | BL-17 bekerja sesuai kontrak pada Playground dan pada 5 skenario fixture |
| D-15A-03 | CONFIRMED | Temuan DOCX "Catatan Pengujian" dicatat, tidak diperbaiki dalam rehearsal |
| D-15A-04 | PENDING | Apakah demo final dijalankan melalui menu interaktif penuh sebelum presentasi |
| D-15A-05 | PENDING | Apakah hasil 15/15A akan di-commit dan dengan pesan apa |
| D-15A-06 | PENDING | Keputusan pemilik untuk BL-08 dan 36 file `docs/opencode/*` |

---

## 14. Status Akhir MVP

**VERIFIED — REHEARSAL PASSED WITH STATED LIMITATIONS.**

| Kriteria penerimaan | Status |
|---|---|
| Workflow selesai (17 tahap) | VERIFIED |
| Authorization dan security guard tetap aktif | VERIFIED |
| BL-17 bekerja sesuai kontrak | VERIFIED (Playground + 5 fixture) |
| Test execution dan approval benar | VERIFIED (negative control + 3 + 4 case) |
| Evidence dan hash valid | VERIFIED (5/5, independen + API + UI) |
| DOCX valid | VERIFIED (1.047.863 B, 40 paragraf, 6 tabel) |
| Tidak ada perubahan tak terduga pada working tree | VERIFIED (identik sebelum/sesudah) |
| Checklist diperbarui dari bukti aktual | VERIFIED (versi 2.0) |

**Artefak:** `C:\Users\rbz-01-pc\AppData\Local\Temp\cp15a_run_20261207_114624\`
(29 file, 6.238.260 B) — jangan dihapus.
**Probe kontrak:** `C:\Users\rbz-01-pc\AppData\Local\Temp\cp15a_probe_20261207_114624\`
dan `…\cp15a_probe2_20261207_114624\`.
**Playground:** PID 2984, `127.0.0.1:8000`, HTTP 200, masih berjalan.

Pekerjaan dihentikan di sini. Tidak ada commit, push, atau perubahan source.
Menunggu persetujuan pengguna.
