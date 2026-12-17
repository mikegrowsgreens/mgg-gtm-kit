"""kit: command line.

kit check <profile.yaml>                exit 0 clean, 1 TODOs left, 2 invalid
kit metrics speed-to-lead <export.csv>  baseline numbers for the pilot scorecard
"""

from __future__ import annotations

import argparse
import sys

import yaml

from kit.check import check, load_profile
from kit.metrics import speed_to_lead_csv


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


def _metrics(kind: str, path: str) -> int:
    if kind != "speed-to-lead":
        print(f"unknown metric {kind!r}")
        return 2
    try:
        r = speed_to_lead_csv(path)
    except OSError as e:
        print(f"cannot read {path}: {e}")
        return 2
    print(f"leads            {r.leads}")
    print(f"touched          {r.touched}")
    print(f"never touched    {r.untouched}")
    print(f"bad rows         {r.bad_rows}")
    print(f"median minutes   {r.median_minutes if r.median_minutes is not None else '-'}")
    print(f"% under 5 min    {r.pct_under_5 if r.pct_under_5 is not None else '-'}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="kit")
    sub = parser.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check", help="validate a company profile")
    c.add_argument("profile")
    m = sub.add_parser("metrics", help="compute pilot metrics from an export")
    m.add_argument("kind", choices=["speed-to-lead"])
    m.add_argument("csv")
    args = parser.parse_args(argv)
    if args.cmd == "check":
        return _check(args.profile)
    return _metrics(args.kind, args.csv)


if __name__ == "__main__":
    sys.exit(main())
