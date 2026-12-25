# Work Package And Evidence Guide

## Purpose

Detailed contracts for parallel work packages, recorded executions, the evidence
reader, and usage evaluation. Ordinary inspection, document, and coding tasks do
not need this file; they use [the pipeline](PIPELINE.md) and the short templates
in `prompts/task_contract/`.

Use only the section the task or governing policy selects. Omitting unselected
sections does not waive a field or check required by an active contract. This
guide executes nothing and approves no side effects. `CHANGE_CONTROL.md` owns the
package schema, and `VERIFICATION.md` owns verification tier meaning.

## Work Package

Use for parallel work or a selected contract that requires a machine package.

- Package root: [same as repository / separate local control-plane root]
- Task ID: [safe task identifier]
- Schema version: [3]
- Lane: [contract / feature / integration]
- Base SHA: [40-character commit SHA]
- Contract basis SHA: [same 40-character commit SHA]
- Contract frozen paths: [shared exact repo-relative interface paths]
- Dependencies: [task IDs, or none]
- Read set: [exact repo-relative paths]
- Write set: [exact repo-relative paths]
- Generated outputs: [exact repo-relative paths, or none]
- Verification tier: [V0 / V1 / V2 / V3]
- Verification runtime ID: [safe runtime identity, for example python-3.12.13-pytest-9.0.3]
- Verification command IDs and exact argv: [command ID plus argument-list tokens]
- Declared side effects: [classes requested by this task]
- Approval reference: [safe reference, or none]

Record the task's acceptance scope as Markdown coordination metadata, not as new
package schema fields. Keep agent task IDs and package task IDs distinct. Feature
and contract lanes must not edit integration-only authority, workflow, gate,
golden, or artifact paths.

## Package Execution

For parallel work, save packages under ignored `local/work-packages/` and run:

```text
python scripts/work_package_conflict_check.py --repo-root . --package <PACKAGE_JSON> [--package <PACKAGE_JSON> ...] --json
```

For approved external packages, use a name relative to the control-plane root:

```text
python scripts/work_package_conflict_check.py --repo-root <TARGET_ROOT> --package-root <CONTROL_PLANE_ROOT> --package <PACKAGE_ROOT_RELATIVE_JSON> --json
```

Packages describe scope, not approval; structural PASS keeps
`authorization_status=NOT_AUTHENTICATED`.

Record `plan_digest`. After one coherent lane commit and focused verification, run:

```text
python scripts/work_package_postflight.py --repo-root . --package <PACKAGE_JSON> [--package <PACKAGE_JSON> ...] --task-id <TASK_ID> --verification-status PASS --verification-interpreter-id <INTERPRETER_ID> --completed-command-id <COMMAND_ID> --json
```

Postflight uses identical `--package-root` and package-relative name. No absolute
repo/package-root paths in packages or JSON evidence. Process exit, reason codes
and command IDs are the verification interface; stderr wording is diagnostic only.

Integration requires matching pre/postflight `plan_digest`, postflight `PASS`,
unchanged frozen contract and separate owner/side-effect approvals. A feature
change to frozen paths stops with `CONTRACT_CHANGE_REQUIRED` for a new basis.
No `PASS` for an omitted command, different runtime or owner-only rerun.

## Execution Ownership And Evidence

Keep one responsible owner for each write scope. Delegate independent outputs
or independent review when needed, using the smallest relevant context. Lead the
handoff with the goal, current candidate, write/no-touch scope, required reading,
reusable evidence, unresolved issues and next action, and link long background to
exact existing records. Select tool output before returning it: inspected scope,
verdict, mismatches or failures, and evidence locations. Retain necessary
originals. Record
model or reasoning settings only when the owner asks; they grant no authority.

Before async/delegated start, choose an existing-format result location. Retain
execution ID/state, internal exit and core result/evidence; recover empty bodies
by receipt. Candidate/refs precede review. Collisions get a new attempt; retain
receipts without regeneration or transcript copies.

Representatives are only for uncertain environment, call path or reproduction.
Control only an exactly owned run; a shared environment proves no ownership.
Permission or environment blocks need the actual remedy, not a different worker.

When the selected commands are the two standalone Harness checkers, apply the
sole caller example in
[Standalone checker JSON results](LOCAL_USAGE.md#standalone-checker-json-results)
and start with the candidate, actual and reported exits, checked JSON decision
and raw stdout/stderr evidence references. Expand original source or output for
gaps, failures, contradictions or staleness. The task and impact policy still
select the required verification tier and independent review.

## Optional Evidence Reader

When a task selects closeout mechanization, record the exact
package-root-relative evidence spec, physical target input root and optional
runtime root at actual start. Use `runtime: []` and omit the runtime root unless
usage evaluation is requested. Accounting is not a prerequisite for
state/evidence inspection, task execution or completion. The target owner
supplies selectors, state mappings, candidate SHA and receipt links. See
[Bounded closeout state and usage](LOCAL_USAGE.md#bounded-closeout-state-and-usage).

Append `--task-evidence-spec <SPEC_JSON>` and
`--task-evidence-input-root <TARGET_ROOT>` to the existing postflight invocation
at each selected closeout/handoff milestone, plus
`--task-evidence-runtime-root <RUNTIME_ROOT>` when the spec names runtime
sources. Spec location follows the same package root. This is a fixed reader,
not execution of commands from a package; do not discover logs or infer gates.
A valid pending target remains pending even when structural postflight passes; an
invalid projection blocks an otherwise passing postflight. Store only the
selected safe JSON in the existing task-owned evidence record when that write is
approved.

Lead with the concise decision output and retain process exit, spec/state SHA,
scope and reason codes in the existing task record. Link detailed JSON for
mismatches or follow-up inspection instead of repeatedly returning the entire
result. Target completion and mechanical consistency are separate results. A
broader aggregate `completion=false`, past status label or mechanical next-action
code alone does not establish a current blocker. Keep past unresolved
observations visible without silently changing them to PASS. The target owner
declares which gates are required for this task's acceptance; the reader does not
grant approval or decide that historical risks can be ignored, and its approval
status and completion calculation stay unchanged.

## Package And Workflow Basis

- Mechanical consistency: [candidate/input/receipt linkage result and aggregate
  selection scope; preserve reported completion and reason codes]
- Repository/path: [target path]
- Package location class: [same-root / external-local-control-plane]
- Basis ref or commit: [branch, tag, or commit]
- Work mode: [read-only, documentation-only, implementation, release record, other]
- Package task ID/lane: [package `task_id`] / [contract, feature, or integration]
- Agent task ID/state: [actual task ID] / [complete, blocked, or needs owner decision]
- Contract basis SHA: [40-character commit SHA]
- Contract frozen paths: [shared exact repo-relative paths]
- Declared verification tier: [V0 / V1 / V2 / V3]
- Verification runtime ID: [safe interpreter identity]
- Required/completed command IDs: [IDs only; no raw logs]
- Dependencies satisfied: [yes / no / not applicable]
- Plan digest: [SHA-256 from work-package preflight, or not applicable]
- Postflight status: [PASS / BLOCKED / FAIL / ENVIRONMENT BLOCKED / not applicable]
- Authorization status: [NOT_AUTHENTICATED plus separate approval evidence]
- Next-step authority: [ADVISORY / ADOPTED] (default: `ADVISORY`)
- Role: [coordination / retrieval / implementation / verification / review / integration]

## Verification Execution

Apply each field only to the selected execution. Hosted, timing, and utility
fields do not make those activities prerequisites for ordinary document work.

- Target repository safe alias: [redacted safe alias; no absolute path]
- Workflow repository identity: [safe owner/repository identity; no credentials]
- Harness workflow SHA: [40-character commit SHA]
- Harness Hosted executor/status/run: [github / PASS / FAIL / NOT RUN] / [workflow name and safe run ID]
- Target base/head SHA: [base SHA] / [head SHA]
- Target verification executor/status: [local / github] / [PASS / FAIL / NOT RUN / ENVIRONMENT BLOCKED]
- Target Hosted status/run: [PASS / FAIL / NOT RUN] / [workflow name and safe run ID, or reason]
- Verification scope: [focused / integration / extended]
- Reviewed coverage: [object/phase/ref and scoped verdict; unreviewed next inputs/commands or acceptance steps]
- Exact-SHA binding: [BOUND / NOT BOUND / not applicable]
- Setup/pytest/overall duration: [seconds] / [seconds] / [seconds]
- Artifact upload status: [NOT RUN / NONE / TRANSIENT EXPORT]
- Local Full status: [PASS / FAIL / NOT RUN] - [reason when NOT RUN]
- Actual findings: [defects found or none]
- False positives/false negatives: [observed items or none known]
- Manual judgment points: [decisions requiring human review]
- Local/remote baseline state: [local HEAD, reviewed remote ref, workflow head equality]
- Residual risk: [remaining uncertainty]
- Recovery/diagnosis/control, if applicable: [same-cause diagnosis; ownership;
  preselected async result location; ID/state/internal exit/core result/evidence
  or empty-body receipt; candidate/refs]

If target-repository Hosted evidence was not executed and bound to the target
head SHA, record Target Hosted status/run as `NOT RUN`; do not inherit the
Harness result. Harness Hosted PASS does not establish target-repository Hosted
PASS.

## Package Safety Checks

For work using a package, confirm:

- untracked files stayed within declared generated outputs
- work-package conflicts were checked before parallel execution
- preflight/postflight used identical package bytes and package-root class, and the same `plan_digest`
- exact verification runtime matched and every required command ID completed
- rename/delete and commit-count checks passed
- frozen paths unchanged, else stop with `CONTRACT_CHANGE_REQUIRED`
- only integration lane changed integration-only files
- structural PASS was not treated as authenticated approval
- no absolute repository, package-root, host, account or runtime paths in JSON evidence

## Next-Step Authority

Default is `ADVISORY`; `PASS`, `V2`, `V3`, postflight result, `plan_digest`, or a
recommendation neither adopts a next step nor authenticates authorization.

`ADOPTED` requires recorded:

- explicit owner decision;
- exact adopted ref/SHA;
- adopted `STATUS.md` basis;
- required cumulative verification disposition;
- required digest disposition; and
- integration-owner disposition.

A closeout, recommendation or branch-local `STATUS.md` cannot adopt itself.

## Optional Utility Evaluation

When measurement is requested for a work scope, including resumed or delegated
phases, name before work starts: the target outcome, candidate or selection
point, comparison basis, one measurement owner, the existing record, covered
participants and phases, and actual milestones. Usage accounting is optional, not
a mandatory Harness feature, default output or completion gate. Do not create
stages, cases, systems or tasks solely to measure them.

Update the record at actual start, verification, independent review, rework and
closeout transitions, covering coordination and handoff as well. Distinguish
accepted outcome quality, elapsed work/retries/rework/user interventions,
resource use across all phases, and benefit relative to Harness preparation and
verification effort. Select only useful diagnostic measures: first-pass
acceptance, defects or incorrect verdicts, authority failures, evidence
completeness and drift, preparation/review overhead, time to useful result or
recovery, avoidable human decisions, and actual cost when available. State each
selected measure's denominator and evidence source. Do not collapse them into one
score, trade quality or safety for fewer tokens, or infer zero errors from UNKNOWN
ground truth. Compare total effort per accepted outcome, retaining failed attempts.

Keep selected measures in the closeout and link original evidence instead of
copying logs. Identify the original usage source, unique event key,
participant/phase coverage, prefix SHA and cutoff. Sum non-overlapping response
usage once, or use explicit cumulative deltas for the same counter and
non-overlapping coverage; never add cumulative snapshots as increments or mix
both methods over the same usage. Cached input and reasoning output are subsets,
not additional totals. Do not repeat manual full-log selection or counter
subtraction. Call counts and app durations remain UNKNOWN unless independent
original evidence supplies them. Never treat token events, usage timestamp spans
or selected bytes as calls, active labor or token savings.

Preserve unexplained discrepancies and mark missing or later coverage and tokens
as `NOT MEASURED`; carry it to the next actual milestone without inventing a
measurement-only step. Make no savings claim or percentage without a defined
comparator; expected reductions in rework or total token use remain hypotheses to
observe. A reviewer of a requested measurement checks the named owner, actual
milestone records, coverage, source/key/cutoff, interval-versus-cumulative
accounting, retries, first-pass quality, defects and unexplained discrepancies.
