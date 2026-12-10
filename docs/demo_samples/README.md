# Contoh Data Demo — Checkpoint 14C

Folder ini berisi **salinan byte-identik** sebagian artefak demo lokal Checkpoint 14C
(7 Desember 2026). Tujuannya agar contoh data dan evidence tetap tersedia sebagai
acuan setelah folder sementara `%TEMP%` dibersihkan.

- Target demo: `http://127.0.0.1:8000/` (loopback).
- DataRoot sumber: `C:\Users\rbz-01-pc\AppData\Local\Temp\cp14c_run_20261207_105932\data_root`.
- Proyek: `CP14CDEMO` — `CP14C Local Demo`.
- Tidak ada kredensial, cookie, token, atau data klien nyata di dalam contoh ini.
- Salinan tidak diubah; nama file diberi akhiran `.14c` agar jelas asalnya.

## Daftar file

| File | Asal (relatif terhadap folder proyek 14C) | Ukuran | SHA-256 |
|---|---|---:|---|
| `project_config.14c.json` | `project_config.json` | 427 B | `D065E0F900A29DE8AC2590CFFD795A59E6E5A2DFCD5D4D0B2DA0CFF7C8737242` |
| `authorization.14c.json` | `authorization\authorization.json` | 845 B | `E81FBB916252399B4C970809F14845A0854150B19E012A8FADC0E50EC2C43456` |
| `test_cases.14c.json` | `qa_tests\test_cases.json` | 5.338 B | `080766BB678484E43C956C50FB1524F3169C45CB232EF2F1A2309D06278C37E2` |
| `evidence_index.14c.json` | `evidence\evidence_index.json` | 3.367 B | `3CA9621D2961818B7285678949FC7B140988CEE9CD3EE40D79F7CD052C11F90A` |

Ringkasan isi QA report DOCX (bukan salinan biner) ada di
`qa_report_14c_excerpt.md`.

Semua hash di atas dihitung ulang pada 7 Desember 2026 dan cocok dengan sumber 14C.

## Catatan keadaan artefak

1. `test_cases.14c.json` adalah keadaan **akhir** demo: keempat test case sudah
   `approved`. Pada langkah 6 demo 14C, hanya tiga yang disetujui dan
   `TC-...-0004` sengaja ditahan sebagai `needs_review`. Demo baru akan
   mereproduksi urutan itu dari awal; lihat `docs/DEMO_GUIDE.md`.
2. `evidence_index.14c.json` memuat lima evidence screenshot dengan SHA-256 yang
   sama (`9ce087d3...`) karena semuanya menangkap halaman statis yang sama pada
   viewport yang sama.
3. Path `file_path` di dalam indeks bersifat relatif terhadap folder `evidence/`
   proyek. Path absolut sumber 14C tidak disalin.
4. Contoh ini bukan bukti untuk situs eksternal dan tidak boleh dipakai sebagai
   klaim hasil pengujian selain Playground lokal.

## Cara memakai

- Sebagai pembanding bentuk data saat menjelaskan struktur proyek, otorisasi,
  test case, dan evidence.
- Jangan menyalin hash atau status 14C ke laporan demo baru. Setiap demo harus
  menghasilkan artefak sendiri di DataRoot baru dan diverifikasi ulang.
