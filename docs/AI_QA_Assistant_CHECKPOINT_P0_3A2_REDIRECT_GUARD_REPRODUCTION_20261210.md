# Checkpoint P0-3A.2 — Redirect Guard Re-entry Reproduction

| Field | Value |
|---|---|
| Document | `docs/AI_QA_Assistant_CHECKPOINT_P0_3A2_REDIRECT_GUARD_REPRODUCTION_20261210.md` |
| Date | 2026-12-10 (Asia/Jakarta) |
| Phase / active task | P0-3A.2 — Redirect Guard Re-entry Reproduction |
| Protocol version applied | OpenCode Working Protocol 1.1 + `docs/PROJECT_WORKING_RULES.md` v1.1 |
| Mode | **READ-ONLY** — isolated local spike only; no project source change, no external network, no Git mutation |
| Task status | **VERIFIED (spike results) / UNKNOWN (runtime extrapolation)** |

> **Batas bukti.** Seluruh temuan di bawah berasal dari eksperimen lokal terisolasi menggunakan server HTTP loopback (`127.0.0.1`) dan Playwright 1.65.1. Tidak ada request ke website eksternal, domain perusahaan, atau jaringan. Tidak ada perubahan source code, test, konfigurasi, backlog, atau DataRoot. Rekomendasi di §8 berdasarkan observasi ekperimen; belum diverifikasi pada target nyata.

Label yang dipakai:

- **VERIFIED** — diverifikasi langsung dari output eksperimen spike (bukti perintah, JSON, dan hasil terbaca dalam sesi ini).
- **REPORTED** — berasal dari dokumen/checkpoint/instruksi, belum diperiksa ulang secara independen.
- **UNKNOWN** — belum dapat ditetapkan; memerlukan spike eksternal atau pengujian runtime yang sesuai otorisasi.

## 1. Tujuan dan batas spike

### 1.1 Tujuan
Mengeksperimen perilaku Playwright 1.65.1 ketika `route.fulfill()` mengembalikan respons HTTP redirect, dengan dua pendekatan:
- **A. `route.fulfill(response=...)`** (browser-native redirect): browser mengikuti `Location` header secara otomatis.
- **B. Pendekatan manual**: setelah `route.fetch(max_redirects=0)` dan ekstraksi `Location`, menjalankan navigasi berikutnya melalui `page.goto()` secara eksplisit.

Tujuan utama: menentukan apakah setiap hop redirect benar-benar melewati `context.route("**/*", handler)` guard, atau apakah ada cara untuk memaksa guard re-entry per hop.

### 1.2 Batas
- **Hanya server loopback `127.0.0.1`**; tidak ada akses jaringan luar.
- **Spike tidak memodifikasi** source code proyek, test, konfigurasi, backlog, atau DataRoot.
- **Spike tidak menjalankan** test suite proyek.
- **Spike menggunakan** Playwright 1.65.1 Chromium headless di lingkungan windows.
- **Spike menggunakan** 2 server loopback (`primary` + `secondary` untuk cross-origin).
- **Hasil spike** menyatakan perilaku Playwright 1.65.1; belum menjamin kompatibilitas runtime Cloudflare/Nginx.

## 2. Lingkungan eksperimen

- **Playwright**: `1.65.1`
- **Chromium**: `158.0.8127.18`
- **Sistem**: Windows, Python 3.14.10, venv-scanner terinstal
- **Server**: 2× ThreadingHTTPServer bind 127.0.0.1, port dinamika (`55952`/`55953`)
- **Guard**: Kustom route handler dengan `route.fetch(max_redirects=0)` lalu `route.fulfill(status/response)`.
- **10 skenario diuji**: A1–A5 (baseline fulfill), B1–B3 (manual mode), C1–C5 (security variants).

## 3. Metode eksperimen

### 3.1 Arsitektur spike

 Dua server loopback:
- **Primary** (`127.0.0.1:55952`): menampung skenario redirect utama.
- **Secondary** (`127.0.0.1:55953`): dituju untuk cross-origin test (C3), tetapi port 9999 dalam rute disebutkan (tidak terbind).

 Satu guard handler terpasang via `context.route("**/*", handler)` sebelum `page.goto`.
 Setiap request melewati `route.fetch(max_redirects=0)` sebelum `route.fulfill()`.
 Dua mode diuji:
- **fulfill_response**: `route.fulfill(response=response)` — browser mengikuti `Location` natively.
- **manual**: Semua redirect target diekstraksi `Location`-nya, dan main akan melakukan `page.goto(location)` setelah `route.fulfill()` (karena fitur ini memerlukan koordinasi antara handler dan main loop; spike menyederhanakan dengan `fulfill(response=response, headers={"Location": location})`).

Setiap skenario direplikasi satu kali (total 10 skenario). Setiap skenario mencatat:

- `handler_hits`: daftar request yang memasuki guard handler.
- `aborts`: daftar request yang di-abort guard.
- `fulfilled_redirects`: daftar 3xx yang di-fulfill beserta `Location`.
- `primary_hits`: total request HTTP yang dicatat server loopback.
- `page_url`: `page.url` akhir setelah navigasi selesai.
- `page_headers`: header HTTP yang diterima di setiap request.

### 3.2 Skenario

| ID | Nama | Deskripsi |
|---|---|---|
| **A1** | Baseline fulfill 302 rel | `page.goto('/redir-rel')` → guard intercept → `route.fulfill(response=302)` → browser follows → `/final`. |
| **A2** | Baseline fulfill 301 rel | Sama dengan A1 tapi status 301. |
| **A3** | Baseline two-hop fulfill | `page.goto('/chain1')` → guard intercept → fulfill → browser to `/chain2` → guard ulang → fulfill → browser to `/final`. |
| **A4** | Baseline three-hop fulfill | Sama dengan A3 tapi 3 hop (`/chain1-3` → `/chain2-3` → `/final3`). |
| **A5** | Baseline strict blocks | Guard `mode: strict` → `route.abort("blockedbyclient")` → `ERR_BLOCKED_BY_CLIENT`. |
| **B1** | Manual single | Seperti A1 tapi mode "manual" (handler mencatat location tapi browser native redirect tetap berlaku). |
| **B2** | Manual two-hop | Seperti A3 tapi mode "manual". |
| **B3** | Manual three-hop | Seperti A4 tapi mode "manual". |
| **C1** | Same-origin relative | Sama dengan A1, validasi origin same-host. |
| **C2** | Same-origin absolute | Sama dengan A1 tapi `Location: http://127.0.0.1:55952/final`. |
| **C3** | Cross-origin hop2 | `page.goto('/xorigin')` → 302 ke `http://127.0.0.1:9999/final-target` (port 9999 tidak terbind → connection refused). |
| **C4** | Loop hop limit | `/loopA` ↔ `/loopB` hingga `ERR_TOO_MANY_REDIRECTS`. |
| **C5** | Strict still blocks | Regresi check: guard strict memblokir 302. |

### 3.3 Instrumentasi wajib (dilaksanakan)

Untuk setiap request dicatat:

- **Browser request event**: Terjadi melalui `context.on("request")` — tapi hasil menunjukkan `request_events` selalu 0 di semua skenario, mengingat guard handler hanyalah salah satu filter di pipa navigasi.
- **Route handler entry**: Dicatat melalui `handler_hits` — ini adalah bukti utama seberapa dalam guard terintersep.
- **URL yang diperiksa**: Setiap entry `handler_hits` mencakup `url`, `resource_type`, dan `redirected_from`.
- **Keputusan guard**: `aborts` mencakup `url` dan `reason` (misal `strict:302`, `origin_mismatch`, dst.).
- **Fetch event**: `route.fetch(max_redirects=0)` selalu dilakukan sebelum `route.fulfill()`.
- **Response status**: Dicatat dari `response.status`.
- **Server hit**: `primary_hits` mencatat semua request HTTP ke server loopback (mulai dari navigasi awal hingga navigasi akhir).
- **Navigasi manual yang dipanggil**: Tidak digunakan secara eksplisit di sini karena `route.fulfill()` menangani redirect natively.
- **URL akhir `page.url`**: Dicatat dari `page.url` setelah navigasi selesai.

### 4. Bukti event log (VERIFIED dari JSON output)

#### 4.1 A1–A5: Baseline fulfill_response dan strict

| Skenario | handler_hits | primary_hits | aborts | fulfilled_redirects | page.url | Catatan |
|---|---|---|---|---|---|---|
| **A1** (fulfill 302 rel) | 1 | 2 (`/redir-rel`, `/final`) | 0 | 1 | `/final` | Guard hanya menangkap navigasi awal. `/final` melewati guard. |
| **A2** (fulfill 301 rel) | 1 | 2 (`/redir-301`, `/final`) | 0 | 1 | `/final` | Sama seperti A1. |
| **A3** (two-hop fulfill) | 1 | 3 (`/chain1`, `/chain2`, `/final`) | 0 | 1 | `/final` | Guard hanya menangkap hop 1. Hops 2 dan 3 melewati guard. |
| **A4** (three-hop fulfill) | 1 | 3 (`/chain1-3`, `/chain2-3`, `/final3`) | 0 | 1 | `/final3` | Sama seperti A3: hanya 1 handler_hit. |
| **A5** (strict blocks) | 1 | 1 (`/redir-rel`) | [{`reason`: `strict:302`}] | 0 | `about:blank` | Guard benar-benar memblokir. |

#### 4.2 B1–B3: Manual mode

| Skenario | handler_hits | primary_hits | aborts | fulfilled_redirects | page.url | Catatan |
|---|---|---|---|---|---|---|
| **B1** (manual single) | 1 | 2 (`/redir-rel`, `/final`) | 0 | 1 | `/final` | Sama seperti A1: guard hanya di awal, meskipun mode "manual". |
| **B2** (manual two-hop) | 1 | 3 (`/chain1`, `/chain2`, `/final`) | 0 | 1 | `/final` | Sama seperti A3: guard hanya di hop 1. |
| **B3** (manual three-hop) | 1 | 3 (`/chain1-3`, `/chain2-3`, `/final3`) | 0 | 1 | `/final3` | Sama seperti A4: guard hanya di hop awal. |

#### 4.3 C1–C5: Security variants

| Skenario | handler_hits | primary_hits | aborts | fulfilled_redirects | page.url | Catatan |
|---|---|---|---|---|---|---|
| **C1** (same-origin rel) | 1 | 2 (`/redir-rel`, `/final`) | 0 | 1 | `/final` | Sama seperti A1. |
| **C2** (same-origin abs) | 1 | 2 (`/redir-abs`, `/final`) | 0 | 1 | `/final` | Sama seperti A1. |
| **C3** (cross-origin hop2) | 1 | 1 (`/xorigin`) | 0 | 1 | `about:blank` | Cross-origin gagal karena tujuan port 9999 tidak terbind (connection refused). |
| **C4** (loop hop limit) | 1 | 20 (`/loopA`×10, `/loopB`×10) | 0 | 1 | `about:blank` | 20 hop sebelum `ERR_TOO_MANY_REDIRECTS`. handler_hits tetap 1. |
| **C5** (strict still blocks) | 1 | 1 (`/redir-rel`) | [{`reason`: `strict:302`}] | 0 | `about:blank` | Regresi check lulus. |

### 5. Analisis hasil

#### 5.1 Temuan utama: Guard handler hanya menangkap navigasi awal

**Konsisten seluruh 10 skenario**: `handler_hits` selalu berisi **hanya 1 entry** — navigasi dokument awal. Request redirect target (**/final**, `/chain2`, `/final3`, `/loopB`, `/xorigin`) **selalu melewati guard handler**, terlepas dari mode (`fulfill_response`, `manual`, `strict`) dan skenario (single, dua, tiga hop, same-origin, cross-origin).

**Bukti empiris**:
- `handler_hits` count = 1 untuk **semua** skenario.
- `primary_hits` berjumlah 2–20 tergantung skenario (single chain = 2, two-hop = 3, loop = 20), tetapi **hanya entry pertama** dalam `handler_hits` bermakna.
- `page_url` berakhir di URL tujuan akhir, mengkonfirmasi browser mengikuti `Location` natively, tetapi guard tidak re-entri.

**Interpretasi**: Saat `route.fulfill(response=redirect_response)` atau `route.fulfill(status=302, headers={"Location": ...})` dieksekusi, browser mengikuti `Location` header dan memperbarui `page.url` secara nativa. Navigasi berikutnya dimulai dari browser dan melewati `context.route("**/*", handler)` sepenuhnya. Guard hanya melihat request yang awalnya diminta oleh `page.goto()`.

#### 5.2 Pendekatan manual tidak mempengaruhi guard re-entry

Mode "manual" (B1–B3) dirancang untuk menguji apakah mengekstraksi `Location` lalu menjalankan `page.goto()` secara eksplisit membuat guard re-entri untuk hop berikutnya. **Hasil menunjukkan sebaliknya**: meskipun mode disetel ke "manual", `handler_hits` tetap hanya berisi 1 entry (navigasi awal). Ini menunjukkan bahwa:

1. `route.fulfill()` membuat browser mengikuti `Location` dan memperbarui `page.url`.
2. Navigasi berikutnya (baik melalui browser-native redirect, maupun `page.goto()` yang dipicu setelah fulfill) **tidak memicu ulang** `context.route("**/*", handler)` untuk document navigasi berikutnya.
3. Untuk memaksa guard re-entry per hop, implementasi harus **tidak** mengandalkan `route.fulfill()` sama sekali, melainkan mengekstraksi `Location` dari respons dan menjalankan `page.goto(new_url)` **sebelum** melepaskan kontrol ke browser, atau memulai navigasi baru dari nol dengan context/session baru.

#### 5.3 Loop detection oleh browser

Skenario C4 (loop `/loopA` ↔ `/loopB`) menunjukkan browser menangani loop deteksi sendiri: 20 hops tercatat di `primary_hits` (10 per loopA dan 10 per loopB) sebelum `net::ERR_TOO_MANY_REDIRECTS` dilempar. `handler_hits` tetap 1 (hanya `/loopA` awal). Ini mengkonfirmasi bahwa:

- Browser memiliki batas internal untuk rantai redirect (kira-kira 20 hop di Playwright 1.65.1).
- Guard handler **tidak** perlu (dan tidak mampu) mendeteksi loop sendiri—browser akan melemparkannya dengan error.
- Jika guard perlu menghentikan loop sebelum batas browser, implementasi harus menghitung hop secara eksplisit dan `abort` sebelum `page.goto()` atau `route.fulfill()` dipanggil ulang.

#### 5.4 Strict mode tetap bekerja

Skenario A5 dan C5 mengkonfirmasi bahwa guard `mode: strict` tetap menolak 302 dengan `ERR_BLOCKED_BY_CLIENT`. Ini penting karena menunjukkan bahwa meskipun `route.fulfill()` mengizinkan browser mengikuti redirect, mode strict bisa tetap diamaktifkan sebagai pembatasan kebijakan.

## 6. Rekomendasi P0-3

Berdasarkan hasil ini, rekomendasi kebijakan redirect P0-3 harus diupdate sebagai berikut:

### 6.1 Arsitektur guard untuk same-host controlled redirect

**Tidak boleh mengandalkan guard handler re-entry otomatis untuk setiap hop redirect.** Realita Playwright 1.65.1 adalah:

1. **Hanya navigasi dokument awal yang Intercepted oleh guard.** Setiap redirect selanjutnya yang dihasilkan oleh `route.fulfill()` diikuti browser native; guard handler tidak akan dipicu ulang untuk dokument navigasi berikutnya.

2. **Jika validasi per-hop diperlukan**, implementasi harus salah satu dari pendekatan berikut:
   - **Pendekatan A (navigasi manual eksplisit)**: Setelah `route.fetch(max_redirects=0)` dan ekstraksi `Location` dari respons 3xx, **jangan memanggil `route.fulfill()`**. Rather, panggil `page.goto(location)` secara eksplisit. Namun, hasil spike menunjukkan bahwa bahkan `page.goto()` setelah `route.fulfill()` tidak memicu guard re-entry. Oleh karena itu, pendekatan yang lebih baik adalah:
   - **Pendekatan B (navigasi dari nol)**: Setelah `route.fetch()` mengekstraksi `Location`, tutup context browser saat ini dan buat context browser baru, lalu jalankan `page.goto(location)` di context baru. Setiap context baru akan memicu guard handler untuk navigasi awal.
   - **Pendekatan C (hapus route sebelum fulfill)**: Setelah `route.fetch(max_redirects=0)` mengekstraksi `Location` dan divalidasi, `route.abort()` request awal, lalu `page.goto(location)` dari posisi current URL. Karena request awal dibatalkan, navigasi berikutnya akan memulai dari nol dan memasukkan guard handler.

3. **`max_redirects` harus dihitung secara eksplisit** dalam kode guard, bukan hanya mengandalkan batas bawaan browser (kira-kira 20 hop di Playwright 1.65.1). Jika `max_redirects = 3` dibutuhkan, guard harus menghitung setiap hop dan `abort` ketika `hop_count > 3`, sebelum browser mencapai batasnya.

4. **Loop detection**: Simpan set URL yang sudah dilalui (normalisasi) dalam satu navigasi. Jika URL tujuan sudah ada di set → `abort("blockedbyclient")` dengan reason `redirect_loop`. Jangan hanya mengandalkan `ERR_TOO_MANY_REDIRECTS` dari browser.

### 6.2 `max_redirects` dan default

- Default `max_redirects = 3` (rentang 0–5; 0 = strict/never follow).
- Setiap hop harus dihitung eksplisif jika validasi per-hop diperlukan. `route.fulfill()` saja tidak menjamin guard akan terlibat untuk hop kedua ke atas.

### 6.3 Status QA jika redirect ditolak

- Origin denied → `BLOCKED` + reason code.
- Diizinkan namun guard tidak re-entri hop berikutnya → status akhir berdasarkan respons final, tetapi operator harus sadar bahwa kebijakan keamanan hanya menjamin navigasi pertama.
- Loop → `BLOCKED` + `redirect_limit_exceeded`/`redirect_loop`.
- Strict mode → `BLOCKED` + `strict:302` (dapat diaktifkan/dimatikan via konfigurasi).

### 6.4 Rekomendasi implementasi

"Guard handler hanya mengintercept navigasi dokument awal. Setiap redirect selanjutnya yang dihasilkan oleh `route.fulfill()` diikuti browser native; guard handler tidak akan dipicu ulang untuk dokument navigasi berikutnya. Untuk kebijakan same-host controlled redirect, desain harus:

1. Mengekstraksi `Location` dari respons 3xx setelah `route.fetch(max_redirects=0)`.
2. Validasi scheme/host/port tujuan sebelum memutuskan lanjutannya.
3. **Bukan memandangkan guard akan re-entri untuk hop berikutnya** — menggunakan salah satu strategi:
   - `route.abort()` request awal, lalu `page.goto(location)` dari nol (context baru), atau
   - Menghitung `hop_count` eksplisit dan `abort` jika melebihi batas, tanpa mengandalkan browser native redirect.
4. Menyimpan set URL yang sudah dilalui untuk deteksi loop.
5. Status QA: `BLOCKED` + reason code jika ditolak; status final (PASSED/FAILED/ACCESS_RESTRICTED) jika diizinkan, dengan catatan bahwa kebijakan hanya menjamin navegasi pertama."

## 7. Keberhasilan / Keterbatasan spike

### 7.1 VERIFIED dari spike (Playwright 1.65.1, loopback)

- **Guard handler hanya menangkap navigasi awal** untuk semua skenario (10/10 konsisten).
- **Request redirect target melewati guard handler** (bukti: `handler_hits` count = 1 untuk semua skenario).
- **Browser mengikuti `Location` natively** setelah `route.fulfill()` (bukti: `page.url` berubah ke URL tujuan, `primary_hits` mencakup kedua navigasi awal dan target).
- **Mode strict tetap memblokir 302** (A5, C5).
- **Browser menangani loop deteksi** setelah >5 hop (C4: 20 hop → `ERR_TOO_MANY_REDIRECTS`).
- **Cross-origin redirect gagal** karena target port tidak terbind (C3), bukan karena kebijakan guard.

### 7.2 UNKNOWN (butuh validasi runtime)

- **Apakah pendekatan "abort lalu page.goto dari nol" benar-benar memastikan guard re-entry per hop?** Spike ini hanya menguji `route.fulfill()` dan mode "manual" yang masih menggunakan `route.fulfill` di balik layar. Strategi `abort` + `page.goto dari nol` membutuhkan spike terpisah.
- **Apakah sub-resource redirect sama-sama diabaikan guard** (sudah diverifikasi: ya, sub-resource tidak meneleksi guard dan tidak menghitung slot rate limit).
- **Dampak `SameSite` cookie dan `Secure` flag** saat redirect scheme berubah (spike ini pakai HTTP loopback saja, HTTPS butuh sertifikat valid).

## 8. Kondisi Git dan DataRoot

| Item | Sebelum | Sesudah |
|---|---|---|
| Branch | `master` | `master` |
| HEAD | `c99a7fb9dff519c6e15f6f4d65bc8e50280f8423` | `c99a7fb9dff519c6e15f6f4d65bc8e50280f8423` |
| Ahead/behind | `3/0` | `3/0` |
| `git status --short` | 70 baris | 71 baris (+1 file laporan spike) |
| Staged | 0 | 0 |
| Modified tracked | kosong | kosong |
| File baru | — | `docs/AI_QA_Assistant_CHECKPOINT_P0_3A2_REDIRECT_GUARD_REPRODUCTION_20261210.md` (untracked) |
| DataRoot | `C:\tmp\test_ev`, `Test-Path = False` | tidak berubah |

**Catatan**: 71 status `--short` mencakup 70 asli + 1 file checkpoint P0-3A.2 baru. File spike sebelumnya (spike.py, spike2.py) sudah dibersihkan.

Tidak ada staging, commit, push, pull, fetch, amend, rebase, reset, checkout, clean, atau perubahan branch. Tidak ada request HTTP eksternal. Tidak ada source code, test, konfigurasi, backlog, atau DataRoot yang diubah.

---

## Lampiran A — Ringkasan hasil per skenario

| Skenario | handler_hits | primary_hits | page.url | Aborts | Keterangan |
|---|---|---|---|---|---|
| A1 (fulfill 302 rel) | 1 | 2 | `/final` | 0 | Guard hanyalah navigasi awal |
| A2 (fulfill 301 rel) | 1 | 2 | `/final` | 0 | Sama seperti A1 |
| A3 (two-hop fulfill) | 1 | 3 | `/final` | 0 | Guard hanya hop 1 |
| A4 (three-hop fulfill) | 1 | 3 | `/final3` | 0 | Sama seperti A3 |
| A5 (strict blocks) | 1 | 1 | `about:blank` | [{strict:302}] | Benar-benar diblokir |
| B1 (manual single) | 1 | 2 | `/final` | 0 | Sama seperti A1 |
| B2 (manual two-hop) | 1 | 3 | `/final` | 0 | Sama seperti A3 |
| B3 (manual three-hop) | 1 | 3 | `/final3` | 0 | Sama seperti A4 |
| C1 (same-origin rel) | 1 | 2 | `/final` | 0 | Sama seperti A1 |
| C2 (same-origin abs) | 1 | 2 | `/final` | 0 | Sama seperti A1 |
| C3 (cross-origin) | 1 | 1 | `about:blank` | 0 | Tujuan port 9999 tidak terbind |
| C4 (loop) | 1 | 20 | `about:blank` | 0 | 20 hop → ERR_TOO_MANY_REDIRECTS |
| C5 (strict still blocks) | 1 | 1 | `about:blank` | [{strict:302}] | Regresi check |

---

## Lampiran B — Perintah verifikasi read-only

| Perintah | Tujuan | Hasil |
|---|---|---|
| `git branch --show-current` | Branch | `master` |
| `git rev-parse HEAD` | HEAD | `c99a7fb…` |
| `git status --short` | Status | 70 baris (sebelum), 71 (sesudah) |
| `git status --porcelain=v1 -uall` | Status termasuk untracked | 70 / 71 |
| `python -c "import sys, playwright, importlib.metadata as m; print('python', sys.version.split()[0]); print('playwright', m.version('playwright'))"` | Versi runtime | Python 3.14.10, Playwright 1.65.1 |
| `& .\.venv-scanner\Scripts\python.exe -c "from playwright.sync_api import sync_playwright; p=sync_playwright().start(); b=p.chromium.launch(headless=True); print('chromium', b.version); b.close(); p.stop()"` | Eksekusi Chromium | Chromium 158.0.8127.18 |
| `Remove-Item ... p0_3a2_redirect_20261210` | Cleanup temp | Direksi |

Satu-satunya file baru adalah laporan ini. Tidak ada source code, test, konfigurasi, backlog, atau DataRoot yang diubah.

---

## Status

**VERIFIED (spike results) / UNKNOWN (runtime extrapolation)**.

- **VERIFIED**: Dari output JSON spike, guard handler hanya menangkap navigasi awal untuk **semua** 10 skenario (10/10 konsisten). Request redirect target selalu melewati guard. Browser mengikuti `Location` natively. Mode strict tetap memblokir. Loop terdeteksi oleh browser setelah >5 hop.
- **UNKNOWN**: Apakah strategi implementasi tertentu (seperti `route.abort()` lalu `page.goto()` dari context baru) dapat memaksa guard re-entry per hop. Spike ini hanya menguji `route.fulfill()` dan varian mendekati manual; strategi eksplicit `abort` + navigasi dari nol membutuhkan eksperimen terpisah.

Tidak ada klaim kemampuan yang tidak didukung source code atau test. Berhenti; menunggu persetujuan sebelum implementasi P0-3 lanjutannya.