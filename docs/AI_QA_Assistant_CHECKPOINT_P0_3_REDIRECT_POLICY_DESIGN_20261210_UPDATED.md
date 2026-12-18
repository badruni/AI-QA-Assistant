# Checkpoint P0-3 — Redirect Policy Design

| Field | Value |
|---|---|
| Document | `docs/AI_QA_Assistant_CHECKPOINT_P0_3_REDIRECT_POLICY_DESIGN_20261210.md` |
| Date | 2026-12-10 (Asia/Jakarta) |
| Phase / active task | P0-3 — Redirect Policy Design |
| Related checkpoints | P0-2 Cloudflare Compatibility Assessment; P0-1 Commit; F1 Logger Security Commit; 19C BL-02; 20A–20G BL-03; Addendum: n8n integration architecture direction |
| Protocol version applied | OpenCode Working Protocol 1.1 + `docs/PROJECT_WORKING_RULES.md` v1.1 |
| Mode | **READ-ONLY** — desain saja; tidak ada implementasi, konfigurasi, test, atau request eksternal |
| Task status | **VERIFIED (audit) / PROPOSED (desain) — PENDING USER APPROVAL** |

> **Batas bukti.** Temuan implementasi berasal dari pembacaan source code dan test di repository ini. Tidak ada request HTTP ke website eksternal, domain perusahaan, atau jaringan apa pun. Tidak ada perubahan source code, test, konfigurasi, backlog, dokumentasi historis, atau DataRoot. Rekomendasi di §5–§9 adalah **usulan desain**, bukan pekerjaan yang sudah diimplementasikan.

Label yang dipakai:

- **VERIFIED** — diperiksa langsung di sesi ini (file, baris, test, atau perintah).
- **REPORTED** — berasal dari dokumen/checkpoint/instruksi, belum diperiksa ulang secara independen.
- **UNKNOWN** — belum dapat ditetapkan; memerlukan spike, test, atau keputusan pengguna.

---

## 1. Tujuan dan batas audit

### 1.1 Tujuan

Menyusun kebijakan redirect yang aman untuk AI QA Assistant, dengan masalah utama:

- `PlaywrightRequestGuard` memakai `route.fetch(max_redirects=0)`.
- Semua respons `3xx` saat ini di-`abort`.
- Redirect lazim (HTTP → HTTPS, trailing slash, kanonik) berpotensi menghasilkan false `BLOCKED`.
- Origin pinning, otorisasi, rate limit, dan ambang 403 tidak boleh dikurangi.

### 1.2 Ruang lingkup

1. Audit implementasi saat ini pada `core/playwright_request_guard.py`, `core/request_safety.py`, `modules/frontend_scanner.py`, dan test terkait.
2. Perbandingan tiga opsi kebijakan: strict, same-host controlled, explicit origin allowlist.
3. Rekomendasi satu kebijakan utama beserta aturan origin, scheme, host, port, path, hop limit, validasi, rate limit, 403, dan status QA.
4. Daftar test yang diperlukan sebelum implementasi.
5. Keputusan yang masih membutuhkan persetujuan pengguna.

### 1.3 Di luar ruang lingkup / tidak dilakukan

- Tidak mengubah source code, test, konfigurasi, backlog, atau DataRoot.
- Tidak melakukan staging, commit, push, atau operasi Git destruktif.
- Tidak mengirim HTTP request ke website eksternal atau domain perusahaan.
- Tidak melakukan bypass Cloudflare, CAPTCHA, WAF, atau mekanisme keamanan lain.
- Tidak menguji versi Nginx tertentu.
- Tidak mengklaim kompatibilitas runtime yang belum diuji.

### 1.4 Acuan yang dibaca

| Dokumen | Peran | Status bukti |
|---|---|---|
| `AGENTS.md` | Entry point protokol | **VERIFIED** (diinjeksi sebagai instruksi workspace) |
| `docs/PROJECT_WORKING_RULES.md` (v1.1) | Batas kerja, keamanan, status | **VERIFIED** |
| `docs/OPENCODE_WORKING_PROTOCOL.md` (v1.1 ACTIVE) | Workflow, bukti, larangan | **VERIFIED** |
| `docs/AI_QA_Assistant_CHECKPOINT_P0_2_CLOUDFLARE_COMPATIBILITY_ASSESSMENT_20261210.md` | Temuan P0-2 | **VERIFIED** (dibaca ulang §5) |
| `docs/DEVELOPMENT_BACKLOG.md` | BL-03, BL-13 | **VERIFIED** |
| `docs/AI_QA_Assistant_CHECKPOINT_2026-11-20.md` | Peringatan historis: jangan ubah kebijakan redirect tanpa pengujian dan persetujuan | **REPORTED** |

---

## 2. Kondisi implementasi saat ini

### 2.1 Ringkasan guard

`PlaywrightRequestGuard` adalah satu-satunya lapisan yang mengatur request browser:

- Memasang `context.route("**/*", self._handle_route)` — `core/playwright_request_guard.py:65-70`.
- Menentukan origin dari `base_url` — `core/playwright_request_guard.py:16-33`.
- Membandingkan origin setiap request — `core/playwright_request_guard.py:59-63`.
- Mengambil respons dengan `route.fetch(max_redirects=0)` — `core/playwright_request_guard.py:111-113`.
- Meng-`abort` semua respons `300–399` — `core/playwright_request_guard.py:132-136`.

### 2.2 Bagaimana origin awal ditentukan

```python
# core/playwright_request_guard.py:35-54 (ringkas)
scheme = parsed.scheme.lower()
hostname = parsed.hostname
port = parsed.port
if port is None:
    port = 443 if scheme == "https" else 80
return scheme, hostname.lower(), port
```

- Origin = tuple `(scheme, hostname, effective_port)`.
- Hanya `http`/`https` yang diterima (`:43-44`).
- Userinfo (`username`/`password`) ditolak (`:46-47`).
- Port default 80/443 bila tidak eksplisit (`:51-52`).
- `is_allowed_url` mensyaratkan **tuple yang sama persis** dan tidak ada query sensitif (`:59-63`).
- Tidak ada konsep "origin tambahan", "subdomain", atau "parent domain".

### 2.3 Bagaimana header `Location` diproses

**Saat ini `Location` tidak dibaca sama sekali.**

- `route.fetch(max_redirects=0)` mengembalikan `APIResponse`.
- Guard hanya menyimpan `response.status_text` (`:113`).
- Guard tidak mengakses `response.headers`, tidak mengambil `Location`, dan tidak melakukan `urljoin`.
- Jika status `300–399`, guard langsung `_finish_route(route, "abort", "blockedbyclient")` (`:132-136`).
- Komentar kode menyatakan tujuannya: mencegah browser mengikuti `Location` di luar pengawasan route handler (`:132-133`).

### 2.4 Perilaku per skenario saat ini

| Skenario | Perilaku saat ini | Bukti |
|---|---|---|
| `http://site` → `https://site` | Request awal `http` diizinkan; respons 301/302 → **abort**; browser gagal navigasi → `BLOCKED` | `core/playwright_request_guard.py:94-96, 132-136`; `modules/frontend_scanner.py:608-616` |
| `https://site` → `http://site` | Sama: respons 3xx → **abort** | `core/playwright_request_guard.py:132-136` |
| `https://www.site` → `https://site` | 3xx → **abort**; host berbeda tidak pernah diminta | `core/playwright_request_guard.py:94-96, 132-136` |
| `https://site` → `https://site:8443` | 3xx → **abort**; port berbeda tidak pernah diminta | `core/playwright_request_guard.py:36-54, 132-136` |
| `/produk` → `/produk/` | 3xx → **abort**, padahal origin sama | `core/playwright_request_guard.py:132-136` |
| `/old` → `/new` (same origin) | 3xx → **abort**, padahal origin sama | `core/playwright_request_guard.py:132-136` |
| Redirect ke host lain | 3xx → **abort**; host tujuan **0 request** | `core/playwright_request_guard.py:132-136`; test `tests/test_homepage_inspection.py:362-389` |
| Redirect pada gambar | 3xx → **abort**; gambar menjadi `INCONCLUSIVE` | `modules/frontend_scanner.py:434-446`; P0-2 §5.2 |
| Redirect pada tautan internal | `api_context.get(max_redirects=0)`; 3xx → `INCONCLUSIVE` | `modules/frontend_scanner.py:738-741, 807-812` |
| Redirect pada eksekusi test | `page.goto` melalui guard; 3xx → `BLOCKED`/`PlaywrightError` | `core/test_execution_engine.py:300-326` |

### 2.5 Apakah redirect dapat melewati origin pinning?

**Tidak.** Ada dua lapis:

1. Request ke URL non-origin di-`abort` sebelum `route.fetch` (`:94-96`).
2. Respons 3xx di-`abort` sebelum browser dapat mengikuti `Location` (`:132-136`).

Karena `Location` tidak pernah dibaca dan browser tidak pernah menerima respons 3xx yang di-`fulfill`, tidak ada jalur yang membiarkan browser mengikuti redirect di luar guard.

### 2.6 Rate limit dan ambang 403 selama redirect

- `count_request = (resource_type == "document")` (`:98-102`).
- Hanya document yang memanggil `controller.acquire()` (`:104-109`).
- Setelah `route.fetch`, document memanggil `controller.record_response(response.status)` (`:125-130`).
- Jika `record_response` mencapai ambang 403, guard mem-`fulfill` respons 403 tersebut lalu berhenti (`:128-130`).
- **Saat ini tidak ada redirect yang diikuti**, sehingga tidak ada "hop" kedua yang perlu dihitung. Respons 3xx dicatat sebagai non-403 dan mereset counter 403.
- Sub-resource tidak mengonsumsi slot dan tidak dihitung untuk ambang 403 (`:98-102`).

### 2.7 Test yang mengunci perilaku saat ini

| Test | Yang dikunci | Bukti |
|---|---|---|
| `test_redirect_is_blocked` | 302 → `route.fetch(max_redirects=0)` lalu `route.abort("blockedbyclient")`; `fulfill` tidak dipanggil | `tests/test_playwright_request_guard.py:181-191` |
| `test_internal_request_passes_controller` | Request internal memanggil `acquire` tepat sekali, fetch `max_redirects=0`, lalu `fulfill` | `tests/test_playwright_request_guard.py:102-116` |
| `test_external_redirect_is_blocked` | Homepage redirect eksternal → `BLOCKED`; server eksternal menerima **0** request; tanpa screenshot | `tests/test_homepage_inspection.py:362-389` |
| `test_403_response_is_fulfilled_and_controller_stops` | 403 mencapai ambang → respons di-`fulfill`, controller berhenti | `tests/test_playwright_request_guard.py:133-152` |
| `test_request_after_403_limit_is_aborted` | Setelah ambang, request berikutnya di-`abort` tanpa fetch | `tests/test_playwright_request_guard.py:154-178` |

Implikasi: mengubah kebijakan redirect **wajib** memperbarui atau mempertahankan test-test ini secara sadar. Test `test_redirect_is_blocked` dan `test_external_redirect_is_blocked` tidak boleh dihapus tanpa pengganti yang setara.

### 2.8 Keterbatasan implementasi saat ini

1. **Tidak ada pembacaan `Location`.** Tidak ada validasi tujuan, tidak ada hop limit, tidak ada loop detection.
2. **Semua 3xx diperlakukan sama.** Termasuk 301/302/303/307/308 (redirect) dan 304 (not modified), yang semantiknya berbeda.
3. **Tidak ada status/message khusus redirect.** `BLOCKED` yang muncul berasal dari `PlaywrightError`, dengan pesan generik "gagal atau diblokir oleh mekanisme keamanan" (`modules/frontend_scanner.py:608-616`), sehingga sulit membedakan redirect policy dari WAF.
4. **Tautan memakai jalur berbeda** (`APIRequestContext`), sehingga kebijakan redirect harus diterapkan di dua tempat atau diekstrak menjadi helper bersama.
5. **Otorisasi bersifat single-origin.** `authorization.json` menyimpan satu `target_url`; tidak ada dukungan origin tambahan atau consent upgrade (`core/authorization_manager.py:127-217`).

---

## 3. Perbandingan tiga opsi

### 3.1 Definisi opsi

| Opsi | Ringkasan |
|---|---|
| **A. Strict** | Semua 3xx tetap diblokir. Operator wajib memasukkan URL final (https, host kanonik, tanpa redirect). |
| **B. Same-host controlled** | Redirect hanya boleh ke hostname yang sama; HTTP → HTTPS dapat diizinkan dengan validasi ketat; hop dibatasi; semua request tetap melalui guard. |
| **C. Explicit origin allowlist** | Origin tambahan (host/port/scheme berbeda) hanya boleh jika disetujui eksplisit per proyek; tidak ada inferensi domain induk. |

### 3.2 Matriks perbandingan

| Kriteria | A. Strict | B. Same-host controlled | C. Explicit allowlist |
|---|---|---|---|
| Keamanan | **Tertinggi** — tidak ada request baru, tidak ada perluasan origin | **Tinggi** — perluasan terbatas pada host yang sama; perlu gating otorisasi | **Sedang** — bergantung pada kualitas allowlist dan approval |
| Kompatibilitas Nginx | **Rendah** — http→https, trailing slash, kanonik → false `BLOCKED` | **Tinggi** — menyelesaikan http→https dan trailing slash same-host; tidak menyelesaikan www→non-www | **Tertinggi** — dapat menyelesaikan www, CDN, API origin terpisah |
| Risiko SSRF / origin tidak diotorisasi | **Nol tambahan** | **Rendah** — hostname harus sama; port default; tidak ada parent-domain inference | **Sedang** — allowlist eksplisit dapat mencakup origin internal bila salah konfigurasi |
| Kompleksitas implementasi | **Nol** | **Sedang** — parsing `Location`, hop limit, loop detection, origin set, test | **Sedang–tinggi** — schema otorisasi, UI/CLI approval, persistensi, migrasi |
| Dampak terhadap scanner/QA | Operator harus tahu URL final; false negative tetap ada | False `BLOCKED` berkurang; status final lebih akurat | Kompatibilitas terbaik; membutuhkan disiplin operator dan audit |
| Perubahan test | Tidak ada | Perlu test baru + update test strict | Perlu test baru + test otorisasi/allowlist |

### 3.3 Analisis per opsi

#### Opsi A — Strict

Kelebihan:

- Mempertahankan perilaku yang sudah diaudit dan diuji.
- Tidak menambah permukaan serangan.
- Tidak memerlukan perubahan schema otorisasi.

Kekurangan:

- Target Nginx/Cloudflare yang mengandalkan redirect akan terus menghasilkan false `BLOCKED`.
- Operator harus mengetahui URL final secara manual; kesalahan konfigurasi mudah terjadi.
- Tidak menyelesaikan masalah utama P0-2.

Kesimpulan: aman, tetapi tidak memenuhi tujuan kompatibilitas. Layak dipertahankan sebagai **default sementara** sampai kebijakan baru disetujui.

#### Opsi B — Same-host controlled

Kelebihan:

- Menyelesaikan redirect same-host yang paling lazim: http→https, trailing slash, path kanonik.
- Origin pinning tetap kuat: hostname harus sama persis; tidak ada parent-domain inference.
- Dapat digated oleh otorisasi: hanya origin yang diotorisasi yang boleh diikuti.
- Dampak QA positif: false `BLOCKED` berkurang, `final_url` dan status akhir lebih akurat.

Kekurangan:

- Tidak menyelesaikan www→non-www atau CDN/API origin terpisah.
- Memerlukan perubahan guard, helper kebijakan, test, dan kemungkinan schema otorisasi untuk consent upgrade.
- Perlu spike untuk memastikan browser benar-benar mengikuti 3xx yang di-`fulfill` dan memperbarui `page.url`.

Kesimpulan: **rekomendasi utama**, dengan default strict dan opt-in per proyek.

#### Opsi C — Explicit origin allowlist

Kelebihan:

- Menyelesaikan www→non-www, CDN, dan API origin terpisah bila disetujui.
- Tetap eksplisit: tidak ada wildcard, tidak ada inferensi domain induk.
- Dapat menjadi mekanisme yang sama untuk aset dan API, bukan hanya redirect.

Kekurangan:

- Menambah kompleksitas otorisasi dan audit.
- Allowlist yang salah dapat membuka origin internal (SSRF) atau origin yang tidak diotorisasi.
- Memerlukan UI/CLI approval, schema migration, dan test yang ekstensif.

Kesimpulan: **jangan diaktifkan pada fase pertama**. Rancang sebagai ekstensi opt-in setelah Opsi B stabil.

### 3.4 Kesimpulan perbandingan

- **A** terlalu ketat untuk target Nginx/Cloudflare nyata.
- **B** memberi keseimbangan terbaik antara keamanan dan kompatibilitas.
- **C** diperlukan untuk kasus www/CDN/API, tetapi risikonya lebih tinggi dan sebaiknya ditunda.

Rekomendasi: **Opsi B sebagai kebijakan default yang opt-in, dengan Opsi C sebagai ekstensi eksplisit di fase berikutnya.**

---

## 4. Analisis risiko keamanan

| ID | Risiko | Skenario | Dampak | Mitigasi yang diusulkan |
|---|---|---|---|---|
| R-1 | Redirect ke origin tidak diotorisasi | `Location: https://evil.com` | Request ke host asing; pelanggaran scope | Tolak kecuali origin ada di authorized origin set; tidak ada parent-domain inference |
| R-2 | Open redirect same-host | `Location: /admin` pada host yang diotorisasi | Scanner mengakses path lain di host yang sama | Tetap dalam origin yang diotorisasi; scanner read-only; path bukan batas otorisasi |
| R-3 | SSRF via hostname internal | `Location: http://127.0.0.1` atau `http://metadata.internal` | Akses layanan internal | Hostname harus sama dengan origin yang diotorisasi; IP literal host berbeda ditolak |
| R-4 | DNS rebinding | Hostname sah resolve ke IP internal setelah otorisasi | Akses internal | **Pre-existing**; origin pinning tidak menyelesaikan ini. Catat sebagai risiko terpisah; pertimbangkan egress/IP pinning di masa depan |
| R-5 | HTTPS → HTTP downgrade | `Location: http://site` | Koneksi tidak terenkripsi; data terekspos | Tolak downgrade; hanya izinkan http→https |
| R-6 | Port change | `Location: https://site:8443` | Origin berbeda; potensi layanan lain | Tolak kecuali port default scheme atau port eksplisit diizinkan |
| R-7 | Userinfo pada URL | `Location: https://site@evil.com` | Hostname menjadi `evil.com`; kebingungan parsing | Tolak userinfo; validasi `parsed.username`/`password` |
| R-8 | Protocol-relative URL | `Location: //evil.com` | Resolve ke `https://evil.com` | `urljoin` lalu validasi hostname; tolak bila berbeda |
| R-9 | Sensitive query di Location | `Location: https://site/?token=...` | Token masuk ke URL/request | Tolak bila `has_sensitive_url_query` true |
| R-10 | Redirect loop | A → B → A | Request berulang; rate limit habis | Loop detection + hop limit |
| R-11 | Hop limit bypass | Rantai panjang | Banyak request; potensi abuse | Batas default 3 (0–5); hitung per chain |
| R-12 | 403 threshold bypass | Redirect chain menyembunyikan 403 | Scanner tidak berhenti | Setiap hop document memanggil `record_response`; 403 menambah counter |
| R-13 | Rate limit bypass | Banyak hop dalam satu navigasi | Melebihi batas request | Setiap hop document memanggil `acquire()` |
| R-14 | Authorization mismatch | Base URL http, redirect ke https, otorisasi hanya http | Request ke origin yang tidak tercakup otorisasi | Upgrade https hanya jika otorisasi eksplisit mencakup https (consent flag/origin tambahan) |
| R-15 | Status confusion | Redirect ditolak tetapi dilaporkan sebagai bug website | False Finding | Status `BLOCKED` + reason code; tidak membuat Finding |
| R-16 | Log leakage | Location mengandung token/cookie | Secret di log/report | Sanitasi URL (`sanitize_url`) dan redaksi report |
| R-17 | Control character injection | `Location` mengandung `\r\n` | Header injection/parsing aneh | Tolak control char dan URL tidak valid |

Catatan penting:

- **R-4 (DNS rebinding) adalah risiko yang sudah ada** dan tidak diperburuk oleh kebijakan redirect. Origin pinning membandingkan hostname, bukan IP hasil resolusi. Menyelesaikannya memerlukan kontrol egress/IP pinning di luar scope P0-3.
- **R-14 adalah risiko utama desain.** Otorisasi saat ini menyimpan satu `target_url` dan `validate_authorization` membandingkannya persis (`core/authorization_manager.py:205-206`). Mengizinkan http→https tanpa memperluas otorisasi berarti request berjalan di origin yang tidak tercakup otorisasi. Karena itu upgrade harus **digated oleh consent eksplisit**, bukan otomatis.

---

## 5. Rekomendasi kebijakan

### 5.1 Ringkasan rekomendasi

**Rekomendasi utama: Opsi B — Same-host controlled redirect, sebagai kebijakan opt-in dengan default strict.**

Prinsip:

1. **Default tetap strict** (`max_redirects = 0`), sehingga perilaku dan test saat ini tidak berubah sampai operator mengaktifkan kebijakan per proyek.
2. **Origin set berasal dari otorisasi**, bukan hanya dari `base_url`.
3. **Tidak ada inferensi domain induk.** Hostname harus sama persis atau terdaftar eksplisit.
4. **HTTP → HTTPS hanya boleh jika diotorisasi** (consent flag atau origin https eksplisit).
5. **Setiap hop divalidasi sebelum request berikutnya**, dan tetap melewati rate limit + ambang 403.
6. **Opsi C disiapkan sebagai ekstensi opt-in** untuk www/CDN/API, tidak diaktifkan pada fase ini.

### 5.2 Definisi origin yang diizinkan

```text
EffectiveOrigin = (scheme, canonical_host, effective_port)

canonical_host:
  - lowercase
  - IDNA-normalized bila perlu
  - trailing dot dihapus
  - tidak boleh kosong, mengandung whitespace, atau control character

effective_port:
  - port eksplisit bila ada
  - 443 untuk https
  - 80 untuk http
```

Aturan:

- `AuthorizedOriginSet` awalnya berisi **satu** origin dari `target_url` otorisasi proyek.
- Origin tambahan hanya boleh masuk melalui salah satu mekanisme eksplisit:
  - `allow_https_upgrade = true` pada record otorisasi (hanya menambah origin https untuk hostname yang sama, port 443), atau
  - daftar `allowed_redirect_origins` berisi origin lengkap (`scheme://host:port`) yang disetujui operator.
- Tidak ada wildcard (`*.example.com`).
- Tidak ada suffix matching (`example.com` tidak otomatis mencakup `www.example.com`).
- Tidak ada parent-domain inference (`a.example.com` tidak otomatis mencakup `b.example.com`).
- Perbandingan dilakukan pada tuple lengkap, bukan string prefix.

### 5.3 Aturan redirect per kasus

| Kasus | Aturan | Contoh |
|---|---|---|
| Path berubah, origin sama | **Diizinkan** (dalam hop limit) | `https://site/old` → `https://site/new`; `/produk` → `/produk/` |
| HTTP → HTTPS, host sama | **Diizinkan hanya jika** `allow_https_upgrade=true` atau origin https eksplisit; port target 443 | `http://site` → `https://site` |
| HTTPS → HTTP | **Ditolak** | `https://site` → `http://site` |
| Hostname berbeda (www → non-www) | **Ditolak secara default**; boleh hanya jika origin target eksplisit di allowlist | `https://www.site` → `https://site` |
| Subdomain berbeda | **Ditolak**; tidak ada inferensi domain induk | `https://a.site` → `https://b.site` |
| Port berbeda | **Ditolak**, kecuali default mapping http:80 → https:443 saat upgrade, atau port eksplisit di allowlist | `https://site` → `https://site:8443` |
| Userinfo | **Ditolak** | `https://site@evil.com` |
| Protocol-relative | **Ditolak** bila hasil resolve berbeda origin | `//evil.com` |
| Query sensitif | **Ditolak** | `https://site/?token=...` |
| Skema non-HTTP(S) | **Ditolak** | `file://`, `javascript:`, `data:` |
| Fragment | Diabaikan untuk request; divalidasi originnya | `https://site/page#section` |
| 304 Not Modified | **Tidak diikuti**; bukan redirect navigasi | `304` |
| 300/305/306 | **Tidak diikuti secara default**; perlakukan sebagai respons non-final/`INCONCLUSIVE` | `300 Multiple Choices` |
| 301/302/303/307/308 | **Kandidat redirect**; validasi `Location` lalu putuskan | `302 Found` |
| 3xx tanpa `Location` | **Ditolak** sebagai redirect tidak valid; status `BLOCKED`/`INCONCLUSIVE` sesuai konteks | `302` tanpa header |

Catatan: 303 mengubah method menjadi GET; scanner hanya memakai GET, sehingga tidak ada perubahan method. 307/308 mempertahankan method; tetap aman untuk GET.

### 5.4 Batas maksimum redirect dan loop detection

- Default `max_redirects = 3`.
- Rentang yang disarankan: `0–5`; `0` berarti strict (Opsi A).
- Hitung hanya **document navigation** (request yang dilakukan scanner), bukan setiap sub-resource.
- Loop detection: simpan URL ternormalisasi dalam satu chain; jika URL tujuan sudah ada di set → tolak `redirect_loop`.
- Reset counter/set ketika respons document final bukan 3xx.
- Jika batas terlampaui → `BLOCKED` dengan reason `redirect_limit_exceeded`.
- Untuk sub-resource: validasi origin/scheme/port pada setiap hop; batas hop sub-resource dapat mengandalkan batas bawaan browser, atau ditambahkan nanti bila diperlukan.

### 5.5 Validasi setiap URL tujuan sebelum request berikutnya

Urutan yang diusulkan:

1. Ambil `Location` dari respons 3xx (lookup case-insensitive).
2. Tolak bila `Location` kosong atau mengandung control character.
3. Resolve relatif terhadap URL request saat ini dengan `urljoin`.
4. Parse dengan `urlsplit`; tolak bila gagal.
5. Validasi:
   - scheme `http`/`https`;
   - tidak ada username/password;
   - hostname tidak kosong dan merupakan host yang diizinkan;
   - effective port diizinkan;
   - tidak ada query sensitif (`has_sensitive_url_query`);
   - tidak ada fragmen yang membawa data sensitif (fragmen diabaikan untuk request).
6. Cek `EffectiveOrigin` terhadap `AuthorizedOriginSet`.
7. Cek hop count dan loop set.
8. Jika semua lolos: izinkan browser mengikuti redirect.
9. Jika gagal: `abort("blockedbyclient")`, catat reason, dan **jangan** melakukan request ke target.

**Cara mengikuti redirect yang disarankan:** `fulfill` respons 3xx (dengan header `Location`) agar browser mengikuti secara normal. Ini mempertahankan `page.url`, cookie, referer, dan semantik navigasi. Setiap request berikutnya tetap melewati `context.route` dan divalidasi ulang (defense in depth).

**Spike yang diperlukan (UNKNOWN):** pastikan `route.fulfill(response=redirect_response)` atau `route.fulfill(status=3xx, headers={"Location": ...})` benar-benar memicu browser mengikuti redirect dan memperbarui `page.url` pada Playwright 1.65.1. Jika tidak, gunakan `fulfill(status=..., headers=...)` eksplisit atau pendekatan lain yang tetap mempertahankan URL akhir.

**Jangan** menyelesaikan redirect dengan `route.fetch(url=target)` lalu `fulfill(final_response)` untuk document navigation, karena browser akan menganggap dokumen berada di URL awal; `page.url` dan resolusi link relatif menjadi salah. `route.fetch(url=...)` tersedia di Playwright 1.65.1 (**VERIFIED** dari signature terpasang), tetapi bukan pilihan utama untuk document navigation.

### 5.6 Perilaku jika redirect menuju origin di luar izin

- `abort("blockedbyclient")`.
- Tidak ada request ke target (dibuktikan dengan hit counter test server = 0).
- Catat reason terstruktur, misalnya:
  - `redirect_origin_denied`
  - `redirect_scheme_denied`
  - `redirect_port_denied`
  - `redirect_userinfo_denied`
  - `redirect_sensitive_query_denied`
  - `redirect_limit_exceeded`
  - `redirect_loop`
  - `redirect_missing_location`
- Tampilkan pesan yang menyebut kebijakan, bukan WAF: "Redirect ditolak oleh kebijakan origin (reason)."
- Jangan membuat Finding; ini masalah kebijakan/konfigurasi scanner, bukan bug website.

### 5.7 Penerapan rate limit dan ambang 403

- Setiap hop document:
  1. `controller.acquire()` sebelum `route.fetch`.
  2. `route.fetch(max_redirects=0)`.
  3. `controller.record_response(response.status)`.
- Jika `acquire()` melempar `RequestSafetyStop` → abort, tidak fetch.
- Jika `record_response()` mencapai ambang 403 → `fulfill` respons 403 (perilaku saat ini) lalu berhenti; hop berikutnya tidak diminta.
- 429: tetap diklasifikasikan `HTTP_RATE_LIMITED`; workflow berhenti karena status `ACCESS_RESTRICTED`. Apakah 429 juga harus menambah counter penghentian khusus adalah keputusan terpisah (D-7).
- Sub-resource: tetap tidak mengonsumsi slot dan tidak dihitung untuk ambang 403 (perilaku saat ini).
- Redirect yang ditolak tidak melakukan fetch target, sehingga tidak menambah slot untuk target; respons 3xx yang sudah diambil tetap tercatat.

### 5.8 Status QA yang tepat jika redirect ditolak

| Kondisi | Status yang diusulkan | Alasan |
|---|---|---|
| Redirect ditolak oleh kebijakan origin | `BLOCKED` + reason code | Tindakan operator/konfigurasi, bukan kegagalan website |
| Hop limit/loop | `BLOCKED` + `redirect_limit_exceeded`/`redirect_loop` | Konfigurasi atau loop server |
| Redirect diizinkan, target 200 | `PASSED` (final) | Navigasi berhasil |
| Redirect diizinkan, target 401/403/429/challenge | `ACCESS_RESTRICTED` | Pembatasan akses nyata |
| Redirect diizinkan, target 5xx | `FAILED` | Error server |
| Redirect diizinkan, target timeout | `TIMEOUT` | Batas waktu |
| Link internal, redirect ditolak | `INCONCLUSIVE` (link) | Tidak ada bukti konten rusak |
| Discovery/UAT, satu halaman `BLOCKED` | Halaman `BLOCKED`; overall `NEEDS_REVIEW` | Perlu tinjauan operator |
| Unified workflow, salah satu stage `BLOCKED` | Overall `BLOCKED` (mengikuti `_make_result`) | Konsisten dengan presedens status |

Catatan: penambahan `ResultStatus.REDIRECT_REJECTED` adalah opsi, tetapi akan memperluas enum dan memengaruhi report/test. Untuk fase pertama, `BLOCKED` + reason code lebih minimal dan cukup jelas.

### 5.9 Integrasi dengan komponen lain

| Komponen | Perubahan yang diperlukan |
|---|---|
| `core/playwright_request_guard.py` | Terima policy/origin set; baca `Location`; validasi hop; hitung redirect; reason code; tetap `acquire`/`record_response` per hop |
| `core/redirect_policy.py` (baru, diusulkan) | Helper murni: canonicalize origin, validate target, hop/loop, reason code; dapat diuji tanpa network |
| `core/authorization_manager.py` | Schema extension untuk `allow_https_upgrade` dan/atau `allowed_redirect_origins`; validasi exact origin; migrasi schema |
| `modules/frontend_scanner.py` | Gunakan reason code pada `BLOCKED`; tampilkan requested/final URL; link inspector memakai helper yang sama |
| `core/test_execution_engine.py` | Navigasi memakai guard yang sama; status akhir berdasarkan respons final |
| `core/report_manager.py` | Tampilkan reason code; sanitasi URL; jangan masukkan `Location` mentah yang mengandung token |
| `config/project_template.json` | `redirect.mode`, `redirect.max_redirects` (non-security); origin otorisasi tetap di record otorisasi |
| Test | Test baru untuk setiap aturan; pertahankan test strict; update test redirect lama secara sadar |

### 5.10 Default dan rollout

1. **Fase 0 — Design approval.** Setujui D-1 sampai D-10 (§8).
2. **Fase 1 — Helper + test murni.** Buat `core/redirect_policy.py` dan test unit tanpa network; default strict.
3. **Fase 2 — Guard opt-in.** Implementasikan mode `same_host`; default tetap `strict`; test guard dengan mock route.
4. **Fase 3 — Integrasi scanner.** Terapkan reason code dan status; test homepage/link/execute.
5. **Fase 4 — Authorization consent.** Tambahkan `allow_https_upgrade`/allowlist dengan schema migration dan audit.
6. **Fase 5 — Runtime verification.** Uji pada target berizin (BL-13) untuk http→https, trailing slash, www, 403/challenge, timeout.
7. **Fase 6 — Opsi C.** Aktifkan allowlist eksplisit hanya setelah B stabil dan disetujui.

---

## 6. Contoh skenario redirect dan hasil yang diharapkan

Asumsi:

- Origin otorisasi awal: `https://example.com:443`.
- `max_redirects = 3`.
- Mode `same_host`.
- `allow_https_upgrade` dan `allowed_redirect_origins` sesuai kolom "Prasyarat".

| # | Base/otorisasi | Redirect | Prasyarat | Hasil yang diharapkan | Request ke target? |
|---:|---|---|---|---|---|
| 1 | `https://example.com` | `/old` → `/new` | — | Diizinkan; final 200 → `PASSED`; `final_url=/new` | Ya (same origin) |
| 2 | `https://example.com` | `/produk` → `/produk/` | — | Diizinkan; final 200 → `PASSED` | Ya (same origin) |
| 3 | `http://example.com` | → `https://example.com` | `allow_https_upgrade=true` atau https origin eksplisit | Diizinkan; final 200 → `PASSED`; origin https dipromosikan untuk sub-resource | Ya (https) |
| 4 | `http://example.com` | → `https://example.com` | `allow_https_upgrade=false` | Ditolak → `BLOCKED` + `redirect_scheme_denied` | **Tidak** |
| 5 | `https://example.com` | → `http://example.com` | — | Ditolak (downgrade) → `BLOCKED` + `redirect_scheme_denied` | **Tidak** |
| 6 | `https://www.example.com` | → `https://example.com` | — | Ditolak (host berbeda) → `BLOCKED` + `redirect_origin_denied` | **Tidak** |
| 7 | `https://www.example.com` | → `https://example.com` | `https://example.com:443` ada di allowlist | Diizinkan; final 200 → `PASSED` | Ya (allowlist) |
| 8 | `https://example.com` | → `https://example.com:8443` | — | Ditolak (port berbeda) → `BLOCKED` + `redirect_port_denied` | **Tidak** |
| 9 | `https://example.com` | → `https://example.com:8443` | `https://example.com:8443` ada di allowlist | Diizinkan; final 200 → `PASSED` | Ya (allowlist) |
| 10 | `https://example.com` | → `https://evil.com` | — | Ditolak → `BLOCKED` + `redirect_origin_denied` | **Tidak** |
| 11 | `https://a.example.com` | → `https://b.example.com` | — | Ditolak (tidak ada parent-domain inference) → `BLOCKED` | **Tidak** |
| 12 | `https://example.com` | → `//evil.com` | — | Ditolak setelah resolve → `BLOCKED` + `redirect_origin_denied` | **Tidak** |
| 13 | `https://example.com` | → `https://example.com@evil.com` | — | Ditolak (userinfo/host evil.com) → `BLOCKED` + `redirect_userinfo_denied` | **Tidak** |
| 14 | `https://example.com` | → `https://example.com/?token=abc` | — | Ditolak (query sensitif) → `BLOCKED` + `redirect_sensitive_query_denied` | **Tidak** |
| 15 | `https://example.com` | Rantai 4 hop, `max=3` | — | 3 hop pertama diizinkan; hop ke-4 ditolak → `BLOCKED` + `redirect_limit_exceeded` | 3 request |
| 16 | `https://example.com` | A → B → A | — | Loop terdeteksi → `BLOCKED` + `redirect_loop` | 2 request (A, B); A kedua tidak diminta |
| 17 | `https://example.com` | → target 403 | — | Diizinkan; target 403 → `ACCESS_RESTRICTED`; counter 403 +1; jika ambang tercapai → berhenti | Ya |
| 18 | `https://example.com` | → target 429 | — | Diizinkan; target 429 → `ACCESS_RESTRICTED` (`HTTP_RATE_LIMITED`); workflow berhenti | Ya |
| 19 | `https://example.com` | → target 500 | — | Diizinkan; target 500 → `FAILED` | Ya |
| 20 | `https://example.com` | → target timeout | — | Diizinkan; target timeout → `TIMEOUT` | Ya (timeout) |
| 21 | `https://example.com` | → target Cloudflare challenge | — | Diizinkan; target challenge → `ACCESS_RESTRICTED` + `CLOUDFLARE_CHALLENGE`; tanpa bypass | Ya |
| 22 | `https://example.com` | Redirect eksternal (test lama) | — | `BLOCKED`; server eksternal 0 request; tanpa screenshot | **Tidak** |
| 23 | `https://example.com` | Link internal → `/new` | — | Diizinkan; klasifikasi final; 200 → `PASSED` | Ya |
| 24 | `https://example.com` | Link internal → `https://evil.com` | — | Tidak diikuti → `INCONCLUSIVE`; tidak ada request ke evil.com | **Tidak** |
| 25 | `https://example.com` | `execute_test_case` navigate → `/new` | — | Diizinkan; `page.goto` final 200 → step `passed` | Ya |
| 26 | `https://example.com` | `execute_test_case` navigate → evil.com | — | Ditolak → step `blocked`; tidak ada request ke evil.com | **Tidak** |

Catatan: nomor 15 dan 16 mengasumsikan chain dihitung per navigasi dan di-reset setelah respons final non-3xx. Implementasi harus memverifikasi asumsi ini dengan test.

---

## 7. Daftar test yang diperlukan sebelum implementasi

### 7.1 Test helper kebijakan (tanpa network)

| ID | Test | Ekspektasi |
|---|---|---|
| T-01 | `canonicalize_origin("https://EXAMPLE.com.")` | `("https", "example.com", 443)` |
| T-02 | `canonicalize_origin("http://example.com")` | `("http", "example.com", 80)` |
| T-03 | `canonicalize_origin("https://example.com:8443")` | `("https", "example.com", 8443)` |
| T-04 | Tolak scheme non-http(s) | `ValueError`/reason |
| T-05 | Tolak userinfo | reason `redirect_userinfo_denied` |
| T-06 | Tolak query sensitif | reason `redirect_sensitive_query_denied` |
| T-07 | Relative `Location` (`/new`) di-resolve | target same origin |
| T-08 | Protocol-relative `//evil.com` | ditolak |
| T-09 | Host suffix `example.com.evil.com` | ditolak |
| T-10 | Host `a.example.com` → `b.example.com` | ditolak (no parent-domain) |
| T-11 | http→https same host, upgrade false | ditolak |
| T-12 | http→https same host, upgrade true | diizinkan |
| T-13 | https→http | ditolak |
| T-14 | Port 8443 tanpa allowlist | ditolak |
| T-15 | Port 8443 dengan allowlist exact | diizinkan |
| T-16 | Trailing slash same origin | diizinkan |
| T-17 | Hop count 3/4 | 3 diizinkan, 4 ditolak |
| T-18 | Loop A→B→A | ditolak `redirect_loop` |
| T-19 | 304 | bukan redirect navigasi |
| T-20 | 3xx tanpa `Location` | ditolak `redirect_missing_location` |

### 7.2 Test guard (mock route)

| ID | Test | Ekspektasi |
|---|---|---|
| G-01 | Redirect same origin diizinkan | `fulfill` dipanggil; target tidak di-`abort` |
| G-02 | Redirect eksternal ditolak | `abort("blockedbyclient")`; `fetch` target tidak dipanggil |
| G-03 | http→https dengan consent | redirect diizinkan; https origin ditambahkan ke set |
| G-04 | http→https tanpa consent | abort; reason `redirect_scheme_denied` |
| G-05 | Perubahan port | abort; reason `redirect_port_denied` |
| G-06 | Sensitive query | abort; reason `redirect_sensitive_query_denied` |
| G-07 | Hop limit | abort pada hop N+1; reason `redirect_limit_exceeded` |
| G-08 | Loop | abort; reason `redirect_loop` |
| G-09 | 403 di hop kedua | `record_response(403)` dipanggil; counter naik; jika ambang tercapai berhenti |
| G-10 | `acquire()` per hop | jumlah pemanggilan = jumlah hop document |
| G-11 | `acquire()` gagal di hop kedua | abort; hop berikutnya tidak diminta |
| G-12 | `record_response` melempar `RequestSafetyStop` | respons di-`fulfill`; hop berikutnya tidak diminta |
| G-13 | Sub-resource redirect same origin | diizinkan tanpa slot |
| G-14 | Sub-resource redirect cross-origin | abort |
| G-15 | Shutdown saat redirect | tidak melempar exception |
| G-16 | `Location` case-insensitive | header ditemukan |
| G-17 | `Location` dengan control char | ditolak |
| G-18 | `route.fetch` error | abort satu kali; tidak retry |

### 7.3 Test integrasi scanner

| ID | Test | Ekspektasi |
|---|---|---|
| S-01 | Homepage http→https dengan consent | `PASSED`; `final_url` https; screenshot ada |
| S-02 | Homepage http→https tanpa consent | `BLOCKED`; reason scheme; screenshot tidak ada |
| S-03 | Homepage trailing slash | `PASSED`; `final_url` sesuai |
| S-04 | Homepage redirect eksternal | `BLOCKED`; server eksternal 0 request; screenshot tidak ada (regression test lama) |
| S-05 | Homepage redirect ke 403 | `ACCESS_RESTRICTED`; counter 403 naik |
| S-06 | Homepage redirect ke 500 | `FAILED` |
| S-07 | Homepage redirect ke timeout | `TIMEOUT` |
| S-08 | Homepage redirect ke challenge | `ACCESS_RESTRICTED` + klasifikasi Cloudflare |
| S-09 | Link internal redirect same origin | final status sesuai (200/403/5xx) |
| S-10 | Link internal redirect eksternal | `INCONCLUSIVE`; tidak ada request ke target |
| S-11 | Discovery redirect same origin | `PASSED`; `final_url` benar; link relatif benar |
| S-12 | Discovery redirect eksternal | halaman `BLOCKED`; overall `NEEDS_REVIEW` |
| S-13 | Generic UAT redirect same origin | `PASSED`; DOM diperiksa pada halaman final |
| S-14 | Authentication redirect same origin | sinyal login dibaca dari halaman final |
| S-15 | `execute_test_case` navigate redirect same origin | step `passed`; status final |
| S-16 | `execute_test_case` navigate redirect eksternal | step `blocked` |
| S-17 | Redirect ditolak tidak membuat Finding | `findings == ()` |
| S-18 | Report menampilkan reason code | reason ada; tidak ada secret/Location mentah |
| S-19 | Rate limit antar-hop | fake clock; total request sesuai batas |
| S-20 | 403 threshold antar-hop | berhenti tepat pada ambang; hop berikutnya tidak diminta |

### 7.4 Regression yang harus tetap lulus

| Test | Alasan |
|---|---|
| `tests/test_playwright_request_guard.py` (19 test) | Perilaku guard dasar |
| `tests/test_request_safety.py` (9 test) | Rate limit dan ambang 403 |
| `tests/test_homepage_inspection.py` (7 test) | Homepage, WAF, 5xx, redirect eksternal |
| `tests/test_website_discovery.py` (25 test) | Discovery dan Cloudflare |
| `tests/test_generic_uat_inspection.py` (15 test) | UAT dan pembatasan |
| `tests/test_authentication_discovery.py` (14 test) | Authentication discovery |
| `tests/test_qa_workflow.py` (9 test) | Unified workflow |
| `tests/test_test_execution_engine.py` (35 test) | Eksekusi test |

Catatan: `test_redirect_is_blocked` dan `test_external_redirect_is_blocked` harus **dipertahankan** untuk mode strict. Test mode `same_host` adalah tambahan, bukan pengganti.

### 7.5 Spike yang diperlukan sebelum coding

| ID | Spike | Pertanyaan yang dijawab |
|---|---|---|
| SP-01 | `route.fulfill(response=302_response)` | Apakah browser mengikuti `Location` dan `page.url` menjadi URL final? |
| SP-02 | `route.fulfill(status=302, headers={"Location": ...})` | Apakah hasilnya sama dengan SP-01? |
| SP-03 | Cookie/referer pada redirect | Apakah cookie dan referer dipertahankan? |
| SP-04 | Redirect http→https | Apakah TLS dan origin promotion bekerja tanpa error? |
| SP-05 | Sub-resource redirect | Apakah aset same-origin tetap dimuat? |
| SP-06 | Rate limit per hop | Apakah setiap hop memanggil `acquire()` tepat sekali? |

---

## 8. Keputusan desain yang masih membutuhkan persetujuan pengguna

| ID | Keputusan | Rekomendasi | Dampak jika belum diputuskan |
|---|---|---|---|
| D-1 | Apakah Opsi B diadopsi sebagai kebijakan default? | Ya, opt-in dengan default strict | Implementasi tidak dapat dimulai |
| D-2 | Apakah http→https diizinkan? | Ya, hanya dengan consent otorisasi | Kasus utama P0-2 tidak terselesaikan |
| D-3 | Apakah consent upgrade disimpan di `authorization.json`? | Ya (`allow_https_upgrade` atau origin https eksplisit) | Tidak ada dasar otorisasi untuk origin https |
| D-4 | Berapa `max_redirects` default? | 3 (rentang 0–5) | Batas keamanan/kompatibilitas tidak jelas |
| D-5 | Apakah www→non-www diizinkan otomatis? | **Tidak**; hanya via allowlist eksplisit | Risiko perluasan origin tanpa approval |
| D-6 | Apakah perubahan port diizinkan? | Hanya default 80→443 saat upgrade; port lain via allowlist | Risiko SSRF/port scanning |
| D-7 | Apakah 429 menambah counter penghentian? | Pertahankan perilaku saat ini; evaluasi terpisah | Perilaku rate limit tidak konsisten |
| D-8 | Status untuk redirect ditolak: `BLOCKED` + reason vs enum baru? | `BLOCKED` + reason code pada fase 1 | Report/test enum berubah |
| D-9 | Apakah Opsi C diaktifkan sekarang? | Tidak; tunda sampai B stabil | Kompleksitas dan risiko meningkat |
| D-10 | Apakah link dan `execute_test_case` memakai kebijakan yang sama? | Ya, via helper bersama | Perilaku tidak konsisten antar-modul |
| D-11 | Apakah `redirect.mode`/`max_redirects` di project config atau authorization? | Mode/max di project config; origin di authorization | Batas keamanan tidak jelas |
| D-12 | Apakah DNS rebinding ditangani di P0-3? | Tidak; catat sebagai risiko terpisah | Risiko SSRF tetap ada (pre-existing) |

---

## 9. Kondisi Git dan DataRoot sebelum/sesudah

### 9.1 Sebelum audit desain

| Item | Nilai |
|---|---|
| Branch | `master` |
| HEAD | `c99a7fb9dff519c6e15f6f4d65bc8e50280f8423` |
| Upstream | `origin/master` |
| Ahead / behind | `3 / 0` |
| `git status --short` | 66 baris |
| `git status --porcelain=v1 -uall` | 66 baris |
| Staged | 0 |
| Modified tracked | kosong |
| DataRoot | `C:\tmp\test_ev`, `Test-Path = False` |

### 9.2 Sesudah audit desain

| Item | Nilai |
|---|---|
| Branch | `master` (tidak berubah) |
| HEAD | `c99a7fb9dff519c6e15f6f4d65bc8e50280f8423` (tidak berubah) |
| Upstream | `origin/master` |
| Ahead / behind | `3 / 0` (tidak berubah) |
| `git status --short` | 67 baris (66 + laporan ini) |
| `git status --porcelain=v1 -uall` | 67 baris |
| Staged | 0 |
| Modified tracked | kosong |
| File baru | `docs/AI_QA_Assistant_CHECKPOINT_P0_3_REDIRECT_POLICY_DESIGN_20261210.md` (untracked) |
| DataRoot | `C:\tmp\test_ev`, `Test-Path = False` (tidak berubah) |

Tidak ada commit, push, pull, fetch, staging, amend, rebase, reset, checkout, clean, atau perubahan branch. Tidak ada request HTTP eksternal.

### 9.3 Konfirmasi tidak ada perubahan proyek

| Kategori | Perubahan |
|---|---|
| Source code (`core/`, `modules/`, `agent.py`) | **Tidak ada** |
| Test (`tests/`) | **Tidak ada** |
| Konfigurasi (`config/`) | **Tidak ada** |
| Backlog (`docs/DEVELOPMENT_BACKLOG.md`) | **Tidak ada** |
| Dokumentasi historis | **Tidak ada** |
| DataRoot (`C:\tmp\test_ev`) | **Tidak ada** |
| `.gitignore` | **Tidak ada** |
| Git staging/commit/branch | **Tidak ada** |
| Satu-satunya file baru | Laporan ini (untracked) |

---

## Lampiran A — Ringkasan rekomendasi dan risiko utama

### Rekomendasi utama

**Adopsi Opsi B (same-host controlled redirect) sebagai kebijakan opt-in, dengan default strict.**

- Origin set berasal dari otorisasi, bukan hanya `base_url`.
- Hostname harus sama persis; tidak ada inferensi domain induk.
- http→https hanya dengan consent otorisasi; https→http selalu ditolak.
- Port default 80→443 saat upgrade; port lain hanya via allowlist eksplisit.
- Trailing slash/path same-origin diizinkan dalam hop limit.
- Default `max_redirects = 3` (0 = strict).
- Setiap hop melalui validasi, rate limit, dan ambang 403.
- Redirect ditolak → `BLOCKED` + reason code, bukan Finding.
- Opsi C (allowlist eksplisit) ditunda sampai B stabil.

### 3 risiko utama

1. **Authorization mismatch pada http→https** — jika upgrade tidak digated oleh otorisasi, request berjalan di origin yang tidak tercakup. Mitigasi: `allow_https_upgrade`/origin https eksplisit di `authorization.json`.
2. **SSRF/allowlist yang salah** — terutama jika Opsi C diaktifkan atau jika hostname internal dimasukkan. Mitigasi: exact origin, tanpa wildcard, tanpa parent-domain, approval eksplisit, dan validasi setiap hop.
3. **False `BLOCKED` berkurang tetapi tidak hilang** — www→non-www dan CDN/API origin tetap ditolak sampai Opsi C diaktifkan. Mitigasi: dokumentasikan batas ini dan gunakan URL kanonik yang diotorisasi.

### Ringkasan status bukti

| Kategori | Isi |
|---|---|
| **VERIFIED** | Perilaku `PlaywrightRequestGuard` (`core/playwright_request_guard.py`), `RequestSafetyController`, test redirect/guard, signature `Route.fetch` Playwright 1.65.1, kondisi Git/DataRoot |
| **REPORTED** | Temuan P0-2, peringatan historis 2026-11-20, konteks BL-03/BL-13 |
| **UNKNOWN** | Apakah `route.fulfill` 3xx memicu browser follow dan update `page.url`; perilaku runtime Cloudflare/Nginx nyata; dampak DNS rebinding; effort migrasi schema otorisasi |

---

## Lampiran B — Perintah verifikasi read-only

| Perintah | Tujuan | Hasil |
|---|---|---|
| `git branch --show-current` | Branch | `master` |
| `git rev-parse HEAD` | HEAD | `c99a7fb…` |
| `git rev-list --left-right --count HEAD...origin/master` | Ahead/behind | `3 / 0` |
| `git status --short` | Status | 66 (sebelum), 67 (sesudah) |
| `git status --porcelain=v1 -uall` | Status termasuk untracked | 66 / 67 |
| `git diff --cached --name-only` | Staged | 0 |
| `git diff --name-only` | Modified tracked | kosong |
| `rg` pencarian source | Bukti implementasi | Lihat §2–§5 |
| `python -c "inspect.signature(Route.fetch)"` | Dukungan `url`/`max_redirects` | Playwright 1.65.1, parameter `url` dan `max_redirects` tersedia |
| `Test-Path $env:AI_QA_DATA_DIR` | DataRoot | `False` |

Tidak ada perintah yang mengubah state repository atau DataRoot. Satu-satunya operasi tulis adalah pembuatan laporan ini.


---

## Addendum C — Arah arsitektur integrasi n8n (keputusan pengguna, 2026-12-10)

> Addendum ini ditambahkan setelah audit P0-3 selesai. Isinya mencatat keputusan arsitektur dan arah roadmap berdasarkan persetujuan pengguna. Ini **bukan** hasil audit source code, bukan bukti bahwa fondasi integrasi sudah tersedia, dan tidak mengubah status verifikasi P0-3.

### C.1 Prinsip arsitektur yang disepakati

**AI QA Assistant harus tetap menjadi aplikasi mandiri (standalone) dan tidak bergantung pada n8n untuk dijalankan.** n8n hanya bertindak sebagai orchestrator eksternal yang dapat memanggil kemampuan AI QA Assistant melalui antarmuka integrasi yang disediakan.

Konsekuensinya:

1. AI QA Assistant tetap dapat dijalankan secara mandiri melalui antarmuka/entry point lokal yang didukung aplikasi.
2. Ketika integrasi tersedia, workflow n8n dapat mengirim permintaan QA dan menerima status serta hasilnya.
3. Logika inti QA (otorisasi, scanning, inspection, test execution, evidence, dan report generation) tetap dimiliki dan dijalankan oleh AI QA Assistant.
4. n8n tidak menjadi dependency wajib untuk instalasi, startup, atau operasi standalone AI QA Assistant.
5. Gangguan atau tidak tersedianya n8n tidak boleh menghentikan penggunaan AI QA Assistant secara mandiri.
6. Integrasi tidak boleh memberi n8n akses langsung tanpa batas ke DataRoot, browser profile, cookie, token, atau kredensial klien.

### C.2 Gambaran tanggung jawab

```text
Mode standalone:
Operator -> AI QA Assistant -> QA execution engine -> Evidence / Report

Mode terintegrasi:
n8n workflow -> Integration interface -> AI QA Assistant
                                      -> Authorization
                                      -> QA execution engine
                                      -> Evidence / Report
                         <- Job status / structured result
```

n8n mengatur urutan workflow dan sistem eksternal (misalnya notifikasi atau distribusi hasil). AI QA Assistant tetap bertanggung jawab atas validasi otorisasi target, eksekusi QA, pengumpulan evidence, klasifikasi hasil, dan pembuatan laporan.

### C.3 Hal yang harus diperiksa dalam audit fondasi n8n

Audit berikutnya harus bersifat read-only terlebih dahulu dan memeriksa apakah arsitektur saat ini sudah memiliki:

- **Callable service layer:** fungsi inti dapat dipanggil tanpa bergantung pada menu interaktif `agent.py`.
- **Integration/API entry point:** antarmuka lokal/terkontrol untuk menerima permintaan dari proses eksternal.
- **Input contract:** skema permintaan QA yang tervalidasi dan konsisten.
- **Output contract:** hasil terstruktur yang memuat job/status, findings, referensi evidence, dan report.
- **Job lifecycle:** job ID, status, timeout, cancellation, dan penanganan kegagalan.
- **Execution isolation:** pemisahan data per client/project dan tidak membocorkan DataRoot.
- **Security boundary:** autentikasi pemanggil, validasi otorisasi target, pembatasan operasi read-only, serta sanitasi log.
- **Idempotency/concurrency:** pencegahan eksekusi ganda dan pengendalian beberapa job yang berjalan bersamaan.
- **Standalone independence:** aplikasi dapat berjalan dan menjalankan alur QA inti tanpa n8n terpasang atau aktif.

Status seluruh kemampuan di atas saat addendum ini dibuat: **UNKNOWN / belum diaudit**. Tidak boleh menyatakan pondasi n8n sudah ada sebelum source code dan test yang relevan diperiksa.

### C.4 Penempatan dalam roadmap

1. Selesaikan P0-3A (Playwright redirect behavior spike) dan tinjau hasilnya.
2. Lakukan audit read-only **n8n Integration Foundation Assessment** untuk memetakan kemampuan yang sudah ada, parsial, belum ada, dan perlu pengujian.
3. Berdasarkan hasil audit, susun desain service layer dan integration contract tanpa menjadikan n8n dependency wajib.
4. Prioritaskan stabilitas alur QA frontend end-to-end.
5. Implementasikan integrasi n8n setelah execution/service interface dan batas keamanannya siap.

Audit n8n tidak boleh mengalihkan atau mengubah scope P0-3A dan tidak boleh memulai implementasi integrasi sebelum hasil audit dan desain disetujui.

### C.5 Status keputusan

| Item | Status |
|---|---|
| AI QA Assistant tetap standalone | **DISETUJUI pengguna** |
| n8n sebagai orchestrator eksternal opsional | **DISETUJUI pengguna** |
| n8n bukan dependency untuk startup/operasi inti | **DISETUJUI pengguna** |
| Fondasi callable service/API saat ini sudah tersedia | **UNKNOWN — perlu audit** |
| Kontrak request/response dan job lifecycle sudah tersedia | **UNKNOWN — perlu audit** |
| Implementasi integrasi n8n | **BELUM DIMULAI** |

