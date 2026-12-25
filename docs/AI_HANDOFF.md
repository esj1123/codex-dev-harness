# AI_HANDOFF.md

## Purpose

Provide a compact handoff index without duplicating current authority.

## Authority

Read `docs/AUTHORITY_MANIFEST.json` for the machine-readable current state,
default Read Order, conditional read groups, document classifications, and the
sole normative owner of each protocol namespace.
Read `STATUS.md` for the current human summary and next recommended action.
It reports state, not permission. AGENTS, the manifest and `SAFETY_POLICY.md`
own policy and hold boundaries when older phase or run records differ.

`ACCEPTANCE_TRACE.md` and phase-specific closeouts are historical evidence, not
default operating context.

## Work Guidance

Optional engineering authoring, diagram and review skills are indexed in
`docs/PROMPT_PATTERNS.md#optional-workflow-skills`. Their repository sources are
shared by personal Codex and Claude installations; project rules and formats
remain target-owned.

Start target work from `README.md` and the short workflows in
`docs/PROMPT_PATTERNS.md`. Detailed package and execution fields apply only when
selected or required. The tools below support their declared scopes; they are
not a checklist for every explanation or document. Target policies and inherited
global instructions remain applicable.

## Control Surface

- Work-package planning and collision checks:
  `scripts/work_package_conflict_check.py`
- Actual-diff postflight:
  `scripts/work_package_postflight.py`
- Optional bounded state/evidence closeout:
  `scripts/task_evidence_summary.py`; target-owned exact selectors and bindings
  supply meaning. See `docs/LOCAL_USAGE.md#bounded-closeout-state-and-usage`.
- Verification impact planning:
  `scripts/verification_plan.py`
- Core-only quality gate:
  `scripts/quality_gate.py`
- Current `LOCAL_INTEGRATION (V2)` verification:
  `scripts/run_local_verify.ps1`
- Manual `HOSTED_EXACT_SHA (V3)` verification:
  `.github/workflows/local-verify.yml`

Ignored package, trial, and checkpoint envelopes under `local/` remain local
control-plane evidence. They do not authenticate approval and must not contain
raw prompts, transcripts, private payloads, secrets, absolute paths, or command
logs.

## State And Evidence Navigation

Read `STATUS.md` for the next sequencing recommendation; policy holds remain in
`SAFETY_POLICY.md`. Core readiness and structural evidence do not imply
provider or model execution.

Read [Historical Local Checkpoints](../ACCEPTANCE_TRACE.md#historical-local-checkpoints)
for source-bound local closeouts, recovery results, and earlier HOLDs.
Historical observations do not update current refs or grant successor action.

## Required Boundaries

- Structural PASS does not grant execution or side-effect permission.
- A frozen contract change stops with `CONTRACT_CHANGE_REQUIRED`.
- Push, workflow dispatch, release, upload, downstream access,
  and live/private data use require separate authority.
- Tracked authority does not store workflow run IDs.

## Task Handoff

No task is in progress here; `STATUS.md` names the current work. Completed
engineering-skill, workflow-guidance and closeout-reader work is recorded in
[Historical Local Checkpoints](../ACCEPTANCE_TRACE.md#historical-local-checkpoints).
Installed skill copies are distributions: they do not prove automatic selection
or adoption by existing sessions.

Launchpad adoption is target-owned. Preserve the existing checkout under
`local/worktrees/launchpad-verification-artifacts`: Launchpad pins its exact
commit, and that commit is not on `main` or the remote. Leave it in place until
the target owner authorizes an exact successor pin and caller change and the
target's current acceptance inputs are revalidated against it. Office, protected
inputs, remote, Hosted and release remain outside this local handoff.

Use the manifest's `handoff` conditional group for this file. Before continuing,
re-read `STATUS.md`, run the verification plan for the intended diff, and
report commands not executed as `NOT RUN`.
