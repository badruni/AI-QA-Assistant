# AI QA Assistant — Checkpoint Diskusi Prioritas
**Tanggal:** 10 Desember 2026  
**Status:** REPORTED / DECISIONS RECORDED — belum ada perubahan pada repository atau Git.

## 1. Tujuan
Mencatat keputusan prioritas pengembangan AI QA Assistant untuk dua laptop, pengujian website klien yang menggunakan Cloudflare, dan dukungan mode AI/non-AI.

## 2. Bukti diperiksa
- `PROJECT_WORKING_RULES.md` versi 1.1: satu checkpoint aktif, bukti sebelum kesimpulan, larangan bypass CAPTCHA/Cloudflare/WAF, pemisahan data, dan larangan commit/push tanpa permintaan eksplisit.
- Ringkasan audit Git untracked 10 Desember 2026: 488 file dan 5 folder (493 item), sekitar 28.310.079 byte; kategori browser profile mencakup 71,4%.
- Hasil F1 yang dilaporkan: 693 test, 692 passed, 1 skipped, 0 failed/errors. Ini baseline sebelumnya, bukan pengujian pada checkpoint diskusi ini.
- Status Git terakhir yang diketahui: branch `master`, HEAD dan local `origin/master` sama-sama `c196a26d3c94a492785f4be7915d44d4422c87f4`. Kondisi aktual wajib diperiksa ulang.

## 3. Hasil dan keputusan

### A. Git hygiene dan workflow dua laptop — P0
Pengembangan dilakukan pada laptop kantor dan laptop rumah. Risiko utama adalah source, test, konfigurasi non-rahasia, atau dokumentasi penting tidak masuk Git sehingga kedua perangkat berbeda.

Keputusan:
1. Tindak lanjuti audit untracked per file/folder; jangan gunakan `git add .` atau `git add -A`.
2. Source code, automated tests, dokumentasi proyek, dan konfigurasi template yang diperlukan dipertimbangkan untuk dilacak Git.
3. Browser profiles, cookies, session data, kredensial, virtual environments, cache, log lokal, evidence/data klien privat, dan artefak sementara tidak otomatis dimasukkan ke Git.
4. Setiap laptop membuat virtual environment sendiri; jangan memindahkan `.venv`.
5. Sebelum pindah laptop: periksa branch dan `git status`, klasifikasikan perubahan, jalankan test relevan, stage hanya file yang ditinjau, lalu commit/push hanya jika diminta pengguna.
6. Laptop tujuan melakukan fetch/pull, memverifikasi branch dan commit, menyiapkan environment lokal, lalu menjalankan regression test.
7. Hindari mengedit file yang sama secara bersamaan tanpa koordinasi. Git tidak menyinkronkan data lokal yang memang dikecualikan.

### B. Cloudflare dan website klien — P1
Pengujian frontend selama ini menggunakan QA Playground lokal. Target penggunaan berikutnya mencakup website klien yang mungkin menggunakan Cloudflare atau proteksi anti-bot.

Keputusan:
1. Lakukan assessment kompatibilitas sebelum mengubah scanner.
2. Pengujian hanya pada website yang secara eksplisit diizinkan klien, dengan scope dan batas request yang disepakati.
3. Dilarang bypass CAPTCHA, Cloudflare Challenge, WAF, rate limit, atau mekanisme anti-bot.
4. Scanner perlu membedakan HTTP status, access denied/403, challenge page, CAPTCHA/interstitial, timeout, network error, dan kegagalan browser jika bukti teknis memungkinkan.
5. Jika proteksi menghalangi pengujian, scanner berhenti atau menandai hasil sebagai blocked/manual intervention required; jangan menyebutnya bug website tanpa bukti.
6. Utamakan staging, allowlisting resmi oleh pemilik website, atau akun/test window khusus yang disetujui. Ini adalah akses resmi, bukan bypass.
7. Catat URL, waktu, status, alasan berhenti, dan evidence aman tanpa menyimpan cookie, token, atau kredensial.

### C. Mode AI dan non-AI — P2/P3
Aplikasi harus dapat berjalan dengan AI maupun tanpa AI.

**Mode non-AI**
- Tetap menjalankan scan, page inspection, test execution, evidence collection, dan pelaporan deterministik sesuai kemampuan implementasi.
- Deskripsi website/laporan didasarkan pada fakta yang dikumpulkan: URL, title, heading, struktur halaman, metadata, dan hasil pengujian.
- Output boleh lebih teknis, tetapi tidak boleh mengarang konteks.

**Mode AI**
- AI merangkum dan menjelaskan website berdasarkan data inspeksi yang diberikan.
- AI memperkaya konteks test case, UAT Report, dan User Guide agar lebih profesional.
- AI tidak boleh mengarang fitur, alur bisnis, peran pengguna, atau hasil pengujian.
- Kesimpulan harus dapat ditelusuri ke evidence; inferensi harus ditandai sebagai inferensi/perlu konfirmasi.
- Jika provider/API tidak tersedia, alur deterministik non-AI tetap berfungsi.

Sebelum mengonfigurasi API key atau mengubah kode, audit read-only implementasi aktif AI Provider, AI Scenario Generator, konfigurasi, integrasi scanner, repository test case, execution engine, evidence, dan reporting. Jangan membaca atau mencetak nilai secret.

## 4. Batas versi dan roadmap prioritas

### V1 — Fokus produk saat ini
V1 berfokus pada **website scanning, frontend functional testing, dan pembuatan dokumen UAT serta User Guide**, dengan dukungan mode AI dan non-AI.

| Urutan | Checkpoint V1 | Ruang lingkup |
|---|---|---|
| P0 | GIT-HYGIENE-AND-DUAL-LAPTOP | Klasifikasi untracked, tinjau `.gitignore`, workflow sinkronisasi, verifikasi Git. |
| P1 | CLOUDFLARE-COMPATIBILITY-ASSESSMENT | Audit request guard, klasifikasi challenge/403, batas request, stop conditions, dan prosedur pengujian resmi. |
| P2 | BROWSER-PROFILE-SESSION-MANAGEMENT | Evaluasi browser profile persisten dan sesi login manual yang sah untuk functional testing. |
| P3 | AI-GENERATION-READINESS-AUDIT | Audit AI Provider, Scenario Generator, dan integrasi end-to-end. |
| P4 | AI-NONAI-DOCUMENTATION-QUALITY | Standar faktualitas dan kualitas UAT Report/User Guide pada kedua mode. |
| P5 | CLIENT-FRONTEND-END-TO-END | Uji alur scan → inspection → test case → execution → evidence → report pada website yang diizinkan. |
| P6 | CMS-TESTING | Tetap ditunda sampai alur frontend utama stabil; bukan fokus utama V1 saat ini. |
| P7 | V1-RELEASE-PORTABILITY | Versioning, backup, rollback, updater, distribusi, dan kesiapan penggunaan di dua laptop. |

### V2 — Security Testing
**Security Assessment / Security Testing ditetapkan sebagai pengembangan V2, bukan ruang lingkup V1.**

Ruang lingkup konseptual V2:
- S1 — Passive: security headers, TLS configuration, cookie flags, dan informasi teknologi yang terekspos.
- S2 — Controlled: autentikasi, otorisasi, session handling, input validation, dan konfigurasi keamanan menggunakan akun serta data uji yang disetujui.
- S3 — Advanced: pengujian kerentanan lebih mendalam hanya dengan izin tertulis, scope, lingkungan, dan batas dampak yang jelas.

V2 harus memiliki scope/otorisasi terpisah dari functional testing. Tidak boleh melakukan pengujian destruktif, pencurian/eksfiltrasi data, persistence, atau aktivitas di luar scope. Evaluasi Cloudflare/WAF hanya dilakukan sesuai otorisasi; penetapan V2 tidak memberikan izin untuk melewati proteksi.

### Di luar scope V1
- Security Assessment Engine dan seluruh workflow security testing.
- Pengujian eksploitasi atau validasi kerentanan tingkat lanjut.
- Fitur yang bertujuan menghindari atau menyamarkan automation dari sistem anti-bot.

V1 tetap wajib menghormati CAPTCHA, Cloudflare Challenge, WAF, dan rate limit. Jika proteksi menghalangi pengujian, scanner harus berhenti atau menandai hasil sebagai blocked/manual intervention required.

## 5. Proses tambahan
1. **Git baseline:** awal sesi periksa branch, HEAD, `git status`, dan remote tracking status.
2. **Change classification:** klasifikasikan file menjadi source/docs/tests, local-only data, generated artifacts, secrets, atau unknown.
3. **Pre-handoff gate:** sebelum pindah laptop, pastikan perubahan penting ditinjau, diuji, dan—jika diizinkan—dicommit serta dipush; catat commit hash.
4. **Post-pull verification:** verifikasi commit, environment, dependency, dan regression tests di laptop tujuan.
5. **Regression gate:** test target dahulu, kemudian full suite sesuai runner resmi.
6. **Evidence integrity:** pisahkan observed, inferred, blocked, dan not tested.
7. **Provider fallback:** kegagalan AI tidak boleh menggagalkan kemampuan scanner deterministik.
8. **Client authorization:** catat izin, domain, staging/production, batas request, akun uji, jadwal, dan kontak eskalasi.
9. **Documentation consistency:** perbarui panduan saat arsitektur, dependensi, konfigurasi, atau alur operasi berubah.

## 6. Temuan dan risiko
- Mayoritas item untracked yang dilaporkan adalah browser profile dan berpotensi memuat cookies/session data; tetap lokal.
- Tidak semua untracked adalah sampah; dokumentasi, checkpoint, source candidate, dan backup harus ditinjau satu per satu.
- Workflow dua laptop dan cakupan `.gitignore` belum diverifikasi.
- Automated Frontend Testing baru diketahui pernah dijalankan terhadap QA Playground lokal; kompatibilitas Cloudflare belum diverifikasi.
- Kesiapan AI generation belum diverifikasi dari implementasi aktif.
- Tidak ada source code, konfigurasi, Git state, DataRoot, atau file klien yang diubah dalam diskusi ini.

## 7. Evaluasi checkpoint
- **Tujuan:** Menetapkan prioritas untuk dua laptop, Cloudflare, dan dukungan AI/non-AI.
- **Bukti diperiksa:** Aturan kerja proyek dan ringkasan audit Git/F1 yang tersedia.
- **Hasil:** Keputusan dan urutan prioritas dicatat dalam dokumen ini.
- **Temuan:** Audit untracked perlu ditindaklanjuti; Cloudflare compatibility dan AI readiness belum diverifikasi.
- **Status:** REPORTED / DECISIONS RECORDED.
- **Dampak MVP:** Git synchronization berpotensi BLOCKER untuk pengembangan dua laptop; Cloudflare compatibility adalah LIMITATION untuk website klien; kualitas dokumentasi AI adalah IMPROVEMENT sampai pipeline diverifikasi.
- **Keputusan:** Mulai dari P0 Git hygiene. Satu checkpoint pada satu waktu. Jangan stage, commit, push, delete, atau mengubah `.gitignore` sebelum klasifikasi dan persetujuan tindakan yang diperlukan.

## 8. Langkah berikutnya
Mulai `GIT-HYGIENE-AND-DUAL-LAPTOP` dengan audit read-only kondisi Git terkini pada laptop aktif. Cocokkan seluruh untracked dengan keputusan: keep tracked, keep local, archive/review, atau ignore. Jangan melakukan perubahan massal.


## 9. Addendum — Browser Profile, Cloudflare, dan Security Testing
**Tanggal addendum:** 10 Desember 2026  
**Status:** DECISION RECORDED — desain belum diimplementasikan atau diuji.

### A. Functional testing dengan browser profile
Pengguna mengingatkan rencana penggunaan browser berbasis profile agar sesi login dapat digunakan kembali untuk functional testing website klien.

Keputusan desain:
1. Sediakan browser profile persisten yang terisolasi per proyek/klien.
2. Login dilakukan secara manual oleh pengguna melalui browser yang sesuai.
3. Sesi dapat digunakan kembali selama masih valid dan pemilik website mengizinkannya.
4. Jika sesi kedaluwarsa, CAPTCHA/Cloudflare Challenge muncul, atau akses ditolak, hentikan automation dan minta intervensi/otorisasi pengguna.
5. Jangan menyimpan cookies, token, password, atau kredensial di Git, log, laporan, maupun evidence.
6. Profile browser harus berada di data lokal yang terlindungi dan tidak boleh disertakan dalam source repository atau paket distribusi.
7. Jangan mengubah fingerprint, menyamarkan automation, atau menggunakan teknik untuk mengelabui deteksi bot.
8. Browser profile yang telah login bukan jaminan Cloudflare akan mengizinkan automation; kebijakan dan pemeriksaan proteksi tetap berlaku.

Tujuan desain ini adalah menggunakan sesi pengguna yang sah untuk menguji alur fungsional yang diizinkan, bukan membuat automation tidak terdeteksi.

### B. Security testing sebagai fitur terpisah
Pengguna ingin menambahkan fitur khusus security testing untuk menilai kelemahan website klien dan membantu perbaikannya.

Rancangan tingkat pengujian:
- **S1 — Passive:** pemeriksaan security headers, TLS configuration, cookie flags, dan informasi teknologi yang terekspos, tanpa eksploitasi.
- **S2 — Controlled:** validasi autentikasi, otorisasi, session handling, input validation, dan konfigurasi keamanan menggunakan akun serta data uji yang disetujui.
- **S3 — Advanced:** pengujian kerentanan lebih mendalam hanya dengan izin tertulis, scope, lingkungan, dan batas dampak yang jelas.

Batas operasional:
1. Security assessment harus terpisah dari functional testing dan memiliki konfigurasi scope/otorisasi sendiri.
2. Tidak melakukan pengujian destruktif, pencurian/eksfiltrasi data, persistence, atau aktivitas di luar scope.
3. Tidak menganggap otorisasi functional testing otomatis mencakup security testing.
4. Evaluasi Cloudflare/WAF dilakukan sesuai otorisasi dan prosedur yang disepakati; tidak otomatis memberi izin untuk melewati proteksi.
5. Temuan harus didukung evidence, langkah reproduksi yang aman, tingkat keyakinan, dampak, dan rekomendasi perbaikan.
6. Hasil yang terhalang proteksi harus dilaporkan sebagai blocked/not tested, bukan sebagai kerentanan atau bug tanpa bukti.

### C. Komponen arsitektur yang perlu dievaluasi
- **Functional Testing Engine:** menjalankan test case frontend dan CMS.
- **Browser Session Manager:** mengelola profile dan sesi login terisolasi per proyek/klien.
- **Security Assessment Engine:** menjalankan pemeriksaan keamanan sesuai scope.
- **Evidence Manager:** menyimpan screenshot, hasil pemeriksaan, dan metadata secara aman.
- **AI Analysis & Documentation:** menjelaskan hasil, menyusun rekomendasi, dan menghasilkan laporan profesional berdasarkan evidence.

Komponen di atas merupakan rancangan konseptual, bukan klaim bahwa modul-modul tersebut sudah tersedia.

### D. Dampak pada roadmap dan batas versi
- `BROWSER-PROFILE-SESSION-MANAGEMENT` menjadi bagian V1 setelah P0 Git hygiene dan assessment Cloudflare.
- Security Assessment / Security Testing dipindahkan sepenuhnya ke V2; tidak menjadi deliverable V1.
- Cloudflare compatibility tetap menjadi pekerjaan V1 karena scanner fungsional harus mengetahui kapan akses diizinkan, ditolak, atau membutuhkan intervensi manusia.
- Browser profile pada V1 hanya untuk sesi pengguna yang sah dan functional testing yang diotorisasi; bukan untuk menghindari deteksi bot.
- Security testing V2 tidak menggantikan functional testing dan tidak boleh memperluas izin pengujian tanpa persetujuan klien.

### E. Evaluasi addendum
- **Tujuan:** Mencatat kebutuhan browser profile untuk functional testing dan rencana security testing terpisah.
- **Bukti diperiksa:** Pernyataan dan keputusan pengguna dalam diskusi 10 Desember 2026.
- **Hasil:** Batas desain dan komponen konseptual dicatat.
- **Temuan:** Belum ada verifikasi implementasi browser profile persisten atau security assessment engine.
- **Status:** DECISION RECORDED / NOT IMPLEMENTED.
- **Dampak MVP:** Browser session reuse merupakan kebutuhan V1 untuk skenario functional testing yang memerlukan login; security assessment secara eksplisit berada di V2.
- **Keputusan:** Jangan implementasikan bypass anti-bot. Audit arsitektur browser/session sebagai bagian V1 setelah P0 Git hygiene. Tunda implementasi security testing sampai perencanaan V2.


## 10. Addendum — Penetapan Batas V1 dan V2
**Tanggal:** 10 Desember 2026  
**Status:** DECISION RECORDED.

Keputusan pengguna:
1. **V1** difokuskan pada scanner dan pembuatan dokumen **UAT Report serta User Guide**.
2. V1 harus fleksibel berjalan dengan AI maupun tanpa AI. AI memperkaya penjelasan website dan kualitas dokumen berdasarkan data/evidence yang tersedia; mode non-AI tetap menghasilkan output deterministik.
3. Browser profile/session reuse untuk functional testing yang sah tetap termasuk kebutuhan V1, dengan batas Cloudflare/anti-bot yang sudah dicatat.
4. **Security Testing ditetapkan sebagai pengembangan V2** dan dikeluarkan dari deliverable V1.
5. Rencana S1 Passive, S2 Controlled, dan S3 Advanced menjadi bahan perencanaan V2, bukan pekerjaan implementasi saat ini.
6. CMS testing tetap deferred sampai alur frontend utama V1 stabil.

Evaluasi:
- **Tujuan:** Memisahkan fokus deliverable V1 dari pengembangan security testing V2.
- **Bukti diperiksa:** Instruksi eksplisit pengguna pada diskusi 10 Desember 2026.
- **Hasil:** Batas versi dan prioritas roadmap diperbarui pada checkpoint ini.
- **Temuan:** Implementasi V1 tetap perlu diaudit dan diverifikasi; keputusan roadmap bukan bukti bahwa fitur sudah selesai.
- **Status:** DECISION RECORDED / NOT IMPLEMENTED.
- **Dampak MVP:** Mengurangi scope creep dan menjaga fokus V1 pada scanner serta dokumentasi UAT/User Guide.
- **Keputusan:** Prioritaskan P0 Git hygiene; setelah itu lanjutkan checkpoint V1 sesuai roadmap. Security Testing hanya masuk backlog V2.
