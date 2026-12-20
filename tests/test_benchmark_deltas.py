import json
import subprocess
import sys
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "benchmark_deltas.py"


def test_regression_gate_uses_unrounded_measurements(tmp_path):
    def timing(ms):
        return {"summary": {"median_execution_ms": ms}}

    def experiment(after, equal=True):
        return {
            "id": "sample",
            "before": timing(0.1),
            "after": timing(after),
            "results_equal": equal,
        }

    path = tmp_path / "samples.json"

    def check(rows, *flags):
        path.write_text(json.dumps({"experiments": rows}), encoding="utf-8")
        return subprocess.run([sys.executable, str(SCRIPT), str(path), *flags], capture_output=True)

    gate = ("--max-slowdown-pct", "10")
    rows = [experiment(0.11), experiment(0.110001), experiment(0), experiment(0.01, False)]
    default = check(rows)
    assert default.returncode == 0
    assert "status" not in json.loads(default.stdout)[0]
    assert check(rows[:1], *gate).returncode == 0
    result = check(rows, *gate)
    assert result.returncode == 1
    assert [item["status"] for item in json.loads(result.stdout)] == [
        "pass",
        "regression",
        "unmeasurable",
        "result_changed",
    ]
    assert check([], *gate).returncode == 2
    for bad in ("nan", "inf", "-1"):
        assert check(rows, gate[0], bad).returncode == 2
