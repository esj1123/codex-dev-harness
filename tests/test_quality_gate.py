import hashlib
import json
import os
import re
import shlex
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace

import pytest

from scripts import generate_checksums
from scripts.gates import (
    docs_gate,
    example_gate,
    example_render_drift_gate,
    json_evidence_gate,
    rendered_golden_content_gate,
    repo_hygiene_gate,
    secret_scan_gate,
    template_schema_gate,
)
from scripts import quality_gate
from scripts.quality_gate import GateSummary, run_quality_gate
from scripts.render_template import TemplateConfig


REQUIRED_DOC_CONTENT = "# doc\n"

POST_V0_1_GOVERNANCE_DOCS = {
    "LICENSE",
    "SECURITY.md",
    "docs/RELEASE_BUNDLE_POLICY.md",
    "docs/RELEASE_MANIFEST_POLICY.md",
    "docs/SBOM_PROVENANCE_PLAN.md",
    "docs/PYTHON_RUNTIME_POLICY.md",
    "docs/APPROVED_CORPUS_RAG_PLAN.md",
    "docs/MODEL_CHANGE_POLICY.md",
    "docs/OPTIONAL_CI_ACTUALIZATION_DECISION.md",
    "docs/MINIMAL_EVAL_HARNESS_DESIGN.md",
    "docs/CAPABILITY_IMPLEMENTATION_ROADMAP.md",
}

PROFILE_TEMPLATE_NAMES = [
    "AGENTS.override.md",
    "README.profile.md",
    "SAFETY_POLICY.profile.md",
    "STATUS.profile.md",
    "VERIFICATION.profile.md",
]

AMBIENT_GIT_ROUTING_KEYS = {
    "GIT_ALTERNATE_OBJECT_DIRECTORIES",
    "GIT_COMMON_DIR",
    "GIT_CONFIG",
    "GIT_CONFIG_PARAMETERS",
    "GIT_CONFIG_SYSTEM",
    "GIT_DIR",
    "GIT_EXEC_PATH",
    "GIT_INDEX_FILE",
    "GIT_NAMESPACE",
    "GIT_OBJECT_DIRECTORY",
    "GIT_SHALLOW_FILE",
    "GIT_TEMPLATE_DIR",
    "GIT_WORK_TREE",
}

FIXED_GIT_CONFIG = [
    ("commit.gpgSign", "false"),
    ("tag.gpgSign", "false"),
    ("core.hooksPath", None),
    ("core.fsmonitor", "false"),
    ("submodule.recurse", "false"),
    ("safe.directory", None),
]


def write(path: Path, content: str = REQUIRED_DOC_CONTENT) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def init_git_repo(root: Path) -> None:
    subprocess.run(
        ["git", "init", "-q", str(root)], check=True, capture_output=True
    )


def create_directory_link(link: Path, target: Path) -> None:
    if os.name == "nt":
        result = subprocess.run(
            ["cmd", "/c", "mklink", "/J", str(link), str(target)],
            check=False,
            capture_output=True,
        )
        assert result.returncode == 0, result.stderr or result.stdout
    else:
        link.symlink_to(target, target_is_directory=True)


def remove_directory_link(link: Path) -> None:
    if os.name == "nt":
        link.rmdir()
    else:
        link.unlink()


def minimal_repo(root: Path) -> None:
    init_git_repo(root)
    for relative in docs_gate.REQUIRED_DOCS:
        write(root / relative)
    write(
        root / docs_gate.MANIFEST_PATH,
        Path(docs_gate.MANIFEST_PATH).read_text(encoding="utf-8"),
    )
    manifest = json.loads(
        (root / docs_gate.MANIFEST_PATH).read_text(encoding="utf-8")
    )
    for relative in manifest["operational_inputs"]:
        write(root / relative, Path(relative).read_text(encoding="utf-8"))
    for relative in json_evidence_gate.BUNDLE_PATHS:
        write(root / relative, Path(relative).read_text(encoding="utf-8"))
    write(
        root / "STATUS.md",
        f"# STATUS.md\n\n## Current State\n\n`{manifest['current_state']}`\n",
    )
    for relative in template_schema_gate.REQUIRED_BASE_TEMPLATES:
        write(root / relative)
    for profile in sorted(set(example_gate.REQUIRED_EXAMPLES.values())):
        for template_name in PROFILE_TEMPLATE_NAMES:
            write(
                root / "profiles" / profile / f"{template_name}.template",
                "profile {{ profile.name }} for {{ project.name }}\n",
            )
    write(
        root / "template.config.example.yml",
        "project:\n  name: demo\n  status: seed\nprofile:\n  name: python_cli\nrender:\n  tier: full\n",
    )
    write_golden_render_fixture(root)
    write_checksum_fixture(root)
    for relative in json_evidence_gate.AGENT_QUALITY_SCHEMA_PATHS:
        source = Path(relative)
        write(root / relative, source.read_text(encoding="utf-8"))


def write_checksum_fixture(root: Path) -> None:
    for relative_path in generate_checksums.REQUIRED_RELEASE_ARTIFACTS:
        write(root / relative_path, "{}\n")
    manifest = root / generate_checksums.DEFAULT_MANIFEST_PATH
    output = root / generate_checksums.DEFAULT_CHECKSUMS_PATH
    generate_checksums.write_checksums(
        generate_checksums.build_checksum_lines(root, manifest, output),
        output,
    )


def write_golden_render_fixture(root: Path) -> None:
    config = TemplateConfig(
        project_name="golden_render_python_cli",
        project_status="seed",
        profile="python_cli",
        tier="full",
    )
    records = [
        {"path": path, "sha256": digest}
        for path, digest in rendered_golden_content_gate.rendered_file_hashes(root, config).items()
    ]
    fixture = {
        "schema_version": "1",
        "description": "Synthetic python_cli render content fixture for the quality gate.",
        "render": {
            "project_name": config.project_name,
            "project_status": config.project_status,
            "profile": config.profile,
            "tier": config.tier,
        },
        "hash_algorithm": "sha256",
        "newline_policy": "lf-normalized",
        "expected_files": records,
    }
    write(root / rendered_golden_content_gate.FIXTURE_RELATIVE, json.dumps(fixture, indent=2) + "\n")


def write_valid_example(root: Path, example_name: str, profile: str) -> None:
    example_dir = root / "examples" / example_name
    for relative in example_gate.COMMON_REQUIRED_FILES:
        if relative == "template.config.yml":
            write(
                example_dir / relative,
                "project:\n"
                f"  name: {example_name}\n"
                "  status: seed\n"
                "profile:\n"
                f"  name: {profile}\n"
                "render:\n"
                "  tier: full\n",
            )
        else:
            write(example_dir / relative, "# example\n")

    write(example_dir / "README.profile.md", "# example profile\n")
    write(example_dir / "STATUS.profile.md", "# example profile status\n")

    if profile == "python_cli":
        write(example_dir / "STATUS.md", "pytest NOT RUN\nCLI smoke NOT RUN\nsynthetic fixtures only\n")
    elif profile == "csharp_desktop":
        write(example_dir / "STATUS.md", "build NOT RUN\ntest NOT RUN\nsmoke NOT RUN\n")
        write(example_dir / "README.md", "no source code, solution file, project file, or script in skeleton\n")
    elif profile == "plc_or_device_tool":
        write(
            example_dir / "SAFETY_POLICY.profile.md",
            "simulator/mock first\nlive device write prohibited\nequipment IP ports tag live parameters\nstart stop reset mode change\n",
        )


def test_docs_gate_reports_missing_doc(tmp_path: Path) -> None:
    minimal_repo(tmp_path)
    (tmp_path / "README.md").unlink()

    result = docs_gate.run(tmp_path)

    assert result.passed is False
    assert any("README.md" in message for message in result.messages)


def test_docs_gate_requires_current_post_v0_1_governance_docs() -> None:
    required_docs = set(docs_gate.REQUIRED_DOCS)

    assert POST_V0_1_GOVERNANCE_DOCS <= required_docs
    assert docs_gate.MANIFEST_PATH in required_docs
    assert set(docs_gate.BASELINE_REQUIRED_DOCS) == required_docs - {docs_gate.MANIFEST_PATH}
    assert len(docs_gate.BASELINE_REQUIRED_DOCS) == 81
    assert len(docs_gate.REQUIRED_DOCS) == 82
    assert len(docs_gate.REQUIRED_DOCS) == len(required_docs)


@pytest.mark.parametrize("manifest_content", [None, "{"])
def test_docs_gate_fails_closed_for_missing_or_malformed_manifest(
    tmp_path: Path,
    manifest_content: str | None,
) -> None:
    minimal_repo(tmp_path)
    manifest_path = tmp_path / docs_gate.MANIFEST_PATH
    if manifest_content is None:
        manifest_path.unlink()
    else:
        manifest_path.write_text(manifest_content, encoding="utf-8")

    result = docs_gate.run(tmp_path)

    assert result.passed is False
    assert result.name == "docs_gate"
    assert len(result.messages) == 1
    assert result.messages[0].startswith("authority manifest invalid:")


def test_v2_policy_separates_core_from_impact_required_extras() -> None:
    verification = Path("docs/VERIFICATION.md").read_text(encoding="utf-8")
    ci_policy = Path("docs/CI_POLICY.md").read_text(encoding="utf-8")
    architecture = Path("docs/ARCHITECTURE.md").read_text(encoding="utf-8")
    optional = Path("docs/OPTIONAL_GITHUB_ACTIONS.md").read_text(encoding="utf-8")
    impact_map = json.loads(
        Path("docs/VERIFICATION_IMPACT_MAP.json").read_text(encoding="utf-8")
    )

    assert "## Verification Tiers" in verification
    assert "The V2 core is always" in verification
    assert "impact-required extras" in verification
    assert "official Core integration scope" in architecture
    assert "Full pytest as an impact-required extended regression" in architecture
    assert "canonical installed Hosted verifier" in optional
    assert "release-evidence export workflow, not a Hosted verifier" in optional
    assert (
        'python -m pytest tests -m "not optional_agent_quality and not '
        'optional_hermes_mcp and not optional_local_rag" --durations=50 -rs'
        in optional
    )
    assert "## Verification Tiers" not in ci_policy
    assert "sole normative authority" in ci_policy
    assert impact_map["tier_command_ids"]["V2"][-3:] == [
        "core_pytest",
        "standalone_eval",
        "quality_gate",
    ]
    for command_id in [
        "checksum_verify",
        "corpus_digest_check",
        "render_dry_runs",
    ]:
        assert command_id in impact_map["command_ids"]
        assert f"`{command_id}`" in verification


def test_readme_describes_installed_manual_local_verify_workflow() -> None:
    text = Path("README.md").read_text(encoding="utf-8")

    assert "`.github/workflows/local-verify.yml` Hosted Integration Verify" in text
    assert "`workflow_dispatch` with a required exact commit SHA" in text
    assert "`contents: read`" in text
    assert "installed Hosted Integration Verify workflow is the baseline hosted" in text
    assert "`manual_github_release_evidence_export`" in text
    assert "See `STATUS.md` for its current implementation state" in text
    assert "runner-side temporary files" in text
    assert "performs no artifact upload" in text
    assert "`.github/workflows/release-evidence-export.yml`" in text
    assert "next planned CI step is a read-only verification hygiene path" not in text


def test_ci_docs_quarantine_legacy_templates_and_define_read_only_scope() -> None:
    ci_policy = Path("docs/CI_POLICY.md").read_text(encoding="utf-8")
    optional = Path("docs/OPTIONAL_GITHUB_ACTIONS.md").read_text(encoding="utf-8")
    verification = Path("docs/VERIFICATION.md").read_text(encoding="utf-8")
    usage = Path("docs/LOCAL_USAGE.md").read_text(encoding="utf-8")
    templates = [
        Path("templates/ci/github-actions-local-verify.yml.template"),
        Path("templates/ci/github-actions-release-verify.yml.template"),
    ]

    assert "HISTORICAL TEMPLATE QUARANTINE - DO NOT COPY OR INSTALL" in optional
    assert "must not be copied or installed" in optional
    assert "requirements-dev.lock" in optional
    assert "six approved files for one day" in optional
    for path in templates:
        lines = path.read_text(encoding="utf-8").splitlines()
        assert lines[:3] == [
            "# HISTORICAL TEMPLATE - DO NOT COPY OR INSTALL.",
            "# Non-authoritative; current canonical workflow is .github/workflows/local-verify.yml.",
            "# Preserved only for historical evidence.",
        ]

    for text in [ci_policy, verification, usage]:
        normalized = " ".join(text.split())
        assert "zero-write" in normalized or "zero-filesystem-write" in normalized
        assert "six approved files" in normalized
    assert "Prior feature V1 evidence never substitutes" in " ".join(ci_policy.split())
    assert "complete base-to-tip diff" in verification


def test_operational_docs_match_current_core_and_release_state() -> None:
    status = Path("STATUS.md").read_text(encoding="utf-8")
    readme = Path("README.md").read_text(encoding="utf-8")
    handoff = Path("docs/AI_HANDOFF.md").read_text(encoding="utf-8")
    roadmap = Path("docs/CAPABILITY_IMPLEMENTATION_ROADMAP.md").read_text(
        encoding="utf-8"
    )
    usage = Path("docs/LOCAL_USAGE.md").read_text(encoding="utf-8")
    checklist = Path("docs/LOCAL_PACKAGE_CHECKLIST.md").read_text(encoding="utf-8")
    runtime = Path("docs/PYTHON_RUNTIME_POLICY.md").read_text(encoding="utf-8")
    trace = Path("ACCEPTANCE_TRACE.md").read_text(encoding="utf-8")
    normalized_status = " ".join(status.split())
    normalized_checklist = " ".join(checklist.split())
    safety = Path("docs/SAFETY_POLICY.md").read_text(encoding="utf-8")
    held_marker = "\n## Harness Maintenance Boundaries\n"
    next_step_marker = "\n## NEXT\n"
    assert safety.count(held_marker) == 1
    assert status.count(next_step_marker) == 1
    normalized_held = " ".join(
        safety.split(held_marker, 1)[1].split("\n## ", 1)[0].split()
    )
    normalized_next_step = " ".join(
        status.split(next_step_marker, 1)[1].split("\n## ", 1)[0].split()
    )
    assert "`CORE_HARNESS_READY`" in normalized_status
    assert (
        "Tracked release evidence regeneration until the eval-report inclusion policy "
        "and exact source basis are separately approved."
        not in normalized_held
    )
    assert "durable remote distribution" in normalized_held
    assert "outside the selected manual GitHub release-evidence export contract" in normalized_held
    required_status_sections = [
        "Current State",
        "NOW",
        "NEXT",
        "Operational Capability Status",
    ]
    assert [
        line[3:] for line in status.splitlines() if line.startswith("## ")
    ] == required_status_sections

    current_state = status.split("\n## Current State\n", 1)[1].split("\n## ", 1)[0]
    now_section = status.split("\n## NOW\n", 1)[1].split("\n## ", 1)[0]
    next_section = status.split("\n## NEXT\n", 1)[1].split("\n## ", 1)[0]
    capability_section = status.split(
        "\n## Operational Capability Status\n", 1
    )[1].split("\n## ", 1)[0]
    assert "completed observations, not self-updating local or remote refs" in current_state
    workflow_history = trace.split("### Workflow Guidance And Local Verification Checkpoints (2026-10-05)", 1)[1]
    assert "AQ-R5K structural `LOCAL_INTEGRATION (V2)`" in workflow_history
    assert "`FROZEN / NOT_ADOPTED` under `REDESIGN_BEFORE_TRIAL`" in workflow_history
    assert "Earlier HOLDs remain historical HOLDs" in workflow_history
    assert now_section.strip()
    assert next_section.strip()
    assert "A progress edit cannot change authority" in current_state
    for held_boundary in [
        "Remote fetch/push",
        "Hosted workflow execution",
        "export",
        "tag",
        "release",
        "checksum",
        "SBOM",
        "provenance",
        "signing",
        "publication",
        "deployment",
        "target execution",
        "additional local-main mutation",
        "generic command runner",
        "inferred package fields",
        "durable audit writer",
        "automatic worktree prune",
        "local-ref update",
        "Junction repair",
        "manifest rewrite",
        "dependency installation",
        "EOL normalization",
    ]:
        assert held_boundary in normalized_held
    expected_capability_states = {
        "Core template harness": "`READY`",
        "Renderer apply": "`READY`",
        "Release generator code": "`HARDENED`",
        "Tracked release bundle": "`CURRENT / LOCAL RELEASE / GITHUB-VERIFIED / TRANSIENT CI EXPORT / NOT PUBLISHED`",
        "Manual GitHub release-evidence export": "`IMPLEMENTED / APPROVAL-GATED / COMPLETED`",
        "External control-plane packages": "`HARDENED / EXTERNAL CONTROL-PLANE ROOT VALIDATED`",
        "Read-only environment diagnostic": "`IMPLEMENTED / EXACT-SHA LOCALLY VERIFIED / LOCALLY ADOPTED`",
        "Downstream target closeout": "`STOCK / RSID / LAUNCHPAD LOCAL CHECKPOINTS COMPLETE`",
        "Agent Quality/provider": "`STRUCTURAL V2 PASS / FROZEN / NOT_ADOPTED`",
        "Role calibration v7": "`NOT RUN`",
        "Hermes/MCP": "`HELD`",
        "Local RAG": "`ADVISORY / FROZEN`",
    }
    for surface, state in expected_capability_states.items():
        assert f"| {surface} | {state} |" in capability_section

    historical = trace.split("\n## Historical Local Checkpoints\n", 1)[1]
    authority = historical.split("\n### Authority Basis\n", 1)[1].split(
        "\n### Completed Checkpoint\n", 1
    )[0]
    completed = historical.split("\n### Completed Checkpoint\n", 1)[1].split(
        "\n### Historical Agent Quality Evidence\n", 1
    )[0]
    h01_h03 = completed.split("\n#### H01-H03 and recovery history\n", 1)[1].split(
        "\n#### H04 closeout and recovery history\n", 1
    )[0]
    h04 = completed.split("\n#### H04 closeout and recovery history\n", 1)[1].split(
        "\n#### U05 whole-repository audit\n", 1
    )[0]
    u05 = completed.split("\n#### U05 whole-repository audit\n", 1)[1].split(
        "\n#### H04R Launchpad downstream pilot\n", 1
    )[0]
    h04r = completed.split("\n#### H04R Launchpad downstream pilot\n", 1)[1].split(
        "\n#### M00 authority alignment and M01 environment diagnostic\n", 1
    )[0]
    m00_m01 = completed.split(
        "\n#### M00 authority alignment and M01 environment diagnostic\n", 1
    )[1].split("\n#### M02 local adoption and post-adoption hardening\n", 1)[0]
    m02 = completed.split(
        "\n#### M02 local adoption and post-adoption hardening\n", 1
    )[1].split("\n#### Post-M02 cleanup and target closeout\n", 1)[0]
    post_m02 = completed.split("\n#### Post-M02 cleanup and target closeout\n", 1)[1].split(
        "\n#### Post-H4R3 local adoption closeout\n", 1
    )[0]
    h4r3 = completed.split("\n#### Post-H4R3 local adoption closeout\n", 1)[1]
    historical_aq = historical.split(
        "\n### Historical Agent Quality Evidence\n", 1
    )[1].split("\n### Application Pilot\n", 1)[0]
    historical_handoff = historical.split("\n### Post-H4R3 Local Closeout\n", 1)[1]

    authority = " ".join(authority.split())
    h01_h03 = " ".join(h01_h03.split())
    h04 = " ".join(h04.split())
    u05 = " ".join(u05.split())
    h04r = " ".join(h04r.split())
    m00_m01 = " ".join(m00_m01.split())
    m02 = " ".join(m02.split())
    post_m02 = " ".join(post_m02.split())
    h4r3 = " ".join(h4r3.split())
    historical_aq = " ".join(historical_aq.split())
    historical_handoff = " ".join(historical_handoff.split())

    for evidence in [
        "`68b5971325a8371a259c63db081d209fba005b96`",
        "`78100a50a1ff8013492b39023b2d6a77e8e4cbba`",
        "`5568442d96df40a99a22862d273dfc7b005e0a97`",
        "PROPOSED / PENDING INTEGRATION",
        "PARTIAL / HOLD",
        "70 bytes",
        "837 passed / 10 skipped / 414 deselected",
        "1251 passed / 10 skipped",
        "48` paths",
        "authorization_status=NOT_AUTHENTICATED",
    ]:
        assert evidence in h01_h03
    assert "`965fb86de1a8a307c646874d17d44c60c5dd9cf8`" in authority
    assert "`ffc90e0f0801979bf67de4a5b32aaf8fc2745a0d`" in authority
    assert "GUARDED OLD VALUE" in authority
    assert "LOCALLY ADOPTED / EXACT-SHA CORE+FULL VERIFIED" in authority
    assert "H04LW recorded `Core PASS`" in h04
    assert "Full step remained" in h04
    assert "H04LR stopped with a path-length `HOLD`" in h04
    assert "H04LR2 recovered Full at the same adopted exact SHA with `Full PASS`" in h04
    assert "`7 commits/20 paths` with `GO`" in u05
    assert "`14 worktrees clean`" in u05
    assert "no rename, delete, or mode change" in u05
    assert "cached `origin` observation is not represented as live remote state" in u05
    assert "`db748759ed1c4f1b7c5cbce84180c598eaa6cdb4`" in h04r
    assert "`be49a668b09a85c9316da17bd6c3c40192ee68ed`" in h04r
    assert "Focused verification passed `11/11`" in h04r
    assert "local Full passed `130`" in h04r
    assert "Hosted verification was `NOT RUN`" in h04r
    assert "`DEPENDENCY_HOLD`" in h04r
    for evidence in [
        "`2cfb40d72eafdd40ff95e99fa35ded11b57496f6`",
        "Focused environment tests passed",
        "`32`",
        "Core passed `840`",
        "Full passed `1254`",
        "`32/34` valid with two stale approved sources",
        "PENDING OWNER APPROVAL / NOT AUTHORIZED",
    ]:
        assert evidence in m00_m01
    for evidence in [
        "`5393dc8ca9762fff91ffa2b9aaf9680f3c6d63e3`",
        "original M02 package passed postflight",
        "`BLOCKED`",
        "`WRITE_SET_EXCEEDED`",
        "`CONTRACT_CHANGE_REQUIRED`",
        "`APPROVAL_REF_INVALID`",
        "authorization_status=NOT_AUTHENTICATED",
        "Full was `NOT RUN`",
    ]:
        assert evidence in m02
    for evidence in [
        "`bd434a200f4054f9b41eeea085183ff0df25c70b`",
        "`c0ffc1d5ddd40bb050d10c0f6e42f93b7d16858c`",
        "`main@1f9677a13044770bfb3be89ab910127674851d49`",
        "`53de64a1a19ec5d50849ebda54bbec619e4097a1`",
        "static `153 passed`",
        "Core `841 passed / 10 skipped / 416 deselected`",
        "AQ-R5F, AQ-R5H, AQ-R5I, and AQ-R5J remain historical",
        "`FROZEN / NOT_ADOPTED`",
    ]:
        assert evidence in post_m02
    for evidence in [
        "`80d1ac15d6c036f7d914bfe606664a7daac2378f`",
        "`841 passed / 10 skipped / 414 deselected`",
        "corpus digest `34/34`",
        "eval `15/15`",
        "quality gate `8/8`",
        "mandatory postflight",
        "owner-approved fast-forward",
        "were `NOT RUN`",
    ]:
        assert evidence in h4r3
    for evidence in [
        "19 planned trials",
        "five replay tasks",
        "aggregate remains `HOLD`",
        "strict 3-trial task rate: `0.0`",
        "strict 5-trial critical task rate: `0.0`",
        "`17 PASS / 2 FAIL`",
        "confirmed semantic blockers: `5`",
        "`artifacts/agent-quality-baseline.json` was not created",
    ]:
        assert evidence in historical_aq
    assert "`REDESIGN_BEFORE_TRIAL`" in historical_handoff
    assert "Provider/API/model execution" in historical_handoff
    assert "are `NOT RUN`" in historical_handoff
    assert "Durable audit automation | Held" in roadmap
    assert "The authoritative order is:" in roadmap
    authoritative_order = roadmap.split("The authoritative order is:", 1)[1].split(
        "\n## Dependency Rules", 1
    )[0]
    assert authoritative_order.index("Hosted exact-SHA") < authoritative_order.index(
        "dirty-worktree checkpoint"
    )
    assert "Loxfs remains evidence-only by default" in roadmap
    assert "Stock first" in roadmap
    assert "RSID second" in roadmap
    assert "AQ-R5K passed package-bound structural verification" in roadmap
    assert "exact-F" not in status
    assert "### F —" not in status
    release_state_docs = {
        "STATUS.md": status,
        "README.md": readme,
        "docs/AI_HANDOFF.md": handoff,
        "docs/CAPABILITY_IMPLEMENTATION_ROADMAP.md": roadmap,
        "docs/LOCAL_PACKAGE_CHECKLIST.md": checklist,
    }
    for path, text in release_state_docs.items():
        normalized_text = " ".join(text.split())
        assert "`HISTORICAL_INVALID / REFRESH_NOT_RUN`" not in normalized_text, path
        if path != "STATUS.md":
            assert "`STATUS.md`" in normalized_text, path
    assert "decide whether it should include an eval report" not in normalized_next_step
    assert "Review the verified verification-lane branch tip" not in normalized_status
    assert "decide whether to promote it to local `main`" not in normalized_status
    assert "have been promoted to local `main`" not in normalized_status
    assert "Complete the core-only integration checks" not in normalized_status

    closeout = Path("prompts/task_contract/verification_closeout.md").read_text(
        encoding="utf-8"
    )
    normalized_closeout = " ".join(closeout.split())
    assert "Next-step authority: [ADVISORY / ADOPTED] (default: `ADVISORY`)" in closeout
    for required_adoption_field in [
        "explicit owner decision",
        "exact adopted ref/SHA",
        "adopted `STATUS.md` basis",
        "required cumulative verification disposition",
        "required digest disposition",
        "integration-owner disposition",
    ]:
        assert required_adoption_field in closeout
    for non_adopting_evidence in [
        "`PASS`",
        "`V2`",
        "`V3`",
        "postflight result",
        "`plan_digest`",
    ]:
        assert non_adopting_evidence in closeout
    assert "cannot adopt itself" in closeout
    assert "H01 closeout itself remains `PROPOSED / PENDING INTEGRATION`" in normalized_closeout
    for hosted_field in [
        "Workflow repository identity:",
        "Harness workflow SHA:",
        "Harness Hosted executor/status/run:",
        "Target base/head SHA:",
        "Target verification executor/status:",
        "Target Hosted status/run:",
    ]:
        assert hosted_field in closeout
    assert "record Target Hosted status/run as `NOT RUN`" in normalized_closeout
    assert (
        "Harness Hosted PASS does not establish target-repository Hosted PASS"
        in normalized_closeout
    )

    assert "manual read-only `.github/workflows/local-verify.yml`" in usage
    assert "`workflow_dispatch` with an exact commit SHA" in usage
    assert "is not automatic and is not a required check" in usage
    assert "`manual_github_release_evidence_export`" in usage
    assert "Hosted Integration Verify performs no artifact upload" in " ".join(usage.split())
    assert usage.index("pytest for the selected `Routine`, `Core`, or `Full` lane") < usage.index(
        "standalone `python scripts/run_eval.py`"
    ) < usage.index("core `python scripts/quality_gate.py`") < usage.index(
        "profile render dry-runs"
    )
    assert "requirements-dev.txt" in usage
    assert "requirements-dev.lock" in usage
    assert "python -m pip check" in usage

    assert "local release generators" in checklist
    assert (
        "separate artifact-regeneration and package-inclusion approval"
        in normalized_checklist
    )
    assert "This checklist does not itself run them" in checklist
    release_boundary_clauses = {
        "README.md": "does not authorize an automatic trigger, tag, github release, signing, publication, deployment, secret use, or `origin/main` mutation.",
        "docs/AI_HANDOFF.md": "does not authorize automatic triggers, durable distribution, tag, signing, publication, deployment, `origin/main` mutation, or downstream access.",
        "docs/CAPABILITY_IMPLEMENTATION_ROADMAP.md": "publication still requires an explicit target and owner approval.",
        "docs/LOCAL_PACKAGE_CHECKLIST.md": "this checklist does not authorize its execution or package inclusion.",
    }
    for path, clause in release_boundary_clauses.items():
        normalized_text = " ".join(release_state_docs[path].split()).lower()
        assert clause in normalized_text, path

    assert "focused development and narrow test commands" in runtime
    assert "exact `LOCAL_INTEGRATION (V2)` verification run" in runtime
    install = "python -m pip install --require-hashes --only-binary=:all: -r requirements-dev.lock"
    assert runtime.index(install) < runtime.index(
        "python -m pip check"
    )


def test_current_authority_is_manifest_driven() -> None:
    manifest = json.loads(Path(docs_gate.MANIFEST_PATH).read_text(encoding="utf-8"))
    handoff = Path("docs/AI_HANDOFF.md").read_text(encoding="utf-8")
    agents = Path("AGENTS.md").read_text(encoding="utf-8")
    readme = Path("README.md").read_text(encoding="utf-8")

    assert manifest["current_state"] == "CORE_HARNESS_READY"
    assert manifest["default_read_order"][0:2] == [
        "AGENTS.md",
        docs_gate.MANIFEST_PATH,
    ]
    assert set(manifest["default_read_order"]).issubset(set(manifest["current_authority"]))
    assert "ACCEPTANCE_TRACE.md" not in manifest["default_read_order"]
    assert "docs/PROFILE_MATRIX.md" not in manifest["default_read_order"]
    assert manifest["default_read_order"] == [
        "AGENTS.md",
        docs_gate.MANIFEST_PATH,
        "STATUS.md",
        "docs/SAFETY_POLICY.md",
    ]
    assert manifest["conditional_read_order"]["product_scope"] == [
        "PRODUCT.md", "MVP.md"
    ]
    assert manifest["conditional_read_order"]["handoff"] == [
        "docs/AI_HANDOFF.md"
    ]
    assert manifest["operational_inputs"] == [
        "docs/APPROVED_CORPUS_SOURCE_SET.v2.json",
        "docs/DOWNSTREAM_PRODUCT_INTEGRATION_BOUNDARY_REVIEW.md",
        "docs/JSON_EVIDENCE_POLICY.md",
        "docs/VERIFICATION_IMPACT_MAP.json",
        "evals/agentic/agent-role-profiles.json",
        "evals/agentic/suites/agentic-regression-v2.json",
    ]
    assert (
        manifest["unlisted_document_policy"]
        == "non_authoritative_reference_only_except_declared_operational_inputs"
    )
    assert "Read `STATUS.md` for the current human summary" in handoff
    assert "## Current Phase" not in handoff
    assert "## Next Recommended Step" not in handoff
    expected_numbered = [
        f"{index}. {path}"
        for index, path in enumerate(manifest["default_read_order"], start=1)
    ]
    for line in expected_numbered:
        assert line in agents
        assert line in readme
    assert "GitHub Actions workflow is not installed" not in handoff
    assert "recommended next work is Phase 3" not in handoff
    assert "## State And Evidence Navigation" in handoff
    assert "../ACCEPTANCE_TRACE.md#historical-local-checkpoints" in handoff
    assert re.search(r"(?<![0-9a-f])[0-9a-f]{40}(?![0-9a-f])", handoff) is None
    assert re.search(r"\b\d+ passed\b", handoff) is None


@pytest.mark.parametrize("stale_evidence", ["1254 passed", "3 passed"])
def test_current_authority_rejects_stale_pass_counts(
    monkeypatch: pytest.MonkeyPatch, stale_evidence: str
) -> None:
    original_read_text = Path.read_text

    def read_text_with_stale_handoff(path: Path, *args, **kwargs) -> str:
        text = original_read_text(path, *args, **kwargs)
        if path == Path("docs/AI_HANDOFF.md"):
            return f"{text}\n{stale_evidence}\n"
        return text

    monkeypatch.setattr(Path, "read_text", read_text_with_stale_handoff)

    with pytest.raises(AssertionError):
        test_current_authority_is_manifest_driven()


def test_top_level_architecture_and_capability_docs_are_current_and_compact() -> None:
    architecture = Path("docs/ARCHITECTURE.md").read_text(encoding="utf-8")
    spec = Path("docs/HARNESS_SPEC.md").read_text(encoding="utf-8")
    roadmap = Path("docs/CAPABILITY_IMPLEMENTATION_ROADMAP.md").read_text(
        encoding="utf-8"
    )
    normalized_roadmap = " ".join(roadmap.split())
    readme = Path("README.md").read_text(encoding="utf-8")

    assert "GitHub Actions workflow is still NOT INSTALLED" not in architecture
    assert "no `.github/workflows` file is installed" not in architecture
    assert "Agent Quality Plane" in architecture
    assert "work-package" in spec
    assert len(roadmap.splitlines()) <= 200
    assert "## Capability Registry" in roadmap
    assert "### Phase " not in roadmap
    assert "No additional implementation capability is selected" in normalized_roadmap
    assert "serial work-package schema v3" in normalized_roadmap
    assert "## Read-Only Validation" in readme
    assert "## Artifact-Writing Release Verification" in readme


def test_work_package_v2_policy_separates_plan_from_authorization() -> None:
    change_control = Path("docs/CHANGE_CONTROL.md").read_text(encoding="utf-8")

    for field in ["contract_basis_sha", "contract_frozen_paths"]:
        assert f"`{field}`" in change_control
    for phrase in [
        "case-insensitive",
        "parent/child",
        "CONTRACT_CHANGE_REQUIRED",
        "`authorization_status`",
        "`NOT_AUTHENTICATED`",
    ]:
        assert phrase in change_control


def test_protocol_namespace_ownership_is_unambiguous_in_current_policy() -> None:
    manifest = json.loads(
        Path("docs/AUTHORITY_MANIFEST.json").read_text(encoding="utf-8")
    )
    expected = {
        "agent_run_evidence_schema": "docs/AGENT_QUALITY_STABILITY_POLICY.md",
        "release_provenance_schema": "docs/SBOM_PROVENANCE_PLAN.md",
        "verification_tier": "docs/VERIFICATION.md",
        "work_package_schema": "docs/CHANGE_CONTROL.md",
    }
    assert manifest["namespace_authority"] == expected

    current_policy_paths = sorted(
        set(manifest["current_authority"]) | set(manifest["durable_policy"])
    )
    tier_table_owners = []
    for path in current_policy_paths:
        text = Path(path).read_text(encoding="utf-8")
        if "## Verification Tiers" in text:
            tier_table_owners.append(path)
        assert "work-package v3" not in text, path

    assert tier_table_owners == ["docs/VERIFICATION.md"]

    verification = Path("docs/VERIFICATION.md").read_text(encoding="utf-8")
    change_control = Path("docs/CHANGE_CONTROL.md").read_text(encoding="utf-8")
    task_contract = Path("prompts/task_contract/task_contract.md").read_text(
        encoding="utf-8"
    )
    closeout = Path(
        "prompts/task_contract/verification_closeout.md"
    ).read_text(encoding="utf-8")
    for semantic_name in [
        "CONTRACT_SCOPE",
        "FOCUSED_FEATURE",
        "LOCAL_INTEGRATION",
        "HOSTED_EXACT_SHA",
    ]:
        assert f"`{semantic_name}`" in verification

    for text in [change_control, verification, task_contract]:
        assert "`--package-root`" in text
        assert "--repo-root" in text
    assert "same-root / external-local-control-plane" in closeout
    assert "identical package bytes and package-root class" in closeout
    assert "stderr" in change_control
    assert "stderr wording is diagnostic only" in task_contract
    assert "absolute repository, package-root, host, account" in closeout

    status = Path("STATUS.md").read_text(encoding="utf-8")
    roadmap = Path("docs/CAPABILITY_IMPLEMENTATION_ROADMAP.md").read_text(
        encoding="utf-8"
    )
    assert "Exact-SHA export run `" not in status
    assert "Selected; contract frozen" not in roadmap
    assert "Hardened; refresh required" not in roadmap


def test_acceptance_trace_is_historical_through_last_existing_checkpoint() -> None:
    text = Path("ACCEPTANCE_TRACE.md").read_text(encoding="utf-8")

    assert "AT-001 through AT-282 are preserved as historical" in text
    assert "`docs/AUTHORITY_MANIFEST.json`" in text
    assert "| AT-281 | current checkpoint |" in text
    assert text.count("| AT-282 | current checkpoint |") == 1
    assert "| AT-283 |" not in text
    assert text.count("\n## Historical Local Checkpoints\n") == 1

    history = text.split("\n## Historical Local Checkpoints\n", 1)[1]
    assert (
        "at source commit "
        "`5670eec15bd3dd18a5f67a55828ee179f99eac3b`"
    ) in history
    assert "This relocation adds no execution result, adoption decision, or AT-283" in history
    assert "AT-001 through AT-282 remain unchanged" in history
    for heading in [
        "### Authority Basis",
        "### Completed Checkpoint",
        "#### H01-H03 and recovery history",
        "#### H04 closeout and recovery history",
        "#### U05 whole-repository audit",
        "#### H04R Launchpad downstream pilot",
        "#### M00 authority alignment and M01 environment diagnostic",
        "#### M02 local adoption and post-adoption hardening",
        "#### Post-M02 cleanup and target closeout",
        "#### Post-H4R3 local adoption closeout",
        "### Historical Agent Quality Evidence",
        "### Application Pilot",
        "### Post-H4R3 Local Closeout",
    ]:
        assert history.count(heading) == 1

    assert history.index("### Authority Basis") < history.index(
        "### Completed Checkpoint"
    ) < history.index("### Historical Agent Quality Evidence") < history.index(
        "### Application Pilot"
    ) < history.index("### Post-H4R3 Local Closeout")
    assert "CURRENT LOCAL MAIN /" not in history


def test_local_verify_runs_console_eval_with_narrow_boundary() -> None:
    text = Path(".github/workflows/local-verify.yml").read_text(encoding="utf-8")
    export_job = Path(".github/workflows/release-evidence-export.yml").read_text(
        encoding="utf-8"
    )
    verify_job = text.split("  verify:\n", 1)[1]
    verify_python = r".\.venv\Scripts\python.exe"
    tests_command = (
        f'run: {verify_python} -m pytest tests -m "not optional_agent_quality and '
        'not optional_hermes_mcp and not optional_local_rag" --durations=50 -rs'
    )
    eval_command = f"run: {verify_python} scripts/run_eval.py"
    quality_gate_command = f"run: {verify_python} scripts/quality_gate.py"

    assert "workflow_dispatch:" in text
    assert "expected_sha:" in text
    assert "mode:" not in text
    assert "required: true" in text
    assert "ref: ${{ inputs.expected_sha }}" in text
    assert "git rev-parse HEAD" in text
    assert "workflow definition commit does not match expected_sha" in text
    assert "^[0-9a-f]{40}$" in text
    assert "permissions:\n  contents: read" in text
    assert "actions/checkout@fbc6f3992d24b796d5a048ff273f7fcc4a7b6c09" in text
    assert "actions/setup-python@ece7cb06caefa5fff74198d8649806c4678c61a1" in text
    assert "persist-credentials: false" in text
    assert 'python-version: "3.12.10"' in text
    assert "python-version-file:" not in text
    assert "check-latest: false" in text
    assert "run: python -m venv .venv" in text
    install = f"{verify_python} -m pip install --require-hashes --only-binary=:all: -r requirements-dev.lock"
    install_step = (
        "      - name: Install development requirements\n"
        "        run: |\n"
        f"          {install}\n"
    )
    assert install_step in text
    assert f"run: {install}" not in text
    assert verify_job.count(install) == 1
    assert export_job.count(install) == 1
    verifier = (
        f"{verify_python} scripts/verify_dev_environment.py "
        "--expected-version-file .python-version --lock requirements-dev.lock --json"
    )
    pip_check = f"{verify_python} -m pip check"
    assert verifier in verify_job
    assert pip_check in verify_job
    assert 'PYTEST_DISABLE_PLUGIN_AUTOLOAD: "1"' in text
    assert 'PYTEST_ADDOPTS: ""' in text
    assert 'PYTEST_PLUGINS: ""' in text
    assert 'PYTHONPATH: ""' in text
    assert verify_job.count(eval_command) == 1
    assert (
        verify_job.index(install)
        < verify_job.index(verifier)
        < verify_job.index(pip_check)
        < verify_job.index(tests_command)
        < verify_job.index(eval_command)
        < verify_job.index(quality_gate_command)
    )
    assert "inputs.mode" not in verify_job
    assert "upload-artifact" not in verify_job
    assert "jobs:\n  export:" in export_job
    assert "scripts/run_release_verify.ps1 -EvidenceContext GitHubActionsManualExport" in export_job
    assert "actions/upload-artifact@043fb46d1a93c77aae656e7c1c64a875d1fc6a0a" in export_job
    assert "retention-days: 1" in export_job
    assert "if-no-files-found: error" in export_job
    assert "include-hidden-files: false" in export_job
    assert "overwrite: false" in export_job
    assert "release wrapper changed paths outside the exact six-file contract" in export_job
    assert "release manifest git_ref does not match the dispatched branch" in export_job
    assert "GITHUB_SHA" in verify_job and "GITHUB_SHA" in export_job
    combined_workflows = text + export_job
    for forbidden in [
        "--report",
        "--summary-report",
        "--cases-report",
        "pull_request:",
        "push:",
        "secrets:",
    ]:
        assert forbidden not in combined_workflows


def test_local_wrapper_runs_console_eval_and_release_refreshes_present_report() -> None:
    local = Path("scripts/run_local_verify.ps1").read_text(encoding="utf-8")
    release = Path("scripts/run_release_verify.ps1").read_text(encoding="utf-8")

    pytest_step = 'Invoke-PythonStep "pytest"'
    eval_step = 'Invoke-PythonStep "standalone eval" @("scripts/run_eval.py")'
    quality_step = 'Invoke-PythonStep "quality gate"'
    environment_step = 'Invoke-PythonStep "development environment"'
    assert local.count(eval_step) == 1
    assert (
        local.index(environment_step)
        < local.index(pytest_step)
        < local.index(eval_step)
        < local.index(quality_step)
    )
    assert "scripts/run_local_verify.ps1" in release
    report_refresh = (
        'Invoke-PythonStep "optional eval report refresh" '
        '@("scripts/run_eval.py", "--report", $EvalReportPath)'
    )
    assert release.count(report_refresh) == 1
    assert '[ValidateSet("Local", "GitHubActionsManualExport")]' in release
    assert '[string]$EvidenceContext = "Local"' in release
    assert '$env:GITHUB_ACTIONS -cne "true"' in release
    assert '$env:GITHUB_EVENT_NAME -cne "workflow_dispatch"' in release
    assert '$headCommit -cne $env:GITHUB_SHA' in release
    assert '$env:GITHUB_REF_TYPE -cne "branch"' in release
    assert 'git check-ref-format --branch $env:GITHUB_REF_NAME' in release
    assert 'git switch --create $env:GITHUB_REF_NAME $env:GITHUB_SHA' in release
    assert '$currentBranch -cne $env:GITHUB_REF_NAME' in release
    assert '@("--execution-context", "github_actions_manual_export")' in release
    assert "Test-Path -LiteralPath" in release
    selector = "$PythonCommand = Find-Python"
    propagation = "$env:PYTHON = $PythonCommand"
    local_verify = (
        'Invoke-PowerShellStep "local verification wrapper" '
        '(Join-Path $RepoRoot "scripts/run_local_verify.ps1")'
    )
    release_generation = 'Invoke-PythonStep "release manifest generation"'
    clean_tree = "Assert-CleanGitTree"
    sbom_generation = 'Invoke-OptionalPythonScript "optional SBOM generation"'
    provenance_generation = 'Invoke-OptionalPythonScript "optional provenance generation"'
    checksum_generation = 'Invoke-PythonStep "final checksum generation"'
    checksum_verification = 'Invoke-PythonStep "checksum verification"'
    assert release.count(selector) == 1
    assert (
        release.index(selector)
        < release.index(propagation)
        < release.rindex(clean_tree)
        < release.index(local_verify)
        < release.index(release_generation)
        < release.index(report_refresh)
        < release.index(sbom_generation)
        < release.index(provenance_generation)
        < release.index(checksum_generation)
        < release.index(checksum_verification)
    )
    assert "--allow-missing" not in release
    assert release.count("scripts/generate_checksums.py") == 2


def test_local_wrapper_defaults_to_full_and_routine_excludes_only_exact_held_files() -> None:
    local = Path("scripts/run_local_verify.ps1").read_text(encoding="utf-8")
    held_block = local.split("$RoutineHeldTestFiles = @(", 1)[1].split("\n)", 1)[0]
    expected_held = {
        "tests/test_agent_quality_aggregation.py",
        "tests/test_agent_quality_capture.py",
        "tests/test_agent_quality_cli.py",
        "tests/test_agent_quality_contracts.py",
        "tests/test_agent_quality_semantic_failure.py",
        "tests/test_agent_quality_trial_validation.py",
        "tests/test_agent_role_profiles.py",
        "tests/test_hermes_git_push_preflight.py",
        "tests/test_hermes_git_push_preflight_durable_writer_proposal.py",
        "tests/test_hermes_git_push_preflight_evidence_decision.py",
        "tests/test_hermes_git_push_preflight_output_contract.py",
        "tests/test_hermes_git_push_preflight_receipt_trace_plan.py",
        "tests/test_hermes_git_push_preflight_receipt_writer.py",
        "tests/test_hermes_git_push_preflight_schema_alignment.py",
        "tests/test_hermes_git_push_preflight_selection_review.py",
        "tests/test_hermes_git_push_preflight_tracked_receipt_contract.py",
        "tests/test_hermes_git_push_preflight_tracked_receipt_policy.py",
        "tests/test_hermes_git_push_preflight_tracked_receipt_post_generation_review.py",
        "tests/test_hermes_git_push_preflight_usage_probe.py",
        "tests/test_hermes_git_push_preflight_writer.py",
        "tests/test_hermes_git_push_preflight_writer_persistence_hold.py",
        "tests/test_hermes_mcp_security_alignment.py",
        "tests/test_hermes_preflight_caller_boundary.py",
        "tests/test_hermes_preflight_use_planning_contract.py",
        "tests/test_hermes_sidecar.py",
        "tests/test_hermes_sidecar_planning_contract.py",
        "tests/test_hermes_sidecar_result_schema_contract.py",
        "tests/test_local_rag_retriever.py",
        "tests/test_mcp_tool_boundary_contract.py",
    }
    declared_held = {
        line.strip().strip('\",')
        for line in held_block.splitlines()
        if line.strip().startswith('\"tests/')
    }

    assert '[ValidateSet("Full", "Routine", "Core")]' in local
    assert '[string]$Lane = "Full"' in local
    assert '[string]$PytestBaseTempRoot' in local
    assert '$PSBoundParameters.ContainsKey("PytestBaseTempRoot")' in local
    assert '"-p", "no:cacheprovider"' in local
    assert '@("--basetemp", $PytestBaseTempPath)' in local
    assert declared_held == expected_held
    assert "*" not in held_block
    assert '$Lane -eq "Routine"' in local
    assert '$PytestArgs += @("--ignore", $heldTestFile)' in local
    assert "Test-Path -LiteralPath $heldTestPath -PathType Leaf" in local
    assert 'Invoke-PythonStep "pytest" $PytestArgs' in local


def _probe_temp_commands() -> str:
    return (
        f'@if "%~1"=="-B" ("{sys.executable}" %* & exit /b)\r\n'
        f'@if defined HARNESS_VERIFY_TREE "{sys.executable}" -B -c '
        '"from scripts.verification_temp import RunTree, Path, os; '
        "tree=RunTree(Path(os.environ['HARNESS_VERIFY_TREE'])); "
        'tree.finish(tree.seal(), deferred=True)"\r\n'
    )


def _wrapper_pytest_args(
    tmp_path: Path, lane: str, *, explicit: bool, basetemp_root: Path | None = None
) -> list[str]:
    invocation_kind = "explicit" if explicit else "default"
    if basetemp_root is not None:
        invocation_kind += "-basetemp"
    argument_log = tmp_path / f"{lane.lower()}-{invocation_kind}-arguments.txt"
    python_shim = tmp_path / f"python-{lane.lower()}-{invocation_kind}.cmd"
    python_shim.write_text(
        _probe_temp_commands() + '@echo off\r\n>>"%CODEX_TEST_ARGUMENT_LOG%" echo %*\r\nexit /b 0\r\n',
        encoding="utf-8",
    )
    environment = os.environ.copy()
    environment["PYTHON"] = str(python_shim)
    environment["CODEX_TEST_ARGUMENT_LOG"] = str(argument_log)
    command = [
        "powershell.exe",
        "-NoProfile",
        "-ExecutionPolicy",
        "Bypass",
        "-File",
        "scripts/run_local_verify.ps1",
    ]
    if explicit:
        command.extend(["-Lane", lane])
    if basetemp_root is not None:
        command.extend(["-PytestBaseTempRoot", str(basetemp_root)])
    result = subprocess.run(
        command,
        cwd=Path.cwd(),
        env=environment,
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    invocations = argument_log.read_text(encoding="utf-8").splitlines()
    pytest_invocation = next(
        invocation for invocation in invocations if invocation.startswith("-m pytest ")
    )
    parsed = shlex.split(pytest_invocation, posix=False)
    normalized = [
        argument[1:-1]
        if len(argument) >= 2 and argument.startswith('"') and argument.endswith('"')
        else argument
        for argument in parsed
    ]
    return normalized[2:]


def _run_wrapper_basetemp_validation(
    tmp_path: Path, label: str, root: str | Path
) -> tuple[subprocess.CompletedProcess[bytes], Path]:
    argument_log = tmp_path / f"{label}-arguments.txt"
    python_shim = tmp_path / f"python-{label}.cmd"
    python_shim.write_text(
        '@echo off\r\n>>"%CODEX_TEST_ARGUMENT_LOG%" echo %*\r\nexit /b 0\r\n',
        encoding="utf-8",
    )
    environment = os.environ.copy()
    environment["PYTHON"] = str(python_shim)
    environment["CODEX_TEST_ARGUMENT_LOG"] = str(argument_log)
    result = subprocess.run(
        [
            "powershell.exe",
            "-NoProfile",
            "-ExecutionPolicy",
            "Bypass",
            "-File",
            "scripts/run_local_verify.ps1",
            "-PytestBaseTempRoot",
            str(root),
        ],
        cwd=Path.cwd(),
        env=environment,
        capture_output=True,
        timeout=60,
        check=False,
    )
    return result, argument_log


def _parse_environment_probe(path: Path) -> list[dict[str, str]]:
    records: list[dict[str, str]] = []
    current: dict[str, str] | None = None
    for line in path.read_text(encoding="utf-8").splitlines():
        if line == "BEGIN":
            current = {}
            continue
        if line == "END":
            assert current is not None
            records.append(current)
            current = None
            continue
        assert current is not None
        key, separator, value = line.partition("=")
        assert separator
        current[key] = value
    assert current is None
    return records


def _environment_probe_batch(log_variable: str, *, exit_code: int = 0) -> str:
    keys = [
        "ARGS",
        *sorted(AMBIENT_GIT_ROUTING_KEYS),
        "GIT_CONFIG_COUNT",
        "GIT_CONFIG_NOSYSTEM",
        "GIT_CONFIG_GLOBAL",
        "GIT_TERMINAL_PROMPT",
        "GCM_INTERACTIVE",
        "GIT_NO_REPLACE_OBJECTS",
        "GIT_OPTIONAL_LOCKS",
        *[
            name
            for index in range(7)
            for name in (f"GIT_CONFIG_KEY_{index}", f"GIT_CONFIG_VALUE_{index}")
        ],
        "PYTEST_ADDOPTS",
        "PYTEST_PLUGINS",
        "PYTHONPATH",
        "PYTEST_DISABLE_PLUGIN_AUTOLOAD",
    ]
    lines = ["@echo off", _probe_temp_commands(), f'>>"%{log_variable}%" echo BEGIN']
    for key in keys:
        value = "%*" if key == "ARGS" else f"%{key}%"
        lines.append(f'>>"%{log_variable}%" echo {key}={value}')
    lines.extend([f'>>"%{log_variable}%" echo END', f"exit /b {exit_code}"])
    return "\r\n".join(lines) + "\r\n"


def _assert_hermetic_git_probe(
    record: dict[str, str], repo_root: Path
) -> None:
    for name in AMBIENT_GIT_ROUTING_KEYS:
        assert record[name] == ""
    assert record["GIT_CONFIG_COUNT"] == str(len(FIXED_GIT_CONFIG))
    assert record["GIT_CONFIG_NOSYSTEM"] == "1"
    assert record["GIT_CONFIG_GLOBAL"].casefold() in {"nul", os.devnull.casefold()}
    assert record["GIT_TERMINAL_PROMPT"] == "0"
    assert record["GCM_INTERACTIVE"] == "Never"
    assert record["GIT_NO_REPLACE_OBJECTS"] == "1"
    assert record["GIT_OPTIONAL_LOCKS"] == "0"
    for index, (expected_key, expected_value) in enumerate(FIXED_GIT_CONFIG):
        assert record[f"GIT_CONFIG_KEY_{index}"] == expected_key
        observed_value = record[f"GIT_CONFIG_VALUE_{index}"]
        if index == 2:
            hooks_path = Path(observed_value)
            assert hooks_path.is_absolute()
            assert not hooks_path.exists()
        elif index == 5:
            assert Path(observed_value) == repo_root.resolve()
        else:
            assert observed_value == expected_value
    assert record["GIT_CONFIG_KEY_6"] == ""
    assert record["GIT_CONFIG_VALUE_6"] == ""


def test_pytest_session_uses_hermetic_git_environment() -> None:
    for name in AMBIENT_GIT_ROUTING_KEYS:
        assert name not in os.environ
    assert os.environ["GIT_CONFIG_COUNT"] == str(len(FIXED_GIT_CONFIG))
    assert os.environ["GIT_NO_REPLACE_OBJECTS"] == "1"
    assert os.environ["GIT_OPTIONAL_LOCKS"] == "0"
    for index, (expected_key, expected_value) in enumerate(FIXED_GIT_CONFIG):
        assert os.environ[f"GIT_CONFIG_KEY_{index}"] == expected_key
        if expected_value is not None:
            assert os.environ[f"GIT_CONFIG_VALUE_{index}"] == expected_value


def test_local_wrapper_sanitizes_git_environment_for_every_child(
    tmp_path: Path,
) -> None:
    environment_log = tmp_path / "local-wrapper-environment.log"
    python_shim = tmp_path / "python-environment-probe.cmd"
    python_shim.write_text(
        _environment_probe_batch("CODEX_TEST_ENVIRONMENT_LOG"), encoding="utf-8"
    )
    environment = os.environ.copy()
    environment.update(
        {
            "PYTHON": str(python_shim),
            "CODEX_TEST_ENVIRONMENT_LOG": str(environment_log),
            "GIT_DIR": str(tmp_path / "hostile.git"),
            "GIT_INDEX_FILE": str(tmp_path / "hostile.index"),
            "GIT_WORK_TREE": str(tmp_path / "hostile-worktree"),
            "GIT_CONFIG_PARAMETERS": "hostile",
            "GIT_CONFIG_COUNT": "9",
            "GIT_CONFIG_KEY_8": "core.hooksPath",
            "GIT_CONFIG_VALUE_8": str(tmp_path / "hostile-hooks"),
            "GIT_EXEC_PATH": str(tmp_path / "hostile-exec"),
            "GIT_NAMESPACE": "hostile",
            "PYTEST_ADDOPTS": "-k nonexistent",
            "PYTEST_PLUGINS": "hostile_plugin",
            "PYTHONPATH": str(tmp_path / "hostile-pythonpath"),
        }
    )
    result = subprocess.run(
        [
            "powershell.exe",
            "-NoProfile",
            "-ExecutionPolicy",
            "Bypass",
            "-File",
            "scripts/run_local_verify.ps1",
        ],
        cwd=Path.cwd(),
        env=environment,
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )

    assert result.returncode == 0, result.stderr
    records = _parse_environment_probe(environment_log)
    assert len(records) == 8
    assert len({record["GIT_CONFIG_VALUE_2"] for record in records}) == 1
    for record in records:
        _assert_hermetic_git_probe(record, Path.cwd())
        assert record["PYTEST_ADDOPTS"] == ""
        assert record["PYTEST_PLUGINS"] == ""
        assert record["PYTHONPATH"] == ""
        assert record["PYTEST_DISABLE_PLUGIN_AUTOLOAD"] == "1"
    pytest_record = next(record for record in records if record["ARGS"].startswith("-m pytest "))
    observed = pytest_record["ARGS"].split()
    assert observed[:-1] == [
        "-m",
        "pytest",
        "tests",
        "--durations=50",
        "-rs",
        "-p",
        "no:cacheprovider",
        "--basetemp",
    ]
    assert Path(observed[-1]).is_absolute()


def test_release_wrapper_sanitizes_environment_before_first_git_command(
    tmp_path: Path,
) -> None:
    scripts = tmp_path / "scripts"
    write(
        scripts / "run_release_verify.ps1",
        Path("scripts/run_release_verify.ps1").read_text(encoding="utf-8"),
    )
    write(
        scripts / "run_local_verify.ps1",
        Path("scripts/run_local_verify.ps1").read_text(encoding="utf-8"),
    )
    shim_dir = tmp_path / "shim"
    git_log = tmp_path / "release-git-environment.log"
    python_log = tmp_path / "release-python.log"
    write(
        shim_dir / "git.cmd",
        _environment_probe_batch("CODEX_TEST_GIT_LOG", exit_code=97),
    )
    write(
        shim_dir / "python.cmd",
        '@echo off\r\n>>"%CODEX_TEST_PYTHON_LOG%" echo %*\r\nexit /b 0\r\n',
    )
    environment = os.environ.copy()
    environment.update(
        {
            "PATH": str(shim_dir) + os.pathsep + environment["PATH"],
            "PYTHON": str(shim_dir / "python.cmd"),
            "CODEX_TEST_GIT_LOG": str(git_log),
            "CODEX_TEST_PYTHON_LOG": str(python_log),
            "GIT_DIR": str(tmp_path / "hostile.git"),
            "GIT_INDEX_FILE": str(tmp_path / "hostile.index"),
            "GIT_WORK_TREE": str(tmp_path / "hostile-worktree"),
            "GIT_CONFIG_PARAMETERS": "hostile",
            "GIT_CONFIG_COUNT": "8",
            "GIT_CONFIG_KEY_7": "core.hooksPath",
            "GIT_CONFIG_VALUE_7": str(tmp_path / "hostile-hooks"),
        }
    )
    result = subprocess.run(
        [
            "powershell.exe",
            "-NoProfile",
            "-ExecutionPolicy",
            "Bypass",
            "-File",
            str(scripts / "run_release_verify.ps1"),
        ],
        cwd=tmp_path,
        env=environment,
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )

    assert result.returncode == 97
    records = _parse_environment_probe(git_log)
    assert len(records) == 1
    assert records[0]["ARGS"] == "status --porcelain=v1 --untracked-files=all"
    _assert_hermetic_git_probe(records[0], tmp_path)
    python_invocations = python_log.read_text(encoding="utf-8").splitlines()
    assert len(python_invocations) == 1
    assert "scripts/verify_dev_environment.py" in python_invocations[0]
    assert not (tmp_path / "artifacts").exists()


def _collected_nodes(pytest_args: list[str]) -> set[str]:
    environment = os.environ.copy()
    for name in ["PYTEST_ADDOPTS", "PYTEST_PLUGINS", "PYTHONPATH"]:
        environment.pop(name, None)
    environment["PYTEST_DISABLE_PLUGIN_AUTOLOAD"] = "1"
    environment["PYTHONDONTWRITEBYTECODE"] = "1"
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "pytest",
            *pytest_args,
            "--collect-only",
            "-q",
            "-p",
            "no:cacheprovider",
        ],
        cwd=Path.cwd(),
        env=environment,
        capture_output=True,
        text=True,
        timeout=120,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    return {
        line.replace("\\", "/")
        for line in result.stdout.splitlines()
        if line.startswith(("tests/", "tests\\")) and "::" in line
    }


def test_local_wrapper_lane_arguments_produce_exact_collection_difference(
    tmp_path: Path,
) -> None:
    default_full_args = _wrapper_pytest_args(tmp_path, "Full", explicit=False)
    explicit_full_args = _wrapper_pytest_args(tmp_path, "Full", explicit=True)
    routine_args = _wrapper_pytest_args(tmp_path, "Routine", explicit=True)
    core_args = _wrapper_pytest_args(tmp_path, "Core", explicit=True)
    paths = set()
    for args in (default_full_args, explicit_full_args, routine_args, core_args):
        index = args.index("--basetemp")
        paths.add(Path(args.pop(index + 1)))
        args.pop(index)
    assert len(paths) == 4 and all(p.is_absolute() and not p.exists() for p in paths)
    assert default_full_args == explicit_full_args
    assert default_full_args == [
        "tests",
        "--durations=50",
        "-rs",
        "-p",
        "no:cacheprovider",
    ]
    assert routine_args[: len(default_full_args)] == default_full_args
    assert len(routine_args) == len(default_full_args) + (29 * 2)
    assert routine_args.count("--ignore") == 29
    assert all(
        routine_args[index] == "--ignore"
        for index in range(len(default_full_args), len(routine_args), 2)
    )

    full_nodes = _collected_nodes(default_full_args)
    routine_nodes = _collected_nodes(routine_args)
    core_nodes = _collected_nodes(core_args)
    held_files = {
        routine_args[index + 1].replace("\\", "/")
        for index, argument in enumerate(routine_args)
        if argument == "--ignore"
    }
    held_nodes = {
        node for node in full_nodes if node.split("::", 1)[0] in held_files
    }
    expected_routine_nodes = full_nodes - held_nodes

    assert held_nodes
    assert {node.split("::", 1)[0] for node in held_nodes} == held_files
    assert routine_nodes == expected_routine_nodes
    assert core_nodes == expected_routine_nodes
    assert core_args[-2:] == [
        "-m",
        "not optional_agent_quality and not optional_hermes_mcp and not optional_local_rag",
    ]
    assert any(node.startswith("tests/test_quality_gate.py::") for node in routine_nodes)
    assert any(
        node.startswith("tests/test_json_evidence_gate.py::")
        for node in routine_nodes
    )
    assert any(
        node.startswith("tests/test_release_evidence_preflight.py::")
        for node in routine_nodes
    )
    assert any(
        node.startswith("tests/test_downstream_task_contract_validator.py::")
        for node in routine_nodes
    )


@pytest.fixture(params=["default", "missing", "blocked"])
def os_temp_root(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, request: pytest.FixtureRequest,
):
    if request.param == "default":
        yield
        return

    parent = tmp_path / "unavailable-os-temp"
    if request.param == "blocked":
        parent.write_bytes(b"synthetic temp boundary")
    temp = parent / "temp"
    monkeypatch.setenv("TMP", str(temp))
    monkeypatch.setenv("TEMP", str(temp))
    yield
    # PowerShell startup itself may create a missing TEMP directory. The
    # wrapper must still work when creation is impossible, without altering
    # the existing filesystem barrier or creating a pytest child prematurely.
    if request.param == "blocked":
        assert not temp.exists()
        assert parent.read_bytes() == b"synthetic temp boundary"


def test_local_wrapper_accepts_external_pytest_basetemp_root(
    tmp_path: Path, os_temp_root,
) -> None:
    external_root = tmp_path / "external-pytest-root"
    external_root.mkdir()

    pytest_args = _wrapper_pytest_args(
        tmp_path,
        "Full",
        explicit=True,
        basetemp_root=external_root,
    )

    assert pytest_args[:7] == [
        "tests",
        "--durations=50",
        "-rs",
        "-p",
        "no:cacheprovider",
        "--basetemp",
        pytest_args[6],
    ]
    observed = Path(pytest_args[6])
    assert observed.parent.resolve() == external_root.resolve()
    assert observed.name.startswith("pytest-full-")
    assert not observed.exists()


def test_local_wrapper_rejects_invalid_pytest_basetemp_before_python(
    tmp_path: Path,
) -> None:
    cases = [
        ("relative", "relative-pytest-root", "must be an absolute path"),
        ("root-relative", r"\relative-pytest-root", "must be an absolute path"),
        ("drive-relative", f"{Path.cwd().drive}relative-pytest-root", "must be an absolute path"),
        ("missing", tmp_path / "missing-root", "must be an existing directory"),
        ("inside-repo", Path.cwd() / "tests", "must remain outside the repository"),
        ("whitespace", "   ", "must not be empty or whitespace"),
    ]

    for label, root, expected_message in cases:
        result, argument_log = _run_wrapper_basetemp_validation(
            tmp_path, label, root
        )
        assert result.returncode != 0
        assert expected_message.encode("ascii") in result.stdout + b"\n" + result.stderr
        assert not argument_log.exists()


@pytest.mark.skipif(os.name != "nt", reason="junction behavior is Windows-specific")
def test_local_wrapper_rejects_reparse_pytest_basetemp_root(tmp_path: Path) -> None:
    target = tmp_path / "junction-target"
    junction = tmp_path / "junction-root"
    target.mkdir()
    create_directory_link(junction, target)
    try:
        result, argument_log = _run_wrapper_basetemp_validation(
            tmp_path, "reparse", junction
        )
    finally:
        remove_directory_link(junction)
    assert result.returncode != 0
    assert b"must not be a reparse point" in result.stdout + b"\n" + result.stderr
    assert not argument_log.exists()


def test_local_wrapper_rejects_unknown_lane_before_execution(tmp_path: Path) -> None:
    argument_log = tmp_path / "unknown-lane-arguments.txt"
    python_shim = tmp_path / "python-unknown-lane.cmd"
    python_shim.write_text(
        '@echo off\r\n>>"%CODEX_TEST_ARGUMENT_LOG%" echo %*\r\nexit /b 0\r\n',
        encoding="utf-8",
    )
    environment = os.environ.copy()
    environment["PYTHON"] = str(python_shim)
    environment["CODEX_TEST_ARGUMENT_LOG"] = str(argument_log)
    result = subprocess.run(
        [
            "powershell.exe",
            "-NoProfile",
            "-ExecutionPolicy",
            "Bypass",
            "-File",
            "scripts/run_local_verify.ps1",
            "-Lane",
            "Unknown",
        ],
        cwd=Path.cwd(),
        env=environment,
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )

    assert result.returncode != 0
    assert not argument_log.exists()


def test_release_remains_full_and_hosted_verification_uses_core() -> None:
    release = Path("scripts/run_release_verify.ps1").read_text(encoding="utf-8")
    workflow = Path(".github/workflows/local-verify.yml").read_text(encoding="utf-8")

    assert "-Lane Routine" not in release
    assert "-Lane Routine" not in workflow
    assert '-m pytest tests -m "not optional_agent_quality and not optional_hermes_mcp and not optional_local_rag" --durations=50 -rs' in workflow
    assert "cache-dependency-path: requirements-dev.lock" in workflow


def test_eval_policy_docs_define_manual_console_integration_boundary() -> None:
    decision = Path("docs/EVAL_INTEGRATION_DECISION.md").read_text(encoding="utf-8")
    policy = Path("docs/EVAL_POLICY.md").read_text(encoding="utf-8")
    ci_policy = Path("docs/CI_POLICY.md").read_text(encoding="utf-8")
    report_plan = Path("docs/EVAL_REPORT_INTEGRATION_PLAN.md").read_text(encoding="utf-8")
    design = Path("docs/MINIMAL_EVAL_HARNESS_DESIGN.md").read_text(encoding="utf-8")
    verification = Path("docs/VERIFICATION.md").read_text(encoding="utf-8")
    limitations = Path("docs/KNOWN_LIMITATIONS.md").read_text(encoding="utf-8")

    assert "MANUAL_LOCAL_VERIFY_CONSOLE_EVAL_APPROVED" in decision
    assert "MANUAL_LOCAL_VERIFY_CONSOLE_EVAL_APPROVED" in policy
    for text in [decision, policy, ci_policy, report_plan, design, verification, limitations]:
        assert "python scripts/run_eval.py" in text
        assert "quality_gate.py" in text
    for text in [decision, policy, ci_policy, report_plan, verification]:
        assert "workflow_dispatch" in text
        assert "contents: read" in text
    for text in [decision, policy, ci_policy, report_plan, design, verification]:
        normalized = " ".join(text.lower().split())
        assert any(
            phrase in normalized
            for phrase in ["no report", "without report flags", "no eval report"]
        )
        assert "release-blocking" in text


def test_security_policy_defines_private_reporting_contract() -> None:
    text = Path("SECURITY.md").read_text(encoding="utf-8")

    for expected in [
        "security/advisories/new",
        "Do not open a public issue",
        "`main`",
        "`v0.1.0`",
        "7 calendar days",
        "14 calendar days",
        "downstream projects",
        "Do not submit secrets",
    ]:
        assert expected in text


def test_validation_scope_defines_curated_example_contract() -> None:
    text = Path("docs/VALIDATION_SCOPE.md").read_text(encoding="utf-8")

    assert "curated regression skeletons" in text
    assert "not byte-for-byte" in text
    assert "example_render_drift_gate" in text
    assert "file-set coverage only" in text
    assert "separate golden render fixture" in text
    assert "`evals/golden/`" in text
    assert "generated snapshots" in text
    assert "RENDER_PROVENANCE_AND_UPGRADE_PLAN.md" in text
    assert "blanket overwrite" in text


def test_render_provenance_upgrade_plan_defines_safe_update_path() -> None:
    text = Path("docs/RENDER_PROVENANCE_AND_UPGRADE_PLAN.md").read_text(encoding="utf-8")

    assert "harness_commit" in text
    assert "render_profile" in text
    assert "config_source" in text
    assert "generated snapshot basis" in text
    assert "user-editable project docs" in text
    assert "temporary directory" in text
    assert "Compare" in text or "compare" in text
    assert "Do not use blanket `--force` overwrite" in text
    assert "does not authorize" in text
    assert "downstream repository access" in text


def test_template_schema_gate_requires_seed_config(tmp_path: Path) -> None:
    minimal_repo(tmp_path)
    write(tmp_path / "template.config.example.yml", "project:\n  name: demo\n  status: draft\n")

    result = template_schema_gate.run(tmp_path)

    assert result.passed is False
    assert "status: seed" in result.messages[0]


def test_template_schema_gate_reports_full_render_tier(tmp_path: Path) -> None:
    minimal_repo(tmp_path)

    result = template_schema_gate.run(tmp_path)

    assert result.passed is True
    assert "render.tier=full" in result.messages


def test_template_schema_gate_rejects_unknown_render_tier(tmp_path: Path) -> None:
    minimal_repo(tmp_path)
    write(
        tmp_path / "template.config.example.yml",
        "project:\n  name: demo\n  status: seed\nrender:\n  tier: unknown\n",
    )

    result = template_schema_gate.run(tmp_path)

    assert result.passed is False
    assert "render tier must be one of" in result.messages[0]


def test_secret_scan_gate_detects_private_key(tmp_path: Path) -> None:
    init_git_repo(tmp_path)
    write(tmp_path / "README.md", "-----BEGIN " + "PRIVATE KEY-----\n")

    result = secret_scan_gate.run(tmp_path)

    assert result.passed is False
    assert "README.md" in result.messages[0]


def test_secret_scan_gate_ignores_local_workspace(tmp_path: Path) -> None:
    init_git_repo(tmp_path)
    write(tmp_path / "local" / "scratch.md", "-----BEGIN " + "PRIVATE KEY-----\n")

    result = secret_scan_gate.run(tmp_path)

    assert result.passed is True


def test_secret_scan_gate_checks_nested_local_named_folders(tmp_path: Path) -> None:
    init_git_repo(tmp_path)
    write(tmp_path / "docs" / "local" / "scratch.md", "-----BEGIN " + "PRIVATE KEY-----\n")

    result = secret_scan_gate.run(tmp_path)

    assert result.passed is False
    assert any("docs" in message and "local" in message for message in result.messages)


@pytest.mark.parametrize(
    "relative_path",
    [
        "config.json",
        "events.jsonl",
        "script.ps1",
        "settings.ini",
        "requirements.lock",
        "checksums.sha256",
        ".gitattributes",
        ".gitignore",
        ".python-version",
        "LICENSE",
    ],
)
def test_secret_scan_gate_checks_expanded_text_surface(
    tmp_path: Path, relative_path: str
) -> None:
    init_git_repo(tmp_path)
    write(tmp_path / relative_path, "api_key=" + "a" * 24 + "\n")

    result = secret_scan_gate.run(tmp_path)

    assert result.passed is False
    assert any(relative_path in message for message in result.messages)


@pytest.mark.parametrize("root_name", [".venv", "venv", "local"])
def test_secret_scan_gate_ignores_root_local_environments(
    tmp_path: Path, root_name: str
) -> None:
    init_git_repo(tmp_path)
    write(
        tmp_path / root_name / "nested" / "config.json",
        "api_key=" + "a" * 24 + "\n",
    )

    assert secret_scan_gate.run(tmp_path).passed is True


@pytest.mark.parametrize(
    "relative_path",
    ["local/secret", ".venv/credential", "extensionless"],
)
def test_secret_scan_gate_checks_force_tracked_ignored_and_extensionless_files(
    tmp_path: Path, relative_path: str
) -> None:
    write(tmp_path / relative_path, "api_key=" + "a" * 24 + "\n")
    init_git_repo(tmp_path)
    subprocess.run(
        ["git", "add", "-f", "--", relative_path],
        cwd=tmp_path,
        check=True,
        capture_output=True,
    )

    result = secret_scan_gate.run(tmp_path)

    assert result.passed is False
    assert any(relative_path in message for message in result.messages)


@pytest.mark.parametrize("routing_key", ["GIT_DIR", "GIT_INDEX_FILE"])
def test_git_inventory_gates_ignore_ambient_repository_routing(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    routing_key: str,
) -> None:
    target = tmp_path / "target"
    alternate = tmp_path / "alternate"
    target.mkdir()
    alternate.mkdir()
    init_git_repo(target)
    init_git_repo(alternate)
    write(target / ".venv" / "pyvenv.cfg", "home = synthetic\n")
    write(target / "extensionless", "api_key=" + "a" * 24 + "\n")
    subprocess.run(
        ["git", "-C", str(target), "add", "-f", ".venv/pyvenv.cfg", "extensionless"],
        check=True,
        capture_output=True,
    )
    write(alternate / "benign.txt", "benign\n")
    subprocess.run(
        ["git", "-C", str(alternate), "add", "benign.txt"],
        check=True,
        capture_output=True,
    )
    hostile_value = (
        alternate / ".git"
        if routing_key == "GIT_DIR"
        else alternate / ".git" / "index"
    )
    monkeypatch.setenv(routing_key, str(hostile_value))

    secret_result = secret_scan_gate.run(target)
    hygiene_result = repo_hygiene_gate.run(target)

    assert secret_result.passed is False
    assert any("extensionless matched" in message for message in secret_result.messages)
    assert hygiene_result.passed is False
    assert hygiene_result.messages == [
        f"prohibited tracked root: {Path('.venv/pyvenv.cfg')}"
    ]


def test_secret_scan_gate_fails_closed_when_git_inventory_errors(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def fail_inventory(*_args, **_kwargs):
        raise OSError("synthetic git failure")

    monkeypatch.setattr(secret_scan_gate.subprocess, "run", fail_inventory)

    result = secret_scan_gate.run(tmp_path)

    assert result.passed is False
    assert result.messages == ["tracked file inventory failed"]


def test_secret_scan_gate_fails_closed_when_git_inventory_times_out(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def timeout_inventory(*args, **_kwargs):
        raise subprocess.TimeoutExpired(args[0], 30)

    monkeypatch.setattr(secret_scan_gate.subprocess, "run", timeout_inventory)

    result = secret_scan_gate.run(tmp_path)

    assert result.passed is False
    assert result.messages == ["tracked file inventory failed"]


@pytest.mark.parametrize(
    ("result", "expected"),
    [
        (
            SimpleNamespace(returncode=128, stdout=b"", stderr=b"synthetic"),
            "tracked file inventory failed",
        ),
        (
            SimpleNamespace(
                returncode=0,
                stdout=b"a" * (secret_scan_gate.MAX_GIT_OUTPUT_BYTES + 1),
                stderr=b"",
            ),
            "tracked file inventory exceeded output limit",
        ),
        (
            SimpleNamespace(returncode=0, stdout=b"\xff\0", stderr=b""),
            "tracked file inventory is not valid UTF-8",
        ),
        (
            SimpleNamespace(returncode=0, stdout=b"../outside\0", stderr=b""),
            "tracked file inventory contains an unsafe path",
        ),
    ],
)
def test_secret_scan_gate_rejects_invalid_git_inventory(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    result: SimpleNamespace,
    expected: str,
) -> None:
    monkeypatch.setattr(
        secret_scan_gate.subprocess, "run", lambda *_args, **_kwargs: result
    )

    gate_result = secret_scan_gate.run(tmp_path)

    assert gate_result.passed is False
    assert gate_result.messages == [expected]


def test_secret_scan_gate_rejects_tracked_hardlink(tmp_path: Path) -> None:
    init_git_repo(tmp_path)
    tracked = tmp_path / "tracked.txt"
    write(tracked, "benign\n")
    subprocess.run(
        ["git", "-C", str(tmp_path), "add", "tracked.txt"], check=True
    )
    alias = tmp_path / "local" / "alias.txt"
    alias.parent.mkdir()
    os.link(tracked, alias)

    result = secret_scan_gate.run(tmp_path)

    assert result.passed is False
    assert result.messages == ["tracked.txt is a multiply-linked file"]
    alias.unlink()


def test_secret_scan_gate_rejects_tracked_parent_junction_or_symlink(
    tmp_path: Path,
) -> None:
    init_git_repo(tmp_path)
    tracked_parent = tmp_path / "linked"
    write(tracked_parent / "secret.txt", "benign\n")
    subprocess.run(
        ["git", "-C", str(tmp_path), "add", "linked/secret.txt"], check=True
    )
    (tracked_parent / "secret.txt").unlink()
    tracked_parent.rmdir()
    target = tmp_path / "local" / "outside"
    write(target / "secret.txt", "api_key=" + "a" * 24 + "\n")
    create_directory_link(tracked_parent, target)
    try:
        result = secret_scan_gate.run(tmp_path)
    finally:
        remove_directory_link(tracked_parent)

    assert result.passed is False
    assert result.messages == [
        "linked/secret.txt uses a symlink or reparse point"
    ]


def test_secret_scan_gate_rejects_tracked_leaf_reparse_or_symlink(
    tmp_path: Path,
) -> None:
    init_git_repo(tmp_path)
    tracked = tmp_path / "tracked.txt"
    write(tracked, "benign\n")
    subprocess.run(
        ["git", "-C", str(tmp_path), "add", "tracked.txt"], check=True
    )
    tracked.unlink()
    if os.name == "nt":
        target = tmp_path / "local" / "outside-directory"
        target.mkdir(parents=True)
        create_directory_link(tracked, target)
    else:
        target = tmp_path / "local" / "outside.txt"
        write(target, "api_key=" + "a" * 24 + "\n")
        tracked.symlink_to(target)
    try:
        result = secret_scan_gate.run(tmp_path)
    finally:
        if os.name == "nt":
            remove_directory_link(tracked)
        else:
            tracked.unlink()

    assert result.passed is False
    assert result.messages == ["tracked.txt uses a symlink or reparse point"]


def test_secret_scan_gate_rejects_tracked_identity_drift(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    init_git_repo(tmp_path)
    tracked = tmp_path / "tracked.txt"
    write(tracked, "benign\n")
    subprocess.run(
        ["git", "-C", str(tmp_path), "add", "tracked.txt"], check=True
    )
    original_identity = secret_scan_gate._path_identity
    identity_calls = 0

    def drifting_identity(path: Path) -> tuple[int, ...]:
        nonlocal identity_calls
        identity_calls += 1
        identity = original_identity(path)
        if identity_calls == 2:
            return (*identity[:-1], identity[-1] + 1)
        return identity

    monkeypatch.setattr(secret_scan_gate, "_path_identity", drifting_identity)

    result = secret_scan_gate.run(tmp_path)

    assert result.passed is False
    assert result.messages == ["tracked.txt identity changed while scanning"]


def test_secret_scan_gate_rejects_missing_tracked_file(tmp_path: Path) -> None:
    init_git_repo(tmp_path)
    tracked = tmp_path / "tracked.txt"
    write(tracked, "benign\n")
    subprocess.run(
        ["git", "-C", str(tmp_path), "add", "tracked.txt"], check=True
    )
    tracked.unlink()

    result = secret_scan_gate.run(tmp_path)

    assert result.passed is False
    assert result.messages == ["tracked.txt could not be scanned"]


def test_secret_scan_gate_rejects_unreadable_tracked_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    init_git_repo(tmp_path)
    tracked = tmp_path / "tracked.txt"
    write(tracked, "benign\n")
    subprocess.run(
        ["git", "-C", str(tmp_path), "add", "tracked.txt"], check=True
    )
    original_read_bytes = Path.read_bytes

    def fail_tracked_read(path: Path) -> bytes:
        if path == tracked:
            raise PermissionError("synthetic unreadable file")
        return original_read_bytes(path)

    monkeypatch.setattr(Path, "read_bytes", fail_tracked_read)

    result = secret_scan_gate.run(tmp_path)

    assert result.passed is False
    assert result.messages == ["tracked.txt could not be scanned"]


def test_secret_scan_gate_rejects_oversize_tracked_file(tmp_path: Path) -> None:
    init_git_repo(tmp_path)
    tracked = tmp_path / "tracked.txt"
    write(tracked, "a" * (secret_scan_gate.MAX_TRACKED_TEXT_BYTES + 1))
    subprocess.run(
        ["git", "-C", str(tmp_path), "add", "tracked.txt"], check=True
    )

    result = secret_scan_gate.run(tmp_path)

    assert result.passed is False
    assert result.messages == ["tracked.txt exceeds tracked text scan limit"]


def test_secret_scan_gate_prunes_untracked_reparse_directory(tmp_path: Path) -> None:
    init_git_repo(tmp_path)
    target = tmp_path / "local" / "outside"
    write(target / "secret.txt", "api_key=" + "a" * 24 + "\n")
    link = tmp_path / "linked"
    create_directory_link(link, target)
    try:
        result = secret_scan_gate.run(tmp_path)
    finally:
        remove_directory_link(link)

    assert result.passed is True


def test_repo_hygiene_gate_ignores_local_workspace(tmp_path: Path) -> None:
    write(tmp_path / "local" / "scratch.pyc", "")

    result = repo_hygiene_gate.run(tmp_path)

    assert result.passed is True


def test_repo_hygiene_gate_ignores_untracked_root_venv(tmp_path: Path) -> None:
    write(tmp_path / ".venv" / "pyvenv.cfg", "home = synthetic\n")

    result = repo_hygiene_gate.run(tmp_path)

    assert result.passed is True


def test_repo_hygiene_gate_rejects_force_tracked_root_venv(tmp_path: Path) -> None:
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    write(tmp_path / ".venv" / "pyvenv.cfg", "home = synthetic\n")
    subprocess.run(
        ["git", "-C", str(tmp_path), "add", "-f", ".venv/pyvenv.cfg"],
        check=True,
    )

    result = repo_hygiene_gate.run(tmp_path)

    assert result.passed is False
    assert result.messages == [
        f"prohibited tracked root: {Path('.venv/pyvenv.cfg')}"
    ]


def test_repo_hygiene_gate_checks_nested_local_named_folders(tmp_path: Path) -> None:
    write(tmp_path / "docs" / "local" / "scratch.pyc", "")

    result = repo_hygiene_gate.run(tmp_path)

    assert result.passed is False
    assert any("docs" in message and "local" in message for message in result.messages)


def test_repo_hygiene_iter_preserves_rglob_path_order(tmp_path: Path) -> None:
    write(tmp_path / "root.txt", "root\n")
    write(tmp_path / "alpha" / "alpha.txt", "alpha\n")
    write(tmp_path / "alpha" / "deep" / "deep.txt", "deep\n")
    write(tmp_path / "beta" / "beta.txt", "beta\n")
    write(tmp_path / "docs" / "local" / "nested.pyc", "")
    write(tmp_path / "docs" / "__pycache__" / "ignored.pyc", "")
    write(tmp_path / "local" / "ignored.pyc", "")
    expected = []
    for path in tmp_path.rglob("*"):
        relative_parts = path.relative_to(tmp_path).parts
        if relative_parts and relative_parts[0] in repo_hygiene_gate.ROOT_IGNORED_PATH_PARTS:
            continue
        if any(
            part in repo_hygiene_gate.IGNORED_PATH_PARTS
            for part in relative_parts
        ):
            continue
        if path.is_file():
            expected.append(path)

    actual = repo_hygiene_gate.iter_repo_files(tmp_path)

    assert [path.relative_to(tmp_path) for path in actual] == [
        path.relative_to(tmp_path) for path in expected
    ]


def test_repo_hygiene_iter_prunes_ignored_directories_before_visit(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    for relative in [
        ".git/deep/ignored.pyc",
        ".pytest_cache/deep/ignored.pyc",
        ".venv/deep/ignored.pyc",
        "local/deep/ignored.pyc",
        "docs/__pycache__/deep/ignored.pyc",
    ]:
        write(tmp_path / relative, "")
    write(tmp_path / "docs" / "visible.txt", "visible\n")
    original_walk = repo_hygiene_gate.os.walk
    visited: list[Path] = []

    def recording_walk(*args, **kwargs):
        for item in original_walk(*args, **kwargs):
            visited.append(Path(item[0]))
            yield item

    monkeypatch.setattr(repo_hygiene_gate.os, "walk", recording_walk)

    files = repo_hygiene_gate.iter_repo_files(tmp_path)

    assert [path.relative_to(tmp_path).as_posix() for path in files] == [
        "docs/visible.txt"
    ]
    for path in visited:
        relative = path.relative_to(tmp_path)
        assert not any(
            part in repo_hygiene_gate.IGNORED_PATH_PARTS
            for part in relative.parts
        )
        assert not (
            relative.parts
            and relative.parts[0] in repo_hygiene_gate.ROOT_IGNORED_PATH_PARTS
        )


def test_repo_hygiene_gate_prunes_directory_link_and_keeps_sibling(
    tmp_path: Path,
) -> None:
    target = tmp_path / "local" / "outside"
    write(target / "linked.pyc", "")
    link = tmp_path / "linked"
    create_directory_link(link, target)
    write(tmp_path / "docs" / "sibling.pyc", "")
    try:
        result = repo_hygiene_gate.run(tmp_path)
    finally:
        remove_directory_link(link)

    assert result.passed is False
    assert result.messages == [
        f"prohibited file suffix: {Path('docs/sibling.pyc')}"
    ]


def test_example_gate_requires_profile_phrases(tmp_path: Path) -> None:
    minimal_repo(tmp_path)
    example_dir = tmp_path / "examples" / "python_cli_minimal"
    for relative in example_gate.COMMON_REQUIRED_FILES:
        if relative == "template.config.yml":
            write(
                example_dir / relative,
                "project:\n  name: python_cli_minimal\n  status: seed\nprofile:\n  name: python_cli\nrender:\n  tier: full\n",
            )
        else:
            write(example_dir / relative, "# example\n")

    result = example_gate.run(tmp_path)

    assert result.passed is False
    assert any("pytest NOT RUN" in message for message in result.messages)


def test_example_render_drift_gate_detects_missing_rendered_file(tmp_path: Path) -> None:
    minimal_repo(tmp_path)
    write_valid_example(tmp_path, "python_cli_minimal", "python_cli")
    (tmp_path / "examples" / "python_cli_minimal" / "SOURCE_INDEX.md").unlink()

    result = example_render_drift_gate.run(tmp_path)

    assert result.passed is False
    assert any("SOURCE_INDEX.md" in message for message in result.messages)


def test_example_render_drift_gate_respects_explicit_minimal_tier(tmp_path: Path) -> None:
    minimal_repo(tmp_path)
    write_valid_example(tmp_path, "python_cli_minimal", "python_cli")
    config_path = tmp_path / "examples" / "python_cli_minimal" / "template.config.yml"
    write(config_path, config_path.read_text(encoding="utf-8").replace("tier: full", "tier: minimal"))
    (tmp_path / "examples" / "python_cli_minimal" / "SOURCE_INDEX.md").unlink()

    expected = example_render_drift_gate.expected_rendered_files(
        tmp_path, "python_cli_minimal"
    )

    assert all(path.name != "SOURCE_INDEX.md" for path in expected)


def test_rendered_golden_content_gate_detects_content_drift(tmp_path: Path) -> None:
    minimal_repo(tmp_path)
    write(tmp_path / "templates" / "base" / "README.md.template", "# changed\n")

    result = rendered_golden_content_gate.run(tmp_path)

    assert result.passed is False
    assert any("README.md" in message for message in result.messages)


def test_rendered_golden_content_gate_rejects_unknown_tier(tmp_path: Path) -> None:
    minimal_repo(tmp_path)
    fixture_path = tmp_path / rendered_golden_content_gate.FIXTURE_RELATIVE
    fixture = json.loads(fixture_path.read_text(encoding="utf-8"))
    fixture["render"]["tier"] = "unknown"
    write(fixture_path, json.dumps(fixture, indent=2) + "\n")

    result = rendered_golden_content_gate.run(tmp_path)

    assert result.passed is False
    assert "render tier must be one of" in result.messages[0]


def test_rendered_golden_content_gate_rejects_examples_fixture_paths(tmp_path: Path) -> None:
    minimal_repo(tmp_path)
    fixture = {
        "schema_version": "1",
        "render": {
            "project_name": "golden_render_python_cli",
            "project_status": "seed",
            "profile": "python_cli",
        },
        "hash_algorithm": "sha256",
        "newline_policy": "lf-normalized",
        "expected_files": [
            {
                "path": "examples/python_cli_minimal/README.md",
                "sha256": "0" * 64,
            }
        ],
    }
    write(tmp_path / rendered_golden_content_gate.FIXTURE_RELATIVE, json.dumps(fixture, indent=2) + "\n")

    result = rendered_golden_content_gate.run(tmp_path)

    assert result.passed is False
    assert any("not examples/" in message for message in result.messages)


def test_example_gate_validates_config_values(tmp_path: Path) -> None:
    minimal_repo(tmp_path)
    write_valid_example(tmp_path, "python_cli_minimal", "python_cli")
    write(
        tmp_path / "examples" / "python_cli_minimal" / "template.config.yml",
        "project:\n  name: wrong_name\n  status: seed\nprofile:\n  name: python_cli\nrender:\n  tier: full\n",
    )

    result = example_gate.run(tmp_path)

    assert result.passed is False
    assert any("project.name=python_cli_minimal" in message for message in result.messages)


def test_example_gate_requires_plc_live_write_prohibited_in_policy(tmp_path: Path) -> None:
    minimal_repo(tmp_path)
    write_valid_example(tmp_path, "plc_tool_minimal", "plc_or_device_tool")
    write(
        tmp_path / "examples" / "plc_tool_minimal" / "SAFETY_POLICY.profile.md",
        "simulator/mock first\nequipment IP ports tag live parameters\nstart stop reset mode change\n",
    )

    result = example_gate.run(tmp_path)

    assert result.passed is False
    assert any("live device write prohibited" in message for message in result.messages)


def test_quality_gate_passes_minimal_repo(tmp_path: Path) -> None:
    minimal_repo(tmp_path)
    for example_name, profile in example_gate.REQUIRED_EXAMPLES.items():
        write_valid_example(tmp_path, example_name, profile)

    summary = run_quality_gate(tmp_path)

    assert summary.passed is True
    assert len(summary.results) == 8
    assert summary.results[-1].name == "json_evidence_gate"


def _run_quality_gate_cli(repo_root: Path, *extra: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [
            sys.executable,
            "scripts/quality_gate.py",
            "--repo-root",
            str(repo_root),
            *extra,
        ],
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )


def test_quality_gate_json_cli_passes_with_fixed_safe_inventory(tmp_path: Path) -> None:
    minimal_repo(tmp_path)
    for example_name, profile in example_gate.REQUIRED_EXAMPLES.items():
        write_valid_example(tmp_path, example_name, profile)

    result = _run_quality_gate_cli(tmp_path, "--json")

    report = json.loads(result.stdout)
    assert result.returncode == report["exit_code"] == 0
    assert report == {
        "schema_version": "1",
        "checker_id": "quality_gate",
        "status": "PASS",
        "exit_code": 0,
        "counts": {"total": 8, "passed": 8, "failed": 0},
        "results": [
            {"check_id": check_id, "status": "PASS", "message_count": row["message_count"]}
            for (check_id, _, _), row in zip(
                quality_gate.GATE_INVENTORY, report["results"], strict=True
            )
        ],
        "omitted_result_count": 0,
        "reason_codes": [],
        "report_written": False,
    }
    assert len(result.stdout.splitlines()) == 1
    assert str(tmp_path) not in result.stdout
    assert "[PASS] docs_gate" in result.stderr


def test_quality_gate_json_cli_failure_keeps_unsafe_diagnostics_out_of_stdout(
    tmp_path: Path,
) -> None:
    minimal_repo(tmp_path)
    unsafe_name = "private-raw-customer-token.txt"
    manifest_path = tmp_path / docs_gate.MANIFEST_PATH
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["current_authority"].append(unsafe_name)
    write(manifest_path, json.dumps(manifest))

    result = _run_quality_gate_cli(tmp_path, "--json")

    report = json.loads(result.stdout)
    assert result.returncode == report["exit_code"] == 1
    assert report["status"] == "FAIL"
    assert report["counts"]["total"] == 8
    assert report["counts"]["failed"] >= 1
    assert "GATE_FAILED" in report["reason_codes"]
    assert unsafe_name not in result.stdout
    assert str(tmp_path) not in result.stdout
    assert unsafe_name in result.stderr
    assert report["report_written"] is False


def _quality_results(count: int = 8) -> list[SimpleNamespace]:
    results = []
    for index in range(count):
        name = (
            quality_gate.GATE_INVENTORY[index][0]
            if index < len(quality_gate.GATE_INVENTORY)
            else "unsafe-arbitrary-extra-name"
        )
        results.append(SimpleNamespace(name=name, passed=True, messages=["raw diagnostic"]))
    return results


@pytest.mark.parametrize(
    ("summary", "reason_code"),
    [
        (GateSummary(False, []), "GATE_RESULTS_EMPTY"),
        (GateSummary(True, _quality_results(7)), "GATE_RESULT_COUNT_MISMATCH"),
        (GateSummary(False, _quality_results()), "GATE_SUMMARY_INCONSISTENT"),
    ],
)
def test_quality_gate_json_rejects_empty_incomplete_or_inconsistent_summary(
    summary: GateSummary, reason_code: str
) -> None:
    report = quality_gate.json_summary(summary)

    assert report["status"] == "FAIL" and report["exit_code"] == 1
    assert reason_code in report["reason_codes"]


def test_quality_gate_json_projection_is_bounded_and_aggregate_uses_all_results() -> None:
    report = quality_gate.json_summary(GateSummary(True, _quality_results(101)))

    assert report["status"] == "FAIL" and report["exit_code"] == 1
    assert report["counts"] == {"total": 101, "passed": 101, "failed": 0}
    assert len(report["results"]) <= 100
    assert report["omitted_result_count"] == 101 - len(report["results"])
    assert "unsafe-arbitrary-extra-name" not in json.dumps(report)


def test_quality_gate_json_projects_failures_first_with_stable_group_order() -> None:
    results = _quality_results()
    results[1].passed = False
    results[5].passed = False

    report = quality_gate.json_summary(GateSummary(False, results))

    assert [row["check_id"] for row in report["results"]] == [
        "repo_hygiene_gate",
        "rendered_golden_content_gate",
        "docs_gate",
        "template_schema_gate",
        "example_gate",
        "example_render_drift_gate",
        "secret_scan_gate",
        "json_evidence_gate",
    ]
    assert report["counts"] == {"total": 8, "passed": 6, "failed": 2}
    assert report["status"] == "FAIL" and report["exit_code"] == 1


def test_quality_gate_json_rejects_result_id_mismatch_without_exposing_it() -> None:
    results = _quality_results()
    results[3].name = "private-customer-gate-name"

    report = quality_gate.json_summary(GateSummary(True, results))

    assert report["status"] == "FAIL" and report["exit_code"] == 1
    assert "GATE_RESULT_INVALID" in report["reason_codes"]
    assert "private-customer-gate-name" not in json.dumps(report)


def test_quality_gate_json_caught_execution_error_is_a_safe_fail(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    unsafe_detail = "C:\\private\\customer\\input.txt"

    def fail_run(_repo_root: Path) -> GateSummary:
        raise RuntimeError(unsafe_detail)

    monkeypatch.setattr(quality_gate, "run_quality_gate", fail_run)

    exit_code = quality_gate.main(["--json"])

    captured = capsys.readouterr()
    report = json.loads(captured.out)
    assert exit_code == report["exit_code"] == 1
    assert report["reason_codes"] == ["GATE_EXECUTION_ERROR"]
    assert unsafe_detail not in captured.out
    assert unsafe_detail in captured.err


def test_core_quality_gate_ignores_optional_release_and_agent_quality_defects(
    tmp_path: Path,
) -> None:
    minimal_repo(tmp_path)
    for example_name, profile in example_gate.REQUIRED_EXAMPLES.items():
        write_valid_example(tmp_path, example_name, profile)
    write(
        tmp_path / generate_checksums.REQUIRED_RELEASE_ARTIFACTS[-1],
        "changed after checksum\n",
    )
    write(
        tmp_path / json_evidence_gate.AGENT_QUALITY_SCHEMA_PATHS[0],
        "{}\n",
    )

    summary = run_quality_gate(tmp_path)

    assert summary.passed is True
    assert json_evidence_gate.run(tmp_path).passed is False
    checksums_path = tmp_path / generate_checksums.DEFAULT_CHECKSUMS_PATH
    passed, _ = generate_checksums.verify_checksums(
        tmp_path,
        tmp_path / generate_checksums.DEFAULT_MANIFEST_PATH,
        checksums_path,
    )
    assert passed is False


# Compare the public wrapper's report with independently observed child calls.
def _run_local_json_probe(tmp_path: Path, *, lane: str = "Core", mode: str = "success",
                          basetemp: bool = False, invalid_root: bool = False):
    log, marker = tmp_path / "observed-arguments.txt", tmp_path / "selected.txt"
    probe = tmp_path / "python probe.cmd"
    if mode in {"missing_exit", "launch_failure"}:
        probe = tmp_path / "python probe.ps1"
        withdraw = (
            '  $r = [IO.Path]::GetFullPath($env:CODEX_TEST_PROBE_ROOT)\n'
            '  $s = [IO.Path]::GetFullPath($PSCommandPath)\n'
            '  $d = [IO.Path]::Combine($r, "withdrawn-probe.ps1")\n'
            '  if ([IO.Path]::GetDirectoryName($s) -ne $r -or [IO.Path]::GetDirectoryName($d) -ne $r) { throw "fixture scope" }\n'
            '  Move-Item -LiteralPath $s -Destination $d\n'
        ) if mode == "launch_failure" else ""
        probe.write_text(
            'Add-Content -LiteralPath $env:CODEX_TEST_ARGUMENT_LOG -Value ($args -join " ")\n'
            'if (-not (Test-Path -LiteralPath $env:CODEX_TEST_SELECTION_MARKER)) {\n'
            '  Set-Content -LiteralPath $env:CODEX_TEST_SELECTION_MARKER -Value selected\n'
            + withdraw + '  $global:LASTEXITCODE = 0\n  return\n}\n'
            'Write-Output "probe without native exit"\n', encoding="utf-8")
    else:
        probe.write_text(
            _probe_temp_commands() + '@echo off\r\n>>"%CODEX_TEST_ARGUMENT_LOG%" echo %*\r\n'
            'if not exist "%CODEX_TEST_SELECTION_MARKER%" (\r\n'
            '  type nul > "%CODEX_TEST_SELECTION_MARKER%"\r\n  exit /b 0\r\n)\r\n'
            'echo observed-child-stdout\r\necho observed-child-stderr 1>&2\r\n'
            'if "%CODEX_TEST_JSON_MODE%"=="pytest_failure" if "%~1"=="-m" exit /b 37\r\n'
            'if "%CODEX_TEST_JSON_MODE%"=="quality_failure" if "%~1"=="scripts/quality_gate.py" exit /b 23\r\n'
            'exit /b 0\r\n', encoding="utf-8")
    env = os.environ.copy()
    env.update(PYTHON=str(probe), CODEX_TEST_ARGUMENT_LOG=str(log),
               CODEX_TEST_SELECTION_MARKER=str(marker), CODEX_TEST_JSON_MODE=mode,
               CODEX_TEST_PROBE_ROOT=str(tmp_path.resolve()))
    command = ["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
               "scripts/run_local_verify.ps1", "-Lane", lane, "-Json"]
    temp_root = tmp_path / "pytest root with spaces"
    if basetemp:
        temp_root.mkdir(); command.extend(["-PytestBaseTempRoot", str(temp_root)])
    elif invalid_root:
        command.extend(["-PytestBaseTempRoot", "relative-invalid-root"])
    result = subprocess.run(command, env=env, capture_output=True, text=True, timeout=60, check=False)
    calls = []
    if log.exists():
        for line in log.read_text(encoding="utf-8-sig").splitlines():
            calls.append([t[1:-1] if t.startswith('"') and t.endswith('"') else t
                          for t in shlex.split(line, posix=False)])
    return result, calls, probe, temp_root


def _local_json_step_ids(lane: str) -> list[str]:
    return ["development_environment", f"{lane.lower()}_pytest", "standalone_eval", "quality_gate",
            "render_python_cli_minimal", "render_csharp_desktop_minimal", "render_plc_tool_minimal"]


@pytest.mark.skipif(os.name != "nt", reason="PowerShell child probes require Windows")
@pytest.mark.parametrize("lane", ["Core", "Full", "Routine"])
def test_local_json_verdict_matches_observed_success_and_arguments(tmp_path: Path, lane: str) -> None:
    result, calls, probe, temp_root = _run_local_json_probe(tmp_path, lane=lane, basetemp=True)
    assert result.returncode == 0, result.stderr
    report = json.loads(result.stdout)
    assert report["checker_id"] == "local_verify_run" and report["schema_version"] == "1"
    assert report["lane"] == lane and report["status"] == "PASS" and report["exit_code"] == 0
    assert report["source_binding_scope"] == "wrapper_only" and report["reason_codes"] == []
    assert report["wrapper_sha256"] == hashlib.sha256(Path("scripts/run_local_verify.ps1").read_bytes()).hexdigest()
    steps = report["steps"]
    assert [x["command_id"] for x in steps] == _local_json_step_ids(lane)
    assert len(calls) == 8  # selection probe, then seven verification stages
    assert calls[0] == calls[1] == ["scripts/verify_dev_environment.py", "--expected-version-file",
                                  ".python-version", "--lock", "requirements-dev.lock", "--json"]
    for step, args in zip(steps, calls[1:], strict=True):
        assert step["status"] == "PASS" and step["exit_code"] == 0 and step["reason_codes"] == []
        projected = ["{PYTHON}", *args]
        if "--basetemp" in args:
            operand = args.index("--basetemp") + 1
            assert Path(args[operand]).parent == temp_root and not Path(args[operand]).exists()
            projected[operand + 1] = "{PYTEST_BASETEMP}"
        assert step["safe_argv"] == projected
        assert step["invocation_sha256"] == hashlib.sha256("\0".join([str(probe), *args]).encode("utf-8")).hexdigest()
    assert calls[2][:7] == ["-m", "pytest", "tests", "--durations=50", "-rs", "-p", "no:cacheprovider"]
    if lane == "Core":
        assert calls[2][-2:] == ["-m", "not optional_agent_quality and not optional_hermes_mcp and not optional_local_rag"]
    if lane == "Routine":
        assert calls[2].count("--ignore") == 29
    assert calls[3] == ["scripts/run_eval.py"] and calls[4] == ["scripts/quality_gate.py"]
    for call, profile in zip(calls[5:], ["python_cli_minimal", "csharp_desktop_minimal", "plc_tool_minimal"], strict=True):
        assert call == ["scripts/render_template.py", "--config", f"examples/{profile}/template.config.yml",
                        "--target", f"examples/{profile}", "--dry-run"]
    assert result.stderr.count("observed-child-stdout") == result.stderr.count("observed-child-stderr") == 7
    assert str(tmp_path) not in result.stdout and "observed-child" not in result.stdout


@pytest.mark.skipif(os.name != "nt", reason="PowerShell child probes require Windows")
@pytest.mark.parametrize(("mode", "failed_index", "exit_code"), [("pytest_failure", 1, 37), ("quality_failure", 3, 23)])
def test_local_json_failure_preserves_code_and_never_runs_later_steps(tmp_path: Path, mode: str, failed_index: int, exit_code: int) -> None:
    result, calls, _, _ = _run_local_json_probe(tmp_path, mode=mode, basetemp=True)
    report = json.loads(result.stdout)
    assert result.returncode == report["exit_code"] == exit_code
    assert report["status"] == "FAIL" and report["reason_codes"]
    assert len(calls) == failed_index + 2
    steps = report["steps"]
    assert [x["command_id"] for x in steps] == _local_json_step_ids("Core")
    assert all(x["status"] == "PASS" for x in steps[:failed_index])
    assert steps[failed_index]["status"] == "FAIL" and steps[failed_index]["exit_code"] == exit_code
    for step in steps[failed_index + 1:]:
        assert step["status"] == "NOT RUN" and step["exit_code"] is None
        assert step["safe_argv"] is None and step["invocation_sha256"] is None
    assert "observed-child-stdout" in result.stderr and "observed-child-stderr" in result.stderr


@pytest.mark.skipif(os.name != "nt", reason="PowerShell child probes require Windows")
@pytest.mark.parametrize("mode", ["missing_exit", "launch_failure"])
def test_local_json_missing_native_exit_cannot_reuse_selection_success(tmp_path: Path, mode: str) -> None:
    result, calls, _, _ = _run_local_json_probe(tmp_path, mode=mode)
    report = json.loads(result.stdout)
    assert result.returncode == report["exit_code"] == 1
    assert report["status"] == "FAIL" and report["reason_codes"]
    assert report["steps"][0]["status"] == "FAIL" and report["steps"][0]["exit_code"] is None
    assert all(x["status"] == "NOT RUN" for x in report["steps"][1:])
    assert len(calls) == (1 if mode == "launch_failure" else 2)


@pytest.mark.skipif(os.name != "nt", reason="PowerShell child probes require Windows")
def test_local_json_invalid_setup_reports_all_not_run_and_invokes_nothing(tmp_path: Path) -> None:
    result, calls, _, _ = _run_local_json_probe(tmp_path, invalid_root=True)
    report = json.loads(result.stdout)
    assert result.returncode == report["exit_code"] == 1
    assert report["status"] == "FAIL" and report["reason_codes"]
    assert [x["command_id"] for x in report["steps"]] == _local_json_step_ids("Core")
    assert all(x["status"] == "NOT RUN" and x["exit_code"] is None for x in report["steps"])
    assert calls == [] and "relative-invalid-root" not in result.stdout


@pytest.mark.skipif(os.name != "nt", reason="PowerShell assessment process requires Windows")
@pytest.mark.parametrize("case", ["valid", "missing", "duplicate", "order", "unstarted",
                                  "missing_exit", "missing_evidence", "recorded_error"])
def test_local_json_assessment_rejects_incomplete_or_contradictory_records(tmp_path: Path, case: str) -> None:
    ids = _local_json_step_ids("Core")
    report = {"status": "FAIL", "exit_code": 1, "reason_codes": [], "steps": [
        {"command_id": command_id, "status": "PASS", "exit_code": 0,
         "safe_argv": ["{PYTHON}", "fixture"], "invocation_sha256": "a" * 64,
         "reason_codes": []} for command_id in ids]}
    if case == "missing":
        report["steps"].pop()
    elif case == "duplicate":
        report["steps"][1]["command_id"] = ids[0]
    elif case == "order":
        report["steps"][0], report["steps"][1] = report["steps"][1], report["steps"][0]
    elif case == "unstarted":
        report["steps"][4]["status"] = "NOT RUN"
    elif case == "missing_exit":
        report["steps"][2]["exit_code"] = None
    elif case == "missing_evidence":
        report["steps"][3]["invocation_sha256"] = None
    elif case == "recorded_error":
        report["reason_codes"] = ["FIXTURE_RECORDED_ERROR"]
    # Load the two original decision functions without running the verifier.
    # Cases are derived from the acceptance rules, not the implementation.
    driver = tmp_path / "assess.ps1"
    driver.write_text(
        '$ErrorActionPreference = "Stop"\n'
        '$tokens = $null; $errors = $null\n'
        '$ast = [System.Management.Automation.Language.Parser]::ParseFile('
        '$env:CODEX_TEST_WRAPPER_SOURCE, [ref]$tokens, [ref]$errors)\n'
        'if ($errors.Count -ne 0) { throw "wrapper parse" }\n'
        '$selected = @($ast.FindAll({ param($n) '
        '$n -is [System.Management.Automation.Language.FunctionDefinitionAst] -and '
        '$n.Name -in @("Get-RunAssessment", "Complete-ExecutionResult") }, $true))\n'
        'if ($selected.Count -ne 2) { throw "decision entrypoints" }\n'
        'foreach ($node in $selected) { . ([ScriptBlock]::Create($node.Extent.Text)) }\n'
        '$ExpectedCommandIds = $env:CODEX_TEST_EXPECTED_IDS | ConvertFrom-Json\n'
        '$RunResult = $env:CODEX_TEST_ASSESSMENT_INPUT | ConvertFrom-Json\n'
        'Complete-ExecutionResult -ExitCode 0\n', encoding="utf-8")
    env = os.environ.copy()
    env.update(CODEX_TEST_WRAPPER_SOURCE=str(Path("scripts/run_local_verify.ps1").resolve()),
               CODEX_TEST_EXPECTED_IDS=json.dumps(ids), CODEX_TEST_ASSESSMENT_INPUT=json.dumps(report))
    observed = subprocess.run(["powershell.exe", "-NoProfile", "-File", str(driver)],
                              env=env, capture_output=True, text=True, timeout=30, check=False)
    verdict = json.loads(observed.stdout)
    if case == "valid":
        assert observed.returncode == verdict["exit_code"] == 0
        assert verdict["status"] == "PASS" and verdict["reason_codes"] == []
    else:
        assert observed.returncode == verdict["exit_code"] == 1
        assert verdict["status"] == "FAIL" and verdict["reason_codes"]


def _run_parent_junction_probe(
    tmp_path: Path, *, diagnostic: bool, into_repo: bool,
    repo_alias: bool = False,
) -> tuple[subprocess.CompletedProcess[bytes], Path, Path, Path]:
    # Only synthetic directories are targeted. The original wrapper is copied
    # unchanged and child invocations go to a benign argument-recording shim.
    repo = tmp_path / "r"
    wrapper = repo / "scripts" / "run_local_verify.ps1"
    write(wrapper, Path("scripts/run_local_verify.ps1").read_text(encoding="utf-8"))
    write(repo / "scripts/verification_temp.py", Path("scripts/verification_temp.py").read_text(encoding="utf-8"))
    target = repo if into_repo else tmp_path / "outside"
    child = target / "child"
    child.mkdir(parents=True)
    log = tmp_path / "calls.txt"
    shim = tmp_path / "probe.cmd"
    checker = {
        "environment": {
            "expected_python_version": "3.12.10",
            "observed_python_version": "3.12.10",
            "lock_package_count": 1,
            "matched_lock_package_count": 1,
            "pip_check": "PASS",
        },
        "runtime_identity": {
            "executable_sha256": "a" * 64,
            "pytest_version": "9.0.3",
        },
    }
    shim.write_bytes((
        _probe_temp_commands() + '@echo off\r\n>>"%CODEX_TEST_PARENT_JUNCTION_LOG%" echo %*\r\n'
        + "echo " + json.dumps(checker, separators=(",", ":"))
        + "\r\nexit /b 0\r\n"
    ).encode("ascii"))
    environment = os.environ.copy()
    environment.update(PYTHON=str(shim), CODEX_TEST_PARENT_JUNCTION_LOG=str(log))
    alias = tmp_path / "alias"
    create_directory_link(alias, repo if repo_alias else target)
    candidate = child if repo_alias else alias / "child"
    invoked_wrapper = alias / "scripts" / wrapper.name if repo_alias else wrapper
    command = [
        "powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass",
        "-File", str(invoked_wrapper), "-PytestBaseTempRoot", str(candidate),
    ]
    if diagnostic:
        command.extend(["-EnvironmentOnly", "-Json"])
    try:
        assert candidate.is_dir()
        assert not candidate.is_symlink()
        assert not getattr(candidate, "is_junction", lambda: False)()
        result = subprocess.run(
            command, cwd=repo, env=environment, capture_output=True,
            timeout=60, check=False,
        )
    finally:
        remove_directory_link(alias)
    return result, log, child, candidate


@pytest.mark.parametrize("into_repo", [False, True])
def test_parent_junction_basetemp_is_rejected_before_python(
    tmp_path: Path, into_repo: bool,
) -> None:
    result, log, child, _ = _run_parent_junction_probe(
        tmp_path, diagnostic=False, into_repo=into_repo
    )

    assert result.returncode != 0
    assert b"reparse-point ancestors" in result.stdout + result.stderr
    assert not log.exists()
    assert list(child.iterdir()) == []


@pytest.mark.parametrize("repo_alias", [False, True])
def test_parent_junction_environment_diagnostic_is_blocked_without_writes(
    tmp_path: Path, repo_alias: bool, os_temp_root,
) -> None:
    result, log, child, candidate = _run_parent_junction_probe(
        tmp_path, diagnostic=True, into_repo=True, repo_alias=repo_alias
    )
    report = json.loads(result.stdout.decode("ascii"))

    assert result.returncode == 1
    assert report["status"] == "FAIL"
    assert report["basetemp_readiness"] == "BLOCKED"
    assert "PYTEST_BASETEMP_ROOT_INVALID" in report["reason_codes"]
    assert report["candidate_class"] == "explicit_env"
    assert report["performed_actions"] == []
    # Inspect decoded JSON values and keys, not their escaped representation.
    pending = [report]
    while pending:
        value = pending.pop()
        if isinstance(value, dict):
            pending.extend(value.keys())
            pending.extend(value.values())
        elif isinstance(value, list):
            pending.extend(value)
        elif isinstance(value, str):
            for protected in (
                str(candidate), str(tmp_path),
                str(tmp_path.relative_to(tmp_path.anchor)),
            ):
                assert protected.casefold() not in value.casefold()
    calls = log.read_text(encoding="utf-8").splitlines()
    assert len(calls) == 1
    assert calls[0].startswith("scripts/verify_dev_environment.py ")
    assert "--runtime-identity" in calls[0]
    assert list(child.iterdir()) == []


@pytest.mark.parametrize("into_repo", [False, True])
def test_repository_junction_alias_preserves_basetemp_boundary(
    tmp_path: Path, into_repo: bool,
) -> None:
    result, log, child, _ = _run_parent_junction_probe(
        tmp_path, diagnostic=False, into_repo=into_repo, repo_alias=True,
    )

    if into_repo:
        assert result.returncode != 0
        assert b"must remain outside the repository" in result.stdout + result.stderr
        assert not log.exists()
    else:
        assert result.returncode == 0, result.stderr
        assert log.exists()
    assert list(child.iterdir()) == []


@pytest.mark.parametrize("codepage", [949, 65001])
@pytest.mark.parametrize("probe", ["invalid-root", "parent-junction"])
def test_basetemp_rejection_preserves_bytes_across_console_codepages(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, codepage: int, probe: str,
) -> None:
    original_run = subprocess.run

    def run_with_codepage(command, **kwargs):
        if command[0].lower() == "powershell.exe":
            file_index = command.index("-File")
            assert command[file_index + 2] == "-PytestBaseTempRoot"
            assert len(command) == file_index + 4
            wrapper = command[file_index + 1].replace("'", "''")
            root = command[file_index + 3].replace("'", "''")
            command = command[:file_index] + [
                "-Command",
                f"[Console]::OutputEncoding = [Text.Encoding]::GetEncoding({codepage}); "
                f"& '{wrapper}' -PytestBaseTempRoot '{root}'",
            ]
            kwargs["creationflags"] = subprocess.CREATE_NO_WINDOW
        return original_run(command, **kwargs)

    monkeypatch.setattr(subprocess, "run", run_with_codepage)
    if probe == "invalid-root":
        result, log = _run_wrapper_basetemp_validation(
            tmp_path, "codepage", "relative-pytest-root"
        )
        expected = b"must be an absolute path"
    else:
        result, log, child, _ = _run_parent_junction_probe(
            tmp_path, diagnostic=False, into_repo=True
        )
        expected = b"reparse-point ancestors"
        assert list(child.iterdir()) == []
    assert result.returncode != 0
    assert isinstance(result.stdout, bytes) and isinstance(result.stderr, bytes)
    assert expected in result.stdout + result.stderr
    assert not log.exists()


def test_directory_link_capture_preserves_non_ascii_output(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    target = tmp_path / "\ud55c\uae00"
    link = tmp_path / "junction"
    target.mkdir()
    original_run = subprocess.run
    observed = []

    def run_with_codepage(command, **kwargs):
        assert command[:4] == ["cmd", "/c", "mklink", "/J"]
        command = (
            f'cmd /d /s /c "chcp 949 >nul & mklink /J "{command[4]}" "{command[5]}""'
        )
        kwargs["creationflags"] = subprocess.CREATE_NO_WINDOW
        result = original_run(command, **kwargs)
        observed.append(result)
        return result

    monkeypatch.setattr(subprocess, "run", run_with_codepage)
    create_directory_link(link, target)
    try:
        assert observed[0].returncode == 0
        assert isinstance(observed[0].stdout, bytes)
        assert "\ud55c\uae00".encode("cp949") in observed[0].stdout
        assert list(target.iterdir()) == []
    finally:
        remove_directory_link(link)


@pytest.mark.parametrize("mode", ["pass", "gate", "replace", "unexpected", "interrupt", "release", "checksum", "missing", "late"])
def test_wrapper_retains_until_last_success(tmp_path: Path, mode: str) -> None:
    repo = tmp_path / "repo"
    parent = tmp_path / "runs"
    parent.mkdir()
    for name in ("scripts/run_local_verify.ps1", "scripts/run_release_verify.ps1",
                 "scripts/verification_temp.py", "tests/conftest.py"):
        write(repo / name, Path(name).read_text(encoding="utf-8"))
    write(repo / "tests/test_fixture.py",
          "from pathlib import Path\n"
          "def test_data(tmp_path):\n"
          "    Path('root.txt').write_text(str(tmp_path.parent))\n"
          "    (tmp_path / 'test.db').write_bytes(b'synthetic')\n"
          + ("def test_next():\n    next(Path(Path('root.txt').read_text()).rglob('test.db')).with_name('foreign').write_text('keep')\n" if mode == "late" else "")
          + ("    raise KeyboardInterrupt\n" if mode == "interrupt" else ""))
    for name in ("verify_dev_environment", "render_template", "generate_manifest"):
        write(repo / f"scripts/{name}.py", "pass\n")
    write(repo / "scripts/run_eval.py",
          "pass\n" if mode == "missing" else
          "from verification_temp import RunTree, Path, os\n"
          "t = RunTree(Path(os.environ['HARNESS_VERIFY_TREE']))\n"
          "t.finish(t.seal(), deferred=True)\n")
    write(repo / "scripts/quality_gate.py",
          "from pathlib import Path\n"
          "root = Path(Path('root.txt').read_text())\n"
          "assert list(root.rglob('test.db'))\n"
          + {"gate": "raise SystemExit(23)\n",
             "replace": "root.rename('saved'); root.mkdir(); (root/'user').write_text('keep')\n",
             "unexpected": "(root/'user').write_text('keep')\n"}.get(mode, ""))
    release = mode in ("release", "checksum")
    if release:
        write(repo / "artifacts/eval-report.json", "{}")
        write(repo / "scripts/generate_checksums.py",
              "from pathlib import Path\nassert Path(Path('root.txt').read_text()).exists()\n"
              + ("raise SystemExit(22)\n" if mode == "checksum" else ""))
        write(tmp_path / "git.cmd", "@echo off\nexit /b 0\n")
    command = ["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
               "scripts/run_release_verify.ps1" if release else "scripts/run_local_verify.ps1",
               "-PytestBaseTempRoot", str(parent)]
    if not release:
        command.append("-Json")
    result = subprocess.run(command, cwd=repo, capture_output=True, timeout=60,
                            env=dict(os.environ, PYTHON=sys.executable,
                                     PATH=str(tmp_path) + os.pathsep + os.environ["PATH"]))
    if not release:
        assert json.loads(result.stdout)["exit_code"] == result.returncode
        assert str(parent).encode() not in result.stdout
    root = Path((repo / "root.txt").read_text())
    assert root.parent == parent
    if mode in ("pass", "release"):
        assert result.returncode == 0 and not list(parent.iterdir()), result.stderr
    else:
        assert result.returncode != 0 and str(root).encode() in result.stderr
        if mode in ("replace", "unexpected"):
            assert (root / "user").read_text() == "keep"
        else:
            assert next(root.rglob("test.db")).read_bytes() == b"synthetic"
        if mode == "late":
            assert next(root.rglob("foreign")).read_text() == "keep"
        if mode == "checksum":
            assert Path(f"{root}-report").is_dir()
        if mode not in ("interrupt", "missing", "late"):
            assert Path(f"{root}-eval").is_dir()


def test_pytest_rejects_existing_base_without_clearing(tmp_path: Path) -> None:
    marker = tmp_path / "pt/user"
    write(marker, "keep")
    result = _run_skip_policy_probe(tmp_path, "test_other.py", "def test_other(): pass\n")
    assert result.returncode != 0 and str(marker.parent) in result.stderr
    assert marker.read_text() == "keep"


def _run_skip_policy_probe(
    tmp_path: Path, filename: str, source: str,
) -> subprocess.CompletedProcess[str]:
    root = tmp_path / "sp"
    tests = root / "tests"
    write(root / "pytest.ini", "[pytest]\n")
    write(tests / "conftest.py", (Path(__file__).parent / "conftest.py").read_text(encoding="utf-8"))
    write(root / "scripts/verification_temp.py", Path("scripts/verification_temp.py").read_text(encoding="utf-8"))
    write(tests / "test_passing.py", "def test_passing():\n    assert True\n")
    write(tests / filename, source)
    environment = os.environ.copy()
    for name in ("PYTEST_ADDOPTS", "PYTEST_PLUGINS", "PYTHONPATH"):
        environment.pop(name, None)
    environment["PYTEST_DISABLE_PLUGIN_AUTOLOAD"] = "1"
    environment["PYTHONDONTWRITEBYTECODE"] = "1"
    return subprocess.run(
        [
            sys.executable, "-B", "-m", "pytest", "-c", str(root / "pytest.ini"),
            "--rootdir", str(root), "--confcutdir", str(root), "tests",
            "-q", "-rs", "-p", "no:cacheprovider",
            "--basetemp", str(tmp_path / "pt"),
        ],
        cwd=root, env=environment, capture_output=True, text=True,
        check=False, timeout=60,
    )


@pytest.mark.parametrize(
    "skip_source",
    [
        "import pytest\npytest.skip('synthetic collection skip', allow_module_level=True)\n",
        "import pytest\npytest.importorskip('codex_harness_collection_probe_missing_71892')\n",
    ],
)
def test_collection_skip_fails_with_other_passing_test(
    tmp_path: Path, skip_source: str,
) -> None:
    result = _run_skip_policy_probe(tmp_path, "test_dropped.py", skip_source)

    assert result.returncode == 1, result.stdout + result.stderr
    assert "1 passed" in result.stdout
    assert "collection skip is not permitted" in result.stdout
    assert "tests/test_dropped.py" in result.stdout.replace("\\", "/")


@pytest.mark.parametrize("correct_reason", [False, True])
def test_runtime_skip_preserves_exact_existing_exception(
    tmp_path: Path, correct_reason: bool,
) -> None:
    if os.name == "nt":
        name = "test_render_force_preserves_mode_under_restrictive_umask"
        reason = "POSIX mode regression"
    else:
        name = "test_render_rejects_junction_target_parent"
        reason = "Windows junction regression"
    if not correct_reason:
        reason = "unreviewed runtime skip"
    source = f"import pytest\ndef {name}():\n    pytest.skip({reason!r})\n"
    result = _run_skip_policy_probe(tmp_path, "test_render_template.py", source)

    assert result.returncode == (0 if correct_reason else 1), result.stdout + result.stderr
    assert "1 passed" in result.stdout and "1 skipped" in result.stdout
    assert ("unexpected platform skips" in result.stdout) is (not correct_reason)
    assert "collection skip is not permitted" not in result.stdout
