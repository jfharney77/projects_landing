# Roadmap

Open work for Projects Landing, most important first. Triaged on 2026-09-13 from
`CRITIQUE_SPEC.md` through `CRITIQUE_SPEC_5.md`, the "follow-ups" notes in `IMPROVEMENTS.md`,
and what turned up while implementing `IMPROVEMENT_SPEC_2026-09-11.md`. Finished work is in
`CHANGELOG.md`.

Triage of the old specs:

| Source | Status |
| --- | --- |
| CRITIQUE_SPEC.md (projects cache, git call dedupe) | Done 2026-06-28; cache replaced by the SQLite scan cache 2026-09-13 |
| CRITIQUE_SPEC_2.md (shell injection, CORS, path validation) | Done 2026-06-28; its method allowlist broke PATCH/PUT/DELETE, fixed 2026-09-13 |
| CRITIQUE_SPEC_3.md (milestone / grouping-rule write locks) | Done 2026-06-28 |
| CRITIQUE_SPEC_4.md (milestone N+1 fetch) | Done 2026-06-28 |
| CRITIQUE_SPEC_5.md (durable, verified stop-service) | **Open**: item 1 below |
| IMPROVEMENTS.md follow-ups | Open ones folded in below; "could not run tests/build" notes are obsolete (the suite and build now run) |

## 1. Make stop-service durable and safe against pgid reuse (CRITIQUE_SPEC_5)

Launched services are tracked by bare process-group id in memory. A dashboard restart
forgets every service it started (Stop then says "not started from this dashboard"), and a
recycled pgid would pass the liveness check and get `SIGTERM`.

- Persist `{project_path, service, pgid, pid, port, command, cwd, started_at}` on launch;
  reconcile on startup.
- Before signalling, verify the leader's start time and `/proc/<pid>/cmdline` or cwd match
  the record; if not, report it gone and send nothing.
- Cross-check the recorded port; `SIGTERM`, wait, then `SIGKILL` only a still-verified group.

Done when: a service survives a dashboard restart and can still be stopped, and a test with
a faked recycled pgid asserts no `killpg` call.

## 2. Pin the projects root in deployment

The GitLab pipeline deploys the backend to Railway. Without `PROJECTS_ROOT` the backend now
scans the parent of its checkout, which inside a container may be `/`. Set `PROJECTS_ROOT`
in the Railway service (or decide the hosted backend should not scan at all), and reconcile
the two deployment stories (`.gitlab-ci.yml` to Railway vs `GITHUB_DEPLOYMENT.md` to Pages/GHCR).

## 3. Run the test suite in CI

`validate-backend` only imports `main`. Add `pip install pytest` and `python -m pytest -q`
(the `python:3.12-slim` image needs `git` installed for the risk-flag tests). Add a dev
requirements file so pytest is not an unlisted dependency.

## 4. Scan cache follow-ups

- A directory whose scan raises stays a placeholder and is retried every stale check; record
  the error in the cache and show it on the card instead.
- The fingerprint looks `fingerprint_depth` (3) levels deep. Deeper edits that don't touch
  git wait for a manual rescan; a filesystem watcher (inotify/watchdog) would close that gap.
- The large-file flag cannot see files inside `scan_skip_dirs`, including big blobs in
  `.git/objects`. A `git count-objects -vH` or `git rev-list --objects` check would catch
  committed large files.

## 5. Move workspace-specific constants into config

`BACKEND_PORTS`, `FRONTEND_PORTS`, `APP_URL_HINTS`, `PROJECT_KEYWORDS`, `SPECIAL_SUMMARIES`
and `EXPANDABLE_DIRS` in `backend/main.py` name projects of one particular workspace. Now
that the root is configurable, they belong in `scan_config.json` (or per-project metadata)
so another workspace gets correct ports and groups.

## 6. Smaller product follow-ups

- The Milestone Tracker roll-up panel loads once and does not refresh when goals change in
  a card (the card counts do). Refetch on mutation or on panel focus.
- README search: no OR, quoted phrases or fuzzy matching. It still reads READMEs per request;
  it could use the scan cache.
- Freshness scatter: projects without git history are left out, and linear axes pile old
  projects at the edge (a log scale would spread them).
- `POST /api/generate-readme` / `save-readme` have no frontend control. Add a
  review-then-save dialog for projects flagged "No README", or drop the endpoints.
- The deck (`deck/`) describes the June dashboard (about 20 folders, cards only). Refresh it
  for the scan cache and Needs Attention table if it is still used.

## 7. Frontend maintainability

`frontend/src/App.jsx` is one file of about 4,300 lines with no tests. Split it by panel
(risk table, heatmap, dependency graph, milestones, compare, activity) and add component
tests for the scan-status polling and the risk table sort.
