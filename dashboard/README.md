# Monitoring Dashboard

A lightweight Streamlit dashboard that reads monitoring information from the local FastAPI service.

## Run

From the project root, with the virtual environment activated:

```bash
streamlit run dashboard/app.py
```

FastAPI must already be running at `http://127.0.0.1:8001`. Change the API URL in the dashboard sidebar if needed.

The dashboard reads `/health` and `/monitoring/summary`. It does not modify prediction records or model files.
