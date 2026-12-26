"""Create a CSV baseline for monitoring from the original UCI Excel file."""
from pathlib import Path
import pandas as pd
from monitoring.drift import FEATURE_COLUMNS, TARGET_COLUMN

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "data" / "uci_credit_card.xls"
OUTPUT = ROOT / "data" / "uci_credit_card_baseline.csv"

def main():
    if not SOURCE.exists():
        raise FileNotFoundError(SOURCE)
    frame = pd.read_excel(SOURCE, header=1)
    columns = FEATURE_COLUMNS + [TARGET_COLUMN]
    missing = [c for c in columns if c not in frame.columns]
    if missing:
        raise ValueError(f"Missing expected UCI columns: {missing}")
    frame[columns].to_csv(OUTPUT, index=False)
    print(f"Baseline saved: {OUTPUT}")
    print(f"Rows: {len(frame)} | Features: {len(FEATURE_COLUMNS)}")
    print(f"Observed default rate: {frame[TARGET_COLUMN].mean():.2%}")

if __name__ == "__main__":
    main()
