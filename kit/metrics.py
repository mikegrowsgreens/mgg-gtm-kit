"""Speed-to-lead baseline from an exported CSV.

Columns: lead_id, created_at, first_touch_at (ISO 8601; blank if never touched).
SOQL and HubSpot cannot compute a median, so you export and run this."""

from __future__ import annotations

import csv
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from statistics import median


@dataclass
class SpeedToLead:
    leads: int
    touched: int
    untouched: int
    bad_rows: int
    median_minutes: float | None
    pct_under_5: float | None


def _parse(value: str) -> datetime | None:
    value = (value or "").strip()
    if not value:
        return None
    dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def speed_to_lead(rows) -> SpeedToLead:
    minutes: list[float] = []
    leads = untouched = bad = 0
    for row in rows:
        leads += 1
        try:
            created = _parse(row["created_at"])
            touched = _parse(row.get("first_touch_at", ""))
        except (KeyError, ValueError):
            bad += 1
            continue
        if created is None:
            bad += 1
            continue
        if touched is None:
            untouched += 1
            continue
        delta = (touched - created).total_seconds() / 60
        if delta < 0:
            bad += 1
            continue
        minutes.append(delta)
    med = round(median(minutes), 1) if minutes else None
    pct = round(100 * sum(m < 5 for m in minutes) / len(minutes), 1) if minutes else None
    return SpeedToLead(leads, len(minutes), untouched, bad, med, pct)


def speed_to_lead_csv(path: str | Path) -> SpeedToLead:
    with open(path, newline="") as f:
        return speed_to_lead(list(csv.DictReader(f)))
