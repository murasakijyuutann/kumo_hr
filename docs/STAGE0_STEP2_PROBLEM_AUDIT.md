# kumo HR — Stage 0 Problem Audit (0.2 Step 2)

> Problems encountered while implementing **0.2 Step 2 — Custom `User`** (`managers.py`, `models.py`, `admin.py`) in `STAGE0_WALKTHROUGH.md`, how they were traced, and what still needs doing.
> Branch: `stage0/backend`. Date: 2026-12-03.

**Intent:** Add email-based `User` before the first real migrations, per the walkthrough.

**Current code state:** Step 2 files are in place; `config/settings.py` was temporarily extended with `INSTALLED_APPS`, `AUTH_USER_MODEL`, and `accounts.0001_initial.py` was generated early. The backend container still **exits on startup** until the SQLite migration-history issue below is resolved.

---

## Summary

| # | Area | Problem | Effect | Status |
|---|------|---------|--------|--------|
| 1 | Agent / paths | `managers.py` written under `booking/apps/accounts/` | Wrong folder; fixed by moving into `backend/apps/accounts/` | Fixed |
| 2 | Walkthrough order | Step 2 adds the model; Step 5 registers `AUTH_USER_MODEL` and Postgres | Model/admin not loaded until settings change | Workaround in `settings.py` |
| 3 | Entrypoint | `migrate` runs on every container start | Fails once `AUTH_USER_MODEL` is set without `accounts` migrations | Needs `makemigrations` (Step 8) |
| 4 | Migrations timing | `makemigrations accounts` run before Step 8 | Created `0001_initial.py` early; correct file, early in the roadmap | Done (early) |
| 5 | Database | `InconsistentMigrationHistory` after adding custom user | Backend exits (code 1); `docker compose exec backend` fails | **Open** |
| 6 | Misread logs | Postgres looked “empty” but error persisted | Time lost on `docker volume` / `make reset-db` | Explained below |
| 7 | `settings.py` | Still uses **SQLite** (`backend/db.sqlite3`) | Migrate uses stale file on the bind mount, not the `db` service | **Root cause — open** |
| 8 | `.env` vs settings | `DATABASE_URL` set for compose; Django ignores it until Step 5 | Postgres healthy while Django migrates SQLite | Expected until Step 5 |
| 9 | Windows / Docker | `make up` from lowercase `d:` path | `failed to execute bake` / extra FS privileges | Use `D:/Projects/kumo_hr` |
| 10 | Walkthrough Step 8 | Says delete `db.sqlite3` in Step 5, migrations in Step 8 | Doing Step 2 mid-stack triggers issues Step 5/8 are meant to resolve | Documented |

---

## Step 2 implementation (what the walkthrough asks for)

These three files match the guide:

- `backend/apps/accounts/managers.py` — `UserManager` with `use_in_migrations = True`
- `backend/apps/accounts/models.py` — `User(AbstractUser)` with `username = None`, `email` unique, `USERNAME_FIELD = "email"`
- `backend/apps/accounts/admin.py` — custom create/change forms without `username`

Verification without Docker (syntax only):

```bash
python -m py_compile backend/apps/accounts/managers.py backend/apps/accounts/models.py backend/apps/accounts/admin.py
```

---

## 1. Wrong output path for `managers.py`

**Symptom.** File missing under `backend/apps/accounts/` after write.

**Cause.** First write targeted `booking/apps/accounts/managers.py` (path typo).

**Fix.** Move to `backend/apps/accounts/managers.py` and remove the empty `booking/` tree.

---

## 2. Walkthrough gap: settings not updated in Step 2

**Symptom.** With only Step 2 files, Django still uses the scaffold `config/settings.py` (no `apps.accounts`, no `AUTH_USER_MODEL`).

**Walkthrough.** Step 5 deletes `settings.py`, adds `config/settings/` + `DATABASE_URL`, and sets:

```python
AUTH_USER_MODEL = "accounts.User"
```

**Workaround used during debugging.** Temporary edits to the monolithic `settings.py`:

```python
INSTALLED_APPS += ["apps.core", "apps.accounts"]
AUTH_USER_MODEL = "accounts.User"
```

**Note.** App label is `accounts` (from `apps.accounts`), so `accounts.User` matches Step 5. Do not use `apps.accounts.User`.

**Recommendation.** Either complete Step 5 soon, or keep the minimal workaround until then. Remove duplicate/conflicting `AUTH_USER_MODEL` when Step 5 lands.

---

## 3–5. Backend crash: migrations and history

### Symptom chain

1. After enabling `AUTH_USER_MODEL`:

   ```text
   ValueError: Dependency on app with no migrations: accounts
   ```

2. After `makemigrations accounts` and restart:

   ```text
   django.db.migrations.exceptions.InconsistentMigrationHistory:
   Migration admin.0001_initial is applied before its dependency accounts.0001_initial
   ```

3. `docker compose ps` shows `backend` **Exited (1)**; `docker compose exec backend …` reports `service "backend" is not running`.

### Cause

- The entrypoint always runs `python manage.py migrate --noinput` before `runserver`.
- Switching to a custom user **after** default auth migrations were already applied (to SQLite) leaves history inconsistent: `admin` depends on the swappable user model, but `accounts.0001_initial` was never applied on that database.

### What did *not* fix it

- `make reset-db` (`docker compose down -v`) — wipes **Postgres** volume `kumo_hr_pgdata`.
- Queries against Postgres showed no `django_migrations` table — Postgres was genuinely fresh.

### Root cause (7–8)

`config/settings.py` still points at SQLite:

```python
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",
    }
}
```

The backend service mounts `./backend:/app`, so `backend/db.sqlite3` on the host (created during early Docker/scaffold runs) keeps old migration rows. **Every migrate in the container updates that file**, not Postgres, until Step 5 switches to `dj_database_url` and `DATABASE_URL`.

That is why:

- `docker compose exec db psql …` showed an empty Postgres DB, while
- migrate still failed with “admin before accounts” — it was reading SQLite history.

### Fixes (pick one path)

**A — Align with walkthrough (preferred)**

1. Finish **Step 5** (settings package + Postgres from `DATABASE_URL`).
2. Delete `backend/db.sqlite3` (Step 5 explicitly says to delete it).
3. Follow **Step 8**:  
   `docker compose run --rm --entrypoint "" backend python manage.py makemigrations accounts core`  
   then `make reset-db`, then `createsuperuser`.

**B — Minimal unblock before Step 5**

1. Stop containers.
2. Delete `backend/db.sqlite3` (and ensure it stays in `.gitignore`; do not commit).
3. With current `settings.py` + `AUTH_USER_MODEL` + `0001_initial.py`, run once:

   ```bash
   docker compose run --rm --entrypoint "" backend python manage.py migrate
   ```

4. `docker compose up -d` — backend should stay up.

**C — Wrong fix**

- Only `make reset-db` without removing SQLite or moving settings to Postgres — Postgres is empty but migrate still hits SQLite.

---

## 6. `python manage.py check` vs entrypoint `migrate`

**Observation.**

```bash
docker compose run --rm --entrypoint "" backend python manage.py check
```

→ `System check identified no issues (0 silenced).`

**Meaning.** Model and settings wiring are valid; failure is **migration history / database backend**, not import errors in Step 2 code.

---

## 9. Windows: `make up` / Compose bake

**Symptom.**

```text
additional privileges requested: pass "--allow=fs.read=frontend\\Dockerfile" …
make: *** [Makefile:3: up] Error 1
```

**Cause.** Running from Git Bash with cwd `d:/Projects/kumo_hr` (lowercase drive) vs `D:/Projects/kumo_hr`.

**Fix.** `cd /D/Projects/kumo_hr` then `make up` (same as Steps 5–6 troubleshooting doc).

---

## Walkthrough ordering lesson

| Step | What it does | Why it matters for Step 2 |
|------|----------------|---------------------------|
| 2 | Custom `User` model | Must exist before first **real** migrations |
| 5 | Postgres settings, delete `db.sqlite3` | Django stops using stale SQLite on the bind mount |
| 8 | `makemigrations` with entrypoint off, then `make reset-db` | Clean graph on Postgres after `core` models exist |

Doing Step 2 while the scaffold still uses SQLite + entrypoint `migrate` is fragile. The guide assumes Step 5 comes before you rely on a running backend with the custom user.

---

## Open items

1. **Delete `backend/db.sqlite3`** and confirm backend stays up (or complete Step 5 first).
2. **Commit Step 2 work** when ready: `managers.py`, `models.py`, `admin.py`, and decide whether to keep early `0001_initial.py` or regenerate at Step 8 with `core` migrations.
3. **Revert or replace** temporary `settings.py` tweaks when Step 5 lands (avoid two sources of truth).
4. **`backend/db.sqlite3` on disk** — still present locally (Oct 7); must not be committed again (root `.gitignore` has `db.sqlite3`).

---

## Useful commands

```bash
# Backend logs when container exits
docker compose logs backend --tail 40

# Confirm Postgres is empty
docker compose exec db psql -U hr -d hr -c "\dt"

# Check migration table on whatever DB Django is using (after settings know Postgres)
docker compose run --rm --entrypoint "" backend python manage.py showmigrations

# System check without running entrypoint migrate
docker compose run --rm --entrypoint "" backend python manage.py check
```

---

## Related docs

- `docs/STAGE0_TROUBLESHOOTING.md` — 0.1 Steps 5–7 (entrypoint, `.env`, `next.config.ts`, Makefile).
- `docs/STAGE0_WALKTHROUGH.md` — 0.2 Step 2 (lines ~431–526), Step 5 (~816), Step 8 (~1061).