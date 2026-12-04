# AGENTS.md — AI QA Assistant

## Mandatory: read the working protocol

Before doing any work on a task, read this file in full:

```text
docs/OPENCODE_WORKING_PROTOCOL.md
```

Read it again, in full:

- at the start of every new task;
- after context compaction;
- whenever the conversation context is incomplete or contradictory;
- before making any file change.

After context compaction, execute the complete **Context Compaction Recovery** procedure defined in Section 3 of the protocol. Do not start editing until its sufficiency gate passes.

This file is only an entry point. The protocol is the source of truth for working rules; if this summary and the protocol ever disagree, the protocol wins.

## Non-negotiables (summary only — the protocol governs)

- A new instruction replaces only the parts of earlier instructions it actually contradicts. Standing restrictions ("documentation only", "do not modify source code", "do not commit or push", "no state-changing actions") remain in force until explicitly revoked.
- Do not commit or push without an explicit user instruction.
- Back up before large or risky changes; use timestamped folders and never overwrite or delete older backups.
- Never present unverified work as success. Label results VERIFIED, REPORTED, UNKNOWN, or BLOCKED.
- Do not run destructive Git operations (for example `git reset --hard`, `git clean -fd`, `git restore`, `git stash drop`, `git push --force`) without clear user approval.
- Report out-of-scope defects; do not fix them without approval.
- Keep credentials, tokens, cookies, and client data out of logs, reports, and evidence.
- Do not bypass CAPTCHA, Cloudflare, WAF, or other security controls; stop at the configured 403 threshold.
- Do not create a Finding without evidence that was actually observed.

## Project data

Source code stays separate from user data. Project data belongs in the external DataRoot (`%AI_QA_DATA_DIR%` on Windows), not in this repository.
