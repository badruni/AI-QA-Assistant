# Checkpoint K — Component Behavior Test Design

**Status:** Draft for review — no tests executed
**Scope:** 57 catalog components in the supplied local QA Playground fixture
**Basis:** Source inventory and source evidence from `Checkpoint_K_Component_Coverage_Source_20261129_231301.zip`.

## Purpose

Convert the 57-component registry into behavior-oriented test candidates. Each row describes an observable action or an explicit expected-absence/scope-gap check. This is a test design artifact, not a test execution report.

## Rules for interpreting this matrix

- `implemented` is a source classification, not a test Pass.
- `partial` means test only the behavior evidenced in source and record the known limitation separately.
- `not_implemented` means the current fixture lacks the dedicated component/behavior. The absence check documents the baseline; it is not automatically a product acceptance Pass or Fail.
- All 57 rows start with `Not Run`; actual result and evidence reference remain empty.
- A DOM selector match is not functional coverage.
- Do not count the mobile drawer as Expandable Sidebar, Responsive Sidebar, or Accordion #57.
- Do not count the hero slide carousel as a horizontal multi-card carousel.
- Do not count static reel play icon as video playback.
- Keep source observation, browser execution, manual QA, and requirement acceptance distinct.

## Scope summary

| Source classification | Components | Treatment |
|---|---:|---|
| implemented | 21 | Candidate positive behavior assertions |
| partial | 19 | Test evidenced behavior + limitation |
| not_implemented | 17 | Expected-absence / scope-gap checks |

| Test design measure | Count |
|---|---:|
| Component rows | 57 |
| Baseline test case IDs | 57 |
| Executed | 0 |
| Pass | 0 |
| Fail | 0 |
| Blocked | 0 |
| N/A | 0 |
| Not Run | 57 |

## Proposed execution order

1. Navigation and interaction: CMP-003, CMP-005, CMP-010, CMP-011, CMP-035, CMP-039, CMP-048.
2. Responsive behavior: CMP-049, CMP-052, CMP-053, CMP-054, CMP-055, CMP-056.
3. Content and static semantics: CMP-001, CMP-002, CMP-007, CMP-009, CMP-013–020, CMP-025–030, CMP-042–045.
4. Expected-absence/scope gaps: remaining `not_implemented` components, with explicit requirement review before deciding product acceptance.

This order is a proposed execution sequence only; it does not change the approved project roadmap.

## Required evidence per executed test

- Test case ID and component ID
- Browser/version and viewport
- Actual action performed
- Observable expected vs actual result
- Screenshot or sanitized trace/log reference where useful
- Test status and reason for Blocked/N/A
- Cleanup confirmation

Never store credentials, tokens, cookies, authorization headers, or client secrets in evidence or logs.

## Acceptance rules

- `Pass`: all defined observable assertions succeeded.
- `Fail`: at least one assertion failed under a valid test setup.
- `Blocked`: test could not be completed due to a blocker; not equivalent to Fail.
- `N/A`: not applicable with a documented reason.
- `Not Run`: no execution evidence yet.

## Review required before implementation

The matrix is intentionally a draft. Confirm whether each `not_implemented` component is required in the current release scope or is an intentional omission. Also confirm any ambiguous expected behavior (for example carousel wraparound, CTA target, tooltip trigger, or responsive breakpoints) against approved requirements. Do not invent expected behavior beyond source evidence and approved requirements.

## Operational policy

- One-off scripts must be stored in `C:\Users\ASUS\Projects\Script_batch`, not Downloads or repository root.
- Backup root: `C:\Users\ASUS\AI_QA_Assistant_Backups`.
- Make a backup before major changes.
- Do not move virtual environments between laptops.
- Do not stage, commit, or push Git changes unless explicitly requested.
- Do not bypass CAPTCHA, Cloudflare, WAF, or other site security controls.
- Keep client data isolated and redact secrets before persistence.
