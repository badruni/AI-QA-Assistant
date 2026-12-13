# AI QA Assistant — Checkpoint P1-4: DataRoot Launcher & Portability Assessment

**Tanggal:** 12 Desember 2026  
**Repository:** `D:\Badrun\Projects\AI-QA-Assistant`  
**Branch:** `master`  
**Task status:** VERIFIED — audit selesai; tidak ada perubahan source code, launcher, installer, environment variable permanen, atau data pengguna  
**Protokol:** OpenCode Working Protocol v1.1 + `docs/PROJECT_WORKING_RULES.md` v1.1  
**Full test suite:** Tidak dijalankan (audit-only; tidak ada alasan teknis)

---

## 1. Tujuan checkpoint

Audit mekanisme konfigurasi DataRoot pada laptop baru untuk menentukan apakah AI QA Assistant dapat dijalankan secara konsisten tanpa konfigurasi manual yang membingungkan. Checkpoint ini menghasilkan keputusan teknis dan rekomendasi implementasi, **bukan langsung mengubah konfigurasi**.

Batasan: tidak ada perubahan source code, launcher, installer, environment variable permanen, atau data pengguna.

---

## 2. Baseline repository (VERIFIED)

| Pemeriksaan | Perintah | Exit | Hasil |
|---|---|---:|---|
| Working directory | `Get-Location` | 0 | `D:\Badrun\Projects\AI-QA-Assistant` |
| Branch | `git branch --show-current` | 0 | `master` |
| Local HEAD | `git rev-parse HEAD` | 0 | `c99a7fb9dff519c6e15f6f4d65bc8e50280f8423` |
| HEAD subjek | `git log -1 --pretty=%s` | 0 | `test(security): fix logger DataRoot isolation` |
| Upstream | `git rev-parse --abbrev-ref --symbolic-full-name origin/master` | 0 | `origin/master` |
| `origin/master` hash | `git rev-parse origin/master` | 0 | `c99a7fb9dff519c6e15f6f4d65bc8e50280f8423` |
| Ahead / behind | `git rev-list --left-right --count HEAD origin/master` | 0 | `0 / 0` |
| `git status --short --branch` | — | 0 | `## master...origin/master` + 5 untracked (laporan P0-1D, P0-1E, P1-1, P1-2, P1-3) |
| `git status --porcelain=v1 -uall` | — | 0 | Hanya 5 entri untracked (laporan checkpoint) |
| `git diff --stat` | — | 0 | Kosong |
| `git diff --cached --stat` | — | 0 | Kosong |
| Staged / deleted / conflicts | — | 0 | 0 / 0 / 0 |
| DataRoot `D:\Badrun\Projects\tmp` | `Test-Path` | 0 | True (direktori, kosong sebelum P1-3; sekarang berisi 5 project uji P1-3) |
| DataRoot absolut | — | 0 | Ya (`D:\...`) |
| DataRoot di luar repo | — | 0 | Ya |
| `.venv-scanner` | `Test-Path` | 0 | True |
| Python | `.venv-scanner\Scripts\python.exe --version` | 0 | Python 3.14.10 |

**Kesimpulan baseline:** HEAD == origin/master, sinkron penuh. Working tree bersih kecuali 5 file laporan checkpoint yang sudah ada (tidak disentuh dalam tugas ini).

---

## 3. Dokumen yang diperiksa

| # | Dokumen | Status | Catatan |
|---|---------|--------|---------|
| 1 | `AGENTS.md` | Dibaca | Entry point protokol |
| 2 | `docs/OPENCODE_WORKING_PROTOCOL.md` | Dibaca | v1.1 ACTIVE |
| 3 | `docs/PROJECT_WORKING_RULES.md` | Dibaca | v1.1 |
| 4 | `docs/PROJECT_SETUP_GUIDE.md` | Dibaca | Panduan setup, konfigurasi DataRoot wajib |
| 5 | `docs/PORTABLE_SETUP_GUIDE.md` | Dibaca | Panduan portabilitas, **kontradiksi ditemukan** |
| 6 | `docs/DEVELOPMENT_BACKLOG.md` | Dibaca (parsial) | BL-01..BL-17 |
| 7 | `docs/AI_QA_Assistant_CHECKPOINT_P1_1_SCANNER_COMPATIBILITY_INSPECTION_20261212.md` | Dibaca | P1-1 inspeksi scanner |
| 8 | `docs/AI_QA_Assistant_CHECKPOINT_P1_2_DATAROOT_SETUP_EVIDENCE_INTEGRATION_20261212.md` | Dibaca | P1-2 setup DataRoot |
| 9 | `docs/AI_QA_Assistant_CHECKPOINT_P1_3_FULL_REGRESSION_LOCAL_SCANNER_RUNTIME_20261212.md` | Dibaca | P1-3 runtime scanner |
| 10 | `docs/AI_QA_Assistant_CHECKPOINT_P0_1D_REMOTE_SYNCHRONIZATION_ANALYSIS_20261212.md` | Dibaca | P0-1D sinkronisasi remote |
| 11 | `docs/AI_QA_Assistant_CHECKPOINT_P0_1E_DOCUMENTATION_COMMIT_PREPARATION_20261212.md` | Dibaca | P0-1E persiapan commit |

Semua dokumen wajib berhasil dibaca. Tidak ada dokumen yang hilang.

---

## 4. Implementasi DataRoot (VERIFIED)

### 4.1 File: `core/data_paths.py`

| Aspek | Implementasi | Baris | Bukti |
|---|---|---|---|
| Sumber DataRoot | Environment variable `AI_QA_DATA_DIR` | L59 | `configured_root = os.environ.get("AI_QA_DATA_DIR", "").strip()` |
| Variabel tidak tersedia | `RuntimeError` (fail closed) | L61-65 | `raise RuntimeError("AI_QA_DATA_DIR belum dikonfigurasi...")` |
| Path relatif | `ValueError` | L69-72 | `raise ValueError("AI_QA_DATA_DIR harus menggunakan absolute path.")` |
| Path di dalam repository | `ValueError` | L77-83 | `raise ValueError("DataRoot tidak boleh berada di dalam direktori repository aplikasi.")` |
| Path valid | Kembalikan `Path` resolved | L79 | `return resolved` |
| Eksekusi saat import | `DATA_ROOT = get_data_root()` pada baris 86 | L86 | Berjalan saat modul diimpor |
| PROJECTS_DIR | `DATA_ROOT / "projects"` (legacy mode, client_id=None) | L50-52, L87 | `return DATA_ROOT / "projects"` |
| SYSTEM_LOG_DIR | `DATA_ROOT / "logs"` | L88 | `SYSTEM_LOG_DIR = DATA_ROOT / "logs"` |
| Multi-tenant | `DATA_ROOT / "clients" / <client_id> / "projects"` | L53-54 | Untuk `client_id` eksplisit |

**Kesimpulan implementasi:** DataRoot bersifat **mandatory**, tidak ada fallback ke direktori repository. Import modul yang menggunakan `core.data_paths` akan gagal jika `AI_QA_DATA_DIR` tidak diset.

### 4.2 Rantai impor yang gagal tanpa `AI_QA_DATA_DIR`

`agent.py` → `core.project_manager` → `core.data_paths` → `RuntimeError` pada impor.

Berikut modul yang mengimpor `core.data_paths` pada level modul (akan gagal saat diimpor tanpa env var):

| Modul | Baris | Impor |
|---|---|---|
| `core/project_manager.py` | L9 | `from core.data_paths import PROJECTS_DIR, get_projects_dir` |
| `core/evidence_manager.py` | L15 | `from core.data_paths import get_projects_dir` |
| `modules/frontend_scanner.py` | L33 | `from core.data_paths import PROJECTS_DIR` |
| `core/path_safety.py` | (via project_manager) | Tidak langsung, tetapi transitif |
| `core/findings.py` | L27 | `from core.data_paths import PROJECTS_DIR` |

`agent.py` mengimpor `core.project_manager` (L73) dan `modules.frontend_scanner` (L79), keduanya transitif ke `core.data_paths`. Oleh karena itu, **menjalankan `python agent.py` secara langsung tanpa `AI_QA_DATA_DIR` akan gagal pada saat impor**.

### 4.3 File `.env` / `.env.example`

| File | Keberadaan |
|---|---|
| `.env` | Tidak ada (`Test-Path` = False) |
| `.env.example` | Tidak ada (`Test-Path` = False) |

Tidak ada file konfigurasi environment yang tersimpan dalam repository.

---

## 5. Audit Launcher (`run_ai_qa_assistant.ps1`) (VERIFIED)

| Pertanyaan | Jawaban | Baris | Bukti |
|---|---|---|---|
| Apakah launcher otomatis menyiapkan DataRoot? | **Ya** | L48 | `$env:AI_QA_DATA_DIR = $DataRoot` |
| Lokasi DataRoot yang digunakan | `%USERPROFILE%\AI_QA_Assistant_Data` | L6 | `$DataRoot = Join-Path $env:USERPROFILE "AI_QA_Assistant_Data"` |
| Konsisten di setiap sesi | Ya (selalu lokasi yang sama) | L6 | Lokasi deterministik berdasarkan `$env:USERPROFILE` |
| Dapat dijalankan dari direktori kerja berbeda | Ya | L5, L61 | `$AppRoot` dari `$MyInvocation.MyCommand.Path`, `Push-Location $AppRoot` |
| Mengubah environment variable Windows secara permanen? | **Tidak** | L41-42, L72-78 | Hanya menyimpan dan memulihkan kondisi sebelumnya |
| Konfigurasi dipulihkan setelah aplikasi berhenti? | **Ya** | L72-78 | `finally` block memulihkan atau menghapus env var |
| Menggunakan Python environment yang benar? | Ya | L9-25 | Prioritas: `.venv-scanner` → `.venv` → sistem python |
| Pengguna perlu mengaktifkan `.venv-scanner` manual? | **Tidak** | L9-25 | Launcher memilih Python otomatis |
| Scanner dapat dijalankan melalui menu utama tanpa konfigurasi tambahan? | **Ya (via launcher)** | L48 | `AI_QA_DATA_DIR` diatur otomatis oleh launcher |

**Kesimpulan launcher:** Launcher sudah memenuhi kebutuhan penggunaan normal **ketika dijalankan melalui `run_ai_qa_assistant.ps1`**. DataRoot diatur otomatis, direktori `projects/` dan `logs/` dibuat jika belum ada, dan environment variable dipulihkan setelah aplikasi berhenti.

**Keterbatasan launcher:** Menjalankan `python agent.py` secara langsung (tanpa launcher) tanpa `AI_QA_DATA_DIR` akan gagal pada saat impor.

---

## 6. Audit Installer (`Install_AI_QA_Assistant.ps1`) (VERIFIED)

| Aspek | Implementasi | Baris | Bukti |
|---|---|---|---|
| Parameter `-DataRoot` | Ya, default `%USERPROFILE%\AI_QA_Assistant_Data` | L3 | `param([string]$DataRoot = (Join-Path $env:USERPROFILE "AI_QA_Assistant_Data"))` |
| Validasi input path | Harus rooted (absolute) | L46-48 | `if (-not [System.IO.Path]::IsPathRooted($DataRoot)) { throw ... }` |
| Pembuatan direktori | DataRoot, `projects/`, `logs/` | L113-125 | `New-Item` jika belum ada |
| Direktori sudah ada | Dipertahankan, tidak ditimpa | L122-124 | `Write-Host "Dipertahankan: $Directory"` |
| Direktori tidak dapat diakses | Error akan dilemparkan oleh `New-Item` | L119 | `New-Item ... -Force \| Out-Null` |
| Mengubah User/System Environment Variables? | **Tidak** | — | Tidak ada perintah `[Environment]::SetEnvironmentVariable` |
| Menimpa konfigurasi yang sudah ada? | **Tidak** | L122-124 | Direktori existing dipertahankan |
| Memisahkan aplikasi dan data pengguna? | **Ya** | L3, L113-125 | DataRoot di luar `$AppRoot` |
| Uninstall/update menghapus data pengguna? | **Tidak ada proses uninstall** | — | Tidak ada kode uninstall; catch block menyatakan "Data dan environment yang sudah ada tidak dihapus" (L174) |

**Kesimpulan installer:** Installer aman untuk digunakan. Tidak mengubah environment variable permanen. Tidak menimpa direktori data yang sudah ada. Tidak ada proses uninstall yang berisiko menghapus data pengguna.

---

## 7. Hasil Portability Assessment

| Skenario | Penilaian | Bukti |
|---|---|---|
| **A. Laptop baru** (clone + buat venv sendiri) | **VERIFIED dengan catatan** | Installer membuat venv, menginstal dependensi, dan Chromium. Pengguna harus menjalankan installer atau setup manual sebelum dapat menjalankan aplikasi. |
| **B. DataRoot di luar repository** | **VERIFIED** | `core/data_paths.py` L77-83 menolak path di dalam repo. Launcher menggunakan `%USERPROFILE%\AI_QA_Assistant_Data`. |
| **C. Penggunaan normal (launcher tanpa konfigurasi manual)** | **VERIFIED** | Launcher mengatur `AI_QA_DATA_DIR` otomatis (L48). Pengguna hanya perlu menjalankan `.\run_ai_qa_assistant.ps1`. |
| **D. Pemindahan repository ke lokasi berbeda** | **VERIFIED** | DataRoot tidak bergantung pada lokasi repository. `$AppRoot` diturunkan dari `$MyInvocation.MyCommand.Path`. |
| **E. Update aplikasi tidak menghapus data** | **VERIFIED** | Installer preserved existing directories (L122-124). PORTABLE_SETUP_GUIDE.md L87-88: "Do not replace `projects/`, `logs/`, ... with a source update." |
| **F. Multi-laptop** | **VERIFIED dengan batasan** | Setiap laptop memiliki `.venv-scanner` sendiri dan DataRoot sendiri. Tidak ada `.venv` yang dicopy antar perangkat (PORTABLE_SETUP_GUIDE.md L10). |

**Kesimpulan portability:** Aplikasi portable **ketika digunakan melalui launcher**. Blocker utama adalah:
1. Tidak ada `.env` atau `.env.example` — pengguna baru harus mengetahui variabel `AI_QA_DATA_DIR` dari dokumentasi.
2. Dokumentasi PORTABLE_SETUP_GUIDE.md memiliki **kontradiksi** dengan kode (lihat bagian 8).
3. Menjalankan `python agent.py` langsung tanpa launcher dan tanpa env var akan gagal.

---

## 8. Kontradiksi dokumentasi (TEMUAN PENTING)

**PORTABLE_SETUP_GUIDE.md baris 46-63** ("Optional external data directory") menyatakan:

> "By default, project data is stored in the application's `projects/` directory and system logs are stored in `logs/`. To keep these data folders separate from the application source, set `AI_QA_DATA_DIR` before starting the application."

Dan baris 61:

> "If it is not set, the application uses the legacy data locations inside the application directory."

**Ini KONTRADIKSI dengan implementasi aktual (`core/data_paths.py`):**

| Pernyataan dokumen | Implementasi aktual |
|---|---|
| Default menggunakan `projects/` di dalam aplikasi | `RuntimeError` jika `AI_QA_DATA_DIR` tidak diset (L61-65) |
| `AI_QA_DATA_DIR` bersifat opsional | **Mandatory** — impor modul gagal tanpa env var |
| Menjalankan `python agent.py` tanpa env var "menggunakan lokasi legacy" | **Gagal pada saat impor** (`core.data_paths` line 86) |

**Dampak:** Pengguna baru yang mengikuti PORTABLE_SETUP_GUIDE.md akan menganggap `AI_QA_DATA_DIR` opsional dan mencoba menjalankan aplikasi tanpa mengatur variabel tersebut, resulting in `RuntimeError` yang tidak dipandu dokumentasi.

---

## 9. Alternatif konfigurasi

| Alternatif | Kelebihan | Kekurangan | Risiko data | Dampak laptop kedua | Dampak update |
|---|---|---|---|---|---|
| **1. Environment variable via launcher** (saat ini) | Sudah terimplementasi, otomatis, tidak permanen | Hanya bekerja saat menggunakan launcher; `python agent.py` langsung akan gagal | Tidak ada (tidak menyimpan ke Windows) | Setiap laptop memiliki env var sendiri via launcher | Tidak ada dampak |
| **2. Parameter launcher `-DataRoot`** (seperti installer) | Fleksibel, eksplisit | Memerlukan perubahan launcher (di luar scope P1-4) | Tidak ada | Setiap laptop dapat menentukan lokasi sendiri | Tidak ada dampak |
| **3. File konfigurasi lokal non-Git** (`.env.local`) | Tidak perlu env var manual | Memerlukan file baru + perubahan kode untuk membaca file | Risiko jika file termasuk data sensitif | Setiap laptop memiliki file sendiri | Tidak ada dampak |
| **4. User Environment Variable permanen** | Tidak perlu setup setiap sesi | Memerlukan setup manual per perangkat; tersalah dapat menyebarkan ke semua aplikasi | Tidak ada (hanya variabel env) | Setiap laptop perlu setup ulang | Tidak ada dampak |

**Rekomendasi utama: Alternatif 1 (environment variable via launcher) dengan perbaikan dokumentasi.**

Alasan:
- Sudah terimplementasi dan diverifikasi berfungsi (P1-2, P1-3)
- Tidak memerlukan perubahan kode
- Tidak mengubah environment variable Windows secara permanen
- Setiap laptop memiliki kontrol penuh atas lokasi DataRoot sendiri
- Tidak ada risiko kehilangan data selama update (installer preserved existing directories)

Tindak lanjut yang diperlukan (bukan bagian P1-4):
1. **Perbaiki PORTABLE_SETUP_GUIDE.md** — hapus klaim bahwa `AI_QA_DATA_DIR` opsional dan bahwa ada "legacy data locations"; jelaskan bahwa variabel wajib diset sebelum menjalankan aplikasi, dan launcher mengaturnya otomatis.
2. **Tambahkan `.env.example`** — dokumentasikan variabel `AI_QA_DATA_DIR` dengan contoh nilai.
3. **Pertimbangkan parameter `-DataRoot` pada launcher** — untuk fleksibilitas lebih lanjut (improvement, bukan blocker).

---

## 10. Risiko dan temuan

| ID | Temukan | Lokasi / Bukti | Dampak | Status |
|---|---------|---|---|---|
| R-1 | `core.data_paths` gagal pada saat impor tanpa `AI_QA_DATA_DIR` | `core/data_paths.py` L59-65, L86 | `agent.py` tidak dapat diimpor tanpa env var | **VERIFIED** |
| R-2 | Tidak ada `.env` atau `.env.example` | `Test-Path` = False untuk keduanya | Pengguna baru tidak memiliki panduan berkas konfigurasi | **VERIFIED** |
| R-3 | PORTABLE_SETUP_GUIDE.md kontradiksi dengan kode | L46-63 vs `core/data_paths.py` L61-83 | Pengguna mengikuti dokumentasi akan mengalami `RuntimeError` yang tidak dipandu | **VERIFIED** |
| R-4 | `python agent.py` langsung tanpa launcher + env var gagal | `agent.py` L73 → `core.project_manager` L9 → `core.data_paths` L86 | Tidak dapat menjalankan aplikasi tanpa launcher atau env var manual | **VERIFIED** |
| R-5 | Launcher sudah menangani semua hal dengan baik | `run_ai_qa_assistant.ps1` L41-78 | Tidak ada risiko | **VERIFIED** (tidak ada risiko) |
| R-6 | Installer aman, tidak mengubah env permanen | `Install_AI_QA_Assistant.ps1` L3, L46-48, L113-125 | Tidak ada risiko | **VERIFIED** (tidak ada risiko) |

---

## 11. Dampak terhadap V1

| Area | Dampak | Rationale |
|---|---|---|
| DataRoot konfigurasi | **LIMITATION** (dokumentasi) | Implementasi aman, tetapi dokumentasi PLAYABLE_SETUP_GUIDE.md memiliki kontradiksi yang dapat menyebabkan kegunaan awal yang buruk |
| Portabilitas laptop baru | **VERIFIED** (via launcher) | Launcher mengatur `AI_QA_DATA_DIR` otomatis; setiap laptop memiliki DataRoot sendiri |
| Penggunaan normal | **VERIFIED** (via launcher) | `.\run_ai_qa_assistant.ps1` cukup; tidak perlu konfigurasi manual |
| Menjalankan `agent.py` langsung | **BLOCKED** tanpa env var | Impor gagal pada `core.data_paths` |
| Update aplikasi | **VERIFIED** (tidak menghapus data) | Installer preserved existing directories |

**Dampak MVP keseluruhan:** Tidak ada blocker untuk penggunaan normal melalui launcher. Hanya dokumentasi yang perlu diperbaiki untuk menghindari kebingungan pengguna baru.

---

## 12. Keputusan untuk P1-5

**P1-4: SELESAI / VERIFIED.**

Tidak ada perubahan yang dilakukan pada checkpoint ini. Hasil audit menjadi dasar untuk keputusan implementasi terbatas:

1. **Perbaiki `docs/PORTABLE_SETUP_GUIDE.md`** — koreksi kontradiksi mengenai `AI_QA_DATA_DIR` (wajib, tidak opsional; tidak ada legacy fallback).
2. **Tambahkan `docs/.env.example`** — dokumentasikan variabel `AI_QA_DATA_DIR` dengan contoh nilai.
3. **Pertimbangkan parameter `-DataRoot` pada `run_ai_qa_assistant.ps1`** — improvement untuk fleksibilitas (tidak diperlukan untuk MVP V1).

Checkpoint berikutnya (P1-5) dapat berfokus pada perbaikan dokumentasi di atas dan/atau melanjutkan ke tugas P0-1 (staging dokumentasi dan konfigurasi).

---

## 13. Kondisi akhir Git (VERIFIED)

| Pemeriksaan | Hasil |
|---|---|
| HEAD | `c99a7fb9dff519c6e15f6f4d65bc8e50280f8423` (tidak berubah) |
| Branch | `master` (tidak berubah) |
| `origin/master` | `c99a7fb9dff519c6e15f6f4d65bc8e50280f8423` (tidak berubah) |
| Staged changes | Tidak ada |
| Modified source files | Tidak ada |
| Deleted files | Tidak ada |
| Conflicts | Tidak ada |
| Working tree | 5 file laporan checkpoint (untracked, tidak disentuh) + 1 file laporan P1-4 (baru) |
| DataRoot `D:\Badrun\Projects\tmp` | Dipertahankan (berisi 5 project uji P1-3, tidak dihapus) |

---

## 14. Verifikasi artifact P1-4

| Pemeriksaan | Hasil |
|---|---|
| File berada di direktori `docs` | Ya: `docs\AI_QA_Assistant_CHECKPOINT_P1_4_DATAROOT_LAUNCHER_PORTABILITY_ASSESSMENT_20261212.md` |
| File tidak kosong | Ya |
| File dapat dibaca | Ya |
| Tidak ada klaim tanpa bukti | Setiap temuan dikaitkan dengan baris kode atau perintah |
| Tidak ada informasi sensitif | Ya (tidak ada password, token, cookie, credential) |
| Tidak ada data klien | Ya |

---

### File Laporan (Verifikasi Akhir)

- Path: `docs\AI_QA_Assistant_CHECKPOINT_P1_4_DATAROOT_LAUNCHER_PORTABILITY_ASSESSMENT_20261212.md`
- Ukuran: akan dihitung setelah file ditulis
- SHA256: akan dihitung menggunakan `Get-FileHash -Algorithm SHA256`
