# SAFETY_POLICY.md

## Purpose

Define safety defaults for AI/Codex work using this template.

## Side Effects

Side effects include:
- File write, delete, move, rename, or permission change.
- Email send, reply, or forward.
- Database insert, update, delete, or migration apply.
- External API mutation.
- Live target write.
- PLC or equipment write, start, stop, reset, or mode change.

## Required Order

1. Read-only inspection.
2. Dry-run or expected change summary.
3. Review of expected changes.
4. Explicit confirmation for risky side effects.
5. Apply only within approved scope.
6. Closeout with evidence.

## Private Data Protection

Do not include:
- Secrets, credentials, keys, or tokens.
- Private raw input.
- Sensitive business source text.
- Device addresses, device parameters, or live-control values.

Use synthetic fixtures and summaries instead of private raw input.

## PLC and Equipment Work

Simulator or mock comes first. Live write, start, stop, reset, and mode change are high-risk side effects and are not part of P0.

## Harness Maintenance Boundaries

These boundaries apply to maintaining this Harness repository, not as a new
procedure for every downstream document. STATUS reports observations and next
actions; it cannot grant permission, lift a hold, or redefine these boundaries.
New capability selection follows `CAPABILITY_IMPLEMENTATION_ROADMAP.md`.

Remote, Hosted, release, provider and model execution, and reintroducing a
removed capability remain separate owner decisions.
No tracked recommendation alone authorizes remote action, release/publication,
runtime repair, branch deletion, worktree removal, target mutation, or adoption.

- Future Remote fetch/push, Harness or target Hosted workflow execution, export,
  tag, release, checksum, SBOM, provenance, signing, publication, deployment,
  durable remote distribution, target execution, and additional local-main
  mutation require exact repo-owned checkpoints and separate fresh authority.
  The completed normal push and exact-SHA Hosted V3 result at
  `bac6a13ef77e20554f67b38398fa65499828fba0` do not authorize a successor
  remote or Hosted action; future Remote and Hosted actions remain
  `HOLD / DEFERRED` by default.
- Agent Quality, Hermes/MCP, Local RAG, the release-evidence tooling and the
  downstream task-contract validator were removed from the tree. Bringing
  one back requires an owner-selected use case under
  `CAPABILITY_IMPLEMENTATION_ROADMAP.md`, and tests protecting its writes,
  paths and cleanup before first use; restoring files from Git is not approval.
- Provider/API/model execution, agent trials, release, Git GC, preservation
  packing, AgentOps, durable audit logging, and target mutation remain held or
  separately approval-gated.
- A generic command runner, inferred package fields, durable audit writer,
  automatic worktree prune, local-ref update, Junction repair, manifest
  rewrite, dependency installation, and EOL normalization remain `NO-GO`.
- Automatic release triggers and release automation are held. The earlier
  manual export does not authorize another export or publication.
- New downstream access, render, write, commit, push, or workflow dispatch
  requires target-specific authority under
  [Downstream Repository Access](#downstream-repository-access). Physical cleanup and the Stock-then-RSID
  sequence remain separate operational/target-owned checkpoints. RSID GAP-013
  owner/provenance remains unresolved; empty-root and merged-branch hygiene
  remains separate. Launchpad evidence does not authorize Office, transfer, or
  release work. No additional application capability has a selected contract.
- Hosted verification is an operational evidence checkpoint, not a new
  capability. The dirty-worktree checkpoint and P1 automation remain deferred.
- Raw prompts, transcripts, model output, and holdout fixtures are not tracked.

## Downstream Repository Access

This applies when Harness work reaches into another repository. Templates,
render tooling, adoption records and a clean Harness checkpoint grant no
authority there. The most restrictive applicable rule wins among the owner's
approval, the target's own instructions, its branch, review and release rules,
and this policy.

Approval for one repository, branch, worktree, file set, command or side effect
does not transfer to another. Read, write, execute, commit, push, pull request,
merge, release, deployment and live action are separate permissions. Force
push, destructive Git operations, live control, publication and downstream
deployment stay forbidden unless an exact approval names the operation and
target.

Before any access, including read-only inspection, the task names:

- a repository identifier that is safe to report, the access class, and the
  approved clone or worktree;
- the expected branch, base commit, HEAD, upstream, and clean or dirty state;
- exact allowed files and no-touch paths;
- exact commands and whether each reads, writes, executes code, uses the
  network, or changes remote state;
- allowed data classes and forbidden private or live data;
- the approval reference and each side-effect permission;
- verification, rollback, cleanup, retention and overwrite rules, closeout
  evidence, and stop conditions.

If any item is absent, ambiguous or inconsistent with the target's rules, or if
instructions are missing, stale, conflicting or unreadable, the task is
`BLOCKED` until the owner resolves it, and no access occurs. Wrong repository,
stale branch, unexpected dirty state, file drift, unsafe data, unexpected output,
cleanup failure, or an unapproved network or side effect is reported, never
treated as success.

Harness records about a target hold only approved generalized identifiers,
repo-relative references, commit identifiers, bounded status and verification
results, and a short safe summary. They do not hold absolute paths, account
identifiers, unapproved private repository names or remote URLs, raw source or
diffs, raw logs, prompts or transcripts, secrets, private or customer data, or
live and device values. Findings give the category, bounded status and safe
remediation context without echoing a sensitive matched value. A clean scan does
not prove that such data is absent.
