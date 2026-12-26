import pandas as pd


def validate_dataframe(
    df: pd.DataFrame,
    required_columns: list[str],
    expected_dtypes: dict[str, str] | None = None,
    target_column: str | None = None,
    valid_target_values: list | None = None,
    allow_extra_columns: bool = False,
) -> dict:
    """
    Validate a financial dataset and return a structured report.

    Checks:
    - Required columns
    - Unexpected columns
    - Missing values
    - Duplicate rows
    - Expected data types
    - Valid target values
    """

    expected_dtypes = expected_dtypes or {}

    passed_checks = []
    failed_checks = []
    warnings = []

    row_count = len(df)
    column_count = len(df.columns)

    # 1. Required columns
    missing_columns = [
        col for col in required_columns if col not in df.columns
    ]

    if missing_columns:
        failed_checks.append({
            "check": "required_columns",
            "message": f"Missing required columns: {missing_columns}"
        })
    else:
        passed_checks.append("required_columns")

    # 2. Unexpected columns
    unexpected_columns = [
        col for col in df.columns if col not in required_columns
    ]

    if unexpected_columns and not allow_extra_columns:
        failed_checks.append({
            "check": "unexpected_columns",
            "message": f"Unexpected columns: {unexpected_columns}"
        })
    elif unexpected_columns:
        warnings.append(
            f"Additional columns found: {unexpected_columns}"
        )
    else:
        passed_checks.append("unexpected_columns")

    # 3. Missing values
    missing_values = df.isnull().sum()
    columns_with_missing = {
        col: int(count)
        for col, count in missing_values.items()
        if count > 0
    }

    if columns_with_missing:
        failed_checks.append({
            "check": "missing_values",
            "message": "Missing values detected.",
            "details": columns_with_missing
        })
    else:
        passed_checks.append("missing_values")

    # 4. Duplicate records
    duplicate_count = int(df.duplicated().sum())

    if duplicate_count > 0:
        failed_checks.append({
            "check": "duplicate_records",
            "message": f"Found {duplicate_count} duplicate rows."
        })
    else:
        passed_checks.append("duplicate_records")

    # 5. Expected data types
    dtype_errors = {}

    for column, expected_dtype in expected_dtypes.items():
        if column not in df.columns:
            continue

        actual_dtype = str(df[column].dtype)

        # Pandas may represent string columns as object or str depending
        # on its version and string inference settings. Accept either
        # representation only when the non-null values are strings.
        if expected_dtype in {"object", "str", "string"}:
            non_null_values = df[column].dropna()
            dtype_matches = (
                pd.api.types.is_string_dtype(df[column].dtype)
                or (
                    actual_dtype == "object"
                    and non_null_values.map(lambda value: isinstance(value, str)).all()
                )
            )
        else:
            # Preserve strict validation for numeric and other data types.
            dtype_matches = actual_dtype == expected_dtype

        if not dtype_matches:
            dtype_errors[column] = {
                "expected": expected_dtype,
                "actual": actual_dtype
            }

    if dtype_errors:
        failed_checks.append({
            "check": "data_types",
            "message": "Data type mismatches detected.",
            "details": dtype_errors
        })
    else:
        passed_checks.append("data_types")

    # 6. Target value validation
    if target_column and valid_target_values is not None:
        if target_column not in df.columns:
            failed_checks.append({
                "check": "target_values",
                "message": f"Target column '{target_column}' is missing."
            })
        else:
            invalid_mask = (
                df[target_column].notna()
                & ~df[target_column].isin(valid_target_values)
            )

            invalid_count = int(invalid_mask.sum())

            if invalid_count:
                invalid_values = (
                    df.loc[invalid_mask, target_column]
                    .unique()
                    .tolist()
                )

                failed_checks.append({
                    "check": "target_values",
                    "message": "Invalid target values detected.",
                    "details": {
                        "invalid_count": invalid_count,
                        "invalid_values": invalid_values
                    }
                })
            else:
                passed_checks.append("target_values")

    # 7. Empty dataset warning
    if row_count == 0:
        warnings.append("Dataset contains no rows.")

    return {
        "status": "passed" if not failed_checks else "failed",
        "row_count": row_count,
        "column_count": column_count,
        "passed_checks": passed_checks,
        "failed_checks": failed_checks,
        "warnings": warnings,
        "missing_values": columns_with_missing,
        "duplicate_rows": duplicate_count
    }
