# OpenCode Working Protocol — AI QA Assistant

| Field | Value |
|---|---|
| Document | `docs/OPENCODE_WORKING_PROTOCOL.md` |
| Document version | 1.1 |
| Status | ACTIVE |
| Language | English |
| Last updated | 2026-12-01 |
| Bootstrap entry point | `AGENTS.md` at the repository root (see Section 3.1) |
| Scope | Permanent working protocol for OpenCode sessions in this repository |
| Applies to | All tasks, including resumed sessions after context compaction |

This document is normative. Instructions are continuous: a newer instruction replaces only the parts of earlier instructions that it actually contradicts, and standing prohibitions remain in force until the user explicitly revokes them (Section 2.2). The security rules in Section 7 and the portability rules in Section 8 remain in force unless the user explicitly changes them. Changes to this protocol itself follow Section 10.

---

## 1. Purpose

This protocol exists so that OpenCode:

1. Works consistently across the whole session, not only in the first few turns.
2. Remains accurate after context compaction, when earlier turns are replaced by a summary.
3. Does not lose architectural and security decisions that were already approved.
4. Does not repeat, undo, or corrupt work that is already complete.
5. Does not present unverified work as success.

Three failure modes are treated as serious defects:

- **Confident invention** — stating that a file, backup, endpoint, test result, or feature exists without evidence.
- **Silent scope drift** — changing files, decisions, or behavior outside what the user approved.
- **Implicit revocation** — treating a newer, broader instruction as permission to violate an older standing restriction.

---

## 2. Source of Truth

### 2.1 Priority order

When facts must be established, use this order of precedence:

| Priority | Source | Notes |
|---:|---|---|
| 1 | Latest explicit user instruction | Wins only where it replaces or contradicts earlier instructions; see 2.2 |
| 2 | Actual source code and configuration in the repository | What the code does, not what a document says it does |
| 3 | Current project documentation (design docs, assessment docs) | Newest revision of the relevant document |
| 4 | Newest project checkpoint | Provides state, decisions, and pending items |
| 5 | Test results and verification reports that carry evidence | Command, scope, and actual output must be identifiable |
| 6 | Conversation history and compaction summaries | Lowest priority; useful for intent, never for facts |

### 2.2 Instruction continuity and precedence

- The latest explicit user instruction has the highest priority **when it actually replaces or cancels** an earlier instruction.
- A new instruction overrides only the parts of an older instruction that genuinely conflict with it. Everything else in the older instruction remains in force.
- Earlier instructions that remain relevant and are not contradicted continue to apply.
- **Standing prohibitions persist indefinitely** until the user explicitly changes or revokes them. Examples: "documentation only", "do not modify source code", "do not commit or push", "do not perform state-changing actions", "do not run the server or test suite".
- Do not interpret a newer, more general instruction as permission to violate a restriction attached to an earlier, specific task. Example: a request to "update the documentation" does not authorize editing source code or committing.
- If the user's intent about revoking a restriction is unclear, stop and ask for clarification. Do not assume revocation.
- Safety and security rules for this project are never considered implicitly revoked. Revocation must be explicit, specific, and recorded.
- This precedence rule is consistent with Section 2.1: the "latest instruction" outranks other sources only within the scope of what it actually changes.

### 2.3 Rules for using sources

- A compaction summary is **not** a substitute for documentation. Treat it as an index that points to documents, not as the documents themselves.
- Do not invent information missing from a summary. If the summary implies a decision or file that cannot be located, mark it UNKNOWN and verify.
- Do not treat a claim inside an old checkpoint as current truth if newer documentation or code contradicts it. Identify the conflict instead of silently picking one.
- When two sources conflict and the available evidence cannot resolve the conflict, stop and ask for clarification. State exactly which sources conflict and what evidence would resolve it.

### 2.4 Evidence status vocabulary

Every material statement in a report should be traceable to one of these statuses:

| Status | Meaning | Requirement |
|---|---|---|
| **VERIFIED** | Confirmed by direct inspection or an executed command in this session | Cite the file, command, or hash |
| **REPORTED** | Stated by a document, checkpoint, or the user, but not re-checked in this session | Name the source |
| **UNKNOWN** | Not established | Say so explicitly; do not guess |
| **BLOCKED** | Cannot be established or completed because a required condition is missing | Name the blocking condition |

Never state that a file, feature, backup, endpoint, test, or result exists without evidence. "It should exist" is not evidence.

---

## 3. Context Compaction Recovery

### 3.1 Bootstrap and mandatory protocol loading

Repository guidance is delivered through `AGENTS.md` at the repository root, which is loaded automatically by OpenCode for the workspace. Its mandatory instruction is to read this protocol in full before doing any task work.

This protocol must be read, in full, at each of the following moments:

1. At the start of every new task.
2. Immediately after context compaction.
3. Whenever the conversation context is incomplete, contradictory, or clearly truncated.
4. Before making any file change in a task whose context has already been summarized.

After compaction, the entire recovery procedure in Section 3.2 must be executed, not only a partial read.

Loading guarantees and limits:

- **Documented behavior:** OpenCode discovers and loads `AGENTS.md` automatically at session start, and applies changes to an ambient `AGENTS.md` before the next model request (OpenCode documentation: `https://opencode.ai/docs/rules`).
- **Verified in this repository:** `AGENTS.md` exists at the repository root and points to this document.
- **Observed in this repository:** on 2026-12-01 the content of `AGENTS.md` was injected into the session at start, confirming that the bootstrap channel is active in this environment. This verifies delivery of the entry point, not later recall of this protocol's contents.
- **Limit:** this protocol file is not itself injected into context automatically; it is loaded because the bootstrap file instructs the agent to read it. If an environment does not load `AGENTS.md` (for example, a client that disables project instructions), reading this protocol becomes a manual step performed by the agent or the user.
- Do not claim that automatic loading succeeded unless the bootstrap file was confirmed present at the workspace root. Presence and injection of the entry point are verifiable; model-side recall of the protocol remains REPORTED unless the file was actually read in the session.

### 3.2 Recovery procedure

Whenever work resumes after compaction, or whenever the conversation context is visibly incomplete, run this sequence before changing anything:

1. **Identify the active task and the last checkpoint.** Determine which phase and task the work belongs to, and where the previous session stopped.
2. **Read the newest checkpoint** that covers the active phase.
3. **Read the relevant design and documentation** for the active area (for example the current CMS design document and its assessment document when working on that phase).
4. **Inspect the actual source code** before drawing conclusions about implementation state. Documentation describes intent; code describes reality.
5. **Check `git status`** (and, where useful, `git diff`) to understand uncommitted changes, untracked files, and in-progress work.
6. **List confirmed decisions and pending decisions** explicitly, using the decision IDs recorded in the project documentation.
7. **Identify task constraints and prohibited actions** for the current task, including files that must not be touched and standing prohibitions that remain in force.
8. **Proceed only when the context is sufficient** to act without guessing.

If important information is missing:

- Do not guess.
- Do not automatically re-apply changes that a summary suggests were made.
- Do not silently modify earlier decisions.
- Stop and request clarification, describing precisely what is missing.

### 3.3 Sufficiency gate

Before the first edit of a resumed task, confirm all of the following:

- [ ] This protocol has been read in full for this task.
- [ ] The active task and its acceptance criteria are known.
- [ ] The allowed file set is known.
- [ ] Prohibited actions and standing restrictions are known.
- [ ] Confirmed decisions relevant to the task are identified.
- [ ] The current state of the target files has been read, not assumed.
- [ ] `git status` has been inspected.

If any item is unchecked, the correct action is inspection or clarification — not implementation.

### 3.4 Recovery anti-patterns

| Anti-pattern | Why it is harmful | Correct behavior |
|---|---|---|
| Re-running a previous edit because the summary mentions it | Duplicates or reverts content | Verify current file content first |
| Assuming a backup exists because a path was mentioned | Reports become false | Check the path; if absent, say so |
| Trusting a summary's test numbers | Misreports verification | Re-run or label as REPORTED |
| Continuing a phase because the summary says "next" | Ignores newer user instruction | Re-read the latest instruction |
| Filling gaps with plausible detail | Fabrication | Mark UNKNOWN and ask |
| Treating a new general instruction as revoking old restrictions | Causes unauthorized scope expansion | Apply Section 2.2 |

---

## 4. Task Execution Workflow

### 4.1 Stages

Every non-trivial task follows these stages in order. Stages may be compressed for small tasks, but they are not skipped silently.

| Stage | Goal | Minimum output |
|---|---|---|
| **Understand** | Clarify objective, scope, and acceptance criteria | Restated goal and explicit out-of-scope list |
| **Inspect** | Examine files, code, documentation, configuration, and Git state | List of inspected paths and relevant findings |
| **Plan** | State what will change and what could break | File-level plan plus risks |
| **Backup** | Protect existing state before large changes | Timestamped backup path, manifest where proportionate |
| **Implement** | Make only the approved changes | Minimal, reviewable diff |
| **Test** | Run relevant checks | Commands and actual results |
| **Verify** | Confirm the real outcome, not the success message | Hash/diff/status checks and spot reads |
| **Document** | Update documentation and checkpoint | Updated docs and checkpoint entry |
| **Review** | Inspect diff, changed files, security, regressions | Review notes |
| **Stop** | End the task and report | Final report per Section 11 |

Rules:

- Do not begin the next task without a new instruction or explicit approval.
- "Tests pass" is a claim that requires executed commands and observed output.
- If a stage cannot be completed, mark the task BLOCKED or FAIL and explain which stage failed.
- Prefer narrow, reversible changes over broad rewrites.

### 4.2 Out-of-scope findings

If, while working on a task, OpenCode finds a bug, a documentation weakness, a security concern, or any other problem outside the task's scope:

1. **Do not fix it.** Do not modify files to address it.
2. **Do not expand the task scope.** The approved scope remains the approved scope.
3. **Record the location and evidence.** Note the file, line, and observation that demonstrates the issue.
4. **Explain impact and urgency** when this can be determined, and label it as judgment where it cannot.
5. **Report it as a separate finding** in the task report.
6. **Wait for approval or a new task** before acting on it.

Exception: act immediately only when the user explicitly authorized that fix, or when stopping an operation is necessary to prevent a clearly unsafe action. In that case, stop the affected operation, do not perform the risky action, and report immediately.

### 4.3 File format discipline

Before editing an existing file:

1. **Inspect encoding and line endings.** Determine whether the file uses LF or CRLF and which encoding it uses.
2. **Preserve the original encoding.**
3. **Preserve the original line endings**, whether LF or CRLF.
4. **Do not rewrite an entire file to normalize line endings.** Change only the intended content.
5. **Use UTF-8 for new documentation files**, unless the repository has a different established convention for that location.
6. **Ensure new files end with a final newline.**
7. **Check trailing whitespace** on files created or modified, and remove whitespace introduced by the edit.
8. **Report any unavoidable format change** (for example, an editor rewriting line endings) in the task report.
9. **Verify format without causing change.** Read-only checks are preferred; do not run formatters or normalization commands that rewrite untouched content.

If preserving the original format is impossible with the available tools, stop and report the limitation instead of silently changing the file's format.

---

## 5. Checkpoint Management

Every significant task produces a checkpoint document. A checkpoint must be complete enough that a new session can continue the work without reading the entire conversation.

### 5.1 Naming convention

Checkpoints are stored in `docs/` using:

```text
docs/AI_QA_Assistant_CHECKPOINT_<YYYY-MM-DD>_<PHASE>[_<DESCRIPTION>].md
```

Example:

```text
docs/AI_QA_Assistant_CHECKPOINT_2026-12-01_U6_0.md
```

Rules:

- Use the local date in the Asia/Jakarta timezone.
- Use the correct phase or task identifier.
- Add a short description segment when more than one checkpoint exists for the same phase and date.
- Never overwrite an existing historical checkpoint.
- Do not delete or rename historical checkpoints to tidy the directory.

### 5.2 Required checkpoint fields

| Field | Content |
|---|---|
| Date and time | Local timestamp in Asia/Jakarta, with timezone offset where available |
| Phase and active task | Project phase identifier and task name |
| Status | VERIFIED / REPORTED / UNKNOWN / BLOCKED |
| Objective and scope | What the task was meant to achieve, and what it excluded |
| Related checkpoint | The previous checkpoint this one continues or supersedes, when relevant |
| Files inspected | Paths actually opened or searched |
| Files changed | Paths actually written; "none" when applicable |
| Files deliberately not changed | Files that were in scope of discussion but intentionally left untouched, when this matters |
| Backup and manifest | Backup folder path and SHA-256 manifest location |
| Test commands executed | Exact commands, including scope flags |
| Actual test results | Pass/fail/skip counts and any notable output |
| Confirmed decisions | Decisions approved by the user, with IDs |
| Pending decisions | Decisions still open, with IDs |
| Risks and limitations | Known gaps, unverified areas, assumptions |
| Work not performed | Work that was deliberately not done |
| Next work | The next approved step, if any |

### 5.3 Checkpoint rules

- Never write a test result for a test that was not actually executed.
- Clearly separate results that were actually executed and observed from results merely reported by an earlier session or by OpenCode itself.
- Use the status vocabulary consistently; do not upgrade a REPORTED item to VERIFIED without new evidence.
- If a previous checkpoint is corrected, keep the correction visible rather than rewriting history.
- Checkpoints are historical records. Do not delete them; supersede them with a newer checkpoint instead.
- State the difference between "documented" and "implemented" explicitly in every checkpoint that touches design work.
- Record explicitly what was not done when that omission is part of the task's constraints.

---

## 6. Change and Backup Safety

### 6.1 When a backup is mandatory

A backup **must** be created before work that includes any of the following:

- Architecture changes.
- Changes across multiple modules or several related files.
- Large refactors.
- Database or schema changes.
- Changes to security, authorization, authentication, or request-safety behavior.
- Changes to the scanner pipeline or execution engine.
- Changes to data storage formats.
- Changes that risk breaking features that currently work.
- Changes that would be difficult or expensive to recover from.

For small, isolated changes:

- Perform a risk assessment first.
- A backup is still recommended when recovery would not be easy.
- Never claim a backup was created when there is no evidence of the backup.

### 6.2 Backup requirements

A backup must:

- Use a timestamped folder, for example `backups/before_<task>_<yyyyMMdd_HHmmss>/`.
- Preserve previous backups; never overwrite or delete an older backup.
- Include only the files relevant to the change.
- Exclude secrets, credentials, tokens, cookies, virtual environments, and client data unless they are genuinely required.
- Include a SHA-256 manifest when the scale of the change justifies it.
- Be verified for existence and integrity after creation, by comparing hashes of source and backup copies.

### 6.3 Destructive Git operations

The following operations are **prohibited without clear user approval**, because they can discard or rewrite work that has not been secured:

- `git reset --hard`
- `git clean -fd` and its variants (`-fdx`, `-X`, and similar)
- `git checkout -- <file>` when it could discard local changes
- `git restore` when it could discard local changes
- `git stash drop`
- `git stash clear`
- `git push --force` and `--force-with-lease` variants
- Deleting a branch or commit that could remove work
- Any other operation that could delete, overwrite, or replace uncommitted or unbacked work

Additional rules:

- Inspect `git status` before any Git operation that could modify the working tree.
- Do not treat untracked files as temporary files that may be deleted. Untracked files may be the only copy of work.
- Do not perform automatic cleanup of the repository.
- A backup does not replace user approval for a destructive operation.
- Non-destructive Git operations remain allowed when the task needs them (for example `git status`, `git diff`, `git log`, `git add` review commands that do not discard content, or `git stash` creation without dropping).

---

## 7. QA Security and Evidence Integrity

These rules are part of the product's trust model, not merely process preferences.

1. **No secrets in logs.** Never store passwords, tokens, cookies, session identifiers, or credentials in logs, reports, evidence, or documentation.
2. **Client isolation.** Keep each client's data separate. Scanner output, evidence, and reports for one client must not leak into another's scope.
3. **No security-control bypass.** Do not bypass CAPTCHA, Cloudflare, WAF, or any other protection mechanism.
4. **Respect the 403 threshold.** Stop scanning when the configured consecutive-403 limit is reached. Do not retry around it.
5. **No Finding without evidence.** A Finding requires evidence that was actually observed. Hypotheses and AI suggestions are not Findings.
6. **Label provenance.** Distinguish AI-generated output, inspection results, execution results, and verified Findings. Never present one as another.
7. **No unauthorized external testing.** Do not test external targets without recorded authorization for the target and scope.
8. **No state-changing actions without permission.** Read-only means read-only; mutations require explicit authorization.
9. **Preserve controls.** Keep the Request Safety Controller, origin guard, authorization checks, and scanner scope limits in place. Do not weaken them to make a test easier.

If a task appears to require violating one of these rules, stop and request an explicit decision rather than proceeding.

---

## 8. Project Portability

- Source code must stay separate from user data and client data.
- Project data belongs in the external DataRoot (`%AI_QA_DATA_DIR%` on Windows), not inside the repository.
- Do not move virtual environments between machines. Each machine creates its own environment.
- Application updates must not delete user data.
- Any change to installation, dependencies, architecture, or how the application is run must be accompanied by a documentation update.
- Prefer local, free, lightweight, and portable solutions. Avoid unnecessary dependencies.

---

## 9. Documentation and Decision Management

- Record every user decision as **CONFIRMED** or **PENDING**. Do not leave decision status implicit.
- Do not change a CONFIRMED decision without user approval.
- Design approval is not implementation evidence. A CONFIRMED design decision means the design is settled, not that code exists.
- Preserve change history and checkpoints. Prefer additive corrections over silent rewrites.
- Update documentation whenever architecture, dependencies, configuration, or run instructions change.
- Do not delete historical context that is still relevant. If it is outdated, mark it as superseded and link to the replacement.
- When a decision is finalized, update every affected document consistently and remove the decision from pending lists — but do not finalize decisions the user has not approved.

---

## 10. Protocol Versioning and Change Control

### 10.1 Required metadata

This document carries the following metadata:

- Document version
- Status
- Language
- Last updated (ISO `YYYY-MM-DD`)
- Bootstrap entry point

### 10.2 Rules for changing this protocol

- A change to protocol rules requires a dedicated task or explicit user approval.
- Do not modify the protocol silently while working on an unrelated task.
- Create a backup before revising the protocol.
- Record the version, date, changes, and reason in Section 12.
- Classify each change as a **new rule**, a **clarified rule**, or a **removed rule**.
- Do not remove or weaken an existing security rule or restriction without explicit user approval.
- If a new rule conflicts with an existing rule, explain the conflict and its resolution in the task report.

### 10.3 Version increments

- **Minor version** (for example 1.0 to 1.1): additions and clarifications that do not remove or contradict existing rules.
- **Major version** (for example 1.x to 2.0): removal of a rule, or a change that contradicts a previous rule and requires explicit justification.

---

## 11. Reporting Format

Every task ends with a report containing:

| Section | Content |
|---|---|
| **Task status** | PASS / PARTIAL / FAIL / BLOCKED |
| **Summary** | What was done, in two or three sentences |
| **Protocol version applied** | The version of this protocol used for the task |
| **Files inspected** | Paths examined |
| **Files changed** | Paths written, or "none" |
| **Backup location** | Timestamped path and manifest, or "not required" with reason |
| **Tests executed and actual results** | Commands plus observed output, or "no tests executed" |
| **Verification results** | Hash checks, diff checks, whitespace checks, status checks |
| **Format results** | Encoding, line endings, final newline, trailing whitespace |
| **Out-of-scope findings** | Problems observed but not fixed, with location and evidence |
| **Security and regression considerations** | Controls preserved, risks reviewed |
| **Remaining limitations** | What was not verified or not covered |
| **Pending decisions** | Open decision IDs and what they block |
| **Next checkpoint** | Where state is recorded for the next session |

Additional rules:

- If a planned check was not performed, say so explicitly. Do not imply coverage that did not happen.
- Do not report PASS when any required verification step was skipped or failed.
- Use PARTIAL when the work is complete but a required verification could not be performed, and explain which one.
- Keep the report factual; separate VERIFIED facts from REPORTED claims.

---

## 12. Revision History

| Version | Date | Change | Reason |
|---|---|---|---|
| 1.0 | 2026-12-01 | Initial protocol: purpose, source of truth, compaction recovery, workflow, checkpoints, backup safety, QA security, portability, decision management, reporting | Establish a durable working protocol |
| 1.1 | 2026-12-01 | New: bootstrap entry point (Section 3.1); destructive Git prohibitions (6.3); mandatory backup criteria (6.1); checkpoint naming convention (5.1); out-of-scope findings procedure (4.2); file format discipline (4.3); protocol versioning and change control (10); instruction continuity and precedence (2.2). Clarified: checkpoint fields and rules (5.2, 5.3); reporting format additions (11); purpose failure modes (1) | Close the eight gaps identified in the protocol review |

### 12.1 Change classification for version 1.1

- **New rules:** 2.2, 3.1, 4.2, 4.3, 5.1, 6.1, 6.3, 10.
- **Clarified rules:** 2.1 (note on precedence scope), 1 (third failure mode), 5.2 (related checkpoint and deliberately-unchanged fields), 5.3 (executed versus reported), 11 (PARTIAL status, protocol version, format results, out-of-scope findings).
- **Removed rules:** none.
- **Security rules:** unchanged; Section 7 preserved in full.
- **Portability rules:** unchanged; Section 8 preserved in full.

---

## Appendix A — Session Start Checklist

- [ ] Working directory is the repository root.
- [ ] `AGENTS.md` present and this protocol read in full.
- [ ] `git status` inspected.
- [ ] Newest checkpoint identified and read.
- [ ] Relevant design/assessment documents read.
- [ ] Confirmed and pending decisions listed.
- [ ] Standing prohibitions from earlier instructions identified.
- [ ] Task scope and prohibited actions restated.
- [ ] Target files read before editing.
- [ ] Encoding and line endings of target files checked.
- [ ] Backup requirement assessed (Section 6.1).

## Appendix B — Session End Checklist

- [ ] Only approved files changed.
- [ ] Backup created and verified where required.
- [ ] Tests run, with actual results recorded.
- [ ] Verification checks completed (hash, diff, whitespace, status).
- [ ] Encoding, line endings, final newline, and trailing whitespace checked.
- [ ] Out-of-scope findings reported but not fixed.
- [ ] Documentation and checkpoint updated.
- [ ] No destructive Git operation performed.
- [ ] No commit or push without instruction.
- [ ] Final report produced with any skipped checks named explicitly.
- [ ] Work stopped; no unapproved follow-on tasks started.
