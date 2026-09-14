"""Tests for the per-project risk flags (the "needs attention" table).

Each test works on a temp copy of the fixture workspace and builds real git
repos inside it where needed. Run from the backend dir:

    ./.venv/bin/python -m pytest test_risk_flags.py
"""
import os
import subprocess
import tempfile
from pathlib import Path

import main
from main import build_project, compute_risk_flags
from test_scanner import copy_fixture

GIT_IDENTITY = {
    "GIT_AUTHOR_NAME": "Fixture", "GIT_AUTHOR_EMAIL": "fixture@example.invalid",
    "GIT_COMMITTER_NAME": "Fixture", "GIT_COMMITTER_EMAIL": "fixture@example.invalid",
    "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_SYSTEM": os.devnull,
}


def git(cwd: Path, *args: str, env_extra: dict | None = None) -> str:
    env = {**os.environ, **GIT_IDENTITY, **(env_extra or {})}
    out = subprocess.run(["git", *args], cwd=cwd, env=env, capture_output=True, text=True, check=True)
    return out.stdout


def init_repo(project: Path, commit_date: str | None = None) -> None:
    git(project, "init", "-q", "-b", "main")
    git(project, "add", "-A", "-f")
    dates = {"GIT_AUTHOR_DATE": commit_date, "GIT_COMMITTER_DATE": commit_date} if commit_date else {}
    git(project, "commit", "-q", "-m", "fixture", env_extra=dates)


def flags_for(project: Path) -> dict:
    return {f.key: f for f in build_project(project).risk_flags}


def test_bare_script_project_is_flagged_everywhere():
    root = copy_fixture()
    flags = flags_for(root / "gamma_scripts")
    assert {"no_git", "no_readme", "no_tests", "no_ci"} <= set(flags)
    assert flags["no_git"].severity == "high"


def test_tests_and_ci_are_detected():
    root = copy_fixture()
    alpha = flags_for(root / "alpha_api")        # tests/ dir + .gitlab-ci.yml
    assert "no_tests" not in alpha and "no_ci" not in alpha
    beta = flags_for(root / "beta_web")          # src/App.test.jsx, no CI
    assert "no_tests" not in beta
    assert "no_ci" in beta

    (root / "beta_web" / ".github" / "workflows").mkdir(parents=True)
    (root / "beta_web" / ".github" / "workflows" / "ci.yml").write_text("on: push\n", encoding="utf-8")
    assert "no_ci" not in flags_for(root / "beta_web")


def test_env_file_present_vs_committed():
    root = copy_fixture()
    delta = root / "delta_secrets"
    (delta / ".env.example").write_text("API_KEY=\n", encoding="utf-8")

    present = flags_for(delta)["env_file"]
    assert present.severity == "medium"
    assert ".env" in present.detail and ".env.example" not in present.detail

    init_repo(delta)                              # commits .env (add -f)
    committed = flags_for(delta)["env_file"]
    assert committed.severity == "high"
    assert "committed" in committed.detail
    summary = build_project(delta)
    assert summary.env_files_tracked == [".env"]


def test_uncommitted_and_unpushed():
    root = copy_fixture()
    alpha = root / "alpha_api"
    init_repo(alpha)

    # A repo with commits but no upstream: everything is local-only.
    flags = flags_for(alpha)
    assert "no_git" not in flags
    assert flags["unpushed"].detail.startswith("No upstream")
    assert "uncommitted" not in flags

    remote = Path(tempfile.mkdtemp()) / "remote.git"
    git(remote.parent, "init", "-q", "--bare", str(remote))
    git(alpha, "remote", "add", "origin", str(remote))
    git(alpha, "push", "-q", "-u", "origin", "main")
    assert "unpushed" not in flags_for(alpha)

    (alpha / "NOTES.md").write_text("more\n", encoding="utf-8")
    git(alpha, "add", "NOTES.md")
    git(alpha, "commit", "-q", "-m", "local only")
    (alpha / "README.md").write_text("# Alpha\n\nEdited but not committed.\n", encoding="utf-8")

    flags = flags_for(alpha)
    assert flags["unpushed"].detail == "1 commit not pushed to upstream"
    assert flags["uncommitted"].detail == "1 uncommitted change"


def test_stale_last_commit():
    root = copy_fixture()
    beta = root / "beta_web"
    init_repo(beta, commit_date="2020-01-01T00:00:00Z")
    stale = flags_for(beta)["stale_commit"]
    assert "months ago" in stale.detail

    main.SCAN_CONFIG["stale_commit_months"] = 0   # 0 disables the flag
    assert "stale_commit" not in flags_for(beta)


def test_large_files_over_100mb():
    root = copy_fixture()
    big = root / "beta_web" / "assets" / "dump.tar"
    big.parent.mkdir()
    with big.open("wb") as fh:                    # sparse: no real disk use
        fh.truncate(101 * 1024 * 1024)
    (root / "beta_web" / "small.bin").write_bytes(b"\0" * 1024)

    flag = flags_for(root / "beta_web")["large_file"]
    assert "assets/dump.tar" in flag.detail
    assert "small.bin" not in flag.detail
    assert "gamma" not in flag.detail


def test_flags_are_derived_on_read_from_cached_facts():
    """The cached view recomputes flags, so a threshold change needs no rescan."""
    root = copy_fixture()
    init_repo(root / "beta_web", commit_date="2020-01-01T00:00:00Z")
    fresh = main.rescan_project("beta_web")
    assert "stale_commit" in {f.key for f in fresh.risk_flags}

    main.SCAN_CONFIG["stale_commit_months"] = 1000
    projects = {p.name: p for p in main.list_projects()}
    assert "stale_commit" not in {f.key for f in projects["beta_web"].risk_flags}


def test_healthy_project_has_no_flags():
    summary = main.ProjectSummary(
        name="ok", path="ok", summary="", has_git_repo=True, git_host="github",
        git_remote_url="https://github.com/x/ok", has_readme=True, has_tests=True, has_ci=True,
        unpushed_commits=0, last_commit_epoch=main.datetime.now(tz=main.timezone.utc).timestamp(),
    )
    assert compute_risk_flags(summary) == []
