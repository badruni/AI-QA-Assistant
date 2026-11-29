# Checkpoint I — Mapping Approval Review

**Generated:** 2026-11-29 22:08:32
**Source:** docs/FR_SCENARIO_EVIDENCE_CROSSWALK_2026-11-29.md and docs/REQUIREMENTS_TEST_MATRIX.md
**Mode:** review worksheet generation only; no mapping has been approved.

## Summary

| Item | Count |
|---|---:|
| Functional Requirements | 16 |
| Planning Scenarios | 22 |
| Candidate FR ↔ Planning links in worksheet | 46 |
| Bidirectional candidates | 45 |
| One-sided candidates requiring inspection | 1 |
| FR with no candidate in Checkpoint H | 7 |

## Approval rules

- Pending is the initial state for every link. This batch does not approve or reject links.
- Change ApprovalStatus only after a human review. Allowed values: Approved, Rejected, Needs Clarification, Pending.
- Approved requires objective, scenario steps, expected result, safety boundary, and minimum evidence to support the requirement.
- A one-sided candidate must be reconciled before approval.
- A missing candidate is a coverage-design gap, not an invitation to invent a mapping.
- Planning Scenario IDs are not Runtime Scenario IDs. This checkpoint does not create Planning ↔ Runtime or E2E links.
- Do not mark any test Pass or create actual evidence from this mapping exercise.

## FR with no candidate

- FR-003 — cross-cutting / scenario design review required.
- FR-005 — cross-cutting / scenario design review required.
- FR-010 — cross-cutting / scenario design review required.
- FR-011 — cross-cutting / scenario design review required.
- FR-012 — cross-cutting / scenario design review required.
- FR-014 — cross-cutting / scenario design review required.
- FR-015 — cross-cutting / scenario design review required.

## Output files

- docs/MAPPING_APPROVAL_WORKSHEET_2026-11-29.csv
- docs/MAPPING_APPROVAL_REPORT_2026-11-29.md
- docs/AI_QA_Assistant_CHECKPOINT_2026-11-29_Checkpoint_I.md

## Next human action

Review the CSV row by row. For each candidate, fill ReviewerDecision and ReviewerNotes, then set ApprovalStatus to Approved, Rejected, or Needs Clarification. Keep unsupported mappings as Pending.

## Script and backup policy

One-off scripts must be stored in C:\Users\ASUS\Projects\Script_batch, not Downloads or the repository root. Backups must be stored in C:\Users\ASUS\AI_QA_Assistant_Backups. If using another laptop, verify/adapt both paths before execution.