# Dev org run: what the queries returned

**This is a correctness check, not a speed result.** The org is a Salesforce Developer Edition org loaded with synthetic leads and with call and email tasks placed at minutes chosen in advance. The numbers below show that the queries and `kit metrics` measure that planted data correctly. They say nothing about how fast any real team answers leads.

Run 2026-12-21 19:17 UTC, `sf` CLI 2.162.7, queries as committed in this folder at the time, `REPLACE_WITH_INTEGRATION_PROFILE` set to the org's integration user profile. Re-run of the first pass (commit `971ac21`) to put the output on record. Later the same day `02` and `02b` changed twice: to exclude a list of profiles (`NOT IN`), then to return one row per task instead of `MIN(CreatedDate)` per lead, so `join` can skip touches from before a lead existed. The files in [`devorg-sample/`](devorg-sample/) were exported again with the queries as committed now. `01` matches the first run row for row, and every number below is unchanged.

## Reproduce it in 60 seconds

The exports behind these numbers are committed in [`devorg-sample/`](devorg-sample/), with the org's record IDs replaced by fake ones (`00Q000000000001` and so on) and the owner name replaced with `Test Rep`. Nothing else was changed. The "filter" is the `NOT IN` list in `02` and `02b`: the first pair has the integration user's profile in it, the second has only the placeholders, so it excludes nobody.

```bash
git clone https://github.com/mikegrowsgreens/mgg-gtm-kit && cd mgg-gtm-kit
python3 -m venv .venv && .venv/bin/pip install -q -e .
D=playbook/metrics/salesforce/devorg-sample

# integration user excluded
.venv/bin/kit metrics join $D/01_leads_created.csv $D/02_first_human_touch.csv \
  $D/02b_first_human_touch_converted.csv -o with-filter.csv
.venv/bin/kit metrics speed-to-lead with-filter.csv

# same leads, nobody excluded
.venv/bin/kit metrics join $D/01_leads_created.csv $D/02_first_human_touch_no_filter.csv \
  $D/02b_first_human_touch_converted_no_filter.csv -o no-filter.csv
.venv/bin/kit metrics speed-to-lead no-filter.csv
```

Expected output, integration user excluded:

```
leads            144
touched          30
never touched    114 (79.2% of leads)
before created   0  (touch dated before the lead; left out of the median)
bad rows         0
median minutes   9.5
% under 5 min    40.0  (of touched leads)
warning: 79.2% of leads were never touched. % under 5 min counts touched leads only, so report it next to this number.
```

**114 of 144 never touched: 108 are the routing test's leads with no tasks; of the 36 speed-to-lead leads, 6 never touched.** The warning is doing its job: it fires on the whole org's export, which mixes in the routing test's leads (see "Other leads in the org" below).

With nobody excluded, the same leads give a median of 4.0 and 56.7% under 5, with the same 114 never touched.

[`tests/test_metrics.py`](../../../tests/test_metrics.py) checks these numbers on every push, and [`tests/test_devorg_crosscheck.py`](../../../tests/test_devorg_crosscheck.py) checks them against a second implementation (below).

## Speed to lead

Steps from [the metrics README](../README.md#speed-to-lead-from-three-queries): export `01`, `02`, `02b`, join, `kit metrics speed-to-lead`.

| | Value |
|---|---|
| Synthetic speed-to-lead leads in the 28-day window | 36 |
| Touched (a call or email logged by a non-excluded user) | 30 |
| Never touched | 6 |
| Bad rows | 0 |
| **Median minutes to first human touch** | **9.5** |
| **% of touched leads with a first touch under 5 minutes** | **40.0** |

**Independent check, now in CI.** The same numbers were recomputed from a plain export of every Task in the window (no filters in the SOQL, not through `02`/`02b`), taking each lead's earliest call or email not made by an excluded profile and not dated before the lead, and going through `ConvertedContactId` for converted leads. That export is committed as [`devorg-sample/tasks_raw.csv`](devorg-sample/tasks_raw.csv) (fake IDs; `WhoId`, `CreatedDate`, `TaskSubtype`, the creator's profile). [`tests/test_devorg_crosscheck.py`](../../../tests/test_devorg_crosscheck.py) is a second implementation, written without any kit code, and it must give the same first touch for every one of the 144 leads as `kit metrics join`, with and without the filter. Both give 30 touched, 9.5 and 40.0% with the filter, and 4.0 and 56.7% without.

**Why the integration-profile filter matters.** With the placeholder left in (so the filter excludes nothing), sequence emails sent by the integration user count as human touches. The same leads then show a **median of 4.0 minutes and 56.7% under 5**. The team would look more than twice as fast as it is, and nothing warns you. That's why the README tells you to set it.

**Other leads in the org.** The org also holds 108 leads created by the [routing reference's](https://github.com/mikegrowsgreens/lead-routing-crm-sync) live write test. They have no lead source and no tasks. Including them, `01` returns 144 leads and `kit metrics` reports 114 never touched. The median and % under 5 don't change, because both are computed over touched leads only. A baseline report should show the never-touched count next to the median.

## Funnel counts (same run)

| Query | Result |
|---|---|
| `03` + `03b` meetings booked | 6 + 4 = 10 leads |
| `04` + `04b` meetings held (upper bound: no standard no-show field) | 5 + 3 = 8 leads |
| `05` converted with an opportunity, 90 days | 5 (Web 2, Partner Referral 2, Other 1) |

## Not kept here

Raw exports aren't committed: they hold org record IDs and a user name. The [`devorg-sample/`](devorg-sample/) copies replace both. The funnel query exports aren't in it.

## Assignment rules on this org

The routing reference sends `Sforce-Auto-Assign: FALSE` on every write, and the [live write test](https://github.com/mikegrowsgreens/lead-routing-crm-sync#tested-against-a-live-org) says the org's Lead assignment rule didn't re-route its upserts with or without the header. That isn't because the org has no rule. Checked 2026-12-21:

- `SELECT Name, Active, SobjectType FROM AssignmentRule` returns an active Lead rule, `Standard`, the one a Developer Edition org starts with.
- Its two entries (retrieved as metadata) are `Country equals US` and `Country not equal to US`, and both assign to one user. Every lead matches one of them.
- That user isn't the one the leads were created by. All 148 leads in the org are owned by their creator.
- Seven probe leads, created and then deleted, all stayed with their creator: REST create with the header absent, `TRUE` and `FALSE`, an sObject Collections create without it, a REST create with `TRUE` and Country set to the US, and an Apex insert with `DMLOptions.assignmentRuleHeader.useDefaultRule = true`.

So on this org the rule didn't fire through any API path tried, including the one Apex documents for running it. I haven't found why. The upshot is the same as the routing test's: this org can't show what `Sforce-Auto-Assign: FALSE` changes. Test it in a sandbox where a rule visibly re-routes a lead created in the UI.
