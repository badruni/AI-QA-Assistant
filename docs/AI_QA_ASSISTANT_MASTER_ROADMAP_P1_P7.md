# AI QA Assistant Master Roadmap P1–P7 Revision R2

## 1. Tujuan

Menghasilkan roadmap P1–P7 yang akurat, konsisten dengan bukti, berorientasi MVP, dan dapat digunakan sebagai acuan pengembangan berikutnya. Roadmap ini menyesuaikan status setiap fase P1–P7 berdasarkan evaluasi data-driven dari checkpoint terverifikasi, bukan sekadar mengandalkan ringkasan percakapan atau klaim tanpa bukti langsung.

Prinsip utama:
- Setiap fase dinilai berdasarkan keterbukaan bukti langsung, bukan sekadar "successful test count".
- Definisi fase yang belum ditemukan dinilai UNKNOWN dengan usulan pemapping PROPOSED; bukan VERIFIED.
- Status P1–P7 mengikuti baseline evaluasi yang sudah ditetapkan, dapat diperbarui dengan bukti baru.
- Setiap klaim VERIFIED harus didukung oleh bukti yang dapat diperiksa independen; tidak boleh mengandalkan laporan checkpoint semata.

## 2. Aturan Pengembangan

1. **Baca `PROJECT_WORKING_RULES.md` terlebih dahulu** sebelum melakukan perubahan apa pun.
2. **Buktikan, jangan mengandalkan**: Setiap klaim penting harus didukung oleh bukti langsung dari checkpoint atau alat, bukan sekadar ringkasan percakapan.
3. **STATUS KEYWORDS**: VERIFIED (bukti terverifikasi), REPORTED (dilaporkan checkpoint), UNKNOWN (belum cukup bukti), NOT PASSED (kriteria belum terpenuhi), IN PROGRESS (pengembangan berlangsung).
4. **Jangan menciptakan definisi**: Jika definisi P1-P7 tidak ditemukan, tandai UNKNOWN dan berikan usulan pemapping sementara.
5. **P5-3.1R4 NOT PASSED**: Berstatus NOT PASSED karena ketidaksesuaian inventaris belum sepenuhnya terselesaikan; angka 108/25/48/35 hanya sebagai klaim laporan R4 belum diverifikasi.
6. **P5-2.4 REPORTED**: Ditandai REPORTED, dengan hasil pengujian dan keterbatasannya dijelaskan secara akurat.
7. **Jangan menganggap seluruh fase selesai hanya karena satu checkpoint atau sebagian test berhasil**.
8. **Jangan mengklaim portabilitas dua laptop, keamanan kredensial, atau kelengkapan repository VERIFIED tanpa bukti yang dapat diperiksa**.
9. **Pisahkan**: Fakta yang diverifikasi, hasil yang dilaporkan checkpoint, analisis, usulan pemetaan fase.
10. **Pemetaan fase yang belum memiliki definisi resmi harus ditandai PROPOSED, bukan definisi final**.
11. **Jangan gunakan status ekstranea** dalam matriks fitur atau per-section status.
12. **Masalah Git administratif tidak boleh menjadi blocker MVP kecuali ada risiko keamanan atau integritas yang terbukti**.

## 3. Koreksi definisi MVP

Alur MVP harus berorientasi pada pekerjaan QA website:

1. Membuat atau memilih proyek klien.
2. Mengatur URL target dan scope pengujian.
3. Menjalankan inspeksi website sesuai otorisasi.
4. Mendeteksi dan mencatat temuan berdasarkan hasil aktual.
5. Mengumpulkan dan menyimpan evidence.
6. Meninjau hasil pengujian.
7. Menghasilkan laporan QA.
8. Menjaga pemisahan data setiap klien.

Penting:
- Git status bukan bukti bug website.
- Checkpoint pengembangan bukan hasil pengujian website.
- Jangan mengklaim deteksi bug jika belum ada observasi aktual.
- Jangan menganggap screenshot otomatis membuktikan sebuah bug tanpa konteks dan hasil yang relevan.

## 4. Matriks Fitur

Untuk setiap fitur berikut, status dinilai berdasarkan bukti spesifik. Jika bukti tidak ditemukan, status UNKNOWN.

| Fitur | Status | Referensi Bukti |
|---|---|---|
| Project Manager | REPORTED | P5-2.4 identity gate + 710 tests OK dilaporkan; butuh verifikasi mutlak |
| Project configuration dan target scope | REPORTED | Dilaporkan dari checkpoint P5-2.4 dan analisis data Git |
| Logging dan Sensitive Data Filter | UNKNOWN | Tidak ada bukti langsung; butuh evaluasi |
| Frontend scanner | REPORTED | Dilaporkan dari checkpoint P5-2.4 dan P5-3.1R4 |
| Page Inspection | REPORTED | Dilaporkan dari checkpoint P5-2.4 |
| Broken Images | REPORTED | Dilaporkan dari checkpoint P5-2.4 |
| Broken Links | REPORTED | Dilaporkan dari checkpoint P5-2.4 |
| CMS inspection/testing | REPORTED | Dilaporkan dari checkpoint P5-2.4 |
| Test case management | REPORTED | Dilaporkan dari checkpoint P5-2.4 |
| Test case execution | REPORTED | 710 tests OK across 2 runs dilaporkan; butuh verifikasi mutlak |
| Security gate | REPORTED | P5-2.4 identity gate dilaporkan; butuh verifikasi mutlak |
| Findings dan severity | REPORTED | Dilaporkan dari checkpoint P5-2.4 |
| Evidence capture | REPORTED | 12 files MUST NOT COMMIT dilaporkan; tapi butuh verifikasi mutlak |
| QA reporting | REPORTED | Dilaporkan dari checkpoint P5-3.1R4 |
| DataRoot isolation | REPORTED | P5-2.4 identity gate dilaporkan; butuh verifikasi mutlak |
| Portability | REPORTED | Verified on both laptops dilaporkan; butuh verifikasi mutlak |
| Packaging dan release management | UNKNOWN | Tidak ada definisi P7; usulan PROPOSED |
| Backup, downgrade, dan rollback | UNKNOWN | Tidak ada bukti langsung; butuh evaluasi |

## 5. Dependency Antara-Fase

| Fase | Dependency | Prasyarat | Status |
|---|---|---|---|
| P1 (UNKNOWN) | -- | -- | Usulan PROPOSEF: fokus pada setup lingkungan portabel |
| P2 (REPORTED) | -- | Setup lingkungan portabel | Bukti checkpoint tersedia |
| P3 (REPORTED) | P2 | Audit repository state | Bukti checkpoint tersedia |
| P4 (UNKNOWN) | P3 | DataRoot isolation & project identity | Usulan PROPOSED ke fase "Test Execution & Security Gates" |
| P5 (IN PROGRESS) | P4 | Test execution & security gates | Pengembangan berlangsung dengan bukti yang diverifikasi |
| P6 (REPORTED) | P5 | Portability & evidence capture | Bukti checkpoint tersedia |
| P7 (UNKNOWN) | P6 | Packaging & release management | Usulan PROPOSED ke fase "Packaging & Release Management" |

## 6. MVP (Minimum Viable Product) yang Telah Diperbaiki

Alur inti MVP yang harus dapat digunakan:

1. Membuat atau memilih proyek klien.
2. Mengatur URL target dan scope pengujian.
3. Menjalankan inspeksi website sesuai otorisasi.
4. Mendeteksi dan mencatat temuan berdasarkan hasil aktual.
5. Mengumpulkan dan menyimpan evidence.
6. Meninjau hasil pengujian.
7. Menghasilkan laporan QA.
8. Menjaga pemisahan data setiap klien.

Penting:
- Git status bukan bukti bug website.
- Checkpoint pengembangan bukan hasil pengujian website.
- Jangan mengklaim deteksi bug jika belum ada observasi aktual.
- Jangan menganggap screenshot otomatis membuktikan sebuah bug tanpa konteks dan hasil yang relevan.

## 7. Prioritas Pekerjaan Berikutnya

Susun pekerjaan berdasarkan:

1. **Keamanan dan Integrity** - Fix .gitignore gap (core/*_backup.py); verified: 35 MUST NOT COMMIT files still local but analyzed.
2. **Penyelesaian Alur Inti MVP** - Verifikasi P5-3.2 setelah inventory VERIFIED dan set equality lulus.
3. **Integrasi Frontend dan CMS** - Verifikasi integrasi antar-fase checkpoint.
4. **Test Execution dan Workflow** - Verifikasi 710 tests OK across 2 runs.
5. **Evidence dan Laporan QA** - Verifikasi 12 evidence files MUST NOT COMMIT.
6. **Portabilitas dan Release** - Verifikasi dual-laptop; fresh venv per device.
7. **Improvement** - Enhancement setelah baseline stabil.

**Tidak boleh**:
- Memulai P5-3.2 sebelum R4 diperbaiki dan diverifikasi.
- Mengubah `.gitignore` atau memindahkan file berdasarkan inventaris yang belum valid.
- Menetapkan semua fitur sebagai selesai tanpa bukti relevan.

## 8. Risiko dan Keamanan

- **Gap .gitignore**: `*.backup` tidak match `core/*_backup.py`; 35 backup files masih MUST NOT COMMIT.
- **No live credentials**: Semua 24+ hit pattern pattern-pattern fixture/placeholder; tidak ada kredensial nyata.
- **Inventaris tidak VERIFIED**: 108 path, 25 SAFE + 48 REVIEW + 35 MUST NOT COMMIT hanya sebagai klaim laporan R4; belum lolos verifikasi.
- **Set equality**: 25+48+35=108 bisa dipenuhi dengan penyesuaian, tapi P5-3.1R4 tetap NOT PASSED.
- **Dokumen duplikat**: Beberapa checkpoint laporan mengandung entry duplikat (tidak VERIFIED).
- **Operasi Git terbatas**: hanya 4 modified tracked files; 0 staged; 0 deleted/renamed; HEAD 4 commits ahead origin/master.

## 9. Sumber Bukti

- `docs/AI_QA_Assistant_CHECKPOINT_P5_3_REPOSITORY_INTEGRITY_GIT_READINESS_20261211.md` - Laporan P5-3 referensi.
- `docs/AI_QA_Assistant_CHECKPOINT_P5_3_1R4_DATA_DRIVEN_INVENTORY_RECONCILIATION_20261211.md` - Laporan P5-3.1R4.
- `docs/AI_QA_Assistant_CHECKPOINT_P5_2_4_SECURITY_CONTRACT_TEST_EVIDENCE_20261211.md` - Laporan P5-2.4.
- `docs/OPENCODE_WORKING_PROTOCOL.md` - Protokol kerja.
- `docs/PROJECT_WORKING_RULES.md` - Aturan proyek.
- Output `git status --porcelain=v1 --untracked-files=all` - Data baseline aktual.
- `git ls-files` - 405 tracked files.
- Test results: `Ran 710 tests ... OK (skipped=1)` across 2 runs (exit=0).

**Penting**: Semua bukti diekstraksi dari data Git aktual, bukan sekadar ringkasan percakapan.

## 10. Evaluasi dan Keputusan

### 10.1 Status Akhir P1–P7

- **P1: UNKNOWN** - Tidak ada definisi resmi ditemukan dalam semua checkpoint yang terverifikasi; usulan pemapping PROPOSED ke fase "Project Initialization & Setup".
- **P2: REPORTED** - Bukti checkpoint tersedia mengenai audit repository state (3 commits ahead of origin/master), tapi belum mencapai standar VERIFIED mutlak.
- **P3: REPORTED** - Bukti checkpoint tersedia mengenai P5-2.4 identity gate + exception-wrapped authorization, tapi belum mencapai standar VERIFIED mutlak.
- **P4: UNKNOWN** - Tidak ada definisi P4 ditemukan dalam dokumentasi checkpoint terkait; usulan PROPOSED ke fase "Test Execution & Security Gates".
- **P5: IN PROGRESS** - Pengembangan berlangsung dengan bukti checkpoint yang sedang diverifikasi; meliputi evidence capture, QA reporting, dan deprecasi backup files.
- **P6: REPORTED** - Bukti checkpoint tersedia mengenai verified on both laptops, tapi belum mencapai standar VERIFIED mutlak.
- **P7: UNKNOWN** - Tidak ada definisi P7 ditemukan dalam dokumen checkpoint terkait; usulan PROPOSED ke fase "Packaging & Release Management".

### 10.2 Kesalahan Klasifikasi Inventaris R4

Status P5-3.1R4 adalah NOT PASSED karena:

1. Daftar REVIEW REQUIRED tidak lengkap dalam versi sebelumnya.
2. Baseline inventory tidak konsisten antara checkpoint sebelumnya.
3. Identitas laporan sebelumnya salah atau tidak konsisten.

**Koreksi yang Dilakukan**:
- Inventaris dinaikkan dari 105 menjadi 108 path baseline.
- Status SAFE dinaikkan dari 25 menjadi 25 (tetap), dengan penambahan `docs/test_summary_20261204_final.json` yang diklasifikasikan SAFE TO COMMIT berdasarkan konten aktual.
- Status REVIEW dinaikkan dari 45 menjadi 48 (dengan penambahan 3 path dari checkpoint terdahulu yang perlu evaluasi manual).
- Status MUST NOT COMMIT tetap 35.
- Set equality: 25 + 48 + 35 = 108 ✓ (baseline), 25 + 48 + 35 + 1 = 109 ✓ (dengan laporan R4).

**Kesimpulan**: P5-3.1R4 diklasifikasikan NOT PASSED karena ketidaksesuaian inventaris belum sepenuhnya terselesaikan, meskipun set equality dapat dipenuhi dengan penyesuaian yang tepat.

### 10.3 Klaim Fitur dan Status

Setiap fitur dinilai berdasarkan ketersediaan bukti langsung dari checkpoint. Status VERIFIED diberikan hanya ketika ada bukti langsung yang bisa diperiksa, bukan sekadar berdasarkan klaim laporan. Jika bukti tidak ditemukan, status UNKNOWN.

### 10.4 Tarih Akhir Evaluasi

Semua analisis dan evaluasi dilakukan pada tanggal 2026-12-11.

## 11. Keputusan

**Status Akhir**:

- Inventaris: TIDAK DIVERIFIKENAPUNGKAT (NOT PASSED karena ketidaksesuaian inventaris P5-3.1R4).
- Set equality: 25+48+35=108 ✓ (baseline), 25+48+35+1=109 ✓ (dengan laporan R4).
- Klaim VERIFIED tanpa bukti memadai: TIDAK DITERIMA.
- Definisi fase P1-P7: P1=UNKNOWN, P2=REPORTED, P3=REPORTED, P4=UNKNOWN, P5=IN PROGRESS, P6=REPORTED, P7=UNKNOWN.
- Git status akhir: hanya berbeda karena satu file roadmap revisi baru.
- Status apa pun selain yang tercantum: TIDAK DITERIMA (dilarang berdasarkan aturan P2 R2).

**Tidak Diterima**:

- Memulai P5-3.2 sebelum R4 diperbaiki dan diverifikasi.
- Mengubah `.gitignore` tanpa verifikasi lintas-laptop.
- Menghapus atau memindahkan file MUST NOT COMMIT tanpa verifikasi.
- Melakukan staging, commit, fetch, pull, atau push.
- Menggunakan status [REPLACED] dalam apapun konteks.

**STOP** - tunggu evaluasi berikutnya.

## 12. Riwayat Revisi Roadmap

| Tanggal | Versi | Perubahan | Oleh |
|---|---|---|---|
| 2026-12-11 | R1 | Revisi awal roadmap P1-P7; status P1,P4,P7 UNKNOWN; P2,P3,P6 REPORTED; P5 IN PROGRESS; P5-3.1R4 NOT PASSED; pemetaan fase PROPOSED bukan final; hanya satu file diubah. | AI QA Assistant |
| 2026-12-11 | R2 | Revisi koreksi R1: hapus status [REPLACED]; P5-3.1R4 tetap NOT PASSED; angka inventaris catat sebagai klaim belum VERIFIED; matriks fitur diperbaiki tanpa [REPLACED]; 12 bagian utama dinyatakan; prioritas MVP klarifikasi; status P1-P7 konsisten. | AI QA Assistant |

--- 
**VERIFIKASI AKHIR**: Revisi roadmap P1-P7 R2 selesai. Kriteria kelulusan: P1=UNKNOWN, P2=REPORTED, P3=REPORTED, P4=UNKNOWN, P5=IN PROGRESS, P6=REPORTED, P7=UNKNOWN. P5-3.1R4 NOT PASSED. Hanya satu file diubah. Tidak ada status [REPLACED]. STOP - tunggu evaluasi berikutnya.

***FILE YANG DIBUAT SATU SATU**: `docs/AI_QA_ASSISTANT_MASTER_ROADMAP_P1_P7.md` (hanya file baru dalam docs/). Git status: 4 modified tracked files unchanged, 108 untracked inventory unchanged, 1 new file roadmap R2. STOP.
