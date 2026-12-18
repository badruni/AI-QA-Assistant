# AI QA Assistant — Checkpoint: OFFICE-LAPTOP-09 Group E Root Cause (PASS)

| Field | Value |
|---|---|
| Document | `docs/AI_QA_ASSISTANT_CHECKPOINT_OFFICE_LAPTOP_09_GROUP_E_ROOT_CAUSE_20261214.md` |
| Date and time | 2026-12-14 10:58:24 +07:00 (Asia/Jakarta) |
| Machine | OFFICE-LAPTOP-01 (Windows 10 Pro 19045) |
| Phase and active task | OFFICE-LAPTOP-09 — Group E Root Cause Diagnosis (read-only) |
| Task status | **PASS** — akar masalah teridentifikasi dan dibuktikan secara eksperimental; tidak ada source/test/config yang diubah |
| Protocol applied | `docs/OPENCODE_WORKING_PROTOCOL.md` v1.1 (dibaca penuh di awal task) |
| Repository | `C:\Users\rbz-01-pc\Projects\AI-QA-Assistant` |
| Branch | `master` |
| HEAD | `cd5f2808e3e8181dac222fa2be92d3cad62e4c41` |
| Related checkpoint | OFFICE-LAPTOP-08 (baseline 861 test), B5.5 (Group E investigation), B5 Completion Assessment |

---

## 1. Executive Summary

Akar masalah Group E **ditemukan dan dibuktikan**. Kegagalan bukan disebabkan Pillow, bukan environment Tk, dan bukan verifikasi evidence. Penyebabnya adalah **dua faktor yang saling melengkapi**:

1. **CONFIRMED SOURCE DEFECT** (robustness, laten) — `core/document_viewer.py` baris 517 membuat `tk.PhotoImage(file=...)` **tanpa `master=self.root`**. Tanpa `master`, tkinter mengikat image ke `tk._default_root` global, bukan ke interpreter Tcl milik viewer. Jika `_default_root` adalah root lain, `canvas.create_image(...)` melempar `TclError: image "pyimageN" does not exist`, ditelan oleh `except` di baris 530, dan viewer menampilkan teks fallback `[Evidence tidak dapat ditampilkan]`. Canvas tidak pernah berisi item `image`, sehingga `_drawn_size()` mengembalikan `[]` — persis gejala OFFICE-LAPTOP-08.
2. **CONFIRMED TEST FIXTURE DEFECT** — `tests/test_b2_5_document_viewer_path_safety.py` membuat `DocumentViewer` (yang membuat `tk.Tk()`) di baris 167 dan 307 **tanpa pernah menghancurkan root**. Root itu tetap hidup dan menjadi `tk._default_root` bagi seluruh test berikutnya dalam proses yang sama. Modul ini berjalan sebelum `test_document_viewer_screenshot_layout.py` (urutan alfabetis unittest), sehingga 4 test viewer gagal di full suite.

**Bukti kausal langsung:**

| Eksperimen | Hasil | Label |
|---|---|---|
| Modul viewer dijalankan sendiri (proses bersih) | **7/7 PASS** | VERIFIED |
| `test_b2_5` lalu modul viewer (satu proses) | **4 failure identik OFFICE-08** (`sizes=[]`) | VERIFIED |
| Setelah `test_b2_5`, `tk._default_root` | **Tk hidup, judul `Print Preview - Doc`** | VERIFIED |
| `PhotoImage` tanpa `master` pada root lain | `TclError: image "pyimage1" does not exist` | VERIFIED |
| Patch runtime `master=viewer.root` (tanpa ubah source), kombinasi yang sama | **22/22 PASS** | VERIFIED |

**Pillow tidak terlibat:** `PIL=False`, tetapi `tk.PhotoImage` membaca PNG sintetis tanpa masalah (`A_PHOTO_OK= 1365 x 768`). Tuduhan Pillow di B5.5 tidak didukung bukti.

**Dampak produk:** alur aplikasi saat ini (`agent.py`, konsol) hanya membuat satu root viewer, sehingga preview normal tetap berfungsi. Defect ini laten: setiap kondisi di mana root lain sudah menjadi default (mis. dua viewer dalam satu proses, atau viewer dibuka dari aplikasi ber-root Tk) akan menampilkan fallback, bukan screenshot. Dampak nyata pada skenario tersebut **UNKNOWN/UNTESTED** dan tidak diuji pada checkpoint ini.

Tidak ada remediasi yang dilakukan. Tidak ada akses ke DataRoot pengguna atau `VIEWER16C`.

---

## 2. Git Preflight

| # | Pemeriksaan | Hasil | Label |
|---|---|---|---|
| 1 | Repository root | `C:/Users/rbz-01-pc/Projects/AI-QA-Assistant` | VERIFIED |
| 2 | Branch aktif | `master` | VERIFIED |
| 3 | HEAD | `cd5f2808e3e8181dac222fa2be92d3cad62e4c41` (sesuai expected) | VERIFIED |
| 4 | `git status -sb` | `## master...origin/master` (tanpa ahead/behind) | VERIFIED |
| 5 | Tracked modified | 0 | VERIFIED |
| 6 | Staged | 0 | VERIFIED |
| 7 | Untracked (sebelum task) | 120 | VERIFIED |
| 8 | Interpreter | `.venv-scanner` Python 3.14.10 | VERIFIED |

Tidak ada operasi jaringan atau Git yang mengubah state. Semua perintah Git bersifat read-only (`rev-parse`, `branch --show-current`, `status -sb`, `diff --name-only`, `ls-files --others`).

---

## 3. Source Call-Flow (VERIFIED dari source aktual)

### 3.1 Alur data evidence → image di canvas

| Langkah | Lokasi | Perilaku |
|---|---|---|
| 1. Blok dokumen `{"type": "image", "evidence_id": ...}` | `tests/test_document_viewer_screenshot_layout.py` baris 205–210 | Test membuat blok image dengan `evidence_id` hasil `register_evidence` |
| 2. Registrasi evidence | `core/evidence_manager.py` baris 211–290 | File harus berada di `evidence/` project; SHA-256 dihitung; `file_path` relatif (`relative_path.as_posix()`, baris 274) |
| 3. `DocumentViewer.__init__` | `core/document_viewer.py` baris 168–194 | Memuat dokumen, `list_evidence`, lalu **`self.root = tk.Tk()`** (baris 186), memilih zoom, paginasi, `_build()`, `_draw_page()` |
| 4. Paginasi image | `core/document_viewer.py` baris 274–280 (`_image_layout`), 387–400 | `layout = self._image_layout(block["evidence_id"])`; op menyimpan `width`, `height`, `orientation`, `x`, `y`, `evidence_id` |
| 5. `_draw_page` cabang image | `core/document_viewer.py` baris 507–535 | Lihat 3.2 |
| 6. Verifikasi evidence | `core/evidence_manager.py` baris 299–325 | Membaca file di `evidence_dir`, menghitung SHA-256, membandingkan dengan record; `True` bila cocok |
| 7. Resolusi path | `core/document_viewer.py` baris 255–272 | `get_projects_dir(client_id)` → `resolve_project_directory` → `resolve_project_path("evidence")` → `resolve_project_path(record["file_path"])`; menolak symlink dan non-`.png` |
| 8. `tk.PhotoImage` | `core/document_viewer.py` baris 517 | **`tk.PhotoImage(file=str(image_path))` — tanpa `master`** |
| 9. Skala gambar | baris 518–526 | `_fitted_subsample_zoom(photo.width(), photo.height(), box_w, box_h)`; `subsample()` bila > 1, lalu `zoom()` bila > 1 |
| 10. Retensi referensi | baris 527 | `self._image_refs.append(photo)` — mencegah garbage collection |
| 11. Pemasangan di canvas | baris 528–529 | `self.canvas.create_image(sx(op["x"]), sy(op["y"]), anchor="nw", image=photo)` |
| 12. Penanganan error | baris 530–535 | `except (OSError, ValueError, KeyError, tk.TclError)` → teks merah `[Evidence tidak dapat ditampilkan]` |
| 13. Cabang evidence tidak valid | baris 536–541 | Teks `[Evidence tidak valid atau tidak ditemukan]` |

### 3.2 Mengapa `_drawn_size()` menghasilkan `[]`

Test hanya menghitung item bertipe `image`:

```python
# tests/test_document_viewer_screenshot_layout.py baris 293-303
def _drawn_size(self, page_index, zoom=100):
    self.viewer.zoom_percent = zoom
    self.viewer.page_index = page_index
    with contextlib.redirect_stdout(io.StringIO()):
        self.viewer._draw_page()
    sizes = []
    for item in self.viewer.canvas.find_all():
        if self.viewer.canvas.type(item) == "image":
            x1, y1, x2, y2 = self.viewer.canvas.bbox(item)
            sizes.append((x2 - x1, y2 - y1))
    return sizes
```

Jika `create_image` gagal, canvas hanya berisi `rectangle`, `text`, dan teks fallback → `sizes == []`.

### 3.3 Mekanisme tkinter yang menjadi inti masalah (VERIFIED eksperimental)

- `tk.Tk.__init__` menetapkan `tkinter._default_root = self` **hanya jika `_default_root` masih `None`**.
- `tk.PhotoImage(...)` tanpa `master` memakai `tkinter._default_root` sebagai interpreter Tcl target.
- `tk.Canvas.create_image(..., image=...)` mencocokkan nama image di **interpreter milik canvas** (yaitu `self.root`), bukan interpreter default.
- Jika keduanya berbeda → `TclError: image "pyimage1" does not exist`, yang ditelan `except` baris 530.

Tidak ada satu pun kode yang memanggil `PhotoImage(..., master=...)`; grep pada `core/document_viewer.py` menunjukkan hanya baris 517.

---

## 4. Test Fixture Analysis (VERIFIED)

### 4.1 Fixture modul viewer

| Aspek | Temuan | Lokasi |
|---|---|---|
| Skip bila Tk tidak ada | `probe = tk.Tk(); probe.destroy()` di `setUpClass` | baris 175–181 |
| Project/evidence | `VIEWER16C_ISO_<uuid8>` di temp DataRoot; PNG dibuat via `make_png` (IHDR+IDAT zlib) | baris 167, 191–203 |
| Viewer per test | `setUp` membuat `DocumentViewer` lalu `withdraw()` | baris 275–277 |
| Cleanup per test | `tearDown` memanggil `self.viewer.root.destroy()` | baris 279–283 |
| Cleanup kelas | `tearDownClass` menghapus direktori project dengan validasi containment | baris 228–273 |

Modul ini **bersih**: root selalu dihancurkan. Karena itu ia lulus saat dijalankan sendiri.

### 4.2 Modul yang mencemari state Tk

| Aspek | Temuan | Lokasi |
|---|---|---|
| `DocumentViewer(...)` tanpa cleanup | `viewer = DocumentViewer("PROJ", doc_id, client_id="alpha")` — tidak ada `destroy()` | `tests/test_b2_5_document_viewer_path_safety.py` baris 167 |
| `DocumentViewer(...)` tanpa cleanup | `viewer = DocumentViewer("LEGACY_TRAVERSAL", ...)` — tidak ada `destroy()` | baris 307 |
| `tearDown` | Tidak ada di file ini (hanya `setUp` pada baris 85, 175, 261) | grep `setUp|tearDown` |
| Efek | Root viewer pertama tetap hidup dan menjadi `tk._default_root`; root viewer berikutnya tidak pernah menjadi default | diverifikasi eksperimental |

`agent.py` hanya memakai viewer lewat `open_document_viewer()` (baris 1512, 1534) dan tidak membuat root Tk lain; aplikasi utama adalah CLI, bukan GUI Tk. Jadi pada pemakaian normal aplikasi, root viewer menjadi default dan gambar tampil.

### 4.3 Mengapa kegagalan hanya muncul di full suite

- `unittest` memuat modul sesuai urutan argumen/abjad: `tests.test_b2_5_...` (baris 291 log OFFICE-08) berjalan sebelum `tests.test_document_viewer_screenshot_layout` (baris 394 log yang sama).
- Root bocor dari `test_b2_5` menjadi `_default_root`; `setUpClass` modul viewer membuat `probe` lalu menghancurkannya — tetapi karena `probe` bukan default, `destroy()` tidak mereset `_default_root`; root bocor tetap default.
- Setiap `DocumentViewer` baru di modul viewer tidak menjadi default → `PhotoImage` masuk interpreter root bocor → `create_image` gagal.

Kegagalan bersifat **order-dependent**, sehingga baseline OFFICE-08 (4 failure viewer) adalah artefak urutan test, bukan perilaku modul viewer itu sendiri.

---

## 5. Environment Findings (VERIFIED)

| Item | Nilai | Label |
|---|---|---|
| OS | Windows 10 Pro, build 19045 (`10.0.19045`) | VERIFIED |
| PowerShell | 7.6.11 | VERIFIED |
| Python | 3.14.10 (`.venv-scanner`) | VERIFIED |
| Tcl/Tk | **9.0.4** (`info patchlevel`), `tkinter.TkVersion=9.0` | VERIFIED |
| Image types Tcl | `('photo', 'bitmap')` | VERIFIED |
| Layar | 1920 x 1080 (sesi display tersedia) | VERIFIED |
| `tk.PhotoImage` membaca PNG sintetis 1365x768 | **berhasil** (`A_PHOTO_OK`) | VERIFIED |
| Canvas menampilkan image (root tunggal) | `B_CANVAS_TYPES=['image']`, bbox `(10,10,1375,778)` | VERIFIED |
| Retensi referensi image | `C_REF_KEPT=True` | VERIFIED |
| Pillow | **tidak terpasang** (`PIL=False`) | VERIFIED |
| `subsample`/`zoom` pada PhotoImage | tersedia dan berfungsi | VERIFIED |

**Kesimpulan environment:** Tk berfungsi penuh. Tidak ada indikasi environment defect. Ketidaktersediaan Pillow **tidak relevan** karena viewer memakai `tk.PhotoImage` yang mendukung PNG secara native (dibuktikan langsung).

---

## 6. Temporary Experiment Setup

Semua eksperimen berjalan di luar repository dan di luar DataRoot pengguna:

```text
C:\Users\rbz-01-pc\AppData\Local\Temp\opencode\office09_20261214_105433\
```

| Artefak | Isi |
|---|---|
| `probe_viewer.py` | Probe A–F: kemampuan Tk, registrasi evidence, viewer, `_draw_page` |
| `probe_exception.py` | Menangkap exception yang ditelan `_draw_page` (root tunggal) |
| `probe_root.py` | Mensimulasikan root bocor + membuktikan `master=` memperbaiki |
| `probe_default_root.py` | Membuktikan `test_b2_5` meninggalkan `_default_root` hidup |
| `probe_bound_fix.py` | Patch runtime `master=viewer.root`, lalu jalankan kombinasi modul |
| `probe_output.log`, `probe_exception.log`, `probe_root.log`, `probe_default_root.log`, `solo_viewer.log`, `combo_viewer.log`, `probe_bound_fix.log` | Log mentah |
| `dataroot*` (7 direktori) | DataRoot sementara berisi project sintetis `PROBE16C*` / `VIEWER16C_ISO_*` |

Verifikasi keselamatan:

| Pemeriksaan | Hasil | Label |
|---|---|---|
| Path temp di luar repo | `REPO_CHECK=True` | VERIFIED |
| Path temp di luar DataRoot pengguna | Berada di `%TEMP%\opencode`, bukan `AI_QA_DATA_DIR` pengguna | VERIFIED |
| Referensi `VIEWER16C` (folder pengguna) | Tidak ada; hanya nama project uji `VIEWER16C_ISO_<uuid>` di temp | VERIFIED |
| Browser nyata / scanner | Tidak dijalankan | VERIFIED |
| Aplikasi terhadap project pengguna | Tidak dijalankan | VERIFIED |
| Perubahan source/test/config | Tidak ada; monkeypatch hanya di memori proses probe | VERIFIED |
| Artefak dihapus | Tidak (dipertahankan sebagai bukti) | VERIFIED |

Semua probe memakai `PYTHONPATH` ke repo hanya untuk import `core.*`, dengan `AI_QA_DATA_DIR` diarahkan ke subfolder temp masing-masing.

---

## 7. Actual Experiment Results (VERIFIED)

### 7.1 Probe A–C — kemampuan Tk dasar (`probe_viewer.py`)

```text
PYTHON= 3.14.10 PLATFORM= win32
TK_PATCHLEVEL= 9.0.4
TK_VERSION= 9.0
SCREEN= 1920 x 1080
IMAGE_TYPES= ('photo', 'bitmap')
A_PHOTO_OK= 1365 x 768
B_CANVAS_TYPES= ['image']
B_BBOX= (10, 10, 1375, 778)
C_REF_KEPT= True
```

### 7.2 Probe D — alur evidence nyata pada kode aplikasi

```text
PROJECTS_DIR= ...\office09_20261214_105433\dataroot\projects
D_REGISTER= desktop            file_path= desktop.png          verify= True
D_REGISTER= mobile             file_path= mobile.png           verify= True
D_REGISTER= desktop_fullpage   file_path= desktop_fullpage.png verify= True
D_LIST_COUNT= 3
E_VIEWER_EVIDENCE= 3
E_ITEM= desktop          layout={'width':625,'height':350,'orientation':'landscape'} path_name=desktop.png          verify=True
E_ITEM= mobile           layout={'width':390,'height':844,'orientation':'portrait'}  path_name=mobile.png           verify=True
E_ITEM= desktop_fullpage layout={'width':455,'height':800,'orientation':'portrait'}  path_name=desktop_fullpage.png verify=True
E_PHOTO= desktop 1365 x 768
E_PHOTO= mobile 390 x 844
E_PHOTO= desktop_fullpage 1365 x 2400
E_IMAGE_OPS= 3
F_DRAW= ... op=(625,350) sizes=[] fallback_texts=1
```

**Interpretasi:** path, verifikasi SHA-256, layout, dan `PhotoImage` semuanya benar. Yang gagal hanya pemasangan di canvas. Catatan: probe ini membuat `root = tk.Tk()` lebih dulu untuk pengujian Tk, sehingga tanpa sengaja mereproduksi kondisi dua-root.

### 7.3 Probe exception (`probe_exception.py`, root tunggal)

```text
SUBSAMPLE_ATTR= True ZOOM_ATTR= True
FIT_1365x768_into_625x350= (11, 5)
FIT_390x844_into_390x844= (1, 1)
FIT_1365x2400_into_455x800= (3, 1)
--- op 2 ... wh (625, 350)
record_found= True verify= True path= ...\desktop.png
photo= 1365 768
subsample_zoom= 11 5
after_subsample= 125 70
after_zoom= 625 350
create_image_ok item= 7 bbox= (30, 25, 655, 375)
--- op 3 ... wh (390, 844) create_image_ok item= 8 bbox= (30, 25, 420, 869)
--- op 4 ... wh (455, 800) create_image_ok ...
```

**Interpretasi:** tanpa root lain, `PhotoImage` + `create_image` berhasil dan ukuran tepat sama dengan slot (`625x350`). Jadi bukan masalah subsample/zoom, bukan ukuran, bukan path.

### 7.4 Probe kausal root (`probe_root.py`)

```text
LINGERING_IS_DEFAULT= True
AFTER_VIEWER_DEFAULT_IS_LINGERING= True
VIEWER_ROOT_IS_DEFAULT= False
WRONG_ROOT_CREATE_TCLERROR= image "pyimage1" does not exist
RIGHT_ROOT_CREATE_OK= True bbox= (30, 25, 1395, 793)
BOUND_DRAW_SIZES= [(625, 350)]
```

**Interpretasi:** ini bukti sebab-akibat langsung:
1. Dengan root lain sebagai default, `PhotoImage` tanpa `master` masuk interpreter yang salah → `TclError`.
2. Exception itu persis yang ditelan `except tk.TclError` di baris 530 → teks fallback → `sizes=[]`.
3. `PhotoImage(master=viewer.root)` berhasil, dan `_draw_page` (dengan `PhotoImage` diarahkan ke `viewer.root` secara runtime) menghasilkan `[(625, 350)]` — ukuran yang diharapkan test.

### 7.5 Probe state nyata setelah modul `test_b2_5` (`probe_default_root.py`)

```text
DEFAULT_ROOT_BEFORE= None
B2_5_RAN= 15 FAILURES= 0 ERRORS= 0
DEFAULT_ROOT_AFTER_IS_NONE= False
DEFAULT_ROOT_TYPE= Tk
DEFAULT_ROOT_TITLE= Print Preview - Doc
DEFAULT_ROOT_ALIVE= True
```

**Interpretasi:** modul `test_b2_5` lulus 15/15 tetapi meninggalkan root viewer hidup sebagai `_default_root`. Inilah pemicu nyata di dalam full suite.

### 7.6 Probe pembanding: standalone vs kombinasi

| Run | Perintah (ringkas) | Hasil |
|---|---|---|
| Standalone | `-m unittest tests.test_document_viewer_screenshot_layout.DocumentViewerScreenshotTests -v` | `Ran 7 tests ... OK` (exit 0) |
| Kombinasi | `-m unittest tests.test_b2_5_document_viewer_path_safety tests.test_document_viewer_screenshot_layout.DocumentViewerScreenshotTests -v` | `Ran 22 tests ... FAILED (failures=4)` (exit 1) |

Kegagalan kombinasi identik dengan OFFICE-08:

```text
AssertionError: (625, 350) not found in []
AssertionError: (390, 844) not found in []
AssertionError: (525, 925) not found in []
AssertionError: [] is not true
```

### 7.7 Probe perbaikan runtime (`probe_bound_fix.py`, tanpa mengubah source)

Monkeypatch runtime: `PhotoImage` diberi `master=<root DocumentViewer terakhir>` bila `master` tidak diberikan, lalu kombinasi modul yang sama dijalankan.

```text
RAN= 22 FAIL= 0 ERR= 0
Ran 22 tests in 2.141s
OK
DEFAULT_ROOT_AFTER_TITLE= Print Preview - Doc
```

**Interpretasi:** dengan `master` yang benar, seluruh 22 test lulus meskipun root bocor masih ada. Ini mengonfirmasi bahwa satu-satunya kondisi yang kurang adalah pengikatan image ke interpreter viewer.

---

## 8. Root Cause Classification

**Klasifikasi akhir: MULTIPLE CONTRIBUTING FACTORS**

| # | Faktor | Klasifikasi | Peran |
|---|---|---|---|
| 1 | `tk.PhotoImage(file=...)` tanpa `master=self.root` — `core/document_viewer.py:517` | **CONFIRMED SOURCE DEFECT** (laten, robustness) | Penyebab langsung kegagalan render: image masuk interpreter Tcl yang salah |
| 2 | `DocumentViewer` dibuat tanpa `destroy()` di `tests/test_b2_5_document_viewer_path_safety.py:167` dan `:307` | **CONFIRMED TEST FIXTURE DEFECT** | Pemicu: mencemari `tk._default_root` untuk test berikutnya |
| 3 | `except (OSError, ValueError, KeyError, tk.TclError)` menelan error tanpa log — `core/document_viewer.py:530` | Kontributor (bukan penyebab utama) | Menyembunyikan akar masalah; gejala muncul sebagai fallback senyap |
| 4 | Pillow tidak terpasang | **BUKAN penyebab** | `tk.PhotoImage` membaca PNG tanpa Pillow, terbukti berhasil |
| 5 | Environment Tk/display | **BUKAN penyebab** | Tk 9.0.4 berfungsi; canvas + image OK dengan root tunggal |
| 6 | Verifikasi evidence | **BUKAN penyebab** | `verify=True` untuk ketiga evidence; path resolve benar |

**Urutan sebab-akibat:**

```text
test_b2_5 membuat DocumentViewer (Tk root #1) tanpa destroy
        ↓
tk._default_root = root #1 (hidup, judul "Print Preview - Doc")
        ↓
modul viewer: DocumentViewer membuat root #2, tetapi root #1 tetap default
        ↓
_draw_page → tk.PhotoImage(file=...)  [tanpa master] → interpreter root #1
        ↓
canvas (root #2).create_image(...) → TclError "image pyimageN does not exist"
        ↓
except tk.TclError → teks fallback "[Evidence tidak dapat ditampilkan]"
        ↓
_drawn_size() hanya menghitung item "image" → sizes = []  → 4 test gagal
```

---

## 9. Evidence and Confidence

| Kesimpulan | Bukti langsung | Lokasi | Keyakinan | Belum dibuktikan |
|---|---|---|---|---|
| `PhotoImage` tanpa `master` gagal saat default root berbeda | `WRONG_ROOT_CREATE_TCLERROR= image "pyimage1" does not exist` | `probe_root.py`; `core/document_viewer.py:517,528,530` | **TINGGI** | — |
| `master=viewer.root` memperbaiki render | `BOUND_DRAW_SIZES=[(625,350)]`; kombinasi 22/22 PASS | `probe_root.py`, `probe_bound_fix.py` | **TINGGI** | — |
| `test_b2_5` meninggalkan root hidup | `DEFAULT_ROOT_TITLE= Print Preview - Doc`, `ALIVE=True`, tanpa `tearDown` | `tests/test_b2_5_document_viewer_path_safety.py:167,307` | **TINGGI** | — |
| 4 kegagalan OFFICE-08 disebabkan faktor di atas | standalone 7/7 PASS; kombinasi mereproduksi 4 failure identik | `solo_viewer.log`, `combo_viewer.log` | **TINGGI** | Reproduksi pada urutan 69 modul penuh tidak diulang (biaya/waktu); urutan b2_5→viewer sudah terverifikasi di log OFFICE-08 (baris 291 → 394) |
| Fallback menyembunyikan error | `except (...) : create_text("[Evidence tidak dapat ditampilkan]")` | `core/document_viewer.py:530–535` | **TINGGI** | — |
| Dampak ke pengguna aplikasi nyata | `agent.py` CLI hanya membuat satu root viewer | `agent.py:1512,1534`; `core/document_viewer.py:186,570–574` | **SEDANG** | Skenario viewer kedua dalam satu proses (setelah window ditutup lewat WM) tidak diuji; apakah `_default_root` direset saat itu **UNKNOWN** |
| B5.5 Group E = masalah yang sama | B5.5 mencatat `sizes=[]`; penyebabnya belum definitif | `docs/AI_QA_ASSISTANT_CHECKPOINT_B5_5_...md` baris 355–410, 443–444 | **SEDANG–TINGGI** | B5.5 tidak menjalankan probe root; kesamaan gejala kuat, mekanisme belum diverifikasi di commit `64bee88` |
| Pillow bukan penyebab | `PIL=False` tetapi `A_PHOTO_OK`; viewer memakai `tk.PhotoImage` | `probe_viewer.py` output | **TINGGI** | — |

---

## 10. Recommended Remediation (belum diimplementasikan)

Diurutkan berdasarkan risiko terkecil dan dampak:

### 10.1 Prioritas 1 — Perbaikan source (1 baris, risiko rendah)

`core/document_viewer.py:517`:

```python
photo = tk.PhotoImage(master=self.root, file=str(image_path))
```

- Menghilangkan ketergantungan pada state global `tk._default_root`.
- Membuat viewer benar tanpa memandang urutan pembuatan root.
- Tidak mengubah perilaku normal (root viewer tetap dipakai).
- Perlu diikuti test regresi yang menjalankan viewer setelah root lain dibuat.

### 10.2 Prioritas 2 — Perbaikan fixture test (2 lokasi, risiko rendah)

`tests/test_b2_5_document_viewer_path_safety.py` baris 167 dan 307: hancurkan viewer setelah dipakai, mis.

```python
self.addCleanup(viewer.root.destroy)
```

atau `try/finally` dengan `viewer.root.destroy()`. Ini menghilangkan pencemaran lintas-test dan membuat suite tidak lagi order-dependent.

### 10.3 Prioritas 3 — Observability (opsional, risiko rendah)

Tambahkan log (`logging.debug`) di `except` baris 530 agar kegagalan render tidak sepenuhnya senyap. Jangan mengubah teks fallback yang dilihat pengguna.

### 10.4 Prioritas 4 — Higiene siklus hidup viewer (opsional, perlu analisis)

`open_document_viewer()` (baris 570–574) tidak pernah `destroy()` root setelah `mainloop()` selesai. Menambahkan `finally: viewer.root.destroy()` akan membuat state Tk bersih antar-pemakaian dan mencegah potensi masalah viewer kedua. Perlu verifikasi perilaku penutupan window sebelum diterapkan.

### 10.5 Yang TIDAK direkomendasikan

- **Jangan** memasang Pillow sebagai "perbaikan" — tidak ada bukti keterkaitan.
- **Jangan** mengubah test viewer (`test_document_viewer_screenshot_layout.py`) untuk menerima `sizes=[]`; itu akan menyembunyikan defect nyata.
- **Jangan** menonaktifkan `test_b2_5`; perbaiki cleanup-nya.

### 10.6 Verifikasi setelah remediasi (usulan, bukan bagian task ini)

1. Jalankan modul viewer standalone → harus tetap 7/7 PASS.
2. Jalankan `test_b2_5` + modul viewer → harus 22/22 PASS.
3. Jalankan subset 69 modul OFFICE-08 → 4 failure viewer harus hilang; sisa failure hanya `test_isolated_runner` (environment harness) bila masih dijalankan di luar runner resmi.
4. Jalankan `tools/run_tests_isolated.py` untuk konfirmasi.

---

## 11. Risks and Limitations

| # | Item | Status | Dampak |
|---|---|---|---|
| 1 | Reproduksi penuh 69 modul tidak diulang pada checkpoint ini | UNKNOWN (tidak diuji) | Kausalitas sudah dibuktikan pada pasangan modul yang sama dan urutan log OFFICE-08; risiko residu kecil |
| 2 | Skenario viewer kedua dalam satu proses aplikasi | UNKNOWN | Defect laten bisa muncul setelah viewer pertama ditutup; belum diuji |
| 3 | Modul lain yang mungkin membuat root Tk | VERIFIED tidak ada (grep `tk.Tk`/`Tk(` di `tests/*.py` hanya `test_document_viewer_screenshot_layout.py:176`) | Risiko rendah |
| 4 | Perilaku tkinter `_default_root` dapat berbeda antar versi Python | VERIFIED pada Python 3.14.10 / Tk 9.0.4 | Perbaikan `master=` tetap benar di semua versi |
| 5 | B5.5 tidak diverifikasi ulang pada commit `64bee88` | UNKNOWN | Kesamaan gejala kuat, mekanisme historis tidak diklaim |
| 6 | Baseline OFFICE-08 berisi 4 failure order-dependent | REPORTED | Baseline harus dibaca dengan catatan ini; bukan kegagalan produk pada pemakaian normal |
| 7 | `test_isolated_runner` tetap ENVIRONMENT ISSUE di luar runner resmi | REPORTED (dari OFFICE-08) | Tidak terkait Group E |

---

## 12. Final Conclusion

1. **Akar masalah Group E ditemukan:** kombinasi `tk.PhotoImage` tanpa `master` (`core/document_viewer.py:517`) dan kebocoran Tk root dari `tests/test_b2_5_document_viewer_path_safety.py:167,307`.
2. **Klasifikasi:** MULTIPLE CONTRIBUTING FACTORS — CONFIRMED SOURCE DEFECT (laten) + CONFIRMED TEST FIXTURE DEFECT; Pillow, environment, dan verifikasi evidence dinyatakan **bukan** penyebab.
3. **Bukti kausal lengkap:** standalone 7/7 PASS; kombinasi 4 failure identik OFFICE-08; `_default_root` nyata bocor; `TclError` tertangkap; patch runtime `master=` membuat 22/22 PASS.
4. **Rekomendasi minimal:** satu baris `master=self.root` di source, plus cleanup root di dua lokasi test. Belum diimplementasikan; menunggu persetujuan pengguna.
5. **Status task: PASS (diagnosis).** Tidak ada source, test, konfigurasi, atau dokumen lama yang diubah. Satu-satunya file baru adalah laporan ini.

### 12.1 Final Verification (Tahap G, 2026-12-14 11:00:02 +07:00)

| Pemeriksaan | Sebelum | Sesudah | Label |
|---|---|---|---|
| Branch | `master` | `master` | VERIFIED |
| HEAD | `cd5f280` | `cd5f280` | VERIFIED |
| Tracked modified | 0 | 0 | VERIFIED |
| Staged | 0 | 0 | VERIFIED |
| Untracked | 120 | **121** (hanya laporan ini) | VERIFIED |
| `git diff --name-only` | (kosong) | (kosong) | VERIFIED |
| Source/test/config berubah | — | Tidak ada | VERIFIED |
| DataRoot pengguna diakses | — | Tidak | VERIFIED |
| `VIEWER16C` disentuh | — | Tidak | VERIFIED |
| Remediasi dilakukan | — | Tidak | VERIFIED |

### Lampiran — Bukti yang Diperiksa

| # | Bukti | Cara |
|---|---|---|
| 1 | `docs/OPENCODE_WORKING_PROTOCOL.md` | Baca penuh |
| 2 | `core/document_viewer.py` | Baca baris 30–47, 160–280, 419–574; grep simbol |
| 3 | `tests/test_document_viewer_screenshot_layout.py` | Baca baris 140–360 |
| 4 | `tests/test_b2_5_document_viewer_path_safety.py` | Baca baris 82–190, 294–312; grep setUp/tearDown |
| 5 | `core/evidence_manager.py` | Baca baris 40–109, 200–325 |
| 6 | `core/path_safety.py` | Baca baris 1–65 |
| 7 | `agent.py` | Grep `open_document_viewer`, `tkinter`; baca 1505–1540 |
| 8 | `docs/AI_QA_ASSISTANT_CHECKPOINT_B5_5_...md` | Grep Group E dan klasifikasi |
| 9 | `docs/AI_QA_ASSISTANT_CHECKPOINT_OFFICE_LAPTOP_08_...md` | Baca hasil dan klasifikasi |
| 10 | `full_suite.log` OFFICE-08 | Baca blok FAIL baris 1084–1130 dan urutan modul baris 291/394 |
| 11 | Probe A–F | `probe_viewer.py` + `probe_output.log` |
| 12 | Probe exception | `probe_exception.py` + `probe_exception.log` |
| 13 | Probe root/`master` | `probe_root.py` + `probe_root.log` |
| 14 | Probe `_default_root` | `probe_default_root.py` + `probe_default_root.log` |
| 15 | Probe perbaikan runtime | `probe_bound_fix.py` + `probe_bound_fix.log` |
| 16 | Run standalone/kombinasi | `solo_viewer.log`, `combo_viewer.log` |

**Status: PASS.** Diagnosis selesai; menunggu review pengguna sebelum perubahan kode apa pun.
