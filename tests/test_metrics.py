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


def test_touch_before_create_is_its_own_category_not_a_bad_row():
    r = speed_to_lead(
        rows(
            ("2026-01-05T09:00:00Z", "2026-01-05T08:00:00Z"),
            ("2026-01-05T09:00:00Z", "2026-01-05T09:04:00Z"),
        )
    )
    assert (r.before_created, r.bad_rows, r.touched) == (1, 0, 1)
    assert r.median_minutes == 4
    assert any("before the lead was created" in w for w in r.warnings)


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


# --- dev org sample: the planted test data, IDs replaced with fake ones ---

DEVORG = ROOT / "playbook" / "metrics" / "salesforce" / "devorg-sample"


def _devorg(suffix=""):
    from kit.metrics import join

    return speed_to_lead(
        join(
            DEVORG / "01_leads_created.csv",
            DEVORG / f"02_first_human_touch{suffix}.csv",
            DEVORG / f"02b_first_human_touch_converted{suffix}.csv",
        )
    )


def test_devorg_run_reproduces_with_integration_filter():
    r = _devorg()
    assert (r.leads, r.touched, r.untouched, r.bad_rows) == (144, 30, 114, 0)
    assert (r.median_minutes, r.pct_under_5) == (9.5, 40.0)


def test_devorg_run_without_filter_looks_twice_as_fast():
    r = _devorg("_no_filter")
    assert (r.median_minutes, r.pct_under_5) == (4.0, 56.7)


def test_converted_leads_join_through_converted_contact():
    from kit.metrics import join

    rows = join(
        DEVORG / "01_leads_created.csv",
        DEVORG / "02_first_human_touch.csv",
        DEVORG / "02b_first_human_touch_converted.csv",
    )
    without_02b = join(DEVORG / "01_leads_created.csv", DEVORG / "02_first_human_touch.csv")
    assert speed_to_lead(without_02b).touched < speed_to_lead(rows).touched


def test_join_cli_then_speed_to_lead(tmp_path, capsys):
    out = tmp_path / "joined.csv"
    args = [
        str(DEVORG / f)
        for f in ("01_leads_created.csv", "02_first_human_touch.csv", "02b_first_human_touch_converted.csv")
    ]
    assert main(["metrics", "join", *args, "-o", str(out)]) == 0
    assert main(["metrics", "speed-to-lead", str(out)]) == 0
    text = capsys.readouterr().out
    assert "median minutes   9.5" in text and "40.0" in text


def test_join_earliest_touch_wins(tmp_path):
    from kit.metrics import join

    (tmp_path / "01.csv").write_text("Id,CreatedDate,ConvertedContactId\nL1,2026-01-05T09:00:00Z,C1\n")
    (tmp_path / "02.csv").write_text("WhoId,min(CreatedDate)\nL1,2026-01-05T09:30:00Z\n")
    (tmp_path / "02b.csv").write_text("WhoId,min(CreatedDate)\nC1,2026-01-05T09:03:00Z\n")
    rows = join(tmp_path / "01.csv", tmp_path / "02.csv", tmp_path / "02b.csv")
    assert rows[0]["first_touch_at"] == "2026-01-05T09:03:00Z"


# --- hardening ---


def test_missing_columns_is_a_clear_error(tmp_path, capsys):
    p = tmp_path / "raw.csv"
    p.write_text("Id,CreatedDate,First Touch\na,2026-01-05T09:00:00Z,\n")
    assert main(["metrics", "speed-to-lead", str(p)]) == 2
    out = capsys.readouterr().out
    assert "missing column(s) created_at, first_touch_at" in out
    assert "Found: Id, CreatedDate, First Touch" in out


def test_join_missing_columns_is_a_clear_error(tmp_path, capsys):
    (tmp_path / "01.csv").write_text("Id,CreatedDate\nL1,2026-01-05T09:00:00Z\n")
    (tmp_path / "02.csv").write_text("Lead,When\nL1,2026-01-05T09:30:00Z\n")
    assert main(["metrics", "join", str(tmp_path / "01.csv"), str(tmp_path / "02.csv")]) == 2
    assert "missing column(s) WhoId" in capsys.readouterr().err


def test_never_touched_share_is_printed_and_warned(capsys):
    from kit.metrics import NEVER_TOUCHED_WARN_PCT

    r = speed_to_lead(rows(("2026-01-05T09:00:00Z", ""), ("2026-01-05T09:00:00Z", "2026-01-05T09:04:00Z")))
    assert r.pct_never_touched == 50.0 >= NEVER_TOUCHED_WARN_PCT
    assert any("never touched" in w for w in r.warnings)
    quiet = speed_to_lead(rows(("2026-01-05T09:00:00Z", "2026-01-05T09:04:00Z")))
    assert quiet.pct_never_touched == 0.0 and quiet.warnings == []


def test_bad_encoding_is_a_clean_error(tmp_path, capsys):
    p = tmp_path / "latin1.csv"
    p.write_bytes("lead_id,created_at,first_touch_at\nJos\xe9,2026-01-05T09:00:00Z,\n".encode("latin-1"))
    assert main(["metrics", "speed-to-lead", str(p)]) == 2
    assert "not UTF-8" in capsys.readouterr().out


def test_excel_bom_is_accepted(tmp_path):
    p = tmp_path / "bom.csv"
    p.write_bytes(
        "lead_id,created_at,first_touch_at\na,2026-01-05T09:00:00Z,2026-01-05T09:02:00Z\n".encode("utf-8-sig")
    )
    from kit.metrics import speed_to_lead_csv

    assert speed_to_lead_csv(p).median_minutes == 2.0


# --- touches dated before the lead existed ---

LEAD_ON_OLD_CONTACT = "Id,CreatedDate,ConvertedContactId\nL1,2026-01-05T09:00:00Z,C1\n"


def _join_files(tmp_path, leads, touches, converted):
    from kit.metrics import join

    (tmp_path / "01.csv").write_text(leads)
    (tmp_path / "02.csv").write_text(touches)
    (tmp_path / "02b.csv").write_text(converted)
    return join(tmp_path / "01.csv", tmp_path / "02.csv", tmp_path / "02b.csv")


def test_converted_onto_existing_contact_skips_the_contacts_older_tasks(tmp_path):
    # C1 was a customer before L1 came in: its call from December isn't a response to L1
    rows_ = _join_files(
        tmp_path,
        LEAD_ON_OLD_CONTACT,
        "WhoId,CreatedDate\n",
        "WhoId,CreatedDate\nC1,2025-12-10T15:00:00Z\nC1,2026-01-05T09:06:00Z\nC1,2026-01-06T10:00:00Z\n",
    )
    assert rows_[0]["first_touch_at"] == "2026-01-05T09:06:00Z"
    assert rows_[0]["touches_before_created"] == 1
    r = speed_to_lead(rows_)
    assert (r.touched, r.before_created, r.median_minutes) == (1, 0, 6.0)


def test_existing_contact_with_only_older_tasks_is_never_touched(tmp_path):
    rows_ = _join_files(
        tmp_path, LEAD_ON_OLD_CONTACT, "WhoId,CreatedDate\n", "WhoId,CreatedDate\nC1,2025-12-10T15:00:00Z\n"
    )
    assert rows_[0]["first_touch_at"] == ""
    assert speed_to_lead(rows_).untouched == 1


def test_merged_lead_skips_tasks_from_before_it_existed(tmp_path):
    # a merge moves the losing lead's tasks onto the surviving lead, which can be the newer one
    rows_ = _join_files(
        tmp_path,
        "Id,CreatedDate,ConvertedContactId\nL1,2026-01-05T09:00:00Z,\n",
        "WhoId,CreatedDate\nL1,2026-01-02T11:00:00Z\nL1,2026-01-05T09:02:00Z\n",
        "WhoId,CreatedDate\n",
    )
    assert (rows_[0]["first_touch_at"], rows_[0]["touches_before_created"]) == ("2026-01-05T09:02:00Z", 1)


def test_touch_at_the_same_second_counts(tmp_path):
    rows_ = _join_files(
        tmp_path, LEAD_ON_OLD_CONTACT, "WhoId,CreatedDate\nL1,2026-01-05T09:00:00Z\n", "WhoId,CreatedDate\n"
    )
    assert rows_[0]["first_touch_at"] == "2026-01-05T09:00:00Z"


def test_old_aggregate_export_is_flagged_not_silently_wrong(tmp_path):
    # MIN(CreatedDate) hides any later touch, so join can't fix it: it passes through and is counted apart
    rows_ = _join_files(
        tmp_path,
        LEAD_ON_OLD_CONTACT,
        "WhoId,min(CreatedDate)\n",
        "WhoId,min(CreatedDate)\nC1,2025-12-10T15:00:00Z\n",
    )
    r = speed_to_lead(rows_)
    assert (r.before_created, r.bad_rows, r.touched) == (1, 0, 0)


def test_join_cli_reports_skipped_touches(tmp_path, capsys):
    (tmp_path / "01.csv").write_text(LEAD_ON_OLD_CONTACT)
    (tmp_path / "02.csv").write_text("WhoId,CreatedDate\n")
    (tmp_path / "02b.csv").write_text("WhoId,CreatedDate\nC1,2025-12-10T15:00:00Z\nC1,2026-01-05T09:06:00Z\n")
    out = tmp_path / "j.csv"
    args = [str(tmp_path / f) for f in ("01.csv", "02.csv", "02b.csv")]
    assert main(["metrics", "join", *args, "-o", str(out)]) == 0
    assert "skipped 1 touches dated before their lead was created (1 leads)" in capsys.readouterr().err
    assert out.read_text().splitlines()[0] == "lead_id,created_at,first_touch_at,touches_before_created"


def test_devorg_sample_has_no_touch_before_its_lead():
    from kit.metrics import join

    rows_ = join(
        DEVORG / "01_leads_created.csv",
        DEVORG / "02_first_human_touch_no_filter.csv",
        DEVORG / "02b_first_human_touch_converted_no_filter.csv",
    )
    assert sum(r["touches_before_created"] for r in rows_) == 0
