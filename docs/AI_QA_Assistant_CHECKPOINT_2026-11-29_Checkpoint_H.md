# AI QA Assistant — Checkpoint H (2026-11-29)

## Tujuan
Membuat baseline FR → Planning Scenario → Runtime/E2E → Evidence crosswalk yang dapat direview tanpa menganggap kandidat sebagai relasi resmi.

## Basis audit
- ZIP: `AI-QA-Assistant_AUDIT_20261129_152043.zip`
- 16 Functional Requirements.
- 22 Planning Scenarios.
- 15 fixed runtime scenarios + 57 dynamic DOM inventory scans = 72.
- 16 Browser E2E methods.
- 3 explicit E2E → runtime ID links ditemukan secara literal.

## Deliverables
- `docs/FR_SCENARIO_EVIDENCE_CROSSWALK_2026-11-29.md`
- `tests/test_fr_scenario_evidence_crosswalk.py`
- Checkpoint document ini.

## Batas interpretasi
- Kandidat FR ↔ Planning Scenario wajib direview manusia.
- Planning ↔ Runtime tidak dipetakan tanpa bukti kesetaraan langkah dan expected result.
- E2E method definition bukan bukti test telah dijalankan.
- Tidak ada evidence artifact aktual yang diidentifikasi dalam ZIP.
- Tidak ada runtime source, dependency, client data, atau Git history yang diubah.

## Verifikasi
Target regression test: 8 tests pada `tests.test_fr_scenario_evidence_crosswalk`. Hasil aktual dicatat setelah batch dijalankan pada Windows pengguna.

## Script Batch Storage Policy
Script sekali pakai disimpan di `C:\Users\ASUS\Projects\Script_batch`, bukan Downloads atau root repository.
Backup disimpan di `C:\Users\ASUS\AI_QA_Assistant_Backups`. Jika berpindah laptop, verifikasi dan sesuaikan kedua lokasi tersebut.