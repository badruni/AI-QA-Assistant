# AI QA Assistant — Checkpoint 2026-11-30

## Cara kerja yang wajib diikuti

Pengguna meminta agar setiap balasan pengerjaan bersifat langsung dan dapat dieksekusi. Pengguna tidak bisa coding dan tidak ingin penjelasan teknis panjang atau pemeriksaan kecil berulang.

- Setiap langkah pengerjaan harus disertai perintah siap salin, file `.bat` siap jalankan, atau instruksi ZIP yang jelas.
- Jika perlu analisis, utamakan satu ZIP berisi seluruh file relevan agar dapat dianalisis sekaligus.
- Jika perlu fixing/implementasi, siapkan file batch atau skrip siap eksekusi; jangan meminta pengguna menulis atau mengedit kode manual.
- Kerjakan satu checkpoint pada satu waktu dan tunggu hasil eksekusi sebelum melanjutkan.
- Jangan mengklaim berhasil sebelum hasilnya diverifikasi.
- Sebelum perubahan besar, buat backup.
- Pertahankan fitur yang sudah berfungsi dan jangan menambah dependensi tanpa alasan.
- Saat pengguna menghentikan sesi, buat checkpoint `.md` terbaru.

## Lingkungan proyek

- Proyek: `C:\Users\ASUS\Projects\AI-QA-Assistant`
- Folder skrip pendukung: `C:\Users\ASUS\Projects\Script_batch`
- Virtual environment scanner: `.venv-scanner`
- Browser automation: Playwright 1.65.1 dan Chromium telah tersedia di environment scanner menurut riwayat proyek.
- Local test site yang sedang diuji: `local_test_site\playground`

## Pekerjaan CMP010 — Carousel pointer events

### Penyebab yang telah dibuktikan

Native HTML image drag pada `img#heroSlideImage` memicu `dragstart`, lalu browser mengirim `pointercancel`. Akibatnya handler `pointerup` carousel tidak menerima akhir gesture dan slide tidak berpindah.

Uji A/B sebelumnya menunjukkan:
- Dengan `draggable=True`: native drag dimulai, pointer dibatalkan, slide tetap.
- Dengan `draggable=False`: pointerup diterima dan slide berpindah.

### Perubahan yang diterapkan

Pada `local_test_site\playground\index.html`, elemen `img#heroSlideImage` diberi atribut:

```html
 draggable="false"
```

Backup dibuat di folder:

`backups\before_cmp010_drag_fix_20261130_003231\index.html`

Hash SHA256 file asli dan backup cocok:

`7796BC1002A6F2F4DA1892FC0087E167BA8838CD96A494C7DB5D31E61C36A959`

### Pengujian regresi

File yang disiapkan:
- `CMP010_Regression_Test.py`
- `Run_CMP010_Regression.bat`

Hasil dari `CMP010_regression_result.json`:

- Total PASS: **11**
- Total FAIL: **0**

Rincian:
1. Image native drag disabled — PASS (`draggable=False`)
2. Initial carousel state — PASS (`active slide index=0`)
3. Mouse horizontal swipe changes slide — PASS (`active=1`, event `pointerdown`, `pointerup`)
4. Mouse swipe does not start native drag — PASS
5. Next arrow — PASS (`active=2`)
6. Previous arrow — PASS (`active=1`)
7. Carousel dots select matching slide — PASS (`dot count=4`, `active=3`)
8. Keyboard ArrowRight and ArrowLeft — PASS
9. Mobile horizontal touch swipe — PASS (`active=1`)
10. Mobile vertical page pan remains allowed — PASS (`touch-action=pan-y`)
11. No uncaught JavaScript page errors — PASS

### Status

**CMP010 SELESAI / PASS**, berdasarkan 11 pengujian regresi dengan 0 kegagalan. Tidak diperlukan perubahan tambahan pada HTML, CSS, atau JavaScript untuk CMP010.

## Catatan untuk sesi berikutnya

Lanjutkan pekerjaan AI QA Assistant dari checkpoint proyek sebelumnya. Jangan menganggap ada pekerjaan lanjutan tertentu tanpa merujuk checkpoint dan kondisi file terbaru. Saat meminta bahan analisis, minta satu ZIP yang berisi file relevan. Saat implementasi diperlukan, buatkan skrip atau `.bat` siap eksekusi.
