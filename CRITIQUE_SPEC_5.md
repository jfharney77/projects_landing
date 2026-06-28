# Critique & Spec 5

## Criticism

**`stop-service` signals a process-group id stored in an in-memory dict, guarded only by a liveness check that cannot tell whether the pgid still belongs to the service that was launched — so after the dashboard restarts (orphaning every tracked service) or after the OS recycles a pgid, the endpoint can either fail to stop a running server or `SIGTERM` an unrelated process group.**

Launched services are tracked in process memory and stopped by raw pgid (`main.py:1189-1232`):

```python
pgid = _LAUNCHED_SERVICES.get((project_path, service))
if pgid is None:
    return ServiceStatus(..., status="not_found",
        message="Not started from this dashboard — stop it where you launched it.", ...)
_LAUNCHED_SERVICES.pop((project_path, service), None)
if not _pgid_alive(pgid):
    return ServiceStatus(..., status="stopped", message="... was already stopped.")
try:
    os.killpg(pgid, signal.SIGTERM)
```

Two failure modes follow from tracking a bare pgid in volatile memory:

**1. Dashboard restart orphans every service.** `_LAUNCHED_SERVICES` lives only in the FastAPI process. The dashboard's own `run-service` launches real dev servers (uvicorn/vite) that keep running independently. If the dashboard is restarted — routine during development, and this is a tool *for* managing many projects — every previously launched service is now untracked: `stop-service` returns `not_found` ("stop it where you launched it"), even though the dashboard is exactly where they were launched. The user is left to hunt down PIDs by hand, and the orphans keep holding their ports, which then makes future `run-service` calls for those ports fail.

**2. pgid recycling can kill the wrong process group.** `_pgid_alive(pgid)` only checks that *some* process group with that id exists — not that it's the one originally launched. PIDs/PGIDs are recycled by the kernel. On a long-lived dashboard, a recorded service can exit, its pgid can be reused by an unrelated process group, and a later `stop-service` call then passes the liveness check and `os.killpg(pgid, SIGTERM)`s that innocent process group. There's also a TOCTOU window between `_pgid_alive` and `killpg`. For a tool that launches and stops many services across a workspace, signaling a stale-but-recycled pgid is a real "kills the wrong thing" hazard.

The root issue is that the identity of a launched service is reduced to an integer with no corroborating evidence (start time, command, cwd) and no durability across restarts, so the stop path can't distinguish "my service," "a different service that reused the id," and "a service I forgot about after restarting."

---

## Spec

### Goal

`stop-service` should reliably stop the service it launched, survive a dashboard restart, and never signal a process group it didn't start.

### Approach

Persist a launch registry to disk and verify process identity before signaling. Store enough to (a) re-discover services after a restart and (b) confirm a pgid still corresponds to the launched command before killing it.

### Specific Changes

**1. Durable launch registry.** Replace the in-memory `_LAUNCHED_SERVICES` with a small on-disk record (e.g. `~/.projects_landing/services.json` or per-project files) capturing `{project_path, service, pgid, pid, port, command, cwd, started_at}` written at launch and removed on stop. Load it at startup so a restarted dashboard still knows what it launched.

**2. Identity verification before signaling.** Before `killpg`, confirm the target still matches what was launched: check the leader pid's start time and/or `/proc/<pid>/cmdline` (or `cwd`) against the recorded `command`/`cwd`/`started_at`. If they don't match, treat it as already-gone (pgid recycled) and do **not** signal — return `stopped`/`not_found` instead of killing a stranger.

**3. Port cross-check.** Use the recorded `port` to confirm the service is the one bound there (e.g. the listening pid on that port is within the recorded process group) before stopping, so a restart can re-attach to orphans by port even if the pgid is stale.

**4. Graceful escalation.** Keep `SIGTERM`, then verify exit within a timeout and escalate to `SIGKILL` only against a still-verified-matching process group.

### Acceptance Criteria

1. Launch a service via the dashboard, restart the dashboard, then call `stop-service` — it still stops the service (re-discovered from the durable registry / port), rather than returning `not_found`.
2. A recorded pgid whose original process has exited and whose id now belongs to a different command is **not** signaled (identity check fails) — verified by a test that fakes a recycled pgid and asserts no `killpg` is issued.
3. Stopping a genuinely-running launched service still works and frees its port.
4. The registry file is updated on launch and stop, and a stale entry for a dead service is reconciled on startup.
5. Path validation behavior is unchanged (the existing `ROOT_DIR` containment check stays).
