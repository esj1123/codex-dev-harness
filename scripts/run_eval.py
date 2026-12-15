"""Run local-only non-LLM evals for codex-dev-harness.

The eval case files use a JSON-compatible YAML subset so this runner can stay
on the Python standard library.
"""

from __future__ import annotations

import argparse
from contextlib import redirect_stdout
from dataclasses import dataclass
from datetime import datetime, timezone
import fnmatch
import hashlib
import io
import json
import os
from pathlib import Path
import re
import stat
import sys
from contextvars import ContextVar
from functools import wraps
from typing import Any


sys.dont_write_bytecode = True

try:
    from verification_temp import RunTree, fresh_path
    from ai_readiness_scanner import scan_target
    from render_template import (
        _validate_destination_boundary,
        _write_destination_text,
        iter_templates,
        load_config,
        render_templates,
        template_destination,
    )
except ModuleNotFoundError:
    from scripts.verification_temp import RunTree, fresh_path
    from scripts.ai_readiness_scanner import scan_target
    from scripts.render_template import (
        _validate_destination_boundary,
        _write_destination_text,
        iter_templates,
        load_config,
        render_templates,
        template_destination,
    )


REPO_ROOT = Path(__file__).resolve().parents[1]
CASE_DIR = REPO_ROOT / "evals" / "cases"
CASE_PATTERN = "*.yml"
ARTIFACTS_ROOT = "artifacts"
REPORT_SCHEMA_VERSION = "1"
JSON_CHECKER_ID = "local_eval"
JSON_RESULT_LIMIT = 100

SECRET_PATTERNS = [
    re.compile(r"-----BEGIN (?:RSA |OPENSSH |EC |DSA )?PRIVATE KEY-----"),
    re.compile(r"(?i)\b(?:api[_-]?key|secret|token|password)\s*[:=]\s*['\"]?[A-Za-z0-9_./+=-]{16,}"),
    re.compile(r"\bghp_[A-Za-z0-9]{20,}\b"),
    re.compile(r"\bgithub_pat_[A-Za-z0-9_]{20,}\b"),
    re.compile(r"\bsk-[A-Za-z0-9]{20,}\b"),
    re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b"),
]


@dataclass(frozen=True)
class EvalResult:
    name: str
    passed: bool
    messages: list[str]


@dataclass(frozen=True)
class EvalSummary:
    passed: bool
    results: list[EvalResult]


def relpath(path: Path, repo_root: Path) -> str:
    return path.relative_to(repo_root).as_posix()


def load_case(path: Path) -> dict[str, Any]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"{path} must be JSON-compatible YAML: {exc}") from exc
    if not isinstance(data, dict):
        raise ValueError(f"{path} must contain a top-level object")
    return data


def case_result_name(case: dict[str, Any], fallback: str) -> str:
    value = case.get("name") or case.get("eval") or fallback
    return str(value)


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def planned_render_paths(repo_root: Path, config_path: Path, target: Path) -> list[str]:
    config = load_config(config_path)
    base_dir = repo_root / "templates" / "base"
    profile_dir = repo_root / "profiles" / config.profile if config.profile else None
    paths = [
        relpath(template_destination(source, source_root, target), repo_root)
        for source, source_root in iter_templates(base_dir, profile_dir, config.tier)
    ]
    return paths


def run_render_structure(repo_root: Path, case: dict[str, Any]) -> EvalResult:
    name = case_result_name(case, "render_structure")
    findings: list[str] = []
    all_planned: list[str] = []
    forbidden_suffixes = {suffix.lower() for suffix in case.get("forbidden_suffixes", [])}
    match_mode = str(case.get("match_mode", "exact"))

    for example in case.get("examples", []):
        name = example["name"]
        config_path = repo_root / example["config"]
        target = repo_root / example["target"]
        expected = list(example.get("expected_files", []))

        planned_once = planned_render_paths(repo_root, config_path, target)
        planned_twice = planned_render_paths(repo_root, config_path, target)
        all_planned.extend(planned_once)

        if planned_once != planned_twice:
            findings.append(f"{name}: render path order is not deterministic")
        if match_mode == "exact" and expected and planned_once != expected:
            findings.append(f"{name}: planned output path list drifted")
        if match_mode == "contains":
            missing_planned = [path for path in expected if path not in planned_once]
            if missing_planned:
                findings.append(f"{name}: expected paths absent from render plan: {', '.join(missing_planned)}")

        for expected_path in expected:
            if not (repo_root / expected_path).is_file():
                findings.append(f"{name}: missing expected rendered doc: {expected_path}")

        for path in sorted(target.rglob("*")):
            if path.is_file() and path.suffix.lower() in forbidden_suffixes:
                findings.append(f"{name}: forbidden generated file present: {relpath(path, repo_root)}")

    golden = case.get("golden_paths_file")
    if golden:
        golden_path = repo_root / golden
        if not golden_path.is_file():
            findings.append(f"missing golden path list: {golden}")
        else:
            expected_golden = [line.strip() for line in golden_path.read_text(encoding="utf-8").splitlines() if line.strip()]
            if all_planned != expected_golden:
                findings.append("render path list differs from evals/golden/render_structure_paths.txt")

    if findings:
        return EvalResult(case_result_name(case, "render_structure"), False, findings)
    return EvalResult(case_result_name(case, "render_structure"), True, [f"validated render path lists: {len(all_planned)}"])


_renders = ContextVar("render_trees", default=None)


def _render_scope(function):
    @wraps(function)
    def execute(*args, **kwargs):
        if _renders.get() is not None:
            return function(*args, **kwargs)
        trees = []
        token = _renders.set(trees)
        try:
            result = function(*args, **kwargs)
            payload = result if isinstance(result, dict) else None
            if payload is not None:
                result = payload["exit_code"]
            passed = result == 0 if isinstance(result, int) else result.passed
            if passed:
                try:
                    for tree, proof, _ in trees:
                        tree.finish(proof, deferred=payload is None and str(tree.path) == os.getenv("HARNESS_VERIFY_TREE"))
                except (OSError, ValueError) as exc:
                    print(f"Eval closeout blocked: {exc}", file=sys.stderr)
                    if payload is not None:
                        print(json.dumps(exception_to_json_result(), sort_keys=True, separators=(",", ":")))
                    if isinstance(result, int):
                        return 1
                    failure = EvalResult("rendered_readiness", False, ["unsafe render tree"])
                    return failure if isinstance(result, EvalResult) else EvalSummary(False, [failure])
                trees.clear()
            if payload is not None:
                print(json.dumps(payload, sort_keys=True, separators=(",", ":")))
            return result
        finally:
            _renders.reset(token)
            for tree, _, _ in trees:
                print(f"Preserved eval tree: {tree.path}", file=sys.stderr)
    return execute


@_render_scope
def run_rendered_readiness(repo_root: Path, case: dict[str, Any]) -> EvalResult:
    name = case_result_name(case, "rendered_readiness")
    findings: list[str] = []
    checked = 0

    for render_case in case.get("renders", []):
        render_name = str(render_case.get("name", f"render_{checked + 1}"))
        raw_render_path = Path(render_name)
        if (
            not render_name
            or raw_render_path.is_absolute()
            or bool(raw_render_path.drive)
            or bool(raw_render_path.anchor)
            or "/" in render_name
            or "\\" in render_name
            or ".." in render_name
        ):
            findings.append(f"unsafe render name rejected: {render_name!r}")
            continue
        config_relative = str(render_case["config"])
        config_path = repo_root / config_relative
        min_score = int(render_case.get("min_score", 13))
        # Numeric thresholds describe this known synthetic fixture. Coverage
        # enums no longer express work permission or a minimum quality tier.
        allowed_results = set(render_case.get("allowed_results", []))

        if not config_path.is_file():
            findings.append(f"{render_name}: missing render config: {config_relative}")
            continue

        planned = os.getenv("HARNESS_VERIFY_TREE")
        trees = _renders.get()
        if not trees:
            tree = RunTree(Path(planned) if planned else fresh_path("codex_harness_render_eval"))
            trees.append((tree, None, set()))
        tree, previous, expected = trees[0]
        target = tree.path / f"{len(tree.children)}-{render_name}"
        try:
            if previous is not None and tree.seal(expected) != previous:
                raise ValueError("Previous render changed")
            with redirect_stdout(io.StringIO()):
                outputs = render_templates(config_path=config_path, target=target, repo_root=repo_root, dry_run=False)
            tree.register(target)
            tree.finish_fixture(target)
            expected.update(path for output in outputs for path in (output, *output.parents)
                            if path.is_relative_to(target))
            trees[0] = (tree, tree.seal(expected), expected)
        except Exception as exc:  # noqa: BLE001 - eval should report render failures.
            findings.append(f"{render_name}: render failed: {exc}")
            continue

        scan = scan_target(target)
        checked += 1
        if scan.score < min_score:
            findings.append(f"{render_name}: readiness score {scan.score}/16 below minimum {min_score}")
        if allowed_results and scan.result not in allowed_results:
            findings.append(f"{render_name}: readiness result {scan.result} not in allowed results")

    if findings:
        return EvalResult(name, False, findings)
    return EvalResult(name, True, [f"validated rendered readiness scans: {checked}"])


def run_policy_phrases(repo_root: Path, case: dict[str, Any]) -> EvalResult:
    name = case_result_name(case, "policy_phrases")
    findings: list[str] = []

    for check in case.get("checks", []):
        relative = check["path"]
        path = repo_root / relative
        if not path.is_file():
            findings.append(f"missing policy phrase target: {relative}")
            continue
        text = path.read_text(encoding="utf-8", errors="ignore").lower()
        for phrase in check.get("phrases", []):
            if phrase.lower() not in text:
                findings.append(f"{relative}: missing phrase: {phrase}")

    if findings:
        return EvalResult(name, False, findings)
    return EvalResult(name, True, [f"validated phrase targets: {len(case.get('checks', []))}"])


def _is_traversable_directory(path: Path) -> bool:
    try:
        path_stat = path.lstat()
    except OSError:
        return False
    reparse_flag = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400)
    return (
        stat.S_ISDIR(path_stat.st_mode)
        and not stat.S_ISLNK(path_stat.st_mode)
        and not (getattr(path_stat, "st_file_attributes", 0) & reparse_flag)
    )


def iter_repo_files(repo_root: Path, ignored_root_parts: set[str]) -> list[Path]:
    files_by_directory: dict[Path, list[Path]] = {}
    walk_order: list[tuple[Path, tuple[str, ...]]] = []

    for raw_directory, directory_names, file_names in os.walk(
        repo_root, topdown=True, followlinks=False
    ):
        directory = Path(raw_directory)
        is_root = directory == repo_root
        directory_names[:] = [
            name
            for name in directory_names
            if not (is_root and name in ignored_root_parts)
            and _is_traversable_directory(directory / name)
        ]
        walk_order.append((directory, tuple(directory_names)))
        files_by_directory[directory] = [
            directory / name
            for name in file_names
            if not (is_root and name in ignored_root_parts)
            and (directory / name).is_file()
        ]

    # Preserve the file order exposed by the former Path.rglob("*") walk.
    files = list(files_by_directory.get(repo_root, []))
    for directory, directory_names in walk_order:
        for name in directory_names:
            files.extend(files_by_directory.get(directory / name, []))
    return files


def matches_glob(relative: str, patterns: list[str]) -> bool:
    return any(fnmatch.fnmatchcase(relative, pattern) for pattern in patterns)


def run_forbidden_artifacts(repo_root: Path, case: dict[str, Any]) -> EvalResult:
    name = case_result_name(case, "forbidden_artifacts")
    findings: list[str] = []
    ignored_root_parts = set(case.get("ignored_root_parts", []))
    forbidden_globs = list(case.get("forbidden_path_globs", []))
    forbidden_suffixes = {suffix.lower() for suffix in case.get("forbidden_suffixes", [])}
    text_suffixes = {suffix.lower() for suffix in case.get("text_suffixes", [])}

    for path in iter_repo_files(repo_root, ignored_root_parts):
        relative = relpath(path, repo_root)
        if matches_glob(relative, forbidden_globs):
            findings.append(f"forbidden path pattern matched: {relative}")
        if path.suffix.lower() in forbidden_suffixes:
            findings.append(f"forbidden suffix matched: {relative}")
        if path.suffix.lower() in text_suffixes or path.name.endswith(".template"):
            text = path.read_text(encoding="utf-8", errors="ignore")
            for pattern in SECRET_PATTERNS:
                if pattern.search(text):
                    findings.append(f"secret/live-value pattern matched: {relative}")
                    break

    if findings:
        return EvalResult(name, False, findings)
    return EvalResult(name, True, ["no forbidden artifacts or obvious secret/live-value patterns found"])


def nested_value(data: Any, path: str) -> Any:
    current = data
    for part in path.split("."):
        if isinstance(current, dict) and part in current:
            current = current[part]
        else:
            raise KeyError(path)
    return current


def run_json_shape(repo_root: Path, case: dict[str, Any]) -> EvalResult:
    name = case_result_name(case, "json_shape")
    findings: list[str] = []

    for file_case in case.get("files", []):
        relative = file_case["path"]
        path = repo_root / relative
        if not path.is_file():
            findings.append(f"missing JSON target: {relative}")
            continue
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            findings.append(f"{relative}: invalid JSON: {exc}")
            continue
        if not isinstance(data, dict):
            findings.append(f"{relative}: top-level JSON value must be an object")
            continue

        for field in file_case.get("required_top_level", []):
            if field not in data:
                findings.append(f"{relative}: missing top-level field: {field}")

        for field_path in file_case.get("required_paths", []):
            try:
                nested_value(data, field_path)
            except KeyError:
                findings.append(f"{relative}: missing field path: {field_path}")

        list_field = file_case.get("list_field")
        required_item_fields = file_case.get("required_list_item_fields", [])
        if list_field:
            value = data.get(list_field)
            if not isinstance(value, list) or not value:
                findings.append(f"{relative}: field must be a non-empty list: {list_field}")
            else:
                for item in value:
                    if not isinstance(item, dict):
                        findings.append(f"{relative}: {list_field} item must be an object")
                        continue
                    for item_field in required_item_fields:
                        if item_field not in item:
                            findings.append(f"{relative}: {list_field} item missing field: {item_field}")
                            break

    if findings:
        return EvalResult(name, False, findings)
    return EvalResult(name, True, [f"validated JSON shape targets: {len(case.get('files', []))}"])


def run_checksum_shape(repo_root: Path, case: dict[str, Any]) -> EvalResult:
    name = case_result_name(case, "checksum_shape")
    relative = case["path"]
    path = repo_root / relative
    findings: list[str] = []

    if not path.is_file():
        return EvalResult(name, False, [f"missing checksum target: {relative}"])

    entries: list[tuple[str, str]] = []
    for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip():
            continue
        if "  " not in line:
            findings.append(f"{relative}:{line_number}: missing two-space separator")
            continue
        digest, artifact_path = line.split("  ", 1)
        if not re.fullmatch(r"[0-9a-f]{64}", digest):
            findings.append(f"{relative}:{line_number}: invalid sha256 digest")
        if not artifact_path:
            findings.append(f"{relative}:{line_number}: missing artifact path")
        entries.append((digest, artifact_path))

    paths = [artifact_path for _, artifact_path in entries]
    if paths != sorted(paths):
        findings.append(f"{relative}: checksum paths are not sorted")

    for required_path in case.get("required_paths", []):
        if required_path not in paths:
            findings.append(f"{relative}: missing required checksum path: {required_path}")

    for present_path in case.get("present_paths_must_be_included", []):
        if (repo_root / present_path).is_file() and present_path not in paths:
            findings.append(f"{relative}: present artifact is not checksummed: {present_path}")

    for forbidden_path in case.get("forbidden_paths", []):
        if forbidden_path in paths:
            findings.append(f"{relative}: forbidden checksum path present: {forbidden_path}")

    if findings:
        return EvalResult(name, False, findings)
    return EvalResult(name, True, [f"validated checksum entries: {len(entries)}"])


def run_jsonl_shape(repo_root: Path, case: dict[str, Any]) -> EvalResult:
    name = case_result_name(case, "jsonl_shape")
    relative = case["path"]
    path = repo_root / relative
    findings: list[str] = []

    if not path.is_file():
        return EvalResult(name, False, [f"missing JSONL target: {relative}"])

    rows: list[dict[str, Any]] = []
    for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError as exc:
            findings.append(f"{relative}:{line_number}: invalid JSONL row: {exc}")
            continue
        if not isinstance(row, dict):
            findings.append(f"{relative}:{line_number}: JSONL row must be an object")
            continue
        rows.append(row)

    if not rows:
        findings.append(f"{relative}: JSONL file has no records")

    for row in rows:
        for field in case.get("required_top_level", []):
            if field not in row:
                findings.append(f"{relative}: missing top-level field: {field}")
        predicate = row.get("predicate")
        allowed_profiles = case.get("allowed_predicate_profiles", [])
        if allowed_profiles:
            matched = False
            if isinstance(predicate, dict):
                builder = predicate.get("builder")
                builder_id = builder.get("id") if isinstance(builder, dict) else None
                for profile in allowed_profiles:
                    if not isinstance(profile, dict):
                        continue
                    execution_context_matches = (
                        predicate.get("execution_context") == profile["execution_context"]
                        if profile.get("execution_context") is not None
                        else "execution_context" not in predicate
                    )
                    if (
                        row.get("predicateType") == profile.get("predicate_type")
                        and predicate.get("schema_version") == profile.get("schema_version")
                        and predicate.get("local_only") is profile.get("local_only")
                        and builder_id == profile.get("builder_id")
                        and execution_context_matches
                    ):
                        matched = True
                        break
            if not matched:
                findings.append(f"{relative}: provenance predicate profile is not approved")
        else:
            expected_predicate_type = case.get("expected_predicate_type")
            if expected_predicate_type and row.get("predicateType") != expected_predicate_type:
                findings.append(f"{relative}: unexpected predicateType: {row.get('predicateType')}")
            if case.get("require_local_only") and not (isinstance(predicate, dict) and predicate.get("local_only") is True):
                findings.append(f"{relative}: predicate.local_only must be true")
        if isinstance(predicate, dict):
            for field in case.get("required_predicate_fields", []):
                if field not in predicate:
                    findings.append(f"{relative}: missing predicate field: {field}")

    if findings:
        return EvalResult(name, False, findings)
    return EvalResult(name, True, [f"validated JSONL records: {len(rows)}"])


def run_case(repo_root: Path, case_path: Path) -> EvalResult:
    case = load_case(case_path)
    eval_name = case.get("eval")
    if eval_name == "render_structure":
        return run_render_structure(repo_root, case)
    if eval_name == "rendered_readiness":
        return run_rendered_readiness(repo_root, case)
    if eval_name == "policy_phrases":
        return run_policy_phrases(repo_root, case)
    if eval_name == "forbidden_artifacts":
        return run_forbidden_artifacts(repo_root, case)
    if eval_name == "json_shape":
        return run_json_shape(repo_root, case)
    if eval_name == "checksum_shape":
        return run_checksum_shape(repo_root, case)
    if eval_name == "jsonl_shape":
        return run_jsonl_shape(repo_root, case)
    return EvalResult(case_result_name(case, case_path.stem), False, [f"unknown eval type: {eval_name or 'missing'}"])


def discover_case_paths(repo_root: Path) -> list[Path]:
    case_dir = repo_root / "evals" / "cases"
    return sorted(case_dir.glob(CASE_PATTERN), key=lambda path: path.name)


@_render_scope
def run_all(repo_root: Path = REPO_ROOT, case_paths: list[Path] | None = None) -> EvalSummary:
    repo_root = repo_root.resolve()
    if case_paths is None:
        case_paths = discover_case_paths(repo_root)
    if not case_paths:
        result = EvalResult(
            "eval_case_inventory",
            False,
            ["no eval cases discovered"],
        )
        return EvalSummary(False, [result])
    results = [run_case(repo_root, path) for path in case_paths]
    return EvalSummary(all(result.passed for result in results), results)


def summary_to_report(summary: EvalSummary, generated_at_utc: str | None = None) -> dict[str, Any]:
    passed_cases = sum(1 for result in summary.results if result.passed)
    failed_cases = len(summary.results) - passed_cases
    return {
        "schema_version": REPORT_SCHEMA_VERSION,
        "generated_at_utc": generated_at_utc or utc_now(),
        "total_cases": len(summary.results),
        "passed_cases": passed_cases,
        "failed_cases": failed_cases,
        "passed": summary.passed,
        "cases": [
            {
                "name": result.name,
                "passed": result.passed,
                "messages": result.messages,
            }
            for result in summary.results
        ],
    }


def summary_to_json_result(summary: EvalSummary) -> dict[str, Any]:
    total = len(summary.results)
    passed = sum(1 for result in summary.results if result.passed is True)
    failed = total - passed
    computed_pass = total > 0 and failed == 0
    reason_codes: list[str] = []
    if total == 0:
        reason_codes.append("NO_RESULTS")
    if (
        total == 1
        and summary.results[0].name == "eval_case_inventory"
        and summary.results[0].messages == ["no eval cases discovered"]
    ):
        reason_codes.append("NO_CASES")
    if failed:
        reason_codes.append("RESULT_FAILED")
    if summary.passed is not computed_pass:
        reason_codes.append("SUMMARY_INCONSISTENT")

    status = "PASS" if computed_pass and summary.passed is True else "FAIL"
    exit_code = 0 if status == "PASS" else 1
    indexed_results = list(enumerate(summary.results, start=1))
    projected = (
        [item for item in indexed_results if item[1].passed is not True]
        + [item for item in indexed_results if item[1].passed is True]
    )[:JSON_RESULT_LIMIT]
    return {
        "schema_version": "1",
        "checker_id": JSON_CHECKER_ID,
        "status": status,
        "exit_code": exit_code,
        "counts": {"total": total, "passed": passed, "failed": failed},
        "results": [
            {
                "check_id": f"case_{original_index:04d}",
                "status": "PASS" if result.passed is True else "FAIL",
                "message_count": len(result.messages),
            }
            for original_index, result in projected
        ],
        "omitted_result_count": total - len(projected),
        "reason_codes": reason_codes,
        "report_written": False,
    }


def exception_to_json_result() -> dict[str, Any]:
    return {
        "schema_version": "1",
        "checker_id": JSON_CHECKER_ID,
        "status": "FAIL",
        "exit_code": 1,
        "counts": {"total": 0, "passed": 0, "failed": 0},
        "results": [],
        "omitted_result_count": 0,
        "reason_codes": ["EXECUTION_ERROR"],
        "report_written": False,
    }


def case_result_record(result: EvalResult) -> dict[str, Any]:
    return {
        "name": result.name,
        "passed": result.passed,
        "messages": result.messages,
    }


def cases_report_bytes(summary: EvalSummary) -> bytes:
    lines = [json.dumps(case_result_record(result), sort_keys=True) for result in summary.results]
    text = "\n".join(lines)
    if text:
        text += "\n"
    return text.encode("utf-8")


def summary_to_split_report(
    summary: EvalSummary,
    cases_ref: str,
    cases_sha256: str,
    generated_at_utc: str | None = None,
) -> dict[str, Any]:
    passed_cases = sum(1 for result in summary.results if result.passed)
    failed_cases = len(summary.results) - passed_cases
    return {
        "schema_version": REPORT_SCHEMA_VERSION,
        "generated_at_utc": generated_at_utc or utc_now(),
        "total_cases": len(summary.results),
        "passed_cases": passed_cases,
        "failed_cases": failed_cases,
        "passed": summary.passed,
        "cases_ref": cases_ref,
        "cases_sha256": cases_sha256,
    }


def resolve_report_path(repo_root: Path, report_arg: str, option_name: str = "--report") -> Path:
    raw_path = Path(report_arg)
    if raw_path.is_absolute() or raw_path.drive or raw_path.anchor:
        raise ValueError(f"{option_name} must be a repo-internal relative path")
    if not raw_path.parts:
        raise ValueError(f"{option_name} must name a report file")
    if any(part == ".." for part in raw_path.parts):
        raise ValueError(f"{option_name} must not contain parent traversal")
    if raw_path.parts[0] != ARTIFACTS_ROOT or len(raw_path.parts) < 2:
        raise ValueError(f"{option_name} must be under artifacts/")

    resolved_root = repo_root.resolve()
    artifacts_root = resolved_root / ARTIFACTS_ROOT
    # Do not resolve away links before inspecting every existing parent/leaf.
    # Reuse the renderer's regular-file, single-link and reparse-point checks.
    _, report_path = _validate_destination_boundary(
        resolved_root / raw_path, target=artifacts_root
    )
    try:
        report_path.resolve().relative_to(artifacts_root)
    except ValueError as exc:
        raise ValueError(f"{option_name} must resolve under artifacts/") from exc
    if report_path == artifacts_root:
        raise ValueError(f"{option_name} must name a report file")
    return report_path


def validate_distinct_report_paths(
    report_path: Path | None,
    summary_report_path: Path | None,
    cases_report_path: Path | None,
) -> None:
    """Compare resolved keys without changing safety-checked lexical paths."""
    report_key, summary_key, cases_key = (
        path.resolve() if path is not None else None
        for path in (report_path, summary_report_path, cases_report_path)
    )
    if summary_key is not None and summary_key == cases_key:
        raise ValueError("--summary-report and --cases-report must name different files")
    if report_key is not None and report_key in {summary_key, cases_key}:
        raise ValueError("--report, --summary-report, and --cases-report must name distinct files")


def write_report_text(repo_root: Path, report_path: Path, text: str) -> None:
    """Replace one explicitly requested report without following output links."""
    root = repo_root.resolve()
    checked_path = resolve_report_path(root, relpath(report_path, root))
    _write_destination_text(
        checked_path, text, target=root / ARTIFACTS_ROOT, force=True
    )


def print_summary(summary: EvalSummary, stream: Any = None) -> None:
    output = sys.stdout if stream is None else stream
    for result in summary.results:
        status = "PASS" if result.passed else "FAIL"
        print(f"[{status}] {result.name}", file=output)
        for message in result.messages:
            print(f"  - {message}", file=output)
    print("Local evals passed." if summary.passed else "Local evals failed.", file=output)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run local-only codex-dev-harness evals.")
    parser.add_argument("--repo-root", default=str(REPO_ROOT), help="Repository root to check")
    parser.add_argument("--case", action="append", default=None, help="Specific case file to run; may be repeated")
    parser.add_argument(
        "--report",
        default=None,
        help="Optional repo-internal relative JSON report path, e.g. artifacts/eval-report.json",
    )
    parser.add_argument(
        "--summary-report",
        default=None,
        help="Optional repo-internal relative split summary report path under artifacts/",
    )
    parser.add_argument(
        "--cases-report",
        default=None,
        help="Optional repo-internal relative split cases JSONL report path under artifacts/",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Emit one safe non-reporting JSON result object to stdout",
    )
    return parser


@_render_scope
def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.json and any(
        value is not None
        for value in (args.report, args.summary_report, args.cases_report)
    ):
        parser.error("--json cannot be combined with report flags")
    repo_root = Path(args.repo_root).resolve()
    case_paths = [Path(path).resolve() for path in args.case] if args.case else None
    report_path = None
    summary_report_path = None
    cases_report_path = None
    if args.report:
        try:
            report_path = resolve_report_path(repo_root, args.report)
        except ValueError as exc:
            parser.error(str(exc))
    if bool(args.summary_report) != bool(args.cases_report):
        parser.error("--summary-report and --cases-report must be used together")
    if args.summary_report and args.cases_report:
        try:
            summary_report_path = resolve_report_path(repo_root, args.summary_report, "--summary-report")
            cases_report_path = resolve_report_path(repo_root, args.cases_report, "--cases-report")
        except ValueError as exc:
            parser.error(str(exc))
    try:
        validate_distinct_report_paths(report_path, summary_report_path, cases_report_path)
    except ValueError as exc:
        parser.error(str(exc))

    try:
        summary = run_all(repo_root, case_paths)
    except Exception as exc:  # noqa: BLE001 - JSON mode must fail closed with safe output.
        if not args.json:
            raise
        print(f"Local eval execution error: {exc}", file=sys.stderr)
        payload = exception_to_json_result()
        print(json.dumps(payload, sort_keys=True, separators=(",", ":")))
        return payload["exit_code"]

    if args.json:
        print_summary(summary, stream=sys.stderr)
        return summary_to_json_result(summary)

    # Evaluation may take time. Recheck the complete output set before the
    # first write; each individual publication also rechecks its boundary.
    for candidate in (report_path, summary_report_path, cases_report_path):
        if candidate is not None:
            resolve_report_path(repo_root, relpath(candidate, repo_root))
    validate_distinct_report_paths(report_path, summary_report_path, cases_report_path)

    print_summary(summary)

    if report_path:
        write_report_text(
            repo_root, report_path, json.dumps(summary_to_report(summary), indent=2) + "\n"
        )
        print(f"Wrote eval report: {relpath(report_path, repo_root)}")
    if summary_report_path and cases_report_path:
        cases_bytes = cases_report_bytes(summary)
        cases_sha256 = hashlib.sha256(cases_bytes).hexdigest()
        write_report_text(repo_root, cases_report_path, cases_bytes.decode("utf-8"))

        summary_report = summary_to_split_report(
            summary,
            relpath(cases_report_path, repo_root),
            cases_sha256,
        )
        write_report_text(
            repo_root, summary_report_path, json.dumps(summary_report, indent=2) + "\n"
        )
        print(f"Wrote eval summary report: {relpath(summary_report_path, repo_root)}")
        print(f"Wrote eval cases report: {relpath(cases_report_path, repo_root)}")

    return 0 if summary.passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
