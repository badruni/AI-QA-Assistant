# AI QA Assistant — Checkpoint 7.10: Diagnosis Scenario Generator Error

**Document ID:** AI_QA_Assistant_CHECKPOINT_2026-12-04_SCENARIO_GENERATOR_DIAGNOSIS
**Date:** 4 December 2026 (Asia/Jakarta)
**Checkpoint type:** Read-only diagnosis
**Protocol applied:** `docs/OPENCODE_WORKING_PROTOCOL.md` v1.1
**Mode:** Read-only. No source code, test, configuration, or DataRoot change.

---

## 1. Ringkasan

Error `'types.SimpleNamespace' object has no attribute 'get'` pada menu 13 berasal dari **satu pemanggilan `.get()` yang tidak di-guard** di `agent.py:1430`, setelah objek `discovery` dikonversi dari `dict` menjadi `types.SimpleNamespace` di `agent.py:1383`. Ini adalah bug integrasi antarmodul (UI layer), bukan bug pada parser report atau Scenario Generator.

## 2. Sumber Data (Unified QA Report)

- Path: `C:\Users\ASUS\AI_QA_Assistant_Data\projects\LOCAL_SCANNER_TEST\reports\unified_qa_20261201T102555_668840Z_87d0b665.json`
- `inspection_type`: `unified_qa`, `schema_version`: 1
- `result.website_discovery`: 1 halaman, `component_counts` berisi 8 kunci (headings, navigation, links, buttons, forms, inputs, images, card_candidates)
- `result.frontend.image_results`: 11 item
- `result.frontend.link_results`: 12 item
- `result.generic_uat`: 1 halaman
- `result.authentication_discovery.classification`: `NO_LOGIN_DETECTED`

Struktur report valid dan lengkap. Tidak ada masalah pada data.

## 3. Call Chain sampai Lokasi Error

```
agent.py:main()
  └─ agent.py:run_ai_scenario_menu(active_project_id)          [menu 13]
       ├─ reports = sorted(glob "unified_qa_*.json")            [agent.py:1349]
       ├─ report = json.load(reports[0])                        [agent.py:1360]
       ├─ result = report.get("result") or {}                   [agent.py:1364]   (dict)
       ├─ discovery = result.get("website_discovery")           [agent.py:1365]   (dict)
       ├─ if not isinstance(discovery, dict) or not discovery.get("pages"): ... [agent.py:1366]  (OK, discovery is dict here)
       ├─ frontend = result.get("frontend") or {}               [agent.py:1367]   (dict)
       ├─ discovery = _as_objects(discovery)                    [agent.py:1383]   (SimpleNamespace)  ← konversi
       ├─ image_results = _as_objects(frontend.get("image_results") or [])  [agent.py:1384]
       ├─ link_results = _as_objects(frontend.get("link_results") or [])    [agent.py:1385]
       ├─ generic_uat = _as_objects(result.get("generic_uat"))             [agent.py:1386]
       ├─ auth_result = _as_objects(result.get("authentication_discovery")) [agent.py:1387]
       ├─ store = TestCaseStore(project_dir, active_project_id) [agent.py:1388]
       ├─ print("Sumber data :", reports[0].name)               [agent.py:1393]
       ├─ print("Halaman     :", len(discovery.get("pages") or []))  [agent.py:1430]  ← ERROR
       ...
```

## 4. File dan Baris Kode Penyebab

**File:** `agent.py`
**Baris:** 1430

```python
print("Halaman     :", len(discovery.get("pages") or []))
```

Pada baris 1383, `discovery` telah dikonversi:

```python
discovery = _as_objects(discovery)
```

dan `_as_objects` mengubah `dict` menjadi `types.SimpleNamespace` secara rekursif. Sehingga `discovery` pada baris 1430 adalah `SimpleNamespace`, yang tidak memiliki metode `.get()`.

## 5. Tipe Data Aktual vs Tipe yang Diharapkan

| Lokasi | Variabel | Tipe aktual | Tipe yang diasumsikan kode |
| --- | --- | --- | --- |
| agent.py:1365 | `discovery` (sebelum konversi) | `dict` | `dict` ✓ |
| agent.py:1366 | `discovery.get("pages")` | `dict.get` | OK ✓ |
| agent.py:1383 | `discovery = _as_objects(discovery)` | `SimpleNamespace` | — |
| agent.py:1430 | `discovery.get("pages")` | `SimpleNamespace` (no `.get`) | **ERROR** ✗ |

Tipe yang seharusnya digunakan setelah konversi: akses atribut (`discovery.pages`) atau `getattr(discovery, "pages", None)`.

## 6. Root Cause (didukung bukti)

1. `agent.py:1365-1366` memvalidasi `discovery` sebagai `dict` dan memanggil `.get("pages")` — benar pada titik ini.
2. `agent.py:1383` mengonversi `discovery` ke `SimpleNamespace` agar sesuai kontrak `core/test_scenario_generator.py` (yang mendukung `dict` dan attribute access).
3. `agent.py:1430` **lupa** bahwa konversi sudah terjadi dan masih memanggil `.get("pages")`, yang tidak ada pada `SimpleNamespace`.

Ini adalah ketidakkonsistenan dalam satu fungsi: konversi dilakukan di tengah, tetapi pemanggilan berikutnya tidak disesuaikan. Bukan bug pada parser report (JSON valid), bukan bug pada Scenario Generator (menerima SimpleNamespace dengan benar), dan bukan bug pada data.

## 7. Solusi Minimal yang Direkomendasikan (belum diterapkan — diagnosis read-only)

Ganti baris 1430 dengan akses atribut yang aman:

```python
print("Halaman     :", len(getattr(discovery, "pages", None) or []))
```

atau, karena `discovery` pasti SimpleNamespace setelah konversi:

```python
print("Halaman     :", len(discovery.pages or []))
```

Solusi minimal ini hanya menyentuh 1 baris dan tidak mengubah kontrak data.

## 8. Test Regresi yang Perlu Dilakukan

- Unit test untuk `run_ai_scenario_menu` (atau fungsi ekstraksi) yang memuat report Unified QA nyata (fixture) dan memverifikasi bahwa baris "Halaman" dicetak tanpa exception.
- Test yang memastikan `_as_objects` output tidak dipanggil dengan `.get()` setelah konversi (lint/static check).
- Regression test pada `tests/test_scenario_generator.py` sudah mencakup SimpleNamespace pages; tidak perlu perubahan.

## 9. Catatan

- Tidak ada perubahan source code dilakukan dalam diagnosis ini.
- Tidak ada Unified QA atau Scenario Generator yang dijalankan ulang.
- Tidak ada DataRoot yang dimodifikasi.
- Tidak ada commit atau push.
- Hentikan pekerjaan setelah diagnosis.
