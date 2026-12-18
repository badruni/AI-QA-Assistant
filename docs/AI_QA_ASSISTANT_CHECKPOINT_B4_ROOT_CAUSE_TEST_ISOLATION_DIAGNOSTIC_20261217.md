# AI QA Assistant - Checkpoint B4 Root Cause and Test Isolation Diagnostic

| Field | Value |
|---|---|
| Document | `docs/AI_QA_ASSISTANT_CHECKPOINT_B4_ROOT_CAUSE_TEST_ISOLATION_DIAGNOSTIC_20261217.md` |
| Repository | `C:\Users\rbz-01-pc\Projects\AI-QA-Assistant` |
| Branch / HEAD | `master` / `7db3e0f1d17ebf47526424e3645aec225a7d64a9` (`origin/master` is the same commit) |
| Date and time | 2026-12-17, Asia/Jakarta (UTC+7) |
| Phase / task | B4 diagnostic - historical `FileExistsError` on `VIEWER16C`, suspected test contamination, and leftover `ISOTEST` |
| Mode | Read-only static analysis plus controlled reproduction in fresh diagnostic DataRoots; no remediation |
| Status | **COMPLETE (diagnostic only, no official B4/B8 status changed)** |
| Protocol applied | `docs/OPENCODE_WORKING_PROTOCOL.md` v1.1 |
| Official baseline reference | `docs/PROJECT_FULL_AUDIT.md` Section 24 (lines 945-955, 966, 1221) |
| Related checkpoints | `docs/AI_QA_ASSISTANT_CHECKPOINT_B0.md`; `docs/AI_QA_ASSISTANT_CHECKPOINT_B4_1_SCOPE_AND_BASELINE_INSPECTION.md`; `docs/AI_QA_ASSISTANT_CHECKPOINT_B4_2_FILEEXISTSERROR_ROOT_CAUSE_AND_TEST_ISOLATION.md`; `docs/AI_QA_ASSISTANT_CHECKPOINT_B4_3_TEST_ISOLATION_FIX_AND_VERIFICATION.md`; `docs/AI_QA_ASSISTANT_CHECKPOINT_B4_B8_HISTORICAL_EVIDENCE_RECONCILIATION_20261216.md` |

Evidence labels used in this report: `VERIFIED`, `REPORTED`, `INFERRED`, `UNKNOWN`, `BLOCKED`. Static suspicion is not labeled as `VERIFIED` root cause. Historical execution results that were not rerun in this session remain `REPORTED`.

---

## 1. Executive Summary

1. **Repository baseline matched Section 24 before any report write.** Branch `master`, HEAD and `origin/master` both `7db3e0f1d17ebf47526424e3645aec225a7d64a9`, status 254 porcelain entries: 10 modified tracked files, 244 untracked files, 0 staged, 0 deleted. The target report did not exist. `VERIFIED`.

2. **The `FileExistsError` mechanism is confirmed, deliberate source behavior.** `core/project_manager.py:159-168` creates the projects root if needed, resolves the project directory, and raises `FileExistsError("Folder proyek sudah tersedia: ...")` when that project directory already exists. `core/data_paths.py:102-104` binds `DATA_ROOT`, `PROJECTS_DIR`, and `SYSTEM_LOG_DIR` at import time from the validated `AI_QA_DATA_DIR`. `tests/test_project_manager.py:170-182` expects this error for an intentional duplicate-project case. This is **not a production source defect**; it becomes a test failure when earlier test state leaves the same project directory in a reused DataRoot. `VERIFIED`.

3. **Exact historical B0 root cause on `VIEWER16C` remains `UNKNOWN`.** Historical B0 is `REPORTED` as 686 tests, 2 errors, 5 skipped, exit 1, with both errors `FileExistsError` on `VIEWER16C`, and no B0 traceback/log was located in the repository. Historical commit `64bee88a1b8acd5a8d6013a8c55385a1cd416a98` has `project_id = "VIEWER16C"` hardcoded in `tests/test_document_viewer_screenshot_layout.py:166` (`VERIFIED` by `git grep`); B4.2 reported that historical version had no `tearDownClass`. A controlled direct reproduction in a fresh diagnostic DataRoot created `VIEWER16C` once and then raised the exact line-166 `FileExistsError` on the second call. Classification of the reproducible mechanism: `TEST ISOLATION DEFECT`; attribution to the actual B0 run remains `UNKNOWN` because there is no B0 traceback, no record that the same DataRoot or runner flag was used, and the user DataRoot/`VIEWER16C` was not accessed. `VERIFIED` mechanism; `UNKNOWN` B0 attribution.

4. **Historical B8 `ISOTEST` is a distinct, code-supported test isolation failure.** The HEAD blob of `tests/test_demo_output_quality.py` hardcoded `"ISOTEST"` with no `tearDown` cleanup; the uncommitted worktree version replaces it with `ISOTEST-<uuid8>` and `tearDown` cleanup (`tests/test_demo_output_quality.py:286-305`, `VERIFIED` by `git diff`). Historical B8 remains `REPORTED` as 977 tests, 972 PASS, 1 FAIL, 2 ERROR, 2 SKIP, exit 1, including `FileExistsError: Folder proyek sudah tersedia: ISOTEST` (`docs/AI_QA_ASSISTANT_CHECKPOINT_B8_FULL_REGRESSION_RELEASE_READINESS_20261214.md:51-65,222`). B0 and B8 do not share one proven root cause. `VERIFIED` code difference; `REPORTED` B8 execution event.

5. **Current tree still has a live repeated-run test isolation defect in `tests/test_test_case_model.py`.** `TestIsolation.test_create_project_stays_in_tmp` still hardcodes `ISOTEST6B` at line 358 and has no teardown cleanup (`tests/test_test_case_model.py:347-360`). On one fresh diagnostic DataRoot, run 1 passed (exit 0) and created `projects/ISOTEST6B`; run 2 on the same root failed with `FileExistsError` at `core/project_manager.py:166` (exit 1, `errors=1`). Classification: `TEST ISOLATION DEFECT`. `VERIFIED`.

6. **Current worktree `test_demo_output_quality` passes repeated runs but still leaks module temp directories.** With the uncommitted fix, two default-mode runs and two runner-active runs of `TestIsolation.test_create_project_stays_in_tmp` all passed (exit 0), and no `ISOTEST-*` project directory remained. However `_TMP = Path(tempfile.mkdtemp(prefix="dq_"))` at `tests/test_demo_output_quality.py:10-12` is never removed; `atexit` only restores `AI_QA_DATA_DIR` (`:24-33`). Four `os_tmp/dq_*` directories remained after the four runs, and `tests/test_test_case_model.py:7-9` similarly leaves `tc_test_*` directories. Classification: `TEST ISOLATION DEFECT` (temp artifact leak/containment gap), not a duplicate-project source failure. `VERIFIED`.

7. **No official status was altered and no remediation was performed.** The only repository file written by this task is this diagnostic report. `V1` remains NOT READY per official records; B4/B8 remain for Project Delivery Lead review and do not proceed to B8 or remediation here.

---

## 2. Scope, Constraints, and Evidence Rules

- Scope: diagnose the historical `FileExistsError` blocker on `VIEWER16C`, historical/current `ISOTEST` test contamination, and current test isolation; perform only safe, minimal controlled reproduction; produce this one diagnostic report.
- Prohibited actions observed: no edits to source, tests, configuration, installer, or official docs; no app/server/browser launch; no full regression; no external scanner; no client data; no user DataRoot access; no deletion, moving, cleanup, or housekeeping of repository/temp state; no destructive Git commands; no `add`, `commit`, `push`, `pull`, `fetch`, `reset`, `clean`, `restore`, or `stash`.
- Allowed Git operations used: read-only `git status`, `git branch`, `git rev-parse`, `git log`, `git grep`, `git diff`, `git show`.
- Diagnostic temp roots are outside the repository and outside any user DataRoot. They were intentionally retained because cleanup was prohibited.
- Evidence source order followed protocol: current source and actual commands first; official documents/checkpoints as `REPORTED` where not re-executed; no claim of historical execution as current verification.

---

## 3. Repository and Environment Baseline

| Item | Observed value | Evidence / status |
|---|---|---|
| Working directory | `C:\Users\rbz-01-pc\Projects\AI-QA-Assistant` | `Get-Location` / shell workdir; `VERIFIED` |
| Branch | `master` | `git branch --show-current`; `VERIFIED` |
| HEAD | `7db3e0f1d17ebf47526424e3645aec225a7d64a9` | `git rev-parse HEAD`; `VERIFIED` |
| `origin/master` | `7db3e0f1d17ebf47526424e3645aec225a7d64a9` | `git rev-parse origin/master`; `VERIFIED` |
| Matches Section 24 | Branch, HEAD, origin, and working-tree counts match `docs/PROJECT_FULL_AUDIT.md:945-955` | `VERIFIED` before report write |
| Porcelain status count | 254 entries: 10 modified, 244 untracked, 0 staged, 0 deleted | `git status --porcelain=v1`; `VERIFIED` |
| Porcelain snapshot hash | `a40f07ce7cde2aede101bb3b93bde721ec9b4fb99e2cb10a567d7e7fad3a0f21` (SHA-256 of newline-joined porcelain lines) | `VERIFIED` before report write |
| Target report before write | Absent (`report_exists=False`) | `Test-Path`; `VERIFIED` |
| System Python | Python 3.15.2 | `python --version`; `VERIFIED` |
| `.venv` | Missing | Filesystem check reported earlier in session; `VERIFIED` |
| `.venv-scanner` | Python 3.14.10; `pytest` 9.2.0, `pytest-mock` 3.17.0, `python-docx` 1.2.0, `playwright` 1.65.1 | Environment inspection in session; imports `docx`/`playwright` rechecked; `VERIFIED` |
| `.venv-test` | Python 3.15.2; pytest only (no project dependency set) | Environment inspection in session; `VERIFIED` |
| Repository root files | `requirements.txt` and `run_tests.bat` present | Filesystem inspection in session; `VERIFIED` |
| `tests/test_demo_output_quality.py` | Worktree-modified relative to HEAD; adds unique isolation ID/cleanup | `git status`, `git diff`; `VERIFIED` |
| `tests/test_document_viewer_screenshot_layout.py` | Tracked and unmodified relative to HEAD; contains unique ID/cleanup at HEAD | `git status`, `git grep`; `VERIFIED` |
| `tests/test_test_case_model.py` | Tracked and unmodified relative to HEAD; still hardcodes `ISOTEST6B` | `git status`, file read; `VERIFIED` |

Protected baseline hashes recorded before report creation:

```text
96a2efbfc084383c8a6f642168aad5c7718d574d28dbfa5f6ffa12427d8aae01  docs/PROJECT_FULL_AUDIT.md
29921643d3fbae25f941acaf679742d98588ac17eaaabf71e77bfb94666dd2e1  docs/OPENCODE_WORKING_PROTOCOL.md
68a5d5a4a72a02600ad8f4340af00d8e21ea72a58e50ad79303d8a45d79dea79  docs/V1_RELEASE_ACCEPTANCE_CRITERIA.md
799c12190f32d704e34f2f04ce9997793fa51c15c7d4b2d4954e96a5701ee800  docs/AI_QA_ASSISTANT_PROJECT_CONTROL_BASELINE.md
16f9bf58cfba271ee0ae3a59d5019b7691c54b2cee70744221031cee7291b473  core/project_manager.py
6ac003d963ae1e8889a21c91dc1e106ea2ea5c5d4b51118a9280ebfa4c2f0a7c  core/data_paths.py
88bf51262d262358aacbbd29d29dbff0a93df8c87164e1253f176fa2cdd1c0f9  tests/test_document_viewer_screenshot_layout.py
7e14348760cee16f9718f803d3500f73907c15f6b29f54511012d72d02bb00b0  tests/test_demo_output_quality.py
e29610f9a18b10e9316c403674a18f637cad98a3d74c56fc12b03ac8db1c61be  tests/test_test_case_model.py
3e637d2ea298c7cf70bfa655909106692cf0f5932266aed827e3877bb611353a  tests/test_project_manager.py
f6eb0e59be22ed842234e75a4e40fa5e948bb618a8beaa31941373231a6f6f91  tools/run_tests_isolated.py
```

---

## 4. Static Root-Cause Analysis

### 4.1 DataRoot resolution before test imports

- `core/data_paths.py:73-99` validates `AI_QA_DATA_DIR`: it must be non-empty, absolute, and resolve outside `APP_ROOT` (the repository).
- `core/data_paths.py:102-104` evaluates `DATA_ROOT`, `PROJECTS_DIR = get_projects_dir()` (default legacy mode `DATA_ROOT / "projects"` at lines 37-54), and `SYSTEM_LOG_DIR` at import time.
- Therefore whichever DataRoot is exported before Python starts fixes `PROJECTS_DIR` for that process. Reusing the same DataRoot across runs or test modules exposes any project directory left by an earlier run. `VERIFIED`.

### 4.2 Deliberate duplicate-project error

- `core/project_manager.py:157-163` selects `PROJECTS_DIR` (or client-scoped projects dir), ensures it exists with `mkdir(parents=True, exist_ok=True)` at line 159, and resolves the requested project directory with containment validation at lines 161-163.
- `core/project_manager.py:165-168` raises `FileExistsError(f"Folder proyek sudah tersedia: {project_id}")` whenever `project_dir.exists()`.
- On successful creation, `core/project_manager.py:187-208` creates `logs`, `documentation`, `reports`, `evidence/screenshots`, `evidence/attachments`, writes `project_config.json`, and atomically replaces it; failure cleanup at lines 210-214 removes only the newly created project directory.
- `tests/test_project_manager.py:24-30` gives each test its own `TemporaryDirectory` and patches `core.project_manager.PROJECTS_DIR`; `tests/test_project_manager.py:170-182` intentionally asserts `FileExistsError` for a duplicate project ID. This confirms the exception is an intentional duplicate check, not a `SOURCE DEFECT`. `VERIFIED`.

### 4.3 Other `FileExistsError` raise sites are not implicated by project-folder reuse

Current `git grep -n "raise FileExistsError" -- core modules tests` found:

| File and line | Context | Relevance to `VIEWER16C` project folder |
|---|---|---|
| `core/project_manager.py:166` | Duplicate project directory in `create_project` | Directly matches error text `Folder proyek sudah tersedia: VIEWER16C` and test history |
| `core/client_registry.py:109` | Duplicate client registration | Not a project folder creation |
| `core/document_manager.py:132` | Existing document target file | Possible secondary collision, but no B0 traceback identifies it |
| `core/docx_renderer.py:203` | Existing DOCX version file | Not involved in project creation or identified B0 traceback |

B4.1 also recorded historical line numbers for these candidates (`document_manager.py:83`, `docx_renderer.py:120`); line drift reflects later changes in the working tree. Only `project_manager.py` matches the observed message and project path. `VERIFIED` static; attribution of B0 to this site remains `UNKNOWN`.

### 4.4 Historical `VIEWER16C` test evidence

- `git grep -n "VIEWER16C" 64bee88a1b8acd5a8d6013a8c55385a1cd416a98 -- tests` returned exactly `tests/test_document_viewer_screenshot_layout.py:166: project_id = "VIEWER16C"` (historical hardcoding `VERIFIED`).
- Current HEAD/worktree `tests/test_document_viewer_screenshot_layout.py:167` instead has `project_id = f"VIEWER16C_ISO_{uuid.uuid4().hex[:8]}"`; `tearDownClass` at lines 229-273 tracks `_project_created`, rejects symlink/junction, rejects the projects root, validates containment with `relative_to`, and removes only the owned fixture. `VERIFIED` current source.
- Historical B4.2 reported that the `VIEWER16C` version had no `tearDownClass` and reproduced `FileExistsError` on a second run against the same external DataRoot (`docs/AI_QA_ASSISTANT_CHECKPOINT_B4_2_FILEEXISTSERROR_ROOT_CAUSE_AND_TEST_ISOLATION.md:113-156,235-253,275-290`). Those historical execution details are `REPORTED`; current source is already changed.
- B0 historical figures (686 tests, 2 errors, 5 skipped, exit 1, 14 project folders, `VIEWER16C` untouched) are `REPORTED` at `docs/AI_QA_ASSISTANT_CHECKPOINT_B0.md:57-60,73-74,92-95,148-149`. The repository contains no B0 traceback or detailed log, so B0 event attribution is `UNKNOWN`.

### 4.5 Historical and current `ISOTEST` evidence

- Worktree diff for `tests/test_demo_output_quality.py` shows HEAD code had `project_manager.create_project("ISOTEST", ...)` with no `setUp`/`tearDown`, while current modified code adds `setUp` with `ISOTEST-<uuid8>`, `tearDown` cleanup at lines 286-295, and uses `self.project_id` at lines 301-305. `VERIFIED` by `git diff`.
- Historical B8 `REPORTED`: 977 total, 972 PASS, 1 FAIL, 2 ERROR, 2 SKIP, exit 1; the `ISOTEST` error is attributed to a leftover project directory from an earlier run (`docs/AI_QA_ASSISTANT_CHECKPOINT_B8_FULL_REGRESSION_RELEASE_READINESS_20261214.md:51-65,222`; reconciliation `docs/AI_QA_ASSISTANT_CHECKPOINT_B4_B8_HISTORICAL_EVIDENCE_RECONCILIATION_20261216.md:169-201`). The same B8 report lists separate SOMAXCONN/platform and missing-`pytest` errors, and states no common source with B0 (`:69-75,97`).
- Current `tests/test_test_case_model.py:347-360` still creates hardcoded `ISOTEST6B` with no teardown; its module-level `_TMP = Path(tempfile.mkdtemp(prefix="tc_test_"))` and `projects` creation at lines 7-9 are not assigned to `AI_QA_DATA_DIR`, and the `atexit` handler at lines 11-20 only restores the environment variable. `VERIFIED` static source.

---

## 5. Controlled Reproduction Evidence

### 5.1 Containment gate applied before execution

Before running any test method, static inspection checked imports and top-level side effects of the selected test modules and their recursive repository imports with an AST scan (26 files visited). Top-level executable write/mkdir calls found in the selected tests were only `tempfile.mkdtemp` and `.mkdir` for their module temp directories; no test method using network, browser, Tk, or document rendering was selected. Every Python execution used:

- `AI_QA_DATA_DIR` equal to a newly created unique diagnostic root outside the repository;
- `TEMP`, `TMP`, and `TMPDIR` equal to `<diagnostic-root>\os_tmp`, so Python tempfile operations were contained for the diagnostic;
- `PYTHONDONTWRITEBYTECODE=1` and `python.exe -B`;
- no pytest invocation and no pytest cache option;
- `AI_QA_TEST_RUNNER_ACTIVE` unset for default-mode runs and explicitly `1` only for runner-mode checks.

The static scan and post-run artifact inspection support containment for the selected commands; they are not a claim about every other test in the repository. `Tk`/GUI tests in `test_document_viewer_screenshot_layout.py`, HTTP/Playwright E2E tests, `test_manual_browser_session.py`, and the full suite were not executed.

### 5.2 R1 - Direct duplicate `VIEWER16C` creation (mechanism, fresh diagnostic root)

Diagnostic root: `C:\Users\rbz-01-pc\AppData\Local\Temp\opencode\b4_diag_20261217_7c4a9e21` (created with `os_tmp`; retained).

Command executed:

```powershell
$root = 'C:\Users\rbz-01-pc\AppData\Local\Temp\opencode\b4_diag_20261217_7c4a9e21'
$env:AI_QA_DATA_DIR = $root
$env:AI_QA_TEST_RUNNER_ACTIVE = '1'
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:TEMP = Join-Path $root 'os_tmp'
$env:TMP = $env:TEMP
& .venv-scanner\Scripts\python.exe -B -c 'from core import project_manager as pm; print("projects_dir=" + str(pm.PROJECTS_DIR)); p = pm.create_project("VIEWER16C", "Diag VIEWER16C", "http://127.0.0.1:8000/", ""); print("first_ok=" + str(p)); pm.create_project("VIEWER16C", "Diag VIEWER16C", "http://127.0.0.1:8000/", "")'
"exit_code=$LASTEXITCODE"
```

Observed output (key lines; ANSI formatting removed from the traceback display):

```text
Traceback (most recent call last):
  File "<string>", line 1, in <module>
    ...
  File "C:\Users\rbz-01-pc\Projects\AI-QA-Assistant\core\project_manager.py", line 166, in create_project
    raise FileExistsError(
        f"Folder proyek sudah tersedia: {project_id}"
    )
FileExistsError: Folder proyek sudah tersedia: VIEWER16C
projects_dir=C:\Users\rbz-01-pc\AppData\Local\Temp\opencode\b4_diag_20261217_7c4a9e21\projects
first_ok=C:\Users\rbz-01-pc\AppData\Local\Temp\opencode\b4_diag_20261217_7c4a9e21\projects\VIEWER16C
exit_code=1
```

Artifacts formed under that diagnostic root:

```text
os_tmp/
projects/VIEWER16C/project_config.json
projects/VIEWER16C/{documentation,evidence,evidence/attachments,evidence/screenshots,logs,reports}/
```

Result: `VERIFIED` duplicate project ID on a reused DataRoot raises the exact `project_manager.py:166` error; no source or test file was changed.

### 5.3 R2/R3 - Current `test_test_case_model` repeated-run failure (live defect)

Diagnostic root: `C:\Users\rbz-01-pc\AppData\Local\Temp\opencode\b4_diag_tests_20261217_bc5c94f5` (created with `os_tmp`; retained).

Command template for both runs (environment unchanged between runs; `AI_QA_TEST_RUNNER_ACTIVE` unset):

```powershell
$root = 'C:\Users\rbz-01-pc\AppData\Local\Temp\opencode\b4_diag_tests_20261217_bc5c94f5'
$env:AI_QA_DATA_DIR = $root
Remove-Item Env:AI_QA_TEST_RUNNER_ACTIVE -ErrorAction SilentlyContinue
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:TEMP = Join-Path $root 'os_tmp'
$env:TMP = $env:TEMP
$env:TMPDIR = $env:TEMP
& .venv-scanner\Scripts\python.exe -B -m unittest tests.test_test_case_model.TestIsolation.test_create_project_stays_in_tmp -v 2>&1
"exit_code=$LASTEXITCODE"
```

Run 1 output/result:

```text
test_create_project_stays_in_tmp (tests.test_test_case_model.TestIsolation.test_create_project_stays_in_tmp) ... ok
----------------------------------------------------------------------
Ran 1 test in 0.006s

OK
exit_code=0
```

Run 2 output/result on the same root:

```text
test_create_project_stays_in_tmp (tests.test_test_case_model.TestIsolation.test_create_project_stays_in_tmp) ... ERROR

ERROR: test_create_project_stays_in_tmp (tests.test_test_case_model.TestIsolation.test_create_project_stays_in_tmp)
Traceback (most recent call last):
  File "C:\Users\rbz-01-pc\Projects\AI-QA-Assistant\tests\test_test_case_model.py", line 358, in test_create_project_stays_in_tmp
    project_manager.create_project("ISOTEST6B", "Iso", "http://127.0.0.1:8000/", "")
  File "C:\Users\rbz-01-pc\Projects\AI-QA-Assistant\core\project_manager.py", line 166, in create_project
    raise FileExistsError(
        f"Folder proyek sudah tersedia: {project_id}"
    )
FileExistsError: Folder proyek sudah tersedia: ISOTEST6B

Ran 1 test in 0.002s
FAILED (errors=1)
exit_code=1
```

Artifact after R2/R3: `projects\ISOTEST6B\project_config.json` and its standard subdirectories remained under the diagnostic root (the test has no cleanup). `tests/test_test_case_model.py` also left `os_tmp\tc_test_*\projects` directories (two, one created at each process import). Result: `VERIFIED` current repeated-run isolation defect; exit 0 then exit 1.

### 5.4 R4/R5 - Current `test_demo_output_quality` repeated-run checks

Using the same diagnostic root and the same command form as R2/R3, replacing the test target with `tests.test_demo_output_quality.TestIsolation.test_create_project_stays_in_tmp`:

| Run set | Extra environment | Run 1 | Run 2 | Project residue |
|---|---|---|---|---|
| R4 (default mode) | `AI_QA_TEST_RUNNER_ACTIVE` unset | 1 test, `OK`, exit 0 | 1 test, `OK`, exit 0 | No `ISOTEST-*` project remained; module `_TMP` dirs `dq_*` remained |
| R5 (runner-active mode) | `AI_QA_TEST_RUNNER_ACTIVE=1` | 1 test, `OK`, exit 0 | 1 test, `OK`, exit 0 | No `ISOTEST-*` project remained; additional `dq_*` dirs remained |

Observed output per run:

```text
test_create_project_stays_in_tmp (tests.test_demo_output_quality.TestIsolation.test_create_project_stays_in_tmp) ... ok
----------------------------------------------------------------------
Ran 1 test in 0.009s
OK
exit_code=0
```

(Timing differed slightly: 0.009s, 0.011s, 0.011s, 0.011s; every run exited 0.)

Final artifact listing under `C:\Users\rbz-01-pc\AppData\Local\Temp\opencode\b4_diag_tests_20261217_bc5c94f5` (abbreviated only for repeated empty `projects/` children; all are directories):

```text
os_tmp/
os_tmp/dq_4r6tcfel/projects/
os_tmp/dq_eqt2yzw4/projects/
os_tmp/dq_n59ygt5z/projects/
os_tmp/dq_qcvjke0_/projects/
os_tmp/tc_test_ijkzmap6/projects/
os_tmp/tc_test_ss24w5c6/projects/
projects/ISOTEST6B/
projects/ISOTEST6B/documentation/
projects/ISOTEST6B/evidence/
projects/ISOTEST6B/evidence/attachments/
projects/ISOTEST6B/evidence/screenshots/
projects/ISOTEST6B/logs/
projects/ISOTEST6B/project_config.json
projects/ISOTEST6B/reports/
```

No manual cleanup was performed. The retained directories are diagnostic evidence outside the repository. Result: `VERIFIED` current `test_demo_output_quality` isolation fix avoids repeated `ISOTEST` collisions, but module temp directories still leak (`TEST ISOLATION DEFECT`).

---

## 6. Test Isolation Assessment

| Test / harness | Current source behavior | Isolation assessment | Status / evidence |
|---|---|---|---|
| `tests/test_document_viewer_screenshot_layout.py` | Current ID is unique per process (`VIEWER16C_ISO_<uuid8>` at line 167). Module creates `_OWN_TEMP` only when not under runner, sets/restores env via `atexit` (`:19-38`). `tearDownClass` (`:229-273`) deletes only `_project_dir` after `_project_created`, symlink/junction rejection, root rejection, and `relative_to(PROJECTS_DIR)` containment. | Historical hardcoded ID/no-cleanup defect is fixed in current HEAD. Residual `INFERRED` risk: if `setUpClass` fails after `create_project` succeeds (`_project_created=True` at `:185`) and before unittest calls `tearDownClass`, Python unittest may not run `tearDownClass`, so that project could remain. Not observed because Tk/GUI tests were not executed. | `VERIFIED` static; historical B4.3 runs (3x18 PASS + default) `REPORTED`; current GUI execution not performed. |
| `tests/test_demo_output_quality.py` | Worktree adds `setUp` unique `ISOTEST-<uuid8>` and `tearDown` cleanup (`:286-295`). Module `_TMP` created unconditionally with `mkdtemp(prefix="dq_")` and `projects` (`:10-12`); `atexit` only restores env (`:24-33`). HEAD blob used hardcoded `ISOTEST` with no cleanup. | Current TestIsolation project fixture is isolated in repeated runs (R4/R5 PASS); module temp dirs are never removed, including under runner mode. Uncommitted worktree fix is not yet an official committed baseline. | `VERIFIED` source diff, repeated runs, and `dq_*` artifacts; historical B8 `REPORTED`; temp leak is `TEST ISOLATION DEFECT`. |
| `tests/test_test_case_model.py` | Module creates unused `_TMP` (`:7-9`) and atexit restores env (`:11-20`). `TestIsolation` (`:347-360`) hardcodes `ISOTEST6B` at line 358 and has no teardown. Tests assert against stale literal `C:/Users/ASUS/AI_QA_Assistant_Data` paths (`:352-354,359-360`). | Current live repeated-run defect proven by R2/R3 (PASS then `FileExistsError`). On a shared DataRoot the second module/full-suite run fails; on every process it also leaves `tc_test_*` temp directories. | `VERIFIED` static and behavioral; classification `TEST ISOLATION DEFECT`. |
| `tests/test_project_manager.py` | Per-test `TemporaryDirectory`, patches `PROJECTS_DIR` (`:24-30`); intentional duplicate test expects `FileExistsError` (`:170-182`). | Correct isolation pattern and expected source behavior for duplicate ID; no defect identified. | `VERIFIED` static. |
| `tools/run_tests_isolated.py` | Creates `_TEMP_ROOT` via `tempfile.mkdtemp(prefix="ai_qa_test_")`, creates `projects` and marker (`:27-31`), sets only `AI_QA_DATA_DIR` and `AI_QA_TEST_RUNNER_ACTIVE` in child env (`:42-44`), and removes `_TEMP_ROOT` in `finally` (`:55-59`). Does not override `TEMP`/`TMP`/`TMPDIR`. | Contains application DataRoot for child tests, but test-local `tempfile.TemporaryDirectory()`/`mkdtemp()` writes default to the OS temp directory outside the runner-created DataRoot unless the caller overrides TEMP/TMP/TMPDIR. Our diagnostic explicitly overrode those variables to maintain strict containment. Runner itself was not invoked because it would create/remove directories outside the designated diagnostic root and was not needed for the selected reproductions. | `VERIFIED` static gap; not executed in this session. Classification: `TEST ISOLATION DEFECT` (harness containment/hygiene scope), `INFERRED` impact outside diagnostic environment. |
| `tests/test_manual_browser_session.py` | Untracked file; imports `pytest` with fallback skip behavior; contains pytest/tmp_path tests and hardcoded `C:/tmp/browser_profile`, `C:/tmp/profile`, and repository-relative `browser_profile_protected` paths (`Select-String` lines 3-10, 104-112, 172-173, 211-212, 273-281). | Not eligible for controlled execution under the strict temp-DataRoot constraint; no evidence it caused B0/B8 errors in this diagnostic. Excluded from R1-R5. | `VERIFIED` static; not executed; out of current reproduction scope. |

Additional observation: `tests/test_test_case_model.py` and `tests/test_demo_output_quality.py` assert against a stale literal user path from another host (`C:/Users/ASUS/AI_QA_Assistant_Data`). Those `.exists()` checks ran as part of the selected test methods (R2-R5), but no file contents were read from that path and the configured `AI_QA_DATA_DIR` was always the unique diagnostic root. This is a portability/test-isolation concern, not evidence about the current host's actual user DataRoot.

---

## 7. Findings and Classifications

### D-1 - Historical `VIEWER16C` duplicate-project mechanism

| Field | Content |
|---|---|
| Classification | `TEST ISOLATION DEFECT` (for reproducible mechanism); historical B0 attribution `UNKNOWN` |
| Evidence | Historical `tests/test_document_viewer_screenshot_layout.py:166` hardcoded `VIEWER16C` (`git grep` at commit `64bee88...`; `VERIFIED`); B4.2 reports no `tearDownClass` and repeated-run error (`REPORTED`); current `core/project_manager.py:159-168`; B0 report `docs/AI_QA_ASSISTANT_CHECKPOINT_B0.md:57-60,73-74,148-149` (`REPORTED`); R1 command/output/exit 1 (`VERIFIED` mechanism). |
| Impact | On a reused DataRoot, a second creation of `VIEWER16C` fails during test class setup and can produce two collected-test errors depending on discovery/class setup; production `create_project` duplicate check remains intentional. |
| Confidence | High for mechanism and historical test pattern; Low/`UNKNOWN` for whether this exact test caused both B0 errors (no B0 traceback, unknown runner/DataRoot reuse). |
| Minimal recommendation | If Lead authorizes remediation, keep unique per-run project fixture IDs and ownership-safe cleanup for viewer tests; verify repeated runs on a fresh temporary DataRoot without touching user DataRoot. Do not alter `create_project` duplicate protection without separate approval. |
| Risk of recommendation | Low if confined to temp DataRoot with containment-checked teardown; remainder is historical attribution gap unless an approved B0 traceback/log is found. |

### D-2 - Historical B8 `ISOTEST` contamination and local worktree fix

| Field | Content |
|---|---|
| Classification | `TEST ISOLATION DEFECT` |
| Evidence | `git diff -- tests/test_demo_output_quality.py`: HEAD had hardcoded `"ISOTEST"` and no `setUp`/`tearDown`; worktree adds `ISOTEST-<uuid8>` and `tearDown` cleanup (`:286-305`; `VERIFIED` static diff). B8 report `:51-65,222` (`REPORTED`). R4/R5 repeated runs exit 0; no `ISOTEST-*` project residue (`VERIFIED`). |
| Impact | Historical B8 had a reproduced-style isolation error on `ISOTEST`; current worktree avoids that collision in selected repeated runs. The fix is uncommitted and not part of an accepted official baseline. |
| Confidence | High that historical code matches the B8 failure mode; historical B8 execution itself was not rerun on the old tree (`REPORTED`, not `VERIFIED` as rerun). |
| Minimal recommendation | Evaluate and, if approved, retain/commit the unique-ID plus teardown pattern through the normal review process; do not treat the local uncommitted fix as official acceptance. Keep repeated-run verification on a fresh temp DataRoot. |
| Risk | Low for targeted test isolation; official baseline could remain inconsistent if local fix is mistaken for accepted/remote code. |

### D-3 - Current live `ISOTEST6B` failure in `test_test_case_model`

| Field | Content |
|---|---|
| Classification | `TEST ISOLATION DEFECT` |
| Evidence | `tests/test_test_case_model.py:347-360`, specifically line 358 `create_project("ISOTEST6B", ...)`, no teardown; module `_TMP` at `:7-9` unused for DataRoot. R2 PASS exit 0, R3 same root ERROR exit 1 with traceback `tests/test_test_case_model.py:358 -> core/project_manager.py:166`; artifact `projects/ISOTEST6B` (`VERIFIED`). |
| Impact | Any second execution of this test/module on the same DataRoot (including repeated regression runs) fails with `FileExistsError`; current tree still has test contamination of the same class as the `ISOTEST` finding. It is not a production source regression. |
| Confidence | High; direct controlled reproduction with exact traceback and artifact. |
| Minimal recommendation | Under separate approval, replace hardcoded `ISOTEST6B` with a unique per-run ID and cleanup only the test-owned directory, or run each test against a per-test temp DataRoot; verify repeated runs; do not modify source or user DataRoot in this diagnostic. |
| Risk | Low if temp root/containment-guarded cleanup is used; careless cleanup could target a user path, so ownership/containment checks are required. |

### D-4 - Module temp-directory leak and OS-temp containment gap

| Field | Content |
|---|---|
| Classification | `TEST ISOLATION DEFECT` (test/harness isolation and hygiene) |
| Evidence | `tests/test_demo_output_quality.py:10-12` creates `_TMP` via `mkdtemp(prefix="dq_")`; `:24-33` only restores env, never deletes `_TMP`; `tests/test_test_case_model.py:7-9` creates unused `tc_test_*`; `tools/run_tests_isolated.py:27-44` sets `AI_QA_DATA_DIR`/runner flag but not `TEMP`/`TMP`/`TMPDIR`. R4/R5 left four `os_tmp/dq_*` directories and two `os_tmp/tc_test_*` directories under the diagnostic root (`VERIFIED` listing). |
| Impact | Temp directories accumulate outside the DataRoot (in the normal OS temp directory unless overridden), violating strict containment expectations and complicating evidence hygiene; no user DataRoot leakage was observed. Not a cause of the duplicate-project `FileExistsError` in the fixed test, but residual isolation debt. |
| Confidence | High static and artifact verification; runner-level impact outside diagnostic environment is `INFERRED` from static code. |
| Minimal recommendation | Under approval, have tests create/cleanup only their owned temp dirs after containment checks, and have the isolated runner explicitly contain `TEMP`/`TMP`/`TMPDIR` under its temp root and remove only validated owned paths. Keep no cleanup of pre-existing artifacts without approval. |
| Risk | Low to moderate; cleanup logic must reject symlinks/junctions and paths outside owned root; deleting arbitrary temp paths is unsafe. |

### Non-finding - source behavior

`core/project_manager.py:165-168` intentionally rejects duplicate project directories; `tests/test_project_manager.py:170-182` expects it. No evidence supports classifying this as a `SOURCE DEFECT`. No `ENVIRONMENT DEFECT` was needed to explain the controlled R1-R5 results; historical B8 separately reports `SOMAXCONN` test/platform and missing `pytest` environment issues (`REPORTED`) that were not reproduced here.

---

## 8. Root-Cause Conclusion

| Question | Conclusion | Label |
|---|---|---|
| Why does duplicate `VIEWER16C` creation raise `FileExistsError`? | `create_project` checks `project_dir.exists()` after resolving under `PROJECTS_DIR` and raises at `core/project_manager.py:165-168`; `PROJECTS_DIR` is fixed at import from `AI_QA_DATA_DIR` (`core/data_paths.py:102-104`). Direct R1 confirms. | `VERIFIED` mechanism; not a source defect |
| What exactly caused the historical B0 2 errors on `VIEWER16C`? | Leading supported explanation is test contamination from repeated `VIEWER16C` creation on a reused DataRoot / test fixture with hardcoded ID and no cleanup; historical commit contains hardcoded `VIEWER16C`, B4.2 reported no `tearDownClass`, and R1 reproduces the error mechanism. **Exact B0 attribution remains `UNKNOWN`** because no B0 traceback exists in repository, runner/DataRoot conditions during B0 are unknown, and user DataRoot/`VIEWER16C` must not be accessed. | `UNKNOWN` (leading `INFERRED`/`REPORTED` `TEST ISOLATION DEFECT`) |
| What caused historical B8 `ISOTEST` error? | Code at HEAD blob matches the failure: hardcoded `ISOTEST`, no cleanup; current worktree fix adds unique ID and teardown. This is independent of the B0 `VIEWER16C` path; B8 historical run itself was not rerun here. | `REPORTED` historical event; `TEST ISOLATION DEFECT` classification high confidence |
| Is current tree test isolation clean for this scope? | **No.** D-3 (`ISOTEST6B`) is reproducible live on current tree; D-4 temp leaks are verified. The viewer and demo-output fixes exist in source (demo fix uncommitted) but do not clean all tests/harness gaps. | `VERIFIED` for D-3/D-4; `VERIFIED` static fixes for current viewer/demo code |

**Diagnostic conclusion:** The reproduced `FileExistsError` mechanism is a test-isolation duplicate-project collision, not a production source defect. Historical B0's exact root cause remains `UNKNOWN`; `TEST ISOLATION DEFECT` is the strongest supported classification. Current tree still has a verified repeat-run test isolation defect (`ISOTEST6B`) plus temp directory leakage, so B4/B8 should not be treated as cleanly verified from this diagnostic. Official statuses are unchanged.

---

## 9. Minimal Remediation Recommendations (Not Implemented)

These are recommendations only; no code, test, config, official doc, or DataRoot change was made.

1. For D-3 (`tests/test_test_case_model.py`): under separate approval, use a per-run unique project ID and remove only the fixture owned by that test with containment/symlink guards, or give each test its own temporary DataRoot. Add a repeated-run check against the same temporary DataRoot to ensure no `FileExistsError` and no leftover project.
2. For D-4: under separate approval, ensure `test_demo_output_quality._TMP` and `test_test_case_model._TMP` are either eliminated or owned-and-cleaned, and update `tools/run_tests_isolated.py` to contain `TEMP`/`TMP`/`TMPDIR` beneath its created temp root where required. Validate paths before cleanup; never delete pre-existing/user temp directories.
3. For historical viewer isolation: retain the current unique-ID plus ownership/containment-checked `tearDownClass` pattern; consider a narrowly scoped check for `setUpClass` partial-failure cleanup in a future approved task, without altering source production behavior.
4. For B0 attribution: if formal closure requires proving the historical event, obtain an approved B0 traceback/log through the evidence owner rather than touching `VIEWER16C` or the user DataRoot. Otherwise record B0 exact attribution as `UNKNOWN` limitation.
5. Do not revise `core/project_manager.py` duplicate-project protection to mask test contamination; keep the source safety check intact.

---

## 10. B4/B8 Impact

- **B4:** The `VIEWER16C` mechanism is now directly reproduced and classified as `TEST ISOLATION DEFECT`; the exact historical B0 trigger remains `UNKNOWN`. Current tree still demonstrates a repeat-run isolation defect (`ISOTEST6B`) and temp-leak/containment gaps, so the evidence does not support claiming clean B4 test isolation. This report does not alter B4 official status or acceptance criteria.
- **B8:** Historical B8 remains `REPORTED` as `NOT CLEAN` (977 total, 972 PASS, 1 FAIL, 2 ERROR, 2 SKIP, exit 1), with `ISOTEST` isolation error separate from the SOMAXCONN platform and missing-`pytest` issues. No full regression was run on the current worktree in this task. The current worktree contains an uncommitted fix for `test_demo_output_quality` plus other uncommitted/untracked changes, so historical B8 numbers cannot be attributed to the current tree. B0 and B8 should not be collapsed into a single root cause.
- **Official V1 context:** Official acceptance statuses cited in project docs (including `V1-C1.1` NOT VERIFIED, `V1-C1.1A` PARTIAL, `V1-C2.6` VERIFIED, `V1-C3.4` NOT VERIFIED/BLOCKED, `V1-C4.3` historical VERIFIED with 89-test remediation only REPORTED, `V1-C4.4` execution/recording VERIFIED but regression quality NOT CLEAN, overall V1 NOT READY) are not changed by this diagnostic. No B8 continuation or remediation was started.

---

## 11. Files Inspected and Commands Run

### 11.1 Files read or searched

- `AGENTS.md`; `docs/OPENCODE_WORKING_PROTOCOL.md` (full, v1.1, 470 lines); `docs/PROJECT_FULL_AUDIT.md` Section 24 (lines 945-1259 and relevant excerpts).
- Official/history documents: `docs/AI_QA_ASSISTANT_CHECKPOINT_B0.md`; `docs/AI_QA_ASSISTANT_CHECKPOINT_B4_1_SCOPE_AND_BASELINE_INSPECTION.md`; `docs/AI_QA_ASSISTANT_CHECKPOINT_B4_2_FILEEXISTSERROR_ROOT_CAUSE_AND_TEST_ISOLATION.md`; `docs/AI_QA_ASSISTANT_CHECKPOINT_B4_3_TEST_ISOLATION_FIX_AND_VERIFICATION.md`; `docs/AI_QA_ASSISTANT_CHECKPOINT_B4_3_FINAL_CLEANUP_PATH_VALIDATION.md`; `docs/AI_QA_ASSISTANT_CHECKPOINT_B4_3_CLEANUP_SAFETY_FOLLOWUP.md`; `docs/AI_QA_ASSISTANT_CHECKPOINT_B4_B8_HISTORICAL_EVIDENCE_RECONCILIATION_20261216.md`; `docs/AI_QA_ASSISTANT_CHECKPOINT_B4_HISTORICAL_EVIDENCE_AND_ROADMAP_AUDIT.md`; `docs/AI_QA_ASSISTANT_CHECKPOINT_B8_FULL_REGRESSION_RELEASE_READINESS_20261214.md`; `docs/AI_QA_ASSISTANT_CHECKPOINT_V1_REMAINING_ACCEPTANCE_AUDIT_20261216.md`; `docs/AI_QA_ASSISTANT_PROJECT_CONTROL_BASELINE.md` (excerpts); `docs/V1_RELEASE_ACCEPTANCE_CRITERIA.md` (excerpts).
- Source/tests/tools: `core/project_manager.py` (lines 1-230); `core/data_paths.py` (full); `core/test_case_model.py` (imports/header); `tests/test_document_viewer_screenshot_layout.py` (full); `tests/test_demo_output_quality.py` (full); `tests/test_test_case_model.py` (full); `tests/test_project_manager.py` (full); `tests/test_manual_browser_session.py` (excerpts); `tests/test_isolated_runner.py` (full); `tools/run_tests_isolated.py` (full); all `tests/test_*.py` searched statically for `create_project(`, `AI_QA_DATA_DIR`, `AI_QA_TEST_RUNNER_ACTIVE`, `mkdtemp`, `TemporaryDirectory`, `tearDown`, `atexit`, `ISOTEST`, and `VIEWER16C`.
- Pre-compaction environment checks: `.venv-scanner\Scripts\python.exe`, `.venv-test\Scripts\python.exe`, `python --version`, `requirements.txt`, `run_tests.bat`, directory listing for `.venv`.

### 11.2 Key read-only commands

- `git branch --show-current`; `git rev-parse HEAD`; `git rev-parse origin/master`; `git status --porcelain=v1`; `git diff --stat`; `git diff -- tests/test_demo_output_quality.py`; `git log --oneline --decorate -12`; `git log --oneline --follow -- tests/test_document_viewer_screenshot_layout.py`; `git grep -n "VIEWER16C" <commit> -- tests`; `git grep -n "raise FileExistsError" -- core modules tests`; `git show HEAD:tests/test_demo_output_quality.py`.
- PowerShell/Python read-only inspections: `Get-FileHash -Algorithm SHA256`, `Select-String`, `Get-ChildItem -Recurse` only on repository and diagnostic temp roots, and an AST scan over selected test imports for top-level write/mkdir calls.
- Controlled execution commands are recorded verbatim in Section 5.2-5.4 (R1-R5), with actual output and exit codes above. No full test suite, no application/browser/Tk test, no `pytest`, no network scan, and no user DataRoot access command was run.

---

## 12. Proof of User DataRoot and Protected Files

### 12.1 User/production DataRoot

- Every controlled Python process had `AI_QA_DATA_DIR` explicitly set to one of the two fresh diagnostic roots named in Section 5; `TEMP`, `TMP`, and `TMPDIR` were contained beneath that root's `os_tmp`.
- No command opened, listed, read, copied, moved, modified, or deleted content in a user/production DataRoot. No user DataRoot path was resolved by this diagnostic; `VIEWER16C` in a user DataRoot was never accessed.
- `UNKNOWN`/`BLOCKED` boundary: absolute unchanged state of an external user/production DataRoot cannot be proven beyond non-access and process-environment controls, because inspecting it is prohibited. `VERIFIED`: all diagnostic writes went to the two named temp roots under `C:\Users\rbz-01-pc\AppData\Local\Temp\opencode\`.
- Transparency: selected test methods themselves execute literal `.exists()` assertions on the stale test path `C:/Users/ASUS/AI_QA_Assistant_Data/...` (`tests/test_test_case_model.py:359-360`; `tests/test_demo_output_quality.py:305-306`). Those assertions were part of the test code; no directory contents were read, and they are not a resolved production DataRoot configured by this diagnostic. This hardcoded path should be treated as a portability limitation.

### 12.2 Protected files and report format

- All pre-report hashes in Section 3 for `docs/PROJECT_FULL_AUDIT.md`, `docs/OPENCODE_WORKING_PROTOCOL.md`, `docs/V1_RELEASE_ACCEPTANCE_CRITERIA.md`, `docs/AI_QA_ASSISTANT_PROJECT_CONTROL_BASELINE.md`, `core/project_manager.py`, `core/data_paths.py`, all inspected test files, and `tools/run_tests_isolated.py` were rechecked after writing this report and matched; no existing file was modified, deleted, or moved.
- The only repository write by this diagnostic is this report (`docs/AI_QA_ASSISTANT_CHECKPOINT_B4_ROOT_CAUSE_TEST_ISOLATION_DIAGNOSTIC_20261217.md`), UTF-8 without BOM, LF line endings, final newline, no trailing whitespace. Format values and the post-write Git snapshot are recorded below; the report's own SHA-256 is verified externally rather than self-embedded because embedding a file's digest changes that digest.

---

## 13. Before/After Git State and Verification

| Check | Before report write | After report write |
|---|---|---|
| Branch | `master` | `master` |
| HEAD | `7db3e0f1d17ebf47526424e3645aec225a7d64a9` | Same |
| `origin/master` | `7db3e0f1d17ebf47526424e3645aec225a7d64a9` | Same |
| Porcelain entries | 254 (10 modified, 244 untracked, 0 staged, 0 deleted) | 255 (10 modified, 245 untracked, 0 staged, 0 deleted; only new diagnostic report added) |
| Porcelain snapshot SHA-256 | `a40f07ce7cde2aede101bb3b93bde721ec9b4fb99e2cb10a567d7e7fad3a0f21` | Recomputed and recorded after write; differs only by the added report entry |
| Existing protected file hashes | Recorded in Section 3 | Unchanged |
| Report exists | False | True |
| Git mutations | None | None (no add/commit/push/pull/fetch/reset/clean/restore/stash) |

Post-write verification values are captured below from the final read-only check:

```text
report_sha256=not self-embedded (file digest verified externally after final write)
report_bytes=48647
report_encoding=UTF-8 (no BOM)
report_line_endings=LF
report_final_newline=True
report_trailing_whitespace_lines=NONE
status_porcelain_count=255
status_modified=10
status_untracked=245
status_staged=0
status_deleted=0
status_sha256=61e57a5c2709f85966aad7adcae1319b1cf76506e977d438443f8269abeec05a
```

---

## 14. Limitations and Out-of-Scope Findings

- **Historical B0 attribution is `UNKNOWN`:** no traceback or detailed B0 log was available in repository, and neither the user DataRoot nor `VIEWER16C` was accessed. R1 verifies the mechanism, not the missing historical event provenance.
- **Historical B8 was not rerun on the old tree:** B8 results remain `REPORTED`; current worktree has uncommitted/untracked changes, so a current full regression would be a separate task requiring authorization. B8's other `SOMAXCONN` and missing-`pytest` findings were not investigated beyond document reconciliation.
- **No GUI/Tk, browser, network, or application execution:** `DocumentViewerScreenshotTests`, Playwright/HTTP E2E paths, `test_manual_browser_session.py`, and full suite were excluded. Current `test_document_viewer_screenshot_layout.py` isolation behavior is `VERIFIED` statically and historically `REPORTED`, not rerun here.
- **Cleanup was deliberately not performed:** two diagnostic DataRoots and their generated directories remain as evidence; no repository cleanup or temp deletion occurred.
- **Out-of-scope test portability:** `tests/test_test_case_model.py` and `tests/test_demo_output_quality.py` contain hardcoded `C:/Users/ASUS/AI_QA_Assistant_Data` assertion paths, and `tests/test_manual_browser_session.py` (untracked) uses hardcoded `C:/tmp` and repository-relative profile paths. These were reported but not modified; no finding is created from them beyond the observed test-isolation/portability concerns above.
- **Official statuses and decisions remain pending:** Project Delivery Lead must decide whether to accept the uncommitted `test_demo_output_quality` isolation fix, whether to authorize remediation for D-3/D-4, and how to treat the unresolved historical B0 attribution.

---

## 15. Protocol Reporting Summary

| Protocol field | Result |
|---|---|
| Task status | **PASS** for this bounded diagnostic; historical B0 exact root cause remains `UNKNOWN`, and B4/B8 official acceptance decisions are unchanged |
| Protocol version applied | `docs/OPENCODE_WORKING_PROTOCOL.md` v1.1 |
| Files changed | Only `docs/AI_QA_ASSISTANT_CHECKPOINT_B4_ROOT_CAUSE_TEST_ISOLATION_DIAGNOSTIC_20261217.md` (new report) |
| Backup location | Not required for creation of one new diagnostic report; no existing file was edited |
| Tests executed and actual results | R1 direct API duplicate `VIEWER16C`: exit 1 with expected `FileExistsError`; R2/R3 current `test_test_case_model.TestIsolation`: run 1 PASS exit 0, run 2 ERROR exit 1; R4/R5 current `test_demo_output_quality.TestIsolation`: 4 runs, each 1 test PASS exit 0; remaining temp dirs recorded |
| Verification results | Pre-write baseline/status/hashes recorded; post-write status/hash/format verification recorded in Section 13 |
| Security/regressions | No user DataRoot access, no source/test edits, no external scan, no bypass, no Git mutation; deliberate duplicate protection preserved |
| Remaining limitations | Historical B0 attribution `UNKNOWN`; historical B8 not rerun; GUI/network tests excluded; diagnostic temp artifacts retained |
| Out-of-scope findings | Repeat-run `ISOTEST6B` defect and temp-directory/harness containment gaps are reported but not remediated; `test_manual_browser_session.py` untracked and unexecuted |
| Next checkpoint | Stop after this report for Project Delivery Lead review; no B8 continuation, remediation, commit, or push |
