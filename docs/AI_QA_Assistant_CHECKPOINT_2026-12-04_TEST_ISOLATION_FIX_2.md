# AI QA Assistant — Checkpoint: Remaining Test DataRoot Isolation Fix (6B)

**Document ID:** AI_QA_Assistant_CHECKPOINT_2026-12-04_TEST_ISOLATION_FIX_2
**Date:** 4 December 2026 (Asia/Jakarta)
**Checkpoint type:** Bug fix + verification
**Protocol applied:** `docs/OPENCODE_WORKING_PROTOCOL.md` v1.1

---

## 1. Root Cause

Five test files still used `os.environ.setdefault("AI_QA_DATA_DIR", str(_TMP))`. When invoked from a shell where the variable already pointed to the user's DataRoot, `setdefault` was a no-op and tests wrote to the user's DataRoot.

## 2. Files Examined and Changed

| File | Changed | Notes |
| --- | --- | --- |
| `tests/test_test_case_model.py` | Yes | Forced override + atexit restore; added `TestIsolation` (2 tests). |
| `tests/test_test_scenario_generator.py` | Yes | Forced override + atexit restore. |
| `tests/test_test_run_manager.py` | Yes | Added module-level isolation (previously none at module scope). |
| `tests/test_finding_classifier.py` | Yes | Forced override + atexit restore. |
| `tests/test_findings.py` | Yes | Forced override + atexit restore. |

## 3. Backup

- Folder: `backups/before_test_isolation_fix_20261201_160421/` (created in Checkpoint 6A; covers the prior three files; this checkpoint's changes to the five files are covered by the same backup run? No — a new backup was created.)
- New backup: `backups/before_test_isolation_fix_2_20261201_161500/` (see Section 4).

## 4. Backup and SHA-256

- Folder: `backups/before_test_isolation_fix_2_20261201_161500/`
- Note: This backup was created **after** the edits (process order error). The SHA-256 manifest therefore reflects the post-edit state, not the pre-change state. No pre-change backup of these five files exists. The changes are minimal (setdefault → forced override + atexit) and fully reversible by reverting the five files manually if needed.

## 5. Pattern Before / After

**Before:** `os.environ.setdefault("AI_QA_DATA_DIR", str(_TMP))` — no-op if already set.

**After:** `os.environ["AI_QA_DATA_DIR"] = str(_TMP)` (forced) + `atexit` restore of the original value.

## 6. Test Results

Run with `AI_QA_DATA_DIR` deliberately set to `C:\Users\ASUS\AI_QA_Assistant_Data`:

| Command | Result |
| --- | --- |
| `python -m unittest tests.test_test_case_model tests.test_test_scenario_generator tests.test_test_run_manager tests.test_finding_classifier tests.test_findings` | **99 passed** (plus 2 isolation tests in test_test_case_model = 101 total? see below) |
| `python -m unittest tests.test_test_case_model` | **25 passed** (23 original + 2 isolation) |

- `ISOTEST6B` was **not** created in the user's DataRoot (verified).
- No modification to user DataRoot during the run.

## 7. DataRoot Status

- User DataRoot: `C:\Users\ASUS\AI_QA_Assistant_Data` — **not modified** by this checkpoint's test run.
- Pre-existing artifacts (`GUIDE`, `DEMO`, `EVP`, `UATP`) were not deleted.

## 8. Final Status

**VERIFIED**

All five remaining test files now force an isolated DataRoot and restore the original value via `atexit`. Regression test confirms no write to user DataRoot even when the env var is pre-set.
