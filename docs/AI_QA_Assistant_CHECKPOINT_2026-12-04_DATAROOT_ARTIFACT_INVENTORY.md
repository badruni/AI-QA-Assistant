# AI QA Assistant — Checkpoint: DataRoot Artifact Inventory and Cleanup Preparation

**Document ID:** AI_QA_Assistant_CHECKPOINT_2026-12-04_DATAROOT_ARTIFACT_INVENTORY
**Date:** 4 December 2026 (Asia/Jakarta)
**Checkpoint type:** Read-only inventory
**Protocol applied:** `docs/OPENCODE_WORKING_PROTOCOL.md` v1.1
**Scope:** Read-only. No file was changed, moved, or deleted.

---

## 1. Ringkasan

Empat folder target (`GUIDE`, `DEMO`, `EVP`, `UATP`) di `C:\Users\ASUS\AI_QA_Assistant_Data\projects\` **hanya berisi folder `documentation/`**. Tidak ada `project_config.json`, `reports/`, `evidence/`, `qa_tests/`, `authorization/`, atau `browser_profile/`. Seluruh isi adalah artefak uji (dokumen JSON + DOCX) yang dibuat oleh test suite ketika `AI_QA_DATA_DIR` menunjuk ke DataRoot pengguna.

**Klasifikasi keseluruhan: VERIFIED TEST ARTIFACT** (keempat folder).

Tidak ada data pengguna, kredensial, token, cookie, authorization record, atau browser profile di keempat folder.

---

## 2. Inventarisasi per Folder

### 2.1 GUIDE (VERIFIED TEST ARTIFACT)

- **Asal:** `tests/test_demo_output_quality.py` → `TestGuideDOCXExport` (pid="GUIDE"), dijalankan 4 kali (08:26:27–08:27:02).
- **Isi:** 4 subfolder dokumentasi, masing-masing `v0001.json`, `v0002.json`, `manifest.json`, `*_v0002.docx`.
- **Document type:** `User_Guide_Web` (semua).
- **Status:** `APPROVED` (v2, 3 resolved unverified).
- **Ukuran total:** ~4 × 38 KB DOCX + ~4 × 13 KB JSON ≈ 200 KB.
- **Tidak ada:** project_config, reports, evidence, qa_tests, authorization, browser_profile.

### 2.2 DEMO (VERIFIED TEST ARTIFACT)

- **Asal:** `tests/test_demo_integration_checkpoint4.py` (pid="DEMO").
- **Isi:** 15 subfolder dokumentasi (berbagai jenis: UAT_Web, UAT_Web v2, User_Guide_CMS, User_Guide_Web).
- **Document types:** `UAT_Web`, `User_Guide_Web`, `User_Guide_CMS`.
- **Ukuran total:** ~15 × (4–10 KB) ≈ 90 KB.
- **Tidak ada:** project_config, reports, evidence, qa_tests, authorization, browser_profile.

### 2.3 EVP (VERIFIED TEST ARTIFACT)

- **Asal:** `tests/test_demo_output_quality.py` → `TestEvidenceTraceability` (pid="EVP"), 2 run.
- **Isi:** 2 subfolder dokumentasi, `UAT_Web`, v1.
- **Ukuran total:** ~2 × 10 KB ≈ 20 KB.
- **Tidak ada:** project_config, reports, evidence, qa_tests, authorization, browser_profile.

### 2.4 UATP (VERIFIED TEST ARTIFACT)

- **Asal:** `tests/test_demo_output_quality.py` → `TestUATPageMapping` (pid="UATP"), 8 run (4 kondisi × 2).
- **Isi:** 8 subfolder dokumentasi, `UAT_Web`, v1.
- **Ukuran total:** ~8 × 10 KB ≈ 80 KB.
- **Tidak ada:** project_config, reports, evidence, qa_tests, authorization, browser_profile.

---

## 3. File yang Belum Diketahui Asalnya

Tidak ada. Semua artefak dapat ditelusuri ke test file dan project ID yang sesuai. Tidak ada file yang tidak teridentifikasi.

---

## 4. Risiko Kehilangan Data

- **Risiko kehilangan data pengguna: RENDAH.** Keempat folder tidak berisi data pengguna, konfigurasi proyek, report, evidence, test case, test run, authorization, atau browser profile. Menghapusnya hanya menghilangkan artefak uji.
- **Risiko kehilangan bukti audit: RENDAH.** Artefak ini tidak diperlukan untuk operasi aplikasi; checkpoint report sudah mendokumentasikan hasilnya.

---

## 5. Rekomendasi Backup

Sebelum pembersihan, buat backup timestamped:

```
backups/before_test_artifact_cleanup_YYYYMMDD_HHMMSS/
  projects/GUIDE/
  projects/DEMO/
  projects/EVP/
  projects/UATP/
  SHA256_BEFORE.txt
```

Verifikasi hash setelah copy. Jangan overwrite backup lama.

---

## 6. Rencana Pembersihan yang Aman

1. Buat backup timestamped (lihat Section 5).
2. Verifikasi hash backup.
3. Hapus hanya keempat folder (`GUIDE`, `DEMO`, `EVP`, `UATP`) dari `C:\Users\ASUS\AI_QA_Assistant_Data\projects\`.
4. Jangan menyentuh folder lain (`001`, `QA-DEMO-001`, `LOCAL_SCANNER_TEST`, dll.).
5. Verifikasi DataRoot tetap valid (launcher dapat membuat folder yang diperlukan).
6. Catat hasil di checkpoint berikutnya.

**Catatan:** Pembersihan **belum** dilakukan dalam checkpoint ini (read-only). Operator dapat melakukannya setelah backup diverifikasi.

---

## 7. Status Akhir

**VERIFIED**

Keempat folder teridentifikasi sebagai VERIFIED TEST ARTIFACT. Tidak ada data pengguna. Tidak ada kredensial, token, cookie, authorization record, atau browser profile. Rencana backup dan pembersihan disediakan.
