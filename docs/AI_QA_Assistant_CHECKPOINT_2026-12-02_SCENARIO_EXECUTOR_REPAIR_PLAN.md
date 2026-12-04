# AI QA Assistant — Rancangan Perbaikan Scenario Generator → Review → Test Run

**Document ID:** AI_QA_Assistant_CHECKPOINT_2026-12-02_SCENARIO_EXECUTOR_REPAIR_PLAN
**Date:** 2 December 2026 (Asia/Jakarta)
**Type:** Technical design / repair plan (READ-ONLY)
**Protocol applied:** `docs/OPENCODE_WORKING_PROTOCOL.md` v1.1
**Basis:** `docs/AI_QA_Assistant_CHECKPOINT_2026-12-02_SCENARIO_EXECUTOR_DIAGNOSIS.md`

---

## 1. Status dan Ruang Lingkup

**Status: VERIFIED (rancangan)** — seluruh temuan keadaan saat ini didasarkan pada pembacaan source code dan artefak yang sudah ada; seluruh perilaku "sesudah" masih **desain** dan **belum diimplementasikan**.

Ruang lingkup:

- Rancangan perbaikan minimal untuk 5 masalah: `inspect` palsu, validasi page load, navigasi sebelum inspeksi, hash link & halaman tanpa form, dan approval → executable.
- Tidak termasuk: implementasi, perubahan data, menjalankan Unified QA/Test Run, perubahan dokumentasi lain, CMS, Security Assessment, n8n.

Batasan yang dipatuhi pada tahap ini: tidak ada file source/test/konfigurasi/DataRoot yang diubah; tidak ada akses website eksternal; tidak ada commit/push. Satu-satunya file yang ditulis adalah dokumen rancangan ini.

---

## 2. Keadaan Saat Ini (VERIFIED)

| # | Fakta | Bukti |
| --- | --- | --- |
| 1 | `INSPECT` hanya membaca `page.title()` lalu selalu `passed`; `target` dan `expected` diabaikan | `core/test_execution_engine.py:376-382` |
| 2 | `image_check`, `link_check`, `ui_component` tidak memiliki step `navigate` | `core/test_scenario_generator.py:229, 277, 329` |
| 3 | `expected_result` Test Case tidak pernah dibaca executor | grep `expected_result` pada `core/test_execution_engine.py` = 0 match |
| 4 | `page_load` tidak memvalidasi judul | `core/test_execution_engine.py:274-310` |
| 5 | Gate UI memakai OR, teks ekspektasi memakai AND; `forms=0` pada report | `core/test_scenario_generator.py:314, 330`; report `unified_qa_20261201T102555` |
| 6 | Review tidak mengubah `automation_status`; `update_test_case` tidak diekspos di UI | `core/test_case_model.py:599-642`; `agent.py:89` |
| 7 | Test Case executable tanpa step akan tetap `passed` (vacuous pass) | `core/test_execution_engine.py:242-245` (tidak ada cabang untuk `not executed_steps and not skipped_steps`) |
| 8 | Tidak ada test yang mengunci perilaku `INSPECT` | grep `inspect` pada `tests/test_test_execution_engine.py` dan `tests/test_test_scenario_generator.py` |
| 9 | File target memakai line ending campuran: `agent.py`, `test_execution_engine.py`, `test_scenario_generator.py` = CRLF; `test_case_model.py`, `test_run_manager.py` = LF; tanpa BOM | Pemeriksaan byte-level |

---

## 3. Keputusan Rancangan yang Diusulkan (PENDING — menunggu persetujuan)

| ID | Keputusan | Alasan | Status |
| --- | --- | --- | --- |
| D1 | `inspect` diimplementasikan per-target, bukan dihapus | Mempertahankan kontrak TestStep yang sudah ada (tanpa migrasi schema) | PENDING |
| D2 | Verifikasi HTTP tautan internal **tidak** diulang saat eksekusi; hasilnya `needs_review` | Menghindari request tambahan di luar discovery dan menghindari bypass route guard | PENDING |
| D3 | Judul halaman kosong pada `page_load` = `failed`; judul tidak terbaca (Playwright error) = `needs_review` | Ekspektasi eksplisit "judul tersedia" | PENDING |
| D4 | `ui_component` memakai AND hanya terhadap komponen yang **benar-benar ada** di discovery; `form` tidak disebut bila `forms=0` | Menghilangkan ekspektasi mustahil | PENDING |
| D5 | Promosi ke `executable` hanya boleh untuk Test Case dengan step non-kosong dan seluruh action read-only | Menjaga prinsip "AI/otomatisasi tidak mengeksekusi aksi yang mengubah state" | PENDING |
| D6 | Test Case observasi "Broken image/link" diubah menjadi `automation_status=UNSUPPORTED` | Temuan discovery bukan skenario eksekusi; mencegah promosi yang menyesatkan | PENDING |
| D7 | Regenerasi hanya me-refresh kasus `rule_based` yang belum pernah direview; kasus approved/rejected tidak disentuh | Menjaga integritas keputusan manusia | PENDING |
| D8 | Tidak menambah navigasi implisit di executor; halaman yang belum dinavigasi menghasilkan `needs_review` | Tidak ada request tersembunyi di luar langkah Test Case | PENDING |

Jika ada keputusan yang tidak disetujui, implementasi harus berhenti pada titik itu, bukan memilih alternatif secara diam-diam.

---

## 4. Rancangan Perubahan per File

### F1 — `core/test_execution_engine.py` (inti perbaikan)

**Fungsi yang berubah:** `_execute_step` (baris 267-385) dan `execute_test_case` (baris 82-259). Ditambah helper privat baru.

#### F1.1 Guard halaman belum dinavigasi

- **Sebelum:** `inspect` pada `about:blank` → `passed`.
- **Sesudah:** jika `page.url` kosong atau `about:blank` → `needs_review` dengan pesan "Halaman belum dinavigasi; langkah inspect tidak dapat dinilai.".
- Berlaku untuk **semua** target inspect, termasuk `document.title`.

#### F1.2 Guard Test Case tanpa step

- **Sebelum:** `steps=()` dan `automation_status=executable` → agregasi berakhir `passed` (tidak ada step gagal).
- **Sesudah:** jika `executed_steps` kosong dan `skipped_steps` kosong → status `needs_review`, `error_summary="Test case tidak memiliki langkah yang dapat dieksekusi."`.
- Tidak mengubah perilaku `skipped` yang sudah ada (semua step state-changing).

#### F1.3 Implementasi `inspect` per target

Normalisasi `target.strip().lower()`:

| `target` | Pemeriksaan | `passed` | `failed` | `needs_review` |
| --- | --- | --- | --- | --- |
| `document.title` | `page.title().strip()` | tidak kosong | kosong | `PlaywrightError` |
| `img` / `img[src]` | evaluasi semua `<img>`: `src`, `complete`, `naturalWidth`, `naturalHeight`, `loading` | semua `complete` dan `naturalWidth>0` | ada `complete` tetapi `naturalWidth==0` | tidak ada `<img>`; ada yang belum `complete` (lazy/belum termuat); timeout menunggu `load` |
| `a[href]` | klasifikasi setiap anchor (lihat 4.4) | semua anchor valid | ada anchor yang target `id`/`name`-nya tidak ada | ada tautan internal/eksternal/special/sensitive/kosong, atau tidak ada tautan |
| selector CSS berkoma (mis. `nav, button`) | `page.locator(sel).count()` per selector | setiap selector ≥ 1 | ada selector = 0 | selector tidak valid; target kosong |
| target lain | — | — | — | selalu `needs_review` ("target inspeksi tidak dikenal") |

Detail teknis:

- **Menunggu gambar:** sebelum evaluasi, `page.wait_for_load_state("load", timeout=min(timeout_ms, 5000))` di dalam `try/except PlaywrightError`. Tidak ada request baru yang dipicu; hanya menunggu resource yang sudah diminta halaman.
- **Evaluasi DOM** memakai `page.locator("img").evaluate_all(...)` dan `page.evaluate` dengan **argumen**, bukan interpolasi string, agar tidak ada selector/JS injection dari nilai `href`.
- **Anchor** dicek dengan `document.getElementById(id)` atau `document.getElementsByName(id)`; `href="#"` dianggap valid (anchor ke atas halaman).
- **Agregasi `a[href]`:** `failed` (anchor hilang) mengalahkan `needs_review`; `needs_review` mengalahkan `passed`.
- **Pesan hasil** memuat hitungan (mis. `images=12 ok=12 broken=0 pending=0`) agar dapat diaudit, tanpa data sensitif.

#### F1.4 Status keseluruhan

Tidak berubah (`core/test_execution_engine.py:213-226`): `blocked` > `failed` > `needs_review` > `passed`. Perubahan hanya pada nilai yang dikembalikan tiap langkah.

#### F1.5 Yang **tidak** berubah

- Tidak ada aksi state-changing yang diaktifkan.
- Tidak ada request HTTP baru dari `inspect` (DOM-only).
- Tidak ada perubahan schema `TestExecutionResult`, `TestStep`, atau run JSON.
- `assert_visible`, `assert_text`, `screenshot`, `navigate`, `wait` tidak berubah perilakunya.

---

### F2 — `core/test_scenario_generator.py`

**Fungsi yang berubah:** `_component_counts` (tetap), `_existing_keys` (diganti), `_add` (diperluas), blok 1/3/4/5 (baris 145-338), dan penanganan pasca-generate (baris 398-439).

#### F2.1 `page_load`: validasi judul

- **Sebelum:** step 1 `navigate`, step 2 `screenshot`.
- **Sesudah:** step 1 `navigate`, step 2 `inspect` target `document.title` expected "Judul halaman tersedia.", step 3 `screenshot`.
- `expected_result` tetap "Halaman merespons HTTP 2xx dan judul tersedia." dan kini benar-benar diuji.

#### F2.2 `image_check` dan `link_check`: navigasi sebelum inspeksi

- **Sebelum:** satu step `inspect` pada page `about:blank`.
- **Sesudah:** step 1 `navigate` ke `source_pages[0]` (halaman pertama hasil discovery), step 2 `inspect` (`img` atau `a[href]`).
- Jika `source_pages` kosong, kasus tidak dibuat (atau tetap dibuat dengan `automation_status=NEEDS_REVIEW`), karena tidak ada target navigasi yang sah. Rekomendasi: tidak dibuat + `skipped` bertambah.
- **Kasus "Broken image"/"Broken link"** (baris 239-260 dan 287-308): diubah menjadi `AutomationStatus.UNSUPPORTED` (D6), dengan `expected_result` "Temuan discovery: … perlu ditinjau." dan tanpa step navigasi. Ini mencegah promosi menjadi executable yang tidak bermakna.

#### F2.3 `ui_component`: selector sesuai komponen yang ada

- **Sebelum:** target tetap `"nav, button, form"`; ekspektasi menyebut ketiganya; gate memakai OR.
- **Sesudah:**
  - Bangun daftar selector dari `component_counts`: `navigation>0 → "nav"`, `buttons>0 → "button"`, `forms>0 → "form"`.
  - `target = ", ".join(present)`.
  - `expected_result` hanya menyebut komponen yang ada, mis. "Elemen navigasi dan tombol terdeteksi pada halaman.".
  - Jika `present` kosong → tidak ada kasus UI.
  - `description` tetap menyatakan heuristic.
- Untuk report saat ini (`navigation=3, buttons=111, forms=0`), target menjadi `"nav, button"` sehingga tidak ada ekspektasi form yang mustahil.

#### F2.4 Refresh kasus lama saat regenerasi (migrasi aman)

Kebutuhan: 4 Test Case yang sudah tersimpan masih memakai langkah lama. Tanpa ini, perbaikan generator tidak akan pernah menyentuh kasus lama karena dedup.

- **Sebelum:** `_existing_keys` mengembalikan `set`; duplikat selalu dihitung `skipped/duplicates` dan tidak pernah diperbarui.
- **Sesudah:**
  - `_existing_cases(store)` mengembalikan `dict[key] -> TestCase`.
  - Saat key sudah ada, evaluasi kelayakan refresh: `generated_by == RULE_BASED` **dan** `review_status == NEEDS_REVIEW` **dan** `reviewed_at == ""`.
  - Jika layak dan isi (`steps`, `expected_result`, `description`, `automation_status`) berbeda → panggil `update_test_case(...)` (mempertahankan `review_status`, `reviewed_by`, `review_note`, `created_at`), hitung `refreshed += 1`.
  - Jika tidak layak → tetap `duplicates += 1` (tidak menyentuh apa pun).
  - Output generator menambah field `"refreshed"`. `agent.py:1478-1486` menampilkan `Diperbarui : n`.

#### F2.5 Penomoran step varian broken

Untuk kasus `NEEDS_REVIEW` lain (accessibility, authentication) tidak ada perubahan perilaku pada tahap ini; step tetap `inspect` dan akan menjadi `needs_review` bila dieksekusi tanpa navigasi. Ini disengaja (D8) dan tercatat sebagai batasan.

---

### F3 — `core/test_case_model.py` + `agent.py` (approval → executable)

#### F3.1 Fungsi baru di `core/test_case_model.py`

```text
PROMOTABLE_ACTIONS = frozenset({"navigate", "assert_visible", "assert_text",
                                "screenshot", "wait", "inspect"})

def can_promote_to_executable(test_case) -> tuple[bool, str]
def approve_test_case(project_id, test_case_id, reviewer, note="",
                      make_executable=False, projects_dir=None) -> TestCase
```

Perilaku `approve_test_case`:

1. `reviewer` wajib (trim, maks 80); `note` maks 500 — aturan sama dengan `set_test_case_review`.
2. Jika `make_executable=True`, tolak dengan `ValueError` (tanpa menulis apa pun) bila:
   - `steps` kosong;
   - ada `step.action.value` di luar `PROMOTABLE_ACTIONS`;
   - `automation_status == UNSUPPORTED`.
3. Satu penulisan atomik via `store.replace`: `review_status=APPROVED`, `reviewed_by`, `reviewed_at`, `review_note`, `updated_at`, dan `automation_status=EXECUTABLE` bila diminta.
4. `set_test_case_review` **tidak diubah** → kompatibel dengan seluruh test dan pemanggil lama.

Catatan penting: `PROMOTABLE_ACTIONS` sengaja didefinisikan di `test_case_model` karena `test_execution_engine` mengimpor `test_case_model`; impor balik akan membuat siklus. Risiko drift ditutup oleh test kesetaraan himpunan (lihat R-05).

#### F3.2 Menu 14 (`agent.py:1501-1589`)

- **Sebelum:** `[1] Approve`, `[2] Reject`, `[3] Needs Review`.
- **Sesudah:** `[1] Approve (tanpa ubah automation)`, `[2] Approve & executable`, `[3] Reject`, `[4] Needs Review`.
- `[2]` hanya ditawarkan bila `can_promote_to_executable` lolos; jika tidak, tampilkan alasan dan kembali ke menu tanpa menulis.
- Reviewer dan catatan tetap diminta. Approval tidak pernah terjadi tanpa reviewer.
- Menu 12 tidak berubah: filter `APPROVED` + `executable` (`agent.py:1323-1324`) tetap menjadi satu-satunya jalur eksekusi.

#### F3.3 Perilaku sebelum vs sesudah (ringkas)

| Skenario | Sebelum | Sesudah |
| --- | --- | --- |
| Kasus rule-based executable, approve | approved, automation tetap executable | sama (tidak ada perubahan) |
| Kasus AI `needs_review`, approve | approved tetapi tetap tidak dieksekusi | `[1]` tetap tidak dieksekusi; `[2]` menolak jika ada `click/fill` |
| Kasus needs_review dengan step read-only | tidak ada cara menjadi executable lewat UI | `[2]` menjadikannya executable setelah reviewer mengisi nama |
| Kasus tanpa step | bisa dibuat executable (lewat edit manual) dan "passed" | promosi ditolak; eksekusi menghasilkan `needs_review` |

---

### F4 — `modules/documentation_generator.py` (dampak tidak langsung)

Tidak direncanakan perubahan kode. `steps_text` di `modules/documentation_generator.py:181-193` otomatis menampilkan step baru (page_load 3 langkah; image/link/ui 2 langkah). Dokumen UAT/User Guide akan ikut menampilkan langkah yang benar. Perlu verifikasi visual pada implementasi.

---

## 5. Risiko Regresi

| ID | Risiko | Dampak | Mitigasi |
| --- | --- | --- | --- |
| R-01 | 4 Test Case lama tetap memakai langkah lama sampai diregenerasi | inspect → `needs_review`, bukan false-pass | Guard `about:blank`; refresh F2.4; operator menjalankan menu 13 sekali |
| R-02 | Tautan internal kini `needs_review` (D2) | Run menjadi `completed_with_warnings` | Didokumentasikan; tidak boleh diklaim "all passed" |
| R-03 | Judul kosong kini `failed` (D3) | Halaman tanpa `<title>` berubah dari passed → failed | Sesuai ekspektasi eksplisit; pesan menyebut judul kosong |
| R-04 | `wait_for_load_state("load")` menambah waktu | Eksekusi melambat maks 5 detik per kasus gambar | Batas `min(timeout_ms, 5000)` + timeout → `needs_review` |
| R-05 | Dua definisi action read-only (engine vs model) bisa berbeda | Promosi bisa mengizinkan aksi berbahaya | Test kesetaraan himpunan; satu sumber dipertahankan |
| R-06 | Refresh menimpa langkah kasus yang sedang ditinjau | Kehilangan catatan manusia | Hanya `NEEDS_REVIEW` + `reviewed_at == ""`; approved/rejected tidak disentuh |
| R-07 | Broken-case berubah menjadi `UNSUPPORTED` | Daftar menu 12 berubah | Tetap ditampilkan; tidak dieksekusi; sesuai D6 |
| R-08 | Perubahan jumlah step memengaruhi dokumen | DOCX/Guide menampilkan 3 langkah | Verifikasi manual + test dokumentasi yang ada |
| R-09 | Selector UI tidak valid / halaman berubah | `needs_review` atau `failed` | Selector invalid → `needs_review`; hitungan dicantumkan |
| R-10 | Line ending campuran saat edit | Diff berisik / file rusak format | Edit mengikuti ending per file (CRLF: agent.py, test_execution_engine.py, test_scenario_generator.py; LF: test_case_model.py, test_run_manager.py) |
| R-11 | `inspect` dianggap boleh menambah request | Pelanggaran rate limit/otorisasi | Desain DOM-only; tanpa `page.request`/`fetch` |
| R-12 | Test lama mengandalkan inspect selalu passed | Test gagal | Telah diverifikasi tidak ada test seperti itu (fakta #8) |
| R-13 | `document.title` setelah navigasi SPA | Judul berubah dinamis | `page.title()` dibaca setelah `domcontentloaded`; hasil dicatat di pesan |

---

## 6. Daftar Regression Test

Penomoran dipakai sebagai ID penerimaan. Semua dijalankan via `tools/run_tests_isolated.py` pada fase implementasi.

### 6.1 Executor (`tests/test_test_execution_engine.py`)

| ID | Test | Ekspektasi |
| --- | --- | --- |
| T-01 | `inspect` tanpa `navigate` (target `img`, `a[href]`, `nav, button`, `document.title`) | `needs_review`; tidak pernah `passed` |
| T-02 | `page_load` 200 + `<title>Home</title>` + screenshot | `passed`; 1 evidence |
| T-03 | `page_load` 200 + `<title></title>` | `failed` dengan pesan judul kosong |
| T-04 | `page_load` 404 | `failed` |
| T-05 | `page_load` 403 | `blocked` |
| T-06 | `inspect img` halaman dengan 1 gambar rusak (`naturalWidth=0`) | `failed` |
| T-07 | `inspect img` halaman dengan semua gambar valid | `passed` |
| T-08 | `inspect img` halaman tanpa `<img>` | `needs_review` |
| T-09 | `inspect a[href]` anchor valid (`#home` → elemen ada) | `passed` |
| T-10 | `inspect a[href]` anchor tidak ada target | `failed` |
| T-11 | `inspect a[href]` berisi tautan internal (same-origin) | `needs_review`, tanpa request tambahan (hitung `hits` server) |
| T-12 | `inspect a[href]` berisi tautan eksternal | `needs_review`, tidak ada request keluar |
| T-13 | `inspect "nav, button"` keduanya ada | `passed` |
| T-14 | `inspect "nav, button"` tanpa `button` | `failed` |
| T-15 | `inspect` selector tidak valid | `needs_review` |
| T-16 | `execute_test_case` dengan `steps=()` dan executable | `needs_review` (bukan `passed`) |
| T-17 | Test Case `click/fill` tetap di-skip | `skipped_steps` bertambah; tidak ada request state-changing |

### 6.2 Generator (`tests/test_test_scenario_generator.py`)

| ID | Test | Ekspektasi |
| --- | --- | --- |
| T-18 | `page_load` | urutan action: `navigate`, `inspect(document.title)`, `screenshot` |
| T-19 | `image_check` | step 1 `navigate` target = halaman discovery; step 2 `inspect img` |
| T-20 | `link_check` | step 1 `navigate`; step 2 `inspect a[href]` |
| T-21 | `ui_component` (`navigation=1, buttons=2, forms=0`) | target `nav, button`; tanpa `form`; expected tidak menyebut form |
| T-22 | `ui_component` (`navigation=0, buttons=0, forms=1`) | target `form` |
| T-23 | `ui_component` (semua 0) | tidak ada kasus UI |
| T-24 | Broken image/link | `automation_status == UNSUPPORTED` |
| T-25 | Regenerasi kasus lama `NEEDS_REVIEW` rule-based | `created=0`, `refreshed≥1`, step berubah, `review_status` tetap `NEEDS_REVIEW`, `reviewed_by` tetap kosong |
| T-26 | Regenerasi kasus `APPROVED` | tidak di-refresh; `duplicates` bertambah; isi tidak berubah |

### 6.3 Approval (`tests/test_test_case_model.py` / `tests/test_test_run_manager.py`)

| ID | Test | Ekspektasi |
| --- | --- | --- |
| T-27 | `approve_test_case(make_executable=True)` step read-only | approved + executable + reviewer tercatat |
| T-28 | `make_executable=True` dengan step `click` | `ValueError`; state tidak berubah |
| T-29 | `make_executable=True` tanpa step | `ValueError`; state tidak berubah |
| T-30 | Approve tanpa reviewer | `ValueError` (sama seperti sekarang) |
| T-31 | `PROMOTABLE_ACTIONS` vs `_READ_ONLY_ACTIONS` engine | himpunan identik |
| T-32 | Kasus approved tetapi `needs_review` automation | menu 12 tidak mengeksekusi; summary `skipped=1` |
| T-33 | Kasus hasil promosi dieksekusi | masuk run; summary `total=1` |

### 6.4 Isolasi dan regresi umum

| ID | Test | Ekspektasi |
| --- | --- | --- |
| T-34 | `tools/run_tests_isolated.py` seluruh suite | tidak ada kegagalan baru; error pre-existing `test_fr_scenario_evidence_crosswalk` tetap terpisah dan disebut eksplisit |
| T-35 | DataRoot pengguna | tidak ada folder/file baru; test berjalan di DataRoot sementara |
| T-36 | `documentation_generator` dengan Test Case baru | langkah baru tampil; DOCX tetap dapat dibuat |

---

## 7. Kriteria Penerimaan

Sebuah implementasi dinyatakan diterima hanya jika **semua** terpenuhi:

1. **AC-1 — Tidak ada inspect palsu.** Tidak ada kombinasi `inspect` yang mengembalikan `passed` saat halaman `about:blank` (dibuktikan T-01). Kode `inspect` tidak lagi mengembalikan `passed` tanpa pemeriksaan.
2. **AC-2 — Page load utuh.** HTTP 2xx + judul tidak kosong → `passed`; judul kosong → `failed`; 404 → `failed`; 403 → `blocked`; timeout → `needs_review` (T-02..T-05).
3. **AC-3 — Image/link/UI menavigasi dulu.** Setiap Test Case dari ketiga kategori memiliki step `navigate` pertama dengan target = halaman discovery (T-18..T-20), dan eksekusinya tidak berjalan di `about:blank`.
4. **AC-4 — Hash link benar.** Anchor yang targetnya ada → `passed`; tidak ada → `failed`; `#` → `passed`; tautan internal/eksternal/special → `needs_review` tanpa request tambahan (T-09..T-12, diverifikasi lewat hitungan request server).
5. **AC-5 — Halaman tanpa form benar.** `forms=0` tidak menghasilkan selector `form` maupun ekspektasi form; sebaliknya `form` tetap diuji bila ada (T-21..T-23).
6. **AC-6 — Approval menggerakkan eksekusi tanpa melewati review.** Hanya `approve_test_case(make_executable=True)` yang dapat mempromosikan; reviewer wajib; step harus non-kosong dan read-only; menu 12 mengeksekusi kasus hasil promosi dan tetap melewati kasus non-approved/non-executable (T-27..T-33).
7. **AC-7 — Tidak ada pelebaran keamanan.** `inspect` tidak menambah request HTTP, tidak mengaktifkan `click/fill/custom`, origin guard/rate limit/403 stop tidak berubah; tidak ada akses website eksternal saat pengujian (target hanya `127.0.0.1:8000`).
8. **AC-8 — Isolasi test.** Suite berjalan di DataRoot sementara; DataRoot pengguna tidak berubah (T-34, T-35).
9. **AC-9 — Kejujuran status.** Semua ringkasan yang menyebut "passed" harus berasal dari langkah yang benar-benar dieksekusi; `needs_review` tidak boleh disembunyikan dari ringkasan menu 12.
10. **AC-10 — Dokumentasi.** Checkpoint implementasi mencatat file berubah, backup + hash, perintah test, hasil aktual, dan sisa batasan (mis. tautan internal tidak diverifikasi ulang).

---

## 8. Estimasi Urutan Implementasi

Tahap implementasi terpisah dari tugas ini dan memerlukan instruksi baru. Urutan dipilih agar setiap langkah dapat diuji sendiri.

| Urutan | Pekerjaan | File | Estimasi | Dependensi |
| ---: | --- | --- | --- | --- |
| P0 | Backup bertimestamp + `SHA256_BEFORE.txt` untuk 5 file target | `backups/before_scenario_executor_repair_<ts>/` | 0,25 jam | — |
| P1 | `approve_test_case` + `can_promote_to_executable` + test model | `core/test_case_model.py`, `tests/test_test_case_model.py` | 2–3 jam | P0 |
| P2 | `inspect` per-target + guard `about:blank` + guard zero-step | `core/test_execution_engine.py`, `tests/test_test_execution_engine.py` | 4–6 jam | P0 |
| P3 | Generator: navigate, title step, UI selector, broken-case UNSUPPORTED, refresh-on-duplicate | `core/test_scenario_generator.py`, `tests/test_test_scenario_generator.py` | 3–4 jam | P2 (untuk uji end-to-end) |
| P4 | Menu 14: aksi `Approve & executable`; menu 13: tampilkan `refreshed` | `agent.py` | 1 jam | P1 |
| P5 | Test integrasi run manager + dokumentasi | `tests/test_test_run_manager.py`, `docs/TESTING.md` bila perlu | 3–4 jam | P1–P4 |
| P6 | Full isolated suite + verifikasi demo di playground lokal | `tools/run_tests_isolated.py` | 2 jam | P5 |
| P7 | Regenerasi 4 Test Case lama (menu 13) + review + run demo | DataRoot (butuh persetujuan eksplisit) | 1 jam | P6 |

Total perkiraan: **2–3 hari kerja**. P7 mengubah DataRoot, sehingga memerlukan instruksi dan backup terpisah; tidak boleh dilakukan dalam tugas ini.

---

## 9. Yang Tidak Direncanakan Berubah

- Skema `TestCase`, `TestStep`, `TestRun`, `TestExecutionResult`, dan format report.
- Gate approval di `execute_test_run` dan filter menu 12 (sudah benar).
- `set_test_case_review` (dipertahankan untuk kompatibilitas).
- Request safety, origin guard, rate limit, stop 403, dan batas `frontend, read_only`.
- `modules/frontend_scanner.py` (logika discovery tidak disentuh).
- CMS, Security Assessment, n8n.

---

## 10. Batasan dan Sisa Gap yang Tetap Terbuka

| Item | Status setelah perbaikan |
| --- | --- |
| Tautan internal: HTTP tidak diverifikasi ulang saat eksekusi | Tetap (D2); hasil `needs_review`; verifikasi HTTP tetap milik discovery |
| `expected_result` bebas teks tetap tidak dieksekusi | Berkurang, bukan hilang; hanya ekspektasi yang dipetakan ke step yang diuji |
| Test Case accessibility/authentication (inspect tanpa navigasi) | Akan `needs_review` bila dipromosikan; tidak diubah pada tahap ini |
| Test Case AI dengan `click/fill` | Tidak dapat dipromosikan (D5); sesuai prinsip read-only |
| Verifikasi visual screenshot | Tidak otomatis dinilai |
| Demo 4 Desember | Perlu P6–P7 dan persetujuan penggunaan DataRoot |

---

## 11. Referensi Kode yang Diperiksa

- `core/test_execution_engine.py:62-75, 82-259, 267-385, 388-397`
- `core/test_scenario_generator.py:42-53, 97-108, 111-143, 145-340, 398-449`
- `core/test_case_model.py:54-90, 143-276, 435-490, 492-597, 599-642`
- `core/test_run_manager.py:271-291, 293-431`
- `agent.py:102-125, 1299-1369, 1372-1498, 1501-1589, 1682-1690`
- `modules/documentation_generator.py:181-207`
- `modules/frontend_scanner.py:138-199, 279-445, 652-871`
- `tests/test_test_execution_engine.py` (12 test, tidak ada yang menguji `inspect`)
- `tests/test_test_scenario_generator.py:141-189`
- `tests/test_test_run_manager.py:55-156`
- `tests/test_demo_integration_checkpoint4.py:72-100`
- `docs/AI_QA_Assistant_CHECKPOINT_2026-12-02_SCENARIO_EXECUTOR_DIAGNOSIS.md`

---

## 12. Penutup

Rancangan selesai. Tidak ada implementasi yang dimulai. Tidak ada source code, test, dokumentasi lain, konfigurasi, Test Case, status approval, atau DataRoot yang diubah. Tidak ada Unified QA/Test Run yang dijalankan, dan tidak ada commit atau push.
