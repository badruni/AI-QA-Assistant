# Checkpoint P0.1 — Git Hygiene & Dual-Laptop Readiness Audit

| Field | Value |
|---|---|
| Document | `docs/AI_QA_Assistant_CHECKPOINT_P0_1_GIT_DUAL_LAPTOP_AUDIT_20261210.md` |
| Date | 2026-12-10 (Asia/Jakarta) |
| Phase / active task | P0.1 — Git Hygiene & Dual-Laptop Readiness Audit (READ-ONLY) |
| Related checkpoints | `AI_QA_Assistant_CHECKPOINT_Diskusi_Prioritas_20261210.md`, `AI_QA_Assistant_CHECKPOINT_GIT_UNTRACKED_AUDIT_20261210.md`, `AI_QA_Assistant_CHECKPOINT_F1_Test_Logger_Security_DataRoot_Isolation_20261210.md`, `AI_QA_Assistant_CHECKPOINT_GIT_HANDOFF_20261209.md` — tidak ditimpa |
| Protocol version applied | OpenCode Working Protocol 1.1 + `docs/PROJECT_WORKING_RULES.md` v1.1 |
| Task status | **VERIFIED** (audit read-only selesai; rekomendasi belum dieksekusi) |
| Remote freshness | **NOT VERIFIED** — `fetch`/`pull` dilarang pada task ini; perbandingan hanya terhadap remote-tracking lokal `origin/master` |

> **Batas bukti:** laporan ini memeriksa metadata, struktur, dan klasifikasi file. Isi browser profile, cookies, session storage, password store, token, credential, arsip, evidence, log, dan konfigurasi user-level **tidak dibaca/ditampilkan**. Item semacam itu ditandai **SENSITIVE CONTENT — NOT INSPECTED** atau **NOT VERIFIED**. Tidak ada perubahan repository, index, branch, `.gitignore`, konfigurasi, atau DataRoot yang dilakukan.

---

## 1. Tujuan

Audit ini mempersiapkan workflow pengembangan dua laptop (kantor dan rumah) dengan menjawab tiga pertanyaan:

1. **Apa yang belum masuk Git** dan mana yang seharusnya dilacak?
2. **Apa yang harus tetap lokal** karena sensitif, besar, atau bersifat artefak runtime?
3. **Workflow sinkronisasi seperti apa** yang aman untuk mencegah kehilangan pekerjaan, konflik, atau kebocoran data?

Hasil yang diharapkan: laporan yang dapat ditinjau sebelum memutuskan file mana yang di-commit, aturan `.gitignore` apa yang perlu ditambahkan, dan bagaimana kedua laptop memverifikasi commit yang sama. Task ini **tidak** melakukan stage, commit, push, pull, fetch, edit source, edit `.gitignore`, atau perubahan konfigurasi.

## 2. Dokumen yang diperiksa

| No | Dokumen | Versi / tanggal | Status baca | Catatan |
|---:|---|---|---|---|
| 1 | `AGENTS.md` | — | Dibaca | Entry point; merujuk protokol wajib |
| 2 | `docs/PROJECT_WORKING_RULES.md` | v1.1 | Dibaca | Status, larangan commit/push, pemisahan data |
| 3 | `docs/OPENCODE_WORKING_PROTOCOL.md` | v1.1 ACTIVE | Dibaca | Protokol kerja permanen |
| 4 | `docs/AI_QA_Assistant_CHECKPOINT_Diskusi_Prioritas_20261210.md` | 2026-12-10 | Dibaca | Keputusan prioritas dua laptop, Cloudflare, V1/V2 |
| 5 | `docs/AI_QA_Assistant_CHECKPOINT_F1_Test_Logger_Security_DataRoot_Isolation_20261210.md` | 2026-12-10 | Dibaca | Baseline full suite F1 (693 test) |
| 6 | `docs/AI_QA_Assistant_CHECKPOINT_GIT_HANDOFF_20261209.md` | 2026-12-09 | Dibaca | Acuan handoff |
| 7 | `docs/AI_QA_Assistant_CHECKPOINT_GIT_UNTRACKED_AUDIT_20261210.md` | 2026-12-10 | Dibaca | Audit untracked sebelumnya (pembanding) |
| 8 | `docs/DEVELOPMENT_BACKLOG.md` | 2026-12-07 | Dibaca | Backlog aktif |
| 9 | `.gitignore` | 43 baris, 1.038 B | Dibaca | Diaudit, tidak diubah |
| 10 | `%USERPROFILE%\.config\opencode\opencode.json` | 138 B | Dibaca (disanitasi) | Hanya struktur/model; tidak ada secret |
| 11 | `%USERPROFILE%\.config\opencode\service.json` | 64 B | Metadata + field name saja | Berisi field `password`; nilai **tidak dibaca/ditampilkan** |
| 12 | `%USERPROFILE%\.config\opencode\plugins\opencode-runtime-fallback\` | v1.0.4 | Metadata + referensi path | Plugin auto-fallback user-level |
| 13 | `.opencode/opencode-fallback.jsonc` | 481 B | Dibaca (disanitasi) | Konfigurasi fallback; hanya model/retry, tanpa secret |

Dokumen dicari berdasarkan nama aktual di repository. Tidak ada isi dokumen yang dikarang. `README.md` di root **tidak ditemukan**.

## 3. Git baseline

| Pemeriksaan | Perintah | Exit | Hasil |
|---|---|---|---|
| Working directory | `Get-Location` | 0 | `C:\Users\rbz-01-pc\Projects\AI-QA-Assistant` |
| Branch | `git branch --show-current` | 0 | `master` |
| HEAD | `git rev-parse HEAD` | 0 | `c196a26d3c94a492785f4be7915d44d4422c87f4` |
| HEAD subject | `git log -1 --pretty=%s` | 0 | `chore: checkpoint P-2A and prepare laptop handoff` |
| Detached HEAD? | `git symbolic-ref -q HEAD` | 0 | Tidak; `refs/heads/master` |
| Upstream | `git rev-parse --abbrev-ref --symbolic-full-name @{u}` | 0 | `origin/master` |
| Ahead / behind | `git rev-list --left-right --count HEAD...@{u}` | 0 | `0	0` |
| Remote | `git remote -v` | 0 | `origin https://github.com/badruni/AI-QA-Assistant.git` (tanpa credential) |
| Merge conflicts | `git ls-files -u` | 0 | Kosong |
| Staged | `git diff --cached --name-status` | 0 | Kosong |
| Unstaged modified | `git diff --name-status` | 0 | 1: `M tests/test_logger_security.py` |
| Deleted tracked | `git ls-files --deleted` | 0 | Kosong |
| `git status --short` | — | 0 | **138 baris**: 137 entri untracked (132 file + 5 folder) + 1 modified |
| `-uall` | `git status --porcelain=v1 -uall` | 0 | **491 baris**: 490 file untracked + 1 modified |
| Submodule | `Test-Path .gitmodules` | 0 | `False` |
| DataRoot | `$env:AI_QA_DATA_DIR` | 0 | `C:\tmp\test_ev`, `Test-Path` = `False` (tidak berubah) |
| Remote freshness | — | — | **NOT VERIFIED** — tidak ada `fetch`/`pull` |

Catatan:
- Satu-satunya file tracked yang modified adalah `tests/test_logger_security.py` (hasil F1). Diff stat: **4 insertions, 1 deletion**; isi tidak ditampilkan dan **tidak diubah** oleh audit ini.
- Tidak ada staged change, tidak ada konflik, tidak ada branch terdetach, dan tidak ada submodule.
- Status bersih terhadap `origin/master` **hanya berdasarkan remote-tracking lokal**; kesegaran remote tidak diverifikasi karena `fetch` dilarang.

## 4. Perbandingan audit untracked sebelumnya dan kondisi terkini

| Metrik | Audit 2026-12-10 10:32 | Audit P0.1 (sebelum laporan ini) | Delta |
|---|---:|---:|---:|
| Item untracked | 493 | **495** | **+2** |
| File untracked | 488 | **490** | **+2** |
| Folder untracked | 5 | **5** | 0 |
| Ukuran file untracked | 28.310.079 B | **28.410.165 B** | **+100.086 B** |
| Baris `git status --short` | 136 | **138** | **+2** |
| Staged | 0 | 0 | 0 |
| Modified tracked | 1 | 1 | 0 |

Dua item baru (keduanya dokumentasi, bukan source):

| No | Path | Ukuran (B) | Kategori P0.1 |
|---:|---|---:|---|
| 1 | `docs/AI_QA_Assistant_CHECKPOINT_Diskusi_Prioritas_20261210.md` | 16.386 | KEEP_TRACKED |
| 2 | `docs/AI_QA_Assistant_CHECKPOINT_GIT_UNTRACKED_AUDIT_20261210.md` | 83.700 | KEEP_TRACKED |

Tidak ada item yang hilang. Untuk item lama:
- **0** file non-browser berubah isi (perbandingan SHA256 terhadap audit sebelumnya).
- Ukuran 350 file browser profile **identik** dengan audit sebelumnya; hash browser tidak dihitung ulang (isi tidak diperiksa).
- Ukuran total bertambah tepat sebesar dua dokumen baru.

Perubahan klasifikasi yang disengaja (dengan alasan):

| Item | Klasifikasi lama | Klasifikasi P0.1 | Alasan |
|---|---|---|---|
| `.opencode/` + `opencode-fallback.jsonc` | UNKNOWN_REQUIRES_REVIEW | **KEEP_TRACKED** | Diperiksa aman: hanya konfigurasi fallback model, tanpa key/token; dibutuhkan laptop kedua |
| `docs/demo_samples/*.json` (4 file) + folder | EVIDENCE_AND_TEST_ARTIFACT | **KEEP_TRACKED** | Fixture input demo 14C, bukan evidence runtime; commit opsional |

## 5. Inventarisasi dan klasifikasi untracked

### 5.1 Metode dan taksonomi

- Sumber daftar: `git status --porcelain=v1 -uall -z` (490 file) + 5 folder dari status collapsed.
- Ukuran: metadata filesystem (`Length`), bukan estimasi.
- SHA256 dihitung untuk item non-browser saja. Browser profile, konfigurasi user-level, dan file sensitif tidak di-hash/dibaca isinya.
- Folder dihitung sebagai satu item; ukuran folder = jumlah ukuran file untracked di dalamnya; byte total hanya menjumlahkan file (folder tidak dihitung dua kali).

| Kategori | Definisi operasional | Aturan utama |
|---|---|---|
| **KEEP_TRACKED** | Source, test, dokumentasi, konfigurasi template/resource yang merupakan bagian aplikasi | Review lalu commit dengan path eksplisit |
| **KEEP_LOCAL** | Browser profile, data lokal, evidence privat, log lokal, arsip besar, data pengguna | Jangan commit; lindungi dengan `.gitignore`/DataRoot |
| **IGNORE** | Cache, virtual environment, temporary, installer, runtime artifact, ringkasan duplikat | Abaikan/bersihkan terpisah (bukan task ini) |
| **BACKUP_REVIEW** | Backup source/dokumen untuk recovery atau investigasi | Simpan sementara; putuskan arsip/hapus setelah verifikasi |
| **REVIEW** | Bukti belum cukup | Tidak ada item tersisa setelah pemeriksaan |

### 5.2 Ringkasan kategori

| Kategori | Item | File | Folder | Ukuran file (B) | % ukuran |
|---|---:|---:|---:|---:|---:|
| `KEEP_LOCAL` | 395 | 392 | 3 | 27,277,417 | 96% |
| `KEEP_TRACKED` | 54 | 52 | 2 | 691,983 | 2.4% |
| `IGNORE` | 25 | 25 | 0 | 234,743 | 0.8% |
| `BACKUP_REVIEW` | 21 | 21 | 0 | 206,022 | 0.7% |
| **TOTAL** | **495** | **490** | **5** | **28,410,165** | **100%** |

### 5.3 Rincian subtipe

| Subtipe | Item | File | Ukuran file (B) |
|---|---:|---:|---:|
| KEEP_TRACKED — dokumentasi proyek (non-demo, .md) | 43 | 43 | 661,569 |
| KEEP_TRACKED — dokumentasi demo (.md) | 2 | 2 | 5,841 |
| KEEP_TRACKED — fixture demo (.json) | 4 | 4 | 9,977 |
| KEEP_TRACKED — folder docs/demo_samples/ | 1 | 0 | 0 |
| KEEP_TRACKED — source/test candidate | 2 | 2 | 14,115 |
| KEEP_TRACKED — konfigurasi .opencode (folder + file) | 2 | 1 | 481 |
| KEEP_LOCAL — browser profile | 352 | 350 | 20,206,343 |
| KEEP_LOCAL — arsip/ekspor | 33 | 32 | 6,183,797 |
| KEEP_LOCAL — evidence/hasil uji | 7 | 7 | 818,664 |
| KEEP_LOCAL — log/diagnostik | 3 | 3 | 68,613 |
| IGNORE — temporary/installer/duplikat | 25 | 25 | 234,743 |
| BACKUP_REVIEW — backup source/dokumen | 21 | 21 | 206,022 |

### 5.4 Inventaris per item — non-browser (143 item)

Kolom **Alasan**, **Risiko**, dan **Rekomendasi** menjelaskan keputusan per item. Untuk item sejenis, teksnya identik; tidak ada item yang diubah.

| No | Path | Tipe | Ukuran (B) | Kategori | Alasan | Risiko | Rekomendasi |
|---:|---|---|---:|---|---|---|---|
| 1 | `.opencode/` | DIR | 481 | `KEEP_TRACKED` | Folder konfigurasi OpenCode | Rendah | Commit file konfigurasi |
| 2 | `.opencode/opencode-fallback.jsonc` | FILE | 481 | `KEEP_TRACKED` | Konfigurasi fallback model (tanpa secret) | Rendah | Commit agar laptop 2 sinkron |
| 3 | `0` | FILE | 8 | `IGNORE` | Temporary/installer/duplikat | Rendah (sampah) | Abaikan; bersihkan terpisah |
| 4 | `Apply_AI_QA_U5_PS7_Fix_v2.bat` | FILE | 2,970 | `IGNORE` | Temporary/installer/duplikat | Rendah (sampah) | Abaikan; bersihkan terpisah |
| 5 | `Apply_AI_QA_U5_PS7_Fix.bat` | FILE | 2,871 | `IGNORE` | Temporary/installer/duplikat | Rendah (sampah) | Abaikan; bersihkan terpisah |
| 6 | `Apply_AI_QA_U5.bat` | FILE | 2,752 | `IGNORE` | Temporary/installer/duplikat | Rendah (sampah) | Abaikan; bersihkan terpisah |
| 7 | `backup_test.py` | FILE | 673 | `BACKUP_REVIEW` | Backup source/dokumen | Sedang (versi usang) | Simpan sementara; arsipkan |
| 8 | `Collect_AI_QA_U5_Source.bat` | FILE | 2,754 | `IGNORE` | Temporary/installer/duplikat | Rendah (sampah) | Abaikan; bersihkan terpisah |
| 9 | `core/ai_provider_backup.py` | FILE | 8,920 | `BACKUP_REVIEW` | Backup source/dokumen | Sedang (versi usang) | Simpan sementara; arsipkan |
| 10 | `core/ai_provider.py.bak` | FILE | 8,920 | `BACKUP_REVIEW` | Backup source/dokumen | Sedang (versi usang) | Simpan sementara; arsipkan |
| 11 | `core/ai_scenario_generator_backup.py` | FILE | 18,493 | `BACKUP_REVIEW` | Backup source/dokumen | Sedang (versi usang) | Simpan sementara; arsipkan |
| 12 | `core/data_paths.py.bak` | FILE | 1,135 | `BACKUP_REVIEW` | Backup source/dokumen | Sedang (versi usang) | Simpan sementara; arsipkan |
| 13 | `core/evidence_manager.py.bak` | FILE | 10,425 | `BACKUP_REVIEW` | Backup source/dokumen | Sedang (versi usang) | Simpan sementara; arsipkan |
| 14 | `core/evidence_manager.py.pre_20g_r2_20261209_154258.bak` | FILE | 12,266 | `BACKUP_REVIEW` | Backup source/dokumen | Sedang (versi usang) | Simpan sementara; arsipkan |
| 15 | `core/evidence_viewer.py.bak` | FILE | 1,486 | `BACKUP_REVIEW` | Backup source/dokumen | Sedang (versi usang) | Simpan sementara; arsipkan |
| 16 | `core/findings_backup.py` | FILE | 21,023 | `BACKUP_REVIEW` | Backup source/dokumen | Sedang (versi usang) | Simpan sementara; arsipkan |
| 17 | `core/logger.py.bak` | FILE | 9,561 | `BACKUP_REVIEW` | Backup source/dokumen | Sedang (versi usang) | Simpan sementara; arsipkan |
| 18 | `core/project_manager.py.bak` | FILE | 6,580 | `BACKUP_REVIEW` | Backup source/dokumen | Sedang (versi usang) | Simpan sementara; arsipkan |
| 19 | `core/project_manager.py.pre_20e_r2_20261209_155416.bak` | FILE | 7,922 | `BACKUP_REVIEW` | Backup source/dokumen | Sedang (versi usang) | Simpan sementara; arsipkan |
| 20 | `core/test_run_manager_backup.py` | FILE | 16,390 | `BACKUP_REVIEW` | Backup source/dokumen | Sedang (versi usang) | Simpan sementara; arsipkan |
| 21 | `docs/AI_QA_Assistant_CHECKPOINT_19C_BL02_EXECUTION_REPORT_20261209.md` | FILE | 4,733 | `KEEP_TRACKED` | Dokumentasi proyek/checkpoint | Rendah | Review lalu commit |
| 22 | `docs/AI_QA_Assistant_CHECKPOINT_19C_BL02_FINAL_VERIFICATION_20261209.md` | FILE | 5,908 | `KEEP_TRACKED` | Dokumentasi proyek/checkpoint | Rendah | Review lalu commit |
| 23 | `docs/AI_QA_Assistant_CHECKPOINT_19C_BL02_REMEDIATION_20261209.md` | FILE | 8,506 | `KEEP_TRACKED` | Dokumentasi proyek/checkpoint | Rendah | Review lalu commit |
| 24 | `docs/AI_QA_Assistant_CHECKPOINT_19C_BL02_VERIFICATION_20261209.md` | FILE | 5,144 | `KEEP_TRACKED` | Dokumentasi proyek/checkpoint | Rendah | Review lalu commit |
| 25 | `docs/AI_QA_Assistant_CHECKPOINT_20A_BL03_INSPECTION_20261209.md` | FILE | 10,826 | `KEEP_TRACKED` | Dokumentasi proyek/checkpoint | Rendah | Review lalu commit |
| 26 | `docs/AI_QA_Assistant_CHECKPOINT_20B_BL03_DESIGN_20261209.md` | FILE | 21,527 | `KEEP_TRACKED` | Dokumentasi proyek/checkpoint | Rendah | Review lalu commit |
| 27 | `docs/AI_QA_Assistant_CHECKPOINT_20C_BL03_FOUNDATION_20261209.md` | FILE | 9,158 | `KEEP_TRACKED` | Dokumentasi proyek/checkpoint | Rendah | Review lalu commit |
| 28 | `docs/AI_QA_Assistant_CHECKPOINT_20D_BL03_DOWNSTREAM_INTEGRATION_20261209.md` | FILE | 17,379 | `KEEP_TRACKED` | Dokumentasi proyek/checkpoint | Rendah | Review lalu commit |
| 29 | `docs/AI_QA_Assistant_CHECKPOINT_20E_BL03_PROJECT_MANAGER_ISOLATION_20261209.md` | FILE | 12,905 | `KEEP_TRACKED` | Dokumentasi proyek/checkpoint | Rendah | Review lalu commit |
| 30 | `docs/AI_QA_Assistant_CHECKPOINT_20F_BL03_LOGGER_ISOLATION_20261209.md` | FILE | 7,087 | `KEEP_TRACKED` | Dokumentasi proyek/checkpoint | Rendah | Review lalu commit |
| 31 | `docs/AI_QA_Assistant_CHECKPOINT_20G_BL03_EVIDENCE_ISOLATION_20261209.md` | FILE | 12,001 | `KEEP_TRACKED` | Dokumentasi proyek/checkpoint | Rendah | Review lalu commit |
| 32 | `docs/AI_QA_Assistant_CHECKPOINT_20G_RECOVERY_INSPECTION_20261209.md` | FILE | 25,076 | `KEEP_TRACKED` | Dokumentasi proyek/checkpoint | Rendah | Review lalu commit |
| 33 | `docs/AI_QA_Assistant_CHECKPOINT_Diskusi_Prioritas_20261210.md` | FILE | 16,386 | `KEEP_TRACKED` | Dokumentasi proyek/checkpoint | Rendah | Review lalu commit |
| 34 | `docs/AI_QA_Assistant_CHECKPOINT_F1_Test_Logger_Security_DataRoot_Isolation_20261210.md` | FILE | 8,299 | `KEEP_TRACKED` | Dokumentasi proyek/checkpoint | Rendah | Review lalu commit |
| 35 | `docs/AI_QA_Assistant_CHECKPOINT_F1_Test_Logger_Security_DataRoot_Isolation_20261210.md.pre_backup_20261210_095310.bak` | FILE | 6,848 | `BACKUP_REVIEW` | Backup source/dokumen | Sedang (versi usang) | Simpan sementara; arsipkan |
| 36 | `docs/AI_QA_Assistant_CHECKPOINT_GIT_HANDOFF_20261209.md` | FILE | 8,562 | `KEEP_TRACKED` | Dokumentasi proyek/checkpoint | Rendah | Review lalu commit |
| 37 | `docs/AI_QA_Assistant_CHECKPOINT_GIT_UNTRACKED_AUDIT_20261210.md` | FILE | 83,700 | `KEEP_TRACKED` | Dokumentasi proyek/checkpoint | Rendah | Review lalu commit |
| 38 | `docs/AI_QA_Assistant_CHECKPOINT_K_Analysis_2026-11-29.zip` | FILE | 10,005 | `KEEP_LOCAL` | Arsip/bundle besar | Sedang (besar/duplikasi) | Tetap lokal / arsip eksternal |
| 39 | `docs/AI_QA_Assistant_FULL_SOURCE_AUDIT_20261204.zip` | FILE | 302,047 | `KEEP_LOCAL` | Arsip/bundle besar | Sedang (besar/duplikasi) | Tetap lokal / arsip eksternal |
| 40 | `docs/AI_QA_Assistant_GIT_SYNC_2026-12-08_INVENTORY.md` | FILE | 14,305 | `KEEP_TRACKED` | Dokumentasi proyek/checkpoint | Rendah | Review lalu commit |
| 41 | `docs/AI_QA_Assistant_GIT_SYNC_2026-12-08_OFFICE_TO_HOME.md` | FILE | 5,861 | `KEEP_TRACKED` | Dokumentasi proyek/checkpoint | Rendah | Review lalu commit |
| 42 | `docs/AI_QA_Assistant_P9_3_COMPLETE_EXECUTION_TRACE.txt` | FILE | 40,012 | `KEEP_LOCAL` | Log/diagnostik | Sedang (path/runtime) | Tetap lokal |
| 43 | `docs/APPLICATION_READINESS_PREFLIGHT_20261204.md` | FILE | 6,694 | `KEEP_TRACKED` | Dokumentasi proyek/checkpoint | Rendah | Review lalu commit |
| 44 | `docs/capture_browser_evidence.py` | FILE | 3,595 | `KEEP_TRACKED` | Source/test belum tracked | Sedang (butuh keputusan) | Verifikasi lalu putuskan |
| 45 | `docs/CHECKPOINT_12A_ACTUAL_OFFICE_VERIFICATION_20261207.md` | FILE | 17,300 | `KEEP_TRACKED` | Dokumentasi proyek/checkpoint | Rendah | Review lalu commit |
| 46 | `docs/CHECKPOINT_13_DEVELOPMENT_READINESS_20261207.md` | FILE | 34,138 | `KEEP_TRACKED` | Dokumentasi proyek/checkpoint | Rendah | Review lalu commit |
| 47 | `docs/CHECKPOINT_14A_RESPONSE_AWARE_IMAGE_CLASSIFICATION_20261207.md` | FILE | 17,769 | `KEEP_TRACKED` | Dokumentasi proyek/checkpoint | Rendah | Review lalu commit |
| 48 | `docs/CHECKPOINT_14B_PLAYGROUND_BACKLOG_HARDENING_20261207.md` | FILE | 15,387 | `KEEP_TRACKED` | Dokumentasi proyek/checkpoint | Rendah | Review lalu commit |
| 49 | `docs/CHECKPOINT_14C_LOCAL_END_TO_END_DEMO_20261207.md` | FILE | 20,555 | `KEEP_TRACKED` | Dokumentasi proyek/checkpoint | Rendah | Review lalu commit |
| 50 | `docs/DEMO_GUIDE.md` | FILE | 14,028 | `KEEP_TRACKED` | Dokumentasi proyek/checkpoint | Rendah | Review lalu commit |
| 51 | `docs/DEMO_READINESS_CHECKLIST.md` | FILE | 13,280 | `KEEP_TRACKED` | Dokumentasi proyek/checkpoint | Rendah | Review lalu commit |
| 52 | `docs/demo_samples/` | DIR | 15,818 | `KEEP_TRACKED` | Fixture demo 14C | Rendah | Opsional commit |
| 53 | `docs/demo_samples/authorization.14c.json` | FILE | 845 | `KEEP_TRACKED` | Fixture demo 14C | Rendah | Opsional commit |
| 54 | `docs/demo_samples/evidence_index.14c.json` | FILE | 3,367 | `KEEP_TRACKED` | Fixture demo 14C | Rendah | Opsional commit |
| 55 | `docs/demo_samples/project_config.14c.json` | FILE | 427 | `KEEP_TRACKED` | Fixture demo 14C | Rendah | Opsional commit |
| 56 | `docs/demo_samples/qa_report_14c_excerpt.md` | FILE | 3,362 | `KEEP_TRACKED` | Fixture demo 14C | Rendah | Opsional commit |
| 57 | `docs/demo_samples/README.md` | FILE | 2,479 | `KEEP_TRACKED` | Fixture demo 14C | Rendah | Opsional commit |
| 58 | `docs/demo_samples/test_cases.14c.json` | FILE | 5,338 | `KEEP_TRACKED` | Fixture demo 14C | Rendah | Opsional commit |
| 59 | `docs/DEMO_TROUBLESHOOTING.md` | FILE | 10,390 | `KEEP_TRACKED` | Dokumentasi proyek/checkpoint | Rendah | Review lalu commit |
| 60 | `docs/DEVELOPMENT_BACKLOG.md` | FILE | 14,695 | `KEEP_TRACKED` | Dokumentasi proyek/checkpoint | Rendah | Review lalu commit |
| 61 | `docs/ENVIRONMENT_OFFICE_LAPTOP.md` | FILE | 5,284 | `KEEP_TRACKED` | Dokumentasi proyek/checkpoint | Rendah | Review lalu commit |
| 62 | `docs/extra_m4_modules.zip` | FILE | 5,040 | `KEEP_LOCAL` | Arsip/bundle besar | Sedang (besar/duplikasi) | Tetap lokal / arsip eksternal |
| 63 | `docs/GITHUB_BACKUP_20261204.md` | FILE | 10,779 | `KEEP_TRACKED` | Dokumentasi proyek/checkpoint | Rendah | Review lalu commit |
| 64 | `docs/ISOLATED_RUNTIME_VALIDATION_20261204.md` | FILE | 15,629 | `KEEP_TRACKED` | Dokumentasi proyek/checkpoint | Rendah | Review lalu commit |
| 65 | `docs/LOCAL_CHANGE_AUDIT_20261204.md` | FILE | 5,650 | `KEEP_TRACKED` | Dokumentasi proyek/checkpoint | Rendah | Review lalu commit |
| 66 | `docs/M3_2_S1_E2E_results.json` | FILE | 2,307 | `KEEP_LOCAL` | Evidence/hasil uji | Sedang (data uji/path) | Tetap lokal |
| 67 | `docs/M3_2_S1_LOCAL_E2E.zip` | FILE | 6,344 | `KEEP_LOCAL` | Arsip/bundle besar | Sedang (besar/duplikasi) | Tetap lokal / arsip eksternal |
| 68 | `docs/M3_2_S1_R1_ENVIRONMENT_PREFLIGHT.zip` | FILE | 7,316 | `KEEP_LOCAL` | Arsip/bundle besar | Sedang (besar/duplikasi) | Tetap lokal / arsip eksternal |
| 69 | `docs/M3_2_S1_R10_APPROVAL_PERSISTENCE_VERIFICATION.zip` | FILE | 3,623 | `KEEP_LOCAL` | Arsip/bundle besar | Sedang (besar/duplikasi) | Tetap lokal / arsip eksternal |
| 70 | `docs/M3_2_S1_R11_EXECUTION_CONSTRAINT_AUDIT.zip` | FILE | 5,268 | `KEEP_LOCAL` | Arsip/bundle besar | Sedang (besar/duplikasi) | Tetap lokal / arsip eksternal |
| 71 | `docs/M3_2_S1_R12_TEST_RUNNER_SAFETY_REVIEW.zip` | FILE | 5,245 | `KEEP_LOCAL` | Arsip/bundle besar | Sedang (besar/duplikasi) | Tetap lokal / arsip eksternal |
| 72 | `docs/M3_2_S1_R13_1_EXPLICIT_AUTHORIZATION.zip` | FILE | 3,032 | `KEEP_LOCAL` | Arsip/bundle besar | Sedang (besar/duplikasi) | Tetap lokal / arsip eksternal |
| 73 | `docs/M3_2_S1_R13_2_DOC_GENERATOR_TEST.zip` | FILE | 3,570 | `KEEP_LOCAL` | Arsip/bundle besar | Sedang (besar/duplikasi) | Tetap lokal / arsip eksternal |
| 74 | `docs/M3_2_S1_R13_3_EXECUTION_EVIDENCE_VERIFICATION.zip` | FILE | 3,497 | `KEEP_LOCAL` | Arsip/bundle besar | Sedang (besar/duplikasi) | Tetap lokal / arsip eksternal |
| 75 | `docs/M3_2_S1_R13_ISOLATED_TEST_VERIFICATION.zip` | FILE | 5,310 | `KEEP_LOCAL` | Arsip/bundle besar | Sedang (besar/duplikasi) | Tetap lokal / arsip eksternal |
| 76 | `docs/M3_2_S1_R14_INTEGRATED_WORKFLOW_AUDIT.zip` | FILE | 5,966 | `KEEP_LOCAL` | Arsip/bundle besar | Sedang (besar/duplikasi) | Tetap lokal / arsip eksternal |
| 77 | `docs/M3_2_S1_R15_M4_IMPLEMENTATION.zip` | FILE | 1,343 | `KEEP_LOCAL` | Arsip/bundle besar | Sedang (besar/duplikasi) | Tetap lokal / arsip eksternal |
| 78 | `docs/M3_2_S1_R15_M4_REVISION_FINAL.zip` | FILE | 30,250 | `KEEP_LOCAL` | Arsip/bundle besar | Sedang (besar/duplikasi) | Tetap lokal / arsip eksternal |
| 79 | `docs/M3_2_S1_R15_M4_REVISION.zip` | FILE | 21,322 | `KEEP_LOCAL` | Arsip/bundle besar | Sedang (besar/duplikasi) | Tetap lokal / arsip eksternal |
| 80 | `docs/M3_2_S1_R2_RECOVERY.zip` | FILE | 6,695 | `KEEP_LOCAL` | Arsip/bundle besar | Sedang (besar/duplikasi) | Tetap lokal / arsip eksternal |
| 81 | `docs/M3_2_S1_R3_PLAYGROUND_BROWSER.zip` | FILE | 4,347 | `KEEP_LOCAL` | Arsip/bundle besar | Sedang (besar/duplikasi) | Tetap lokal / arsip eksternal |
| 82 | `docs/M3_2_S1_R4_1_BROWSER_EVIDENCE.json` | FILE | 1,233 | `KEEP_LOCAL` | Evidence/hasil uji | Sedang (data uji/path) | Tetap lokal |
| 83 | `docs/M3_2_S1_R4_1_BROWSER_EVIDENCE.zip` | FILE | 10,827 | `KEEP_LOCAL` | Arsip/bundle besar | Sedang (besar/duplikasi) | Tetap lokal / arsip eksternal |
| 84 | `docs/M3_2_S1_R4_2_GREENLET_DIAGNOSIS.zip` | FILE | 7,250 | `KEEP_LOCAL` | Arsip/bundle besar | Sedang (besar/duplikasi) | Tetap lokal / arsip eksternal |
| 85 | `docs/M3_2_S1_R4_3_VENV_GREENLET_DIAGNOSIS.zip` | FILE | 9,235 | `KEEP_LOCAL` | Arsip/bundle besar | Sedang (besar/duplikasi) | Tetap lokal / arsip eksternal |
| 86 | `docs/M3_2_S1_R4_4_1_PACKAGE_CORRECTION.zip` | FILE | 775,373 | `KEEP_LOCAL` | Arsip/bundle besar | Sedang (besar/duplikasi) | Tetap lokal / arsip eksternal |
| 87 | `docs/M3_2_S1_R4_4_LOCAL_BROWSER_SMOKE_TEST.zip` | FILE | 772,438 | `KEEP_LOCAL` | Arsip/bundle besar | Sedang (besar/duplikasi) | Tetap lokal / arsip eksternal |
| 88 | `docs/M3_2_S1_R4_BROWSER_EVIDENCE.zip` | FILE | 5,854 | `KEEP_LOCAL` | Arsip/bundle besar | Sedang (besar/duplikasi) | Tetap lokal / arsip eksternal |
| 89 | `docs/M3_2_S1_R5_API_AVAILABILITY_AUDIT.zip` | FILE | 10,869 | `KEEP_LOCAL` | Arsip/bundle besar | Sedang (besar/duplikasi) | Tetap lokal / arsip eksternal |
| 90 | `docs/M3_2_S1_R6_API_CONTRACT_AUDIT.zip` | FILE | 30,936 | `KEEP_LOCAL` | Arsip/bundle besar | Sedang (besar/duplikasi) | Tetap lokal / arsip eksternal |
| 91 | `docs/M3_2_S1_R7_APPROVAL_VERIFICATION.zip` | FILE | 14,874 | `KEEP_LOCAL` | Arsip/bundle besar | Sedang (besar/duplikasi) | Tetap lokal / arsip eksternal |
| 92 | `docs/M3_2_S1_R8_APPROVAL_WORKFLOW_DESIGN.zip` | FILE | 5,913 | `KEEP_LOCAL` | Arsip/bundle besar | Sedang (besar/duplikasi) | Tetap lokal / arsip eksternal |
| 93 | `docs/M3_2_S1_R9_APPROVAL_API_VERIFICATION.zip` | FILE | 5,011 | `KEEP_LOCAL` | Arsip/bundle besar | Sedang (besar/duplikasi) | Tetap lokal / arsip eksternal |
| 94 | `docs/M3_2_S1_UAT_WEB_E2E.zip` | FILE | 9,677 | `KEEP_LOCAL` | Arsip/bundle besar | Sedang (besar/duplikasi) | Tetap lokal / arsip eksternal |
| 95 | `docs/M4_Implementation_Audit_20261204.zip` | FILE | 967,343 | `KEEP_LOCAL` | Arsip/bundle besar | Sedang (besar/duplikasi) | Tetap lokal / arsip eksternal |
| 96 | `docs/M4_Independent_Runtime_Verification_20261204_SHA256.txt` | FILE | 27,420 | `KEEP_LOCAL` | Log/diagnostik | Sedang (path/runtime) | Tetap lokal |
| 97 | `docs/M4_Independent_Runtime_Verification_20261204.json` | FILE | 2,291 | `KEEP_LOCAL` | Evidence/hasil uji | Sedang (data uji/path) | Tetap lokal |
| 98 | `docs/opencode/CHECKPOINT_15_DEMO_READINESS_20261207.md` | FILE | 17,059 | `KEEP_TRACKED` | Dokumentasi proyek/checkpoint | Rendah | Review lalu commit |
| 99 | `docs/opencode/CHECKPOINT_15A_FINAL_DEMO_REHEARSAL_20261207.md` | FILE | 18,545 | `KEEP_TRACKED` | Dokumentasi proyek/checkpoint | Rendah | Review lalu commit |
| 100 | `docs/opencode/CHECKPOINT_15B_INTERACTIVE_MENU_DEMO_20261207.md` | FILE | 17,859 | `KEEP_TRACKED` | Dokumentasi proyek/checkpoint | Rendah | Review lalu commit |
| 101 | `docs/opencode/CHECKPOINT_15C_MENU13_AUDIT_FIX_20261207.md` | FILE | 19,593 | `KEEP_TRACKED` | Dokumentasi proyek/checkpoint | Rendah | Review lalu commit |
| 102 | `docs/opencode/CHECKPOINT_15D_MENU13_REGRESSION_TESTS_20261207.md` | FILE | 13,917 | `KEEP_TRACKED` | Dokumentasi proyek/checkpoint | Rendah | Review lalu commit |
| 103 | `docs/opencode/CHECKPOINT_15E_SCENARIO_ENHANCEMENT_TRUNCATION_FIX_20261207.md` | FILE | 16,894 | `KEEP_TRACKED` | Dokumentasi proyek/checkpoint | Rendah | Review lalu commit |
| 104 | `docs/opencode/CHECKPOINT_15F_DEMO_READINESS_AUDIT_20261207.md` | FILE | 25,857 | `KEEP_TRACKED` | Dokumentasi proyek/checkpoint | Rendah | Review lalu commit |
| 105 | `docs/opencode/CHECKPOINT_15G_FINAL_DEMO_DRY_RUN_20261207.md` | FILE | 16,217 | `KEEP_TRACKED` | Dokumentasi proyek/checkpoint | Rendah | Review lalu commit |
| 106 | `docs/opencode/CHECKPOINT_GIT_FINAL_AUDIT_COMMIT_PUSH_20261207.md` | FILE | 7,307 | `KEEP_TRACKED` | Dokumentasi proyek/checkpoint | Rendah | Review lalu commit |
| 107 | `docs/opencode/OFFICE_SYNC_01_REPOSITORY_AUDIT_20261208.md` | FILE | 13,916 | `KEEP_TRACKED` | Dokumentasi proyek/checkpoint | Rendah | Review lalu commit |
| 108 | `docs/POST_MIGRATION_SAFETY_AUDIT_20261204.md` | FILE | 15,464 | `KEEP_TRACKED` | Dokumentasi proyek/checkpoint | Rendah | Review lalu commit |
| 109 | `docs/smoke_test_diagnostics.txt` | FILE | 1,181 | `KEEP_LOCAL` | Log/diagnostik | Sedang (path/runtime) | Tetap lokal |
| 110 | `docs/smoke_test_results.json` | FILE | 469 | `KEEP_LOCAL` | Evidence/hasil uji | Sedang (data uji/path) | Tetap lokal |
| 111 | `docs/smoke_test.png` | FILE | 767,899 | `KEEP_LOCAL` | Evidence/hasil uji | Sedang (data uji/path) | Tetap lokal |
| 112 | `docs/test_summary_20261204_final.json` | FILE | 2,335 | `KEEP_LOCAL` | Evidence/hasil uji | Sedang (data uji/path) | Tetap lokal |
| 113 | `docs/test_summary_20261204.json` | FILE | 42,130 | `KEEP_LOCAL` | Evidence/hasil uji | Sedang (data uji/path) | Tetap lokal |
| 114 | `exports/` | DIR | 3,127,977 | `KEEP_LOCAL` | Arsip/bundle besar | Sedang (besar/duplikasi) | Tetap lokal / arsip eksternal |
| 115 | `exports/AI_QA_Assistant_ANALYSIS_BUNDLE_2026-12-01.zip` | FILE | 3,127,977 | `KEEP_LOCAL` | Arsip/bundle besar | Sedang (besar/duplikasi) | Tetap lokal / arsip eksternal |
| 116 | `FINAL_M3_SUMMARY.md` | FILE | 2,351 | `IGNORE` | Temporary/installer/duplikat | Rendah (sampah) | Abaikan; bersihkan terpisah |
| 117 | `FINAL_SUMMARY_ALL_PHASES.md` | FILE | 4,816 | `IGNORE` | Temporary/installer/duplikat | Rendah (sampah) | Abaikan; bersihkan terpisah |
| 118 | `FINAL_SUMMARY_ALL.md` | FILE | 4,167 | `IGNORE` | Temporary/installer/duplikat | Rendah (sampah) | Abaikan; bersihkan terpisah |
| 119 | `FINAL_SUMMARY_P9_3_TO_M3_2_S1_R5.md` | FILE | 27,348 | `IGNORE` | Temporary/installer/duplikat | Rendah (sampah) | Abaikan; bersihkan terpisah |
| 120 | `FINAL_SUMMARY_P9_3_TO_M3_2_S1_R6.md` | FILE | 31,526 | `IGNORE` | Temporary/installer/duplikat | Rendah (sampah) | Abaikan; bersihkan terpisah |
| 121 | `FINAL_SUMMARY_P9_3_TO_M3_2_S1_R7.md` | FILE | 26,979 | `IGNORE` | Temporary/installer/duplikat | Rendah (sampah) | Abaikan; bersihkan terpisah |
| 122 | `FINAL_SUMMARY_P9_3_TO_M3_2_S1.md` | FILE | 25,008 | `IGNORE` | Temporary/installer/duplikat | Rendah (sampah) | Abaikan; bersihkan terpisah |
| 123 | `FINAL_SUMMARY_P9_3_TO_R3.md` | FILE | 12,709 | `IGNORE` | Temporary/installer/duplikat | Rendah (sampah) | Abaikan; bersihkan terpisah |
| 124 | `FINAL_SUMMARY_P9_3_TO_R4_1.md` | FILE | 14,836 | `IGNORE` | Temporary/installer/duplikat | Rendah (sampah) | Abaikan; bersihkan terpisah |
| 125 | `FINAL_SUMMARY_P9_3_TO_R4_2.md` | FILE | 17,585 | `IGNORE` | Temporary/installer/duplikat | Rendah (sampah) | Abaikan; bersihkan terpisah |
| 126 | `FINAL_SUMMARY_P9_3_TO_R4_3.md` | FILE | 19,520 | `IGNORE` | Temporary/installer/duplikat | Rendah (sampah) | Abaikan; bersihkan terpisah |
| 127 | `FINAL_SUMMARY_P9_3_TO_R4_4.md` | FILE | 20,749 | `IGNORE` | Temporary/installer/duplikat | Rendah (sampah) | Abaikan; bersihkan terpisah |
| 128 | `FINAL_SUMMARY.txt` | FILE | 2,692 | `IGNORE` | Temporary/installer/duplikat | Rendah (sampah) | Abaikan; bersihkan terpisah |
| 129 | `git_untracked.txt` | FILE | 3,853 | `IGNORE` | Temporary/installer/duplikat | Rendah (sampah) | Abaikan; bersihkan terpisah |
| 130 | `M3_2_S1_R4_3_VENV_GREENLET_DIAGNOSTICS.txt` | FILE | 2,132 | `IGNORE` | Temporary/installer/duplikat | Rendah (sampah) | Abaikan; bersihkan terpisah |
| 131 | `M3_2_S1_SUMMARY.md` | FILE | 1,658 | `IGNORE` | Temporary/installer/duplikat | Rendah (sampah) | Abaikan; bersihkan terpisah |
| 132 | `orientation_report.md` | FILE | 4,249 | `IGNORE` | Temporary/installer/duplikat | Rendah (sampah) | Abaikan; bersihkan terpisah |
| 133 | `run_tests.bat` | FILE | 185 | `IGNORE` | Temporary/installer/duplikat | Rendah (sampah) | Abaikan; bersihkan terpisah |
| 134 | `test_output.txt` | FILE | 0 | `IGNORE` | Temporary/installer/duplikat | Rendah (sampah) | Abaikan; bersihkan terpisah |
| 135 | `tests/test_demo_integration_checkpoint4.py.pre_20e_r3_20261209_162540.bak` | FILE | 13,990 | `BACKUP_REVIEW` | Backup source/dokumen | Sedang (versi usang) | Simpan sementara; arsipkan |
| 136 | `tests/test_demo_output_quality.py.pre_20e_r3_20261209_162540.bak` | FILE | 13,810 | `BACKUP_REVIEW` | Backup source/dokumen | Sedang (versi usang) | Simpan sementara; arsipkan |
| 137 | `tests/test_document_generator.py.fixed` | FILE | 443 | `BACKUP_REVIEW` | Backup source/dokumen | Sedang (versi usang) | Simpan sementara; arsipkan |
| 138 | `tests/test_logger_security.py.pre_p2a_f1_20261210_093544.bak` | FILE | 4,718 | `BACKUP_REVIEW` | Backup source/dokumen | Sedang (versi usang) | Simpan sementara; arsipkan |
| 139 | `tests/test_manual_browser_session.py` | FILE | 10,520 | `KEEP_TRACKED` | Source/test belum tracked | Sedang (butuh keputusan) | Verifikasi lalu putuskan |
| 140 | `tests/test_manual_browser_session.py.backup` | FILE | 9,508 | `BACKUP_REVIEW` | Backup source/dokumen | Sedang (versi usang) | Simpan sementara; arsipkan |
| 141 | `tests/test_manual_browser_session.py.bak` | FILE | 10,520 | `BACKUP_REVIEW` | Backup source/dokumen | Sedang (versi usang) | Simpan sementara; arsipkan |
| 142 | `tests/test_test_execution_engine.py.pre_p2a_20261209_171759.bak` | FILE | 22,391 | `BACKUP_REVIEW` | Backup source/dokumen | Sedang (versi usang) | Simpan sementara; arsipkan |
| 143 | `verify_impl.py` | FILE | 1,025 | `IGNORE` | Temporary/installer/duplikat | Rendah (sampah) | Abaikan; bersihkan terpisah |

### 5.5 Inventaris `browser_profile/` dan `browser_profile_protected/` (352 item)

Kedua folder adalah profil browser (cache, histori, cookie, session, `Login Data`, `Web Data`, `Local State`). **Isi tidak diperiksa.** Ukuran dan path lengkap ada di Lampiran A; ringkasan per subfolder:

| Folder | File | Ukuran (B) |
|---|---:|---:|
| `browser_profile/ (file di root folder)` | 4 | 4,499 |
| `browser_profile/BrowserMetrics` | 1 | 4,194,304 |
| `browser_profile/Crashpad` | 1 | 40 |
| `browser_profile/Default` | 155 | 2,618,114 |
| `browser_profile/extensions_crx_cache` | 1 | 13 |
| `browser_profile/GPUPersistentCache` | 3 | 0 |
| `browser_profile/GrShaderCache` | 6 | 4,805,384 |
| `browser_profile/segmentation_platform` | 1 | 49,152 |
| `browser_profile/ShaderCache` | 5 | 557,424 |
| **Total `browser_profile`** | **177** | **12,228,930** |
| `browser_profile_protected/ (file di root folder)` | 4 | 4,497 |
| `browser_profile_protected/BrowserMetrics` | 1 | 4,194,304 |
| `browser_profile_protected/Crashpad` | 1 | 40 |
| `browser_profile_protected/Default` | 152 | 2,614,559 |
| `browser_profile_protected/extensions_crx_cache` | 1 | 13 |
| `browser_profile_protected/GPUPersistentCache` | 3 | 0 |
| `browser_profile_protected/GrShaderCache` | 5 | 557,424 |
| `browser_profile_protected/segmentation_platform` | 1 | 49,152 |
| `browser_profile_protected/ShaderCache` | 5 | 557,424 |
| **Total `browser_profile_protected`** | **173** | **7,977,413** |
| **TOTAL browser** | **352** | **20,206,343** |

Catatan: selain 350 file untracked di atas, terdapat **18 file** di dalam folder browser yang sudah di-ignore Git (`!!`, umumnya `*.log` leveldb), sehingga jumlah file fisik = **368**. File yang di-ignore tidak termasuk hitungan 495 item.

## 6. Hasil audit `.gitignore`

`.gitignore` ada, tracked, 1.038 B, 43 baris. Tidak diubah pada task ini.

### 6.1 Cakupan yang sudah benar

| Aturan | Baris | Efek | Verifikasi |
|---|---:|---|---|
| `.venv/` | 1 | Virtual environment utama | `git check-ignore` exit 0 |
| `.venv-scanner/` | 9 | Virtual environment scanner (173.773.289 B) | exit 0 |
| `__pycache__/`, `*.py[cod]` | 2–3 | Cache Python | exit 0 |
| `.env`, `.env.*`, `!.env.example` | 4, 20–21 | File environment rahasia; contoh tetap boleh | exit 0 |
| `*.log` | 19 | File log | exit 0 |
| `/logs/`, `/backups/`, `/reports/`, `/evidence/`, `/test-results/`, `/projects/` | 30, 33–38 | Data lokal/runtime | exit 0 |
| `/log.txt`, `/debug.log`, `/DEPENDENCY_IMPORT_AUDIT.txt` | 39–41 | Artefak lokal | exit 0 |
| `/batch_scripts/`, `/handover/` | 24–29, 43 | Arsip lokal/batch | exit 0 |

Tidak ada aturan yang meng-ignore source penting. Probe untuk `core/`, `tests/`, `docs/`, `agent.py`, `requirements.txt`, `config/project_template.json`, `local_test_site/`, `modules/`, `tools/`, `AGENTS.md` semuanya **NOT-IGNORED** (exit 1), artinya tetap bisa dilacak.

### 6.2 Kesenjangan yang ditemukan

| ID | Tingkat | Kesenjangan | Bukti |
|---|---|---|---|
| G-1 | **KRITIS** | `browser_profile/` dan `browser_profile_protected/` tidak di-ignore | `git check-ignore` exit 1 untuk `browser_profile/Default/Cookies` dan `browser_profile_protected/Default/Login Data`; berisi 20.206.343 B |
| G-2 | **TINGGI** | `exports/` tidak di-ignore | exit 1; 3.127.977 B |
| G-3 | **TINGGI** | Arsip `docs/*.zip` tidak di-ignore | exit 1; 32 zip, total ±3.055.820 B |
| G-4 | **SEDANG** | `*.bak`, `*.backup`, `*.fixed` tidak di-ignore | exit 1; 21 file, 206.022 B |
| G-5 | **SEDANG** | `.opencode/` tidak di-ignore | exit 1; saat ini hanya berisi konfigurasi aman, tetapi folder ini bisa memuat state lokal di masa depan |
| G-6 | **SEDANG** | `.pytest_cache/` tidak tercantum di `.gitignore` repo | Saat ini hanya tertutup oleh `.pytest_cache/.gitignore` internal (`*`), bukan aturan repo; rapuh |
| G-7 | **RENDAH** | Komentar duplikat dan blok aturan yang dikomentari | Baris 22–23 duplikat; baris 12–16 dikomentari lalu diaktifkan lagi di 33–38; membingungkan |
| G-8 | **RENDAH** | `/runtime/` tidak tercakup | Probe `runtime/tmp.txt` NOT-IGNORED (belum ada file runtime saat audit) |

**Skenario risiko utama:** `git add .` atau `git add -A` akan memasukkan **±27,3 MB** item yang seharusnya lokal — termasuk `Login Data`, `Cookies`, `Web Data`, `Local State`, session storage, arsip, backup, dan file sementara. Ini risiko kebocoran kredensial/sesi dan pembengkakan repository. Larangan `git add .`/`-A` mutlak.

**Catatan `.opencode/`:** folder ini **tidak boleh** di-ignore seluruhnya jika konfigurasi fallback ingin disinkronkan. Rekomendasi: track hanya `.opencode/opencode-fallback.jsonc`, dan bila perlu tambahkan pengecualian eksplisit. Perubahan `.gitignore` harus melalui persetujuan terpisah.

## 7. Hasil audit tracked sensitive files

| Pemeriksaan | Hasil | Bukti |
|---|---|---|
| Total file tracked | **370** | `git ls-files` exit 0 |
| File `.env` tracked | **0** | probe exit 0, 0 match |
| `browser_profile` tracked | **0** | probe 0 match |
| `Login Data`, `Cookies`, `Local State`, `Web Data` tracked | **0** | probe 0 match |
| `.opencode` tracked | **0** | probe 0 match |
| `exports/` tracked | **0** | probe 0 match |
| `*.pem`, `*.key`, `id_rsa` tracked | **0** | probe 0 match |
| `.env.example` tracked | **0** | file tidak ada |
| Nama file mengandung `auth`/`token`/`secret`/`credential` | 4 module aplikasi | `core/authorization_manager.py`, `modules/authentication_discovery.py`, `tests/test_authentication_discovery.py`, `tests/test_authorization_manager.py` — kode fitur, bukan credential store |
| `config/project_template.json` | Template aman | Hanya `project_name`, `base_url`, `scan` (tanpa secret) |
| Pemindaian isi tracked file untuk secret | **NOT VERIFIED** | Tidak dilakukan; memerlukan tool khusus dan berisiko menampilkan isi |

Kesimpulan: **berdasarkan nama/path, tidak ada file sensitif yang terlanjur tracked.** Tidak ada bukti kebocoran dari daftar tracked. Pemindaian isi (mis. `gitleaks`/`detect-secrets`) belum dijalankan dan wajib dijadwalkan sebelum repository dianggap aman.

## 8. Status dokumentasi/checkpoint

- File dokumentasi tracked: **232** (`git ls-files -- docs`).
- Dokumentasi proyek untracked: **45** (43 dari audit sebelumnya + 2 baru), semuanya `.md`.
- Duplikasi nama/hash antara 45 dokumen untracked dan 232 dokumen tracked: **0 nama, 0 hash**.
- `docs/AI_QA_Assistant_CHECKPOINT_Diskusi_Prioritas_20261210.md` **ditemukan** (16.386 B) tetapi **untracked** → keputusan prioritas belum terintegrasi ke Git.

| Dokumen kunci | Status | Ukuran (B) |
|---|---|---:|
| `docs/PROJECT_WORKING_RULES.md` | TRACKED | 7.868 |
| `docs/OPENCODE_WORKING_PROTOCOL.md` | TRACKED | 27.014 |
| `docs/RELEASE_READINESS_CHECKLIST.md` | TRACKED | 10.988 |
| `AGENTS.md` | TRACKED | 1.972 |
| `docs/DEVELOPMENT_BACKLOG.md` | **UNTRACKED** | 14.695 |
| `docs/ENVIRONMENT_OFFICE_LAPTOP.md` | **UNTRACKED** | 5.284 |
| `docs/DEMO_GUIDE.md` | **UNTRACKED** | 14.028 |
| `docs/DEMO_READINESS_CHECKLIST.md` | **UNTRACKED** | 13.280 |
| `docs/DEMO_TROUBLESHOOTING.md` | **UNTRACKED** | 10.390 |
| `docs/AI_QA_Assistant_CHECKPOINT_Diskusi_Prioritas_20261210.md` | **UNTRACKED** | 16.386 |
| `docs/AI_QA_Assistant_CHECKPOINT_GIT_UNTRACKED_AUDIT_20261210.md` | **UNTRACKED** | 83.700 |
| `docs/AI_QA_Assistant_CHECKPOINT_F1_..._20261210.md` | **UNTRACKED** | 8.299 |
| `docs/AI_QA_Assistant_CHECKPOINT_GIT_HANDOFF_20261209.md` | **UNTRACKED** | 8.562 |
| `README.md` (root) | **ABSENT** | — |

Dokumentasi setup/portability/test yang sudah tracked antara lain: `docs/PROJECT_SETUP_GUIDE.md`, `docs/PORTABLE_SETUP_GUIDE.md`, `docs/LAPTOP_HANDOVER_GUIDE.md`, `docs/TESTING.md`, `docs/REQUIREMENTS_TEST_MATRIX.md`, `docs/RELEASE_READINESS_CHECKLIST.md`, `docs/REQUIREMENTS_TEST_MATRIX...`, `docs/test_log_20261204_actual.md`.

Gap utama: backlog, environment laptop kantor, demo guide/troubleshooting, seluruh checkpoint terbaru, dan keputusan prioritas **belum ada di Git**, sehingga laptop rumah tidak akan menerimanya. Tidak ada root `README.md` sebagai pintu masuk onboarding.

## 9. Hasil pemeriksaan auto switch model OpenCode

### 9.1 Bukti yang tersedia

| Komponen | Lokasi | Status | Isi yang aman dilaporkan |
|---|---|---|---|
| Konfigurasi fallback proyek | `.opencode/opencode-fallback.jsonc` | **UNTRACKED**, 481 B | `enabled: true`; retry pada 401/402/429/500/502/503/504; `max_fallback_attempts: 10`; `cooldown_seconds: 60`; `timeout_seconds: 30`; 5 model fallback gratis |
| Plugin runtime | `%USERPROFILE%\.config\opencode\plugins\opencode-runtime-fallback` (v1.0.4) | User-level, di luar repo | Membaca `.opencode/opencode-fallback.json[c]` dari direktori proyek, lalu `~/.config/opencode/opencode-fallback.json[c]` |
| Konfigurasi user | `%USERPROFILE%\.config\opencode\opencode.json` (138 B) | User-level | `agents.build.model = opencode/mimo-v2.6-flash-free`; tanpa API key |
| Service user | `%USERPROFILE%\.config\opencode\service.json` (64 B) | User-level | Berisi field `password`; nilai **SENSITIVE CONTENT — NOT INSPECTED** |
| Log fallback | `%USERPROFILE%\.config\opencode\opencode-fallback.log` (383.554 B) | User-level | Terakhir ditulis 2026-12-10 10:54:23 → mekanisme aktif dipakai hari ini; isi log tidak dibaca |

Daftar model fallback (bukan secret): `opencode/deepseek-v4.1-flash-free`, `opencode/nemotron-3.5-lightning-free`, `openrouter/nvidia/nemotron-3.5-lightning:free`, `openrouter/recursive/flint-v1.1:free`, `openrouter/particle-ai/particle-1:free`.

### 9.2 Penilaian

- **Mekanisme tampak masih tersedia** (VERIFIED untuk keberadaan konfigurasi + plugin + aktivitas log). Plugin v1.0.4 secara eksplisit mencari `.opencode/opencode-fallback.jsonc` di direktori proyek.
- **Perilaku switch sebenarnya belum diuji** pada task ini → **NOT VERIFIED**. Tidak ada request model yang dijalankan.
- **Risiko laptop kedua:** konfigurasi proyek **untracked** → laptop rumah tidak akan memiliki rantai fallback. Plugin dan `opencode.json` berada di user-level dan **tidak ikut Git** → harus dipasang/dibuat manual di laptop rumah.
- **Risiko secret:** `service.json` berisi password lokal. File ini **tidak boleh** disalin ke repo, laporan, atau paket distribusi. Tidak ada key/token di konfigurasi proyek.
- **Ketidaksesuaian kebijakan:** `PROJECT_WORKING_RULES` §7.1 menetapkan prioritas model (Nemotron Super VL → Gemma → DeepSeek), sedangkan `opencode.json` mem-pin agent `build` ke `opencode/mimo-v2.6-flash-free`. Ini keputusan user-level, bukan blocker Git, tetapi perlu diselaraskan sebelum dianggap "mekanisme sesuai kebijakan".

### 9.3 Matriks sinkronisasi

| Komponen | Lewat Git? | Tindakan |
|---|---|---|
| `.opencode/opencode-fallback.jsonc` | **Ya** (setelah review) | Commit dengan path eksplisit; tidak mengandung secret |
| Plugin `opencode-runtime-fallback` | Tidak | Pasang manual di laptop rumah (versi sama, v1.0.4) |
| `%USERPROFILE%\.config\opencode\opencode.json` | Tidak | Buat manual; pin model yang disepakati |
| `%USERPROFILE%\.config\opencode\service.json` | **Tidak pernah** | Biarkan lokal; jangan commit/copy |
| `opencode-fallback.log` | Tidak | Lokal; jangan commit |

## 10. Rekomendasi workflow kantor–rumah

### 10.1 Evaluasi workflow yang diusulkan

Workflow A/B/C pada dasarnya benar. Kekurangan utamanya: tidak ada **pre-flight gate**, tidak ada **post-pull verification** eksplisit, dan tidak ada aturan **explicit staging**. Rekomendasi versi yang diperketat:

**A. Laptop kantor — mulai bekerja**

| Langkah | Perintah | Gate / bukti |
|---:|---|---|
| 1 | `git status --short --branch` | Harus bersih atau semua perubahan sudah diklasifikasi |
| 2 | `git rev-parse HEAD` dan `git rev-parse origin/master` | Catat hash; jika berbeda, **berhenti** dan minta keputusan |
| 3 | `git pull --ff-only` **hanya jika diizinkan** | Jika diverged/rejected, berhenti; jangan force |
| 4 | Verifikasi environment | `.venv`/`.venv-scanner` ada; `pip install -r requirements.txt` bila perlu |
| 5 | Kerjakan satu checkpoint | Jangan campur pekerjaan tak terkait |
| 6 | Test terarah + full suite sesuai runner resmi | Catat PASS/FAIL/SKIP dan exit code |
| 7 | `git diff` review | Tidak ada secret/data klien |
| 8 | Stage path eksplisit | **Dilarang `git add .`/`-A`** |
| 9 | Commit | Pesan jelas; catat hash |
| 10 | Push **hanya jika diminta** | Sebelum pulang, pastikan `HEAD == origin/master` |

**B. Laptop rumah — menerima pekerjaan**

| Langkah | Perintah | Gate |
|---:|---|---|
| 1 | `git fetch` + `git status --short --branch` | Ketahui ahead/behind sebelum menyentuh file |
| 2 | `git pull --ff-only` | Jika tidak fast-forward → berhenti |
| 3 | `git rev-parse HEAD` | **Harus sama** dengan hash yang dicatat laptop kantor |
| 4 | Siapkan environment lokal | Venv sendiri; jangan copy `.venv` |
| 5 | Jalankan test regresi | Bukti sebelum melanjutkan |
| 6 | Kerjakan perubahan; stage eksplisit; commit/push jika diminta | Sama seperti A |

**C. Hari berikutnya (kantor)**

Ulangi A langkah 1–4. Jangan mulai mengedit sebelum memastikan commit rumah sudah diterima dan test baseline hijau.

### 10.2 Skenario dan penanganan

| Skenario | Tindakan | Larangan |
|---|---|---|
| **Push ditolak (non-fast-forward)** | `git fetch`; periksa `git log --oneline --graph HEAD..origin/master`; commit lokal dulu, lalu `git pull --rebase` (atau merge) dan selesaikan konflik | **Jangan** `git push --force`; jangan reset/clean |
| **Perubahan lokal belum di-commit** | Commit ke branch WIP, atau `git stash push` dengan pesan; jangan biarkan mencampur pull | Jangan `git stash drop`/`clear`; jangan `git reset --hard` |
| **File yang tidak boleh masuk Git** | Pastikan tetap `??`/ignored; stage path eksplisit; verifikasi `git diff --cached --name-only` | Jangan `git add .`; jangan commit `browser_profile*`, `.venv*`, `exports/`, `*.zip`, `*.bak`, log, evidence |
| **Konflik edit file yang sama** | Hentikan; tentukan pemilik perubahan; selesaikan manual dengan review | Jangan menimpa pekerjaan pihak lain |
| **Branch/commit berbeda** | Bandingkan `git rev-parse HEAD` di kedua laptop; jika beda, sinkronkan sebelum lanjut | Jangan menganggap "sudah sama" tanpa hash |
| **Remote tidak dapat diverifikasi** | Catat sebagai **NOT VERIFIED**; jangan klaim up-to-date | Jangan fetch/pull jika task melarang |
| **Test gagal setelah pull** | Blokir pekerjaan; diagnosis; rollback ke commit stabil dengan persetujuan | Jangan commit di atas kegagalan yang belum dipahami |

### 10.3 Kondisi yang mengharuskan workflow berhenti

1. `git status` memuat file yang belum diklasifikasi (khususnya untracked sensitif).
2. Branch diverged atau `HEAD != origin/master` tanpa keputusan.
3. Muncul file yang tampak mengandung secret/data klien.
4. Test baseline gagal setelah pull.
5. Konflik merge yang tidak dapat diselesaikan tanpa menimpa pekerjaan.
6. Push ditolak dan solusi cepat yang tersedia adalah force push.
7. Laptop tujuan tidak dapat memverifikasi commit/hash yang sama.

### 10.4 Memastikan kedua laptop memakai commit yang sama

- Catat `git rev-parse HEAD` di laptop kantor setelah push dan bandingkan dengan laptop rumah setelah pull.
- Simpan hash commit di catatan handoff/checkpoint.
- Gunakan `git log -1 --format='%H %s'` sebagai bukti.
- Jangan mengandalkan nama branch saja; `master` bisa menunjuk commit berbeda.

### 10.5 Catatan strategi branch

Dengan satu `master`, dua laptop mudah saling menimpa. Untuk pekerjaan yang berpotensi paralel, gunakan branch pendek per checkpoint (mis. `p0-1-git-hygiene`) dan merge terkoordinasi. Ini rekomendasi, bukan perubahan yang dilakukan sekarang.

## 11. Daftar blocker dan risiko

| ID | Tingkat | Temuan | Bukti | Dampak |
|---|---|---|---|---|
| B-1 | **KRITIS** | `git add .` akan memasukkan browser profile berisi cookie/session/`Login Data` | §6 G-1; 20.206.343 B; `.gitignore` exit 1 | Kebocoran kredensial/sesi + repository bengkak |
| B-2 | **TINGGI** | 45 dokumen proyek penting untracked (backlog, environment, demo, checkpoint, keputusan prioritas) | §8 | Laptop rumah tidak memiliki konteks/pekerjaan yang sama |
| B-3 | **TINGGI** | Konfigurasi auto-switch `.opencode/opencode-fallback.jsonc` untracked; plugin user-level tidak ikut Git | §9 | Fallback model tidak tersedia di laptop rumah |
| B-4 | **TINGGI** | F1 fix `tests/test_logger_security.py` masih ` M` dan belum di-commit | §3 | Perbedaan baseline test antar laptop |
| B-5 | **SEDANG** | 21 backup (`*.bak`, `*.backup`, `*.fixed`, `*_backup.py`) tidak di-ignore | §5, §6 G-4 | Risiko staging tidak sengaja; kebingungan versi |
| B-6 | **SEDANG** | Arsip/ekspor 6.183.797 B untracked dan tidak di-ignore | §6 G-2/G-3 | `git add .` membengkakkan repo; duplikasi evidence |
| B-7 | **SEDANG** | 2 source candidate butuh keputusan (`tests/test_manual_browser_session.py`, `docs/capture_browser_evidence.py`) | §5.4 | Test/helper bisa hilang atau masuk tanpa review |
| B-8 | **SEDANG** | `.pytest_cache/` hanya tertutup oleh `.gitignore` internal | §6 G-6 | Artefak cache bisa masuk bila file internal berubah |
| B-9 | **RENDAH** | Tidak ada `README.md` di root | §8 | Onboarding laptop kedua bergantung pada dokumen tersebar |
| B-10 | **RENDAH** | Primary model user-level berbeda dari daftar prioritas aturan proyek | §9.2 | Kebijakan model tidak konsisten (bukan blocker Git) |
| B-11 | **RENDAH** | Isi browser/arsip/evidence/log/secret tracked belum dipindai | §5, §7 | Risiko secret tersembunyi belum dapat dinyatakan nihil |
| B-12 | **RENDAH** | 18 file browser sudah ignored; 350 lainnya tidak | §5.5 | Sebagian profil tampak "aman" padahal mayoritas tidak terlindungi |

## 12. Rekomendasi tindakan berikutnya (urutan prioritas)

| Prioritas | Tindakan | Path/fokus | Butuh persetujuan | Hasil yang diharapkan |
|---|---|---|---|---|
| **P0-1** | Review lalu commit 45 dokumen proyek + konfigurasi fallback | 45 `docs/**.md` + `.opencode/opencode-fallback.jsonc` | Ya (commit eksplisit) | Laptop rumah menerima dokumentasi & konfigurasi |
| **P0-2** | Commit perbaikan F1 | `tests/test_logger_security.py` | Ya | Baseline test sama di kedua laptop |
| **P0-3** | Putuskan 2 source candidate | `tests/test_manual_browser_session.py`, `docs/capture_browser_evidence.py` | Ya | Tidak ada source menggantung |
| **P0-4** | Tambahkan aturan `.gitignore` (checkpoint terpisah) | `browser_profile*/`, `exports/`, `docs/*.zip`, `*.bak`, `*.backup`, `*.fixed`, `.pytest_cache/`, `/runtime/`; **kecualikan** `.opencode/opencode-fallback.jsonc` | Ya | `git add .` tidak lagi menyeret data sensitif |
| **P0-5** | Siapkan laptop rumah | Pasang plugin v1.0.4; buat `~/.config/opencode/opencode.json`; **jangan** copy `service.json` | Ya (di laptop rumah) | Auto-switch tersedia |
| **P1-1** | Verifikasi/arsipkan 21 backup | `core/*`, `tests/*.bak`, `docs/*.bak` | Ya | Tidak ada backup usang di repo |
| **P1-2** | Pindahkan arsip/ekspor ke penyimpanan eksternal | `exports/`, `docs/*.zip` | Ya | Repo ringan; evidence tetap aman |
| **P1-3** | Bersihkan item IGNORE | 25 file junk/installer/duplikat | Ya | Status Git lebih mudah dibaca |
| **P2-1** | Jalankan secret scan | tracked files | Ya | Konfirmasi tidak ada secret tracked |
| **P2-2** | Tambah `README.md` + indeks dokumentasi | root/docs | Ya | Onboarding dua laptop |
| **P2-3** | Selaraskan model policy vs konfigurasi | `~/.config/opencode/opencode.json`, `.opencode/opencode-fallback.jsonc` | Ya | Kebijakan model konsisten |
| **P3-1** | Pindahkan browser profile ke DataRoot/area terlindungi | `browser_profile*` | Ya | Profil tidak lagi berada di repo |

Urutan yang disarankan: **P0-4 lebih dulu** (pengaman), lalu P0-1/P0-2, lalu P0-3/P0-5. Jangan melakukan `git add .` sebelum P0-4 selesai.

## 13. Status checkpoint (format PROJECT_WORKING_RULES)

- **Tujuan:** Audit read-only Git hygiene dan kesiapan dua laptop; klasifikasi untracked; audit `.gitignore`, tracked sensitive files, dokumentasi, dan auto-switch model; rekomendasi workflow.
- **Bukti diperiksa:** `git status --short`/`-uall`, `git ls-files`, `git check-ignore`, metadata filesystem, SHA256 non-browser, dokumen wajib, `.gitignore`, konfigurasi OpenCode (disanitasi), referensi plugin, dan log metadata.
- **Hasil:** 495 item untracked (490 file + 5 folder; 28.410.165 B); 54 KEEP_TRACKED, 395 KEEP_LOCAL, 25 IGNORE, 21 BACKUP_REVIEW, 0 REVIEW. Tidak ada file sensitif tracked berdasarkan nama. Auto-switch tersedia tetapi konfigurasinya untracked.
- **Temuan:** Risiko kritis `git add .` (browser profile); dokumentasi dan konfigurasi penting belum di Git; F1 fix belum di-commit; `.gitignore` belum melindungi browser/arsip/backup.
- **Status:** **VERIFIED** untuk audit read-only. **NOT VERIFIED** untuk: isi browser/arsip/evidence/log, pemindaian secret tracked, perilaku runtime auto-switch, kesegaran remote, dan kondisi laptop rumah. **UNKNOWN** untuk state laptop rumah.
- **Dampak MVP:** Git synchronization adalah **BLOCKER** untuk pengembangan dua laptop sampai dokumentasi/konfigurasi di-commit dan pengaman `.gitignore` disetujui. Kehilangan pekerjaan/konflik adalah risiko utama; kebocoran data adalah risiko keamanan.
- **Keputusan:** Tidak ada stage/commit/push/delete/edit pada task ini. Tindakan berikutnya menunggu persetujuan eksplisit pengguna.
- **Langkah berikutnya:** P0-4 (pengaman `.gitignore`) → P0-1/P0-2 (commit terkontrol) → P0-3/P0-5 → P1/P2.

## 14. Daftar file yang berubah selama audit

| Path | Perubahan | Ukuran (B) | Catatan |
|---|---|---:|---|
| `docs/AI_QA_Assistant_CHECKPOINT_P0_1_GIT_DUAL_LAPTOP_AUDIT_20261210.md` | **BARU — untracked** | (diukur setelah final) | Satu-satunya file baru yang dibuat |
| `tests/test_logger_security.py` | Tidak diubah oleh audit | — | Sudah ` M` sebelum audit (hasil F1); diff stat tetap 4 insertions/1 deletion |

Konfirmasi:
- Tidak ada file/folder yang dihapus, dipindahkan, diganti nama, atau diubah isinya.
- Tidak ada perubahan `.gitignore`, source code, konfigurasi, branch, DataRoot, atau index.
- Tidak ada `git add`, `commit`, `push`, `pull`, `fetch`, `merge`, `reset`, `checkout`, `stash`, atau `clean`.
- Ukuran dan SHA256 final laporan dicatat pada ringkasan verifikasi sesi setelah file ditulis (nilai tidak ditanamkan di dalam file agar tidak mengubah hash itu sendiri).

---

## Lampiran A — Daftar path lengkap `browser_profile/` dan `browser_profile_protected/` (352 item)

Isi file **tidak diperiksa**. Kolom ukuran adalah metadata filesystem.

| No | Path | Tipe | Ukuran (B) |
|---:|---|---|---:|
| 1 | `browser_profile_protected/` | DIR | 7,977,413 |
| 2 | `browser_profile_protected/BrowserMetrics/BrowserMetrics-6B18C9DB-F00.pma` | FILE | 4,194,304 |
| 3 | `browser_profile_protected/Crashpad/settings.dat` | FILE | 40 |
| 4 | `browser_profile_protected/Default/Account Web Data` | FILE | 75,776 |
| 5 | `browser_profile_protected/Default/Account Web Data-journal` | FILE | 0 |
| 6 | `browser_profile_protected/Default/Affiliation Database` | FILE | 53,248 |
| 7 | `browser_profile_protected/Default/Affiliation Database-journal` | FILE | 0 |
| 8 | `browser_profile_protected/Default/AutofillAiModelCache/LOCK` | FILE | 0 |
| 9 | `browser_profile_protected/Default/AutofillAiModelCache/LOG` | FILE | 0 |
| 10 | `browser_profile_protected/Default/AutofillStrikeDatabase/LOCK` | FILE | 0 |
| 11 | `browser_profile_protected/Default/AutofillStrikeDatabase/LOG` | FILE | 0 |
| 12 | `browser_profile_protected/Default/BookmarkMergedSurfaceOrdering` | FILE | 6 |
| 13 | `browser_profile_protected/Default/BudgetDatabase/LOCK` | FILE | 0 |
| 14 | `browser_profile_protected/Default/BudgetDatabase/LOG` | FILE | 0 |
| 15 | `browser_profile_protected/Default/chrome_cart_db/LOCK` | FILE | 0 |
| 16 | `browser_profile_protected/Default/chrome_cart_db/LOG` | FILE | 0 |
| 17 | `browser_profile_protected/Default/chrome_cart_db/LOG.old` | FILE | 0 |
| 18 | `browser_profile_protected/Default/ClientCertificates/LOCK` | FILE | 0 |
| 19 | `browser_profile_protected/Default/ClientCertificates/LOG` | FILE | 0 |
| 20 | `browser_profile_protected/Default/ClientCertificates/LOG.old` | FILE | 0 |
| 21 | `browser_profile_protected/Default/Code Cache/js/index` | FILE | 24 |
| 22 | `browser_profile_protected/Default/Code Cache/js/index-dir/the-real-index` | FILE | 48 |
| 23 | `browser_profile_protected/Default/Code Cache/wasm/index` | FILE | 24 |
| 24 | `browser_profile_protected/Default/Code Cache/wasm/index-dir/the-real-index` | FILE | 48 |
| 25 | `browser_profile_protected/Default/commerce_subscription_db/LOCK` | FILE | 0 |
| 26 | `browser_profile_protected/Default/commerce_subscription_db/LOG` | FILE | 0 |
| 27 | `browser_profile_protected/Default/commerce_subscription_db/LOG.old` | FILE | 0 |
| 28 | `browser_profile_protected/Default/DawnGraphiteCache/data_0` | FILE | 8,192 |
| 29 | `browser_profile_protected/Default/DawnGraphiteCache/data_1` | FILE | 270,336 |
| 30 | `browser_profile_protected/Default/DawnGraphiteCache/data_2` | FILE | 8,192 |
| 31 | `browser_profile_protected/Default/DawnGraphiteCache/data_3` | FILE | 8,192 |
| 32 | `browser_profile_protected/Default/DawnGraphiteCache/index` | FILE | 262,512 |
| 33 | `browser_profile_protected/Default/DawnWebGPUCache/data_0` | FILE | 8,192 |
| 34 | `browser_profile_protected/Default/DawnWebGPUCache/data_1` | FILE | 270,336 |
| 35 | `browser_profile_protected/Default/DawnWebGPUCache/data_2` | FILE | 8,192 |
| 36 | `browser_profile_protected/Default/DawnWebGPUCache/data_3` | FILE | 8,192 |
| 37 | `browser_profile_protected/Default/DawnWebGPUCache/index` | FILE | 262,512 |
| 38 | `browser_profile_protected/Default/declarative_performance_observer.db` | FILE | 32,768 |
| 39 | `browser_profile_protected/Default/declarative_performance_observer.db-journal` | FILE | 0 |
| 40 | `browser_profile_protected/Default/DIPS` | FILE | 36,864 |
| 41 | `browser_profile_protected/Default/discount_infos_db/LOCK` | FILE | 0 |
| 42 | `browser_profile_protected/Default/discount_infos_db/LOG` | FILE | 0 |
| 43 | `browser_profile_protected/Default/discount_infos_db/LOG.old` | FILE | 0 |
| 44 | `browser_profile_protected/Default/discounts_db/LOCK` | FILE | 0 |
| 45 | `browser_profile_protected/Default/discounts_db/LOG` | FILE | 0 |
| 46 | `browser_profile_protected/Default/discounts_db/LOG.old` | FILE | 0 |
| 47 | `browser_profile_protected/Default/Extension Rules/CURRENT` | FILE | 16 |
| 48 | `browser_profile_protected/Default/Extension Rules/LOCK` | FILE | 0 |
| 49 | `browser_profile_protected/Default/Extension Rules/LOG` | FILE | 313 |
| 50 | `browser_profile_protected/Default/Extension Rules/MANIFEST-000001` | FILE | 41 |
| 51 | `browser_profile_protected/Default/Extension Scripts/CURRENT` | FILE | 16 |
| 52 | `browser_profile_protected/Default/Extension Scripts/LOCK` | FILE | 0 |
| 53 | `browser_profile_protected/Default/Extension Scripts/LOG` | FILE | 317 |
| 54 | `browser_profile_protected/Default/Extension Scripts/MANIFEST-000001` | FILE | 41 |
| 55 | `browser_profile_protected/Default/Extension State/CURRENT` | FILE | 16 |
| 56 | `browser_profile_protected/Default/Extension State/LOCK` | FILE | 0 |
| 57 | `browser_profile_protected/Default/Extension State/LOG` | FILE | 354 |
| 58 | `browser_profile_protected/Default/Extension State/LOG.old` | FILE | 313 |
| 59 | `browser_profile_protected/Default/Extension State/MANIFEST-000001` | FILE | 41 |
| 60 | `browser_profile_protected/Default/Favicons` | FILE | 20,480 |
| 61 | `browser_profile_protected/Default/Favicons-journal` | FILE | 0 |
| 62 | `browser_profile_protected/Default/GPUCache/data_0` | FILE | 8,192 |
| 63 | `browser_profile_protected/Default/GPUCache/data_1` | FILE | 270,336 |
| 64 | `browser_profile_protected/Default/GPUCache/data_2` | FILE | 8,192 |
| 65 | `browser_profile_protected/Default/GPUCache/data_3` | FILE | 8,192 |
| 66 | `browser_profile_protected/Default/GPUCache/index` | FILE | 262,512 |
| 67 | `browser_profile_protected/Default/heavy_ad_intervention_opt_out.db` | FILE | 16,384 |
| 68 | `browser_profile_protected/Default/heavy_ad_intervention_opt_out.db-journal` | FILE | 0 |
| 69 | `browser_profile_protected/Default/History` | FILE | 212,992 |
| 70 | `browser_profile_protected/Default/History-journal` | FILE | 0 |
| 71 | `browser_profile_protected/Default/Local Storage/leveldb/CURRENT` | FILE | 16 |
| 72 | `browser_profile_protected/Default/Local Storage/leveldb/LOCK` | FILE | 0 |
| 73 | `browser_profile_protected/Default/Local Storage/leveldb/LOG` | FILE | 366 |
| 74 | `browser_profile_protected/Default/Local Storage/leveldb/LOG.old` | FILE | 323 |
| 75 | `browser_profile_protected/Default/Local Storage/leveldb/MANIFEST-000001` | FILE | 41 |
| 76 | `browser_profile_protected/Default/LOCK` | FILE | 0 |
| 77 | `browser_profile_protected/Default/LOG` | FILE | 0 |
| 78 | `browser_profile_protected/Default/LOG.old` | FILE | 0 |
| 79 | `browser_profile_protected/Default/Login Data` | FILE | 40,960 |
| 80 | `browser_profile_protected/Default/Login Data For Account` | FILE | 40,960 |
| 81 | `browser_profile_protected/Default/Login Data For Account-journal` | FILE | 0 |
| 82 | `browser_profile_protected/Default/Login Data-journal` | FILE | 0 |
| 83 | `browser_profile_protected/Default/Network/Cookies` | FILE | 20,480 |
| 84 | `browser_profile_protected/Default/Network/Cookies-journal` | FILE | 0 |
| 85 | `browser_profile_protected/Default/Network/Device Bound Sessions` | FILE | 20,480 |
| 86 | `browser_profile_protected/Default/Network/Device Bound Sessions-journal` | FILE | 0 |
| 87 | `browser_profile_protected/Default/Network/Network Persistent State` | FILE | 61 |
| 88 | `browser_profile_protected/Default/Network/NetworkDataMigrated` | FILE | 0 |
| 89 | `browser_profile_protected/Default/Network/Reporting and NEL` | FILE | 36,864 |
| 90 | `browser_profile_protected/Default/Network/Reporting and NEL-journal` | FILE | 0 |
| 91 | `browser_profile_protected/Default/Network/SCT Auditing Pending Reports` | FILE | 2 |
| 92 | `browser_profile_protected/Default/Network/Trust Tokens` | FILE | 36,864 |
| 93 | `browser_profile_protected/Default/Network/Trust Tokens-journal` | FILE | 0 |
| 94 | `browser_profile_protected/Default/parcel_tracking_db/LOCK` | FILE | 0 |
| 95 | `browser_profile_protected/Default/parcel_tracking_db/LOG` | FILE | 0 |
| 96 | `browser_profile_protected/Default/parcel_tracking_db/LOG.old` | FILE | 0 |
| 97 | `browser_profile_protected/Default/PersistentOriginTrials/LOCK` | FILE | 0 |
| 98 | `browser_profile_protected/Default/PersistentOriginTrials/LOG` | FILE | 0 |
| 99 | `browser_profile_protected/Default/PersistentOriginTrials/LOG.old` | FILE | 0 |
| 100 | `browser_profile_protected/Default/Preferences` | FILE | 4,288 |
| 101 | `browser_profile_protected/Default/README` | FILE | 204 |
| 102 | `browser_profile_protected/Default/Secure Preferences` | FILE | 7,810 |
| 103 | `browser_profile_protected/Default/Segmentation Platform/SegmentInfoDB/LOCK` | FILE | 0 |
| 104 | `browser_profile_protected/Default/Segmentation Platform/SegmentInfoDB/LOG` | FILE | 0 |
| 105 | `browser_profile_protected/Default/Segmentation Platform/SegmentInfoDB/LOG.old` | FILE | 0 |
| 106 | `browser_profile_protected/Default/Segmentation Platform/SignalDB/LOCK` | FILE | 0 |
| 107 | `browser_profile_protected/Default/Segmentation Platform/SignalDB/LOG` | FILE | 0 |
| 108 | `browser_profile_protected/Default/Segmentation Platform/SignalDB/LOG.old` | FILE | 0 |
| 109 | `browser_profile_protected/Default/Segmentation Platform/SignalStorageConfigDB/LOCK` | FILE | 0 |
| 110 | `browser_profile_protected/Default/Segmentation Platform/SignalStorageConfigDB/LOG` | FILE | 0 |
| 111 | `browser_profile_protected/Default/Segmentation Platform/SignalStorageConfigDB/LOG.old` | FILE | 0 |
| 112 | `browser_profile_protected/Default/ServerCertificate` | FILE | 20,480 |
| 113 | `browser_profile_protected/Default/ServerCertificate-journal` | FILE | 0 |
| 114 | `browser_profile_protected/Default/Session Storage/CURRENT` | FILE | 16 |
| 115 | `browser_profile_protected/Default/Session Storage/LOCK` | FILE | 0 |
| 116 | `browser_profile_protected/Default/Session Storage/LOG` | FILE | 313 |
| 117 | `browser_profile_protected/Default/Session Storage/MANIFEST-000001` | FILE | 41 |
| 118 | `browser_profile_protected/Default/Sessions_Encrypted/Session_13441259835330036` | FILE | 1,728 |
| 119 | `browser_profile_protected/Default/Sessions_Encrypted/Session_13441260251533777` | FILE | 1,668 |
| 120 | `browser_profile_protected/Default/Sessions_Encrypted/Tabs_13441259835404060` | FILE | 932 |
| 121 | `browser_profile_protected/Default/Sessions_Encrypted/Tabs_13441260251591892` | FILE | 1,820 |
| 122 | `browser_profile_protected/Default/Sessions/Session_13441259835328731` | FILE | 1,101 |
| 123 | `browser_profile_protected/Default/Sessions/Session_13441260251532239` | FILE | 1,074 |
| 124 | `browser_profile_protected/Default/Sessions/Tabs_13441259835400991` | FILE | 800 |
| 125 | `browser_profile_protected/Default/Sessions/Tabs_13441260251591154` | FILE | 1,589 |
| 126 | `browser_profile_protected/Default/Shared Dictionary/cache/index` | FILE | 24 |
| 127 | `browser_profile_protected/Default/Shared Dictionary/cache/index-dir/the-real-index` | FILE | 48 |
| 128 | `browser_profile_protected/Default/Shared Dictionary/db` | FILE | 45,056 |
| 129 | `browser_profile_protected/Default/Shared Dictionary/db-journal` | FILE | 0 |
| 130 | `browser_profile_protected/Default/shared_proto_db/CURRENT` | FILE | 16 |
| 131 | `browser_profile_protected/Default/shared_proto_db/LOCK` | FILE | 0 |
| 132 | `browser_profile_protected/Default/shared_proto_db/LOG` | FILE | 354 |
| 133 | `browser_profile_protected/Default/shared_proto_db/LOG.old` | FILE | 313 |
| 134 | `browser_profile_protected/Default/shared_proto_db/MANIFEST-000001` | FILE | 41 |
| 135 | `browser_profile_protected/Default/shared_proto_db/metadata/CURRENT` | FILE | 16 |
| 136 | `browser_profile_protected/Default/shared_proto_db/metadata/LOCK` | FILE | 0 |
| 137 | `browser_profile_protected/Default/shared_proto_db/metadata/LOG` | FILE | 372 |
| 138 | `browser_profile_protected/Default/shared_proto_db/metadata/LOG.old` | FILE | 331 |
| 139 | `browser_profile_protected/Default/shared_proto_db/metadata/MANIFEST-000001` | FILE | 41 |
| 140 | `browser_profile_protected/Default/Shortcuts` | FILE | 20,480 |
| 141 | `browser_profile_protected/Default/Shortcuts-journal` | FILE | 0 |
| 142 | `browser_profile_protected/Default/Site Characteristics Database/CURRENT` | FILE | 16 |
| 143 | `browser_profile_protected/Default/Site Characteristics Database/LOCK` | FILE | 0 |
| 144 | `browser_profile_protected/Default/Site Characteristics Database/LOG` | FILE | 382 |
| 145 | `browser_profile_protected/Default/Site Characteristics Database/LOG.old` | FILE | 341 |
| 146 | `browser_profile_protected/Default/Site Characteristics Database/MANIFEST-000001` | FILE | 41 |
| 147 | `browser_profile_protected/Default/Sync Data/LevelDB/CURRENT` | FILE | 16 |
| 148 | `browser_profile_protected/Default/Sync Data/LevelDB/LOCK` | FILE | 0 |
| 149 | `browser_profile_protected/Default/Sync Data/LevelDB/LOG` | FILE | 358 |
| 150 | `browser_profile_protected/Default/Sync Data/LevelDB/LOG.old` | FILE | 317 |
| 151 | `browser_profile_protected/Default/Sync Data/LevelDB/MANIFEST-000001` | FILE | 41 |
| 152 | `browser_profile_protected/Default/Top Sites` | FILE | 20,480 |
| 153 | `browser_profile_protected/Default/Top Sites-journal` | FILE | 0 |
| 154 | `browser_profile_protected/Default/Web Data` | FILE | 161,792 |
| 155 | `browser_profile_protected/Default/Web Data-journal` | FILE | 0 |
| 156 | `browser_profile_protected/extensions_crx_cache/metadata.json` | FILE | 13 |
| 157 | `browser_profile_protected/GPUPersistentCache/DawnGraphiteCache/OPGLFRXKMHA46JCNF32VD6PHOKW5UHZA/cache.db` | FILE | 0 |
| 158 | `browser_profile_protected/GPUPersistentCache/DawnGraphiteCache/OPGLFRXKMHA46JCNF32VD6PHOKW5UHZA/cache.db-wal` | FILE | 0 |
| 159 | `browser_profile_protected/GPUPersistentCache/DawnGraphiteCache/OPGLFRXKMHA46JCNF32VD6PHOKW5UHZA/cache.journal` | FILE | 0 |
| 160 | `browser_profile_protected/GrShaderCache/data_0` | FILE | 8,192 |
| 161 | `browser_profile_protected/GrShaderCache/data_1` | FILE | 270,336 |
| 162 | `browser_profile_protected/GrShaderCache/data_2` | FILE | 8,192 |
| 163 | `browser_profile_protected/GrShaderCache/data_3` | FILE | 8,192 |
| 164 | `browser_profile_protected/GrShaderCache/index` | FILE | 262,512 |
| 165 | `browser_profile_protected/Last Browser` | FILE | 168 |
| 166 | `browser_profile_protected/Last Version` | FILE | 13 |
| 167 | `browser_profile_protected/Local State` | FILE | 4,231 |
| 168 | `browser_profile_protected/segmentation_platform/ukm_db` | FILE | 49,152 |
| 169 | `browser_profile_protected/ShaderCache/data_0` | FILE | 8,192 |
| 170 | `browser_profile_protected/ShaderCache/data_1` | FILE | 270,336 |
| 171 | `browser_profile_protected/ShaderCache/data_2` | FILE | 8,192 |
| 172 | `browser_profile_protected/ShaderCache/data_3` | FILE | 8,192 |
| 173 | `browser_profile_protected/ShaderCache/index` | FILE | 262,512 |
| 174 | `browser_profile_protected/Variations` | FILE | 85 |
| 175 | `browser_profile/` | DIR | 12,228,930 |
| 176 | `browser_profile/BrowserMetrics/BrowserMetrics-6B18C9DE-49C.pma` | FILE | 4,194,304 |
| 177 | `browser_profile/Crashpad/settings.dat` | FILE | 40 |
| 178 | `browser_profile/Default/Account Web Data` | FILE | 75,776 |
| 179 | `browser_profile/Default/Account Web Data-journal` | FILE | 0 |
| 180 | `browser_profile/Default/Affiliation Database` | FILE | 53,248 |
| 181 | `browser_profile/Default/Affiliation Database-journal` | FILE | 0 |
| 182 | `browser_profile/Default/AutofillAiModelCache/LOCK` | FILE | 0 |
| 183 | `browser_profile/Default/AutofillAiModelCache/LOG` | FILE | 0 |
| 184 | `browser_profile/Default/AutofillAiModelCache/LOG.old` | FILE | 0 |
| 185 | `browser_profile/Default/AutofillStrikeDatabase/LOCK` | FILE | 0 |
| 186 | `browser_profile/Default/AutofillStrikeDatabase/LOG` | FILE | 0 |
| 187 | `browser_profile/Default/AutofillStrikeDatabase/LOG.old` | FILE | 0 |
| 188 | `browser_profile/Default/BookmarkMergedSurfaceOrdering` | FILE | 6 |
| 189 | `browser_profile/Default/BudgetDatabase/LOCK` | FILE | 0 |
| 190 | `browser_profile/Default/BudgetDatabase/LOG` | FILE | 0 |
| 191 | `browser_profile/Default/BudgetDatabase/LOG.old` | FILE | 0 |
| 192 | `browser_profile/Default/chrome_cart_db/LOCK` | FILE | 0 |
| 193 | `browser_profile/Default/chrome_cart_db/LOG` | FILE | 0 |
| 194 | `browser_profile/Default/chrome_cart_db/LOG.old` | FILE | 0 |
| 195 | `browser_profile/Default/ClientCertificates/LOCK` | FILE | 0 |
| 196 | `browser_profile/Default/ClientCertificates/LOG` | FILE | 0 |
| 197 | `browser_profile/Default/ClientCertificates/LOG.old` | FILE | 0 |
| 198 | `browser_profile/Default/Code Cache/js/index` | FILE | 24 |
| 199 | `browser_profile/Default/Code Cache/js/index-dir/the-real-index` | FILE | 48 |
| 200 | `browser_profile/Default/Code Cache/wasm/index` | FILE | 24 |
| 201 | `browser_profile/Default/Code Cache/wasm/index-dir/the-real-index` | FILE | 48 |
| 202 | `browser_profile/Default/commerce_subscription_db/LOCK` | FILE | 0 |
| 203 | `browser_profile/Default/commerce_subscription_db/LOG` | FILE | 0 |
| 204 | `browser_profile/Default/commerce_subscription_db/LOG.old` | FILE | 0 |
| 205 | `browser_profile/Default/DawnGraphiteCache/data_0` | FILE | 8,192 |
| 206 | `browser_profile/Default/DawnGraphiteCache/data_1` | FILE | 270,336 |
| 207 | `browser_profile/Default/DawnGraphiteCache/data_2` | FILE | 8,192 |
| 208 | `browser_profile/Default/DawnGraphiteCache/data_3` | FILE | 8,192 |
| 209 | `browser_profile/Default/DawnGraphiteCache/index` | FILE | 262,512 |
| 210 | `browser_profile/Default/DawnWebGPUCache/data_0` | FILE | 8,192 |
| 211 | `browser_profile/Default/DawnWebGPUCache/data_1` | FILE | 270,336 |
| 212 | `browser_profile/Default/DawnWebGPUCache/data_2` | FILE | 8,192 |
| 213 | `browser_profile/Default/DawnWebGPUCache/data_3` | FILE | 8,192 |
| 214 | `browser_profile/Default/DawnWebGPUCache/index` | FILE | 262,512 |
| 215 | `browser_profile/Default/declarative_performance_observer.db` | FILE | 32,768 |
| 216 | `browser_profile/Default/declarative_performance_observer.db-journal` | FILE | 0 |
| 217 | `browser_profile/Default/DIPS` | FILE | 36,864 |
| 218 | `browser_profile/Default/discount_infos_db/LOCK` | FILE | 0 |
| 219 | `browser_profile/Default/discount_infos_db/LOG` | FILE | 0 |
| 220 | `browser_profile/Default/discount_infos_db/LOG.old` | FILE | 0 |
| 221 | `browser_profile/Default/discounts_db/LOCK` | FILE | 0 |
| 222 | `browser_profile/Default/discounts_db/LOG` | FILE | 0 |
| 223 | `browser_profile/Default/discounts_db/LOG.old` | FILE | 0 |
| 224 | `browser_profile/Default/Extension Rules/CURRENT` | FILE | 16 |
| 225 | `browser_profile/Default/Extension Rules/LOCK` | FILE | 0 |
| 226 | `browser_profile/Default/Extension Rules/LOG` | FILE | 293 |
| 227 | `browser_profile/Default/Extension Rules/MANIFEST-000001` | FILE | 41 |
| 228 | `browser_profile/Default/Extension Scripts/CURRENT` | FILE | 16 |
| 229 | `browser_profile/Default/Extension Scripts/LOCK` | FILE | 0 |
| 230 | `browser_profile/Default/Extension Scripts/LOG` | FILE | 297 |
| 231 | `browser_profile/Default/Extension Scripts/MANIFEST-000001` | FILE | 41 |
| 232 | `browser_profile/Default/Extension State/CURRENT` | FILE | 16 |
| 233 | `browser_profile/Default/Extension State/LOCK` | FILE | 0 |
| 234 | `browser_profile/Default/Extension State/LOG` | FILE | 334 |
| 235 | `browser_profile/Default/Extension State/LOG.old` | FILE | 334 |
| 236 | `browser_profile/Default/Extension State/MANIFEST-000001` | FILE | 41 |
| 237 | `browser_profile/Default/Favicons` | FILE | 20,480 |
| 238 | `browser_profile/Default/Favicons-journal` | FILE | 0 |
| 239 | `browser_profile/Default/GPUCache/data_0` | FILE | 8,192 |
| 240 | `browser_profile/Default/GPUCache/data_1` | FILE | 270,336 |
| 241 | `browser_profile/Default/GPUCache/data_2` | FILE | 8,192 |
| 242 | `browser_profile/Default/GPUCache/data_3` | FILE | 8,192 |
| 243 | `browser_profile/Default/GPUCache/index` | FILE | 262,512 |
| 244 | `browser_profile/Default/heavy_ad_intervention_opt_out.db` | FILE | 16,384 |
| 245 | `browser_profile/Default/heavy_ad_intervention_opt_out.db-journal` | FILE | 0 |
| 246 | `browser_profile/Default/History` | FILE | 212,992 |
| 247 | `browser_profile/Default/History-journal` | FILE | 0 |
| 248 | `browser_profile/Default/Local Storage/leveldb/CURRENT` | FILE | 16 |
| 249 | `browser_profile/Default/Local Storage/leveldb/LOCK` | FILE | 0 |
| 250 | `browser_profile/Default/Local Storage/leveldb/LOG` | FILE | 346 |
| 251 | `browser_profile/Default/Local Storage/leveldb/LOG.old` | FILE | 346 |
| 252 | `browser_profile/Default/Local Storage/leveldb/MANIFEST-000001` | FILE | 41 |
| 253 | `browser_profile/Default/LOCK` | FILE | 0 |
| 254 | `browser_profile/Default/LOG` | FILE | 0 |
| 255 | `browser_profile/Default/LOG.old` | FILE | 0 |
| 256 | `browser_profile/Default/Login Data` | FILE | 40,960 |
| 257 | `browser_profile/Default/Login Data For Account` | FILE | 40,960 |
| 258 | `browser_profile/Default/Login Data For Account-journal` | FILE | 0 |
| 259 | `browser_profile/Default/Login Data-journal` | FILE | 0 |
| 260 | `browser_profile/Default/Network/Cookies` | FILE | 20,480 |
| 261 | `browser_profile/Default/Network/Cookies-journal` | FILE | 0 |
| 262 | `browser_profile/Default/Network/Device Bound Sessions` | FILE | 20,480 |
| 263 | `browser_profile/Default/Network/Device Bound Sessions-journal` | FILE | 0 |
| 264 | `browser_profile/Default/Network/Network Persistent State` | FILE | 61 |
| 265 | `browser_profile/Default/Network/NetworkDataMigrated` | FILE | 0 |
| 266 | `browser_profile/Default/Network/Reporting and NEL` | FILE | 36,864 |
| 267 | `browser_profile/Default/Network/Reporting and NEL-journal` | FILE | 0 |
| 268 | `browser_profile/Default/Network/SCT Auditing Pending Reports` | FILE | 2 |
| 269 | `browser_profile/Default/Network/Trust Tokens` | FILE | 36,864 |
| 270 | `browser_profile/Default/Network/Trust Tokens-journal` | FILE | 0 |
| 271 | `browser_profile/Default/parcel_tracking_db/LOCK` | FILE | 0 |
| 272 | `browser_profile/Default/parcel_tracking_db/LOG` | FILE | 0 |
| 273 | `browser_profile/Default/parcel_tracking_db/LOG.old` | FILE | 0 |
| 274 | `browser_profile/Default/PersistentOriginTrials/LOCK` | FILE | 0 |
| 275 | `browser_profile/Default/PersistentOriginTrials/LOG` | FILE | 0 |
| 276 | `browser_profile/Default/PersistentOriginTrials/LOG.old` | FILE | 0 |
| 277 | `browser_profile/Default/Preferences` | FILE | 4,468 |
| 278 | `browser_profile/Default/README` | FILE | 204 |
| 279 | `browser_profile/Default/Secure Preferences` | FILE | 7,810 |
| 280 | `browser_profile/Default/Segmentation Platform/SegmentInfoDB/LOCK` | FILE | 0 |
| 281 | `browser_profile/Default/Segmentation Platform/SegmentInfoDB/LOG` | FILE | 0 |
| 282 | `browser_profile/Default/Segmentation Platform/SegmentInfoDB/LOG.old` | FILE | 0 |
| 283 | `browser_profile/Default/Segmentation Platform/SignalDB/LOCK` | FILE | 0 |
| 284 | `browser_profile/Default/Segmentation Platform/SignalDB/LOG` | FILE | 0 |
| 285 | `browser_profile/Default/Segmentation Platform/SignalDB/LOG.old` | FILE | 0 |
| 286 | `browser_profile/Default/Segmentation Platform/SignalStorageConfigDB/LOCK` | FILE | 0 |
| 287 | `browser_profile/Default/Segmentation Platform/SignalStorageConfigDB/LOG` | FILE | 0 |
| 288 | `browser_profile/Default/Segmentation Platform/SignalStorageConfigDB/LOG.old` | FILE | 0 |
| 289 | `browser_profile/Default/ServerCertificate` | FILE | 20,480 |
| 290 | `browser_profile/Default/ServerCertificate-journal` | FILE | 0 |
| 291 | `browser_profile/Default/Session Storage/CURRENT` | FILE | 16 |
| 292 | `browser_profile/Default/Session Storage/LOCK` | FILE | 0 |
| 293 | `browser_profile/Default/Session Storage/LOG` | FILE | 293 |
| 294 | `browser_profile/Default/Session Storage/MANIFEST-000001` | FILE | 41 |
| 295 | `browser_profile/Default/Sessions_Encrypted/Session_13441260253388447` | FILE | 1,668 |
| 296 | `browser_profile/Default/Sessions_Encrypted/Session_13441260255038205` | FILE | 1,668 |
| 297 | `browser_profile/Default/Sessions_Encrypted/Tabs_13441260253444836` | FILE | 1,860 |
| 298 | `browser_profile/Default/Sessions_Encrypted/Tabs_13441260255091596` | FILE | 2,748 |
| 299 | `browser_profile/Default/Sessions/Session_13441260253383195` | FILE | 1,074 |
| 300 | `browser_profile/Default/Sessions/Session_13441260255036704` | FILE | 1,074 |
| 301 | `browser_profile/Default/Sessions/Tabs_13441260253443934` | FILE | 1,629 |
| 302 | `browser_profile/Default/Sessions/Tabs_13441260255090647` | FILE | 2,418 |
| 303 | `browser_profile/Default/Shared Dictionary/cache/index` | FILE | 24 |
| 304 | `browser_profile/Default/Shared Dictionary/cache/index-dir/the-real-index` | FILE | 48 |
| 305 | `browser_profile/Default/Shared Dictionary/db` | FILE | 45,056 |
| 306 | `browser_profile/Default/Shared Dictionary/db-journal` | FILE | 0 |
| 307 | `browser_profile/Default/shared_proto_db/CURRENT` | FILE | 16 |
| 308 | `browser_profile/Default/shared_proto_db/LOCK` | FILE | 0 |
| 309 | `browser_profile/Default/shared_proto_db/LOG` | FILE | 334 |
| 310 | `browser_profile/Default/shared_proto_db/LOG.old` | FILE | 334 |
| 311 | `browser_profile/Default/shared_proto_db/MANIFEST-000001` | FILE | 41 |
| 312 | `browser_profile/Default/shared_proto_db/metadata/CURRENT` | FILE | 16 |
| 313 | `browser_profile/Default/shared_proto_db/metadata/LOCK` | FILE | 0 |
| 314 | `browser_profile/Default/shared_proto_db/metadata/LOG` | FILE | 352 |
| 315 | `browser_profile/Default/shared_proto_db/metadata/LOG.old` | FILE | 352 |
| 316 | `browser_profile/Default/shared_proto_db/metadata/MANIFEST-000001` | FILE | 41 |
| 317 | `browser_profile/Default/Shortcuts` | FILE | 20,480 |
| 318 | `browser_profile/Default/Shortcuts-journal` | FILE | 0 |
| 319 | `browser_profile/Default/Site Characteristics Database/CURRENT` | FILE | 16 |
| 320 | `browser_profile/Default/Site Characteristics Database/LOCK` | FILE | 0 |
| 321 | `browser_profile/Default/Site Characteristics Database/LOG` | FILE | 362 |
| 322 | `browser_profile/Default/Site Characteristics Database/LOG.old` | FILE | 362 |
| 323 | `browser_profile/Default/Site Characteristics Database/MANIFEST-000001` | FILE | 41 |
| 324 | `browser_profile/Default/Sync Data/LevelDB/CURRENT` | FILE | 16 |
| 325 | `browser_profile/Default/Sync Data/LevelDB/LOCK` | FILE | 0 |
| 326 | `browser_profile/Default/Sync Data/LevelDB/LOG` | FILE | 338 |
| 327 | `browser_profile/Default/Sync Data/LevelDB/LOG.old` | FILE | 338 |
| 328 | `browser_profile/Default/Sync Data/LevelDB/MANIFEST-000001` | FILE | 41 |
| 329 | `browser_profile/Default/Top Sites` | FILE | 20,480 |
| 330 | `browser_profile/Default/Top Sites-journal` | FILE | 0 |
| 331 | `browser_profile/Default/Web Data` | FILE | 161,792 |
| 332 | `browser_profile/Default/Web Data-journal` | FILE | 0 |
| 333 | `browser_profile/extensions_crx_cache/metadata.json` | FILE | 13 |
| 334 | `browser_profile/GPUPersistentCache/DawnGraphiteCache/OPGLFRXKMHA46JCNF32VD6PHOKW5UHZA/cache.db` | FILE | 0 |
| 335 | `browser_profile/GPUPersistentCache/DawnGraphiteCache/OPGLFRXKMHA46JCNF32VD6PHOKW5UHZA/cache.db-wal` | FILE | 0 |
| 336 | `browser_profile/GPUPersistentCache/DawnGraphiteCache/OPGLFRXKMHA46JCNF32VD6PHOKW5UHZA/cache.journal` | FILE | 0 |
| 337 | `browser_profile/GrShaderCache/data_0` | FILE | 45,056 |
| 338 | `browser_profile/GrShaderCache/data_1` | FILE | 270,336 |
| 339 | `browser_profile/GrShaderCache/data_2` | FILE | 8,192 |
| 340 | `browser_profile/GrShaderCache/data_3` | FILE | 4,202,496 |
| 341 | `browser_profile/GrShaderCache/f_000001` | FILE | 16,792 |
| 342 | `browser_profile/GrShaderCache/index` | FILE | 262,512 |
| 343 | `browser_profile/Last Browser` | FILE | 168 |
| 344 | `browser_profile/Last Version` | FILE | 13 |
| 345 | `browser_profile/Local State` | FILE | 4,233 |
| 346 | `browser_profile/segmentation_platform/ukm_db` | FILE | 49,152 |
| 347 | `browser_profile/ShaderCache/data_0` | FILE | 8,192 |
| 348 | `browser_profile/ShaderCache/data_1` | FILE | 270,336 |
| 349 | `browser_profile/ShaderCache/data_2` | FILE | 8,192 |
| 350 | `browser_profile/ShaderCache/data_3` | FILE | 8,192 |
| 351 | `browser_profile/ShaderCache/index` | FILE | 262,512 |
| 352 | `browser_profile/Variations` | FILE | 85 |

## Lampiran B — `git status --short` baseline sebelum laporan ini dibuat (138 baris)

```text
 M tests/test_logger_security.py
?? .opencode/
?? 0
?? Apply_AI_QA_U5.bat
?? Apply_AI_QA_U5_PS7_Fix.bat
?? Apply_AI_QA_U5_PS7_Fix_v2.bat
?? Collect_AI_QA_U5_Source.bat
?? FINAL_M3_SUMMARY.md
?? FINAL_SUMMARY.txt
?? FINAL_SUMMARY_ALL.md
?? FINAL_SUMMARY_ALL_PHASES.md
?? FINAL_SUMMARY_P9_3_TO_M3_2_S1.md
?? FINAL_SUMMARY_P9_3_TO_M3_2_S1_R5.md
?? FINAL_SUMMARY_P9_3_TO_M3_2_S1_R6.md
?? FINAL_SUMMARY_P9_3_TO_M3_2_S1_R7.md
?? FINAL_SUMMARY_P9_3_TO_R3.md
?? FINAL_SUMMARY_P9_3_TO_R4_1.md
?? FINAL_SUMMARY_P9_3_TO_R4_2.md
?? FINAL_SUMMARY_P9_3_TO_R4_3.md
?? FINAL_SUMMARY_P9_3_TO_R4_4.md
?? M3_2_S1_R4_3_VENV_GREENLET_DIAGNOSTICS.txt
?? M3_2_S1_SUMMARY.md
?? backup_test.py
?? browser_profile/
?? browser_profile_protected/
?? core/ai_provider.py.bak
?? core/ai_provider_backup.py
?? core/ai_scenario_generator_backup.py
?? core/data_paths.py.bak
?? core/evidence_manager.py.bak
?? core/evidence_manager.py.pre_20g_r2_20261209_154258.bak
?? core/evidence_viewer.py.bak
?? core/findings_backup.py
?? core/logger.py.bak
?? core/project_manager.py.bak
?? core/project_manager.py.pre_20e_r2_20261209_155416.bak
?? core/test_run_manager_backup.py
?? docs/AI_QA_Assistant_CHECKPOINT_19C_BL02_EXECUTION_REPORT_20261209.md
?? docs/AI_QA_Assistant_CHECKPOINT_19C_BL02_FINAL_VERIFICATION_20261209.md
?? docs/AI_QA_Assistant_CHECKPOINT_19C_BL02_REMEDIATION_20261209.md
?? docs/AI_QA_Assistant_CHECKPOINT_19C_BL02_VERIFICATION_20261209.md
?? docs/AI_QA_Assistant_CHECKPOINT_20A_BL03_INSPECTION_20261209.md
?? docs/AI_QA_Assistant_CHECKPOINT_20B_BL03_DESIGN_20261209.md
?? docs/AI_QA_Assistant_CHECKPOINT_20C_BL03_FOUNDATION_20261209.md
?? docs/AI_QA_Assistant_CHECKPOINT_20D_BL03_DOWNSTREAM_INTEGRATION_20261209.md
?? docs/AI_QA_Assistant_CHECKPOINT_20E_BL03_PROJECT_MANAGER_ISOLATION_20261209.md
?? docs/AI_QA_Assistant_CHECKPOINT_20F_BL03_LOGGER_ISOLATION_20261209.md
?? docs/AI_QA_Assistant_CHECKPOINT_20G_BL03_EVIDENCE_ISOLATION_20261209.md
?? docs/AI_QA_Assistant_CHECKPOINT_20G_RECOVERY_INSPECTION_20261209.md
?? docs/AI_QA_Assistant_CHECKPOINT_Diskusi_Prioritas_20261210.md
?? docs/AI_QA_Assistant_CHECKPOINT_F1_Test_Logger_Security_DataRoot_Isolation_20261210.md
?? docs/AI_QA_Assistant_CHECKPOINT_F1_Test_Logger_Security_DataRoot_Isolation_20261210.md.pre_backup_20261210_095310.bak
?? docs/AI_QA_Assistant_CHECKPOINT_GIT_HANDOFF_20261209.md
?? docs/AI_QA_Assistant_CHECKPOINT_GIT_UNTRACKED_AUDIT_20261210.md
?? docs/AI_QA_Assistant_CHECKPOINT_K_Analysis_2026-11-29.zip
?? docs/AI_QA_Assistant_FULL_SOURCE_AUDIT_20261204.zip
?? docs/AI_QA_Assistant_GIT_SYNC_2026-12-08_INVENTORY.md
?? docs/AI_QA_Assistant_GIT_SYNC_2026-12-08_OFFICE_TO_HOME.md
?? docs/AI_QA_Assistant_P9_3_COMPLETE_EXECUTION_TRACE.txt
?? docs/APPLICATION_READINESS_PREFLIGHT_20261204.md
?? docs/CHECKPOINT_12A_ACTUAL_OFFICE_VERIFICATION_20261207.md
?? docs/CHECKPOINT_13_DEVELOPMENT_READINESS_20261207.md
?? docs/CHECKPOINT_14A_RESPONSE_AWARE_IMAGE_CLASSIFICATION_20261207.md
?? docs/CHECKPOINT_14B_PLAYGROUND_BACKLOG_HARDENING_20261207.md
?? docs/CHECKPOINT_14C_LOCAL_END_TO_END_DEMO_20261207.md
?? docs/DEMO_GUIDE.md
?? docs/DEMO_READINESS_CHECKLIST.md
?? docs/DEMO_TROUBLESHOOTING.md
?? docs/DEVELOPMENT_BACKLOG.md
?? docs/ENVIRONMENT_OFFICE_LAPTOP.md
?? docs/GITHUB_BACKUP_20261204.md
?? docs/ISOLATED_RUNTIME_VALIDATION_20261204.md
?? docs/LOCAL_CHANGE_AUDIT_20261204.md
?? docs/M3_2_S1_E2E_results.json
?? docs/M3_2_S1_LOCAL_E2E.zip
?? docs/M3_2_S1_R10_APPROVAL_PERSISTENCE_VERIFICATION.zip
?? docs/M3_2_S1_R11_EXECUTION_CONSTRAINT_AUDIT.zip
?? docs/M3_2_S1_R12_TEST_RUNNER_SAFETY_REVIEW.zip
?? docs/M3_2_S1_R13_1_EXPLICIT_AUTHORIZATION.zip
?? docs/M3_2_S1_R13_2_DOC_GENERATOR_TEST.zip
?? docs/M3_2_S1_R13_3_EXECUTION_EVIDENCE_VERIFICATION.zip
?? docs/M3_2_S1_R13_ISOLATED_TEST_VERIFICATION.zip
?? docs/M3_2_S1_R14_INTEGRATED_WORKFLOW_AUDIT.zip
?? docs/M3_2_S1_R15_M4_IMPLEMENTATION.zip
?? docs/M3_2_S1_R15_M4_REVISION.zip
?? docs/M3_2_S1_R15_M4_REVISION_FINAL.zip
?? docs/M3_2_S1_R1_ENVIRONMENT_PREFLIGHT.zip
?? docs/M3_2_S1_R2_RECOVERY.zip
?? docs/M3_2_S1_R3_PLAYGROUND_BROWSER.zip
?? docs/M3_2_S1_R4_1_BROWSER_EVIDENCE.json
?? docs/M3_2_S1_R4_1_BROWSER_EVIDENCE.zip
?? docs/M3_2_S1_R4_2_GREENLET_DIAGNOSIS.zip
?? docs/M3_2_S1_R4_3_VENV_GREENLET_DIAGNOSIS.zip
?? docs/M3_2_S1_R4_4_1_PACKAGE_CORRECTION.zip
?? docs/M3_2_S1_R4_4_LOCAL_BROWSER_SMOKE_TEST.zip
?? docs/M3_2_S1_R4_BROWSER_EVIDENCE.zip
?? docs/M3_2_S1_R5_API_AVAILABILITY_AUDIT.zip
?? docs/M3_2_S1_R6_API_CONTRACT_AUDIT.zip
?? docs/M3_2_S1_R7_APPROVAL_VERIFICATION.zip
?? docs/M3_2_S1_R8_APPROVAL_WORKFLOW_DESIGN.zip
?? docs/M3_2_S1_R9_APPROVAL_API_VERIFICATION.zip
?? docs/M3_2_S1_UAT_WEB_E2E.zip
?? docs/M4_Implementation_Audit_20261204.zip
?? docs/M4_Independent_Runtime_Verification_20261204.json
?? docs/M4_Independent_Runtime_Verification_20261204_SHA256.txt
?? docs/POST_MIGRATION_SAFETY_AUDIT_20261204.md
?? docs/capture_browser_evidence.py
?? docs/demo_samples/
?? docs/extra_m4_modules.zip
?? docs/opencode/CHECKPOINT_15A_FINAL_DEMO_REHEARSAL_20261207.md
?? docs/opencode/CHECKPOINT_15B_INTERACTIVE_MENU_DEMO_20261207.md
?? docs/opencode/CHECKPOINT_15C_MENU13_AUDIT_FIX_20261207.md
?? docs/opencode/CHECKPOINT_15D_MENU13_REGRESSION_TESTS_20261207.md
?? docs/opencode/CHECKPOINT_15E_SCENARIO_ENHANCEMENT_TRUNCATION_FIX_20261207.md
?? docs/opencode/CHECKPOINT_15F_DEMO_READINESS_AUDIT_20261207.md
?? docs/opencode/CHECKPOINT_15G_FINAL_DEMO_DRY_RUN_20261207.md
?? docs/opencode/CHECKPOINT_15_DEMO_READINESS_20261207.md
?? docs/opencode/CHECKPOINT_GIT_FINAL_AUDIT_COMMIT_PUSH_20261207.md
?? docs/opencode/OFFICE_SYNC_01_REPOSITORY_AUDIT_20261208.md
?? docs/smoke_test.png
?? docs/smoke_test_diagnostics.txt
?? docs/smoke_test_results.json
?? docs/test_summary_20261204.json
?? docs/test_summary_20261204_final.json
?? exports/
?? git_untracked.txt
?? orientation_report.md
?? run_tests.bat
?? test_output.txt
?? tests/test_demo_integration_checkpoint4.py.pre_20e_r3_20261209_162540.bak
?? tests/test_demo_output_quality.py.pre_20e_r3_20261209_162540.bak
?? tests/test_document_generator.py.fixed
?? tests/test_logger_security.py.pre_p2a_f1_20261210_093544.bak
?? tests/test_manual_browser_session.py
?? tests/test_manual_browser_session.py.backup
?? tests/test_manual_browser_session.py.bak
?? tests/test_test_execution_engine.py.pre_p2a_20261209_171759.bak
?? verify_impl.py
```

## Lampiran C — Perintah verifikasi dan exit code

| Perintah | Exit | Ringkasan |
|---|---:|---|
| `git status --short` | 0 | 138 baris (sebelum laporan) |
| `git status --porcelain=v1 -uall` | 0 | 491 baris (490 file untracked + 1 modified) |
| `git ls-files` | 0 | 370 file tracked |
| `git ls-files -u` | 0 | Tidak ada konflik |
| `git diff --cached --name-status` | 0 | Tidak ada staged change |
| `git rev-parse HEAD` | 0 | `c196a26d3c94a492785f4be7915d44d4422c87f4` |
| `git rev-parse origin/master` | 0 | `c196a26d3c94a492785f4be7915d44d4422c87f4` |
| `git rev-list --left-right --count HEAD...@{u}` | 0 | `0	0` |
| `git check-ignore` probe | 0/1 | Lihat §6 |
| `Test-Path $env:AI_QA_DATA_DIR` | 0 | `False` |
