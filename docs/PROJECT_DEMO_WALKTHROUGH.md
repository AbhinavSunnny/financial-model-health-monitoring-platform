# Financial Model Health Monitoring Platform — Demo Walkthrough

## Purpose and positioning

This is a 5–7 minute walkthrough of the local MLOps demonstration. It shows the journey from a model assessment to audit history, operational monitoring, service telemetry and reliability evidence.

**Important:** The classifier uses the historical UCI Default of Credit Card Clients dataset. It is a technical research demonstration, not a validated lending, credit-approval or customer-decision system. Use synthetic example values only. Never enter names, account numbers or identifiable customer information.

## 1. Before the demonstration

Open Terminal in the project root:

```bash
cd ~/Desktop/financial-model-health-monitoring-platform
```

Check the containers without restarting them:

```bash
docker compose ps
```

The five services are:

- API — `http://localhost:8002`
- Streamlit dashboard — `http://localhost:8503`
- Prometheus — `http://localhost:9091`
- Grafana — `http://localhost:3001`
- Alertmanager — `http://localhost:9093`

The API and dashboard should show `healthy`. Prometheus should show the API and its own scrape targets as `up`.

Quick health checks:

```bash
curl -fsS http://localhost:8002/health
curl -fsS http://localhost:8503/_stcore/health
curl -fsS http://localhost:3001/api/health
```

Do not use `docker compose down -v`; it removes named volumes, including the prediction audit database and monitoring data.

## 2. Suggested presentation flow

### Part A — Explain the problem (30–45 seconds)

Suggested explanation:

> A machine-learning model is not finished when training ends. Once it is served through an application, the team also needs to know whether the API is available, whether the model artifact and database are accessible, how requests are performing, and whether errors or abnormal behaviour are increasing. This project demonstrates those operational controls around a historical credit-default classifier.

### Part B — Show the architecture (45–60 seconds)

Open `README.md` and show the architecture diagram, or open `docs/architecture.md`.

Explain the main flow:

1. A user interacts with the Streamlit interface.
2. Streamlit sends assessment requests to FastAPI over the Docker network.
3. FastAPI validates the request and calls the Scikit-learn model.
4. The API stores the result and input snapshot in SQLite with a request ID.
5. The API exposes service and request metrics for Prometheus.
6. Grafana visualises the metrics; Prometheus evaluates alert rules and forwards alerts to Alertmanager.

### Part C — Run one synthetic assessment (60–90 seconds)

Open `http://localhost:8503`.

1. Select **New assessment** in the sidebar.
2. Use the screen's prefilled demonstration values, or enter synthetic values only.
3. Click **Run risk assessment** once.
4. Point out the outcome, estimated probability, model name, timestamp and assessment reference.
5. Explain that the reference is used to trace the saved assessment.

A successful assessment is written to the Docker-backed SQLite audit database. It remains there across API container restarts. Avoid repeatedly submitting predictions just to make the graph move; each successful submission creates a persistent audit record.

Suggested explanation:

> The API returns the model output together with a unique request reference. We store the input snapshot, prediction, estimated probability and timestamp so the demonstration can show traceability and history.

### Part D — Show history and reports (30–45 seconds)

In Streamlit, select **History & reports**.

- Show the saved assessment list and request reference search.
- Point out the CSV and PDF report export options.
- Explain that the export is an audit-friendly view of stored demonstration records.

Do not display personal or sensitive data. The demonstration database should contain synthetic records only.

### Part E — Show operational checks (45–60 seconds)

In Streamlit, select **Operations**.

Point out the API status, model-artifact availability, total assessments, data-quality and drift information. Explain that drift and quality results depend on the configured baseline and the amount and suitability of available records; a small demonstration history is not proof of statistically reliable drift detection.

### Part F — Show observability in Grafana and Prometheus (60–90 seconds)

Open Grafana: `http://localhost:3001`.

Navigate to **Dashboards → Financial Model Health → Financial Model Health Overview**.

Show:

- API service health (`1` means healthy)
- Database health (`1` means healthy)
- Model artifact availability (`1` means available)
- API request rate
- HTTP 5xx error rate
- P95 response latency
- Prediction rate by class

A panel may show **No data** when no matching event occurred in the selected time range. For example, an empty 5xx panel can simply mean no 5xx observations have been recorded; it does not mean the error instrumentation is broken.

Open Prometheus: `http://localhost:9091/targets` and show that `financial-model-api` and `prometheus` are `UP`.

Useful read-only Prometheus queries:

```promql
up
```

```promql
financial_model_service_health
```

```promql
sum by (prediction) (financial_predictions_total)
```

### Part G — Explain alerting and recovery evidence (45–60 seconds)

Open Alertmanager: `http://localhost:9093`.

Explain that Prometheus evaluates six rules for API target availability, service health, database health, model-artifact availability, HTTP 5xx rate and P95 latency. Alertmanager currently routes to `local-review`; external email, Slack or webhook notifications are not configured.

The API outage alert and recovery cycle has already been tested and documented:

1. The API container was stopped deliberately.
2. Prometheus marked its target down and `FinancialModelApiTargetDown` entered `firing`.
3. The API was restarted.
4. Prometheus detected the target returning to `up` and the active-alert list cleared.

For a normal presentation, show the evidence in `docs/PHASE15_RELIABILITY_REPORT.md` rather than stopping the live API during the demo. If you do repeat this test, do it only in the local demo environment and restart the API immediately after confirming the alert.

## 3. Test and reliability evidence to mention

The following results were observed in the local environment and recorded in `docs/PHASE15_RELIABILITY_REPORT.md`:

| Test | Observed result |
|---|---|
| Local pytest suite | 37 passed, 3 deprecation warnings |
| 10 concurrent read-only health users, 60 seconds | 570 requests, 0 failures, P95 19 ms |
| 20 concurrent read-only health users, 60 seconds | 1,092 requests, 0 failures, P95 17 ms |
| API restart persistence | 5 records before and after restart |
| SQLite backup and restore verification | `integrity_check = ok`, 5 records restored |
| 20-user test container stability | No OOM kills and no container restarts observed |
| Prometheus targets after recovery | API and Prometheus targets `up` |
| GitHub Actions Run #6 | Successful: tests, API readiness, Locust, Compose validation, API and dashboard image builds |

The Locust tests above used read-only endpoints. They do not measure prediction throughput or establish production capacity or a production SLA. The reported latency and throughput are local-machine results only.

GitHub Actions Run #6:

https://github.com/AbhinavSunnny/financial-model-health-monitoring-platform/actions/runs/52084846841

Repository:

https://github.com/AbhinavSunnny/financial-model-health-monitoring-platform

## 4. Security and operational design points

The current local Compose deployment includes:

- Non-root users for the API, dashboard and monitoring services.
- `cap_drop: ALL` and `no-new-privileges:true` on all five services.
- Memory limits: API 512 MiB, dashboard 768 MiB, Prometheus 512 MiB, Alertmanager 256 MiB, Grafana 1 GiB.
- `unless-stopped` restart policies.
- Host ports bound to `127.0.0.1`.
- Grafana password required through the local `.env` file.
- `.env` excluded from Git and restricted to owner read/write permissions.
- Persistent named volumes for prediction and monitoring data.

The local SQLite backup created during validation is stored at:

`~/Documents/fmhmp-backups/phase15_predictions_backup.db`

That is a same-machine backup, not off-device disaster recovery.

## 5. Known limitations to state clearly

The platform is a local portfolio and engineering demonstration. The following have not been demonstrated as production controls:

- External API authentication and role-based authorization.
- Public HTTPS/TLS deployment.
- Managed secrets storage.
- Scheduled off-device backup and disaster recovery.
- External notification delivery from Alertmanager.
- Independent security review or penetration testing.
- Production-scale, long-duration or inference-heavy load testing.
- Validation of the model for real credit or lending decisions.

## 6. Suggested closing statement

> I built and containerised an end-to-end ML service, added persistent prediction audit records, data-quality and drift checks, application metrics, dashboards and alerting, and then tested recovery, backup/restore and read-only load behaviour. The local validation and CI results are documented in the repository. I have also identified the remaining controls needed before this could be considered for a real production environment.

## 7. Final pre-demo checklist

- [ ] `docker compose ps` shows all five services running.
- [ ] API health returns `healthy`.
- [ ] Streamlit health returns `ok`.
- [ ] Prometheus targets show API and Prometheus as `UP`.
- [ ] Grafana dashboard opens and loads its Prometheus data source.
- [ ] `.env` exists locally and is not committed.
- [ ] Only synthetic demonstration inputs are used.
- [ ] No external or real customer information is visible.
- [ ] `docker compose down -v` is not used.
- [ ] Phase 15 report and GitHub Actions Run #6 are available as evidence.
