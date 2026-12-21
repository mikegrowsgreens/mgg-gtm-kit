"""Speed-to-lead baseline from an exported CSV.

Columns: lead_id, created_at, first_touch_at (ISO 8601; blank if never touched).
SOQL and HubSpot cannot compute a median, so you export and run this.

`join` builds that CSV from the Salesforce exports 01, 02 and 02b
(playbook/metrics/README.md, "Speed to lead from three queries")."""

from __future__ import annotations

import csv
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from statistics import median

REQUIRED = ("created_at", "first_touch_at")
# Above this share of never-touched leads, % under 5 (which counts touched leads only) misleads on its own.
NEVER_TOUCHED_WARN_PCT = 20.0
LATEST = datetime.max.replace(tzinfo=timezone.utc)


class MetricsError(ValueError):
    """An export the kit can't use. The message says why and what to fix."""


@dataclass
class SpeedToLead:
    leads: int
    touched: int
    untouched: int
    bad_rows: int
    median_minutes: float | None
    pct_under_5: float | None
    before_created: int = 0

    @property
    def pct_never_touched(self) -> float | None:
        return round(100 * self.untouched / self.leads, 1) if self.leads else None

    @property
    def warnings(self) -> list[str]:
        out = []
        p = self.pct_never_touched
        if p is not None and p >= NEVER_TOUCHED_WARN_PCT:
            out.append(
                f"{p}% of leads were never touched. % under 5 min counts touched leads only, "
                "so report it next to this number."
            )
        if self.before_created:
            out.append(
                f"{self.before_created} leads have a first touch dated before the lead was created "
                "(a lead converted onto, or merged into, an older record). They are left out of the median. "
                "Export 02 and 02b one row per task and join again: "
                "join skips touches before the lead existed."
            )
        if self.bad_rows:
            out.append(f"{self.bad_rows} rows skipped as bad: missing or unparseable date.")
        return out


def _parse(value: str) -> datetime | None:
    value = (value or "").strip()
    if not value:
        return None
    dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def _require(columns, required, what: str) -> None:
    columns = list(columns or [])
    missing = [c for c in required if c not in columns]
    if missing:
        found = ", ".join(columns) if columns else "none"
        raise MetricsError(f"{what} is missing column(s) {', '.join(missing)}. Found: {found}")


def speed_to_lead(rows) -> SpeedToLead:
    rows = list(rows)
    if rows:
        _require(rows[0].keys(), REQUIRED, "the export")
    minutes: list[float] = []
    leads = untouched = bad = before = 0
    for row in rows:
        leads += 1
        try:
            created = _parse(row["created_at"])
            touched = _parse(row.get("first_touch_at", ""))
        except (KeyError, ValueError, TypeError):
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
            before += 1
            continue
        minutes.append(delta)
    med = round(median(minutes), 1) if minutes else None
    pct = round(100 * sum(m < 5 for m in minutes) / len(minutes), 1) if minutes else None
    return SpeedToLead(leads, len(minutes), untouched, bad, med, pct, before)


def read_csv(path: str | Path) -> tuple[list[str], list[dict]]:
    """Rows of a CSV export. utf-8 with or without a BOM (Excel adds one); anything else is a MetricsError."""
    try:
        with open(path, newline="", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            rows = list(reader)
            return list(reader.fieldnames or []), rows
    except UnicodeDecodeError as e:
        raise MetricsError(
            f"{path} is not UTF-8 (byte {e.start}). Re-export as CSV UTF-8, or re-save it as UTF-8."
        ) from None
    except csv.Error as e:
        raise MetricsError(f"{path} is not a readable CSV: {e}") from None


def speed_to_lead_csv(path: str | Path) -> SpeedToLead:
    columns, rows = read_csv(path)
    _require(columns, REQUIRED, str(path))
    return speed_to_lead(rows)


def _touches(path) -> tuple[dict[str, list[str]], bool]:
    """WhoId -> touch times, and whether the file is one row per task.

    02 and 02b export one row per task (WhoId, CreatedDate). An older export with one
    MIN(CreatedDate) per WhoId still reads, but its minimum can predate the lead."""
    columns, rows = read_csv(path)
    _require(columns, ("WhoId",), str(path))
    if "CreatedDate" in columns:
        col, per_task = "CreatedDate", True
    else:
        agg = [c for c in columns if c.lower().startswith("min(") or c.lower() == "expr0"]
        if not agg:
            raise MetricsError(
                f"{path} has no touch time column (CreatedDate, one row per task). "
                f"Found: {', '.join(columns) or 'none'}"
            )
        col, per_task = agg[0], False
    out: dict[str, list[str]] = {}
    for r in rows:
        if r.get("WhoId") and r.get(col):
            out.setdefault(r["WhoId"], []).append(r[col])
    return out, per_task


def _key(v: str) -> datetime:
    try:
        return _parse(v) or LATEST
    except ValueError:
        return LATEST  # unparseable: kept only if nothing else exists, and speed_to_lead counts it as bad


def _first_touch(created: str, touches: list[str], per_task: bool) -> tuple[str, int]:
    """Earliest touch at or after the lead was created, and how many earlier ones were skipped.

    A Contact can have tasks from before the lead existed (the lead was converted onto it, or merged
    into it). Those aren't a response to this lead. With an aggregate export they can't be told
    apart, so the minimum passes through and speed_to_lead counts it as touched before created."""
    if not touches:
        return "", 0
    try:
        start = _parse(created)
    except ValueError:
        start = None
    if not per_task or start is None:
        return min(touches, key=_key), 0
    after = [t for t in touches if _key(t) >= start]
    return (min(after, key=_key) if after else ""), len(touches) - len(after)


def join(leads_path, touches_path, converted_path=None) -> list[dict]:
    """01 + 02 + 02b -> rows of lead_id, created_at, first_touch_at, touches_before_created.

    A lead's touches are matched on 02.WhoId = 01.Id. A converted lead's tasks move to its Contact,
    so they are also matched on 02b.WhoId = 01.ConvertedContactId. The first touch is the earliest
    one at or after the lead's CreatedDate; earlier ones are counted, not used."""
    columns, leads = read_csv(leads_path)
    _require(columns, ("Id", "CreatedDate"), str(leads_path))
    if converted_path is not None:
        _require(columns, ("ConvertedContactId",), f"{leads_path} (needed to join {converted_path})")
    on_lead, lead_per_task = _touches(touches_path)
    on_contact, contact_per_task = _touches(converted_path) if converted_path is not None else ({}, True)
    out = []
    for lead in leads:
        contact = (lead.get("ConvertedContactId") or "").strip()
        a, skipped_a = _first_touch(lead["CreatedDate"], on_lead.get(lead["Id"], []), lead_per_task)
        b, skipped_b = _first_touch(
            lead["CreatedDate"], on_contact.get(contact, []) if contact else [], contact_per_task
        )
        out.append(
            {
                "lead_id": lead["Id"],
                "created_at": lead["CreatedDate"],
                "first_touch_at": min((v for v in (a, b) if v), key=_key, default=""),
                "touches_before_created": skipped_a + skipped_b,
            }
        )
    return out
