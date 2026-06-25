# Critique & Spec

## Criticism

**`GET /api/projects` is an unbounded, synchronous, sequential scan with no caching — every page load is O(N × 5+) blocking I/O operations.**

Every call to `list_projects()` (the main endpoint the frontend loads on startup) calls `build_project()` once per indexed project, each of which synchronously executes:

| Call | Cost |
|---|---|
| `compute_disk_usage()` (line 2019) | Full recursive tree walk including `.git`, `node_modules`, etc. |
| `check_git_dirty()` (line 2022) | Subprocess: `git status --porcelain` |
| `git_last_commit_epoch()` (line 2023) | Subprocess: `git log -1 --format=%ct` |
| `git_first_commit_epoch()` (line 2024) | Subprocess: `git log --reverse --format=%ct` — reads **entire git history** |
| `compute_health_score()` (line 2025) → `git_last_commit_epoch()` (line 1951) | **Duplicate** subprocess: `git log -1` again, immediately after line 2023 |
| `_port_is_in_use()` inside `compute_health_score()` | TCP connect per known port |

With N=15 projects this is 75+ subprocess/IO calls, all sequential and blocking in a single-threaded FastAPI process. Projects in `EXPANDABLE_DIRS` double-count because `build_project()` is called for the parent and then again for each child (line 2060). There is no server-side caching of any kind — every browser refresh or frontend hot-reload triggers the full re-scan.

The result is observable: on a moderately sized workspace the `/api/projects` response takes several seconds, making the dashboard's initial load feel sluggish and rendering the activity-feed auto-refresh a repeated penalty rather than a lightweight update.

The `git_first_commit_epoch()` duplication is particularly bad: `git log --reverse --format=%ct` with no `-1` limit streams the *entire commit history* just to get the first line, so old repos with thousands of commits pay a proportional I/O tax.

---

## Spec

### Goal

Reduce `GET /api/projects` response time to under 300 ms on a warm cache for a 15-project workspace, and eliminate the duplicate git subprocess call per project.

### Approach

**1. Server-side in-memory response cache with a configurable TTL**

Add a module-level `_projects_cache: dict` that stores:
```python
{
    "data": list[ProjectSummary],  # last successful result
    "built_at": float,             # time.monotonic() timestamp
}
```

In `list_projects()`, check the cache first. If the cache is younger than `PROJECTS_CACHE_TTL_SECONDS` (default: 30 s), return the cached value immediately. If stale or missing, rebuild, store, and return.

Expose a `POST /api/projects/refresh` endpoint that clears the cache and triggers an immediate rebuild, so a user (or a frontend button) can request fresh data when they know something changed (e.g., after saving a README or committing).

Make the TTL configurable via the `PROJECTS_CACHE_TTL` environment variable (integer seconds, default 30).

**2. Fix the duplicate `git_last_commit_epoch` call**

`compute_health_score()` (line 1935) re-derives `last_commit` by calling `git_last_commit_epoch(project_dir)` internally (line 1951), even though `build_project()` already called it (line 2023). Change the signature to accept the epoch as an optional parameter:

```python
def compute_health_score(
    project_dir: Path,
    *,
    has_readme: bool,
    git_dirty: bool,
    has_git: bool,
    last_commit_epoch: float | None = None,  # ← pass in the already-computed value
) -> tuple[int, list[HealthSignal]]:
```

Use the passed value directly and skip the redundant subprocess call. This halves the git subprocesses per project.

**3. Fix `git_first_commit_epoch` streaming the whole history**

Change the subprocess call to `git log --reverse --format=%ct --max-count=1` — this stops git after the first (oldest) commit instead of streaming all commits and discarding all but the first line.

**4. Cache invalidation triggers**

Clear `_projects_cache` on any write that changes project state:
- `POST /api/save-readme` → clear cache after writing the file
- `POST /api/run-service` / `POST /api/stop-service` → clear cache (port-reachability signal changes)
- `POST /api/generate-readme` is a read-only draft; only clear on save

### Specific changes

| File | Change |
|---|---|
| `backend/main.py` | Add `_projects_cache` dict and `PROJECTS_CACHE_TTL_SECONDS` constant |
| `backend/main.py` | Wrap `list_projects()` body with cache check/store logic |
| `backend/main.py` | Add `POST /api/projects/refresh` endpoint that clears the cache |
| `backend/main.py` | Add `last_commit_epoch` param to `compute_health_score()`; remove its internal `git_last_commit_epoch()` call |
| `backend/main.py` | Pass `last_commit_epoch=last_commit_epoch` from `build_project()` to `compute_health_score()` |
| `backend/main.py` | Add `--max-count=1` to the `git log --reverse` command in `git_first_commit_epoch()` |
| `backend/main.py` | Call `_invalidate_projects_cache()` at the end of `save_readme()` |
| `frontend/src/App.jsx` | Add a "Refresh" button (or auto-call on README save) that hits `POST /api/projects/refresh` then re-fetches `/api/projects` |

### Acceptance criteria

1. A second call to `GET /api/projects` within 30 s returns in under 50 ms (verified by response time in browser DevTools Network tab).
2. After `POST /api/projects/refresh`, the next `GET /api/projects` reflects the current on-disk state (e.g., a just-written README is reflected).
3. `git_last_commit_epoch()` is called exactly once per project per full scan (confirmed by adding a temporary `print` or checking with `strace`).
4. `git log --reverse` for `git_first_commit_epoch()` terminates after reading one commit regardless of repo history depth.
5. The TTL is configurable: `PROJECTS_CACHE_TTL=5 uvicorn main:app --reload` causes the cache to expire after 5 seconds.
