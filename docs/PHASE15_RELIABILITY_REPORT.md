# Phase 15 – Production Readiness & Reliability Validation

## 1. Objective

Evaluate the security, reliability, resource usage, recovery behaviour and
operational readiness of the Financial Model Health Monitoring Platform.

This phase validates a local demonstration deployment. It does not certify
the platform for production lending or real financial decision-making.

## 2. Environment

- Hardware: Apple MacBook Air M1, 16 GB RAM
- Python: 3.11.4
- Docker Engine: 29.10.2
- Docker Compose: 5.8.1
- API: FastAPI
- Dashboard: Streamlit
- Monitoring: Prometheus, Grafana and Alertmanager
- Database: SQLite

## 3. Security Hardening

The following controls were implemented and verified:

| Control | Result |
|---|---|
| API runs as non-root appuser | Verified |
| Dashboard runs as non-root appuser | Verified |
| Prometheus runs as nobody | Verified |
| Alertmanager runs as nobody | Verified |
| Grafana runs as UID 472 | Verified |
| Privileged mode disabled | All five containers |
| Linux capabilities dropped | cap_drop: ALL |
| Privilege escalation restricted | no-new-privileges |
| Container restart policy | unless-stopped |
| Grafana password fallback removed | Verified |
| Grafana password required through .env | Verified |
| .env excluded from Git | Verified |
| .env file permissions | 600 |
| Published service ports | Bound to 127.0.0.1 |

## 4. Container Resource Limits

Configured and verified limits:

| Service | Memory limit |
|---|---:|
| API | 512 MiB |
| Dashboard | 768 MiB |
| Prometheus | 512 MiB |
| Grafana | 1 GiB |
| Alertmanager | 256 MiB |

Observed memory usage after the 20-user load test:

| Service | Observed usage |
|---|---:|
| API | 120.6 MiB |
| Dashboard | 56.92 MiB |
| Prometheus | 72.45 MiB |
| Grafana | 395.8 MiB |
| Alertmanager | 25.63 MiB |

These are point-in-time measurements, not peak-memory guarantees.

## 5. Load Testing Results

Tests used the existing read-only health endpoint Locust scenario.
Each test ran for 60 seconds against the local Docker deployment.

### 10 concurrent users

| Metric | Result |
|---|---:|
| Requests | 570 |
| Failed requests | 0 |
| Average response time | 12.54 ms |
| P95 response time | 19 ms |
| Maximum response time | 56.64 ms |
| Approximate throughput | 9.5 requests/sec |

### 20 concurrent users

| Metric | Result |
|---|---:|
| Requests | 1,092 |
| Failed requests | 0 |
| Average response time | 11 ms |
| P95 response time | 17 ms |
| Maximum response time | 73 ms |
| Throughput | 18.33 requests/sec |

Both tests completed successfully with zero failed requests.

These results represent a local read-only health-check workload, not production
capacity, prediction throughput or a contractual service-level objective.

## 6. Restart and Failure-Recovery Validation

### API restart

- Prediction records before restart: 5
- Prediction records after restart: 5
- API health after restart: healthy
- Database health after restart: healthy
- Model artifact available: true

### API outage alert

- API container was intentionally stopped.
- Prometheus detected the unavailable target.
- FinancialModelApiTargetDown entered the firing state.
- API container was restarted.
- Prometheus target returned to 1.
- Active alerts returned to an empty list.

### Container stability

After the 20-user load test, all five containers reported:

- OOMKilled: false
- RestartCount: 0

## 7. Database Backup and Restore Test

A consistent SQLite backup was created using SQLite's online backup API.

| Check | Result |
|---|---|
| Backup creation | Successful |
| Backup integrity_check | ok |
| Records in backup | 5 |
| Restore to separate test database | Successful |
| Restored database integrity_check | ok |
| Restored records | 5 |
| Live database overwritten | No |
| Backup file permissions | 600 |

Local backup location:

`~/Documents/fmhmp-backups/phase15_predictions_backup.db`

The backup is stored on the same Mac. Off-device disaster recovery has not
yet been configured.

## 8. Monitoring Validation

- API health endpoint returned healthy.
- Streamlit health endpoint returned ok.
- Grafana health endpoint returned database ok.
- Prometheus API target returned up = 1.
- Prometheus self-monitoring target returned up = 1.
- Six Prometheus alert rules loaded.
- Alertmanager connection was active and its cluster reported ready.
- Grafana dashboard displayed service, model and database health metrics.

The configured Alertmanager receiver is local-review. External email, Slack
or other notification delivery has not been configured or tested.

## 9. Automated Regression Tests

Final local test execution:

`python -m pytest -q`

Result:

- 37 passed
- 3 warnings
- 0 failures

The warnings are deprecation warnings relating to Starlette/httpx and
FastAPI's on_event startup mechanism.

Docker Compose configuration validation also passed.

Phase 14 GitHub Actions run #4 completed successfully, including automated
tests, API readiness, Locust smoke test, Compose validation and Docker image
builds. This CI result applies to the Phase 14 commit; Phase 15 changes require
their own CI run.

## 10. Remaining Production-Readiness Gaps

The following capabilities have not been demonstrated:

1. External API authentication and role-based authorization.
2. HTTPS/TLS for deployment beyond the local machine.
3. Integration with a managed secrets provider.
4. Scheduled off-device backups and a tested disaster-recovery procedure.
5. External alert notification delivery.
6. Production-scale and long-duration performance testing.
7. Security scanning and independent penetration testing.
8. Automated monitoring of CPU and disk capacity under sustained workloads.

The platform should remain a research and demonstration system until
appropriate controls and independent validation are implemented.

## 11. Overall Assessment

The local deployment passed the tested functional, monitoring, container
hardening, restart recovery, database persistence, backup/restore and
read-only load-test scenarios.

The results provide evidence of local reliability under the tested
conditions. They do not establish production readiness or a production SLA.

## 12. Evidence and Reproducibility

The implementation, test configuration, dashboard, alert rules and supporting
documentation are maintained in the project repository.

Relevant evidence includes the local pytest output, Locust CSV reports,
Docker inspection output, Prometheus API responses and SQLite restore test.
