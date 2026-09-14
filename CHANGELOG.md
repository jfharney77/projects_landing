# Changelog

What changed in Projects Landing, newest first. This file replaces the per-session log in
`IMPROVEMENTS.md` and the done parts of `CRITIQUE_SPEC.md` through `CRITIQUE_SPEC_5.md`;
open work from those files lives in `ROADMAP.md`. Dates come from the git history.

## 2026-09-13 — Improvement spec (2026-09-11)

### Added
- **Configurable projects root.** `PROJECTS_ROOT`, then `"projects_root"` in
  `backend/scan_config.json`, then the parent of the repo. The backend refuses to start if
  the directory is missing. `SCAN_CONFIG_FILE` swaps the config file.
- **Fixture workspace** in `backend/tests/fixtures/workspace/` (fake projects, including one
  with a fake `.env` and one with a hostile README) and scanner tests against it.
- **Incremental scan cache.** Per-directory results in SQLite (`backend/.scan_cache.sqlite3`)
  with an mtime fingerprint; `/api/projects` never blocks on a scan; a background worker
  rescans only changed directories. New `GET /api/scan-status`,
  `POST /api/projects/rescan`, `POST /api/projects/rescan/{path}`. Header shows "Scan as of…"
  with progress, a **Rescan all** button, and a **Rescan** action per card.
- **Configurable walk limits:** `scan_skip_dirs` (default `node_modules`, `.venv`, `venv`,
  `dist`, `__pycache__`, `.git/objects`), `max_read_bytes`, `fingerprint_depth`.
- **Needs Attention table.** Sortable per-project risk flags: no git, uncommitted changes,
  unpushed commits / no upstream, `.env` present or committed, no README, no tests, no CI,
  last commit older than `stale_commit_months`, files over `large_file_bytes` (100 MB).
- Health score components on hover (table cell tooltip and card ring).

### Changed
- `/api/projects/health` is served from the scan cache.
- Project size and file count exclude `scan_skip_dirs` (the card tooltip lists what was skipped).
- Git calls run with `GIT_OPTIONAL_LOCKS=0`, so a scan never rewrites another repo's index.
- `POST /api/projects/refresh` now starts a background full rescan instead of a blocking rebuild.
- Deck files moved to `deck/` (`build_deck.py` writes next to itself).

### Security
- README summaries, run summaries and search snippets are stripped of markup and control
  characters and length-capped on the backend.
- `/api/readme/...` is served as `text/plain` with `nosniff` and a `sandbox` CSP.
- README-drafting prompts fence scanned content in `<untrusted_project_data>` blocks the
  content cannot close, mark it as data in the system prompt, and cap its size.

### Fixed
- **Milestone and grouping-rule edits were broken in the browser since 2026-06-28.** The
  CORS allowlist only permitted `GET`/`POST`, so preflights for `PATCH`/`PUT`/`DELETE`
  failed: toggling or deleting a goal and editing, reordering or deleting a grouping rule
  did nothing. `test_cors.py` now checks every API method is allowed.

### Removed
- Unused `CodeownersRule` / `ProjectOwnership` / `AssignMaintainersRequest` models, left over
  from the 2026-06-21 "project ownership matrix" commit that never gained endpoints or UI.

### Previously uncommitted work (committed as-is on 2026-09-13)
- **Workspace notes reader:** `GET /api/workspace-docs` and `/api/workspace-docs/{project}`
  parse per-project sections of `SUMMARY.md` / `FRONT_END.md` at the workspace root; cards
  with a section get a **Notes** button opening a tabbed reader.

## 2026-07-03
- GitLab CI pipeline: build the frontend, import-check the backend, deploy both to Railway
  (project token auth via `RAILWAY_TOKEN`).

## 2026-06-29 – 2026-07-01
- Stop-service: reap exited child processes before the liveness check, so a killed service
  no longer looks alive as a zombie (three stop-service tests had been failing).
- Test isolation: `conftest.py` restores `ROOT_DIR`, cwd and the launch registry between tests.

## 2026-06-28 — Critique specs 1–4
- **Critique 1:** in-memory `/api/projects` cache with `PROJECTS_CACHE_TTL` and
  `POST /api/projects/refresh`; health score reuses the last-commit time instead of running
  `git log` twice; first-commit lookup uses `--max-count=1`. (The cache itself was replaced by
  the SQLite scan cache on 2026-09-13.)
- **Critique 2:** service launch no longer interpolates paths into `bash -c` (uses `cwd=`);
  CORS restricted to local dev origins (`CORS_ORIGINS` override), credentials off; all
  service endpoints validate paths through `_resolve_project_dir`.
- **Critique 3:** `threading.Lock` around the read-modify-write cycles of `milestones.json`
  and `grouping_rules.json`, with concurrency tests.
- **Critique 4:** goal counts on cards come from one `/api/milestones/progress` request; a
  card's goal list loads only when its panel opens.

## 2026-06-25
- Slide deck (`deck/POWERPOINT_SPEC.md`, `deck/build_deck.py`, `deck/projects_landing_deck.pptx`).

## 2026-06-21 – 2026-06-22 — Feature build-out
- Persisted sort/filter/search settings with a reset control; `/` focuses search.
- Skeleton card placeholders, card entry animations, contextual empty and error states.
- Resource usage on cards (disk size, file count, staleness).
- Project comparison view (`#compare`).
- Per-project notes panel (browser-local).
- Keyboard shortcut palette and footer help card.
- Export dashboard snapshot (Markdown / JSON).
- Configurable scan/ignore list (`scan_config.json`, `GET /api/scan-config`).
- **Milestone tracker:** per-project goals with due dates, done/overdue counts, and a
  dashboard-wide roll-up panel.
- Repo freshness heatmap, later with an age-vs-activity scatter view.
- README content search with multi-term AND matching and highlighted snippets.
- Custom grouping rules (tag, name, path, regex) with priority order, included in exports.
- Stack overlap matrix (by tag and by project).
- `git status` dirty indicator and one-click copy path.
- Weighted health score ring (commit recency, clean tree, README, service port) and a
  Health sort.
- Categorised health badges (README, deps, git) with stub-README, empty-requirements and
  unpushed-commit checks.
- **Quick-start buttons:** run a project's backend/frontend, live port status, and **Stop**
  for services the dashboard launched.
- Dependency graph of cross-project references, with edge hover, degree badges and Compare links.
- Activity feed of recent file changes (`#activity`), with live polling.
- `last_second_usage` run browser (`#runs`).
- AI README drafting for projects without one (`POST /api/generate-readme`,
  `POST /api/save-readme`). API only: no frontend control calls these endpoints.
