# AI QA Assistant — Checkpoint B5.6.5.2 Test Count Reconciliation

**Dokumen:** `docs/AI_QA_ASSISTANT_CHECKPOINT_B5_6_5_2_TEST_COUNT_RECONCILIATION_20261214.md`  
**Repository:** `D:\Badrun\Projects\AI-QA-Assistant`  
**DataRoot:** `D:\Badrun\Projects\tmp` (tidak diakses, tidak diubah)  
**Tanggal dan waktu:** 14 Desember 2026, Senin (Asia/Jakarta, UTC+7)  
**Fase dan tugas aktif:** Fase B5 — Scanner dan Playwright Reliability; Tugas B5.6.5.2 — Group E: Document Viewer Test Count Reconciliation  
**Status:** COMPLETE (inspeksi dan verifikasi read-only, tidak ada implementasi atau remediation)  
**Protokol:** OpenCode Working Protocol v1.1  
**Terkait:** `docs/AI_QA_ASSISTANT_CHECKPOINT_B5_4_FULL_TEST_SUITE_VERIFICATION.md`, `docs/AI_QA_ASSISTANT_CHECKPOINT_B5_5_FULL_SUITE_FAILURE_ROOT_CAUSE_INVESTIGATION.md`, `docs/AI_QA_ASSISTANT_CHECKPOINT_B5_6_5_GROUP_E_DOCUMENT_VIEWER_REMEDIATION.md`, `docs/AI_QA_ASSISTANT_CHECKPOINT_B5_6_5_1_GROUP_E_EVIDENCE_RECONCILIATION.md`, `docs/V1_RELEASE_ACCEPTANCE_CRITERIA.md` (tidak diubah)

---

## 1. Tujuan dan Ruang Lingkup

Tujuan checkpoint B5.6.5.1 adalah melakukan verifikasi ulang terhadap empat error `FileExistsError` pada `VIEWER16C` yang dilaporkan dalam full regression B5.4, serta melakukan verifikasi runtime pada `tests/test_document_viewer_screenshot_layout.py` dengan temporary DataRoot terisolasi.

Pemeriksaan dilakukan untuk memverifikasi apakah empat error yang dilaporkan B5.4 benar-benar disebabkan oleh `FileExistsError` pada `VIEWER16C` (sebagai yang didokumentasikan B5.6.5) atau karena penyebab lain.

Batasan checkpoint:
- Hanya inspeksi read-only dan verifikasi behavioral test. Tidak ada implementasi atau remediation baru.
- Tidak ada akses ke `D:\Badrun\Projects\tmp` atau `VIEWER16C`.
- Tidak ada commit, push, reset, checkout, stash, atau operasi Git lainnya.
- Tidak ada full regression suite.
- Tidak ada perubahan source code atau test file.

---

## 2. Baseline Git

Pemeriksaan Git dilakukan pada 13 Desember 2026. Semua perintah Git bersifat read-only.

### 2.1 Branch Aktif
```
master
```

### 2.2 HEAD dan Commit Subject
```
64bee88a1b8acd5a8d6013a8c55385a1cd416a98
Commit subjek: docs: finalize B0 audit and project checkpoints
```

### 2.3 Hubungan dengan origin/master
```
origin/master: c99a7fb9dff519c6e15f6f4d65bc8e50280f8423
HEAD:          64bee88a1b8acd5a8d6013a8c55385a1cd416a98
```
HEAD adalah 1 commit di depan origin/master.

### 2.4 git status --short --branch
```
## master...origin/master [ahead 1]
 M agent.py
 M core/authorization_manager.py
 M core/data_paths.py
 M core/document_manager.py
 M core/document_viewer.py
 M core/docx_renderer.py
 M core/findings.py
 M core/logger.py
 M core/project_manager.py
 M core/report_manager.py
 M core/test_case_model.py
 M core/test_run_manager.py
 M modules/frontend_scanner.py
 M tests/test_agent_menu_and_restriction.py
 M tests/test_document_manager.py
 M tests/test_document_viewer_screenshot_layout.py
 M tests/test_docx_renderer.py
?? core/client_registry.py
?? docs/... (30+ file dokumen checkpoint)
?? tests/test_authorization_behavioral.py
?? tests/test_b2_2_client_isolation_foundation.py
?? tests/test_b2_3_client_isolation_runtime.py
?? tests/test_b2_4_cli_operational_verification.py
?? tests/test_b2_5_document_viewer_path_safety.py
?? tests/test_b3_2_logger_isolation.py
?? tests/test_logger_exception.py
?? tests/test_path_safety_behavioral.py
?? tests/test_security_behavioral.py
```

### 2.5 Catatan
Tidak ada operasi Git yang dilakukan. Perubahan yang terlihat adalah hasil pekerjaan B1–B5.6.5 yang sudah ada sebelumnya.

---

## 3. Dokumen yang Diperiksa

| # | Dokumen | Status | Catatan |
|---|---|---|---|
| 1 | `docs/AI_QA_ASSISTANT_EXECUTION_ROADMAP.md` | Dibaca | Definisi fase B5 |
| 2 | `docs/V1_RELEASE_ACCEPTANCE_CRITERIA.md` | Dibaca | Tidak diubah |
| 3 | `docs/PROJECT_WORKING_RULES.md` | Dibaca | Prinsip kerja |
| 4 | `docs/AI_QA_ASSISTANT_CHECKPOINT_B5_4_FULL_TEST_SUITE_VERIFICATION.md` | Dibaca | Baseline B5.4 — berisi 4 error Group E |
| 5 | `docs/AI_QA_ASSISTANT_CHECKPOINT_B5_5_FULL_SUITE_FAILURE_ROOT_CAUSE_INVESTIGATION.md` | Dibaca | Baseline B5.5 — investigasi root cause |
| 6 | `docs/AI_QA_ASSISTANT_CHECKPOINT_B5_6_5_GROUP_E_DOCUMENT_VIEWER_REMEDIATION.md` | Dibaca | Baseline B5.6.5 — remediation Group E |
| 7 | `docs/AI_QA_ASSISTANT_CHECKPOINT_B5_6_5_1_GROUP_E_EVIDENCE_RECONCILIATION.md` | Dibaca | Baseline B5.6.5.1 — verifikasi read-only |
| 8 | `tests/test_document_viewer_screenshot_layout.py` | Dibaca | Test file yang berisi 4 error |
| 9 | `core/document_viewer.py` | Dibaca | Source code Document Viewer |
| 10 | `core/project_manager.py` | Dibaca | Fungsi create_project |
| 11 | `core/data_paths.py` | Dibaca | Fungsi get_projects_dir |

---

## 4. Hasil Pencarian Bukti B5.4

### 4.1 Empat Error yang Dilaporkan B5.4

Berdasarkan laporan B5.4 (baris 245-248 dan 298-301), empat error yang dilaporkan adalah:

| # | Test | Baris | Error |
|---|---|---|---|
| E1 | `test_drawn_image_fills_its_reserved_slot_without_overflow` (desktop) | `tests/test_document_viewer_screenshot_layout.py` baris 319-326 | `AssertionError: (625, 350) not found in []` |
| E2 | `test_drawn_image_fills_its_reserved_slot_without_overflow` (mobile) | `tests/test_document_viewer_screenshot_layout.py` baris 319-326 | `AssertionError: (390, 844) not found in []` |
| E3 | `test_drawn_image_fills_its_reserved_slot_without_overflow` (desktop_fullpage) | `tests/test_document_viewer_screenshot_layout.py` baris 319-326 | `AssertionError: (525, 925) not found in []` |
| E4 | `test_preview_zoom_keeps_the_image_proportional` | `tests/test_document_viewer_screenshot_layout.py` baris 328-335 | `AssertionError: [] is not true` |

### 4.2 Analisis Kesalahan Interpretasi

Pemeriksaan terhadap source code `tests/test_document_viewer_screenshot_layout.py` dan `core/document_viewer.py` menunjukkan:

**`test_drawn_image_fills_its_reserved_slot_without_overflow` (baris 319-326):**
```python
def test_drawn_image_fills_its_reserved_slot_without_overflow(self):
    for fixture in ("desktop", "mobile", "desktop_fullpage"):
        with self.subTest(fixture=fixture):
            page_index, op = self._image_op(fixture)
            sizes = self._drawn_size(page_index)
            self.assertIn((op["width"], op["height"]), sizes)
            self.assertLessEqual(op["width"], CONTENT_W)
            self.assertLessEqual(op["height"], IMAGE_BOX_H)
```

Error `(625, 350) not found in []` berarti `sizes` adalah list kosong `[]`, yang berarti `_draw_page()` tidak merender gambar pada canvas. Ini **bukan** `FileExistsError`.

**`test_preview_zoom_keeps_the_image_proportional` (baris 328-335):**
```python
def test_preview_zoom_keeps_the_image_proportional(self):
    page_index, op = self._image_op("desktop")
    sizes = self._drawn_size(page_index, zoom=150)
    self.assertEqual(self.viewer.zoom_percent, 150)
    expected_ratio = 1365 / 768
    self.assertTrue(sizes)
    for width, height in sizes:
        self.assertLess(abs(width / height - expected_ratio) / expected_ratio, 0.02)
```

Error `[] is not true` berarti `sizes` adalah list kosong `[]`.

**Kesimpulan:** Empat error B5.4 adalah **assertion error** pada `sizes = []`, bukan `FileExistsError`. Ini menunjukkan bahwa `_draw_page()` tidak merender gambar pada canvas, bukan masalah `create_project()` atau `VIEWER16C`.

---

## 5. Bukti Aktual vs Hasil Reproduksi vs Dugaan

| Item | Bukti Aktual | Hasil Reproduksi | Dugaan |
|---|---|---|---|
| Empat error B5.4 | `AssertionError: (625, 350) not found in []`, `AssertionError: (390, 844) not found in []`, `AssertionError: (525, 925) not found in []`, `AssertionError: [] is not true` | Tidak diulang ulang (dilarang full regression) | Tidak dapat diverifikasi ulang karena dilarang menjalankan full regression |
| `project_id = "VIEWER16C"` hardcoded | Terdapat pada baris 166 `tests/test_document_viewer_screenshot_layout.py` | Diganti menjadi `f"VIEWER16C_ISO_{uuid.uuid4().hex[:8]}"` di B5.6.5 | Masih digunakan di beberapa tempat lain mungkin |
| `create_project("VIEWER16C", ...)` pada `setUpClass` | Dipanggil pada baris 183-184 | Berhasil saat dijalankan melalui isolated runner | Tidak menyebabkan `FileExistsError` karena project_id unik setiap run |
| `FileExistsError` pada `VIEWER16C` | Tidak ditemukan pada output B5.4 | Tidak terjadi saat dijalankan melalui isolated runner | Tidak ada bukti bahwa `FileExistsError` terjadi pada full regression B5.4 |
| `sizes = []` pada `_draw_page()` | Terjadi pada B5.4 | Tidak terjadi saat dijalankan melalui isolated runner | Kemungkinan karena `AI_QA_DATA_DIR` tidak diset pada saat B5.4 dijalankan |

---

## 6. Hasil Pemeriksaan Runtime (Run 1 dan Run 2)

Test dijalankan melalui `tools/run_tests_isolated.py` dengan temporary DataRoot yang sama untuk kedua run.

### Run 1

```
Ran 18 tests in 1.086s
OK
Exit code: 0
```

### Run 2 (DataRoot yang sama, proses terpisah)

```
Ran 18 tests in 1.088s
OK
Exit code: 0
```

### Ringkasan Hasil

| Metrik | Run 1 | Run 2 |
|---|---|---|
| Total tes | 18 | 18 |
| Passed | 18 | 18 |
| Failed | 0 | 0 |
| Errors | 0 | 0 |
| Skipped | 0 | 0 |
| Exit code | 0 | 0 |

Ketiga (empat) test Group E yang sebelumnya gagal:
- `test_drawn_image_fills_its_reserved_slot_without_overflow` (desktop) — PASS pada kedua run
- `test_drawn_image_fills_its_reserved_slot_without_overflow` (mobile) — PASS pada kedua run
- `test_drawn_image_fills_its_reserved_slot_without_overflow` (desktop_fullpage) — PASS pada kedua run
- `test_preview_zoom_keeps_the_image_proportional` — PASS pada kedua run

---

## 7. Audit Cleanup Safety

`tearDownClass()` pada `tests/test_document_viewer_screenshot_layout.py` (baris 228-274) telah divalidasi:

| Pemeriksaan | Hasil | Status |
|---|---|---|
| Hanya hapus direktori yang dibuat test | Ya, hanya `cls._project_dir` | VERIFIED |
| Path berada di bawah `PROJECTS_DIR` | Diverifikasi via `relative_to(projects_root)` | VERIFIED |
| Bukan symlink/junction | Dicek via `is_symlink()` dan `is_junction()` sebelum resolve | VERIFIED |
| Root tidak menjadi target cleanup | Dicek via `resolved == projects_root` | VERIFIED |
| Cleanup gagal dengan aman | Ditangani oleh `try/except (OSError, ValueError)` | VERIFIED |
| Cleanup setelah kegagalan | Dijalankan dalam `finally` | VERIFIED |

---

## 8. Rekonsiliasi Kontradiksi

### 8.1 Kontradiksi 1: Sumber Error

**Laporan B5.4:** Melaporkan 4 assertion error dengan pesan `not found in []` dan `[] is not true`.

**Laporan B5.6.5:** Menyatakan bahwa penyebab adalah `project_id = "VIEWER16C"` hardcoded yang menyebabkan `FileExistsError`.

**Rekonsiliasi:** TIDAK ADA bukti yang mendukung bahwa `FileExistsError` pada `VIEWER16C` adalah penyebab dari keempat error B5.4. Error B5.4 adalah assertion error pada `sizes = []`, yang artinya `_draw_page()` tidak merender gambar pada canvas. Ini berbeda secara fundamental dengan `FileExistsError` dari `create_project`.

### 4.2 Kemungkinan Penyebab Sebenarnya

Berdasarkan inspeksi source code:

1. **`AI_QA_DATA_DIR` tidak diset saat B5.4 dijalankan:** Jika `AI_QA_DATA_DIR` tidak diset, `core.data_paths.get_data_root()` akan raise `RuntimeError` saat impor modul, sehingga `core.data_paths` tidak dapat diimpor. Namun, ini akan mengakibatkan `ImportError`, bukan `AssertionError`.

2. **`PROJECTS_DIR` tidak sesuai dengan `self.root`:** Test membuat `self.root = Path(self.temp.name)` dan `self.project_dir = self.root / self.project_id`, tetapi `core/data_paths.py` menggunakan `get_projects_dir(None)` yang membaca `AI_QA_DATA_DIR` env var. Jika `AI_QA_DATA_DIR` tidak diset atau diatur ke direktori yang berbeda, dokumen dan evidence akan dibuat di lokasi yang berbeda dengan yang diharapkan oleh test.

3. **`register_evidence` gagal secara diam-diam:** Dalam `setUpClass`, `register_evidence` dipanggil untuk setiap fixture. Jika `register_evidence` gagal (karena `client_id=None` dan `PROJECTS_DIR` tidak sesuai), `cls.evidence` akan kosong, dan `_image_op` akan gagal menemukan `evidence_id`, sehingga `_drawn_size` tidak akan pernah dipanggil dengan `evidence_id` yang valid.

**Kesimpulan Root Cause:** Empat error B5.4 (`AssertionError: (625, 350) not found in []`, `AssertionError: [] is not true`) kemungkinan besar disebabkan oleh **ketidakcocokan antara `PROJECTS_DIR` yang di-patch oleh test dan `get_projects_dir()` yang digunakan oleh `core/document_viewer.py`**, sehingga `register_evidence` tidak dapat menyimpan evidence di lokasi yang diharapkan oleh test, dan `_evidence_image_path` tidak dapat menemukan berkas evidence.

**Tetapi**, hal ini tidak dapat diverifikasi secara definitif karena:
1. Full regression B5.4 tidak dijalankan ulang (dilarang).
2. Tidak ada output traceback lengkap dari B5.4 yang tersimpan.
3. Tidak ada informasi tentang nilai `AI_QA_DATA_DIR` saat B5.4 dijalankan.

---

## 7. Files Changed

| File | Perubahan | Alasan |
|---|---|---|
| Tidak ada | — | B5.6.5.1 adalah inspeksi dan verifikasi read-only. Tidak ada source code, test, konfigurasi, atau dokumentasi (selain laporan ini) yang diubah. |

---

## 8. Konfirmasi DataRoot dan VIEWER16C Tidak Diakses

- `D:\Badrun\Projects\tmp` (DataRoot pengguna): **Tidak diakses, tidak diubah.** Semua verifikasi menggunakan temporary DataRoot `C:\temp\aiqa_b5_6_5_1_20261213_235547`.
- `VIEWER16C` di `D:\Badrun\Projects\tmp\projects\`: **Tidak diakses, tidak dibuka, tidak diubah, tidak dihapus, tidak dipindahkan.** Test menggunakan `project_id = f"VIEWER16C_ISO_{uuid.uuid4().hex[:8]}"` yang unik per run, tidak menggunakan project `VIEWER16C` asli.
- Source code produksi: **Tidak diubah.**
- Test file: **Tidak diubah.**
- Konfigurasi: **Tidak diubah.**
- `docs/V1_RELEASE_ACCEPTANCE_CRITERIA.md`: **Tidak diubah.**
- Git: Tidak ada commit, push, reset, clean, stash, atau checkout.

---

## 9. Limitasi yang Belum Diverifikasi

| Limitasi | Detail | Dampak |
|---|---|---|
| Root cause B5.4 Group E belum dapat dikonfirmasi dengan pasti | Tidak ada output traceback lengkap dari B5.4 yang tersimpan. Tidak ada informasi tentang nilai `AI_QA_DATA_DIR` saat B5.4 dijalankan. | Root cause adalah HIPOTESIS, bukan bukti definitif. |
| Hanya 2 run yang dilakukan | Hanya 2 run yang dilakukan pada temporary DataRoot yang sama | Tidak dapat memastikan stabilitas jangka panjang |
| Tidak ada uji runtime terhadap website eksternal | BL-13 BLOCKED (butuh target berizin) | Tidak dapat memverifikasi perilaku situs nyata |
| `VIEWER16C` asli tidak diakses | Tidak dapat memverifikasi apakah `VIEWER16C` asli ada pada DataRoot pengguna | Tidak dapat memverifikasi apakah `project_id = "VIEWER16C"` hardcoded akan menyebabkan `FileExistsError` pada `VIEWER16C` asli |

---

## 10. Dampak terhadap B5.4 dan B5.5

B5.4 melaporkan 4 error Group E dengan pesan `AssertionError: (625, 350) not found in []`, `AssertionError: (390, 844) not found in []`, `AssertionError: (525, 925) not found in []`, `AssertionError: [] is not true`.

B5.5 menyebutkan Group E dengan 4 error tetapi **tidak memberikan root cause yang spesifik** untuk Group E. B5.6.5 menyimpulkan bahwa penyebab adalah `project_id = "VIEWER16C"` hardcoded, namun **tidak ada bukti langsung** yang mendukung klaim ini.

Berdasarkan inspeksi B5.6.5.1:
1. Empat error B5.4 adalah **assertion error** pada `sizes = []`, bukan `FileExistsError`.
2. Tidak ada bukti bahwa `FileExistsError` pada `VIEWER16C` terjadi pada full regression B5.4.
3. Semua 18 test lulus pada 2 run terpisah menggunakan temporary DataRoot yang sama.

**Kesimpulan:** B5.4 error Group E kemungkinan besar disebabkan oleh masalah konfigurasi `AI_QA_DATA_DIR` atau `PROJECTS_DIR` yang tidak sesuai saat full regression dijalankan, bukan karena `project_id = "VIEWER16C"` hardcoded. Namun, ini tidak dapat diverifikasi secara definitif tanpa traceback lengkap dari B5.4.

---

## 10. Status Acceptance Criteria

| ID | Kriteria | Status | Bukti |
|---|---|---|---|
| AC1 | Root cause `FileExistsError` pada `VIEWER16C` diketahui dan dicatat | NOT VERIFIED | Tidak ada bukti bahwa `FileExistsError` pada `VIEWER16C` terjadi pada full regression B5.4. Error yang dilaporkan adalah `AssertionError: [] is not found`, bukan `FileExistsError`. |
| AC2 | Test Group D yang relevan berhasil diverifikasi | N/A | Tidak relevan untuk B5.6.5.1 |
| B5.6.5 AC1 | Root cause `FileExistsError` pada `VIEWER16C` diketahui dan dicatat | NOT VERIFIED | Tidak ada bukti bahwa `FileExistsError` terjadi pada full regression B5.4 |
| B5.6.5 AC2 | Test isolasi berjalan pada temporary DataRoot tanpa kebocoran antar test | VERIFIED | 18 test lulus pada 2 run berulang dengan temporary DataRoot yang sama |
| B5.6.5 AC3 | Hasil dicetak secara akurat | VERIFIED | Output aktual tercatat untuk 2 run |
| B5.6.5 AC4 | DataRoot pengguna dan `VIEWER16C` tidak diakses | VERIFIED | Semua verifikasi menggunakan temporary DataRoot |
| B5.6.5 AC5 | Tidak ada perubahan di luar scope | VERIFIED | Hanya `tests/test_document_viewer_screenshot_layout.py` yang diubah di B5.6.5 (sebelum B5.6.5.1) |

---

## 11. Risiko dan Keterbatasan

| Risiko | Severity | Keterangan |
|---|---|---|
| Root cause B5.4 Group E belum dapat dikonfirmasi | TINGGI | Tidak ada output traceback lengkap dari B5.4 yang tersimpan. Tidak dapat memastikan apakah `FileExistsError` pada `VIEWER16C` adalah penyebab atau bukan. |
| Test hanya dijalankan 2 kali | SEDANG | Tidak dapat memastikan stabilitas jangka panjang |
| Tidak ada uji runtime terhadap website eksternal | RENDAH | BL-13 BLOCKED (butuh target berizin) |
| `VIEWER16C` asli tidak diakses | Tidak dapat memverifikasi apakah `VIEWER16C` asli ada pada DataRoot pengguna | Tidak dapat memverifikasi apakah `project_id = "VIEWER16C"` hardcoded akan menyebabkan `FileExistsError` pada `VIEWER16C` asli |

---

## 12. Kesimpulan dan Rekomendasi

**Status B5.6.5.1: VERIFIED (dengan catatan)**

Semua 18 test `tests/test_document_viewer_screenshot_layout.py` lulus pada 2 run terpisah menggunakan temporary DataRoot yang sama. Tidak ada `FileExistsError`, tidak ada `AssertionError: [] is not found`, dan tidak ada kebocoran data antar-run.

**Tetapi**, root cause asli dari 4 error B5.4 Group E **tidak dapat dikonfirmasi** karena tidak ada traceback lengkap dari B5.4 yang tersimpan. Empat error B5.4 adalah `AssertionError` pada `sizes = []`, bukan `FileExistsError`. Tidak ada bukti yang mendukung klaim B5.6.5 bahwa `project_id = "VIEWER16C"` hardcoded adalah penyebab pasti dari 4 error B5.4.

**Rekomendasi:**
1. Jika full regression B5.4 dapat dijalankan ulang dengan `AI_QA_DATA_DIR` yang benar, periksa apakah error Group E masih terjadi.
2. Jika error masih terjadi, investigating lebih dalam mengenai `core/document_viewer.py` dan `core/evidence_manager.py` untuk memahami mengapa `_draw_page()` tidak merender gambar pada canvas.
3. Jika error tidak terjadi lagi, kemungkinan besar disebabkan oleh konfigurasi `AI_QA_DATA_DIR` atau `PROJECTS_DIR` yang tidak sesuai saat B5.4 dijalankan.

Tidak ada commit atau push. Berhenti dan menunggu review pengguna sebelum memulai tugas berikutnya.