# Deferred actions

`IMPROVEMENT_SPEC_2026-09-11.md` asks for some deletions that were not carried out, because
this pass was run as "stage, don't destroy": nothing that existed before it was deleted or
untracked. Everything the spec needed is staged: `ROADMAP.md` and `CHANGELOG.md` replace the
old specs, and the deck lives in `deck/`. Review each item below, then run its commands from
the repo root. Each removal is one commit, so it can be undone with `git revert`.

After items 1–4 the root holds README, ROADMAP, CHANGELOG, backend, frontend, scripts and
deck (plus dotfiles), which is the spec's "Done when" for improvement 5. Remove this file
when you're done.

## 1. Remove the five critique specs and IMPROVEMENTS.md

- **What:** `CRITIQUE_SPEC.md`, `CRITIQUE_SPEC_2.md` … `CRITIQUE_SPEC_5.md`, `IMPROVEMENTS.md`.
- **Why:** spec item 5 says to triage them into one roadmap and one changelog and delete the
  originals. The triage is done: the table at the top of `ROADMAP.md` gives each spec's status,
  and `CHANGELOG.md` covers the `IMPROVEMENTS.md` log.
- **Check first:**
  - Read `ROADMAP.md` item 1: it is the only open critique (CRITIQUE_SPEC_5). Anything else
    from those files you still want should be copied over first.
  - The backend reads the **workspace-level** `../IMPROVEMENTS.md` (per-project improvement
    ideas on cards), not this repo's file. Deleting this one does not change the cards, but
    don't delete the workspace-level file by mistake.
  - `grep -rn "CRITIQUE_SPEC\|IMPROVEMENTS.md" backend frontend/src scripts` should only show
    comments in `backend/main.py` (the lock comments name CRITIQUE_SPEC_3) and the
    workspace-level `IMPROVEMENTS_FILE` constant.
- **Commands:**
  ```bash
  git rm CRITIQUE_SPEC.md CRITIQUE_SPEC_2.md CRITIQUE_SPEC_3.md CRITIQUE_SPEC_4.md CRITIQUE_SPEC_5.md IMPROVEMENTS.md
  sed -i 's/See CRITIQUE_SPEC_3.md./See CHANGELOG.md (2026-06-28)./' backend/main.py
  git commit -m "Remove critique specs and IMPROVEMENTS.md (moved to ROADMAP/CHANGELOG)"
  ```

## 2. Delete the stray `backend/_t.py`

- **What:** an 8-line scratch script that imports `main`, prints a health score for
  `projects_landing`, and calls `build_project`.
- **Why:** spec item 5 names it for deletion. Nothing imports it, and pytest doesn't collect it.
- **Check first:** `git grep -n "_t.py\|import _t"`
  returns nothing, and you don't use it as a personal debugging snippet.
- **Commands:**
  ```bash
  git rm backend/_t.py
  git commit -m "Remove scratch script backend/_t.py"
  ```

## 3. Decide where `GITHUB_DEPLOYMENT.md` goes

- **What:** the GitHub Pages + GHCR deployment guide at the repo root.
- **Why:** the spec's target root doesn't include it. It also conflicts with the GitLab
  → Railway pipeline in `.gitlab-ci.yml` (ROADMAP item 2), so it's unclear which deployment
  is real. That's your call, so it was left alone.
- **Check first:** which deployment you actually use. If it's GitHub, keep the content by
  folding it into README or a `docs/` folder. If it's GitLab/Railway, the file is obsolete.
- **Commands (pick one):**
  ```bash
  # obsolete:
  git rm GITHUB_DEPLOYMENT.md && git commit -m "Remove unused GitHub deployment guide"
  # keep, out of the root:
  mkdir -p docs && git mv GITHUB_DEPLOYMENT.md docs/ && git commit -m "Move deployment guide to docs/"
  ```

## 4. Archive the improvement spec itself

- **What:** `IMPROVEMENT_SPEC_2026-09-11.md` at the root (committed as found, as part of
  "pre-existing work before improvement spec").
- **Why:** it's been implemented, and the spec's target root doesn't list it.
- **Check first:** you've reviewed this pass (commits after `6506e3b`) and the open items
  are in `ROADMAP.md`.
- **Commands:**
  ```bash
  git rm IMPROVEMENT_SPEC_2026-09-11.md
  git commit -m "Remove implemented improvement spec"
  ```

## 5. Stop tracking runtime files in `scripts/.pids/`

- **What:** `scripts/.pids/backend.log`, `backend.pid`, `frontend.log`, `frontend.pid` are
  committed. `run_both.sh` rewrites them on every start, so they show up as changes.
- **Why:** not in the spec. It came up during the root cleanup. Untracking them is a `git rm`,
  so it was deferred.
- **Check first:** nothing reads them from a fresh clone (`stop_both.sh` falls back to
  killing by port). `--cached` keeps your local copies.
- **Commands:**
  ```bash
  git rm --cached scripts/.pids/backend.log scripts/.pids/backend.pid scripts/.pids/frontend.log scripts/.pids/frontend.pid
  printf '\n# Runtime pid/log files written by scripts/run_both.sh\nscripts/.pids/\n' >> .gitignore
  git add .gitignore && git commit -m "Stop tracking scripts/.pids runtime files"
  ```
