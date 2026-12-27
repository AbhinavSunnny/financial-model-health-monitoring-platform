# Phase 14 — Observability, Dashboards and Alerting

## Goal

Add a local-first monitoring stack to the existing Docker deployment:

- Prometheus scrapes FastAPI metrics every 15 seconds and evaluates alert rules.
- Grafana loads a provisioned Financial Model Health dashboard.
- Alertmanager receives Prometheus alerts and groups them for review.
- Named Docker volumes preserve monitoring data independently of the API prediction database.

This phase does not change the existing `financial-model-health-data` volume.

## Components and local URLs

| Component | URL | Purpose |
|---|---|---|
| FastAPI | http://localhost:8002 | Application and `/metrics` endpoint |
| Streamlit | http://localhost:8503 | Existing assessment and operations UI |
| Prometheus | http://localhost:9090 | Targets, queries and alert rule status |
| Grafana | http://localhost:3000 | Provisioned operational dashboard |
| Alertmanager | http://localhost:9093 | Active alerts, grouping and silences |

Grafana uses the local administrator account from `.env`. Create a local password before starting the stack.

## 1. Configure Grafana credentials

From the project root:

```bash
cp .env.example .env
```

Edit `.env` and replace `GRAFANA_ADMIN_PASSWORD` with a unique strong password. `.env` is ignored by Git; do not commit it or share it.

## 2. Validate configuration

```bash
docker compose config --quiet
```

The CI workflow also validates Prometheus rules with `promtool` and Alertmanager configuration with `amtool`.

## 3. Rebuild and start the complete stack

The API code adds health gauges to `/metrics`, so rebuild the API and start all monitoring services:

```bash
docker compose up -d --build
```

Check status:

```bash
docker compose ps
```

Prometheus, Grafana and Alertmanager may take a short time to become available after their images are downloaded for the first time.

## 4. Verify telemetry

Check API metric exposition:

```bash
curl -fsS http://localhost:8002/metrics | grep -E 'financial_model_service_health|financial_model_database_health|financial_model_model_artifact_available|http_requests_total|http_request_duration_seconds'
```

Open Prometheus targets at http://localhost:9090/targets. The `financial-model-api` target should show `UP`.

Useful Prometheus queries:

```promql
financial_model_service_health
```

```promql
sum(rate(http_requests_total{job="financial-model-api"}[5m]))
```

```promql
histogram_quantile(0.95, sum by (le) (rate(http_request_duration_seconds_bucket{job="financial-model-api"}[5m])))
```

## 5. Open Grafana

Go to http://localhost:3000 and sign in using the username and password from `.env`.

Open Dashboards → Financial Model Health → Financial Model Health Overview. The Prometheus datasource and dashboard are provisioned automatically.

Panels include API service health, database health, model-artifact availability, request rate, HTTP 5xx rate, P95 latency and prediction rate by model class.

## 6. Review alerts

Open Prometheus → Alerts at http://localhost:9090/alerts or Alertmanager at http://localhost:9093.

Initial alert rules:

- API metrics target unavailable for 1 minute.
- API service health degraded for 1 minute.
- Database health probe unavailable for 1 minute.
- Trained model artifact unavailable for 1 minute.
- HTTP 5xx rate above 5% for 5 minutes.
- API P95 response latency above 500 ms for 5 minutes.

The 5% error-rate and 500 ms P95 conditions are initial warning thresholds for this local demonstration. They are not production SLOs. Baseline representative traffic and agree SLOs before release.

Alertmanager currently uses a `local-review` receiver with no outbound notification integration. Firing alerts can be inspected in Prometheus and Alertmanager; email, Slack, Teams or webhook delivery is not configured yet. Add a real destination and credentials through a secret mechanism before relying on notifications. Do not put webhook tokens or SMTP passwords in this repository.

## 7. Persistence and safe shutdown

Monitoring data uses separate named volumes:

- `financial-model-health-prometheus-data`
- `financial-model-health-grafana-data`
- `financial-model-health-alertmanager-data`

The existing prediction database remains in `financial-model-health-data`.

Safe stop (preserves all named volumes):

```bash
docker compose down
```

Start again:

```bash
docker compose up -d
```

Do **not** run `docker compose down -v` unless you intentionally want to delete all named volumes, including the prediction audit history and monitoring history.

## 8. Operational runbook

### API target is DOWN

```bash
docker compose ps
docker compose logs --tail=100 api
curl -fsS http://localhost:8002/health
```

Check whether the API container is running and whether the health endpoint is healthy. If it is not healthy, investigate the log before restarting it.

### Database health alert

```bash
docker compose exec api python -c "import os, sqlite3; p=os.environ['FINANCIAL_MODEL_DB_PATH']; c=sqlite3.connect(p); print('database:', p); print('records:', c.execute('SELECT COUNT(*) FROM prediction_audit').fetchone()[0]); c.close()"
docker volume inspect financial-model-health-data
```

Do not delete the volume. Take a backup before any repair operation.

### Grafana has no data

1. Check that Prometheus is running at http://localhost:9090.
2. Check http://localhost:9090/targets and confirm `financial-model-api` is `UP`.
3. Check the Prometheus datasource in Grafana → Connections → Data sources.
4. Confirm that the API `/metrics` endpoint responds.

## Limitations and next steps

- Prometheus retains 15 days of local time-series data by default.
- Named volumes provide persistence, not backup or disaster recovery.
- Alertmanager notification delivery requires a configured real receiver.
- Local Docker metrics are not a production availability guarantee.
- Drift and prediction quality require representative, reviewed reference data; infrastructure metrics alone do not prove model correctness.
