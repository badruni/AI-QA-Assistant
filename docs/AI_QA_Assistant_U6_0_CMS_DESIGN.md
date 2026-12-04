# AI QA Assistant - U6.0 CMS Design & Target Readiness

**Tanggal:** 1 Desember 2026
**Status:** DESIGN ONLY - belum ada implementasi
**Target:** CMS Simple MyDreamZone lokal + integrasi CMS Inspection ke AI QA Assistant

> Dokumen ini adalah rancangan. Tidak ada source code yang diubah, tidak ada dependency baru, tidak ada CMS yang dibangun, dan tidak ada pengujian terhadap target eksternal. Implementasi U6.1 belum dimulai dan menunggu instruksi terpisah; keputusan yang tersisa pada Bagian 12 dapat diselesaikan sebelum fase terkait.

---

## 0. Ringkasan keputusan

1. CMS pertama adalah **CMS Simple MyDreamZone**, akan dibangun lokal, bukan CMS pihak ketiga. Status saat ini: **belum dibangun**.
2. CMS akan menjadi target uji yang nyata: login, session, role, konten, publish, dan data dummy dapat dikendalikan.
3. Frontend MyDreamZone yang sudah ada di `local_test_site/playground/` **tidak diubah pada U6.0**.
4. CMS ditetapkan berjalan sebagai proses terpisah di `127.0.0.1:8001`; frontend tetap di `127.0.0.1:8000` (D1).
5. Teknologi yang direkomendasikan: **Python 3.14 standard library + SQLite + server-rendered HTML + vanilla JS/CSS**, tanpa dependency baru.
6. Data CMS disimpan di luar repository, di bawah `AI_QA_DATA_DIR`, dan terisolasi dari data proyek klien.
7. Integrasi scanner tetap **read-only**: scope `cms_authenticate` + `cms_read`, login terkontrol, navigasi GET, inspeksi DOM, screenshot, evidence, finding, report. Tidak ada `cms_mutation`, publish/delete/role change pada U6 read-only.
8. Integrasi scanner memakai **feature flag default-off**; CMS tidak berjalan otomatis dan inspection CMS tidak aktif tanpa izin.
9. Referensi dokumen aktual sudah dibaca. Isinya menjadi acuan struktur, bukan bukti bahwa MyDreamZone memiliki fitur tersebut.
10. Tidak ada pekerjaan roadmap yang diklaim selesai. U6.1 dan tahap berikutnya masih rencana sampai diimplementasikan dan diuji.

---

## 1. Referensi yang digunakan

### 1.1 Dokumen yang berhasil dibaca

| Dokumen | Ukuran | Dibaca dengan | Isi aktual | Status |
|---|---:|---|---|---|
| `docs/Sample-UAT.docx` | 40.214 byte | `python-docx` | 58 paragraf, 6 tabel | VERIFIED |
| `docs/Sample-User_Guide_CMS.docx` | 25.949 byte | `python-docx` | 163 paragraf, 1 tabel | VERIFIED |

Kedua file **ada** di `docs/`. Pada assessment U6 sebelumnya keduanya tidak ditemukan; pada U6.0 keduanya tersedia dan sudah dibaca langsung. Isi di bawah berasal dari ekstraksi dokumen, bukan asumsi dari nama file.

### 1.2 Isi aktual `Sample-UAT.docx`

Struktur dokumen:

1. **Informasi Dokumen** - tabel proyek, aplikasi yang diuji, alamat website, versi, tanggal, aktor, lingkungan/versi aplikasi, nama penguji dan periode UAT.
2. **Pendahuluan** - tujuan pengujian, kriteria penerimaan, lingkup pengujian, ketentuan pelaksanaan.
3. **Skenario Pengujian** - setiap modul memiliki tabel test case sendiri.
4. **Catatan Pengujian** - ID test case, yang terjadi, catatan/kendala, foto atau tautan.
5. **Persetujuan Hasil Pengujian** - jumlah hasil, hasil akhir, catatan syarat, tanda tangan Penguji, Pendamping dari tim, dan Wakil pengguna.

Pola tabel yang harus dipertahankan:

| Bagian | Kolom |
|---|---|
| Ringkasan modul | Kode, Modul, Jumlah, Cakupan Fungsional |
| Test case | ID Test Case, Modul/Fitur, Skenario Pengujian, Langkah Pengujian, Data Uji, Hasil yang Diharapkan, Status |
| Catatan | ID Test Case, Yang Terjadi, Catatan atau Kendala, Foto atau Tautan |
| Persetujuan | Peran, Nama, Tanggal, Paraf atau Tanda Tangan |

Status yang dipakai: **Sesuai**, **Tidak sesuai**, **Belum bisa dicoba**, **Tidak berlaku**, dan hitungan **Belum dicoba**.

Contoh kode modul pada dokumen: `BRD` (Beranda, 7 test case) dan `LGN` (Login, 3 test case). Aktor: pengunjung tanpa login dan member terdaftar. Dokumen juga menekankan transaksi uji tanpa uang asli, akun/data/jadwal disiapkan sebelum UAT, serta bukti dicatat memakai ID test case.

Catatan penting: isi modul pada sample bersifat contoh untuk website lain (masalah kulit, perawatan kulit, booking, produk, dokter, dan seterusnya). Modul tersebut **tidak boleh** disalin mentah ke MyDreamZone. Yang diadopsi adalah struktur, kolom, status, alur bukti, dan pola sign-off.

### 1.3 Isi aktual `Sample-User_Guide_CMS.docx`

Struktur dokumen:

1. **Login**
   - Halaman login meminta email dan password.
   - Ikon mata pada kolom password untuk menampilkan/menyembunyikan kata sandi.
   - Tombol **MASUK** mengarahkan user ke Dashboard setelah login berhasil.
2. **Dashboard**
   - Halaman utama setelah login.
   - Navigasi utama di sisi kiri.
   - Kolom search di bagian atas.
   - Ringkasan jumlah **USERS**, **ROLES**, dan **PERMISSIONS**.
   - Ikon tema dan avatar user di kanan atas.
   - Fitur tema terang/gelap.
   - Fitur **Change Password**: Old Password, Password, Password Confirmation, tombol **SUBMIT**.
   - Fitur **Logout**: sesi berakhir dan user diarahkan ke Login.
3. **Page Management > Home**
   - Judul halaman, tombol **EDIT**, preview halaman.
   - Pengaturan SEO: thumbnail 500 x 500 px maksimal 1 MB, Title, Description, Keyword, tombol **UPDATE SEO**.
   - Konten halaman dengan tab bahasa **ID** dan **EN**.
   - Tombol **MANAGE MAIN BANNER**.
   - Daftar banner: Position, Desktop Image, Mobile Image, Title, Description, Link, Action (EDIT/DELETE), rows per page, dan navigasi halaman.
   - Tambah banner: Title, Description, Highlight, Link (optional), Position, gambar desktop dan mobile.
   - Spesifikasi gambar: desktop 1190 x 592 px, mobile 960 x 680 px, masing-masing maksimal 1 MB.
   - Tombol **SUBMIT** untuk menyimpan.
   - Hapus banner memakai pop-up konfirmasi **YES/CANCEL**.
4. **Ruang lingkup dokumen** menyebut login, navigasi menu, hak akses pengguna, penjelasan kolom/tombol, dan langkah penggunaan fitur. Nama menu dan tombol harus mengikuti tampilan aplikasi.
5. **Pernyataan penting** pada dokumen: data, angka, dan status pada gambar adalah contoh, bukan fakta konfigurasi klien.

Dokumen ini **tidak** memuat artikel, kategori, media library, menu management, settings situs, event, komentar, atau role matrix terperinci. Modul tambahan pada desain ini dijelaskan alasannya di Bagian 3 dan tidak dianggap sebagai fitur yang sudah ada.

### 1.4 Dokumen dan source lain yang diperiksa

| Sumber | Yang diperiksa | Status |
|---|---|---|
| `docs/MASTER_PROJECT_ROADMAP_ACCEPTANCE_CRITERIA.md` | Fase B (B1-B12), Fase D, keamanan CMS | VERIFIED |
| `docs/AI_QA_Assistant_CHECKPOINT_2026-11-25_UPDATED.md` | aturan Playground/CMS lokal, port, lifecycle | VERIFIED |
| `docs/AI_QA_Assistant_CHECKPOINT_2026-11-26_LIVING_QA_PLAYGROUND.md` | prinsip Living QA Playground, server | VERIFIED |
| `docs/AI_QA_Assistant_U6_CMS_INSPECTION_ASSESSMENT.md` | assessment sebelumnya, gap CMS | VERIFIED |
| `local_test_site/playground/` | frontend aktual | VERIFIED |
| `local_test_site/playground_server.py` | server frontend aktual | VERIFIED |
| `core/authorization_manager.py`, `core/playwright_request_guard.py`, `core/report_manager.py` | batas integrasi U6 | VERIFIED |
| `modules/documentation_generator.py` | ekspektasi `cms_exploration` | VERIFIED |

Tidak ada server yang dijalankan pada U6.0. Tidak ada browser E2E, tidak ada request ke target eksternal, dan tidak ada pembacaan data klien.

---

## 2. Arsitektur CMS lokal

### 2.1 Gambaran proses

```text
QA Engineer / AI QA Assistant
        |
        |  http://127.0.0.1:8000  (frontend MyDreamZone, statis)
        |  http://127.0.0.1:8001  (CMS Simple MyDreamZone, dinamis)
        v
+---------------------------+        +------------------------------+
| playground_server.py      |        | cms app (Python stdlib)      |
| static files              |        | session, RBAC, CRUD, API     |
| local_test_site/playground|        | SQLite + media storage       |
+---------------------------+        +------------------------------+
                                              |
                                              v
                              %AI_QA_DATA_DIR%/playground_cms/
                                cms.sqlite3
                                media/
                                backups/
```

Prinsip arsitektur:

1. **Dua proses, dua origin.** Frontend statis dan CMS dinamis dipisahkan. Ini memberi target multi-origin yang nyata untuk U6 dan mencegah CMS mengganggu frontend yang sudah berfungsi.
2. **Loopback only.** CMS bind ke `127.0.0.1`, bukan `0.0.0.0`. Tidak diekspos ke jaringan publik.
3. **Tidak auto-start.** CMS hanya berjalan saat dijalankan manual. AI QA Assistant tidak menyalakan CMS otomatis.
4. **Isolasi data CMS Playground.** Database, upload, dan backup CMS berada di `%AI_QA_DATA_DIR%/playground_cms/`. CMS tidak membaca atau menulis `projects/`, `reports/`, `evidence/`, atau `logs/` milik proyek klien. Sebaliknya, scanner tidak menulis ke database CMS.
5. **CMS adalah source of truth konten.** Frontend menerima konten publik lewat API read-only atau salinan JSON yang dihasilkan CMS.
6. **Read-only inspection terpisah dari CMS mutation.** Scanner memakai scope `cms_authenticate` + `cms_read`; tidak memakai endpoint CRUD, tidak submit form bisnis, dan tidak melakukan publish/delete/role change. Scanner hanya navigasi GET, membaca DOM, dan mengambil screenshot.
7. **Safety controls tetap berlaku.** Request Safety Controller, origin guard, authorization, dan stop-after-consecutive-403 tidak dilonggarkan untuk CMS.
8. **Feature flag default-off.** Integrasi scanner tidak aktif secara default dan tidak menyalakan CMS otomatis.

### 2.2 Port dan lifecycle

| Komponen | Default | Catatan |
|---|---|---|
| Frontend Playground | `127.0.0.1:8000` | `playground_server.py`, sudah ada |
| CMS Simple | `127.0.0.1:8001` | Proses baru, port dapat dikonfigurasi |
| CMS data | `%AI_QA_DATA_DIR%/playground_cms` | Di luar repo |
| CMS DB | `cms.sqlite3` | SQLite, WAL, foreign key ON |
| Media | `playground_cms/media/` | Tidak disajikan sebagai file statis langsung |
| Data proyek klien | `%AI_QA_DATA_DIR%/projects/` | Hanya scanner; CMS tidak boleh membaca/menulis |
| Batas isolasi | Direktori CMS dan proyek terpisah | Tidak ada path silang atau seed lintas dataset |

Catatan: `local_test_site/test_server.py` juga memakai port 8000. Jangan menjalankan `test_server.py`, `playground_server.py`, dan CMS secara bersamaan pada port yang sama. CMS memakai 8001 agar tidak bentrok.

CMS dan scanner boleh berbagi DataRoot, tetapi tidak boleh berbagi dataset. CMS hanya mengenal `playground_cms`; scanner hanya mengenal `projects/<project_id>`. Tidak ada operasi CMS yang boleh menyentuh data proyek klien, dan tidak ada report/evidence proyek yang boleh ditulis ke database CMS.

### 2.3 Alur request

**Login CMS**

```text
GET /login -> form
POST /login -> verifikasi password hash -> buat session -> Set-Cookie HttpOnly
GET /dashboard -> cek session + permission -> render
POST /logout -> revoke session -> hapus cookie -> redirect /login
```

**Konten publik**

```text
GET /api/public/pages/home
GET /api/public/articles?page=1
GET /api/public/banners?page=home
GET /api/public/menus?location=header
GET /api/public/settings
```

Hanya data berstatus `published` yang dikembalikan. Endpoint publik tidak menerima cookie, tidak menerima credential, dan tidak mengembalikan data user, email, session, atau audit.

**Publish**

```text
Editor membuat/mengubah konten (status draft)
-> validasi server
-> status published + published_at
-> API publik mengembalikan versi terbaru
-> frontend mengambil ulang data
```

### 2.4 Trust boundary

| Boundary | Aturan |
|---|---|
| Browser user -> CMS | Session cookie, CSRF untuk POST, RBAC server-side |
| CMS -> SQLite | Query parameterized, foreign key, transaksi |
| CMS -> media storage | Path di dalam data root, nama file digenerate server, validasi tipe/ukuran |
| Frontend -> CMS public API | GET saja, published-only, CORS exact origin allowlist tanpa wildcard, tanpa credential (D2) |
| AI QA Assistant -> CMS | `cms_authenticate` + `cms_read` dengan akun uji yang diotorisasi; tanpa mutasi |
| AI QA Assistant -> frontend | Scanner frontend yang sudah ada, tetap single-origin sampai guard multi-origin disetujui |

### 2.5 Scope otorisasi scanner

Scope scanner berbeda dari permission role CMS. Permission CMS mengatur manusia yang memakai UI CMS; scope scanner mengatur apa yang boleh dilakukan AI QA Assistant terhadap target.

| Scope | Arti | Boleh | Tidak boleh |
|---|---|---|---|
| `cms_authenticate` | Izin membuka sesi CMS dengan akun uji | Login/logout dan membentuk session | Membaca data bisnis tanpa `cms_read`; mengubah data |
| `cms_read` | Izin membaca halaman/daftar/form CMS | Navigasi GET, baca DOM, screenshot, inspeksi tabel/form | Submit, publish, delete, role change, upload |
| `cms_mutation` | Izin mengubah data CMS (tidak dipakai U6 read-only) | Create/edit/publish/delete pada fase terpisah | Tidak diberikan pada U6 read-only |

Aturan:

1. U6 read-only memerlukan **kedua** scope `cms_authenticate` dan `cms_read` pada target CMS yang sama.
2. `cms_authenticate` tanpa `cms_read` hanya boleh membuka sesi, bukan inspection.
3. `cms_read` tidak pernah mencakup `cms_mutation`.
4. `cms_mutation` hanya untuk fase U6.8 dengan persetujuan eksplisit, data dummy lokal, dan non-produksi.
5. Scope dicek di sisi AI QA Assistant sebelum login/navigasi, bukan hanya di UI.
6. Jika scope tidak lengkap, inspection berhenti dengan status BLOCKED dan alasan yang aman.

---

## 3. Modul dan fitur CMS

### 3.1 Modul inti yang diusulkan

| Modul | Fitur | Dasar | Prioritas |
|---|---|---|---|
| Login dan session | Login email/password, show/hide password, logout, change password, session expiry, redirect setelah login | User Guide CMS bagian Login dan Dashboard | Wajib |
| Dashboard | Ringkasan USERS, ROLES, PERMISSIONS, jumlah konten, navigasi kiri, search, tema terang/gelap, avatar | User Guide CMS bagian Dashboard | Wajib |
| Users, roles, permissions | Daftar user, tambah/edit/nonaktifkan, assign role, matrix permission, proteksi admin terakhir | Dashboard menyebut USERS/ROLES/PERMISSIONS dan "hak akses pengguna"; roadmap B7 | Wajib |
| Page management | Daftar halaman, edit judul, konten ID/EN, SEO (thumbnail, title, description, keyword), preview, draft/publish | User Guide CMS bagian Page Management > Home | Wajib |
| Banner management | Daftar banner, add/edit/delete, position, highlight, link, desktop/mobile image, pagination, konfirmasi hapus | User Guide CMS bagian Main Banner Home | Wajib |
| Media library | Upload, validasi tipe/ukuran, preview, alt text, daftar media, hapus hanya jika tidak dipakai | User Guide CMS (upload gambar banner/thumbnail); roadmap B5 | Wajib |
| Articles dan categories | CRUD artikel, slug, kategori, cover, excerpt, body ID/EN, draft/publish/archive, author | UAT sample modul Artikel; roadmap B3 | Wajib |
| Menu management | Menu header/footer, label ID/EN, URL, parent, position, status | Frontend memiliki navigasi; User Guide menyebut navigasi menu; roadmap B10 | Wajib (minimal) |
| Settings | Nama situs, default locale, default theme, SEO default, kontak/sosial, batas upload | User Guide (tema, identitas situs); roadmap B8 | Wajib (minimal) |
| Audit log | Mencatat login, logout, create/update/publish/delete, perubahan role | Kebutuhan keamanan dan QA; tidak harus punya UI penuh | Wajib (backend) |

**Status D4:** daftar modul pada 3.1 adalah **scope CMS v1 yang sudah ditetapkan**, bukan fitur yang sudah diimplementasikan. Implementasi bertahap mengikuti roadmap: U6.1 fondasi CMS dengan role/permission dasar dan proteksi route, U6.2 administrasi RBAC, lalu modul konten pada fase berikutnya. Event management dan comment management ditunda di luar v1.

### 3.2 Modul yang ditunda dan alasannya

| Modul | Alasan ditunda |
|---|---|
| Event management | Frontend memiliki blok "What's On", dan roadmap B4 mencantumkannya, tetapi User Guide CMS tidak memuat Event. Belum dibutuhkan untuk inspeksi read-only pertama. Dapat ditambahkan setelah modul artikel stabil. |
| Komentar dan moderasi | Roadmap B6, tetapi tidak ada di User Guide CMS dan melibatkan alur moderasi/state-changing. Tidak diperlukan untuk U6 read-only. |
| Album galeri terpisah | Media library + cover artikel sudah cukup untuk konten galeri awal. Album/album-item dapat ditambahkan bila frontend memerlukan koleksi terpisah. |
| Visual regression dan theme scanner | Bukan fitur CMS. Ini kemampuan scanner terpisah; belum menjadi bagian U6.0. |
| UI audit log lengkap | Audit log backend wajib; UI filtering/export dapat ditunda. |
| Multi-bahasa UI CMS | Konten ID/EN wajib; UI CMS cukup satu bahasa (Indonesia) pada versi pertama. |

### 3.3 Batasan fitur versi pertama

- Tidak ada integrasi pembayaran, email keluar, atau layanan eksternal.
- Tidak ada CAPTCHA, MFA, SSO, atau mekanisme keamanan lain yang perlu di-bypass. Jika nanti ditambahkan, automation harus berhenti, bukan mengakali.
- Tidak ada multi-tenant. Satu instalasi CMS lokal untuk satu dataset Playground.
- Tidak ada rich text editor berbasis dependency. Konten disimpan sebagai **teks biasa atau format terbatas yang di-escape** (misalnya paragraf dan line break). HTML bebas tidak didukung; tidak ada raw HTML, script, style, iframe, atau event handler.
- Tidak ada upload video. CMS v1 hanya menerima **JPEG, PNG, dan WebP**. SVG dilarang total karena risiko script/XXE. Validasi memakai magic bytes, MIME, ukuran, dan dimensi; nama file digenerate server.
- Tidak ada operasi publish/delete/role change oleh scanner. CRUD CMS dilakukan manusia melalui UI CMS. Test fungsional CMS yang melakukan mutasi adalah pengujian target CMS, bukan aksi scanner; mutasi hanya memakai data dummy lokal dan tidak dijalankan oleh scanner U6 read-only.

---

## 4. Data model awal

### 4.1 Konvensi

- SQLite 3, `PRAGMA foreign_keys = ON`, `journal_mode = WAL`, `busy_timeout = 5000`.
- Primary key integer autoincrement untuk tabel domain; token session disimpan sebagai hash.
- Semua waktu disimpan ISO 8601 UTC (`YYYY-MM-DDTHH:MM:SSZ`).
- Semua query memakai parameter binding; tidak ada string SQL yang digabung dengan input.
- Tidak ada HTML bebas. Semua konten disimpan sebagai teks biasa atau format terbatas yang di-escape; raw HTML, script, style, iframe, dan event handler tidak didukung.
- Media CMS v1 hanya JPEG, PNG, dan WebP; SVG ditolak. Nama file digenerate server; nama asli hanya disimpan sebagai metadata.
- Tidak ada password, token, cookie, atau secret di audit log.
- Database CMS terisolasi di `playground_cms`; tidak ada query ke data proyek klien.

### 4.2 Tabel

**Auth dan RBAC**

| Tabel | Field utama | Constraint |
|---|---|---|
| `users` | `id`, `email`, `password_hash`, `display_name`, `role_id`, `status`, `created_at`, `updated_at`, `last_login_at` | `email` unik, `status` in (`active`,`disabled`), FK `role_id` |
| `roles` | `id`, `name`, `description` | `name` unik |
| `permissions` | `id`, `code`, `description` | `code` unik |
| `role_permissions` | `role_id`, `permission_id` | PK gabungan, FK cascade |
| `sessions` | `id` (hash token), `user_id`, `created_at`, `expires_at`, `last_seen_at`, `revoked_at` | FK `user_id`, index `expires_at` |
| `login_attempts` | `id`, `email`, `ip_hash`, `attempted_at`, `success` | Index `email, attempted_at`; untuk rate limit |

**Konten**

| Tabel | Field utama | Constraint |
|---|---|---|
| `pages` | `id`, `slug`, `title_id`, `title_en`, `content_id`, `content_en`, `seo_title`, `seo_description`, `seo_keyword`, `thumbnail_media_id`, `status`, `published_at`, `created_by`, `updated_by`, `created_at`, `updated_at` | `slug` unik, `status` in (`draft`,`published`), FK media/user; `content_*` teks terbatas, bukan HTML bebas |
| `banners` | `id`, `page_id`, `position`, `title`, `description`, `link_url`, `highlight`, `desktop_media_id`, `mobile_media_id`, `status`, `created_at`, `updated_at` | FK `page_id`, media; `position >= 1`; `highlight` boolean 0/1 |
| `categories` | `id`, `slug`, `name_id`, `name_en`, `description`, `status` | `slug` unik |
| `articles` | `id`, `slug`, `title_id`, `title_en`, `excerpt_id`, `excerpt_en`, `body_id`, `body_en`, `category_id`, `cover_media_id`, `status`, `published_at`, `author_id`, `created_at`, `updated_at` | `slug` unik, `status` in (`draft`,`published`,`archived`), FK kategori/media/user; `body_*` teks terbatas, bukan HTML bebas |
| `media` | `id`, `original_name`, `stored_name`, `mime_type`, `size_bytes`, `width`, `height`, `alt_text`, `sha256`, `uploaded_by`, `created_at` | `stored_name` unik, `size_bytes > 0`, FK user |
| `menus` | `id`, `location`, `parent_id`, `label_id`, `label_en`, `url`, `position`, `status` | `location` in (`header`,`footer`), self-FK `parent_id` |
| `settings` | `key`, `value`, `value_type`, `updated_at`, `updated_by` | PK `key` |
| `audit_log` | `id`, `actor_user_id`, `action`, `entity_type`, `entity_id`, `summary`, `created_at` | FK user; `summary` tanpa secret |

**Migrasi**

| Tabel | Field | Fungsi |
|---|---|---|
| `schema_migrations` | `version`, `applied_at` | Mencegah migrasi ganda |

### 4.3 Relasi utama

```text
roles 1---N users
roles N---N permissions (role_permissions)
users 1---N sessions
users 1---N articles (author)
pages 1---N banners
categories 1---N articles
media 1---N pages (thumbnail)
media 1---N banners (desktop/mobile)
media 1---N articles (cover)
menus 1---N menus (parent)
users 1---N audit_log
```

### 4.4 Aturan data penting

1. **Slug unik** per tabel. Jika bentrok, server menolak dengan pesan validasi, bukan menimpa.
2. **Publish** hanya jika field wajib lengkap (judul, slug, konten, kategori untuk artikel).
3. **Hapus media** ditolak jika masih direferensikan halaman, banner, atau artikel.
4. **Hapus kategori** ditolak jika masih memiliki artikel.
5. **Hapus user** tidak dilakukan; gunakan status `disabled`. Admin terakhir tidak boleh dinonaktifkan atau diturunkan role-nya.
6. **Banner position** divalidasi unik per halaman atau diurutkan ulang secara eksplisit; jangan mengandalkan urutan insert.
7. **Link banner** hanya menerima path relatif atau `http(s)://`; `javascript:`, `data:`, dan skema lain ditolak.
8. **Tidak ada HTML bebas.** Konten hanya teks biasa atau format terbatas yang di-escape. Raw HTML, script, event handler, iframe, dan style tidak didukung.
9. **Upload CMS v1:** hanya JPEG, PNG, dan WebP; SVG ditolak. Magic bytes harus cocok dengan MIME, ukuran dan dimensi dibatasi, nama file digenerate server, dan file disimpan di luar web root.
10. **Isolasi dataset:** seed, reset, dan query CMS hanya menyentuh `playground_cms`; tidak pernah membaca atau menulis `projects/`, `reports/`, `evidence/`, atau `logs/` proyek klien.
11. **Backup** database dibuat sebelum migrasi atau reset, disimpan di `playground_cms/backups/` dengan timestamp.

### 4.5 Data dummy awal

| Entitas | Jumlah | Contoh |
|---|---:|---|
| Users | 2 | admin, editor |
| Roles | 2 | Admin, Editor |
| Permissions | 20+ | `dashboard.view`, `users.manage`, `pages.publish`, `articles.create`, `media.upload`, `settings.manage`, `audit.view` |
| Pages | 3 | Home, About, Contact |
| Banners | 3 | Home hero banner, event banner, community banner |
| Categories | 4 | Car Review, Modification, Motorsport, Lifestyle |
| Articles | 6 | 3 published, 2 draft, 1 archived |
| Media | 6-8 | gambar banner, cover artikel, thumbnail |
| Menus | 6 | Home, Articles, Events, Gallery, Community, QA Lab |
| Settings | 6-8 | site name, default locale, default theme, SEO default, contact email, social links |

Data dummy harus konsisten dengan frontend MyDreamZone (nama section, kategori, gambar) agar integrasi dapat diuji, tetapi **tidak boleh** mengklaim data pelanggan nyata.

---

## 5. Hubungan CMS dan frontend MyDreamZone

### 5.1 Kondisi frontend saat ini

Fakta yang diperiksa:

- `local_test_site/playground/index.html` adalah halaman statis dengan section `home`, `articles`, `events`, `gallery`, `community`, dan `qa-lab`.
- `local_test_site/playground/assets/app.js` adalah JavaScript tanpa build step. Penyimpanan yang digunakan hanya `localStorage` untuk tema (`mdz-theme`).
- Tidak ada backend, database, API, login, atau data dinamis. Artikel/event/gallery masih markup statis.
- `local_test_site/playground_server.py` memakai `ThreadingHTTPServer`, bind `127.0.0.1:8000`, root `local_test_site/playground`, dengan proteksi path traversal dan log tanpa credential.
- `local_test_site/test_server.py` juga memakai port 8000; jangan dijalankan bersamaan.
- Tidak ada halaman detail artikel, login member, atau form yang mengirim data.

### 5.2 Peran CMS

CMS menjadi sumber data untuk konten yang saat ini statis:

| Section frontend | Entitas CMS | Field yang dipakai |
|---|---|---|
| Home hero | `banners` + `pages` | title, description, desktop/mobile image, link, position |
| Articles/Highlights | `articles` + `categories` | title, excerpt, cover, category, slug |
| Events | `pages`/`banners` (sementara) | title, description, image, link; event khusus ditunda |
| Gallery | `media` + `articles` | image, alt text, caption |
| Community | `articles`/`pages` (sementara) | title, excerpt; komentar ditunda |
| Navigasi | `menus` | label, URL, position, parent |
| SEO/meta | `pages` + `settings` | title, description, keyword, thumbnail |

### 5.3 Opsi integrasi

**Opsi A - Public JSON API + CORS (APPROVED — D2)**

- CMS menyediakan endpoint GET publik.
- Frontend mengambil data dari `http://127.0.0.1:8001/api/public/...`.
- Semua endpoint publik HTTP GET-only dan hanya mengembalikan konten `published`.
- Mendukung `?lang=id` dan `?lang=en`.
- CORS memakai exact origin allowlist (`http://127.0.0.1:8000`), tanpa wildcard, tanpa credential.
- Fallback ke markup statis jika API tidak tersedia, sehingga frontend tetap berfungsi saat CMS dimatikan.
- Kelebihan: realistis, menguji multi-origin, memisahkan target, tidak perlu build step.
- Kekurangan: perlu CORS dan penanganan error/empty state di frontend.

**Opsi B - Generated static JSON (tidak dipakai)**

- CMS menulis `published/content.json` ke folder yang disajikan frontend.
- Frontend mengambil file JSON same-origin.
- Kelebihan: sederhana, tanpa CORS.
- Kekurangan: tidak menguji multi-origin; publish berarti menulis file; potensi race condition.

**Opsi C - CMS merender frontend (tidak dipakai)**

- CMS menyajikan seluruh frontend dari database/template.
- Kelebihan: satu origin, konsisten.
- Kekurangan: mengubah frontend secara besar, menghilangkan target statis yang sudah diuji, dan menambah kompleksitas.

**Keputusan D2 (APPROVED):** Public JSON API (Opsi A) dengan fallback statis. Opsi B dan Opsi C tidak dipakai. Kontrak endpoint pada 5.4 adalah kontrak desain yang disetujui dan belum diimplementasikan.

### 5.4 Kontrak API publik (D2 — APPROVED, belum diimplementasikan)

Semua respons memakai envelope:

```json
{
  "schema_version": 1,
  "updated_at": "2026-12-01T00:00:00Z",
  "data": {}
}
```

Kontrak endpoint yang disetujui:

| Endpoint | Data | Aturan |
|---|---|---|
| `GET /api/public/pages` | daftar halaman | Hanya published |
| `GET /api/public/pages/home` | halaman Home | Hanya published |
| `GET /api/public/banners` | daftar banner | Hanya published, urut position |
| `GET /api/public/articles` | daftar artikel | Hanya published, pagination |
| `GET /api/public/categories` | daftar kategori | Hanya kategori yang direferensikan konten published |
| `GET /api/public/menus` | menu header/footer | Hanya status active |
| `GET /api/public/settings` | site name, locale, theme, SEO default | Hanya key publik; tidak ada email internal |

Parameter bahasa: setiap endpoint menerima `?lang=id` atau `?lang=en`; default `id` bila parameter tidak diberikan.

Aturan tambahan:

- Semua endpoint publik HTTP GET-only; tidak ada POST/PUT/PATCH/DELETE publik.
- Hanya konten berstatus `published` yang boleh dikembalikan.
- API tidak boleh mengekspos password, data pengguna, session/token, permission, atau Audit Log.
- Tidak ada endpoint publik untuk users, roles, sessions, audit, atau settings sensitif.
- CORS memakai exact origin allowlist (`http://127.0.0.1:8000`), tanpa wildcard; tanpa credential. Jika origin tidak cocok, tidak ada header CORS.
- `Cache-Control: no-store` untuk data dinamis; ETag/`updated_at` untuk efisiensi.
- Error tidak membocorkan stack trace, path filesystem, SQL, atau nama tabel.

### 5.5 Dampak ke frontend (D3 — APPROVED untuk fase implementasi, bukan U6.0)

Perubahan frontend yang disetujui untuk fase implementasi nanti:

1. Tambahkan konfigurasi API (meta tag atau `window.MDZ_CMS_API`).
2. Tambahkan loader yang mengambil data dan merender section.
3. Jika API tersedia dan respons valid, frontend memakai data API.
4. Jika API tidak tersedia, timeout, atau respons gagal/tidak valid, frontend tetap menampilkan konten statis yang sudah ada.
5. Pertahankan markup statis sebagai fallback; jangan menghapusnya.
6. Tidak membuat file JSON lokal baru sebagai fallback.
7. Pertahankan tampilan, layout, navigasi, URL halaman, dan fitur yang sudah berfungsi.
8. Tambahkan empty state/error state yang eksplisit.
9. Jangan menaruh credential, token, atau cookie di frontend.
10. Jangan mengubah section yang tidak terkait CMS.

Perubahan harus bertahap dan dapat diuji. **D3 (APPROVED)** adalah persetujuan desain dan ruang lingkup perubahan; frontend belum diubah pada U6.0.

---

## 6. Teknologi yang direkomendasikan

### 6.1 Pilihan

| Lapisan | Pilihan | Alasan |
|---|---|---|
| Bahasa | Python 3.14.10 (yang sudah dipakai repo) | Konsisten dengan scanner, test, dan environment |
| HTTP server | `http.server.ThreadingHTTPServer` + handler sendiri | Standard library, cukup untuk CMS lokal single-user, tanpa dependency |
| Database | SQLite via `sqlite3` | Standard library, transaksional, file-based, mudah di-reset/backup |
| Template | `string.Template` atau HTML builder dengan escaping eksplisit | Tanpa Jinja/Flask; cukup untuk halaman server-rendered |
| Frontend CMS | HTML + CSS + vanilla JS | Tanpa build step, mudah diinspeksi, cocok untuk black-box QA |
| Password hashing | `hashlib.pbkdf2_hmac` (SHA-256, salt per user, iterasi tinggi) | Standard library, tidak plaintext, tidak perlu bcrypt/argon2 |
| Session | Token acak `secrets.token_urlsafe`, disimpan sebagai hash, cookie HttpOnly/SameSite | Standard library, server-side revocation |
| CSRF | Token per session + validasi Origin/Referer | Mencegah POST lintas situs |
| Konten | Teks biasa/format terbatas yang di-escape; tanpa HTML bebas | Mengurangi XSS dan menjaga output deterministik |
| Upload | JPEG/PNG/WebP saja; SVG ditolak; magic bytes, MIME, ukuran, dimensi; nama file generate server | Tidak mempercayai nama file/Content-Type dari client |
| Testing | `unittest` + Playwright yang sudah ada | Konsisten dengan 54 file test dan browser E2E |

### 6.2 Mengapa bukan framework

| Alternatif | Alasan tidak dipilih |
|---|---|
| Flask/Django/FastAPI | Menambah dependency baru; tidak diizinkan pada fase ini; CMS lokal tidak membutuhkan ORM/routing berat |
| Node/Express/React | Menambah toolchain dan dependency di repo Python; menyulitkan test/instalasi Windows |
| CMS pihak ketiga (WordPress/Drupal) | Tidak memberi kontrol penuh atas data/role/skenario; instalasi berat; tidak sesuai tujuan "CMS Simple" lokal |
| Static site generator | Tidak memiliki login, session, role, atau CRUD server-side yang justru menjadi target uji |

### 6.3 Konsekuensi dan batasan teknis

- `ThreadingHTTPServer` cocok untuk satu QA user, bukan untuk produksi atau banyak user.
- SQLite dengan WAL cukup untuk CMS lokal; tetap perlu `busy_timeout` dan transaksi pendek.
- Tidak ada ORM; query harus parameterized dan diuji.
- Tidak ada template engine canggih; escaping harus disiplin dan diuji dengan payload XSS.
- Tidak ada dependency baru; validasi gambar/dimensi memakai parser header sederhana. Jika parser tidak memadai, batasi pada magic bytes/MIME/ukuran dan catat sebagai residual risk.
- Tidak ada HTML bebas; semua output di-escape dan tidak ada raw HTML dari input pengguna.
- Semua aset disajikan lokal; tidak ada CDN, font eksternal, atau analytics.

---

## 7. Struktur folder yang diusulkan

```text
AI-QA-Assistant/
  local_test_site/
    playground/                     # TIDAK DIUBAH pada U6.0
      index.html
      assets/
    playground_server.py            # TIDAK DIUBAH
    test_server.py                  # TIDAK DIUBAH
    cms/                            # BARU (fase implementasi)
      __init__.py
      __main__.py                   # entry point: python -m local_test_site.cms
      app.py                        # wiring server + routes
      config.py                     # host, port, data dir, cookie, limits
      db.py                         # koneksi, migrasi, transaksi
      schema.sql                    # skema awal
      migrations/
        001_init.sql
      security.py                   # hash password, session, CSRF, escape
      auth.py                       # login/logout/change password, RBAC guard
      repositories/
        users.py
        roles.py
        pages.py
        banners.py
        articles.py
        categories.py
        media.py
        menus.py
        settings.py
        audit.py
      routes/
        auth_routes.py
        dashboard_routes.py
        user_routes.py
        role_routes.py
        page_routes.py
        banner_routes.py
        article_routes.py
        category_routes.py
        media_routes.py
        menu_routes.py
        settings_routes.py
        public_routes.py
      templates/
        base.html
        login.html
        dashboard.html
        users.html
        pages.html
        page_edit.html
        banners.html
        banner_form.html
        articles.html
        article_form.html
        categories.html
        media.html
        menus.html
        settings.html
        error.html
      static/
        cms.css
        cms.js
      seed.py                       # seed data dummy
      reset.py                      # reset hanya playground_cms
    run_cms.ps1                     # launcher manual (fase implementasi)

  tests/
    test_cms_auth.py                # BARU
    test_cms_rbac.py
    test_cms_pages.py
    test_cms_banners.py
    test_cms_articles.py
    test_cms_media.py
    test_cms_menus_settings.py
    test_cms_public_api.py
    test_cms_security.py
    test_cms_e2e.py

  core/                             # TIDAK DIUBAH pada U6.0
    cms_session.py                  # BARU (U6.6)
    cms_observation_model.py        # BARU (U6.6)
    cms_finding_classifier.py       # BARU (U6.6)
    playwright_request_guard.py     # PERLUASAN multi-origin (U6.6)
    authorization_manager.py        # PERLUASAN multi-target (U6.6)
    report_manager.py               # TAMBAH cms_exploration (U6.6)

  modules/
    cms_inspection.py               # BARU (U6.6)

  docs/
    AI_QA_Assistant_U6_0_CMS_DESIGN.md
    AI_QA_Assistant_U6_CMS_INSPECTION_ASSESSMENT.md
```

Catatan:

- `local_test_site/cms/` adalah aplikasi target, bukan bagian scanner. Jangan mencampur dengan `core/` atau `modules/`.
- `tests/test_cms_*.py` berada di folder test utama agar ikut `unittest discover`.
- `run_cms.ps1` hanya menjalankan CMS; tidak mengubah launcher AI QA Assistant pada fase awal.
- Data runtime tidak masuk repository: `%AI_QA_DATA_DIR%/playground_cms/`.
- Folder `backups/` repository tetap untuk backup dokumentasi/source, bukan data CMS.

---

## 8. Rencana akun dan role dummy

### 8.1 Role matrix

CMS v1 hanya memiliki dua role bawaan: **Admin** dan **Editor** (D5).

| Permission | Admin | Editor |
|---|:---:|:---:|
| `dashboard.view` | Ya | Ya |
| `users.view` | Ya | Tidak |
| `users.manage` | Ya | Tidak |
| `roles.manage` | Ya | Tidak |
| `permissions.manage` | Ya | Tidak |
| `pages.view` | Ya | Ya |
| `pages.create` | Ya | Ya |
| `pages.edit` | Ya | Ya |
| `pages.delete` | Ya | Ya |
| `pages.publish` | Ya | Ya |
| `pages.unpublish` | Ya | Ya |
| `banners.manage` | Ya | Ya |
| `media.view` | Ya | Ya |
| `media.upload` | Ya | Ya |
| `media.delete` | Ya | Ya |
| `articles.view` | Ya | Ya |
| `articles.create` | Ya | Ya |
| `articles.edit` | Ya | Ya |
| `articles.delete` | Ya | Ya |
| `articles.publish` | Ya | Ya |
| `articles.unpublish` | Ya | Ya |
| `categories.manage` | Ya | Ya |
| `menus.manage` | Ya | Ya |
| `settings.manage` | Ya | Tidak |
| `audit.view` | Ya (read-only) | Tidak |
| `audit.modify` | Tidak | Tidak |

Catatan: permission pada tabel ini adalah permission UI CMS untuk manusia, bukan scope scanner. Scope scanner (`cms_authenticate`, `cms_read`, `cms_mutation`) diatur di Bagian 2.5. U6.1 wajib memiliki role/permission dasar dan proteksi route; U6.2 mengembangkan administrasi RBAC (UI user/role/permission), bukan implementasi pertama proteksi route.

Prinsip RBAC:

1. Otorisasi dilakukan di backend/server pada setiap endpoint dan operasi yang relevan, bukan hanya menyembunyikan menu atau tombol UI.
2. Hanya ada dua role bawaan CMS v1: `admin` dan `editor`. Tidak ada role bawaan `author` atau `viewer`; role tambahan hanya dapat dibuat melalui administrasi RBAC pada fase berikutnya.
3. `admin` mengelola Users, Roles, Permissions, Settings, Audit Log (read-only), dan seluruh modul konten.
4. `editor` melihat Dashboard dan mengelola Page Management, Banner Management, Media Library, Articles, Categories, serta Menus. `editor` tidak boleh mengakses Users, Roles, Permissions, Settings, atau Audit Log.
5. Audit Log bersifat read-only; tidak ada role, termasuk `admin`, yang boleh mengubah atau menghapus entri audit melalui CMS.
6. `admin` terakhir tidak boleh dinonaktifkan atau diturunkan role-nya.
7. Perubahan role dicatat di audit log.
8. User yang dinonaktifkan tidak bisa login dan session aktifnya dicabut.
9. Desain RBAC berbasis permission dipertahankan agar role/permission tambahan dapat ditambahkan kemudian tanpa mengubah pemeriksaan inti.

### 8.2 Akun dummy

| Email | Role | Fungsi uji |
|---|---|---|
| `admin@mydreamzone.test` | Admin | Administrasi CMS: users/roles/permissions, settings, audit log (read-only), seluruh modul konten |
| `editor@mydreamzone.test` | Editor | Dashboard dan modul konten yang diizinkan; tanpa users/roles/permissions/settings/audit log |

Role `author` dan `viewer` tidak dibuat pada CMS v1 (D5).

Aturan kredensial:

1. Password **tidak** disimpan di repository, dokumentasi, test fixture, report, evidence, atau log.
2. **Alur administrator awal (D6):** seed memeriksa apakah administrator awal sudah ada. Jika belum ada, seed meminta email administrator, lalu meminta password dan konfirmasi password melalui input terminal tersembunyi (`getpass` atau setara).
3. Seed memvalidasi bahwa kedua entri password sama dan memenuhi kebijakan password yang berlaku, lalu menyimpan hanya hash PBKDF2 (`pbkdf2_sha256$<iterasi>$<salt>$<hash>`) dan memverifikasi dengan `hmac.compare_digest`. Password plaintext tidak pernah dicetak, dipersistenkan, atau ditulis ke file, log, report, atau configuration.
4. Jika administrator awal sudah ada, seed **tidak** membuat ulang atau mereset administrator tersebut secara otomatis; perubahan harus melalui alur yang sah.
5. Jika inisialisasi memerlukan administrator awal tetapi proses berjalan non-interaktif, seed **gagal tertutup** dengan error aman. Tidak ada password default/hardcoded dan tidak ada secret melalui argumen command-line.
6. Seed tidak mencetak password ke stdout/log; password hanya hidup di memori proses selama input.
7. Untuk automated test, gunakan database sementara dan password test yang hanya hidup di proses test (`CMS_TEST_PASSWORD`), bukan file atau argumen CLI yang terlihat di process list/history.
8. Jangan menaruh password di command-line argument, URL, atau nama file.
9. Login gagal dibatasi (misalnya 5 percobaan per 15 menit per email+IP hash). Jangan mengunci akun permanen hanya karena automation.
10. Session: token 32 byte, cookie `mdz_cms_session`, `HttpOnly`, `SameSite=Lax`, `Path=/`, `Max-Age`; `Secure` hanya jika HTTPS. Idle timeout 30 menit, absolute timeout 8 jam.
11. Session rotation saat login; revoke saat logout; revoke semua session saat password berubah.
12. Jangan pernah mencatat password, token, cookie, atau header `Authorization` ke log/error/report.

### 8.3 Skenario akun yang harus diuji

- Login valid untuk setiap role.
- Login invalid (password salah, email tidak dikenal, akun disabled).
- Akses route terlarang per role (contoh: `editor` membuka `/users`, `/roles`, `/settings`, atau `/audit`; akses ditolak di backend).
- `editor` dapat membuat/mengubah/menghapus/publish/unpublish konten pada modul yang diizinkan; akses ke administrasi sistem ditolak.
- Audit log tidak dapat diubah atau dihapus melalui CMS, termasuk oleh `admin`.
- Session expired saat membuka halaman.
- Logout menghapus session dan redirect ke login.
- Change password: password lama salah, konfirmasi tidak sama, password lemah, sukses, session lain dicabut.
- CSRF token hilang/salah pada POST.
- Admin terakhir tidak bisa dihapus/dinonaktifkan.
- User disabled tidak bisa login dan session aktifnya tidak berlaku.

---

## 9. Rencana pengujian QA

### 9.1 Level pengujian

| Level | Fokus | Tool |
|---|---|---|
| Unit | Hash password, session, RBAC, validasi, sanitasi, repository, pagination | `unittest` |
| Integration | Route + DB + session + form + file upload | `unittest` + HTTP client stdlib |
| E2E CMS | Login -> dashboard -> CRUD -> publish -> public API -> frontend (dijalankan manusia/test harness terhadap CMS, bukan scanner) | Playwright |
| U6 inspection E2E | Login CMS -> discovery -> table/form inspection -> evidence -> report | Playwright + scanner |
| Security | XSS, SQLi, CSRF, IDOR, path traversal, upload, CORS, cookie flags | `unittest` + browser |
| Regression | Frontend, authorization, findings, report, test run, AI | Full suite |

Catatan: CRUD/publish pada E2E CMS adalah pengujian fungsional target CMS, bukan aksi scanner U6. Mutasi hanya memakai dataset dummy lokal, dengan izin/scope test yang jelas, dan tidak memakai data klien.

Baseline yang harus dipertahankan: **545 PASS, 0 FAIL, 3 SKIP** (3 SKIP adalah keterbatasan symlink Windows, bukan kegagalan kode). Angka ini berasal dari laporan OpenCode sebelumnya dan harus diukur ulang saat implementasi.

### 9.2 Matriks test case CMS

Gunakan struktur `Sample-UAT.docx`: kode modul, tabel test case 7 kolom, catatan dengan bukti, dan sign-off.

| Kode | Modul | Contoh test case |
|---|---|---|
| `CMS-LGN` | Login/session | Login valid, login invalid, show/hide password, logout, session expiry, change password |
| `CMS-DSH` | Dashboard | Counts users/roles/permissions, search, navigasi, tema terang/gelap, empty state |
| `CMS-USR` | Users/roles | List, create, edit, disable, assign role, permission denial, last admin protection |
| `CMS-PAG` | Page management | List, edit SEO, thumbnail validation, konten ID/EN, preview, draft/publish, HTML bebas ditolak |
| `CMS-BAN` | Banner | List, add, edit, delete + konfirmasi, position, highlight, pagination, image validation |
| `CMS-ART` | Artikel | Create, edit, draft/publish/archive, slug unik, kategori, cover, validasi, HTML bebas ditolak |
| `CMS-CAT` | Kategori | Create/edit/delete, delete ditolak jika dipakai, slug unik |
| `CMS-MED` | Media | Upload JPEG/PNG/WebP valid, SVG ditolak, magic bytes/MIME mismatch ditolak, ukuran berlebih, preview, alt text, delete ditolak jika dipakai |
| `CMS-MNU` | Menu | Header/footer, parent, position, label ID/EN, URL validasi |
| `CMS-SET` | Settings | Simpan/validasi site name, locale, theme, SEO default |
| `CMS-API` | Public API | Hanya published, CORS, pagination, 404, no secret fields |
| `CMS-SEC` | Keamanan | XSS, SQLi, CSRF, IDOR, path traversal, cookie flags, rate limit |

Setiap test case harus memiliki: ID, modul/fitur, skenario, langkah, data uji, hasil yang diharapkan, status. Status mengikuti sample UAT: **Sesuai / Tidak sesuai / Belum bisa dicoba / Tidak berlaku**.

### 9.2.1 Pemetaan modul UAT sample ke MyDreamZone

Sample UAT memakai modul website lain. Pemetaan berikut menjaga struktur UAT tanpa menyalin modul yang tidak relevan.

| Modul sample UAT | Padanan MyDreamZone | Entitas/komponen CMS | Keputusan |
|---|---|---|---|
| Beranda (`BRD`) | Home | `pages` Home, `banners`, `menus` | Diadopsi |
| Artikel | Articles/Highlights | `articles`, `categories`, `media` | Diadopsi |
| Event | Events/What's On | `pages`/`banners` sementara; event khusus ditunda | Diadopsi sebagian |
| Galeri | Gallery | `media`, `articles` | Diadopsi sebagian |
| Komunitas/Diskusi | Community | artikel/komentar; komentar ditunda | Ditunda |
| Autentikasi | Belum ada login member di frontend; CMS dirancang memiliki login admin | `users`, `sessions` (CMS) | Diadopsi untuk CMS, bukan member frontend |
| Footer | Footer | `menus` footer, `settings` | Diadopsi |
| Masalah Kulit, Perawatan Kulit, Booking Treatment, Produk, Dokter, Keranjang, Riwayat Treatment, Riwayat Pembelian, Konsultasi, Profil, Daftar Alamat | Tidak ada di MyDreamZone | - | Tidak disalin |
| - | CMS Login/Dashboard/Page/Banner | `CMS-LGN`, `CMS-DSH`, `CMS-PAG`, `CMS-BAN` | Modul baru dari User Guide CMS |

Konsekuensi:

- UAT MyDreamZone harus memakai kode modul yang bermakna untuk target, misalnya `MDZ-BRD`, `MDZ-ART`, `MDZ-EVT`, `MDZ-GAL`, `MDZ-CMS-LGN`.
- Modul yang tidak ada di MyDreamZone tidak boleh muncul sebagai test case palsu.
- Gap frontend (login member, detail artikel, event) harus dicatat sebagai `BLOCKED`/`Not Applicable`, bukan dianggap lulus.

### 9.3 Rencana pengujian integrasi U6 (read-only)

| Area | Skenario | Bukti |
|---|---|---|
| CMS session | Login akun uji, dashboard tercapai, role terdeteksi | Screenshot + report field |
| Login gagal | Password salah, akun disabled, MFA/CAPTCHA | Status BLOCKED/Needs Review, tanpa retry bypass |
| Session expiry | Session dihapus/di-expire, akses halaman | Status session expired, bukan crash |
| Discovery | Sidebar menu, halaman dashboard, daftar konten | Daftar halaman + screenshot |
| Table inspection | Header, jumlah baris, pagination, empty state | Observation + screenshot |
| Form inspection | Label, tipe field, required, help text, error state | Observation; tanpa submit |
| Evidence | Screenshot terdaftar, path aman, metadata tanpa secret | Evidence ID + verifikasi |
| Finding | Temuan hanya dibuat jika evidence terverifikasi | Finding + evidence ID |
| Report | `cms_exploration` schema v1, bisa dibaca documentation generator | File report JSON |
| Documentation | User Guide CMS berstatus NEEDS_REVIEW, bukan klaim sukses | Draft docx |
| Scope | `cms_authenticate` + `cms_read` wajib; `cms_mutation` tidak diberikan | Status BLOCKED jika scope kurang |
| Mutation | Scanner tidak melakukan submit/publish/delete/role change | Tidak ada aksi; test mutasi terpisah |
| Safety controls | Rate limit, origin guard, authorization, dan stop-after-consecutive-403 tetap aktif | Status Access Restricted, bukan retry/bypass |
| Security | Tidak ada password/token/cookie di log/report/evidence | Pemeriksaan log + report |
| Isolation | Data proyek A tidak muncul di proyek B | Report/evidence terpisah |
| CMS data isolation | CMS hanya membaca/menulis `playground_cms`, tidak `projects/` klien | Test path/DB isolation |

### 9.4 Acceptance criteria CMS (dari roadmap Fase B, disesuaikan)

1. Login valid/invalid, logout, proteksi route, dan session expiry teruji.
2. Dashboard mengambil angka dari database; empty/error state ditangani.
3. Artikel: CRUD, draft/publish, validasi, data persisten.
4. Media: upload lokal, tipe/ukuran dibatasi, preview, file invalid ditolak.
5. Users/roles: hanya Admin dan Editor (D5); otorisasi di backend pada setiap endpoint; Audit Log read-only.
6. Settings tersimpan dan tervalidasi.
7. Search/filter/pagination konsisten, empty state, batas input.
8. Konten published tampil di frontend lokal; draft tidak tampil.
9. Seed/reset hanya menyentuh dataset Playground.
10. Unit/integration/E2E CMS tersedia dan dapat diulang.
11. Password di-hash, tidak plaintext; tidak ada credential produksi.
12. Bind `127.0.0.1`; tidak ada akses publik.
13. Tidak ada bypass autentikasi/CAPTCHA/WAF.

Catatan: acceptance criteria CMS menguji aplikasi CMS sebagai target. CRUD/publish/delete pada poin 3, 4, dan 7 dijalankan oleh manusia atau test harness pada dataset dummy lokal, bukan oleh scanner U6 read-only.

### 9.5 Acceptance criteria U6 inspection (read-only)

1. Hanya target yang diotorisasi eksplisit dan memiliki scope `cms_authenticate` + `cms_read` yang dipindai.
2. Login hanya memakai akun uji yang sah; MFA/CAPTCHA menghasilkan BLOCKED, bukan bypass.
3. Scanner tidak memiliki `cms_mutation`; tidak ada submit/publish/delete/role change.
4. Tidak ada password/token/cookie di log, report, atau metadata evidence.
5. Setiap Finding memiliki evidence terverifikasi.
6. `cms_exploration` tersimpan dengan schema v1 dan dapat dibaca documentation generator.
7. Status membedakan Passed, Failed, Blocked, Access Restricted, Needs Review, Inconclusive.
8. Data antar proyek terisolasi.
9. User Guide CMS dihasilkan sebagai NEEDS_REVIEW, bukan klaim berhasil.
10. Regression tidak menurun dari baseline 545 PASS / 3 SKIP.

### 9.6 Aturan bukti

- **No evidence, no finding.** Observation boleh ada tanpa finding, tetapi finding tidak boleh ada tanpa evidence.
- Screenshot harus menunjuk halaman/elemen yang relevan, bukan gambar generik.
- Metadata evidence tidak boleh memuat credential, cookie, token, atau isi form sensitif.
- Jika screenshot dashboard memuat email/avatar/PII, masking wajib atau screenshot tidak diambil.
- Dokumentasi CMS bukan bukti perilaku. Perilaku harus berasal dari observasi aktual.
- Test case AI tetap `needs_review`; test case CMS manual mengikuti status UAT.

---

## 10. Tahapan implementasi

| Tahap | Deliverable | Gate |
|---|---|---|
| **U6.0** | Dokumen desain ini | Persetujuan pengguna atas Bagian 12 |
| **U6.1** | Fondasi CMS: server, config, SQLite, migrasi, seed, auth/session, security headers, **role/permission dasar + proteksi route**, dashboard read-only, unit test dasar | CMS bisa login/logout; setiap role diuji allow/deny; tidak ada route terproteksi yang bocor; test dasar lulus |
| **U6.2** | **Administrasi RBAC:** users/roles/permissions CRUD, matrix permission UI, settings, audit log | Matrix role teruji; route denial teruji; admin terakhir terlindungi |
| **U6.3** | Page management (SEO, konten ID/EN), banner management, media library | CRUD + validasi + upload + pagination + konfirmasi hapus lulus |
| **U6.4** | Articles/categories, menus, public API (D2), integrasi frontend minimal + fallback (D3) | Konten published tampil di frontend; draft tidak tampil; CORS/fallback benar |
| **U6.5** | CMS test suite lengkap, seed/reset, dokumentasi User Guide CMS awal | Unit/integration/E2E CMS lulus; reset tidak menyentuh data klien |
| **U6.6** | Integrasi scanner (feature flag default-off): `cms_session`, multi-origin guard/authorization, scope `cms_authenticate` + `cms_read`, `cms_inspection`, form/table inspection, evidence/finding, `cms_exploration` report, documentation integration | Flag off by default; inspection read-only; tidak ada secret di report; finding punya evidence; tidak ada mutasi |
| **U6.7** | Hardening dan regression: security test, session expiry, access restricted, full suite, dokumentasi final | Baseline regression tidak turun; acceptance criteria U6 terpenuhi |
| **U6.8** (opsional) | Alur administratif yang mengubah data (create/edit/publish/delete) dengan persetujuan eksplisit | Hanya non-produksi; scope `cms_mutation` eksplisit; data dummy; rollback data |

Urutan ini disengaja: CMS harus ada dan stabil sebelum scanner diarahkan ke CMS. U6.6 tidak boleh dimulai sebelum U6.1-U6.5 memberikan target yang dapat diuji.

### 10.1 Pembagian yang disarankan per increment

- **Increment 1 (U6.1):** auth + role/permission dasar + proteksi route + dashboard + schema + seed + test. Tanpa CRUD konten.
- **Increment 2 (U6.2):** administrasi RBAC (users/roles/permissions UI) + settings + audit log. Tanpa halaman/artikel.
- **Increment 3 (U6.3):** pages + banners + media. Ini inti User Guide CMS.
- **Increment 4 (U6.4):** articles + categories + menus + public API + frontend.
- **Increment 5 (U6.5):** test suite + docs.
- **Increment 6 (U6.6):** scanner integration.
- **Increment 7 (U6.7):** hardening + regression.

Setiap increment harus berhenti untuk review, memiliki backup, dan tidak mencampur perubahan scanner dengan perubahan CMS. Semua tahap di atas masih rencana; tidak ada tahap yang boleh ditandai selesai tanpa implementasi, test, evidence, dan review.

---

## 11. Risiko dan batasan keamanan

### 11.1 Risiko keamanan

| Risiko | Dampak | Mitigasi |
|---|---|---|
| Credential leakage | Akun uji terbaca di log/report/evidence | Redaksi, tidak logging body/header, seed tidak mencetak password, `__repr__` disamarkan, test pemeriksa log |
| Session hijacking | Akses CMS tanpa login | Cookie HttpOnly/SameSite, token acak, hash di DB, expiry, revoke |
| CSRF | Aksi POST atas nama user | Token per session + validasi Origin/Referer |
| XSS | Script di konten CMS | Escape output, tidak ada HTML bebas, CSP |
| SQL injection | Data rusak/bocor | Query parameterized, review query, test payload |
| Path traversal upload | File ditulis di luar folder | Nama file generate server, resolve path, tolak `..` |
| Unrestricted upload | File berbahaya | Magic bytes, MIME allowlist JPEG/PNG/WebP, SVG ditolak, ukuran, ekstensi, serve via route |
| IDOR | User mengakses data user lain | Cek permission + ownership di server, bukan di UI |
| Brute force login | Akun uji terkunci/kompromi | Rate limit, delay, pesan error generik |
| CORS salah | API publik diakses origin lain | Allowlist origin frontend, tanpa wildcard, GET only |
| Clickjacking | CMS di-embed | `X-Frame-Options: DENY` / `frame-ancestors 'none'` |
| PII di screenshot | Data user terekspos | Masking, larangan capture area sensitif, review evidence |
| Cross-project data | Data CMS dan proyek klien tercampur | Direktori `playground_cms` vs `projects/` terpisah, path safety, test isolasi, larangan query lintas dataset |
| Port terbuka | CMS diakses jaringan | Bind `127.0.0.1`, firewall, dokumentasi |
| Secret di error | Stack trace membocorkan path/config | Error handler generik, log internal tanpa secret |
| MFA/CAPTCHA | Automation mencoba bypass | Deteksi dan BLOCKED; tidak ada retry/bypass |

### 11.2 Risiko regresi

| Perubahan | Risiko | Mitigasi |
|---|---|---|
| Guard multi-origin | Frontend scanner melemah | Default single-origin; multi-origin aditif dan eksplisit; test regresi |
| Authorization multi-target | Otorisasi lama berubah | Schema additive/migrasi; test semua kombinasi target/scope |
| `cms_exploration` di report | Schema report berubah | Tetap schema v1; test report lama |
| Finding category/source baru | Fingerprint/dedup berubah | Enum additive; fingerprint tetap memakai field lama; test dedup |
| `ScannerConfig` baru | Modul lama pecah | Field opsional default; test konstruksi config |
| Menu agent baru | Nomor menu bergeser | Tambah menu 14, jangan renumber 1-13; test menu |
| Frontend integration | Frontend statis rusak | Fallback statis; feature flag; test E2E lama |
| Port 8001 | Konflik dengan proses lain | Configurable; cek port; dokumentasi |
| SQLite locking | Request gagal saat bersamaan | WAL, busy_timeout, transaksi pendek |
| Windows path | Path panjang/encoding | `pathlib`, path safety, test Windows |

### 11.3 Batasan yang tidak boleh dilanggar

1. Tidak ada bypass CAPTCHA, Cloudflare, WAF, autentikasi, atau mekanisme keamanan.
2. Tidak ada penggunaan kredensial produksi; hanya akun dummy lokal.
3. Tidak ada pencatatan password, token, cookie, atau header otorisasi.
4. Scanner U6 hanya memakai `cms_authenticate` + `cms_read`; tidak ada `cms_mutation`, submit, publish, delete, atau role change. Mutasi hanya pada fase terpisah dengan persetujuan eksplisit.
5. Tidak ada Finding tanpa evidence terverifikasi.
6. Tidak ada pengujian target eksternal tanpa izin dan scope yang jelas.
7. Dokumentasi CMS bukan bukti perilaku aktual.
8. Tidak ada commit/push pada fase desain.
9. Tidak ada penghapusan data/backup lama.
10. Tidak ada dependency baru tanpa persetujuan.
11. Request Safety Controller, origin guard, authorization, dan stop-after-consecutive-403 tetap berlaku untuk CMS; tidak ada penurunan threshold atau allowlist.
12. Feature flag integrasi scanner default-off; tidak ada auto-start CMS atau auto-run inspection.
13. CRUD CMS oleh manusia dan test fungsional CMS bukan aksi scanner; test mutasi hanya memakai data dummy lokal dengan izin/scope yang jelas.

### 11.4 Residual risk

- CMS lokal tetap bisa memiliki bug keamanan; ini target uji, bukan produk produksi.
- SQLite dan `ThreadingHTTPServer` tidak dirancang untuk beban tinggi.
- Validasi gambar tanpa library eksternal mungkin terbatas pada magic bytes/header; SVG tetap dilarang, dan dimensi mungkin tidak sepenuhnya tervalidasi.
- Masking screenshot berbasis selector tidak menjamin semua PII tertutup; review manusia tetap diperlukan.
- Kualitas inspection bergantung pada stabilitas selector CMS; CMS harus memiliki `data-testid` yang stabil untuk area penting.
- Perubahan frontend untuk integrasi CMS dapat memengaruhi test E2E yang sudah ada; perlu regression.

---

## 12. Kebutuhan keputusan pengguna yang belum terselesaikan

### 12.1 Keputusan yang sudah ditetapkan

Keputusan berikut sudah final dan tidak lagi menjadi penghambat U6.1:

| ID | Keputusan | Nilai final |
|---|---|---|
| D1 | Origin/port CMS | Frontend `127.0.0.1:8000`; CMS `127.0.0.1:8001` |
| D2 | Public JSON API | APPROVED. CMS menyediakan Public JSON API GET-only dengan endpoint `/api/public/pages`, `/api/public/pages/home`, `/api/public/banners`, `/api/public/articles`, `/api/public/categories`, `/api/public/menus`, `/api/public/settings`. Hanya konten published; mendukung `?lang=id` dan `?lang=en`; CORS exact origin allowlist tanpa wildcard; tidak mengekspos password, data pengguna, session/token, permission, atau Audit Log. Belum diimplementasikan. |
| D3 | Izin perubahan frontend | APPROVED (opsi A): perubahan minimal untuk mengonsumsi Public JSON API, dengan fallback ke konten statis yang sudah ada jika API gagal/timeout/tidak valid. Tanpa file JSON lokal baru sebagai fallback; tampilan, layout, navigasi, URL, dan fitur dipertahankan; bertahap dan dapat diuji. Persetujuan desain/ruang lingkup; frontend belum diubah pada U6.0. |
| D4 | Scope modul CMS v1 | Login/session, dashboard, users/roles/permissions, page management, banner management, media library, articles, categories, menus, settings, audit log. Event management dan comment management ditunda di luar v1. Modul belum diimplementasikan; implementasi bertahap sesuai roadmap. |
| D5 | Role dan permission CMS v1 | Dua role bawaan: Admin (users/roles/permissions, settings, audit log read-only, seluruh modul konten) dan Editor (dashboard + page/banner/media/articles/categories/menus; tanpa users/roles/permissions/settings/audit). Tidak ada role bawaan Author/Viewer; RBAC berbasis permission tetap dapat diperluas. |
| D6 | Seed password administrator awal | Alur terminal interaktif dengan input tersembunyi (`getpass`): deteksi administrator, prompt email, password + konfirmasi, validasi kecocokan/kebijakan, simpan hash PBKDF2. Non-interaktif gagal tertutup; tanpa default/hardcoded/CLI secret; plaintext tidak pernah dicetak/disimpan. |
| D7 | Lokasi data CMS | `%AI_QA_DATA_DIR%/playground_cms` |
| D10 | Scope inspection U6 | `cms_authenticate` + `cms_read` untuk scanner; tidak ada `cms_mutation` |

D2, D3, D4, D5, dan D6 menetapkan integrasi, cakupan, role, dan mekanisme; semuanya belum diimplementasikan.

### 12.2 Keputusan yang masih memerlukan konfirmasi

Keputusan berikut masih memerlukan konfirmasi pengguna dan dapat diselesaikan sebelum fase yang terkait. Setiap item memiliki rekomendasi, tetapi rekomendasi bukan keputusan final. Keputusan yang menghambat U6.1 dicatat pada 12.3.

| ID | Keputusan | Opsi | Rekomendasi | Dampak jika ditunda |
|---|---|---|---|---|
| D8 | Bilingual | (a) pages/banners ID/EN, artikel opsional; (b) semua konten ID saja; (c) semua ID/EN | (a) sesuai User Guide CMS | Form dan schema belum final |
| D9 | Validasi gambar | (a) JPEG/PNG/WebP + magic bytes/MIME/ukuran/dimensi; SVG ditolak; (b) tipe/ukuran saja | (a) tanpa dependency; SVG tetap dilarang | Aturan upload dan test case belum final |
| D11 | Model otorisasi multi-target | (a) schema v2 `authorizations[]`; (b) file otorisasi terpisah per target; (c) satu target diganti bergantian | (a) satu sumber audit; perlu migrasi dan regression | `validate_authorization` belum bisa diperluas |
| D12 | Kategori Finding CMS | (a) reuse kategori lama dulu, tambah additive nanti; (b) langsung tambah content/workflow/permission/data_integrity | (a) risiko regresi lebih rendah | Classifier dan report mapping belum final |
| D13 | Kebijakan screenshot dashboard | (a) masking email/avatar/PII; (b) screenshot struktural tanpa data user; (c) larang screenshot dashboard | (a) + review manusia | Evidence dashboard berisiko PII |
| D14 | Launcher CMS | (a) `run_cms.ps1` manual; (b) integrasi ke installer/launcher sekarang | (a) manual dulu, installer nanti | Cara menjalankan CMS belum final |
| D15 | Bahasa UI CMS | (a) UI Indonesia, konten ID/EN; (b) UI Inggris; (c) UI bilingual | (a) sesuai pengguna lokal | Label/menu dan test case belum final |
| D16 | Cakupan event/komentar | (a) tunda; (b) masukkan events; (c) masukkan events + komentar | (a) tunda, fokus modul inti | Scope CMS bisa membesar |

### 12.3 Keputusan yang paling mendesak

Tidak ada keputusan yang menghambat U6.1 saat ini. D2, D3, D4, D5, dan D6 sudah ditetapkan pada 12.1; keputusan lain dapat diselesaikan sebelum fase yang terkait. U6.1 tetap belum dimulai dan menunggu instruksi implementasi terpisah.

### 12.4 Yang tidak diminta untuk diputuskan sekarang

- Detail desain UI (warna, layout) - mengikuti tema yang ada.
- Nama tabel/kolom final - dapat disesuaikan saat implementasi.
- Estimasi jam - disusun setelah scope disetujui.
- Integrasi installer - ditunda sampai CMS stabil.

---

## Lampiran A - File yang diperiksa pada U6.0

### A.1 Dokumen referensi

- `docs/Sample-UAT.docx` - dibaca dengan `python-docx`; 58 paragraf, 6 tabel.
- `docs/Sample-User_Guide_CMS.docx` - dibaca dengan `python-docx`; 163 paragraf, 1 tabel.

### A.2 Playground dan server

- `local_test_site/playground/index.html`
- `local_test_site/playground/assets/app.js` (pola `localStorage`, section, QA Lab)
- `local_test_site/playground/assets/styles.css` (keberadaan, bukan audit visual)
- `local_test_site/playground_server.py`
- `local_test_site/test_server.py`
- `local_test_site/403_threshold_test_server.py` (keberadaan)
- `local_test_site/redirect_test_server.py` (keberadaan)

### A.3 Source integrasi

- `agent.py` (menu 1-13)
- `core/project_manager.py`, `core/data_paths.py`, `core/path_safety.py`
- `core/authorization_manager.py`
- `core/request_safety.py`, `core/playwright_request_guard.py`, `core/access_classification.py`
- `core/findings.py`, `core/finding_classifier.py`
- `core/evidence_manager.py`, `core/report_manager.py`
- `core/test_case_model.py`, `core/test_scenario_generator.py`, `core/test_execution_engine.py`, `core/test_run_manager.py`
- `core/ai_provider.py`, `core/ai_scenario_generator.py`
- `modules/website_discovery.py`, `modules/frontend_scanner.py`, `modules/generic_uat_inspection.py`
- `modules/authentication_discovery.py`, `modules/qa_workflow.py`, `modules/documentation_generator.py`
- `config/project_template.json`, `requirements.txt`

### A.4 Test dan dokumentasi

- Daftar 54 file `tests/test_*.py`.
- `tests/test_documentation_generator.py` (ekspektasi `cms_exploration`).
- `tests/test_report_manager.py` (whitelist inspection type).
- `tests/test_authorization_manager.py` (target/scope).
- `tests/test_qa_workflow.py`, `tests/test_frontend_qa_workflow.py`.
- `tests/test_qa_playground_browser_e2e.py` (server ephemeral, port 0).
- `docs/MASTER_PROJECT_ROADMAP_ACCEPTANCE_CRITERIA.md`.
- `docs/AI_QA_Assistant_CHECKPOINT_2026-11-25_UPDATED.md`.
- `docs/AI_QA_Assistant_CHECKPOINT_2026-11-26_LIVING_QA_PLAYGROUND.md`.
- `docs/AI_QA_Assistant_U6_CMS_INSPECTION_ASSESSMENT.md`.
- `docs/AI_QA_Assistant_CHECKPOINT_2026-11-30_U5.md`.
- `docs/AI_QA_Assistant_CHECKPOINT_2026-12-01_U5_FINAL.md`.

### A.5 DataRoot

- Hanya nama proyek dan keberadaan folder yang diperiksa.
- Tidak ada pembacaan data klien, report klien, atau evidence klien.
- Tidak ada file `.docx` di DataRoot pada pemeriksaan ini.

---

## Lampiran B - Status bukti

| Klaim | Status | Dasar |
|---|---|---|
| Kedua dokumen referensi ada dan dibaca | VERIFIED | Ekstraksi `python-docx` |
| Isi struktur UAT/CMS guide | VERIFIED | Teks dan tabel aktual |
| Frontend MyDreamZone statis, tanpa backend | VERIFIED | `index.html`, `app.js`, `playground_server.py` |
| Frontend hanya memakai `localStorage` untuk tema | VERIFIED | Pencarian `localStorage` di `app.js` |
| `cms_url`/`cms_enabled` belum dipakai scanner | VERIFIED | `config/project_template.json`, `ScannerConfig` |
| Report manager belum menerima `cms_exploration` | VERIFIED | `core/report_manager.py` |
| Documentation generator mencari `cms_exploration` | VERIFIED | `modules/documentation_generator.py` |
| Guard masih single-origin | VERIFIED | `core/playwright_request_guard.py` |
| Authorization masih satu target aktif | VERIFIED | `core/authorization_manager.py` |
| Baseline 545 PASS / 3 SKIP | REPORTED | Laporan OpenCode sebelumnya; belum diukur ulang |
| CMS belum dibangun | VERIFIED | Tidak ada `local_test_site/cms/` |
| U6.0 tidak mengubah source | VERIFIED | Hanya dokumen baru dan backup dokumentasi |

---

## Lampiran C - Ringkasan keputusan desain

1. CMS lokal terpisah di port 8001, frontend tetap 8000.
2. Python stdlib + SQLite, tanpa dependency baru.
3. Server-rendered HTML, vanilla JS/CSS, tanpa build step.
4. Data CMS di `%AI_QA_DATA_DIR%/playground_cms`, terisolasi dari `projects/` klien.
5. Auth: PBKDF2, session server-side, cookie HttpOnly, CSRF. Seed administrator awal lewat input terminal tersembunyi interaktif; non-interaktif gagal tertutup; plaintext tidak pernah dicetak/disimpan (D6).
6. RBAC: dua role bawaan, Admin dan Editor (D5); otorisasi server-side pada setiap endpoint; Audit Log read-only dan tidak dapat diubah/dihapus melalui CMS.
7. Scope modul CMS v1: auth, dashboard, users/roles/permissions, pages/SEO/banners, media, articles/categories, menus, settings, audit log. Modul belum diimplementasikan (D4).
8. Event management dan comment management ditunda di luar v1.
9. Frontend integration lewat Public JSON API GET-only dengan CORS exact origin allowlist (D2) dan perubahan frontend minimal + fallback statis tanpa file JSON lokal (D3); belum diimplementasikan.
10. U6 inspection read-only: `cms_authenticate` + `cms_read`; login, navigasi GET, DOM, screenshot, evidence, finding, report; tanpa `cms_mutation`.
11. Multi-origin guard dan authorization diperluas secara aditif dengan regression.
12. Tidak ada Finding tanpa evidence; tidak ada bypass keamanan; tidak ada aksi destruktif.
13. CMS v1: JPEG/PNG/WebP; SVG ditolak; konten teks terbatas tanpa HTML bebas.
14. U6.1 mencakup role/permission dasar + proteksi route; U6.2 administrasi RBAC.
15. CRUD CMS oleh manusia/test fungsional CMS; scanner read-only; mutasi hanya data dummy dengan izin/scope.
16. Feature flag default-off; Request Safety Controller, origin guard, authorization, dan 403 stop tetap berlaku.

---

**Akhir dokumen desain U6.0. Tidak ada implementasi yang dilakukan. Menunggu review dan persetujuan pengguna.**
