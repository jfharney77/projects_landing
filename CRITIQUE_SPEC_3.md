# Critique & Spec 3

## Criticism

**The `milestones.json` and `grouping_rules.json` mutation endpoints share no lock, so concurrent requests silently corrupt stored data.**

FastAPI runs synchronous `def` route handlers in `anyio`'s thread pool (up to 40 workers by default). Every mutable endpoint for milestones and grouping rules follows the same unprotected read-modify-write pattern:

```python
milestones = load_milestones()   # 1. read entire list from disk
for m in milestones:             # 2. find and modify one entry in-memory
    if m.get("id") == milestone_id:
        m["done"] = True
save_milestones(milestones)      # 3. write entire list back to disk
```

There is no lock, no transaction, and no optimistic-concurrency check. When two requests overlap — two browser tabs, rapid successive clicks, or any frontend polling that fires concurrently with a user action — the sequence is:

| Thread A: `PATCH /api/milestones/id-1` | Thread B: `PATCH /api/milestones/id-2` |
|---|---|
| `load_milestones()` → `[{id-1, done:False}, {id-2, done:False}]` | `load_milestones()` → `[{id-1, done:False}, {id-2, done:False}]` |
| Sets `id-1.done = True` in its local copy | Sets `id-2.done = True` in its local copy |
| `save_milestones([{id-1, done:True}, {id-2, done:False}])` | `save_milestones([{id-1, done:False}, {id-2, done:True}])` |

Whichever thread writes second silently overwrites the other's changes. One user action is lost with no error, warning, or indication — the data simply reverts on the next page load.

The docstring `Atomically persist milestones to disk (write-temp-then-replace)` (line 1516) describes only filesystem-level atomicity (no partial writes). It does not protect the read-modify-write cycle that spans `load_milestones()` through `save_milestones()`.

The same bug affects all four grouping-rule write endpoints (`POST`, `PATCH`, `DELETE`, `PUT /reorder`) at lines 1776–1851, which share the identical `load_grouping_rules()` / `save_grouping_rules()` pattern. An `POST /api/grouping-rules` call concurrent with a `PUT /api/grouping-rules/reorder` can silently drop the new rule entirely — the reorder reads the old list, writes it back, and the new rule (written by the POST) is gone.

---

## Spec

### Goals

1. Ensure milestone and grouping-rule writes are serialized — no two in-flight write handlers can read the same stale list and overwrite each other's changes.
2. Require no additional Python dependencies (no external lock libraries, no database).
3. Leave the read path (`GET` endpoints) unblocked — reads must never wait for an unrelated write.

### Approach

**Add a per-store `threading.Lock`**

Python's `threading.Lock` is the minimal, zero-dependency fix for in-process thread contention. Since FastAPI runs sync handlers in `anyio`'s thread pool (not in the async event loop), `threading.Lock` is the correct primitive — an `asyncio.Lock` cannot be acquired from a sync thread without blocking the event loop.

Introduce two module-level locks near their respective file constants:

```python
import threading

_MILESTONES_LOCK = threading.Lock()      # guards milestones.json read-modify-write
_GROUPING_RULES_LOCK = threading.Lock()  # guards grouping_rules.json read-modify-write
```

Wrap every endpoint that calls both `load_*` and `save_*` in the appropriate lock. The lock only needs to be held for the duration of the in-memory modification plus the file write — typically well under 1 ms — so contention is negligible in practice:

```python
# Example: PATCH /api/milestones/{milestone_id}
def update_milestone(milestone_id: str, req: UpdateMilestoneRequest) -> Milestone:
    with _MILESTONES_LOCK:
        milestones = load_milestones()
        for m in milestones:
            if m.get("id") == milestone_id:
                # ... apply updates ...
                save_milestones(milestones)
                return Milestone(**m)
    raise HTTPException(status_code=404, detail="Milestone not found")
```

**Endpoints to protect with `_MILESTONES_LOCK`** (all currently call both `load_milestones` and `save_milestones`):
- `POST /api/milestones` — `create_milestone` (line 1592)
- `PATCH /api/milestones/{milestone_id}` — `update_milestone` (line 1616)
- `DELETE /api/milestones/{milestone_id}` — `delete_milestone` (line 1645)

**Endpoints to protect with `_GROUPING_RULES_LOCK`**:
- `POST /api/grouping-rules` — `create_grouping_rule` (line 1776)
- `PATCH /api/grouping-rules/{rule_id}` — `update_grouping_rule` (line 1795)
- `DELETE /api/grouping-rules/{rule_id}` — `delete_grouping_rule` (line 1823)
- `PUT /api/grouping-rules/reorder` — `reorder_grouping_rules` (line 1834)

**GET endpoints** (`list_milestones`, `milestones_progress`, `list_grouping_rules`) only call `load_*` and never call `save_*`. They do not need the lock: the `write-temp-then-replace` strategy means a reader will always see either the old or the new complete file, never a partial write.

### Specific changes

| File | Change |
|---|---|
| `backend/main.py` | Add `import threading` to the import block |
| `backend/main.py` | Add `_MILESTONES_LOCK = threading.Lock()` immediately after the `MILESTONES_FILE` constant (line 1500) |
| `backend/main.py` | Add `_GROUPING_RULES_LOCK = threading.Lock()` immediately after the `GROUPING_RULES_FILE` constant (line 1665) |
| `backend/main.py` | Wrap the body of `create_milestone` in `with _MILESTONES_LOCK:` |
| `backend/main.py` | Wrap the body of `update_milestone` in `with _MILESTONES_LOCK:` |
| `backend/main.py` | Wrap the body of `delete_milestone` in `with _MILESTONES_LOCK:` |
| `backend/main.py` | Wrap the body of `create_grouping_rule` in `with _GROUPING_RULES_LOCK:` |
| `backend/main.py` | Wrap the body of `update_grouping_rule` in `with _GROUPING_RULES_LOCK:` |
| `backend/main.py` | Wrap the body of `delete_grouping_rule` in `with _GROUPING_RULES_LOCK:` |
| `backend/main.py` | Wrap the body of `reorder_grouping_rules` in `with _GROUPING_RULES_LOCK:` |
| `backend/main.py` | Update the `save_milestones` docstring to clarify that "atomically" refers only to filesystem-level write safety, and that callers must hold `_MILESTONES_LOCK` for the full read-modify-write cycle |
| `backend/test_milestones.py` | Add `test_concurrent_updates`: spawn two threads, each calling `update_milestone` on a different milestone id simultaneously, then verify both updates survive in the loaded list |
| `backend/test_grouping_rules.py` | Add `test_concurrent_creates`: spawn 10 threads each calling `create_grouping_rule`, then verify exactly 10 rules are persisted with no duplicates or silent drops |

### Acceptance criteria

1. Two simultaneous `PATCH /api/milestones` calls targeting different milestone IDs both take effect — neither update is lost. Confirmed by: spawn two threads calling `update_milestone` on different targets, load the final list, assert both updates are present.
2. Ten concurrent `POST /api/grouping-rules` requests result in exactly 10 rules persisted in `grouping_rules.json` — no silent drops, no duplicates.
3. No new Python dependencies are introduced (`threading` is stdlib).
4. `GET /api/milestones` and `GET /api/grouping-rules` are unchanged and acquire no lock.
5. The `save_milestones` and `save_grouping_rules` docstrings no longer imply transactional safety for their callers; they document that the lock must be held at the call site.
