# Contoh QA Report — Ringkasan DOCX 14C

| Field | Nilai |
|---|---|
| Dokumen | `docs/demo_samples/qa_report_14c_excerpt.md` |
| Sumber | DOCX demo Checkpoint 14C |
| Document ID | `DOC-20261207T035950_337444Z-8e0f34b4` |
| File sumber | `DOC-..._v0002.docx` |
| Ukuran | 1.047.858 B |
| SHA-256 | `9062E2270E890F128AF872F237D43954B981AB1F6DC2A768A0DA5F173C0E8CB0` |
| Paragraf / tabel | 40 / 6 |
| Status dokumen | `APPROVED` (setelah acknowledgment reviewer) |

Ini adalah **ringkasan isi**, bukan salinan DOCX. File DOCX biner tidak disalin ke
repository. Angka dan judul di bawah diverifikasi pada Checkpoint 15 dengan membuka
file sumber memakai `python-docx`.

## Struktur dokumen

1. `Dokumen User Acceptance Testing - Website` (judul)
2. `Daftar Isi`
3. `1. Informasi Dokumen`
4. `2. Pendahuluan`
   - `2.1 Tujuan Pengujian`
   - `2.2 Kriteria Penerimaan`
   - `2.3 Lingkup Pengujian`
   - `2.4 Ketentuan Pelaksanaan`
5. `3. Skenario Pengujian`
6. `4. Catatan Pengujian`
7. `5. Persetujuan Hasil Pengujian`
8. `Evidence observasi`

## Informasi dokumen (tabel 1)

| Field | Isi |
|---|---|
| Proyek | CP14C Local Demo |
| Aplikasi yang Diuji | Website dan fitur yang termasuk dalam lingkup proyek |
| Alamat Website | `http://127.0.0.1:8000/` |
| Versi Dokumen | Draft 1 |
| Tanggal Pembaruan | 2026-12-07 |

## Halaman terobservasi (tabel 2)

| Halaman | HTTP | Status inspeksi | Komponen |
|---|---|---|---|
| `http://127.0.0.1:8000/` | 200 | Needs Review (status inspeksi sumber: Passed) | 16 tombol; metadata komponen terdeteksi |

## Skenario pengujian (tabel 3)

| ID | Modul | Skenario | Hasil aktual (ringkas) | Status | Evidence |
|---|---|---|---|---|---|
| `TC-...-0001` | Pemuatan halaman | Page load | 3 langkah passed | Sesuai | Screenshot eksekusi |
| `TC-...-0002` | Gambar | Image inspection | 11 gambar nyata termuat; 1 placeholder | **Needs Review** (historis) | Tidak ada |
| `TC-...-0003` | Tautan | Link inspection | 12/12 tautan selesai | Sesuai | Tidak ada |
| `TC-...-0004` | Komponen UI | UI structure | navigasi/tombol terdeteksi | Sesuai | Tidak ada |

Catatan historis: `TC-...-0002` berstatus `Needs Review` pada 14C karena
`<img id="modalImage">` tanpa `src` dihitung `unverified` (BL-17). Setelah perbaikan
BL-17 pada Checkpoint 15, langkah yang sama menghasilkan
`images=11 ok=11 ... without_src=1` dan status `passed`. Demo baru diharapkan
menampilkan "Sesuai" untuk skenario ini, tetapi angka aktual harus dibaca dari run
baru.

## Rekap status (tabel 5)

| Status | Jumlah |
|---|---:|
| Sesuai | 3 |
| Tidak sesuai | 0 |
| Belum bisa dicoba | 0 |
| Belum dicoba | 0 |
| Needs Review | 1 |

## Persetujuan

Dokumen sumber berstatus `APPROVED` setelah reviewer meng-acknowledge bagian yang
belum terverifikasi. Draft awal berstatus `NEEDS_REVIEW` dengan 3 bagian unverified.
Bagian tanda tangan tetap berisi placeholder (`Diisi`) karena UAT formal belum
dilaksanakan. Ini konsisten dengan sifat demo lokal, bukan UAT produksi.

## Cara memakai contoh ini

- Tunjukkan struktur dan tingkat ketertelusuran dokumen (halaman → test case →
  actual result → evidence).
- Jelaskan bahwa status "Needs Review" pada gambar adalah temuan nyata yang sudah
  diperbaiki, bukan angka yang disembunyikan.
- Jangan menyalin status `APPROVED` atau hash DOCX ke demo baru. Setiap demo
  menghasilkan dokumen dan hash sendiri.
