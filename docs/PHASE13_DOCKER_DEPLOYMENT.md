# Phase 13 — Docker Deployment Design

## Runtime topology

- FastAPI container listens on port 8002; host loopback port 8002.
- Streamlit container listens on port 8501; host loopback port 8503.
- The dashboard calls the API over the Compose network using `http://api:8002`.
- SQLite prediction history uses named volume `financial-model-health-data`,
  mounted at `/var/lib/financial-model-health` in the API container.
- The model artifact and drift baseline are copied into the API image.

## Health model

The API health check evaluates the API health JSON and requires both model
artifact availability and database health. The dashboard waits for the API to
be healthy before startup. A separate Streamlit health endpoint checks the UI.

## Storage boundary

The Docker database volume is separate from the project `data/` directory. The
UCI baseline CSV remains at `/app/data/uci_credit_card_baseline.csv`; SQLite
writes to `/var/lib/financial-model-health/predictions_uci.db`. The Mac's local
SQLite database is not mounted into either container.

## Security and operations

- Both containers run as non-root `appuser`.
- Host ports bind to `127.0.0.1` by default.
- `.dockerignore` excludes local environments, databases, reports, backups and
  the original XLS research dataset from the build context.
- The model is a historical research demonstration, not a validated lending
  or credit-approval system.
- A persistent volume is not a backup; backup and restore procedures are
  required before production use.
