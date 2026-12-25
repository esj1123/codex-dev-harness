# Verification Closeout Prompt

Step 7 of [the pipeline](../../docs/PIPELINE.md). Lead with the requested result,
changes, checks and their scope, and remaining decisions. Use only applicable
sections and do not print empty rows. Create a separate receipt file only when the
task or governing policy requires one. Required checks and project/global rules
still apply.

This documentation template runs nothing and approves no side effects.

Judge the current task against its declared phase and acceptance conditions.
Before requesting reapproval or rerun, check whether the latest explicit
user/owner decision applies to the same target, action and scope; retain its
evidence and the earlier record. Keep later finalization separate unless it is
required for current acceptance. Missing required approval, UNKNOWN required
gates and candidate/evidence mismatches remain unresolved; calling them
future/deferred cannot make them PASS.

## Task Basis

- Goal: [task goal]
- Completion/decision basis: [conditions/status; uncertainty; reused evidence]
- Current task verdict/blockers: [phase and scoped result; unmet required conditions,
  or none; link each blocker to the acceptance condition]
- Applicable owner decision: [latest explicit decision and same-scope evidence;
  retained interim decisions/limits; none or unverified if unavailable]
- Later finalization: [open items, phase/owner and dependency on current acceptance]

## Changed Files

| file | change type | notes |
|---|---|---|
| [path] | ADDED / UPDATED / REMOVED | [summary] |

## Commands Run

Use this section for checks actually selected; document content checks may be
reported in prose without inventing executable commands.

| command / owned execution ID | result / internal exit | core result or evidence |
|---|---|---|
| [command / ID] | PASS / FAIL / NOT RUN / ENVIRONMENT BLOCKED / [exit] | [result or reason] |

Recover execution before rerun; missing output alone is no rerun reason and
shell success is no internal PASS. An unconfirmed execution is human `result
not verified / NOT DONE`, not a new JSON enum, `NOT RUN`, or `ENVIRONMENT BLOCKED`.

## Evidence Paths

- [file or record path]
- [file or record path]

For feature/artifact checks, link goal, actual inputs/options/path and contract-
derived expectations. For validator/error-test changes, report known valid
acceptance, defect rejection and production error-to-final-result flow, with mock scope.

Bind each verdict to the reviewed object/phase. Plan/code review or hash/reference
linkage does not establish review of a later execution input/command or required
acceptance. For reused verification, link its original result and state the
matching candidate/input identities, command/runtime basis and acceptance scope.
Recheck affected dependencies when they change; never inherit PASS across a
different execution input or omit the cumulative checks required by policy.

## Safety Checks

Confirm:

- actual changed files remained within the declared write set
- no unrelated refactor
- no secrets, private raw input, sensitive source text or live values
- no new profile, example, CI workflow, eval code, audit logging code, RAG code, release artifact, application code, device code, or live-write behavior unless explicitly approved
- side effects were not performed without approval
- reported actions, including any tool's `performed_actions`, and actual commands
  agree with the closeout

## Unresolved Risks

- [risk or assumption]
- [risk or assumption]

## Closeout Result

Use a formal verdict when requested or required by the active contract.

Choose one:

- PASS
- PARTIAL
- BLOCKED
- NEEDS OWNER DECISION

## Next Step

[One next step, or `None`.] Keep remaining review, evidence and authority visible.
A recommendation or PASS does not adopt or approve the next step. Stop at
completion; cleanup is separate.

Work packages, Hosted runs, the evidence reader, step adoption, and requested
measurements use the fields in
[the work package guide](../../docs/WORK_PACKAGE_GUIDE.md).
