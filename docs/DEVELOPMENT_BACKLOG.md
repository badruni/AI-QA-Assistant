# DEVELOPMENT BACKLOG — AI QA Assistant

| Field | Value |
|---|---|
| Dokumen | `docs/DEVELOPMENT_BACKLOG.md` |
| Status | ACTIVE — sumber utama pekerjaan tertunda |
| Dibuat | 2026-12-07 (Checkpoint 14A) |
| Baseline | `master` / `c2f1f6d` |
| Bahasa | Indonesia |

Dokumen ini mencatat seluruh pekerjaan tertunda yang berasal dari Checkpoint 13
(`docs/opencode/CHECKPOINT_13_DEVELOPMENT_READINESS_20261207.md`), Checkpoint 14A,
dan `docs/RELEASE_READINESS_CHECKLIST.md`. Laporan checkpoint historis **tidak**
diubah; dokumen ini hanya menjadi daftar kerja yang hidup.

Status yang dipakai: `OPEN`, `IN PROGRESS`, `BLOCKED`, `VERIFIED`, `DEFERRED`.
Item hanya boleh menjadi `VERIFIED` setelah ada bukti aktual (bukan karena source
atau dokumentasi tersedia).

## Ringkasan

| ID | Item | Prioritas | Status | Checkpoint target |
|---|---|---|---|---|
| BL-01 | Playground request backlog / ECONNREFUSED hardening | Sedang | VERIFIED | 14B (selesai) |
| BL-02 | Manual browser session security verification | Tinggi | VERIFIED (batasan runtime) | 19C (selesai) |
| BL-03 | Client data isolation (`client_id`) | Tinggi | IN PROGRESS | 20A-20G, 20G-R1/R2, 20E-R2 (berlangsung) |
| BL-04 | Website User Guide content improvement | Sedang | OPEN | Setelah 14C |
| BL-05 | CMS UAT/User Guide completion (U6) | Rendah | DEFERRED TO V2 | Menunggu keputusan CMS |
| BL-06 | Evaluasi/integrasi modul AI library-only | Rendah | OPEN | Setelah core stabil |
| BL-07 | Perbaikan path `ASUS` hardcoded | Sedang | OPEN | Checkpoint dokumentasi |
| BL-08 | Sinkronisasi dokumentasi vs source (roadmap) | Sedang | OPEN | Checkpoint dokumentasi |
| BL-09 | Verifikasi fresh-clone / perangkat kedua | Sedang | BLOCKED | Butuh izin akses |
| BL-10 | Housekeeping `.gitignore` dan format file | Rendah | OPEN | Checkpoint housekeeping |
| BL-11 | Revalidasi hasil runtime yang sebelumnya REPORTED | Sedang | VERIFIED | B8 full regression |
| BL-12 | Bukti Checkpoint 11F tidak ditemukan | Rendah | OPEN | Checkpoint dokumentasi |
| BL-13 | Verifikasi skenario nyata (login, gambar rusak asli, redirect eksternal) | Sedang | BLOCKED | Butuh target berizin |
| BL-14 | Uji symlink containment pada host yang mendukung | Sedang | BLOCKED | Butuh host/privilege |
| BL-15 | Demo E2E ulang di Playground setelah hardening | Sedang | VERIFIED (14C) | 14C (selesai) |
| BL-16 | Selaraskan fixture server test lain dengan `PlaygroundServer` | Rendah | OPEN | Checkpoint housekeeping |
| BL-17 | Kecualikan `<img>` tanpa `src` dari hitungan `unverified` | Rendah | VERIFIED (15) | 15 (selesai) |

## Detail Item

### BL-01 — Playground request backlog / ECONNREFUSED hardening

- **Deskripsi:** menaikkan `request_queue_size` server `local_test_site/playground_server.py`
  (default `ThreadingHTTPServer` = 5) agar burst aset tidak menghasilkan
  `ECONNREFUSED`.
- **Alasan:** request yang di-drop membuat hasil gambar tidak dapat diverifikasi
  (kini `needs_review`, bukan `failed` palsu), tetapi demo tetap flaky.
- **Dampak:** stabilitas demo E2E lokal dan regression browser.
- **Dependensi:** tidak ada (perubahan source selesai); demo ulang bergantung pada BL-15.
- **Prioritas:** Sedang.
- **Status:** VERIFIED (Checkpoint 14B).
- **Checkpoint target:** 14B (selesai).
- **Bukti:** `local_test_site/playground_server.py` memakai `PlaygroundServer`
  dengan `request_queue_size = 64`; `tests/test_playground_server_backlog.py`
  8 test OK; audit A/B: backlog 5 → 24 request gagal (`Route.fetch: connect
  ECONNREFUSED 127.0.0.1:<port>`) pada 4/4 load, backlog 64 → 0 kegagalan.
  Laporan: `docs/opencode/CHECKPOINT_14B_PLAYGROUND_BACKLOG_HARDENING_20261207.md`.
- **Sisa pekerjaan:** demo E2E penuh tetap harus dijalankan ulang (BL-15).

### BL-02 — Manual browser session security verification

- **Deskripsi:** menambah test dan bukti runtime untuk `open_manual_browser_session`
  (menu 15): validasi authorization `frontend` + `read_only`, penolakan profil di
  dalam repository, `service_workers="block"`, dan tidak ada cookie/secret di log.
- **Alasan:** source sudah ada, tetapi 0 test dan 0 bukti runtime (NOT VERIFIED).
  *(Kondisi awal 2026-12-07; lihat pembaruan status di bawah.)*
- **Dampak:** risiko keamanan sedang; fitur menyentuh sesi/otentikasi dan profil browser.
- **Dependensi:** fixture otorisasi lokal; tidak boleh login ke situs eksternal.
- **Prioritas:** Tinggi.
- **Status:** VERIFIED (batasan: sesi browser interaktif nyata belum dijalankan;
  verifikasi pada level unit test).
- **Checkpoint target:** 19C (selesai).
- **Bukti (2026-12-09):**
  - `docs/AI_QA_Assistant_CHECKPOINT_19C_BL02_EXECUTION_REPORT_20261209.md` -
    implementasi `open_manual_browser_session()`: validasi authorization
    `frontend` + `read_only`, resolusi profil sebelum `mkdir()`, penolakan profil
    di dalam repository, `service_workers="block"`, dan sanitasi error.
  - `docs/AI_QA_Assistant_CHECKPOINT_19C_BL02_VERIFICATION_20261209.md` -
    audit kualitas 11 regression test pada 7 kelas.
  - `docs/AI_QA_Assistant_CHECKPOINT_19C_BL02_REMEDIATION_20261209.md` -
    perbaikan 6 test (mock path Playwright, resolusi `Path.cwd()`, sanitasi nilai).
  - `docs/AI_QA_Assistant_CHECKPOINT_19C_BL02_FINAL_VERIFICATION_20261209.md` -
    11/11 targeted test PASS (exit 0); full suite 684 test dilaporkan OK
    (skipped=4), 0 ERROR/0 FAIL; 6 kontrol keamanan dinyatakan VERIFIED.
    Angka full suite berasal dari laporan checkpoint dan tidak dijalankan ulang
    pada P0-1B.
- **Sisa pekerjaan:** bukti runtime dengan browser interaktif nyata (login/redirect
  eksternal) tidak termasuk verifikasi 19C; bila diperlukan, jadwalkan terpisah
  bersama BL-13 dan target berizin (target harus disetujui).

### BL-03 — Client data isolation (`client_id`)

- **Deskripsi:** menambahkan namespace `clients/<client_id>/projects/` pada DataRoot,
  termasuk desain migrasi data lama.
- **Alasan:** `client_id` = 0 kemunculan di `core/`, `modules/`, `agent.py`; isolasi
  saat ini hanya per-project dalam satu DataRoot. *(Kondisi awal 2026-12-07;
  lihat pembaruan status di bawah.)*
- **Dampak:** blocker untuk penggunaan multi-klien; bukan blocker demo single-tenant.
- **Dependensi:** desain arsitektur, backup, migrasi; menyentuh hampir semua modul
  path/report/evidence.
- **Prioritas:** Tinggi (untuk multi-klien).
- **Status:** IN PROGRESS.
- **Checkpoint target:** 20A-20G, 20G-R1/R2, 20E-R2 (2026-12-09); 20H belum dijadwalkan.
- **Bukti implementasi dan verifikasi (2026-12-09):**
  - 20A - inspeksi baseline read-only; peta risiko dan kriteria penerimaan.
  - 20B - desain namespace `clients/<client_id>/projects/`, kompatibilitas
    single-tenant, dan rencana migrasi (belum dijalankan).
  - 20C - fondasi `get_projects_dir(client_id=None)` dan `_validate_client_id()`
    di `core/data_paths.py`; 684 test dilaporkan OK.
  - 20E - parameter `client_id` pada 5 fungsi `core/project_manager.py`;
    684 test dilaporkan OK.
  - 20F - parameter `client_id` pada `core/logger.py`; status VERIFIED
    (basic functionality).
  - 20G - parameter `client_id` pada `core/evidence_manager.py` dan
    `core/evidence_viewer.py`; laporan awal masih IN PROGRESS.
  - 20G-R1 - inspeksi read-only menemukan `NameError` pada jalur legacy
    (`PROJECTS_DIR` tidak diimpor); angka test lama REPORTED/NOT VERIFIED.
  - 20G-R2 - perbaikan satu baris import; 42 test evidence OK: 9/9 fokus 20G,
    10/10 `test_evidence_manager`, 5/5 `test_evidence_viewer`,
    18/18 `test_evidence_checkpoint_s`; jalur legacy pulih.
  - 20E-R2 - Opsi A pada 5 baris `project_manager.py`; 164 test dijalankan,
    153 lulus, 1 skipped, 1 failure, 9 errors; 2 modul legacy
    (`test_demo_integration_checkpoint4`, `test_demo_output_quality`) gagal
    karena fixture evidence, bukan akibat diff 20E-R2.
- **Verifikasi yang sudah terbukti:** isolasi dua client pada level unit test
  evidence (9/9, termasuk uji silang); jalur legacy evidence dan
  `project_manager` kembali berfungsi.
- **Belum terverifikasi / sisa pekerjaan:**
  - Full suite pada kondisi kode saat ini belum dijalankan (NOT VERIFIED).
  - Dua modul legacy masih merah; baseline sebelum 20E-R2 NOT VERIFIED.
  - Mode `client_id` pada `project_manager` (mis. `create_project`) belum diuji;
    `create_project(client_id=...)` berpotensi gagal karena root klien belum
    dibuat (`mkdir` tanpa `parents=True`) - temuan laten 20E-R2.
  - Migrasi DataRoot lama ke `clients/<client_id>/` belum final dan belum dijalankan.
  - Format CRLF/final-newline `project_manager.py`/`logger.py` belum dirapikan (P-3).
  - 20H dan penutupan BL-03 belum dijadwalkan.

### BL-04 — Website User Guide content improvement

- **Deskripsi:** memperkaya isi User Guide Web yang saat ini masih kerangka.
- **Alasan:** kualitas output dokumen belum setara dengan UAT.
- **Dampak:** nilai deliverable ke pengguna.
- **Dependensi:** `modules/documentation_generator.py`, hasil Test Run.
- **Prioritas:** Sedang.
- **Status:** OPEN.
- **Checkpoint target:** setelah 14C.

### BL-05 — CMS UAT/User Guide completion (U6)

- **Deskripsi:** menyelesaikan UAT/User Guide untuk CMS sesuai desain U6. Pindahkan ke V2 (CMS QA) sesuai keputusan scope produk. V1 tidak memuat kriteria CMS.
- **Alasan:** masih kerangka; menunggu keputusan desain D8/D9/D11–D16. CMS tidak dibatalkan; implementasi dan fondasi CMS yang sudah ada tetap dipertahankan dan digunakan kembali pada V2.
- **Dampak:** cakupan produk V2, bukan alur inti web MVP V1.
- **Dependensi:** keputusan desain CMS dan target CMS berizin.
- **Prioritas:** Rendah.
- **Status:** DEFERRED TO V2.
- **Checkpoint target:** setelah keputusan CMS.

### BL-06 — Evaluasi/integrasi modul AI library-only

- **Deskripsi:** memutuskan integrasi atau pemisahan `modules/ai_integration.py`,
  `ai_finding_explainer.py`, `ai_q_report_enhancer.py`, `ai_user_guide_generator.py`.
- **Alasan:** tidak diimpor `agent.py` dan 0 test; tidak boleh diklaim sebagai fitur aplikasi.
- **Dampak:** kejelasan cakupan produk dan risiko egress data (OpenRouter opt-in).
- **Dependensi:** kebijakan AI/privasi; AI tetap opsional dan default disabled.
- **Prioritas:** Rendah.
- **Status:** OPEN.
- **Checkpoint target:** setelah core stabil.

### BL-07 — Perbaikan path `ASUS` hardcoded

- **Deskripsi:** mengganti contoh path `C:\Users\ASUS\...` pada
  `docs/PROJECT_SETUP_GUIDE.md` (5 baris) dan `docs/TESTING.md` (1 baris) dengan
  placeholder netral.
- **Alasan:** perangkat kantor memakai `C:\Users\rbz-01-pc`; contoh lama membingungkan.
- **Dampak:** portabilitas dan kejelasan operator baru.
- **Dependensi:** tidak ada.
- **Prioritas:** Sedang.
- **Status:** OPEN.
- **Checkpoint target:** checkpoint dokumentasi.
- **Catatan:** 362 kemunculan `ASUS` di `docs/` sebagian besar berada di laporan
  historis; laporan historis tidak boleh diubah.

### BL-08 — Sinkronisasi dokumentasi vs source (roadmap)

- **Deskripsi:** menyelaraskan `MASTER_PROJECT_ROADMAP_ACCEPTANCE_CRITERIA.md` dan
  `AI_QA_Assistant_CHECKPOINT_2026-12-01_ROADMAP_REBASELINE.md`: manual browser
  session sudah ada, jumlah modul `modules/` 11, UAT generator sudah memakai Test Run.
- **Alasan:** drift dokumentasi vs source.
- **Dampak:** keputusan perencanaan bisa salah basis.
- **Dependensi:** BL-07 (dokumentasi).
- **Prioritas:** Sedang.
- **Status:** OPEN.
- **Checkpoint target:** checkpoint dokumentasi.
- **Temuan tambahan (Checkpoint 15, belum diperbaiki):**
  - `docs/PORTABLE_SETUP_GUIDE.md` §"Optional external data directory" menyebut
    fallback ke lokasi legacy bila `AI_QA_DATA_DIR` tidak diset, sedangkan
    `core/data_paths.py` menghentikan aplikasi dengan `RuntimeError`. Perilaku kode
    yang diverifikasi adalah **wajib** mengeset variabel.
  - Roadmap tidak memiliki penomoran "Checkpoint 10–15", tetapi laporan 14C
    merujuk "Roadmap Checkpoint 15". Perlu keputusan pemilik dokumen: menambah
    penomoran atau mengubah rujukan.
  - Pada baseline 15, 36 file `docs/opencode/*` berstatus deleted dengan salinan
    byte-identik di `docs/`. Keadaan ini sudah ada sebelum 15 dan tidak diubah.

### BL-09 — Verifikasi fresh-clone / perangkat kedua

- **Deskripsi:** menjalankan prosedur instalasi bersih pada perangkat kedua.
- **Alasan:** belum pernah diverifikasi; release checklist "Clean installation on
  second laptop" = Not Verified.
- **Dampak:** keyakinan portabilitas rilis.
- **Dependensi:** akses perangkat kedua dan izin pengguna.
- **Prioritas:** Sedang.
- **Status:** BLOCKED.
- **Checkpoint target:** setelah izin diberikan.

### BL-10 — Housekeeping `.gitignore` dan format file

- **Deskripsi:** merapikan baris `.gitignore` yang berulang/tidak rapi
  (`/batch_scripts/...zip/test-results/` dan `/test-results/`), menghapus BOM pada
  5 file `core/` (`evidence_manager.py`, `playwright_request_guard.py`,
  `report_manager.py`, `request_safety.py`, `result_status.py`), dan menambahkan
  newline akhir pada `core/test_execution_engine.py`.
- **Alasan:** kebersihan format; BOM dan newline akhir bukan defect fungsional.
- **Dampak:** rendah; memudahkan diff dan tooling.
- **Dependensi:** harus dijadwalkan agar tidak mencampur dengan perubahan logika.
- **Prioritas:** Rendah.
- **Status:** OPEN.
- **Checkpoint target:** checkpoint housekeeping.
- **Catatan:** `core/test_execution_engine.py` sudah tidak memiliki newline akhir
  sebelum Checkpoint 14A; kondisi ini sengaja tidak diubah agar diff tetap minimal.

### BL-11 — Revalidasi hasil runtime yang sebelumnya REPORTED

- **Deskripsi:** menjalankan ulang demo lokal dan modul regresi pada build saat ini
  dengan DataRoot sementara.
- **Alasan:** hasil 4 Desember 2026 berstatus REPORTED, bukan dijalankan ulang.
- **Dampak:** memastikan klaim runtime masih berlaku setelah perubahan 14A.
- **Dependensi:** BL-01 (Playground stabil).
- **Prioritas:** Sedang.
- **Status:** VERIFIED (B8: full regression 980 tests, 0 FAIL, 0 ERROR, 3 SKIP; semua hasil REPORTED sebelumnya telah diverifikasi ulang pada build saat ini dengan temporary DataRoot)
- **Checkpoint target:** setelah 14B.

### BL-12 — Bukti Checkpoint 11F tidak ditemukan

- **Deskripsi:** mengonfirmasi atau merekonstruksi laporan
  `CHECKPOINT_11F_THREE_FOLDER_RECONCILIATION_20261207.md`.
- **Alasan:** file tidak ada di repository maupun riwayat Git.
- **Dampak:** rekonsiliasi tiga folder tidak boleh dianggap selesai.
- **Dependensi:** informasi dari pengguna.
- **Prioritas:** Rendah.
- **Status:** OPEN.
- **Checkpoint target:** checkpoint dokumentasi.

### BL-13 — Verifikasi skenario nyata (login, gambar rusak asli, redirect eksternal)

- **Deskripsi:** memverifikasi alur login nyata, gambar yang benar-benar rusak, dan
  redirect eksternal pada target berizin.
- **Alasan:** belum terverifikasi; fixture lokal tidak membuktikan perilaku situs nyata.
- **Dampak:** kesiapan operasional.
- **Dependensi:** target berizin dan persetujuan eksplisit; dilarang melewati CAPTCHA/WAF.
- **Prioritas:** Sedang.
- **Status:** BLOCKED.
- **Checkpoint target:** setelah target disetujui.

### BL-14 — Uji symlink containment pada host yang mendukung

- **Deskripsi:** menjalankan test symlink/junction pada host yang mengizinkan pembuatan symlink.
- **Alasan:** host kantor mengembalikan WinError 1314; test tidak dapat dijalankan.
- **Dampak:** bukti containment path belum lengkap.
- **Dependensi:** host/privilege yang sesuai; jangan mengubah setting keamanan host ini.
- **Prioritas:** Sedang.
- **Status:** BLOCKED.
- **Checkpoint target:** setelah host tersedia.

### BL-15 — Demo E2E ulang di Playground setelah hardening

- **Deskripsi:** menjalankan demo end-to-end penuh setelah BL-01 selesai.
- **Alasan:** demo belum dijalankan pada sesi 14A; Playground tidak listening.
- **Dampak:** bukti runtime untuk alur inti.
- **Dependensi:** BL-01 (selesai).
- **Prioritas:** Sedang.
- **Status:** VERIFIED (Checkpoint 14C, dengan catatan: langkah gambar `needs_review`
  karena `<img>` tanpa `src`, lihat BL-17).
- **Checkpoint target:** 14C (selesai).
- **Bukti:** `docs/opencode/CHECKPOINT_14C_LOCAL_END_TO_END_DEMO_20261207.md`;
  10 tahap driver PASS (project, authorization, unified inspection, report,
  scenarios, review, 2× execution, evidence, DOCX), 11/11 gambar scanner Passed,
  12/12 tautan Passed, 0 `ECONNREFUSED` pada 56 request probe, 5 evidence SHA-256
  cocok, DOCX 1.047.858 B valid.

### BL-16 — Selaraskan fixture server test lain dengan `PlaygroundServer`

- **Deskripsi:** `tests/test_qa_playground_browser_e2e.py` (dan fixture serupa) masih
  membuat `ThreadingHTTPServer` sendiri dengan backlog default 5. Pertimbangkan
  memakai `PlaygroundServer` agar seluruh fixture Playground memiliki backlog yang sama.
- **Alasan:** konsistensi; browser membuka sampai 6 koneksi per origin.
- **Dampak:** rendah; saat ini test tersebut lulus (16 test OK pada 14B).
- **Dependensi:** tidak ada.
- **Prioritas:** Rendah.
- **Status:** OPEN.
- **Checkpoint target:** checkpoint housekeeping.

### BL-17 — Kecualikan `<img>` tanpa `src` dari hitungan gambar `unverified`

- **Deskripsi:** execution engine menghitung seluruh elemen `<img>`, termasuk
  placeholder tanpa atribut `src` (mis. `#modalImage` di Playground). Elemen itu
  masuk `unverified` sehingga langkah gambar berstatus `needs_review` meski semua
  gambar nyata termuat. Scanner frontend sudah mengabaikan gambar tanpa
  `currentSrc`; engine belum.
- **Alasan:** ditemukan pada demo 14C: `images=12 ok=11 unverified=1` padahal
  scanner melaporkan 11/11 Passed dan 0 gambar rusak.
- **Dampak:** rendah; bukan `failed` palsu, tetapi menghalangi status `passed`
  pada pemeriksaan gambar.
- **Dependensi:** tidak ada.
- **Prioritas:** Rendah.
- **Status:** VERIFIED (Checkpoint 15).
- **Checkpoint target:** 15 (selesai).
- **Bukti:** Finding `FND-CP14CDEMO-20261207-0001` (INFO, confirmed);
  laporan `docs/opencode/CHECKPOINT_14C_LOCAL_END_TO_END_DEMO_20261207.md`;
  perbaikan dan verifikasi di
  `docs/opencode/CHECKPOINT_15_DEMO_READINESS_20261207.md`.
- **Perbaikan:** `_inspect_images` menyaring elemen tanpa `src`/`currentSrc`/`srcset`
  sebelum klasifikasi, menghitungnya sebagai `without_src`, dan mempertahankan
  `needs_review` bila tidak ada satu pun gambar bersumber.
- **Verifikasi:** `tests/test_test_execution_engine.py` 35 test OK (termasuk
  `T-06h`/`T-06i`); probe read-only ke Playground menghasilkan
  `images=11 ok=11 broken=0 unverified=0 pending=0 without_src=1` dan status
  langkah `passed`.
- **Sisa pekerjaan:** tidak ada.

## Catatan Pemeliharaan

1. Tambahkan item baru dengan ID berikutnya; jangan menggunakan ulang ID.
2. Ubah status hanya dengan bukti aktual yang dicatat pada laporan checkpoint.
3. Jangan mengubah laporan checkpoint historis untuk menyamakan status.
4. Bila sebuah item selesai, tulis `VERIFIED` beserta nama laporan/commit buktinya.
