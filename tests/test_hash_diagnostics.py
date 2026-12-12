import pytest

from pgscope_mcp.diagnostics import diagnose_query, summarize_plan
from pgscope_mcp.validation import validate_sql


@pytest.mark.parametrize(
    ("loops", "batches", "warn"),
    [(1, 4, True), (0, 4, False), (None, 4, False), (1, 1, False), (1, "4", False)],
)
def test_hash_batches_require_observed_execution(loops, batches, warn):
    validated = validate_sql("SELECT id FROM orders", ("public",))
    child = {
        "Node Type": "Hash",
        "Actual Loops": loops,
        "Hash Batches": batches,
        "Original Hash Batches": 1,
        "Peak Memory Usage": 512,
    }
    plan = [{"Plan": {"Node Type": "Hash Join", "Plans": [child]}}]
    findings = diagnose_query(validated, plan, [])
    evidence = [item["evidence"] for item in findings if item["rule_id"] == "HASH_MULTI_BATCH"]
    assert bool(evidence) is warn
    if warn:
        assert evidence == [
            {
                "node_path": "$.Plan.Plans[0]",
                "hash_batches": 4,
                "original_hash_batches": 1,
                "peak_memory_kb": 512,
                "actual_loops": 1,
            }
        ]
        assert summarize_plan(plan)["nodes"][1]["hash_batches"] == 4

def test_deep_plan_keeps_order_and_distinguishes_missing_workers_from_zero():
    node = {"Node Type": "Gather", "Workers Planned": 4, "Workers Launched": 0}
    for _ in range(1100):
        node = {"Node Type": "Result", "Plans": [node]}
    root = {"Node Type": "Append", "Plans": [node, {"Node Type": "Seq Scan"}]}
    rows = summarize_plan([{"Plan": root}])["nodes"]
    assert len(rows) == 1103
    assert rows[-2]["workers_planned"] == 4
    assert rows[-2]["workers_launched"] == 0
    assert rows[-1]["workers_launched"] is None
    assert rows[-1]["path"] == "$.Plan.Plans[1]"
