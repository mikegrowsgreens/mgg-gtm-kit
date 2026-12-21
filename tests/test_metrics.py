"""Speed-to-lead baseline: median minutes to first human touch and share under 5 minutes."""

from pathlib import Path

from kit.cli import main
from kit.metrics import speed_to_lead

ROOT = Path(__file__).resolve().parent.parent
SAMPLE = ROOT / "playbook" / "metrics" / "sample_speed_to_lead.csv"


def rows(*pairs):
    return [{"lead_id": str(i), "created_at": c, "first_touch_at": t} for i, (c, t) in enumerate(pairs)]


def test_median_and_under_five():
    r = speed_to_lead(
        rows(
            ("2026-01-05T09:00:00Z", "2026-01-05T09:02:00Z"),  # 2 min
            ("2026-01-05T09:00:00Z", "2026-01-05T09:10:00Z"),  # 10 min
            ("2026-01-05T09:00:00Z", "2026-01-05T10:00:00Z"),  # 60 min
        )
    )
    assert r.median_minutes == 10
    assert r.pct_under_5 == 33.3
    assert r.leads == 3
    assert r.untouched == 0


def test_untouched_leads_are_counted_not_dropped():
    r = speed_to_lead(rows(("2026-01-05T09:00:00Z", ""), ("2026-01-05T09:00:00Z", "2026-01-05T09:04:00Z")))
    assert r.leads == 2
    assert r.untouched == 1
    assert r.median_minutes == 4


def test_touch_before_create_is_rejected_as_bad_row():
    r = speed_to_lead(rows(("2026-01-05T09:00:00Z", "2026-01-05T08:00:00Z")))
    assert r.bad_rows == 1
    assert r.median_minutes is None


def test_offsets_and_naive_times():
    r = speed_to_lead(rows(("2026-01-05T09:00:00-05:00", "2026-01-05T14:03:00Z")))
    assert r.median_minutes == 3


def test_salesforce_export_timestamps():
    # sf data query --result-format csv writes +0000, not +00:00
    row = {"lead_id": "a", "created_at": "2026-11-25T18:10:00.000+0000"}
    r = speed_to_lead([{**row, "first_touch_at": "2026-11-25T18:13:00.000+0000"}])
    assert r.bad_rows == 0 and r.median_minutes == 3.0


def test_sample_file_runs_via_cli(capsys):
    assert main(["metrics", "speed-to-lead", str(SAMPLE)]) == 0
    out = capsys.readouterr().out
    assert "median" in out.lower()


def test_cli_missing_file_exits_2(tmp_path):
    assert main(["metrics", "speed-to-lead", str(tmp_path / "nope.csv")]) == 2
