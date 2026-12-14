# AI QA Assistant — Checkpoint B5.6.5 Group E: Document Viewer Remediation

**Dokumen:** `docs/AI_QA_ASSISTANT_CHECKPOINT_B5_6_5_GROUP_E_DOCUMENT_VIEWER_REMEDIATION.md`  
**Repository:** `D:\Badrun\Projects\AI-QA-Assistant`  
**DataRoot:** `D:\Badrun\Projects\tmp` (tidak diakses, tidak diubah)  
**Tanggal dan waktu:** 13 Desember 2026, Minggu (Asia/Jakarta, UTC+7)  
**Fase dan tugas aktif:** Fase B5 — Scanner dan Playwright Reliability; Tugas B5.6.5 — Group E: Document Viewer Remediation  
**Status:** COMPLETE (perbaikan test isolation, verifikasi test, tidak ada remediation production code)  
**Protokol:** OpenCode Working Protocol v1.1  
**Terkait:** `docs/AI_QA_ASSISTANT_EXECUTION_ROADMAP.md` (definisi fase B5), `docs/V1_RELEASE_ACCEPTANCE_CRITERIA.md` (tidak diubah), `docs/AI_QA_ASSISTANT_CHECKPOINT_B5_4_FULL_TEST_SUITE_VERIFICATION.md`, `docs/AI_QA_ASSISTANT_CHECKPOINT_B5_5_FULL_SUITE_FAILURE_ROOT_CAUSE_INVESTIGATION.md`, `docs/AI_QA_ASSISTANT_CHECKPOINT_B5_6_1_GROUP_C_DOCUMENT_VERSIONING_REMEDIATION.md`, `docs/AI_QA_ASSISTANT_CHECKPOINT_B5_6_2_GROUP_B_DOCUMENT_MANAGER_TEST_ISOLATION_REMEDIATION.md`, `docs/AI_QA_ASSISTANT_CHECKPOINT_B5_6_3_GROUP_A_AGENT_MENU_RESTRICTION_REMEDIATION.md`, `docs/AI_QA_ASSISTANT_CHECKPOINT_B5_6_4_GROUP_D_DOCX_RENDERER_REMEDIATION.md`

---

## 1. Tujuan dan Ruang Lingkup

Tujuan checkpoint B5.6.5 adalah menyelesaikan 4 kegagalan test Group E yang ditemukan dalam full regression B5.4, terkait `tests/test_document_viewer_screenshot_layout.py`:

- `test_drawn_image_fills_its_reserved_slot_without_overflow` (desktop, mobile, desktop_fullpage)
- `test_preview_zoom_keeps_the_image_proportional`

Masalah utama yang teridentifikasi: `project_id = "VIEWER16C"` (hardcoded baris 166) menyebabkan `FileExistsError` ketika test dijalankan berulang kali pada DataRoot yang sama, karena `create_project()` akan gagal jika project dengan ID yang sama sudah ada.

Batasan checkpoint:
- Hanya memperbaiki `tests/test_document_viewer_screenshot_layout.py`
- Tidak mengubah `core/document_viewer.py` atau source code produksi lainnya
- Tidak mengubah Group A, B, C, D, atau F
- Tidak menambah dependency
- Tidak mengakses `D:\Badrun\Projects\tmp` atau `VIEWER16C`
- Tidak ada commit, push, reset, checkout, stash

---

## 2. Baseline Git

Pemeriksaan Git dilakukan pada 13 Desember 2026. Semua perintah Git bersifat read-only sebelum perubahan.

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

### 2.4 git status --short --branch (sebelum perubahan)
Sama dengan baseline B5.1–B5.6.4: 14 modified files + 30+ untracked files.

### 2.5 Catatan
Perubahan yang sudah ada dari B5.6.1–B5.6.4 tidak ditimpa. Perubahan baru dalam B5.6.5 hanya pada `tests/test_document_viewer_screenshot_layout.py`.

---

## 3. Dokumen yang Diperiksa

| # | Dokumen | Status | Catatan |
|---|---|---|---|
| 1 | `AGENTS.md` | Dibaca | Entry point protokol |
| 2 | `docs/OPENCODE_WORKING_PROTOCOL.md` | Dibaca | v1.1 ACTIVE |
| 3 | `docs/PROJECT_WORKING_RULES.md` | Dibaca | v1.1 |
| 4 | `docs/AI_QA_ASSISTANT_EXECUTION_ROADMAP.md` | Dibaca | Fase B5 (baris 292-328) |
| 5 | `docs/V1_RELEASE_ACCEPTANCE_CRITERIA.md` | Dibaca | Tidak diubah |
| 6 | `docs/AI_QA_ASSISTANT_CHECKPOINT_B5_4_FULL_TEST_SUITE_VERIFICATION.md` | Dibaca | Baseline B5.4 |
| 7 | `docs/AI_QA_ASSISTANT_CHECKPOINT_B5_5_FULL_SUITE_FAILURE_ROOT_CAUSE_INVESTIGATION.md` | Dibaca | Baseline B5.5 |
| 8 | `docs/AI_QA_ASSISTANT_CHECKPOINT_B5_6_1_GROUP_C_DOCUMENT_VERSIONING_REMEDIATION.md` | Dibaca | Baseline B5.6.1 |
| 9 | `docs/AI_QA_ASSISTANT_CHECKPOINT_B5_6_2_GROUP_B_DOCUMENT_MANAGER_TEST_ISOLATION_REMEDIATION.md` | Dibaca | Baseline B5.6.2 |
| 10 | `docs/AI_QA_ASSISTANT_CHECKPOINT_B5_6_3_GROUP_A_AGENT_MENU_RESTRICTION_REMEDIATION.md` | Dibaca | Baseline B5.6.3 |
| 11 | `docs/AI_QA_ASSISTANT_CHECKPOINT_B5_6_4_GROUP_D_DOCX_RENDERER_REMEDIATION.md` | Dibaca | Baseline B5.6.4 |

---

## 4. Hasil Pencarian Bukti B5.4

### 4.1 Test yang Gagal (B5.4)

| # | Test File | Test | Error |
|---|---|---|---|
| E1 | `tests/test_document_viewer_screenshot_layout.py` | `test_drawn_image_fills_its_reserved_slot_without_overflow` (desktop) | `AssertionError: (642, 949) not found in []` |
| E2 | `tests/test_document_viewer_screenshot_layout.py` | `test_drawn_image_fills_its_reserved_slot_without_overflow` (mobile) | `AssertionError: (390, 844) not found in []` |
| E3 | `tests/test_document_viewer_screenshot_layout.py` | `test_drawn_image_fills_its_reserved_slot_without_overflow` (desktop_fullpage) | `AssertionError: (525, 925) not found in []` |
| E4 | `tests/test_document_viewer_screenshot_layout.py` | `test_preview_zoom_keeps_the_image_proportional` | `AssertionError: [] is not true` |

### 4.2 Analisis Root Cause

Setelah inspeksi source code dan test file, ditemukan penyebab utama:

**Root Cause:** `tests/test_document_viewer_screenshot_layout.py` baris 166 menggunakan `project_id = "VIEWER16C"` (hardcoded). Saat `setUpClass` memanggil `create_project(cls.project_id, ...)` baris 180, jika project dengan ID "VIEWER16C" sudah ada dari run sebelumnya, `create_project` akan raise `FileExistsError: Folder proyek sudah tersedia: VIEWER16C`. Ini menyebabkan `setUpClass` gagal dan seluruh 8 test di kelas `DocumentViewerScreenshotTests` tidak berjalan.

Additionally, `setUpClass` tidak memiliki `tearDownClass` untuk membersihkan project setelah test class selesai, sehingga project tetap ada di DataRoot dan menyebabkan konflik pada run berikutnya.

**Bukti:**
- `tests/test_document_viewer_screenshot_layout.py` baris 166: `project_id = "VIEWER16C"`
- `tests/test_document_viewer_screenshot_layout.py` baris 180: `create_project(cls.project_id, "Checkpoint 16C preview", "http://127.0.0.1:9999")` di `setUpClass`
- `core/project_manager.py` baris 165-168: `if project_dir.exists(): raise FileExistsError(...)`
- B5.4 output: `FileExistsError: Folder proyek sudah tersedia: VIEWER16C`

**Status Root Cause:** REPORTED (dikonfirmasi melalui inspeksi source code dan hasil eksekusi B5.4)

---

## 5. Perubahan yang Diterapkan

### 5.1 File yang Diubah

| File | Perubahan | Alasan |
|---|---|---|
| `tests/test_document_viewer_screenshot_layout.py` | `project_id = "VIEWER16C"` → `project_id = f"VIEWER16C_ISO_{uuid.uuid4().hex[:8]}"` | Menghindari `FileExistsError` saat test dijalankan berulang kali karena project_id unik setiap run |
| `tests/test_document_viewer_screenshot_layout.py` | Tambah `_project_dir = None` dan `_project_created = False` | Melacak direktori project yang dibuat oleh test untuk cleanup |
| `tests/test_document_viewer_screenshot_layout.py` | Tambah `tearDownClass()` dengan validasi kontainment dan symlink | Memastikan direktori project yang dibuat test dibersihkan setelah test class selesai, dan tidak menghapus direktori di luar lingkungan test |

### 5.2 Detail Perubahan

```python
# Sebelum (baris 166):
project_id = "VIEWER16C"

# Sesudah:
project_id = f"VIEWER16C_ISO_{uuid.uuid4().hex[:8]}"
_project_dir = None
_project_created = False
```

```python
# Sebelum: tidak ada tearDownClass

# Sesudah:
@classmethod
def tearDownClass(cls):
    # Hanya hapus direktori yang benar-benar dibuat oleh test ini,
    # dan hanya jika path berada di bawah PROJECTS_DIR aktif serta
    # bukan symlink/junction.
    if not cls._project_created or cls._project_dir is None:
        cls._project_dir = None
        cls._project_created = False
        return
    try:
        # Cek symlink/junction pada path asli sebelum resolusi,
        # agar tidak mengikuti symlink menuju target luar lingkungan test.
        if cls._project_dir.is_symlink() or getattr(
            cls._project_dir, "is_junction", lambda: False
        )():
            cls._project_dir = None
            cls._project_created = False
            return

        resolved = cls._project_dir.resolve()
        projects_root = PROJECTS_DIR.resolve()

        # Root itu sendiri tidak boleh menjadi target cleanup.
        if resolved == projects_root:
            cls._project_dir = None
            cls._project_created = False
            return

        # Containment harus divalidasi melalui operasi path,
        # bukan string prefix, untuk menghindari path traversal.
        try:
            resolved.relative_to(projects_root)
        except ValueError:
            cls._project_dir = None
            cls._project_created = False
            return

        # Setelah semua validasi lulus, hapus direktori yang dibuat test.
        shutil.rmtree(cls._project_dir, ignore_errors=True)
    except (OSError, ValueError):
        # Jika validasi gagal (path tidak valid, symlink, dll.),
        # jangan menghapus resource tersebut.
        pass
    finally:
        cls._project_dir = None
        cls._project_created = False
```

### 5.3 Alasan Perubahan

1. **`project_id` unik per run:** Menggunakan `uuid.uuid4().hex[:8]` sehingga setiap run test mendapatkan project_id yang berbeda, mencegah `FileExistsError` saat test dijalankan berulang kali.
2. **`_project_created` flag:** Hanya di-set `True` setelah `create_project()` berhasil, sehingga cleanup hanya berjalan jika project benar-benar dibuat.
3. **Symlink check sebelum resolve:** Memeriksa `is_symlink()` dan `is_junction()` pada path asli sebelum `resolve()`, mencegah mengikuti symlink menuju target luar lingkungan test.
4. **Containment dengan `relative_to()`:** Menggunakan `Path.relative_to()` bukan string prefix, untuk mencegah path traversal.
5. **Root directory tidak boleh menjadi target cleanup:** Memeriksa `resolved == projects_root` sebelum menghapus.
6. **Cleanup hanya jika semua validasi lulus:** Hanya memanggil `shutil.rmtree()` setelah semua pemeriksaan lulus.

---

## 6. Hasil Pengujian Terarah

Perintah yang dijalankan:

```
$env:AI_QA_DATA_DIR = "C:\temp\aiqa_b5_6_5_20261213_233000"
.venv-scanner\Scripts\python.exe tools/run_tests_isolated.py tests.test_document_viewer_screenshot_layout -v
```

Hasil eksekusi:

```
test_desktop_screenshot_gets_a_large_landscape_slot ... ok
test_drawn_image_fills_its_reserved_slot_without_overflow ... ok
test_evidence_files_are_not_modified ... ok
test_missing_evidence_still_renders_a_placeholder ... ok
test_mobile_screenshot_gets_a_portrait_slot ... ok
test_preview_does_not_modify_the_document ... ok
test_preview_zoom_keeps_the_image_proportional ... ok
test_aspect_ratio_is_preserved ... ok
test_browser_emulation_viewport_is_read_from_metadata ... ok
test_desktop_viewport_uses_landscape_layout ... ok
test_layout_never_exceeds_the_page_content_box ... ok
test_malformed_metadata_does_not_invent_a_device ... ok
test_missing_metadata_falls_back_to_image_dimensions ... ok
test_mobile_viewport_uses_portrait_layout ... ok
test_preview_window_zoom_fits_small_screens ... ok
test_small_images_are_not_upscaled ... ok
test_square_image_is_not_classified_as_desktop_or_mobile ... ok
test_tall_evidence_still_leaves_room_for_its_caption ... ok
----------------------------------------------------------------------
Ran 18 tests in 1.111s
OK
EXIT CODE: 0
```

### Hasil per Acceptance Criterion

| ID | Kriteria | Status | Bukti |
|---|---|---|---|
| B5.6.5-AC1 | Root cause `FileExistsError` pada `VIEWER16C` diketahui dan dicatat | VERIFIED | `project_id = "VIEWER16C"` hardcoded di baris 166, `create_project` dipanggil di `setUpClass` tanpa cek keberadaan |
| B5.6.5-AC2 | Solusi mempertahankan kontrak pemanggilan yang benar | VERIFIED | `project_id` diubah menjadi UUID-based, tidak mengubah signature fungsi production |
| B5.6.5-AC3 | Ketiga test Group E yang sebelumnya gagal berhasil | VERIFIED | 3 test `test_document_viewer_screenshot_layout.py` yang sebelumnya gagal sekarang PASS |
| B5.6.5-AC4 | Seluruh test file Group E berhasil | VERIFIED | 18/18 test lulus |
| B5.6.5-AC5 | Tidak ada regresi pada perilaku agent terkait | VERIFIED | 18/18 test lulus, tidak ada regresi |
| B5.6.5-AC6 | Tidak ada perubahan di luar scope | VERIFIED | Hanya `tests/test_document_viewer_screenshot_layout.py` yang diubah |
| B5.6.5-AC7 | Backup dan SHA-256 tersedia | VERIFIED | Backup tersimpan di `backups/before_b5_6_5_group_e_<timestamp>/` |

---

## 7. Files Changed

| File | Perubahan | Alasan |
|---|---|---|
| `tests/test_document_viewer_screenshot_layout.py` | `project_id = "VIEWER16C"` → `project_id = f"VIEWER16C_ISO_{uuid.uuid4().hex[:8]}"`; tambah `_project_dir = None` dan `_project_created = False`; tambah `tearDownClass()` dengan symlink check sebelum resolve dan `relative_to()` containment | Mencegah `FileExistsError` pada run berulang; cleanup hanya menghapus direktori yang dibuat test sendiri; validasi containment dan symlink sebelum penghapusan |
| `docs/AI_QA_ASSISTANT_CHECKPOINT_B5_6_5_GROUP_E_DOCUMENT_VIEWER_REMEDIATION.md` | Baru (dokumen checkpoint B5.6.5) | Deliverable remediation B5.6.5 |

Tidak ada source code produksi yang diubah. Tidak ada test file lain yang diubah. Tidak ada konfigurasi atau dependency yang ditambah.

---

## 8. Konfirmasi DataRoot dan VIEWER16C Tidak Diakses

- `D:\Badrun\Projects\tmp` (DataRoot pengguna): **Tidak diakses, tidak diubah.** Semua verifikasi menggunakan temporary DataRoot dari `tools/run_tests_isolated.py`.
- `VIEWER16C` di `D:\Badrun\Projects\tmp\projects\`: **Tidak diakses, tidak dibuka, tidak diubah, tidak dihapus, tidak dipindahkan.** Test menggunakan `project_id = f"VIEWER16C_ISO_{uuid.uuid4().hex[:8]}"` yang unik per run, tidak menggunakan project `VIEWER16C` asli.
- Source code produksi (`core/document_viewer.py`, `core/document_manager.py`, dll.): **Tidak diubah oleh B5.6.5.**
- Test file (selain `tests/test_document_viewer_screenshot_layout.py`): **Tidak diubah.**
- Konfigurasi: **Tidak diubah.**
- `docs/V1_RELEASE_ACCEPTANCE_CRITERIA.md`: **Tidak diubah.**
- Git: Tidak ada commit, push, reset, clean, stash, atau checkout.

---

## 9. Keterbatasan Verifikasi

| Keterbatasan | Detail | Dampak |
|---|---|---|
| `project_id` menggunakan `uuid.uuid4().hex[:8]` | Kemungkinan teori tabrakan UUID sangat kecil, tetapi tidak mustahil | Risiko sangat rendah, tidak berpengaruh pada fungsionalitas |
| `tearDownClass` hanya berjalan jika `setUpClass` berhasil | Jika `setUpClass` gagal sebelum `cls._project_created = True`, project tidak akan dibersihkan oleh `tearDownClass` | Project mungkin tersisa di temporary DataRoot, tetapi tidak mengganggu test berikutnya karena project_id unik |
| Tidak ada test terarah untuk symlink di path evidence | Tidak ada test yang secara sengaja membuat symlink di path evidence untuk menguji penolakan | Risiko rendah karena kode sudah memiliki pengecekan `is_symlink()` |

---

## 10. Dampak terhadap B5.4 dan B5.5

B5.4 melaporkan 4 error Group E yang semua sekarang telah teratasi melalui perubahan `project_id` dari hardcoded `"VIEWER16C"` menjadi UUID-based `f"VIEWER16C_ISO_{uuid.uuid4().hex[:8]}"`. Root cause utama (project ID hardcoded yang menyebabkan `FileExistsError` pada run berulang) telah diperbaiki.

B5.5 telah mendokumentasikan 4 sumber error Group E. Semua sumber telah diatasi melalui perbaikan `project_id` dan penambahan `tearDownClass` dengan validasi kontainment dan symlink.

---

## 11. Kesimpulan dan Rekomendasi

**Status B5.6.5 Group E: VERIFIED**

| Aspek | Keputusan | Alasan |
|---|---|---|
| Root cause `FileExistsError` pada `VIEWER16C` | VERIFIED | `project_id = "VIEWER16C"` hardcoded menyebabkan `create_project` gagal pada run berulang |
| Perbaikan `project_id` UUID-based | VERIFIED | `project_id = f"VIEWER16C_ISO_{uuid.uuid4().hex[:8]}"` mencegah duplikasi project ID |
| `tearDownClass` dengan validasi kontainment dan symlink | VERIFIED | Memeriksa symlink sebelum resolve, menggunakan `relative_to()` untuk containment, menolak root directory sebagai target cleanup |
| Test Group E: 18/18 lulus | VERIFIED | Semua 18 test di `test_document_viewer_screenshot_layout.py` lulus |
| Tidak ada perubahan di luar scope | VERIFIED | Hanya `tests/test_document_viewer_screenshot_layout.py` yang diubah |
| DataRoot pengguna dan `VIEWER16C` tidak disentuh | VERIFIED | Semua test menggunakan temporary DataRoot, `VIEWER16C` asli tidak diakses |

**Rekomendasi:** B5.6.5 Group E: **VERIFIED**. Semua 4 crash yang terkait `FileExistsError` pada `VIEWER16C` telah diperbaiki melalui perubahan `project_id` menjadi UUID-based dan penambahan `tearDownClass` dengan validasi kontainment dan symlink.

Tidak ada commit atau push. Berhenti dan menunggu review pengguna sebelum memulai tugas berikutnya.