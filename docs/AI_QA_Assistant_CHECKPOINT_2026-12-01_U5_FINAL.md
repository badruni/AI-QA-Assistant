# AI QA Assistant — Checkpoint Resmi U5 (FINAL)
**Tanggal:** 1 Desember 2026
**Status:** ACCEPTED / PASS (dengan catatan sumber verifikasi)

## 1. Ringkasan tujuan U5
U5 menambahkan kemampuan opsional untuk menghasilkan usulan Test Case dari hasil Website Discovery / Unified QA menggunakan AI lokal. Tujuannya membantu QA Engineer menyusun skenario yang lebih kontekstual tanpa menggantikan rule-based generator, tanpa mengirim data ke cloud, dan tanpa menjalankan aksi yang mengubah data.

Prinsip yang dipertahankan:
- AI hanya menghasilkan usulan, bukan sumber kebenaran.
- Semua Test Case AI wajib `needs_review`.
- Rule-based U2 tetap berfungsi tanpa AI.
- Kegagalan AI tidak boleh menghentikan scanner atau merusak data Test Case.

## 2. Implementasi AI Provider dan AI Scenario Generator
- `core/ai_provider.py`
  - `AIConfig` dengan validasi konfigurasi (provider, endpoint loopback, model, timeout, batas input/output).
  - `AIProvider` sebagai abstraksi dasar.
  - `OllamaProvider` sebagai implementasi HTTP lokal.
  - Error terklasifikasi: `AIProviderUnavailable`, `AIProviderTimeout`, `AIProviderInvalidResponse`.
  - Proxy environment dinonaktifkan agar request localhost tidak diteruskan ke proxy eksternal.
- `core/ai_scenario_generator.py`
  - `generate_ai_scenarios()`: membangun prompt terbatas, meminta structured output, memvalidasi, deduplikasi, dan menyimpan.
  - `generate_hybrid_scenarios()`: menjalankan rule-based U2 lebih dulu, lalu menambahkan usulan AI dari satu provider Ollama yang lolos validasi. Ini adalah komposisi output di level generator, bukan orkestrasi multi-provider.
  - Prompt hanya memuat metadata discovery yang sudah dibatasi; nilai input form, cookie, dan kredensial tidak dikirim.

## 3. Integrasi Ollama dengan model llama3.2:1b
- Endpoint default: `http://localhost:11434`.
- Model default: `llama3.2:1b`, dapat diubah lewat `AI_QA_AI_MODEL`.
- Model tidak diunduh atau dipasang otomatis.
- Status provider memeriksa `/api/tags` dan memastikan model terpasang sebelum generate.
- Pada pengujian live sebelumnya (dilaporkan OpenCode): Ollama 0.40.16 + `llama3.2:1b` berhasil menghasilkan 5 skenario dari data sintetis, 0 di-skip, 0 duplikat.

## 4. JSON Schema structured output
- `OllamaProvider.generate(prompt, response_format=None)` mengirim field `format` berisi JSON Schema ke `POST /api/generate`.
- Skema respons berupa array level atas, bukan object wrapper.
- Skema mencerminkan validator:
  - `step_number` bertipe integer.
  - `action` hanya enum read-only.
  - `category` hanya enum aplikasi.
  - `confidence` hanya `high/medium/low`.
  - `source_pages` berupa array string.
- Batas permintaan: 1–5 skenario dan maksimal 4 langkah per skenario.
- `num_predict` diskalakan dari `AI_QA_AI_MAX_OUTPUT` (minimum 1024) agar array tidak terpotong.
- Respons bukan array, JSON terpotong, object wrapper, atau array kosong ditolak dengan pesan aman; tidak disimpan dan tidak dianggap sukses.

## 5. Validasi output AI dan pembatasan action read-only
Validator `_validate_scenario()` tetap menjadi sumber kebenaran dan tidak dilonggarkan. Yang diperiksa:
- Tipe dan panjang field.
- Enum kategori dan confidence.
- `step_number` integer dan berurutan.
- `source_pages` harus subset URL discovery.
- Target `navigate` harus URL discovery.
- Action hanya `navigate`, `assert_visible`, `assert_text`, `screenshot`, `wait`, `inspect`.
- `click`, `fill`, `submit`, `delete`, `purchase`, login, dan aksi perubahan data ditolak.

## 6. URL allowlist dan sanitasi output
- Allowlist dibangun dari halaman discovery dan internal link yang valid.
- URL dengan query sensitif tidak dimasukkan ke prompt.
- `sanitize_text()` diterapkan pada title, description, expected result, step target/value/expected, error, dan preconditions.
- `TestCase.__post_init__` menyanitasi ulang sebagai lapisan kedua.

## 7. Status Test Case AI: needs_review
Semua Test Case yang dihasilkan AI dipaksa:
- `automation_status = needs_review`
- `generated_by = ai`
- ditambah catatan “Wajib ditinjau manusia sebelum eksekusi.”

AI tidak dapat menandai Test Case sebagai `executable`, `passed`, atau `failed`.

## 8. Perbaikan sanitasi preconditions tanggal 1 Desember
- `_validate_scenario()` sekarang memanggil `sanitize_text()` untuk setiap string `preconditions` sebelum `TestCase` dibuat.
- Validasi tipe string, maksimal 10 item, dan maksimal 300 karakter tetap berlaku; panjang hasil sanitasi juga dicek ≤300 karakter.
- `TestCase.__post_init__` tetap menyanitasi ulang.
- Test baru membuktikan redaksi `token=abc123` dan `Authorization: Bearer abc123`.
- Backup: `backups/before_u5_preconditions_sanitize_20261201_044926/`.

## 9. Daftar file yang berubah (lingkup U5)
- `core/ai_provider.py` (baru)
- `core/ai_scenario_generator.py` (baru)
- `agent.py` (menu 13 dan handler AI Scenario Generator)
- `tests/test_ai_scenario_generation.py` (baru)
- `docs/AI_QA_Assistant_CHECKPOINT_2026-11-30_U5.md` (baru)
- `docs/AI_QA_Assistant_CHECKPOINT_2026-12-01_U5_Sanitasi_Preconditions.md` (baru)
- `docs/AI_QA_Assistant_CHECKPOINT_2026-12-01_U5_FINAL.md` (dokumen ini)

Catatan: `core/report_manager.py` dan `core/test_execution_engine.py` termasuk perubahan checkpoint U4, bukan U5.

## 10. Lokasi backup
- Structured output: `backups/before_checkpoint_u5_structured_output_20261130_175107/`
- Preconditions sanitization: `backups/before_u5_preconditions_sanitize_20261201_044926/`
- Backup U5 awal: `backups/before_checkpoint_u5_20261130_162458/`
- Backup dokumentasi sebelum checkpoint final dan assessment U6: `backups/before_u5_final_u6_assessment_20261201_052729/`

## 11. Hasil pengujian
| Pengujian | Hasil | Sumber |
|---|---|---|
| Unit test U5 (`tests.test_ai_scenario_generation`) | 26 PASS | Dilaporkan OpenCode |
| Full regression | 545 PASS, 0 FAIL, 3 SKIP | Dilaporkan OpenCode |
| Live Ollama (`llama3.2:1b`, data sintetis) | 5 skenario dibuat, 0 skip, 0 duplikat, semua `needs_review` | Dilaporkan OpenCode |

3 SKIP adalah keterbatasan environment symlink (WinError 1314), bukan kegagalan kode.

## 12. Pembedaan bukti
- **Source dan backup:** telah diperiksa langsung pada repository (VERIFIED).
- **Hasil unit test, full regression, dan live Ollama:** dilaporkan oleh OpenCode pada sesi pengujian sebelumnya (REPORTED). Tidak dijalankan ulang pada checkpoint dokumentasi ini.
- **Kualitas model pada data non-sintetis:** belum diukur (UNKNOWN).

## 13. Keterbatasan yang masih diketahui
- Kualitas `llama3.2:1b` terbatas; usulan bisa dangkal dan tetap memerlukan review manusia.
- Satu permintaan dibatasi 5 skenario / 4 langkah untuk menghindari output terpotong.
- Hanya provider Ollama lokal; belum ada provider cloud.
- Belum ada AI Response Cache.
- Sanitasi berbasis pattern, tidak menjamin semua rahasia terdeteksi.
- Menu 13 belum diuji end-to-end dengan laporan proyek nyata; live test dilakukan pada level provider + generator.
- `sanitize_text()` tidak menggantikan kontrol akses; data tetap dibatasi sebelum dikirim ke model.

## 14. Keputusan arsitektur
- Versi sekarang menggunakan Ollama lokal.
- Struktur `AIProvider` / `AIConfig` dipersiapkan agar provider lain dapat ditambahkan tanpa mengubah generator.
- Hybrid yang sudah ada di U5 adalah `generate_hybrid_scenarios()`: output rule-based U2 dijalankan lebih dulu, lalu usulan AI dari satu provider Ollama ditambahkan setelah validasi. Ini bukan hybrid multi-provider.
- Hybrid multi-provider versi 2 (beberapa provider/model, routing/fallback, penggabungan/ranking lintas sumber, dan kebijakan cache/token) belum diimplementasikan dan masih berupa rencana.
- AI Response Cache dan penghematan token belum diputuskan.
- Tidak ada dependency baru untuk U5.

## 15. Status akhir
**ACCEPTED / PASS**, dengan catatan:
- Implementasi dan dokumentasi sumber telah diverifikasi.
- Angka test dan live integration berasal dari laporan OpenCode, bukan pengukuran ulang pada checkpoint ini.
- Tidak ada commit atau push Git pada checkpoint ini.
