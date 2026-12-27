# Financial Model Health Monitoring Platform

An end-to-end local MLOps platform for monitoring the health, performance, data quality, and operational reliability of a machine-learning service.

The platform combines a trained Scikit-learn model, FastAPI inference API, SQLite prediction audit storage, a Streamlit interface, and a Prometheus-based observability stack.

> **Research demonstration only:** The classifier uses the historical UCI Default of Credit Card Clients dataset. It is not validated for real lending, credit approval, or financial decision-making.

---

## Project overview

This project demonstrates how an ML service can be operated and monitored beyond the initial model-training stage. It provides:

- Model inference through a REST API.
- Persistent prediction history and audit records.
- Input data-quality and drift monitoring.
- API, model-artifact, and database health checks.
- Request-count, error, and response-latency metrics.
- Prometheus alert rules and Grafana dashboards.
- Containerized deployment with Docker Compose.
- Automated tests, load tests, and GitHub Actions CI.

## Architecture

```mermaid
flowchart TB
    U[User / Browser] --> UI[Streamlit Dashboard]
    UI --> API[FastAPI Service]
    API --> ML[Scikit-learn Random Forest]
    API --> DB[(SQLite Prediction Audit DB)]
    API --> METRICS[/metrics Endpoint/]
    API --> HEALTH[/health Endpoint/]
    API --> QUALITY[Data Quality and Drift Checks]
    METRICS --> PROM[Prometheus]
    PROM --> GRAF[Grafana Dashboard]
    PROM --> AM[Alertmanager]
    TESTS[Pytest and Locust] --> API
    CI[GitHub Actions] --> TESTS
    CI --> BUILD[Docker Image Builds]
```

## Technology stack

| Layer | Technologies |
|---|---|
| Language | Python 3.11 |
| Machine learning | Scikit-learn, Joblib, Pandas, NumPy |
| API | FastAPI, Uvicorn |
| User interface | Streamlit |
| Database | SQLite |
| Metrics | Prometheus Client, Prometheus |
| Dashboards | Grafana |
| Alert management | Alertmanager |
| Containers | Docker, Docker Compose |
| Testing | Pytest, Locust |
| CI/CD | GitHub Actions |

## Application components

### Machine-learning service

- Loads the trained `UCI_RandomForestClassifier` model.
- Accepts validated prediction requests.
- Returns a predicted class and estimated probability.
- Assigns a request ID for traceability.

### Prediction audit database

- Stores prediction inputs, outputs, probabilities, and timestamps.
- Maintains unique request IDs.
- Preserves records in a named Docker volume.
- Supports prediction-history retrieval.

### Data quality and drift monitoring

- Evaluates prediction-history data quality.
- Checks data distributions against the configured baseline.
- Applies safeguards before reporting drift.
- Exposes monitoring summaries through API endpoints.

### Observability and alerting

Prometheus collects application metrics and evaluates six configured alert rules covering API availability, service health, database health, model-artifact availability, HTTP 5xx rate, and P95 latency.

Grafana provides a provisioned operational dashboard. Alertmanager handles alert grouping and local review.

The current Alertmanager receiver is `local-review`; outbound email, Slack, and webhook notifications are not configured.

## Local application URLs

The current Docker Compose configuration publishes these host ports:

| Component | URL |
|---|---|
| Streamlit dashboard | http://localhost:8503 |
| FastAPI service | http://localhost:8002 |
| FastAPI interactive API docs | http://localhost:8002/docs |
| API health | http://localhost:8002/health |
| Prometheus metrics | http://localhost:8002/metrics |
| Prometheus UI | http://localhost:9091 |
| Grafana | http://localhost:3001 |
| Alertmanager | http://localhost:9093 |

Host ports are bound to `127.0.0.1` for local access. Prometheus and Grafana use internal Docker-network addresses when communicating with one another and with the API.

## Quick start

### Prerequisites

- macOS, Linux, or Windows with Docker Desktop / Docker Engine.
- Docker Compose.
- Git.
- OpenSSL for generating a local Grafana password.

### 1. Clone the repository

```bash
git clone https://github.com/AbhinavSunnny/financial-model-health-monitoring-platform.git
cd financial-model-health-monitoring-platform
```

### 2. Configure Grafana credentials

Create a local `.env` file with a generated password:

```bash
umask 077
printf 'GRAFANA_ADMIN_USER=admin\nGRAFANA_ADMIN_PASSWORD=%s\n' \
  "$(openssl rand -hex 24)" > .env
chmod 600 .env
```

Keep `.env` private. It is excluded from Git. Do not commit or share it.

### 3. Build and start the platform

```bash
docker compose config --quiet
docker compose up -d --build
docker compose ps
```

Wait until the API and dashboard report healthy.

### 4. Open the applications

- Streamlit dashboard: http://localhost:8503
- Grafana: http://localhost:3001

Sign in to Grafana using the username and password configured in `.env`. The Prometheus data source and Financial Model Health dashboard are provisioned by Docker Compose.

## API endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/health` | API, model-artifact, and database health |
| POST | `/predict` | Generate a model prediction |
| GET | `/predictions` | Retrieve prediction audit history |
| GET | `/monitoring/summary` | Combined monitoring summary |
| GET | `/monitoring/data-quality` | Data-quality assessment |
| GET | `/monitoring/drift` | Drift assessment |
| GET | `/metrics` | Prometheus metrics exposition |

Use the interactive API documentation at `/docs` to inspect request schemas and try endpoints with synthetic test data.

## Prometheus metrics

The API exposes metrics including:

- `http_requests_total`
- `http_request_duration_seconds`
- `http_errors_total`
- `financial_predictions_total`
- `financial_model_service_health`
- `financial_model_model_artifact_available`
- `financial_model_database_health`

Avoid adding request IDs, customer identifiers, or raw feature values as Prometheus labels because they can create high-cardinality time series and expose sensitive information.

## Reliability and security

The local Docker deployment includes:

- Non-root API and dashboard users.
- Non-root monitoring container users.
- Dropped Linux capabilities (`cap_drop: ALL`).
- `no-new-privileges` container security option.
- Per-service memory limits.
- Restart policy `unless-stopped`.
- Health checks for API and dashboard.
- Loopback-only published host ports.
- Required Grafana password from `.env`.
- Persistent named volumes for prediction and monitoring data.

The SQLite prediction database is stored in the Docker volume `financial-model-health-data`.

**Do not use `docker compose down -v` for routine shutdown.** The `-v` option removes named volumes and can delete prediction history and monitoring data.

Stop containers while preserving volumes:

```bash
docker compose down
```

Start them again:

```bash
docker compose up -d
```

## Testing and validation

Run the local regression suite:

```bash
python -m pytest -q
```

Run the read-only health load test:

```bash
locust -f load_tests/health_only_locustfile.py \
  --headless \
  -H http://localhost:8002 \
  -u 10 \
  -r 2 \
  -t 60s \
  --only-summary
```

The GitHub Actions workflow runs automated tests, API readiness checks, a read-only Locust smoke test, Docker Compose configuration validation, and API/dashboard image builds.

### Recorded local validation evidence

| Validation | Observed result |
|---|---|
| Pytest | 37 passed, 3 warnings |
| 10-user read-only test | 570 requests, 0 failures |
| 10-user P95 latency | 19 ms |
| 20-user read-only test | 1,092 requests, 0 failures |
| 20-user P95 latency | 17 ms |
| API outage alert | Fired as expected |
| API recovery | Target returned to `up` |
| API restart persistence | 5 records before and after |
| SQLite backup and restore | Integrity `ok`, 5 records restored |
| Container OOM/restart check | No OOM kills or unexpected restarts in the test |
| Prometheus targets | API and Prometheus targets `up` |

These load-test measurements are from a local, read-only health-endpoint workload. They are not production-capacity results, prediction-throughput benchmarks, or contractual service-level objectives.

See `docs/PHASE15_RELIABILITY_REPORT.md` for detailed evidence, environment, security checks, and remaining limitations.

## Repository structure

```text
.
├── app/                    # FastAPI application and database access
├── dashboard/              # Streamlit application
├── ml/                     # Model artifact and ML code
├── data/                   # Dataset and baseline data
├── monitoring/
│   ├── prometheus/         # Scrape configuration and alert rules
│   ├── grafana/            # Dashboard and provisioning
│   └── alertmanager/       # Alert routing configuration
├── load_tests/             # Locust workloads
├── tests/                  # Pytest test suite
├── scripts/                # Utility and validation scripts
├── docs/                   # Architecture and phase reports
├── Dockerfile.api
├── Dockerfile.dashboard
├── docker-compose.yml
└── .github/workflows/      # GitHub Actions CI
```

## Project documentation

- `docs/architecture.md` — system architecture.
- `docs/PHASE11_LOAD_TESTING.md` — load-testing methodology.
- `docs/PHASE13_DOCKER_DEPLOYMENT.md` — Docker deployment design.
- `docs/PHASE14_OBSERVABILITY.md` — monitoring and alerting runbook.
- `docs/PROJECT_DEMO_WALKTHROUGH.md` — end-to-end project demonstration guide.
- `docs/PHASE15_RELIABILITY_REPORT.md` — security, reliability, and test evidence.
- `PHASE13_SETUP.md` — containerization setup.
- `PHASE14_SETUP.md` — observability setup.

## Important limitations

This is a local portfolio and engineering demonstration. It does not currently demonstrate:

- Production-grade authentication and role-based authorization.
- Public HTTPS/TLS deployment.
- Managed secrets integration.
- Off-device scheduled backups and disaster recovery.
- External alert notification delivery.
- Independent penetration testing.
- Production-scale, long-duration performance testing.
- Model validation for real lending or credit decisions.

Do not use real customer information or personally identifiable financial data in this demonstration.

## License

No license has been specified yet. Contact the repository owner before redistributing or reusing this project.
