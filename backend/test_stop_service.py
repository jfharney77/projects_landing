"""Smoke tests for the quick-start stop capability.

Exercises the launched-process registry and the /api/stop-service handler
directly so it needs no extra test deps (no pytest / httpx) — just the backend's
own runtime. Run from the backend dir:

    ./.venv/bin/python test_stop_service.py

Spawns a real, harmless `sleep` process group so the killpg-based stop path is
covered end-to-end, then asserts the process is actually gone.
"""
import subprocess
import time

import main
from main import stop_service, service_status, _pgid_alive


def _spawn_group() -> int:
    """Start a detached `sleep` as its own session leader; return its pgid."""
    proc = subprocess.Popen(
        ["sleep", "30"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        start_new_session=True,
    )
    # start_new_session => the child is its own group leader, so pgid == pid.
    return proc.pid


def test_stop_unmanaged_service_is_a_noop():
    # A project/service we never launched can't be stopped here.
    main._LAUNCHED_SERVICES.clear()
    result = stop_service(project_path="projects_landing", service="backend")
    assert result.status == "not_found", result.status
    print("ok: unmanaged service reports not_found")


def test_stop_managed_service_kills_the_group():
    pgid = _spawn_group()
    assert _pgid_alive(pgid), "spawned group should be alive"

    main._LAUNCHED_SERVICES[("projects_landing", "backend")] = pgid

    # service_status should report it as managed while the group is alive.
    live = service_status(project_path="projects_landing", service="backend")
    assert live.managed is True and live.pid == pgid, (live.managed, live.pid)

    result = stop_service(project_path="projects_landing", service="backend")
    assert result.status == "stopped", result.status

    # Give the signal a moment to take effect, then confirm it's gone and the
    # registry entry was cleared.
    for _ in range(20):
        if not _pgid_alive(pgid):
            break
        time.sleep(0.1)
    assert not _pgid_alive(pgid), "group should be dead after stop"
    assert ("projects_landing", "backend") not in main._LAUNCHED_SERVICES
    print("ok: managed service is killed and de-registered")


def test_status_reaps_stale_managed_entry():
    pgid = _spawn_group()
    main._LAUNCHED_SERVICES[("projects_landing", "frontend")] = pgid
    # Kill it out from under the registry to simulate a crashed dev server.
    import os
    import signal
    os.killpg(pgid, signal.SIGTERM)
    for _ in range(20):
        if not _pgid_alive(pgid):
            break
        time.sleep(0.1)

    live = service_status(project_path="projects_landing", service="frontend")
    assert live.managed is False and live.pid is None, (live.managed, live.pid)
    assert ("projects_landing", "frontend") not in main._LAUNCHED_SERVICES
    print("ok: stale managed entry is reaped by service_status")


if __name__ == "__main__":
    test_stop_unmanaged_service_is_a_noop()
    test_stop_managed_service_kills_the_group()
    test_status_reaps_stale_managed_entry()
    print("\nAll stop-service smoke tests passed.")
