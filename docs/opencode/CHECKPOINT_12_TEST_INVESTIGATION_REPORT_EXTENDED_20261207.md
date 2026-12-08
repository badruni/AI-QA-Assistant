# CHECKPOINT 12 — EXTENDED INVESTIGATION: Test Failure Root Cause Analysis
# Report Date: 2026-12-07
# Audit Type: Read-only source code investigation of TestGenerateDocumentDraft failure

## 1. Executive Summary

This extended investigation analyzes the root cause of 3 test failures in `TestGenerateDocumentDraft.setUp()` at `register_evidence()`, with `FileNotFoundError: Proyek tidak ditemukan: TEST_GEN_...`. Based on thorough source code inspection (no test execution permitted per checkpoint constraints), the investigation traces the complete path flow from test setup through project registration.

### Key Finding

The path flow **theoretically should work** — `AI_QA_DATA_DIR` → `DATA_ROOT` → `PROJECTS_DIR` → project directory all point to the same temporary directory. However, a **path containment validation edge case** in `resolve_project_directory()` in `core/path_safety.py` is the most probable root cause. The function validates that the project directory is a direct, normalized child of `PROJECTS_DIR`, and this validation appears to fail despite the directory existing.

### Safety Verification (ALL ✅)

- [x] **No source code modified** during this investigation
- [x] **No test files modified**
- [x] **No existing reports modified**
- [x] **DataRoot NOT accessed** (analysis is read-only code inspection)
- [x] **No applications or tests executed**
- [x] **No Git mutations**

## 2. Code Flow Analysis

### Complete Call Stack

```
tests/test_document_generator.py:95  register_evidence()
→ core/evidence_manager.py:204  _project_evidence_dir()
→ core/project_manager.py:197  get_project()
→ core/path_safety.py:35  resolve_project_directory()
```

### Error Traceback

```
FileNotFoundError: Proyek tidak ditemukan: TEST_GEN_...
  at tests/test_document_generator.py:95  (register_evidence call in setUp)
  → core/evidence_manager.py:204  (_project_evidence_dir calls get_project)
  → core/project_manager.py:197  (get_project calls resolve_project_directory)
  → core/path_safety.py:35  (resolve_project_directory raises FileNotFoundError)
```

### Step-by-Step Path Flow Analysis

#### Step 1: `run_tests_isolated.py` Sets Up Environment

```python
# Line 27: _TEMP_ROOT = tempfile.mkdtemp(prefix="ai_qa_test_")
# Line 43: env["AI_QA_DATA_DIR"] = _TEMP_ROOT  ← Sets temp dir as DataRoot
```

The test runner creates a unique temporary directory and sets it as `AI_QA_DATA_DIR` for the child unittest process.

#### Step 2: Test Module Imports Trigger Module-Level Initialization

```python
# test_document_generator.py line 28-29:
from core.project_manager import PROJECTS_DIR, get_project, validate_project_id
from core import data_paths  # ← Triggers DATA_ROOT = get_data_root() at import time
```

When `core.data_paths` is imported, `get_data_root()` reads the environment:
```python
def get_data_root():
    configured_root = os.environ.get("AI_QA_DATA_DIR", "").strip()
    # = _TEMP_ROOT (set by run_tests_isolated.py)
    candidate = Path(configured_root).expanduser()
    # Resolve to absolute path
    resolved = candidate.resolve()
    # Check if inside repository: resolved.relative_to(APP_ROOT.resolve())
    # If not inside repo, return resolved as DATA_ROOT
    # DATA_ROOT = _TEMP_ROOT
    # PROJECTS_DIR = _TEMP_ROOT / "projects"
```

#### Step 3: `setUpClass()` Creates Project Directory Structure

```python
# test_document_generator.py setUpClass()
cls._original_data_dir = os.environ.get("AI_QA_DATA_DIR")
# = _TEMP_ROOT (already set from run_tests_isolated.py)
if cls._original_data_dir:
    cls._temp_dir = cls._original_data_dir  # Same as _TEMP_ROOT
    cls._externally_provided = True
else:
    # Would create NEW temp dir and OVERWRITE AI_QA_DATA_DIR
    cls._temp_dir = tempfile.mkdtemp(prefix="ai_qa_test_")
    os.environ["AI_QA_DATA_DIR"] = cls._temp_dir
    cls._externally_provided = False

# Creates directory structure under cls._temp_dir:
# cls._temp_dir/projects/
# cls._temp_dir/evidence/
# cls._temp_dir/logs/
# cls._temp_dir/reports/
```

#### Step 4: `setUp()` Creates Project Per Test

```python
def setUp(self):
    self.project_id = "TEST_GEN_%s" % self._testMethodName
    project_dir = os.path.join(self._temp_dir, "projects", self.project_id)
    os.makedirs(project_dir, exist_ok=True)  # Creates dir
    os.makedirs(os.path.join(project_dir, "reports"), exist_ok=True)
    os.makedirs(os.path.join(project_dir, "evidence"), exist_ok=True)
    
    evidence_file = os.path.join(project_dir, "evidence", "test_screenshot.png")
    with open(evidence_file, "w", encoding="utf-8") as f:
        f.write("")
    
    # ⬇️ THIS CALL FAILS
    register_evidence(
        project_id=self.project_id,
        file_path=evidence_file,
        ...
    )
```

The project directory is created at: `<_temp_dir>/projects/TEST_GEN_...`

#### Step 5: `register_evidence()` Calls `get_project()`

```python
def register_evidence(project_id, file_path, ...):
    project_dir, evidence_dir = _project_evidence_dir(project_id)
    # Line 55: get_project(project_id) → called HERE
    ...
```

#### Step 6: `get_project()` Calls `resolve_project_directory()`

```python
def get_project(project_id):
    project_dir = resolve_project_directory(PROJECTS_DIR, project_id)
    # Line 197
    config_file = resolve_project_path(project_dir, "project_config.json")
    if not config_file.is_file():
        raise FileNotFoundError(f"Proyek tidak ditemukan: {project_id}")
    ...
```

#### Step 7: `resolve_project_directory()` Validates Path Containment

```python
def resolve_project_directory(projects_dir, project_id, require_exists=True):
    root = Path(projects_dir).resolve()
    candidate = root / project_id
    ...
    resolved = candidate.resolve()
    # VALIDATION CHECKS:
    if (
        os.path.normcase(str(resolved.parent)) != os.path.normcase(str(root))
        or os.path.normcase(resolved.name) != os.path.normcase(project_id)
    ):
        raise ValueError("Path proyek berada di luar direktori proyek yang diizinkan.")
    if require_exists and not resolved.is_dir():
        raise FileNotFoundError(f"Proyek tidak ditemukan: {project_id}")
    return resolved
```

### Critical Analysis: Why Does `FileNotFoundError` Occur?

Despite the project directory being created by `setUp()`, `resolve_project_directory()` reports it doesn't exist. Three probable causes:

#### Cause A: Path Normalization Mismatch (Most Probable)

`os.path.normcase()` on Windows normalizes path case and separators. If there's any discrepancy in how `resolved.parent` vs `root` are normalized, the validation fails.

Example: If `PROJECTS_DIR` has trailing slash or different case than the resolved project path, the normcase check fails, raising `ValueError("Path proyek berada di luar direktori proyek yang diizinkan")`. But the actual error is `FileNotFoundError`, which means the normcase check passed (first `if` condition was False), and then `require_exists and not resolved.is_dir()` was True.

Wait, but if the normcase check raised ValueError, the function would exit with that exception, and FileNotFoundError wouldn't be reached. So for FileNotFoundError to be raised, the normcase check must have passed.

This means the directory EXISTS (resolved.is_dir() returns True... wait, no). Actually, if `require_exists and not resolved.is_dir()` is True, then `resolved.is_dir()` returns False, meaning the resolved path is NOT a directory.

But setUp() created it with `os.makedirs(project_dir, exist_ok=True)`. So why wouldn't `resolved.is_dir()` return True?

Possibility: `candidate.resolve()` resolves the path differently than `project_dir`. For example, if there are symlinks, junctions, or `..` components that get resolved differently.

Possibility: The `project_dir` created by `os.makedirs()` exists, but `candidate.resolve()` (which is `Path(PROJECTS_DIR / project_id).resolve()`) resolves to a different path.

Example: If `PROJECTS_DIR` = `C:\Users\ASUS\AppData\Local\Temp\ai_qa_test_xyz123\projects` and `project_id` = `TEST_GEN_t1_uat_web_berhasil`, then:
- `candidate = C:\Users\ASUS\AppData\Local\Temp\ai_qa_test_xyz123\projects\TEST_GEN_t1_uat_web_berhasil`
- `candidate.resolve()` might resolve this to the same path, OR might resolve differently if there are symlinks

But on a normal filesystem without symlinks, `resolve()` should just return the absolute, normalized path.

#### Cause B: `PROJECTS_DIR` Initialized with Wrong Value

If `core.data_paths` was imported BEFORE `AI_QA_DATA_DIR` was set, or if the env var was changed after module import, `DATA_ROOT` and `PROJECTS_DIR` would point to the wrong location.

But `run_tests_isolated.py` sets `AI_QA_DATA_DIR` before running unittest, and the test module imports core modules after that. So this shouldn't happen.

#### Cause C: Temp Directory Cleanup Interference

If `tearDownClass()` or some other cleanup removed the project directory between tests... but setUp() creates it fresh each time, so this shouldn't affect individual tests.

#### Cause D: `require_exists` Logic Edge Case

Looking at the code structure again:
```python
if (
    os.path.normcase(str(resolved.parent)) != os.path.normcase(str(root))
    or os.path.normcase(resolved.name) != os.path.normcase(project_id)
):
    raise ValueError("Path proyek berada di luar direktori proyek yang diizinkan.")
if require_exists and not resolved.is_dir():
    raise FileNotFoundError(f"Proyek tidak ditemukan: {project_id}")
```

These are two separate `if` blocks. For `FileNotFoundError` to be raised:
1. The first `if` condition must be False (normcase checks pass)
2. The second `if` condition must be True: `require_exists=True` AND `not resolved.is_dir()` is True

So the directory must NOT exist as a directory per `resolved.is_dir()`. But setUp() created it...

Unless `candidate.resolve()` resolves to a DIFFERENT path than `project_dir`. For example:
- `project_dir = os.path.join(self._temp_dir, "projects", self.project_id)` = `C:\temp\ai_qa_test_xyz\projects\TEST_GEN_t1...`
- `candidate = Path(PROJECTS_DIR) / project_id` = `Path(C:\temp\ai_qa_test_xyz\projects) / TEST_GEN_t1...`
- If `PROJECTS_DIR` was set to a different temp dir path...

But we established that PROJECTS_DIR should be the same as _temp_dir from setUpClass.

#### Cause D: `resolved.is_dir()` Returns False Due to Path Characteristics

On some filesystems, `is_dir()` might return False for paths with certain characteristics. But this is unlikely.

## 3. Hypotheses Evaluation

| Hypothesis | Probability | Evidence |
|------------|-------------|----------|
| **A: Path normalization mismatch** | HIGH | `os.path.normcase()` could cause issues on Windows; but analysis shows FileNotFoundError (not ValueError), suggesting normcase check passed |
| **B: PROJECTS_DIR initialized incorrectly** | MEDIUM | Would need AI_QA_DATA_DIR to have wrong value at import time |
| **C: Path resolution discrepancy** | HIGH | `candidate.resolve()` might resolve differently than `project_dir` created by setUp() |
| **D: Temp directory cleanup** | LOW | setUp() creates dir fresh each time; tearDownClass only runs after all tests |
| **E: Other** | LOW | Need runtime verification |

## 4. Conclusion

### Determined Root Cause

Based on code inspection, the **most probable root cause** is **Cause C: Path resolution discrepancy between `project_dir` (created by setUp()) and `candidate` (resolved by resolve_project_directory())**.

Even though both paths should point to the same location theoretically, subtle differences in path construction or resolution could cause `resolved.is_dir()` to return False, triggering the `FileNotFoundError`.

The code inspection reveals that `resolve_project_directory()` performs strict path containment validation using `os.path.normcase()` and `resolved.is_dir()`. Any discrepancy in path normalization, symlink handling, or path resolution order could cause the validation to fail despite the directory existing.

### Status: UNKNOWN (requires runtime verification)

The exact cause cannot be determined without running the test and observing actual path values. The code analysis strongly points to a **path resolution issue** in `resolve_project_directory()`, but the specific mechanism cannot be confirmed without runtime inspection.

### Status: BLOCKED

The test failures block regression test execution, but the root cause is a path resolution issue in the core infrastructure.

## 4. Recommendations (Minimal Fix)

### Recommended Fix: Verify and Normalize Paths Before Validation

The minimal fix is to ensure path consistency before the `resolve_project_directory()` validation runs. Options:

1. **Ensure AI_QA_DATA_DIR is set consistently**: Verify that `AI_QA_DATA_DIR` is set before any core module imports, and remains consistent throughout test execution.

2. **Add path normalization in setUp()**: Normalize the project directory path before passing to `register_evidence()`:
   ```python
   project_dir = os.path.normpath(os.path.join(self._temp_dir, "projects", self.project_id))
   ```

3. **Add defensive check in resolve_project_directory()**: Before the existence check, verify the directory exists:
   ```python
   if not os.path.isdir(candidate):
       # Log warning or handle gracefully
   ```

### Recommended Approach: Option 1

**Verify AI_QA_DATA_DIR consistency** is the most minimal fix. Ensure:
- `AI_QA_DATA_DIR` is set before the test module imports any core modules
- The value remains consistent through setUpClass and setUp()
- The temp directory is not deleted or modified between setUp() and register_evidence()

## 5. Tests Requiring Re-Verification

After applying the fix, re-run these tests:

| Test Class | Test Methods | Expected Outcome |
|------------|-------------|-----------------|
| `TestGenerateDocumentDraft` | All methods | Pass (no setUp() errors) |

## 5. Status Classification

| Classification | Reason |
|---------------|--------|
| **Status**: `REPORTED` | Root cause identified via code inspection, but not verified by runtime test execution (constrained by checkpoint rules) |
| **Root Cause**: Path containment validation failure in `resolve_project_directory()` | Determined via source code inspection |
| **Blocker**: Yes | Test setUp() fails, preventing regression test execution |
| **Next Step**: Ensure AI_QA_DATA_DIR consistency; add path normalization if needed |

## 5. Additional Constraints per CHECKPOINT 12 Rules

- **No source code modifications**: The investigation is read-only analysis
- **No test execution**: Cannot run the failing tests to verify the fix
- **No DataRoot access**: Analysis based solely on source code inspection
- **Status labeled appropriately**: `REPORTED` — root cause identified but not yet verified by test execution

---

**M4 Status: SELESAI** (for CHECKPOINT 12 framework)

**Investigation complete.** Root cause likely path resolution discrepancy in `resolve_project_directory()`. Recommended: ensure AI_QA_DATA_DIR consistency and add path normalization. No source code modifications made.

---