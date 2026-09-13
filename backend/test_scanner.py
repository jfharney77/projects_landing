"""Tests for the workspace scanner against the fixture workspace.

The fixture lives in backend/tests/fixtures/workspace/ and is copied to a temp
dir per test, so tests can add files (git repos, big files) without touching
the checked-in fixture. Nothing here scans the real workspace. Run from the
backend dir:

    ./.venv/bin/python -m pytest test_scanner.py
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import main

BACKEND_DIR = Path(__file__).resolve().parent
FIXTURE_WORKSPACE = BACKEND_DIR / "tests" / "fixtures" / "workspace"


def copy_fixture() -> Path:
    """Copy the fixture workspace to a fresh temp dir and point main at it."""
    root = Path(tempfile.mkdtemp()) / "workspace"
    shutil.copytree(FIXTURE_WORKSPACE, root)
    main.ROOT_DIR = root
    return root


# ── Root resolution ──────────────────────────────────────────────────────────

def test_root_from_env_wins_over_config():
    cfg = Path(tempfile.mkdtemp()) / "scan_config.json"
    cfg.write_text(json.dumps({"projects_root": "/somewhere/else"}), encoding="utf-8")
    root, source = main.resolve_root_dir(env={"PROJECTS_ROOT": str(FIXTURE_WORKSPACE)}, config_file=cfg)
    assert source == "env"
    assert root == FIXTURE_WORKSPACE.resolve()


def test_root_from_config_is_relative_to_config_file():
    cfg_dir = Path(tempfile.mkdtemp())
    (cfg_dir / "ws").mkdir()
    cfg = cfg_dir / "scan_config.json"
    cfg.write_text(json.dumps({"projects_root": "ws"}), encoding="utf-8")
    root, source = main.resolve_root_dir(env={}, config_file=cfg)
    assert source == "config"
    assert root == (cfg_dir / "ws").resolve()


def test_root_defaults_to_parent_of_repo():
    missing_cfg = Path(tempfile.mkdtemp()) / "nope.json"
    root, source = main.resolve_root_dir(env={}, config_file=missing_cfg)
    assert source == "default"
    assert root == BACKEND_DIR.parent.parent


def test_missing_root_is_refused_with_clear_message():
    missing = Path(tempfile.mkdtemp()) / "does-not-exist"
    try:
        main.validate_root_dir(missing, "env")
    except RuntimeError as exc:
        assert "PROJECTS_ROOT" in str(exc)
        assert str(missing) in str(exc)
    else:
        raise AssertionError("validate_root_dir accepted a missing directory")


def test_env_var_is_honoured_at_import():
    """A fresh interpreter with PROJECTS_ROOT set scans that directory."""
    env = {**os.environ, "PROJECTS_ROOT": str(FIXTURE_WORKSPACE)}
    code = "import main; print(main.ROOT_DIR); print(main.ROOT_DIR_SOURCE)"
    out = subprocess.run(
        [sys.executable, "-c", code], cwd=BACKEND_DIR, env=env,
        capture_output=True, text=True, timeout=60,
    )
    assert out.returncode == 0, out.stderr
    lines = out.stdout.strip().splitlines()
    assert lines[-2] == str(FIXTURE_WORKSPACE.resolve())
    assert lines[-1] == "env"


# ── Scanning the fixture ─────────────────────────────────────────────────────

def test_scans_fixture_projects():
    copy_fixture()
    names = {p.name for p in main._build_projects()}
    assert {"alpha_api", "beta_web", "gamma_scripts", "delta_secrets", "evil_readme", "mockups"} <= names
    # Ignored by the default ignore_globs ("*-archive").
    assert "old-archive" not in names


def test_expandable_dir_children():
    copy_fixture()
    by_name = {p.name: p for p in main._build_projects()}
    children = {c.name for c in by_name["mockups"].children}
    assert children == {"landing", "pricing"}


def test_fixture_project_metadata():
    copy_fixture()
    by_name = {p.name: p for p in main._build_projects()}
    alpha = by_name["alpha_api"]
    assert alpha.has_readme is True
    assert "PostgreSQL" in alpha.summary
    beta = by_name["beta_web"]
    assert "React" in beta.tech_tags and "Vite" in beta.tech_tags
    gamma = by_name["gamma_scripts"]
    assert gamma.has_readme is False
    assert "Python" in gamma.tech_tags


def test_app_checkout_is_never_listed():
    root = copy_fixture()
    # A root that contains this app's own folder (here via a symlink under a
    # different name) must not list it.
    (root / "dashboard_link").symlink_to(main.APP_DIR, target_is_directory=True)
    listed = {p.name for p in main.get_top_level_directories()}
    assert "dashboard_link" not in listed
    assert "alpha_api" in listed
