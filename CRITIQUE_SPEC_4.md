# Critique & Spec 4

## Criticism

**`ProjectMilestones` fires one `GET /api/milestones?project_path=…` request per card on mount — an O(N) fan-out of redundant disk reads — when the backend already exposes a single-call summary endpoint that makes all of them unnecessary.**

### The N+1 fetch pattern (frontend/src/App.jsx:1520–1535)

Every `ProjectMilestones` component mounts and immediately fires a per-project HTTP request:

```js
// App.jsx:1520–1535 — runs for every rendered project card on page load
const load = useCallback(async () => {
    const res = await fetch(
        `${API_BASE}/api/milestones?project_path=${encodeURIComponent(project.path)}`,
    );
    setMilestones(await res.json());
}, [project.path]);

useEffect(() => { load(); }, [load]);
```

The **only** reason this fires on mount is to populate the button label `"🎯 Goals done/total"` — the panel itself is closed. With N project cards visible, the page fires N simultaneous requests at startup.

### What each backend request does (main.py:1564–1581)

Each `GET /api/milestones?project_path=…` call:

| Step | Cost |
|---|---|
| `_resolve_project_dir(project_path)` | `Path.resolve()` + `os.stat()` (filesystem call) |
| `load_milestones()` | Reads entire `milestones.json` from disk |
| In-memory filter | Scans all milestones to find those belonging to this project |

With N=15 projects this is **15 independent reads of the same file**, all racing concurrently at page load. None of these reads is cached. In contrast to the sequential scan criticised in CRITIQUE_SPEC.md, this is a concurrent fan-out: all 15 requests start simultaneously, saturating the thread pool with identical disk reads.

### The summary endpoint already exists and is unused here (main.py:1584–1591)

`GET /api/milestones/progress` reads `milestones.json` **once** and returns every project's `{ total, done, overdue, next_due }` in a single response. `MilestonesOverview` (the sidebar overview panel, App.jsx:2434–2442) already uses this endpoint correctly:

```js
// App.jsx:2437 — one request serves all projects in the overview panel
fetch(`${API_BASE}/api/milestones/progress`)
```

But the per-card `ProjectMilestones` component duplicates this work N times. The data it needs for the button label (`total`, `done`, `overdue`) is a strict subset of what `milestones/progress` returns. The full milestone list (title, due date, individual done flags) is only needed when the panel is **opened** — and that is a user-triggered, intentional interaction, not a page-load event.

### Concrete impact

On a 15-project dashboard:

| What fires | Count | Backend disk reads of milestones.json |
|---|---|---|
| `GET /api/projects` (initial load) | 1 | 0 |
| `GET /api/milestones?project_path=…` (one per card) | 15 | 15 |
| `GET /api/milestones/progress` (MilestonesOverview) | 1 | 1 |
| **Total on page load** | **17** | **16** |

With the fix described below: **2 requests (projects + milestones/progress), 1 disk read**.

---

## Spec

### Goals

1. Reduce milestone-related requests on dashboard load from O(N) to O(1).
2. Make the per-card milestone panel **lazily** fetch full milestone data only when the user opens it.
3. Keep the button label (`done/total`, overdue indicator) accurate without a per-card fetch.
4. Make no changes to the backend — `GET /api/milestones/progress` already exists and is correct.

### Approach

**Step 1 — Lift the progress fetch into `App`**

`App` already fetches several bulk payloads on load (`/api/projects`, `/api/activity`, `/api/last-second-runs`). Add `GET /api/milestones/progress` to this group:

```js
// In App(), alongside other startup fetches
const [milestoneProgress, setMilestoneProgress] = useState({});  // keyed by project.path

useEffect(() => {
    fetch(`${API_BASE}/api/milestones/progress`)
        .then((r) => r.ok ? r.json() : Promise.reject(r.status))
        .then((rows) => {
            const map = {};
            for (const row of rows) map[row.project_path] = row;
            setMilestoneProgress(map);
        })
        .catch(() => {});  // non-fatal: cards render without counts
}, []);
```

This replaces the N per-card fetches with a single request.

**Step 2 — Pass progress as a prop to `ProjectMilestones`**

Thread `milestoneProgress[project.path]` (or `null` if absent) down to each card and into `ProjectMilestones`:

```js
// In the card renderer:
<ProjectMilestones project={p} progress={milestoneProgress[p.path] ?? null} />
```

**Step 3 — `ProjectMilestones` uses the prop for the button label; fetches lazily**

Remove `load()` from `useEffect` on mount. Only fetch the full milestone list when the panel opens:

```js
function ProjectMilestones({ project, progress }) {
    const [open, setOpen] = useState(false);
    const [milestones, setMilestones] = useState([]);
    const [loaded, setLoaded] = useState(false);

    // Derive button label from the injected progress summary (no fetch needed).
    const total = progress?.total ?? 0;
    const doneCount = progress?.done ?? 0;
    const overdue = progress?.overdue ?? 0;

    // Only fetch full items when the panel is opened for the first time.
    useEffect(() => {
        if (!open || loaded) return;
        fetch(`${API_BASE}/api/milestones?project_path=${encodeURIComponent(project.path)}`)
            .then((r) => r.ok ? r.json() : Promise.reject())
            .then((items) => { setMilestones(items); setLoaded(true); })
            .catch(() => setLoaded(true));
    }, [open, loaded, project.path]);
    …
```

After a milestone is added, toggled, or deleted, the component updates its local `milestones` list optimistically (as it does today) and the `progress` prop becomes stale. Reload the progress map in `App` after any mutation — a single `POST` or `PATCH` or `DELETE` to milestones can trigger a re-fetch of `milestones/progress` (one request, not N).

### Specific changes

| File | Change |
|---|---|
| `frontend/src/App.jsx` | Add `milestoneProgress` state (`{}`) and a startup `useEffect` that fetches `GET /api/milestones/progress`, builds a `project_path → MilestoneProgress` map, and stores it |
| `frontend/src/App.jsx` | After any milestone mutation (create / toggle / delete), re-fetch `GET /api/milestones/progress` and update `milestoneProgress` |
| `frontend/src/App.jsx` | Pass `progress={milestoneProgress[p.path] ?? null}` into each `<ProjectMilestones>` invocation |
| `frontend/src/App.jsx` | In `ProjectMilestones`: add `progress` prop; derive `total`, `doneCount`, `overdue` from it instead of from local `milestones` state for the button label |
| `frontend/src/App.jsx` | In `ProjectMilestones`: remove `load()` from the mount `useEffect`; replace with a lazy `useEffect` gated on `open && !loaded` |
| `frontend/src/App.jsx` | In `ProjectMilestones`: remove the `loaded` guard from the "No goals yet" empty state — show it whenever `open && milestones.length === 0 && !loading` |
| `backend/main.py` | No changes required |

### Acceptance criteria

1. Opening browser DevTools → Network on a fresh page load shows **zero** requests to `/api/milestones?project_path=…` before any goals panel is opened.
2. One request to `/api/milestones/progress` fires on page load and its response is used to render all button labels correctly.
3. Opening a project's goals panel fires exactly one `GET /api/milestones?project_path=…` request (not on every subsequent open — the items are cached in component state until the component unmounts).
4. After toggling a milestone done/undone, the button label updates to reflect the new count without a page reload.
5. A project with no milestones shows no count on the button; a project with 3 of 5 done shows "Goals 3/5" — both derived from the progress prop, not a local fetch.
6. The `MilestonesOverview` sidebar panel is unaffected (it already uses `milestones/progress` independently).
