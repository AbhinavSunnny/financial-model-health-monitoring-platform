# Financial Model Health Monitoring Platform

A local MLOps platform for monitoring the health,
performance, and reliability of a financial ML service.

## Architecture
- FastAPI: model serving and health endpoints
- Scikit-learn: financial risk classification
- SQLite: prediction history and audit records
- Prometheus: application metrics
- Streamlit: operational dashboard
- Pytest: automated testing

## Project structure
- app: application entry point
- api: API endpoints
- ml: model training and inference
- monitoring: metrics and drift detection
- dashboard: Streamlit dashboard
- tests: automated tests
- data: datasets and model inputs
- scripts: utility scripts
- docs: project documentation

## Setup
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
