# AI QA Assistant — Checkpoint C4.3 Rollback Source Safety Review

| Field | Value |
|---|---|
| Report | `docs/AI_QA_ASSISTANT_CHECKPOINT_C4_3_ROLLBACK_SOURCE_SAFETY_REVIEW_20261217.md` |
| Date | 2026-12-17 (Asia/Jakarta) |
| Phase / task | C4.3 Rollback Source Safety Review (read-only source safety audit) |
| Mode | READ-ONLY audit; the only write is this report |
| Status | **PASS** for the read-only review scope; **NOT READY** for selective staging/recovery pending remediation |
| Protocol | `docs/OPENCODE_WORKING_PROTOCOL.md` v1.1 (read in full) |
| Repository | `C:\Users\rbz-01-pc\Projects\AI-QA-Assistant` |
| Branch / HEAD | `master` / `7db3e0f1d17ebf47526424e3645aec225a7d64a9` == `origin/master` (**VERIFIED**) |
| Backup reviewed | `C:\Users\rbz-01-pc\AI_QA_Assistant_Recovery_Backups\pre_recovery_20261217_094101\` |
| Report type | Read-only checkpoint; no remediation, no test execution, no staging, no commit, no push |

**Evidence labels:** `VERIFIED` = directly inspected or checked by a read-only command in this session; `REPORTED` = taken from a document, checkpoint, or prior execution report and not re-executed here; `UNKNOWN` = not established; `BLOCKED` = cannot be established because a required condition is missing; `INFERRED` = reasoned statically from source without executing it. Static source facts established by reading files are `VERIFIED`; runtime consequences derived from those facts are `INFERRED`. No application, rollback, regression test, browser session, network request, or DataRoot access was performed in this review.

---

## 1. Executive Summary

The C4.3 rollback source safety review was completed read-only against the five untracked recovery files, their two primary test files, the rollback procedure, the external DataRoot path module, related `agent.py`/`modules/ai_workflow.py` consumers, and the 14-file pre-recovery backup.

**Key outcomes:**

1. **Backup integrity is intact (VERIFIED).** All 14 files in `C:\Users\rbz-01-pc\AI_QA_Assistant_Recovery_Backups\pre_recovery_20261217_094101\` still exist outside the repository and DataRoot; all 14 source/backup SHA-256 pairs match, and all 14 sizes match. The five recovery files are untracked, have no Git history (`git ls-files` empty, `git log --all -- <path>` empty), and match the backup hashes.
2. **The repository has an unresolved checkpoint-2 side effect (VERIFIED).** A failed copy step left 14 stray untracked duplicate files in the repository root, all byte-identical to the corresponding backup/source files. They were not created, modified, or deleted by this review. The backup manifest's closing claim `Git status unaffected` and the prior report's `git status is completely unaffected` claim are inaccurate; the current observed state is 9 modified tracked files, 242 untracked entries, 0 staged, 251 total porcelain lines before this report is written.
3. **The rollback implementation is not safe enough for recovery staging (VERIFIED static findings; runtime effects INFERRED).** The highest-impact defects are: `create_backup()` creates `backup_root` before its DataRoot check (`core/app_backup.py:156-173`); `rollback()` does not enforce its own documented active-repository-root guard (`core/app_backup.py:298-299,328-347`); `verify_backup()` reads/hashes manifest paths before rollback's containment check (`core/app_backup.py:254-267` vs `350-362`); pre-rollback paths embed an unvalidated manifest `backup_id` and are not exception-protected (`core/app_backup.py:364-388`); and restore uses direct `shutil.copy2()` with no per-file exception handling (`core/app_backup.py:413-422`), contradicting the procedure's per-file error claim (`docs/APP_ROLLBACK_PROCEDURE.md:258`).
4. **Test isolation is not fully trustworthy.** `tests/test_app_backup.py:170-178` calls `create_backup(app_backup.APP_ROOT / "backups")` against the live repository without patching `APP_ROOT`; a test run can create an actual backup under the repository's ignored `backups/` directory, contradicting the file's own isolation claim at `tests/test_app_backup.py:3-6`. The duplicate-folder rejection test at `tests/test_app_backup.py:145-160` does not exercise the duplicate rejection branch in `core/app_backup.py:177-178`.
5. **The AI workflow recovery file has static AI-on defects and an unresolved V1-C1.1A limitation.** `modules/ai_workflow.py:225` calls undefined `_build_ai_on_items` (only `_ai_on_items` exists near line 335), and `modules/ai_workflow.py:363` increments `failures` without initialization in that scope. The AI-off path uses `AIFindingExplainer` directly (`modules/ai_workflow.py:567-575`), consistent with the recorded **V1-C1.1A PARTIAL** status (production evidence-validation-gate context wiring not completed).
6. **No tests were executed in this review (VERIFIED).** Static method counts are 26 in `tests/test_app_backup.py` and 12 in `tests/test_rollback_runtime.py` (38 total). The historical 38 PASS result is **REPORTED** in official records, not independently revalidated here; current live test results are **UNKNOWN**.
7. **Official acceptance statuses were not changed.** Per project rules, this report preserves: V1-C4 **VERIFIED**, V1-C4.4 **VERIFIED** (historical regression quality **NOT CLEAN**: 977 tests, 972 PASS, 1 FAIL, 2 ERROR, 2 SKIP, exit code 1, **REPORTED**), V1-C1.1A **PARTIAL**, V1-C3.4 **NOT VERIFIED/BLOCKED**, and **V1 NOT READY**. This review recommends owner-approved remediation before any selective staging, commit, or push.

**Final review verdict:** **PASS** for completing the requested read-only source safety review; **NOT READY** for recovery of the C4.3 rollback recovery set until the prioritized remediation in Section 13 is approved, implemented, and verified.

---

## 2. Audit Scope and Method

### 2.1 Scope

**Primary recovery set reviewed:**

- `core/app_backup.py` (application backup/rollback implementation; primary target)
- `modules/ai_workflow.py` (AI-off/AI-on findings workflow; recovery-set file and B7/V1-C1.1A dependency)
- `tests/test_app_backup.py` (behavioral backup/rollback tests)
- `tests/test_rollback_runtime.py` (synthetic-root runtime rollback tests)
- `docs/APP_ROLLBACK_PROCEDURE.md` (rollback procedure document)

**Supporting read-only references inspected:**

- `core/data_paths.py` (mandatory external DataRoot and APP_ROOT containment)
- `agent.py` (top-level `core.app_backup` import, backup/rollback menu, AI findings menu)
- `docs/V1_RELEASE_ACCEPTANCE_CRITERIA.md` (official V1 acceptance wording and statuses)
- `docs/AI_QA_ASSISTANT_PROJECT_CONTROL_BASELINE.md` (official B0–B8, BL-01–BL-17, V1 status matrix, NOT READY decision)
- `docs/DEVELOPMENT_BACKLOG.md` (backlog definitions/statuses)
- `docs/OPENCODE_WORKING_PROTOCOL.md` v1.1 (working rules and evidence rules)
- Prior C4.3 and V1-C1.1A checkpoints, including `docs/AI_QA_ASSISTANT_CHECKPOINT_V1_C1_1A_FINAL_HARDENING_20261216.md`, `docs/AI_QA_ASSISTANT_CHECKPOINT_END_OF_DAY_20261216.md`, and `docs/AI_QA_ASSISTANT_CHECKPOINT_OFFICE_HOME_SYNC_20261216.md`
- `tests/test_b7_1_ai_off_contract.py` and repo-wide search for AI-on workflow tests
- `C:\Users\rbz-01-pc\AI_QA_Assistant_Recovery_Backups\pre_recovery_20261217_094101\BACKUP_MANIFEST.md`
- `CHECKPOINT_Pre-Recovery_Backup_VERIFIED_20261217.md`
- `.gitignore` (repository backup/chore policy context)

**Adjacent files covered by the 14-file backup but not recovery targets:** nine pre-existing tracked modified files (`core/ai_provider.py`, `core/document_manager.py`, `core/docx_renderer.py`, `modules/ai_user_guide_generator.py`, `modules/documentation_generator.py`, `tests/test_demo_output_quality.py`, `tests/test_document_manager.py`, `tests/test_documentation_generator.py`, `tests/test_playground_server_backlog.py`). Their backup/source hashes match; they are not part of the five-file recovery decision.

### 2.2 Method and Evidence Boundaries

1. Read the working protocol and official baseline/acceptance criteria before analysis.
2. Inspected source, test, and documentation files in full or in targeted line ranges; recorded exact line references.
3. Computed SHA-256 for all 14 backup/source pairs and compared hashes and sizes.
4. Inspected Git state read-only with `git status --porcelain=v1`, `git branch --show-current`, `git rev-parse HEAD`, `git rev-parse origin/master`, `git ls-files -- <path>`, and `git log --all --oneline -- <path>`.
5. Counted test methods statically (`def test_`) without running tests.
6. Reasoned statically about failure paths (path resolution, ordering of checks, exception propagation, manifest handling, copy semantics).
7. Did not modify source, tests, configuration, official documentation, DataRoot, protected OFFICE-10 files (`core/document_viewer.py`, `tests/test_b2_5_document_viewer_path_safety.py`), or the verified backup; did not stage, commit, push, pull, or fetch; did not run the application, rollback, browser, network, or regression tests; did not delete the 14 stray root duplicates.

**Evidence-label boundary:** code lines and hashes are `VERIFIED`; failure behavior described without execution is `INFERRED`; historical test pass counts and official statuses are `REPORTED`; current executable test results are `UNKNOWN`.

---

## 3. Backup Integrity

### 3.1 Backup Verification (VERIFIED)

Backup path: `C:\Users\rbz-01-pc\AI_QA_Assistant_Recovery_Backups\pre_recovery_20261217_094101\`  
Manifest: `BACKUP_MANIFEST.md` (27 lines per line count; contains the 14-file table and verification statement).  
Backup location is outside the repository (`C:\Users\rbz-01-pc\Projects\AI-QA-Assistant`) and outside the configured DataRoot. Re-checking all files under the backup directory (excluding `BACKUP_MANIFEST.md`) produced:

- `backup_files=14`
- `ALL_MATCH=True` (every source file exists and equals its backup SHA-256)
- `BACKUP_FILE_COUNT=14`

| # | Relative path | SHA-256 (source == backup) | Size (bytes) | Match |
|---:|---|---|---:|---|
| 1 | `core/app_backup.py` | `2E1F77AA3C41D0A81FF8EE38A12D0365F6A71A763A0F781EBC530F2CABC94ED5` | 15379 | YES |
| 2 | `modules/ai_workflow.py` | `AC929616655D818067056C327E94810B02862BDBC2FAA320178C2E26262B8CBC` | 29993 | YES |
| 3 | `tests/test_app_backup.py` | `E0CB2C6093DAD824111375061EABBD06D541C22E18B19F55A0C26D2316B1F133` | 17639 | YES |
| 4 | `tests/test_rollback_runtime.py` | `86869119798EF2EB027CFBAD5663884223EBA0F246EDF60081B72736A10B529C` | 16866 | YES |
| 5 | `docs/APP_ROLLBACK_PROCEDURE.md` | `45600E206611BC669F84FDFB710E4652D798F8A6136FDA1CB1EBD98D8CE1B4A8` | 20340 | YES |
| 6 | `core/ai_provider.py` | `023988FA560C5DE6437C19A90787821E079F929721BE76FF334D93ADC6DF1468` | 27996 | YES |
| 7 | `core/document_manager.py` | `9420E277E73BEC9DA83FE77B548E3C8029D866C85956FA854B56B050A1554110` | 20931 | YES |
| 8 | `core/docx_renderer.py` | `8BFF0E9AF61D6815C0E06027ED7B588863FA77A3E78708E1B09DB064C4075627` | 14943 | YES |
| 9 | `modules/ai_user_guide_generator.py` | `FAC07502D588117778C4498E683BBF47E61215AA89ADA43E197E1BCC5E31512F` | 32126 | YES |
| 10 | `modules/documentation_generator.py` | `ECE8EA3B41641A33D2FBAA6BAA5C2CE64C9B34B10170E029833B162E9BA74170` | 31323 | YES |
| 11 | `tests/test_demo_output_quality.py` | `7E14348760CEE16F9718F803D3500F73907C15F6B29F54511012D72D02BB00B0` | 15260 | YES |
| 12 | `tests/test_document_manager.py` | `4A29DBD417D15C22F9A71CCBF32E69AF0371F59BAA2C120D76C9B624A4F42D57` | 8748 | YES |
| 13 | `tests/test_documentation_generator.py` | `3106403814FD4123A5FAC98A616330AEB87681D24B0734EF38E180578E15EC74` | 9752 | YES |
| 14 | `tests/test_playground_server_backlog.py` | `14D7A0A242D0226248BFF55659861A644DC35D4972AA4F36540EA47FC38B0E3A` | 7369 | YES |

**Prior checkpoint report evidence (VERIFIED at those lines; claims themselves inaccurate):** `CHECKPOINT_Pre-Recovery_Backup_VERIFIED_20261217.md:7` says `git status is completely unaffected (no new tracked/modified/untracked entries)`, and lines 20, 57, 62-63, 65, 82 repeat unaffected/227-untracked claims. Those claims are contradicted by the observed 14 stray root duplicates and current porcelain counts.

### 3.2 Repository Side Effect: 14 Stray Root Duplicates (VERIFIED, not modified)

A checkpoint-2 failed copy operation (null destination path) left 14 untracked leaf duplicates at the repository root. Their names and SHA-256 values match the corresponding backup/source rows above:

`app_backup.py`, `ai_workflow.py`, `test_app_backup.py`, `test_rollback_runtime.py`, `APP_ROLLBACK_PROCEDURE.md`, `ai_provider.py`, `document_manager.py`, `docx_renderer.py`, `ai_user_guide_generator.py`, `documentation_generator.py`, `test_demo_output_quality.py`, `test_document_manager.py`, `test_documentation_generator.py`, `test_playground_server_backlog.py`.

**Important:** the backup manifest's closing line `**Backup Location:** Outside repository and DataRoot. **Git status unaffected.**` is therefore factually inaccurate. The backup artifacts themselves remain intact; the inaccuracy concerns repository cleanliness and the prior report, not backup integrity. These 14 files were not deleted or changed in this review; deletion requires explicit owner instruction.

### 3.3 Current Git State (VERIFIED before this report was written)

- Branch `master`; `HEAD` = `7db3e0f1d17ebf47526424e3645aec225a7d64a9`; `origin/master` = same value.
- `git status --porcelain=v1`: 251 total entries; 9 tracked modified; 242 untracked; 0 staged.
- Five recovery files: all untracked (`??`), tracked count 0, Git history count 0.
- The target report did not exist before this review (`Test-Path` = False).

---

## 4. Implementation Architecture

### 4.1 APP_ROOT and DataRoot Boundary

`core/data_paths.py` defines `APP_ROOT = Path(__file__).resolve().parent.parent` (line 12). `get_data_root()` (lines 73-104) requires `AI_QA_DATA_DIR` to be non-empty (lines 75-81), absolute (lines 83-88), and outside `APP_ROOT` (lines 90-99); the module also computes `DATA_ROOT = get_data_root()` at import time (line 102), so importing `core.data_paths` without a valid external DataRoot can fail. Per `core/app_backup.py:1-20`, application source lives in APP_ROOT and user data lives in DataRoot; the module's stated design says backups go **outside the repository**, rollback validates before modifying, backs up current state before restore, and never touches DataRoot.

### 4.2 `core/app_backup.py` Flow (`VERIFIED` source reading)

- **Constants and collection:** `APP_ROOT` derived at line 33; `INCLUDE_NAMES = {"agent.py", "requirements.txt"}`, `INCLUDE_DIRS = {"core", "modules", "config"}`, `INCLUDE_EXTENSIONS = {".ps1"}` (lines 38-40); exclusions include `.venv`, `__pycache__`, `.git`, `backups`, `logs`, and suffixes `.pyc`, `.tmp`, `.bak` (lines 43-50). `_collect_app_files()` (lines 111-137) checks `is_symlink()` and `is_file()`/`is_dir()` and filters through `_is_excluded`.
- **Backup creation:** `create_backup(backup_root)` (lines 140-207) resolves `backup_root`, creates it (line 157), imports `get_data_root` and rejects targets equal to or under DataRoot (lines 163-170), catches only `RuntimeError/ImportError/NameError` and skips the check otherwise (lines 171-173), generates `backup_id = app-<UTC timestamp>` (line 175), rejects an existing timestamped folder (lines 176-178), collects files from `APP_ROOT` (line 180), copies files with `shutil.copy2` and records SHA-256/size (lines 183-191), and writes `manifest.json` (lines 193-205).
- **Verification:** `verify_backup(backup_dir)` (lines 210-275) resolves the directory, reads/parses `manifest.json`, rejects missing/non-dict manifests (lines 241-248), iterates manifest `files` entries, checks existence and `is_symlink()`, computes SHA-256 via `_sha256_file`, compares `entry.get("sha256")`, and returns `valid/errors/file_count/verified_files/manifest`.
- **Rollback:** `rollback(backup_dir, target_root, dry_run=False)` (lines 278-432) calls `verify_backup()` first (lines 312-323), checks only DataRoot containment for `target_root` (lines 328-347), then checks manifest entries' resolved paths against `backup_dir` (lines 349-362), creates `.pre-rollback-<manifest['backup_id']>` and copies current target files into it when not dry-run (lines 364-388), then restores each manifest file with `shutil.copy2` and post-restore SHA-256 verification (lines 390-422).
- **Listing:** `list_backups(backup_root)` (lines 435-461) iterates child directories and includes those whose `verify_backup()` result is valid.

### 4.3 Integration and Dependencies

- `agent.py:103` imports `create_backup`, `verify_backup`, `rollback`, and `list_backups` from `core.app_backup` at module import time. Menu item 17 is printed at `agent.py:132`; the backup/rollback menu flow is around `agent.py:1986-2141` and works with temporary/synthetic targets per prior inspection. Because the import is top-level, `agent.py` cannot start from a checkout that lacks `core/app_backup.py`.
- `agent.py:133` exposes menu 18; its handler lazily imports `modules.ai_workflow` at `agent.py:2173` and calls `analyze_findings_for_report` at `agent.py:2205`, catching exceptions at `agent.py:2216-2218`. `modules/ai_workflow.py` implements AI-off deterministic fallback and AI-on via `AIFindingExplainer`/`AIConfig`/provider; `tests/test_b7_1_ai_off_contract.py` statically contains 40 test methods focused on AI-off contract and schema/AI-mode rejection; no AI-on success-path test was found by repository search.
- `tests/test_app_backup.py` uses temporary directories for most classes (26 static `def test_` methods), but its backup test setup does not patch `APP_ROOT`; `tests/test_rollback_runtime.py` (12 static `def test_` methods) patches `core.app_backup.APP_ROOT` to a synthetic app root (lines 129-134) and sets `AI_QA_DATA_DIR` to a temporary DataRoot per test (lines 136-146). Its final test explicitly documents that it is a file-restoration check, not an agent runtime smoke test (`tests/test_rollback_runtime.py:333-358`).
- Nine tracked modified files exist alongside the recovery set (listed in Section 2.1); they are not modified by this review and are outside the recovery staging decision.

---

## 5. Security Findings

All findings below are static source/document findings (`VERIFIED` line facts; runtime effects `INFERRED` unless labeled `REPORTED`). No exploit was executed. Each finding includes the required metadata and remediation.

### F-01 — Backup-location policy is contradictory and permits backups inside the repository

- **ID / Severity:** F-01 / **High**
- **File:line:** `core/app_backup.py:13-15,145-146,159-162`; `docs/APP_ROLLBACK_PROCEDURE.md:112,269`; `tests/test_app_backup.py:170-178`
- **Actual behavior:** The module header says backups go to a directory **outside the repository** (`core/app_backup.py:13-15`), and `create_backup()`'s docstring says `backup_root` `Must NOT be inside the application root or DataRoot` (`145-146`). The implementation explicitly allows `APP_ROOT` subfolders such as `APP_ROOT/backups/` (`159-162`) and only rejects DataRoot (`163-173`). The procedure documents that APP_ROOT is allowed (`112,269`), and the test asserts this behavior (`tests/test_app_backup.py:170-178`).
- **Impact:** Repository source, tests, and stale backup copies can be mixed inside the working tree; backups can be accidentally staged/committed (or hidden by `.gitignore`), deleted by cleanup, or used as a rollback source that includes untrusted workspace state. The ambiguity prevents a single auditable safety invariant and makes the documented contract unreliable for operators/reviewers.
- **Static reproduction reasoning:** Calling `create_backup(APP_ROOT / "backups")` resolves `backup_root`, creates it, passes the DataRoot check because it is not under DataRoot, and then collects `APP_ROOT` files while excluding the `backups` directory (`core/app_backup.py:43-49,157-180`). No guard compares `backup_root` against `APP_ROOT`. (`INFERRED`)
- **Remediation:** Owner must choose one policy. Recommended fail-closed policy consistent with the module header: reject `backup_root == APP_ROOT` and any path whose resolved parents include `APP_ROOT`; otherwise, if `APP_ROOT/backups` is intentionally allowed, update the header/docstring and procedure to one consistent rule and ensure `.gitignore`/staging protections. In either case, enforce the chosen check on resolved paths before creating directories.
- **Test coverage:** `tests/test_app_backup.py:170-178` asserts the permissive behavior but does not patch `APP_ROOT` and writes into the live repo (see F-10); there is no test for rejecting a repository-contained backup path against the stricter policy.

### F-02 — `create_backup()` creates `backup_root` before checking DataRoot

- **ID / Severity:** F-02 / **High**
- **File:line:** `core/app_backup.py:156-173` (mkdir at `157`; DataRoot check at `163-173`); `docs/APP_ROLLBACK_PROCEDURE.md:100,113`
- **Actual behavior:** `backup_root = Path(backup_root).resolve()` is followed immediately by `backup_root.mkdir(parents=True, exist_ok=True)` (`157`). The DataRoot containment check runs only afterward (`163-170`) and raises `AppBackupSafetyError` if the target is DataRoot or inside it. Any missing parent directories have already been created by then.
- **Impact:** A call with a path inside DataRoot performs a write (directory creation) in user-data territory before rejecting, violating the stated "DataRoot never touched" boundary (`core/app_backup.py:4,10,18`; procedure line 100) and the fail-closed expectation for safety checks. It can leave empty directories behind and complicates audit/incident attribution.
- **Static reproduction reasoning:** Set a valid external DataRoot, call `create_backup(<DataRoot>/nested/not-yet-existing)`. `resolve()` succeeds, `mkdir(parents=True)` creates the directories, then `data_root in backup_root.parents` is true and `AppBackupSafetyError` is raised. The directory remains. (`INFERRED`)
- **Remediation:** Resolve and validate the target against DataRoot (and any chosen APP_ROOT/repo-root policy) **before** any `mkdir`, including checking existing and non-existing resolved ancestors; only create directories after all safety gates pass. Keep a structured error return/exception with no side effects.
- **Test coverage:** No test covers a nonexistent nested `backup_root` under DataRoot or asserts that rejected targets leave no directories; `tests/test_app_backup.py` and `tests/test_rollback_runtime.py` exercise valid targets and rollback DataRoot-target rejection, not this create-side pre-check side effect.

### F-03 — `rollback()` documents a repository-root guard but does not implement it

- **ID / Severity:** F-03 / **High**
- **File:line:** `core/app_backup.py:283-300,328-347`; `docs/APP_ROLLBACK_PROCEDURE.md:426-430`
- **Actual behavior:** The `rollback()` docstring says `target_root` `Must not be DataRoot or the active repository root` (`core/app_backup.py:298-299`). The implementation only checks `target_root` against DataRoot (`328-347`); there is no check against `APP_ROOT`, the known repository root, or its parents. Meanwhile the procedure's example note tells operators `Target rollback harus merupakan APP_ROOT yang benar` (`docs/APP_ROLLBACK_PROCEDURE.md:430`).
- **Impact:** A caller can pass the live repository root (or any path containing it) as `target_root`; rollback would then back up current files into `.pre-rollback-<id>` inside the repository and overwrite manifest-listed application files there. This creates destructive source/test/doc changes without a dedicated guard and contradicting the source contract. Integration or operator mistakes could damage the working tree or overwrite uncommitted source.
- **Static reproduction reasoning:** With a valid backup and an external DataRoot, call `rollback(backup_dir, APP_ROOT)`. The DataRoot check passes (`APP_ROOT` is outside DataRoot), manifest paths are verified/contained, then non-dry-run creates `APP_ROOT/.pre-rollback-<backup_id>` and copies/overwrites manifest files into `APP_ROOT` (`lines 364-422`). (`INFERRED`; no rollback was executed in this review.)
- **Remediation:** Implement an explicit target guard that rejects the active `APP_ROOT`/repository root (and any path equal to or inside it, unless a separately approved explicit override exists for synthetic testing). Align the procedure's target guidance and source docstring to the chosen policy. Resolve paths before comparison and return a structured `stage="safety_check"` error.
- **Test coverage:** No test calls `rollback()` with the live repository root or an `APP_ROOT`-patched repository root expecting rejection. `tests/test_app_backup.py:362-374` covers only a fake DataRoot target; `tests/test_rollback_runtime.py` uses only synthetic targets (`target_app` under temp directory, lines 125-127).

### F-04 — `verify_backup()` reads and hashes manifest paths before path-containment validation

- **ID / Severity:** F-04 / **High**
- **File:line:** `core/app_backup.py:254-267` (verification loop) vs `core/app_backup.py:349-362` (containment check); `tests/test_app_backup.py:331-360`; `tests/test_rollback_runtime.py:300-328`
- **Actual behavior:** `rollback()` calls `verify_backup()` at lines `312-323` before the containment check at `349-362`. Inside `verify_backup()`, each manifest key `rel` is joined as `backup_dir / rel` (`255`), checked with `is_file()`/`is_symlink()` (`256-260`), and hashed by `_sha256_file(fpath)` (`262`) for entries with a matching `sha256` (`263-267`). No containment check is performed before those filesystem reads. A path such as `../../outside` or an absolute path can escape `backup_dir` during verification; only later does rollback reject it at `stage="path_safety_check"`.
- **Impact:** Crafted or corrupted manifests can make verification read and hash arbitrary files reachable by the process outside the backup directory. This creates a file-existence/hash oracle, unwanted reads of sensitive files, and potential denial of service via very large files or inaccessible targets. Verification also does not modify files itself, but the "verify before touching" safety property is weakened and path safety is enforced too late.
- **Static reproduction reasoning:** The repository's own path-traversal tests construct a manifest entry `"../../escape.txt"` with a real SHA-256 of `backup_dir/../../escape.txt` (`tests/test_app_backup.py:342-353`; `tests/test_rollback_runtime.py:309-321`). For `rollback()` to reach its expected `stage="path_safety_check"`, `verify_backup()` must first find and hash that escape path outside the backup directory; the test only asserts the final rejection, not that verification avoided reading outside. (`VERIFIED` by test source and implementation; runtime not executed here.)
- **Remediation:** Validate and normalize every manifest relative path (relative-only, no drive/UNC/absolute path, no `..` segments, resolved path must be strictly under resolved `backup_dir`) **before** `is_file()`, `is_symlink()`, or `_sha256_file()`. Reject invalid manifests in `verify_backup()` and return structured `valid=False` errors. Add tests asserting no outside file is touched during verification (e.g., patch/replace path or use a sentinel outside directory).
- **Test coverage:** Path-traversal tests exist (`tests/test_app_backup.py:331-360`; `tests/test_rollback_runtime.py:300-328`) but assert only rollback rejection and actually rely on verification reading the escape file to pass hashing first. There is no test for absolute-path manifest keys, no test asserting zero outside reads, and no test for `verify_backup()` alone rejecting traversal before reading.

### F-05 — Manifest schema validation is incomplete and can raise uncaught exceptions

- **ID / Severity:** F-05 / **Medium**
- **File:line:** `core/app_backup.py:241-267`, `325-326`, `342`, `350-362`, `367`, `394`, `418`
- **Actual behavior:** `verify_backup()` validates only that the JSON root is a `dict` and contains `"files"` (`241-248`). It then calls `files = manifest.get("files", {})` (`251`) and `entry.get("sha256")` (`263`) without checking that `files` is a `dict` or that each `entry` is a `dict` with a string `sha256`. `rollback()` later indexes `manifest['backup_id']` (`367`) without requiring `backup_id` to exist or have a safe type/value. Non-dict entries, non-dict `files`, missing `backup_id`, or odd values raise `AttributeError`, `TypeError`, or `KeyError` instead of returning a structured invalid-backup result.
- **Impact:** Untrusted/corrupt manifests can crash callers instead of producing `{ok: false, errors: [...]}`, bypass expected error handling in `agent.py`, and cause operational confusion. A missing `backup_id` crashes only in non-dry-run rollback at line 367 (dry-run may pass because it never reads that key for pre-backup), producing mode-dependent behavior.
- **Static reproduction reasoning:** Write `manifest.json` as `{"files": {"agent.py": null}}`: line `263` evaluates `None.get("sha256")` after `is_file()`/hash checks if a matching file path exists, raising `AttributeError`. Write `{"files": []}`: line `251` yields list then `files.items()` at `254` raises `AttributeError`. Write a valid files map but omit `backup_id`: non-dry-run rollback reaches line `367` and raises `KeyError`. (`INFERRED`)
- **Remediation:** Validate the complete manifest schema before any hashing: `backup_id` (non-empty string matching a strict safe pattern), `files` is a mapping with string relative paths, and every entry is a mapping with a valid hex SHA-256 string and optional numeric size. Return structured `verify_backup` failure; never index or use manifest values until validated.
- **Test coverage:** `tests/test_app_backup.py:204-234` tests missing manifest, missing file, checksum mismatch, and invalid JSON only; `tests/test_rollback_runtime.py:285-295` tests invalid JSON. No test covers non-dict manifest entries, non-dict `files`, missing `backup_id`, wrong sha256 type, or malformed `backup_id`.

### F-06 — Windows junctions/reparse points are not rejected during file collection

- **ID / Severity:** F-06 / **Medium**
- **File:line:** `core/app_backup.py:111-137` (checks at `119,131`); `tests/test_app_backup.py:117-136` (exclusion tests); `docs/DEVELOPMENT_BACKLOG.md:268` (BL-14 context)
- **Actual behavior:** `_collect_app_files()` excludes entries only when `Path.is_symlink()` is true (`119,131`). On Windows, directory junctions (and other reparse points) can be traversed by `is_dir()`/`rglob()` and `is_file()` without `is_symlink()` returning true in the same way as POSIX symlinks. There is no explicit reparse-point/attributes check and no post-resolution containment assertion that each collected file's resolved path stays under the intended root.
- **Impact:** A junction/reparse point inside `APP_ROOT` (or inside a rollback target during pre-backup) could cause backup/verification/pre-backup traversal outside the intended root, copying or hashing files not intended for backup, leaking content into backup artifacts, or traversing outside the target. BL-14 records that real symlink containment testing is blocked on the host, so this risk is not closed by existing tests.
- **Static reproduction reasoning:** Place a Windows directory junction under `core/` pointing to an external directory, with files matching included extensions. `entry.is_dir()` is true and `rglob("*")` traverses it; `f.is_symlink()` can be false for the junction target files, so files resolving outside `APP_ROOT` can enter `files` and later `backup_dir / rel` copies/reads them. (`INFERRED`; host/privilege caveat matches BL-14 BLOCKED.)
- **Remediation:** Add a fail-closed helper for symlinks/reparse points (e.g., inspect `lstat`/`st_file_attributes & FILE_ATTRIBUTE_REPARSE_POINT` on Windows plus `is_symlink()`), reject any reparse-point directory/file during collection, and verify `f.resolve()` remains relative to the resolved root before adding it. Add host-capable tests or document the platform limitation explicitly.
- **Test coverage:** Only suffix/exclusion tests exist (`tests/test_app_backup.py:117-136`); no symlink/junction/reparse-point collection tests. BL-14 remains `BLOCKED` (host/privilege) in `docs/AI_QA_ASSISTANT_PROJECT_CONTROL_BASELINE.md:147` and `docs/DEVELOPMENT_BACKLOG.md:268-276`.

### F-07 — Pre-rollback path uses unvalidated `backup_id`; missing key and copy failures are unhandled

- **ID / Severity:** F-07 / **High**
- **File:line:** `core/app_backup.py:364-388` (line `367` path construction; `381` mkdir; `383-388` copy loop); `core/app_backup.py:241-267` (no `backup_id` validation)
- **Actual behavior:** For non-dry-run rollback, the pre-backup directory is `target_root / f".pre-rollback-{manifest['backup_id']}"` (`367`). `manifest['backup_id']` is read with bracket indexing without prior validation; a missing key raises uncaught `KeyError`, and a string containing path separators or `..` is embedded directly in the path. Directory creation (`381`) and the copy loop (`383-388`) have no `try/except` or cleanup; a copy failure propagates out and leaves a partial `.pre-rollback-*` directory.
- **Impact:** A crafted/corrupt manifest can cause the pre-backup path to resolve outside `target_root` (directory creation/write outside the target) or crash rollback before the structured stage response. On ordinary I/O failure (disk full, permission, locked file), rollback raises an uncaught exception after partially backing up current files, contradicting the procedure's failure-handling contract and leaving cleanup to the operator.
- **Static reproduction reasoning:** Set `manifest["backup_id"] = "../../outside"` and call non-dry-run rollback against a synthetic target: `target_root / ".pre-rollback-../../outside"` resolves outside `target_root`, and `mkdir(parents=True, exist_ok=True)` + copies execute before any containment check on the pre-backup path (`364-388`). If `backup_id` is omitted, line `367` raises `KeyError` before line 381. (`INFERRED`)
- **Remediation:** Require a validated safe `backup_id` (for example strict `app-\d{8}T\d{6}\d+` or safe basename policy) in manifest validation; derive the pre-backup directory name safely and confirm its resolved path is directly under `target_root` before creating it. Wrap pre-backup creation/copy in exception handling that returns `{ok: false, stage: "pre_backup", errors: [...]}` and removes/annotates partial pre-backup state, or otherwise ensures target files remain untouched on pre-backup failure.
- **Test coverage:** `tests/test_app_backup.py:306-317` and `tests/test_rollback_runtime.py:268-280` cover successful pre-backup creation only; there is no test for missing `backup_id`, path traversal in `backup_id`, or pre-backup copy failure/permission failure.

### F-08 — Restore copy has no per-file exception handling or atomic replacement; documentation is inaccurate

- **ID / Severity:** F-08 / **High**
- **File:line:** `core/app_backup.py:394-422` (copy at `413-414`; checksum at `416-422`); `docs/APP_ROLLBACK_PROCEDURE.md:96-101,256-259`
- **Actual behavior:** Non-dry-run restore executes `dest.parent.mkdir(...)` and `shutil.copy2(src, dest)` (`413-414`) directly over the destination with no `try/except`, no temporary file in the destination directory, no `os.replace()`, and no cleanup/rollback of partial bytes. The post-copy checksum (`416-422`) detects mismatch but does not restore the prior file. The procedure's warning table says for a file in use: `shutil.copy2 gagal, error dicatat per file, file lain terus diproses` (`docs/APP_ROLLBACK_PROCEDURE.md:258`), which the implementation does not do: an exception aborts the whole `rollback()` call rather than recording a per-file error and continuing.
- **Impact:** A locked/read-only target, disk-full condition, or interruption during copy can leave a truncated/corrupted application file and abort the entire restore with no structured result; earlier files remain restored and later files remain untouched. The operator receives misleading guidance and lacks a per-file error report (only uncaught exception output). This is a direct operational safety and recoverability defect for rollback.
- **Static reproduction reasoning:** Make a manifest-listed destination read-only/locked on Windows and call non-dry-run `rollback()`. Line `414` raises `PermissionError`/`OSError`; no handler catches it, so lines `424-432` never return a result and subsequent files are not processed. If copy is interrupted after truncating destination, prior content is not preserved because `shutil.copy2` writes in place (or fails mid-copy). (`INFERRED`; not executed here.)
- **Remediation:** For each file, copy to a unique temporary file in `dest.parent`, fsync/close as appropriate, verify SHA-256 of the temp file against the manifest, then atomically `os.replace(temp, dest)`; catch per-file `OSError`/`shutil.Error` and append a structured error while deciding explicitly whether to continue or stop based on policy, ensuring no partial temp files remain. Preserve the existing pre-rollback folder for recovery. Update the procedure to state the actual semantics (atomic per-file replacement, failure policy, no whole-operation atomicity, and per-file errors).
- **Test coverage:** Success/checksum/dry-run tests exist (`tests/test_app_backup.py:260-305`; `tests/test_rollback_runtime.py:206-264`), but there is no failure-injection test for locked/read-only destination, disk-full, mid-copy interruption, per-file continuation, temp cleanup, or atomic replacement. The current tests cannot validate the procedure's line 258 claim.

### F-09 — DataRoot safety checks are inconsistent and can fail open or raise `ValueError`

- **ID / Severity:** F-09 / **Medium**
- **File:line:** `core/data_paths.py:12,73-104` (ValueError at `85-88,97-99`; import-time call at `102`); `core/app_backup.py:163-173` (create catches only `RuntimeError, ImportError, NameError`) and `328-347` (rollback catches only `RuntimeError`)
- **Actual behavior:** `core.data_paths.get_data_root()` raises `RuntimeError` when `AI_QA_DATA_DIR` is missing/empty, `ValueError` when it is relative or inside `APP_ROOT`, and `core.data_paths` also calls it at import time (`DATA_ROOT = get_data_root()`, line 102). `create_backup()` catches `RuntimeError/ImportError/NameError` and **skips** the DataRoot check (`171-173`); a relative `AI_QA_DATA_DIR` or APP_ROOT-contained value raises `ValueError` outside that tuple and propagates uncaught. `rollback()` catches only `RuntimeError` and skips the check (`345-347`), so `ValueError`, `ImportError`, and `NameError` propagate; if the import itself fails, create skips the guard while rollback raises.
- **Impact:** Configuration validation is not uniformly fail-closed: create can proceed without a DataRoot check when DataRoot is unconfigured/import fails, and both functions can terminate with uncaught `ValueError` instead of a structured safety response. This weakens the DataRoot boundary and makes safety behavior dependent on environment loading and caller exception handling.
- **Static reproduction reasoning:** With `AI_QA_DATA_DIR` relative (e.g. `relative_data`), `get_data_root()` raises `ValueError` at `core/data_paths.py:85-88`; `create_backup()` enters the `try` at `core/app_backup.py:163` and does not catch `ValueError`, so the exception escapes. With `AI_QA_DATA_DIR` unset, `get_data_root()` raises `RuntimeError` caught at `171`, and backup proceeds without validating that `backup_root` is outside user data. (`INFERRED`)
- **Remediation:** Make DataRoot validation mandatory and fail-closed for backup/rollback operations: catch both `RuntimeError` and `ValueError` and return/raise a clear `AppBackupSafetyError`/structured failure rather than silently skipping; do not treat import failure as permission to proceed. Validate environment path semantics before writes. Align behavior between `create_backup` and `rollback`, and update procedure/warnings accordingly.
- **Test coverage:** `tests/test_rollback_runtime.py:136-146` correctly sets a valid temporary `AI_QA_DATA_DIR`; `tests/test_app_backup.py:362-374` uses `patch("core.data_paths.get_data_root", return_value=dataroot)` for rollback DataRoot rejection. No test covers missing, relative, or APP_ROOT-contained `AI_QA_DATA_DIR`, import failure, `ValueError`, or create-side DataRoot path rejection.

### F-10 — `test_backup_allows_inside_app_root` writes to the live repository and contradicts the isolation claim

- **ID / Severity:** F-10 / **Medium**
- **File:line:** `tests/test_app_backup.py:3-6,170-178`; `core/app_backup.py:180,183-205`; `.gitignore:29`
- **Actual behavior:** The test module docstring states all tests use temporary directories outside the repository and that `no repository files are touched or modified` (`tests/test_app_backup.py:3-6`). However, `test_backup_allows_inside_app_root` calls `app_backup.create_backup(app_backup.APP_ROOT / "backups")` (`173`) without patching `core.app_backup.APP_ROOT` (unlike `tests/test_rollback_runtime.py:129-134`). `create_backup()` reads the live `APP_ROOT` at line `180`, copies live application files, and writes a timestamped backup folder plus manifest under the repository's `backups/` directory (`183-205`). The repository already contains a `backups/` directory with historical `app-*` folders (observed during read-only listing), and `/backups/` is ignored at `.gitignore:29`.
- **Impact:** Running this test mutates the live workspace (creates real backup artifacts inside the repository), violates test hermeticity/repeatability guarantees, can leave sizable or polluting artifacts, and contradicts both the test's own isolation documentation and the project's separation model. Because `.gitignore` hides `/backups/`, side effects may be missed by ordinary `git status` review. It also makes the test depend on the actual live repository contents instead of a controlled fixture.
- **Static reproduction reasoning:** Run `tests/test_app_backup.py` normally. `setUp` for the backup test class uses temporary paths for `backup_root` (most cases), but line `173` passes live `app_backup.APP_ROOT / "backups"`; line `180` calls `_collect_app_files(APP_ROOT)` against the repository, then copies files and writes `manifest.json` under that live path. The assertion only checks that `"backups/"` does not appear inside the manifest file list. (`INFERRED`; tests were not executed in this review.)
- **Remediation:** Rewrite the test to patch `core.app_backup.APP_ROOT` to a `TemporaryDirectory`-backed synthetic app root and a temporary backup root, assert the chosen location policy, and verify cleanup. If the policy becomes "backups must be outside APP_ROOT," convert the test to assert rejection with no filesystem side effect. Add a guard/fixture that prevents any test from using the live `APP_ROOT` as a write target.
- **Test coverage:** This test is the only backup-location test; it currently codifies a live-repo side effect rather than proving isolation. No test asserts that running `tests/test_app_backup.py` leaves repository files/status unchanged.

### F-11 — Test coverage does not exercise several safety controls and mislabeled duplicate test

- **ID / Severity:** F-11 / **Medium**
- **File:line:** `tests/test_app_backup.py:145-160,170-178,331-360`; `tests/test_rollback_runtime.py:129-146,333-358`
- **Actual behavior:** `test_backup_duplicate_folder_rejected` (`tests/test_app_backup.py:145-160`) calls `create_backup()` three times and creates an unrelated folder named `preexisting-id`, then asserts generated IDs differ from `"preexisting-id"`; it never creates a backup folder whose generated ID collides with the predicted ID and therefore never triggers the duplicate rejection branch `if backup_dir.exists(): raise AppBackupError` (`core/app_backup.py:177-178`). More broadly, no tests cover: active repository-root rollback guard, directory creation before DataRoot rejection, manifest schema type corruption, missing/traversal `backup_id`, pre-backup failures, restore per-file copy failures/atomicity, invalid DataRoot configurations, or reparse points. `test_rollback_runtime.py` explicitly limits itself to synthetic roots (`129-146`) and its smoke test documents that `agent.py` is not imported or executed (`333-358`).
- **Impact:** The 38-test historical count (26 + 12, REPORTED) creates confidence that overstates coverage of the actual safety invariants. Critical regression paths in F-02/F-03/F-04/F-05/F-07/F-08/F-09/F-10 could all pass the current test suite. The duplicate-rejection branch is effectively dead from the test's perspective.
- **Static reproduction reasoning:** To hit `core/app_backup.py:177-178`, `backup_id` must equal an existing directory at the moment of check; the test uses an unrelated `"preexisting-id"` that can never equal the generated `app-<timestamp>` ID. Therefore the branch is not exercised by that test. For failure paths, source inspection shows no injected read-only/locked destinations or malformed manifests with non-dict entries; thus those branches are unverified by the existing static test inventory. (`VERIFIED` test source; runtime not executed.)
- **Remediation:** Replace the duplicate test with deterministic time/uuid mocking or patch timestamp to force `backup_dir.exists()` and assert `AppBackupError`; add targeted tests for every finding in Section 5 (path policy, no-side-effect rejection, repository-root target rejection, traversal read prevention, schema malformed cases, safe backup_id, pre-backup/copy failures, atomic replacement, DataRoot invalid configs, and host-capable reparse-point checks).
- **Test coverage:** Current static inventory is 26 tests in `tests/test_app_backup.py` + 12 in `tests/test_rollback_runtime.py` = 38; historical pass count is `REPORTED`; current execution is `UNKNOWN`. Gaps above are not covered.

### F-12 — Rollback procedure is DRAFT and contains factual inconsistencies with source and test count

- **ID / Severity:** F-12 / **Medium**
- **File:line:** `docs/APP_ROLLBACK_PROCEDURE.md:11-12,96-101,112,256-259,269,430,437`; `core/app_backup.py:145-146,159-162,298-299,328-347,413-422`; `tests/test_app_backup.py` (26 `def test_`); `docs/V1_RELEASE_ACCEPTANCE_CRITERIA.md:101`; `docs/AI_QA_ASSISTANT_PROJECT_CONTROL_BASELINE.md:196`
- **Actual behavior:** The procedure is marked `DRAFT - dokumentasi hanya, tidak ada implementasi source` (`line 12`), while official acceptance/baseline cite it as the rollback procedure evidence (`V1-C4.3 VERIFIED`). It states `tests/test_app_backup.py (27 tes)` (`lines 11,437`), but static count is 26; official acceptance and baseline also say 26, giving 26 + 12 = 38 historical tests. It claims per-file copy errors are recorded and other files continue (`line 258`) while source has no try/except around `shutil.copy2` (`core/app_backup.py:413-422`). It says DataRoot is never touched (`line 100`) while `create_backup()` creates `backup_root` before its DataRoot check (`core/app_backup.py:157-173`). It permits APP_ROOT-contained backups (`lines 112,269`) while source header/docstring says outside repository/APP_ROOT (`core/app_backup.py:13-15,145-146`). It instructs that target rollback must be APP_ROOT (`line 430`) while source docstring says target must not be active repository root (`core/app_backup.py:298-299`).
- **Impact:** Operators and reviewers receive contradictory safety guidance; a person following the procedure may write into the live repository or expect recovery behavior the code does not provide. The DRAFT status and test-count mismatch undermine the documentation evidence used for acceptance; the official status remains unchanged by this report but should be reconciled by owner decision.
- **Static reproduction reasoning:** Comparing the cited lines directly establishes each contradiction. Static `def test_` count in `tests/test_app_backup.py` is 26, not 27. Source copy at `core/app_backup.py:414` is not wrapped in `try/except`, so an exception aborts before line `424` can return per-file errors. (`VERIFIED`)
- **Remediation:** After code/test fixes, update the procedure in one pass: finalize or explicitly status the document; correct test counts to 26 + 12; document actual backup-root and rollback-target policy; accurately describe DataRoot fail-closed checks, manifest/schema validation, per-file atomic copy, error policy, and no whole-operation atomicity. Keep official acceptance statuses untouched unless the owner separately approves changing them.
- **Test coverage:** Documentation-only finding; no test executes the procedure. Procedure examples and claims should be checked against final tests after remediation.

### F-13 — `modules/ai_workflow.py` AI-on path is statically broken; V1-C1.1A remains PARTIAL

- **ID / Severity:** F-13 / **High**
- **File:line:** `modules/ai_workflow.py:218-226` (calls undefined `_build_ai_on_items` at `225`); `modules/ai_workflow.py:335-363` (`failures += 1` at `363` without initialization in `_ai_on_items`; only `_ai_on_items` definition in area, no `_build_ai_on_items` definition found); `modules/ai_workflow.py:567-575` (direct `AIFindingExplainer(enabled=False)` for AI-off); `agent.py:103,132-133,2173,2205`; `tests/test_b7_1_ai_off_contract.py`
- **Actual behavior:** When `ai_config is not None and ai_config.ai_enabled` (`line 218`), the AI-on branch calls `_build_ai_on_items(...)` at line `225`; repository search finds no definition of `_build_ai_on_items` (the existing helper near line 335 is `_ai_on_items`), so the AI-on path raises `NameError` once reached. Inside `_ai_on_items`, validation failure handling executes `failures += 1` at line `363` without an initialized local `failures` variable, which would raise `UnboundLocalError`/`NameError` on that branch. The AI-off branch (`lines 227-232`) uses deterministic explanations via `AIFindingExplainer(enabled=False)` (`567-575`); the hardening checkpoint records `V1-C1.1A PARTIAL` because production wiring through `AIIntegrationManager` evidence-validation-gate client context is not established (`docs/AI_QA_ASSISTANT_CHECKPOINT_V1_C1_1A_FINAL_HARDENING_20261216.md:25-28,105-114,269,293-323`; `docs/AI_QA_ASSISTANT_CHECKPOINT_END_OF_DAY_20261216.md:135-143,229`).
- **Impact:** `modules/ai_workflow.py` is one of the five recovery files; selecting/staging it without fixing the AI-on branch leaves a statically broken AI-on feature reachable from `analyze_findings_for_report` when AI config is enabled. AI-off default-off behavior appears intact statically, but it remains outside production evidence-gate wiring and its historical AI-on test coverage is absent. This is a functional/safety dependency on C4.3 recovery and B7/V1-C1.1A status.
- **Static reproduction reasoning:** Call `analyze_findings_for_report(...)` with `ai_config` having `ai_enabled=True` and findings present. Line `225` resolves `_build_ai_on_items`; no such function exists in the module, so Python raises `NameError` before producing items. If the call is corrected to `_ai_on_items`, any validation failure reaching line `363` raises because `failures` was never assigned in that function scope. (`VERIFIED` source facts; `INFERRED` runtime error; no execution performed.)
- **Remediation:** Before recovery, either (a) fix `modules/ai_workflow.py` AI-on path (correct helper name/implementation, initialize failure counters, add AI-on tests with a mocked provider, preserve AI-off default-off guarantee) and resolve V1-C1.1A production evidence-gate integration per owner decision, or (b) exclude `modules/ai_workflow.py` from the selective staging candidate and track it under a separate owner-approved B7/AI-workflow change. Do not mark V1-C1.1A VERIFIED without required runtime evidence.
- **Test coverage:** `tests/test_b7_1_ai_off_contract.py` contains 40 static tests (AI-off contract, schema/AI-mode rejection); no AI-on success-path test was found in repository search (`_ai_on` search found only a v1 AI-on schema rejection test at `tests/test_b7_1_ai_off_contract.py:185`). AI-on runtime evidence is absent/unverified; V1-C1.1A remains PARTIAL.

### F-14 — Untracked recovery dependencies create clean-checkout/startup risk

- **ID / Severity:** F-14 / **Medium** (dependency/availability risk)
- **File:line:** `agent.py:103` (top-level `from core.app_backup import ...`), `agent.py:2173` (lazy `modules.ai_workflow` import), recovery files `core/app_backup.py` and `modules/ai_workflow.py` both untracked with no Git history; `git status` verified; `docs/DEVELOPMENT_BACKLOG.md:208` (BL-09 blocked fresh-clone verification)
- **Actual behavior:** `agent.py` imports `core.app_backup` unconditionally at module import time. The five recovery files are currently untracked and absent from Git history; `modules/ai_workflow.py` is similarly untracked and is imported lazily from menu 18 (`agent.py:2173`). A selective staging/commit that omits `core/app_backup.py` would break `agent.py` startup on a clean checkout; a deployment that omits `modules/ai_workflow.py` would break menu 18 with `ModuleNotFoundError` (caught at `agent.py:2216-2218` per source shape, but feature unavailable). The repository also has 14 stray root duplicates that could confuse which copy is authoritative.
- **Impact:** Partial recovery or fresh-clone deployment can regress core startup or AI findings functionality even when tracked baseline tests are unchanged. Untracked source is vulnerable to loss and cannot be verified from HEAD/origin (V1-C4.1's HEAD consistency does not cover untracked files). BL-09 remains blocked, so second-device/fresh-clone behavior is not established here.
- **Static reproduction reasoning:** In a clean checkout of `HEAD` without `core/app_backup.py`, importing `agent.py` executes line `103` and raises `ImportError`/`ModuleNotFoundError` because the module is not tracked. In a recovery that stages only some files (e.g., tests/docs without `core/app_backup.py`), the same failure occurs. (`INFERRED` from Git status and import line; not executed.)
- **Remediation:** Treat the recovery files as an owner-approved, self-consistent set after remediation; verify all imports/dependencies in an approved isolated checkout or temp copy before any commit; record exact staged file list and hashes; do not include the 14 stray root duplicates; resolve whether `modules/ai_workflow.py` belongs in the same staging candidate only after F-13/V1-C1.1A decision.
- **Test coverage:** No test covers installation/clean-checkout import without the untracked files; BL-09 is `BLOCKED` (`docs/AI_QA_ASSISTANT_PROJECT_CONTROL_BASELINE.md:142`; `docs/DEVELOPMENT_BACKLOG.md:208-218`). Current review did not fetch/pull or create a clean checkout.

---

## 6. Rollback Failure Scenarios

The scenarios below are static analyses (`VERIFIED` source facts; behavior `INFERRED`; none executed in this review). They cover both backup creation and rollback.

| ID | Scenario / trigger | Static behavior in source | Safety / operational impact | Related findings / coverage |
|---|---|---|---|---|
| S-01 | Rollback target is the active repository root (`target_root = APP_ROOT`) | `rollback()` only rejects DataRoot (`core/app_backup.py:328-347`); then verifies manifest, creates `.pre-rollback-<id>` inside target, copies current files, and overwrites manifest-listed files (`364-422`) | Live source/tests/docs can be overwritten with backup content; untracked recovery files may be altered or new pre-rollback folder left in repo; contradicts docstring `298-299` and procedure `docs/APP_ROLLBACK_PROCEDURE.md:430` | F-03; no test; `tests/test_app_backup.py:362-374` tests DataRoot only |
| S-02 | `create_backup()` target is a nonexistent nested directory inside DataRoot | `backup_root.mkdir(parents=True, exist_ok=True)` at `157` runs before DataRoot check at `163-173`; then raises `AppBackupSafetyError` | Creates directories inside user-data DataRoot before rejection, violating "DataRoot never touched"; leaves artifact behind | F-02; no test |
| S-03 | Manifest contains `../../outside` or absolute path entry | `verify_backup()` joins and hashes path (`254-267`) before rollback containment check (`349-362`); rollback eventually returns `path_safety_check` only if verification succeeds | Reads/hashes arbitrary outside file (existence/hash oracle, sensitive read, large-file DoS); no restore occurs because later check rejects | F-04; tests `tests/test_app_backup.py:331-360`, `tests/test_rollback_runtime.py:300-328` construct escape file so verify passes; no no-read assertion |
| S-04 | Manifest JSON has non-dict `files` or non-dict entry (`{"files": {"agent.py": null}}`) | `verify_backup()` only checks root dict and `"files"` presence (`241-248`); then `files.items()`/`entry.get()` raises uncaught `AttributeError`/`TypeError` | Caller crashes instead of receiving structured invalid-backup result; easy denial of service via malformed manifest | F-05; only corrupt JSON/missing file/checksum tests at `tests/test_app_backup.py:204-234` |
| S-05 | Manifest omits `backup_id` or has `backup_id = "../../outside"` | Dry-run skips pre-backup; non-dry-run reads `manifest['backup_id']` at `367` (uncaught `KeyError` if missing) and uses it directly in `.pre-rollback-{backup_id}` path; `mkdir` at `381` and copies at `383-388` have no validation/exception handling | Crash before structured result, or pre-backup directory/copies written outside `target_root`; partial pre-backup left on I/O error | F-07; no test |
| S-06 | Destination file is locked, read-only, or disk fills during `shutil.copy2` | Direct `shutil.copy2(src, dest)` at `core/app_backup.py:414` has no `try/except`, no temp file, no atomic replace; exception propagates out of `rollback()` | Restore aborts mid-way; prior files stay restored, later files untouched, current file may be truncated; no per-file error result; contradicts procedure line 258 | F-08; no failure-injection test |
| S-07 | Destination copy is interrupted after truncation / before completion | In-place `shutil.copy2` (`414`) overwrites destination directly; post-copy SHA-256 at `416-422` detects mismatch but does not restore original bytes | Target file can be left corrupted/truncated; operator must recover manually from `.pre-rollback-*` | F-08; no test; procedure acknowledges no whole-op atomicity (`96-101`) but not per-file safety |
| S-08 | Pre-rollback copy fails (permission/disk/locked source) | `pre_backup_dir.mkdir()` and `shutil.copy2(f, dest)` at `381-388` are outside any exception handler | Uncaught exception aborts before restore begins (target likely not yet modified, but directory/partial backup remains and contract breaks) | F-07; no test |
| S-09 | `AI_QA_DATA_DIR` unset or invalid (relative, inside APP_ROOT) | Missing env raises `RuntimeError`, caught and ignored in both create/rollback; relative/inside-APP_ROOT raises `ValueError` at `core/data_paths.py:85-99`, not caught by create (`171`) or rollback (`345`); import failure raises in rollback and is skipped in create | Safety check can be skipped (fail-open) or operation crashes with `ValueError`/import error instead of structured safety response | F-09; runtime tests use valid temp DataRoot (`tests/test_rollback_runtime.py:136-146`); no invalid-env tests |
| S-10 | `APP_ROOT` contains a Windows junction/reparse point to external directory | `_collect_app_files()` checks only `is_symlink()` (`core/app_backup.py:119,131`), then `rglob`/`is_file` may traverse junction target | Backup or pre-backup can copy/hash files outside root; backup artifact may contain unintended external data; rollback threats if manifest lists such files | F-06; BL-14 BLOCKED; no host test |
| S-11 | `dry_run=True` with traversal manifest | `rollback()` still calls `verify_backup()` first (`312-323`) before checking paths (`349-362`) and before skipping pre-backup/restore; verify performs external reads/hashing | Dry-run is not read-side-effect-free; can still touch arbitrary files through verification; target files are not modified | F-04; dry-run tests only valid manifest (`tests/test_app_backup.py:292-305`; runtime `255-264`) |
| S-12 | Test suite run in ordinary working tree | `test_backup_allows_inside_app_root` calls `create_backup(app_backup.APP_ROOT / "backups")` without patch (`tests/test_app_backup.py:170-178`) | Writes real backup folder into live repo `backups/` (ignored by `.gitignore:29`), polluting workspace and contradicting isolation claim | F-10; test not executed here |
| S-13 | Repository-root backup path is requested (`create_backup(APP_ROOT / "backups")`) | Policy contradictory: code allows APP_ROOT (`159-162`), docstring/header says outside repo (`13-15,145-146`), procedure allows (`112,269`) | Backup artifacts may be accidentally committed/deleted or mixed with live source; inconsistent expectations between reviewers/operators | F-01; test asserts allowed behavior but writes live repo |
| S-14 | AI-on workflow call with AI config enabled | `modules/ai_workflow.py:225` calls undefined `_build_ai_on_items`; if corrected, validation failure at `363` references undefined `failures` | AI-on path raises `NameError`/`UnboundLocalError`; menu 18 feature fails when enabled; recovery of file unsafe without AI-on tests | F-13; only AI-off contract tests; AI-on untested |

**Safety summary:** Rejection-before-target-modification is only partially true. Corrupt JSON, missing backup file, checksum mismatch, DataRoot target, and traversal restore are rejected before target writes by design, but F-02/F-04/F-09 still cause writes/reads before or outside those checks, and F-03/F-05/F-07/F-08 allow or trigger destructive/partial/unstructured failures.

---

## 7. Test Coverage Matrix

**Execution status:** **No tests were executed in this review.** Static method counts are **VERIFIED**: 26 `def test_` methods in `tests/test_app_backup.py` and 12 in `tests/test_rollback_runtime.py` (38 total). Historical 38 PASS / 0 FAIL / 0 ERROR is **REPORTED** by `docs/V1_RELEASE_ACCEPTANCE_CRITERIA.md:101` and `docs/AI_QA_ASSISTANT_PROJECT_CONTROL_BASELINE.md:196`; current live results are **UNKNOWN**. No app/regression/browser/network/DataRoot access occurred.

| Control / requirement | Test evidence (file:line ranges) | Static coverage assessment | Gaps / risk |
|---|---|---|---|
| Backup creates manifest and SHA-256 entries | `tests/test_app_backup.py:89-116,162-168`; runtime `154-192` | Covered for synthetic normal backup | Depends on live `APP_ROOT` in `test_app_backup.py` backup creation tests (no APP_ROOT patch in that class); no manifest schema validation coverage |
| Exclusions (`.venv`, `__pycache__`, `.bak`, `.tmp`, `logs`, `backups`) | `tests/test_app_backup.py:117-136,176-178` | Covered for basic path names | No reparse-point/junction test; `backups/` exclusion test writes live repo |
| Unique backup IDs | `tests/test_app_backup.py:138-143` | Covered | Duplicate-folder rejection branch (`core/app_backup.py:177-178`) not exercised |
| Duplicate backup folder rejection | `tests/test_app_backup.py:145-160` | **Not covered**: creates unrelated `preexisting-id`, never forces generated-ID collision | Misleading test name; branch untested (F-11) |
| Backup location policy (outside repo, DataRoot forbidden) | `tests/test_app_backup.py:170-178`; runtime valid temp DataRoot `117-146` | Partially covered; live repo write; DataRoot create-side rejection absent | Contradictory policy (F-01); mkdir-before-check side effect (F-02); invalid env not tested (F-09) |
| Verify valid/missing manifest/missing file/checksum/corrupt JSON | `tests/test_app_backup.py:196-234`; runtime valid manifest `172-192` | Covered for these cases | Non-dict schema/type errors not covered (F-05); no absolute-path manifest test |
| Verify path traversal safety | `tests/test_app_backup.py:331-360`; runtime `300-328` | Only final rollback rejection (`stage="path_safety_check"`) asserted | Relies on verify reading escape file; no assertion of no outside read (F-04) |
| Rollback normal restore + post-restore checksum | `tests/test_app_backup.py:260-290`; runtime `206-234` | Covered on synthetic/temp targets | No interruption/locked/disk-full/atomic replacement test (F-08) |
| Rollback dry-run no target modification | `tests/test_app_backup.py:292-305`; runtime `255-264` | Covered for valid manifest | Dry-run verify still reads manifest targets; traversal dry-run not tested |
| Pre-rollback backup created | `tests/test_app_backup.py:306-317`; runtime `268-280` | Covered for valid normal state | Missing/traversal `backup_id` and copy failure not tested (F-07) |
| Rollback DataRoot target rejection | `tests/test_app_backup.py:362-374` | Covered with `get_data_root` patched for rollback | No create-side DataRoot rejection/no-mkdir test; no relative/missing env test (F-09) |
| Non-manifest files untouched | runtime `237-250` | Covered | Only synthetic root; no live-repo target guard test (F-03) |
| Rollback target is active repository root rejected | None | **Not covered** | F-03 destructive risk unverified |
| Malformed manifest schema / missing `backup_id` returns structured error | `tests/test_app_backup.py:204-234,319-330` only invalid JSON; runtime `285-295` invalid JSON | Only JSON parse failures covered | Non-dict entries/files, missing `backup_id`, bad types not covered (F-05/F-07) |
| Per-file restore error handling/atomicity | None | **Not covered** | Contradicts procedure line 258 (F-08) |
| Symlink/junction/reparse-point containment | `tests/test_app_backup.py:117-136` excludes names only | **Not covered** | BL-14 blocked; F-06 |
| Test isolation (no live repo writes) | `tests/test_rollback_runtime.py:129-146` patches APP_ROOT/DataRoot; `tests/test_app_backup.py:170-178` does not | Runtime tests well isolated; app_backup test has live repo side effect | F-10; no test asserts repository status unchanged |
| Synthetic rollback “smoke test” | runtime `333-358` | File-restoration check only; explicitly does not import/execute `agent.py` | Not a real application runtime smoke test; production runtime rollback remains unverified |
| AI-off workflow contract | `tests/test_b7_1_ai_off_contract.py` (40 static tests) | AI-off contract tests present; no execution here | AI-on success path broken/untested (F-13); V1-C1.1A gate wiring PARTIAL |
| AI-on workflow path | Search found no AI-on success tests; only `tests/test_b7_1_ai_off_contract.py:185` rejects v1 AI-on schema | **Not covered** | `_build_ai_on_items` undefined and `failures` uninitialized (F-13) |

**Coverage verdict:** The historical suite gives partial functional coverage of happy-path backup/verify/restore on synthetic roots, but it does not cover the most important fail-closed and failure-mode controls identified in Section 5. Passing the current suite would not demonstrate rollback source safety.

---

## 8. Documentation Consistency

| # | Document claim (line) | Source/actual evidence | Consistency | Impact / action |
|---:|---|---|---|---|
| 1 | `docs/APP_ROLLBACK_PROCEDURE.md:12`: `Status DRAFT - dokumentasi hanya, tidak ada implementasi source` | `core/app_backup.py` exists with implementation; `docs/V1_RELEASE_ACCEPTANCE_CRITERIA.md:101` cites procedure as available and V1-C4.3 VERIFIED | **Inconsistent** | Owner should decide documentation status/finalization after remediation; do not silently change official acceptance status |
| 2 | `docs/APP_ROLLBACK_PROCEDURE.md:11,437`: `tests/test_app_backup.py (27 tes)` | Static count is 26; official acceptance `:101` and baseline `:196` say 26 PASS + 12 runtime = 38 | **Inconsistent** | Correct to 26 (or update if tests added); ensure total matches final test count |
| 3 | `core/app_backup.py:13-15,145-146`: backup outside repository / must not be inside APP_ROOT; `docs/APP_ROLLBACK_PROCEDURE.md:112,269`: APP_ROOT allowed; source code `159-162` allows APP_ROOT | Code allows `APP_ROOT/backups`; test asserts allowed; procedure matches code, header/docstring does not | **Contradictory** | F-01: choose one policy, enforce in code, align header/docstring/procedure/tests |
| 4 | `core/app_backup.py:298-299`: target must not be active repository root; `core/app_backup.py:328-347` lacks guard; `docs/APP_ROLLBACK_PROCEDURE.md:430`: target must be APP_ROOT | Code only checks DataRoot; procedure instructs APP_ROOT target; source docstring says not repo root | **Contradictory and unsafe** | F-03: implement guard and fix procedure target guidance |
| 5 | `docs/APP_ROLLBACK_PROCEDURE.md:258`: copy failure records per-file error and continues | `core/app_backup.py:413-422`: no `try/except` around `shutil.copy2`; exception aborts | **Inconsistent** | F-08: implement per-file handling/atomic temp-replace and document exact policy |
| 6 | `docs/APP_ROLLBACK_PROCEDURE.md:100`: DataRoot never touched | `core/app_backup.py:157-173`: `mkdir` executes before DataRoot rejection | **Inconsistent** | F-02: move safety checks before writes; document fail-closed behavior |
| 7 | `docs/APP_ROLLBACK_PROCEDURE.md:99`: no whole-operation atomicity; `:257`: already-restored files remain | Consistent with direct copy design, but procedure also lacks per-file atomicity statement | **Partially consistent** | Explicitly document atomic per-file temp+replace or lack thereof, and pre-backup recovery steps |
| 8 | `docs/APP_ROLLBACK_PROCEDURE.md:112,269` vs `:430`: backup inside APP_ROOT allowed, target must be APP_ROOT | Both are code-permitted except source docstring target guard; operator may restore into live repo per procedure | **Internally contradictory to source header** | Follow F-01/F-03 policy decision |
| 9 | `docs/APP_ROLLBACK_PROCEDURE.md` section numbering jumps from `## 12` (line 277) to `## 14` (line 290) | No `## 13` heading found in heading scan | **Minor inconsistency** | Fix numbering while updating document |
| 10 | `BACKUP_MANIFEST.md` closing line: `Git status unaffected`; `CHECKPOINT_Pre-Recovery_Backup_VERIFIED_20261217.md:7,20,57,62-65,82`: git status unaffected / 227 untracked | Observed 14 stray root duplicates and 242 untracked / 251 total before this report; all 14 duplicates byte-identical | **Inaccurate historical claim** | Record correction; do not edit/delete backup or duplicates without owner approval; future backup verification must check repository status before/after |
| 11 | `core/app_backup.py:1-20` claims no DataRoot touch and portable source-only backup; `core/app_backup.py:196` stores live `app_root` string in manifest | Manifest stores absolute `app_root`; no hardcoded laptop path in source, but manifest is machine-specific; tests use synthetic paths | **Informational** | Consider documenting manifest portability; do not change without approval |
| 12 | `docs/V1_RELEASE_ACCEPTANCE_CRITERIA.md:101` and `docs/AI_QA_ASSISTANT_PROJECT_CONTROL_BASELINE.md:196`: V1-C4.3 VERIFIED (26 + 12 historical PASS; synthetic root limitation) | Historical result **REPORTED**; current review found safety defects and DRAFT procedure; no tests rerun | **Status preserved, evidence qualified** | Do not change official status; report qualification to owner for decision after remediation |

**Documentation verdict:** The rollback procedure is not a reliable standalone operator guide in its current state. It must be reconciled after source/test remediation; official acceptance/baseline documents were not edited and retain their existing statuses.

---

## 9. Project-Wide Dependency Impact

### 9.1 Direct Dependencies and Consumers

| Source/dependency | Consumers and references | Impact of recovery omission/change | Required handling |
|---|---|---|---|
| `core/app_backup.py` | `agent.py:103` top-level import of `create_backup`, `verify_backup`, `rollback`, `list_backups`; menu 17 at `agent.py:132,1986-2141`; tests `tests/test_app_backup.py`, `tests/test_rollback_runtime.py`; procedure references | Omitting this file from a clean checkout breaks `agent.py` import/startup entirely; unsafe code can overwrite repo or mishandle DataRoot; tests partly write live repo | Must be remediated and included as a coherent recovery/staging unit with its tests/docs after owner approval |
| `modules/ai_workflow.py` | `agent.py:2173,2205` lazy import for menu 18; `tests/test_b7_1_ai_off_contract.py` (untracked, 40 tests); uses `core.ai_provider.AIConfig/create_provider/AIProviderUnavailable`, `core.evidence_manager`, `core.findings`, `AIFindingExplainer`; related V1-C1.1A gate modules `modules/ai_integration.py` (tracked clean), `tests/test_evidence_validation_gate.py` (tracked clean) | AI-on path statically fails (`_build_ai_on_items` undefined; `failures` uninitialized); AI-off may work statically but bypasses production evidence-gate wiring (V1-C1.1A PARTIAL); omission from staging makes menu 18 unavailable on clean checkout | Fix or explicitly exclude from staging candidate under separate B7/V1-C1.1A owner checkpoint; keep `V1-C1.1A PARTIAL` |
| `core/data_paths.py` | `core/app_backup.py:163-173,328-347` local imports; module-level `DATA_ROOT = get_data_root()` at `102`; many app modules | `get_data_root()` semantics directly control backup/rollback DataRoot guard; module import fails closed if env missing; relative path raises ValueError | Do not alter for C4.3 unless owner approves; make app_backup handle its exceptions fail-closed |
| `tests/test_app_backup.py` | Self-contained unittest; imports `core.app_backup`; expected recovery test evidence | Live-repo write and coverage gaps weaken release evidence; changing count affects procedure/acceptance references | Rewrite isolation and add regression tests; update procedure counts |
| `tests/test_rollback_runtime.py` | Imports `core.app_backup`; uses synthetic app/DataRoot/target; `unittest.mock` patch `core.app_backup.APP_ROOT` and env `AI_QA_DATA_DIR` | Safer isolation; no app runtime import; may need updates when target-root guard rejects only APP_ROOT (synthetic targets under temp remain valid) | Keep synthetic isolation; extend for failure modes |
| `docs/APP_ROLLBACK_PROCEDURE.md` | Referenced by acceptance `docs/V1_RELEASE_ACCEPTANCE_CRITERIA.md:101`, baseline `:196`, and operator workflow | Misleads operator on target/backup location and error handling; DRAFT status conflicts with evidence citation | Update after code fixes; owner decision on final status |
| 9 tracked modified files in backup | `core/ai_provider.py`, `core/document_manager.py`, `core/docx_renderer.py`, `modules/ai_user_guide_generator.py`, `modules/documentation_generator.py`, `tests/test_demo_output_quality.py`, `tests/test_document_manager.py`, `tests/test_documentation_generator.py`, `tests/test_playground_server_backlog.py` | Not part of five recovery files; all 9 backup hashes match; `agent.py` imports `core.docx_renderer` at line 102; selective recovery must not accidentally stage these unrelated modifications | Preserve as-is; do not stage with C4.3 recovery absent explicit owner instruction/provenance plan |
| 14 stray root duplicates | Repository root leaf files listed in Section 3.2; all untracked and byte-identical to source/backup | Pollute `git status`, create ambiguity about authoritative copies, may be accidentally staged; backup manifest's "Git status unaffected" is false | Do not delete/modify without explicit owner instruction; owner decides cleanup after review |
| Protected OFFICE-10 files | `core/document_viewer.py`, `tests/test_b2_5_document_viewer_path_safety.py` | Not touched in this review; unrelated to rollback source safety except no change allowed | Preserved unchanged; verify status in final check |
| External data / clean-checkout environment | DataRoot `%AI_QA_DATA_DIR%`; BL-09 fresh-clone blocked; no DataRoot access this session | Clean checkout lacks all five recovery files; `app_backup.py` top-level import blocks agent startup; AI workflow missing; no user data should be touched by app backup/rollback | Verify clean-checkout behavior only in owner-approved isolated environment; never use live DataRoot for tests |

### 9.2 Dependency and Portability Observations

- No new third-party dependencies are introduced by `core/app_backup.py` or the tests; the implementation uses standard library modules (`hashlib`, `json`, `shutil`, `subprocess`, `datetime`, `pathlib`, `typing`) plus local `core.data_paths` import.
- `core/app_backup.py` uses `Path(__file__).resolve().parent.parent` for `APP_ROOT` (line 33), so it avoids hardcoded laptop paths; manifest records `app_root` as an absolute runtime path (`line 196`), which is machine-specific but does not affect hash verification.
- The five recovery files are untracked and have no Git history; therefore HEAD/origin consistency (`V1-C4.1 VERIFIED` historically) does not cover their source, and any clean checkout (`BL-09`) lacks them. This is a recovery/governance dependency, not a reason to alter official V1 statuses in this report.

---

## 10. File-by-File Recovery Verdict

### 10.1 Five Recovery Files

Allowed verdict values: **READY FOR SELECTIVE STAGING** / **READY AFTER REMEDIATION** / **NOT READY** / **UNKNOWN**.

| File | SHA-256 (source == backup) | Verdict | Rationale | Required action before staging |
|---|---|---|---|---|
| `core/app_backup.py` | `2E1F77AA3C41D0A81FF8EE38A12D0365F6A71A763A0F781EBC530F2CABC94ED5` | **NOT READY** | F-01 contradictory backup-location policy; F-02 mkdir before DataRoot guard; F-03 missing repository-root rollback guard; F-04 verification reads traversal paths; F-05 incomplete manifest validation; F-06 reparse points; F-07 unsafe pre-backup path/errors; F-08 non-atomic direct copy/no per-file errors; F-09 inconsistent DataRoot exceptions | Implement P0 remediation R1-R4; add tests; align docstrings; rerun approved tests; re-verify hashes |
| `modules/ai_workflow.py` | `AC929616655D818067056C327E94810B02862BDBC2FAA320178C2E26262B8CBC` | **NOT READY** | F-13 undefined `_build_ai_on_items` at line `225`; uninitialized `failures` at line `363`; direct `AIFindingExplainer` use and V1-C1.1A PARTIAL production integration | Fix AI-on path and evidence-gate decision or exclude from staging; add mocked-provider AI-on tests; do not overstate V1-C1.1A |
| `tests/test_app_backup.py` | `E0CB2C6093DAD824111375061EABBD06D541C22E18B19F55A0C26D2316B1F133` | **NOT READY** | F-10 live repository write in `test_backup_allows_inside_app_root`; F-11 duplicate-rejection branch not exercised; missing coverage for P0 safety controls | Patch `APP_ROOT` to temp synthetic root; remove live-repo side effect; add regression tests for R1-R4; keep 26 or update docs accordingly |
| `tests/test_rollback_runtime.py` | `86869119798EF2EB027CFBAD5663884223EBA0F246EDF60081B72736A10B529C` | **READY AFTER REMEDIATION** | Synthetic-root isolation is good (`APP_ROOT` patched lines `129-134`, temp DataRoot `136-146`), but coverage lacks repository-root guard, traverse/no-read check, malformed manifest, failure injection, and AI/runtime smoke (explicitly file-restore only `333-358`) | Extend tests for R2/R3/R4/R5; retain synthetic-only isolation |
| `docs/APP_ROLLBACK_PROCEDURE.md` | `45600E206611BC669F84FDFB710E4652D798F8A6136FDA1CB1EBD98D8CE1B4A8` | **READY AFTER REMEDIATION** | F-12: DRAFT status, 27 vs actual 26 test count, APP_ROOT/repository-root target contradiction, inaccurate per-file error/DataRoot claims, missing section 13 | Finalize/update procedure after code/tests: correct counts, policies, error/atomicity semantics, target guidance; owner decision on document status |

**Selective staging recommendation:** **Do not stage any of the five recovery files yet.** None is **READY FOR SELECTIVE STAGING**. `tests/test_rollback_runtime.py` and `docs/APP_ROLLBACK_PROCEDURE.md` are candidates only after remediation; `core/app_backup.py`, `tests/test_app_backup.py`, and `modules/ai_workflow.py` are **NOT READY**.

### 10.2 Adjacent Backup Files (Not Recovery Targets)

| Files | Backup hash match | Verdict / status |
|---|---|---|
| `core/ai_provider.py`, `core/document_manager.py`, `core/docx_renderer.py`, `modules/ai_user_guide_generator.py`, `modules/documentation_generator.py`, `tests/test_demo_output_quality.py`, `tests/test_document_manager.py`, `tests/test_documentation_generator.py`, `tests/test_playground_server_backlog.py` | All 9 match source/backup SHA-256 (Section 3.1) | **UNKNOWN** content verdict for C4.3 recovery (out of recovery scope / not audited for staging); pre-existing tracked modified files, preserved unchanged; do not stage as part of C4.3 without separate owner approval |

---

## 11. C4.3 Acceptance Evidence Assessment

### 11.1 Official Acceptance Record (REPORTED, preserved)

`docs/V1_RELEASE_ACCEPTANCE_CRITERIA.md:101` records:

- **V1-C4.3: VERIFIED** — application backup/rollback verified via `core/app_backup.py` + `tests/test_app_backup.py` (26 test PASS) + `tests/test_rollback_runtime.py` (12 test PASS), total historical 38 PASS, 0 FAIL, 0 ERROR; manifest + SHA-256, checksum after restore, dry-run support, DataRoot untouched; rollback procedure available at `docs/APP_ROLLBACK_PROCEDURE.md`; tests use synthetic application root and temporary DataRoot; isolation of APP_ROOT and `AI_QA_DATA_DIR` verified; limitation: synthetic root, not production runtime; production runtime rollback, application downgrade, and DataRoot backup/restore are not explicit V1-C4.3 requirements per Section 3.4 wording.

`docs/AI_QA_ASSISTANT_PROJECT_CONTROL_BASELINE.md:194-199` repeats: V1-C4.1 VERIFIED, V1-C4.2 VERIFIED, V1-C4.3 VERIFIED (26 + 12 historical PASS; synthetic root limitation), V1-C4.4 VERIFIED execution with historical regression quality NOT CLEAN, V1-C4 overall VERIFIED. No status is changed by this report.

### 11.2 Evidence Assessment Against Current Source State

| Evidence dimension | Current assessment | Label |
|---|---|---|
| Five recovery files exist and match backup hashes | All five hashes verified equal to `BACKUP_MANIFEST.md` rows 1-5 and current source | VERIFIED |
| Five recovery files are tracked/committed source | None tracked; zero Git history (`git ls-files` empty; `git log --all` empty) | VERIFIED |
| Static test method count | 26 in `tests/test_app_backup.py`, 12 in `tests/test_rollback_runtime.py`, total 38 | VERIFIED |
| Historical 38 PASS results | Recorded in acceptance/baseline, not re-executed in this review | REPORTED |
| Current live test results (38 tests or any test) | Not executed; no app/rollback run; outcome unavailable | UNKNOWN |
| Rollback implementation covers safety invariants | No: F-01 through F-09 static defects include fail-open/ordering/guard/schema/exception gaps | VERIFIED static facts; effects INFERRED |
| Test suite isolation | Partially: runtime tests isolate; `tests/test_app_backup.py` writes live repo in one test | VERIFIED static fact; runtime side effect INFERRED |
| Procedure document available and final | File exists with substantive content, but marked DRAFT and contains contradictions/test-count error | VERIFIED |
| Historical synthetic-root limitation | Retained; not production runtime; smoke test is file-restoration only | REPORTED / VERIFIED source |
| Backup integrity and repository cleanliness claim | Backup hashes intact; manifest/prior report "git status unaffected" claim inaccurate due 14 stray duplicates | VERIFIED |
| V1-C1.1A status dependency | V1-C1.1A PARTIAL, production workflow wiring not established; `modules/ai_workflow.py` uses direct explainer; AI-on statically broken | REPORTED + VERIFIED source facts |

### 11.3 Acceptance Conclusion

The existing historical acceptance evidence is **qualified, not invalidated or upgraded**, by this review:

- It supports that a normal-path synthetic-root backup/verify/restore suite existed and was historically reported passing; it does not demonstrate fail-closed behavior for the defects in Section 5.
- The procedure document cited as evidence is still DRAFT and inaccurate in several safety-relevant statements.
- This review cannot and does not change **V1-C4 VERIFIED**, **V1-C4.4 VERIFIED**, historical regression **NOT CLEAN**, **V1-C1.1A PARTIAL**, **V1-C3.4 NOT VERIFIED/BLOCKED**, or **V1 NOT READY**. It records that the C4.3 recovery package is **NOT READY** for selective staging and that the owner must decide remediation/evidence follow-up.

---

## 12. Roadmap and Backlog Impact

All official statuses below are **preserved unchanged** per project rules; this section maps audit findings to existing B0–B8, BL-01–BL-17, and V1 acceptance criteria without creating a parallel roadmap.

### 12.1 B0–B8 Roadmap Impact

| Phase | Official baseline position (reference) | Impact of C4.3 findings | Status change |
|---|---|---|---|
| B0 Baseline dan audit | `SELESAI` (`baseline:118`) | None; this review is a read-only checkpoint within existing governance | **No change** |
| B1 Security hardening dan behavioral verification | `IMPLEMENTED` (`baseline:119`) | F-01/F-03/F-04/F-05/F-07/F-08 path/restore safety defects affect rollback security posture; tests have gaps | **No change** |
| B2 Client isolation dan data management | `IMPLEMENTED` (`baseline:120`) | F-02/F-09 DataRoot guard ordering/fail-open risk touches APP_ROOT/DataRoot boundary | **No change** |
| B3 Logger isolation dan sensitive data protection | `IMPLEMENTED` (`baseline:121`) | No direct logger/code dependency; backup errors not logged separately | **No change** |
| B4 Path safety, evidence integrity, dan test isolation | `VERIFIED WITH LIMITATION` (`baseline:122`) | Directly relevant: F-01-F-10 are path safety/test isolation defects; F-10 live-repo test write contradicts isolation intent | **No change**; remediation required before recovery staging |
| B5 Scanner dan Playwright reliability | `VERIFIED` with full-suite gap (`baseline:123`) | No direct functional dependency; F-14 startup coupling if `core/app_backup.py` absent | **No change** |
| B6 End-to-end workflow dan document generation | `VERIFIED` (`baseline:124`) | No direct C4.3 recovery functional impact; nine adjacent tracked files are outside recovery scope | **No change** |
| B7 AI integration dan portability | `VERIFIED (implementasi)` (`baseline:125`) | F-13: `modules/ai_workflow.py` AI-on statically broken; V1-C1.1A production wiring remains PARTIAL; menu 18 dependency | **No change**; ai_workflow recovery NOT READY |
| B8 Full regression, release readiness, final verification | `COMPLETE (verifikasi)` with historical 977 tests, 972 PASS, 1 FAIL, 2 ERROR, 2 SKIP, exit 1 (`baseline:126`) | Historical regression NOT CLEAN (REPORTED); historical 38 C4.3 PASS REPORTED; this review ran zero tests; recovery requires owner-approved rerun and reconciled evidence | **No change**; release remains NOT READY |

### 12.2 BL-01–BL-17 Backlog Impact

| ID | Backlog item (short) | Direct relevance to this review | Impact / status |
|---|---|---|---|
| BL-01 | Playground request backlog / ECONNREFUSED hardening | None | No change |
| BL-02 | Manual browser session security verification | None | No change |
| BL-03 | Client data isolation (`client_id`) | Indirect: F-02/F-09 DataRoot boundary outside client roots | No change; client isolation evidence not revalidated |
| BL-04 | Website User Guide content improvement | None | No change |
| BL-05 | CMS UAT/User Guide completion (U6) | None | No change (deferred per baseline) |
| BL-06 | Evaluasi/integrasi modul AI library-only | Direct: F-13 `modules/ai_workflow.py` AI-on failure and direct `AIFindingExplainer` use; V1-C1.1A PARTIAL | No change; recovery needs owner decision/fix |
| BL-07 | Perbaikan path `ASUS` hardcoded | None observed in `core/app_backup.py`; `APP_ROOT` derived from `__file__`; manifest stores runtime path | No change |
| BL-08 | Sinkronisasi dokumentasi vs source (roadmap) | Direct: F-12 procedure DRAFT, 27 vs 26 test count, source/docstring/procedure contradictions, inaccurate backup status claim | No change (`OPEN`); remediation includes doc sync |
| BL-09 | Verifikasi fresh-clone / perangkat kedua | Direct: five recovery files untracked/no history; `agent.py:103` top-level import breaks clean checkout if omitted; BL-09 remains blocked | No change (`BLOCKED`); no fresh clone attempted |
| BL-10 | Housekeeping `.gitignore` dan format file | Direct: `.gitignore:29` ignores `/backups/`, hiding live-repo test writes; 14 stray root duplicates remain untracked | No change (`OPEN`); cleanup requires owner instruction |
| BL-11 | Revalidasi hasil runtime yang sebelumnya REPORTED | Direct: historical 38 PASS is REPORTED; zero tests executed in this review; current result UNKNOWN | No change (`OPEN`); rerun requires explicit approval |
| BL-12 | Bukti Checkpoint 11F tidak ditemukan | None | No change |
| BL-13 | Verifikasi skenario nyata (login, gambar rusak, redirect eksternal) | None directly; V1-C3.4 remains blocked | No change (`BLOCKED`) |
| BL-14 | Uji symlink containment pada host yang mendukung | Direct: F-06 code only checks `is_symlink()`, not Windows junction/reparse points; no host test | No change (`BLOCKED`); host/privilege limitation remains |
| BL-15 | Demo E2E ulang di Playground setelah hardening | None | No change |
| BL-16 | Selaraskan fixture server test lain dengan `PlaygroundServer` | None | No change |
| BL-17 | Kecualikan `<img>` tanpa `src` dari hitungan `unverified` | None | No change |

### 12.3 V1 Acceptance Criteria Impact

| Criterion | Official status (reference) | C4.3 audit relationship | Status change |
|---|---|---|---|
| V1-C1 AI Analysis / V1-C1.1A | V1-C1 `NOT VERIFIED`; V1-C1.1A `PARTIAL` (`acceptance:220`; `final hardening:25,269,323`; `office-home sync:157,238-239,323,485`) | F-13 AI-on static defects and direct explainer use reinforce why V1-C1.1A remains PARTIAL; AI-off path statically checked only | **No change** |
| V1-C1.2 / V1-C1.3 | `VERIFIED` (`baseline:161-162`) | AI-off deterministic path appears intact statically; no fresh execution; no fabricated findings change | **No change** |
| V1-C2 (C2.1-C2.6) | `VERIFIED` (`acceptance:221`; baseline `170-175`) | No direct C4.3 defect; F-14 clean-checkout dependency if `core/app_backup.py` missing | **No change** |
| V1-C3.1 | `VERIFIED` with production limitation (`acceptance:80,222`) | Indirect F-02/F-09 DataRoot boundary could affect data separation if rollback run against DataRoot; not client-isolation runtime revalidation | **No change** |
| V1-C3.4 | `NOT VERIFIED` / `BL-13 BLOCKED` (`acceptance:83`; `baseline:186`) | No new real-client evidence in this review | **No change** |
| V1-C4.1 | `VERIFIED` (`acceptance:99`; baseline `194`) | HEAD == origin/master verified; untracked five recovery files are outside Git consistency coverage | **No change** |
| V1-C4.2 | `VERIFIED` (`acceptance:100`; baseline `195`) | 14/14 backup hashes match; manifest “Git status unaffected” claim inaccurate due stray duplicates | **No change** |
| V1-C4.3 | `VERIFIED` historical (`acceptance:101`; baseline `196`) | Static safety findings F-01–F-12; procedure DRAFT/inaccurate; 38 historical PASS REPORTED only; recovery package NOT READY | **No change to official status**; evidence qualification recorded |
| V1-C4.4 | `VERIFIED (eksekusi)`; quality `NOT CLEAN` (`acceptance:102`; baseline `197`) | Historical 977 tests / 972 PASS / 1 FAIL / 2 ERROR / 2 SKIP / exit 1 REPORTED; no tests executed here | **No change** |
| **V1 overall** | **NOT READY / NOT VERIFIED** (`acceptance:225-233`; baseline `203`) | This review preserves NOT READY; no release-readiness claim is made | **No change** |

---

## 13. Prioritized Remediation Plan

The plan is **not executed** in this review; all source/test/doc changes require explicit owner approval. Priorities reflect safety impact and staging dependency.

### P0 — Blockers Before Any Selective Staging/Recovery

| ID | Finding(s) | Required remediation | Minimum verification before staging |
|---|---|---|---|
| R1 | F-01, F-02, F-09 | Owner decides backup-location policy (recommended: backups outside APP_ROOT/repository per module header). Validate resolved `backup_root` against DataRoot and chosen policy **before** any `mkdir`; handle missing/relative/inside-APP_ROOT `AI_QA_DATA_DIR` and import failures fail-closed rather than skipping or leaking `ValueError`; align header/docstring/procedure | Unit tests: backup path inside DataRoot with nonexistent nested dir raises `AppBackupSafetyError` and leaves no directory; APP_ROOT policy rejection/allowed behavior in temp synthetic root; missing/relative/inside-APP_ROOT env returns structured/defined failure; no live repo writes |
| R2 | F-03 | Implement documented active-repository-root guard in `rollback()`: reject `target_root` equal to or under active `APP_ROOT`/repository root (unless separately approved explicit override strictly for synthetic tests); return structured `stage="safety_check"` error; align procedure target guidance | Test calling rollback with APP_ROOT (and temp patched APP_ROOT) rejects without creating `.pre-rollback-*` or modifying target; existing synthetic target tests still pass |
| R3 | F-04, F-05, F-07 | Validate manifest schema and `backup_id` completely before any filesystem access; allow only relative normalized filenames contained under resolved `backup_dir`; reject absolute/drive/UNC/`..` in `verify_backup()` before `is_file`/`_sha256_file`; use validated safe pre-backup directory name under target; wrap pre-backup creation/copy errors into structured `stage="pre_backup"` failure and handle partial state | Tests: malformed JSON types/non-dict entries/missing or traversal `backup_id`; `verify_backup()` rejects traversal without reading outside (sentinel/patched path); dry-run traversal does not read outside; pre-backup failure returns structured error without uncaught exception |
| R4 | F-08 (and F-07 interaction) | Replace direct in-place `shutil.copy2` restore with per-file temp copy in destination directory, checksum verification of temp, `os.replace()` atomic swap, cleanup on failure; catch `OSError`/`shutil.Error` and return/record per-file errors per documented policy; preserve pre-rollback recovery directory; update procedure | Tests: locked/read-only destination, simulated disk/copy failure, interruption/checksum failure; verify no truncated target, no leftover temp, structured errors, available pre-rollback; failing file behavior matches documented continue/stop policy |
| R5 | F-06, F-10, F-11 | Replace live-repo `test_backup_allows_inside_app_root` with patched synthetic-root test; force duplicate-folder rejection branch deterministically; add regression tests for R1-R4; add Windows junction/reparse-point tests where host permits or explicitly record BL-14 host limitation | Test run must leave repository status/files unchanged (verify before/after hashes/status); all new tests pass; static test count updated consistently; no live DataRoot access |
| R6 | F-13, F-14 | Before recovery of `modules/ai_workflow.py`: fix AI-on path (`_build_ai_on_items` definition/call alignment, initialize/handle `failures`), add mocked-provider AI-on tests preserving default AI-off guarantee, and resolve V1-C1.1A production evidence-gate wiring with owner; alternatively exclude `modules/ai_workflow.py` from C4.3 staging and track it separately. Verify clean-checkout import dependencies in isolated copy | AI-off and AI-on tests pass with no network/live provider; V1-C1.1A status remains PARTIAL until required evidence exists; clean temp copy import check documented; owner approve exact file set |

### P1 — Documentation and Repository Side-Effect Reconciliation

| ID | Finding(s) | Required remediation | Verification |
|---|---|---|---|
| R7 | F-12, plus F-02/F-03/F-08/F-09 documentation claims | Update `docs/APP_ROLLBACK_PROCEDURE.md`: remove/finalize DRAFT status per owner decision, correct 27→26 test count or final count, state single backup-location and target-root policy, accurate DataRoot fail-closed behavior, per-file atomic/error semantics, fix section 13 numbering; align source docstrings. Do not change official acceptance/baseline statuses without separate owner instruction | Document review against final source lines; no contradictions in citation table; owner approval recorded |
| R8 | Backup manifest/prior report accuracy; 14 stray root duplicates | Do not modify the verified backup directory or delete the 14 stray duplicates without explicit owner approval. Record correction in future report; owner decides cleanup/staging exclusion. Future backup verification must compare porcelain before/after and report actual counts/labels | Owner instruction for any cleanup; backup remains 14/14 hash-matched; final `git status` accurately reported; no duplicate accidentally staged |

### P2 — Verification and Staging Decision

| ID | Finding(s) | Required remediation | Verification |
|---|---|---|---|
| R9 | All | After owner-approved remediation, run targeted tests with explicit authorization using synthetic roots and temporary DataRoot only (no live DataRoot, no production data); re-verify all backup/source hashes; confirm repository status and protected OFFICE-10 untouched; record actual command/output/exit code; prepare selective-staging proposal only if all P0 gates pass | Actual current test counts/results recorded with `VERIFIED` labels; no live repo side effects; official acceptance statuses unchanged; explicit owner approval before `git add`/commit/push |

### Remediation Exit Criteria

1. R1–R6 are implemented and verified by execution with actual recorded results (not REPORTED historical claims).
2. No test writes to the live repository or live DataRoot; repository status before/after confirms isolation.
3. `core/app_backup.py`, `tests/test_app_backup.py`, `tests/test_rollback_runtime.py`, and `docs/APP_ROLLBACK_PROCEDURE.md` are internally consistent; `modules/ai_workflow.py` is either fixed/verified or explicitly excluded from staging.
4. Backup remains intact (14/14 hashes match); the 14 stray root duplicates are untouched unless explicitly approved for cleanup; no deletion without instruction.
5. Owner reviews the evidence and gives explicit selective-staging authorization. Until then, no staging, commit, or push occurs.

---

## 14. Recommended Next Checkpoint

**Recommended next checkpoint:** **C4.3 Rollback Source Remediation and Verification** — an owner-approved remediation checkpoint within the existing B4/B8/V1-C4 scope, not a new parallel roadmap phase and not another read-only audit loop.

**Required owner decisions before work starts:**

1. **Backup-location policy (F-01/F-02/F-09):** confirm whether backups must be outside `APP_ROOT`/repository (recommended, matching module header) or whether `APP_ROOT/backups` is intentionally allowed and documented as such. Confirm DataRoot check must be fail-closed before any directory creation.
2. **Rollback target policy (F-03):** confirm rejecting active `APP_ROOT`/repository root in `rollback()` and correcting procedure line 430 accordingly.
3. **`modules/ai_workflow.py` scope (F-13/F-14):** decide whether to fix AI-on/V1-C1.1A wiring in this recovery set or exclude `modules/ai_workflow.py` from C4.3 selective staging and handle it in a separate B7/AI-workflow checkpoint.
4. **Explicit permissions:** approve file edits for remediation, approve running targeted tests (synthetic temporary roots only, no live DataRoot), and provide separate instruction for the 14 stray root duplicates (preserve by default). Explicit approval is still required before any Git staging/commit/push.
5. **Official status handling:** instruct whether any official acceptance/baseline update is desired after remediation evidence; this review changes none.

**Exit deliverable for the next checkpoint:** updated source/tests/docs with actual executed test results (VERIFIED), unchanged backup hash evidence, clean repository-side-effect check, owner decision record, and an updated per-file verdict table that can move qualifying files to **READY FOR SELECTIVE STAGING** only after all P0 gates pass.

---

## 15. Files Changed

| Path | Change | Label / note |
|---|---|---|
| `docs/AI_QA_ASSISTANT_CHECKPOINT_C4_3_ROLLBACK_SOURCE_SAFETY_REVIEW_20261217.md` | **Created** (the only write of this review) | VERIFIED; new untracked report file |
| `core/app_backup.py` | Not modified | VERIFIED hash unchanged; untracked |
| `modules/ai_workflow.py` | Not modified | VERIFIED hash unchanged; untracked |
| `tests/test_app_backup.py` | Not modified | VERIFIED hash unchanged; untracked |
| `tests/test_rollback_runtime.py` | Not modified | VERIFIED hash unchanged; untracked |
| `docs/APP_ROLLBACK_PROCEDURE.md` | Not modified | VERIFIED hash unchanged; untracked |
| Nine adjacent tracked modified files in backup | Not modified by this review | Preserved; pre-existing modifications remain |
| `core/data_paths.py`, `agent.py`, official acceptance/baseline/backlog/protocol docs | Not modified | Read-only inspection |
| Protected OFFICE-10 files (`core/document_viewer.py`, `tests/test_b2_5_document_viewer_path_safety.py`) | Not modified | Preserved |
| External backup `C:\Users\rbz-01-pc\AI_QA_Assistant_Recovery_Backups\pre_recovery_20261217_094101\` | Not modified | 14/14 hashes match; manifest and files unchanged |
| 14 stray untracked duplicate files at repository root | Pre-existing from checkpoint-2 backup copy side effect; **not created/modified/deleted by this review** | Must not be deleted or modified without explicit owner instruction |
| Git index / commits / remotes | No staging, commit, push, pull, or fetch | VERIFIED; 0 staged |

No tests, source code, test files, configuration, official documentation, DataRoot content, or backups were modified. The only new file is this report.

---

## 16. Tests Executed

| Item | Result | Label / evidence |
|---|---|---|
| Application execution (`python agent.py` etc.) | **Not executed** | VERIFIED none |
| Regression test suite / targeted rollback tests | **Not executed** | VERIFIED none; current live results `UNKNOWN` |
| Static test method count `tests/test_app_backup.py` | 26 `def test_` | VERIFIED via read-only search |
| Static test method count `tests/test_rollback_runtime.py` | 12 `def test_` | VERIFIED via read-only search |
| Static total test methods in C4.3 files | 38 | VERIFIED (26 + 12) |
| Historical 38 PASS / 0 FAIL / 0 ERROR | **REPORTED only** | `docs/V1_RELEASE_ACCEPTANCE_CRITERIA.md:101`; `docs/AI_QA_ASSISTANT_PROJECT_CONTROL_BASELINE.md:196`; not re-executed here |
| AI-off contract test inventory | 40 static `def test_` in `tests/test_b7_1_ai_off_contract.py`; not executed | VERIFIED count; current results `UNKNOWN` |
| Rollback/rollback dry-run execution | **Not executed** | VERIFIED none |
| Browser/network/Playwright/DataRoot access | **Not executed / not accessed** | VERIFIED none |
| Dependency installation | **None performed** | VERIFIED none |

**Tests-section verdict:** No test pass/fail claim is made for this review. Every test statement is either a static count (`VERIFIED`) or a historical result (`REPORTED`); live test behavior remains `UNKNOWN`.

---

## 17. Backup Status

| Aspect | Status | Label |
|---|---|---|
| Backup path | `C:\Users\rbz-01-pc\AI_QA_Assistant_Recovery_Backups\pre_recovery_20261217_094101\` | VERIFIED |
| Location separation | Outside repository and outside DataRoot | VERIFIED |
| File count | 14 files + `BACKUP_MANIFEST.md` (manifest has 14-row table) | VERIFIED |
| Source/backup SHA-256 match | 14/14 match; `ALL_MATCH=True`; all sizes match | VERIFIED |
| Backup integrity | Intact; no backup files modified or deleted | VERIFIED |
| Backup contents coverage | 5 recovery files + 9 pre-existing tracked modified files | VERIFIED |
| Manifest accuracy claim | Closing line `Git status unaffected` is **inaccurate**; 14 stray untracked root duplicates exist and are byte-identical to source/backup | VERIFIED |
| Prior report accuracy | `CHECKPOINT_Pre-Recovery_Backup_VERIFIED_20261217.md` “git status is completely unaffected” and 227-untracked claims are **inaccurate** vs current observed state | VERIFIED |
| 14 stray root duplicates | Present, untracked, unmodified, undeleted; list in Section 3.2; deletion requires explicit owner instruction | VERIFIED |
| Git state before report write | Branch `master`; `HEAD` == `origin/master` `7db3e0f1d17ebf47526424e3645aec225a7d64a9`; 9 modified tracked; 242 untracked; 0 staged; 251 total porcelain entries | VERIFIED |
| Git state after report write (closing verification) | Branch `master`; `HEAD` == `origin/master` `7db3e0f1d17ebf47526424e3645aec225a7d64a9`; 9 modified tracked; 243 untracked (242 + this report); 0 staged; 252 total porcelain entries | VERIFIED at closing check |
| Commit/push status | No commit, no push, no fetch/pull; five recovery files remain untracked with zero Git history | VERIFIED |

**Backup status verdict:** The backup is **intact and usable as a recovery reference** (`VERIFIED`), but the repository working tree is **not clean** due to the pre-existing 14 root duplicates, and the manifest/prior-report cleanliness statement must be corrected in future records without altering the verified backup. Backup integrity does not mitigate the source safety findings in Section 5.

---

## 18. Final Verdict

| Dimension | Verdict | Basis |
|---|---|---|
| Read-only C4.3 rollback source safety review completion | **PASS** | All requested scope inspected read-only; 18 sections documented; no forbidden action performed |
| Backup integrity | **VERIFIED** | 14/14 backup/source SHA-256 and sizes match; backup outside repository/DataRoot and unchanged |
| Five recovery files as a selective-staging candidate | **NOT READY** | Critical/high static safety findings and failed control coverage; see per-file verdicts |
| `core/app_backup.py` | **NOT READY** | F-01–F-09, F-14 |
| `tests/test_app_backup.py` | **NOT READY** | F-10, F-11 |
| `tests/test_rollback_runtime.py` | **READY AFTER REMEDIATION** | Good synthetic isolation; missing safety-regression coverage |
| `docs/APP_ROLLBACK_PROCEDURE.md` | **READY AFTER REMEDIATION** | F-12 DRAFT/inconsistencies must be reconciled |
| `modules/ai_workflow.py` | **NOT READY** | F-13 AI-on static failure; V1-C1.1A PARTIAL |
| Live test execution result in this session | **UNKNOWN** | No tests executed; historical 38 PASS is only `REPORTED` |
| Official V1 acceptance statuses | **UNCHANGED** | V1-C4 VERIFIED, V1-C4.4 VERIFIED with historical regression NOT CLEAN, V1-C1.1A PARTIAL, V1-C3.4 NOT VERIFIED/BLOCKED, V1 NOT READY |
| Git / commit / push | **No changes staged/committed/pushed** | 0 staged; only this report added as untracked; recovery files remain untracked/no history |

**Final statement:** The read-only C4.3 rollback source safety review is complete and stops here for Project Delivery Lead/owner review. Do not stage, commit, push, remediate, delete the 14 stray duplicates, or rerun tests without explicit owner instruction. Recommended next step is the owner-approved **C4.3 Rollback Source Remediation and Verification** checkpoint (Section 14), addressing Section 13 P0 findings before any selective staging decision.

