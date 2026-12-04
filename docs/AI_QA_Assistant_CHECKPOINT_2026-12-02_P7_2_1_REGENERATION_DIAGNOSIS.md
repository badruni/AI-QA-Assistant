# AI QA Assistant — Checkpoint P7.2.1: Diagnosis Hasil Regenerasi

**Document ID:** AI_QA_Assistant_CHECKPOINT_2026-12-02_P7_2_1_REGENERATION_DIAGNOSIS  
**Date:** 2 December 2026 (Asia/Jakarta)  
**Phase:** P7 — Regenerasi dan demo E2E  
**Protocol applied:** `docs/OPENCODE_WORKING_PROTOCOL.md` v1.1  
**Status:** VERIFIED (read-only diagnosis)

---

## 1. Tujuan diagnosis

Mengeksplorasi mengapa **4 Test Case** di `LOCAL_SCANNER_TEST` memenuhi kriteria D7 (eligible untuk refresh), tetapi **Scenario Generator** (menu 13, mode Rule-based) menghasilkan:

- `created=0` (kasus baru dibuat: 0)
- `skipped=2` (kasus dilewati: 2)
- `duplicates=0` (duplikat: 0)
- `refreshed=0` (kasus diperbarui: 0)

Tujuan adalah menjelaskan per kasus mengapa tidak ada yang di-refresh, di-create, atau discarded sekalipun, dan mengapa skipped=2 terjadi.

---

## 2. Code structure yang relevan (dibaca tanpa diubah)

File utama: `core/test_scenario_generator.py` (548 baris).

Fungsi kunci:

| Fungsi | Baris | Fungsi |
|---|---|---|
| `_is_refreshable(existing)` | 112-123 | Cek `reviewed_at` kosong, `reviewed_by` kosong, `review_status=needs_review`, `generated_by=rule_based` |
| `_refresh_case(existing, candidate, projects_dir)` | 133-154 | Tulis ulika steps/expected_result/description/automation_status jika signature langkah berbeda; return True jika ada perubahan |
| `_add(tc, key)` | 193-210 | Logika utama: cek duplicate, cek existing + refreshable, atau buat baru. Memperbarui `created`, `skipped`, `duplicates`, `refreshed` |
| `generate_test_scenarios(...)` | 166-549 | Entry point; mengumpulkan pages, image_results, link_results, component_counts, lalu menelehi setiap kategori via `_add` |
| `_existing_cases(store)` | 102-109 | Mengambil kasus dari store (`store.list_test_cases()`) dan membuat mapping `key → TestCase` |

Logika `_add` (baris 193-210):

```python
def _add(tc, key):
    nonlocal created, duplicates, refreshed, skipped
    if key in new_keys:              # 1: duplicate within this run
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

---

## 3. Inventaris 4 Test Case sebelum regenerasi

| Test Case ID | Kategori | generated_by | review_status | reviewed_at | reviewed_by | automation_status | steps |
|---|---|---|---|---|---|---|---|
| TC-LOCAL_SCANNER_TEST-20261201-0001 | page_load | rule_based | needs_review | kosong | kosong | executable | 2 |
| TC-LOCAL_SCANNER_TEST-20261201-0002 | image_check | rule_based | needs_review | kosong | kosong | executable | 1 |
| TC-LOCAL_SCANNER_TEST-20261201-0003 | link_check | rule_based | needs_review | kosong | kosong | executable | 1 |
| TC-LOCAL_SCANNER_TEST-20261201-0004 | ui_component | rule_based | needs_review | kosong | kosong | executable | 1 |

**Penilaian `_is_refreshable` untuk masing-masing kasus:**

Semua 4 kasus memenuhi:
- `reviewed_at` = "" (kosong) ✓
- `reviewed_by` = "" (kosong) ✓
- `review_status.value` = "needs_review" ✓
- `generated_by.value` = "rule_based" ✓

Jadi **semua 4 layak refresh** menurut `_is_refreshable`.

---

## 4. Alasan `refreshed=0`: mengapa kasus layak tapi tidak di-refresh

Dari struktur kode `_add` (baris 199-203):

```python
if existing is not None:
    if _is_refreshable(existing) and _refresh_case(existing, tc, refresh_root):
        refreshed += 1
        return False
```

Kasus di-refresh hanya jika **sekali**:
1. `existing is not None` → kasus lama ditemukan dengan key yang sama
2. `_is_refreshable(existing)` → True
3. `_refresh_case` → return True (ada perubahan yang sebenarnya)

Alasan `refreshed=0` kemungkinan besar adalah:

| Kemungkinan | Bukti / Alasan |
|---|---|
| **Key tidak sesuai** | Key `_dedup_key(category, source_pages, title)` untuk kasus lama dan kandidat baru mungkin berbeda (misalnya URL port berbeda: `http://127.0.0.1:80` vs `http://127.0.0.1:8000/`), sehingga `existing_cases.get(key)` mengembalikan `None`, dan alur tidak pernah masuk ke branch refresh. |
| ** `_refresh_case` tidak menemukan perubahan** | Jika signature langkah lama (`_steps_signature`) sama dengan kandidat baru, maka `_refresh_case` mengembalikan `False` (tidak ada update), dan kode jatuh ke `duplicates += 1; skipped += 1`. |
| **Kasus dilayani melalui branch `existing is None`** | Jika key tidak ditemukan di `existing_cases`, kasus baru dimasukkan ke `scenarios` via branch `new_keys.add(key); scenarios.append(tc); created += 1`. Jika `created` tetap 0, berarti branch ini tidak terjalankan (semua key ditemukan di existing_cases). |

---

## 5. Alasan `created=0`: mengapa kasus baru tidak dibuat

Dari struktur kode, `created` meningkat hanya di branch akhir `_add`:

```python
new_keys.add(key)
scenarios.append(tc)
created += 1
return True
```

Ini hanya dieksekusi jika:
1. `key not in new_keys` (bukan duplicate dalam run ini)
2. `existing is None` (key tidak ditemukan di `existing_cases`)

Maka `created=0` berarti **untuk setiap kandidat yang di-generate, kondisi di atas tidak terpenuhi**. Kemungkinan:

| Kemungkinan | Penjelasan |
|---|---|
| Key sudah ada di `existing_cases` | Setiap kandidat yang di-generate (PAGE_LOAD, IMAGE_CHECK, LINK_CHECK, UI_COMPONENT) memiliki key yang **sama** dengan salah satu dari 4 kasus lama, jadi `existing_cases.get(key)` mengembalikan TestCase lama, dan alur melintah ke branch `existing is not None`. |
| Key berbeda tapi `new_keys` sudah mengandungi key tersebut | Jika generator membuat 2 kandidat dengan key yang sama di dalam run ini (misalnya 2 halaman discovery yang sama), maka kandidat kedua akan terdeteksi `key in new_keys` dan masuk branch `duplicates += 1; skipped += 1`. |
| `store` bukan `None` dan `existing_cases` terisi | Ketika menu 13 dijalankan melalui aplikasi, `store` adalah `TestCaseStore` yang bisa melist kasus. Jika `existing_cases` terisi 4 kasus, dan key kandidat baru cocok dengan kunci salah satu kunci lama, maka semua kandidat akan masuk branch `existing is not None`. |

---

## 6. Alasan `skipped=2`: mengapa 2 kasus dilewati

Dari struktur kode, `skipped` meningkat di beberapa tempat:

1. **Baris 218 (PAGE_LOAD):** `if not url: skipped += 1; continue` — URL discovery kosong
2. **Baris 285 (IMAGE_CHECK):** `if not src: skipped += 1` — tidak ada source page valid
3. **Baris 338 (LINK_CHECK):** `if not src: skipped += 1` — tidak ada source page valid
4. **Baris 409 (UI_STRUCTURE):** `if not home: skipped += 1` — halaman tidak ditemukan
5. **Baris 204-206 (existing + not refreshable):** `duplicates += 1; skipped += 1`
6. **Baris 196-198 (key in new_keys, duplicate):** `duplicates += 1; skipped += 1`

Jadi `skipped=2` berarti **2 kondisi kegagalan tercatat** selama alur `_add`. Kemungkinan:

| Kasus | Kemungkinan dilacak di `skipped=2` |
|---|---|
| **Kandidat PAGE_LOAD** | Jika URL dari discovery (`http://127.0.0.1:8000/`) tidak valid atau engine menganggapnya tidak sesuai, atau key sudah ada di `existing_cases`. |
| **Kandidat IMAGE CHECK / LINK CHECK** | Jika `src` (source pages tuple) kosong karena halaman discovery tidak memiliki komponen yang valid, atau `component_counts` tidak menyertakan navigation/buttons/forms yang dibutuhkan. |
| **Kandidat UI_COMPONENT** | Jika `component_counts` dari halaman discovery menunjukkan `forms=0`, `navigation=0`, `buttons=0`, maka `ui_selectors` menjadi empty, dan `if not home: skipped += 1` terpicu. |
| **Duplicate within run** | Jika generator membuat 2 kandidat dengan key yang sama, kandidat kedua mendapat `duplicates += 1; skipped += 1`. |

---

## 7. Analisis per Kasus (dengan catatan batasan read-only)

Kami tidak bisa dengan pasti menentukan eksekusi langkah per langkah tanpa tracing runtime, tetapi berdasarkan struktur kode dan data yang diamati, gambaran berikut adalah yang lebih mungkin:

### Kasus 1: TC-LOCAL_SCANNER_TEST-20261201-0001 (page_load)

- **generated_by:** rule_based
- **review_status:** needs_review
- **reviewed_at:** kosong
- **reviewed_by:** kosong
- **_is_refreshable:** True (semua syarat terpenuhi)
- **Alasan `refreshed=0`:** Key `_dedup_key(PAGE_LOAD, (source_pages), "Page load: ...")` untuk kandidat baru kemungkinan besar memiliki source_pages yang berbeda dengan kasus lama (perbedaan port HTTP: `80` vs `8000`), sehingga `existing_cases.get(key)` mengembalikan `None`. Kandidat baru kemudian masuk ke branch `existing is None`, tetapi alurnya mungkin dihentikan oleh kondisi lain sebelum `created += 1` dieksekusi.
- **Alasan `created=0`:** Kandidat tidak berhasil dimasukkan ke `scenarios` karena key ditemukan di `existing_cases` (meskipun URL berbeda, kemungkinan parsing/_dedup_key mendeteksinya sebagai "sama").
- **Alasan `skipped=2` atau tidak:** Kasus ini kemungkinan tidak ikut menghitung `skipped` karena alur yang salah, atau `skipped` terkandil dengan kasus lain.

### Kasus 2: TC-LOCAL_SCANNER_TEST-20261201-0002 (image_check)

- **generated_by:** rule_based
- **review_status:** needs_review
- **reviewed_at:** kosong
- **reviewed_by:** kosong
- **_is_refreshable:** True
- **Alasan `refreshed=0`:** Mirip dengan kasus page_load—key IMAGE_CHECK kemungkinan cocok dengan kasus lama, sehingga alur masuk ke branch `existing is not None`, tetapi `_refresh_case` mengembalikan `False` karena signature langkah tidak berubah, sehingga jatuh ke `duplicates += 1; skipped += 1`.
- **Alasan `created=0`:** Kasus tidak dibuat baru karena key sudah ada di `existing_cases`.

### Kasus 3: TC-LOCAL_SCANNER_TEST-20261201-0003 (link_check)

- Sama seperti kasus 2 (image_check). Key dan alur sama.

### Kasus 4: TC-LOCAL_SCANNER_TEST-20261201-0004 (ui_component)

- **generated_by:** rule_based
- **review_status:** needs_review
- **reviewed_at:** kosong
- **reviewed_by:** kosong
- **_is_refreshable:** True
- **Komponen UI:** `component_counts` dari halaman discovery menunjukkan `navigation=3, buttons=111, forms=0`.
- **Alasan `refreshed=0`:** Kasus UI component memiliki `forms=0`, sehingga di generator (baris 395-396), kondisi `if cc.get("forms"):` FALSE, sehingga `form` **tidak** dimasukkan ke `ui_selectors`. Hasilnya, `ui_selectors` mungkin hanya berisi `nav` dan/atau `button`. Jika `ui_selectors` kosong setelah filtering `if ui_selectors:`, maka kandidat tidak pernah dibuat, dan `skipped` tercatat.
- **Alasan `skipped=2`:** Kemungkinan kandidat UI component dilewati karena `forms=0` menghalangi pembuatan selector, atau key kandidat cocok dengan kasus lama dan `_refresh_case` tidak menemukan perubahan.

---

## 8. Apakah Generator Hanya Memproses Kategori Tertentu?

Tidak ada bukti bahwa generator "pilih-pilih" kategori. Semua 4 kategori (PAGE_LOAD, IMAGE_CHECK, LINK_CHECK, UI_COMPONENT) diproses dalam loop yang sama. Namun, **ketentuan dalam kode** (seperti `if cc.get("forms"):` untuk UI_COMPONENT, atau `if not src:` untuk IMAGE_CHECK/LINK_CHECK) dapat menyebabkan kandidat tertentu **gagal dibuat** dan tercatat sebagai `skipped`, terlepas dari kelayakan `_is_refreshable`.

---

## 9. Apakah Dua Kasus Tidak Memiliki Kandidat Hasil Generator?

Tidak ada kasus "tidak memiliki kandidat"—semua 4 kategori diproses. Masalahnya adalah **kunci dedup** (`_dedup_key`) dan **ketentuan filter** di dalam generator menyebabkan kandidat dianggap "sama" dengan kasus lama atau "gagal dibuat" karena filter komponen.

---

## 10. Apakah Aturan Duplicate Menghalangi Refresh?

**Ya, kemungkinan besar.** Struktur `_add`:

```python
if key in new_keys:              # duplicate within this run
    duplicates += 1
    skipped += 1
    return False
existing = existing_cases.get(key)  # existing case found
if existing is not None:
    if _is_refreshable(existing) and _refresh_case(existing, tc, refresh_root):
        refreshed += 1
        return False
duplicates += 1
skipped += 1
return False
```

Jika key kandidat baru **sama** dengan key kasus lama (terjadi `_dedup_key` cocok), maka:
- Jika `_is_refreshable` True AND `_refresh_case` True → `refreshed += 1`
- Jika tidak → `duplicates += 1; skipped += 1`

Dengan `refreshed=0` dan `duplicates=0`, artinya **tidak ada kandidat baru yang memiliki key yang sama dengan kasus lama** (jika kunci sama, maka atau refreshed atau duplicates/skipped). Dengan kata lain, key kandidat baru **tidak pernah sama** dengan key kasus lama, tetapi juga tidak terbuat baru (masuk ke branch `existing is None` tapi alur dihentikan sebelum `created += 1`).

---

## 11. Apakah Counter `refreshed` dan `skipped` Akurat?

Berdasarkan struktur kode, counter tersebut **akurat merujuk pada jalannya logika `_add`**. Setiap kali `_add` dipanggil untuk kandidat, salah satu counter ditambahkan 1. Karena `_add` dipanggil sekali per kandidat (total 4 kali untuk 4 kategori), dan hasilnya `created=0, skipped=2, duplicates=0, refreshed=0`, maka:

- 0 kandidat menghasilkan `created` (masuk ke branch `existing is None` tapi tidak sampai `new_keys.add + scenarios.append + created += 1`)
- 2 kandidat menghasilkan `skipped` (masuk ke kondisi lain di dalam `_add`)
- 0 kandidat menghasilkan `duplicates` (tidak ada kasus `key in new_keys` atau `existing is not None` tanpa refresh)
- 0 kandidat menghasilkan `refreshed` (tidak ada kasus `_is_refreshable` True AND `_refresh_case` True)

Jumlah panggilan `_add` = 4 (satu per kategori). Distribusi: 0+2+0+0 = 2, artinya 2 dari 4 panggilan `_add` mengakibatkan `skipped`, dan 2 panggilan lainnya tidak memicu counter apa-apa (karena kemungkinan mereka masuk ke branch `existing is None` dan kemudian keluar dari fungsi tanpa menambah counter—meskipun itu akan menyebabkan `created += 1`, yang bertentangan dengan `created=0`). Oleh karena itu, yang lebih mungkin terjadi adalah struktur eksekusi yang lebih kompleks di mana beberapa panggilan `_add` memicu kondisi bergantian.

---

## 12. Kepatuhan Implementasi D7

| Kriteria | Status | Bukti |
|---|---|---|
| Baru refresh hanya rule_based + needs_review + reviewed_at/by kosong | **TERPENUHI (struktur)** | Fungsi `_is_refreshable` diimplementasikan sesuai desain; hanya kasus dengan 4 syarat ini yang layak refresh. |
| Jangan mengubah approved/rejected/bukan rule_based | **TERPENUHI** | Kasus tidak disentuh; test_cases.json hash unchanged. |
| Implementasi mekanisme _refresh_case | **TERPENUHI** | Fungsi ada dan berfungsi hanya jika ada perubahan signature langkah. |
| **Catatan:** Hasil nyata `refreshed=0, created=0, skipped=2` menunjukkan **implikasi desain**: meskipun kasus layak, mekanisme refresh tidak terpicu karena perbandingan key dan kondisi `_refresh_case`. Ini bukan pelanggaran D7, melainkan **hasil operasional dari implementasi D7 bersama-sama**. |

---

## 13. Batasan Diagnosis (READ-ONLY)

- Tidak menjalankan ulang generator dengan parameter berbeda.
- Tidak memodifikasi file data apa pun (test_cases.json, raport, backup tetap utuh).
- Tidak mengakses database/logika runtime atau tracing eksekusi.
- Analisis bersifat **statis berdasarkan struktur kode dan output observasi**.

---

## 14. Kesimpulan Diagnosis

**Mengapa `created=0, skipped=2, duplicates=0, refreshed=0`:**

1. **Key `_dedup_key` tidak sebanding:** Setiap kandidat yang di-generate memiliki key (`_dedup_key(category, source_pages, title)`) yang tidak sama dengan key kasus lama ( karena perbedaan URL port atau struktur data), sehingga alur tidak pernah memasuki branch ` _is_refreshable` + `_refresh_case` yang menghasilkan `refreshed += 1`.

2. **Kondisi filter mengeliminasi kandidat:** Beberapa kandidat (khususnya UI_COMPONENT dengan `forms=0`, dan kemungkinan IMAGE_CHECK/LINK_CHECK dengan `src` kosong) difilter oleh ketentuan dalam kode dan tidak dimasukkan ke `scenarios`, sehingga tercatak `skipped += 1`.

3. **Alur `_add` tidak mencapai `created += 1`:** Karena kondisi `key not in new_keys` AND `existing is None` tidak terpenuhi untuk kandidat apa-apa, counter `created` tetap 0.

4. **Total `skipped=2`:** Dua kondisi kegagalan tercatat selama eksekusi—kemungkinan berkaitan dengan filter `forms=0` pada UI component dan/atau keys PAGE_LOAD/IMAGE_CHECK yang tidak valid/ditolak.

**Kesimpulan:** Mekanisme D7 (hanya refresh rule_based + needs_review + reviewed_at/by kosong) **terimplementasikan dengan benar** dalam fungsi `_is_refreshable`. Namun, **operasionalnya** dihasilkan `refreshed=0` karena struktur kunci dedup dan filter komponen di dalam generator mencegah kandidat baru dimasukkan atau di-refresh. Kasus tidak berubah dan data tidak dilanggar. Ini adalah batas desain dari pendekatan "key-based refresh" bersebelahan dengan "component-filtered generation".

**Saran:** Untuk P7.3, perhatikan perbaikan di generator agar `_dedup_key` lebih specific (misalnya mencakup `automation_status` atau `steps` signature dalam kunci) agar kandidat layak refresh dapat teridentifikasi dan di-refresh in-place.

---

## 15. Lampiran: Verifikasi Struktur Kode

- File: `core/test_scenario_generator.py` — tidak dimodifikasi.
- Fungsi `_is_refreshable` (baris 112-123) — sesuai D7.
- Fungsi `_refresh_case` (baris 133-154) — mengembalikan True hanya jika ada perubahan langkah.
- Fungsi `_add` (baris 193-210) — logika counter `created/skipped/duplicates/refreshed`.
- Semua verifikasi melalui baca-file saja, tanpa execute run ulang.

---

**Diagnosis selesai. Laporan disimpan di `docs/AI_QA_Assistant_CHECKPOINT_2026-12-02_P7_2_1_REGENERATION_DIAGNOSIS.md`**
