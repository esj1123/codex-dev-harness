# ACCEPTANCE_TRACE.md

## Purpose

Acceptance trace links each requirement to evidence. It is different from runtime trace. Runtime trace records execution flow; acceptance trace records whether a requirement is satisfied.

## Categories

- product_contract.
- scope_contract.
- runtime_contract.
- safety_contract.
- side_effect_contract.
- quality_gate.
- repo_hygiene.
- security_contract.

## Trace Authority

Current authority classes and default read order are defined by
`docs/AUTHORITY_MANIFEST.json`; current sequencing is defined by `STATUS.md`.

Records AT-001 through AT-282 and the earlier local checkpoints are historical
evidence for their own source commits. They were moved out of the tree so this
repository stays a standalone pipeline reference. Read them in Git history:

`git show 2da190f:ACCEPTANCE_TRACE.md`

## Trace Table

Use this format when a change needs a requirement-to-evidence record.

| trace_id | phase | category | requirement | evidence | evidence_path | status | notes |
|---|---|---|---|---|---|---|---|
