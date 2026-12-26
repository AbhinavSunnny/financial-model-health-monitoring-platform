# System Architecture

## Data flow
1. Financial data enters the ingestion layer.
2. Input validation checks data quality.
3. The ML model generates a prediction.
4. FastAPI serves the prediction.
5. SQLite stores prediction history and audit data.
6. Prometheus collects service metrics.
7. Streamlit displays operational health and model status.

## Components
- API: request handling and health checks
- ML: training, model loading and inference
- Monitoring: latency, errors, drift and input quality
- Database: persistent prediction and audit records
- Dashboard: operational visibility
- Tests: functional and reliability verification
