# VERIFICATION.md

## Purpose

Define verification expectations for this template repository.

This document is the sole normative authority for the `verification_tier`
namespace. `docs/AUTHORITY_MANIFEST.json` owns the namespace-to-document
routing. Other current documents may describe where a tier runs or report its
current result, but they must not redefine the tier contract.

## Verification Tiers

### Applicability

These tiers govern the selected Harness repository or work-package verification
contract. They do not require Core pytest for every document produced using the
Harness. Inspection checks whether the question is answered from relevant
evidence. Target document work checks content, format, sources, applicable
decisions, and current acceptance. Coding checks changed behavior and affected
dependencies. Mixed work applies the relevant checks to each changed surface.

Durable Harness changes, including reusable prompts and generated templates,
retain their impact-selected integration requirements. No short pattern, task
label, or absence of runtime-code changes waives a required check. Reuse prior
results only within their recorded candidate, input, command, runtime, and
acceptance scope; run the required cumulative checks for a new candidate.

### Completion Reports And Change Impact

Reporting form and verification level are separate decisions. Use this table
for the report; choose the checks from the actual change impact below it.

| Work form | Completion report |
|---|---|
| Read-only discussion or review | Answer with relevant evidence and uncertainty; no receipt file or tests solely for discussion. |
| Uncommitted document or skill edit | Report changed files, checks performed and unresolved items in the answer; no closeout JSON or postflight. |
| Committed integration | Retain the applicable integration/package and cumulative verification procedure. |
| Deployment or release | Retain the separately authorized deployment/release procedure. |

An uncommitted policy edit can still require V2; a lightweight report does not
lower its checks. A single-writer maintenance task may use an existing short
Markdown record when continuity is useful, without creating a JSON package,
postflight or duplicate receipts just to report completion. Existing selected
package contracts still apply; this does not change their schema or checker.

Existing skill bodies/references and STATUS progress-only updates use V1
focused checks. For prose, inspect the changed content and applicable links;
pytest is only needed for affected executable behavior or a relevant gate.
The Routine wrapper is optional broader feedback, not a prerequisite for V1.
New or removed skill entrypoints (including renames), skill registration and
central policy changes require V2 integration. Changes to authority, safety or
verification contracts remain V2 even when they are Markdown or uncommitted.
The path planner is advisory: a policy change disguised as progress or ordinary
guidance must be placed in its policy owner and evaluated at V2.

STATUS contains current observations and next work only. Its machine state is
checked against the manifest; approval/hold meaning belongs in AGENTS, the
manifest or SAFETY_POLICY, and verification meaning in this document. These
owners remain V2 paths. No content classifier guesses whether a STATUS sentence
grants permission.

Independent review of Harness maintenance is the default for changes to scripts,
gates, schemas or authority meaning, and whenever the user or project requires
it. These are examples, not a closed risk list: consider consequence, affected
interfaces and unresolved uncertainty. A stage label alone neither requires
nor exempts a review. Ordinary progress and skill prose edits use author
self-checks unless their actual risk calls for independent review.

### Tier Contract

| Machine ID | Semantic name | Required evidence |
|---|---|---|
| `V0` | `CONTRACT_SCOPE` | Applicable work-package validation, base-SHA and allowed-file review, and `git diff --check` (package validation applies only when a package is required). |
| `V1` | `FOCUSED_FEATURE` | `CONTRACT_SCOPE (V0)` plus focused verification for the declared change. |
| `V2` | `LOCAL_INTEGRATION` | Core pytest, no-report standalone eval, all core quality gates, and every impact-required extra. |
| `V3` | `HOSTED_EXACT_SHA` | One approved push and one successful GitHub `verify` run bound to the final exact SHA. |

Machine-readable work packages continue to use only `V0`, `V1`, `V2`, or
`V3` in `verification_tier`. The semantic names make the trust claim explicit;
they do not replace or migrate those enum values. Work-package schema versions,
release provenance schemas, and Agent Quality run schemas are separate
namespaces and do not imply a verification tier.

Planner command IDs describe applicable checks, not a requirement to create a
package. Pass `--package-selected` only for a task using a work package; only
then does the planner require `work_package_preflight`. The flag declares task
context, not package validity or approval. Selected package checks remain
mandatory for their own contract. Without a package, retain scope/base review,
diff checks and impact-selected checks. For prose-only V1, `allowed_file_review`
includes changed-content and applicable-link review; `focused_pytest` is added
by executable/test rules, not by the V1 tier alone.
JSON keys and command contracts are unchanged. Consumers use the returned
applicable IDs; preflight is omitted without the flag even for older maps.
The selected head still supplies its own map, so historical heads retain their
historical path/test rules; the planner does not read uncommitted map edits.

The tier identifier is not a product-version sequence. Verification work has
four independent attributes: scope (`focused`, `integration`, or `extended`),
executor (`local` or `github`), source binding (`worktree` or exact commit SHA),
and evidence export (`none` or separately approved transient export). `V3`
means that the integration command set passed on GitHub while bound to the
final exact SHA. When that command set contains every V2-required command, the
hosted PASS satisfies the V2 integration scope without a separate local Full
run. It adds hosted reproducibility and SHA binding; it does not add a product
capability, release, publication, or deployment claim.

The V2 core is always `core_pytest`, `standalone_eval`, and `quality_gate`.
`full_pytest` remains the extended regression command and is added for pytest
infrastructure, dependency-lock, common-validator, or unclassified-path
changes.
Checksum verification, corpus digest checking, and relevant render dry-runs are
impact-required extras represented by `checksum_verify`,
`corpus_digest_check`, and `render_dry_runs`. The advisory operational
projection in `docs/VERIFICATION_IMPACT_MAP.json` must remain synchronized with
this contract but cannot override it, execute commands, or grant approval.
A feature lane may close at `FOCUSED_FEATURE (V1)`, but acceptance into an
integration branch does not lower the cumulative requirement: the integration
owner applies the impact planner to the complete base-to-tip diff and discharges
at least `LOCAL_INTEGRATION (V2)` when that cumulative diff requires V2.

## External Control-Plane Packages

Work-package preflight and postflight may read a package from a separately
declared local `--package-root` while observing Git only in `--repo-root`.
Omitting `--package-root` preserves the existing same-root behavior. External
package location does not change work-package schema version `3`, the selected
verification tier, the package bytes, or the resulting `plan_digest`.

Downstream pilot packages and safe closeout summaries may be retained under
ignored `local/downstream-pilots/<safe-target-alias>/`. They are local control-
plane evidence only. They must not contain absolute paths, host or account
identifiers, runtime executable paths, raw commands or logs, prompts,
transcripts, private operational data, Office/source content, or generated
downstream source. Structural `PASS` remains distinct from authenticated
approval, integration, release, or deployment.

## Current Verification Checklist

- Requested files exist.
- README and AGENTS read order match.
- Historical P0 docs-only scope is described as completed baseline.
- Render script exists and supports dry-run rendering.
- Quality gate implementation exists.
- Required root documents exist.
- Base templates exist.
- Profile templates exist.
- Example skeletons exist.
- Example skeletons include profile safety policy files.
- PLC/device example explicitly prohibits live device write and equipment detail exposure.
- No real application code exists.
- No real PLC/device code exists.
- No secrets or private data are included.

## Local Verification Flow

Select the lane from the task's required scope. On this Windows workspace,
pass the existing `D:\Codex\_tmp` parent for every local lane. For official
Core integration:

`powershell -ExecutionPolicy Bypass -File scripts/run_local_verify.ps1 -Lane Core -PytestBaseTempRoot D:\Codex\_tmp`

Before choosing a verification lane, the same wrapper can emit a read-only
environment diagnostic and exit:

`powershell -ExecutionPolicy Bypass -File scripts/run_local_verify.ps1 -EnvironmentOnly -Json -PytestBaseTempRoot D:\Codex\_tmp`

This mode performs candidate environment checks only. It does not run pytest,
standalone eval, the quality gate, or render dry-runs, and it does not install,
repair, or persist an environment. Its path-free JSON contains a safe candidate
class, interpreter ID, executable hash, Python and pytest identity, lock and pip
status, basetemp readiness, bounded reason codes, and
`performed_actions: []`. A diagnostic `PASS` is executor readiness evidence,
not `FOCUSED_FEATURE (V1)`, `LOCAL_INTEGRATION (V2)`, approval, or
authorization.

`-PytestBaseTempRoot` takes an existing absolute directory outside the
repository with no reparse points in its path. The wrapper selects a unique,
initially nonexistent child and passes **only the child** to pytest as
`--basetemp`. The Harness hook creates it exclusively, rejecting existing paths. Relative,
missing, repository-internal, empty, and reparse-point roots fail before Python
selection during a verification run. In `EnvironmentOnly` mode those inputs
produce a path-free `PYTEST_BASETEMP_ROOT_INVALID` result and no child is
created. The diagnostic also checks the default parent, `D:\Codex\_tmp`
on local Windows or `RUNNER_TEMP` on hosted Windows. Only that parent or a
directory below it is allowed. If the root is unavailable, stop and report
the blocker. The wrapper disables pytest's cache provider.

The wrapper runs the selected pytest lane with the 50 slowest durations and skip reasons,
the no-report standalone eval, the quality gate, and all three example render
dry-runs in that order. It does not write rendered files and does not use
`--force`. Tests and tools may still write runner-side temporary files;
verification does not claim a zero-filesystem-write execution.

The default lane remains `Full` for CLI compatibility and supplies the
extended regression superset, including optional/held tests:

`powershell -ExecutionPolicy Bypass -File scripts/run_local_verify.ps1 -Lane Full -PytestBaseTempRoot D:\Codex\_tmp`

For faster, non-authoritative local feedback, select the explicit `Routine`
lane:

`powershell -ExecutionPolicy Bypass -File scripts/run_local_verify.ps1 -Lane Routine -PytestBaseTempRoot D:\Codex\_tmp`

`Routine` runs the same environment verification, standalone eval, core
quality gate, and three render dry-runs. Its pytest step excludes only the
exact test files declared in `$RoutineHeldTestFiles` for the frozen Agent
Quality and Local RAG surfaces and the held Hermes/MCP surfaces. It does not
exclude release planning, downstream validation, or other core tests. The
declaration uses exact file paths rather than filename patterns, so a new test
is included in both lanes unless the integration owner explicitly adds it to
the held list. A missing declared held file fails closed instead of silently
changing Routine coverage.


Central collection policy in `tests/conftest.py` marks the 56 test modules as
core or one of `optional_agent_quality`, `optional_hermes_mcp`, and
`optional_local_rag`; `pytest.ini` registers those markers. Core excludes the
three optional categories. Routine preserves its exact 29-file ignore contract,
and Full collects all categories. Hosted Core has a 15-minute overall target and
local Routine has a 5-minute target. The first optimization response to a miss
is review of `--durations=50` fixture and Git-subprocess costs; deterministic
sharding is considered only if hosted Core still exceeds 15 minutes.

Routine PASS is local feedback, not standalone `LOCAL_INTEGRATION (V2)`,
release, or promotion evidence. For a hosted integration package, Routine may
be the local pre-push check when the exact-SHA GitHub workflow subsequently
runs and passes every required integration command. A local-only integration
still requires the declared local integration command set. No workflow result
authenticates approval or authorizes a push.

Before selecting Python, the wrapper removes ambient `PYTEST_ADDOPTS`,
`PYTEST_PLUGINS`, and `PYTHONPATH`, then disables third-party pytest plugin
autoload. The test session also isolates temporary Git repositories from
global config, signing, hooks, and interactive credential prompts. Platform
skips are limited to the reviewed node-and-reason policy in `tests/conftest.py`.

### Windows local test closeout

1. Keep the exact `Pytest basetemp:` path from text output or the fresh path
   selected for a direct pytest run. For [JSON runs](LOCAL_USAGE.md#structured-execution-result),
   use a dedicated per-invocation parent. A planned path may never be created.
2. Only private synthetic outputs belong in these trees. Never place external
   inputs, user work, recovery data or required evidence there. The wrapper
   waits for child exit and all checks through the final render dry-run.
   Release verification defers closeout through checksum verification.
3. On success, the tool checks creation identities and the sealed inventory
   including file hashes before removing individual entries and empty
   directories. On failure, interruption, unknown ownership, replacement,
   links or unexpected entries preserve the tree and check stderr for paths.
   Never sweep earlier runs or recursively delete the shared parent.
   Verify absence and retained material; report leftovers with path, known
   size and reason. The wrapper never removes the caller's parent.

## Read-Only CI Verification Flow

The owner-approved first CI implementation target is installed at:

`.github/workflows/local-verify.yml`

The workflow is manual-only through `workflow_dispatch` and uses
`permissions: contents: read`. Dispatch requires a lowercase 40-character
`expected_sha`; checkout uses that ref and asserts the observed HEAD before
running checks. It mirrors the non-release local verification subset:

- `python -m pytest tests -m "not optional_agent_quality and not optional_hermes_mcp and not optional_local_rag" --durations=50 -rs`
- `python scripts/run_eval.py`
- `python scripts/quality_gate.py`
- `python scripts/render_template.py --config examples/python_cli_minimal/template.config.yml --target examples/python_cli_minimal --dry-run`
- `python scripts/render_template.py --config examples/csharp_desktop_minimal/template.config.yml --target examples/csharp_desktop_minimal --dry-run`
- `python scripts/render_template.py --config examples/plc_tool_minimal/template.config.yml --target examples/plc_tool_minimal --dry-run`

It keys the setup-python pip cache to `requirements-dev.lock`, installs the
exact development set with `--require-hashes --only-binary=:all:`, runs
`python -m pip check`, and uses
Python `3.12.10`, the final Python 3.12 release
with Windows binary installers. `LOCAL_INTEGRATION (V2)` and
`HOSTED_EXACT_SHA (V3)` both require that exact patch version as declared in
`.python-version`.
Third-party actions are pinned to immutable commit SHAs, checkout credentials
are not persisted, and the workflow retains only `contents: read`.
In this document, read-only CI means read-only repository permissions plus no
tracked-file, ref, tag, release, or remote mutation. Checkout, environment
creation, dependency installation, and tests still write to the ephemeral
runner filesystem.

The eval step is console-only and runs without report flags after pytest and
before the quality gate. A nonzero eval exit fails only that manually dispatched
workflow run. It does not create a required check or release-blocking policy.

The workflow does not run release verification, generate release or eval report
artifacts, upload artifacts, publish releases, sign artifacts, move tags,
deploy, check out downstream repositories, run RAG/index tooling, run audit
automation, run MCP/Hermes code, or perform live-write behavior.

The separately installed `.github/workflows/release-evidence-export.yml`
workflow owns the approval-gated transient export path. It uses the same
exact-SHA binding, runs the approved release wrapper with a hosted evidence
context, uploads only the six approved files for one day, and returns them for
isolated local validation and commit. The export workflow is not a
`HOSTED_EXACT_SHA (V3)` result, publication, release, tag, signing, deployment,
or `origin/main` mutation. `STATUS.md` records the export capability's current
implementation state without storing workflow run IDs.

## Local Release Verification Flow

Recommended release evidence command:

`powershell -ExecutionPolicy Bypass -File scripts/run_release_verify.ps1`

The release wrapper is local-only. It runs, in order:

1. fail-closed clean tracked/untracked Git tree check
2. `scripts/run_local_verify.ps1`
3. `scripts/generate_manifest.py` from regular blobs in the exact `HEAD` tree
4. refresh `artifacts/eval-report.json` if that optional artifact is present
5. `scripts/generate_sbom.py`, if present
6. `scripts/generate_provenance.py`, if present
7. final checksum generation using the current full-bundle checksum policy
8. read-only `scripts/generate_checksums.py --verify`

There is no intermediate checksum. Provenance records the same canonical-LF
SHA-256 digests used by the final checksum for the manifest and present SBOM
products, excludes the checksum file and itself, and the final
checksum is written only after provenance. The checksum step is strict for the
current local release evidence bundle and covers all present release evidence
artifacts except `artifacts/checksums.sha256` itself. The following verify step
recomputes canonical LF hashes without writing and must match every entry. The
expected strict set is
`artifacts/release-manifest.json`, `artifacts/sbom.spdx.json`,
`artifacts/sbom.cdx.json`, and `artifacts/provenance.intoto.jsonl`.
If `artifacts/eval-report.json` is present when the wrapper runs, the wrapper
explicitly regenerates it after manifest generation and before the final
checksum. If it is absent, report generation is skipped and it is not included.

Optional steps are reported as `SKIPPED` with a reason when their scripts are
absent. The wrapper prints generated artifact paths and a PASS/FAIL/SKIPPED
summary. It does not call external services, publish or upload artifacts, create
or move tags, sign artifacts, create release archives, or install CI workflows.

Regenerating release evidence artifacts is a local write to `artifacts/` only.
It does not publish, sign, tag, archive, upload, or release anything.

If generated artifacts are committed, the manifest source-basis commit recorded
as `git_commit` may differ from the later artifact-containing commit. This is
expected for committed generated evidence. Verification closeout should record
that distinction honestly instead of treating it as a failure:

- source basis commit: value from `artifacts/release-manifest.json`
- artifact-containing commit or tag: repository ref that contains the committed
  artifacts

## Python Runtime And Dependencies

The preferred local verification runtime is pinned in `.python-version` and
documented in `docs/PYTHON_RUNTIME_POLICY.md`.

`HOSTED_EXACT_SHA (V3)` and `LOCAL_INTEGRATION (V2)` use exact Python `3.12.10`, the
final Python 3.12 release with Windows binary installers. Both use the same
exact development dependency lock and report the resolved runtime in their
console output.

Use `requirements-dev.txt` only when intentionally resolving the standard
local development requirement:

`python -m pip install -r requirements-dev.txt`

Use `requirements-dev.lock` for `LOCAL_INTEGRATION (V2)` and
`HOSTED_EXACT_SHA (V3)` verification:

`python -m pip install --require-hashes --only-binary=:all: -r requirements-dev.lock`

The lock file is pip-compatible, exact-pinned, hash-locked, and limited to
development verification dependencies. Exact verification rejects source
distributions. It does not add runtime application, C#, PLC, device, cloud, or
live-target dependencies.

After installation, exact verification runs:

`python -m pip check`

The minimum post-`HOSTED_EXACT_SHA (V3)` branch-protection contract enforces administrators and
linear history while disabling force pushes and branch deletion. It does not
add required status checks or pull-request review requirements. Applying or
changing that remote policy remains separately approval-gated.

## Manual Verification Flow

Run:

`python --version`

`python -m pip install -r requirements-dev.txt`

On this Windows workspace, first confirm `basetemp_readiness: READY` for
`D:\Codex\_tmp` with the [local diagnostic](#local-verification-flow).
Use a new, nonexistent child for **each** direct pytest invocation. Never pass the
parent or reuse a path: pytest can clear an existing `--basetemp` directory.

```powershell
$pytestRun = Join-Path 'D:\Codex\_tmp' ("pytest-" + [guid]::NewGuid().ToString('N'))
if (Test-Path -LiteralPath $pytestRun -ErrorAction Stop) { throw 'Path already exists' }
else { python -m pytest -p no:cacheprovider --basetemp "$pytestRun" }
```

For focused tests, put the selection after `"$pytestRun"` inside the `else`
block. Keep `$pytestRun` for
[Windows local test closeout](#windows-local-test-closeout).

`python scripts/quality_gate.py`

If bare `python.exe` is blocked in a Codex desktop Windows shell, use the
documented local verification runtime selected by `scripts/run_local_verify.ps1`.
The preferred local path is:

`.venv\Scripts\python.exe`

Report the bare Python command as ENVIRONMENT BLOCKED when this fallback is
needed.

## AI Readiness Scanner Flow

Use the [manual verification flow](#manual-verification-flow) with
`tests/test_ai_readiness_scanner.py` for focused scanner tests or no selector
for full tests. Use a fresh path each time.

Scanner Markdown output:

`python scripts/ai_readiness_scanner.py .`

Scanner JSON output:

`python scripts/ai_readiness_scanner.py --json .`

Quality gate:

`python scripts/quality_gate.py`

The scanner is standalone and local read-only. It is not wired into
`scripts/quality_gate.py`, does not create generated reports by default, does
not run target repository commands, and must not be used to authorize writes.
Scanner output describes recognized evidence only; it is neither a deficiency
judgment nor work permission, and does not prove secrets, private data or live
configuration are absent. Domain risk flags are conservative path-level
indicators that require review.

## Local Eval Flow

Run the standalone local eval harness with:

`python scripts/run_eval.py`

The runner discovers named `evals/cases/*.yml` files in deterministic filename
order. It is local-only, non-LLM, and not wired into `scripts/quality_gate.py`
by default.

The manual `.github/workflows/local-verify.yml` workflow also runs exactly
`python scripts/run_eval.py` under `workflow_dispatch` with `contents: read`.
It uses no report flags and creates no eval artifact.

Phase 5 report-only planning is documented in
`docs/EVAL_REPORT_INTEGRATION_PLAN.md`. Eval evidence may be summarized in
audit / trace / receipt closeouts using the eval receipt fields in
`docs/AUDIT_TRACE_SCHEMA.md`.

To write an optional machine-readable report, run:

`python scripts/run_eval.py --report artifacts/eval-report.json`

The report path must remain under `artifacts/`. The report records
`schema_version`, `generated_at_utc`, `total_cases`, `passed_cases`,
`failed_cases`, and per-case results with stable case names. It must not contain
secrets, private input, raw prompts, raw source, tool-call bodies, model
outputs, or live target details.

If `artifacts/eval-report.json` is present, the checksum policy treats it as a
present optional release evidence artifact. Regenerate `artifacts/checksums.sha256`
and run `python scripts/generate_checksums.py --verify` after creating the
report when checksum coverage is being asserted.

Do not generate eval reports routinely. The approved CI boundary is only the
manual console step above. Do not make evals release-blocking, automatic,
required-check policy, report-producing in CI, or part of
`scripts/quality_gate.py` unless a separate task explicitly approves that
integration.

## Approved Corpus Digest Planning Flow

Phase 6 approved corpus digest planning is documented in:

`docs/APPROVED_CORPUS_DIGEST_PLAN.md`

The plan defines candidate corpus classes, forbidden corpus, required metadata,
risk labels, digest/hash policy, redaction and encoding checks, source path
rules, `08_Study` limits, and RSID/downstream evidence limits before any local
RAG work.

Planning tasks for this phase must verify that no digest artifact, `corpus/`,
`retrieval/`, `index/`, embeddings, vector database, external RAG service, CI
integration, quality-gate integration, audit automation, MCP/Hermes
implementation, release automation, artifact regeneration, downstream edit, or
eval report generation occurred unless a separate task explicitly approves it.

If a digest artifact is not generated, report it as `NOT RUN` or `not
generated`. Do not imply digest generation or retrieval verification passed.

## Approved Corpus Digest Check Flow

While Local RAG is frozen, changing a corpus source document alone does not
require a digest check. Checks remain required for changes to the digest,
approved source set, generator or retriever (including their tests), and before
actually reusing the corpus even when no Git paths changed. This exemption does
not make a stale digest current: report stale entries honestly and do not use
them as current evidence or refresh the digest without separate authorization.

Safe check-only command:

`python scripts/generate_corpus_digest.py --check --json`

This command checks the current `artifacts/corpus-digest.json` and its
digest-listed source files. It must not modify `artifacts/corpus-digest.json`,
create corpus artifacts, expand the allow-list, create `corpus/`,
`retrieval/`, or `index/`, or run release verification.

Do not run `--write` in a boundary-hardening or review-only task. Write mode is
guarded but requires a future separately approved Phase 6G digest refresh task
that explicitly names artifact write permission, approval reference,
source-basis expectations, post-write JSON validation, safety scan, full local
verification, retention, and commit decision.

Release verification and artifact checksum regeneration are not part of the
check command.

## Local RAG Design Planning Flow

Phase 7A local RAG design is documented in:

`docs/LOCAL_RAG_DESIGN.md`

The design defines a future local-only, read-only lexical retriever over
`artifacts/corpus-digest.json` and digest-listed repo-owned source files. It is
planning-only and advisory. It does not implement RAG, retrieval, indexing,
embeddings, vector storage, external service calls, CI integration,
quality-gate integration, audit automation, MCP/Hermes work, release
automation, downstream edits, or digest regeneration.

Verification for Phase 7A documentation tasks must confirm that changed files
stay within the approved documentation scope, no generated corpus artifact is
created, no digest artifact is regenerated, and no `corpus/`, `retrieval/`, or
`index/` folder is created.

The quality gate includes:
- Documentation presence.
- Repository hygiene.
- Template config/schema validation.
- Example skeleton validation.
- Rendered example file-set drift validation.
- Golden rendered-content validation.
- Secret/private-pattern scan.
- Core JSON evidence validation.

Agent Quality bundle validation remains in the full standalone
`json_evidence_gate.run()` path and `agent_quality_static_check`. Release
checksums remain in `generate_checksums.py --verify` and the release wrapper;
neither optional surface is part of the default core quality gate.

## Render Dry-Run Checks

Run:

- `python scripts/render_template.py --config examples/python_cli_minimal/template.config.yml --target examples/python_cli_minimal --dry-run`
- `python scripts/render_template.py --config examples/csharp_desktop_minimal/template.config.yml --target examples/csharp_desktop_minimal --dry-run`
- `python scripts/render_template.py --config examples/plc_tool_minimal/template.config.yml --target examples/plc_tool_minimal --dry-run`

No mode flag is also a preview. An actual target write requires explicit
`--apply`; `--force` is valid only with `--apply`.

## Historical P0 Verification

P0 used policy-level verification only. At that time, render scripts, quality gates, and examples were intentionally absent. That is historical context, not the current state.

## Verification Mesh

Current and future verification layers may include:
- Unit tests.
- Smoke tests.
- Runtime trace.
- Acceptance trace.
- Policy validation.
- Example validation.
- Audit evidence.

## Audit / Trace / Receipt Evidence

Use `docs/AUDIT_TRACE_SCHEMA.md` as the field reference when a closeout needs a
structured audit-style receipt. Receipt evidence should summarize repository
state, changed files, approvals, side effects, commands run, commands not run,
verification result, safety exclusions, CI run evidence, artifact upload
status, unresolved risks, and next step.

Receipt evidence must not include full prompt transcripts, raw private data,
raw command logs by default, unredacted tool-call bodies, secrets, live values,
local Windows absolute paths, or generated downstream source.

The schema is manual evidence guidance only. It does not create audit logs,
schema validation, quality-gate integration, CI integration, release evidence,
or automation.

## Release Readiness

Use `docs/RELEASE_CHECKLIST.md` before tagging a reusable baseline. Known gaps and intentionally unsupported behavior are tracked in `docs/KNOWN_LIMITATIONS.md`.

Local package boundaries are documented in `docs/LOCAL_RELEASE_PACKAGE.md`.

CI policy is documented in `docs/CI_POLICY.md`. The current CI surface is a
manual read-only local verification workflow. It is not a release workflow,
required-check policy, artifact upload policy, signing policy, deployment
policy, tag policy, or publication mechanism. That read-only label does not
mean the hosted runner performs zero filesystem writes.

## Verification Hygiene

Verification reports must state exactly what was run, what was not run, and why.
Focused verification is acceptable for narrow documentation or policy changes
when broader checks are explicitly out of scope and marked `NOT RUN`.

Generated-output-sensitive work must distinguish:

- temporary output produced outside the repository
- committed generated artifacts under `artifacts/`
- generated release evidence that was intentionally regenerated
- release evidence that was intentionally not regenerated

Do not imply that release verification passed unless `scripts/run_release_verify.ps1`
or an explicitly equivalent approved release verification flow was run.

Line-ending warnings, if present, should be reported as hygiene notes unless
they affect executable behavior or generated artifact content. A local commit is
not a push, tag, release, publication, artifact upload, or deployment.

## NOT RUN Principle

- `NOT RUN`: the command or side effect was intentionally not executed.
- `ENVIRONMENT BLOCKED`: the required runtime or filesystem environment was
  unavailable.
- `NOT DONE`: required work remains incomplete and must not be reported as
  complete.

If a check was not executed, mark it as NOT RUN with a reason. Do not imply success for checks that were not run.
