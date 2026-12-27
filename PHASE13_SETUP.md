# Phase 13 — Docker Containerization & Local Deployment

## Goal

Run the existing FastAPI model service and Streamlit dashboard as separate
containers, with persistent SQLite storage and container health checks. This
is a local Docker deployment, not a public cloud deployment.

## Files included

- `Dockerfile.api`: lean runtime image for FastAPI, the model and monitoring.
- `Dockerfile.dashboard`: lean runtime image for Streamlit.
- `requirements-api-docker.txt`: API runtime dependencies only.
- `requirements-dashboard-docker.txt`: dashboard runtime dependencies only.
- `docker-compose.yml`: starts the two services, dependency ordering and volume.
- `.dockerignore`: keeps local environments, DBs, reports and backups out of builds.
- `dashboard/app.py`: reads `FINANCIAL_MODEL_API_URL` when set; retains the
  localhost default for normal local development.
- `.github/workflows/ci-performance.yml`: adds Docker image build checks.

## Prerequisites

Install and start Docker Desktop for Mac (Apple chip) if it is not already
installed. Verify from Terminal:

```bash
docker --version
docker compose version
docker info
```

`docker info` must return server information. If it cannot connect to the
Docker daemon, open Docker Desktop and wait until it is running.

## Apply the patch

Extract the Phase 13 ZIP into the project root, preserving folder structure and
allowing files to merge. It replaces `dashboard/app.py` with the environment-
configurable version. If you copied the new files but retained your existing
dashboard file, run:

```bash
python scripts/phase13_apply_dashboard_config.py
```

Verify:

```bash
grep -n "FINANCIAL_MODEL_API_URL\|DEFAULT_API_URL" dashboard/app.py
```

## Validate and build

Run from the repository root:

```bash
docker compose config
docker compose build
```

The first build downloads runtime packages and the model. It may take longer
than later builds. This does not change your `.venv` or local SQLite database.

## Start the platform

```bash
docker compose up -d
docker compose ps
```

Open:

- Dashboard: `http://localhost:8503`
- API health: `http://localhost:8002/health`
- API documentation: `http://localhost:8002/docs`

The API should report `status: healthy`, `model_artifact_available: true`, and
`database_status: healthy`. The dashboard starts only after the API becomes
healthy.

## Logs

```bash
docker compose logs --tail=100 api dashboard
```

Follow live logs with `docker compose logs -f api dashboard`. Press `Ctrl+C` to
stop following logs; this does not stop the containers.

## Persistence and data safety

Compose creates a separate named volume `financial-model-health-data` for the
Docker SQLite DB. It does not mount, overwrite or import your Mac's
`data/predictions_uci.db`. Your existing local prediction history remains
untouched.

Stop containers but keep their database:

```bash
docker compose down
```

Start again:

```bash
docker compose up -d
```

**Do not use `docker compose down -v` for routine cleanup.** The `-v` flag
deletes the named volume and its Docker prediction history.

## Verification checklist

1. `docker compose config` completes without errors.
2. Both containers start and become healthy.
3. API health reports healthy, model available and database healthy.
4. Dashboard loads and can reach the API.
5. Submit one synthetic test assessment; verify it appears in History.
6. Run `docker compose down`, then `docker compose up -d`; verify that test
   assessment remains in Docker-backed history.
7. Confirm your original Mac database remains present and unchanged.

Use synthetic inputs only. Do not enter personal, customer or account
identifiers. This model uses historical research data and is not validated for
real credit decisions.

## Troubleshooting

- Port 8002 or 8503 is busy: stop the conflicting local service or change the
  host-side port in `docker-compose.yml`, leaving the container-side port intact.
- API unhealthy: `docker compose logs --tail=150 api`; verify model and baseline
  files are included in the build.
- Dashboard cannot reach API: check its Compose environment is
  `FINANCIAL_MODEL_API_URL=http://api:8002`, then inspect dashboard logs.
- Rebuild after code or dependency changes: `docker compose up -d --build`.

## Scope limits

This phase provides repeatable local container deployment, health checks and
persistent storage. It does not yet provide Kubernetes, Redis, cloud hosting,
production TLS, external alert delivery, scheduled backups or production SLOs.
