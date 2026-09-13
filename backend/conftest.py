"""Test isolation: keep mutable module/process state from leaking between tests.

Some tests reassign globals (e.g. test_readme_search.py sets `main.ROOT_DIR`
to a temp workspace) or change the working directory without restoring them.
That makes later tests fail only in the full suite — e.g. test_stop_service.py
gets `404: Project directory not found` because ROOT_DIR still points at a
tmp dir. This autouse fixture snapshots the at-risk state before each test and
restores it after.
"""
import os

import pytest

import main

# The fixture workspace holds fake projects, some with their own test files;
# they are scan targets, not part of this suite.
collect_ignore_glob = ["tests/fixtures/*"]


@pytest.fixture(autouse=True)
def _isolate_state():
    cwd = os.getcwd()
    root_dir = main.ROOT_DIR
    scan_config = getattr(main, "SCAN_CONFIG", None)
    root_source = main.ROOT_DIR_SOURCE
    main._LAUNCHED_SERVICES.clear()
    try:
        yield
    finally:
        os.chdir(cwd)
        main.ROOT_DIR = root_dir
        main.ROOT_DIR_SOURCE = root_source
        if scan_config is not None:
            main.SCAN_CONFIG = scan_config
        main._LAUNCHED_SERVICES.clear()
