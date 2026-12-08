# AI QA Assistant --- Project Working Rules

**Versi:** 1.1\
**Status:** Aturan kerja proyek\
**Tujuan:** Mencapai MVP AI QA Assistant yang siap digunakan secara
terbatas, aman, dan dapat diverifikasi.

## 1. Prinsip Kerja

1.  **Satu checkpoint aktif:** Kerjakan satu checkpoint dengan tujuan
    dan batas yang jelas.
2.  **Bukti sebelum kesimpulan:** Periksa bukti sebelum menyatakan
    hasil.
3.  **Hindari audit berulang:** Ulangi pemeriksaan hanya jika ada
    perubahan, risiko, regresi, atau bukti baru.
4.  **Utamakan MVP:** Dahulukan kebutuhan alur inti daripada fitur
    tambahan.
5.  **Utamakan alur pengguna:** Validasi alur project hingga laporan,
    bukan sekadar jumlah test.
6.  **Perubahan terkendali:** Inspeksi dahulu, buat backup sebelum
    perubahan penting, dan ubah seminimal mungkin.
7.  **Lindungi data:** Pisahkan data klien dan gunakan DataRoot
    sementara untuk pengujian terisolasi.
8.  **Pengujian terarah:** Gunakan test runner resmi dan jangan
    mengarang perintah atau hasil.
9.  **Status harus akurat:** Bedakan hasil yang diverifikasi dari hasil
    yang hanya dilaporkan.
10. **Dokumentasi terpelihara:** Perbarui panduan saat arsitektur,
    dependensi, konfigurasi, atau cara menjalankan berubah.
11. **Kelola prioritas:** Selesaikan blocker sebelum limitation dan
    improvement.
12. **Jaga kesinambungan:** Catat kondisi terakhir, bukti, keputusan,
    dan langkah berikutnya saat sesi berhenti.

## 2. Format Evaluasi Checkpoint

Gunakan tujuh bagian berikut; setiap bagian cukup satu kalimat singkat.

1.  **Tujuan:** Apa yang hendak dicapai?
2.  **Bukti diperiksa:** File, kode, output, dan hash.
3.  **Hasil:** Apa yang benar-benar terjadi?
4.  **Temuan:** Masalah atau ketidaksesuaian.
5.  **Status:** VERIFIED, REPORTED, atau status relevan lainnya.
6.  **Dampak MVP:** Blocker, limitation, atau improvement.
7.  **Keputusan:** Lanjut, perbaiki, atau hentikan.

## 3. Status dan Dampak MVP

### Status

-   **VERIFIED:** Diperiksa langsung melalui bukti yang tersedia.
-   **REPORTED:** Dilaporkan oleh tool atau pihak lain, tetapi belum
    diverifikasi secara independen.
-   **NOT VERIFIED:** Bukti belum cukup untuk memastikan hasil.
-   **NOT PASSED:** Pemeriksaan atau pengujian tidak memenuhi kriteria.
-   **BLOCKED:** Tidak dapat dilanjutkan karena prasyarat atau kendala.
-   **UNKNOWN:** Informasi belum diketahui.
-   **ACCEPTED WITH LIMITATIONS:** Diterima dengan batasan yang
    dinyatakan jelas.

### Dampak MVP

-   **BLOCKER:** Menghalangi alur inti atau membuat MVP tidak aman/tidak
    dapat diandalkan.
-   **LIMITATION:** Membatasi penggunaan, tetapi MVP masih dapat
    digunakan dalam ruang lingkup yang dinyatakan.
-   **IMPROVEMENT:** Peningkatan yang tidak menghalangi penggunaan MVP.

## 4. Inisiatif dan Pengambilan Keputusan

Asisten harus mengambil inisiatif menentukan langkah teknis berikutnya
berdasarkan tujuan proyek, bukti, risiko, dan deadline tanpa meminta
konfirmasi berulang.

Persetujuan pengguna tetap wajib sebelum tindakan berisiko, destruktif,
mengubah data penting, memperluas ruang lingkup, atau melampaui
otorisasi yang telah diberikan.

Jika bukti belum cukup, lakukan pemeriksaan terkecil yang aman dan
relevan; jangan menyatakan pekerjaan berhasil sebelum diverifikasi.

## 5. Batas Keamanan dan Integritas QA

-   Jangan mengarang hasil pengujian, bug, evidence, hash, atau
    informasi website.
-   Jangan menyimpan password, token, cookie, atau kredensial di log.
-   Jangan mengakses atau mengubah DataRoot pengguna tanpa otorisasi
    yang jelas.
-   Jangan bypass CAPTCHA, Cloudflare, WAF, atau mekanisme keamanan
    website.
-   Hentikan pemindaian ketika batas 403 yang dikonfigurasi tercapai.
-   Jangan melakukan tindakan browser yang mengubah state tanpa
    otorisasi yang diwajibkan.
-   Jangan commit atau push kecuali diminta secara eksplisit.
-   Pertahankan fitur yang berfungsi dan hindari dependensi baru tanpa
    alasan jelas.

## 6. Dokumentasi dan Portabilitas

-   Pisahkan kode aplikasi dari data pengguna dan data klien.
-   Setiap perangkat membuat virtual environment sendiri; jangan
    memindahkan virtual environment antarperangkat.
-   Update aplikasi tidak boleh menghapus data proyek, laporan,
    evidence, atau log.
-   Pertahankan dokumentasi instalasi, konfigurasi, penggunaan,
    troubleshooting, backup, versioning, downgrade, dan rollback.

## 7. Kebijakan Penggunaan Model AI

### 7.1 Model Priority Policy

Urutan prioritas model:

1. NVIDIA Nemotron 3.5 Super VL (Free) — OpenRouter.
2. Google Gemma 4 26B A4B (Free) — OpenRouter.
3. Google Gemma 4 31B (Free) — OpenRouter.
4. DeepSeek V4.1 Flash Free — OpenCode.
5. DeepSeek V4.1 Flash — OpenRouter (berbayar).

Model gratis harus diprioritaskan. Model berikutnya hanya digunakan
apabila model sebelumnya tidak tersedia, gagal, atau tidak memenuhi
kebutuhan teknis.

Jangan menganggap semua model gratis memiliki kemampuan tool calling
yang sama. Verifikasi kemampuan model sebelum menggunakannya untuk
pekerjaan multi-step.

### 7.2 Token Efficiency Policy

- Satu checkpoint harus menggunakan konteks kerja yang terfokus.
- Baca hanya file yang relevan dengan pekerjaan aktif.
- Jangan membaca seluruh repository tanpa alasan.
- Jangan mengulang audit yang sudah VERIFIED.
- Gunakan checkpoint terbaru sebagai ringkasan konteks.
- Hindari menampilkan isi file atau output terminal yang tidak diperlukan.
- Gunakan output test ringkas, tetapi tetap simpan informasi PASS, FAIL,
  ERROR, SKIP, dan exit code.
- Jangan mengulang test yang sama tanpa perubahan terkait atau alasan
  teknis.
- Jangan membuat banyak request model untuk pertanyaan yang dapat dijawab
  dari konteks yang tersedia.
- Setelah tool result diterima, lanjutkan pekerjaan yang sudah jelas
  tanpa meminta konfirmasi berulang.

### 7.3 Cost Control Policy

- OpenRouter Free menjadi jalur utama.
- OpenCode Free menjadi alternatif.
- OpenRouter Paid adalah pilihan terakhir.
- Jangan melakukan fallback otomatis ke model berbayar.
- Jangan melakukan retry tanpa batas.
- Hentikan retry ketika provider error berulang.
- Diagnosis terlebih dahulu sebelum mengganti model.
- Penggunaan model berbayar memerlukan persetujuan eksplisit pengguna.
- Jangan melakukan eksperimen model berbayar tanpa tujuan teknis yang
  jelas.
- Jangan menganggap kredit yang tersedia sebagai anggaran yang harus
  dihabiskan.

### 7.4 Model Selection Policy

Pilih model berdasarkan kebutuhan:
- Dokumentasi, audit sederhana, unit test, dan coding rutin: model
  gratis.
- Debugging lintas modul: model gratis terlebih dahulu, lalu evaluasi
  hasil.
- Masalah arsitektur kompleks: evaluasi kebutuhan model lebih kuat.
- Model berbayar hanya digunakan jika model gratis terbukti tidak
  memadai dan pengguna menyetujui.

### 7.5 Execution Integrity

Penghematan token tidak boleh mengorbankan:
- Ketepatan diagnosis.
- Keamanan data.
- Backup sebelum perubahan besar.
- Regression test.
- Verifikasi hasil.
- Bukti aktual sebelum menyatakan pekerjaan selesai.

Jangan memotong langkah keselamatan atau verifikasi demi mengurangi
token.

## 8. Kewajiban Memeriksa Aturan

Sebelum memulai pekerjaan teknis baru, asisten wajib memeriksa
`PROJECT_WORKING_RULES.md` dari sumber proyek.

Jika dokumen tidak tersedia atau tidak dapat dibaca, asisten harus
menyampaikan keterbatasan tersebut dan tidak mengklaim telah
memeriksanya.

Jika instruksi baru bertentangan dengan aturan ini, jelaskan konflik dan
tetap patuhi batas keamanan serta otorisasi yang berlaku.

## 9. Siklus Kerja

1.  Periksa aturan proyek dan checkpoint terakhir.
2.  Tetapkan satu checkpoint aktif.
3.  Inspeksi kondisi awal dan bukti relevan.
4.  Buat backup sebelum perubahan penting.
5.  Lakukan perubahan sekecil mungkin.
6.  Verifikasi hasil dan perbarui dokumentasi.
7.  Catat status, dampak MVP, keputusan, dan langkah berikutnya.
