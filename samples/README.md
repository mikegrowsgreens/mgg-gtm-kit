# Samples

**SAMPLE: synthetic data.** Two one-pagers for a made-up company, Example Co (example.com), so you can see what the kit produces before anyone runs it on a real stack.

| Sample | When it's written | Source | Rendered |
|---|---|---|---|
| Week-1 systems audit | End of week 1 | [Markdown](week-1-audit-example-co.md) | [PDF](../assets/samples/week-1-audit-example-co.pdf), [PNG](../assets/samples/week-1-audit-example-co.png) |
| Pilot scorecard | Week 4 of the pilot, then the day-30 call | [Markdown](pilot-scorecard-example-co.md) | [PDF](../assets/samples/pilot-scorecard-example-co.pdf), [PNG](../assets/samples/pilot-scorecard-example-co.png) |

The scorecard's baseline column is test data from the [dev org run](../playbook/metrics/salesforce/DEV-ORG-RUN.md). Its pilot column and the audit's other counts are made up to show the format. No team has run this pilot yet.

The rendered files live in `assets/` because the [guard](../scripts/guard.py) only allows binary files there.
