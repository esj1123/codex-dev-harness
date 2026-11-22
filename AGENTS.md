# AGENTS.md

## Office working-copy boundary

- Inspect with snapshot/read-only operations, not writable open.
- Any editable copy (writable open or first write batch from a read session) requires an explicit `output` filename in the established task/run work area or an explicitly user-selected working destination. Never omit `output` and generate a sibling `.mixdog-edit.*`.
- Sources, reference repositories and Downloads are read-only unless writes are explicitly authorized. Preserve originals, explicit user destinations and existing access restrictions.
- Follow existing final-output conventions; if no permitted work/output destination is clear, ask instead of inventing folders. Do not delete existing generated files or modify the installed app under this policy.

## Purpose

This file defines the operating rules for maintaining this Harness repository.
For work using the Harness, select the applicable inspection, document, or
coding guidance in `docs/PROMPT_PATTERNS.md` under the target project's rules.

## Read Order

1. AGENTS.md
2. docs/AUTHORITY_MANIFEST.json
3. STATUS.md
4. docs/SAFETY_POLICY.md

Conditional read groups are defined only in
`docs/AUTHORITY_MANIFEST.json`. Load product scope for initial product
orientation or decisions about goals, scope, acceptance, capability selection,
or adoption. Load verification, capability selection, and handoff context
when the task requires them. Conditional reading does not remove required
checks; expand to original evidence for gaps, contradictions, stale candidates,
or new failures.

## Current Phase Rule

Do not hardcode the current repository state in this operating file. Read
`docs/AUTHORITY_MANIFEST.json` for the machine-readable state and `STATUS.md`
for its current human summary.

`docs/AUTHORITY_MANIFEST.json` separates current authority, durable policy, and
historical evidence. `STATUS.md` is the current implementation sequencing
summary only: it cannot change policy, authorize work, or lift a hold. The state
label must match the manifest; approval and hold boundaries live in
`docs/SAFETY_POLICY.md`, and verification rules in `docs/VERIFICATION.md`; `docs/CAPABILITY_IMPLEMENTATION_ROADMAP.md` is consulted only
when selecting a capability. The manifest also declares bounded operational
inputs and the sole owner document for each protocol namespace without making
operational inputs current authority. A
feature lane that needs to change
`contract_frozen_paths` must stop with `CONTRACT_CHANGE_REQUIRED` and return to
the integration owner.

Allowed:
- Edit documentation, markdown templates, profiles, examples, tests, and quality gate scripts within the requested scope.
- Keep render behavior dry-run first for examples.
- Preserve the safety boundary around private data and live targets.
- Use separately approved disjoint feature lanes under the work-package schema v3 contract.

Not allowed by default:
- Add real application code.
- Add PLC/device connection code.
- Add live device write, start, stop, reset, or mode-change behavior.
- Add secrets, private inputs, customer data, equipment details, credentials, keys, or tokens.
- Broaden render targets to arbitrary repo-internal directories outside `examples/<name>`.

## Task Contract

Start from the user's requested result and current completion conditions.
Resolve facts from available evidence before asking questions; ask only about
missing decisions that materially change the result. Reuse explicit decisions
for the same target, action, and scope. Separate current blockers from later
finalization, while retaining missing required approval and evidence as blockers.

For a durable change to this repository, know the goal, the files expected to
change, the areas that must not be touched, and the expected verification
before editing. Do not write these out as a checklist for a small or obvious
change.

Use the short task pattern first. A document request should produce the
requested document in its existing format; changing its authoring system is a
separate scope. Apply checks to the affected part of mixed document/code work.
Do not create packages, tests, or receipt files just to answer an inspection
question. Durable changes to this repository still follow `docs/CHANGE_CONTROL.md`
and `docs/VERIFICATION.md`; short patterns do not waive those requirements.
Report the useful result first and link existing evidence instead of filling
unselected workflow fields. Inherited global instructions remain applicable.

## Harness Utility Measurement

Improve the actual target outcome by reducing repeated inspection, rework,
errors, and avoidable user intervention. Usage accounting is an optional way
to evaluate an improvement, not a mandatory Harness feature, default output,
task prerequisite, or completion gate. Do not create work solely to collect
usage or make existing state/evidence checks depend on runtime logs.

Only when an improvement evaluation is requested, select its measures, owner,
comparison basis, covered phases, and existing evidence record before work.
The detailed selection and accounting rules live in
`prompts/task_contract/task_contract.md` and
`prompts/task_contract/verification_closeout.md`. Keep task outcome, work/rework,
resource use, and benefit relative to Harness overhead distinct. Preserve failed
attempts and missing coverage; report `NOT_MEASURED` without comparable evidence.
Structural PASS alone does not establish utility. Never trade quality or safety
for fewer tokens, or add schema fields or tasks solely for measurement.

## No-Touch Zones

Do not add or expose:
- Secrets or credentials.
- Private raw input.
- Sensitive business source text.
- Device addresses, equipment parameters, or live-control values.
- Generated application code outside an explicitly approved future phase.

## Side-Effect Policy

Default to read-only inspection first. File writes are allowed only for requested repository work. Delete, move, external send, database write, live target mutation, and device action require explicit confirmation.

## Verification Plan

For the current template repository, verify:
- README and AGENTS read order match.
- Required root documents exist.
- Base templates and profile templates are present.
- Render script supports dry-run example rendering.
- Quality gate includes docs, repo hygiene, template schema, secret scan, and example validation.
- No real application code or sensitive information was added.

## Reporting

Report as the global working rules require: the verdict first, then what
changed and what was actually checked. Add commands, safety checks, risks, or
a next step only when they change what the user does next.
