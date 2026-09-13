# Improvement Spec — projects_landing
**Date:** 2026-09-11

A full-stack app that scans the top-level folders of `/home/john/fable5`, summarizes each,
computes a health score, groups by rules, tracks milestones, searches READMEs, and reports
git status. FastAPI backend + React/Vite frontend. Nine Python files, 11 test files, one CI
workflow, five critique specs.

This is the workspace's own dashboard, which makes its accuracy unusually important.

## 1. Stop hardcoding `/home/john/fable5`

**Problem.** The README states the backend scans `/home/john/fable5` and the run instructions
use absolute paths into it. The app is therefore unrunnable by anyone else, unmovable, and
untestable against a fixture directory — which is likely why the health-score and grouping
tests exist but the scanner itself is hard to cover.

**Do.**
- Take the root from `PROJECTS_ROOT` (env) or `scan_config.json`, defaulting to the parent of
  the repo; refuse to start with a clear message if it doesn't exist.
- Add a fixture workspace under `backend/tests/fixtures/workspace/` with a handful of fake
  projects, and point the scanner at it in tests.
- Update the README's run instructions to be path-independent.

**Done when.** `PROJECTS_ROOT=/tmp/fixture uvicorn main:app` scans the fixture.

## 2. Make the scan incremental and cached

**Problem.** The workspace it scans contains ~50 projects, hundreds of thousands of files, a
3 GB tarball, and multiple `node_modules` trees. A synchronous walk-and-summarize per request
is slow enough to make the page feel broken, and it gets worse every month.

**Do.**
- Cache scan results in SQLite keyed by directory with an mtime-based staleness check; refresh
  in the background and serve the cached view immediately with an "as of" timestamp.
- Skip `node_modules/`, `.venv/`, `dist/`, `__pycache__`, `.git/objects`, and anything over a
  size threshold — and make the skip list configurable in `scan_config.json`.
- Add a manual "rescan" control and a per-project rescan.

**Done when.** The landing page renders in under a second on a cold load and a full rescan is
an explicit, visible action.

## 3. Show what the workspace actually needs: risk, not just health

**Problem.** A "health score" is a single opaque number. The genuinely useful facts about this
workspace are specific and actionable, and the app already touches most of the data needed to
surface them.

**Do.**
- Add explicit flags per project: no git repo, uncommitted changes, unpushed commits, `.env`
  present in the tree, no README, no tests, no CI, last commit older than N months, and any
  file over 100 MB.
- Show them as a sortable table, not folded into a score — "which projects have a `.env`
  committed" is a question this app can answer today and it's worth more than a number.
- Keep the health score, but show its components on hover.

**Done when.** The dashboard answers "what needs attention" with named, actionable flags.

## 4. Treat README content as untrusted

**Problem.** The backend reads and summarizes README files from ~50 projects and renders them
in a browser. Several of those projects are agent/security experiments containing deliberately
adversarial text. Rendering that as HTML, or feeding it to an LLM summarizer without framing,
is a stored-XSS and prompt-injection surface in your own dashboard.

**Do.**
- Render READMEs as escaped text or through a sanitizing Markdown renderer with HTML disabled;
  never `dangerouslySetInnerHTML` on scanned content.
- If summaries are LLM-generated, delimit the input explicitly as data and cap its length;
  treat the scanned text as hostile.
- Add a test with a README containing a `<script>` tag and an instruction-shaped string.

**Done when.** A malicious README in a scanned project can't execute or steer anything.

## 5. Consolidate five critique specs and finish the milestones feature

**Problem.** `CRITIQUE_SPEC.md` through `_5`, `IMPROVEMENTS.md`, `POWERPOINT_SPEC.md`,
`build_deck.py`, plus a stray `backend/_t.py`. Five rounds of critique on a nine-file backend,
with `test_milestones.py` and `test_stop_service.py` hinting at features whose state isn't
documented anywhere.

**Do.**
- Triage all five critique specs and `IMPROVEMENTS.md` into one `ROADMAP.md` and one
  `CHANGELOG.md`; delete the originals.
- Delete `backend/_t.py`; move deck files under `deck/`.
- Document the milestones and stop-service features in the README, or remove them if they're
  half-built — the dashboard shouldn't have undocumented features while it grades other
  projects on documentation.

**Done when.** The root is README, ROADMAP, CHANGELOG, backend, frontend, scripts, deck.
