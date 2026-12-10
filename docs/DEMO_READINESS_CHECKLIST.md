# DEMO READINESS CHECKLIST — AI QA Assistant

| Field | Nilai |
|---|---|
| Dokumen | `docs/DEMO_READINESS_CHECKLIST.md` |
| Versi | 2.0 — 7 Desember 2026 (diperbarui setelah rehearsal 15A) |
| Demo | Local end-to-end Playground |
| Target | `http://127.0.0.1:8000/` |
| Baseline | `master` / `c2f1f6d` + perbaikan 14A/14B/BL-17 |
| Pendamping | `docs/DEMO_GUIDE.md`, `docs/DEMO_TROUBLESHOOTING.md` |
| Laporan rehearsal | `docs/opencode/CHECKPOINT_15A_FINAL_DEMO_REHEARSAL_20261207.md` |

Legenda status (sesuai `docs/PROJECT_WORKING_RULES.md` §3):

- **VERIFIED** — diperiksa atau dijalankan pada rehearsal 15A dan hasilnya tercatat.
- **NOT VERIFIED** — belum dijalankan; tidak ada bukti pada rehearsal ini.
- **NOT PASSED** — dijalankan tetapi tidak memenuhi kriteria.
- **BLOCKED** — tidak dapat dijalankan karena prasyarat/kendala.
- **ACCEPTED WITH LIMITATIONS** — memenuhi kriteria dengan batasan yang dinyatakan.

Status historis Checkpoint 14C dipisahkan pada §J dan **tidak** dipakai sebagai bukti
rehearsal 15A. Semua angka di §A–§E berasal dari eksekusi rehearsal 15A
(2026-12-07, 11:46–11:52 WIB).

---

## A. Environment dan baseline

| # | Item | Kriteria lulus | Status 15A | Bukti rehearsal |
|---:|---|---|---|---|
| A1 | Repository | folder repo benar, branch `master` | VERIFIED | `git rev-parse --abbrev-ref HEAD` = `master` |
| A2 | HEAD | `c2f1f6dda83cd6961f3faff557455ce89b5c7e42` | VERIFIED | `git rev-parse HEAD` sama persis |
| A3 | Python | `3.14.10` dari `.venv-scanner` | VERIFIED | `python --version` = `Python 3.14.10` |
| A4 | Playwright | `1.65.1` | VERIFIED | `python -m playwright --version` = `1.65.1` |
| A5 | Chromium | dapat diluncurkan | VERIFIED | browser headless dipakai pada workflow dan test |
| A6 | python-docx | `1.2.0` | VERIFIED | `pip show python-docx` = `1.2.0`; DOCX berhasil diekspor |
| A7 | DataRoot | folder baru absolut di `%TEMP%`, di luar repo | VERIFIED | `…\Temp\cp15a_run_20261207_114624\data_root` |
| A8 | DataRoot bersih | `projects/` belum ada sebelum demo | VERIFIED | `Test-Path` = `False` sebelum driver dijalankan |
| A9 | Playground | HTTP 200 di `127.0.0.1:8000`, ±22.971 B | VERIFIED | HTTP 200, 22.971 B, judul `MyDreamZone …` |
| A10 | Playground source | hash sesuai source; `request_queue_size = 64` | VERIFIED | `B40ADC40…29B8EE`; L21 `request_queue_size = 64` |
| A11 | Port owner | listener adalah Playground repo ini | VERIFIED | PID 2984, command line `…\local_test_site\playground_server.py` |
| A12 | Console | teks dapat dibaca | ACCEPTED WITH LIMITATIONS | menu dan hasil terbaca; karakter `—` tampil sebagai `�` (cp1252), kosmetik |

Catatan A10/A11: proses PID 2984 berjalan sejak 2026-12-07 10:53:57 dan **tidak**
dihentikan, diubah, atau di-restart selama rehearsal.

---

## B. Keamanan dan otorisasi

| # | Item | Kriteria lulus | Status 15A | Bukti rehearsal |
|---:|---|---|---|---|
| B1 | Target | hanya `127.0.0.1:8000` | VERIFIED | `Base_URL` proyek dan otorisasi = `http://127.0.0.1:8000/` |
| B2 | Otorisasi | status `active`, scope `frontend` + `read_only` | VERIFIED | record: `status=active`, `scope=["frontend","read_only"]` |
| B3 | Target otorisasi | sama persis dengan `base_url` proyek | VERIFIED | target benar `authorized`; `127.0.0.1:8001` ditolak `target_not_authorized` |
| B4 | Masa berlaku | kedaluwarsa di masa depan | VERIFIED | `expires_at` = 2026-12-09 (UTC) |
| B5 | Data | tidak ada kredensial/cookie/data klien | VERIFIED | hanya screenshot Playground loopback; tanpa input login |
| B6 | DataRoot asli | tidak disentuh | VERIFIED | `AI_QA_DATA_DIR` hanya menunjuk folder `%TEMP%` baru |
| B7 | Approval gate | hanya case approved yang dieksekusi | VERIFIED | negative control: case belum approved → `skipped`, 0 dieksekusi |
| B8 | Read-only | tidak ada aksi mengubah data | VERIFIED | semua langkah `navigate`/`inspect`/`screenshot`; tidak ada form submit |
| B9 | 403 / CAPTCHA / WAF | berhenti, tidak bypass | VERIFIED | 0 respons 403; `stop_after_consecutive_403=3` tidak tersentuh |
| B10 | Git | tidak ada commit/push/reset/clean | VERIFIED | status sebelum = sesudah; 0 staged; HEAD tidak berubah |

Catatan B2: `admin_access_confirmed=False` karena administrator Playground tidak
benar-benar mengonfirmasi. Otorisasi tetap `authorized` untuk scope `frontend` +
`read_only`; scope `write` ditolak (`scope_not_authorized`).

---

## C. Alur fungsional

| # | Tahap | Kriteria lulus | Status 15A | Bukti rehearsal |
|---:|---|---|---|---|
| C1 | Buat proyek | proyek `DEMO-...` dibuat, base URL loopback | VERIFIED | `DEMO-15A-1207`, `project_config.json` 433 B |
| C2 | Pilih proyek aktif | nama proyek tampil di menu | VERIFIED | menu 3 → 3 → `DEMO-15A-1207`; `Proyek aktif: DEMO-15A-1207` |
| C3 | Unified QA | 5 tahap selesai; report tersimpan | VERIFIED | preflight/frontend/discovery/UAT Passed, auth `Needs Review`; report 12.487 B |
| C4 | Frontend scanner | 11/11 gambar dan 12/12 tautan selesai | VERIFIED | `images=11 ok=11`; `anchors=12 ok=12` |
| C5 | Discovery | minimal 1 halaman ditemukan | VERIFIED | `pages=1` (`http://127.0.0.1:8000/`) |
| C6 | Generic UAT | selesai tanpa indikasi masalah | VERIFIED | status `Passed`, pesan tanpa indikasi masalah |
| C7 | Authentication discovery | `Needs Review`, dijelaskan sebagai keterbatasan | VERIFIED | `Needs Review` + pesan eksplisit "bukan bukti tidak ada autentikasi" |
| C8 | Scenario generation | 4 test case rule-based, 0 error | VERIFIED | `created=4`, `errors=0` |
| C9 | Review | 3 disetujui, 1 ditahan | VERIFIED | 3 `approved`, 1 `needs_review` |
| C10 | Run pertama | hanya case approved; 3 passed, 0 failed | VERIFIED | `total=3 passed=3 failed=0`, status `passed` |
| C11 | Approval case ke-4 | disetujui dengan reviewer non-sensitif | VERIFIED | `review_status=approved` (reviewer `Demo Operator 15A`) |
| C12 | Run kedua | 4 passed, 0 failed | VERIFIED | `total=4 passed=4 failed=0`, status `passed` |
| C13 | Image step | `images=11 … without_src=1`, status `passed` | VERIFIED | `images=11 ok=11 broken=0 unverified=0 pending=0 without_src=1` |
| C14 | Link step | 12 tautan, 0 failed | VERIFIED | scanner: 12 anchor internal `#…`, 0 failed; engine: `anchors=45 ok=45 missing=0` |
| C15 | Evidence Viewer | minimal 2 evidence `VALID (SHA-256 cocok)` | VERIFIED | UI menu 8: daftar 5 evidence; 2 ID diverifikasi = `VALID (SHA-256 cocok)` |
| C16 | UAT draft | `NEEDS_REVIEW`, 3 bagian unverified | VERIFIED | 3 `unverified_sections` |
| C17 | Acknowledge + approve | unverified 0, status `APPROVED` | VERIFIED | `unverified_after_ack=[]`, status `APPROVED` |
| C18 | Export DOCX | file sekitar 1 MB, dapat dibuka | VERIFIED | 1.047.863 B, 40 paragraf, 6 tabel |
| C19 | Traceability | halaman → skenario → eksekusi → evidence → dokumen | VERIFIED | DOCX tabel 2 memuat TC ID, actual result, status, evidence |

Catatan C10/B7: enforcement diuji dengan negative control sebelum approval ke-4:
run berisi case `…-0004` menghasilkan `skipped` dengan alasan
`belum disetujui reviewer`, 0 dieksekusi. Run tersebut tercatat sebagai
`completed_with_warnings` dan **tidak** dihitung sebagai run demo.

Catatan C14: 12 "tautan" pada scanner adalah anchor dalam halaman (`#home` …
`#footer`) tanpa request HTTP; tidak ada tautan eksternal pada Playground. Angka ini
tidak boleh disebut sebagai "12 tautan HTTP 200".

---

## D. Bukti, laporan, dan dokumentasi

| # | Item | Kriteria lulus | Status 15A | Bukti rehearsal |
|---:|---|---|---|---|
| D1 | Report inspeksi | file ada, ukuran wajar, JSON valid | VERIFIED | `unified_qa_…json` 12.487 B, status `Needs Review` |
| D2 | Evidence index | jumlah record sesuai evidence | VERIFIED | 5 record di `evidence_index.json` (3.407 B) |
| D3 | Hash evidence | cocok dengan file | VERIFIED | 5/5 hash rekalkulasi = hash indeks, ukuran sama |
| D4 | Screenshot | dapat dibuka dan sesuai halaman | VERIFIED | 5 PNG valid (signature + 1365×1040), 1.010.419 B |
| D5 | DOCX | dapat dibuka, memuat hasil aktual + evidence | VERIFIED | `python-docx`: 40 paragraf, 6 tabel; 4 skenario `Sesuai`, evidence ID tercantum |
| D6 | Demo guide | `docs/DEMO_GUIDE.md` tersedia | VERIFIED | file ada, dipakai sebagai acuan |
| D7 | Troubleshooting | `docs/DEMO_TROUBLESHOOTING.md` tersedia | VERIFIED | file ada; tidak ada stop condition yang terpicu |
| D8 | Checklist | dokumen ini tersedia dan diperbarui | VERIFIED | versi 2.0 ini |
| D9 | Sample data | `docs/demo_samples/` tersedia dengan hash | VERIFIED | 4 JSON + README + ringkasan QA report |
| D10 | Checkpoint | laporan Checkpoint 15A tersedia | VERIFIED | `docs/opencode/CHECKPOINT_15A_FINAL_DEMO_REHEARSAL_20261207.md` |

Catatan D5: bagian `4. Catatan Pengujian` pada DOCX masih berupa placeholder
("Belum ada catatan / Belum diuji"). Perilaku ini identik dengan DOCX 14C dan
merupakan keterbatasan generator, bukan kegagalan rehearsal. Dicatat sebagai temuan
di luar lingkup.

---

## E. Regression pra-demo

Satu modul per proses, dijalankan pada 2026-12-07 sebelum/sesudah rehearsal:

| Modul | Test | Hasil aktual |
|---|---:|---|
| `tests.test_test_execution_engine` | 35 | OK (28,283 s) |
| `tests.test_playground_server_backlog` | 8 | OK (6,896 s) |
| `tests.test_image_inspection` | 3 | OK (2,675 s) |
| `tests.test_qa_playground_browser_e2e` | 16 | OK (15,872 s) |
| **Total** | **62** | **OK** |

Perintah:

```powershell
& .\.venv-scanner\Scripts\python.exe tools\run_tests_isolated.py tests\test_test_execution_engine.py
& .\.venv-scanner\Scripts\python.exe tools\run_tests_isolated.py tests\test_playground_server_backlog.py
& .\.venv-scanner\Scripts\python.exe tools\run_tests_isolated.py tests\test_image_inspection.py
& .\.venv-scanner\Scripts\python.exe tools\run_tests_isolated.py tests\test_qa_playground_browser_e2e.py
```

---

## F. Go / No-Go

Demo dinyatakan **GO** hanya bila:

- [x] A1–A12 lulus (A12 accepted with limitations, kosmetik).
- [x] B1–B10 lulus.
- [x] C1–C19 lulus pada rehearsal 15A.
- [x] D1–D5 diisi dari artefak rehearsal, bukan diasumsikan.
- [x] Tidak ada stop condition dari `docs/DEMO_TROUBLESHOOTING.md` §3.

Demo dinyatakan **NO-GO** bila:

- target bukan loopback;
- otorisasi tidak aktif atau target berbeda;
- Playground tidak sehat dan tidak dapat dipulihkan secara aman;
- ada permintaan bypass keamanan;
- evidence tidak dapat diverifikasi dan tidak ada waktu mengulang.

---

## G. Catatan keterbatasan yang harus disampaikan

1. Demo hanya menguji Playground lokal; tidak membuktikan perilaku pada situs nyata.
2. Authentication discovery `Needs Review` bukan bukti tidak ada autentikasi.
3. Seluruh 12 tautan Playground adalah anchor dalam halaman; tidak ada tautan
   eksternal atau tautan HTTP antar-halaman yang diuji.
4. CMS, AI/Ollama, Security Assessment, dan n8n tidak termasuk.
5. DOCX divalidasi dengan OOXML/`python-docx`, bukan plugin Word; bagian
   `Catatan Pengujian` masih placeholder.
6. Kelima screenshot identik byte karena menangkap halaman statis yang sama.
7. Rehearsal 15A digerakkan melalui modul aplikasi dari driver di luar repository
   untuk tahap workflow; jalur menu interaktif hanya diuji pada pemilihan proyek
   dan Evidence Viewer.
8. Fresh-clone/perangkat kedua belum diverifikasi (BL-09).

---

## H. Sign-off

| Peran | Nama | Tanggal | Keputusan | Catatan |
|---|---|---|---|---|
| Operator demo |  |  | GO / NO-GO |  |
| Reviewer |  |  |  |  |
| Pemilik repository |  |  |  |  |

---

## I. Artefak rehearsal 15A

| Artefak | Ukuran | SHA-256 (awal) |
|---|---:|---|
| `work/results.json` | 33.668 B | `9DAD7A93C060363542DDB5A18F4682EF348FE0297B332E53717D79BB6D64F51C` |
| `work/bl17_contract.json` | 3.463 B | `1E169B10F611928E4E3E28F296C25FB2ACD8B181AF58395751D5707D582BF6A4` |
| `reports/unified_qa_…9b02e94b.json` | 12.487 B | `DCEA4CC3C4B2821298FE2FB0B602AD57285DBED0D550752B1C852A5810F0D9E9` |
| `reports/test_run_…bc163f7b.json` (enforcement) | 1.286 B | `8B9D9E818B9B8A1339A009F7E68535F0B80E3F41A6051CCD58079EB0E532F6D5` |
| `reports/test_run_…289132f5.json` (run 1) | 4.082 B | `A3B0358919C96ADBF76283785364AB4C2BDEB5285CB83D1E3D6A729F2DF6E667` |
| `reports/test_run_…872a1cb3.json` (run 2) | 5.102 B | `0A8D47BC2C3AC706226B720B352C6BF18B808925ED1A846D33AE7FE8C704AF42` |
| `evidence/evidence_index.json` | 3.407 B | `717111DACA944E2FA368CAC64D811708212D89C53F15399A5088F1657FC680B1` |
| `documentation/…_v0002.docx` | 1.047.863 B | `C863E2C88BC527431D80B316201AE8C73DB1DF815F6A53EB58D192444122AF28` |

Lokasi DataRoot: `C:\Users\rbz-01-pc\AppData\Local\Temp\cp15a_run_20261207_114624\`
(29 file, 6.238.260 B). Jangan dihapus.

---

## J. Referensi historis Checkpoint 14C (bukan bukti 15A)

Angka berikut berasal dari laporan 14C dan tidak dijalankan ulang pada 15A:

| Item | 14C |
|---|---|
| Gambar scanner | 11/11 Passed |
| Tautan scanner | 12/12 Passed |
| Test case | 4 |
| Run pertama (driver) | 4 kasus: 2 passed, 1 skipped, 1 needs_review |
| Run kedua | 3 passed, 1 needs_review |
| Langkah gambar | `needs_review` (`images=12 … unverified=1`) sebelum BL-17 |
| Evidence | 5 |
| DOCX | 1.047.858 B, 40 paragraf, 6 tabel |

Perbedaan 14C → 15A pada langkah gambar (`needs_review` → `passed`,
`unverified=1` → `without_src=1`) adalah hasil perbaikan BL-17, bukan perubahan
kriteria.
