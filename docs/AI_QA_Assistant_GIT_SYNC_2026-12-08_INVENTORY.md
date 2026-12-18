# AI QA Assistant — Git Sync Inventory (Office to Home)

**Tanggal:** 2026-12-08  
**Tahap:** 1 — Read-Only Inventory  
**Branch:** `master`  
**HEAD:** `0641514 feat: image response monitoring and execution engine hardening`  
**Remote tracking:** `origin/master` (HEAD == origin/master, tidak tertinggal)

---

## Ringkasan Perubahan

| Kategori | Jumlah | Detail |
|----------|--------|--------|
| Modified (tracked) | 11 | `agent.py`, `core/document_viewer.py`, `core/test_execution_engine.py`, `docs/PROJECT_WORKING_RULES.md`, `modules/frontend_scanner.py`, `modules/generic_uat_inspection.py`, `modules/website_discovery.py`, `tests/test_agent_menu_and_restriction.py`, `tests/test_document_generator.py`, `tests/test_homepage_inspection.py`, `tests/test_test_case_model.py` |
| Deleted (tracked) | 36 | Semua di `docs/opencode/*` (checkpoint dan audit dokumen lama) |
| Untracked | 145 | Beragam: .md, .zip, .py, .bat, .txt, .json, .bak, .fixed, .png, direktori |

Total diff stat: **47 files changed, 592 insertions(+), 7671 deletions(-)**  
Hapusan besar berasal dari 36 file `docs/opencode/*` (sekitar 7,5 ribu baris dihapus).

---

## Daftar File Modified (Tracked)

### Source code (4 file)
| File | Perubahan | Estimasi ukuran diff |
|------|-----------|---------------------|
| `agent.py` | 84 baris | Menu 12 newline fix (CHECKPOINT-16A) |
| `core/document_viewer.py` | 213 baris | Screenshot orientation/layout fix (CHECKPOINT-16C) |
| `core/test_execution_engine.py` | 14 baris | Viewport metadata (CHECKPOINT-16D) |
| `modules/frontend_scanner.py` | 24 baris | Viewport field + screenshot_metadata (CHECKPOINT-16D, 18) |
| `modules/generic_uat_inspection.py` | 8 baris | Viewport + screenshot_metadata (CHECKPOINT-16D, 18) |
| `modules/website_discovery.py` | 8 baris | Viewport + screenshot_metadata (CHECKPOINT-16D, 18) |

### Test (5 file)
| File | Perubahan | Estimasi ukuran diff |
|------|-----------|---------------------|
| `tests/test_agent_menu_and_restriction.py` | 151 baris | Menu 12 newline test (CHECKPOINT-16A) |
| `tests/test_document_generator.py` | 47 baris | Test isolation repair (CHECKPOINT-17) |
| `tests/test_homepage_inspection.py` | 10 baris | Viewport assertion (CHECKPOINT-16D) |
| `tests/test_test_case_model.py` | 29 baris | Test isolation repair (CHECKPOINT-17) |

### Dokumentasi (1 file)
| File | Perubahan |
|------|-----------|
| `docs/PROJECT_WORKING_RULES.md` | 80 baris — Tambah Section 7 Kebijakan Penggunaan Model AI |

---

## Daftar File Deleted (Tracked, 36 file)

Semua 36 file adalah dokumen di `docs/opencode/*` yang terhapus (status `D` dalam git diff --name-status). Ini adalah checkpoint dan audit dokumen dari Desember 2024 yang telah diganti dengan versi baru di `docs/` (tidak di `docs/opencode/`). **Tidak boleh diubah atau dipulihkan tanpa persetujuan** — ini adalah keadaan yang sudah ada sebelum CHECKPOINT-18.

Contoh:
- `docs/opencode/AI_QA_Assistant_CHECKPOINT_2026-12-03_M3_2_S1_LOCAL_E2E.md` (58 baris dihapus)
- `docs/opencode/AI_QA_Assistant_FULL_SOURCE_AUDIT_20261204.md` (221 baris dihapus)
- `docs/opencode/M3_2_S1_R6_API_CONTRACT_AUDIT.md` (478 baris dihapus)
- Dan 33 file lainnya.

---

## Daftar Untracked Files (145 file)

### A. Source code dan test proyek (AMAN untuk disinkronkan)

| File | Ukuran | Tipe | Keterangan |
|------|--------|------|------------|
| `core/screenshot_evidence.py` | 1,938 bytes | .py | Helper viewport metadata (CHECKPOINT-16D) — BARU, penting |
| `tests/test_screenshot_viewport_metadata.py` | 25,217 bytes | .py | Regression test viewport (CHECKPOINT-16D, 18) — BARU, penting |
| `tests/test_document_viewer_screenshot_layout.py` | 13,922 bytes | .py | Document viewer layout test (CHECKPOINT-16C) — BARU, penting |
| `tests/test_playground_server_backlog.py` | 7,087 bytes | .py | Backlog test |
| `tests/test_agent_ai_scenario_menu.py` | 19,087 bytes | .py | AI scenario menu test |
| `tests/test_document_generator.py.fixed` | 443 bytes | .fixed | Fixed version dari test_generator |
| `docs/capture_browser_evidence.py` | 3,595 bytes | .py | Browser evidence capture script |
| `backup_test.py` | 673 bytes | .py | Backup test script |

### B. Dokumentasi dan checkpoint (AMAN untuk disinkronkan)

File-file berikut adalah dokumen checkpoint, audit, dan laporan yang relevan untuk sinkronisasi:

**Checkpoint baru (CHECKPOINT-16A s.d. 18):**
- `docs/AI_QA_Assistant_CHECKPOINT_2026-12-08_CHECKPOINT_16A_MENU12_NEWLINE_FIX.md`
- `docs/AI_QA_Assistant_CHECKPOINT_2026-12-08_CHECKPOINT_16B_MENU10_OUTPUT.md`
- `docs/AI_QA_Assistant_CHECKPOINT_2026-12-08_CHECKPOINT_16C_SCREENSHOT_ORIENTATION.md`
- `docs/AI_QA_Assistant_CHECKPOINT_2026-12-08_CHECKPOINT_18_MOBILE_VIEWPORT.md`
- `docs/AI_QA_Assistant_CHECKPOINT_2026-12-08_CHECKPOINT_18_VERIFICATION.md`

**Checkpoint dan audit lama (Desember 2024):**
- Berbagai file `docs/AI_QA_Assistant_CHECKPOINT_2026-12-03_*` dan `docs/AI_QA_Assistant_CHECKPOINT_2026-12-04_*`
- `docs/AI_QA_Assistant_FULL_SOURCE_AUDIT_20261204.md`
- `docs/M4_Implementation_Audit_20261204.md`
- Dan lainnya (lihat daftar lengkap di atas)

### C. File sementara/cache/log (DIKECUALIKAN dari sinkronisasi)

| File | Ukuran | Alasan pengecualian |
|------|--------|---------------------|
| `0` | 8 bytes | File tanpa nama/ekstensi, asal tidak diketahui |
| `Apply_AI_QA_U5.bat` | 2,752 bytes | Batch file instalasi, spesifik office |
| `Apply_AI_QA_U5_PS7_Fix.bat` | 2,871 bytes | Batch file fix, spesifik office |
| `Apply_AI_QA_U5_PS7_Fix_v2.bat` | 2,970 bytes | Batch file fix v2, spesifik office |
| `Collect_AI_QA_U5_Source.bat` | 2,754 bytes | Batch file koleksi sumber, spesifik office |
| `FINAL_M3_SUMMARY.md` | 2,351 bytes | Ringkasan akhir M3 |
| `FINAL_SUMMARY.txt` | 2,692 bytes | Ringkasan akhir (tekstual) |
| `FINAL_SUMMARY_ALL.md` | 4,167 bytes | Ringkasan semua |
| `FINAL_SUMMARY_ALL_PHASES.md` | 4,816 bytes | Ringkasan semua fase |
| `FINAL_SUMMARY_P9_3_TO_*.md` | Berbagai | Ringkasan P9.3 |
| `git_untracked.txt` | 3,853 bytes | Daftar untracked, bukan source |
| `M3_2_S1_SUMMARY.md` | 1,658 bytes | Ringkasan M3.2.S1 |
| `M3_2_S1_R4_3_VENV_GREENLET_DIAGNOSTICS.txt` | 2,132 bytes | Diagnostik greenlet |
| `orientation_report.md` | 4,249 bytes | Laporan orientasi |
| `test_output.txt` | 0 bytes | File output kosong |
| `backup_test.py` | 673 bytes | Script backup tes |
| `docs/demo_samples/` | Direktori | Sampel demo, tidak perlu sinkronisasi |
| `docs/smoke_test.png` | 767,899 bytes | Gambar hasil smoke test |
| `docs/smoke_test_diagnostics.txt` | 1,181 bytes | Diagnostik smoke test |
| `docs/smoke_test_results.json` | 469 bytes | Hasil smoke test |
| `docs/test_log_20261204_actual.md` | 8,840 bytes | Log tes |
| `docs/test_summary_20261204.json` | 42,130 bytes | Ringkasan tes |
| `docs/test_summary_20261204_final.json` | 2,335 bytes | Ringkasan tes final |
| `exports/` | Direktori | Hasil export |
| `docs/opencode/OFFICE_SYNC_01_REPOSITORY_AUDIT_20261208.md` | 13,916 bytes | Audit sinkron office, spesifik kantor |

### D. File backup (.bak) — DIKECUALIKAN

| File | Ukuran | Alasan |
|------|--------|--------|
| `core/ai_provider.py.bak` | 8,920 bytes | Backup file |
| `core/ai_provider_backup.py` | 8,920 bytes | Backup file |
| `core/ai_scenario_generator_backup.py` | 18,493 bytes | Backup file |
| `core/findings_backup.py` | 21,023 bytes | Backup file |
| `core/test_run_manager_backup.py` | 16,390 bytes | Backup file |

### E. Virtual environment / dependency lokal

Tidak ada `.venv`, `venv`, atau direktori virtual environment lainnya yang muncul dalam `git status --short` sebagai untracked. `.venv-scanner` kemungkinan besar tidak ada di working directory atau sudah diabaikan melalui mekanisme lain (meski tidak ada file `.gitignore` di root).

### F. File sensitif (kredensial, token, cookie, data klien)

Tidak ada file dengan nama yang mengandung kata kunci sensitif (`.env`, `credential`, `secret`, `token`, `secret`, `password`, `key.pem`, `id_rsa`, dll.) dalam daftar untracked. Namun, beberapa file `.zip` dan `.bak` mungkin mengandung data yang tidak diketahui — **tidak boleh dibaca atau disinkronkan tanpa inspeksi lebih lanjut**.

File yang perlu waspada:
- Semua file `.zip` (33 file) — mungkin mengandung arsip data
- Semua file `.bak` (5 file) — backup yang mungkin mengandung data lama

---

## .gitignore dan Aturan Pengecualian

**Tidak ada file `.gitignore` di root repository.** Ini berarti semua file yang tidak di-track oleh git akan muncul sebagai untracked. Tidak ada aturan pengecualian yang secara otomatis mencegah file sementara atau sensitif dari muncul dalam git status.

**Rekomendasi:** Buat file `.gitignore` untuk mengecualikan:
- `*.bak`, `*_backup.py`, `*.fixed`
- `*.log`, `test_output.txt`, `orientation_report.md`
- `smoke_test.*`, `test_*_2026*.json`, `test_*_2026*.md`
- `.venv*`, `exports/`, `demo_samples/`
- `Apply_*.bat`, `Collect_*.bat`
- `FINAL_*`, `M3_2_S1_*`

---

## Remote Tracking Branch

- Branch lokal: `master`
- Remote tracking: `origin/master`
- Commit HEAD lokal: `0641514`
- Commit remote origin/master: `0641514` (sama)
- **STATUS:** HEAD tidak tertinggal dan tidak berbeda dari remote. Sinkronisasi hanya perlu meng-upload perubahan lokal (push) setelah commit.

**Perhatian:** Tidak ada operasi `fetch` atau `pull` yang dilakukan. Informasi ini didasarkan pada `git branch -vv` yang menunjukkan `[origin/master]` tanpa tanda `ahead` atau `behind`.

---

## Perubahan Dokumentasi Relokasi `docs/opencode/*`

36 file di `docs/opencode/*` memiliki status `D` (deleted) dalam git diff --name-status. Namun, file-file dengan nama yang sama (atau mirip) juga muncul sebagai untracked di:
- `docs/AI_QA_Assistant_CHECKPOINT_2026-12-03_*` (baru di root docs/)
- `docs/AI_QA_Assistant_CHECKPOINT_2026-12-04_*` (baru di root docs/)
- `docs/opencode/CHECKPOINT_15*.md` (baru di docs/opencode/)
- `docs/opencode/OFFICE_SYNC_01_REPOSITORY_AUDIT_20261208.md` (baru)

**Interpretasi:** Dokumen lama di `docs/opencode/*` telah dihapus dari tracking git, dan versi baru (atau yang sama) telah muncul sebagai untracked di lokasi yang berbeda (root `docs/` atau tetap di `docs/opencode/` namun dengan nama yang berbeda). Ini adalah relokasi dokumentasi checkpoint.

**Risiko:** Jika file-file ini di-commit dan di-push, 36 file `docs/opencode/*` akan dihapus dari remote, dan file-file baru akan ditambahkan. Ini adalah perubahan yang sengaja (relokasi dokumentasi) namun perlu dipastikan dengan tim.

---

## Risiko Konflik atau Kehilangan Pekerjaan

| Risiko | Tingkat | Penjelasan |
|--------|---------|------------|
| 36 file `docs/opencode/*` dihapus | Tinggi | Jika dipush, semua 36 file akan hilang dari remote. Pastikan tim setuju dengan relokasi ini. |
| File `.bak` dan `*_backup.py` disinkronkan | Sedang | File backup mungkin tidak perlu ada di remote. |
| File `.zip` besar (hingga 967 KB) | Sedang | Membesarinya repository remote secara signifikan. |
| Tidak ada `.gitignore` | Tinggi | File sementara akan terus muncul sebagai untracked di setiap sinkronisasi. |
| File `0` (tanpa ekstensi, 8 bytes) | Rendah | Asal tidak diketahui, mungkin perlu investigasi. |
| Homepage checkpoint 16D/17 belum ada sebagai file .md | Rendah | Dokumentasi checkpoint 16D dan 17 belum ada di `docs/` (hanya ada dalam riwayat percakapan). |

---

## Rekomendasi Daftar File untuk Staging Selektif

### Prioritas TINGGI (harus di-staging)
| File | Alasan |
|------|--------|
| `modules/frontend_scanner.py` | CHECKPOINT-16D/18 — viewport field |
| `modules/website_discovery.py` | CHECKPOINT-16D/18 — viewport |
| `modules/generic_uat_inspection.py` | CHECKPOINT-16D/18 — viewport |
| `core/test_execution_engine.py` | CHECKPOINT-16D — viewport metadata |
| `core/document_viewer.py` | CHECKPOINT-16C — orientation fix |
| `agent.py` | CHECKPOINT-16A — menu newline fix |
| `tests/test_screenshot_viewport_metadata.py` | CHECKPOINT-16D/18 — regression test baru |
| `tests/test_document_viewer_screenshot_layout.py` | CHECKPOINT-16C — layout test baru |
| `tests/test_homepage_inspection.py` | CHECKPOINT-16D — viewport assertion |
| `tests/test_test_case_model.py` | CHECKPOINT-17 — test isolation fix |
| `tests/test_document_generator.py` | CHECKPOINT-17 — test isolation fix |
| `tests/test_agent_menu_and_restriction.py` | CHECKPOINT-16A — menu test |
| `docs/PROJECT_WORKING_RULES.md` | Kebijakan model AI (baru) |

### Prioritas SEDANG (pertimbangkan untuk di-staging)
| File | Alasan |
|------|--------|
| `docs/AI_QA_Assistant_CHECKPOINT_2026-12-08_CHECKPOINT_16A_MENU12_NEWLINE_FIX.md` | Dokumentasi checkpoint |
| `docs/AI_QA_Assistant_CHECKPOINT_2026-12-08_CHECKPOINT_16B_MENU10_OUTPUT.md` | Dokumentasi checkpoint |
| `docs/AI_QA_Assistant_CHECKPOINT_2026-12-08_CHECKPOINT_16C_SCREENSHOT_ORIENTATION.md` | Dokumentasi checkpoint |
| `docs/AI_QA_Assistant_CHECKPOINT_2026-12-08_CHECKPOINT_18_MOBILE_VIEWPORT.md` | Dokumentasi checkpoint 18 |
| `docs/AI_QA_Assistant_CHECKPOINT_2026-12-08_CHECKPOINT_18_VERIFICATION.md` | Verifikasi checkpoint 18 |

### DIKECUALIKAN (jangan di-staging)
- Semua file `.bak`, `*_backup.py`
- Semua file `.bat`
- Semua file `.zip` (kecuali jika sengaja untuk arsip)
- `exports/`, `demo_samples/`
- `smoke_test.*`, `test_output.txt`, `orientation_report.md`
- `FINAL_*`, `M3_2_S1_*`, `git_untracked.txt`
- `backup_test.py`
- `docs/smoke_test.png`, `docs/smoke_test_diagnostics.txt`
- File `.json` dan `.txt` hasil test (kecuali dokumentasi yang bermakna)

---

## Rekomendasi Langkah Berikutnya

1. **Buat `.gitignore`** untuk mencegah file sementara muncul di masa mendatang.
2. **Review 36 file `docs/opencode/*` yang dihapus** — konfirmasi dengan tim apakah relokasi dokumentasi ini disetujui.
3. **Staging selektif** hanya file source code, test, dan dokumentasi checkpoint yang relevan (lihat daftar Prioritas TINGGI dan SEDANG di atas).
4. **Jangan menambahkan file `.bak`, `.zip`, `.bat`, atau file sementara** ke staging.
5. **Setelah staging dan commit**, baru lakukan `push` ke `origin/master`.
6. **Jangan melakukan `fetch` atau `pull`** sebelum semuanya diverifikasi, sesuai batasan tugas ini.

---

**Status inventori: SELESAI**  
**File laporan:** `docs/AI_QA_Assistant_GIT_SYNC_2026-12-08_INVENTORY.md`  
**Tidak ada file yang diubah dalam proses inventori ini.**
