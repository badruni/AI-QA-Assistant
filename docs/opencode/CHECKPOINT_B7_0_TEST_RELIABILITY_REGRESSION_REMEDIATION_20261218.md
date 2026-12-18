# Checkpoint B7.0 — Test Reliability & Regression Remediation

| Field | Value |
|---|---|
| Date | 2026-12-18 (Asia/Jakarta) |
| Checkpoint | B7.0 — TEST RELIABILITY & REGRESSION REMEDIATION |
| Status | **VERIFIED** |
| Repository | `C:\Users\rbz-01-pc\Projects\AI-QA-Assistant` |
| Branch / HEAD | `master` / `7db3e0f` (baseline at task start; no commits made) |
| Official test interpreter | `.\.venv-scanner\Scripts\python.exe` (Python 3.14.10) via `tools/run_tests_isolated.py` |
| Report path | `docs/opencode/CHECKPOINT_B7_0_TEST_RELIABILITY_REGRESSION_REMEDIATION_20261218.md` |
| Files changed | 8 test files (see Section 8). No production, tool, config, or DataRoot files changed. |
| Git actions | None (no `git add` / commit / push / merge / rebase / reset) |

---

## 1. Executive Summary

Checkpoint B7.0 reproduced and remediated two distinct test-reliability defects:

1. **5 failing `FindingExplanationFallbackTests`** in `tests/test_b7_0_prerequisite_repair.py`. Root cause: the tests exercised `explain_findings()` with findings that referenced unregistered evidence (`EV-001`) and no `evidence_map`, so the **Evidence Validation Gate** (correctly) blocked the AI path; additionally the test stub did not implement the explainer's full contract and one assertion expected the pre-B7.0 6-key return shape instead of the current 7-key shape. Remediated by building fixtures that register **real evidence** through `register_evidence()` and by asserting the gate's blocking behavior explicitly — the production gate was **not weakened**.
2. **5 batch-only `TestIsolatedRunner` failures** (passing alone, failing when other modules run first). Root cause: six test modules leaked `AI_QA_DATA_DIR` (pointing at deleted temp directories) into later modules in the same process, plus string-prefix path assertions that were brittle against Windows 8.3 aliases and prefix false-positives. Remediated by restoring the variable at every mutation site and by replacing prefix checks with component-wise containment plus a dedicated leak-diagnostic test.

All verification stages pass with exit code 0: B7.0 module (24 tests), isolated runner (8), minimal failing pair (19), 14-module targeted batch (277), and the **full suite (1230 tests, OK, 12 skipped, exit 0)**.

---

## 2. Objectives & Scope

- Reproduce the 5 B7.0 `FindingExplanationFallbackTests` failures and the 5 `TestIsolatedRunner` batch-only failures exactly as reported (baseline: 272 tests, 10 failures, 5 skipped, exit 1 on the 14-module batch).
- Prove root cause before touching any shared infrastructure (`tools/run_tests_isolated.py` was **not** modified).
- Fix the real defects with minimal changes, test-first, preserving all user staged/unstaged/untracked work.
- Prove the Evidence Validation Gate was not weakened (no mocking around the security gate).
- Verify no regression via staged runs ending in the full official suite.
- Deliver this report.

Out of scope (not done): git staging/commit/push, production-code changes, DataRoot changes, external network access.

---

## 3. Official Sources Read

- `AGENTS.md` (entry point)
- `docs/OPENCODE_WORKING_PROTOCOL.md` (read in full this session, before any file change)
- `docs/PROJECT_WORKING_RULES.md`
- `docs/DEVELOPMENT_BACKLOG.md`
- Supporting evidence: `docs/AI_QA_ASSISTANT_CHECKPOINT_B7_3D_AI_USER_GUIDE_ACCEPTANCE_CLOSURE_20261216.md`, `docs/AI_QA_ASSISTANT_CHECKPOINT_B7_4A_HARDENING_READINESS_20261216.md`, `docs/AI_QA_ASSISTANT_CHECKPOINT_B7_4B_HARDENING_IMPLEMENTATION_20261216.md`, `docs/AI_QA_ASSISTANT_CHECKPOINT_B7_5E_V1_C2_6_ACCEPTANCE_RECONCILIATION_20261216.md`
- Production contracts inspected (read-only): `modules/ai_integration.py` (`explain_findings`, `_validate_evidence_for_finding`, 7-key return), `core/evidence_manager.py` (`register_evidence`, `verify_evidence`), `modules/ai_finding_explainer.py` (`get_last_call_trace`, `_deterministic_finding_explanation`)

---

## 4. Repository Baseline (Git)

- Branch `master`, HEAD `7db3e0f` at task start; working tree contained extensive user work (staged `A`/`M`, unstaged `M`, untracked `??` entries).
- All user changes preserved throughout; my edits are unstaged modifications layered on top (visible as `AM`/`MM` where the user had staged the same file).
- Final `git status --porcelain` count: 264 entries — same population as baseline plus this checkpoint's report file (untracked).
- No git command with write effects was executed.

---

## 5. Phase A — Baseline Reproduction (Before) — VERIFIED

| # | Command (abbrev.) | Result | Exit |
|---|---|---|---|
| A1 | `run_tests_isolated.py tests.test_b7_0_prerequisite_repair` | Ran **20**, FAILED (**failures=5**) — `test_ai_success_returns_ai_explanations`, `test_explainer_crash_uses_manager_fallback`, `test_partial_ai_coverage_is_merged_per_finding`, `test_provider_unavailable_returns_deterministic_explanations`, `test_return_structure_is_stable` | 1 |
| A2 | `run_tests_isolated.py tests.test_isolated_runner -v` (alone) | Ran 7, OK (skipped=1, symlink privilege) | 0 |
| A3 | 14-module targeted batch | Ran **272**, FAILED (**failures=10, skipped=5**) — exactly A1's 5 + 5 `TestIsolatedRunner` containment failures | 1 |
| A4 | Minimal repro `tests.test_demo_output_quality tests.test_isolated_runner` | 5 `TestIsolatedRunner` failures reproduced | 1 |

---

## 6. Root Cause Analysis — PROVEN

### 6.1 B7.0 `FindingExplanationFallbackTests`

1. **Evidence Validation Gate (correct behavior, wrong test fixture):** findings referenced `EV-001`, which was never registered, and no `evidence_map` was passed. `explain_findings()` therefore marked each finding evidence-INVALID and took the deterministic path — the tests then failed asserting AI-path outcomes. The production gate was working as designed.
2. **Incomplete stub contract:** `_StubExplainer` lacked `get_last_call_trace()` and `_deterministic_finding_explanation()`, which the manager's fallback path calls.
3. **Stale return-shape assertion:** `test_return_structure_is_stable` asserted the historical 6-key set; the contract has been 7 keys (including `evidence_validation_metadata`) since the Evidence Validation Gate was introduced.

### 6.2 Batch-only `TestIsolatedRunner` failures

1. **`AI_QA_DATA_DIR` leakage (proven by minimal repro + env-diagnostic):** test modules set `AI_QA_DATA_DIR` to their own temp DataRoot without restoring it. The temp directory is deleted at cleanup, so later modules (notably `test_isolated_runner`) observed a dangling/foreign value. Proven leak sources and sites:
   - `tests/test_demo_output_quality.py` — 3 `setUp` sites
   - `tests/test_b2_4_cli_operational_verification.py` — 1 `setUp` site (`setup_temp_dataroot()` is dead code, never called)
   - `tests/test_b2_5_document_viewer_path_safety.py` — 3 sites
   - `tests/test_evidence_checkpoint_s.py` — 6 sites
   - `tests/test_demo_integration_checkpoint4.py` — 3 sites
   - `tests/test_scenario_generator_ui_type.py` — **import-time, unconditional** (no runner guard); import happens before any test executes, so it corrupted the env for the entire process during full discovery. This was the last leaker found (the a–i and j–z halves each passed in isolation, which is what exposed the import-time nature).
2. **Brittle containment assertions:** `str.startswith()` prefix checks in `test_isolated_runner.py` compared Windows 8.3 short paths (`RBZ-01~1`) against long paths and were vulnerable to prefix false-positives (`C:\root_evil` vs `C:\root`).
3. `tools/run_tests_isolated.py` itself was verified innocent and left **unchanged**.

Bisection method used: minimal pair → individual suspect pairs → a–i / j–z half-splits through the official runner → module-level assignment audit. All conclusions are backed by executed runs, not inference alone.

---

## 7. Remediation Design & Changes

Principles applied: test-first, minimal diff, fix the real defect, never weaken or mock around the Evidence Validation Gate.

1. **B7.0 fixture rebuilt around real evidence (tests only):**
   - `FindingExplanationFallbackTests` now subclasses the temp-DataRoot fixture, creates a real evidence file in a project evidence folder, registers it via `register_evidence()`, and passes the resulting `evidence_map` to `explain_findings()`.
   - `_StubExplainer` implements the full explainer contract (`get_last_call_trace()`, `_deterministic_finding_explanation()`, per-call traces, result sequences).
   - `test_return_structure_is_stable` now asserts the production 7-key contract including `evidence_validation_metadata`.
   - **4 new Evidence Validation Gate tests** assert: valid evidence → AI called; unregistered evidence → AI **never called** (`stub.calls == 0`) and reported `INVALID/not_registered`; registered-but-not-provided evidence → rejected; evidence-less finding → `NOT_PROVIDED` + review required. These tests lock the gate's blocking behavior in place.
2. **Env restore at every leak site:** each mutation site now captures the previous value and restores it via `addCleanup` (LIFO ordering guarantees restore before temp-directory deletion). The import-time setter in `test_scenario_generator_ui_type.py` received the same `_UNDER_RUNNER` guard used by neighboring modules.
3. **Path assertions hardened:** new `_resolved()` / `_is_within()` helpers use `Path.resolve()` (expands 8.3 aliases) plus component-wise `relative_to()` containment; all six prefix assertions replaced.
4. **New diagnostic:** `test_runner_data_dir_env_not_mutated_by_other_modules` captures the runner's pristine `AI_QA_DATA_DIR` at import time and fails with a precise message naming the mutated value if any module leaks again — future leaks fail loudly at the source instead of as confusing containment errors.

No production code, no `tools/run_tests_isolated.py` changes, no security-gate changes.

---

## 8. Files Changed (detailed)

Backup: `backups/before_b7_0_test_reliability_20261218_100723/` with `SHA256SUMS.txt` (8 files, hashes verified; extended as each file was added).

| # | File | Change | Format integrity |
|---|---|---|---|
| 1 | `tests/test_b7_0_prerequisite_repair.py` | Real-evidence fixture, full stub contract, 7-key structure assertion, 4 new gate tests (20 → 24 tests) | LF, no BOM, final newline, no trailing WS — preserved |
| 2 | `tests/test_demo_output_quality.py` | `_set_data_dir_for_test()` helper + 3 call sites | CRLF, no BOM — preserved |
| 3 | `tests/test_b2_4_cli_operational_verification.py` | Restore in `setUp` (dead helper left as-is) | CRLF — preserved |
| 4 | `tests/test_b2_5_document_viewer_path_safety.py` | Helper + 3 call sites | CRLF — preserved |
| 5 | `tests/test_evidence_checkpoint_s.py` | Helper + 6 call sites | CRLF — preserved |
| 6 | `tests/test_demo_integration_checkpoint4.py` | Helper + 3 call sites | CRLF — preserved |
| 7 | `tests/test_scenario_generator_ui_type.py` | Import-time setter guarded with `_UNDER_RUNNER` | LF — preserved |
| 8 | `tests/test_isolated_runner.py` | `_resolved`/`_is_within` helpers, import-time env capture, new leak-diagnostic test, 6 assertions hardened (7 → 8 tests) | LF, no final newline — preserved |

`git diff --stat` (my changes): **8 files changed, 444 insertions(+), 61 deletions(−)**. No trailing whitespace introduced (verified). User staged/unstaged/untracked state preserved (`AM`/`MM` markers unchanged where applicable).

---

## 9. Evidence Validation Gate Integrity — VERIFIED (not weakened)

- Production gate code untouched: `modules/ai_integration.py` and `core/evidence_manager.py` have zero modifications in this checkpoint (`git status` confirms).
- The remediation went in the opposite direction of weakening: 4 new tests **assert the gate blocks the AI layer** for unregistered, unprovided, and absent evidence (`stub.calls == 0`), and assert `INVALID` / `NOT_PROVIDED` statuses with `review_required`.
- No test mocks, patches, or bypasses the gate; AI-path tests supply **real registered evidence with matching file hashes** so `verify_evidence()` genuinely passes.
- If anyone later weakens the gate, these new tests fail.

---

## 10. Test Results & Exit Codes (After) — VERIFIED

| Stage | Scope | Result | Exit |
|---|---|---|---|
| D1 | `tests.test_b7_0_prerequisite_repair` | Ran **24**, OK | **0** |
| D2 | `tests.test_isolated_runner -v` (alone) | Ran **8**, OK (skipped=1, pre-existing symlink privilege) | **0** |
| D3 | Minimal pair `test_demo_output_quality + test_isolated_runner` (was failing) | Ran **19**, OK (skipped=1) | **0** |
| D4 | 14-module targeted batch (was 272/10F/5S) | Ran **277**, OK (skipped=5 — identical to baseline) | **0** |
| D5 | Leak repros: each of `test_b2_5…`, `test_evidence_checkpoint_s`, `test_demo_integration_checkpoint4` + `test_isolated_runner` | OK (skipped=1) each | **0** each |
| D6 | Full suite, official procedure (`run_tests_isolated.py -v`) | Ran **1230**, OK (skipped=12) | **0** |

Test-count delta explained: 272 → 277 = +4 new Evidence Validation Gate tests + 1 new env-leak diagnostic test. Skip counts unchanged vs baseline in every staged run; the 12 full-suite skips are pre-existing platform/fixture skips (host symlink privilege, optional fixtures), none introduced by this checkpoint's files (their combined contribution is 1 skip — the same as baseline).

A full-suite baseline was not re-run before the changes (checkpoint scope was targeted reproduction); the before/after comparison for the failing populations is exact: 10 failures → 0 on both the targeted batch and the full suite.

---

## 11. Backup Evidence

- Path: `backups/before_b7_0_test_reliability_20261218_100723/`
- Contents: pre-change copies of all 8 files + `SHA256SUMS.txt` (SHA-256, verified readable after each addition).
- No older backup was overwritten or deleted; no DataRoot change was made (all temp DataRoots are process-scoped and auto-deleted).

---

## 12. Git Integrity — VERIFIED

- No `git add`, commit, push, merge, rebase, reset, stash, or restore performed.
- Destructive-command prohibition honored; no credentials or client data in logs, this report, or evidence.
- All user modifications (staged, unstaged, untracked) remain in place.

---

## 13. Limitations, Deviations & Out-of-Scope Observations

- **Limitation (pre-existing, platform):** symlink/junction rejection test in `test_isolated_runner` remains skipped — the host lacks `SeCreateSymbolicLinkPrivilege` (documented since B1.5). Not introduced by this checkpoint.
- **Limitation:** the full-suite "before" count was not captured; targeted baselines were (exact reproduction of the reported 272/10/5).
- **Out-of-scope observation (reported, not fixed):** `tests/test_b2_4_cli_operational_verification.py` contains a dead helper `setup_temp_dataroot()` that would leak if ever called; left unchanged (no call sites) to keep the diff minimal.
- **Out-of-scope observation:** `tests/test_app_backup.py` has two bare `os.environ.pop("AI_QA_DATA_DIR", None)` lines inside tests; they did not leak in any run (full suite green with the new diagnostic), so they were left unchanged.
- No deviations from the working protocol occurred.

---

## 14. Backlog & Roadmap Status (B7.3d / B7.4 Readiness)

Read from official reports (no re-verification beyond what those reports claim):

- **B7-3D (AI User Guide Acceptance Closure):** PASS — G8–G11, G13, G16 verified at mock level.
- **B7-4A (Hardening Readiness):** PASS (read-only inspection); at that point G12/G14/G15 were PARTIAL.
- **B7-4B (Hardening Implementation):** PASS — G12 (AI-off socket/provider guard), G14 (timeout/oversize/malformed JSON/circuit breaker), G15 (idempotency/concurrency) implemented and verified at mock level.
- **V1-C2.6:** elevated to VERIFIED per B7-5E (live-provider smoke G17 + E2E G18, no mock PASS used).
- Roadmap percentages: unchanged by this checkpoint (B7.0 is test-reliability remediation, not new acceptance evidence).
- This checkpoint removes the test-reliability debt that would otherwise contaminate any subsequent batch/full-suite evidence.

---

## 15. Checkpoint Status, Risks & Next-Work Recommendation

**Checkpoint status: VERIFIED** — both defect populations reproduced exactly, root causes proven by executed bisections, fixes applied to tests only, Evidence Validation Gate strengthened with new blocking tests, and every verification stage (module, runner, minimal pair, targeted batch, full suite) exits 0.

**Risks:**

| Risk | Likelihood | Mitigation |
|---|---|---|
| New test modules reintroduce `AI_QA_DATA_DIR` leaks | Medium | New diagnostic test fails loudly with the exact mutated value; helper pattern documented in each fixed file |
| The import-time setter pattern recurs (worst variant — corrupts whole process) | Low | `_UNDER_RUNNER` guard pattern now used consistently; diagnostic catches it in full discovery |
| B7.0 gate tests depend on real evidence fixture; changes to `register_evidence()` signature would break them | Low | That coupling is intentional — it is the contract being protected |

**Next-work recommendation:** proceed to the next backlog checkpoint (B8 regression/decision-package work per `docs/DEVELOPMENT_BACKLOG.md` ordering) — test reliability is now green across the full official suite (1230/0/12, exit 0), so batch and full-suite evidence from this point forward can be trusted. Git staging/commit of these changes remains a Project Lead decision.
