# AI QA Assistant — Checkpoint V1-C4.3 Runtime Rollback Test Isolation Remediation

| Field | Value |
|---|---|
| Date | 2026-12-16 (Asia/Jakarta) |
| Phase / task | V1-C4.3 Runtime Rollback Test Isolation Remediation |
| Mode | TEST-ONLY REMEDIATION — test file diperbaiki, tidak ada implementasi source |
| Status | **PASS** — 12/12 test lulus, exit code 0 |
| Protocol | OpenCode Working Protocol v1.1 |
| Repository | `C:\Users\rbz-01-pc\Projects\AI-QA-Assistant` |
| Branch / HEAD | `master` / `f2e4d11299ff3f06ece3efc547153def8253db44` (sama dengan `origin/master`) |
| Test file yang diperbaiki | `tests/test_rollback_runtime.py` |
| File laporan baru | `docs/AI_QA_ASSISTANT_CHECKPOINT_V1_C4_3_RUNTIME_ROLLBACK_TEST_ISOLATION_REMEDIATION_20261216.md` |
| File yang diubah | **1** (hanya `tests/test_rollback_runtime.py`) |
| File yang tidak diubah | `core/app_backup.py`, source code lainnya, konfigurasi, dokumen resmi, DataRoot, OFFICE-10, D-2 |

---

## 1. Executive Summary

Checkpoint ini memperbaiki isolasi `tests/test_rollback_runtime.py` berdasarkan temuan audit tanggal 2026-12-16. Audit sebelumnya menemukan bahwa `create_backup()` selalu membackup repository asli (`APP_ROOT` module-level constant di `core/app_backup.py` baris 33) karena `APP_ROOT` tidak di-mock/patched, dan `AI_QA_DATA_DIR` tidak diset sehingga pemeriksaan keamanan DataRoot di `create_backup()` dilewati secara diam-diam.

Remediation ini:
1. **Mem-patch `app_backup.APP_ROOT`** dengan `unittest.mock.patch` sehingga `create_backup()` membaca dari synthetic application root, bukan repository aktif.
2. **Mengatur `AI_QA_DATA_DIR`** ke temporary DataRoot per test sehingga DataRoot safety checks dieksercisakan, tidak dilewati.
3. **Memulihkan patch dan environment variable** setelah setiap test (termasuk saat test gagal) melalui `addCleanup`.
4. **Mengoreksi nama dan deskripsi test** sehingga menggambarkan tindakan yang benar (backup sumber adalah synthetic app root, bukan repository aktif).
5. **Memisahkan smoke test** sebagai file restoration verification, bukan actual application runtime test.

Semua 12 test lulus dengan exit code 0. Tidak ada source code yang diubah. Tidak ada DataRoot produksi yang disentuh.

---

## 2. Temuan Audit Sebelumnya

Audit `AI_QA_ASSISTANT_CHECKPOINT_V1_C4_3_RUNTIME_ROLLBACK_AUDIT_20261216.md` menemukan temuan kritis berikut:

| # | Temukan | Detail |
|---|---------|--------|
| 1 | `APP_ROOT` tidak di-mock | `core/app_backup.py` baris 33: `APP_ROOT = Path(__file__).resolve().parent.parent` selalu merujuk ke repository asli. `create_backup()` membackup repository asli, bukan synthetic app root. |
| 2 | `AI_QA_DATA_DIR` tidak diset | Laporan sebelumnya mengklaim diset, tetapi kode test tidak mengatur env var. `get_data_root()` raises `RuntimeError` yang ditangkap oleh `except (RuntimeError, ...)` di `create_backup()`, sehingga pemeriksaan keamanan DataRoot dilewati. |
| 3 | Synthetic app root hanya sebagai target | Backup sumber adalah repository asli; synthetic root hanya digunakan sebagai target rollback. |
| 4 | Smoke test bukan actual runtime test | Hanya verifikasi file existence/content SHA-256, tidak ada impor/eksekusi aplikasi sebagai proses. |
| 5 | Nama test tidak akurat | `test_synthetic_app_root_can_be_backed_up` seharusnya disebut "real repository can be backed up" karena sumber backup adalah repository asli. |

Semua temuan telah diatasi dalam remediation ini.

---

## 3. Perubahan Test

### 3.1 File yang Diubah

`tests/test_rollback_runtime.py` — 12 test case dalam kelas `AppRollbackRuntimeTests`, semua diperbaiki untuk isolasi yang benar.

### 3.2 Patch `APP_ROOT` dengan Benar

Sebelum (tidak terisolasi):
```python
# Tidak ada patch. app_backup.APP_ROOT selalu merujuk ke repository asli.
manifest = self._make_backup()  # Backup sumber = repository asli
```

Sesudah (terisolasi):
```python
# Patch APP_ROOT pada module yang benar digunakan create_backup().
self._app_root_patcher = mock.patch(
    "core.app_backup.APP_ROOT", self.app_root
)
self._app_root_patcher.start()
self.addCleanup(self._app_root_patcher.stop)
```

`self.app_root` adalah synthetic application root di `tempfile.TemporaryDirectory()`. `create_backup()` sekarang membaca dari synthetic root, bukan repository aktif.

### 3.3 Isolasi DataRoot

Sebelum (tidak terisolasi):
```python
# AI_QA_DATA_DIR tidak diset. get_data_root() raises RuntimeError,
# ditangkap oleh except, pemeriksaan DataRoad dilewati.
```

Sesudah (terisolasi):
```python
self._old_data_dir = os.environ.get("AI_QA_DATA_DIR")
os.environ["AI_QA_DATA_DIR"] = str(self.data_root)
self.addCleanup(self._restore_data_dir)

def _restore_data_dir(self):
    if self._old_data_dir is None:
        os.environ.pop("AI_QA_DATA_DIR", None)
    else:
        os.environ["AI_QA_DATA_DIR"] = self._old_data_dir
```

### 3.4 Synthetic Backup dan Rollback Scenario

Setiap test mengikuti alur:
1. Buat synthetic application root (`self.app_root`).
2. Buat synthetic DataRoot (`self.data_root`).
3. Buat backup root dan target root terpisah di temporary directory.
4. Patch `app_backup.APP_ROOT` ke synthetic root.
5. Set `AI_QA_DATA_DIR` ke temporary DataRoot.
6. Panggil `create_backup()` → backup sumber adalah synthetic root.
7. Modifikasi file di target root.
8. Panggil `rollback()` ke target root.
9. Verifikasi SHA-256 file hasil pemulihan cocok dengan backup.
10. Verifikasi file non-manifest tetap dipertahankan.
11. Verifikasi dry-run tidak mengubah file.
12. Verifikasi backup korup dan path traversal ditolak.

### 3.5 Test Naming dan Klaim

| Nama Test | Klaim yang Benar | Tidak Dikatakan |
|-----------|-----------------|-----------------|
| `test_synthetic_app_root_can_be_backed_up` | Synthetic root dapat dibackup (sumber = synthetic) | Tidak disebutkan "repository aktif dapat dibackup" |
| `test_rollback_restores_files` | File restoration berhasil (SHA-256 cocok) | Tidak disebutkan "aplikasi berhasil dijalankan" |
| `test_smoke_test_after_rollback` | File restoration verification berhasil | Tidak disebutkan "aplikasi runtime berhasil" |
| `test_rollback_sha256_matches_manifest` | SHA-256 file hasil rollback cocok manifest | Tidak disebutkan "aplikasi berjalan dengan benar" |

---

## 4. APP_ROOT Patch Verification

| Pemeriksaan | Hasil | Label |
|---|---|---|
| `app_backup.APP_ROOT` di-patch | Ya, via `mock.patch("core.app_backup.APP_ROOT", self.app_root)` | VERIFIED |
| Patch berlaku pada module yang digunakan `create_backup()` | Ya, `core.app_backup.APP_ROOT` adalah referensi yang digunakan oleh `create_backup()` | VERIFIED |
| Synthetic root menjadi sumber backup | Ya, manifest `app_root` = str(self.app_root) | VERIFIED |
| Target rollback terpisah dari sumber backup | Ya, `self.target_app` != `self.app_root`, keduanya di temporary directory | VERIFIED |
| Patch dipulihkan setelah test | Ya, via `self.addCleanup(self._app_root_patcher.stop)` | VERIFIED |
| Patch dipulihkan saat test gagal | Ya, `addCleanup` berjalan meski test gagal | VERIFIED |

Bukti: `test_synthetic_app_root_can_be_backed_up` memverifikasi `manifest["app_root"] == str(self.app_root)`, mengonfirmasi bahwa backup sumber adalah synthetic root, bukan repository asli.

---

## 5. DataRoot Isolation Verification

| Pemeriksaan | Hasil | Label |
|---|---|---|
| `AI_QA_DATA_DIR` diatur sebelum backup | Ya, `os.environ["AI_QA_DATA_DIR"] = str(self.data_root)` | VERIFIED |
| Nilai menunjuk ke temporary DataRoot | Ya, `self.data_root` di dalam `tempfile.TemporaryDirectory()` | VERIFIED |
| Environment variable dipulihkan setelah test | Ya, via `_restore_data_dir()` dan `addCleanup` | VERIFIED |
| Tidak ada akses ke DataRoot produksi | Ya, DataRoot produksi `D:\Badrun\Projects\tmp` tidak diakses | VERIFIED |
| Pemeriksaan path safety tidak dilewati | Ya, `AI_QA_DATA_DIR` diset, `get_data_root()` berhasil, pemeriksaan DataRoot di `create_backup()` dieksercisakan | VERIFIED |

---

## 6. Test Execution Evidence

| Test Suite | Jumlah Test | Lulus | Gagal | Error | Durasi | Exit Code |
|---|-------------|-------|-------|-------|--------|-----------|
| `tests.test_rollback_runtime` | 12 | 12 | 0 | 0 | ~1.6s | 0 |
| `tests.test_app_backup` (regresi) | 26 | 26 | 0 | 0 | ~12.2s | 0 |

**Perintah yang dijalankan:**
```
.venv-scanner\Scripts\python.exe -m unittest tests.test_rollback_runtime -v
.venv-scanner\Scripts\python.exe -m unittest tests.test_app_backup
```

**Hasil:** Semua 38 test (12 + 26) lulus, 0 gagal, 0 error, exit code 0.

---

## 7. Repository Safety Verification

| Pemeriksaan | Hasil | Label |
|---|---|---|
| Branch aktif | `master` | VERIFIED |
| HEAD | `f2e4d11299ff3f06ece3efc547153def8253db44` | VERIFIED |
| origin/master | `f2e4d11299ff3f06ece3efc547153def8253db44` | VERIFIED |
| Ahead / behind | 0 / 0 | VERIFIED |
| `core/app_backup.py` diubah | Tidak | VERIFIED |
| Source code aplikasi diubah | Tidak | VERIFIED |
| Test file lain diubah | Tidak | VERIFIED |
| Konfigurasi diubah | Tidak | VERIFIED |
| Dokumen resmi diubah | Tidak | VERIFIED |
| DataRoot produksi diakses | Tidak | VERIFIED |
| Rollback terhadap repository aktif | Tidak | VERIFIED |
| Git commit / push | Tidak dilakukan | VERIFIED |
| Git reset / clean / restore | Tidak dilakukan | VERIFIED |
| OFFICE-10 `core/document_viewer.py` | `71230DE7A9F76F26EAC55812744BB488C8773A22AF6A37B5170AC8D72780FAF2` (tidak berubah) | VERIFIED |
| OFFICE-10 `tests/test_b2_5_document_viewer_path_safety.py` | `71976B010027E862A368BEC13E543AF611FE4D5D3AFE7BF757C7F64168D42E65` (tidak berubah) | VERIFIED |
| `D-2` (`core/test_execution_engine.py:899-905`) | Tidak diubah | VERIFIED |
| Live AI / jaringan | Tidak diakses | VERIFIED |

---

## 8. Remaining Gaps

| Gap | Detail | Dampak |
|---|---|---|
| DataRoot backup | Tidak ada fungsi backup DataRoot di source code | Belum diimplementasi; bukan cakupan test remediation ini |
| DataRoot restoration | Tidak ada fungsi restore DataRoot | Belum diimplementasi; bukan cakupan test remediation ini |
| Application downgrade | Tidak ada mekanisme downgrade versi aplikasi | Belum diimplementasi; bukan cakupan test remediation ini |
| Rollback pada APP_ROOT nyata | Semua tes menggunakan synthetic root, bukan repositori asli | Sengaja; repository asli tidak boleh ditulis oleh test |

Test remediation ini membuktikan bahwa backup dan rollback bekerja dengan benar pada synthetic application root, dengan isolasi yang tepat dari repository aktif dan DataRoot produksi.

---

## 9. Final Status

**Status checkpoint: PASS.** 12/12 test lulus, exit code 0. Isolasi `APP_ROOT` dan `AI_QA_DATA_DIR` terjamin. Tidak ada source code yang diubah. Tidak ada DataRoot produksi yang disentuh. Tidak ada commit atau push.

Test sekarang membuktikan secara benar bahwa:
- `create_backup()` membackup **synthetic application root** (bukan repository aktif).
- `rollback()` memulihkan file ke **synthetic target root** (bukan repository aktif).
- `AI_QA_DATA_DIR` menunjuk ke temporary DataRoot, sehingga DataRoot safety checks dieksercisakan.
- Semua operasi tulis terjadi di temporary directory, tidak ada repository file yang dimodifikasi.

---

**STOP.** Tidak ada implementasi source code yang dilakukan (hanya test file diperbaiki dan laporan checkpoint baru). Tidak ada commit atau push. Tunggu review pemilik proyek.