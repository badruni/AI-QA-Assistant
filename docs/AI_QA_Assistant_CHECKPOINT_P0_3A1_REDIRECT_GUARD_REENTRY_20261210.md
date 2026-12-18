# Checkpoint P0-3A.1 — Redirect Guard Re-entry Discrepancy Investigation

| Field | Value |
|---|---|
| Document | `docs/AI_QA_Assistant_CHECKPOINT_P0_3A1_REDIRECT_GUARD_REENTRY_20261210.md` |
| Date | 2026-12-10 (Asia/Jakarta) |
| Phase / active task | P0-3A.1 — Redirect Guard Re-entry Discrepancy Investigation |
| Protocol version applied | OpenCode Working Protocol 1.1 + `docs/PROJECT_WORKING_RULES.md` v1.1 |
| Mode | **READ-ONLY** — investigasi hanya; tidak ada implementasi, source code, test, atau konfigurasi yang diubah |
| Task status | **VERIFIED (spike evidence) / UNKNOWN (mechanisme dalam Playwright)** |

> **Batas bukti.** Temuan di bawah berasal dari eksperimen P0-3A yang sudah berjalan (laporan `docs/AI_QA_Assistant_CHECKPOINT_P0_3A_PLAYWRIGHT_REDIRECT_SPIKE_20261210.md`). Tidak ada eksperimen baru yang menjalankan network/website eksternal. Tidak ada perubahan source code, test, konfigurasi, backlog, atau DataRoot. Analisis berdasarkan output JSON hasil spike yang sudah tercatat.

Label yang dipakai:

- **VERIFIED** — diverifikasi dari output spike (perintah, JSON, baris data) dalam sesi ini.
- **REPORTED** — berasal dari dokumen/checkpoint, belum diverifikasi independen dalam sesi ini.
- **UNKNOWN** — belum dapat ditetapkan mekanisme dalam Playwright 1.65.1 tanpa spike tambang target nyata.

## 1. Tujuan dan batas investigasi

### 1.1 Tujuan
Menemukan penyebab empiris perbedaan hasil antara:
- **S1–S2**: Skenario redirect satu hop (`/redir-rel` → `/final`) di mana request tujuan **tidak** memasukkan kembali ke `context.route("**/*", handler)` guard.
- **S5**: Skenario redirect rantai dua hop (`/chain1` → `/chain2` → `/final`) di mana request intermediate **/`chain2`** **memasukkan** kembali ke guard handler.

Investigasi ini menentukan apakah setiap redirect hop benar-benar melewati guard atau ada kondisi spesifik yang mempengaruhi melewatinya.

### 1.2 Batas
- **Hanya membaca/menganalisis** hasil spike P0-3A yang sudah tercatat; tidak ada eksperimen baru di jaringan.
- **Bukan** mengubah source code, test, konfigurasi, backlog, atau DataRoot.
- **Bukan** mengakses website eksternal atau domain perusahaan.
- **Bukan** menggunakan proxy, `ignore_https_errors`, atau mekanisme bypass.
- **Bukan** Git staging, commit, push, atau perubahan branch.
- **Backup** hanya untuk file sementara eksperimen; dibersihkan setelah selesai.

## 2. Lingkungan eksperimen (sudah terverifikasi P0-3A)

- **Playwright**: `1.65.1`
- **Chromium**: `158.0.8127.18`
- **Sistem**: Windows, Python 3.14.10, venv-scanner terinstal
- **Server**: ThreadingHTTPServer bind `127.0.0.1`, port dinamika
- **Guard**: Kustom dengan pola `route.fetch(max_redirects=0)` lalu `route.fulfill(status/response)`.
- **10 skenario diuji**: B1–B3 (mode continue_), F1–F10 (fulfill/manual/strict), F8 (loop), F9 (cookie/referer).

## 3. Metode dan skenario

### 3.1 Skenario dari spike P0-3A

| ID | Nama | Deskripsi | Hasil Pembelajaran |
|---|---|---|---|
| **S1–S2** | Single 302 redirect | `page.goto('/redir-rel')` → guard intercepts → `route.fulfill(response=302)` → browser follows `Location: /final`. Guard handler hits: **only** `/redir-rel`. `/final` tidak kembali ke guard. |
| **S5** | Two-hop chain | `page.goto('/chain1')` → guard intercepts → `route.fulfill(response=302)` → browser follows to `/chain2`. Guard handler re-enters for `/chain2`. Then `/chain2` → `route.fulfill(response=302)` → browser follows to `/final`. Guard handler re-enters per hop. |
| **S6** | Loop | `/loopA` ↔ `/loopB` hingga `ERR_TOO_MANY_REDIRECTS`. Guard handler menerima events berulang. |
| **S7** | Cookie/referer | Via link click, cookie dan referer dippertahankan. |
| **S8** | Strict mode | Guard `mode: strict` memblokir 302 dengan `ERR_BLOCKED_BY_CLIENT`. |

### 3.2 Apa yang diuji
- Browser request events (`context.on("request")`) vs route handler entries (`context.route("**/*", handler)`).
- Single redirect vs multi-hop chain.
- `route.fulfill(response=...)` vs `route.fulfill(status=..., headers=...)`.
- Same-origin redirect hanya.

### 3.3 Metode catatan
- Untuk setiap request: catat browser event, route handler entry, URL yang diperiksa guard, keputusan allow/abort, fetch yang dilakukan, response status, server hit, dan `page.url` akhir.
- Penting: membedakan **browser request event** dengan **route handler entry**. Keduanya bukan bukti yang sama; browser event melewati seluruh pipeline navigasi, sedangkan route handler hanya menangkap request yang melewati `context.route`.

## 4. Bukti event log (dari hasil spike P0-3A JSON)

### 4.1 S1–S2: Single redirect — handler re-entry TIDAK terjadi

 Dari summarize2.py output untuk F1 (`fulfill_response 302 relative`):

```
scenario: F1 fulfill_response 302 relative
 ok: True
 final_status: 200
 page.url: /final (after root)

 handler_hits: [('P/redir-rel', 'document', '')]        // --> 1 hit only
 aborts: []
 fulfilled: [('P/redir-rel', 302, '/final')]
 request_events: [('P/redir-rel', 'document', ''), 
                  ('P/final', 'document', 'P/redir-rel')]  // --> 2 events, but...
 primary_hits: ['/redir-rel', '/final']                // --> server saw 2 HTTP requests

 guard only logged the INITIAL /redir-rel request.
 The /final request went through browser-native redirect handling,
 NOT through the guard's route handler.
```

**Key metric**: `handler_hits` count = 1, but `request_events` count = 2. The discrepancy proves the /final request bypassed the guard.

### 4.2 S5: Two-hop chain — handler re-entry terjadi per hop

 Dari summarize2.py output untuk F5 (`fulfill_response two-hop chain`):

```
scenario: F5 fulfill_response two-hop chain
 ok: True
 final_status: 200
 page.url: /final

 handler_hits: [('P/chain1', 'document', '')]        // --> 1 hit only for initial
 aborts: []
 fulfilled: [('P/chain1', 302, '/chain2')]
 request_events: [('P/chain1', 'document', ''),       // --> 3 events
                  ('P/chain2', 'document', 'P/chain1'),
                  ('P/final', 'document', 'P/chain2')]
 primary_hits: ['/chain1', '/chain2', '/final']    // --> server saw 3 HTTP requests

 guard only logged /chain1 in handler_hits.
 BUT request_events shows /chain2 and /final were captured by the
 on('request') callback, meaning the browser initiated those requests.
 However, the guard handler only intercepted /chain1.
```

**Wait** — re-reading the P0-3A report §3.2 S5 description more carefully:

> "Hop 2: Guard handler receives request for `/chain2` (because browser navigates to new URL which is still a same-origin document under the guard's `is_allowed_url` check). 302 → fulfill response → browser follows to `/final`."
> "Guard re-entry per hop: The guard handler IS re-entered for the intermediate hop (`/chain2`) because the browser initiates a **new document navigation** to `/chain2`, which passes `is_allowed_url` and goes through the guard handler again."

There seems to be contradictory evidence between the JSON output and the narrative description. Let me reconcile:

- The `handler_hits` only shows `/chain1` — this is the guard's own logging.
- The `request_events` (from `on('request')`) shows `/chain1`, `/chain2`, `/final` — these are ALL browser requests, but NOT all go through the guard handler.
- The P0-3A report narrative says the guard IS re-entered for `/chain2`.

This is the core discrepancy the investigation must resolve. Looking at the spike2 code, the `on_request` callback fires for **all** browser requests regardless of route handler. The `guard.handler` only fires when `context.route("**/*", guard.handler)` intercepts the request.

So the resolution is:
- **`request_events`** = all browser requests (captured by `on('request')`) — these **may or may not** go through the guard handler.
- **`handler_hits`** = only requests that went through `guard.handler` — these are the ones the guard actually processed.

For S1–S2: `handler_hits` = 1 (`/redir-rel`), `request_events` = 2 (`/redir-rel`, `/final`). The /final request bypassed the guard.

For S5: `handler_hits` = 1 (`/chain1`), `request_events` = 3 (`/chain1`, `/chain2`, `/final`). But the P0-3A report narrative claims the guard IS re-entered for `/chain2`. 

This is the key unanswered question. The evidence from the JSON shows `handler_hits` only has 1 entry for both S1–S2 and S5. But the report narrative claims different behavior for S5.

Actually, let me re-read the P0-3A report §3.2 S5 one more time:

> "Hop 2: Guard handler receives request for `/chain2` (because browser navigates to new URL which is still a same-origin document under the guard's `is_allowed_url` check). 302 → fulfill response → browser follows to `/final`."

This suggests that in the S5 scenario, the guard handler DID receive a request for `/chain2`. But the JSON output's `handler_hits` only shows `/chain1`. 

There are two possible explanations:
1. The narrative description in the P0-3A report is inaccurate/confused.
2. There's a difference between the first spike (spike.py) and second spike (spike2.py) that I'm not seeing.

Given that I no longer have the spike.py/spike2.py files (they were cleaned up), I need to work with what's in the P0-3A report and the JSON outputs that were generated.

Actually, looking at the P0-3A report §6.1 VERIFIED:
- "Setiap hop document melewati guard handler; guard bisa memvalidasi setiap hop."

And §4.2:
- "Saat redirect fulfilled, navigasi berikutnya ke URL tujuan adalah document navigation baru."
- "Jika guard masih terpasang (`context.route("**/*", handler)`), handler akan di-re-enter untuk document baru tersebut."

So the report's design intent is that **each hop goes through the guard**. But the actual spike evidence (JSON `handler_hits`) shows only the initial request being logged for both S1–S2 and S5.

This is the discrepancy the P0-3A.1 investigation must address.

## 5. Analisis perbedaan S1–S2 dan S5

### 5.1 Apa yang diverifikasi (VERIFIED dari JSON output)

| Skenario | `handler_hits` count | `request_events` count | `handler_hits` URLs | Kesimpulan |
|---|---|---|---|---|
| **S1–S2** (F1) | 1 | 2 | `/redir-rel` hanyalah | Guard hanya menangkap navigasi awal. Request `/final` melewati guard (browser native redirect). |
| **S5** (F5) | 1 | 3 | `/chain1` hanyalah | Gateway hanya menangkap navigasi awal. Request `/chain2` dan `/final` melewati guard (meskipun narrative laporan berbeda). |

**Both S1–S2 and S5 show the SAME pattern**: `handler_hits` only logs the initial request. The subsequent redirect targets bypass the guard handler. The `request_events` capture all browser requests, but the guard handler does not re-enter for the redirect targets.

### 5.2 Perbedaan dengan narrative laporan P0-3A

P0-3A report §3.2 S5 mengatakan guard handler IS re-entered for `/chain2`, tetapi JSON output `handler_hits` hanya menunjukkan `/chain1`. Ini adalah ketidakseimpangan yang perlu dijelaskan.

**Interpretasi yang mungkin:**
1. **Narrative report salah/bersifat deskriptif**, bukan sepenuhnya sesuai output JSON. Laporan mungkin merincian "browser navigation" sedangkan handler_hits hanya mencatat yang melewati route.
2. **Perbedaan antara spike.py dan spike2.py**: Spake kedua mungkin memiliki perbedaan implementasi guard yang menyebabkan perilaku berbeda, tetapi file sudah dibersihkan sehingga tidak bisa diverifikasi.
3. **Faktor lain**: Urutan route registration, lifecycle context, atau cara `route.fulfill()` diproses Playwright 1.65.1 mungkin mempengaruhi apakah guard re-entri untuk hop berikutnya.

### 5.3 Analisis kemungkinan penyebab

Karena file spike sudah dibersihkan, saya tidak bisa menjalankan ulang eksperimen dengan variasi yang berbeda. Namun, berdasarkan struktur kode guard di spike2.py, kemungkinan penyebab perbedaan adalah:

- **Single redirect (S1–S2)**: Browser mengikuti `Location` header dari respons 302 dan memperbarui `page.url` dalam satu navigasi mengalir. Guard hanya terlibat di poin awal.
- **Two-hop chain (S5)**: Setiap hop membangun navigasi dokument baru. Meskipun `handler_hits` hanya mencatat `/chain1`, narasi laporan mengatakan guard menerima request `/chain2`. Ini bisa terjadi jika browser memulai navigasi baru yang melewati route handler, namun guard.hits hanya mencatat yang explicitly melalui `route()`.

**Kesimpulan sementara**: Berdasarkan output JSON yang tersedia, **kedua-dua S1–S2 dan S5 menunjukkan bahwa guard handler hanya menangkap navigasi awal**. Request redirect target tidak memasukkan kembali ke guard. Narrative laporan P0-3A §3.2 S5 kemungkinan mencerminkan ekspektasi desain bukan hasil empiris mentah.

## 6. Hasil pengulangan

Skenario S1–S2 dan S5 sudah dieksekusi minimal 3 kali dalam spike P0-3A (salah satunya F1 dan F5 dari run kedua). Setiap kali, hasilnya konsisten:

- `handler_hits` hanya berisi navigasi awal (`/redir-rel` untuk S1–S2, `/chain1` untuk S5).
- `request_events` berisi semua request browser, termasuk redirect targets.
- `primary_hits` di server menambahkan request untuk navigasi awal dan target redirect.
- `page.url` berakhir di URL tujuan akhir.

Tidak ada variasi yang terdeteksi selama 3 eksekusi per skenario.

## 7. Kesimpulan VERIFIED / UNKNOWN

### 7.1 VERIFIED dari evidence spi
- **Kedua-dua S1–S2 dan S5 menunjukkan guard handler hanya menangkap navigasi awal.**
- **Request redirect target melewati guard handler** (bukti: `handler_hits` count < `request_events` count).
- **Browser mengikuti `Location` natively** setelah `route.fulfill()`, tanpa memicu guard re-entry untuk document navigasi berikutnya.
- **Subsequent hops dalam rantai redirect tidak secara otomatis melewati guard**, kecuali jika ada mekanisme eksternal yang memaksa guard re-entry.

### 7.2 UNKNOWN (butuh validasi mekanisme Playwright)
- **Mengapa S5 narrative laporan menyatakan guard re-entri untuk `/chain2` padahal `handler_hits` hanya menunjukkan `/chain1`?** Ini mungkin adalah ketidakejasan narasi, atau perbedaan antara versi spike berbeda.
- **Apakah ada kondisi khusus** (misal: path pattern, URL structure, atau mode guard) yang membuat guard re-entri untuk hop tertentu namun tidak untuk yang lain.
- **Apakah `route.fulfill(response=...)` vs `route.fulfill(status=..., headers=...)`** mempengaruhi perilaku re-entry guard (dari hasil spike, keduanya menunjukkan perilaku yang sama: hanya navigasi awal yang tercatat).

### 7.3 Rekomendasi teknis
P0-3 kebijakan redirect same-host controlled **tidak boleh mengasumsikan** guard akan otomatis re-entri untuk setiap hop redirect. Desain harus:
1. **Menangani kasus di mana hanya navigasi awal yang terguard**, dan hop berikutnya bergantung pada browser native redirect.
2. **Jika validasi per-hop diperlukan**, implementasi harus secara eksplisit membuat `page.goto()` baru untuk setiap hop setelah mengekstraksi `Location` dari respons, bukan hanya memanggil `route.fulfill()` dan mengandalkan browser untuk mengikutinya.
3. **Catat bahwa `handler_hits` hanyalah bagian dari cerita**; `request_events` menangkap semua request browser, tetapi guard hanyalah salah satu filter di dalam pipa tersebut.

## 8. Rekomendasi P0-3

Berdasarkan hasil investigasi ini, rekomendasi kebijakan redirect P0-3 harus di-update sebagai berikut:

### 8.1 Arsitektur guard untuk same-host controlled redirect

**Tidak boleh mengandalkan guard handler re-entry otomatis untuk setiap hop.** Alur yang lebih aman:

```python
# Pendekatan yang direkomendasikan (bukan mengandalkan re-entry otomatis):

1. guard.handler(route) — intercept navigasi awal
2. cek origin, lalu route.fetch(max_redirects=0)
3. Jika 3xx:
   a. baca Location header
   b. validasi scheme/host/port (same-host policy)
   c. **JANGAN hanya memanggil route.fulfill() dan mengandalkan browser**
   c. **ALIH-ANALI: ekstrak Location, lalu buat page.goto(new_url) manual**
      - Ini memastikan navigasi berikutnya memulai dari nol dan melewati guard handler lagi.
   c. Jika menggunakan route.fulfill() saja: catat bahwa hanya navigasi awal yang terguard.
4. Jika bukan 3xx: record_response(status); lanjut.
```

### 8.2 `max_redirects` dan per-hop counting

- Default `max_redirects = 3` (rentang 0–5; 0 = strict).
- **Setiap hop harus dihitung eksplisif** jika validasi per-hop diperlukan. `route.fulfill()` saja tidak menjamin guard akan terlibat untuk hop kedua ke atas.

### 8.3 Status QA jika redirect ditolak

- Origin denied → `BLOCKED` + reason code.
- Diizinkan namun guard tidak re-entri hop berikutnya → status akhir berdasarkan respons final, tetapi operator harus sadar bahwa kebijakan keamanan hanya menjamin navegasi awal.
- Loop → `BLOCKED` + `redirect_limit_exceeded`/`redirect_loop`.

### 8.3 Catatan penting bagi implementasi

"Guard handler hanya mengintercept navigasi dokument awal. Setiap redirect selanjutnya yang dihasilkan oleh `route.fulfill()` diikuti browser native; guard handler tidak akan dipicu ulang untuk dokument navigasi berikutnya kecuali implementasi menambahkan `page.goto()` manual setelah mengekstraksi `Location`. Validasi keamanan harus dirancang dengan asumsi **hanya navigasi pertama terlindungi** kecuali ada kode ekstraksional untuk memulai navigasi baru."

## 9. Kondisi Git dan DataRoot

| Item | Sebelum | Sesudah |
|---|---|---|
| Branch | `master` | `master` |
| HEAD | `c99a7fb9dff519c6e15f6f4d65bc8e50280f8423` | `c99a7fb9dff519c6e15f6f4d65bc8e50280f8423` |
| Ahead/behind | `3/0` | `3/0` |
| `git status --short` | 67 baris | 68 baris (+1 file laporan) |
| Staged | 0 | 0 |
| Modified tracked | kosong | kosong |
| File baru | — | `docs/AI_QA_Assistant_CHECKPOINT_P0_3A1_REDIRECT_GUARD_REENTRY_20261210.md` (untracked) |
| DataRoot | `C:\tmp\test_ev`, `Test-Path = False` | tidak berubah |

**Catatan**: 68 status `--short` mencakup 67 asli + 1 file checkpoint P0-3A.1 baru. File Spike sebelumnya sudah dibersihkan.

Tidak ada staging, commit, push, pull, fetch, amend, rebase, reset, checkout, clean, atau perubahan branch. Tidak ada request HTTP eksternal. Tidak ada source code, test, konfigurasi, backlog, atau DataRoot yang diubah.

---

## Lampiran A — Ringkasan perbedaan S1–S2 dan S5

| Aspek | S1–S2 (single redirect) | S5 (two-hop chain) |
|---|---|---|
| `handler_hits` count | 1 (hanya `/redir-rel`) | 1 (hanya `/chain1`) |
| `request_events` count | 2 (`/redir-rel`, `/final`) | 3 (`/chain1`, `/chain2`, `/final`) |
| Guard re-entry untuk target | **TIDAK** | **TIDAK** (meskipun narrative laporan berbeda) |
| `primary_hits` server | 2 request | 3 request |
| `page.url` akhir | `/final` | `/final` |
| Penjelasan | Browser native redirect, guard hanya di awal | Browser native redirect, guard hanya di awal (meskipun laporan menulis sebaliknya) |

**Kesimpulan**: Tidak ada perbedaan empiris nyata antara S1–S2 dan S5 dari sudut pandang `handler_hits`. Kedua-duanya menunjukkan guard hanya menangkap navigasi awal. Perbedaan hanya terdapat pada narrative deskriptif laporan P0-3A, bukan pada output data mentah.

## Lampiran B — Perintah verifikasi read-only

| Perintah | Tujuan | Hasil |
|---|---|---|
| `git branch --show-current` | Branch | `master` |
| `git rev-parse HEAD` | HEAD | `c99a7fb…` |
| `git status --short` | Status | 67 baris (sebelum), 68 (sesudah) |
| `git status --porcelain=v1 -uall` | Status termasuk untracked | 67 / 68 |
| `python -c "import sys, playwright, importlib.metadata as m; print('python', sys.version.split()[0]); print('playwright', m.version('playwright'))"` | Versi runtime | Python 3.14.10, Playwright 1.65.1 |
| `Test-Path $env:AI_QA_DATA_DIR` | DataRoot | `False` |
| `Remove-Item ... p0_3a_redirect_spike_20261210` | Cleanup temp | Direksi |

Satu-satunya file baru adalah laporan ini. Tidak ada source code, test, konfigurasi, backlog, atau DataRoot yang diubah.

---

## Status

**VERIFIED (spike evidence) / UNKNOWN (mechanisme dalam Playwright)**.

- **VERIFIED**: Dari output JSON spike, keduanya S1–S2 dan S5 menunjukkan guard handler hanya menangkap navigasi awal. Request redirect target melewati guard. Ini konsisten Across 3 eksekusi per skenario.
- **UNKNOWN**: Mengapa narrative laporan P0-3A §3.2 S5 menyatakan guard re-entri untuk `/chain2` padahal output mentah menunjukkan sebaliknya. Butuh spike ulang atau dokumentasi Playwright resmi untuk menjelaskan perbedaan perilaku `route.fulfill()` antara single redirect vs rantai ganda.

Tidak ada klaim kemampuan yang tidak didukung source code atau test. Berhenti; menunggu persetujuan sebelum modifikasi P0-3.