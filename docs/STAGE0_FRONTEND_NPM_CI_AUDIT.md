# kumo HR — Problem Audit: Frontend `npm ci` Docker Build Failure

> What broke when starting **0.4** (`stage0/i18n`) after merging **0.3** (`stage0/frontend`), how it was diagnosed, and how to avoid or fix it next time.
> Branch context: `stage0/i18n`. Date: 2026-12-07.

**Symptom:** `make up` fails while building the frontend image:

```text
target frontend: failed to solve: process "/bin/sh -c npm ci" did not complete successfully: exit code: 1
npm error ERESOLVE could not resolve
... vitest@5.1.2 ... peerOptional @types/node@"^22.0.0 || >=24.0.0"
... Found: @types/node@20.19.43
```

**Resolution:** Bump `@types/node` to `^22`, regenerate `package-lock.json` with a plain `npm install` (strict peers, no relaxed-peer install flag), commit. Fixed in commit `aef8b72` on `stage0/i18n`.

---

## Summary

| # | Area | Problem | Effect | Status |
|---|------|---------|--------|--------|
| 1 | Docker build | `npm ci` ERESOLVE on `@types/node` | Frontend image never builds; `make up` fails | **Fixed** (`@types/node@^22`) |
| 2 | Dev workflow | Step 9 install used relaxed-peer `npm i` in running container | Lockfile encodes a graph `npm ci` rejects in Dockerfile | **Fixed** (regenerated lock) |
| 3 | Peer deps | Vitest 5 + Vite 8 vs `@types/node@^20` | Strict npm refuses install | **Fixed** |
| 4 | Git | Local `main` has no `origin/main` upstream | `git pull` after merge does not update local `main` | **User action** (see below) |
| 5 | Windows | `docker run -v $(pwd)` path conversion | `C:/Program Files/Git/app` when regenerating lockfile | Use `MSYS_NO_PATHCONV=1` + `/d/Projects/...` |

---

## 1. Why `make up` failed (root cause)

### Two different npm commands

| Where | Command | Peer dependency behavior |
|-------|---------|---------------------------|
| **Dockerfile** (`frontend/Dockerfile` deps stage) | `npm ci` | **Strict** — must match `package-lock.json` exactly; fails on unresolved peers |
| **Running dev container** (walkthrough Step 9) | `npm i -D ...` (often with npm’s relaxed-peer install flag when install errors) | **Lenient** — can write a lockfile that `npm ci` later rejects |

During **0.3 Step 9**, Vitest and Testing Library were added inside `docker compose exec frontend`. Install failed once with `ERESOLVE`; retry with **relaxed-peer install** (the flag npm suggests in that error message) succeeded and updated `package-lock.json`.

Locally, tests passed (`npm test`), so the problem stayed hidden until a **fresh image build** ran `npm ci` without that flag.

### The actual conflict

From the build log:

- **Project had:** `@types/node@^20` → lockfile pinned e.g. `20.19.43`
- **Vitest 5.1.2** declares `peerOptional @types/node@"^22.0.0 || >=24.0.0"`
- **Vite 8** accepts `@types/node@"^20.19.0 || >=22.12.0"` — Node 20 types are fine for Vite alone, but not enough for Vitest 5 under strict resolution
- **`npm ci`** treats the mismatch as fatal

The frontend image uses **`node:22-alpine`**, so aligning TypeScript’s Node types with **22** is the right fix, not weakening `npm ci`.

### Fix applied

1. `frontend/package.json`: `"@types/node": "^20"` → `"@types/node": "^22"`
2. Regenerate lockfile with **`npm install`** (strict peers only), ideally in the same Node major as CI/Docker:

   ```bash
   MSYS_NO_PATHCONV=1 docker run --rm \
     -v /d/Projects/kumo_hr/frontend:/app -w /app \
     node:22-alpine npm install
   ```

3. Verify:

   ```bash
   MSYS_NO_PATHCONV=1 docker run --rm \
     -v /d/Projects/kumo_hr/frontend:/app -w /app \
     node:22-alpine npm ci
   ```

4. `make up` from `D:/Projects/kumo_hr` — frontend image builds.

Commit: **`aef8b72`** — *Fix frontend npm ci peer deps for Docker builds.*

---

## 2. Related issue: `git pull` on `main` (same session)

After merging **PR #15** (`stage0/frontend`), the walkthrough says:

```bash
git switch main && git pull && git switch -c stage0/i18n
```

**What happened:** Plain `git pull` on `main` printed:

```text
There is no tracking information for the current branch.
```

`git fetch` still updated **`origin/main`** (`db85257` → `8823faf`), but **local `main` stayed on `db85257`** until a explicit pull.

**Cause:** Local `main` was never set to track `origin/main` (`git branch -vv` showed no `[origin/main]`).

**Fix:**

```bash
git checkout main
git pull origin main
```

**Optional (once):**

```bash
git branch --set-upstream-to=origin/main main
```

Then `git pull` works without extra arguments.

This did **not** cause the `npm ci` failure, but it blocked starting **0.4** on the latest `main` until resolved.

---

## Troubleshooting guide

### A. Frontend build fails at `RUN npm ci`

**Symptoms:** `ERESOLVE`, peer dependency warnings/errors mentioning `vitest`, `vite`, or `@types/node`.

**Steps:**

1. Read the full npm error — note which package wants which `@types/node` range.
2. Prefer aligning versions (e.g. `@types/node@^22` on Node 22 images) over permanent relaxed-peer install mode.
3. Regenerate the lockfile the same way Docker does:

   ```bash
   cd /d/Projects/kumo_hr/frontend
   MSYS_NO_PATHCONV=1 docker run --rm -v /d/Projects/kumo_hr/frontend:/app -w /app node:22-alpine npm install
   MSYS_NO_PATHCONV=1 docker run --rm -v /d/Projects/kumo_hr/frontend:/app -w /app node:22-alpine npm ci
   ```

4. Commit **`package.json`** and **`package-lock.json`** together.
5. Build images again: `make up` or `docker compose build frontend`.

**Avoid as the default fix:** Adding the same relaxed-peer flag to `RUN npm ci` in the Dockerfile hides peer problems and can diverge from CI.

**Last resort only:** Peer-override setting in `frontend/.npmrc` — document why if you add it (see [npm install docs](https://docs.npmjs.com/cli/v10/commands/npm-install)).

### B. `npm i` works in dev container but `make up` fails

Same as **A** — the running container uses the bind-mounted `node_modules` volume; the **image** always runs `npm ci` from scratch in the `deps` stage.

After any `docker compose exec frontend npm i ...`, refresh the lockfile and verify `npm ci` in `node:22-alpine` before pushing.

### C. `docker run -v` maps to `C:/Program Files/Git/app` (Git Bash)

Use:

```bash
MSYS_NO_PATHCONV=1
```

and a Unix-style path: `/d/Projects/kumo_hr/frontend`.

### D. `make up` fails with Compose bake / privileges (Windows)

Run from uppercase drive: `cd /D/Projects/kumo_hr` then `make up`. See `docs/STAGE0_TROUBLESHOOTING.md` (Steps 5–7).

### E. After merging a phase branch, local `main` is stale

```bash
git fetch origin
git checkout main
git pull origin main
git log -1 --oneline main origin/main   # should match
```

---

## Lessons (0.3 Step 9 → production-like builds)

1. **Treat `npm ci` in the Dockerfile as the gate** — anything committed must pass `npm ci` in `node:22-alpine`, not only `npm i` in a live container.
2. **Do not rely on relaxed-peer install for lockfile updates** unless you also add `.npmrc` or accept that Docker must use the same flag (discouraged).
3. **Match `@types/node` to the runtime Node major** (22 in `frontend/Dockerfile`).
4. **Walkthrough gap:** Step 9 suggests install inside the container but does not remind you to re-verify `npm ci` before merge. Add that to your personal checklist for Step 10.

---

## Quick verification checklist

After changing frontend dependencies:

```bash
# From repo root
docker compose build frontend
docker compose exec frontend npm test
docker compose exec frontend npm run lint
make up
```

---

## Related docs

- `docs/STAGE0_WALKTHROUGH.md` — 0.3 Step 9 (Vitest), Step 10 (verify), 0.4 start (`git pull` on `main`)
- `docs/STAGE0_TROUBLESHOOTING.md` — Docker / Windows / `.env` (0.1)
- `docs/STAGE0_STEP2_PROBLEM_AUDIT.md` — backend SQLite vs Postgres (0.2)
- `frontend/Dockerfile` — `RUN npm ci` in `deps` stage