# STATUS.md

## Current State

`CORE_HARNESS_READY`

This is the current human progress summary and implementation sequence. Policy,
approval and hold boundaries are owned by AGENTS, the authority manifest and
`docs/SAFETY_POLICY.md`; verification is owned by `docs/VERIFICATION.md`.
The state label mirrors the manifest. A progress edit cannot change authority.

Earlier verification and local checkpoint records are in Git history; see
[ACCEPTANCE_TRACE](ACCEPTANCE_TRACE.md#trace-authority).
Those records are completed observations, not self-updating local or remote refs.

## NOW

Current work: none selected (reviewed 2026-12-25).

This repository is a standalone reference for an AI-assisted work pipeline. It
keeps no status, pin or evidence for any other project.

Removed capabilities and records stay in Git history:

- at `8e4aa51`: Agent Quality, Hermes/MCP, Local RAG with its corpus digest, the
  v0.1.0-era phase records, and the quarantined CI templates;
- at `4ec7bb9`: the release evidence bundle with its generators and manual
  export workflow, the downstream task-contract validator, the early eval design
  records, and the audit-log form;
- at `6aef028`: the optional design-stage and downstream-readiness packs, the
  v0.1.0 adoption guides, the model-change policy, and the unlinked checklists;
- at `2da190f`: the acceptance history and other projects' checkpoints.

The boundary for bringing one back is
in [SAFETY_POLICY](docs/SAFETY_POLICY.md#harness-maintenance-boundaries).

## NEXT

No follow-up work is selected. Each push remains a separate user decision.

## Operational Capability Status

| Surface | State | Meaning |
|---|---|---|
| Core template harness | `READY` | Core docs, templates, examples, tests, and local verification are supported. |
| Renderer apply | `READY` | No-flag and `--dry-run` are previews; writes require explicit `--apply`. |
| External control-plane packages | `HARDENED / EXTERNAL CONTROL-PLANE ROOT VALIDATED` | Optional `--package-root` passed same-root, physical-safety, identity-drift, and downstream read-only acceptance. No new capability, approval, downstream remote action, or schema migration is granted. |
| Read-only environment diagnostic | `IMPLEMENTED / EXACT-SHA LOCALLY VERIFIED / LOCALLY ADOPTED` | Safe JSON diagnostics install nothing, persist no path, execute no verification suite, and perform no target behavior. Hosted evidence is separate. |
