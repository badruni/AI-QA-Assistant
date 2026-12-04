# AI QA Assistant - Checkpoint Q
**Tanggal:** 30 November 2026
**Status:** PASS

## Ringkasan

Classification engine dibangun di `core/finding_classifier.py` dengan 22 unit test lulus. Full regression 419 PASS, 3 SKIP.

## File baru

- `core/finding_classifier.py`
- `tests/test_finding_classifier.py`
- `docs/AI_QA_Assistant_CHECKPOINT_2026-11-30_Q.md`

## API classification engine

- `ClassificationContext(project_id, source, url=None, evidence_ids=(), issue_key=None, store=None)`
- `classify_image_result(result, context) -> Finding | None`
- `classify_link_result(result, context) -> Finding | None`
- `classify_uat_finding(uat_finding, context) -> Finding | None`
- `classify_uat_findings(...) -> list[Finding]`
- `classify_discovery_page(page, context) -> Finding | None`
- `classify_authentication_result(result, context) -> list[Finding]` (selalu [])
- `classify_access_restriction_result(...) -> None`
- `classify_result(result, context) -> ...` (dispatcher)
- `classify_results(results, context) -> list[Finding]`

## Mapping kategori dan status

| Sumber | Kondisi | Category | Status | Severity |
|---|---|---|---|---|
| Image | HTTP 4xx | broken_image | confirmed | medium |
| Image | HTTP 5xx | broken_image | confirmed | high |
| Image | decode failure | broken_image | potential | medium |
| Image | timeout | broken_image | needs_review | low |
| Image | inconclusive | broken_image | needs_review | info |
| Image | access restricted/blocked/passed | — | None | — |
| Link (internal) | HTTP 4xx | broken_link | confirmed | medium/high |
| Link (internal) | timeout | broken_link | needs_review | low |
| Link (internal) | inconclusive (redirect) | broken_link | needs_review | info |
| Link (anchor) | not found | navigation | confirmed | low |
| Link (external/sensitive/special) | — | — | None | — |
| UAT finding | a11y/structure | accessibility | needs_review | low |
| Discovery page | HTTP 4xx | navigation | potential | medium |
| Discovery page | timeout | navigation | needs_review | low |
| Discovery page | inconclusive | navigation | needs_review | info |
| Discovery page | access restricted/blocked/passed | — | None | — |
| Authentication | login detected/none | — | [] (observation) | — |
| Access restriction | 401/403/429/Cloudflare/WAF/CAPTCHA | — | None (bukan bug) | — |

## False-positive safeguards

- Access restriction tidak pernah menjadi finding fungsional.
- Authentication observation bukan bug.
- Link eksternal yang tidak diperiksa tidak menjadi finding.
- Hasil incomplete (INCONCLUSIVE/TIMEOUT) menjadi needs_review, bukan confirmed.
- Tidak ada network request atau browser.

## Hasil test

- `tests.test_finding_classifier`: 22 PASS, 0 FAIL, 0 SKIP.
- `tests.test_findings`: 28 PASS.
- Full suite: 419 PASS, 0 FAIL, 3 SKIP.
- `git diff --check`: bersih.

## Risiko / keterbatasan

- Classifier tidak terintegrasi ke scanner (sesuai scope).
- ID generation menggunakan store sementara jika tidak disediakan; dedup lintas pemanggilan memerlukan store yang sama.
- Severity/confidence adalah heuristik awal, perlu kalibrasi dengan ground truth.

## Keputusan

PASS. Implementasi aman untuk direview. Tidak melanjutkan ke Checkpoint R. Menunggu review ChatGPT.