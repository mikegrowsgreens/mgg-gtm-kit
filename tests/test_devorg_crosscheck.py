"""Two implementations must agree on the dev org sample.

One: the SOQL filters (02, 02b) joined by `kit metrics join` and scored by `kit metrics`.
Two: written here from scratch, with no kit code: every Task in the window, filtered in Python,
earliest call or email per lead at or after it was created (through ConvertedContactId for
converted leads), its own median.
Both read the same planted test data (fake IDs). If either is wrong, they disagree."""

import csv
from datetime import datetime
from pathlib import Path

import pytest

from kit.metrics import join, speed_to_lead

DEVORG = Path(__file__).resolve().parent.parent / "playbook" / "metrics" / "salesforce" / "devorg-sample"
INTEGRATION = {"Analytics Cloud Integration User"}


def _ts(s: str) -> datetime:
    return datetime.strptime(s, "%Y-%m-%dT%H:%M:%S.%f%z")


def _read(name: str) -> list[dict]:
    with open(DEVORG / name, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def independent(excluded_profiles: set[str]) -> dict[str, datetime | None]:
    """lead Id -> earliest call/email by a non-excluded user, on the lead or its converted contact,
    not before the lead was created."""
    by_who: dict[str, list[datetime]] = {}
    for t in _read("tasks_raw.csv"):
        if t["TaskSubtype"] not in ("Call", "Email") or t["CreatedBy.Profile.Name"] in excluded_profiles:
            continue
        by_who.setdefault(t["WhoId"], []).append(_ts(t["CreatedDate"]))
    out = {}
    for lead in _read("01_leads_created.csv"):
        start = _ts(lead["CreatedDate"])
        hits = [when for w in (lead["Id"], lead["ConvertedContactId"]) if w for when in by_who.get(w, [])]
        hits = [h for h in hits if h >= start]
        out[lead["Id"]] = min(hits) if hits else None
    return out


def independent_numbers(excluded_profiles: set[str]) -> tuple[float, float, int]:
    created = {lead["Id"]: _ts(lead["CreatedDate"]) for lead in _read("01_leads_created.csv")}
    touches = independent(excluded_profiles)
    minutes = sorted((t - created[i]).total_seconds() / 60 for i, t in touches.items() if t is not None)
    n = len(minutes)
    med = minutes[n // 2] if n % 2 else (minutes[n // 2 - 1] + minutes[n // 2]) / 2
    return round(med, 1), round(100 * sum(m < 5 for m in minutes) / n, 1), n


CASES = [
    ("", INTEGRATION, (9.5, 40.0)),
    ("_no_filter", set(), (4.0, 56.7)),
]


@pytest.mark.parametrize("suffix,excluded,expected", CASES, ids=["integration-excluded", "no-filter"])
def test_join_matches_independent_per_lead(suffix, excluded, expected):
    joined = join(
        DEVORG / "01_leads_created.csv",
        DEVORG / f"02_first_human_touch{suffix}.csv",
        DEVORG / f"02b_first_human_touch_converted{suffix}.csv",
    )
    from_join = {r["lead_id"]: (_ts(r["first_touch_at"]) if r["first_touch_at"] else None) for r in joined}
    assert from_join == independent(excluded)


@pytest.mark.parametrize("suffix,excluded,expected", CASES, ids=["integration-excluded", "no-filter"])
def test_both_implementations_give_the_recorded_numbers(suffix, excluded, expected):
    r = speed_to_lead(
        join(
            DEVORG / "01_leads_created.csv",
            DEVORG / f"02_first_human_touch{suffix}.csv",
            DEVORG / f"02b_first_human_touch_converted{suffix}.csv",
        )
    )
    med, pct, touched = independent_numbers(excluded)
    assert (r.median_minutes, r.pct_under_5) == expected == (med, pct)
    assert r.touched == touched == 30
