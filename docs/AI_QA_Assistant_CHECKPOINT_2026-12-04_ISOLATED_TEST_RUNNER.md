# AI QA Assistant — Checkpoint: Isolated Test Runner (6D)

**Document ID:** AI_QA_Assistant_CHECKPOINT_2026-12-04_ISOLATED_TEST_RUNNER
**Date:** 4 December 2026 (Asia/Jakarta)
**Checkpoint type:** Implementation + verification
**Protocol applied:** `docs/OPENCODE_WORKING_PROTOCOL.md` v1.1

---

## 1. Root Cause

`core.data_paths.get_data_root()` evaluates `AI_QA_DATA_DIR` at import time.
Tests that import `core.*` without forcing the variable (or that run in a
shell where it points at the user's DataRoot) inherit that DataRoot. The
8 test files fixed in 6A/6B used forced override + atexit restore, but the
residual risk remained for the other 48 files and for import ordering.

## 2. Design

`tools/run_tests_isolated.py`:
- Creates a temporary DataRoot under `%TEMP%` (`ai_qa_test_*`).
- Sets `AI_QA_DATA_DIR` and `AI_QA_TEST_RUNNER_ACTIVE=1` **before** launching
  the test subprocess.
- Runs `python -m unittest` as a subprocess with the isolated environment.
- Cleans up the temporary DataRoot afterwards.
- Returns the test process exit code.

No new dependencies. The runner does not import any application module itself,
so `core.data_paths` is evaluated inside the child process with the isolated
variable already set.

## 3. Files Changed

| File | Change |
| --- | --- |
| `tools/run_tests_isolated.py` | New isolated test runner (subprocess-based). |
| `tests/test_isolated_runner.py` | New regression test (passes only under the runner). |
| `docs/TESTING.md` | New testing guide documenting the runner. |

## 4. Backup

No existing files were modified; only new files were created. No backup
required (nothing to revert).

## 5. Evidence: Environment Set Before Import

- `tools/run_tests_isolated.py` sets `os.environ["AI_QA_DATA_DIR"]` to the
  temp root and writes `runner_marker.txt` **before** spawning the subprocess.
- `tests/test_isolated_runner.py` verifies `core.data_paths.PROJECTS_DIR` is
  under a temp path and not the user's DataRoot.
- When run via the runner, the test passes.

## 6. Regression Test

`tests/test_isolated_runner.py::TestIsolatedRunner::test_runner_isolated_dataroot`:
- Skips when not under the runner.
- Asserts `data_paths.PROJECTS_DIR` is under a temp path (not user DataRoot).
- Creates project `RUNNERISO` and asserts it does not land in user DataRoot.

## 7. Test Results

Run with `AI_QA_DATA_DIR` deliberately set to `C:\Users\ASUS\AI_QA_Assistant_Data`:

| Command | Result |
| --- | --- |
| `python tools/run_tests_isolated.py` | **570 passed, 1 error (pre-existing), 3 skipped** |

The single error is `test_matrix_has_22_unique_planning_scenarios`
(pre-existing matrix section-number mismatch from the 1 Dec rebaseline,
unrelated to this checkpoint).

## 8. User DataRoot Verification

- `RUNNERISO` was **not** created in `C:\Users\ASUS\AI_QA_Assistant_Data\projects`.
- No file or folder in the user DataRoot was modified by the runner run.
- The runner's temp DataRoot was removed after completion.

## 9. How to Run Tests

See `docs/TESTING.md`. Summary:

```powershell
$env:AI_QA_DATA_DIR = "C:\Users\ASUS\AI_QA_Assistant_Data"
.\.venv-scanner\Scripts\python.exe tools/run_tests_isolated.py
```

## 10. Final Status

**VERIFIED**

The isolated test runner eliminates the residual import-time DataRoot risk.
All tests pass under the runner (except one pre-existing, unrelated failure).
No user DataRoot modification occurred.
