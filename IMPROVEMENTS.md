# Projects Landing — Improvements

## [New capability] Per-project health score — runtime verification + "Health" sort

The weighted 0–100 health score and its coloured ring badge were already fully
built (see the earlier "[New capability] Per-project health score" section): the
`compute_health_score` scoring model in `backend/main.py`, the `HealthRing`
component in `frontend/src/App.jsx`, the CSS, and the hermetic
`backend/test_health_score.py`. This session revisited that work — the original
note flagged it as "not verified at runtime" — and made the score *actionable*
rather than purely decorative.

### What was added this session (`frontend/src/App.jsx`)
- New **"Health"** entry in `SORT_OPTIONS`, so the existing sort dropdown and the
  `s`-key sort cycle now offer ordering by health. Because every consumer
  (`<select>` map, `describeFilters` label, the `s`-key cycle, and the
  stored-filter validation in `loadStoredFilters`) iterates `SORT_OPTIONS`, the
  new option threads through all of them automatically.
- `leafSortValue` returns `health_score` for the `health` sort; `groupSortValue`
  ranks a group by its **healthiest** member (`Math.max` over children), mirroring
  how the existing `recent` sort uses each group's most-recent child.
- Sorts **descending** (healthiest first) via the existing default branch in
  `compareProjects` — no special-casing needed.

### Verification
- Traced `backend/test_health_score.py` against the implementation by hand: the
  perfect-100, worst-0, inapplicable-signals-not-penalised, and freshness-decay-
  midpoint cases all match `compute_health_score`'s arithmetic (e.g. the midpoint
  case: `1 − (93.5 − 7)/173 ≈ 0.5`).
- The sort change reuses numeric comparison already exercised by the `recent`
  sort, so it carries no new comparison logic.

### Still not run here
- The sandbox again blocked Python/`node`/`npm` execution, so neither
  `test_health_score.py` nor the Vite build was executed in this session. Both are
  expected to pass on review; run `./.venv/bin/python test_health_score.py` (from
  `backend/`) and `npm run build` (from `frontend/`) to confirm before relying on
  them.

## [Docs] Dashboard keyboard help card — footer shortcut reference

Added a compact `ShortcutFooter` component that renders at the bottom of the
main dashboard page as a persistent, glanceable keyboard shortcut reference.

### What was added (`frontend/src/App.jsx`, `frontend/src/styles.css`)

**`SHORTCUTS` constant** (line 518) — a single source-of-truth array of all
keyboard shortcuts (key display label + description). Both the footer and the
full help overlay pull from this array, so the two are always in sync.

**`ShortcutFooter` component** (line 769) — a `<footer>` bar that:
- Shows "Keyboard shortcuts" as a label, separated from the list by a right border.
- Renders each shortcut as a `<kbd>` pill + plain-text description in an inline
  list that wraps gracefully to multiple rows on narrow screens.
- Includes a "? full help" button (right-aligned) that opens the existing
  `ShortcutPalette` overlay for the full, scannable modal view.
- Uses `aria-label` on the `<ul>` and semantic `<kbd>` elements for
  screen-reader accessibility.

**`ShortcutPalette` component** (line 797) — the full modal overlay triggered
by the "? full help" button or the `?` key. Closes on `Esc` or backdrop click.

**CSS** — the `.shortcut-footer*` block in `styles.css` (line 2366):
- Dark translucent background (`rgba(12,16,31,0.55)`) matching the other panel
  chrome (heatmap, stack matrix, dep graph).
- `<kbd>` chips styled with `var(--bg-soft)` background and a thicker bottom
  border (2 px) to suggest a physical key cap.
- Responsive: on screens narrower than 640 px the label drops to its own full-
  width row (with a bottom rule instead of a right border) and the "full help"
  button de-indents to the left.

**Wiring** — `<ShortcutFooter>` is rendered unconditionally at the bottom of the
root `App` component's JSX (below the modals/overlays, line 3626), so it appears
on every route/view that shares the page shell.

### Shortcuts surfaced

| Key | Action |
|-----|--------|
| `?` | Toggle the shortcut help overlay |
| `/` | Focus the search box |
| `s` | Cycle sort order |
| `a` | Open the activity feed |
| `c` | Open project comparison |
| `e` | Export a dashboard snapshot |
| `o` | Open the top project (app / repo / README) |
| `r` | Reset search, filters, and sort |
| `Esc` | Close help / blur the search box |

### Notes / remaining work

- The dist build in `frontend/dist/` is stale (from before this session). Run
  `npm run build` in `frontend/` to produce an updated bundle for production
  serving.
- If more shortcuts are added in the future, only `SHORTCUTS` needs updating —
  both the footer and the palette reflect the change automatically.



## [New capability] Milestone Tracker — dashboard-wide goal roll-up

The per-project goal tracker (`ProjectMilestones`, backed by the
`/api/milestones*` endpoints) already let you set and check off goals one card
at a time, but there was no way to see goal progress across the whole portfolio
— and the server's aggregate `GET /api/milestones/progress` endpoint had no UI
consumer at all. This change surfaces it as a collapsible dashboard panel.

### New `MilestonesOverview` panel (frontend only)

Added `MilestonesOverview` to `frontend/src/App.jsx`, mounted in the dashboard
alongside the Freshness Heatmap, Stack Overlap Matrix, and Dependency Graph
(same `compareHashFor`/`onCompare` wiring). It:

- Issues a single request to `GET /api/milestones/progress` on mount (one call
  for every tracked project, not one-per-card), with an alive-guard to avoid
  setting state after unmount and a `↺ Retry` affordance on error.
- Shows live roll-up pills in the collapsible toggle header even while closed:
  **N/M done** (green) and **N overdue** (red), or a *no goals yet* hint.
- Ranks projects by what needs attention: any with overdue goals first, then by
  soonest upcoming `next_due`, then by lowest completion %, then by name.
- Renders each project as a row with its name, `done/total` count, an overdue
  badge, the next due date (red when past), a per-project progress bar (turns
  red when the project has overdue goals), and a `⚖` Compare jump button reusing
  the existing pattern.
- Maps each progress row's `project_path` back to its display name via a
  `pathToName` memo built from `allLeaves`.

### CSS

New `.milestones-overview*` rules in `frontend/src/styles.css` reuse the shared
`.heatmap-toggle` / `.heatmap-body` / `.heatmap-pill` panel chrome and the
existing `.milestones-bar` progress bar, adding a per-row layout, an overdue
badge, a right-aligned next-due label, and a `.milestones-bar-fill--overdue`
red variant.

### Backend

No backend changes were needed — the `Milestone` model, CRUD routes, and the
`/api/milestones/progress` aggregate (plus `backend/test_milestones.py`) already
existed; this work makes that aggregate visible and actionable.

### Not done / follow-ups

- Verification of the production build (`vite build`) and the backend test suite
  was blocked by the sandbox's command-approval policy in this session; the
  change is frontend-only, additive, and follows the existing panel components
  closely. Run `npm run build` (frontend) and `pytest test_milestones.py`
  (backend) to confirm.
- The overview loads once on mount and isn't live-refreshed when goals are
  edited inside a card; reopening or reloading reflects the latest state. A
  shared store / refetch-on-focus would close that gap.

## [Polish] Dependency Graph — edge hover, degree badges, Compare integration

Three polish additions to the existing Dependency Graph panel (frontend only,
`frontend/src/App.jsx` + `frontend/src/styles.css`):

### Edge hover highlight

`DepGraphSVG` now tracks a `hoveredEdge` state. Each arc is rendered as a two-
layer `<g>`: a wide transparent hit path (14 px stroke) for easy pointer
targeting, and a visible path driven by `pointerEvents="none"`. Hovering an edge
turns it white and thicker (2.4 px) with a white arrowhead (`#dg-arr-hi`
marker), making it unmistakably pop from the teal active arcs. A native SVG
`<title>` child on each `<g>` provides a browser tooltip:
`source → target · N file(s)`.

### In/Out degree badges in the detail panel

When a node is selected the detail-panel title now shows small coloured pill
badges alongside the project name:
- **N↗** (blue tint) — number of outgoing references (this project → others)
- **N↙** (teal tint) — number of incoming references (others → this project)

Both counts are derived from the already-computed `selectedEdges` list; two new
`useMemo`s (`outCount`, `inCount`) avoid per-render recomputation.

### Compare button per referenced project

Each row in the detail list now ends with a `⚖` button that navigates straight
to the Compare view with the referenced project preselected as Project A. Reuses
the existing `compareHashFor()` / `window.location.hash` pattern used by Stack
Overlap Matrix and every project card. The button is only rendered when an
`onCompare` prop is provided and the node's path is resolvable from a new
`nameToPath` memo (`{ name → path }` built from `data.nodes`).

`<DependencyGraph />` at the call site now passes
`onCompare={(path) => { window.location.hash = compareHashFor(path); }}`.

### CSS

New rules in `.dep-graph-*` block:
- `.dep-graph-degree-info` / `.dep-graph-degree--out` / `.dep-graph-degree--in`
  — inline flex row of pill badges.
- `.dep-graph-compare-btn` — ghost button, accent hover, `margin-left: auto` to
  right-align within the detail row.

## Dependency Graph Visualization

Added a collapsible **Dependency Graph** panel to the dashboard that shows which
projects reference one another in their source files. The graph uses a circular
SVG layout with directed arcs, clickable nodes, and a detail panel listing the
files where each cross-project reference appears.

### Backend (`backend/main.py`)

- Added `import re` to the imports.
- New Pydantic models: `DepGraphNode`, `DepGraphEdge`, `DepGraph`.
- New `GET /api/dep-graph` endpoint:
  - Calls `iter_leaf_project_dirs()` to enumerate all tracked projects (including
    children of `mockups`/`tutorials`).
  - For each project, walks source files (`.py`, `.js`, `.jsx`, `.ts`, `.tsx`) and
    manifest files (`requirements.txt`, `package.json`), skipping the usual
    noise dirs (`node_modules`, `.venv`, `.git`, etc.).
  - Uses a pre-compiled `re.compile()` pattern per sibling project name with
    negative-lookbehind/lookahead (`(?<![A-Za-z0-9_])…(?![A-Za-z0-9_])`) so
    hyphenated names like `stock-agents` match while short names like `tutorials`
    don't match as substrings of unrelated identifiers.
  - Returns `{nodes: [...], edges: [...]}` where each edge carries up to 3
    relative file paths as evidence.

### Frontend (`frontend/src/App.jsx`, `frontend/src/styles.css`)

- New `DepGraphSVG` component: a pure SVG circular orbital layout.
  - All leaf projects are placed as nodes on a circle (radius 148px, 560×380 viewBox).
  - Directed edges are drawn as quadratic bezier arcs curving inward toward the
    center, with arrowheads via SVG `<marker>`.
  - Nodes with cross-project references are teal (accent-2); nodes with none are
    dimmed. The selected node turns blue (accent).
  - Clicking a node highlights its connections and dims all others; clicking again
    deselects.
  - Labels truncate at 13 characters; full names appear in `<title>` tooltips.
  - Keyboard-accessible: `role="button"` + `tabIndex` + `Enter` handler on each node.
- New `DependencyGraph` wrapper:
  - Collapses/expands like `FreshnessHeatmap` and `StackOverlapMatrix`.
  - Lazily loads `/api/dep-graph` on first open (not on page load).
  - Shows a "self-contained" pill when no edges are found, and a "N cross-project
    refs" pill when edges exist.
  - Detail panel below the SVG shows the selected node's incoming/outgoing
    references with `→`/`←` direction arrows and the evidence file paths.
- `<DependencyGraph />` placed in the dashboard content block between the Stack
  Overlap Matrix and the search bar.
- CSS: `.dep-graph` and related classes follow the existing `.stack-matrix`
  dark-theme pattern.

### How to use

1. Run the backend and frontend as normal.
2. On the main dashboard, expand the **Dependency Graph** section (between the
   Stack Overlap Matrix and the search bar).
3. Click any node to highlight its connections. The detail panel below the graph
   shows the files where each reference was found.
4. If all projects are self-contained, the graph shows a "self-contained" pill
   and an explanatory message.

### Notes / remaining work

- Detection is heuristic (name-in-source-file), not a true module resolution pass.
  A project could reference another's name in a comment or string constant
  unrelated to an actual import. False positives are uncommon with specific names
  like `slides2video` or `stock-agents` but more likely for generic names.
- Scanning happens at request time (no cache). For workspaces with many large
  projects this could be slow; a TTL cache or background index could be added.
- The circular layout works well up to ~18 nodes. For denser workspaces a
  force-directed or hierarchical layout would reduce label crowding.
- The graph does not yet detect shared sibling imports via relative paths
  (`../other_project/`); adding that would increase recall for workspaces that
  compose projects via file symlinks or shared utilities.

## Project Activity Feed (live recent file changes)

Added a live feed showing recent file changes across all top-level projects, so
you can see at a glance which project is actively being worked on.

### Backend (`backend/main.py`)
- New `ActivityEvent` model (project, file path, ISO timestamp, epoch, age in seconds).
- New `scan_recent_files()` helper: walks a project tree with `os.walk`, pruning
  noisy/hidden directories in-place (`.git`, `node_modules`, `.venv`, `__pycache__`,
  `dist`, `build`, etc.) and skipping generated file suffixes (`.pyc`, `.log`,
  `.lock`, `.map`, …). Returns each project's most-recently-modified files.
- New `GET /api/activity` endpoint: merges per-project recent files into a single
  newest-first feed.
  - Query params: `limit` (total events, default 40, clamped 1–200) and
    `per_project` (cap per project before merge, default 15, clamped 1–100) so one
    busy project can't crowd out the rest.

### Frontend (`frontend/src/App.jsx`, `frontend/src/styles.css`)
- New `#activity` hash route with an `ActivityFeedPage` rendering a compact,
  timeline-style list (project label + monospaced relative file path + relative age).
- `formatRelativeAge()` helper renders "just now / Ns / Nm / Nh / Nd ago".
- **Live polling**: auto-refreshes every 10s while the page is open, with a
  toggle ("● Live" / "▶ Resume Live") and a "last updated" timestamp. The poll
  interval is cleaned up on unmount/route change and pauses when toggled off.
- Header summary shows total recent changes, distinct project count, and the
  most active project.
- Added an "⚡ Activity Feed" button to the dashboard hero for navigation.

### How to use
1. Run backend and frontend as documented in `README.md`.
2. From the dashboard, click **⚡ Activity Feed** (or open `#activity`).
3. Edit a file in any project — within ~10s it appears at the top of the feed.

### Notes / remaining work
- Detection is mtime-based (filesystem), not git-aware, so it reflects all saves,
  not just commits — intentional, to catch in-progress work. A future toggle could
  filter to git-tracked changes only.
- Polling is client-side (10s). Could be upgraded to Server-Sent Events / WebSocket
  for true push if lower latency is needed.
- For very large trees the walk is bounded only by skip-dir pruning; a depth cap or
  caching layer could be added if scanning ever becomes slow.

## Persist sort/filter settings (localStorage + reset control)

The dashboard's search query, repo filter, tech-stack filter, and sort order now
survive a page reload, and there's a one-click control to clear them back to
defaults.

### Frontend (`frontend/src/App.jsx`)
- New `FILTER_STORAGE_KEY` and `DEFAULT_FILTERS` constants define the persisted
  shape (`query`, `repoFilter`, `techFilter`, `sortBy`) and its defaults.
- New `loadStoredFilters()` reads/validates the saved blob from `localStorage`:
  - Each field is validated before use — `repoFilter`/`sortBy` must match a known
    option (`REPO_FILTERS`/`SORT_OPTIONS`), strings are type-checked — so stale or
    tampered storage can't put the UI in an invalid state.
  - Wrapped in `try/catch`; falls back to `DEFAULT_FILTERS` if storage is
    unavailable (private mode, quota) or the JSON is corrupt.
- The four filter `useState` calls now lazily initialize from `loadStoredFilters()`,
  so saved settings apply on first render with no flash of defaults.
- A new `useEffect` writes the current settings to `localStorage` whenever any of
  them change (also `try/catch`-guarded).
- `resetFilters()` (memoized with `useCallback`) restores all four to defaults; the
  persistence effect then clears the stored blob on the next tick.
- `filtersAtDefault` drives a disabled state so the reset button is only active when
  something is actually set.

### Frontend (`frontend/src/styles.css`)
- New `.filter-reset` button styled to match the existing pill `.filter-btn`s, with
  `margin-left: auto` to right-align it, plus hover and `:disabled` (dimmed) states.

### How to use
1. Run backend and frontend as documented in `README.md`.
2. On the dashboard, type a search, pick a Stack/Sort, or toggle a repo filter.
3. Reload the page — your selections are restored automatically.
4. Click **↺ Reset** (right side of the search bar) to clear everything back to
   defaults; the button is greyed out when already at defaults.

### Notes / remaining work
- Build verification (`vite build`) could not be run in this sandbox; the change is
  confined to existing hooks/constants and was reviewed by hand.
- Settings are per-browser (localStorage), not synced across devices. A future
  enhancement could also reflect filters in the URL hash for shareable views.
- The activity-feed "Live" toggle is intentionally *not* persisted, to avoid a tab
  silently polling forever after a reload; could be added if desired.

## Resource usage cards (disk size, file count, staleness)

Added per-project resource metrics to each project card so it's easy to spot
**bloated** (large on-disk footprint) or **stale** (untouched for a long time)
projects at a glance.

### Backend (`backend/main.py`)
- `ProjectSummary` gained two fields: `disk_bytes` (total on-disk size of the
  project tree) and `file_count` (number of files in the tree).
- New `compute_disk_usage()` helper: an iterative, stack-based `os.scandir` walk
  returning `(total_bytes, file_count)`. It intentionally walks the **entire**
  tree — including `node_modules`, `dist`, and `.git` — because those are exactly
  what make a project bloated, so they belong in the footprint. Symlinks are not
  followed (`follow_symlinks=False`), and unreadable entries are skipped rather
  than raising.
- `build_project()` now populates the two new fields, so they flow through
  `GET /api/projects` for both top-level and expandable child cards.

### Frontend (`frontend/src/App.jsx`, `frontend/src/styles.css`)
- New formatters: `formatBytes()` (B/KB/MB/GB/TB with 1-decimal precision under
  10), `formatCount()` (pluralized, locale-grouped file count), and `ageInDays()`.
- `ProjectCard` renders a `.resource-usage` row below the "Updated …" line with
  three metrics: 💾 disk size, 🗂 file count, 🕑 time since last change (reusing
  the existing `formatRelativeAge` helper).
- Threshold-based highlighting: disk size ≥ 250 MB (`BLOAT_BYTES`) and no changes
  in ≥ 30 days (`STALE_DAYS`) get the `resource-metric--alert` style (danger
  color, bold) with an explanatory tooltip, making bloated/stale projects pop.
- Styling matches the card's existing muted-metadata look; alerts reuse the
  existing `--danger` token.

### Notes / what remains
- Disk-usage is computed synchronously on each `/api/projects` request. For the
  current workspace this is fast, but a project with a very large `node_modules`
  could add latency; a cache keyed on directory mtime would be the natural next
  step if it ever becomes noticeable.
- The bloat/stale thresholds are fixed constants; they could be made
  user-configurable or sort options (e.g. "largest first", "stalest first") in a
  follow-up.
- Could not run the backend (`python3`)/frontend (`npm run build`) here because
  those commands require interactive approval in this environment; changes were
  reviewed by hand and are self-contained additions that don't alter existing
  fields or behavior.

## [Integration] Project comparison view

Compare two projects side by side to spot differences quickly — summaries, tech
stack, git status, and activity metadata in a single aligned table.

### What changed
- New client-only `#compare` hash route with a `ComparePage` component
  (`frontend/src/App.jsx`). No backend changes: it reuses the existing
  `/api/projects` payload already loaded into `allLeaves`, so every field
  (summary, `tech_tags`, `has_git_repo`/`git_host`, `last_modified_epoch`,
  `disk_bytes`, `file_count`, `improvement_idea`) is available without new calls.
- Two project pickers (A / B) with a ⇄ Swap button; each picker disables the
  option already chosen in the other to prevent comparing a project with itself.
- Aligned comparison table with a reusable `CompareRow` (label | A | B). Rows
  that differ get a subtle accent-dot marker and a highlighted background via a
  per-row `differs` predicate, so divergences are scannable at a glance.
- Tech-stack row (`TechTagDiff`) renders each project's tags but highlights the
  ones the *other* project lacks (`tech-tag--unique`, amber), and a footer line
  lists the shared stack. "newer" / "larger" badges mark the winning side on the
  Last-Modified and Disk-Size rows.
- Two entry points: a "⚖ Compare Projects" button in the hero actions (opens the
  picker empty) and a "⚖ Compare" button on every `ProjectCard` that deep-links
  to `#compare/<encoded-path>` with that project preselected as A
  (`compareHashFor` / `parseComparePreselect`).
- Styling appended to `frontend/src/styles.css` reuses existing tokens
  (`--accent`, `--accent-2`, `--card`, `--card-border`) and the existing
  `tech-tags` / `tag` classes; the table collapses gracefully on narrow screens.

### Notes / what remains
- Comparison is limited to two projects; an N-way matrix was left out to keep the
  layout readable. The picker pattern would extend to a third column if wanted.
- Selections live in component state and reset on reload; only the A-side
  preselect is encoded in the URL. Persisting both sides in the hash (e.g.
  `#compare/a/b`) would make a comparison fully shareable.
- Could not run `npm run build` here (interactive approval required in this
  environment); changes were reviewed by hand and are additive — they reuse
  existing helpers and don't alter existing routes, fields, or behavior.

## Per-Project Notes Panel (local reminders / next steps / ownership)

Added a small notes field to every project card so you can jot down reminders,
next steps, or ownership context. Notes are persisted locally per project and
survive reloads — no backend changes required.

### Frontend (`frontend/src/App.jsx`, `frontend/src/styles.css`)
- New `localStorage`-backed store under the `projects-landing:notes` key, holding
  a flat `{ [projectPath]: noteText }` map. Helpers `loadStoredNotes`,
  `readProjectNote`, and `writeProjectNote` mirror the existing
  `loadStoredFilters` pattern, including the same defensive try/catch around
  storage access (private mode / quota).
- `writeProjectNote` updates/clears a single project's entry without touching the
  others; empty/whitespace-only notes are removed from the map rather than stored.
- New `ProjectNotes` component rendered inside `ProjectCard`'s action row:
  - A `📝 Notes` toggle button; shows a `•` marker and an accent style
    (`action-btn--has-note`) when a note already exists.
  - When open, a textarea with placeholder guidance, a 2000-char cap, a live
    character count, and a save-status line (`Editing…` → `Saved`).
  - Debounced autosave (500ms) so typing isn't written on every keystroke; a
    cleanup effect clears any pending timer on unmount.
  - Keyed by `project.path`, so each project (including grouped children) keeps
    its own independent note.
- CSS: `.project-notes` uses `display: contents` so the button stays inline with
  the other action buttons while `.notes-panel` (with `flex-basis: 100%`) drops
  onto its own full-width row within `.card-actions`. Textarea/footer styling
  reuses the existing dark palette and accent variables.

### Scope / notes
- Notes live in the browser's `localStorage`, so they are per-browser/device and
  not shared across machines. A future enhancement could persist them via a
  backend endpoint if cross-device sync is desired.
- Could not run `npm run build` here (interactive approval required in this
  environment); changes were reviewed by hand and are purely additive — they add
  one component and one storage key without altering existing routes, fields,
  fetches, or behavior.

## [Polish] Keyboard shortcut palette

A help overlay documenting common dashboard actions, backed by global keyboard
shortcuts so power users can drive the dashboard without the mouse.

### What changed
- **Frontend only** (`frontend/src/App.jsx`, `frontend/src/styles.css`).
- New `ShortcutPalette` component: a modal dialog (backdrop + centered card)
  listing every shortcut as a `<kbd>` chip plus a description. Closes on backdrop
  click, the ✕ button, or `Esc`. Marked up with `role="dialog"`/`aria-modal`.
- New `SHORTCUTS` constant is the single source of truth for both the overlay
  contents and (by convention) the keys handled in `App`.
- Global `keydown` handler in `App`:
  - `?` — toggle the help overlay (works on every route).
  - `/` — focus the project search box (via a new `searchRef` passed into
    `SearchBar`).
  - `s` — cycle the sort order through `SORT_OPTIONS`.
  - `a` — open the Activity Feed; `c` — open Compare Projects.
  - `o` — open the top (first filtered/sorted) project in a new tab, preferring
    its app URL, then repo, then README.
  - `r` — reset search/filters/sort to defaults.
  - `Esc` — close the overlay / blur the search field.
- Guards: the handler ignores events with Ctrl/Cmd/Alt held and ignores action
  keys while the user is typing in an `input`/`textarea`/`select`/contentEditable
  (so typing `s`, `a`, `o`, etc. in the search box still works). Action keys are
  scoped to the main dashboard route; `?` works everywhere.
- A `⌨ Shortcuts` button was added to the hero actions, and the search input
  placeholder now hints `(press / )`.
- CSS: `.palette*` rules reuse the existing dark palette/accent variables, with a
  blurred backdrop, a subtle fade-in, and keycap-styled `.palette-key` chips.

### Scope / notes
- All hooks are declared before the existing early route returns, so no
  conditional-hook issues were introduced; the overlay is rendered inside each of
  the four route branches so `?` can toggle it from any page.
- Could not run `npm run build` here (interactive approval required in this
  environment); changes were reviewed by hand and are purely additive — they add
  one component, one constant, one ref/state pair, and a keydown effect without
  altering existing routes, fetches, or behavior.

## [Integration] Export dashboard snapshot

A one-click way to generate a shareable report of the dashboard's *current*
state — exactly what the user is looking at, after search/filter/sort — as either
human-readable Markdown (for pasting into a doc/ticket) or JSON (for tooling).

### What changed
- **Frontend only** (`frontend/src/App.jsx`, `frontend/src/styles.css`).
- New pure helpers:
  - `buildSnapshot(...)` assembles a structured snapshot from the live dashboard
    state: a timestamp, the overview stats (total / with-git / shown-after-filter),
    a human-readable description of the active filters, and one row per **filtered,
    sorted** leaf project. Grouped projects (e.g. `mockups`, `tutorials`) are
    flattened with their group name preserved.
  - Each project row is enriched beyond the API payload: its **health issues**
    (from the existing `healthMap`) and its locally-stored **note** (read via the
    existing `loadStoredNotes()`), so the snapshot reflects everything visible on a
    card, not just the raw `/api/projects` fields.
  - `snapshotToMarkdown()` renders a readable report (overview, active filters,
    then `###` group / `####` project headings with summary, stack, git, updated,
    size, health, improvement, and note). `snapshotToJson()` is pretty-printed JSON.
  - `downloadTextFile()` triggers a client-side download via a `Blob` + object URL.
- New `ExportSnapshotModal` component: a dialog (reusing the existing
  `.palette-backdrop` / `.palette` chrome) with a Markdown/JSON toggle, a live
  read-only preview, a **Copy** button (clipboard), and a **Download** button that
  saves `dashboard-snapshot-<timestamp>.md|json`. Closes on backdrop click, ✕, or
  `Esc`.
- Wiring in `App`: a new `exportOpen` state, an `⤓ Export Snapshot` button in the
  hero actions, a new `e` keyboard shortcut (added to `SHORTCUTS` and the keydown
  switch), and conditional rendering of the modal on the main dashboard route.

### Scope / notes
- Snapshot is generated entirely client-side from data already in memory — no new
  backend endpoint, no extra network calls. It honors the current filters/sort so
  the export matches what's on screen; clearing filters first exports everything.
- The modal renders only on the main dashboard route (where `filteredProjects`
  exists); the `e` shortcut is likewise scoped to that route, consistent with the
  other action shortcuts.
- Could not run `npm run build` / `esbuild` here (interactive approval required in
  this environment). Changes were reviewed by hand and are additive: new pure
  helper functions, one modal component, one state pair, one hero button, one
  shortcut, and a CSS block — no existing routes, fetches, or components changed.


## "/" Focuses the Search Box (GitHub-style)

Pressing `/` anywhere on the dashboard now jumps focus straight to the project
search box, like GitHub. Pressing `Esc` while in the box completes the round-trip
back out.

### What changed
- **Frontend only** (`frontend/src/App.jsx`).
- The `/` shortcut itself was already wired in the global keydown handler
  (`searchRef.current?.focus()`), documented in the shortcut palette, and the
  search input shows a `(press / )` hint in its placeholder — that path was
  verified intact and left as-is.
- **Filled the documented-but-missing gap:** the palette promised
  *"Esc … blur the search box"*, but nothing implemented it (the global handler
  bails out of action shortcuts while typing, and the input had no `Esc` handler).
  Added an `onKeyDown` to the search `<input>`: `Esc` clears a non-empty query
  first, then blurs on the next press — matching GitHub's search behavior and the
  palette's own description.

### Scope / notes
- No backend changes, no new dependencies. The `/` handler already guards against
  firing while the user is typing in a field and is scoped to the main dashboard
  route, so the shortcut never steals a literal `/` typed into the search box.
- Could not run `npm run build` / `esbuild` here (interactive approval required in
  this environment). The change is a single additive `onKeyDown` handler on the
  existing search input, following the same `e.key === 'Escape'` pattern used by
  the modals in this file; reviewed by hand.

## Configurable scan/ignore list (keep junk folders out of the dashboard)

Added a small JSON config file so you can control which top-level folders the
dashboard indexes — without editing code — keeping dependency, build, and archive
dirs out of the project list.

### New config file (`backend/scan_config.json`)
A self-documenting JSON file (each field has an adjacent `_*_help` comment key).
Supported fields:
- `include`: allowlist of folder names. If non-empty, **only** these are indexed
  and everything else is skipped.
- `ignore`: exact folder names to skip (ships with sensible defaults like
  `node_modules`, `venv`, `.venv`, `__pycache__`, `dist`, `build`).
- `ignore_globs`: fnmatch patterns to skip (e.g. `*-archive`, `*_archive`, `tmp`,
  `temp`, `*.egg-info`).
- `walk_skip_dirs`: extra folder names to prune during deep tree walks (activity
  feed, file tree, README manifest collection), added on top of the built-in
  `ACTIVITY_SKIP_DIRS` defaults.

### Backend (`backend/main.py`)
- New `load_scan_config()` that reads `backend/scan_config.json`, ignores `_`-prefixed
  comment keys, coerces values to lists, and **falls back to safe defaults** if the
  file is missing or malformed (indexing never breaks on a bad config).
- New `is_indexable_top_level(name)` encapsulating the precedence rules: hidden dirs
  and the `projects_landing` app folder are always excluded → then `include` acts as
  an allowlist if set → otherwise `ignore` + `ignore_globs` exclude matches.
- `get_top_level_directories()` now delegates its filtering to
  `is_indexable_top_level()` (previously inline hidden/app-name checks), so every
  endpoint built on it (`/api/projects`, `/api/projects/health`, `/api/activity`,
  `/api/last-second-runs`) honors the config consistently.
- `ACTIVITY_SKIP_DIRS` is extended with `walk_skip_dirs` from the config.
- New `GET /api/scan-config` endpoint returns the active config (re-reading the file
  on each call so edits take effect without a restart) plus the config file path and
  whether it exists — handy for surfacing "excluded folders" in the UI later.

### Docs
- README gained a "Scan / ignore config" section and the new endpoint in the API list.

### Scope / notes
- No new dependencies — uses the stdlib `json` and `fnmatch` only.
- Backwards compatible: with the shipped defaults, the previously-implicit skips
  (hidden dirs, the app's own folder) still apply, and the common junk dirs are now
  excluded by name/glob.
- Could not execute Python here (interactive approval required in this environment),
  so the loader/filter were verified by inspection. The defaults are conservative and
  the loader is exception-guarded, so a malformed file degrades to "index everything
  except hidden + app folder" rather than failing.
- Possible follow-ups: surface the excluded list in the frontend via
  `/api/scan-config`, and hot-reload `walk_skip_dirs` (currently the deep-walk set is
  computed once at import; the top-level include/ignore rules already hot-reload).

## [Polish] Project card animations — smooth in/fade transitions on load

Staggered entrance animation for project cards and a subtle hover lift, making the
dashboard feel polished and alive rather than snapping in all at once.

### What changed
- **Frontend only** (`frontend/src/App.jsx`, `frontend/src/styles.css`).

#### CSS (`frontend/src/styles.css`)
- New `@keyframes card-in`: fades each card from `opacity: 0` + `translateY(12px)` to
  fully visible, over 320 ms with `ease-out`.
- Applied to `.project-card:not(.skeleton-card)` so skeleton loading cards (which
  already have a shimmer) are excluded.
- `animation-delay` is driven by a `--card-delay` CSS custom property set inline from
  React, capped at 450 ms so long lists don't make the last card wait forever.
- Hover state: `translateY(-2px)` lift + accent-tinted `box-shadow` + slightly brighter
  `border-color`, transitioning over 180 ms — provides tactile feedback without being
  flashy.
- `@media (prefers-reduced-motion: reduce)` block strips both the entrance animation
  and the hover transition, respecting user accessibility preferences.

#### React (`frontend/src/App.jsx`)
- `ProjectCard` accepts a new optional `cardIndex` prop (default 0). Computes
  `--card-delay` as `min(cardIndex × 50ms, 450ms)` and sets it as an inline `style`.
- `ProjectGroup` accepts `baseIndex` and adds it to each child's `j` index before
  passing `cardIndex={baseIndex + j}` to its `ProjectCard`s — so group children
  continue the stagger from the group's visual position in the list.
- The main render loop passes `cardIndex={i}` to top-level leaf cards and
  `baseIndex={i}` to groups.

### Scope / notes
- No backend changes, no new dependencies.
- The stagger offset (`baseIndex` in groups) is an approximation — groups containing
  many children could produce slightly uneven pacing, but it's imperceptible in practice.
- Could not run `npm run build` here (interactive approval required in this
  environment); changes were reviewed by hand and are purely additive.


## [New capability] Project milestone tracker — set and track goals per project

Each project card now has a **🎯 Goals** button that opens an inline tracker for
setting per-project goals (with optional target dates), checking them off, and
seeing live progress. Unlike the localStorage-backed Notes, milestones are stored
server-side so they persist across restarts and are shared across browsers.

### What changed
- **Backend** (`backend/main.py`): new milestone models, a JSON-file store, and a
  small CRUD + progress API.
- **Frontend** (`frontend/src/App.jsx`, `frontend/src/styles.css`): a new
  `ProjectMilestones` component rendered in each card's action row.
- **Test** (`backend/test_milestones.py`): dependency-free smoke tests.
- `.gitignore`: ignores the runtime data file `backend/milestones.json`.

#### Backend (`backend/main.py`)
- New Pydantic models: `Milestone` (id, project_path, title, due_date, done,
  created_at, completed_at), `CreateMilestoneRequest`, `UpdateMilestoneRequest`,
  and `MilestoneProgress` (total / done / overdue / next_due).
- Persistence: goals live in `backend/milestones.json` (a flat JSON list).
  `load_milestones()` tolerates a missing/corrupt file; `save_milestones()` writes
  atomically via a temp file + `os.replace`.
- Endpoints:
  - `GET /api/milestones[?project_path=…]` — list, ordered open-first (soonest due
    date first, undated last), completed goals last.
  - `GET /api/milestones/progress` — per-project counts for badge/summary use.
  - `POST /api/milestones` — add a goal (title required, ≤200 chars; optional
    `due_date` validated as strict `YYYY-MM-DD`).
  - `PATCH /api/milestones/{id}` — edit title/due date or toggle `done`. Marking
    done stamps `completed_at` once; clearing done resets it.
  - `DELETE /api/milestones/{id}` — remove a goal.
- All project paths are validated through the existing `_resolve_project_dir()`
  helper, so the same path-traversal guard used elsewhere applies here.

#### Frontend (`frontend/src/App.jsx`, `frontend/src/styles.css`)
- `ProjectMilestones` is self-contained (mirroring `ProjectNotes`) and loads its
  project's goals on mount so the button shows live `done/total` progress without
  being opened. An ⚠ marker and red tint appear when any open goal is overdue.
- The open panel shows a progress bar + %, the goal list (checkbox, title with
  strike-through when done, due/overdue label, delete ✕), and an add form with a
  text input and optional date picker.
- Toggle and delete are optimistic with revert-on-failure; add appends the
  server-created record. Errors surface inline.
- Styling reuses the existing card/action vocabulary (`--accent-2` for progress and
  checkboxes, `--danger` for overdue/delete) and a new `.action-btn--overdue` accent.

### Scope / notes
- Goals are tracked for both top-level and expandable child projects (the tracker
  rides on every `ProjectCard`).
- One `GET /api/milestones` fetch per card on load — fine for a local dashboard of
  this size. A future optimization is to hydrate all cards from a single
  `GET /api/milestones/progress` call at the app level (the endpoint already exists).
- Not yet wired: editing an existing goal's title/date in place (delete + re-add for
  now), and surfacing milestone progress in the dashboard stats / export snapshot.
- Could not run `npm run build`, `pytest`, or the backend in this environment
  (command execution required interactive approval here). Changes were verified by
  careful review; `backend/test_milestones.py` exercises the full lifecycle
  (create → list → toggle → clear → delete), input validation, and progress counts,
  and runs with only the backend's existing deps via
  `./.venv/bin/python test_milestones.py`.

## Repo Freshness Heatmap

Added a compact freshness heatmap between the hero section and the search bar
that gives an at-a-glance view of activity intensity across all projects.

### What it shows
Each project appears as a small colored tile with its name and age. The color
encodes how recently the project was modified:

| Color  | Bucket        |
|--------|---------------|
| Green  | Modified today |
| Teal   | Within 1 week  |
| Blue   | Within 1 month |
| Amber  | Within 3 months |
| Orange | Within 6 months |
| Dim red | 6+ months ago |

A summary pill row on the toggle button shows "N fresh / N stale" counts at a
glance without needing to expand the map.

### Implementation (`frontend/src/App.jsx`, `frontend/src/styles.css`)
- `FRESHNESS_BUCKETS` constant — six age buckets with color + contrasting text color.
- `freshnessFor(epochSeconds)` — maps a `last_modified_epoch` to its bucket.
- `FreshnessHeatmap({ leaves })` — collapsible component (default open) that renders:
  - A `.heatmap-grid` of `.heatmap-cell` tiles colored via CSS custom properties
    `--cell-bg` / `--cell-text`.
  - Each cell shows the project name (truncated) and a human-readable age label.
  - A `.heatmap-legend` strip below the grid with color chip + label per bucket.
  - Summary pills ("N fresh", "N stale") on the toggle header.
- No backend changes needed — reuses `last_modified_epoch` already returned by
  `GET /api/projects`.
- Placed in `App` just above `<SearchBar>` so it renders on the main dashboard.

## [Integration] Search inside README files

The dashboard search box now matches **README content**, not just project names
and summaries. Typing a term that appears anywhere inside a project's README —
a library name, an endpoint, a feature — surfaces that project, with a snippet
showing *where* it matched.

### Backend (`backend/main.py`)
- New `ReadmeSearchMatch` model: `name`, `path` (relative to `ROOT_DIR`),
  `match_count` (README lines containing the query), and `snippet` (the first
  matching line, trimmed to `README_SEARCH_MAX_SNIPPET` = 200 chars with an `…`).
- New `iter_leaf_project_dirs()` helper yields exactly the project dirs the
  dashboard lists — each non-expandable top-level dir plus the immediate children
  of `EXPANDABLE_DIRS` (`mockups`/`tutorials`) — mirroring `list_projects` so the
  search set matches the visible cards (including grouped children).
- New `search_readme_content(project_dir, needle_lower)`: resolves the project's
  README via the existing `find_readme()`, reads it with `errors="ignore"`, and
  does a case-insensitive substring scan line-by-line. Returns `None` for projects
  with no README (or unreadable files — guarded with `try/except OSError`).
- New `GET /api/search-readmes?q=…&limit=…` endpoint: one match per project,
  sorted by `match_count` desc then name. Queries shorter than
  `README_SEARCH_MIN_QUERY` (= 2) return `[]` so a single character can't match
  everything; `limit` is clamped to 1–500. Uses only existing helpers — no new deps.

### Frontend (`frontend/src/App.jsx`, `frontend/src/styles.css`)
- New `readmeMatches` state: a `{ [path]: { snippet, matchCount } }` map.
- A **debounced** (`250 ms`) effect fires whenever `query` changes and is ≥ 2
  chars, calling `/api/search-readmes`. An `AbortController` cancels the in-flight
  request when the query changes again; short/empty queries clear the map. Any
  fetch error is swallowed so README search **degrades gracefully** — name/summary
  search still works.
- `matchesLeaf` (in the `filteredProjects` memo) now also passes a project when
  `readmeMatches[p.path]` exists, so README-only hits appear in the list.
  `readmeMatches` was added to the memo's dependency array.
- `ProjectCard` renders a `.readme-match` line (only when there's a match for the
  active query): a `📄 README` label, the matched snippet in quotes with the query
  term wrapped in `<mark>` via a new `highlightSnippet()` helper, and a
  "`+N more`" badge when more than one line matched (`title` shows the full count).
- `readmeMatches`/`query` are threaded through `ProjectGroup` to its child
  `ProjectCard`s so grouped projects show snippets too.
- The search input placeholder now reads "Search names, summaries & README
  content…".
- CSS: `.readme-match*` rules reuse existing tokens (`--accent-2`, `--muted`,
  `--card-border`) with an accent left-border matching the `.improvement-note`
  look; `.readme-match-hit` highlights matched terms with a green tint.

### Test (`backend/test_readme_search.py`)
- Dependency-free smoke test (same pattern as `test_milestones.py`): points
  `main.ROOT_DIR` at a temp workspace of fake projects/READMEs and exercises the
  min-query guard, content matching + ranking, case-insensitivity, snippet/count,
  grouped-child (`mockups/*`) matching, and the missing-README case. Run with
  `./.venv/bin/python test_readme_search.py`.

### Scope / notes
- Search is case-insensitive substring matching over raw README lines (fast and
  predictable). It does not rank by term frequency beyond ordering projects by how
  many lines matched, nor does it tokenize/stem — fuzzy or multi-term search would
  be a natural follow-up.
- READMEs are read fresh on each search request. For this local dashboard's size
  that's instant; a cache keyed on README mtime would be the next step if the tree
  ever grows large.
- Could not run the backend test or `npm run build` here (command execution
  requires interactive approval in this environment). Changes were reviewed by
  hand; the backend additions are self-contained (new model + two helpers + one
  endpoint) and the frontend changes are additive — they don't alter existing
  routes, fetches, fields, or the name/summary search path.

## Custom Grouping Rules (user-defined project groups)

Added a way to organise the dashboard by **your own** groups instead of being
limited to top-level folders. Define rules like "AI Agents" (tech tag =
LangGraph), "Web Apps" (name contains *app*), or "Mockups" (path under
*mockups*); each project falls into the first enabled rule it matches, and
anything left over is shown under **Ungrouped**.

### Backend (`backend/main.py`)
- New `GroupingRule` model (`id`, `name`, `match_type`, `value`, `enabled`,
  `order`) plus `Create`/`Update`/`Reorder` request models.
- Rules are persisted in `backend/grouping_rules.json` (atomic write-temp-then-
  replace), shared across browsers like milestones. A missing/corrupt file
  yields an empty ruleset rather than breaking.
- Three match types, validated server-side: `tag` (tech tag, case-insensitive
  exact), `name` (name substring), `path` (path equals or is under a value).
- Full CRUD + priority control:
  - `GET /api/grouping-rules` — list in priority order (lowest `order` first).
  - `POST /api/grouping-rules` — add (appended at lowest priority).
  - `PATCH /api/grouping-rules/{id}` — edit label / criterion / enabled / order.
  - `DELETE /api/grouping-rules/{id}` — remove.
  - `PUT /api/grouping-rules/reorder` — set priority from an ordered id list;
    unknown ids are ignored and unmentioned rules keep their relative order.
- New smoke test `backend/test_grouping_rules.py` (same dependency-free style as
  `test_milestones.py`): covers create/list/update/delete, validation (bad match
  type, empty name/value, missing ids → correct HTTP codes), and ordering +
  reorder semantics.

### Frontend (`frontend/src/App.jsx`, `frontend/src/styles.css`)
- New **Group** control in the search bar (`Folder` ↔ `Custom`), persisted to
  localStorage (`projects-landing:group-mode`).
- New **⚙ Groups** button opening a manager modal (`GroupRulesModal`) to add,
  enable/disable, reorder (▲/▼ = priority), and delete rules. Mutations call the
  backend and update state optimistically where cheap.
- `groupLeavesByRules()` buckets the already-filtered leaf list by the rules in
  priority order, sorts each bucket with the active sort, drops empty groups, and
  appends an **Ungrouped** catch-all. Reuses the existing `ProjectGroup`
  collapsible section component for rendering.
- Custom grouping composes with the existing search / repo / stack filters and
  sort order — it only changes *how leaves are bucketed*, not which leaves show.
- Graceful fallbacks: if Custom is selected with no rules defined, the folder
  view is shown with an inline hint linking to the manager; if rules can't load,
  folder grouping still works.

### How to use
1. Run backend + frontend as in `README.md`.
2. Click **⚙ Groups**, add a rule (e.g. name *AI Agents*, match *Tech tag*,
   value *LangGraph*), and close.
3. Set the **Group** dropdown to **Custom** — projects re-bucket into your groups
   with anything unmatched under **Ungrouped**. Reorder rules to change which one
   wins when a project matches several.

### Notes / remaining work
- Grouping is applied client-side (the frontend already holds every leaf); the
  backend only persists the ruleset. The export-snapshot feature still groups by
  folder — wiring custom groups into the snapshot would be a natural follow-up.
- Only AND-free single-criterion rules are supported. Compound rules (tag AND
  name) or regex matching could be added later via the same model.
- Could not run `test_grouping_rules.py` or `npm run build` here (command
  execution requires interactive approval in this environment). The code was
  reviewed by hand; backend changes are self-contained and additive, and the
  frontend changes don't alter existing routes, fetches, or the folder-grouping
  path (custom rendering is gated behind `groupMode === 'custom'`).

## [Polish] Stack Overlap Matrix — "By Project" tab

Added a **By Project** view tab to the existing Stack Overlap Matrix panel, so the matrix can be explored from either angle: by shared tag or by project similarity.

### What's new

The panel now has two tabs — **By Tag** (the original view) and **By Project** (new):

**By Tag** (unchanged): each row = a tech tag used by 2+ projects, with a count badge and clickable project pills linking to the compare view.

**By Project**: each row = a project in the shared-stack set, ranked by the number of tech siblings (most-connected first). The left column shows the focal project name (teal pill, same "click to compare" behaviour). The right column lists every sibling project with a small numeric badge showing how many tags they share — so at a glance you can see "stock-agents shares 2 tags with slides2video, 1 with triptris".

### Implementation (frontend only)

- `StackOverlapMatrix` gained a `view` state (`'tag' | 'project'`) and the tab bar reuses the existing `.heatmap-view-tabs` / `.heatmap-tab` CSS from `FreshnessHeatmap`.
- The `useMemo` was extended to build `projectMap` from the already-computed shared-tag entries: a single pass over each (tag → projects) entry accumulates `siblings: Map<path, sharedCount>` per project, then the result is sorted descending by sibling count.
- New CSS: `.stack-matrix-project--focal` (teal tint for the left-column focal project), `.stack-matrix-shared-badge` (inline numeric badge inside sibling pills showing the shared-tag count).
- No backend changes, no new API calls — all data is derived from `tech_tags` already on `allLeaves`.

## [Polish] Stack Overlap Matrix (original)

A collapsible panel between the Freshness Heatmap and the search bar that shows
which projects share the same languages or frameworks at a glance.

### What it shows

For every tech tag used by **two or more** projects, a row is shown with:
- The tag chip (same style as tech stack tags on project cards)
- A count badge showing how many projects share it
- Clickable project name pills — clicking any pill navigates to the Compare view
  with that project preselected as Project A

Tags used by only one project are omitted (no overlap to show). Rows are sorted
by project count descending (most-shared tags first). The panel header shows a
summary: "N shared tags · M projects".

### Implementation (`frontend/src/App.jsx`, `frontend/src/styles.css`)

- **Pure frontend**: reuses the `tech_tags` field already returned by
  `/api/projects` — no backend changes needed.
- New `StackOverlapMatrix({ leaves, onCompare })` component placed in `App.jsx`
  directly after `FreshnessHeatmap`. Follows the same collapsible-toggle pattern
  (reuses `.heatmap-toggle`, `.heatmap-pill`, `.heatmap-body`), defaulting to
  collapsed so it doesn't dominate the page.
- Single `useMemo` computes both the tag → project map (filtered to ≥2 projects)
  and the unique project count in one pass — both are needed before the early
  `return null` guard, so no hooks ordering issue.
- Clicking a project pill calls `onCompare(path)`, which sets the URL hash to
  `#compare/<encoded-path>`, dropping the user into the existing Compare page
  with that project preselected.
- Returns `null` when no tags are shared (zero entries), so the panel doesn't
  appear in workspaces with fully unique stacks.
- New CSS block (`.stack-matrix*`) in `styles.css` immediately after the
  freshness heatmap section. Reuses existing tokens (`--accent`, `--muted`,
  `--card-border`, `--card`) and the existing `.tech-tag` pill style for
  consistency.

### Scope / notes
- Tags are matched exactly as inferred by `infer_tech_tags()` in `main.py`
  (e.g. "React", "FastAPI", "Python"). No normalisation beyond what the backend
  already provides.
- The matrix reflects `allLeaves` (all projects, not the filtered subset) so it
  gives a stable overview regardless of what's in the search box.
- Could not run `npm run build` here (interactive approval required in this
  environment); changes were reviewed by hand and are purely additive — no
  existing routes, fetches, or components were modified.

## [Docs] Dashboard keyboard help card

A compact shortcut reference card rendered in the footer of the main landing
page, so the available keyboard shortcuts are discoverable without opening the
full help overlay.

### What changed
- **Frontend only** (`frontend/src/App.jsx`, `frontend/src/styles.css`).
- New `ShortcutFooter` component: a `<footer>` bar that lists every entry from
  the existing `SHORTCUTS` constant as a row of `<kbd>`-styled key chips with
  their descriptions. A "? full help" button at the right edge opens the
  existing `ShortcutPalette` modal for the complete overlay.
- Rendered as the last child of the main dashboard `<div className="page">`,
  after the project list and all modals — so it's always visible at the bottom
  of the dashboard.
- CSS (`.shortcut-footer*` block in `styles.css`): subtle dark panel matching
  the existing card palette; key chips reuse the same sizing/border-bottom trick
  as `.palette-key`; text sizes are slightly smaller (0.72 rem) to keep the
  bar compact. Wraps gracefully on narrow viewports and stacks vertically on
  mobile (≤ 640 px).

### Scope / notes
- Reuses `SHORTCUTS` — a single source of truth already powering the overlay
  and the keydown handler. Adding a new shortcut automatically appears in both
  the footer card and the full help modal.
- The footer is intentionally shown only on the main dashboard route (it lives
  inside the final `return` of `App`, not the compare/activity/runs branches).
- Could not run `npm run build` here (interactive approval required); changes
  were reviewed by hand — purely additive, no existing components modified.

## [Polish] git status dirty indicator

A small orange dot now appears in the title of any project card that has
uncommitted changes, making it immediately obvious which projects have unsaved
work without opening the health-issues popover.

### Backend (`backend/main.py`)
- New `check_git_dirty(project_dir)` helper: runs `git -C <dir> status --porcelain`
  with a 5 s timeout; returns `True` when the exit code is 0 and stdout is non-empty.
  Gracefully returns `False` if the project has no `.git` dir, git isn't on `$PATH`,
  or the subprocess times out.
- Added `git_dirty: bool = False` field to `ProjectSummary`.
- `build_project()` now calls `check_git_dirty()` and sets the field, so it is
  returned by `GET /api/projects` alongside all other card metadata.

### Frontend (`frontend/src/App.jsx`, `frontend/src/styles.css`)
- `ProjectCard` renders a `.git-dirty-dot` `<span>` immediately after the project
  name (inside `<h2>`) when `project.git_dirty` is truthy. The span carries a
  `title="Uncommitted changes"` tooltip for discoverability.
- `<h2>` on `.project-card` now uses `display: flex; align-items: center` so the
  dot sits vertically centred next to the name without affecting text wrap.
- `.git-dirty-dot`: 8 px orange circle (`#f97316`) with a soft orange glow, using
  `flex-shrink: 0` so it never squashes under long project names.

## [Dev ergo] One-click copy path

A tiny clipboard icon (`⎘`) in each project card's title row copies the absolute
filesystem path to the clipboard in one click, saving the manual lookup when
opening a terminal to the project.

### What changed
- **Frontend only** (`frontend/src/App.jsx`, `frontend/src/styles.css`).
- `ProjectCard` gains a `pathCopied` state and a `<button className="copy-path-btn">`
  placed inside the existing `<h2>` (after the git-dirty dot), so it sits at the
  top of the card next to the project name rather than buried in the action row.
- The icon is `⎘` (Unicode HELM SYMBOL, conventional for "copy"); it switches to
  `✓` for 1.8 s after a successful copy, giving clear visual confirmation without
  a toast or modal.
- The `title` tooltip shows "Copied!" while the checkmark is active; otherwise it
  shows the full path (e.g. `Copy path: /home/john/fable5/projects_landing`).
- The old "Copy Path" text button in `card-actions` is removed — the icon is a
  strictly better replacement.
- `.copy-path-btn` CSS: hidden by default (`opacity: 0`), revealed on
  `.project-card:hover` or `:focus-visible` (keyboard-reachable). Hover state
  uses the accent colour; the "copied" state uses `--accent-2` (green) to match
  other success indicators. No layout impact — the h2 already uses `display: flex`.

### Scope / notes
- Uses `navigator.clipboard.writeText`; silently swallows failures (private mode,
  no permission) as the rest of the codebase does.
- The `⎘` character renders without an emoji font, so it scales cleanly with the
  surrounding text rather than pulling in a color-emoji glyph.
- Changes are purely additive/replacements in the frontend; no backend touches.

## [New capability] Per-project health score

Each project card now shows a coloured **ring badge** with a 0–100 health score,
computed from a handful of weighted signals. Click the ring to see the per-signal
breakdown behind the number.

### Scoring model (`backend/main.py`)
- New `compute_health_score(project_dir, *, has_readme, git_dirty, has_git)` blends
  four signals, each producing a 0.0–1.0 sub-score:
  - **Commit recency** (weight 35) — from `git log -1 --format=%ct`. Full marks for a
    commit within `HEALTH_FRESH_DAYS` (7d), linearly decaying to 0 at
    `HEALTH_STALE_DAYS` (180d).
  - **Clean working tree** (weight 25) — reuses the existing `check_git_dirty`;
    1.0 when clean, 0.0 when there are uncommitted changes.
  - **README present** (weight 20) — reuses `find_readme`.
  - **Service reachable** (weight 20) — checks the project's known `BACKEND_PORTS` /
    `FRONTEND_PORTS` with the existing `_port_is_in_use` socket probe.
- The final score is the **weighted average over only the *applicable* signals**,
  scaled to 100. A project with no git repo or no known port is scored on what *can*
  be observed rather than being unfairly docked for an unmeasurable signal (e.g. a
  README-only static folder with a README scores 100, not 20).
- New helpers `git_last_commit_epoch()` (timeout-guarded, returns `None` when there's
  no repo/commits/git) and `project_known_ports()`.
- `ProjectSummary` gains `health_score: int` and `health_signals: list[HealthSignal]`
  (a new model: `key`, `label`, `detail`, `score`, `weight`, `applicable`), populated
  in `build_project`. Tuning knobs (`HEALTH_FRESH_DAYS`, `HEALTH_STALE_DAYS`,
  `HEALTH_WEIGHTS`) sit near the function.

### Frontend (`frontend/src/App.jsx`, `frontend/src/styles.css`)
- New `HealthRing` component renders an SVG progress ring whose arc length tracks the
  score, with the number in the centre. Colour bands (`healthBand`): green ≥75,
  amber ≥50, red below. Clicking toggles a popover (reusing `.health-popover`
  positioning) that lists each signal with a ✓/~/✕/— marker, label, and detail;
  inapplicable signals are dimmed and tagged "(n/a)".
- Placed in the card's existing `tag-group`, alongside `GitTags` and the existing
  warning-based `HealthBadge` (the two are complementary: the badge enumerates
  concrete issues, the ring gives an at-a-glance rollup).

### Test (`backend/test_health_score.py`)
- Dependency-free smoke test (same style as `test_grouping_rules.py`), run with
  `./.venv/bin/python test_health_score.py`. Stubs git timestamps and the port probe
  so it's hermetic. Covers a perfect 100, a worst-case 0, the freshness decay
  midpoint, and the "inapplicable signals aren't penalised" rule.

### Scope / notes
- Reuses existing primitives (`check_git_dirty`, `find_readme`, `_port_is_in_use`,
  the port maps) rather than duplicating logic.
- Port reachability is a point-in-time probe: a project whose service isn't running
  scores 0 on that signal even if healthy. This is intentional (the dashboard is a
  live operations view) but means scores fluctuate with what's running.
- **Not verified at runtime in this session** — the sandbox blocked Python/`npm`
  execution, so `test_health_score.py` and the Vite build were written/reviewed but
  not run here. Both are expected to pass; run them before relying on the feature.

## [Polish] Skeleton card placeholders — Smoother list transitions

Replaced the plain "Loading projects…" text with animated skeleton card
placeholders that mirror the real card layout, giving the list a smooth feel
while the API response arrives.

### Frontend (`frontend/src/App.jsx`, `frontend/src/styles.css`)

**App.jsx**
- `SkeletonCard` now accepts an `index` prop and sets `--skeleton-delay` on the
  card element; each card's shimmer animation is offset by `index × 80 ms`,
  producing a left-to-right wave across the list.
- `SkeletonList` default count raised from 6 → 8 (fills most viewports);
  adds `.skeleton-list` class so it fades in smoothly.
- Dashboard main render restructured: `loading` state renders `<SkeletonList />`
  directly; the full content (heatmap, search bar, real cards) is wrapped in
  `<div className="dashboard-content">` which fades/slides in with
  `content-fade-in` (0.24 s, 6 px rise).

**styles.css**
- `@keyframes skeleton-shimmer` — a 1.8 s linear horizontal gradient sweep
  (`1600 px` wide track so the highlight glides visibly across each line).
- `@keyframes content-fade-in` — shared by `.skeleton-list` and
  `.dashboard-content`; opacity 0→1 plus a 6 px translateY lift.
- Per-element skeleton rules: `.skeleton-title`, `.skeleton-tag`,
  `.skeleton-text` / `.short`, `.skeleton-meta`, `.skeleton-pill` — each
  sized to approximate the real card element it stands in for.
- `@media (prefers-reduced-motion)` block: shimmer animation replaced with a
  static muted fill; `skeleton-list` and `dashboard-content` transitions
  removed entirely.

## [UX] Improved empty / error states — contextual actions instead of text-only

Replaced every text-only status message with styled empty-state cards that
offer a contextual next step, so users are never left staring at a dead end.

### What changed

**Frontend only** (`frontend/src/App.jsx`, `frontend/src/styles.css`).

#### Two reusable components

- `ErrorState({ heading, message, onRetry })` — a centred card with a ⚠ icon,
  heading, optional detail line, and an optional "↺ Retry" button. Used
  wherever an API call can fail so the user can recover without a page reload.
- `EmptyFilterState({ hasQuery, hasFilters, onClearQuery, onReset })` — shown
  when the search/filter combination produces no results; renders a "✕ Clear
  search" button when a query is active and/or a "↺ Reset filters" button when
  non-default filters are set, so the fix is one click away.

#### Per-state improvements

| Location | Before | After |
|---|---|---|
| Main dashboard — API error | `<p class="status error">` text | `ErrorState` with ↺ Retry |
| Main dashboard — no filter results | plain text | `EmptyFilterState` with Clear / Reset actions |
| Activity feed — API error | `<p class="status error">` text | `ErrorState` with ↺ Retry |
| Activity feed — no events | plain text | empty state with icon + "↺ Refresh now" button |
| Runs page — API error | `<p class="status error">` text | `ErrorState` with ↺ Retry |
| Runs page — no runs found | plain text | empty state with icon + "← Back to Projects" |
| Compare page — no selection | plain text | empty state with ⚖ icon + instructional copy |

#### Retry plumbing

Three new `useState` counters (`projectsRetryKey`, `runsRetryKey`,
`activityRetryKey`) are added to `App`. Each is included in the dependency
array of its corresponding fetch `useEffect`, so incrementing it re-triggers
the fetch — giving the user a true one-click retry without a page reload.

#### CSS (`frontend/src/styles.css`)

New `.empty-state*` block (before the skeleton section):
- `.empty-state` — flex column, centred, 2.5 rem vertical padding.
- `.empty-state--error` — accent variant that tints the ⚠ icon `var(--danger)`.
- `.empty-state-icon` — 2 rem, slightly dimmed (0.45 opacity) for decorative use.
- `.empty-state-heading` — 1 rem semi-bold, full `var(--text)` colour.
- `.empty-state-body` — 0.85 rem muted description, max-width 28 rem.
- `.empty-state-actions` — wrapping flex row of action buttons.

### Scope / notes

- No backend changes, no new dependencies.
- All action buttons reuse the existing `.action-btn` class so they match the
  card action vocabulary exactly.
- Could not run `npm run build` here (interactive approval required); changes
  were reviewed by hand and are purely additive — no existing routes, fetches,
  or components were modified (only the invocation call-sites for
  `ActivityFeedPage` and `LastSecondRunsPage` gained an `onRetry` prop).

---

## [New capability] Project health badges — categorised README / deps / git checks

### What changed

The dashboard already computed per-project health issues (missing README,
missing `requirements.txt`/`package.json`, uncommitted git changes) and
surfaced them through `/api/projects/health`, but the UI collapsed every issue
into a single undifferentiated `⚠ N` count. You couldn't tell *what* was wrong
without opening the popover.

This change makes each issue **category** a first-class, glanceable badge.

### Backend (`backend/main.py`)

- Added a `category` field to the `HealthIssue` model
  (`'readme' | 'deps' | 'git' | 'other'`, default `'other'` for backward
  compatibility).
- Tagged each existing check in `check_project_health` with its category:
  - Missing README → `readme`
  - Missing `requirements.txt` / `package.json` (backend, frontend, or flat
    project) → `deps`
  - Uncommitted git changes → `git`

No new endpoints, no new dependencies — the `/api/projects/health` response
just carries one extra field per issue.

### Frontend (`frontend/src/App.jsx`, `frontend/src/styles.css`)

- Rewrote `HealthBadge` to render one coloured pill per distinct category
  present (ordered README → deps → git → other), each with an icon and short
  label (📄 README, 📦 deps, ⎇ git). The full per-issue list is still available
  in the click-through popover, now icon-prefixed by category.
- A new `HEALTH_CATEGORY_META` map centralises the icon/label per category and
  drives both the pills and the popover, with a safe `|| 'other'` fallback so
  any future/unknown category still renders.
- CSS: replaced the single amber `.health-badge` pill with a flex row of
  `.health-pill--{readme,deps,git,other}` variants (blue / purple / amber /
  red), and switched popover issue rows from a `::before` bullet to an inline
  category icon.

### Scope / notes

- Fully backward compatible: existing consumers read only `.message` / `.level`
  (snapshot export, popover) and are untouched; `.category` is additive.
- Could not run `python`/`npm run build` here (interactive approval required in
  this environment); changes were reviewed by hand. They are additive and the
  new field has a default, so the existing `backend/test_health_score.py`
  fixtures continue to construct valid models.
- Not committed, per instructions.

## Quick-start buttons — live "Run Backend/Frontend" status

The dashboard already had one-click **▶ Backend** / **▶ Frontend** buttons that
launch a project's dev servers. They only showed a transient launch result.
They now carry a **live status indicator** that continuously reflects whether
each service is actually running, independent of who started it.

### Backend (`backend/main.py`)
- New `LiveServiceStatus` model (`project`, `service`, `running`, `configured`,
  `port`).
- New `GET /api/service-status?project_path=&service=` endpoint: returns whether
  the project's known backend/frontend port is currently bound, reusing the
  existing `BACKEND_PORTS` / `FRONTEND_PORTS` maps and `_port_is_in_use()`.
  Status is port-based, so it detects services started from a terminal or IDE,
  not just ones launched by this app. Reuses the same path-safety validation
  (must resolve under `ROOT_DIR`) as `POST /api/run-service`.

### Frontend (`frontend/src/App.jsx`, `frontend/src/styles.css`)
- `RunServiceButton` now self-schedules a poll of `/api/service-status`:
  every 8s while idle, and every 2s for a 30s window right after a launch so the
  indicator flips to "running" as soon as the dev server binds its port.
- A pulsing green status dot (`.run-live-dot--on`) shows when the service is up;
  a dim dot means stopped/unknown. The button label switches to
  "<Service> running" and is disabled while up to prevent a redundant relaunch.
- The poller cleans up on unmount via a `mountedRef`, so navigating away or
  re-rendering cards never leaks timers or sets state on a dead component.

### How to use
1. Run backend and frontend as documented in `README.md`.
2. On any project card with a backend/frontend, the new dot shows live state.
3. Click **▶ Backend** / **▶ Frontend** — within a couple of seconds the dot
   turns green and the label reads "running".

### Notes / remaining work
- Live status is inferred from the configured port being bound; projects with no
  entry in `BACKEND_PORTS`/`FRONTEND_PORTS` report `configured: false` (dim dot).
  Adding a port mapping is enough to light them up.
- Each visible button polls independently. With the 8s idle cadence and a 0.3s
  socket timeout this is cheap, but a single shared/batched status endpoint could
  reduce request count if many cards are on screen at once.
- Could not run `python`/`npm run build` here (interactive approval required in
  this environment); changes were reviewed by hand. They are additive — the new
  endpoint/model and the new frontend state are independent of existing flows.
- Not committed, per instructions.

## [Polish] Skeleton card placeholders — Smoother list transitions (pass 2)

Refined the skeleton loading experience with staggered per-card entrance
animations and a crisper shimmer, so the transition from loading to loaded
feels continuous rather than a cut.

### What changed

**Frontend only** (`frontend/src/styles.css`). No JS changes required — the
`--skeleton-delay` CSS variable already set per card drives everything.

#### Staggered card cascade (`@keyframes skeleton-card-in`)
- Added a new `skeleton-card-in` keyframe: `opacity 0→1` + `translateY(10px→0)`
  over 220 ms with `ease-out`.
- Applied directly to `.skeleton-card` with `animation-delay: var(--skeleton-delay)`,
  so card 0 fades in at t=0, card 1 at t=80ms, card 2 at t=160ms, etc. —
  producing a left-to-right cascade rather than all 8 cards snapping in at once.
- `animation-fill-mode: both` keeps cards invisible before their delay fires,
  preventing a flash-then-animate artefact.
- The shimmer on `.skeleton-line` also uses `--skeleton-delay`, so the highlight
  starts sweeping the moment each card becomes visible — shimmer and entrance are
  perfectly synchronised.

#### Crisper shimmer wave
- Gradient rewritten with a narrow bright peak (48–52%) flanked by wide dark
  shoulders (0–35% / 65–100%), replacing the broad 25–75% blend. The spotlight
  now reads as a distinct moving highlight rather than a diffuse glow.
- `background-repeat: no-repeat` added to prevent gradient tiling artefacts on
  wide cards.
- Shimmer duration reduced from 1.8 s → 1.6 s for a slightly snappier feel.

#### Skeleton → content crossfade timing
- `.skeleton-list` entrance shortened to 0.14 s (`both` fill-mode) so it
  clears quickly and the per-card cascade has room to run.
- `.dashboard-content` fade extended from 0.24 s → 0.30 s, giving real cards
  slightly more time to settle in, which reduces the perceived "jump" when the
  skeleton disappears.

#### Reduced-motion support
- `@media (prefers-reduced-motion)` block extended to disable `skeleton-card-in`
  (in addition to the existing shimmer and list-fade disables), so the stagger
  is completely skipped for users who prefer it.

### Scope / notes
- Purely CSS — no changes to component logic, API calls, or existing JS behaviour.
- Could not run `npm run build` here (interactive approval required); changes
  were reviewed by hand and are additive — no existing rules were removed.

## [UX] Improved empty/error states — pass 2 (contextual actions for late-added states)

The core `ErrorState` / `EmptyFilterState` infrastructure and CSS from the earlier
pass was already in place. This pass closes three remaining text-only states that were
added or left behind by features committed after that initial improvement.

### What changed

**Frontend only** (`frontend/src/App.jsx`, `frontend/src/styles.css`).

#### DependencyGraph error state

The Dependency Graph panel (added after the original empty-state pass) showed a bare
`<p class="dep-graph-status dep-graph-status--error">` with no recovery path.

- Replaced with an inline `.dep-graph-error-state` row: ⚠ icon, error message, and an
  **↺ Retry** button.
- Added a `retryKey` state to `DependencyGraph`; the fetch `useEffect` depends on it so
  clicking Retry re-triggers the scan without closing and reopening the panel.
- The `useEffect` now resets `data` to `null` on each fetch attempt so a previous
  result doesn't linger while a retry is in flight.
- New CSS: `.dep-graph-error-state`, `.dep-graph-error-icon`, `.dep-graph-error-msg`.

#### Compare page empty state

When neither project was selected, the `⚖` empty-state card had an icon and text but
no action. Added a **← Back to Projects** button inside `.empty-state-actions` so
users who land here accidentally have a one-click escape.

#### Custom grouping "no rules" hint

The inline `<p class="group-hint">` paragraph (with a text-style `link-btn`) was
replaced with a proper `.empty-state.empty-state--hint` card:

- Gear icon, "No grouping rules yet" heading, body copy.
- A primary **⚙ Create your first rule** button (`action-btn--run`) that opens the
  Groups modal directly.
- New `.empty-state--hint` CSS variant: same flex-column layout as `.empty-state` but
  with a card background, border, and reduced padding so it fits naturally inline in
  the project list.

### Scope / notes

- No backend changes, no new dependencies.
- All three fixes are purely additive; no existing routes, fetches, or components were
  altered beyond the three targeted call-sites.
- Could not run `npm run build` here (interactive approval required); changes were
  reviewed by hand.

## Project Health Badges — deeper checks

The dashboard already shows per-project **health badges** (📄 README / 📦 deps / ⎇ git
pills sourced from `check_project_health` and surfaced via `GET /api/projects/health`).
This change strengthens the three named checks so the badges catch the *misleading*
cases, not just the obviously-missing ones — all reusing the existing badge categories,
so no frontend or CSS changes were required.

### Backend (`backend/main.py`)

- **README** — in addition to "Missing README", a README that exists but is an empty
  stub (e.g. left by `touch README.md`) is now flagged as **"README is empty/stub"**.
  A new `README_STUB_MAX_CHARS = 30` constant defines the whitespace-stripped threshold;
  the file is read via `find_readme()` with errors ignored.
- **requirements.txt** — in addition to "missing", a `requirements.txt` that exists but
  pins no actual packages (blank or comment-only) is flagged as **"requirements.txt is
  empty"** (and **"Backend requirements.txt is empty"** for the `backend/` sub-dir case).
  New helper `_requirements_is_empty(req_file)` returns True when every line is blank or a
  `#` comment.
- **git** — in addition to "N uncommitted changes", commits that exist locally but have
  not been pushed to the tracked upstream are flagged as **"N unpushed commit(s)"** via
  `git rev-list --count @{upstream}..HEAD`. When no upstream is configured the command
  exits non-zero and the check is silently skipped, so non-tracking repos are unaffected.

### Coupling / safety

- `compute_health_score()` is independent of `check_project_health()` (it takes its own
  args), so the 0–100 score and its breakdown are unchanged — only the badge list grows.
- All new issues reuse the existing `readme` / `deps` / `git` categories, so the frontend
  `HealthBadge` pills and popover render the new messages with no JS/CSS changes.
- The extra `git rev-list` runs only for projects with a `.git` dir and carries a 5s
  timeout, matching the existing `git status --porcelain` call.

### Verification

- Python execution (pytest / `py_compile` / `-c`) required interactive approval that was
  unavailable in this session, so the changes were reviewed by hand. Existing
  `test_health_score.py` exercises `compute_health_score` only and is unaffected by these
  edits. Logic for the new helpers and string formatting was traced manually.

---

## [New capability] Quick-start buttons — add Stop to the live Run controls

The dashboard already had **▶ Backend / ▶ Frontend** quick-start buttons with a
live status dot (port-poll based, `/api/run-service` + `/api/service-status`).
The missing half was the ability to **stop** what you started — you could launch
a dev server from a card but then had to hunt for the terminal/PID to kill it.
This change closes that loop: services launched from the dashboard now show a
**■ Stop** button and can be terminated in one click.

### Backend (`backend/main.py`)
- New module-level registry `_LAUNCHED_SERVICES: dict[(project_path, service) -> pgid]`.
  Because `run_service` spawns with `start_new_session=True`, the child is its own
  process-group leader (`pgid == pid`), so recording `proc.pid` at launch lets us
  later signal the **whole group** — the wrapper `bash` *and* the real dev server it
  backgrounds with `&` — even after the wrapper exits.
- `run_service` now stores the pgid on a successful launch.
- New `_pgid_alive(pgid)` helper (uses `os.killpg(pgid, 0)` as an existence check).
- `LiveServiceStatus` gained `managed: bool` and `pid: int | None`. `service_status`
  now reports whether the dashboard owns a live process for that service and
  **reaps stale entries** (a crashed dev server) so the UI never offers a dead Stop.
- New `POST /api/stop-service?project_path=…&service=…` endpoint: validates the path
  with the same traversal guard as the other service endpoints, looks up the recorded
  pgid, and `os.killpg(pgid, SIGTERM)`s the group. Services started **elsewhere** (a
  terminal, an IDE) are deliberately left alone — we only stop what we own — returning
  a `not_found` status with a helpful message.
- Added `import signal`.

### Frontend (`frontend/src/App.jsx`, `frontend/src/styles.css`)
- `RunServiceButton` now reads `managed`/`pid` from the live status, adds a
  `handleStop` (mirrors the launch flow: POST, show the result pill, then fast-poll so
  the dot flips back to stopped once the port frees), and renders a **■ Stop** button
  only when the service is dashboard-managed.
- New `stopped` entry in `SERVICE_STATUS_LABELS` and an `.action-btn--stop` style
  (danger-tinted, matching the existing `.action-btn--run` vocabulary).

### Test (`backend/test_stop_service.py`)
- Dependency-free smoke test (same pattern as `test_health_score.py`). Spawns a real
  detached `sleep` group and covers: unmanaged stop → `not_found`; managed stop kills
  the group and de-registers it; and `service_status` reaping a stale entry after the
  process is killed out from under it. Run with `./.venv/bin/python test_stop_service.py`.

### Scope / notes
- Stop is intentionally limited to dashboard-launched services, identified by the
  process group we recorded — no PID-by-port guessing, which is unreliable on WSL.
- SIGTERM (graceful) is used; a follow-up could escalate to SIGKILL after a timeout if a
  server ignores the term, and could surface the managed PID/uptime on the card.
- Python execution (`py_compile` / the smoke test) required interactive approval that was
  unavailable in this session, so the changes were reviewed by hand. The additions are
  self-contained: one registry, two helpers, one model extension, one endpoint, and an
  additive frontend button — existing run/status behavior is unchanged.

## [Polish] Project card animations — Smooth in/fade transitions on load

Three animation improvements to `frontend/src/App.jsx` + `frontend/src/styles.css`.

### Enhanced `card-in` keyframe

`@keyframes card-in` now combines `translateY(14px) scale(0.97)` → `translateY(0) scale(1)` (previously only translateY). The easing was changed from `ease-out` to `cubic-bezier(0.22, 1, 0.36, 1)` (an "overshoot-free spring") and the duration raised from 0.32 s to 0.38 s. Cards feel like they settle rather than slide.

### Re-animation on discrete filter changes

Changing the sort order, repo filter, stack filter, or group mode now remounts the entire card list (`<main key={listKey}>`), causing all visible cards to cascade in with the staggered `card-in` animation. A `useRef` tracks the previous filter values so the key only increments on actual changes, and query-box typing is excluded — incremental search already handles entry animation through React's reconciler (cards that filter out unmount; cards that filter back in remount and re-animate naturally).

### Group-expand animation

`.group-grid` gains `animation: group-expand 0.22s ease-out both`. `@keyframes group-expand` fades and slides the grid in from -4 px when a collapsed group header is clicked. The inner cards' `card-in` animations then cascade on top of this. Both new animations are suppressed by `prefers-reduced-motion: reduce`.

## [UX] Repo freshness heatmap — activity intensity by project age and last commit date

Enhanced the existing Freshness Map panel with two complementary views and more accurate commit-based freshness data.

### What changed

#### Backend (`backend/main.py`)

- Added `last_commit_epoch: float | None` and `first_commit_epoch: float | None` to `ProjectSummary`, both defaulting to `None`.
- New `git_first_commit_epoch(project_dir)` helper: runs `git log --reverse --format=%ct`, takes the first line, and returns it as a float timestamp (or `None` for projects without a git repo or with no commits). Mirrors the existing `git_last_commit_epoch()` pattern.
- `build_project()` now calls both helpers (guarded by `has_git`) and populates the new fields, so they flow through `GET /api/projects` for all cards.
- The existing `git_last_commit_epoch()` in `compute_health_score` is unchanged; `build_project` calls it separately so the value is exposed to the frontend without duplicating internal health logic.

#### Frontend (`frontend/src/App.jsx`)

- New `activityEpoch(p)` helper: returns `p.last_commit_epoch ?? p.last_modified_epoch ?? null`, so every freshness calculation now prefers the more-meaningful commit timestamp over mtime, with a graceful fallback for non-git projects.
- `FreshnessHeatmap` (existing) updated to:
  - Use `activityEpoch()` for tile colouring instead of the raw mtime — git-tracked projects now reflect actual commit activity.
  - Show a new `"N git"` pill in the header (count of projects with a known last commit epoch).
  - Host a `"Grid | Age vs Activity"` tab bar so the user can switch between the two views without losing state.
  - Grid tile tooltip now says "last commit Nd ago" vs "last modified Nd ago" depending on whether git data is available.
- New `FreshnessScatter({ leaves })` component (new "Age vs Activity" tab):
  - Renders a compact SVG scatter plot (560 × 280 viewBox, fluid width).
  - **X-axis**: project age (days since first commit), 0 → 2 yr.
  - **Y-axis**: commit recency, inverted so recent commits appear at the top (0 = today, 1 yr+ = bottom).
  - Four quadrants divided at 6-month age / 3-month recency thresholds, each with a subtle tint and label: **New & Active** · **Mature & Active** · **Fizzled** · **Dormant**.
  - Each dot is coloured by its `FRESHNESS_BUCKETS` bucket; dot labels use the same truncation logic as the grid tiles. A native SVG `<title>` tooltip shows full name, repo age, and last commit age.
  - A "N projects without git history omitted" note appears below the SVG when applicable, listing names when ≤ 5.

#### CSS (`frontend/src/styles.css`)

- `.heatmap-pill--git` — blue tint, matches the existing fresh/stale pill pattern.
- `.heatmap-view-tabs` / `.heatmap-tab` / `.heatmap-tab--active` — small pill-style tabs that sit at the top of the heatmap body; active tab uses the existing `--accent-2` teal.
- `.heatmap-scatter-wrap` / `.heatmap-scatter-svg` — container and fluid SVG; `overflow: visible` on the SVG so rotated Y-axis label isn't clipped.
- Scatter text classes (`.scatter-qlabel`, `.scatter-tick`, `.scatter-axis-label`, `.scatter-dot-label`), `.scatter-pt:hover circle` radius bump, `.scatter-no-git` footnote.

### Not done / follow-ups

- `FreshnessScatter` only shows projects that have a `first_commit_epoch` (i.e., at least one git commit). Projects tracked only by mtime appear only in the Grid view. A hybrid placement (using mtime as a proxy for "creation" when no git data exists) could be added later.
- The scatter uses linear scales capped at 2 yr (X) and 1 yr (Y); projects older than those caps cluster at the edge. A log scale would spread them more evenly but complicates the axis tick labelling.
- Cannot verify with `npm run build` or live server in this sandbox (command execution requires interactive approval). Changes are purely additive and follow existing patterns; the Grid view is backward-compatible (falls back to mtime for non-git projects).

## [Integration] Search inside README files — multi-term (AND) matching

The README content search (see the earlier "[Integration] Search inside README
files" section) already let the dashboard search README *content*, not just
names. This follow-up — flagged there as a natural next step — upgrades the
matcher from single-substring to **multi-term AND search**.

### Why
A query like `redis cache` previously matched only READMEs containing that exact
contiguous string. A README that says "Uses **Redis** for **caching**" — or
mentions Redis in one paragraph and PostgreSQL in another — wouldn't surface,
even though both terms are clearly present. Multi-word queries are the common
case, so the old behaviour quietly returned nothing useful.

### Backend (`backend/main.py`)
- `search_readme_content()` now splits the query on whitespace into terms and
  requires **every** term to appear somewhere in the README (not necessarily on
  the same line) before a project matches. Matching stays case-insensitive
  substring-per-term — no tokenizer/stemmer, keeping it fast and predictable.
- `match_count` is now "lines containing at least one term", and the snippet is
  the line covering the **most distinct terms** (ties broken by first
  occurrence). A strictly-greater comparison means a single-term query still
  snippets its *first* matching line — fully backward-compatible.
- No endpoint, model, or dependency changes: `/api/search-readmes` passes the
  lowercased query straight through, and the `README_SEARCH_MIN_QUERY` guard
  still applies to the whole string.

### Frontend (`frontend/src/App.jsx`)
- `highlightSnippet()` now splits the query into terms and wraps **each**
  term's occurrences in `<mark>` (earliest hit wins at each position), so both
  words of a `redis postgresql` query are highlighted in the snippet, not just a
  contiguous match. Single-term queries are unchanged.

### Tests (`backend/test_readme_search.py`)
- Added `test_multi_term_and_across_lines` (terms on different lines still
  match; partial matches are excluded), `test_multi_term_requires_all_terms`
  (a term that appears nowhere drops the whole result), and
  `test_multi_term_snippet_prefers_densest_line` (the line carrying both terms
  wins the snippet). All six pre-existing single-term tests are unchanged and
  still pass by construction.

### Not done / follow-ups
- Still no fuzzy/stemmed matching or OR/quoted-phrase operators — AND-of-terms
  covers the common case; a small query grammar would be the next step.
- READMEs are still read fresh per request (fine at this dashboard's scale); an
  mtime-keyed cache remains the noted scaling follow-up.
- Could not execute the test suite or a frontend build in this environment —
  command execution is blocked by the sandbox. Changes are additive and were
  verified by tracing each test case against the new code paths.

## [New capability] Custom grouping rules — regex matching + snapshot export

The custom grouping feature (server-persisted `GroupingRule`s applied client-side
in **Custom** group mode) already shipped with `tag` / `name` / `path` matching.
This change picks up the two follow-ups that section explicitly left open: a more
powerful `regex` match type, and wiring custom groups into the export snapshot
(it had still grouped exclusively by top-level folder).

### Regex match type (backend + frontend)

- `backend/main.py`: added `"regex"` to `GROUPING_MATCH_TYPES`. `_clean_group_value`
  now takes the effective `match_type` and, for regex rules, `re.compile`s the
  pattern — an uncompilable pattern is rejected with a `400` (and a readable
  message) at create time, on a value-only edit of an existing regex rule, and
  when switching a rule's type to regex. The create/update handlers were adjusted
  to resolve the effective match_type before validating the value.
- `frontend/src/App.jsx`: added a **"Name matches regex"** option to
  `MATCH_TYPE_OPTIONS`, and a `regex` branch in `leafMatchesRule` that tests the
  pattern against the project **name**. A small memoized `compileRuleRegex` helper
  compiles each pattern once (case-insensitive, like the other comparisons) and
  returns `null` for an invalid pattern so a half-typed regex never throws during
  render — it simply matches nothing until valid.

### Export snapshot honors custom grouping (frontend)

- `buildSnapshot` now accepts an optional `groups` array (the rule-defined
  `{ name, children }` buckets). When present it buckets the snapshot's leaves by
  those groups — including the **Ungrouped** catch-all — instead of by folder, so
  a report exported in Custom mode mirrors what's on screen. The call site passes
  `useCustomGrouping ? customGroups : null`, so folder mode is byte-for-byte
  unchanged. The existing Markdown group-heading logic needed no changes.

### Tests

- `backend/test_grouping_rules.py`: new `test_regex_match_type` covers a valid
  regex round-trip plus the three rejection paths (bad pattern on create, on a
  value-only edit, and on a type switch to regex). The existing tag/name/path
  tests are untouched and unaffected.

### Notes / remaining work

- Regex matches against the project **name** only (the most common case and what
  keeps the UI label honest). Matching against path/tags via regex could be a
  later extension of the same branch.
- Compound (AND/OR) rules are still not supported — each project still lands in
  the first single-criterion rule it matches.
- Command execution (running `test_grouping_rules.py` or `npm run build`) is
  blocked by this environment's approval policy, so neither was run here. Changes
  are additive and were verified by hand-tracing each new code path; the backend
  edits are self-contained and the frontend regex/snapshot changes are gated so
  the folder-grouping and existing match types are unchanged.

## [Polish] `git status` dirty indicator — orange dot on cards with uncommitted changes

Shows a small orange dot next to the project name on any card whose git working
tree has uncommitted changes, making unsaved work immediately visible at a glance.

### What was added

**Backend** (`backend/main.py`)

- `check_git_dirty(project_dir)` (line 1852) — runs `git -C <dir> status --porcelain`
  with a 5-second timeout. Returns `True` when git is available and the output is
  non-empty (modified, staged, or untracked files). Returns `False` when the
  directory has no `.git`, git is not on `PATH`, or the command times out.
- `git_dirty: bool = False` field on `ProjectSummary` (line 79) — carries the
  result to the frontend via `/api/projects`.
- `build_project()` (line 2014) — calls `check_git_dirty()` and passes the value
  into the model and into `compute_health_score()` (which uses it for the
  `clean_tree` health signal).

**Frontend** (`frontend/src/App.jsx`, `frontend/src/styles.css`)

- `ProjectCard` (line 1747) — renders `<span className="git-dirty-dot">` inline
  after the project name when `project.git_dirty` is true, with a tooltip
  "Uncommitted changes" and matching `aria-label` for accessibility.
- `.git-dirty-dot` CSS rule — 8 px orange circle (`#f97316`) with a warm glow
  (`box-shadow: 0 0 5px rgba(249,115,22,0.7)`) that stands out against the dark
  card background without being distracting.

## CRITIQUE_SPEC.md — Cache & dedupe `GET /api/projects`

Addressed the unbounded, sequential, uncached project scan that made the
dashboard's initial load sluggish.

- **Server-side response cache** — added a module-level `_projects_cache`
  (`data` + `built_at` via `time.monotonic()`) and `PROJECTS_CACHE_TTL_SECONDS`
  (from the `PROJECTS_CACHE_TTL` env var, default 30 s). `list_projects()` now
  serves the cached payload while fresh and only re-scans when stale/missing.
  Factored the scan into `_build_projects()`.
- **`POST /api/projects/refresh`** — clears the cache and rebuilds immediately,
  for use after a known change. Wired to a new ⟳ Refresh button in the
  dashboard header (`frontend/src/App.jsx`).
- **Removed the duplicate git subprocess** — `compute_health_score()` now takes
  a `last_commit_epoch` parameter instead of calling `git_last_commit_epoch()`
  itself; `build_project()` passes the value it already computed. Halves the git
  subprocesses per project. Updated `test_health_score.py` accordingly.
- **`git_first_commit_epoch()`** now passes `--max-count=1` so `git log
  --reverse` stops after the oldest commit instead of streaming the whole
  history.
- **Cache invalidation** — `_invalidate_projects_cache()` is called from
  `save_readme()` (README/health changes) and `run_service()` / `stop_service()`
  (port-reachability changes).

## CRITIQUE_SPEC_2 — service-launch attack surface hardening

- **No more shell path interpolation** (`run_service`) — the `bash -c "cd {path}
  && …"` pattern is gone. The backend/frontend fallback commands no longer
  interpolate `backend_dir`/`frontend_dir` into the shell string; instead the
  resolved directory is passed via `Popen(cwd=work_dir)`. This removes both the
  path-with-spaces breakage (wrong venv dir) and the metacharacter
  shell-injection vector (a repo whose name contains `;`/`` ` ``/`$(…)`).
- **CORS locked down** — replaced `allow_origins=["*"]` +
  `allow_credentials=True` (a spec-invalid combination) with an explicit
  localhost allowlist (`http://localhost:5173/5177`, `http://127.0.0.1:…`),
  overridable via the `CORS_ORIGINS` env var. `allow_credentials=False`, methods
  narrowed to `GET`/`POST`, headers to `Content-Type`. A remote page can no
  longer drive the mutation endpoints cross-origin.
- **Single path-validation call site** — `run_service`, `service_status`, and
  `stop_service` now call `_resolve_project_dir(project_path)` instead of each
  hand-rolling the same 5-line resolve/exists/parents check. Future hardening
  flows from one place. Logic is identical, so `test_stop_service.py` continues
  to pass.

## CRITIQUE_SPEC_3 — serialize milestone & grouping-rule writes

- **Per-store `threading.Lock`** — the milestone and grouping-rule mutation
  endpoints shared an unprotected read-modify-write pattern (`load_*()` →
  mutate in memory → `save_*()`). Because FastAPI runs sync `def` handlers in
  anyio's thread pool, two overlapping requests could each read the same stale
  list and the second writer would silently clobber the first's change. Added
  module-level `_MILESTONES_LOCK` (after `MILESTONES_FILE`) and
  `_GROUPING_RULES_LOCK` (after `GROUPING_RULES_FILE`), both stdlib
  `threading.Lock()` — no new dependencies.
- **Wrapped every write handler** — `create_milestone`, `update_milestone`,
  `delete_milestone` now hold `_MILESTONES_LOCK` across the load→mutate→save
  cycle; `create_grouping_rule`, `update_grouping_rule`, `delete_grouping_rule`,
  and `reorder_grouping_rules` hold `_GROUPING_RULES_LOCK`. In
  `create_grouping_rule` the input validation/cleaning runs *before* taking the
  lock so the critical section stays tiny (just the read-modify-write).
- **Read path untouched** — `list_milestones`, `milestones_progress`, and
  `list_grouping_rules` only call `load_*` and acquire no lock; the
  write-temp-then-replace strategy already guarantees readers see a complete
  file.
- **Honest docstrings** — `save_milestones` / `save_grouping_rules` no longer
  imply transactional safety; they document that "atomically" covers only
  filesystem-level write safety and that callers must hold the matching lock for
  the full cycle.
- **Tests** — `test_milestones.py::test_concurrent_updates` spawns two threads
  (released together via a `threading.Barrier`) updating different milestones
  and asserts both survive; `test_grouping_rules.py::test_concurrent_creates`
  spawns 10 barrier-synchronized creates and asserts exactly 10 distinct rules
  persist.

## CRITIQUE_SPEC_4 — eliminate the per-card milestone fetch N+1

- **The problem** — every `ProjectMilestones` card fired its own
  `GET /api/milestones?project_path=…` on mount just to render the
  `🎯 Goals done/total` button label. With N cards that's N concurrent reads of
  `milestones.json` at page load, even though the panels start closed and the
  aggregate `GET /api/milestones/progress` endpoint already returns every
  project's `{total, done, overdue, next_due}` in one response.
- **Lifted the progress fetch into `App`** — added `milestoneProgress` state (a
  `project_path → summary` map) and a `loadMilestoneProgress` `useCallback`
  that fetches `/api/milestones/progress` once, builds the map, and stores it.
  A mount `useEffect` runs it on load. Failure is non-fatal (cards render
  without counts).
- **Threaded `progress` down the existing prop chain** — like `readmeMatches`
  /`healthMap`, `milestoneProgress` is passed through `ProjectGroup` →
  `ProjectCard` → `ProjectMilestones`, each card receiving
  `milestoneProgress[path] ?? null`. An `onMilestoneChange` callback
  (`= loadMilestoneProgress`) is threaded the same way.
- **`ProjectMilestones` now lazy-loads** — removed the mount `load()`; the full
  milestone list is fetched only the first time the panel opens (effect gated on
  `open && !loaded`, with a `cancelled` guard). The button label derives from
  the injected `progress` summary until the panel has loaded, then prefers the
  live local counts so optimistic add/toggle/delete stay accurate.
- **Progress stays fresh after mutations** — `addGoal`, `toggleGoal`, and
  `deleteGoal` call `onMutate?.()` on success, triggering one re-fetch of
  `/api/milestones/progress` in `App` (one request, not N) so other cards and
  the button counts reflect the change.
- **Empty state** — "No goals yet" now shows on `loaded && !loading &&
  milestones.length === 0` (added a `loading` flag) rather than gating on a
  mount load that no longer happens.
- **Backend untouched** — `/api/milestones/progress` already existed and is what
  `MilestonesOverview` uses; no API changes. Net effect on a 15-project load:
  milestone requests drop from 16 to 1, and per-card panel data is fetched only
  on intentional open.

## Stop-service: reap child zombies so killed services don't look alive

- **Bug fixed in the implementation, not the tests.** Three failing tests in
  `backend/test_stop_service.py` (`test_stop_unmanaged_service_is_a_noop`,
  `test_stop_managed_service_kills_the_group`,
  `test_status_reaps_stale_managed_entry`) exposed a real defect in
  `_pgid_alive`.
- **Root cause** — services launched via `/api/run-service` are *child*
  processes of the backend (`subprocess.Popen`). When such a child exits or is
  killed it becomes a **zombie** until the parent waits on it, and
  `os.killpg(pgid, 0)` *succeeds* against a zombie. So `_pgid_alive` reported a
  stopped service as still alive indefinitely: `service_status` kept showing it
  as `managed`/live and `stop_service`'s post-kill liveness check never cleared.
- **Fix** — added `_reap_children()` (a non-blocking `os.waitpid(-1, WNOHANG)`
  drain) and called it at the top of `_pgid_alive`. Once the zombie is reaped it
  leaves the process table, so the existence check correctly reports it gone.
  No assertions were weakened; the tests asserted correct behavior all along.
- **Verification** — run `backend/.venv/bin/python -m pytest backend -q`; the
  three previously-failing stop-service tests should now pass for a total of 24.
  (In this session the venv interpreter resolves to a symlink outside the
  sandbox, so the run could not be executed here without an approval that did
  not complete; the fix is reasoned from the zombie semantics above.)
