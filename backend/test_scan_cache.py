"""Tests for the incremental, SQLite-cached scan.

Runs against a temp copy of the fixture workspace with a temp cache DB (set up
by conftest.py), so neither the real workspace nor backend/.scan_cache.sqlite3
is touched.
"""
import os
import time

import main
from main import (
    list_project_health,
    list_projects,
    project_fingerprint,
    rescan_all_projects,
    rescan_project,
    scan_directory,
    scan_status,
    wait_for_scans,
)
from test_scanner import copy_fixture


def _by_name(projects):
    return {p.name: p for p in projects}


def _bump_mtime(path, seconds=5):
    """Move a path's mtime forward so the change is visible on coarse clocks."""
    st = path.stat()
    os.utime(path, (st.st_atime + seconds, st.st_mtime + seconds))


def test_cold_load_serves_placeholders_then_fills_in():
    copy_fixture()
    started = time.monotonic()
    first = list_projects()
    elapsed = time.monotonic() - started
    assert elapsed < 1.0, elapsed
    assert all(p.scan_pending for p in first)
    assert all(p.scanned_at is None for p in first)

    assert wait_for_scans(60)
    second = _by_name(list_projects())
    assert not any(p.scan_pending for p in second.values())
    assert all(p.scanned_at for p in second.values())
    assert all(not c.scan_pending for c in second["mockups"].children)

    status = scan_status()
    assert status.pending == 0
    assert status.cached == status.total
    assert status.as_of  # "as of" timestamp is available once cached


def test_unchanged_directory_is_not_rescanned():
    root = copy_fixture()
    alpha = root / "alpha_api"
    assert scan_directory(alpha) is True
    assert scan_directory(alpha) is False     # fingerprint unchanged
    assert scan_directory(alpha, force=True) is True


def test_edit_changes_fingerprint_and_stale_check_rescans():
    root = copy_fixture()
    list_projects()
    assert wait_for_scans(60)
    before = _by_name(list_projects())["alpha_api"].scanned_at

    readme = root / "alpha_api" / "README.md"
    old_fp = project_fingerprint(root / "alpha_api")
    readme.write_text("# Alpha\n\nRewritten summary for the cache test.\n", encoding="utf-8")
    _bump_mtime(readme)
    assert project_fingerprint(root / "alpha_api") != old_fp

    main.request_stale_check(force=True)
    assert wait_for_scans(60)
    after = _by_name(list_projects())["alpha_api"]
    assert after.scanned_at > before
    assert "Rewritten summary" in after.summary


def test_skip_dirs_are_not_walked():
    root = copy_fixture()
    beta = root / "beta_web"
    (beta / "node_modules" / "react").mkdir(parents=True)
    for i in range(20):
        (beta / "node_modules" / "react" / f"f{i}.js").write_text("x" * 100, encoding="utf-8")
    (beta / ".git" / "objects" / "ab").mkdir(parents=True)
    (beta / ".git" / "objects" / "ab" / "cdef").write_bytes(b"\0" * 1000)
    (beta / ".git" / "HEAD").write_text("ref: refs/heads/main\n", encoding="utf-8")

    walk = main.walk_project(beta)
    assert "node_modules" in walk.skipped_dirs
    assert ".git/objects" in walk.skipped_dirs
    assert walk.file_count < 20

    # The skip list comes from scan_config and can be emptied.
    main.SCAN_CONFIG["scan_skip_dirs"] = []
    full = main.walk_project(beta)
    assert full.skipped_dirs == []
    assert full.file_count >= walk.file_count + 21


def test_read_cap_limits_readme_reads():
    root = copy_fixture()
    readme = root / "alpha_api" / "README.md"
    readme.write_text("A" * 50 + " " + "B" * 5000 + "\n", encoding="utf-8")
    main.SCAN_CONFIG["max_read_bytes"] = 100
    summary = main.read_readme_summary(root / "alpha_api")
    assert summary is not None
    assert len(summary) <= 100


def test_full_rescan_is_explicit_and_reports_progress():
    copy_fixture()
    list_projects()
    assert wait_for_scans(60)

    status = rescan_all_projects()
    assert status.full_rescan.total == status.total
    assert wait_for_scans(60)
    done = scan_status().full_rescan
    assert done.running is False
    assert done.done == done.total
    assert done.finished_at is not None


def test_per_project_rescan_is_synchronous():
    root = copy_fixture()
    fresh = rescan_project("gamma_scripts")
    assert fresh.scan_pending is False
    assert fresh.scanned_at is not None
    (root / "gamma_scripts" / "README.md").write_text(
        "# Gamma\n\nNow documented, and the rescan should notice.\n", encoding="utf-8"
    )
    again = rescan_project("gamma_scripts")
    assert again.has_readme is True
    assert again.scanned_at >= fresh.scanned_at


def test_health_endpoint_served_from_cache():
    copy_fixture()
    list_projects()
    assert wait_for_scans(60)
    by_path = {h.path: h for h in list_project_health()}
    assert any(i.message == "Missing README" for i in by_path["gamma_scripts"].issues)
    assert "mockups/landing" in by_path
