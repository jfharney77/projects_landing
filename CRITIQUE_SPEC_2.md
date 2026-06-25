# Critique & Spec 2

## Criticism

**`/api/run-service` builds shell commands by interpolating unquoted paths into `bash -c` strings, and the CORS policy is a wildcard that lets any webpage in the browser call those commands — together they create a meaningful execution-without-interaction attack surface.**

### Issue 1 — Unquoted path interpolation in shell commands (lines 1096–1100, 1110–1113)

```python
# backend/main.py:1096
cmd = ["bash", "-c",
    f"cd {backend_dir} && "
    f"([ -d .venv ] || python3 -m venv .venv) && "
    f".venv/bin/pip install -q -r requirements.txt 2>/dev/null; "
    f".venv/bin/uvicorn main:app --reload &"]
```

`backend_dir` is a `Path` coerced to string by the f-string and dropped verbatim into the shell command. Two failure modes:

| Condition | Effect |
|-----------|--------|
| Path contains a space (e.g. `my project/backend`) | `cd /home/john/fable5/my` succeeds; `project/backend` is silently discarded; venv is created in the wrong directory |
| Path contains shell metacharacters (`;`, `` ` ``, `$(…)`) | Arbitrary shell execution — achievable by cloning a repo whose top-level name includes metacharacters into ROOT_DIR |

The identical pattern is repeated for `frontend_dir` at lines 1110–1113. Using `shlex.quote()` or passing `cwd=backend_dir` to `Popen` eliminates both modes with one-line fixes.

### Issue 2 — CORS wildcard + `allow_credentials=True` (lines 234–240)

```python
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,   # ← invalid per CORS spec with wildcard origin
    allow_methods=["*"],
    allow_headers=["*"],
)
```

Two problems in one block:

- **Spec violation**: `Access-Control-Allow-Origin: *` and `Access-Control-Allow-Credentials: true` cannot coexist. The CORS spec forbids it; browsers refuse to expose the response. The `allow_credentials=True` setting is silently ignored in the credential case.
- **Unrestricted cross-origin access to mutation endpoints**: Because the origin is `*`, any webpage the user visits while the dashboard is running can `fetch("http://localhost:8000/api/run-service", { method: "POST", … })` and the browser will send the request and receive the response. No same-origin restriction, no CSRF token, no secret required. The endpoints reachable via cross-origin `POST` include:
  - `/api/run-service` — spawns processes (see Issue 1)
  - `/api/stop-service` — kills managed services
  - `/api/save-readme` — overwrites files in the workspace
  - `/api/generate-readme` — triggers ANTHROPIC_API_KEY usage

Combined with Issue 1, a single visit to a malicious page can trigger shell commands on the user's machine if any workspace directory name contains metacharacters.

### Issue 3 — Duplicate, inlined path-traversal guard in three endpoints (lines 1070–1074, 1161–1165, 1200–1205)

`run_service`, `service_status`, and `stop_service` each hand-roll the path-validation logic that `_resolve_project_dir()` (line 1401) was introduced to centralise:

```python
# repeated verbatim in three places:
target = (ROOT_DIR / project_path).resolve()
if not target.exists() or not target.is_dir():
    raise HTTPException(status_code=404, …)
if ROOT_DIR.resolve() not in target.parents and target != ROOT_DIR.resolve():
    raise HTTPException(status_code=400, …)
```

Any future hardening of the validation (e.g. rejecting paths whose names contain shell metacharacters) must be applied in four places — the three inlined copies plus `_resolve_project_dir()` — and the existing tests give no HTTP-level coverage to catch a missed update.

---

## Spec

### Goals

1. Eliminate the shell-command injection / path-space breakage in `run_service`.
2. Fix the invalid CORS configuration and restrict cross-origin access to the minimum needed for local dev use.
3. Consolidate path validation into `_resolve_project_dir()` so hardening flows from one place.

### Approach

#### Fix 1 — Quote paths or avoid shell entirely

Replace the `bash -c "cd {path} && …"` pattern with either:

**Option A (preferred)** — remove the `cd` entirely and use `Popen`'s `cwd=` parameter:

```python
# backend service
cmd = [
    "bash", "-c",
    "([ -d .venv ] || python3 -m venv .venv) && "
    ".venv/bin/pip install -q -r requirements.txt 2>/dev/null; "
    ".venv/bin/uvicorn main:app --reload &",
]
proc = subprocess.Popen(cmd, cwd=backend_dir, stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL, start_new_session=True)
```

No path injection is possible because `backend_dir` never enters the shell string; `cwd=` accepts a `Path` object directly.

**Option B** — if `cd` must stay, use `shlex.quote`:

```python
import shlex
cmd = ["bash", "-c",
    f"cd {shlex.quote(str(backend_dir))} && …"]
```

Apply the same fix to `frontend_dir` at lines 1110–1113.

#### Fix 2 — Restrict CORS to localhost origins only

Replace the wildcard with an explicit allowlist of the origins that legitimately call the API:

```python
CORS_ORIGINS = os.environ.get(
    "CORS_ORIGINS",
    "http://localhost:5173,http://localhost:5177,http://127.0.0.1:5173,http://127.0.0.1:5177",
).split(",")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in CORS_ORIGINS],
    allow_credentials=False,   # no cookies used; drop the invalid flag
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)
```

- `allow_credentials=False` removes the spec-invalid combination.
- Locking origins to `localhost`/`127.0.0.1` means a remote webpage cannot make credentialed or non-credentialed requests that the browser will honour.
- `CORS_ORIGINS` env-var override lets the user add other local origins without a code change.

#### Fix 3 — Route all three service endpoints through `_resolve_project_dir()`

```python
@app.post("/api/run-service", response_model=ServiceStatus)
def run_service(project_path: str, service: str) -> ServiceStatus:
    if service not in ("backend", "frontend"):
        raise HTTPException(status_code=400, detail="service must be 'backend' or 'frontend'")
    target = _resolve_project_dir(project_path)   # ← replaces 5 lines of inlined validation
    …

@app.get("/api/service-status", response_model=LiveServiceStatus)
def service_status(project_path: str, service: str) -> LiveServiceStatus:
    if service not in ("backend", "frontend"):
        raise HTTPException(status_code=400, detail="…")
    target = _resolve_project_dir(project_path)
    …

@app.post("/api/stop-service", response_model=ServiceStatus)
def stop_service(project_path: str, service: str) -> ServiceStatus:
    …
    target = _resolve_project_dir(project_path)
    …
```

### Specific changes

| File | Change |
|------|--------|
| `backend/main.py` lines 1096–1100 | Replace `f"cd {backend_dir} && …"` with `cwd=backend_dir` on the `Popen` call |
| `backend/main.py` lines 1110–1113 | Same fix for `frontend_dir` |
| `backend/main.py` lines 234–240 | Replace wildcard `allow_origins=["*"]` with explicit localhost allowlist; drop `allow_credentials=True`; narrow methods/headers |
| `backend/main.py` lines 1070–1074 | Delete inlined validation; call `_resolve_project_dir(project_path)` |
| `backend/main.py` lines 1161–1165 | Same for `service_status` |
| `backend/main.py` lines 1200–1205 | Same for `stop_service` |

### Acceptance criteria

1. `POST /api/run-service?project_path=my%20project&service=backend` with a workspace directory named `my project` launches the service in the correct directory (confirmed by checking which process's cwd is `my project/backend`).
2. A browser `fetch("http://localhost:8000/api/run-service", { method: "POST" })` from an origin other than `http://localhost:517x` receives a CORS rejection (no `Access-Control-Allow-Origin` header in the response).
3. `GET /api/scan-config` (a legitimate frontend call) still succeeds from the Vite dev-server origin.
4. `_resolve_project_dir` is the single call-site for path validation in all three service endpoints; no inline copies remain.
5. `allow_credentials` is absent or `False` in the middleware config; `allow_origins` contains no wildcard.
