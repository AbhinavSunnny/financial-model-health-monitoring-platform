"""Generate a reproducible synthetic financial classification dataset."""
from pathlib import Path
import argparse

import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUTPUT = PROJECT_ROOT / "data" / "synthetic_financial_data.csv"


def generate_dataset(n_samples: int = 1000, random_state: int = 42) -> pd.DataFrame:
    """Return artificial customer records; this is not real customer data."""
    if n_samples < 20:
        raise ValueError("n_samples must be at least 20")

    rng = np.random.default_rng(random_state)
    age = rng.integers(21, 66, n_samples)
    income = rng.integers(20_000, 200_001, n_samples)
    credit_limit = rng.integers(5_000, 100_001, n_samples)
    debt_ratio = rng.uniform(0.05, 0.95, n_samples).round(3)
    payment_delay_count = rng.integers(0, 7, n_samples)

    # A simple synthetic risk relationship, not a real-world credit model.
    risk_score = (
        0.9 * debt_ratio
        + 0.12 * payment_delay_count
        - income / 500_000
    )
    probability = 1.0 / (1.0 + np.exp(-5.0 * (risk_score - 0.9)))
    default = rng.binomial(1, probability)

    return pd.DataFrame({
        "customer_id": [f"CUST{i:05d}" for i in range(1, n_samples + 1)],
        "age": age,
        "income": income,
        "credit_limit": credit_limit,
        "debt_ratio": debt_ratio,
        "payment_delay_count": payment_delay_count,
        "default": default,
    })


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rows", type=int, default=1000)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()

    df = generate_dataset(args.rows)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(args.output, index=False)

    print("Synthetic dataset created (artificial data; not real customer records).")
    print(f"File: {args.output}")
    print(f"Rows: {len(df)}")
    print(f"Default counts: {df['default'].value_counts().to_dict()}")


if __name__ == "__main__":
    main()
