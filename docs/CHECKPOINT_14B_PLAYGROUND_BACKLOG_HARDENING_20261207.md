# CHECKPOINT 14B — PLAYGROUND REQUEST BACKLOG / ECONNREFUSED HARDENING — 7 December 2026

| Field | Value |
|---|---|
| Task | Menyelidiki dan memperbaiki `ECONNREFUSED` pada Playground lokal saat burst request aset |
| Repository | `C:\Users\rbz-01-pc\Projects\AI-QA-Assistant` |
| Branch / HEAD | `master` / `c2f1f6dda83cd6961f3faff557455ce89b5c7e42` |
| Python | 3.14.10 (`.venv-scanner\Scripts\python.exe`) |
| Protocol | `docs/OPENCODE_WORKING_PROTOCOL.md` v1.1, `docs/PROJECT_WORKING_RULES.md` v1.1 |
| Scope | `local_test_site/playground_server.py`, test backlog baru, dokumentasi backlog |
| Overall status | **VERIFIED — demo E2E penuh NOT VERIFIED (tidak dijalankan pada checkpoint ini)** |

---

## 1. Baseline Repository

| Pemeriksaan | Hasil | Status |
|---|---|---|
| Identitas | `COMPUTERNAME=RBZ-PC-0001`, `USERNAME=rbz-01-pc` | VERIFIED |
| Git top-level | `C:/Users/rbz-01-pc/Projects/AI-QA-Assistant` | VERIFIED |
| Branch | `master` | VERIFIED |
| HEAD | `c2f1f6dda83cd6961f3faff557455ce89b5c7e42` | VERIFIED |
| Modified tracked (awal) | 2 — perubahan Checkpoint 14A yang belum di-commit | VERIFIED |
| Staged | 0 | VERIFIED |
| Untracked (awal) | 115 | VERIFIED |
| Python | 3.14.10 | VERIFIED |
| Playground `127.0.0.1:8000` | tidak listening | VERIFIED |

Perubahan Checkpoint 14A (`core/test_execution_engine.py`, `tests/test_test_execution_engine.py`) dipertahankan apa adanya dan tidak diubah pada checkpoint ini.

## 2. Audit Root Cause

### 2.1 Fakta source (diverifikasi saat audit)

| Fakta | Nilai | Cara verifikasi |
|---|---|---|
| `ThreadingHTTPServer.request_queue_size` | **5** (default `socketserver.TCPServer`) | atribut kelas dibaca langsung |
| `ThreadingHTTPServer.daemon_threads` | `True` | atribut kelas |
| `SimpleHTTPRequestHandler.protocol_version` | `"HTTP/1.0"` | atribut kelas |
| `allow_reuse_address` | `True` | atribut kelas |
| Model koneksi | thread per koneksi (`ThreadingMixIn`), tanpa thread pool | source/standard library |
| Handler | menyajikan file statis; tidak ada sleep, lock, atau panggilan jaringan keluar | `local_test_site/playground_server.py` |

`SimpleHTTPRequestHandler` dengan HTTP/1.0 menutup koneksi setelah setiap respons, sehingga browser harus membuka koneksi baru untuk setiap aset. Halaman Playground memuat 13–15 aset (HTML, CSS, JS, 11–13 gambar), sehingga laju pembukaan koneksi tinggi.

### 2.2 Mekanisme kegagalan

1. Browser membuka beberapa koneksi paralel per origin (Chromium: sampai 6).
2. `PlaywrightRequestGuard` mengintersep setiap request dan memanggil `route.fetch()`, yang membuka koneksi tambahan ke origin yang sama.
3. Jika koneksi baru tiba saat antrean `accept()` kernel penuh (backlog 5), Windows mengirim RST.
4. `route.fetch()` melempar `PlaywrightError`, guard meng-`abort` request, dan halaman menerima `requestfailed`.
5. Sebelum Checkpoint 14A, kondisi ini disalahartikan sebagai gambar rusak; sekarang menjadi `needs_review` (perilaku yang benar).

### 2.3 Hipotesis yang diperiksa dan disingkirkan

| Hipotesis | Hasil | Bukti |
|---|---|---|
| Handler memblokir (sleep/lock/IO lambat) | Tidak terbukti | handler hanya menyajikan file; kegagalan terjadi pada koneksi kecil (JPEG 5–25 KB), bukan hanya file 2,4 MB |
| Thread/worker habis | Tidak terbukti | thread per koneksi, tanpa batas pool; server tetap melayani setelah burst |
| Timeout/retry salah | Tidak terbukti | pesan adalah `connect ECONNREFUSED`, bukan timeout; tidak ada retry di guard |
| Koneksi ditutup terlalu cepat | Bukan penyebab langsung | HTTP/1.0 menutup koneksi per respons, tetapi itu memperbesar laju koneksi baru, bukan menolak koneksi |
| **Listen backlog terlalu kecil (5)** | **Terbukti** | eksperimen A/B di Bagian 3: hanya `request_queue_size` yang diubah, kegagalan hilang |

### 2.4 Bukti pendukung dari checkpoint sebelumnya

Laporan 4 Desember 2026 (`docs/opencode/BROWSER_SAFE_SCANNER_LOCAL_DEMO_VALIDATION_20261204.md`, baris 278) mencatat pesan yang sama:

```text
Route.fetch: connect ECONNREFUSED 127.0.0.1:8000
```

Itu berstatus REPORTED. Checkpoint 14B mereproduksi dan membuktikannya secara langsung.

## 3. Bukti yang Mendukung Root Cause

Seluruh eksperimen dijalankan di loopback, pada port dinamis, dengan direktori kerja sementara di luar repository. Port 8000 tidak pernah dipakai.

### 3.1 Batas antrean kernel (raw socket)

32 koneksi simultan ke socket `listen(N)` yang tidak melakukan `accept()`:

| Backlog | Berhasil | Ditolak (`ECONNREFUSED`) | Timeout |
|---:|---:|---:|---:|
| 5 | 11 | **21** | 0 |
| 64 | 32 | 0 | 0 |

Membuktikan bahwa backlog 5 adalah batas keras pada host ini dan penolakan benar-benar terjadi pada level koneksi.

### 3.2 A/B dengan Playground asli + Chromium + pola `route.fetch()`

Berkas Playground asli, Chromium yang sama, dan handler route yang meniru `PlaywrightRequestGuard` (`route.fetch(max_redirects=0)` → `route.fulfill`). Satu-satunya variabel: `request_queue_size`.

| Backlog | Load | Request gagal | Rincian |
|---:|---:|---:|---|
| 5 (default) | 4 | **24** | 4 dari 4 load mengalami kegagalan |
| 64 | 4 | **0** | tidak ada kegagalan |

Pesan aktual yang tertangkap pada backlog 5:

```text
Route.fetch: connect ECONNREFUSED 127.0.0.1:55245
Call log:
  - GET http://127.0.0.1:55245/assets/images/highlight-garage.jpg
```

Gambar yang gagal adalah `highlight-garage.jpg`, `gallery-car.jpg`, `gallery-wheel.jpg`, `gallery-meet.jpg` — persis pola "sebagian gambar tidak dapat diverifikasi" yang dilaporkan pada 4 Desember 2026.

### 3.3 Verifikasi setelah perbaikan

`PlaygroundServer` hasil perbaikan (`request_queue_size = 64`), pola burst yang sama, 4 load:

```text
request_queue_size: 64
loads=4 request_failures=0
```

### 3.4 Keterbatasan bukti

- Waktu terjadinya overflow bergantung pada penjadwalan OS; angka 24 kegagalan adalah hasil pada mesin ini, bukan konstanta.
- Eksperimen A/B mengisolasi backlog sebagai satu-satunya variabel yang berubah, sehingga hubungan sebab-akibatnya kuat.
- Skrip audit disimpan di luar repository: `C:\Users\rbz-01-pc\AppData\Local\Temp\opencode\cp14b_audit\` (diagnostik, bukan bagian test suite).

## 4. File yang Diubah

| File | Perubahan | Status |
|---|---|---|
| `local_test_site/playground_server.py` | subclass `PlaygroundServer` dengan `request_queue_size = 64`, `daemon_threads = True`; `__main__` memakai kelas tersebut | diubah |
| `tests/test_playground_server_backlog.py` | modul test baru (8 test) | baru |
| `docs/DEVELOPMENT_BACKLOG.md` | BL-01 → VERIFIED, BL-15 diperjelas, BL-16 ditambahkan | diubah |

Tidak ada perubahan pada `core/`, `modules/`, `agent.py`, `requirements.txt`, atau `local_test_site/playground/`.

## 5. Backup dan SHA-256

Lokasi:

```text
C:\Users\rbz-01-pc\Projects\AI-QA-Assistant\backups\before_playground_backlog_fix_20261207_104002\
```

| File | Ukuran | SHA-256 sumber | SHA-256 backup | Cocok |
|---|---:|---|---|---|
| `local_test_site/playground_server.py` | 1.354 B | `F34CE20A24A7E16F12B2303EEDE2CD64AA65BEE8CD6907F9EC769AEEFEED7B16` | sama | VERIFIED |

Backup berisi `SHA256SUMS.txt` dan `manifest.json`. Backup lama tidak ditimpa.

## 6. Implementasi

```python
class PlaygroundServer(ThreadingHTTPServer):
    """Threaded loopback server sized for a browser's asset burst. ..."""

    request_queue_size = 64
    daemon_threads = True
```

dan di `__main__`:

```python
PlaygroundServer((HOST, PORT), PlaygroundHandler).serve_forever()
```

Yang **tidak** berubah:

- `PlaygroundHandler`, `translate_path` (containment), dan `log_message`;
- binding loopback-only (`HOST = "127.0.0.1"`) dan `PORT = 8000`;
- `protocol_version` (tetap HTTP/1.0), model thread-per-connection;
- mekanisme berhenti (Ctrl+C → `serve_forever` berhenti; `server_close()` melepas port);
- tidak ada dependency baru, tidak ada retry, tidak ada penanganan error yang disembunyikan.

Nilai 64 dipilih karena jauh di atas 6 koneksi per origin dan di atas burst 32 koneksi yang diuji, tetap kecil untuk server lokal, dan tidak memerlukan perubahan arsitektur.

## 7. Test Aktual dan Exit Code

Runner: `.venv-scanner\Scripts\python.exe tools/run_tests_isolated.py <module>` (satu modul per proses, DataRoot sementara `%TEMP%`).

### 7.1 Modul test baru

| Modul | Jumlah test | Hasil | Exit code |
|---|---:|---|---:|
| `tests.test_playground_server_backlog` | 8 | OK | 0 |

Test yang tercakup:

1. `test_uses_dynamic_loopback_port_not_8000` — server test tidak memakai port 8000 dan hanya loopback.
2. `test_backlog_covers_browser_connection_burst` — `request_queue_size = 64` > default 5 dan > 6.
3. `test_normal_request_is_served` — request normal 200 dan ukuran body sama dengan berkas.
4. `test_concurrent_asset_burst_is_served_without_refusal` — 32 request paralel ke 15 aset, tanpa error, semua 200.
5. `test_shutdown_is_clean_and_releases_port` — shutdown normal, thread berhenti, port tertutup.
6. `test_request_guard_still_blocks_disallowed_requests` — beda port, beda host, dan query sensitif diblokir.
7. `test_authorization_enforcement_still_denies_unknown_project` — proyek tanpa otorisasi ditolak (`authorization_missing`).
8. `test_403_threshold_still_stops_the_scanner` — 3× 403 berturut-turut menghentikan controller; respons 200 mereset hitungan.

### 7.2 Regresi terkait

| Modul | Jumlah test | Hasil | Exit code |
|---|---:|---|---:|
| `tests.test_playwright_request_guard` | 19 | OK | 0 |
| `tests.test_frontend_qa_workflow` | 7 | OK | 0 |
| `tests.test_qa_workflow` | 9 | OK | 0 |
| `tests.test_security` | 18 | OK | 0 |
| `tests.test_request_safety` | 9 | OK | 0 |
| `tests.test_image_inspection` | 3 | OK | 0 |
| `tests.test_homepage_inspection` | 7 | OK | 0 |
| `tests.test_link_inspection` | 9 | OK | 0 |
| `tests.test_qa_playground_browser_e2e` | 16 | OK | 0 |
| `tests.test_frontend_scanner_evidence_integration` | 3 | OK | 0 |
| `tests.test_authorization_manager` | 15 | OK | 0 |
| `tests.test_test_execution_engine` (14A) | 33 | OK | 0 |
| `tests.test_test_run_manager` | 12 | OK | 0 |
| **Total** | **168** | **OK** | **0** |

Catatan:

- Modul `tests.test_frontend_scanner` tidak ada di repository. Penggantinya adalah modul scanner yang benar-benar ada: `test_homepage_inspection`, `test_image_inspection`, `test_link_inspection`, `test_frontend_qa_workflow`, `test_frontend_scanner_evidence_integration`.
- Tidak ada test yang diubah atau dilemahkan.
- Seluruh suite tidak dijalankan sekaligus (sesuai aturan).

## 8. Regression / Security Assessment

| Kontrol | Bukti | Status |
|---|---|---|
| `PlaywrightRequestGuard` tidak berubah | file tidak ada di `git diff`; 19 test OK | VERIFIED |
| `RequestSafetyController` tidak berubah | file tidak berubah; 9 test OK | VERIFIED |
| Rate limit dan threshold 403 tidak berubah | nilai tetap 1–10/menit dan 3× 403; test tetap lulus | VERIFIED |
| Authorization enforcement tidak berubah | 15 test OK + test baru menolak proyek tanpa otorisasi | VERIFIED |
| Allowlist aksi read-only tidak berubah | tidak ada diff pada engine/allowlist; 33 test 14A OK | VERIFIED |
| Tidak ada dependency baru | `requirements.txt` tidak berubah | VERIFIED |
| Tidak ada deadlock | burst 32 request selesai; shutdown normal; tidak ada timeout | VERIFIED |
| Tidak ada penanganan error yang disembunyikan | `requestfailed` tetap tercatat; guard tetap meng-abort; kegagalan transport tetap terlihat | VERIFIED |
| Server pengguna tidak dihentikan/diubah | port 8000 tidak listening dan tidak disentuh | VERIFIED |
| DataRoot asli tidak disentuh | runner memakai `%TEMP%`; tidak ada akses DataRoot | VERIFIED |
| Tidak ada akses website eksternal | semua koneksi `127.0.0.1`, port dinamis | VERIFIED |

## 9. Status Integrasi dengan Scanner

- Perilaku Checkpoint 14A tetap berlaku: `tests.test_test_execution_engine` 33 test OK, termasuk `T-06c` (request tanpa respons → `needs_review`), `T-06b` (HTTP 200 invalid → `failed`), `T-06d` (korelasi multi-gambar), `T-06e` (respons non-gambar tidak dikaitkan).
- Dengan backlog 64, drop koneksi seharusnya tidak lagi terjadi; klasifikasi `needs_review` tetap dipertahankan sebagai pertahanan berlapis jika drop tetap muncul (mis. beban mesin lain).
- Tidak ada perubahan ulang pada logika 14A; tidak ditemukan regresi.
- `modules/frontend_scanner.py` tidak diubah dan tetap mengklasifikasikan `http_status is None` sebagai `INCONCLUSIVE`.

## 10. Status Backlog

| Item | Status sekarang | Catatan |
|---|---|---|
| BL-01 Playground request backlog | **VERIFIED** | bukti test + audit A/B |
| BL-15 Demo E2E ulang | OPEN | siap dijalankan setelah pengguna menyalakan Playground |
| BL-16 Selaraskan fixture server test lain | OPEN (baru, prioritas rendah) | `test_qa_playground_browser_e2e` masih memakai `ThreadingHTTPServer` sendiri |
| Item lain (BL-02…BL-14) | tidak berubah | tetap tercatat di `docs/DEVELOPMENT_BACKLOG.md` |

Tidak ada item yang ditandai selesai tanpa bukti. Laporan checkpoint historis tidak diubah.

## 11. Keterbatasan Demo

- Demo end-to-end **tidak dijalankan** pada checkpoint ini (sesuai instruksi).
- Saat checkpoint ini Playground **tidak berjalan** (`127.0.0.1:8000` tidak listening). Perubahan source berlaku pada proses Playground berikutnya yang dinyalakan; tidak ada proses yang dihentikan, dijalankan, atau diubah.
- `local_test_site/playground_server.py` bukan bagian dari aplikasi utama; ia hanya fixture demo/uji lokal.
- Skrip audit A/B berada di luar repository dan bukan bagian dari test suite permanen.

## 12. Rekomendasi Langkah Berikutnya

1. **Roadmap Checkpoint 14 - demo end-to-end pada Playground yang sudah di-hardening** (internal: 14C): minta pengguna menyalakan Playground (proses baru memakai backlog 64), lalu jalankan demo 13 tahap dengan DataRoot sementara; targetkan 0 `ECONNREFUSED` dan 0 langkah gambar `failed` palsu.
2. Alternatif bila prioritas keamanan lebih tinggi: **manual browser session security verification** (BL-02).

Jangan melanjutkan ke checkpoint berikutnya tanpa persetujuan pengguna.

## 13. Kriteria Penerimaan

| # | Kriteria | Status |
|---:|---|---|
| 1 | Root cause didukung bukti | VERIFIED — A/B backlog 5 vs 64 + pesan `ECONNREFUSED` aktual |
| 2 | Perubahan minimal dan terisolasi | VERIFIED — 1 kelas + 1 baris; hanya fixture Playground |
| 3 | Backup terverifikasi | VERIFIED — SHA-256 identik |
| 4 | Request normal dan concurrent lulus | VERIFIED — 1 request normal; 32 request paralel |
| 5 | Tidak ada deadlock/regresi shutdown | VERIFIED — burst selesai; shutdown melepas port |
| 6 | Security guard tetap utuh | VERIFIED — tidak berubah; test guard/authorization/403 lulus |
| 7 | Regression test terkait lulus | VERIFIED — 168 test, exit 0 |
| 8 | Checkpoint 14A tetap lulus | VERIFIED — 33 test engine + 12 run manager |
| 9 | DataRoot asli tidak disentuh | VERIFIED |
| 10 | Playground pengguna tidak dihentikan/dimulai ulang | VERIFIED |
| 11 | Backlog diperbarui | VERIFIED — BL-01 VERIFIED, BL-16 baru |
| 12 | Laporan checkpoint tersedia | VERIFIED — dokumen ini |

**Status akhir: VERIFIED untuk ruang lingkup Checkpoint 14B.** Demo E2E penuh tetap NOT VERIFIED sampai dijalankan pada checkpoint berikutnya.

**Lokasi laporan absolut:**
`C:\Users\rbz-01-pc\Projects\AI-QA-Assistant\docs\opencode\CHECKPOINT_14B_PLAYGROUND_BACKLOG_HARDENING_20261207.md`

**Lokasi backup:**
`C:\Users\rbz-01-pc\Projects\AI-QA-Assistant\backups\before_playground_backlog_fix_20261207_104002\`
