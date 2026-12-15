from __future__ import annotations

import os
from pathlib import Path
import re
import sys

import pytest

from scripts.verification_temp import RunTree, fresh_path


WINDOWS_ALLOWED_SKIPS = {
    "tests/test_render_template.py::test_render_force_preserves_mode_under_restrictive_umask": "POSIX mode regression",
    "tests/test_render_template.py::test_render_rejects_output_symlink_and_preserves_outside_file[False]": "file symlink creation is unavailable",
    "tests/test_render_template.py::test_render_rejects_output_symlink_and_preserves_outside_file[True]": "file symlink creation is unavailable",
    "tests/test_render_template.py::test_render_rejects_dangling_output_symlink[False]": "file symlink creation is unavailable",
    "tests/test_render_template.py::test_render_rejects_dangling_output_symlink[True]": "file symlink creation is unavailable",
    "tests/test_render_template.py::test_render_rejects_symlinked_target_parent_for_write_and_preview[False]": "directory symlink creation is unavailable",
    "tests/test_render_template.py::test_render_rejects_symlinked_target_parent_for_write_and_preview[True]": "directory symlink creation is unavailable",
    "tests/test_render_template.py::test_render_rejects_symlinked_template_source_before_writing": "file symlink creation is unavailable",
    "tests/test_render_template.py::test_render_rejects_profile_directory_symlink_outside_repo": "directory symlink creation is unavailable",
    "tests/test_render_template.py::test_render_rejects_base_source_directory_symlink_outside_repo": "directory symlink creation is unavailable",
}

POSIX_ALLOWED_SKIPS = {
    "tests/test_render_template.py::test_render_rejects_junction_target_parent": "Windows junction regression",
    "tests/test_render_template.py::test_render_rejects_profile_source_junction": "Windows junction regression",
}


OPTIONAL_AGENT_QUALITY_TEST_FILES = {
    "test_agent_quality_aggregation.py",
    "test_agent_quality_capture.py",
    "test_agent_quality_cli.py",
    "test_agent_quality_contracts.py",
    "test_agent_quality_semantic_failure.py",
    "test_agent_quality_trial_validation.py",
    "test_agent_role_profiles.py",
}


def _optional_marker_for_test(path: Path) -> str | None:
    name = path.name
    if name in OPTIONAL_AGENT_QUALITY_TEST_FILES:
        return "optional_agent_quality"
    if name.startswith(("test_hermes_", "test_mcp_")):
        return "optional_hermes_mcp"
    if name == "test_local_rag_retriever.py":
        return "optional_local_rag"
    return None

_AMBIENT_GIT_KEYS = (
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
)

_SKIPPED_REPORTS: list[pytest.TestReport] = []
_SKIPPED_COLLECTION_REPORTS: list[pytest.CollectReport] = []


def _skip_reason(report: pytest.TestReport | pytest.CollectReport) -> str:
    longrepr = report.longrepr
    if isinstance(longrepr, tuple) and len(longrepr) >= 3:
        reason = str(longrepr[2])
    else:
        reason = str(longrepr)
    prefix = "Skipped: "
    return reason[len(prefix) :] if reason.startswith(prefix) else reason


def _unexpected_skips(reports: list[pytest.TestReport]) -> list[str]:
    allowed = WINDOWS_ALLOWED_SKIPS if sys.platform == "win32" else POSIX_ALLOWED_SKIPS
    findings: list[str] = []
    for report in reports:
        observed_reason = _skip_reason(report)
        expected_reason = allowed.get(report.nodeid)
        if expected_reason != observed_reason:
            findings.append(
                f"{report.nodeid}: expected={expected_reason!r} observed={observed_reason!r}"
            )
    return findings


def _apply_git_environment(
    monkeypatch: pytest.MonkeyPatch, disabled_hooks: Path
) -> None:
    for name in _AMBIENT_GIT_KEYS:
        monkeypatch.delenv(name, raising=False)
    for name in list(os.environ):
        if re.fullmatch(r"GIT_CONFIG_(?:KEY|VALUE)_[0-9]+", name):
            monkeypatch.delenv(name, raising=False)
    monkeypatch.delenv("GIT_CONFIG_COUNT", raising=False)

    disabled_hooks.mkdir(parents=True, exist_ok=True)
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", os.devnull)
    monkeypatch.setenv("GIT_TERMINAL_PROMPT", "0")
    monkeypatch.setenv("GCM_INTERACTIVE", "Never")
    monkeypatch.setenv("GIT_NO_REPLACE_OBJECTS", "1")
    monkeypatch.setenv("GIT_OPTIONAL_LOCKS", "0")
    monkeypatch.setenv("GIT_CONFIG_COUNT", "6")
    monkeypatch.setenv("GIT_CONFIG_KEY_0", "commit.gpgSign")
    monkeypatch.setenv("GIT_CONFIG_VALUE_0", "false")
    monkeypatch.setenv("GIT_CONFIG_KEY_1", "tag.gpgSign")
    monkeypatch.setenv("GIT_CONFIG_VALUE_1", "false")
    monkeypatch.setenv("GIT_CONFIG_KEY_2", "core.hooksPath")
    monkeypatch.setenv("GIT_CONFIG_VALUE_2", str(Path(disabled_hooks)))
    monkeypatch.setenv("GIT_CONFIG_VALUE_3", "false")
    monkeypatch.setenv("GIT_CONFIG_KEY_3", "core.fsmonitor")
    monkeypatch.setenv("GIT_CONFIG_KEY_4", "submodule.recurse")
    monkeypatch.setenv("GIT_CONFIG_VALUE_4", "false")
    monkeypatch.setenv("GIT_CONFIG_KEY_5", "safe.directory")
    monkeypatch.setenv("GIT_CONFIG_VALUE_5", str(Path.cwd().resolve()))


@pytest.fixture(scope="session", autouse=True)
def isolate_git_process_environment(tmp_path_factory: pytest.TempPathFactory):
    monkeypatch = pytest.MonkeyPatch()
    disabled_hooks = tmp_path_factory.getbasetemp() / "disabled-git-hooks"
    _apply_git_environment(monkeypatch, disabled_hooks)
    yield
    monkeypatch.undo()



def pytest_collection_modifyitems(items: list[pytest.Item]) -> None:
    for item in items:
        marker_name = _optional_marker_for_test(Path(str(item.path)))
        if marker_name is not None:
            item.add_marker(getattr(pytest.mark, marker_name))


@pytest.hookimpl(tryfirst=True)
def pytest_sessionstart(session: pytest.Session) -> None:
    _SKIPPED_REPORTS.clear()
    _SKIPPED_COLLECTION_REPORTS.clear()
    factory = session.config._tmp_path_factory
    path = factory._given_basetemp or fresh_path("pytest")
    session.deferred = os.environ.pop("HARNESS_VERIFY_TREE", None) == str(path)
    try:
        tree = RunTree(path)
    except (OSError, ValueError) as exc:
        raise pytest.UsageError(f"Refused pytest basetemp {path}: {exc}") from exc
    session.run_tree = tree
    # pytest otherwise removes an existing --basetemp before the first fixture.
    factory._basetemp = path
    factory._retention_policy = "all"
    original = factory.mktemp
    counts = {}

    def owned_directory(basename, numbered=True):
        if numbered:
            index = counts.get(basename, 0)
            counts[basename] = index + 1
            basename = f"{basename}{index}"
        return tree.register(original(basename, numbered=False))

    factory.mktemp = owned_directory
    hooks = path / "disabled-git-hooks"
    hooks.mkdir()
    tree.register(hooks)
    tree.finish_fixture(hooks)


@pytest.hookimpl(wrapper=True, tryfirst=True)
def pytest_runtest_protocol(item, nextitem):
    tree = item.session.run_tree
    previous = len(tree.children)
    result = yield
    for child in list(tree.children)[previous:]:
        try:
            tree.finish_fixture(child)
        except (ValueError, OSError) as exc:
            item.session.shouldfail = f"Unsafe fixture retained at {child}: {exc}"
    return result


def pytest_collectreport(report: pytest.CollectReport) -> None:
    if report.skipped:
        _SKIPPED_COLLECTION_REPORTS.append(report)


def pytest_runtest_logreport(report: pytest.TestReport) -> None:
    if report.skipped:
        _SKIPPED_REPORTS.append(report)


@pytest.hookimpl(wrapper=True, tryfirst=True, specname="pytest_sessionfinish")
def pytest_sessionfinish_closeout(session: pytest.Session, exitstatus: int):
    try:
        # Do not let pytest remove dangling links from a possibly replaced root.
        session.config._tmp_path_factory._basetemp = None
        session.config._tmp_path_factory._given_basetemp = None
        yield
        if session.exitstatus == 0 and hasattr(session, "run_tree"):
            tree = session.run_tree
            try:
                tree.finish(tree.seal(), deferred=session.deferred)
            except (ValueError, OSError) as exc:
                print(f"Closeout blocked: {exc}", file=sys.stderr)
                session.exitstatus = pytest.ExitCode.TESTS_FAILED
                return
            session.run_tree = None
    finally:
        tree = getattr(session, "run_tree", None)
        if tree is not None:
            print(f"Preserved pytest tree: {tree.path}", file=sys.stderr)


def pytest_sessionfinish(session: pytest.Session, exitstatus: int) -> None:
    reporter = session.config.pluginmanager.get_plugin("terminalreporter")
    findings = _unexpected_skips(list(_SKIPPED_REPORTS))
    # Existing exceptions authorize individual runtime nodes, never a module
    # skipped before its tests can be collected and checked against that list.
    findings.extend(
        f"{report.nodeid}: collection skip is not permitted: {_skip_reason(report)!r}"
        for report in _SKIPPED_COLLECTION_REPORTS
    )
    if not findings:
        return
    if reporter is not None:
        reporter.write_sep("=", "unexpected platform skips")
        for finding in findings:
            reporter.write_line(finding)
    session.exitstatus = pytest.ExitCode.TESTS_FAILED
