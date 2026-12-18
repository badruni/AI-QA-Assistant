# AI QA Assistant — Checkpoint: OFFICE-LAPTOP-11 Regression Consolidation & Viewer Lifecycle Assessment (PASS WITH LIMITATIONS)

| Field | Value |
|---|---|
| Document | `docs/AI_QA_ASSISTANT_CHECKPOINT_OFFICE_LAPTOP_11_REGRESSION_LIFECYCLE_ASSESSMENT_20261214.md` |
| Date and time | 2026-12-14 11:30:00 +07:00 (Asia/Jakarta) |
| Machine | OFFICE-LAPTOP-01 (Windows 10 Pro 19045) |
| Phase and active task | OFFICE-LAPTOP-11 — Regression Consolidation & Viewer Lifecycle Assessment |
| Task status | **PASS WITH LIMITATIONS** — regresi non-browser hijau via runner resmi; lifecycle viewer masih memiliki risiko potensial pada tingkat aplikasi |
| Protocol applied | `docs/OPENCODE_WORKING_PROTOCOL.md` v1.1 |
| Repository | `C:\Users\rbz-01-pc\Projects\AI-QA-Assistant` |
| Branch | `master` |
| HEAD | `cd5f2808e3e8181dac222fa2be92d3cad62e4c41` |
| Related checkpoint | OFFICE-LAPTOP-08 (baseline), OFFICE-LAPTOP-09 (Group E diagnosis), OFFICE-LAPTOP-10 (Group E remediation) |

---

## 1. Identitas Repository, Branch, HEAD, Environment

| Item | Nilai | Label |
|---|---|---|
| Repository root | `C:/Users/rbz-01-pc/Projects/AI-QA-Assistant` | VERIFIED |
| Branch | `master` (sesuai expected) | VERIFIED |
| HEAD | `cd5f2808e3e8181dac222fa2be92d3cad62e4c41` (sesuai baseline) | VERIFIED |
| Upstream `origin/master` | sama dengan HEAD | VERIFIED |
| Python | `.venv-scanner\Scripts\python.exe` — Python 3.14.10 | VERIFIED |
| Tkinter / Tcl | tersedia; Tk 9.0, patchlevel 9.0.4 | VERIFIED |
| Pillow | tidak terpasang (tidak diinstal, tidak dibutuhkan) | VERIFIED |

---

## 2. Preflight Git

Pemeriksaan dilakukan sebelum pekerjaan (2026-12-14 11:12:03 +07:00):

| # | Pemeriksaan | Hasil awal | Label |
|---|---|---|---|
| 1 | Repository root | `C:/Users/rbz-01-pc/Projects/AI-QA-Assistant` | VERIFIED |
| 2 | Branch aktif | `master` | VERIFIED |
| 3 | HEAD | `cd5f2808e3e8181dac222fa2be92d3cad62e4c41` | VERIFIED |
| 4 | Upstream `origin/master` | sama dengan HEAD (tanpa ahead/behind) | VERIFIED |
| 5 | `git status -sb` | `## master...origin/master` + 2 modified (OFFICE-10) | VERIFIED |
| 6 | Tracked modified | 2 (keduanya perubahan OFFICE-10, sengaja dipertahankan) | VERIFIED |
| 7 | Staged | 0 | VERIFIED |
| 8 | Untracked | 122 (belum diubah selama checkpoint ini) | VERIFIED |
| 9 | Pekerjaan pengguna tertimpa | Tidak ada tracked file yang ditimbuh/ditimpa | VERIFIED |

Tidak ada operasi jaringan, fetch, branch switch, commit, push, merge, atau operasi Git destruktif. Semua perintah Git bersifat read-only.

---

## 3. Referensi OFFICE-LAPTOP-10

Perubahan OFFICE-LAPTOP-10 (sudah direview, **dipertahankan, tidak dikembalikan**):

| File | Perubahan | Alasan |
|---|---|---|
| `core/document_viewer.py:517` | `tk.PhotoImage(file=...)` → `tk.PhotoImage(master=self.root, file=...)` | Image terikat ke interpreter Tcl milik viewer, bukan `_default_root` global |
| `tests/test_b2_5_document_viewer_path_safety.py:167` | `self.addCleanup(viewer.root.destroy)` | Root viewer dibersihkan setelah tes, mencegah polusi `_default_root` lintas-tes |
| `tests/test_b2_5_document_viewer_path_safety.py:307` | `self.addCleanup(viewer.root.destroy)` | Sama di atas, legacy compatibility tes |

Tidak ada perubahan tambahan yang dilakukan selama checkpoint OFFICE-LAPTOP-11 (hanya inspeksi read-only + eksperimen isolasi di temp).

---

## 4. Metode Subset Regresi dan Alasan Eksklusi Test

Subset regresi non-browser sama persis dengan OFFICE-LAPTOP-10 / OFFICE-LAPTOP-08:

- **69 modul** `tests/test_*.py` (semua modul tes non-browser)
- **10 ID tes eksplisit** non-browser dari `tests.test_demo_output_quality.py`
- Total **79 argumen**, **861 tes**

### Alasan eksklusi (aturan keselamatan — tidak diubah):

| Modul yang dikecualikan | Jumlah tes | Alasan |
|---|---|---|
| `tests/test_playwright_integration.py` | 3 | Meluncurkan Chromium nyata |
| `tests/test_checkpoint_k_component_behavior.py` | 7 | Meluncurkan Chromium nyata |
| `tests/test_screenshot_viewport_metadata.py` | 26 | Salah satu tes meluncurkan Chromium nyata |
| `tests/test_qa_playground_browser_e2e.py` | 16 | Meluncurkan Chromium nyata |
| `tests/test_manual_browser_session.py` | 0 via unittest | Untracked, pytest-style, `import sys` hilang, browser nyata |
| `test_demo_output_quality...test_execution_evidence_linkage_e2e` | 1 | Menjalankan engine → Chromium nyata |

Total tes yang **tidak** dieksekusi dalam subset ini: 52 tes real-browser + 1 E2E browser. Ini sengaja dikecualikan agar tidak melanggar aturan "jangan menjalankan browser nyata tanpa mock". 10 tes non-browser dari `test_demo_output_quality.py` **pertahankan** dan dieksekusi sebagai bagian subset.

### Runner yang dipakai
`tools/run_tests_isolated.py` (runner resmi proyek): membuat temp DataRoot sebelum import, menulis `runner_marker.txt`, menetapkan `AI_QA_TEST_RUNNER_ACTIVE=1`, lalu menjalankan `python -m unittest <argumen>`. Runner memproses argumen modul dan ID tes secara langsung, sehingga 5 modul browser + test_demo_output_quality (seluruhnya) tidak masuk ke daftar argumen — tes browser dan e2e **tidak ikut dieksekusi**.

DataRoot: temp terisolasi di luar repository dan di luar DataRoot pengguna. Runner mengelola temp root-nya sendiri dan membersihkannya di `finally`.

---

## 5. Perintah, Output, dan Exit Code Aktual

Perintah yang dijalankan (skrip pembangun argumen ada di temp, bukan repository):

```
.venv-scanner\Scripts\python.exe tools/run_tests_isolated.py \
  <69 modul tes non-browser> \
  <10 ID tes non-browser test_demo_output_quality> \
  -v
```

Env: `AI_QA_DATA_DIR` (temp terisolasi), `AI_QA_TEST_RUNNER_ACTIVE=1`.

### Hasil aktual (dari log lengkap):

```
Ran 861 tests in 88.907s
OK (skipped=1)
```

- Tes ditemukan/dijalankan: **861** (69 modul = 851 tes + 10 tes demo eksplisit)
- Passed: **860**
- Failed: **0**
- Errors: **0**
- Skipped: **1**
- Exit code: **0**

Satu tes yang di-skip:
- `tests.test_scenario_generator_ui_type.TestScenarioGeneratorUIType.test_real_report_shape` — alasan `'Real unified_qa report not available.'` (pre-existing, tidak terkait perubahan OFFICE-10/11).

Catatan output: dua baris `[LOG ERROR] Sanitization failed. Log entry not written.` muncul di akhir (teardown logger). Ini **bukan** kegagalan test; tidak ada nilai rahasia dalam output; tidak diklasifikasikan sebagai kegagalan test (selaras dengan catatan OFFICE-08).

Log lengkap disimpan di temp (isolasi): lihat bagian 11.

---

## 6. Hasil Perbandingan OFFICE-08 dan OFFICE-10

| Metrik | OFFICE-LAPTOP-08 (baseline, sebelum remediasi) | OFFICE-LAPTOP-10 (langsung unittest) | OFFICE-LAPTOP-11 (runner resmi, ini) |
|---|---|---|---|
| Tes dieksekusi | 861 | 861 | **861** |
| Passed | 855 | 860 | **860** |
| Failure entries | 5 (4 Group E + 1 runner isolation) | 1 (runner isolation) | **0** |
| Errors | 0 | 0 | **0** |
| Skipped | 1 | 1 | **1** |
| Exit code | 1 | 1 | **0** |
| Group E (`test_drawn_image...` ×3, `test_preview_zoom...`) | 4 failure | 0 | **0** |
| `test_isolated_runner` | failure (ENVIRONMENT ISSUE) | failure (ENVIRONMENT ISSUE) | **PASS** (runner_marker terpenuhi) |

**Interpretasi:**
- Kehilangan 4 failure Group E berkat perbaikan OFFICE-10 (`master=self.root` + cleanup root di tes).
- Kehilangan failure `test_isolated_runner` berkat pemakaian runner resmi (marker `runner_marker.txt` terpenuhi); ini bukan regresi produk tetapi environment harness yang sekarang teratasi dengan benar.
- Subset regresi non-browser sekarang **hijau penuh** (exit 0), kecuali 1 skip pre-existing (`test_real_report_shape`) yang tidak terkait perubahan apa pun.

---

## 7. Temuan Viewer Lifecycle (Part B — Inspeksi Read-Only)

Inspeksi terhadap `agent.py`, `open_document_viewer()`, `DocumentViewer`, `mainloop()`, dan penutupan window. Semua bersifat read-only; tidak ada modifikasi kode.

### 7.1 Referensi kode yang diperiksa

| Lokasi | Isi relevan |
|---|---|
| `core/document_viewer.py:168-194` | `DocumentViewer.__init__`: `self.root = tk.Tk()` (baris 186), lalu `_draw_page()` (baris 194) |
| `core/document_viewer.py:517` | `tk.PhotoImage(master=self.root, ...)` (perbaikan OFFICE-10) |
| `core/document_viewer.py:530-535` | `except (... tk.TclError):` → teks fallback, **dipertahankan** |
| `core/document_viewer.py:566-567` | `show()`: `self.root.mainloop()` |
| `core/document_viewer.py:570-574` | `open_document_viewer()`: memanggil `DocumentViewer(...).show()`, tangkap `tk.TclError` |
| `agent.py:1512` dan `:1534` | Dua pemanggilan `open_document_viewer(...)`, **tanpa** `destroy()` sesudahnya |

### 7.2 Jawaban terhadap 7 pertanyaan

| # | Pertanyaan | Jawaban | Klasifikasi | Bukti |
|---|---|---|---|---|
| 1 | Apakah `open_document_viewer()` selalu membuat root baru? | **Ya.** Setiap panggilan membuat `tk.Tk()` baru di `__init__` baris 186. | CONFIRMED (perilaku, bukan defect) | Eksperimen isolasi: `v1.root is v2.root = False`, dua root berbeda |
| 2 | Apakah root dihancurkan ketika window ditutup? | **Bergantung pada handler default window-close.** Tidak ada `WM_DELETE_WINDOW`/`protocol`/`destroy()` eksplisit di `show()` atau `open_document_viewer()`. Secara default Tkinter, menutup window memanggil `root.destroy()`. | POTENTIAL RISK | Tidak ada `destroy()` di `document_viewer.py`/`agent.py`; hanya di tes |
| 3 | Apakah `mainloop()` kembali setelah window ditutup? | **Ya.** Default Tkinter: `destroy()` window mengakhiri `mainloop()`. Tidak ada kode yang mencegahnya. | NO ISSUE FOUND | `show()` baris 567 hanya memanggil `mainloop()` |
| 4 | Apakah root dapat tertinggal dan menjadi `tk._default_root`? | **Ya, dalam kondisi tertentu.** Root pertama menjadi `_default_root` dan **tidak ditimpa** oleh root kedua selama root pertama hidup. `_default_root` direset ke `None` hanya saat root tersebut `destroy()`. Jika root tidak pernah dihancurkan, `_default_root` tetap menunjuk ke root itu. | POTENTIAL RISK | Eksperimen isolasi: setelah viewer 1, `_default_root = v1.root`; setelah viewer 2, `_default_root` masih `v1.root` (belum ditimpa) |
| 5 | Apakah ada kemungkinan konflik jika viewer dibuka kembali dalam satu proses? | **Ya.** Dua root aktif bersamaan. Sebelum OFFICE-10, `PhotoImage` tanpa `master` pada viewer kedua ikat ke `_default_root` (root pertama) → `TclError`. Setelah OFFICE-10, gambar ikat ke root masing-masing (termitigasi), tetapi multi-root tetap ada. | POTENTIAL RISK (termitigasi sebagian) | Diagnosis OFFICE-09 + perbaikan OFFICE-10 |
| 6 | Apakah cleanup dapat dilakukan tanpa mengganggu alur aplikasi? | **Ya.** Menambahkan `try/finally` dengan `viewer.root.destroy()` setelah `mainloop()` kembali aman, karena `mainloop` sudah kembali (window sudah ditutup). Tidak mengganggu alur pemanggil. | NO ISSUE FOUND (aman dilakukan) | Analisis kode; `agent.py` adalah CLI sequential (input() antar pemakaian) |
| 7. | Apakah masalah sudah diselesaikan oleh mekanisme lifecycle yang ada? | **Sebagian saja.** `master=self.root` menyelesaikan konflik gambar antar-root; cleanup tes menyelesaikan polusi lintas-tes. Tapi `open_document_viewer` masih belum memiliki `destroy()` eksplisit setelah `mainloop()`, dan multi-root tetap bisa terjadi jika viewer dibuka tanpa menutup yang lama. | POTENTIAL RISK (tersisa di tingkat aplikasi) | Kode `agent.py` + `document_viewer.py` tidak ada destroy eksplisit |

### 7.3 Hasil eksperimen isolasi lifecycle

Skrip: `office11_lifecycle_probe.py` (temp, luar repo). Membuka dua `DocumentViewer` berturut-turut dalam satu proses dan memantau `tk._default_root`:

```
SEBELUM viewer 1: _default_root=None
SETELAH viewer 1: _default_root=Tk (alive, title "Print Preview - Lifecycle"); v1.root is _default_root = True
SETELAH viewer 2: _default_root=Tk (masih v1.root); v2.root is _default_root = False; v1.root is v2.root = False
SETELAH v1.root.destroy(): _default_root=None (direset saat destroy)
SETELAH v2.root.destroy(): _default_root=None
```

**Interpretasi:** Setiap panggilan `DocumentViewer` membuat root baru; root pertama (bukan yang terakhir) yang menjuang `_default_root` selama hidup; root tidak pernah ditimpa oleh root berikutnya. Root yang dihancurkan mereset `_default_root` ke `None`. Jika root tidak pernah dihancurkan (mis. `mainloop` keluar tanpa destroy), `_default_root` bisa menaruh referensi root yang sudah tidak valid — inilah akar potensi konflik viewer kedua.

---

## 8. Klasifikasi Risiko dan Bukti Pendukung

| # | Temuan | Klasifikasi | Bukti pendukung | Tingkat keyakinan |
|---|---|---|---|---|
| 1 | `tk.PhotoImage` tanpa `master` di `document_viewer.py:517` (sebelum OFFICE-10) | CONFIRMED DEFECT (sudah diperbaiki OFFICE-10) | OFFICE-09: `TclError: image "pyimageN does not exist`; perbaikan `master=` membuat 22/22 tes lulus | TINGGI |
| 2 | Tes `test_b2_5` bocorkan root Tk (sebelum OFFICE-10) | CONFIRMED DEFECT (sudah diperbaiki OFFICE-10) | OFFICE-09: `_default_root` hidup setelah tes; `addCleanup destroy` menyelesaikan | TINGGI |
| 3 | `open_document_viewer` tidak `destroy()` root setelah `mainloop` | POTENTIAL RISK | Tidak ada `destroy()` di `document_viewer.py`/`agent.py`; bergantung pada default window-close | SEDANG |
| 4 | Multi-root Tk dalam satu proses jika viewer dibuka berulang | POTENTIAL RISK (termitigasi gambar oleh OFFICE-10) | Eksperimen isolasi: 2 root aktif bersamaan; gambar kini terikat ke root masing-masing | SEDANG |
| 5 | `_default_root` tertinggal jika root tidak pernah dihancurkan | POTENTIAL RISK | Eksperimen: `_default_root` hanya reset saat `destroy()` | SEDANG |
| 6 | Pillow tidak terpasang sebagai penyebab Group E | BUKAN penyebab (NO ISSUE) | `tk.PhotoImage` baca PNG tanpa Pillow; `A_PHOTO_OK= 1365x768` | TINGGI |
| 7 | Environment Tk/display sebagai penyebab Group E | BUKAN penyebab (NO ISSUE) | Tk 9.0.4 berfungsi; canvas + image OK dengan root tunggal | TINGGI |

---

## 9. Rekomendasi Implementasi Berikutnya (belum diimplementasikan)

### 9.1 Perbaikan lifecycle viewer di `open_document_viewer()` (disarankan)

Tambahkan `destroy()` eksplisit pada root setelah `mainloop()` kembali, sehingga root tidak pernah tertinggal sebagai `_default_root` walaupun window ditutup melalui path lain atau program keluar dari loop:

```python
def open_document_viewer(project_id, document_id, client_id=None):
    try:
        viewer = DocumentViewer(project_id, document_id, client_id=client_id)
        viewer.show()
    except tk.TclError as exc:
        raise RuntimeError("A4 Print Preview membutuhkan sesi desktop Windows aktif.") from exc
    finally:
        # Pastikan root Tk selalu dibersihkan setelah preview ditutup,
        # agar tidak tertinggal sebagai tk._default_root bagi pemakaian berikutnya.
        try:
            viewer.root.destroy()
        except tk.TclError:
            pass
```

**Catatan:** Ini adalah usulan untuk checkpoint implementasi terpisah (bukan bagian OFFICE-LAPTOP-11). Harus diuji setelah diimplementasikan untuk memastikan tidak membangkitkan regresi pada `agent.py` atau tes viewer.

### 9.2 Pertimbangan arsitektur (panjang waktu)

Pembuatan `tk.Tk()` baru setiap panggilan `DocumentViewer` (`__init__` baris 186) menimbulkan multi-root dalam satu proses. Pertimbangkan `tk.Toplevel` yang bertindakan pada root aplikasi tunggal jika aplikasi akan membuka viewer berulang kali dalam satu sesi. Perubahan ini lebih luas dan perlu evaluasi desain terpisah.

### 9.3 Tes yang perlu ditambahkan (jika implementasi lanjutan disetujui)

- Tes yang membuka dua `DocumentViewer` berturut-turut dalam satu proses dan memastikan tidak ada `TclError` pada gambar kedua (regresi Group E).
- Tes yang memastikan `tk._default_root` dibersihkan (`None` atau root valid) setelah viewer ditutup.
- Tes aplikasi yang memanggil `open_document_viewer()` dua kali dalam satu proses CLI.

---

## 10. Verifikasi Tidak Ada Perubahan Source

Semua inspeksi selama OFFICE-LAPTOP-11 bersifat read-only. Tidak ada source, test, atau konfigurasi yang diubah selama checkpoint ini. Perubahan yang ada adalah hanya 2 file OFFICE-LAPTOP-10 yang sengaja dipertahankan.

Verifikasi `git diff` pada akhir pekerjaan (Bagian 12) menunjukkan hanya 2 file OFFICE-10, tidak ada tambahan perubahan dari OFFICE-11.

---

## 11. Isolasi DataRoot dan Perlindungan VIEWER16C

| Aspek | Bukti | Label |
|---|---|---|
| DataRoot regresi | Temp terisolasi (`run_tests_isolated.py` membuat `ai_qa_test_*` di sistem temp, dibersihkan otomatis di `finally`); skrip pembuat membuat temp tambahan kosong di luar repo | VERIFIED |
| Di luar repository | Ya | VERIFIED |
| Di luar DataRoot pengguna | Ya (bukan `AI_QA_DATA_DIR` pengguna) | VERIFIED |
| Folder `VIEWER16C` | Tidak dibaca, ditulis, dipindahkan, atau dihapus | VERIFIED |
| Path `VIEWER16C` dalam source/test/laporan | Tidak ada | VERIFIED |
| Browser nyata / scanner eksternal | Tidak dijalankan (52 tes browser + 1 e2e dikecualikan) | VERIFIED |
| Dependency baru | Tidak diinstal (Pillow tidak dipasang) | VERIFIED |
| Temp artefak dipertahankan | Skrip dan log di temp untuk bukti; tidak dihapus sebelum laporan selesai | VERIFIED |

Catatan: skrip pembuat argumen menggunakan `tempfile.mkdtemp()` tanpa argumen `dir` (sistem temp, bukan subfolder `%TEMP%\opencode`). Ini tetap terisolasi di luar repository dan di luar DataRoot pengguna. Untuk konsistensi dengan preferensi protokol, tes selanjutnya disarankan menggunakan subfolder `%TEMP%\opencode`.

---

## 12. Git Status Akhir

Pemeriksaan setelah pekerjaan (2026-12-14 11:30:00 +07:00):

| Pemeriksaan | Sebelum | Sesudah | Label |
|---|---|---|---|
| Branch | `master` | `master` | VERIFIED |
| HEAD | `cd5f280...` | `cd5f280...` | VERIFIED |
| Tracked modified | 2 (OFFICE-10) | 2 (OFFICE-10, sama) | VERIFIED |
| Staged | 0 | 0 | VERIFIED |
| Untracked | 122 | 122 (belum berubah; laporan belum disimpan saat pemeriksaan) | VERIFIED |
| `git diff --name-only` | 2 file OFFICE-10 | 2 file OFFICE-10 (sama) | VERIFIED |
| Source/test/config berubah selama OFFICE-11 | — | Tidak ada | VERIFIED |
| Credential / secret dalam diff atau laporan | — | Tidak ada | VERIFIED |
| DataRoot pengguna / `VIEWER16C` disentuh | — | Tidak | VERIFIED |
| Commit / push / branch change | — | Tidak dilakukan | VERIFIED |

Laporan checkpoint ini akan menjadi berkas baru (untracked) setelah disimpan. Tidak ada tracked file lain yang berubah.

---

## 13. Kesimpulan

**Status: PASS WITH LIMITATIONS.**

1. **Regresi non-browser konsolidasi: lulus.** Via runner resmi `tools/run_tests_isolated.py`, subset 861 tes (69 modul + 10 tes demo non-browser) hasilnya **860 passed, 0 failed, 0 error, 1 skipped, exit code 0**. Tes browser (52) dan e2e (1) sengaja tidak dieksekusi sesuai aturan keselamatan. 4 failure Group E dari OFFICE-08 sudah hilang; failure `test_isolated_runner` juga hilang karena marker runner resmi terpenuhi.
2. **Viewer lifecycle: masih ada risiko potensial.** `open_document_viewer()` membuat root Tk baru setiap panggilan dan tidak memiliki `destroy()` eksplisit setelah `mainloop()`; root bisa tertinggal sebagai `tk._default_root` jika tidak pernah dihancurkan. Multi-root dalam satu proses terindikasikan. Perbaikan OFFICE-10 (`master=self.root`) sudah menangani konflik gambar antar-root, tapi risiko lifecycle di tingkat aplikasi belum sepenuhnya tertangani.
3. **Tidak ada perubahan source/test/config selama checkpoint ini.** Hanya inspeksi read-only dan eksperimen isolasi di temp.
4. **Integritas terjamin:** OFFICE-10 changes intact, HEAD tetap `cd5f280`, tidak ada commit/push, tidak ada akses DataRoot pengguna atau `VIEWER16C`, tidak ada credential dalam laporan.

### 13.1 Rekomendasi checkpoint selanjutnya (belum dikerjakan)

- Implementasi `destroy()` eksplisit di `open_document_viewer()` (usulan bagian 9.1) sebagai checkpoint implementasi terpisah, lalu verifikasi regresi.
- Evaluasi desain multi-root (`tk.Tk` per pemakaian vs `Toplevel` pada root tunggal) jika viewer akan dibuka berulang dalam satu sesi aplikasi.
- Tambahkan tes regresi lifecycle (dua viewer dalam satu proses, `_default_root` setelah penutupan).
- Keputusan pengguna soal 52 tes real-browser + 1 e2e (butuh persetujuan eksplisit) untuk melengkapi full suite.

Tunggu review sebelum implementasi berikutnya atau commit/push.
