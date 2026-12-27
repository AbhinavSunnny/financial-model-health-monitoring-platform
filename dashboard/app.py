"""FinTech-style user workspace and operational console for the UCI demo model."""
import csv
import io
import json
import os
import urllib.error
import urllib.request
from datetime import datetime, timezone

import pandas as pd
import streamlit as st

DEFAULT_API_URL = os.getenv("FINANCIAL_MODEL_API_URL", "http://127.0.0.1:8002")
FEATURES = [
    "LIMIT_BAL", "PAY_0", "PAY_2", "PAY_3", "PAY_4", "PAY_5", "PAY_6",
    "BILL_AMT1", "BILL_AMT2", "BILL_AMT3", "BILL_AMT4", "BILL_AMT5", "BILL_AMT6",
    "PAY_AMT1", "PAY_AMT2", "PAY_AMT3", "PAY_AMT4", "PAY_AMT5", "PAY_AMT6",
]
DEFAULTS = {
    "LIMIT_BAL": 200000,
    "PAY_0": 1, "PAY_2": 0, "PAY_3": 0, "PAY_4": 0, "PAY_5": 0, "PAY_6": 0,
    "BILL_AMT1": 50000, "BILL_AMT2": 48000, "BILL_AMT3": 45000,
    "BILL_AMT4": 42000, "BILL_AMT5": 40000, "BILL_AMT6": 38000,
    "PAY_AMT1": 5000, "PAY_AMT2": 4000, "PAY_AMT3": 3500,
    "PAY_AMT4": 3000, "PAY_AMT5": 2500, "PAY_AMT6": 2000,
}

st.set_page_config(page_title="FinSight | Model Health", page_icon="◈", layout="wide")
st.markdown("""
<style>
.stApp {background:#f4f7fb;color:#15243a}
.block-container {padding-top:1.6rem;max-width:1440px}
[data-testid="stMetric"] {background:white;border:1px solid #e4eaf2;padding:16px;border-radius:13px}
section[data-testid="stSidebar"] {background:#101f35}
section[data-testid="stSidebar"] * {color:#edf4ff !important}
.hero {background:linear-gradient(115deg,#10243e,#1c4265);padding:25px 30px;border-radius:18px;color:white;margin-bottom:20px}
.hero h1 {color:white;margin:0;font-size:30px}.hero p {color:#d8e5f2;margin:6px 0 0}
.panel {background:white;border:1px solid #e4eaf2;border-radius:14px;padding:18px 20px;margin:8px 0 16px}
.small-note {color:#64748b;font-size:13px}
</style>
""", unsafe_allow_html=True)

with st.sidebar:
    st.markdown("## ◈ FinSight")
    st.caption("FINANCIAL MODEL WORKSPACE")
    page = st.radio("Navigation", ["New assessment", "History & reports", "Operations"], label_visibility="collapsed")
    st.divider()
    api_url = st.text_input("API service URL", value=DEFAULT_API_URL).strip().rstrip("/")
    st.caption("Local demonstration environment")


def api_request(path, method="GET", payload=None):
    data = json.dumps(payload).encode() if payload is not None else None
    headers = {"Accept": "application/json"}
    if data is not None:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(f"{api_url}{path}", data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=15) as response:
            return json.loads(response.read().decode()), None
    except urllib.error.HTTPError as exc:
        try: detail = json.loads(exc.read().decode()).get("detail", "Request failed")
        except Exception: detail = "Request failed"
        return None, f"API returned HTTP {exc.code}: {detail}"
    except Exception as exc:
        return None, f"Could not connect to API: {exc}"


def hero(title, subtitle):
    st.markdown(f'<div class="hero"><h1>{title}</h1><p>{subtitle}</p></div>', unsafe_allow_html=True)


def get_history(limit=500, request_id=""):
    suffix = f"?limit={limit}"
    if request_id.strip():
        from urllib.parse import quote
        suffix += "&request_id=" + quote(request_id.strip())
    return api_request("/predictions" + suffix)


if page == "New assessment":
    hero("Financial risk assessment", "Enter account repayment and billing information to run a model assessment.")
    health, error = api_request("/health")
    if error:
        st.error(error)
        st.info("Start the API in Terminal, then refresh this page. Example: uvicorn app.main:app --host 127.0.0.1 --port 8002")
        st.stop()
    st.caption(f"Service: {health.get('model_name','Unknown')}  ·  Dataset: historical UCI research data")
    st.warning("Demonstration only. This model uses historical research data and is not validated for real lending, credit approval, or customer decisions. Do not enter names, account numbers, or other identifying information.")
    with st.form("risk_assessment_form"):
        st.markdown("#### Credit profile")
        c1, c2 = st.columns(2)
        with c1:
            payload = {"LIMIT_BAL": st.number_input("Credit limit (NT dollars)", min_value=0.0, max_value=10000000.0, value=float(DEFAULTS["LIMIT_BAL"]), step=10000.0, help="Historical dataset field: LIMIT_BAL.")}
        with c2:
            st.markdown("<div class='small-note'>Repayment status: -2 = no consumption, -1 = paid in full, 0 = use of revolving credit, 1–8 = months of payment delay.</div>", unsafe_allow_html=True)
        st.markdown("#### Recent repayment status")
        status_cols = st.columns(3)
        for i, key in enumerate(["PAY_0", "PAY_2", "PAY_3", "PAY_4", "PAY_5", "PAY_6"]):
            with status_cols[i % 3]:
                payload[key] = st.selectbox(f"{key} · repayment status", options=list(range(-2, 9)), index=list(range(-2, 9)).index(DEFAULTS[key]), help="-2 no consumption · -1 paid in full · 0 revolving credit · 1–8 delayed months")
        st.markdown("#### Monthly bill amounts")
        bill_cols = st.columns(3)
        for i, key in enumerate([f"BILL_AMT{n}" for n in range(1, 7)]):
            with bill_cols[i % 3]:
                payload[key] = st.number_input(f"{key} · NT dollars", min_value=-100000000.0, max_value=100000000.0, value=float(DEFAULTS[key]), step=1000.0)
        st.markdown("#### Monthly payment amounts")
        pay_cols = st.columns(3)
        for i, key in enumerate([f"PAY_AMT{n}" for n in range(1, 7)]):
            with pay_cols[i % 3]:
                payload[key] = st.number_input(f"{key} · NT dollars", min_value=0.0, max_value=100000000.0, value=float(DEFAULTS[key]), step=500.0)
        submitted = st.form_submit_button("Run risk assessment", type="primary", use_container_width=True)
    if submitted:
        result, error = api_request("/predict", method="POST", payload=payload)
        if error:
            st.error(error)
        else:
            st.session_state["latest_assessment"] = result
    result = st.session_state.get("latest_assessment")
    if result:
        st.divider()
        st.markdown("### Assessment result")
        a, b, c = st.columns(3)
        a.metric("Model outcome", "Default risk" if result["prediction"] == 1 else "No default risk")
        b.metric("Estimated default probability", f"{result['default_probability']:.1%}")
        c.metric("Assessment reference", result["request_id"][:12] + "…")
        if result["prediction"] == 1:
            st.error("The model classified this input as default risk.")
        else:
            st.success("The model classified this input as no default risk.")
        st.caption(f"Model: {result['model_name']} · Timestamp: {result['timestamp']}")
        st.info("This is a model output, not a probability calibrated for a real applicant and not a lending recommendation. Review the underlying data and model limitations before any consequential use.")

elif page == "History & reports":
    hero("Assessment history & reports", "Review saved assessments and export an audit-friendly report.")
    search = st.text_input("Search by assessment reference", placeholder="Paste part of a request ID")
    history, error = get_history(500, search)
    if error:
        st.error(error)
    else:
        records = history.get("records", [])
        st.metric("Matching assessments", history.get("count", 0))
        if records:
            view = pd.DataFrame([{
                "Date (UTC)": r["created_at"], "Reference": r["request_id"],
                "Outcome": "Default risk" if r["prediction"] == 1 else "No default risk",
                "Default probability": f"{r['default_probability']:.1%}",
            } for r in records])
            st.dataframe(view, use_container_width=True, hide_index=True)
            # CSV contains the stored model inputs for traceability; user is warned above not to enter PII.
            csv_buffer = io.StringIO()
            fieldnames = ["request_id", "created_at", "prediction", "prediction_label", "default_probability", *FEATURES]
            writer = csv.DictWriter(csv_buffer, fieldnames=fieldnames)
            writer.writeheader()
            for r in records:
                row = {"request_id": r["request_id"], "created_at": r["created_at"],
                       "prediction": r["prediction"],
                       "prediction_label": "default_risk" if r["prediction"] == 1 else "no_default_risk",
                       "default_probability": r["default_probability"], **r["input"]}
                writer.writerow(row)
            stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
            d1, d2 = st.columns(2)
            d1.download_button("Download CSV report", data=csv_buffer.getvalue().encode("utf-8-sig"), file_name=f"financial_assessments_{stamp}.csv", mime="text/csv", use_container_width=True)
            try:
                from reportlab.lib import colors
                from reportlab.lib.pagesizes import A4, landscape
                from reportlab.lib.styles import getSampleStyleSheet
                from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
                pdf_buffer = io.BytesIO()
                doc = SimpleDocTemplate(pdf_buffer, pagesize=landscape(A4), rightMargin=28, leftMargin=28, topMargin=28, bottomMargin=28)
                styles = getSampleStyleSheet()
                story = [Paragraph("Financial Model Assessment Report", styles["Title"]),
                         Paragraph(f"Generated {datetime.now(timezone.utc).isoformat()} · {len(records)} records", styles["Normal"]),
                         Spacer(1, 14), Paragraph("Demonstration report only. Historical UCI research model; not validated for real lending decisions.", styles["Normal"]), Spacer(1, 12)]
                table_data = [["Timestamp (UTC)", "Request ID", "Outcome", "Default probability"]]
                for r in records[:200]:
                    table_data.append([r["created_at"], r["request_id"][:18], "Default risk" if r["prediction"] == 1 else "No default risk", f"{r['default_probability']:.1%}"])
                table = Table(table_data, repeatRows=1, colWidths=[155, 180, 110, 110])
                table.setStyle(TableStyle([("BACKGROUND", (0,0), (-1,0), colors.HexColor("#17324f")), ("TEXTCOLOR", (0,0), (-1,0), colors.white), ("GRID", (0,0), (-1,-1), .35, colors.HexColor("#d9e2ec")), ("FONTSIZE", (0,0), (-1,-1), 7), ("ROWBACKGROUNDS", (0,1), (-1,-1), [colors.white, colors.HexColor("#f2f6fa")]), ("PADDING", (0,0), (-1,-1), 6)]))
                story.append(table)
                doc.build(story)
                d2.download_button("Download PDF report", data=pdf_buffer.getvalue(), file_name=f"financial_assessments_{stamp}.pdf", mime="application/pdf", use_container_width=True)
            except ImportError:
                d2.info("Install reportlab to enable PDF reports.")
        else:
            st.info("No saved assessments match this search. Run a new assessment to populate history.")

else:
    hero("Model operations", "Service availability, input quality and feature-drift signals.")
    health, health_error = api_request("/health")
    summary, summary_error = api_request("/monitoring/summary")
    if health_error or summary_error:
        st.error(health_error or summary_error)
    else:
        quality = summary.get("data_quality", {})
        drift = summary.get("drift", {})
        a, b, c, d = st.columns(4)
        a.metric("API status", str(health.get("status", "unknown")).upper())
        b.metric("Model artifact", "Available" if health.get("model_artifact_available") else "Missing")
        c.metric("Total assessments", summary.get("total_predictions_in_database", 0))
        d.metric("Records analyzed", summary.get("records_analyzed", 0))
        left, right = st.columns(2)
        with left:
            st.markdown("#### Input data quality")
            st.metric("Status", quality.get("status", "unknown").replace("_", " ").title())
            st.metric("Issues", quality.get("issue_count", 0))
            if quality.get("issues"):
                st.dataframe(pd.DataFrame(quality["issues"]), use_container_width=True, hide_index=True)
        with right:
            st.markdown("#### Feature drift (PSI)")
            st.metric("Status", drift.get("status", "unknown").replace("_", " ").title())
            if drift.get("features"):
                frame = pd.DataFrame([{"Feature": k, "PSI": v["psi"], "Status": v["status"]} for k, v in drift["features"].items()])
                st.dataframe(frame, use_container_width=True, hide_index=True)
                st.bar_chart(frame.set_index("Feature")[["PSI"]])
            else:
                st.info(drift.get("message", "More assessments are required for drift analysis."))
        st.caption("PSI ≥ 0.20 is a screening warning, not proof of model failure. Drift is evaluated only after at least 100 records and 30 distinct input profiles; use representative, time-bounded data before interpreting alerts.")
        st.caption(f"Last refreshed: {summary.get('timestamp', 'unknown')}")
