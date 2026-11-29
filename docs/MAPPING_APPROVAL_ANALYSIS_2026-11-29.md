# Checkpoint I — Analyst Mapping Review

Generated: 2026-11-29 22:20:44

## Scope and limitation

Analisis ini membandingkan definisi Functional Requirements dan Planning Scenarios pada Requirements Matrix dengan kandidat pada Checkpoint H crosswalk. Ini adalah rekomendasi review, bukan approval final, bukan hasil browser test, dan bukan bukti runtime.

## Recommendation summary

| Recommendation | Count |
|---|---:|
| Recommended — Approve | 31 |
| Recommended — Needs Clarification | 13 |
| Recommended — Reject | 2 |
| Total candidate links | 46 |
| ApprovalStatus other than Pending | 0 |

## Findings

1. FR-009 / SCN-FORM-001 ada di Planning Scenario Matrix (FR-002, FR-008, FR-009), tetapi tidak tercantum pada tabel FR→Planning di Checkpoint H. Worksheet menangkapnya sebagai one-sided candidate. Rekonsiliasi crosswalk wajib sebelum keputusan final.
2. FR-013 / SCN-CONSENT-001 tidak cocok dengan scope Safety Guard. Cookie consent tidak menguji allowlist, rate limit, redirect policy atau 403 stop threshold.
3. FR-007 / SCN-LAZY-001 tidak cocok dengan responsive inspection. Lazy loading mengamati resource saat scroll; SCN-RESP-001 dan SCN-HDR-001 lebih relevan untuk breakpoint/layout.
4. FR-016 / SCN-SEC-001 hanya mendukung sebagian audit trail: request log/status/stop reason ada pada skenario, tetapi timestamp, scanner version dan konfigurasi non-rahasia perlu ditambahkan secara eksplisit.
5. FR-001, FR-002 dan FR-004 memiliki kandidat yang mendukung sebagian requirement, tetapi scenario yang ada belum otomatis memenuhi keseluruhan acceptance notes.

## Seven cross-cutting design gaps

Lihat CROSS_CUTTING_SCENARIO_DESIGN_GAPS_2026-11-29.csv untuk usulan tujuan, evidence minimum dan batas keamanan bagi FR-003, FR-005, FR-010, FR-011, FR-012, FR-014 dan FR-015.

Gap tersebut adalah design brief. Tidak dibuat ID scenario baru dan tidak dipaksakan menjadi mapping.

## Files updated / created

- MAPPING_APPROVAL_WORKSHEET_2026-11-29.csv — ditambah AnalystRecommendation dan AnalystRationale.
- MAPPING_APPROVAL_ANALYSIS_2026-11-29.md — laporan analisis ini.
- CROSS_CUTTING_SCENARIO_DESIGN_GAPS_2026-11-29.csv — tujuh design gaps.
- AI_QA_Assistant_CHECKPOINT_2026-11-29_Checkpoint_I_Analysis.md — catatan checkpoint.

## Approval integrity

Semua ApprovalStatus tetap Pending. Kolom ReviewerDecision dan ReviewerNotes tidak diisi oleh batch. Tidak ada test yang ditandai Pass/Fail dan tidak ada actual evidence yang dibuat.

## Script and backup policy

One-off scripts must be stored in $env:USERPROFILE\Projects\Script_batch, not Downloads or the repository root. Backups must be stored in $env:USERPROFILE\AI_QA_Assistant_Backups. If using another laptop, verify/adapt both paths before execution.