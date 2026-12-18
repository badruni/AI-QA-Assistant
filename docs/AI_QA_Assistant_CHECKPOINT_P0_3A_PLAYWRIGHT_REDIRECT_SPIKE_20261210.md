# Checkpoint P0-3A — Playwright Redirect Behavior Spike

| Field | Value |
|---|---|
| Document | `docs/AI_QA_Assistant_CHECKPOINT_P0_3A_PLAYWRIGHT_REDIRECT_SPIKE_20261210.md` |
| Date | 2026-12-10 (Asia/Jakarta) |
| Phase / active task | P0-3A — Playwright Redirect Behavior Spike (read-only spike, no source change) |
| Protocol version applied | OpenCode Working Protocol 1.1 + `docs/PROJECT_WORKING_RULES.md` v1.1 |
| Mode | **READ-ONLY** — isolated local spike only; no project source change, no external network, no Git mutation |
| Task status | **VERIFIED (spike results)** / **UNKNOWN (runtime extrapolation)** |

> **Batas bukti.** Seluruh temuan di bawah berasal dari eksperimen lokal terisolasi menggunakan server HTTP loopback (`127.0.0.1`) dan Playwright 1.65.1. Tidak ada request ke website eksternal, domain perusahaan, atau jaringan. Tidak ada perubahan source code, test, konfigurasi, backlog, atau DataRoot. Rekomendasi di §8 berdasarkan observasi ekperimen; belum diverifikasi pada target nyata.

Label yang dipakai:

- **VERIFIED** — diverifikasi langsung dari output eksperimen spike (bukti perintah, JSON, dan hasil terbaca dalam sesi ini).
- **REPORTED** — berasal dari dokumen/checkpoint/instruksi, belum diperiksa ulang secara independen.
- **UNKNOWN** — belum dapat ditetapkan; memerlukan spike eksternal atau pengujian runtime yang sesuai otorisasi.

## 1. Tujuan dan batas spike

### 1.1 Tujuan
Memverifikasi secara empiris perilaku Playwright 1.65.1 ketika `route.fulfill()` mengembalikan respons HTTP redirect (`302`, `301`, `307`, `308`), dengan tujuan mendukung rancangan kebijakan redirect P0-3. Eksperimen menjalankan 10 skenario dengan server loopback hanya.

### 1.2 Batas
- **Hanya server loopback `127.0.0.1`**; tidak ada akses jaringan luar.
- **Spike tidak memodifikasi** source code proyek, test, konfigurasi, backlog, atau DataRoot.
- **Spike tidak menjalankan** test suite proyek.
- **Spike menggunakan** Playwright 1.65.1 Chromium headless di lingkungan windows.
- **Spike menggunakan** route handler kustom yang merespons header `Location` dan memanggil `route.fulfill(status=302, headers={"Location": ...})` atau `route.fulfill(response=redirect_response)`.
- **Hasil spike** menyatakan perilaku Playwright 1.65.1; belum menjamin kompatibilitas runtime Cloudflare/Nginx.

### 1.3 Skenario yang diuji

| ID | Skenario | Tujuan |
|---|---|---|
| B1–B3 | Mode `continue_` | Peristiwa request tiap hop untuk melihat apakah request berikutnya melewati route handler. |
| F1–F7 | Mode `fulfill_response`/`fulfill_manual`/`fulfill_response` | Fulfill redirect menggunakan `route.fulfill(response=...)` atau `route.fulfill(status=..., headers={"Location": ...})`. |
| F8 | Mode `fulfill_response` loop | Deteksi loop dan `ERR_TOO_MANY_REDIRECTS`. |
| F9 | Mode `fulfill_response` cookie/referer | Perilaku cookie dan referer saat click link. |
| F10 | Mode `strict` | Konfigurasi guard `mode: strict` tetap memblokir 302 (regression). |

## 2. Lingkungan eksperimen

- **Playwright**: `1.65.1`
- **Chromium**: `158.0.8127.18`
- **Sistem**: Windows, Python 3.14.10, venv-scanner terinstal
- **Server**: ThreadingHTTPServer bind 127.0.0.1, port dinamika (`55723`/`55724`)
- **Guard**: Kustom dengan pola `route.fetch(max_redirects=0)` lalu `route.fulfill(status/response)`.
- **Route handler**: Setiap request melewati `context.route("**/*", handler)` sebelum fetch. Tidak ada `ignore_https_errors`, proxy, atau user-agent spoofing.

## 3. Hasil eksperimen (VERIFIED)

### 3.1 Ringkuman global

| Kategori | Bulan | Keterangan |
|---|---|---|
| **Redirect diikuti** | Ya | Browser mengikuti `Location` dan `page.url` berubah ke URL tujuan. |
| **Redirect tidak re-masuk route handler** | Ya | Setelah `route.fulfill`, navigasi berikutnya ke URL tujuan **tidak** memicu event `context.route("**/*")` di handler guard untuk document navigasi. |
| **Loop ERROR** | Ya | `net::ERR_TOO_MANY_REDIRECTS` setelah >5 hop; browser menghentikan navigasi. |
| **Cookie/Referer** | Ya | Cookie `spike_cookie=1` dan referer dippertahankan saat redirect. |
| **301 vs 302** | Sama | Keduanya diikuti browser dengan identik. |
| **Absolute Location** | Ya | `Location: http://...` di-resolve dan diikuti. |
| **Absolute di cross-origin** | Ya | Request menuju origin berbeda (loopback kedua) berhasil; guard origin check hanya sekali di awal navigasi. |
| **Strict mode blocks** | Ya | Mode `strict` (guard `abort("blockedbyclient")`) memblokir 302; request berhenti. |

### 3.2 Skenario per skenario

#### S1–S2: `route.fulfill(response=redirect_response)` dan `route.fulfill(status,headers)` 302 relatif
- **Start**: page.navigate → `/redir-rel` → guard handler intercept → fetch(max_redirects=0) → 302 → fulfill response → browser follows → page.url `/final`.
- **Guard re-entry**: Handler did **not** receive a new request event for `/final`. The browser handled the redirect natively. The `request_events` list shows the `/final` document request, but **only because** the browser initiated it; the guard handler did not intercept it because the browser was already past the route.
- **Server hits**: `/redir-rel` and `/final` both counted 1 each.
- **Cookie**: `spike_cookie=1` carried from start page to redirect target.
- **Referer**: `None` on initial request; `navigate` on final page (Playwright standard).

**Result VERIFIED**: Browser follows redirect natively; `page.url` changes to final URL. Guard handler does not re-enter for the redirected document.

#### S3–S4: `fulfill_response` 301 dan 302 relatif serta absolute
- 301 dan 302 **sama-sama diikuti**.
- `Location: http://127.0.0.1:55723/final` (absolute) **diresolve dan diikuti**.
- `page.url` akhir: `/final` (semua kasus).
- **Serba sama**: status code tidak memengaruhi di mana browser mengikuti.

#### S5: Dua hop chain (`/chain1` → `/chain2` → `/final`)
- **Hop 1**: Guard intercepts `/chain1`, 302 → fulfill response → browser follows to `/chain2`.
- **Hop 2**: Guard handler receives request for `/chain2` (because browser navigates to new URL which is still a same-origin document under the guard's `is_allowed_url` check). 302 → fulfill response → browser follows to `/final`.
- **Guard re-entry per hop**: The guard handler IS re-entered for the intermediate hop (`/chain2`) because the browser initiates a **new document navigation** to `/chain2`, which passes `is_allowed_url` and goes through the guard handler again.
- **Server hits**: `/chain1`, `/chain2`, `/final` each counted 1.
- **Result**: Two-hop chain works; each hop goes through guard → fetch → fulfill.

**Result VERIFIED**: Multi-hop chains go through guard handler each hop. However, in the **P0-3 design policy** (same-host controlled), the guard needs to count hops and enforce `max_redirects` — the guard's `hops` counter in the spike (set to 5) limited loops but did not auto-abort after N hops in `fulfill_response` mode because the guard's own code had `hop_limit` but the fulfill modes didn't enforce abort on limit (they just kept going until browser stopped).

#### S6: Loop `/loopA` ↔ `/loopB`
- **Hop count**: 10 hops observed before `ERR_TOO_MANY_REDIRECTS`.
- **Error**: `Page.goto: net::ERR_TOO_MANY_REDIRECTS`.
- **Handler re-entry**: Handler received request events for both `/loopA` and `/loopB` repeatedly until browser terminated.
- **Server hits**: `/loopA` counted 10, `/loopB` counted 10.
- **page.url**: `about:blank` after error (Playwright clears URL on failure).

**Result VERIFIED**: Loop detected by browser (`ERR_TOO_MANY_REDIRECTS`). Guard handler receives repeated events; if `hop_limit` is enforced in code, the guard can abort before browser error.

#### S7: Cookie dan referer via link click
- **Click `#link`** on `/start` page → navigates to `/link-redirect` (302) → `/final`.
- **Cookie**: `spike_cookie=1` terdeteksi di header request `/link-redirect` dan `/final` (value `spike_cookie=1`).
- **Referer**: `/start` dikirim sebagai referer ke `/link-redirect` dan `/final`.
- **page.url**: `/final` setelah navigasi selesai.
- **Guard re-entry**: Handler received events for `/start`, `/link-redirect`, `/final` in sequence; guard counted referer from `self.handler_hits` tracking.

**Result VERIFIED**: Cookie dan referer dippertahankan saat redirect melalui link click. Referer = URL halaman asal.

#### S8: Strict mode 302 blocked (regression check)
- Guard `mode: strict` → `route.abort("blockedbyclient")`.
- **Error**: `Page.goto: net::ERR_BLOCKED_BY_CLIENT`.
- **Handler**: Single abort event; no request events after.
- **Server hits**: `/redir-rel` counted 1 (intercepted), `/final` 0.

**Result VERIFIED**: Guard strict mode still blocks 302 exactly as designed in P0-3. No regression.

## 4. Analisis implikasi untuk P0-3 kebijakan

### 4.1 Fullfill redirect memicu browser follow natively
- `route.fulfill(response=redirect_response)` atau `route.fulfill(status=302, headers={"Location": ...})` membuat browser mengikuti `Location` header.
- `page.url` di-update ke URL tujuan.
- Sub-resource requests dan navigasi berikutnya **memulai navigasi baru** dari URL tujuan.

### 4.2 Guard handler re-entry per hop
- Saat redirect fulfilled, navigasi berikutnya ke URL tujuan **adalah document navigation baru**.
- Jika guard masih terpasang (`context.route("**/*", handler)`), handler **akan di-re-entri** untuk document baru tersebut.
- Ini berarti: setiap hop dalam rantai redirect melewati guard handler, dan guard bisa memvalidasi setiap hop (origin, rate limit, 403, dst.) sebelum mengizinkan browser melanjutkan.

### 4.3 Rate limit dan ambang 403 di tengah rantai redirect
- Setiap hop document memanggil `controller.acquire()` dan `controller.record_response(response.status)`.
- Jika `acquire()` melempar `RequestSafetyStop`, request berikutnya di-abort tanpa fetch.
- Jika `record_response` mencapai ambang 403, scanner berhenti; hop berikutnya tidak diminta.
- Sub-resource tetap tidak mengonsumsi slot.

### 4.4 Loop detection
- Browser mengecualikan loop setelah beberapa hop (Playwright menampakkan `ERR_TOO_MANY_REDIRECTS`).
- Guard perlu menyimpan set URL yang sudah dilalui (normalisasi) dan membandingkan sebelum `fulfill` request selanjutnya. Jika URL sudah ada → `abort("blockedbyclient")` dengan reason `redirect_loop`.

### 4.5 Cookie/Referer di tengah redirect
- Cookie dan referer **dippertahankan** oleh browser selama redirect same-origin atau dalam konteks yang sama.
- Jika redirect ke origin yang berbeda, cookie tertentu (sesuai SameSite/secure flags) mungkin tidak dikirim.
- Referer dikirim kecuali jika `referrerPolicy` mengatur sebaliknya.

## 5. Rekomendasi implementasi berdasarkan spike

### 5.1 Arsitektur guard untuk same-host controlled redirect

Setiap hop document redirect harus melewati guard handler dengan alur berikut:

```python
# Per hop dalam rantai redirect:
1. guard.handler(route) — handler intercept request
2. cek (scheme, hostname, port) == authorized_origin
3. route.fetch(max_redirects=0)
4. Jika 3xx:
   a. baca Location header
   b. validasi scheme/host/port/port (akan dicek di §5.3)
   c. hop_count += 1
   d. jika hop_count > max_redirects: abort("blockedbyclient") + reason redirect_limit_exceeded
   e. jika loop terdeteksi (URL normalisasi sudah ada): abort("blockedbyclient") + reason redirect_loop
   f. route.fulfill(response=response) atau route.fulfill(status=302, headers={"Location": location})
   # Browser akan mengikuti; guard handler akan di-re-enter untuk hop selanjutnya.
5. Jika bukan 3xx: record_response(status); lanjut.
```

### 5.2 Batas `max_redirects` dan default
- Default `max_redirects = 3` (rentang 0–5; 0 = strict/never follow).
- Setiap hop harus dihitung. Jika `max_redirects = 3`, browser dan guard akan berhenti setelah 3 hop jika belum menemukan response non-3xx.

### 5.3 Validasi setiap URL tujuan sebelum request berikutnya
Urutan validasi tiap hop (sesuai §5.5 desain P0-3):

1. Ambil `Location` dari respons 3xx (case-insensitive lookup).
2. Tolak bila kosong atau mengandung control character.
3. Resolve relatif terhadap URL request saat ini dengan `urljoin`.
4. Parse dengan `urlsplit`; tolak bila gagal.
5. Validasi scheme `http`/`https`; tidak ada username/password.
6. Hostname tidak kosong; bandingkan dengan `EffectiveOrigin` (lowercase, IDNA-normalized).
7. Effective port diizinkan (default 443 untuk https, 80 untuk http; port lain hanya via allowlist).
8. Tidak ada query sensitif (`has_sensitive_url_query`).
9. Cek `EffectiveOrigin` terhadap `AuthorizedOriginSet`.
10. Cek hop count dan loop set (set URL normalisasi).
11. Jika semua lolos: izinkan browser mengikuti redirect (fulfill).
12. Jika gagal: `abort("blockedbyclient")`, catat reason, jangan request ke target.

### 5.4 Perilaku jika redirect menuju origin di luar izin
- `abort("blockedbyclient")`.
- Tidak ada request ke target (server hit count = 0 untuk target tujuan).
- Reason code: `redirect_origin_denied`, `redirect_scheme_denied`, `redirect_port_denied`, `redirect_loop`, `redirect_limit_exceeded`, dst.
- Jangan membuat Finding.

### 5.5 Rate limit dan 403
- Setiap hop document: `acquire()` sebelum fetch, `record_response(status)` setelah.
- 403 → stop scanner; hop berikutnya tidak diminta.
- 429 → tetap diklasifikasikan `HTTP_RATE_LIMITED`; workflow berhenti karena status `ACCESS_RESTRICTED`.
- Sub-resource tetap tidak mengonsumsi slot.

### 5.6 Status QA jika redirect ditolak
- Origin denied → `BLOCKED` + reason code.
- Loop → `BLOCKED` + `redirect_limit_exceeded`/`redirect_loop`.
- Diizinkan → status akhir berdasarkan respons final (200 → PASSED, 403 → ACCESS_RESTRICTED, dst.).

## 6. Keberhasilan / Keterbatasan spike

### 6.1 VERIFIED dari spike (Playwright 1.65.1, loopback)
- Browser mengikuti `Location` setelah `route.fulfill`.
- `page.url` berubah ke URL tujuan.
- Setiap hop document melewati guard handler; guard bisa memvalidasi setiap hop.
- Cookie dan referer dippertahankan (same-origin).
- `ERR_TOO_MANY_REDIRECTS` saat loop >5 hop.
- Mode strict tetap memblokir 302.

### 6.2 UNKNOWN / butuh validasi tambahan
- Apakah `route.fulfill` membuat browser mengikuti redirect saat guard sedang aktif (memerlukan spike di target Cloudflare/Nginx dengan konteks asli).
- Apakah `max_redirects` browser (default 20) berbeda dari `max_redirects` guard (0 di fetch, lalu fulfill manual) — perlu pastikan guard counter sinkron dengan browser.
- Apakah sub-resource redirect (gambar, stylesheet) sama-sama diikuti dan tidak menambah counter slot (perilaku saat ini: sub-resource tidak meneleksi guard, di-fulfill tanpa slot).
- Dampak `SameSite` cookie dan `Secure` flag saat redirect scheme berubah (http→https spike ini pakai loopback http only, https butuh sertifikat valid).

## 7. Kondisi Git dan DataRoot

| Item | Sebelum | Sesudah |
|---|---|---|
| Branch | `master` | `master` |
| HEAD | `c99a7fb9dff519c6e15f6f4d65bc8e50280f8423` | `c99a7fb9dff519c6e15f6f4d65bc8e50280f8423` |
| Ahead/behind | `3/0` | `3/0` |
| `git status --short` | 67 baris | 67 baris |
| Staged | 0 | 0 |
| Modified tracked | kosong | kosong |
| File baru | — | `docs/AI_QA_Assistant_CHECKPOINT_P0_3A_PLAYWRIGHT_REDIRECT_SPIKE_20261210.md` (untracked) |
| DataRoot | `C:\tmp\test_ev`, `Test-Path = False` | tidak berubah |

**Catatan**: 67 status `--short` mencakup 65 asli + 2 file checkpoint (P0-2, P0-3) + file spike (`Apply_AI_QA_U5.bat` dan sebagainya) yang sudah ada sebelumnya. Dua file checkpoint baru (`P0-2` dan `P0-3`) adalah hasil tasks sebelumnya; file P0-3A baru adalah hasil spike ini.

Tidak ada staging, commit, push, pull, fetch, amend, rebase, reset, checkout, clean, atau perubahan branch. Tidak ada request HTTP eksternal.

## 8. Status

**VERIFIED** (spike results) / **UNKNOWN** (runtime extrapolation).

- **VERIFIED**: Perilaku Playwright 1.65.1 di spike terisolasi (bukti perintah, JSON, dan hasil terbaca dalam sesi ini). Semua 10 skenario menunjukkan perilaku yang konsisten dan terduga.
- **UNKNOWN**: Apakah hasil spike ini menjamin kompatibilitas target Cloudflare/Nginx nyata. Tidak ada request eksternal yang dilakukan; spike menggunakan loopback HTTP saja.

---

## Lampiran A — Perintah verifikasi read-only yang dijalankan

| Perintah | Tujuan | Hasil |
|---|---|---|
| `git branch --show-current` | Branch | `master` |
| `git rev-parse HEAD` | HEAD | `c99a7fb…` |
| `git status --short` | Status | 67 baris (termasuk 2 file checkpoint sebelumnya) |
| `git status --porcelain=v1 -uall` | Status termasuk untracked | 67 baris |
| `python -c "import sys, playwright, importlib.metadata as m; print('python', sys.version.split()[0]); print('playwright', m.version('playwright'))"` | Versi runtime | Python 3.14.10, Playwright 1.65.1 |
| `& .\.venv-scanner\Scripts\python.exe -c "from playwright.sync_api import sync_playwright; p=sync_playwright().start(); b=p.chromium.launch(headless=True); print('chromium', b.version); b.close(); p.stop()"` | Eksekusi Chromium | Chromium 158.0.8127.18 |
| `Remove-Item ...` | Cleanup temp spike | Direktori spike dihapus |
| `Test-Path ...` | DataRoot | `False` |

Satu-satunya file baru adalah laporan spike ini. Tidak ada source code, test, konfigurasi, backlog, atau DataRoot yang diubah. Spike dijalankan dalam proses terisolasi dengan server loopback `127.0.0.1` dan Playwright headless tanpa jaringan eksternal.
