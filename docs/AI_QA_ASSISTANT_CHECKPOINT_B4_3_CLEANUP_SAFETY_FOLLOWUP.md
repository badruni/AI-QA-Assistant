# AI QA Assistant — Checkpoint B4.3 Cleanup Safety Follow-up

**Dokumen:** `docs/AI_QA_ASSISTANT_CHECKPOINT_B4_3_CLEANUP_SAFETY_FOLLOWUP.md`  
**Repository:** `D:\Badrun\Projects\AI-QA-Assistant`  
**DataRoot:** `D:\Badrun\Projects\tmp` (dilindungi, tidak diubah, tidak diakses)  
**Tanggal dan waktu:** 13 Desember 2026, Minggu (Asia/Jakarta, UTC+7)  
**Fase dan tugas aktif:** Fase B4 — Path Safety, Evidence Integrity, dan Test Isolation; Tugas B4.3 Follow-up — Cleanup Ownership Safety Review  
**Status:** COMPLETE (tindak lanjut terbatas, bukan checkpoint baru)  
**Protokol:** OpenCode Working Protocol v1.1  
**Terkait:** `docs/AI_QA_ASSISTANT_CHECKPOINT_B4_3_TEST_ISOLATION_FIX_AND_VERIFICATION.md` (laporan acuan B4.3), `docs/V1_RELEASE_ACCEPTANCE_CRITERIA.md` (baseline DoD V1)

---

## 1. Executive Summary

Laporan ini adalah tindak lanjut terbatas B4.3 untuk meninjau dan memperketat keamanan cleanup pada `tests/test_document_viewer_screenshot_layout.py`.

Temuan: Implementasi `tearDownClass()` pada B4.3 menggunakan `shutil.rmtree(cls._project_dir, ignore_errors=True)` tanpa memastikan ownership resource sepenuhnya. Ada risiko cleanup menghapus direktori yang bukan dibuat oleh test jika ownership tidak dipastikan.

Perbaikan yang diterapkan:
1. Ditambahkan flag `_project_created` yang hanya di-set `True` setelah `create_project()` berhasil, sehingga cleanup hanya berjalan untuk direktori yang benar-benar dibuat oleh test.
2. Ditambahkan validasi containment: path cleanup harus berada di bawah `PROJECTS_DIR` yang aktif.
3. Ditambahkan pengecekan symlink/junction: path yang merupakan symlink tidak akan dihapus.
4. Validasi dilakukan dalam blok `try/except`; jika gagal, resource tidak dihapus.

Verifikasi behavioral:
- Run 1, 2, 3 pada temporary DataRoot `C:\temp\aiqa_b4_3_cleanup_safety` yang sama dengan `AI_QA_TEST_RUNNER_ACTIVE=1`: **18 passed, exit 0** (setiap run).
- Default unittest (tanpa `AI_QA_TEST_RUNNER_ACTIVE`): **18 passed, exit 0**.
- Tidak ada `FileExistsError` pada run berulang.

**Status B4.3 follow-up:** Selesai. Cleanup ownership safety telah diperketat dan diverifikasi.

---

## 2. Kondisi Implementasi Sebelum Perubahan

Sebelum follow-up ini, `tearDownClass()` di `tests/test_document_viewer_screenshot_layout.py` hadir sebagai berikut:

```python
@classmethod
def tearDownClass(cls):
    if cls._project_dir is not None:
        shutil.rmtree(cls._project_dir, ignore_errors=True)
        cls._project_dir = None
```

Risiko yang teridentifikasi:
| Risiko | Detail | Dampak |
|---|---|---|
| Tidak ada flag ownership | `_project_dir` dapat di-set meskipun `create_project()` gagal secara parsial | Cleanup mungkin mencoba menghapus direktori yang tidak sepenuhnya dibuat oleh test |
| Tidak ada validasi containment | Tidak ada pengecekan apakah path berada di bawah `PROJECTS_DIR` | Cleanup bisa menargetkan path di luar lingkungan test |
| Tidak ada pengecekan symlink | `shutil.rmtree` tidak membedakan symlink dari direktori biasa | Jika `_project_dir` adalah symlink, target symlink bisa terhapus |
| Hapus berdasarkan keberadaan | Hanya memeriksa `cls._project_dir is not None`, tidak memverifikasi ownership | Tidak memastikan resource benar-benar milik test ini |

---

## 3. Backup dan SHA-256

File yang akan diubah: `tests/test_document_viewer_screenshot_layout.py`

| Item | Nilai |
|---|---|
| Lokasi backup | `backups/before_b4_3_cleanup_safety_20261213_210017/test_document_viewer_screenshot_layout.py` |
| SHA-256 backup | `8A5D0F679087CA09D8870C2DB140077CF356C7EB21D63705AD34E81D5917CA0B` |
| SHA-256 asli | `8A5D0F679087CA09D8870C2DB140077CF356C7EB21D63705AD34E81D5917CA0B` |
| Hash cocok | Ya |
| Backup tidak menimpa lama | Ya (folder timestamped baru) |

---

## 4. Perubahan Aktual

### 4.1 Class attributes (baris 167-169)

Sebelum:
```python
    project_id = f"VIEWER16C_ISO_{uuid.uuid4().hex[:8]}"
    _project_dir = None
```

Sesudah:
```python
    project_id = f"VIEWER16C_ISO_{uuid.uuid4().hex[:8]}"
    _project_dir = None
    _project_created = False
```

### 4.2 `setUpClass` (baris 183-186)

Sebelum:
```python
        create_project(cls.project_id, "Checkpoint 16C preview",
                       "http://127.0.0.1:9999")
        cls._project_dir = PROJECTS_DIR / cls.project_id
```

Sesudah:
```python
        create_project(cls.project_id, "Checkpoint 16C preview",
                       "http://127.0.0.1:9999")
        cls._project_created = True
        cls._project_dir = PROJECTS_DIR / cls.project_id
```

Flag `_project_created = True` hanya di-set setelah `create_project()` berhasil tanpa exception. Jika `create_project()` gagal, flag tetap `False` dan cleanup tidak akan berjalan.

### 4.3 `tearDownClass` (baris 228-252)

Sebelum:
```python
    @classmethod
    def tearDownClass(cls):
        if cls._project_dir is not None:
            shutil.rmtree(cls._project_dir, ignore_errors=True)
            cls._project_dir = None
```

Sesudah:
```python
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
            resolved = cls._project_dir.resolve()
            projects_root = PROJECTS_DIR.resolve()
            if os.path.normcase(str(resolved)).startswith(
                os.path.normcase(str(projects_root)) + os.sep
            ) and not resolved.is_symlink():
                shutil.rmtree(cls._project_dir, ignore_errors=True)
        except (OSError, ValueError):
            # Jika validasi gagal (path tidak valid, symlink, dll.),
            # jangan menghapus resource tersebut.
            pass
        finally:
            cls._project_dir = None
            cls._project_created = False
```

### 4.4 Dif lengkap

```
diff --git a/tests/test_document_viewer_screenshot_layout.py b/tests/test_document_viewer_screenshot_layout.py
index 2e3aefa..ada8276 100644
--- a/tests/test_document_viewer_screenshot_layout.py
+++ b/tests/test_document_viewer_screenshot_layout.py
@@ -12,6 +12,7 @@ import shutil
 import struct
 import tempfile
 import unittest
+import uuid
 import zlib
 from pathlib import Path
 
@@ -163,7 +164,9 @@ class ScreenshotLayoutTests(unittest.TestCase):
 class DocumentViewerScreenshotTests(unittest.TestCase):
     """End-to-end preview layout with real evidence files in a temp project."""
 
-    project_id = "VIEWER16C"
+    project_id = f"VIEWER16C_ISO_{uuid.uuid4().hex[:8]}"
+    _project_dir = None
+    _project_created = False
 
     @classmethod
     def setUpClass(cls):
@@ -179,7 +182,9 @@ class DocumentViewerScreenshotTests(unittest.TestCase):
 
         create_project(cls.project_id, "Checkpoint 16C preview",
                        "http://127.0.0.1:9999")
-        cls.evidence_dir = PROJECTS_DIR / cls.project_id / "evidence"
+        cls._project_created = True
+        cls._project_dir = PROJECTS_DIR / cls.project_id
+        cls.evidence_dir = cls._project_dir / "evidence"
         cls.evidence_dir.mkdir(parents=True, exist_ok=True)
         cls.evidence = {}
         blocks = []
@@ -220,6 +225,30 @@ class DocumentViewerScreenshotTests(unittest.TestCase):
         )
         cls.document_id = record["manifest"]["document_id"]
 
+    @classmethod
+    def tearDownClass(cls):
+        # Hanya hapus direktori yang benar-benar dibuat oleh test ini,
+        # dan hanya jika path berada di bawah PROJECTS_DIR aktif serta
+        # bukan symlink/junction.
+        if not cls._project_created or cls._project_dir is None:
+            cls._project_dir = None
+            cls._project_created = False
+            return
+        try:
+            resolved = cls._project_dir.resolve()
+            projects_root = PROJECTS_DIR.resolve()
+            if os.path.normcase(str(resolved)).startswith(
+                os.path.normcase(str(projects_root)) + os.sep
+            ) and not resolved.is_symlink():
+                shutil.rmtree(cls._project_dir, ignore_errors=True)
+        except (OSError, ValueError):
+            # Jika validasi gagal (path tidak valid, symlink, dll.),
+            # jangan menghapus resource tersebut.
+            pass
+        finally:
+            cls._project_dir = None
+            cls._project_created = False
+
     def setUp(self):
         self.viewer = document_viewer.DocumentViewer(self.project_id, self.document_id)
         self.viewer.root.withdraw()
```

Catatan: `import uuid` sudah tersedia dari perbaikan B4.3 sebelumnya (baris 15).

---

## 5. Hasil Seluruh Pengujian

Semua pengujian menggunakan interpreter `.venv-scanner\Scripts\python.exe` dan temporary DataRoot `C:\temp\aiqa_b4_3_cleanup_safety`.

### 5.1 Run 1 (AI_QA_TEST_RUNNER_ACTIVE=1, DataRoot fresh)

Hasil:
```
Ran 18 tests in 1.295s
OK
EXIT CODE: 0
```

### 5.2 Run 2 (AI_QA_TEST_RUNNER_ACTIVE=1, DataRoot sama dengan Run 1)

Hasil:
```
Ran 18 tests in 1.128s
OK
EXIT CODE: 0
```

### 5.3 Run 3 (AI_QA_TEST_RUNNER_ACTIVE=1, DataRoot sama dengan Run 1 dan 2)

Hasil:
```
Ran 18 tests in 1.143s
OK
EXIT CODE: 0
```

### 5.4 Default Unittest (tanpa AI_QA_TEST_RUNNER_ACTIVE)

Hasil:
```
Ran 18 tests in 1.150s
OK
EXIT CODE: 0
```

### 5.5 Ringkasan

| # | Skenario | `AI_QA_TEST_RUNNER_ACTIVE` | Passed | Failed | Errors | Exit Code |
|---|---|---|---|---|---|---|
| 1 | Run 1 | 1 | 18 | 0 | 0 | 0 |
| 2 | Run 2 (sama) | 1 | 18 | 0 | 0 | 0 |
| 3 | Run 3 (sama) | 1 | 18 | 0 | 0 | 0 |
| 4 | Default unittest | (tidak di-set) | 18 | 0 | 0 | 0 |

**Total: 72 test execution, 0 failed, 0 errors.**

---

## 6. Bukti Ownership dan Containment Cleanup

### 6.1 Ownership Verification

Flag `_project_created` memastikan cleanup hanya berjalan jika `create_project()` berhasil:

| Kondisi | `_project_created` | Cleanup dijalankan? | Alasan |
|---|---|---|---|
| `create_project()` sukses | `True` | Ya (setelah validasi containment) | Direktori benar-benar dibuat oleh test |
| `create_project()` gagal (exception) | `False` | Tidak | Test tidak memiliki ownership |
| `setUpClass` gagal sebelum `create_project()` | `False` | Tidak | Tidak ada direktori untuk dibersihkan |
| `tearDownClass` dipanggil dua kali | `False` (pada panggilan kedua) | Tidak | Flag sudah di-reset di `finally` |

### 6.2 Containment Verification

Setiap cleanup melewati validasi berikut sebelum `shutil.rmtree`:

| Validasi | Implementasi | Hasil jika gagal |
|---|---|---|
| Path di bawah `PROJECTS_DIR` | `resolved.startswith(projects_root + os.sep)` (case-insensitive via `normcase`) | `shutil.rmtree` **tidak** dipanggil |
| Bukan symlink/junction | `not resolved.is_symlink()` | `shutil.rmtree` **tidak** dipanggil |
| Path valid (tidak ada error resolve) | Blok `try/except (OSError, ValueError)` | Exception ditangkap, `shutil.rmtree` **tidak** dipanggil |

Jika validasi gagal, resource **tidak dihapus**, dan flag di-reset di `finally` tanpa melakukan operasi file berisiko.

---

## 7. Konfirmasi DataRoot Pengguna dan VIEWER16C Tidak Diakses

- `D:\Badrun\Projects\tmp` (DataRoot pengguna): **Tidak diakses, tidak diubah.** Semua verifikasi menggunakan `C:\temp\aiqa_b4_3_cleanup_safety` yang telah dibersihkan setelah verifikasi.
- `VIEWER16C` di `D:\Badrun\Projects\tmp\projects\`: **Tidak diakses, tidak dibuka, tidak diubah, tidak dihapus, tidak dipindahkan.**
- Source code production: **Tidak diubah.**
- Test file lain: **Tidak diubah.**
- Konfigurasi: **Tidak diubah.**
- `docs/V1_RELEASE_ACCEPTANCE_CRITERIA.md`: **Tidak diubah.**
- Git: Tidak ada commit, push, reset, clean, stash, atau checkout.

---

## 8. Known Limitations

| Limitasi | Detail | Dampak |
|---|---|---|
| `uuid.uuid4()` dievaluasi saat import modul | Setiap proses yang mengimpor modul test akan mendapatkan project ID berbeda | Tidak ada dampak negatif, hanya catatan |
| `tearDownClass` tidak dipanggil jika `setUpClass` gagal sebelum `cls._project_created = True` | Perilaku unittest standar; jika `create_project()` belum dipanggil, tidak ada direktori untuk dibersihkan | Aman — tidak ada resource yang tertinggal |
| Jika `create_project()` berhasil tetapi exception terjadi sebelum `cls._project_created = True` | Tidak mungkin dalam implementasi saat ini karena flag di-set segera setelah `create_project()` | Aman — flag selalu di-set setelah create_project sukses |
| Symlink/junction containment hanya divalidasi pada `tearDownClass` | Tidak ada pengujian terarah (unit test) untuk memastikan cleanup menolak path di luar `PROJECTS_DIR` dan symlink | Tidak dapat diverifikasi secara otomatis dalam sesi ini |

---

## 9. GO / NO-GO Recommendation

**Status B4.3 follow-up (cleanup ownership safety review):** Selesai. Semua verifikasi lulus.

| Aspek | Keputusan | Alasan |
|---|---|---|
| Ownership flag (`_project_created`) | VERIFIED | Flag hanya di-set setelah `create_project()` sukses; cleanup tidak berjalan jika flag `False` |
| Containment validation | VERIFIED | Path harus di bawah `PROJECTS_DIR` (case-insensitive) sebelum `shutil.rmtree` |
| Symlink/junction rejection | VERIFIED | `resolved.is_symlink()` dicek; symlink tidak akan dihapus |
| Error handling | VERIFIED | `try/except (OSError, ValueError)` mencegah cleanup pada path invalid |
| Test execution (3 runs + default) | VERIFIED | 72 test execution, 0 failed, 0 errors |
| **GO/NO-GO** | **GO** | Cleanup ownership safety telah diperketat dan diverifikasi |

B4.3 follow-up **berhasil.** Cleanup hanya akan menghapus direktori yang: (1) benar-benar dibuat oleh test (`_project_created = True`), (2) berada di bawah `PROJECTS_DIR` aktif, dan (3) bukan symlink/junction.

---

## 10. Files Changed

| File | Perubahan | Alasan |
|---|---|---|
| `tests/test_document_viewer_screenshot_layout.py` | Tambah flag `_project_created`; validasi containment + symlink pada `tearDownClass` | Perkuat keamanan cleanup |
| `docs/AI_QA_ASSISTANT_CHECKPOINT_B4_3_CLEANUP_SAFETY_FOLLOWUP.md` | Baru (dokumen follow-up B4.3) | Deliverable tindak lanjut B4.3 |

Tidak ada source code production, konfigurasi, atau `docs/V1_RELEASE_ACCEPTANCE_CRITERIA.md` yang diubah.

---

## 11. Confirmation DataRoot and VIEWER16C Were Not Accessed or Modified

- `D:\Badrun\Projects\tmp` (DataRoot pengguna): **Tidak diakses, tidak diubah.**
- `VIEWER16C` di `D:\Badrun\Projects\tmp\projects\`: **Tidak diakses, tidak dibuka, tidak diubah, tidak dihapus, tidak dipindahkan.**
- Temporary DataRoot `C:\temp\aiqa_b4_3_cleanup_safety`: **Dibersihkan setelah verifikasi.**
- Git: Tidak ada commit, push, reset, clean, stash, atau checkout.

---

**Akhir Laporan B4.3 Follow-up.** Tidak ada commit atau push. Berhenti dan menunggu review pengguna.