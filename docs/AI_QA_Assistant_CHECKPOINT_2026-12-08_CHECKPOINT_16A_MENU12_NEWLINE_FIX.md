# AI QA Assistant — CHECKPOINT-16A — Menu 12 Newline Fix

**Date and time:** 2026-12-08, 13:29 WIB (UTC+7)
**Phase / active task:** CHECKPOINT-16A — perbaikan tampilan literal `\n` pada Menu 12
**Status:** VERIFIED
**Related checkpoint:** `docs/AI_QA_Assistant_CHECKPOINT_2026-12-02_DEMO_INTEGRATION_1.md` (defect F-12, backlog P1-6)

## Objective and scope

- Objective: Menu 12 (Test Run Manager) must print real newlines, not the literal two-character sequence `\n`.
- In scope: `agent.py` `run_test_run_menu()` and its regression test.
- Out of scope: Menu 10, screenshots, UAT preview, Word integration, other menus, DataRoot, client data, Git history changes.

## Files inspected

- `docs/PROJECT_WORKING_RULES.md`
- `docs/OPENCODE_WORKING_PROTOCOL.md`
- `docs/AI_QA_Assistant_CHECKPOINT_2026-12-02_DEMO_INTEGRATION_1.md`
- `agent.py` (menu dispatch, `run_test_run_menu`, module imports)
- `tests/test_agent_menu_and_restriction.py`
- `tests/test_agent_ai_scenario_menu.py`
- `core/test_run_manager.py` (reference only)

## Root cause

`run_test_run_menu()` in `agent.py` used double-escaped newlines inside `print()` calls:

```python
print("\\nBelum ada proyek aktif.")
```

In a Python string literal `\\n` is a backslash followed by `n`, so the terminal displayed `\n` instead of starting a new line. The rest of `agent.py` already used `"\n"`; only this function had 10 occurrences (lines 1306, 1309, 1315, 1324, 1330, 1335, 1340, 1346, 1355, 1372). The defect was already recorded as F-12 / P1-6 in the 2026-12-02 checkpoint but never fixed.

## Files changed

| File | Change |
|---|---|
| `agent.py` | 10 print strings in `run_test_run_menu()`: `\\n` → `\n`. No other line changed. |
| `tests/test_agent_menu_and_restriction.py` | Added `import inspect` and class `TestRunMenuOutputTests` with 2 regression tests. |

## Files deliberately not changed

- Menu 10, screenshot, UAT preview, and Word integration code.
- 36 tracked `docs/opencode/*` deletions and the 142 untracked files.
- `docs/AI_QA_Assistant_CHECKPOINT_2026-12-02_DEMO_INTEGRATION_1.md` (historical record; superseded by this checkpoint, not rewritten).

## Backup and manifest

- Backup folder: `C:\Users\rbz-01-pc\AI_QA_Assistant_Backups\CHECKPOINT-16A_20261208_132902\`
- Files: `agent.py`, `tests\test_agent_menu_and_restriction.py`
- Manifest: `BACKUP_MANIFEST_SHA256.csv` (both rows VERIFIED, size and SHA-256 identical to source before edit)
- `agent.py` before: `dff585038de6b47fa0aae345a53609cfb8c6fa60e594799fabed417e8d3eb990` (73,374 B)
- `agent.py` after: `8ba7f0d4d33b74dd60f8e2f46a4f778ae2b4189ad737ed75ddbd4e3fda295b53` (73,364 B)
- `tests/test_agent_menu_and_restriction.py` before: `209fb2a977346391b4e9afa7c6364a6a3315cede9b11f1e289d71aa9b86035af` (23,188 B)

## Test commands executed

```text
.venv-scanner\Scripts\python.exe tools\run_tests_isolated.py tests.test_agent_menu_and_restriction -v
.venv-scanner\Scripts\python.exe tools\run_tests_isolated.py tests.test_test_run_manager tests.test_demo_integration_checkpoint4 tests.test_demo_output_quality tests.test_agent_ai_scenario_menu
.venv-scanner\Scripts\python.exe tools\run_tests_isolated.py
.venv-scanner\Scripts\python.exe tools\run_tests_isolated.py tests.test_document_generator
.venv-scanner\Scripts\python.exe tools\run_tests_isolated.py tests.test_test_case_model tests.test_document_generator
```

## Actual test results

| Run | Result |
|---|---|
| `tests.test_agent_menu_and_restriction` (incl. 2 new tests) | 25 tests, **OK** |
| Related modules (`test_test_run_manager`, `test_demo_integration_checkpoint4`, `test_demo_output_quality`, `test_agent_ai_scenario_menu`) | 43 tests, **OK** |
| Full isolated suite | 636 tests, **3 errors**, 1 skipped |
| `tests.test_document_generator` alone | 3 tests, **OK** |
| `tests.test_test_case_model` + `tests.test_document_generator` | **same 3 errors** reproduced |

The 3 full-suite errors are pre-existing and environmental: an import-time `AI_QA_DATA_DIR` binding in `core.project_manager.PROJECTS_DIR` means `test_document_generator` cannot find its fixture project when another module imported `core` first. The errors reproduce without importing `agent.py` or the modified test module. They are recorded as an out-of-scope finding, not introduced by CHECKPOINT-16A.

## Verification results

- `\\n` occurrences in `agent.py`: 10 before, **0** after.
- Diff against backup: exactly 10 changed lines, all inside `run_test_run_menu()`.
- `py_compile` on both changed files: exit 0.
- Format: UTF-8, CRLF preserved (1,811 CRLF in `agent.py`, 535 in the test), final newline present, no new trailing whitespace (the 2 trailing-whitespace lines in `agent.py` are pre-existing and untouched).
- `git status`: 2 modified (`agent.py`, `tests/test_agent_menu_and_restriction.py`), 36 deleted unchanged, 142 untracked unchanged, 0 staged.
- `HEAD` = `origin/master` = `0641514a2497f9f52e9277ede9d1ab819f8ee4ae`.

## Confirmed decisions

- CONFIRMED: Menu 12 output must use real newlines; regression test must fail if `\\n` returns.
- CONFIRMED: the cosmetic defect is an IMPROVEMENT, not a MVP blocker.

## Pending decisions

- PENDING: commit the fix (requires explicit user instruction; no Git mutation was performed).
- PENDING: fix the pre-existing `test_document_generator` isolation defect (separate task).

## Risks and limitations

- The TUI was not launched interactively; verification relies on the menu function being called directly in tests.
- Only the two early-return paths of `run_test_run_menu()` are covered by the runtime test; the remaining 8 `print` calls are covered by the source-level assertion.
- No browser execution or DataRoot access was performed.

## Work not performed

- No `git add`, commit, push, fetch, pull, reset, clean, or restore.
- No changes to Menu 10, screenshots, UAT preview, Word integration, or other menus.
- No deletion or moving of the 36 deleted / 142 untracked files.

## Next work

- Await user decision on committing this fix.
- Optional separate task: repair `test_document_generator` DataRoot isolation so the full suite runs clean.
