Phase 13 Docker patch contents:
- Dockerfile.api and Dockerfile.dashboard
- docker-compose.yml
- requirements-api-docker.txt and requirements-dashboard-docker.txt
- .dockerignore
- dashboard/app.py (updated to read FINANCIAL_MODEL_API_URL)
- scripts/phase13_apply_dashboard_config.py (optional safe patch helper)
- docs/PHASE13_DOCKER_DEPLOYMENT.md and PHASE13_SETUP.md
- .github/workflows/ci-performance.yml (adds two Docker image build checks)

Extract into the existing project root and allow folder merging. Review the
changed workflow and dashboard files before committing. Do not use `docker
compose down -v` unless you intentionally want to delete the Docker database
volume.
