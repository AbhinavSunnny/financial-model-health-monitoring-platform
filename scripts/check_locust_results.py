"""Validate a Locust CSV summary for the Phase 12 CI smoke test.

This is a coarse CI guardrail, not a production service-level objective.
"""

from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path


def read_summary(csv_path: Path) -> tuple[int, int, float]:
    if not csv_path.is_file():
        raise FileNotFoundError(f"Locust stats CSV was not created: {csv_path}")

    with csv_path.open("r", newline="", encoding="utf-8-sig") as handle:
        rows = list(csv.DictReader(handle))

    if not rows:
        raise ValueError(f"Locust stats CSV is empty: {csv_path}")

    aggregate = next(
        (row for row in rows if (row.get("Name") or "").strip().lower() == "aggregated"),
        None,
    )

    if aggregate is not None:
        requests = int(aggregate.get("Request Count") or 0)
        failures = int(aggregate.get("Failure Count") or 0)
        p95_raw = aggregate.get("95%")
        if p95_raw in (None, "", "N/A"):
            raise ValueError("Locust aggregate row does not contain a P95 value")
        p95_ms = float(p95_raw)
    else:
        # Compatible fallback for Locust CSV variants without an aggregate row.
        requests = sum(int(row.get("Request Count") or 0) for row in rows)
        failures = sum(int(row.get("Failure Count") or 0) for row in rows)
        p95_values = [
            float(row["95%"])
            for row in rows
            if row.get("95%") not in (None, "", "N/A")
            and (row.get("Name") or "").strip().lower() != "aggregated"
        ]
        if not p95_values:
            raise ValueError("Locust stats CSV does not contain P95 response times")
        p95_ms = max(p95_values)

    if requests < 1:
        raise ValueError("Locust completed zero requests")
    if p95_ms < 0:
        raise ValueError(f"Invalid negative P95 response time: {p95_ms}")

    return requests, failures, p95_ms


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--csv-prefix",
        default="reports/phase12_ci",
        help="Locust CSV prefix (without the _stats.csv suffix)",
    )
    parser.add_argument(
        "--max-p95-ms",
        type=float,
        default=1000.0,
        help="Maximum allowed P95 response time in milliseconds",
    )
    args = parser.parse_args()

    if args.max_p95_ms <= 0:
        parser.error("--max-p95-ms must be greater than zero")

    stats_path = Path(f"{args.csv_prefix}_stats.csv")
    try:
        requests, failures, p95_ms = read_summary(stats_path)
    except (OSError, ValueError, csv.Error) as exc:
        print(f"PERFORMANCE CHECK FAILED: {exc}", file=sys.stderr)
        return 1

    print("\nPhase 12 Locust CI summary")
    print(f"Requests: {requests}")
    print(f"Failures: {failures}")
    print(f"P95 response time: {p95_ms:.2f} ms")
    print(f"Configured P95 guardrail: {args.max_p95_ms:.2f} ms")

    problems = []
    if failures:
        problems.append(f"{failures} request(s) failed")
    if p95_ms > args.max_p95_ms:
        problems.append(
            f"P95 {p95_ms:.2f} ms exceeded {args.max_p95_ms:.2f} ms"
        )

    if problems:
        print("PERFORMANCE CHECK FAILED: " + "; ".join(problems), file=sys.stderr)
        return 1

    print("PERFORMANCE CHECK PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
