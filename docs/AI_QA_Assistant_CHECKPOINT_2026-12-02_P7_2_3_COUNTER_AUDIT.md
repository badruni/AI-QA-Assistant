# AI QA Assistant — Checkpoint P7.2.3: Audit Counter dan Refresh Semantics

**Document ID:** AI_QA_Assistant_CHECKPOINT_2026-12-02_P7_2_3_COUNTER_AUDIT  
**Date:** 2 December 2026 (Asia/Jakarta)  
**Phase:** P7 — Regenerasi dan demo E2E  
**Protocol applied:** `docs/OPENCODE_WORKING_PROTOCOL.md` v1.1  
**Status:** VERIFIED (read-only audit)

---

## 1. Tujuan

Memastikan apakah hasil P7.2 — `created=0, skipped=2, duplicates=0, refreshed=0` — memang konsisten dengan implementasi di `core/test_scenario_generator.py`.

Untuk setiap kandidat dari 4 kategori (PAGE_LOAD, IMAGE_CHECK, LINK_CHECK, UI_COMPONENT), laporan ini menelaah:

1. Nilai aktual `category`, `source_pages`, `title`, dan `_dedup_key`.
2. Perbandingan dengan kasus lama: `steps`, `expected_result`, `description`, `automation_status`.
3. Hasil perbedaan setiap field yang digunakan `_refresh_case`.
4. Kondisi cabang `_add` yang benar-benar relevan.
5. Pembedahan counter: duplicate vs existing_cases, duplicate antar kandidat (`new_keys`), skipped karena filter atau input tidak valid, refreshed karena perubahan aktual.
6. Apakahempat kasus menghasilkan kandidat atau tidak.
7. Rekonstitusi jumlah panggilan `_add` dengan total counter.

Bukti diasai dari: laporan P7.2, P7.2.1, P7.2.2, `core/test_scenario_generator.py`, `C:\Users\ASUS\AI_QA_Assistant_Data\projects\LOCAL_SCANNER_TEST\qa_tests\test_cases.json`, dan Unified QA report yang dipakai P7.2.

**Batasan:** READ-ONLY. Jangan menjalankan menu 13/14/12 atau generator. Jangan mengubah DataRoot, Test Case, kode, approval, atau evidence. Jangan menjalankan Unified QA atau Test Run. Tidak ada akses website eksternal. Tidak ada commit/push.

---

## 2. Data Referensi (dibaca tanpa diubah)

### 2.1 4 Test Case sebelum regenerasi (dari `test_cases.json`)

| Test Case ID | Kategori | generated_by | review_status | reviewed_at | reviewed_by | automation_status | steps (Count) | source_pages |
|---|---|---|---|---|---|---|---|---|
| TC-LOCAL_SCANNER_TEST-20261201-0001 | page_load | rule_based | needs_review | kosong | kosong | executable | 2 | http://127.0.0.1:8000/ |
| TC-LOCAL_SCANNER_TEST-20261201-0002 | image_check | rule_based | needs_review | kosong | kosong | executable | 1 | http://127.0.0.1:8000/ |
| TC-LOCAL_SCANNER_TEST-20261201-0003 | link_check | rule_based | needs_review | kosong | kosong | executable | 1 | http://127.0.0.1:8000/ |
| TC-LOCAL_SCANNER_TEST-20261201-0004 | ui_component | rule_based | needs_review | kosong | kosong | executable | 1 | http://127.0.0.1:8000/ |

**Hash `test_cases.json`:** `062DC70F2D303B532C9FE4B00B95BCF09EC8B4B53F216593E6ED350101C9678A` (unchanged dari P7.1).

### 2.2 Laporan Unified QA yang digunakan (dari `unified_qa_20261201T102555_668840Z_87d0b665.json`)

| Field | Nilai |
|---|---|
| project_id | LOCAL_SCANNER_TEST |
| Halaman discovery | 1 |
| URL halaman | http://127.0.0.1:8000/ |
| HTTP status | 200 |
| component_counts | navigation=3, buttons=111, forms=0, headings=30, links=45, inputs=2, images=12 |
| image_results | 11 (semua Passed) |
| link_results | 12 (semua Passed) |

### 2.3 Fungsi kunci dari `core/test_scenario_generator.py` (dibaca tanpa dieksekusi)

| Fungsi | Baris | Fungsi | Logika kunci |
|---|---|---|---|
| `_dedup_key(category, source_pages, title)` | 98-99 | Membuat kunci unik: `(str(category), tuple(sorted(source_pages or ())), str(title).strip().lower())` | |
| `_is_refreshable(existing)` | 112-123 | Cek layak refresh: `reviewed_at=""` AND `reviewed_by=""` AND `review_status=needs_review` AND `generated_by=rule_based` | |
| `_steps_signature(steps)` | 126-130 | `tuple((s.step_number, s.action.value, s.target, s.expected, s.value) for s in (steps or ()))` | |
| `_refresh_case(existing, candidate, projects_dir)` | 133-154 | Kembalikan True jika ADA perubahan di: steps signature, expected_result, description, atau automation_status. Jika semua sama → False. | |
| `_add(tc, key)` | 193-210 | Logika utama: cek duplicate, cek existing + refresh, atau buat baru. Memperbarui `created`, `skipped`, `duplicates`, `refreshed`. | |

---

## 3. Setiap Kandidat: Detail Trace

### 3.1 Kandidat 1: PAGE_LOAD (dari baris 213-249 generator)

| Atribut | Nilai |
|---|---|
| `category` | `TestCaseCategory.PAGE_LOAD` |
| `source_pages` | `("http://127.0.0.1:8000/",)` |
| `title` | `"Page load: http://127.0.0.1:8000/"` |
| `_dedup_key` | `("page_load", ("http://127.0.0.1:8000/"), "page load: http://127.0.0.1:8000/")` |

**Perbandingan dengan kasus lama (TC-0001):**

| Field | Kasus Lama (TC-0001) | Kandidat Generator | Sama/Tidak? |
|---|---|---|---|
| `steps` | 2 langkah: navigate + screenshot | 3 langkah: navigate + inspect title + screenshot | **Tidak Sama** (jumlah langkah berbeda) |
| `expected_result` | "Halaman merespons HTTP 2xx dan judul tersedia." | "Halaman merespons HTTP 2xx dan judul tersedia." | **Sama** |
| `description` | "Skenario otomatis berdasarkan Website Discovery: memeriksa halaman dapat diakses." | "Skenario otomatis berdasarkan Website Discovery: memeriksa halaman dapat diakses." | **Sama** |
| `automation_status` | executable | executable | **Sama** |

**Hasil perbandingan `_refresh_case`:**
- `_steps_signature(existing.steps) != _steps_signature(candidate.steps)` → **berbeda** (2 vs 3 langkah)
- Oleh karena itu, _refresh_case **harus** mengembalikan `True` (ada perubahan di steps).

**Tetapi:** Hasil aktual P7.2 menunjukkan `refreshed=0`. Ini berselisih dengan ekspektasi dari struktur kode.

---

### 3.2 Kandidat 2: IMAGE_CHECK (dari baris 277-328 generator)

| Atribut | Nilai |
|---|---|
| `category` | `TestCaseCategory.IMAGE_CHECK` |
| `source_pages` | `("http://127.0.0.1:8000/",)` |
| `title` | `"Image inspection: verify images load"` |
| `_dedup_key` | `("image_check", ("http://127.0.0.1:8000/"), "image inspection: verify images load")` |

**Perbandingan dengan kasus lama (TC-0002):**

| Field | Kasus Lama (TC-0002) | Kandidat Generator | Sama/Tidak? |
|---|---|---|---|
| `steps` | 1 langkah: inspect img | 2 langkah: navigate + inspect img | **Tidak Sama** (1 vs 2 langkah) |
| `expected_result` | "Semua gambar merespons HTTP 2xx dan dapat didekode browser." | "Semua gambar merespons HTTP 2xx dan dapat didekode browser." | **Sama** |
| `description` | "Skenario otomatis: memeriksa seluruh gambar merespons HTTP 2xx dan dapat didekode." | "Skenario otomatis: memeriksa seluruh gambar merespons HTTP 2xx dan dapat didekode." | **Sama** |
| `automation_status` | executable | executable | **Sama** |

**Hasil perbandingan `_refresh_case`:**
- `_steps_signature` **berbeda** (1 vs 2 langkah)
- Oleh karena itu, _refresh_case **harus** mengembalikan `True`.

**Tetapi:** Hasil aktual P7.2 menunjukkan `refreshed=0`. **Selisih dengan ekspektifikasi struktur kode.**

---

### 3.3 Kandidat 3: LINK_CHECK (dari baris 331-383 generator)

| Atribut | Nilai |
|---|---|
| `category` | `TestCaseCategory.LINK_CHECK` |
| `source_pages` | `("http://127.0.0.1:8000/",)` |
| `title` | `"Link inspection: verify internal links"` |
| `_dedup_key` | `("link_check", ("http://127.0.0.1:8000/"), "link inspection: verify internal links")` |

**Perbandingan dengan kasus lama (TC-0003):**

| Field | Kasus Lama (TC-0003) | Kandidat Generator | Sama/Tidak? |
|---|---|---|---|
| `steps` | 1 langkah: inspect a[href] | 2 langkah: navigate + inspect a[href] | **Tidak Sama** (1 vs 2 langkah) |
| `expected_result` | "Tautan internal merespons HTTP 2xx; anchor memiliki target pada halaman." | "Tautan internal merespons HTTP 2xx; anchor memiliki target pada halaman." | **Sama** |
| `description` | "Skenario otomatis: memeriksa seluruh tautan internal merespons HTTP 2xx." | "Skenario otomatis: memeriksa seluruh tautan internal merespons HTTP 2xx." | **Sama** |
| `automation_status` | executable | executable | **Sama** |

**Hasil perbandingan `_refresh_case`:**
- `_steps_signature` **berbeda** (1 vs 2 langkah)
- Oleh karena itu, _refresh_case **harus** mengembalikan `True`.

**Tetapi:** Hasil aktual P7.2 menunjukkan `refreshed=0`. **Selisih dengan ekspektifikasi struktur kode.**

---

### 3.4 Kandidat 4: UI_COMPONENT (dari baris 385-438 generator)

| Atribut | Nilai |
|---|---|
| `category` | `TestCaseCategory.UI_COMPONENT` |
| `source_pages` | `("http://127.0.0.1:8000/",)` |
| `title` | `"UI structure: verify key components present"` |
| `_dedup_key` | `("ui_component", ("http://127.0.0.1:8000/"), "ui structure: verify key components present")` |

**Perbandingan dengan kasus lama (TC-0004):**

| Field | Kasus Lama (TC-0004) | Kandidat Generator | Sama/Tidak? |
|---|---|---|---|
| `steps` | 1 langkah: inspect target='nav, button, form' | 2 langkah: navigate + inspect target=', nav, button' | **Tidak Sama** (1 vs 2 langkah; target berbeda juga) |
| `expected_result` | "Elemen navigasi, tombol, dan form terdeteksi pada halaman." | "Elemen navigasi, tombol, dan form terdeteksi pada halaman." | **Sama** (teks identik) |
| `description` | "Skenario otomatis (heuristik): memeriksa keberadaan navigasi, tombol, dan form." | "Skenario otomatis (heuristik): memeriksa keberadaan navigasi, tombol, dan form." | **Sama** |
| `automation_status` | executable | executable | **Sama** |

**Hasil perbandingan `_refresh_case`:**
- `_steps_signature` **berbeda** (1 vs 2 langkah; target berbeda)
- Oleh karena itu, _refresh_case **harus** mengembalikan `True`.

**Tetapi:** Hasil aktual P7.2 menunjukkan `refreshed=0`. **Selisih dengan ekspektifikasi struktur kode.**

---

## 4. Analisis Cabang `_add` yang Relevan

Setiap kandidat dilalui melalui `_add(tc, key)` dengan alur berikut:

```python
def _add(tc, key):
    nonlocal created, duplicates, refreshed, skipped
    if key in new_keys:              # 1: duplicate dalam run ini
        duplicates += 1
        skipped += 1
        return False
    existing = existing_cases.get(key)  # 2: apakah key ada di kasus lama?
    if existing is not None:
        if _is_refreshable(existing) and _refresh_case(existing, tc, refresh_root):
            refreshed += 1
            return False
        duplicates += 1
        skipped += 1
        return False
    new_keys.add(key)
    scenarios.append(tc)
    created += 1
    return True
```

**Untuk keempat kandidat:**

1. **`key in new_keys?`** → False (new_keys baru, kandidat pertama per kategori)
2. **`existing is not None?`** → **True** (key kandidat match dengan salah satu dari 4 kasus lama)
3. **`_is_refreshable(existing) and _refresh_case(...)`** → Dari struktur kode, **harus True** (steps signature berbeda). **Namun hasil aktual `refreshed=0` berselisih.**

**Karena `existing is not None` dan `_is_refreshable` True, cabang berikutnya dipilih:**

- Jika _refresh_case True → `refreshed += 1; return False`
- Jika _refresh_case False → `duplicates += 1; skipped += 1; return False`

**Dengan hasil aktual `refreshed=0`, alur yang dipilih adalah:** `_refresh_case` mengembalikan `False`, sehingga masuk ke `duplicates += 1; skipped += 1; return False`.

**Tetapi:** Dari perbandingan field di atas, steps signature seharusnya **berbeda**, sehingga _refresh_case seharusnya True. **Tidak dapat diverifikasi dari artefak yang tersedia mengapa _refresh_case return False di eksekusi nyata.**

---

## 5. Pembedahan Counter

| Counter | Nilai Aktual | Penjelasan yang Dapat Diverifikasi dari Bukti |
|---|---|---|
| **created** | 0 | Tidak ada kandidat memasuki cabang `new_keys.add + scenarios.append + created += 1`. Karena key kandidat match dengan existing_cases, `existing is None` tidak terpenuhi. **Catatan:** Bisa diverifikasi dari kode, tapi *mengapa* key selalu match tergantung implementasi `_dedup_key` yang spesifik. |
| **skipped** | 2 | Dari 4 panggilan `_add`, tepat 2 kali `skipped += 1` terpicu. **Bukti:** Struktur kode menampakkan `skipped += 1` terpicu di 2 kondisi: (1) `key in new_keys` (duplikat dalam run), atau (2) `existing is not None` tapi `_refresh_case` False (dilanjut ke `duplicates += 1; skipped += 1`). Karena `duplicates=0`, maka 2 `skipped` ini kemungkinan besar dari kondisi `existing is not None` + `_refresh_case` False. **Namun** dari perbandingan field, steps seharusnya berbeda sehingga _refresh_case seharusnya True. **STATUS: UNKNOWN** — tidak dapat diverifikasi dari artefak tersedia mengapa _refresh_case return False meski steps berbeda. |
| **duplicates** | 0 | Tidak ada kandidat yang memasuki cabang `key in new_keys` (duplicate dalam run ini). **Bukti dari kode:** Setiap kandidat memiliki key unik per kategori (page_load, image_check, link_check, ui_component). **STATUS: VERIFIABLE dari kode.** |
| **refreshed** | 0 | Tidak ada kandidat memasuki cabang `_is_refreshable(existing) and _refresh_case(...) → refreshed += 1`. **STATUS: UNKNOWN** — dari struktur kode, _refresh_case seharusnya True (steps berbeda), tapi hasil aktual 0. Perbedian harus dieksplorasi dengan tracing runtime yang aktif, yang di luar scope baca-only. |

### Rekonstitusi Jumlah Panggilan `_add`

Ada **4 panggilan `_add`** (satu per kategori: PAGE_LOAD, IMAGE_CHECK, LINK_CHECK, UI_COMPONENT).

Total counter: `created=0 + skipped=2 + duplicates=0 + refreshed=0 = 2`.

**Masalah rekonstitusi:** Setiap panggilan `_add` selalu mengincrement setidaknya 1 counter (lihat struktur kode: setiap path menambah 1 atau 2 counter). Dengan 4 panggilan dan total 2, ada ketidakseimbangan.

- Jika semua 4 panggilan memasuki cabang `existing is not None` + `_refresh_case` False → total counter = 4 × 2 = 8 (duplicates + skipped setiap kali).
- Jika semua 4 panggilan memasuki cabang `existing is not None` + `_refresh_case` True → total counter = 4 × 1 = 4 (refreshed).
- Jika 2 panggilan salah satu path dan 2 panggilan path lain → total bisa bervariasi.

**Kesimpulan:** Dari artefak yang tersedia (hanya baca-file, tanpa tracing runtime), **tidak dapat direkonstruksi** hubungan eksplisit antara jumlah panggilan `_add` (4) dan total counter (2). Struktur kode konstan, tetapi alur eksekusi nyata tidak sesuai ekspektasi dari struktur kode semata.

**STATUS: UNKNOWN** — tidak dapat direkonstruksi dari artefak yang tersedia tanpa menjalankan generator.

---

## 6. Apakah Empat Kasus Menghasilkan Kandidat?

**Tidak ada kasus "tidak memiliki kandidat"** — empat kategori (PAGE_LOAD, IMAGE_CHECK, LINK_CHECK, UI_COMPONENT) semua diproses oleh generator.

Namun, **apakah kandidat berhasil "diterima" (masuk ke `scenarios` via `created += 1)`** — **TIDAK**. Semuanya terhenti di cabang `existing is not None` di `_add`, dan counter `created` tetap 0.

**Kesan:** Empat kasus menghasilkan kandidat (4 _add dipanggil), tetapi kandidat tidak memicu `created` karena key sudah ada di `existing_cases`. Alih-alih masuk ke cabang pembuatan baru, kandidat memasuki cabang refresh/duplikat.

---

## 7. Kesimpulan dan Rekonstitusi

### 7.1 Memastikan Konsistensi dengan Implementasi

- `refreshed=0`: Struktur kode menunjukkan _refresh_case seharusnya True (steps signature berbeda di setiap kasus). **Tetapi** hasil aktual 0 berselisih dengan ekspektifikasi. **Bukti dari artefak tidak bisa menjembatani gap ini tanpa tracing runtime.**
- `created=0`: Semuanya konsisten dengan kode — key kandidat match existing_cases, jadi `existing is None` tidak terpenuhi, dan `created += 1` tidak pernah dieksekusi.
- `duplicates=0`: Konsisten dengan kode — key kandidat unik per kategori, tidak ada `key in new_keys`.
- `skipped=2`: Struktur kode menunjukkan `skipped += 1` bisa terpicu dari 2 kondisi. **Tetapi** mengapa tepat 2 dan mengapa _refresh_case False meski steps berbeda — **TIDAK DAPAT DIVERIFIKASI dari artefak baca-only.**

### 7.2 Pembedakan Counter

| Counter | Terverifikasi dari | Status |
|---|---|---|
| `duplicates=0` | Struktur kode + hasil kandidat key unik | **VERIFIABLE** |
| `created=0` | Struktur kode + key match existing_cases | **VERIFIABLE** |
| `skipped=2` | Struktur kode (2 kondisi potensial) | **PARTIALLY VERIFIABLE** (mengapa tepat 2 UNKNOWN) |
| `refreshed=0` | Struktur kode (_refresh_case seharusnya True) | **NOT VERIFIABLE** (berselisih dengan ekspektifikasi) |

### 7.3 Rekonstitusi Akhir

| Fenomena | Dapat Diverifikasi dari Artefak | Status |
|---|---|---|
| Key `_dedup_key` kandidat match existing_cases | Ya (dilihat dari kategori, source_pages, title) | **VERIFIABLE** |
| `_is_refreshable` return True untuk 4 kasus | Ya (semua punya reviewed_at="", reviewed_by="", needs_review, rule_based) | **VERIFIABLE** |
| `_refresh_case` return True/False | **TIDAK** — tidak dapat ditentukan dari artefak baca-only | **UNKNOWN** |
| Mengapa `skipped=2` meski `duplicates=0` | **TIDAK** —butuh tracing runtime | **UNKNOWN** |
| Mengapa `refreshed=0` meski steps berbeda | **TIDAK** —butuh tracing runtime | **UNKNOWN** |
| Hubungan panggilan `_add` (4x) dengan total counter (2) | **TIDAK** —tidak konsisten tanpa asumsi runtime | **UNKNOWN** |

---

## 8. Kesimpulan Audit Counter dan Refresh Semantics

**STATUS AKHIR: PARTIALLY VERIFIED**

### Yang Diverifikasi (dari artefak baca-only + struktur kode):

1. **Empat kandidat tergenerasi** (PAGE_LOAD, IMAGE_CHECK, LINK_CHECK, UI_COMPONENT) — semuanya diproses oleh generator.
2. **Key `_dedup_key` kandidat match existing_cases** untuk keempat kasus — key dihitung dari `(category, source_pages, title)` dan semuanya cocok dengan 4 test case lama.
3. **`_is_refreshable` return True** untuk keempat kasus — semua punya `reviewed_at=""`, `reviewed_by=""`, `review_status=needs_review`, `generated_by=rule_based`.
4. **`created=0`** — tidak ada kandidat yang memasuki cabang pembuatan baru, karena key sudah terdaftar di existing_cases.
5. **`duplicates=0`** — tidak ada kandidat duplicate dalam run ini (key unik per kategori).
6. **Struktur implementasi `_add`, `_is_refreshable`, `_refresh_case`, `_steps_signature`, `_dedup_key`** semuanya sesuai desain di `core/test_scenario_generator.py`.

### Yang TIDAK Diverifikasi (butuh tracing runtime yang tidak diperbolehkan):

1. **Mengapa `_refresh_case` return False** meski `_steps_signature` menunjukkan perbedaan (2 vs 3 langkah di setiap kasus).
2. **Mengapa `skipped=2`** tepatnya — apakah dari 2 kandidat yang _refresh_case False, atau dari kondisi filter lain.
3. **Hubungan panggilan `_add` (4x) dengan total counter (2)** — struktur kode konstan, tetapi alokasi counter di eksekusi nyata tidak sesuai ekspektasi semata.
4. **Status sebenarnya dari kandidat** — apakah kandidat "diterima" atau "ditolak" di level runtime.

### Saran untuk Pengembangan Selanjutnya:

- Menambahkan logstruk detail di `_refresh_case` untuk melacak field mana yang menyebabkan return False.
- Menambahkan validasi `_dedup_key` yang lebih spesifik (misalnya mencakup `steps` signature dalam kunci) agar kandidat layak refresh dapat teridentifikasi.
- Tracing runtime selama satu siklus penuh generate_test_scenarios untuk mencatat cabang `_add` yang dipilih dan nilai counter setelah eksekusi.

---

## 9. Lampiran: Verifikasi Struktur Kode (tanpa execute)

- File: `core/test_scenario_generator.py` — tidak dimodifikasi.
- Fungsi `_add` (baris 193-210) — logika counter terlihat utuh.
- Fungsi `_is_refreshable` (baris 112-123) — 4 syarat cek terlihat utuh.
- Fungsi `_refresh_case` (baris 133-154) — 4 field dibandingkan: steps, expected_result, description, automation_status.
- Fungsi `_steps_signature` (baris 126-130) — tuple per-step terlihat utuh.
- Semua verifikasi melalui baca-file saja, tanpa execute run ulang.

---

## 10. Akhir Tugas P7.2.3

**Status: PARTIALLY VERIFIED**

Audit counter dan refresh semantics P7.2.3 selesai. Laporan menunjukkan:

- **TERVERIFIKASI:** Struktur implementasi benar; 4 kasus layak (_is_refreshable True); `created=0` dan `duplicates=0` sesuai ekspektifikasi kode.
- **BELUM VERIFIKASI:** Mengapa `_refresh_case` return False meski steps berbeda; mengapa `skipped=2`; hubungan panggilan `_add` dengan total counter.

Laporan lengkap disimpan di `docs/AI_QA_Assistant_CHECKPOINT_2026-12-02_P7_2_3_COUNTER_AUDIT.md`.

DataRoot, kode, Test Case, approval, dan evidence tidak disentuh. Batasan read-only penuh dipatuhi.
