"""Compare saved before/after median execution times per experiment.

Speedups are reported only for equivalent results and positive timings."""

import argparse
import json
import math
from decimal import Decimal
from pathlib import Path


def summarize(data):
    comparisons = []
    for experiment in data["experiments"]:
        before = experiment["before"]["summary"]["median_execution_ms"]
        after = experiment["after"]["summary"]["median_execution_ms"]
        if any(
            type(ms) not in (int, float) or not math.isfinite(ms) or ms < 0
            for ms in (before, after)
        ):
            raise ValueError("invalid median duration")
        equal = experiment["results_equal"]
        if type(equal) is not bool:
            raise ValueError("equivalence must be boolean")
        comparisons.append(
            {
                "experiment": experiment["id"],
                "results_equal": equal,
                "before_ms": before,
                "after_ms": after,
                "delta_ms": round(after - before, 4),
                "speedup": round(before / after, 4) if equal and before and after else None,
            }
        )
    return comparisons


def assess(comparisons, tolerance):
    if not comparisons:
        raise ValueError("at least one experiment is required for regression checks")
    if not math.isfinite(tolerance) or tolerance < 0:
        raise ValueError("tolerance must be finite and non-negative")
    for row in comparisons:
        before, after = row["before_ms"], row["after_ms"]
        if not row["results_equal"]:
            status = "result_changed"
        elif not before or not after:
            status = "unmeasurable"
        else:
            budget = Decimal(str(before)) * (100 + Decimal(str(tolerance))) / 100
            status = "regression" if Decimal(str(after)) > budget else "pass"
        row["status"] = status
    return all(row["status"] == "pass" for row in comparisons)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="path to the saved input file")
    parser.add_argument(
        "--max-slowdown-pct",
        type=float,
        help="exit 1 on changed results, zero timings or a larger percentage slowdown",
    )
    args = parser.parse_args()
    try:
        with args.input.open(encoding="utf-8-sig") as source:
            data = json.load(source)
        result = summarize(data)
        passed = args.max_slowdown_pct is None or assess(result, args.max_slowdown_pct)
        output = json.dumps(result, ensure_ascii=True, indent=2, allow_nan=False)
    except (OSError, ValueError, TypeError, KeyError, OverflowError) as exc:
        parser.exit(2, f"Invalid input: {exc}\n")
    print(output)
    if not passed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
