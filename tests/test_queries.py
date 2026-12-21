"""Static checks on the metric queries: comments in SOQL, semicolons, unbalanced parens,
aliased aggregates, unquoted placeholders, bad HubSpot operators, missing pieces. The SOQL
also ran against a Developer Edition org (see playbook/metrics/README.md)."""

import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SOQL = sorted((ROOT / "playbook" / "metrics" / "salesforce").glob("*.soql"))
HUBSPOT = sorted((ROOT / "playbook" / "metrics" / "hubspot").glob("*.json"))

HS_OPERATORS = {
    "EQ",
    "NEQ",
    "LT",
    "LTE",
    "GT",
    "GTE",
    "BETWEEN",
    "IN",
    "NOT_IN",
    "HAS_PROPERTY",
    "NOT_HAS_PROPERTY",
    "CONTAINS_TOKEN",
    "NOT_CONTAINS_TOKEN",
}
SOQL_DATE_LITERAL = re.compile(r"=\s*(LAST_N_DAYS:\d+|TODAY|YESTERDAY|THIS_WEEK|LAST_WEEK)")


def test_there_are_queries():
    assert len(SOQL) >= 4
    assert len(HUBSPOT) >= 3


@pytest.mark.parametrize("path", SOQL, ids=lambda p: p.name)
def test_soql_shape(path):
    q = path.read_text()
    assert ";" not in q, "SOQL does not allow semicolons"
    assert "--" not in q and "//" not in q and "/*" not in q, "SOQL has no comments"
    assert q.count("(") == q.count(")")
    assert q.count("'") % 2 == 0
    assert re.match(r"^SELECT\s", q)
    assert re.search(r"\nFROM\s+\w+", q)
    assert "SELECT *" not in q
    # aggregate queries need GROUP BY for non-aggregated fields
    if re.search(r"\b(MIN|MAX|COUNT)\(", q) and re.search(r"SELECT\s+\w+\s*,", q):
        assert "GROUP BY" in q
    assert SOQL_DATE_LITERAL.search(q), "every query is bounded by a date window"
    # sf data query --result-format csv prints an empty column for an aliased aggregate
    assert not re.search(r"\b(MIN|MAX|COUNT|COUNT_DISTINCT|SUM|AVG)\([^)]*\)\s+\w", q.split("\nFROM")[0]), (
        "don't alias aggregates"
    )
    # placeholders only as quoted values, so every file parses as written
    assert q.count("REPLACE_WITH_") == q.count("'REPLACE_WITH_")


@pytest.mark.parametrize("path", HUBSPOT, ids=lambda p: p.name)
def test_hubspot_search_body(path):
    body = json.loads(path.read_text())
    assert body["_endpoint"].startswith("POST /crm/v3/objects/")
    assert body["_endpoint"].endswith("/search")
    assert 1 <= body["limit"] <= 200
    assert body["properties"]
    for group in body["filterGroups"]:
        for f in group["filters"]:
            assert f["operator"] in HS_OPERATORS
            if f["operator"] in ("IN", "NOT_IN"):
                assert isinstance(f["values"], list)
            else:
                assert "value" in f
