"""kit: command line.

kit check <profile.yaml>                exit 0 clean, 1 TODOs left, 2 invalid
kit metrics speed-to-lead <export.csv>  baseline numbers for the pilot scorecard
kit metrics join <01.csv> <02.csv> [<02b.csv>] [-o joined.csv]
                                        Salesforce exports -> the speed-to-lead CSV
kit export-decisions [-o decisions.json]
                                        what kit check decides for every stack, as JSON
"""

from __future__ import annotations

import argparse
import csv
import sys

import yaml

from kit.check import check, load_profile
from kit.metrics import MetricsError, join, speed_to_lead_csv


def _check(path: str) -> int:
    try:
        profile = load_profile(path)
    except (OSError, ValueError, yaml.YAMLError) as e:
        print(f"invalid profile: {e}")
        return 2
    report = check(profile)

    if report.errors:
        print(f"ERRORS ({len(report.errors)})")
        for e in report.errors:
            print(f"  [x] {e}")
        print()
    if report.todos:
        print(f"TODO ({len(report.todos)} unanswered)")
        for t in report.todos:
            print(f"  [ ] {t}")
        print()
    if report.warnings:
        print(f"WARNINGS ({len(report.warnings)} answers that contradict each other)")
        for w in report.warnings:
            print(f"  [!] {w}")
        print()

    print("MODULES")
    width = max(len(m.name) for m in report.modules)
    for m in report.modules:
        print(f"  {m.name:<{width}}  {m.path:<7}  {m.how}")
        if m.reference:
            print(f"  {'':<{width}}  {'':<7}  ref: {m.reference}")
        if m.notes:
            print(f"  {'':<{width}}  {'':<7}  {m.notes}")
    print()

    if report.errors:
        return 2
    if report.todos:
        return 1
    print("profile complete")
    return 0


def _speed_to_lead(path: str) -> int:
    try:
        r = speed_to_lead_csv(path)
    except OSError as e:
        print(f"cannot read {path}: {e}")
        return 2
    except MetricsError as e:
        print(f"error: {e}")
        return 2
    never = f"{r.untouched}" + (
        f" ({r.pct_never_touched}% of leads)" if r.pct_never_touched is not None else ""
    )
    print(f"leads            {r.leads}")
    print(f"touched          {r.touched}")
    print(f"never touched    {never}")
    print(f"before created   {r.before_created}  (touch dated before the lead; left out of the median)")
    print(f"bad rows         {r.bad_rows}")
    print(f"median minutes   {r.median_minutes if r.median_minutes is not None else '-'}")
    print(f"% under 5 min    {r.pct_under_5 if r.pct_under_5 is not None else '-'}  (of touched leads)")
    for w in r.warnings:
        print(f"warning: {w}")
    return 0


def _join(leads: str, touches: str, converted: str | None, out: str | None) -> int:
    try:
        rows = join(leads, touches, converted)
    except OSError as e:
        print(f"cannot read: {e}", file=sys.stderr)
        return 2
    except MetricsError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    f = open(out, "w", newline="", encoding="utf-8") if out else sys.stdout
    try:
        cols = ["lead_id", "created_at", "first_touch_at", "touches_before_created"]
        w = csv.DictWriter(f, fieldnames=cols, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    finally:
        if out:
            f.close()
    skipped = sum(r["touches_before_created"] for r in rows)
    if skipped:
        print(
            f"skipped {skipped} touches dated before their lead was created "
            f"({sum(1 for r in rows if r['touches_before_created'])} leads)",
            file=sys.stderr,
        )
    if out:
        print(f"wrote {len(rows)} leads to {out}")
    return 0


def _export_decisions(out: str | None) -> int:
    from kit.decisions import build, dumps

    text = dumps(build())
    if out:
        with open(out, "w", encoding="utf-8") as f:
            f.write(text)
        print(f"wrote {out}", file=sys.stderr)
    else:
        sys.stdout.write(text)
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="kit")
    sub = parser.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check", help="validate a company profile")
    c.add_argument("profile")
    m = sub.add_parser("metrics", help="compute pilot metrics from an export")
    msub = m.add_subparsers(dest="kind", required=True)
    s = msub.add_parser("speed-to-lead", help="median minutes and %% under 5 from a joined export")
    s.add_argument("csv")
    j = msub.add_parser("join", help="join Salesforce exports 01 + 02 (+ 02b) into the speed-to-lead CSV")
    j.add_argument("leads", help="export of 01_leads_created.soql")
    j.add_argument("touches", help="export of 02_first_human_touch.soql")
    j.add_argument("converted", nargs="?", help="export of 02b_first_human_touch_converted.soql")
    j.add_argument("-o", "--out", help="write here instead of stdout")
    e = sub.add_parser("export-decisions", help="write what kit check decides for every stack as JSON")
    e.add_argument("-o", "--out", help="write here instead of stdout")
    args = parser.parse_args(argv)
    if args.cmd == "export-decisions":
        return _export_decisions(args.out)
    if args.cmd == "check":
        return _check(args.profile)
    if args.kind == "join":
        return _join(args.leads, args.touches, args.converted, args.out)
    return _speed_to_lead(args.csv)


if __name__ == "__main__":
    sys.exit(main())
