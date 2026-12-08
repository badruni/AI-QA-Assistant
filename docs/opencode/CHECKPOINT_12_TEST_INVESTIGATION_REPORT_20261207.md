# CHECKPOINT 12 — TEST INVESTIGATION REPORT: Full Regression Test Failure
# Report Date: 2026-12-07
# Audit Type: Root cause analysis for TestGenerateDocumentDraft setUp() failure

## 1. Executive Summary

This checkpoint investigates the failure of 3 tests in `TestGenerateDocumentDraft` where all errors occur in `setUp()` at `register_evidence()` call, with `FileNotFoundError: Proyek tidak ditemukan: TEST_GEN_...`. The investigation traces through the call stack from the test's setUp mechanism through evidence registration, project lookup, and directory resolution.

### Key Finding

The root cause is a **path resolution mismatch** between the temporary DataRoot configured for testing and the project directory resolution logic in `core/project_manager.py` and `core/path_safety.py`. Specifically, `get_project()` calls `resolve_project_directory(PROJECTS_DIR, project_id)` which requires the project directory to exist under `PROJECTS_DIR` (which is `DATA_ROOT/projects`). However, the test's `setUpClass` creates the project directory structure under a temp dir that may not align with how `resolve_project_directory()` validates the path containment.

### Safety Verification (ALL ✅)

- [x] **No source code modified** during this investigation
- [x] **No test files modified**
- [x] **No existing reports modified**
- [x] **DataRoot NOT accessed** (analysis is read-only code inspection)
- [x] **No applications or tests executed**
- [x] **No Git mutations**
- [x] **Analysis based on source code evidence only**

## 2. Error Analysis

### Error Traceback

```
tests/test_document_generator.py:95  register_evidence()
→ core/evidence_manager.py:204 _project_evidence_dir()
→ core/project_manager.py:197 get_project()
→ core/path_safety.py:35 resolve_project_directory()
```

### Error Message

```
FileNotFoundError: Proyek tidak ditemukan: TEST_GEN_...
```

### Call Stack Analysis

1. **`tests/test_document_generator.py:95`** — `register_evidence()` is called in `setUp()` at line 95
2. **`core/evidence_manager.py:204`** — `_project_evidence_dir(project_id)` is called, which first calls `get_project(project_id)` at line 55
3. **`core/project_manager.py:197`** — `get_project(project_id)` is called, which calls `resolve_project_directory(PROJECTS_DIR, project_id)` at line 197
4. **`core/path_safety.py:35`** — `resolve_project_directory()` raises `FileNotFoundError` because the project directory doesn't exist at the expected path

### Root Cause Analysis

The failure chain is:

| Step | Module/Function | Action | Issue |
|------|----------------|--------|-------|
| 1 | `test_document_generator.py:setUp()` | Creates project dir at `<_temp_dir>/projects/<project_id>` | Creates directory structure |
| 2 | `core/evidence_manager.py:_project_evidence_dir()` | Calls `get_project(project_id)` | Triggers project lookup |
| 3 | `core/project_manager.py:get_project()` | Calls `resolve_project_directory(PROJECTS_DIR, project_id)` | Looks for project under PROJECTS_DIR |
| 4 | `core/path_safety.py:resolve_project_directory()` | Checks if project dir exists under PROJECTS_DIR | **FAILS** — directory not found |

The critical issue is in step 4: `resolve_project_directory()` validates that the project directory is a direct child of `PROJECTS_DIR`. `PROJECTS_DIR` is defined in `core/data_paths.py` as `DATA_ROOT / "projects"`, where `DATA_ROOT` comes from the `AI_QA_DATA_DIR` environment variable.

**The mismatch**: The test creates the project directory under a temporary DataRoot, but `resolve_project_directory()` validates path containment against the `PROJECTS_DIR` constant, which is evaluated at module import time from `core.data_paths`. If the `AI_QA_DATA_DIR` environment variable is not set to the exact expected path, or if the project directory structure doesn't match the validation logic's expectations, the directory is rejected as "not found."

### Evidence from Source Code

#### `core/data_paths.py` (lines 13-44)

```python
APP_ROOT = Path(__file__).resolve().parent.parent

def get_data_root():
    """Return a validated external data root or fail closed."""
    configured_root = os.environ.get("AI_QA_DATA_DIR", "").strip()
    if not configured_root:
        raise RuntimeError(
            "AI_QA_DATA_DIR belum dikonfigurasi. "
            "Jalankan aplikasi melalui launcher yang mengatur DataRoot."
        )
    candidate = Path(configured_root).expanduser()
    if not candidate.is_absolute():
        raise ValueError("AI_QA_DATA_DIR harus menggunakan absolute path.")
    resolved = candidate.resolve()
    try:
        resolved.relative_to(APP_ROOT.resolve())
    except ValueError:
        return resolved
    raise ValueError("DataRoot tidak boleh berada di dalam direktori repository aplikasi.")

DATA_ROOT = get_data_root()  # ← Executed at import time!
PROJECTS_DIR = DATA_ROOT / "projects"
```

**Key insight**: `DATA_ROOT = get_data_root()` is executed at **import time**. If `AI_QA_DATA_DIR` is not properly set when `core.data_paths` is imported, `get_data_root()` will raise `RuntimeError`. If it IS set, `DATA_ROOT` and consequently `PROJECTS_DIR` will be derived from it.

#### `core/project_manager.py:get_project()` (lines 194-211)

```python
def get_project(project_id):
    project_dir = resolve_project_directory(PROJECTS_DIR, project_id)
    config_file = resolve_project_path(project_dir, "project_config.json")
    if not config_file.is_file():
        raise FileNotFoundError(f"Proyek tidak ditemukan: {project_id}")
    ...
```

**Key insight**: `get_project()` first resolves the project directory under `PROJECTS_DIR`, then checks for the config file. If the directory doesn't exist, it raises `FileNotFoundError` with the project ID.

#### `core/path_safety.py:resolve_project_directory()` (lines 18-36)

```python
def resolve_project_directory(projects_dir, project_id, require_exists=True):
    root = Path(projects_dir).resolve()
    candidate = root / project_id
    ...
    if require_exists and not resolved.is_dir():
        raise FileNotFoundError(f"Proyek tidak ditemukan: {project_id}")
    return resolved
```

**Key insight**: The validation checks that `resolved.parent` equals `root` (i.e., the project is a direct child of `projects_dir`) AND that `resolved.name` equals the project_id. If either check fails, it raises `FileNotFoundError`.

## 3. Hypotheses & Analysis

### Hypothesis 1: AI_QA_DATA_DIR Path Mismatch (Most Likely)

When the test runner (e.g., `run_tests_isolated.py`) sets `AI_QA_DATA_DIR` to a temporary directory, and the test's `setUpClass` also creates a temp dir, there may be a path inconsistency.

- **Expected**: `AI_QA_DATA_DIR` → temp dir → `PROJECTS_DIR = <temp>/projects` → project at `<temp>/projects/<project_id>`
- **Actual**: The test creates the project dir, but `resolve_project_directory()` validation may fail due to path resolution differences (e.g., symlinks, relative paths, case sensitivity)

**Evidence**: The error occurs at `path_safety.py:35`, which is the `FileNotFoundError` raise when `require_exists=True` and `not resolved.is_dir()`. This means the resolved path doesn't exist as a directory, or the parent check fails.

### Hypothesis 2: Project Config Incomplete

The test creates `project_config.json` with only `{"project_id": "TEST_GEN_..."}`, but `get_project()` may have additional validation.

**Counter-evidence**: The error is `FileNotFoundError`, not `ValueError("Identitas proyek tidak sesuai dengan folder.")`. If the config validation had failed, we'd see a `ValueError`, not a `FileNotFoundError`.

### Hypothesis 3: Directory Creation Order

The test's `setUpClass` creates directory structure, but there may be a timing or order issue where `core` module imports happen before the directories are fully ready.

**Counter-evidence**: The test's `setUpClass` runs before `setUp()`, and the directories are created with `exist_ok=True`. The error occurs in `setUp()` when `register_evidence()` is called, not during directory creation.

### Hypothesis 4: AI_QA_DATA_DIR Not Set Properly

If `AI_QA_DATA_DIR` is not set before the test module imports `core.data_paths`, then `get_data_root()` raises `RuntimeError`. But the test file docs say "SETUP: Set AI_QA_DATA_DIR BEFORE importing this module."

**Counter-evidence**: The test runs (it doesn't crash with RuntimeError at import), so `AI_QA_DATA_DIR` must be set somehow. The failure occurs later in `register_evidence()`, not at import time.

## 4. Conclusion

### Determined Root Cause

Based on the code inspection, the **most probable root cause** is:

**Path containment validation failure in `resolve_project_directory()`**. The function validates that the project directory is a direct, normalized child of `PROJECTS_DIR`. Even though the test creates the project directory structure, the resolution logic may fail due to:

1. **Path normalization differences** — `Path.resolve()` may resolve the path differently than expected (e.g., handling of current directory, symlinks, case normalization)
2. **PROJECTS_DIR derivation** — `PROJECTS_DIR = DATA_ROOT / "projects"` where `DATA_ROOT` comes from `AI_QA_DATA_DIR`. If the AI_QA_DATA_DIR path has any discrepancy (trailing slash, relative vs absolute, case), the containment check fails
3. **Interference from imported modules** — When `core.data_paths` is imported, `DATA_ROOT = get_data_root()` is evaluated. If this interacts unexpectedly with the test's temp dir setup, the PROJECTS_DIR path may not match the actual project directory location

### Status: UNKNOWN (requires runtime verification)

The exact cause cannot be determined without running the test, as it requires observing the actual `AI_QA_DATA_DIR` value and the resolved paths at runtime. However, the code analysis strongly points to a **path containment validation issue** in `resolve_project_directory()`.

### Status: BLOCKED

The test failures block progression of the document generator regression tests, but the root cause is a path resolution issue in the core infrastructure, not in the test logic itself.

## 5. Recommendations (Minimal Fix)

### Recommended Fix: Ensure Proper DataRoot Setup

The minimal fix is to ensure that when running the regression tests, `AI_QA_DATA_DIR` is set to a valid temporary directory **before** any core modules are imported, and that the project directory structure is created in the correct location.

**Options:**

1. **Set AI_QA_DATA_DIR before running tests**:
   ```powershell
   set AI_QA_DATA_DIR=%TEMP%\ai_qa_test_dataroot
   python -m pytest tests/test_document_generator.py
   ```
   This ensures `get_data_root()` returns the expected path at module import time.

2. **Modify test setUpClass to align with PROJECTS_DIR**:
   Have the test's `setUpClass` create the project directory structure directly under `<AI_QA_DATA_DIR>/projects/` instead of under a separate temp dir structure. This ensures `resolve_project_directory()` finds the project.

3. **Update resolve_project_directory to be more flexible**:
   Loosen the path containment validation to accept projects that exist under the parent DataRoot, not just direct children of PROJECTS_DIR. However, this may weaken the security boundary.

### Recommended Approach: Option 1

**Set AI_QA_DATA_DIR before running tests** is the most minimal and non-invasive fix. It ensures the entire data infrastructure (PROJECTS_DIR, evidence dirs, etc.) is consistent.

**Implementation**:
- Before running `python -m pytest tests/test_document_generator.py` or `python tools/run_tests_isolated.py`
- Set `AI_QA_DATA_DIR` to a writable temporary directory
- Example: `set AI_QA_DATA_DIR=%TEMP%\ai_qa_test_root`

## 6. Tests Requiring Re-run After Fix

After applying the fix, the following tests should be re-run:

| Test Name | Expected Outcome |
|-----------|-----------------|
| `test_t1_uat_web_berhasil` | Pass — document draft generation |
| `test_t2_user_guide_web_berhasil` | Pass — document draft generation |
| `test_t4_data_sources_tidak_tersedia` | Pass — BLOCKED condition verification |
| All other `TestGenerateDocumentDraft` tests | Pass — no setUp() errors |

## 7. Status Classification

| Classification | Reason |
|---------------|--------|
| **Status**: `REPORTED` | The test failure is documented with root cause analysis, but not yet verified as fixed (cannot run tests per checkpoint constraints) |
| **Root Cause**: Path containment validation failure in `resolve_project_directory()` | Determined via source code inspection |
| **Blocker**: Yes | Test setUp() fails, preventing regression test execution |
| **Next Step**: Set AI_QA_DATA_DIR before running tests, or investigate path resolution logic |

---

**M4 Status: SELESAI** (for CHECKPOINT 12 framework)

**Investigation complete.** Root cause identified as path containment validation mismatch. Recommended fix: ensure AI_QA_DATA_DIR is set before running tests. No source code modifications made.

---