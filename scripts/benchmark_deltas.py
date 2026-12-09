"""Compare saved before/after median execution times per experiment. Speedups are reported only for equivalent results and positive timings."""
import argparse
import json
from pathlib import Path
import math


def summarize(data):
    comparisons = []
    for experiment in data["experiments"]:
        before = experiment["before"]["summary"]["median_execution_ms"]
        after = experiment["after"]["summary"]["median_execution_ms"]
        if any(type(ms) not in (int, float) or not math.isfinite(ms) or ms < 0 for ms in (before, after)):
            raise ValueError("invalid median duration")
        equal = experiment["results_equal"]
        if type(equal) is not bool:
            raise ValueError("equivalence must be boolean")
        comparisons.append({"experiment": experiment["id"], "results_equal": equal,
                            "before_ms": before, "after_ms": after, "delta_ms": round(after - before, 4),
                            "speedup": round(before / after, 4) if equal and before and after else None})
    return comparisons


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="path to the saved input file")
    args = parser.parse_args()
    try:
        with args.input.open(encoding="utf-8-sig") as source:
            data = json.load(source)
        result = summarize(data)
    except (OSError, ValueError, TypeError, KeyError) as exc:
        parser.exit(2, f"Invalid input: {exc}\n")
    print(json.dumps(result, ensure_ascii=True, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
