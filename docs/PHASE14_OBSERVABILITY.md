# Phase 14 — Observability Design and Runbook

## Telemetry path

FastAPI exposes Prometheus-format metrics at `/metrics`. Prometheus scrapes the API on the Compose network (`api:8002`) every 15 seconds, stores 15 days of samples in its named volume, and evaluates alert rules. Grafana reads Prometheus through its provisioned internal datasource. Prometheus forwards alert events to Alertmanager.

## Service and dependency health metrics

- `financial_model_service_health`: 1 only when the model artifact and database health checks pass.
- `financial_model_model_artifact_available`: 1 when the expected trained model file exists.
- `financial_model_database_health`: 1 when a SQLite `SELECT 1` check succeeds.

These gauges are refreshed whenever `/health` is called. Docker's API health check calls this endpoint periodically; Prometheus separately scrapes `/metrics`.

## Existing API telemetry

- `http_requests_total{method}`
- `http_request_duration_seconds{method}` histogram
- `http_errors_total{method,status_code}`
- `financial_predictions_total{prediction}`

Avoid high-cardinality labels such as request IDs, customer identifiers or raw feature values. They must not be added to Prometheus labels.

## Initial alert thresholds

The included rules identify API scrape failure, degraded model/database/service health, elevated HTTP 5xx rate and sustained P95 latency above 500 ms. Thresholds are operational starting points for a local demo, not approved production SLOs.

## Notification boundary

Alertmanager is configured with a local review/no-notification receiver. This makes alert routing, grouping and active alert review available in its UI without inventing a user's notification endpoint or embedding credentials. A real email, chat or webhook integration is a separate configuration step.
