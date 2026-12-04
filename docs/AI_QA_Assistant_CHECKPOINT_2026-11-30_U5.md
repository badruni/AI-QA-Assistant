# Checkpoint U5 — AI-Assisted Scenario Generation

## Tujuan
U5 menambahkan AI lokal opsional untuk mengusulkan Test Case dari laporan Unified QA terakhir. Rule-based U2 tetap tersedia dan tidak memerlukan AI.

## Komponen
- `core/ai_provider.py`: konfigurasi dan provider Ollama melalui HTTP lokal.
- `core/ai_scenario_generator.py`: prompt terbatas, JSON Schema, validasi output, deduplikasi, penyimpanan melalui `TestCaseStore`.
- `agent.py`: menu 13 untuk memilih rule-based, AI-assisted, atau hybrid.

## Structured output
- `OllamaProvider.generate(prompt, response_format=None)` mengirim field `format` berisi JSON Schema ke `POST /api/generate`. Parameter bersifat opsional agar provider lama tetap kompatibel.
- Skema di `core/ai_scenario_generator.py` mencerminkan validator: respons wajib berupa array 1–5 skenario, `step_number` bertipe integer, `action` hanya enum read-only (`navigate`, `assert_visible`, `assert_text`, `screenshot`, `wait`, `inspect`), `category` hanya enum aplikasi, dan `source_pages` berupa string.
- `_validate_scenario()` tetap menjadi sumber kebenaran dan tidak dilonggarkan. Skema hanya membatasi decoding model; output tetap diperiksa ulang.
- Respons yang bukan array (misalnya object wrapper), JSON terpotong, atau gagal skema tidak disimpan dan dilaporkan dengan pesan aman: `Respons AI bukan JSON array sesuai skema.`
- Batas token `num_predict` mengikuti `AI_QA_AI_MAX_OUTPUT` (minimum 1024) agar array tidak terpotong di tengah string.

## Memilih model
- Lihat model terpasang: `ollama list` atau `GET http://localhost:11434/api/tags`.
- Pilih model lewat `AI_QA_AI_MODEL` (default `llama3.2:1b`). Model harus sudah terpasang; aplikasi tidak mengunduh atau memasang model.
- Kualitas `llama3.2:1b` terbatas. Model yang lebih besar dapat dipakai tanpa perubahan kode, tetapi tetap wajib lolos validasi dan review manusia.

## Privasi dan keamanan
- Endpoint hanya menerima `http://localhost`, `http://127.0.0.1`, atau `http://[::1]`.
- Tidak ada provider cloud, pengunduhan model, atau instalasi Ollama.
- Data yang dikirim ke Ollama hanya metadata discovery, ringkasan status gambar/link, temuan UAT, dan klasifikasi autentikasi. Response preview, nilai input form, cookie, dan kredensial tidak dimasukkan.
- Input discovery diperlakukan sebagai data tidak tepercaya, bukan instruksi.
- Source page dan target navigasi harus cocok dengan URL yang ditemukan.
- Hanya action read-only yang diterima.
- Semua Test Case AI berstatus `needs_review`; AI tidak dapat menandainya executable, passed, atau failed.
- Setiap string `preconditions` disanitasi dengan `sanitize_text()` sebelum disimpan; tipe string, maksimal 10 item, dan 300 karakter tetap divalidasi.
- Output invalid tidak disimpan.

## Konfigurasi
Konfigurasi melalui environment variable:
- `AI_QA_AI_ENABLED=1` untuk mengaktifkan AI.
- `AI_QA_AI_PROVIDER=ollama`.
- `AI_QA_AI_ENDPOINT=http://localhost:11434` (loopback saja).
- `AI_QA_AI_MODEL=llama3.2:1b` (default; model harus sudah terpasang).
- `AI_QA_AI_TIMEOUT=30`.
- `AI_QA_AI_MAX_INPUT=8000`.
- `AI_QA_AI_MAX_OUTPUT=8000`.

Menu 13 dapat mengaktifkan AI hanya untuk sesi aplikasi saat ini. Tidak ada perubahan permanen pada environment Windows.

## Cara penggunaan
1. Jalankan menu 10 (Unified QA Workflow) untuk menghasilkan laporan discovery.
2. Jalankan menu 13.
3. Pilih `1` untuk rule-based, `2` untuk AI-assisted, atau `3` untuk hybrid.
4. Untuk mode AI/hybrid, aktifkan AI untuk sesi berjalan jika diminta.
5. Pastikan Ollama aktif dan model yang dipilih sudah terpasang.
6. Periksa Test Case baru. Semua hasil AI harus ditinjau sebelum diubah menjadi executable.

## Perubahan 1 Desember 2026 — sanitasi preconditions
- `_validate_scenario()` sekarang memanggil `sanitize_text()` untuk setiap string `preconditions` sebelum `TestCase` dibuat.
- Validasi lama dipertahankan: harus string, maksimal 10 item, dan maksimal 300 karakter. Panjang hasil sanitasi juga dicek agar tetap ≤300 karakter.
- `TestCase.__post_init__` tetap menyanitasi ulang sebagai lapisan kedua (defense in depth).
- URL allowlist, action read-only, dan pemaksaan `needs_review` tidak berubah.
- Test baru: `test_preconditions_are_sanitized_before_saving` dan `test_preconditions_limits_are_unchanged`.

## Batasan
- Kualitas `llama3.2:1b` belum dievaluasi; integrasi provider tidak membuktikan kualitas model.
- Model yang belum terpasang tidak diunduh otomatis.
- AI hanya menerima data dari laporan Unified QA terbaru.
- Satu permintaan dibatasi 5 skenario dan 4 langkah per skenario agar output tidak terpotong.
- Skenario AI membutuhkan review manusia.
- Belum ada provider cloud dan belum ada dashboard.
- Jika AI gagal pada mode hybrid, hasil rule-based tetap dipertahankan.

## Menguji Ollama secara manual (tanpa mengubah konfigurasi permanen)
Jalankan di PowerShell; variabel environment hanya berlaku untuk sesi tersebut:
```powershell
Invoke-RestMethod http://localhost:11434/api/version
Invoke-RestMethod http://localhost:11434/api/tags | ConvertTo-Json -Depth 3
$env:AI_QA_AI_ENABLED = "1"
$env:AI_QA_AI_MODEL = "llama3.2:1b"
.\.venv-scanner\Scripts\python.exe -m unittest tests.test_ai_scenario_generation -v
```
Untuk uji end-to-end, gunakan proyek sintetis dan menu 13. Jangan mengarahkan discovery ke website klien. Hapus variabel sesi dengan `Remove-Item Env:AI_QA_AI_ENABLED` setelah selesai.

## Pengujian
Jalankan:
```powershell
.\.venv-scanner\Scripts\python.exe -m unittest tests.test_ai_scenario_generation -v
.\.venv-scanner\Scripts\python.exe -m unittest discover -s tests -p "test_*.py"
```
Test unit menggunakan mock HTTP dan fake provider; Ollama aktif tidak diperlukan. Cakupan: payload `format`/schema, array valid, JSON invalid, object wrapper ditolak, `step_number` string ditolak, URL di luar discovery ditolak, action terlarang ditolak, `needs_review`, timeout, HTTP error, provider error, dedup, dan hybrid fallback.

Hasil verifikasi terakhir:
- Unit test AI: 26 PASS.
- Full regression: 545 PASS, 0 FAIL, 3 SKIP.
- Live Ollama 0.40.16 + `llama3.2:1b` dengan data sintetis: 5 skenario dibuat, 0 di-skip, 0 duplikat, semua `needs_review`.

## Kebutuhan berikutnya
U6 berfokus pada CMS inspection setelah CMS scanner tersedia. Kualitas model dapat dievaluasi terpisah dengan data sintetis dan tanpa mengakses website klien.
