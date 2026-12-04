# AI QA Assistant - Checkpoint P
**Tanggal:** 30 November 2026
**Status:** PASS

## Ringkasan

Fondasi Finding Model dibangun di `core/findings.py` dengan test di `tests/test_findings.py`.

## Arsitektur

- Modul baru: `core/findings.py` (standard library only).
- Enums: `FindingCategory`, `FindingSeverity`, `FindingConfidence`, `FindingStatus`, `FindingReproducibility`, `FindingSource`.
- Dataclass `Finding` (frozen) dengan validasi di `__post_init__`.
- `FindingStore` per project (directory-based) dengan file lock (O_EXCL) dan atomic write.
- Sequence persisten di `<project_dir>/findings/sequence.json`.
- Findings persisten di `<project_dir>/findings/findings.json`.
- `normalize_url_for_fingerprint`, `compute_fingerprint`, `create_finding`, `deduplicate_finding`.

## Cara kerja Finding ID

- Format: `FND-<project_id>-<YYYYMMDD>-<seq4+>`.
- Sequence monotonik per project, persisten, tidak reset saat restart.
- Concurrency: file lock (O_EXCL) dengan stale-lock handling.

## Fingerprint dan deduplication

- Fingerprint = SHA-256(`category|normalized_url|issue_key`).
- Normalisasi URL: lowercase scheme/host, drop default port, trim trailing slash, sort query, drop fragment.
- Dedup: fingerprint sama → update `last_seen_at`, `occurrence_count += 1`, union `evidence_ids`; ID tetap.

## Isolasi project dan concurrency

- Storage per project directory; project_id divalidasi.
- Test project isolation dan concurrent ID generation: PASS.

## Hasil test

- `tests.test_findings`: 28 PASS, 0 FAIL, 0 SKIP.
- Full unittest suite: 397 PASS, 0 FAIL, 3 SKIP (symlink-gated, lingkungan).
- `git diff --check`: bersih.

## Risiko / keterbatasan

- File lock menggunakan stale threshold 30 detik; cross-process contention ekstrem belum diuji.
- `FindingStatus` hanya confirmed/potential/needs_review; blocked/access restricted bukan finding (sesuai scope).
- Belum terintegrasi ke scanner/report (sesuai scope Checkpoint P).

## Keputusan

PASS. Implementasi aman untuk direview. Tidak ada perbaikan wajib sebelum Checkpoint P dinyatakan selesai. Tidak melanjutkan ke Checkpoint Q.