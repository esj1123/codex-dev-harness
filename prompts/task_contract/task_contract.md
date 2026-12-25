# Task Contract Prompt

Step 1 of [the pipeline](../../docs/PIPELINE.md). Use the short workflow in
`docs/PROMPT_PATTERNS.md` first, and this template only when the task needs more
detail. Copy only applicable sections. Do not create packages, tests, or receipt
files merely to fill it, or ask the user to complete it for you.

This documentation template executes nothing and cannot override project policy
or approval.

## Goal

[Describe the concrete outcome required.]

- Completion: [what will be observable when this is done]
- Already approved: [latest explicit decision, action, target and scope; none or
  unverified if unavailable]
- Interim decisions to keep: [decision and its limits; or none]
- Current blockers: [unmet condition required for this task's acceptance; or none]
- Later finalization: [open item and responsible owner; or none]

Derive expected results from requirements, templates or contracts; never adjust
them just to pass output. Resolve available facts first and ask only about
missing decisions that materially change the output.

## Target Repo / Path

- Repository: [repo name or URL]
- Local path: [absolute or repo-relative path]
- Basis ref or commit, if relevant: [branch, tag, or commit]

## Write Scope

Choose one:

- Read-only. Do not edit files.
- Documentation-only writes.
- Code/test writes within the allowed files below.
- Other: [describe and require explicit approval]

## Allowed Files

- [file or directory]
- [file or directory]

## Forbidden Files / Actions

- Edit only allowed files.
- No unrelated refactors.
- No deletion, moving, destructive replacement, or force-write beyond explicit approval.
- CI workflow changes need separate approval.
- Release artifacts need separate approval.
- Eval, audit logging, RAG, application, device or live-write additions need separate approval.
- No secrets, private raw input, sensitive source text, equipment details, live parameters or credentials.

## Verification Commands

Select checks from the requested result and applicable policy:

- Inspection: answer supported by relevant evidence, with uncertainty identified.
- Document work: content, existing format, sources, decisions, and current open items.
- Coding: affected behavior and dependencies, plus required integration checks.
- Harness maintenance: the tier and cumulative checks required by `docs/VERIFICATION.md`.

Declare executable commands only when applicable. For selected commands that
were not run, report `NOT RUN` or `ENVIRONMENT BLOCKED` with the reason.
Mixed work uses the relevant checks for each affected surface.

Reuse a completed verification only for its recorded candidate, input, command,
runtime and acceptance scope. A changed dependency, incomplete scope or new
finding requires the affected checks again. A hash match or summary alone cannot
replace required native or independent review.

## Side-Effect Approval Boundary

The following actions require explicit human approval before execution. Reuse
existing approval for the same target, action, and scope; do not ask again solely
because the task resumed. Requested edits within scope are not a new approval step:

- external sends, messages, notifications, or publication
- deletion, move, destructive replacement, force, or broad filesystem changes
- commit, push, merge, or deployment, unless the approved task already names it
- dependency installation or environment mutation outside the requested scope
- tag creation, tag movement, release publication, manifest/checksum/SBOM/provenance generation
- workflow installation or external service changes
- database mutation, live target mutation, PLC/device write, start, stop, reset, or mode change

## Completion Report Format

1. Requested result and relevant file changes
2. Checks and their scope, including any unmet required condition
3. Remaining decisions, risks, and next action, if any

Keep the report concise; link existing evidence and omit unselected workflow fields.

Parallel work packages, recorded executions, and usage evaluation have their own
contracts in [the work package guide](../../docs/WORK_PACKAGE_GUIDE.md).
