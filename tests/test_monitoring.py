import pandas as pd
from monitoring.drift import assess_data_quality, assess_drift, _psi, FEATURE_COLUMNS

def make_record(index=0, **overrides):
    inputs = {
        "LIMIT_BAL": 200000,
        "PAY_0": 1, "PAY_2": 0, "PAY_3": 0, "PAY_4": 0, "PAY_5": 0, "PAY_6": 0,
        "BILL_AMT1": 50000, "BILL_AMT2": 48000, "BILL_AMT3": 45000,
        "BILL_AMT4": 42000, "BILL_AMT5": 40000, "BILL_AMT6": 38000,
        "PAY_AMT1": 5000, "PAY_AMT2": 4000, "PAY_AMT3": 3500,
        "PAY_AMT4": 3000, "PAY_AMT5": 2500, "PAY_AMT6": 2000,
    }
    inputs.update(overrides)
    return {"request_id": f"req-{index}", "input": inputs,
            "prediction": 0, "default_probability": 0.2,
            "created_at": "2026-12-23T00:00:00Z"}

def test_feature_schema_has_19_uci_inputs():
    assert len(FEATURE_COLUMNS) == 19
    assert "LIMIT_BAL" in FEATURE_COLUMNS
    assert "PAY_AMT6" in FEATURE_COLUMNS

def test_data_quality_passes_for_valid_inputs():
    result = assess_data_quality([make_record()])
    assert result["status"] == "passed"
    assert result["issue_count"] == 0

def test_data_quality_detects_missing_feature():
    record = make_record()
    del record["input"]["PAY_AMT6"]
    result = assess_data_quality([record])
    assert result["status"] == "warning"
    assert result["issues"][0]["issue"] == "missing_features"

def test_data_quality_detects_invalid_repayment_status():
    result = assess_data_quality([make_record(PAY_0=12)])
    assert result["status"] == "warning"

def test_empty_history_has_no_data_status():
    assert assess_data_quality([])["status"] == "no_data"

def test_drift_requires_minimum_sample_size():
    baseline = pd.DataFrame({c: list(range(30)) for c in FEATURE_COLUMNS})
    result = assess_drift([make_record(i) for i in range(5)], baseline=baseline)
    assert result["status"] == "insufficient_data"
    assert result["minimum_sample_size"] == 100

def test_psi_is_near_zero_for_identical_distributions():
    values = pd.Series(range(100))
    assert _psi(values, values) < 1e-8


def test_drift_requires_minimum_distinct_profiles():
    baseline = pd.DataFrame({c: list(range(150)) for c in FEATURE_COLUMNS})
    records = [make_record(i) for i in range(120)]
    result = assess_drift(records, baseline=baseline)
    assert result["status"] == "insufficient_data"
    assert result["records_checked"] == 120
    assert result["distinct_profiles"] == 1
    assert result["minimum_distinct_profiles"] == 30
    assert result["features"] == {}


def test_drift_reports_insufficient_data_for_current_demo_volume():
    baseline = pd.DataFrame({c: list(range(150)) for c in FEATURE_COLUMNS})
    records = [make_record(i, LIMIT_BAL=100000 + i * 1000) for i in range(37)]
    result = assess_drift(records, baseline=baseline)
    assert result["status"] == "insufficient_data"
    assert result["records_checked"] == 37
    assert result["distinct_profiles"] == 37
    assert result["minimum_sample_size"] == 100


def test_drift_evaluates_when_sample_and_diversity_thresholds_met():
    baseline = pd.DataFrame({c: list(range(200)) for c in FEATURE_COLUMNS})
    records = [make_record(i, LIMIT_BAL=100000 + i * 1000) for i in range(120)]
    result = assess_drift(records, baseline=baseline)
    assert result["status"] in {"stable", "drift_detected"}
    assert result["records_checked"] == 120
    assert result["distinct_profiles"] == 120
    assert len(result["features"]) == 19
