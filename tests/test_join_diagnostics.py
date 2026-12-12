import pytest

from pgscope_mcp.diagnostics import diagnose_query
from pgscope_mcp.validation import validate_sql


@pytest.mark.parametrize(
    ("join", "warn"),
    [
        (", items b WHERE ((a.id = b.order_id))", False),
        (", items b WHERE ((b.order_id) = (a.id) AND b.id > 1)", False),
        (", items b WHERE (a.id = b.order_id OR b.id > 1)", True),
        (", items b WHERE (a.id = a.id)", True),
        ("JOIN items b ON ((TRUE))", True),
        ("JOIN items b ON (a.id = b.order_id)", False),
    ],
)
def test_parentheses_do_not_change_join_evidence(join, warn):
    validated = validate_sql("SELECT a.id FROM orders a " + join, ("public",))
    findings = diagnose_query(validated, [], [])
    assert any(item["rule_id"] == "CARTESIAN_JOIN" for item in findings) is warn
