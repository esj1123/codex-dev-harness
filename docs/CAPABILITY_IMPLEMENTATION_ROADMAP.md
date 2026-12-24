# Capability Implementation Roadmap

## Purpose

Select the next bounded capability without duplicating current state, phase
history, or task closeout evidence.

- Current machine state: `docs/AUTHORITY_MANIFEST.json`
- Current human sequencing: `STATUS.md`
- Durable boundaries: the policy documents classified by the manifest
- Historical implementation detail: Git history and historical evidence

This roadmap does not authorize implementation or side effects.

## Selection Principles

1. Fix a demonstrated control gap before adding convenience automation.
2. Prefer read-only, local, standard-library, and deterministic surfaces.
3. Define schema and safety boundaries before persistence or execution.
4. Freeze shared contracts before parallel lanes.
5. Keep feature lanes disjoint and central authority integration-owned.
6. Require exact approval for artifact writes, remote actions, publication,
   downstream mutation, and live behavior.
7. Do not add a capability when an existing focused tool already covers the
   need.

## Capability Registry

| Capability | State | Next decision trigger |
|---|---|---|
| Engineering authoring, diagram and review skills | Three optional role sources with conditional references; see current STATUS closeout for verification, installation and loading | Select document family, perspective, stage and format as needed; real target utility remains unmeasured. |
| Education/knowledge and legacy analysis skills | Design only in `docs/PROMPT_PATTERNS.md` | Implement only for an owner-selected bounded target need. |
| Authority manifest and docs gate | Implemented | Change only when authority classes or required documents change. |
| Work-package preflight/postflight | Hardened; external control-plane package root validated | Use same-root by default or an explicitly declared physical-safe local package root; extend only for another reproduced coordination escape. |
| Verification impact planner | Implemented, advisory | Extend when a real changed path cannot be classified safely. |
| Tiered template rendering | Ready; explicit apply | Preview is the default; use `--apply` only after reviewing the complete plan. |
| Read-only Local Verify | Implemented | Keep manual and exact-SHA unless owner selects a different CI policy. |
| JSON evidence core | Ready | Core schema validation is in the default gate. |
| Release evidence generators | Hardened | Re-run only after a new source basis and exact artifact-write approval are established. |
| Tracked release bundle | See `STATUS.md` | Keep source basis, artifact commit, local Git availability, transient transport, and publication state distinct. |
| Manual GitHub release-evidence export | Implemented; approval-gated | Preserve default `HOSTED_EXACT_SHA (V3)` verification, use one explicit exact-SHA export mode, one-day transient transport, and local evidence integration only. Read `STATUS.md` for the current run state. |
| Read-only verification environment diagnostic | Implemented; exact-SHA locally verified; locally adopted | Preserve safe `EnvironmentOnly / Json` observations without installation, persistence, suite execution, or target behavior. Hosted evidence remains separate. |
| Dirty-worktree package checkpoint | Deferred; implementation not selected | Require at least one demonstrated prevented error from a real target before implementing a read-only `NOT_FINAL` readiness result; never substitute for postflight. |
| Launchpad transfer and Junction attestation | Local authority rebaseline adopted | Launchpad local `main@1f9677a13044770bfb3be89ab910127674851d49`; structural V2 remains `NOT_AUTHENTICATED`. Office, transfer, Junction mutation, remote, and release are not authorized. |
| Downstream mechanization pilots | Stock and RSID local pilots complete | Stock evidence closeout is `bd434a200f4054f9b41eeea085183ff0df25c70b`; RSID evidence-scope pilot is `c0ffc1d5ddd40bb050d10c0f6e42f93b7d16858c`. Preserve repo-specific authority and unresolved RSID GAP-013. |
| Downstream contract validator | Implemented | Use only with target-specific authority and side-effect declarations. |
| Agent Quality, Hermes/MCP, Local RAG | Removed | Unused; the last versions are in Git history at `8e4aa51`. Reintroduce only through the proposal contract below, with protection tests first. |
| Release publication automation | Held | The selected transient evidence transport is not publication; publication still requires an explicit target and owner approval. |
| Durable audit automation | Held | Requires a demonstrated need and retention/redaction contract. |

## Current Selection

No additional implementation capability is selected. Completed selections and
their exact commits are historical: see Git history and
[Historical Local Checkpoints](../ACCEPTANCE_TRACE.md#historical-local-checkpoints).

Add another Harness package only for a P0 safety or authority defect, an actual
target blocker, the same gap in two targets, or a demonstrated verifier false
PASS/FAIL. Keep the dirty-worktree checkpoint deferred until a real target
demonstrates at least one prevented error. Each item has its own work package,
commit, verification, and approval boundary, and none inherits authority from a
structural package PASS. Any successor remote or Hosted action, and any new
target work, requires fresh target-owned authority.
Loxfs remains evidence-only by default.

For downstream work:

- select a safe repository alias and target authority;
- declare access class, exact read/write scope, no-touch paths, verification,
  cleanup, and each side-effect permission;
- do not persist an absolute target path in harness authority documents;
- do not treat a synthetic contract PASS as target authorization.

## Dependency Rules

The durable ordering constraints are:

- authority and source-of-truth before automation;
- evidence schema before evidence persistence;
- stable source basis before release evidence refresh;
- publication target before release automation;
- target contract and frozen interfaces before downstream feature lanes;
- authority alignment before mechanization, Harness core before target
  adapters, and target adapters before additional repo pilots.

## Held Work

The following remain separate owner decisions:

- automatic CI triggers or required checks;
- baseline or release artifact creation outside the selected exact-SHA manual
  export and local-integration contract;
- tag, release, signing, durable upload, publish, or deploy;
- automatic memory, RAG, audit, or failure promotion writes;
- a generic verification command runner, inferred package fields, automatic
  worktree prune, local-ref mutation, Junction repair, manifest rewrite,
  dependency installation, or repository-wide EOL normalization;
- downstream repository access or mutation outside the selected Stock-then-RSID
  target-owned checkpoints;
- private, customer, production, or live-system data;
- application capability expansion not justified by measured usage.

## Capability Proposal Contract

Before selecting a capability, record:

- observed problem and evidence;
- nearest existing tool or policy;
- exact scope and no-touch surfaces;
- public interface or schema effect;
- side-effect classes and approval requirements;
- focused and cumulative verification;
- rollback and cleanup;
- completion and stop conditions.

If the proposal changes public contracts, create a serial work-package schema v3
contract-freeze step before parallel implementation. If the proposal only addresses local behavior,
prefer one focused implementation commit and one cumulative verification gate.

## Closeout

Every capability task reports:

- outcome and decision state;
- exact files and systems touched;
- commands executed and truthful results;
- checks intentionally `NOT RUN`;
- artifact, commit, push, workflow, and publication state;
- safety exclusions;
- unresolved risks;
- the next owner decision.

Run IDs and volatile measurements stay in task closeout unless a durable policy
specifically requires tracked evidence.
