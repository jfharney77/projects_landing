"""Test isolation: keep mutable module/process state from leaking between tests.

Some tests reassign globals (e.g. test_readme_search.py sets `main.ROOT_DIR`
to a temp workspace) or change the working directory without restoring them.
That makes later tests fail only in the full suite — e.g. test_stop_service.py
gets `404: Project directory not found` because ROOT_DIR still points at a
tmp dir. This autouse fixture snapshots the at-risk state before each test and
restores it after.
"""
import os
import tempfile
from pathlib import Path

import pytest

# Keep the suite away from the real scan cache in backend/.
os.environ.setdefault("SCAN_CACHE_DB", str(Path(tempfile.mkdtemp()) / "scan_cache.sqlite3"))

import main  # noqa: E402
from scan_cache import ScanCache  # noqa: E402

# The fixture workspace holds fake projects, some with their own test files;
# they are scan targets, not part of this suite.
collect_ignore_glob = ["tests/fixtures/*"]


@pytest.fixture(autouse=True)
def _isolate_state():
    cwd = os.getcwd()
    root_dir = main.ROOT_DIR
    scan_config = dict(main.SCAN_CONFIG)
    root_source = main.ROOT_DIR_SOURCE
    main._LAUNCHED_SERVICES.clear()
    # Each test gets an empty scan cache and an idle scan worker.
    main.wait_for_scans(30)
    main.SCAN_CACHE = ScanCache(Path(tempfile.mkdtemp()) / "scan_cache.sqlite3")
    main._scan_state["last_stale_check"] = 0.0
    try:
        yield
    finally:
        os.chdir(cwd)
        main.ROOT_DIR = root_dir
        main.ROOT_DIR_SOURCE = root_source
        main.wait_for_scans(30)
        main.SCAN_CONFIG = scan_config
        main._LAUNCHED_SERVICES.clear()
