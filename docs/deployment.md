# Deployment

Status: local Docker and Codespaces deployment are implemented (Phase 1). The free online demo (below) is
packaged and tested in CI. A full production server with backups is a plan and is **not yet performed**.

## Free online demo: Render + Aiven

One free Render web service runs nginx, the API, the ML models, the TAT monitor and the React build
(`deploy/render/`, `render.yaml`). The database is a free Aiven PostgreSQL service. No paid resource is used.

1. Aiven: create a **PostgreSQL** service on the **Free** tier and copy its service URI.
2. Render: **New > Blueprint**, choose this repository (`main`), and enter
   - `DATABASE_URL`: the Aiven service URI, as it is;
   - `DEMO_PASSWORD`: for the accounts shown to visitors (at least 10 characters);
   - `STAFF_PASSWORD`: for the administrator, Dean and Director (at least 10 characters, private).
3. The first start creates the tables, sample rules, demo accounts and five synthetic complaints.

| Limit of the free plans | Effect |
|---|---|
| Render stops the service after 15 minutes without visitors | The next visit has to wait for a start. Deadlines missed meanwhile are escalated at the first check after waking |
| 512 MB RAM, 0.1 CPU | Pages work, but sign-in and the first request are slow |
| No persistent disk | Uploaded profile photos disappear when the service restarts. Complaints and accounts are in PostgreSQL and stay |
| 750 service hours, 5 GB traffic per month | Enough for one service; Render suspends it for the rest of the month beyond that |
| Aiven may power off a database that is unused for long | It sends a notice first; power it on again in the Aiven console |

The API connects with the database owner account, because the free setup has one account; the audit tables are
still protected by triggers. Existing passwords are not changed by editing the two password variables.
Never point this service at the local database, and never load real complaints into it.

## Environments

| | Local laptop (native) | Docker / Codespaces | Production server (Phase 8) |
|---|---|---|---|
| Start | `uvicorn` + `npm run dev` | `docker compose up --build` | `docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d` |
| Database | SQLite file | PostgreSQL container | PostgreSQL (managed service or server container) |
| `ENVIRONMENT` | development | development (demo accounts allowed) | **production** |
| Demo accounts / `DEMO_MODE` | yes | yes | **no** (refused by the backend in production) |
| Email domain | `safespeak.test` | `safespeak.test` | institutional domain |
| Transport | http://localhost | http (Codespaces forwards over HTTPS) | **HTTPS** (nginx `deploy/nginx/tls.conf`, HSTS) |
| Secrets | `backend/.env` | `.env` from `scripts/generate_env.py` | `.env` on the server (or a secrets manager), never in Git |

## Target: one URL for phone, tablet and desktop

The finished application is one web address (e.g. `https://safespeak.<institution>`), served by the nginx
proxy: `/` is the React app, `/api/` the FastAPI backend; PostgreSQL and the ML model run inside the stack
(the model is loaded by the backend; there is no separate ML service). Users only open the URL; nothing is
started by hand. All services restart automatically (`restart: unless-stopped`), and the database migration
runs before the backend starts. The same responsive frontend serves phones, tablets and desktops.
Localhost/Codespaces are for development and testing only.

Uploaded profile photos live in the `media` named volume (`MEDIA_DIR=/app/media`); back it up together with the
database. nginx accepts up to 3 MB only on `/api/v1/profile/photo` (64 KB elsewhere).

## Production checklist (Phase 8)

1. Server (VM) with Docker Engine + Compose; firewall open for 80/443 only.
2. DNS name pointing at the server; TLS certificate (e.g. Let's Encrypt) in `deploy/certs/`
   (`fullchain.pem`, `privkey.pem`, git-ignored).
3. `.env`: `ENVIRONMENT=production`, `DEMO_MODE=false`, `SEED_DEMO_USERS=false`,
   `ALLOWED_EMAIL_DOMAINS=<institution>`, fresh random passwords and `JWT_SECRET_KEY`.
4. `docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d --build`
   (or pull the GHCR images built by `release.yml`).
5. `docker compose run --rm seed` (base data only; institution replaces the sample departments/rules).
6. Create real accounts through an administrator process (user-management endpoints are future work).
7. Backups (below) and a restore test before go-live.

## Backups and recovery (planned, not yet implemented)

| Item | Plan |
|---|---|
| Frequency | Daily `pg_dump --format=custom` (plus point-in-time recovery if a managed database is used) |
| Retention | 7 daily, 4 weekly, 6 monthly; encrypted; stored off the server |
| Restore test | Monthly: restore into a scratch database, run `scripts/smoke_test.py` and compare row counts; record the result |
| Disaster recovery | New server → restore latest backup → redeploy images and the pinned model artifact → rotate secrets. Targets: RPO ≤ 24 h (minutes with PITR), RTO ≤ 4 h |

Local SQLite development database: `powershell -File scripts/backup_sqlite.ps1` before schema changes.

## Rollback

- Application: redeploy the previous image tag.
- Schema: `docker compose run --rm migrate alembic downgrade <revision>` (every migration is reversible),
  or restore the backup taken before the upgrade.
- Local Docker data: `docker compose down -v` removes the PostgreSQL volume entirely.
