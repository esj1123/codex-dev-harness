# codex-dev-harness

Reusable guidance and project templates for AI/Codex inspection, document work,
and coding, with explicit scope and safety boundaries.

## Start From The Requested Result

For work in a target project, follow its instructions and choose the relevant
short pattern. Infer the route from the requested result; users need not fill
out a workflow questionnaire.

| Requested result | Start here |
|---|---|
| Explain, investigate, compare, or review | [Inspection and review](docs/PROMPT_PATTERNS.md#pattern-review-only-task) |
| Write or revise a document in its existing format | [Document work](docs/PROMPT_PATTERNS.md#pattern-documentation-only-task) |
| Author engineering content, derive a design, or coordinate related documents | [Engineering documents](docs/workflows/harness-engineering-documents/SKILL.md) |
| Create or revise an editable engineering drawing | [Engineering diagrams](docs/workflows/harness-engineering-diagrams/SKILL.md) |
| Review engineering adequacy, evidence, or change impact | [Engineering review](docs/workflows/harness-engineering-review/SKILL.md) |
| Change code or automation | [Implementation](docs/PROMPT_PATTERNS.md#pattern-implementation-task) |
| Initialize a new project | [Local usage and rendering](docs/LOCAL_USAGE.md); select a base template and an applicable technology profile |

Common guidance covers the goal, scope, existing decisions, protected inputs,
necessary checks, and useful result. More detailed contracts are conditional;
using a template does not require every Harness tool or evidence field.

The three optional engineering skills share one repository source for Codex and
Claude. See [workflow selection and installation](docs/PROMPT_PATTERNS.md#optional-workflow-skills)
for triggers, personal installation paths, and the deferred education and legacy
analysis designs. Installing a skill does not change a project's documents or pin.
Select only the document family, design perspective, stage and file guidance
needed by the task. Electrical/I/O and CAD are conditional specializations;
ordinary edits do not require a design pipeline or independent review by default.

For changes to the Harness itself, use the Read Order below, then
[change control](docs/CHANGE_CONTROL.md) and [verification](docs/VERIFICATION.md).
These repository maintenance checks are distinct from a target document's
content and acceptance checks.

## Current State

The repository has moved beyond the historical P0 docs-only baseline. It currently includes:

- Root contract documents.
- Base markdown templates.
- Profile templates for `python_cli`, `csharp_desktop`, and `plc_or_device_tool`.
- A config-driven render script.
- A base quality gate.
- Minimal example skeletons under `examples/`.
- Tests for render and gate behavior.
- A compact capability-selection roadmap that records implemented, held, and
  candidate capabilities without duplicating phase history.
- Work-package v3 preflight/postflight controls with case-insensitive and
  parent/child path conflict detection, frozen contract surfaces, and explicit
  non-authentication of structural PASS results.
- Optional Agent Quality code with structural evidence, currently
  `FROZEN / NOT_ADOPTED`. Hermes/MCP is held; Local RAG is advisory and frozen.
  These are outside the default task route; `STATUS.md` owns their current state.
- A completed first greenfield application pilot proving two disjoint feature
  lanes, integration, synthetic E2E evaluation, and cleanup.

No downstream application code, PLC/device code, live target configuration,
secrets, or private raw input is included in this harness repository.

## Historical P0 Scope

P0 was the initial docs-only baseline.

In scope at P0:
- Define the baseline repo contract.
- Define read order and AI/Codex operating rules.
- Define product, MVP, roadmap, status, acceptance trace, safety, verification, and handoff documents.
- Provide base markdown templates.

Out of scope at P0:
- Render scripts.
- Quality gate implementation.
- Example projects.
- Real application code.
- Secrets, private inputs, or live system configuration.

Those items are no longer described as current absence. Render script, quality gate, profile templates, and example skeletons now exist.

## Read Order

1. AGENTS.md
2. docs/AUTHORITY_MANIFEST.json
3. STATUS.md
4. docs/SAFETY_POLICY.md

Load the manifest's conditional groups only when needed:

- product scope: `PRODUCT.md`, `MVP.md` for initial product orientation or
  decisions about goals, scope, acceptance, capability selection, or adoption
- verification: `docs/VERIFICATION.md`, `docs/CI_POLICY.md`
- capability selection: `docs/CAPABILITY_IMPLEMENTATION_ROADMAP.md`
- handoff: `docs/AI_HANDOFF.md`

Conditional reading does not remove required checks; expand to original
evidence for gaps, contradictions, stale candidates, or new failures.

The manifest also lists bounded operational inputs used by specific tools.
Other unlisted documents are non-authoritative reference material.

## Repository Structure

| Role | Existing location and use |
|---|---|
| Product and maintenance authority | Root contracts and `docs/AUTHORITY_MANIFEST.json`; `STATUS.md` owns current sequencing |
| Work guidance | `docs/PROMPT_PATTERNS.md` and `prompts/task_contract/`; short patterns first, detailed sections when applicable |
| Project initialization | `templates/`, `profiles/`, `examples/`, and `template.config.example.yml`; profiles describe technology environments |
| Execution and verification tools | `scripts/`, `scripts/gates/`, `tests/`, `evals/`, and `.github/workflows/`; use for the selected implementation or maintenance scope |
| Policies, optional capabilities, and history | `docs/`; follow the existing manifest classifications and capability states |
| Release and audit evidence | `artifacts/` and `audits/`; retain the original source basis and approval limits |
| Local task records | Ignored `local/`; keep necessary existing-format evidence without adding a new tracking system |

Historical P0 templates remain supported initialization assets. Historical
evidence, optional functions, and held capabilities have different roles;
their age alone is not a reason to remove or activate them.

## Core Principles

- One-agent-first: begin with one accountable AI/Codex worker before adding orchestration.
- Read-only first: inspect and summarize before changing files.
- Explicit side-effect boundary: live writes, deletes, moves, external sends, database writes, and device actions require explicit confirmation.
- Relevant verification: check the requested result and affected surface; apply repository integration checks when its policy requires them.
- Private data protection: use synthetic fixtures and summaries instead of private raw input.
- Concise closeout: report the result, changes, checks, and remaining decisions; create a separate receipt file only when required by the task or policy.
- Authority separation: the manifest distinguishes current authority, durable
  policy, and historical evidence before work is planned.

## Read-Only Validation

For an approved Hosted integration task, the operating loop is Local Quick, an approved non-force push of the
reviewed exact SHA, Hosted Integration Verify for that SHA, and a comparable
closeout. Verification scope, executor, source binding, and evidence export are
independent attributes; `V3` is hosted exact-SHA evidence, not the next product
version. A hosted run that executes the complete integration command set may
satisfy the V2 integration scope without duplicating the Full run locally.
Push and workflow dispatch remain separate approval-gated side effects.
Use the `Core` lane for the official
`LOCAL_INTEGRATION (V2)` pytest scope. The no-argument `Full` lane remains the
compatible extended regression superset. Tier meaning is defined only in
`docs/VERIFICATION.md`:

- `python --version`
- `python -m pip install --require-hashes --only-binary=:all: -r requirements-dev.lock`
- `python -m pip check`
- `powershell -ExecutionPolicy Bypass -File scripts/run_local_verify.ps1 -Lane Routine -PytestBaseTempRoot D:\Codex\_tmp`
- `powershell -ExecutionPolicy Bypass -File scripts/run_local_verify.ps1 -Lane Core -PytestBaseTempRoot D:\Codex\_tmp`
- extended regression: `powershell -ExecutionPolicy Bypass -File scripts/run_local_verify.ps1 -Lane Full -PytestBaseTempRoot D:\Codex\_tmp`

The wrapper runs the selected Routine, Core, or Full pytest lane, standalone
eval without report flags, the eight core
quality gates, and the three profile dry-runs. Impact planning may additionally
require checksum, corpus, render, or focused checks. On this Windows workspace,
pass the existing parent as shown. Keep the printed `Pytest basetemp:` path for
[run closeout](docs/VERIFICATION.md#windows-local-test-closeout); the wrapper
removes only verified run trees after all checks pass. Verification may write
runner-side temporary files, but it does not mutate tracked files, Git refs, or
remotes.

## Artifact-Writing Release Verification

`scripts/run_release_verify.ps1` is a separate, explicit artifact-writing
workflow. It first calls the standing local verification wrapper and then
generates approved release evidence under `artifacts/`. Run it only when the
task explicitly authorizes those artifact writes. It does not publish a
release, move tags, sign artifacts, create archives, or install workflows.
`STATUS.md` is the sole current-state authority for the tracked release bundle.
Keep its source-basis commit, artifact-containing commit, local Git availability,
transient transport context, and publication state distinct.

Python runtime and dependency reproducibility are documented in
`docs/PYTHON_RUNTIME_POLICY.md`. The local verification runtime is pinned in
`.python-version`, direct development dependencies are declared in
`requirements-dev.txt`, and exact local verification pins are recorded in
`requirements-dev.lock`. Exact verification installs are hash-checked and
restricted to the approved binary wheels.

CI policy is documented in `docs/CI_POLICY.md`. The repository includes the
manual read-only `.github/workflows/local-verify.yml` Hosted Integration Verify
workflow. It uses `workflow_dispatch` with a required exact commit SHA and
`contents: read`. Here, read-only describes repository permissions and the
absence of tracked-file, ref, or remote mutation; normal runner filesystem
writes still occur. It performs no artifact upload.

The owner has selected a bounded `manual_github_release_evidence_export`
extension at `.github/workflows/release-evidence-export.yml`. It allows only a
separate exact-SHA, manual, one-day evidence transport after explicit approval
and is not a verification result. It does not authorize an automatic trigger,
tag, GitHub Release, signing, publication, deployment, secret use, or
`origin/main` mutation.

## Local-First Usage

The intended baseline workflow is local-first:
- clone the repository
- install development requirements
- run local verification
- preview example rendering (no flag or `--dry-run`)
- review expected target paths
- apply generated docs to a separate target project only after review with
  explicit `--apply`

See `docs/LOCAL_USAGE.md` for the full local usage flow and `docs/LOCAL_RELEASE_PACKAGE.md` for local package boundaries.

CI remains approval-gated and is not a baseline runtime requirement. The
installed Hosted Integration Verify workflow is the baseline hosted
verification path. The separate manual transient release-evidence export
workflow remains approval-gated; broader triggers, required checks, durable
artifact distribution, release publication, and deployment remain separately
approval-gated. See `STATUS.md` for its current implementation state.

## AI Readiness Scanner

`AI_Readiness_Scanner_v0` is a standalone local read-only scanner for checking
whether a repository has enough purpose, AI operating rules, safety boundaries,
verification, evidence discipline, and next-action clarity for AI-assisted
work.

Run from the repository root:

- `python scripts/ai_readiness_scanner.py .`
- `python scripts/ai_readiness_scanner.py --json .`

If bare `python.exe` is blocked in a Codex desktop Windows shell, use the
documented local verification runtime selected by `scripts/run_local_verify.ps1`
and recorded in `docs/PYTHON_RUNTIME_POLICY.md`.

The scanner prints Markdown by default and JSON with `--json`. It is not wired
into `scripts/quality_gate.py`, does not write generated reports, does not run
target repository scripts, and does not authorize implementation work. Domain
risk flags are conservative path-level indicators for review; they are not
automatic failures.

## Security

Report suspected vulnerabilities through the private process in
[`SECURITY.md`](SECURITY.md). Do not disclose vulnerability details in a public
issue.

## License

This repository is licensed under the [MIT License](LICENSE). That license
applies to the harness repository itself; a rendered or adapted downstream
project must select and record its own license.
