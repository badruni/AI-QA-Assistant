# DEMO GUIDE — AI QA Assistant di Playground Lokal

| Field | Nilai |
|---|---|
| Dokumen | `docs/DEMO_GUIDE.md` |
| Versi | 1.0 — 7 Desember 2026 |
| Untuk | Operator pemula yang memandu demo MVP |
| Target demo | `http://127.0.0.1:8000/` (Playground lokal, loopback) |
| Baseline source | `master` / `c2f1f6d` + perbaikan 14A/14B/BL-17 |
| Dokumen terkait | `docs/DEMO_TROUBLESHOOTING.md`, `docs/DEMO_READINESS_CHECKLIST.md` |

Panduan ini menjelaskan demo **end-to-end** yang sudah diuji pada Checkpoint 14C dan
diverifikasi ulang sebagian pada Checkpoint 15. Demo hanya boleh dijalankan pada
Playground lokal yang disediakan repository. Jangan mengganti target dengan situs
eksternal, akun klien, atau data produksi.

---

## 1. Apa yang didemonstrasikan

Alur yang ditunjukkan, dalam urutan yang sama dengan aplikasi:

1. Membuat proyek klien dan memilih proyek aktif.
2. Membuat otorisasi QA read-only untuk target loopback.
3. Menjalankan Unified QA Workflow (authorization, frontend scanner, discovery,
   generic UAT, authentication discovery).
4. Menyimpan laporan inspeksi.
5. Menghasilkan skenario rule-based.
6. Meninjau dan menyetujui skenario secara manual.
7. Menjalankan test case yang disetujui dengan browser sungguhan.
8. Memverifikasi evidence dan SHA-256.
9. Membuat, menyetujui, dan mengekspor QA report DOCX.
10. Menunjukkan traceability halaman → skenario → eksekusi → evidence → dokumen.

Yang **tidak** didemonstrasikan: login nyata, pengisian formulir, aksi yang mengubah
data, CMS, AI/Ollama, CAPTCHA/WAF bypass, atau pengujian situs eksternal.

---

## 2. Prasyarat

| Komponen | Nilai yang diharapkan |
|---|---|
| OS | Windows 10/11 64-bit, PowerShell |
| Repository | `C:\Users\rbz-01-pc\Projects\AI-QA-Assistant` |
| Python | 3.14.x (venv `.venv-scanner`) |
| Playwright | 1.65.1 + Chromium terpasang |
| python-docx | 1.2.0 |
| Playground | `local_test_site/playground_server.py` di `127.0.0.1:8000` |
| DataRoot | folder **baru** di `%TEMP%`, absolut, di luar repository |

Batas aman yang tidak boleh dilanggar:

- Target hanya `127.0.0.1:8000` (loopback). Tidak ada host lain.
- Tidak memakai DataRoot asli (`%USERPROFILE%\AI_QA_Assistant_Data`) atau data klien.
- Tidak menghentikan proses milik pengguna lain tanpa izin.
- Tidak melakukan bypass CAPTCHA, Cloudflare, WAF, atau rate limit.
- Tidak mengubah source code saat demo berlangsung.
- Tidak commit atau push.

---

## 3. Persiapan 15 menit sebelum demo

Buka PowerShell baru, lalu jalankan:

```powershell
Set-Location 'C:\Users\rbz-01-pc\Projects\AI-QA-Assistant'
& .\.venv-scanner\Scripts\python.exe --version
& .\.venv-scanner\Scripts\python.exe -m playwright --version
```

Hasil yang diharapkan: Python `3.14.x` dan Playwright `1.65.1`.

### 3.1 Siapkan DataRoot sementara

```powershell
$demoRoot = Join-Path $env:TEMP ("aiqa_demo_" + (Get-Date -Format 'yyyyMMdd_HHmmss'))
New-Item -ItemType Directory -Path $demoRoot | Out-Null
$env:AI_QA_DATA_DIR = $demoRoot
"DataRoot demo: $demoRoot"
Test-Path (Join-Path $demoRoot 'projects')
```

`Test-Path` harus `False` sebelum demo. Aplikasi membuat folder `projects/` dan
`logs/` sendiri. Jangan memakai folder yang sudah berisi data demo lain.

Jangan memakai `.\run_ai_qa_assistant.ps1` untuk demo ini: launcher mengarah ke
`%USERPROFILE%\AI_QA_Assistant_Data`, yaitu DataRoot perangkat pengembangan. Demo
harus memakai DataRoot sementara yang eksplisit seperti di atas.

Catatan penting: aplikasi **berhenti dengan error** bila `AI_QA_DATA_DIR` tidak
diset. Variabel ini hanya berlaku di sesi PowerShell saat ini. Jangan mengubah
environment variable Windows secara permanen.

### 3.2 Pastikan Playground hidup

```powershell
$response = Invoke-WebRequest 'http://127.0.0.1:8000/' -UseBasicParsing
"Status: $($response.StatusCode) | Bytes: $($response.RawContentLength)"
```

Hasil yang diharapkan: `Status: 200` dan ukuran sekitar 22.971 byte dengan judul
halaman `MyDreamZone`. Jika status 200 tetapi isi/judul berbeda, proses itu bukan
Playground repository ini; jangan lanjutkan demo.

Jika port 8000 **tidak** merespons:

```powershell
Start-Process -FilePath (Join-Path $PWD '.venv-scanner\Scripts\python.exe') `
  -ArgumentList '.\local_test_site\playground_server.py' -WorkingDirectory $PWD
Start-Sleep -Seconds 2
(Invoke-WebRequest 'http://127.0.0.1:8000/' -UseBasicParsing).StatusCode
```

Jika port 8000 sudah dipakai proses lain, **jangan** langsung menghentikannya.
Identifikasi dulu:

```powershell
Get-NetTCPConnection -LocalPort 8000 -State Listen |
  Select-Object LocalAddress, LocalPort, OwningProcess
Get-Process -Id <PID> | Select-Object Id, ProcessName, Path
```

Hanya hentikan proses tersebut bila jelas itu Playground repository ini **dan**
pengguna menyetujuinya. Jika bukan, gunakan mesin/waktu lain atau minta bantuan.

### 3.3 Jalankan aplikasi

```powershell
& .\.venv-scanner\Scripts\python.exe agent.py
```

Menu utama akan tampil dengan 15 pilihan. `AI_QA_DATA_DIR` harus sudah diset pada
PowerShell yang sama sebelum perintah ini.

---

## 4. Alur demo langkah demi langkah

Estimasi total: 12–20 menit. Jangan terburu-buru pada langkah otorisasi dan
persetujuan; dua langkah itu adalah inti pesan "human-in-the-loop".

### Langkah 1 — Buat proyek dan pilih proyek aktif

| Menu | Input | Hasil yang diharapkan |
|---|---|---|
| `3` | Project Manager | menu proyek tampil |
| `1` | Project ID: `DEMO-20261207` | folder proyek dibuat |
|  | Nama proyek: `Demo QA Lokal` |  |
|  | Frontend URL: `http://127.0.0.1:8000/` |  |
|  | CMS URL: *(kosong)* |  |
| `3` | Project ID: `DEMO-20261207` | `Proyek aktif: Demo QA Lokal` |
| `5` | Kembali ke menu utama |  |

Project ID hanya boleh huruf, angka, `_`, dan `-`, maksimal 64 karakter. Gunakan ID
baru untuk setiap demo agar tidak mencampur data.

### Langkah 2 — Buat otorisasi read-only

| Menu | Input | Hasil yang diharapkan |
|---|---|---|
| `11` | Pengelolaan otorisasi | target proyek ditampilkan |
| `2` | Buat/perbarui otorisasi |  |
|  | Konfirmasi: `YA` |  |
|  | Nama pemberi otorisasi: `Demo Operator` |  |
|  | Tanggal kedaluwarsa: `09-12-2026` | harus tanggal **yang akan datang** |
|  | Waktu kedaluwarsa: `17:00` | format 24 jam WIB |
|  | Administrator sudah konfirmasi? `n` | jawab jujur; demo lokal tidak mengklaim admin |
| `1` | Lihat status | `Status: active`, scope `frontend, read_only` |
| `0` | Kembali |  |

Jika tanggal kedaluwarsa sudah lewat, otorisasi ditolak. Perbaiki tanggal, jangan
memaksa status.

### Langkah 3 — Jalankan Unified QA Workflow

Pilih menu `10`. Tidak ada input tambahan.

Yang diharapkan:

| Tahap | Status |
|---|---|
| Authorization preflight | Passed |
| Frontend QA | Passed |
| Website discovery | Passed |
| Generic UAT | Passed |
| Authentication discovery | **Needs Review** |

Status keseluruhan adalah `Needs Review`. Ini **bukan kegagalan**: Playground tidak
memiliki indikasi login, dan aplikasi secara eksplisit menyatakan bahwa hasil itu
bukan bukti bahwa website tidak memiliki autentikasi.

Catat path laporan `unified_qa_*.json` yang dicetak. Tiga evidence awal
(homepage, discovery, generic UAT) sudah terdaftar.

### Langkah 4 — Hasilkan skenario rule-based

| Menu | Input | Hasil yang diharapkan |
|---|---|---|
| `13` | AI-Assisted Scenario Generator | sumber laporan terbaru ditampilkan |
| `1` | Rule-based (tanpa AI) | 4 test case dibuat, 0 error |

Mode `1` tidak memanggil Ollama. Mode `2`/`3` tidak dipakai dalam demo standar.

Empat test case yang diharapkan:

| ID | Judul | Langkah inspect |
|---|---|---|
| `TC-...-0001` | Page load | `document.title` + screenshot |
| `TC-...-0002` | Image inspection | `img` |
| `TC-...-0003` | Link inspection | `a[href]` |
| `TC-...-0004` | UI structure | `nav, button` |

### Langkah 5 — Review manusia (tahan satu skenario)

| Menu | Input | Hasil |
|---|---|---|
| `14` | Review Test Cases | daftar 4 case, semua belum approved |
| `1` | pilih case 1 | detail tampil |
| `1` | Approve; reviewer `Demo Operator`; catatan `Demo approval` | `Disetujui: TC-...-0001` |
| `2` | pilih case 2, Approve | `Disetujui` |
| `3` | pilih case 3, Approve | `Disetujui` |
| *(kosong)* | kembali | case 4 **tetap** belum approved |

Case 4 sengaja ditahan untuk menunjukkan bahwa eksekusi hanya memakai case yang
disetujui. Jangan menyetujui semuanya dulu.

### Langkah 6 — Jalankan test case yang disetujui

Pilih menu `12`.

Yang diharapkan:

```text
Test Case tersedia: 4
Test Run dibuat: RUN-... (hanya approved & executable)
Status   : passed
Total    : 3
Passed   : 3
Failed   : 0
Blocked  : 0
Skipped  : 0
Needs Rv : 0
```

Menu 12 membuat run hanya dari case yang `approved` dan `executable`, sehingga case
4 tidak masuk run. Ini adalah penegakan approval di tingkat UI.

Catat `Run ID` dan path report `test_run_*.json`.

### Langkah 7 — Setujui case keempat dan jalankan ulang

| Menu | Input | Hasil |
|---|---|---|
| `14` | pilih case 4 | detail tampil |
| `1` | Approve; reviewer `Demo Operator` | `Disetujui` |
| *(kosong)* | kembali |  |
| `12` | jalankan lagi | Total 4, Passed 4, Failed 0 |

Dengan perbaikan BL-17, langkah `inspect img` sekarang melaporkan:

```text
Semua gambar termuat. images=11 ok=11 broken=0 unverified=0 pending=0 without_src=1.
```

`without_src=1` adalah placeholder `<img id="modalImage">` tanpa `src`. Placeholder
bukan gambar rusak dan tidak lagi memaksa `needs_review`. Jika hasil aktual berbeda,
catat apa adanya; jangan mengubah angka.

### Langkah 8 — Verifikasi evidence

| Menu | Input | Hasil |
|---|---|---|
| `8` | Evidence Viewer | daftar evidence |
| `1` | Daftar evidence | 5 evidence (3 inspeksi + 2 eksekusi) |
| `4` | salah satu Evidence ID | `Hasil verifikasi: VALID (SHA-256 cocok)` |
| `5` | Kembali |  |

Ulangi verifikasi untuk minimal dua evidence. Pada demo 14C kelima screenshot
byte-identik karena menangkap halaman statis yang sama; hash yang sama adalah
konsisten, bukan duplikasi palsu. Jumlah evidence dapat bertambah bila run diulang.

### Langkah 9 — Buat dan ekspor QA report DOCX

| Menu | Input | Hasil |
|---|---|---|
| `7` | Documentation Generator | menu dokumen |
| `1` | Buat draft UAT Website | `Draft dibuat: DOC-...`, status `NEEDS_REVIEW`, 3 bagian unverified |
|  | Buka A4 Print Preview? `n` | boleh `y` untuk melihat preview |
| `5` | Daftar dan review dokumen | daftar dokumen |
|  | pilih nomor dokumen | detail aksi tampil |
| `2` | Acknowledge unverified | reviewer `Demo Operator`, catatan `Demo review`; unverified tersisa 0 |
|  | pilih dokumen lagi |  |
| `3` | Approve | jawab `y`; status `APPROVED` |
|  | pilih dokumen lagi |  |
| `4` | Export DOCX | path file `.docx` dicetak |
| `6` | Kembali |  |

Yang diharapkan: file DOCX sekitar 1,0 MB, dapat dibuka, dan berisi hasil aktual
serta evidence. Jangan mengekspor sebelum bagian unverified di-acknowledge; sistem
akan menolak approval.

### Langkah 10 — Tutup demo

- Tunjukkan ringkasan traceability (bagian 5).
- Sebutkan keterbatasan (bagian 7).
- Tutup aplikasi dengan menu `9`.
- Biarkan Playground berjalan bila pengguna lain masih memakainya; jangan
  menghentikan proses tanpa izin.
- Jangan menghapus DataRoot demo pada hari yang sama; simpan sebagai bukti.

---

## 5. Traceability yang ditunjukkan

| Halaman | Skenario | Eksekusi | Evidence | Dokumen |
|---|---|---|---|---|
| `/` | `TC-...-0001` page load | status `passed`, 3 langkah | screenshot eksekusi | UAT Website |
| `/` | `TC-...-0002` image inspection | status `passed`, 11 gambar + 1 placeholder | — | UAT Website |
| `/` | `TC-...-0003` link inspection | status `passed`, 12 tautan | — | UAT Website |
| `/` | `TC-...-0004` UI structure | status `passed` | — | UAT Website |

Evidence inspeksi (homepage, discovery, generic UAT) dihasilkan sebelum eksekusi dan
juga tercatat di indeks proyek. Semua path berada di DataRoot demo, bukan di
repository.

---

## 6. Hasil yang diharapkan: historis vs demo baru

| Item | 14C (historis) | Demo baru (diharapkan) |
|---|---|---|
| Gambar scanner | 11/11 Passed | 11/11 Passed |
| Tautan scanner | 12/12 Passed | 12/12 Passed |
| Test case | 4 | 4 |
| Run pertama | 4 kasus (driver), 2 passed, 1 skipped, 1 needs_review | 3 kasus (UI), 3 passed |
| Run kedua | 4 kasus, 3 passed, 1 needs_review | 4 kasus, 4 passed |
| Langkah gambar | `needs_review` (`images=12 ... unverified=1`) | `passed` (`images=11 ... without_src=1`) |
| Evidence | 5 | 5+ |
| DOCX | 1.047.858 B, 40 paragraf | sekitar 1 MB, valid |

Angka "demo baru" adalah ekspektasi berdasarkan 14C dan probe BL-17 Checkpoint 15,
bukan jaminan. Selalu bacakan hasil aktual dari layar dan artefak.

---

## 7. Keterbatasan yang harus disebutkan

1. Demo hanya untuk Playground lokal; tidak membuktikan kemampuan pada situs nyata.
2. Authentication discovery berstatus `Needs Review` karena tidak ada indikasi
   login; itu bukan bukti website tanpa autentikasi.
3. Execution engine bersifat read-only; aksi yang mengubah data ditolak/di-skip.
4. CMS, AI/Ollama, Security Assessment, dan n8n tidak termasuk demo ini.
5. Plugin/Word tidak dipakai; validasi DOCX dilakukan dengan OOXML dan `python-docx`.
6. Screenshot 14C identik byte karena satu halaman statis; bukan bukti visual unik.
7. Fresh-clone/perangkat kedua belum diverifikasi (BL-09).

---

## 8. Mengulang demo

1. Tutup aplikasi dengan menu `9`.
2. Buat DataRoot baru dengan langkah 3.1.
3. Gunakan Project ID baru, misalnya `DEMO-20261208`.
4. Ulangi langkah 1–10.
5. Jangan menimpa atau menghapus DataRoot demo sebelumnya.

Untuk pemeriksaan cepat setelah perubahan source, jalankan test satu modul per
proses:

```powershell
& .\.venv-scanner\Scripts\python.exe tools\run_tests_isolated.py tests\test_test_execution_engine.py
```

---

## 9. Data contoh

Salinan artefak 14C yang aman (loopback, tanpa kredensial) tersedia di
`docs/demo_samples/` beserta SHA-256 dan penjelasan keadaan akhirnya. Ringkasan isi
QA report DOCX ada di `docs/demo_samples/qa_report_14c_excerpt.md`. Gunakan sebagai
pembanding bentuk data, bukan sebagai hasil demo baru.
