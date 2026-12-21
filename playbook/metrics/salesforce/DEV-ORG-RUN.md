# Dev org run: what the queries returned

**This is a correctness check, not a speed result.** The org is a Salesforce Developer Edition org loaded with synthetic leads and with call and email tasks placed at minutes chosen in advance. The numbers below show that the queries and `kit metrics` measure that planted data correctly. They say nothing about how fast any real team answers leads.

Run 2026-12-21 19:17 UTC, `sf` CLI 2.162.7, queries as committed in this folder, `REPLACE_WITH_INTEGRATION_PROFILE` set to the org's integration user profile. Re-run of the first pass (commit `971ac21`) to put the output on record.

## Speed to lead

Steps from [the metrics README](../README.md#speed-to-lead-from-three-queries): export `01`, `02`, `02b`, join, `kit metrics speed-to-lead`.

| | Value |
|---|---|
| Synthetic speed-to-lead leads in the 28-day window | 36 |
| Touched by a person (call or email) | 30 |
| Never touched | 6 |
| Bad rows | 0 |
| **Median minutes to first human touch** | **9.5** |
| **% of touched leads answered under 5 minutes** | **40.0** |

**Independent check.** The same two numbers were recomputed from a plain export of every Task (no aggregates, no `02`/`02b`), taking each lead's earliest call or email not made by the integration user. Result: 36 leads, 30 touched, median 9.5, 40.0%. That matches.

**Why the integration-profile filter matters.** With the placeholder left in (so the filter excludes nothing), sequence emails sent by the integration user count as human touches. The same leads then show a **median of 4.0 minutes and 56.7% under 5**. The team would look more than twice as fast as it is, and nothing warns you. That's why the README tells you to set it.

**Other leads in the org.** The org also holds 108 leads created by the [routing reference's](https://github.com/mikegrowsgreens/lead-routing-crm-sync) live write test. They have no lead source and no tasks. Including them, `01` returns 144 leads and `kit metrics` reports 114 never touched. The median and % under 5 don't change, because both are computed over touched leads only. A baseline report should show the never-touched count next to the median.

## Funnel counts (same run)

| Query | Result |
|---|---|
| `03` + `03b` meetings booked | 6 + 4 = 10 leads |
| `04` + `04b` meetings held (upper bound: no standard no-show field) | 5 + 3 = 8 leads |
| `05` converted with an opportunity, 90 days | 5 (Web 2, Partner Referral 2, Other 1) |

## Not kept here

Raw exports aren't committed: they hold org record IDs and a user name. Re-run against your own org to reproduce.
