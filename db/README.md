# Database schema

**Database:** PostgreSQL 18, `onboarding_audit`, local port `5433`.
**Role:** `onboarding_app` (not a superuser).

## Where the schema actually lives

The source of truth is **not** a hand-written `.sql` file. It is split into two
versioned layers:

| Layer | File | Purpose |
|---|---|---|
| Application model | `src/onboarding_audit/app/models.py` | SQLAlchemy table definitions, columns, relationships, CHECK constraints |
| Schema migration | `migrations/versions/0001_initial.py` | Creates the tables and indexes |
| Integrity migration | `migrations/versions/0002_integrity.py` | Adds the status/capacity/hash/boot CHECK constraints |
| Generated snapshot | `db/schema.sql` | Schema-only PostgreSQL dump for inspection, review, and DBAs |

`db/schema.sql` is **generated**, not edited by hand. It is useful for reviewing
the real database, sharing the schema, or provisioning a fresh database. It is
not the source of truth; `models.py` plus Alembic is.

## Tables

- `evaluation_runs` — one row per evaluation: inputs, hashes, parameters,
  decision, reliability profile, comparison, memo, and error.
- `run_events` — append-only lifecycle events (`queued`, `started`, `completed`,
  `failed`).
- `alembic_version` — the applied migration revision.

The CHECK constraints reject invalid statuses, capacity outside `(0, 1]`,
invalid assumptions, bootstrap counts outside `1..2000`, negative durations, and
malformed SHA-256 lengths.

## Usual workflow

Apply migrations to an existing application database:

```bash
alembic upgrade head
alembic current
alembic history
```

Inspect the live schema:

```sql
\d+ evaluation_runs
\d+ run_events
```

## Applying `db/schema.sql`

This file is a schema-only dump. If you apply it to a **fresh** database:

```bash
psql -U onboarding_app -d onboarding_audit -f db/schema.sql
alembic stamp head
```

`alembic stamp head` is required because the dump creates the empty
`alembic_version` table but does not insert the revision row. Do **not** run
`alembic upgrade head` after applying the dump; it would try to create the tables
again.

For normal development, prefer `alembic upgrade head` and do not apply the dump.

## Regenerate the snapshot

From the repository root, using the application database URL:

```bash
pg_dump "$DATABASE_URL" \
  --schema-only --no-owner --no-privileges \
  --file db/schema.sql
```

The project's URL uses the `postgresql+psycopg://` SQLAlchemy prefix; remove
`+psycopg` before passing it to `pg_dump`.

## Streamlit Cloud demo

The deployed cloud demo at
`https://decision-reliability-audit.streamlit.app/` does **not** use this schema
or PostgreSQL. It runs the report pipeline in-process and keeps runs in
`st.session_state` for the browser session. This is deliberate: the public demo
does not need a database, credentials, or durable customer data.

The local PostgreSQL + FastAPI stack remains the durable implementation.
