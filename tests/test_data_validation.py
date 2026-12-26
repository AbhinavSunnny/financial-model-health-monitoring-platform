import pandas as pd
import pytest

from ml.data_validation import validate_dataframe


@pytest.fixture
def financial_data():
    return pd.DataFrame({
        "customer_id": [101, 102, 103],
        "credit_limit": [50000.0, 75000.0, 60000.0],
        "default": [0, 1, 0]
    })


@pytest.fixture
def config():
    return {
        "required_columns": [
            "customer_id", "credit_limit", "default"
        ],
        "expected_dtypes": {
            "customer_id": "int64",
            "credit_limit": "float64",
            "default": "int64"
        },
        "target_column": "default",
        "valid_target_values": [0, 1]
    }


def test_valid_dataset_passes(financial_data, config):
    report = validate_dataframe(financial_data, **config)
    assert report["status"] == "passed"
    assert report["row_count"] == 3
    assert report["failed_checks"] == []


def test_missing_values_detected(financial_data, config):
    financial_data.loc[0, "credit_limit"] = float("nan")
    report = validate_dataframe(financial_data, **config)
    assert report["status"] == "failed"
    assert any(
        c["check"] == "missing_values"
        for c in report["failed_checks"]
    )


def test_duplicate_records_detected(financial_data, config):
    data = pd.concat(
        [financial_data, financial_data.iloc[[0]]],
        ignore_index=True
    )
    report = validate_dataframe(data, **config)
    assert report["duplicate_rows"] == 1
    assert any(
        c["check"] == "duplicate_records"
        for c in report["failed_checks"]
    )


def test_missing_required_column_detected(financial_data, config):
    data = financial_data.drop(columns=["credit_limit"])
    report = validate_dataframe(data, **config)
    assert any(
        c["check"] == "required_columns"
        for c in report["failed_checks"]
    )


def test_unexpected_column_detected(financial_data, config):
    financial_data["unexpected_field"] = [1, 2, 3]
    report = validate_dataframe(financial_data, **config)
    assert any(
        c["check"] == "unexpected_columns"
        for c in report["failed_checks"]
    )


def test_data_type_mismatch_detected(financial_data, config):
    financial_data["customer_id"] = (
        financial_data["customer_id"].astype(str)
    )
    report = validate_dataframe(financial_data, **config)
    assert any(
        c["check"] == "data_types"
        for c in report["failed_checks"]
    )


def test_invalid_target_values_detected(financial_data, config):
    financial_data.loc[0, "default"] = 2
    report = validate_dataframe(financial_data, **config)
    assert any(
        c["check"] == "target_values"
        for c in report["failed_checks"]
    )


def test_extra_columns_can_be_allowed(financial_data, config):
    financial_data["notes"] = ["A", "B", "C"]
    report = validate_dataframe(
        financial_data,
        allow_extra_columns=True,
        **config
    )
    assert report["status"] == "passed"
    assert len(report["warnings"]) == 1


def test_empty_dataset_generates_warning(config):
    data = pd.DataFrame({
        "customer_id": pd.Series(dtype="int64"),
        "credit_limit": pd.Series(dtype="float64"),
        "default": pd.Series(dtype="int64")
    })
    report = validate_dataframe(data, **config)
    assert report["row_count"] == 0
    assert "Dataset contains no rows." in report["warnings"]
