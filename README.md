# Projects Landing

Dashboard that lists the top-level project directories of a workspace folder (by default,
the folder that contains this repo).

## Quick Directory Summary

This directory contains a small full-stack app:

- `backend/`: FastAPI API that scans the top-level folders of the projects root (see below), generates a summary for each project, and reports whether each project has its own git repo.
- `frontend/`: React + Vite UI that calls the backend and renders project cards.
- `README.md`: setup, run instructions, and API notes.

## Structure

- `backend/`: FastAPI service exposing project metadata.
- `frontend/`: React + Vite UI for browsing project summaries.

## Projects root

The backend scans one directory, chosen in this order:

1. `PROJECTS_ROOT` environment variable
2. `"projects_root"` in `backend/scan_config.json` (relative paths resolve against that file)
3. the parent of this repo (the folder that contains `projects_landing/`)

The backend refuses to start, with a message naming the source, if that directory does not
exist. `GET /api/scan-config` reports the active root. To try it against the bundled fixture
workspace:

```bash
cd backend
PROJECTS_ROOT="$PWD/tests/fixtures/workspace" uvicorn main:app --port 8000
```

## How To Run

Use two terminals: one for backend, one for frontend. Commands are relative to the repo root.

### 1) Run backend (FastAPI)

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

Backend URL: `http://localhost:8000`

### 2) Run frontend (React + Vite)

```bash
cd frontend
npm install
npm run dev
```

Frontend URL is printed by Vite (usually `http://localhost:5177`).

### 3) Open the app

Open the frontend URL in your browser. The UI will request project data from:

- `GET http://localhost:8000/api/projects`

If your backend runs elsewhere, set `VITE_API_BASE` before starting frontend:

```bash
export VITE_API_BASE="http://localhost:8000"
npm run dev
```

## What You Should See

- A dashboard with all top-level folders in the projects root.
- A summary for each project.
- A git status badge (`Git Repo` or `No Repo`).
- Special summary behavior for `last_second_usage` describing its cron-style token-expiry idea execution purpose.

## Scripts

Scripts are in `scripts/`.

Linux/macOS (bash):

- `./scripts/run_backend.sh`: run backend only
- `./scripts/run_frontend.sh`: run frontend only
- `./scripts/run_both.sh`: start backend and frontend in background and write logs/pids in `scripts/.pids/`
- `./scripts/stop_both.sh`: stop both using pid files and by killing processes on ports 8000 and 5177

Windows (batch):

- `scripts\\run_backend.bat`: run backend only
- `scripts\\run_frontend.bat`: run frontend only
- `scripts\\run_both.bat`: start backend and frontend in separate command windows
- `scripts\\stop_both.bat`: stop processes listening on ports 8000 and 5177

## Scan / ignore config

Which top-level folders the dashboard indexes is controlled by
`backend/scan_config.json` — edit that file (no code change needed) to keep junk
folders out of the project list:

- `include`: allowlist of folder names. If non-empty, **only** these are indexed.
- `ignore`: exact folder names to skip (e.g. `node_modules`, `dist`).
- `ignore_globs`: fnmatch patterns to skip (e.g. `*-archive`, `tmp`).
- `walk_skip_dirs`: extra folder names pruned during deep tree walks
  (activity feed, file tree, README manifest collection).

Hidden dirs (starting with `.`) and this app's own checkout are always
skipped regardless of config. Set `SCAN_CONFIG_FILE` to use a different config file. A missing or malformed file falls back to safe
defaults. `GET /api/scan-config` returns the active config (re-read on each call).

## Scan cache

Scanning every project (tree walk plus several `git` calls each) is too slow to do per page
load, so results live in a SQLite cache (`backend/.scan_cache.sqlite3`, override with
`SCAN_CACHE_DB`), one row per directory with an mtime fingerprint:

- `GET /api/projects` always answers from the cache. Directories never scanned appear as
  quick placeholders (`scan_pending: true`, no health score) until the background worker
  reaches them.
- Each read asks the worker (at most every `PROJECTS_CACHE_TTL` seconds, default 30) to
  compare fingerprints and rescan only directories that changed. The fingerprint looks
  `fingerprint_depth` levels deep plus git's HEAD/index/refs; deeper edits need a rescan.
- **Rescan all** in the header starts a forced background rescan with visible progress;
  **Rescan** on a card rescans that one project immediately.
- The header shows how old the view is ("Scan as of 5m ago") and what the scanner is doing.

`scan_skip_dirs` (default `node_modules`, `.venv`, `venv`, `dist`, `__pycache__`,
`.git/objects`) are not walked, so project sizes exclude them; `max_read_bytes` caps
how much of any file is read.

## Needs Attention

The first panel on the dashboard is a sortable table of named risk flags per project,
computed by the full scan (so placeholders show as "scanning"):

| Flag | Raised when | Severity |
| --- | --- | --- |
| Git | the project is not a git repo | high |
| Uncommitted | `git status --porcelain` is non-empty | medium |
| Unpushed | commits ahead of upstream, or no upstream at all | medium |
| .env | a `.env` / `.env.*` file exists (high if committed to git; `.env.example` etc. ignored) | medium / high |
| README | no README at the project root | medium |
| Tests | no `tests/` dir or `test_*.py`, `*.test.js`, `*.spec.ts`, … file | low |
| CI | no `.github/workflows/*.yml`, `.gitlab-ci.yml`, or other CI config | low |
| Last commit | last commit older than `stale_commit_months` (default 6) | low |
| Large files | any file of `large_file_bytes` (default 100 MB) or more | medium |

Hover a cell for the detail (e.g. which `.env` files are committed). Flags are re-derived on
every read from cached facts, so threshold changes need no rescan. The health score is still
shown; hover it (in the table or on a card) to see its weighted components.

## Scanned content is untrusted

Several workspace projects are agent/security experiments whose READMEs contain deliberately
adversarial text, so everything read out of scanned files is treated as hostile:

- Card summaries, run summaries, and README search snippets are stripped of markup (script,
  style, iframe blocks and all tags), control/bidi characters, and capped in length on the
  backend. The frontend renders them as React text only; a test fails if `dangerouslySetInnerHTML`,
  `innerHTML`, `eval` or similar appears in `frontend/src`.
- `GET /api/readme/...` (the card's README link) serves `text/plain` with `nosniff` and a
  `sandbox` Content-Security-Policy, so the browser neither renders nor runs it.
- `POST /api/generate-readme` fences the file tree and manifests in `<untrusted_project_data>`
  blocks the content cannot close, tells the model that text inside is data rather than
  instructions, and caps the data size. The draft is returned for review, never auto-saved.
- `backend/test_untrusted_readme.py` runs all of this against `tests/fixtures/workspace/evil_readme`,
  whose README holds a `<script>` tag and an instruction-shaped string.

## API

- `GET /api/health`: service health
- `GET /api/scan-config`: active scan/ignore configuration
- `GET /api/projects`: list of top-level folders with summary and git repo flag (served from the scan cache)
- `GET /api/projects/health`: categorised README / deps / git issues per project (from the scan cache)
- `GET /api/scan-status`: cache freshness ("as of"), placeholder count, worker and full-rescan progress
- `POST /api/projects/rescan`: start a full background rescan
- `POST /api/projects/rescan/{project_path}`: rescan one project now and return it
- `GET /api/readme/{project_path}`: raw README content for a project
- `GET /api/search-readmes?q=…`: search README *content* across all projects (returns per-project match count + first-line snippet)
- `POST /api/run-service?project_path=…&service=backend|frontend`: launch a project's dev service (quick-start buttons)
- `GET /api/service-status?project_path=…&service=…`: live status of a service (running / configured port / whether this dashboard manages it)
- `POST /api/stop-service?project_path=…&service=…`: stop a service this dashboard previously launched
