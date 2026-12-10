# DEMO TROUBLESHOOTING — AI QA Assistant

| Field | Nilai |
|---|---|
| Dokumen | `docs/DEMO_TROUBLESHOOTING.md` |
| Versi | 1.0 — 7 Desember 2026 |
| Berlaku untuk | Demo Playground lokal (14C/15) |
| Target | `http://127.0.0.1:8000/` |

Gunakan dokumen ini saat demo gagal atau berperilaku tidak seperti yang diharapkan.
Urutan kerja: **amati pesan/gejala → periksa penyebab → ambil tindakan aman → catat
hasil aktual**. Jangan menebak, jangan mengubah source saat demo, dan jangan
mengklaim PASS setelah tindakan perbaikan tanpa menjalankan ulang langkahnya.

---

## 1. Gejala cepat dan tindakan

| # | Gejala | Penyebab yang paling mungkin | Tindakan aman |
|---:|---|---|---|
| 1 | `RuntimeError: AI_QA_DATA_DIR belum dikonfigurasi` | Environment variable belum diset di sesi PowerShell | Set `$env:AI_QA_DATA_DIR` ke folder absolut baru di `%TEMP%`, lalu jalankan ulang `agent.py` |
| 2 | Port 8000 tidak merespons | Playground belum dijalankan | Jalankan `playground_server.py` dari repo; cek HTTP 200 |
| 3 | Port 8000 sudah dipakai proses lain | Instance lama atau proses pengguna lain | Identifikasi PID dan command line; hentikan hanya jika jelas milik repo **dan** disetujui |
| 4 | `ModuleNotFoundError: playwright` | Interpreter salah (Python sistem, bukan venv) | Panggil `.\.venv-scanner\Scripts\python.exe` secara eksplisit |
| 5 | Browser gagal dibuka | Chromium belum terpasang | `python -m playwright install chromium` di venv yang sama |
| 6 | Unified QA tidak berjalan | Otorisasi tidak aktif/kedaluwarsa/target berbeda | Periksa menu 11, perbarui otorisasi dengan tanggal yang akan datang |
| 7 | Workflow `Needs Review` | Authentication discovery tidak menemukan login | Jelaskan sebagai keterbatasan, bukan kegagalan; jangan mengubah status manual |
| 8 | Langkah gambar `needs_review`, `unverified=1` | Perilaku lama sebelum BL-17 (placeholder tanpa `src`) | Pastikan source sudah memuat perbaikan BL-17; placeholder seharusnya menjadi `without_src=1` dan langkah `passed` |
| 9 | `ECONNREFUSED` saat burst request | Server Playground dengan backlog lama/instance lama | Pastikan source `playground_server.py` hash benar dan restart server dari source |
| 10 | Evidence `TIDAK VALID` | File hilang/berubah, path salah, atau DataRoot tercampur | Jangan memakai evidence itu; catat, ulangi run, jangan mengedit hash |
| 11 | DOCX gagal diekspor | `python-docx` tidak ada di interpreter aktif | `python -m pip install -r requirements.txt`, cek `python -m pip show python-docx` |
| 12 | Approval ditolak | Masih ada bagian `unverified` | Acknowledge unverified lebih dulu (menu 7 → opsi 5 → aksi 2) |
| 13 | Menu 12: tidak ada case approved | Review belum dilakukan | Selesaikan menu 14; hanya case `approved` + `executable` yang masuk run |
| 14 | Laporan gagal disimpan | Disk penuh, izin folder, path tidak valid | Jangan klaim report tersimpan; periksa disk/izin, ulangi inspeksi |
| 15 | Teks aneh di console (em dash/tanda baca tampil sebagai karakter acak) | Code page console (cp1252) vs UTF-8 | Kosmetik; file tetap UTF-8. Opsional `chcp 65001` sebelum demo |
| 16 | `Access Restricted` / 403 berulang | WAF/Cloudflare/otorisasi akses | **Stop**. Jangan bypass; minta jalur akses resmi |

---

## 2. Penjelasan per masalah

### 2.1 Aplikasi berhenti: `AI_QA_DATA_DIR belum dikonfigurasi`

Pesan aktual (diverifikasi 7 Desember 2026):

```text
RuntimeError: AI_QA_DATA_DIR belum dikonfigurasi. Jalankan aplikasi melalui launcher yang mengatur DataRoot.
```

Aplikasi memerlukan DataRoot absolut di luar repository. Perbaikan:

```powershell
$demoRoot = Join-Path $env:TEMP ("aiqa_demo_" + (Get-Date -Format 'yyyyMMdd_HHmmss'))
New-Item -ItemType Directory -Path $demoRoot | Out-Null
$env:AI_QA_DATA_DIR = $demoRoot
& .\.venv-scanner\Scripts\python.exe agent.py
```

Jangan memakai `%USERPROFILE%\AI_QA_Assistant_Data` untuk demo. Folder itu adalah
DataRoot perangkat pengembangan dan tidak boleh dicampur dengan demo.

Catatan dokumentasi: `docs/PORTABLE_SETUP_GUIDE.md` masih menyebut fallback ke
lokasi legacy bila variabel tidak diset, sedangkan kode saat ini berhenti dengan
error. Perbedaan ini dicatat sebagai bagian BL-08 dan **tidak** diperbaiki dalam
Checkpoint 15.

### 2.2 Port 8000 sibuk

```powershell
Get-NetTCPConnection -LocalPort 8000 -State Listen |
  Select-Object LocalAddress, LocalPort, OwningProcess
Get-CimInstance Win32_Process -Filter "ProcessId = <PID>" |
  Select-Object ProcessId, Name, CommandLine
```

Keputusan:

- Bila command line menunjuk `local_test_site\playground_server.py` di repo ini dan
  pengguna setuju: hentikan proses itu, lalu jalankan ulang dari source.
- Bila bukan: **jangan hentikan**. Cari port/mesin lain atau minta bantuan pemilik
  proses. Jangan menjalankan server kedua pada port yang sama.

Jangan memakai `Stop-Process -Force` pada proses yang belum diidentifikasi.

### 2.3 Playwright/Chromium

```powershell
& .\.venv-scanner\Scripts\python.exe -c "import playwright; print(playwright.__file__)"
& .\.venv-scanner\Scripts\python.exe -m playwright --version
& .\.venv-scanner\Scripts\python.exe -m playwright install chromium
```

Jika `playwright` hanya ada di venv lain, jangan mencampur environment. Buat/aktifkan
`.venv-scanner` sesuai `docs/PORTABLE_SETUP_GUIDE.md`.

### 2.4 Otorisasi ditolak atau kedaluwarsa

Periksa menu `11` → `1`:

- `Status` harus `active`.
- `Target` harus persis `http://127.0.0.1:8000/` (skema, host, port, trailing slash).
- `Scope` harus mencakup `frontend` dan `read_only`.
- `Berlaku sampai` harus di masa depan.

Jika target proyek salah, buat proyek baru dengan URL yang benar. Jangan mengedit
file otorisasi secara manual.

### 2.5 Workflow berstatus `Needs Review`

Pada Playground, `Authentication discovery` berstatus `Needs Review` karena tidak ada
indikasi login. Ini perilaku yang diharapkan dan sudah dinyatakan di 14C. Jangan:

- mengubah status menjadi Passed;
- mengklaim website tidak memiliki autentikasi;
- menganggap workflow gagal total.

Sebutkan sebagai keterbatasan cakupan demo.

### 2.6 Klasifikasi gambar

Perilaku benar setelah BL-17:

```text
Semua gambar termuat. images=11 ok=11 broken=0 unverified=0 pending=0 without_src=1.
```

Arti:

- `images` menghitung elemen `<img>` yang memiliki sumber (`src`/`currentSrc`/`srcset`).
- `without_src` menghitung placeholder tanpa sumber, misalnya `<img id="modalImage">`.
- Placeholder tidak dihitung `unverified` dan tidak menghalangi `passed`.

Jika muncul `needs_review` dengan `unverified=1` pada halaman yang sama, kemungkinan
source belum memuat perbaikan BL-17 atau ada request gambar yang benar-benar putus.
Periksa `broken`. Jika `broken>=1`, itu temuan nyata; jangan diabaikan.

Jika muncul `pending>0`, gambar belum selesai dimuat. Ulangi dengan waktu tunggu
lebih longgar; jangan mengubah status secara manual.

### 2.7 `ECONNREFUSED` / request drop

Gejala: load lambat atau gambar `needs_review` karena request tanpa respons HTTP.

Penyebab historis: backlog server default 5. Perbaikan 14B menaikkan
`request_queue_size` menjadi 64 di `local_test_site/playground_server.py`.

Periksa:

```powershell
(Get-FileHash 'local_test_site\playground_server.py' -Algorithm SHA256).Hash
Select-String -Path 'local_test_site\playground_server.py' -Pattern 'request_queue_size'
```

Hash source yang dipakai 14C: `B40ADC402EBE96B0C7E8B8923170D77D1E1626381A3E4D14812FC6467529B8EE`.
Jika hash berbeda setelah perubahan yang disengaja, itu wajar; pastikan perubahan
dipahami dan tidak ada edit saat demo.

### 2.8 Evidence tidak valid

```powershell
$evidence = '<path-file-evidence>'
(Get-FileHash -LiteralPath $evidence -Algorithm SHA256).Hash
```

Bandingkan dengan hash di Evidence Viewer. Jika berbeda:

1. Jangan mengklaim evidence valid.
2. Jangan mengedit file atau indeks.
3. Simpan salinan untuk investigasi.
4. Ulangi eksekusi dan verifikasi evidence baru.

Pada 14C, lima screenshot memiliki hash sama karena kontennya identik. Itu bukan
error.

### 2.9 DOCX

```powershell
& .\.venv-scanner\Scripts\python.exe -m pip show python-docx
```

Harus menunjukkan versi `1.2.0`. Jika tidak, pasang `requirements.txt` pada venv yang
sama. Approval DOCX hanya tersedia setelah seluruh bagian unverified
di-acknowledge. Jangan mengakali status dokumen.

### 2.10 Laporan tidak tersimpan

Aplikasi dapat menampilkan hasil inspeksi tetapi gagal menyimpan laporan. Jangan
mengklaim laporan ada. Periksa pesan `[WARNING]`, ruang disk, dan izin folder
`reports/` di DataRoot. Ulangi inspeksi setelah masalah diperbaiki.

---

## 3. Kondisi berhenti (stop conditions)

Hentikan demo dan laporkan, tanpa melanjutkan, bila:

- target mengarah ke host selain `127.0.0.1:8000`;
- muncul CAPTCHA, Cloudflare Challenge, atau WAF;
- server membalas 403 berulang sampai threshold;
- ada permintaan login/kredensial nyata;
- muncul data klien atau data produksi;
- evidence tidak dapat diverifikasi dan tidak ada waktu untuk mengulang;
- port 8000 dipakai proses tidak dikenal;
- ada permintaan mengubah source, menghapus file, atau menjalankan perintah Git
  destruktif saat demo.

Kalimat yang digunakan: "Demo dihentikan pada batas keamanan; hasil yang sudah
terverifikasi dicatat, sisanya tidak diklaim."

---

## 4. Jangan panik: keadaan working tree pra-demo

`git status` pada baseline Checkpoint 15 menunjukkan 3 file tracked dimodifikasi
(14A/14B/BL-17) dan 36 file `docs/opencode/*` berstatus deleted, dengan salinan
byte-identik di `docs/`. Keadaan ini sudah ada sebelum Checkpoint 15 dan **bukan**
kegagalan demo.

Jangan:

- `git restore` / `git checkout --` untuk "mengembalikan" file;
- menghapus salinan di `docs/`;
- `git clean` atau `git reset --hard`.

Catat sebagai temuan working tree dan minta keputusan pemilik repository.

---

## 5. Perintah diagnostik ringkas

```powershell
Set-Location 'C:\Users\rbz-01-pc\Projects\AI-QA-Assistant'
& .\.venv-scanner\Scripts\python.exe --version
& .\.venv-scanner\Scripts\python.exe -m playwright --version
(Invoke-WebRequest 'http://127.0.0.1:8000/' -UseBasicParsing -TimeoutSec 10).StatusCode
Get-NetTCPConnection -LocalPort 8000 -State Listen |
  Select-Object LocalAddress, LocalPort, OwningProcess
& .\.venv-scanner\Scripts\python.exe tools\run_tests_isolated.py tests\test_test_execution_engine.py
```

Jangan menjalankan seluruh test suite sekaligus pada satu proses. Runner terisolasi
menjalankan satu modul per proses.
