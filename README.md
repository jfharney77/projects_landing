# Projects Landing

Dashboard for a workspace folder full of projects (by default, the folder that contains
this repo). It lists every top-level project, flags what needs attention (no git, committed
`.env`, unpushed work, missing README/tests/CI, stale or huge files), and adds search,
grouping, goals and quick-start controls on top.

## Repo layout

- `backend/`: FastAPI service (`main.py`) plus the SQLite scan cache (`scan_cache.py`),
  `scan_config.json`, and tests (`test_*.py`, fixture workspace in `tests/fixtures/`).
- `frontend/`: React + Vite single-page UI (`src/App.jsx`).
- `scripts/`: start/stop helpers for both services.
- `deck/`: slide deck spec, generator (`python deck/build_deck.py`) and the built `.pptx`.
- `ROADMAP.md`: open work, triaged. `CHANGELOG.md`: what has shipped.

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

## Features

- **Needs Attention table**: sortable risk flags per project (see below).
- **Project cards**: summary (from the README), git badges, health badges and score, size /
  file count / last change, tech tags, and actions (Repo, README, Open App, Compare, Rescan,
  Notes, Goals).
- **Search and filters**: name/summary filter plus README content search (all terms must
  match), repo and stack filters, sort by newest / oldest / name / health, saved in the browser.
- **Grouping**: by folder (`mockups/`, `tutorials/` expand into child cards) or by custom rules
  (tech tag, name, path, regex) stored in `backend/grouping_rules.json`.
- **Panels**: freshness heatmap and age-vs-activity scatter, stack overlap matrix,
  cross-project dependency graph, milestone roll-up.
- **Pages**: `#activity` (recent file changes, live), `#compare` (two projects side by side),
  `#runs` (`last_second_usage` run history).
- **Export**: dashboard snapshot as Markdown or JSON. Keyboard shortcuts (`?` lists them).
- **Per-project notes**: free text kept in the browser's localStorage only.
- **Workspace notes**: if the workspace root has `SUMMARY.md` / `FRONT_END.md` with a
  `## <project>` section, the card gets a Notes reader for it.

### Milestones (goals)

Each card has a **Goals** button: add goals with an optional `YYYY-MM-DD` due date, tick them
off, delete them. The button shows `done/total` and a ⚠ with an overdue style when a goal is past due; the
**Milestone Tracker** panel rolls up progress across projects (it loads when opened and does
not live-refresh; see ROADMAP). Goals are stored in `backend/milestones.json` (git-ignored,
written atomically under a lock).

API: `GET /api/milestones[?project_path=]`, `GET /api/milestones/progress`,
`POST /api/milestones`, `PATCH /api/milestones/{id}` (title, due_date, done),
`DELETE /api/milestones/{id}`. Tests: `backend/test_milestones.py`.

### Quick-start and stop-service

Cards for Python/FastAPI and Node/React projects get **Backend** / **Frontend** buttons. Start
runs the project's `scripts/run_<service>.sh` (or `run_<service>.sh` / `start.sh`), falling
back to creating a venv + `uvicorn main:app` in `backend/` or `npm install` + `npm run dev` in
`frontend/`. The button polls the project's known port (from `BACKEND_PORTS` /
`FRONTEND_PORTS` in `main.py`) to show whether it is running.

**Stop** appears only for services this dashboard started: it sends `SIGTERM` to the process
group recorded at launch. Services started elsewhere are left alone. Limits, tracked in
ROADMAP item 1: the registry is in memory, so after a backend restart Stop no longer knows
earlier launches, and the pgid is not re-verified before signalling.

API: `POST /api/run-service`, `GET /api/service-status`, `POST /api/stop-service` (query
params `project_path`, `service=backend|frontend`). Tests: `backend/test_stop_service.py`.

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

## Tests

```bash
cd backend
.venv/bin/pip install pytest   # not in requirements.txt
.venv/bin/python -m pytest -q
cd ../frontend && npm run build
```

The backend tests never scan the real workspace: they copy `backend/tests/fixtures/workspace`
to a temp dir and use a temp scan cache. The risk-flag tests need `git` on `PATH`.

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
- `GET /api/activity`: recent file changes across projects
- `GET /api/dep-graph`: cross-project reference graph
- `GET /api/last-second-runs`: `last_second_usage` run summaries
- `GET /api/workspace-docs`, `GET /api/workspace-docs/{project}`: SUMMARY.md / FRONT_END.md sections
- `GET|POST /api/milestones`, `GET /api/milestones/progress`, `PATCH|DELETE /api/milestones/{id}`: goals
- `GET|POST /api/grouping-rules`, `PATCH|DELETE /api/grouping-rules/{id}`, `PUT /api/grouping-rules/reorder`: custom groups
- `POST /api/generate-readme`, `POST /api/save-readme`: draft a README with Claude (needs `ANTHROPIC_API_KEY`) and save it; no UI yet

CORS allows the Vite dev origins (`localhost`/`127.0.0.1` on 5173 and 5177); set
`CORS_ORIGINS` (comma-separated) to add others.
