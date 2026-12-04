# Checkpoint Perubahan U5 — Sanitasi Preconditions
**Tanggal:** 1 Desember 2026
**Status:** PASS

## Tujuan
Menutup temuan source review: string `preconditions` pada skenario AI belum eksplisit melewati `sanitize_text()` di `_validate_scenario()`, meskipun `TestCase.__post_init__` sudah menyanitasi ulang.

## File yang diubah
- `core/ai_scenario_generator.py`
- `tests/test_ai_scenario_generation.py`
- `docs/AI_QA_Assistant_CHECKPOINT_2026-11-30_U5.md`

## Perubahan
- Setiap string `preconditions` disanitasi dengan `sanitize_text()` sebelum `TestCase` dibuat.
- Validasi dipertahankan: harus string, maksimal 10 item, maksimal 300 karakter. Panjang hasil sanitasi juga dicek ≤300.
- `TestCase.__post_init__` tetap menjadi lapisan sanitasi kedua.
- URL allowlist, action read-only, enum, dan status `needs_review` tidak diubah.
- Tidak ada dependency baru.

## Test
- `tests.test_ai_scenario_generation`: 26 PASS.
- Full regression: 545 PASS, 0 FAIL, 3 SKIP.
- `git diff --check`: bersih.
- Test baru memakai input sintetis `token=abc123` dan `Authorization: Bearer abc123`, serta memastikan batas 10 item dan 300 karakter tetap berlaku.

## Backup
`backups/before_u5_preconditions_sanitize_20261201_044926/`

## Keterbatasan
- `sanitize_text()` bersifat pattern-based dan tidak menjamin semua rahasia terdeteksi.
- Sanitasi hanya diterapkan pada preconditions; field lain sudah disanitasi di tempatnya masing-masing dan di `TestCase`.
- Tidak ada pengujian live Ollama pada perubahan ini karena perubahan bersifat validasi lokal.

## Catatan
Tidak ada commit/push. Tidak ada data proyek yang diubah.
