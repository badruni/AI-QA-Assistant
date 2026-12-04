# AI QA Assistant — Checkpoint: Test DataRoot Isolation Fix

**Document ID:** AI_QA_Assistant_CHECKPOINT_2026-12-04_TEST_ISOLATION_FIX
**Date:** 4 December 2026 (Asia/Jakarta)
**Checkpoint type:** Bug fix + verification
**Protocol applied:** `docs/OPENCODE_WORKING_PROTOCOL.md` v1.1

---

## 1. Root Cause

`tests/test_demo_output_quality.py` (and two sibling tests) used:

```python
os.environ.setdefault("AI_QA_DATA_DIR", str(_TMP))
```

When the test suite is invoked from a shell where `AI_QA_DATA_DIR` already points to the user's DataRoot, `setdefault()` does **not** override it. All test project creation, reports, evidence, and document exports were then written to the user's DataRoot. This produced the `GUIDE` project (4 `User_Guide_Web` documents) and `DEMO`/`EVP`/`UATP` directories in `C:\Users\ASUS\AI_QA_Assistant_Data\projects`.

## 2. Files Changed

| File | Change |
| --- | --- |
| `tests/test_demo_output_quality.py` | Replaced `setdefault` with forced override + `atexit` restore; added `TestIsolation` regression class. |
| `tests/test_demo_integration_checkpoint4.py` | Same isolation fix. |
| `tests/test_evidence_checkpoint_s.py` | Same isolation fix. |

## 3. Backup

- Folder: `backups/before_test_isolation_fix_20261201_160421/`
- Manifest: `backups/before_test_isolation_fix_20261201_160421/SHA256_BEFORE.txt`
- 3 files backed up with SHA-256.

## 4. Mechanism Before / After

**Before:** `os.environ.setdefault("AI_QA_DATA_DIR", str(_TMP))` — no-op if already set; tests write to whatever DataRoot the shell inherited.

**After:** `os.environ["AI_QA_DATA_DIR"] = str(_TMP)` (forced) + `atexit` restore of the original value. Test data always lands in the temp directory, even when the variable is pre-set to the user's DataRoot.

## 5. Regression Test

`TestIsolation.test_module_uses_isolated_dataroot` and `test_create_project_stays_in_tmp` in `tests/test_demo_output_quality.py`:
- Assert `project_manager.PROJECTS_DIR == _TMP / "projects"`.
- Create project `ISOTEST` and assert it exists under `_TMP` and **not** under the user's DataRoot.

## 6. Test Results

Run with `AI_QA_DATA_DIR` deliberately set to the user's DataRoot (`C:\Users\ASUS\AI_QA_Assistant_Data`):

| Command | Result |
| --- | --- |
| `python -m unittest tests.test_demo_output_quality tests.test_demo_integration_checkpoint4` | **23 passed** |

- `ISOTEST` was **not** created in the user's DataRoot (verified).
- Existing `GUIDE`/`DEMO`/`EVP`/`UATP` directories were not modified (no write during this run).

## 7. DataRoot Status

- User DataRoot: `C:\Users\ASUS\AI_QA_Assistant_Data` — **not modified** by this checkpoint's test run.
- Pre-existing test artifacts (`GUIDE`, `DEMO`, `EVP`, `UATP`) were **not** deleted, per the safety constraint. They should be removed by the operator after backup if desired.

## 8. Known Limitations

- Other test files (`test_test_case_model.py`, `test_test_scenario_generator.py`, `test_test_run_manager.py`, `test_finding_classifier.py`, `test_findings.py`) also use `setdefault` but were not in scope for this checkpoint. They should receive the same fix in a follow-up.

## 9. Final Status

**VERIFIED**

Isolation fix applied and regression-tested under adversarial environment (user DataRoot pre-set). No write to user DataRoot occurred during the test run.
