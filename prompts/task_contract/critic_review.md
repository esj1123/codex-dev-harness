# Critic Review Prompt

Step 5 of [the pipeline](../../docs/PIPELINE.md). Review the requested task,
document, diff, design, or repository state. Select checks that affect that
judgment; a document or explanation does not by itself require executable tests, a
work package, or a new evidence file. Required independent review and governing
project/global rules still apply.

This documentation template authorizes no edits or side effects.

## Goal

Review [target] and report correctness, safety, scope, and evidence gaps.

## Target

- Original request: [the user's own words, not a summary]
- Repository/path: [target path]
- Basis ref or diff: [branch, commit, PR, or local diff]
- Reviewed object/phase: [object, phase and exact ref covered by this review]
- Remaining coverage: [unreviewed next inputs/commands or acceptance steps; required evidence]
- Relevant documents or files: [list]

## Review Mode

Review-only. Do not edit files unless a separate task explicitly approves changes.

Independent review inspects the actual change and required original evidence.
Coordination review starts from candidate, verification, independent-review and
authority linkage plus remaining decisions. Follow-up review covers corrected
findings and their impact; expand to relevant originals for mismatches, gaps,
stale candidates or new concerns. A compact summary preserves these checks.

## Correctness Review

Check that the result addresses the user's request, uses the relevant sources
and existing format, and distinguishes evidence from assumptions. For document
work, inspect content, format, decisions, and open items; flag unrequested
authoring-system work. Missing tests are a finding only when the affected
behavior or applicable policy requires them.

- historical records are not rewritten as current facts
- each claimed blocker is required by this task's phase/acceptance conditions;
  later finalization and broader aggregate completion are reported separately
- the latest explicit scoped user/owner decision and retained interim limits
  are checked before repeating an approval question or execution; preserve the
  old record and decision evidence, with absent or different-scope approval
  still unapproved/unclear
- missing required approval, UNKNOWN required gates and candidate/evidence
  mismatches remain unresolved despite future/deferred labels; mechanical
  consistency and scoped acceptance are separate results
- bind each verdict to its reviewed object/phase; a code hash/reference does not
  establish review of a later execution input/command, and plan or qualification
  review does not establish candidate or publication acceptance

For code, validators, or executions, also check:

- goal and actual inputs/options/path agree; expectations come from requirements,
  templates or contracts, never output-matching adjustments
- validator/error tests accept known valid input, reject defects and trace production
  errors to the final result; label mock/actual scope; setters/messages alone are no flow PASS
- after two evidence-based same-cause failures, diagnose with questions,
  evidence, and hypothesis; missing input/authority is not a reasoning gap

## Safety Review

Check:

- no secrets, private raw input, sensitive source text, equipment details, live values, or credentials are introduced
- side-effect boundaries are explicit
- approval-gated actions remain approval-gated
- no live/device/runtime behavior is added without approval

## Scope Creep Review

Check:

- changed files match the allowed scope
- no unrelated refactor is included
- no new profile, example, CI workflow, eval harness, audit logging, RAG index, release artifact, or application/device code is added unless explicitly approved
- new reusable surface is justified by the task contract

## Missing Evidence Review

Check:

- verification commands were run or clearly marked NOT RUN / ENVIRONMENT BLOCKED
- missing output was recovered before a rerun; shell success alone is no internal
  PASS, and an unconfirmed execution is `result not verified / NOT DONE`
- status and acceptance records are updated only for durable repository changes
- unresolved risks and assumptions are stated
- scale review to risk without weakening required or independent checks; repeat
  only for new failure, input, environment, contract or concern

## Completion Report Format

1. Answer or scoped verdict, reviewed object/phase, and material findings
2. Missing required evidence, checks reviewed, and remaining decision or next action

Reviews of work packages, delegated executions, or requested measurements also use
[the work package guide](../../docs/WORK_PACKAGE_GUIDE.md).
