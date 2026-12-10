# Checkpoint P0.4 — Gitignore Security Hardening

| Field | Value |
|---|---|
| Document | `docs/AI_QA_Assistant_CHECKPOINT_P0_4_GITIGNORE_SECURITY_HARDENING_20261210.md` |
| Date | 2026-12-10 (Asia/Jakarta) |
| Phase / active task | P0.4 — Gitignore Security Hardening (mengikuti audit P0.1) |
| Related checkpoints | `AI_QA_Assistant_CHECKPOINT_P0_1_GIT_DUAL_LAPTOP_AUDIT_20261210.md`, `AI_QA_Assistant_CHECKPOINT_Diskusi_Prioritas_20261210.md`, `AI_QA_Assistant_CHECKPOINT_F1_Test_Logger_Security_DataRoot_Isolation_20261210.md` — tidak ditimpa |
| Protocol version applied | OpenCode Working Protocol 1.1 + `docs/PROJECT_WORKING_RULES.md` v1.1 |
| Task status | **VERIFIED** — perubahan `.gitignore` selesai dan seluruh pemeriksaan wajib lulus |
| Full test suite | Tidak dijalankan (perubahan hanya `.gitignore`; tidak ada alasan teknis) |

> **Batas bukti:** isi browser profile (cookies, session, `Login Data`, `Web Data`, `Local State`) **tidak dibaca, disalin, dipindahkan, atau diubah**. Pemeriksaan hanya memakai metadata filesystem dan perintah Git. Tidak ada `git add`, commit, push, pull, fetch, checkout, reset, clean, atau perubahan branch.

---

## 1. Tujuan

Melakukan hardening `.gitignore` berdasarkan temuan audit P0.1 agar browser profile, session data, backup lokal, arsip dokumentasi, dan artefak runtime tidak dapat masuk Git secara tidak sengaja. Ruang lingkup perubahan hanya `.gitignore`, satu backup `.gitignore`, dan laporan checkpoint ini. Task berhenti sebelum P0-1, staging, commit, atau push.

## 2. Dokumentasi dan checkpoint yang diperiksa

| No | Dokumen | Status baca | Catatan |
|---:|---|---|---|
| 1 | `docs/PROJECT_WORKING_RULES.md` (v1.1) | Dibaca penuh | Aturan status, backup, larangan commit/push |
| 2 | `docs/OPENCODE_WORKING_PROTOCOL.md` (v1.1 ACTIVE) | Dibaca penuh | Workflow, backup, format file, larangan operasi destruktif |
| 3 | `docs/AI_QA_Assistant_CHECKPOINT_P0_1_GIT_DUAL_LAPTOP_AUDIT_20261210.md` | Dibaca (bagian utama + Lampiran C) | Baseline audit, G-1..G-8, klasifikasi |
| 4 | `docs/AI_QA_Assistant_CHECKPOINT_Diskusi_Prioritas_20261210.md` | Dibaca penuh | Keputusan prioritas, larangan `git add .` |
| 5 | `docs/AI_QA_Assistant_CHECKPOINT_F1_Test_Logger_Security_DataRoot_Isolation_20261210.md` | Dibaca penuh | Konteks F1 dan DataRoot |
| 6 | `.gitignore` | Dibaca + hash | Target perubahan |
| 7 | `AGENTS.md` | Dibaca | Entry point protokol |

## 3. Kondisi Git sebelum perubahan (VERIFIED)

| Pemeriksaan | Perintah | Exit | Hasil |
|---|---|---|---|
| Repository | `Get-Location` | 0 | `C:\Users\rbz-01-pc\Projects\AI-QA-Assistant` |
| Branch | `git branch --show-current` | 0 | `master` |
| HEAD | `git rev-parse HEAD` | 0 | `c196a26d3c94a492785f4be7915d44d4422c87f4` |
| Upstream | `git rev-parse --abbrev-ref --symbolic-full-name origin/master` | 0 | `origin/master` |
| Ahead / behind | `git rev-list --left-right --count HEAD...origin/master` | 0 | `0 / 0` |
| `git status --short` | — | 0 | **139 baris** |
| `git status --porcelain=v1 -uall` | — | 0 | **492 baris** (491 untracked file + 1 modified) |
| `.gitignore` di status | `git diff --name-only -- .gitignore` | 0 | Kosong → **belum berubah** |
| Staged | `git diff --cached --name-status` | 0 | Kosong |
| Konflik / deleted | `git ls-files -u` / `git ls-files --deleted` | 0 | 0 / 0 |
| DataRoot | `$env:AI_QA_DATA_DIR` | 0 | `C:\tmp\test_ev`, `Test-Path` = `False` |

File tracked yang modified sebelum task: `tests/test_logger_security.py` (perbaikan F1, **pre-existing**, tidak disentuh pada task ini).

### 3.1 Perbandingan dengan baseline P0.1

| Metrik | P0.1 (sebelum laporan P0.1) | Pre-change P0.4 | Delta |
|---|---:|---:|---:|
| `git status --short` | 138 | **139** | +1 (laporan P0.1) |
| `git status -uall` | 491 | **492** | +1 (laporan P0.1) |
| `.gitignore` ukuran / baris | 1.038 B / 43 | **1.038 B / 43** | 0 |
| `.gitignore` modified | Tidak | **Tidak** | 0 |

Ditemukan **146 file browser profile berubah nama/rotasi** sejak inventaris P0.1 (mis. `LOG`/`LOG.old`, `*-journal`, leveldb `CURRENT`/`LOCK`), seluruhnya di dalam `browser_profile*/`. Tidak ada perubahan nama/hash pada file non-browser selain dua laporan checkpoint P0.1/P0.4. Jumlah file fisik browser tetap **368** (186 + 182). Kondisi ini wajar untuk profil browser aktif, bukan alasan untuk berhenti; `.gitignore` sendiri tidak berubah sehingga baseline aman.

## 4. `.gitignore` sebelum perubahan

| Item | Nilai |
|---|---|
| Ukuran | **1.038 B** |
| Baris | **43** |
| SHA256 | **`6A779D0996DBBC98E0199150F94A29FEDA27C21A1EC770811DDEEFF91D979E25`** |
| Encoding / BOM | UTF-8 **dengan BOM** |
| Line endings | CRLF (43), LF-only 0 |
| Tracked | Ya |
| Trailing whitespace | 0 baris |

## 5. Backup sebelum perubahan (VERIFIED)

| Item | Nilai |
|---|---|
| Lokasi | `backups/before_p0_4_gitignore_20261210_113030/` |
| File backup | `backups/before_p0_4_gitignore_20261210_113030/.gitignore` |
| Ukuran | **1.038 B** |
| SHA256 backup | **`6A779D0996DBBC98E0199150F94A29FEDA27C21A1EC770811DDEEFF91D979E25`** |
| SHA256 sumber saat backup | `6A779D…F979E25` — **identik** |
| Status backup | Di dalam `/backups/` (sudah ignored); tidak muncul di `git status` |
| Backup lama | Tidak ditimpa; folder dibuat baru dengan timestamp |

## 6. Ringkasan perubahan `.gitignore` (G-1 s/d G-8)

| ID | Tingkat | Perubahan | Baris final |
|---|---|---|---|
| G-1 | KRITIS | Tambah `/browser_profile/` dan `/browser_profile_protected/` | 40–41 |
| G-2 | TINGGI | Tambah `/exports/` | 44 |
| G-3 | TINGGI | Tambah `/docs/*.zip` (hanya ZIP langsung di `docs/`) | 45 |
| G-4 | SEDANG | Tambah `*.bak`, `*.backup`, `*.fixed` (global, per ekstensi) | 48–50 |
| G-5 | SEDANG | **Tidak** menambahkan blanket ignore `.opencode/`; komentar penegas ditambahkan | 56–57 |
| G-6 | SEDANG | Tambah `.pytest_cache/` | 53 |
| G-7 | RENDAH | Tambah `/runtime/` | 54 |
| G-8 | RENDAH | Hapus blok komentar usang (5 baris), komentar duplikat (1 baris), dan aturan `/test-results/` duplikat (1 baris; aturan identik tetap aktif) | 11–36 |

Tidak ada aturan lama yang benar diubah atau dihapus selain duplikasi murni. Total: **43 → 57 baris**, **1.038 → 1.380 B**.

### 6.1 Diff ringkas

```diff
@@ baris 11-16
 # Data lokal dan data klien — jangan unggah ke GitHub
-# /projects/
-# /logs/
-# /reports/
-# /backups/
-# /log.txt

@@ baris 22-30
-# Local source-review archives and extracted snapshots (keep out of Git)
 /batch_scripts/.feature_02_delivery_state.json
-/test-results/
@@ akhir file
+# --- P0.4 Git hygiene hardening (2026-12-10) ---
+# Browser profiles contain cookies, sessions, Login Data and Web Data.
+/browser_profile/
+/browser_profile_protected/
+
+# Local exports and documentation ZIP archives.
+/exports/
+/docs/*.zip
+
+# Temporary source/document backups.
+*.bak
+*.backup
+*.fixed
+
+# Pytest cache and runtime artifacts.
+.pytest_cache/
+/runtime/
+
+# NOTE: .opencode/ is intentionally NOT ignored.
+# .opencode/opencode-fallback.jsonc must remain trackable.
```

## 7. Hasil setiap pengujian `git check-ignore` (VERIFIED)

Perintah: `git check-ignore -v -- <path>`; exit **0** = ignored, exit **1** = tidak di-ignore.

| No | Path | Exit | Aturan yang cocok |
|---:|---|---:|---|
| 1 | `browser_profile/Default/Cookies` | **0** | `.gitignore:40:/browser_profile/` |
| 2 | `browser_profile/Default/Login Data` | **0** | `.gitignore:40:/browser_profile/` |
| 3 | `browser_profile_protected/Default/Cookies` | **0** | `.gitignore:41:/browser_profile_protected/` |
| 4 | `exports/example.zip` | **0** | `.gitignore:44:/exports/` |
| 5 | `docs/example.zip` | **0** | `.gitignore:45:/docs/*.zip` |
| 6 | `example.bak` | **0** | `.gitignore:48:*.bak` |
| 7 | `example.backup` | **0** | `.gitignore:49:*.backup` |
| 8 | `example.fixed` | **0** | `.gitignore:50:*.fixed` |
| 9 | `.pytest_cache/example` | **0** | `.gitignore:53:.pytest_cache/` |
| 10 | `runtime/example` | **0** | `.gitignore:54:/runtime/` |

Batas pola diverifikasi: `docs/sub/example.zip` → exit **1** (tidak ikut ignored; `/docs/*.zip` hanya level langsung).

### 7.1 Catatan quirk `git check-ignore` (temuan di luar scope perubahan)

Pada Git `2.47.1.windows.1`, `git check-ignore -v -- <direktori>/` mengembalikan **exit 0 dengan pola kosong** (`.gitignore:55:`) untuk direktori yang sebenarnya **tidak** ignored. Ini terbukti juga untuk `nonexistent_dir/` (exit 0) dan `.opencode/` (exit 0), sedangkan `.opencode` tanpa slash (exit 1). Verifikasi otoritatif memakai `git status --short --ignored` dan `--stdin`:

- `git status --short -- .opencode docs/demo_samples` → `??` (untracked, **bukan** `!!`).
- `.opencode/` dan `docs/demo_samples/` **tidak** masuk daftar `!!`.
- `git check-ignore -v -- .opencode/opencode-fallback.jsonc` → exit **1**.

Quirk ini tidak memengaruhi aturan `.gitignore` dan tidak diperbaiki (di luar scope).

## 8. Bukti `.opencode/opencode-fallback.jsonc` tidak diabaikan (VERIFIED)

| Pemeriksaan | Exit | Hasil |
|---|---:|---|
| `git check-ignore -v -- .opencode/opencode-fallback.jsonc` | **1** | Tidak ada aturan yang cocok |
| `git status --short` | 0 | `?? .opencode/` (tetap untracked, siap ditinjau untuk commit) |
| Isi folder `.opencode/` | — | Hanya `opencode-fallback.jsonc` (481 B) |
| Blanket ignore `.opencode/` | — | **Tidak ditambahkan**; hanya komentar penegas di baris 56–57 |

## 9. Bukti source, test, dan dokumentasi penting tidak diabaikan (VERIFIED)

| Path | Exit | Status |
|---|---:|---|
| `core/logger.py` | **1** | Tidak ignored |
| `tests/test_logger_security.py` | **1** | Tidak ignored |
| `docs/PROJECT_WORKING_RULES.md` | **1** | Tidak ignored |
| `docs/OPENCODE_WORKING_PROTOCOL.md` | **1** | Tidak ignored |
| `docs/AI_QA_Assistant_CHECKPOINT_P0_1_GIT_DUAL_LAPTOP_AUDIT_20261210.md` | **1** | Tidak ignored |
| `agent.py`, `requirements.txt`, `config/project_template.json`, `core/`, `tests/`, `local_test_site/` | **1** | Tidak ignored |

### 9.1 Tracked files terkena aturan ignore

`git ls-files -ci --exclude-standard` → **0 file** (exit 0). Tidak ada tracked file yang menjadi ignored. Tidak ada tracked `*.bak`/`*.backup`/`*.fixed`, `docs/*.zip`, `exports/*`, `.opencode/*`, `.pytest_cache/*`, `runtime/*`, atau `browser_profile*`.

## 10. `.gitignore` setelah perubahan (VERIFIED)

| Item | Nilai |
|---|---|
| Ukuran | **1.380 B** |
| Baris | **57** |
| SHA256 | **`C11CA52C75B90CD6C376198A12C4262ACF76447FCBFBA74EBC79169B0B1ACFBE`** |
| Encoding / BOM | UTF-8 **dengan BOM** (dipertahankan) |
| Line endings | CRLF (57), LF-only 0 |
| Final newline | Ada |
| Trailing whitespace | 0 baris |

### 10.1 Isi lengkap `.gitignore`

```gitignore
.venv/
__pycache__/
*.py[cod]
.env
.DS_Store
Thumbs.db

# Scanner virtual environment
.venv-scanner/

# Data lokal dan data klien — jangan unggah ke GitHub

# File log dan konfigurasi rahasia
*.log
.env.*
!.env.example
# Local source-review archives and extracted snapshots (keep out of Git)
/batch_scripts/documentation_generator_source_review/
/batch_scripts/documentation_layout_source_20261118_154020/
/batch_scripts/documentation_generator_source_review.zip
/batch_scripts/documentation_layout_source_review.zip/test-results/
/handover/
/batch_scripts/.feature_02_delivery_state.json

# Local project data and runtime files - NEVER upload
/projects/
/logs/
/reports/
/backups/
/evidence/
/test-results/
/log.txt
/debug.log
/DEPENDENCY_IMPORT_AUDIT.txt
# Local development batch scripts are archived outside this repository.
/batch_scripts/

# --- P0.4 Git hygiene hardening (2026-12-10) ---
# Browser profiles contain cookies, sessions, Login Data and Web Data.
/browser_profile/
/browser_profile_protected/

# Local exports and documentation ZIP archives.
/exports/
/docs/*.zip

# Temporary source/document backups.
*.bak
*.backup
*.fixed

# Pytest cache and runtime artifacts.
.pytest_cache/
/runtime/

# NOTE: .opencode/ is intentionally NOT ignored.
# .opencode/opencode-fallback.jsonc must remain trackable.
```

## 11. Kondisi Git setelah perubahan (VERIFIED)

| Pemeriksaan | Exit | Hasil |
|---|---:|---|
| `git status --short` | 0 | **90 baris** = `M .gitignore`, `M tests/test_logger_security.py`, 88 entri untracked (86 file + 2 folder) |
| `git status --porcelain=v1 -uall` | 0 | **95 baris** = 2 modified + 93 untracked file |
| `git diff --name-only` | 0 | `.gitignore`, `tests/test_logger_security.py` |
| Staged | 0 | Kosong |
| Deleted tracked | 0 | Kosong |
| Konflik | 0 | Kosong |
| HEAD | 0 | `c196a26d3c94a492785f4be7915d44d4422c87f4` (tidak berubah) |
| `origin/master` | 0 | `c196a26…` (tidak berubah; tanpa fetch) |
| Ahead / behind | 0 | `0 / 0` |

Catatan: tabel di atas diukur tepat setelah `.gitignore` diubah, **sebelum laporan ini ditulis**. Setelah laporan ini dibuat, `git status --short` menjadi **91 baris** dan `-uall` **96 baris**; tambahannya hanya laporan ini (`?? docs/AI_QA_Assistant_CHECKPOINT_P0_4_GITIGNORE_SECURITY_HARDENING_20261210.md`).

Penurunan status **139 → 90** dan **492 → 95** berasal dari **398 file untracked yang kini ignored** — bukan dihapus:

| Kelompok | File |
|---|---:|
| `browser_profile/` + `browser_profile_protected/` | 350 |
| `docs/*.zip` | 31 |
| `*.bak` / `*.backup` / `*.fixed` | 16 |
| `exports/*.zip` | 1 |
| **Total** | **398** |

File tetap ada di disk: 368 file fisik browser (186 + 182), 31 ZIP `docs/`, 1 ZIP `exports/`, 16 file backup berekstensi. `git status --short --ignored` menampilkan `!! browser_profile/`, `!! browser_profile_protected/`, `!! exports/`, `!! backups/`, dan 31 `!! docs/*.zip` — bukti ignore aktif tanpa penghapusan.

Catatan: `tests/test_logger_security.py` tetap ` M` dari task F1 sebelumnya (diff 4 insertions/1 deletion); bukan perubahan P0-4.

## 12. DataRoot (VERIFIED)

- `AI_QA_DATA_DIR=C:\tmp\test_ev`.
- `Test-Path` = **False** — tidak dibuat, tidak diubah, tidak dihapus.
- Tidak ada akses tulis ke DataRoot pada task ini.

## 13. Daftar file yang berubah dan tidak berubah

| Path | Perubahan | Ukuran | SHA256 |
|---|---|---:|---|
| `.gitignore` | **Diubah** (rules baru + tidy duplikat) | 1.380 B | `C11CA52C…B1ACFBE` |
| `backups/before_p0_4_gitignore_20261210_113030/.gitignore` | **Baru** (backup; ignored) | 1.038 B | `6A779D09…F979E25` |
| `docs/AI_QA_Assistant_CHECKPOINT_P0_4_GITIGNORE_SECURITY_HARDENING_20261210.md` | **Baru** (laporan ini, untracked) | diukur setelah final | dicatat pada ringkasan verifikasi sesi |
| `tests/test_logger_security.py` | **Tidak diubah** oleh P0-4 | — | — (pre-existing modified) |
| Seluruh file lain | **Tidak diubah** | — | — |

Tidak ada file/direktori yang dihapus, dipindahkan, atau diganti nama. Tidak ada perubahan source, test, konfigurasi OpenCode, branch, index, atau DataRoot.

## 14. Temuan dan risiko yang belum terselesaikan

| ID | Tingkat | Temuan / risiko | Bukti | Status |
|---|---|---|---|---|
| F-1 | RENDAH | `git check-ignore` Git 2.47.1 memberi exit 0 palsu untuk path direktori berakhiran `/` yang tidak ignored | Uji `nonexistent_dir/`, `.opencode/`; `git status` tetap `??` | Diketahui; verifikasi memakai file path/`git status` |
| F-2 | SEDANG | Pola `*.bak`/`*.backup`/`*.fixed` tidak mencakup `backup_test.py` dan empat `*_backup.py` | Tetap `??` di status | Perlu keputusan P0-3/P1 |
| F-3 | RENDAH | `/docs/*.zip` tidak mencakup ZIP bersarang (mis. `docs/sub/*.zip`) | Saat ini 0 ZIP bersarang | Tidak ada dampak saat ini |
| F-4 | RENDAH | `.opencode/` sengaja tidak di-ignore; file lokal lain di masa depan bisa ikut ter-stage | Isi saat ini hanya `opencode-fallback.jsonc` | Risiko operasional, bukan blocker |
| F-5 | RENDAH | Laporan P0.1 menyebut “32 zip” untuk `docs/*.zip`; aktual 31 ZIP (32 termasuk 1 ZIP `exports/`) | `docs/*.zip` = 31, inventory P0.1 = 31 | Koreksi dokumentasi, tidak diubah |
| F-6 | RENDAH | Isi file yang kini ignored (browser, ZIP, backup) tidak dipindai | Sesuai batas task | NOT VERIFIED |
| F-7 | RENDAH | Kesegaran remote dan kondisi laptop rumah tidak diperiksa | Tidak ada `fetch`/`pull` | NOT VERIFIED |

## 15. Status checkpoint (format PROJECT_WORKING_RULES)

- **Tujuan:** Hardening `.gitignore` untuk mencegah browser profile, exports, ZIP dokumentasi, backup sementara, pytest cache, dan runtime masuk Git.
- **Bukti diperiksa:** `.gitignore` (hash sebelum/sesudah), backup + hash, `git status`, `git diff`, `git check-ignore` (10 path wajib + path penting), `git ls-files -ci`, metadata filesystem 368 file browser, 31 ZIP `docs/`, 1 ZIP `exports/`, 16 backup ekstensi, DataRoot.
- **Hasil:** Semua 10 pola wajib ignored (exit 0); `.opencode/opencode-fallback.jsonc` dan seluruh source/test/dokumen penting tidak ignored (exit 1); 0 tracked file terkena ignore; `.gitignore` 43 → 57 baris, 1.038 → 1.380 B; status 139 → 90 dan 492 → 95 karena 398 file kini ignored (tetap ada di disk). Setelah laporan ini ditulis: 91 / 96 baris (hanya laporan ini yang bertambah).
- **Temuan:** Hardening berhasil sesuai G-1..G-8. Risiko sisa: file `*_backup.py`/`backup_test.py`, ZIP bersarang, isi ignored tidak dipindai.
- **Status:** **VERIFIED** untuk ruang lingkup P0-4. **NOT VERIFIED** untuk isi file ignored, secret scan, kesegaran remote, dan laptop rumah.
- **Dampak MVP:** Jalur kebocoran kritis via `git add .` (browser profile/cookie) **ditutup**. Git synchronization masih **BLOCKER** sampai dokumentasi/konfigurasi di-commit (P0-1) dan F1 di-commit (P0-2).
- **Keputusan:** P0-4 selesai dan terverifikasi; tidak ada stage/commit/push. Berhenti sebelum P0-1.
- **Langkah berikutnya:** P0-1 (review + commit dokumentasi & `.opencode/opencode-fallback.jsonc`), P0-2 (commit F1), P0-3 (keputusan source candidate), P0-5 (laptop rumah) — menunggu instruksi eksplisit.

## 16. Dampak terhadap kesiapan MVP

- **BLOCKER yang dimitigasi:** risiko kritis `git add .` memasukkan cookie/session/`Login Data` sudah dicegah oleh `.gitignore`.
- **Belum selesai:** dokumentasi proyek, backlog, checkpoint, dan konfigurasi fallback masih untracked; F1 masih uncommitted; dua source candidate belum diputuskan.
- **Tidak ada regresi kode:** tidak ada source/test yang diubah dan full suite tidak dijalankan karena tidak relevan untuk perubahan `.gitignore` murni.

## 17. Keputusan dan rekomendasi checkpoint berikutnya

1. **P0-4: SELESAI / VERIFIED.** Jangan lanjut ke staging pada task ini.
2. **P0-1:** tinjau dan commit dokumentasi proyek + `.opencode/opencode-fallback.jsonc` dengan path eksplisit (tanpa `git add .`).
3. **P0-2:** commit `tests/test_logger_security.py` (F1).
4. **P0-3:** putuskan `tests/test_manual_browser_session.py` dan `docs/capture_browser_evidence.py`; tinjau `*_backup.py`/`backup_test.py`.
5. **P1:** pertimbangkan aturan untuk ZIP bersarang dan lokasi browser profile di luar repository; lakukan secret scan terjadwal.

---

## Lampiran A — Perintah verifikasi dan exit code

| Perintah | Exit | Ringkasan |
|---|---:|---|
| `git status --short` (sebelum) | 0 | 139 baris |
| `git status --porcelain=v1 -uall` (sebelum) | 0 | 492 baris |
| `git diff --name-only -- .gitignore` (sebelum) | 0 | kosong |
| `Get-FileHash .gitignore` (sebelum) | 0 | `6A779D…F979E25` |
| Backup copy + hash | 0 | hash sumber = hash backup |
| `git check-ignore -v` (10 path wajib) | 0 | semua cocok dengan aturan baru |
| `git check-ignore -v` (path penting) | 1 | tidak ignored (sesuai harapan) |
| `git ls-files -ci --exclude-standard` | 0 | 0 tracked file ignored |
| `git status --short` (sesudah) | 0 | 90 baris |
| `git status --porcelain=v1 -uall` (sesudah) | 0 | 95 baris |
| `git rev-parse HEAD` | 0 | `c196a26…` tidak berubah |
| `git rev-list --left-right --count HEAD...origin/master` | 0 | `0 / 0` |
| `Test-Path $env:AI_QA_DATA_DIR` | 0 | `False` |
