# CHECKPOINT 15B — INTERACTIVE MENU DEMO VERIFICATION — 7 December 2026

| Field | Value |
|---|---|
| Date and time | 2026-12-07, 12:00–12:05 WIB (Asia/Jakarta, +07:00) |
| Phase and active task | Checkpoint 15B — verifikasi demo melalui menu interaktif |
| Repository | `C:\Users\rbz-01-pc\Projects\AI-QA-Assistant` |
| Branch / HEAD | `master` / `c2f1f6dda83cd6961f3faff557455ce89b5c7e42` |
| Machine | `RBZ-PC-0001`, Windows 10.0.19045, PowerShell 7.6.10 |
| Python | 3.14.10 (`.venv-scanner`) |
| Protocol | `docs/OPENCODE_WORKING_PROTOCOL.md` v1.1, `docs/PROJECT_WORKING_RULES.md` v1.1 |
| Related checkpoint | `docs/opencode/CHECKPOINT_15A_FINAL_DEMO_REHEARSAL_20261207.md` |
| Entry point | `agent.py` (menu CLI, 15 pilihan) |
| Target | `http://127.0.0.1:8000/` (loopback) |
| Overall status | **BLOCKED** — rehearsal menu interaktif memerlukan input operator; peta menu **ACCEPTED WITH LIMITATIONS** (3 GAP) |

---

## 1. Ringkasan Eksekutif

Checkpoint 15B dimaksudkan untuk membuktikan alur demo berjalan melalui menu
interaktif `agent.py` tanpa driver eksternal. Entry point resmi berhasil dijalankan
dengan DataRoot sementara baru dan menampilkan 15 menu sesuai dokumentasi, lalu
ditutup normal dengan pilihan `9` (Keluar). Namun harness OpenCode tidak menyediakan
terminal interaktif: setiap perintah dijalankan non-interaktif, sehingga input
operator (termasuk keputusan approval, nama reviewer, dan konfirmasi otorisasi)
tidak dapat diberikan secara nyata.

Sesuai instruksi 15B §6, rehearsal workflow **tidak dijalankan**. Satu-satunya
input yang dikirim adalah `9` pada menu utama untuk keluar; tidak ada operasi
workflow, tidak ada keputusan operator, dan tidak ada input yang dikarang. Workflow
tidak dijalankan melalui pipa input, bukan karena menu tidak tersedia, melainkan
karena meneruskan input secara otomatis akan mengarang keputusan operator dan
menyamarkan penggunaan menu. Tidak ada driver Python yang diimpor atau dipanggil.

Hasil yang dapat dinyatakan: peta menu aktual (VERIFIED dari source), preflight
(VERIFIED), entry point dan DataRoot (VERIFIED), sedangkan seluruh tahap workflow
melalui menu berstatus **NOT VERIFIED THROUGH INTERACTIVE MENU** sampai operator
menjalankannya.

Bukti kesiapan demo yang berlaku saat ini tetap 15A: workflow end-to-end sudah
dijalankan melalui modul aplikasi dengan hasil VERIFIED, termasuk BL-17, approval
enforcement, evidence SHA-256, dan DOCX. Yang belum terbukti adalah bahwa seluruh
langkah itu dapat ditempuh **hanya** dari menu.

---

## 2. Baseline dan Preflight

| Pemeriksaan | Hasil | Status |
|---|---|---|
| Host / user | `RBZ-PC-0001` / `rbz-01-pc` | VERIFIED |
| Repository | `C:\Users\rbz-01-pc\Projects\AI-QA-Assistant` | VERIFIED |
| Branch | `master` | VERIFIED |
| HEAD | `c2f1f6dda83cd6961f3faff557455ce89b5c7e42` | VERIFIED |
| Tracked modified | 3 (`core/test_execution_engine.py`, `local_test_site/playground_server.py`, `tests/test_test_execution_engine.py`) | VERIFIED |
| Staged | 0 | VERIFIED |
| Deleted tracked | 36 (`docs/opencode/*`, salinan byte-identik di `docs/`) | VERIFIED |
| Untracked | 160 | VERIFIED |
| Python | 3.14.10 | VERIFIED |
| Playwright | 1.65.1 | VERIFIED |
| `GET /` | HTTP 200, PID 2984, start 2026-12-07 10:53:57 | VERIFIED |
| Source Playground | `B40ADC402EBE96B0C7E8B8923170D77D1E1626381A3E4D14812FC6467529B8EE` | VERIFIED |
| Backlog | `request_queue_size = 64` (L21) | VERIFIED |
| BL-17 aktif | `has_srcset` + filter `src`/`srcset` + `without_src` | VERIFIED |
| Restart server | tidak dilakukan | VERIFIED |

Tidak ada stop condition preflight: Playground sehat, source sesuai, baseline sama
dengan 15/15A.

---

## 3. Peta Menu Aktual (dari `agent.py`)

Dibangun dengan membaca source (`show_menu`, `project_manager_menu`,
`manage_project_authorization`, `run_evidence_viewer`,
`run_documentation_generator`, `run_ai_scenario_menu`,
`run_test_case_review_menu`, `run_test_run_menu`, `run_frontend_homepage_scanner`,
`run_unified_qa_inspection`, `run_generic_uat_inspection`,
`run_authentication_discovery`, `run_manual_browser_session_menu`). Tidak ada menu
yang diasumsikan.

### 3.1 Menu utama (`show_menu`, agent.py:103)

| No | Menu | Fungsi sumber |
|---:|---|---|
| 1 | Periksa konfigurasi template | `check_template` |
| 2 | Tampilkan struktur proyek | `show_structure` |
| 3 | Kelola proyek klien | `project_manager_menu` |
| 4 | Jalankan Frontend QA Workflow | `run_frontend_homepage_scanner` |
| 5 | Jalankan Generic UAT Inspection | `run_generic_uat_inspection` |
| 6 | Jalankan Authentication Discovery | `run_authentication_discovery` |
| 7 | Documentation Generator | `run_documentation_generator` |
| 8 | Evidence Viewer | `run_evidence_viewer` |
| 9 | Keluar | `main` (break) |
| 10 | Unified QA Workflow | `run_unified_qa_inspection` |
| 11 | Kelola Otorisasi QA | `manage_project_authorization` |
| 12 | Test Run Manager | `run_test_run_menu` |
| 13 | AI-Assisted Scenario Generator | `run_ai_scenario_menu` |
| 14 | Review Test Cases | `run_test_case_review_menu` |
| 15 | Buka sesi browser manual | `run_manual_browser_session_menu` |

### 3.2 Submenu dan prompt

| Menu | Sub-pilihan / prompt |
|---|---|
| 3 Project Manager | 1 Buat proyek (`Project ID`, `Nama proyek/klien`, `Frontend URL`, `CMS URL`); 2 Daftar; 3 Pilih aktif (`Masukkan Project ID yang ingin diaktifkan`); 4 Detail; 5 Kembali |
| 11 Otorisasi | 1 Lihat status; 2 Buat/perbarui (`Ketik YA`, `Nama pemberi otorisasi`, `Tanggal kedaluwarsa`, `Waktu kedaluwarsa`, `Apakah administrator sudah mengonfirmasi … (y/N)`); 3 Cabut (`Ketik YA`, nama, alasan); 0 Kembali |
| 8 Evidence Viewer | 1 Daftar; 2 Detail (`Evidence ID`); 3 Buka screenshot (`Evidence ID screenshot`); 4 Verifikasi (`Evidence ID yang diverifikasi`); 5 Kembali |
| 7 Documentation | 1 Draft UAT Website; 2 Draft UAT CMS; 3 Draft User Guide Web; 4 Draft User Guide CMS; 5 Daftar/review (`Masukkan nomor dokumen`, lalu `Aksi: [1] Preview [2] Acknowledge [3] Approve [4] Export DOCX`; prompt `Nama reviewer`, `Catatan acknowledgment`, konfirmasi `y/n`); 6 Kembali |
| 12 Test Run | Tanpa submenu; langsung mengeksekusi semua case `approved` + `executable`, lalu menampilkan `HASIL TEST RUN` |
| 13 Scenario | 1 Rule-based; 2 AI-assisted; 3 Hybrid (`Pilih mode`, lalu `Aktifkan AI? (y/n)` untuk mode 2/3) |
| 14 Review Case | Daftar bernomor; `Masukkan nomor test case`; `Aksi: [1] Approve [2] Reject [3] Needs Review`; `Nama reviewer (non-sensitif)`; `Catatan`/`Alasan penolakan` |
| 4 / 10 / 5 / 6 | Tanpa submenu; dijalankan langsung setelah otorisasi valid |

---

## 4. Pemetaan 15 Operasi yang Diminta

| # | Operasi | Tersedia di menu | Letak | Status |
|---:|---|---|---|---|
| 1 | Pemilihan/pembuatan project | Ya | 3 -> 1 / 3 | VERIFIED (tersedia) |
| 2 | Konfigurasi target + authorization | Ya | 3 -> 1 (URL) + 11 -> 2 | VERIFIED (tersedia) |
| 3 | Frontend scan | Ya | 4 | VERIFIED (tersedia) |
| 4 | Page inspection | Ya | 4 / 5 / 10 | VERIFIED (tersedia) |
| 5 | Link inspection | Ya (menyatu) | 4 (scanner) | VERIFIED (tersedia, tanpa menu terpisah) |
| 6 | Image inspection | Ya (menyatu) | 4 (scanner) | VERIFIED (tersedia, tanpa menu terpisah) |
| 7 | Request inspection | **Tidak** | hanya internal (rate limit/403), output `Penghentian` | **GAP** |
| 8 | Finding review | **Tidak** | hanya tampilan read-only pada menu 5 | **GAP** |
| 9 | Test scenario generation | Ya | 13 -> 1 | VERIFIED (tersedia) |
| 10 | Human approval | Ya | 14 | VERIFIED (tersedia) |
| 11 | Test execution | Ya | 12 | VERIFIED (tersedia) |
| 12 | Evidence viewer | Ya | 8 -> 1 / 2 | VERIFIED (tersedia) |
| 13 | Evidence verification | Ya | 8 -> 4 | VERIFIED (tersedia) |
| 14 | QA report generation | Ya | 7 -> 1, lalu 5 | VERIFIED (tersedia) |
| 15 | DOCX validation/opening | Sebagian | 7 -> 5 -> 4 (export), 7 -> 5 -> 1 dan 7 -> 1 -> `y` (A4 preview GUI) | **GAP** (tidak ada validasi DOCX di dalam aplikasi) |

### 4.1 Rincian GAP

| GAP | Bukti source | Dampak bagi operator demo |
|---|---|---|
| GAP-1 Request inspection tidak punya menu | `agent.py` tidak mengimpor/menampilkan kontrol rate limit atau 403; hanya `result.stopped_reason` (L559–560) | Operator tidak dapat menunjukkan pemeriksaan request secara terpisah; harus dijelaskan sebagai bagian internal scanner |
| GAP-2 Finding review tidak punya menu | `agent.py` hanya mencetak `result.findings` read-only di menu 5 (L746–772); `core/findings` tidak diimpor | Operator tidak dapat membuat/mengonfirmasi Finding dari menu; finding hanya hasil inspeksi |
| GAP-3 Tidak ada validasi DOCX di aplikasi | Menu 7 hanya draft/acknowledge/approve/export + A4 preview (`core/document_viewer.py`, butuh sesi desktop) | Validasi DOCX harus dilakukan di luar aplikasi (`python-docx`/Word); tidak boleh diklaim sebagai fitur menu |

GAP ini **tidak diperbaiki** pada checkpoint ini (sesuai instruksi) dan belum
terdaftar di `docs/DEVELOPMENT_BACKLOG.md`; pencatatannya menjadi keputusan pada
§9.

---

## 5. Entry Point dan DataRoot

| Item | Nilai |
|---|---|
| Entry point | `C:\Users\rbz-01-pc\Projects\AI-QA-Assistant\agent.py` |
| Interpreter | `.venv-scanner\Scripts\python.exe` |
| DataRoot | `C:\Users\rbz-01-pc\AppData\Local\Temp\cp15b_run_20261207_120124` |
| DataRoot bersih | `projects/` tidak ada sebelum dijalankan (VERIFIED) |
| DataRoot asli | tidak disentuh (VERIFIED) |

Uji start-up (bukan workflow): aplikasi dijalankan dengan satu input `9` (Keluar)
hanya untuk membuktikan entry point hidup dan menu tampil. Tidak ada operasi
workflow yang dieksekusi dan tidak ada keputusan operator yang dibuat.

Output aktual:

```text
================================
       AI QA ASSISTANT
================================
1. Periksa konfigurasi template
...
15. Buka sesi browser manual (authorized session reuse)

Proyek aktif: Belum dipilih

Pilih menu: AI QA Assistant ditutup.
```

Exit code `0`; DataRoot berisi hanya `logs/system_log_2026-12-07.txt` (774 B) dengan
dua entri: "Menjalankan aplikasi" dan "Menutup aplikasi". Tidak ada project,
evidence, atau dokumen yang dibuat.

---

## 6. Rehearsal Menu Interaktif — TIDAK DIJALANKAN

| Tahap instruksi | Status | Alasan |
|---|---|---|
| C. Interactive menu rehearsal | **BLOCKED** | Harness tidak menyediakan stdin interaktif; input operator (approval, reviewer, konfirmasi otorisasi) tidak dapat diberikan tanpa mengarang |
| D. Verifikasi workflow melalui menu | **NOT VERIFIED THROUGH INTERACTIVE MENU** | Bergantung pada tahap C |

Yang **tidak** dilakukan, dan mengapa:

- Tidak mengirim urutan input melalui pipa untuk melewati menu. Itu akan
  mengarang `Nama reviewer`, keputusan approve, dan konfirmasi otorisasi, serta
  menyamarkan penggunaan menu (dilarang §6 dan `PROJECT_WORKING_RULES.md` §5).
- Tidak menjalankan driver Python yang mengimpor modul aplikasi (§6).
- Tidak membuat project `DEMO-15B-1207`, tidak menjalankan scanner, tidak membuat
  test case, run, evidence, atau DOCX pada checkpoint ini.

Dengan demikian tidak ada evidence atau DOCX baru dari 15B yang dapat diverifikasi.

---

## 7. Pemeriksaan Integritas

| Pemeriksaan | Hasil | Status |
|---|---|---|
| Artefak 15A masih ada | 30 file, 6.242.541 B (bertambah 1 file log dari verifikasi UI 15A) | VERIFIED |
| `results.json` 15A | SHA-256 `9DAD7A93…64F51C` tidak berubah | VERIFIED |
| DOCX 15A | SHA-256 `C863E2C8…22AF28` tidak berubah | VERIFIED |
| 36 deleted tracked | tidak dipulihkan, tidak dipindahkan | VERIFIED |
| 160 untracked | tidak diubah selain laporan ini | VERIFIED |
| Source code | tidak diubah; hash engine tetap `FD165FEF…` | VERIFIED |
| Playground | PID 2984, HTTP 200, tidak di-restart | VERIFIED |
| Server kedua di port 8000 | tidak dijalankan | VERIFIED |
| DataRoot asli / ASUS / archive | tidak diakses | VERIFIED |
| Website eksternal | tidak diakses | VERIFIED |
| Git mutation / commit / push | tidak dilakukan | VERIFIED |

### 7.1 Git sebelum dan sesudah

| Item | Sebelum | Sesudah |
|---|---|---|
| Branch / HEAD | `master` / `c2f1f6d` | `master` / `c2f1f6d` |
| Tracked modified | 3 | 3 (file sama) |
| Staged | 0 | 0 |
| Deleted tracked | 36 | 36 |
| Untracked | 160 | 161 (+1 laporan ini) |

---

## 8. Status Kesiapan Demo

| Klaim | Status | Bukti |
|---|---|---|
| Entry point resmi dapat dijalankan dengan DataRoot sementara | VERIFIED | §5, exit 0, log 2 entri |
| Menu utama memuat 15 pilihan sesuai dokumentasi | VERIFIED | §3.1, output §5 |
| Seluruh workflow dapat ditempuh hanya dari menu | **NOT VERIFIED THROUGH INTERACTIVE MENU** | §6 |
| 12 dari 15 operasi tersedia di menu | VERIFIED (keberadaan) | §4 |
| 3 operasi tidak punya menu (request inspection, finding review, validasi DOCX) | **ACCEPTED WITH LIMITATIONS** | §4.1 |
| Workflow end-to-end berfungsi (modul aplikasi) | VERIFIED (15A) | `CHECKPOINT_15A_…md` |
| Approval enforcement, evidence SHA-256, DOCX, BL-17 | VERIFIED (15A) | laporan 15A |
| Keamanan dan baseline terjaga | VERIFIED | §2, §7 |

Status keseluruhan: **BLOCKED untuk rehearsal menu interaktif**, dengan peta menu
**ACCEPTED WITH LIMITATIONS**. Demo belum boleh diklaim "terbukti penuh melalui
menu" sampai operator menyelesaikan §10.

---

## 9. Keputusan

| ID | Status | Isi |
|---|---|---|
| D-15B-01 | CONFIRMED | Rehearsal menu interaktif dihentikan pada prompt pertama karena harness tidak interaktif (sesuai §6) |
| D-15B-02 | CONFIRMED | Tidak ada driver atau input otomatis yang dipakai untuk workflow |
| D-15B-03 | CONFIRMED | Tiga GAP menu dicatat, tidak diperbaiki |
| D-15B-04 | PENDING | Apakah GAP-1..GAP-3 dimasukkan ke `DEVELOPMENT_BACKLOG.md` sebagai item baru |
| D-15B-05 | PENDING | Operator menjalankan §10 dan mencatat hasil aktual |
| D-15B-06 | PENDING | Keputusan commit untuk 15/15A/15B |

---

## 10. Instruksi Operator (menggantikan tahap C)

Jalankan di PowerShell interaktif. Jangan mengubah source dan jangan
me-restart Playground.

Folder `cp15b_run_20261207_120124` saat ini hanya berisi log uji start-up
(`projects/` belum ada). Jika ingin DataRoot yang benar-benar baru, ganti nama
folder pada perintah di bawah dengan nama unik lain.

```powershell
Set-Location 'C:\Users\rbz-01-pc\Projects\AI-QA-Assistant'
$env:AI_QA_DATA_DIR = 'C:\Users\rbz-01-pc\AppData\Local\Temp\cp15b_run_20261207_120124'
Test-Path (Join-Path $env:AI_QA_DATA_DIR 'projects')   # harus False
(Invoke-WebRequest 'http://127.0.0.1:8000/' -UseBasicParsing -TimeoutSec 10).StatusCode
& .\.venv-scanner\Scripts\python.exe agent.py
```

Urutan menu (project `DEMO-15B-1207`, target `http://127.0.0.1:8000/`):

| Langkah | Menu | Input |
|---:|---|---|
| 1 | `3` -> `1` | `DEMO-15B-1207`, `Demo Interaktif 15B`, `http://127.0.0.1:8000/`, CMS kosong |
| 2 | `3` -> `3` | `DEMO-15B-1207` (pastikan `Proyek aktif:`) -> `5` |
| 3 | `11` -> `2` | `YA`, nama operator, tanggal besok (`DD-MM-YYYY`), `17:00`, admin `n` |
| 4 | `11` -> `1` | catat `Status: active`, scope `frontend, read_only` -> `0` |
| 5 | `10` | catat 5 status tahap dan path `unified_qa_*.json` |
| 6 | `13` -> `1` | catat 4 test case, 0 error |
| 7 | `14` | approve case 1–3 dengan reviewer non-sensitif; **tahan case 4** |
| 8 | `12` | catat `Total 3, Passed 3`; pastikan `images=11 ok=11 … without_src=1` |
| 9 | `14` | approve case 4 -> kembali |
| 10 | `12` | catat `Total 4, Passed 4`; catat Run ID |
| 11 | `8` -> `1`, lalu `4` dua kali, lalu `5` | catat `VALID (SHA-256 cocok)` untuk 2 Evidence ID |
| 12 | `7` -> `1` | catat status `NEEDS_REVIEW` dan 3 bagian unverified; preview `n` |
| 13 | `7` -> `5` | pilih dokumen -> `2` acknowledge (reviewer, catatan) -> pilih lagi -> `3` approve `y` -> pilih lagi -> `4` export -> `6` |
| 14 | `9` | keluar; catat path DOCX |

Setelah selesai, validasi read-only (boleh dijalankan tanpa menyentuh DataRoot
asli):

```powershell
$p = Join-Path $env:AI_QA_DATA_DIR 'projects\DEMO-15B-1207'
Get-ChildItem $p -Recurse -File | Measure-Object Length -Sum
$idx = Get-Content (Join-Path $p 'evidence\evidence_index.json') -Raw | ConvertFrom-Json
foreach ($e in $idx.evidence) {
  $f = Join-Path (Join-Path $p 'evidence') $e.file_path
  "$($e.evidence_id) $((Get-FileHash -LiteralPath $f -Algorithm SHA256).Hash -eq $e.sha256)"
}
```

Isi tabel hasil aktual pada laporan ini (atau laporan lanjutan) dengan angka yang
benar-benar muncul. Jangan menyalin angka 15A.

---

## 11. Yang Tidak Dilakukan

- Tidak menjalankan workflow melalui menu (BLOCKED).
- Tidak membuat project `DEMO-15B-1207` atau artefak demo baru.
- Tidak menggunakan driver Python atau input otomatis untuk workflow.
- Tidak memperbaiki GAP menu.
- Tidak mengubah source, test, server, roadmap, atau backlog.
- Tidak mengubah 36 deleted dan 160 untracked selain laporan ini.
- Tidak commit, push, atau melakukan Git mutation.
- Tidak me-restart Playground atau menjalankan server kedua.
- Tidak mengakses DataRoot asli, ASUS, archive, atau situs eksternal.

---

## 12. Keterbatasan

1. Rehearsal menu interaktif belum dijalankan; status demo melalui menu belum
   terbukti.
2. Tiga operasi tidak tersedia sebagai menu (GAP-1..GAP-3).
3. Uji start-up memakai satu input `9` (Keluar); ini bukan penggunaan workflow dan
   tidak boleh dikutip sebagai bukti langkah demo.
4. Menu 15 (sesi browser manual) dan A4 Print Preview memerlukan sesi desktop
   interaktif; tidak diuji.
5. Kesiapan demo saat ini bersandar pada bukti 15A (modul aplikasi), bukan pada
   jalur menu penuh.

---

## 13. Status Akhir

**BLOCKED** untuk tahap rehearsal menu interaktif; **ACCEPTED WITH LIMITATIONS**
untuk cakupan menu (3 GAP). Entry point, preflight, baseline, dan integritas
artefak: **VERIFIED**.

Peta menu: §3. Tahap yang berhasil: §2, §5, §7. Tahap yang belum tersedia:
GAP-1..GAP-3. Tahap yang belum dijalankan: §6 (menunggu operator §10).

Pekerjaan dihentikan di sini. Tidak ada commit/push dan tidak dilanjutkan ke audit
Git 15C. Menunggu persetujuan pengguna.
