# AI QA Assistant --- Project Roadmap Checkpoint

**Tanggal:** 29 November 2026\
**Status:** Checkpoint I selesai; roadmap Checkpoint J--N dikunci sesuai
urutan yang disepakati.

## Tujuan dokumen

Dokumen ini menjadi acuan kelanjutan proyek agar urutan dan ruang
lingkup checkpoint tidak berubah tanpa persetujuan eksplisit.

## Roadmap resmi

### 1. Checkpoint I --- Mapping Approval (SELESAI)

Review dan setujui hubungan 16 FR dengan 22 Planning Scenarios. Lengkapi
gap FR yang belum memiliki skenario.

**Hasil approval yang telah diverifikasi:** - 46 candidate mappings
ditinjau. - 31 mapping berstatus `Approved`. - 2 mapping berstatus
`Rejected`. - 13 mapping berstatus `Pending`. - 7 cross-cutting design
gaps tetap dicatat sebagai gap desain yang belum diselesaikan. - Dokumen
worksheet, keputusan approval, dan checkpoint final telah dibuat. -
Verifikasi akhir menunjukkan distribusi status 31/2/13 sesuai keputusan
yang disetujui.

**Catatan integritas:** status `Pending` tidak boleh dianggap Approved.
Tujuh design gaps tidak boleh dianggap sebagai skenario yang sudah
dirancang, diimplementasikan, atau diuji.

### 2. Checkpoint J --- Browser E2E Execution

Jalankan 16 metode E2E di Windows/Chromium, periksa hasil aktual, dan
diagnosis kegagalan.

### 3. Checkpoint K --- Component Functional Coverage

Uji 57 komponen berdasarkan perilaku sebenarnya, bukan sekadar
keberadaan selector DOM.

### 4. Checkpoint L --- Five QA Labs Validation

Validasi Normal, Negative, Accessibility, Responsive, dan Security
Behavior Lab.

### 5. Checkpoint M --- Evidence & Reporting

Pastikan screenshot, hasil test, log tersanitasi, status, dan laporan QA
tersimpan dengan benar.

### 6. Checkpoint N --- Full Regression & Release Readiness

Regression penuh, pemeriksaan keamanan, isolasi klien, backup, restore,
dan portabilitas.

## Aturan urutan dan perubahan roadmap

1.  Checkpoint berikutnya setelah I adalah **J --- Browser E2E
    Execution**.
2.  Checkpoint K, L, M, dan N dikerjakan sesuai urutan di atas.
3.  Cross-cutting design gaps dari Checkpoint I tetap menjadi pekerjaan
    yang perlu ditangani dalam tahapan yang relevan. Gap tersebut
    **tidak menggantikan atau mengubah urutan Checkpoint J--N**.
4.  Jangan mengganti nama, urutan, atau ruang lingkup checkpoint tanpa
    persetujuan eksplisit pengguna.
5.  Jika ditemukan dependensi atau hambatan, dokumentasikan sebagai
    catatan/risiko dan minta persetujuan sebelum mengubah roadmap.
6.  Hasil test hanya boleh dicatat berdasarkan eksekusi dan evidence
    aktual. Test yang baru didefinisikan tidak boleh dianggap telah
    dijalankan atau lulus.

## Aturan kerja proyek yang tetap berlaku

-   Kerjakan satu checkpoint dan satu langkah verifikasi pada satu
    waktu.
-   Jelaskan tujuan langkah dan berikan perintah yang siap disalin.
-   Tunggu output pengguna sebelum melanjutkan; jangan menganggap
    langkah berhasil tanpa verifikasi.
-   Pertahankan fitur yang sudah berfungsi dan buat backup sebelum
    perubahan besar.
-   Jangan menambah dependensi tanpa alasan yang jelas.
-   Jangan melakukan staging, commit, atau push Git kecuali diminta
    secara eksplisit.
-   Jangan mengarang hasil pengujian, bug, evidence, atau informasi
    website.
-   Jangan menyimpan password, token, cookie, atau kredensial ke log.
-   Pisahkan data setiap klien.
-   Jangan bypass CAPTCHA, Cloudflare, WAF, atau mekanisme keamanan.
    Hentikan pemindaian ketika batas 403 yang dikonfigurasi tercapai.
-   Update dokumentasi ketika arsitektur, dependensi, atau cara
    menjalankan aplikasi berubah.
-   Kode aplikasi harus terpisah dari data pengguna/klien; update tidak
    boleh menghapus data proyek, laporan, evidence, atau log.
-   Setiap script batch/one-off harus disimpan di
    `C:\Users\ASUS\Projects\Script_batch`, bukan di Downloads atau root
    repository.
-   Setiap checkpoint `.md` baru harus mencantumkan kembali kebijakan
    lokasi penyimpanan script tersebut.
-   Jangan memindahkan virtual environment antarperangkat; setiap laptop
    membuat environment sendiri.

## Status sesi

**Checkpoint I --- Mapping Approval: SELESAI.**\
**Checkpoint berikutnya: Checkpoint J --- Browser E2E Execution.**\
Belum ada staging, commit, atau push Git sebagai bagian dari
penyelesaian Checkpoint I.
