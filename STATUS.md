# STATUS.md

## Current State

`CORE_HARNESS_READY`

This is the current human progress summary and implementation sequence. Policy,
approval and hold boundaries are owned by AGENTS, the authority manifest and
`docs/SAFETY_POLICY.md`; verification is owned by `docs/VERIFICATION.md`.
The state label mirrors the manifest. A progress edit cannot change authority.

Source-bound verification, recovery and adoption history is preserved in
[Historical Local Checkpoints](ACCEPTANCE_TRACE.md#historical-local-checkpoints).
Those records are completed observations, not self-updating local or remote refs.

## NOW

Current work: none selected (reviewed 2026-12-24).

Unused capabilities and superseded records were removed from the tree on the
owner's request. Their last versions are in Git history:

- at `8e4aa51`: Agent Quality, Hermes/MCP, Local RAG with its corpus digest, the
  v0.1.0-era phase records, and the quarantined CI templates;
- at `4ec7bb9`: the release evidence bundle with its generators and manual
  export workflow, the downstream task-contract validator, the early eval design
  records, and the audit-log form.

The boundary for bringing one back is
in [SAFETY_POLICY](docs/SAFETY_POLICY.md#harness-maintenance-boundaries).

Local `main` is ahead of its recorded upstream `79eca71`. No fetch or push was
performed, so this does not establish the live remote state.

Completed engineering pilot results stay in
`local/checkpoints/engineering-workflows-20261005/closeout.json` and
`local/checkpoints/maintenance-simplification-20261005/REPORT.md`. The
derivation basis of the pilot drawing's quantities was not verified, and
comparative utility remains NOT_MEASURED.

## NEXT

No follow-up work is selected. Push remains a separate user decision.

## Operational Capability Status

| Surface | State | Meaning |
|---|---|---|
| Core template harness | `READY` | Core docs, templates, examples, tests, and local verification are supported. |
| Renderer apply | `READY` | No-flag and `--dry-run` are previews; writes require explicit `--apply`. |
| External control-plane packages | `HARDENED / EXTERNAL CONTROL-PLANE ROOT VALIDATED` | Optional `--package-root` passed same-root, physical-safety, identity-drift, and downstream read-only acceptance. No new capability, approval, downstream remote action, or schema migration is granted. |
| Read-only environment diagnostic | `IMPLEMENTED / EXACT-SHA LOCALLY VERIFIED / LOCALLY ADOPTED` | Safe JSON diagnostics install nothing, persist no path, execute no verification suite, and perform no target behavior. Hosted evidence is separate. |
| Downstream target closeout | `STOCK / RSID / LAUNCHPAD LOCAL CHECKPOINTS COMPLETE` | Exact target SHA and result scopes are in Historical Local Checkpoints. Remote, Hosted, Office, transfer, and release remain unobserved or not authorized. |
