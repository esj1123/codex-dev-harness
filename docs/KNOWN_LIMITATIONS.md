# KNOWN_LIMITATIONS.md

## Purpose

Record known limitations for the current codex-dev-harness baseline after the formal `v0.1.0` release.

## Current Limitations

- Template config v1 is intentionally limited to four operative scalar keys;
  it is not a general YAML or metadata format.
- Secret scanning is a lightweight heuristic and can produce false positives or false negatives.
- Example projects are skeletons only and intentionally contain no real application code.
- Example validation checks required files, config values, and required safety phrases; it does not execute real project builds.
- Curated example render drift checking is file-presence-only and does not compare rendered content.
- Golden render fixture checking covers one synthetic rendered target for content-level drift.
- Python CLI examples do not implement a CLI command.
- C# desktop examples do not include solution files, project files, source files, or build/test/smoke scripts.
- PLC/device examples do not include polling, connection, tag maps, control actions, or live device write support.
- The eval harness is minimal and remains separate from `quality_gate.py` and
  release blocking. The manual Local Verify workflow runs exactly
  `python scripts/run_eval.py` as a console-only check.
- The installed Local Verify GitHub Actions workflow is manual
  `workflow_dispatch` and read-only; the eval step has no report flags, and
  automatic push/PR triggers and required-check policy remain absent. It
  performs no artifact upload.
- No release evidence tooling exists: manifest, checksum, SBOM and provenance
  generation, signing, archives and publication are not implemented.
- Optional design-stage pack is manual-use-only.
- Optional design-stage pack has no render integration.
- Optional design-stage pack has no gate integration.
- Optional design-stage pack has no example integration.

## Safety Limitations

- The template can document safety policy but cannot enforce safety outside the repository.
- Live target writes remain out of scope.
- Real secrets, private raw inputs, device addresses, equipment ports, tag maps, and live parameters must remain outside the repo.
- Downstream generated target output is outside this repository baseline and must be reviewed separately.

## Candidate Future Work

- Expand eval integration beyond the approved manual console command only after
  explicit approval and concrete failure evidence.
- Broaden the manual read-only Local Verify workflow beyond
  `python scripts/run_eval.py` only after separate owner approval names the
  exact triggers, permissions, required-check policy, commands, and exclusions.
- Add stricter config schema validation if template config grows beyond scalar values.
- Add optional design-stage render integration only if manual-use friction appears.
- Add optional design-stage validation or gate support only after explicit approval.
- Add an optional design-stage example only after an integration decision.

## Non-Goals

- Do not broaden GitHub Actions beyond the approved manual console eval step as
  part of this limitation refresh.
- Do not integrate the eval harness into `quality_gate.py`, report generation,
  automatic triggers, required checks, or release blocking as part of this
  limitation refresh.
- Do not generate release bundles, release archives, or release evidence as part
  of this limitation refresh.
- Do not add a new profile or downstream application implementation as part of this limitation refresh.
- Do not implement optional design-stage render, gate, or example integration as part of this limitation refresh.
