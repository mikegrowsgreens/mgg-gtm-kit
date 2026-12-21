**SAMPLE: synthetic data.** Example Co (example.com) does not exist. The baseline column is *test data* from the [dev org run](../playbook/metrics/salesforce/DEV-ORG-RUN.md). The pilot column is made up to show the format: no team has run this pilot yet.

# Pilot scorecard: Example Co

| | |
|---|---|
| Pilot | Speed-to-lead routing, built on Workato from the [spec](../modules/speed-to-lead-routing/SPEC.md) |
| Team | Mid-market SDRs, North America |
| Owner | RevOps Manager (not me) |
| Go-live | Day 31 |
| Kill date | Day 61, 30 days after go-live |
| Holdout | Not agreed, so the pilot is compared to the baseline weeks |
| Kill switch | Turn off one Workato recipe. Salesforce assignment rules take over again |

## Week 4 of the pilot

| Metric | Baseline (*test data*) | Pilot (made up) | Change |
|---|---|---|---|
| Median minutes, lead to first human touch | 9.5 | 3.8 | −5.7 |
| % of touched leads answered under 5 min | 40.0 | 62.5 | +22.5 pts |
| Never touched | 6 of 36 | 2 of 40 | −4 |
| Meetings booked | 10 | 13 | +3 |
| Meetings held (upper bound, no no-show field) | 8 | 10 | +2 |
| Converted with an opportunity | 5 | Too early | Needs 90 days |

Baseline counts come from queries with different windows (28 days for speed, 90 days for conversion). See the dev org run for each.

**Broke this week:** the territory map missed two new states, so 3 leads went to the `review` queue with "no territory" as the reason. The queue is checked every morning, so they were reassigned the same day and the map was fixed.

## Day-30 call

| | |
|---|---|
| Expected | Median under 5 minutes, never-touched count down |
| Happened | Both moved. Meetings booked up by 3, too small a sample to credit the pilot yet |
| Decision | **Keep.** Hand the runbook to the RevOps Manager. Expand to enterprise SDRs after two more weeks of the scorecard |
| If it hadn't moved | Stop on day 61, write down why, and take problem two from the week-1 audit |
