# Metric queries

Ready-to-run queries for the [pilot scorecard](../pilot-scorecard.md). **Status: the Salesforce queries ran against a Salesforce Developer Edition org on 2026-12-21, loaded with synthetic leads, tasks, meetings and conversions. After the fixes from that run (converted leads, CSV export, the held-meeting placeholder), every count and the speed-to-lead result matched the known answer. The HubSpot bodies are syntax-checked only.** Neither has run inside a company's org. Check field and profile names against your org before trusting a number.

SOQL has no comment syntax, so the notes live here. Every `REPLACE_WITH_...` value must be set before running.

## Salesforce

Run in Workbench, the Developer Console query editor, or `sf data query --file <file> --result-format csv`. Standard objects and fields only.

| File | Gives you | Notes |
|---|---|---|
| [`01_leads_created.soql`](salesforce/01_leads_created.soql) | Every lead in the window | Left side of the join. `ConvertedContactId` is there so converted leads can be joined to `02b` |
| [`02_first_human_touch.soql`](salesforce/02_first_human_touch.soql) | Every call or email task on an unconverted lead, one row per task, logged by a user who isn't an automation user | Fill in the `NOT IN` list with every automation profile in the org (see [which users to exclude](#which-users-to-exclude)), or sequence and sync tasks quietly count as human touches. The query still runs with the placeholders in, so nothing warns you. The window only has to cover the leads' 28 days; 35 is a margin for timezone edges. One row per task, not one per lead, so `join` can drop touches from before the lead existed ([why](#touches-from-before-the-lead-existed)). Over 10,000 rows, `sf` suggests `sf data export bulk`; I haven't run these queries that way |
| [`02b_first_human_touch_converted.soql`](salesforce/02b_first_human_touch_converted.soql) | The same for converted leads | Conversion moves a lead's tasks to the new Contact, so `02` can't see them. Without this, every converted lead counts as never touched. Same `NOT IN` list |
| [`03_meetings_booked.soql`](salesforce/03_meetings_booked.soql) | Unconverted leads with a meeting booked in the window | Add `03b` |
| [`03b_meetings_booked_converted.soql`](salesforce/03b_meetings_booked_converted.soql) | Converted leads (created in the last 90 days) with a meeting booked in the window | Meetings move to the Contact on conversion too. A lead is in `03` or `03b`, never both, so add the two counts |
| [`04_meetings_held.soql`](salesforce/04_meetings_held.soql) | Unconverted leads with a meeting whose start time has passed | No standard field records a no-show, so this is an upper bound. If the team tracks it (a checkbox, an outcome picklist, the meeting tool's field), add `AND <that field> = true` to `04` and `04b` |
| [`04b_meetings_held_converted.soql`](salesforce/04b_meetings_held_converted.soql) | The same for converted leads | Add to `04` |
| [`05_leads_to_opportunity.soql`](salesforce/05_leads_to_opportunity.soql) | Converted leads with an opportunity, by source | 90-day window because opportunities lag |

Aggregates have no aliases on purpose: `sf data query --result-format csv` (CLI 2.162) prints an empty column for an aliased aggregate. The CSV headers come out as `count_distinct(WhoId)` and `count(Id)`.

### Speed to lead from three queries

1. Export `01`, `02` and `02b` as CSV (`sf data query --file <file> --result-format csv > 01.csv`, and so on).
2. Join them and compute:
   ```bash
   kit metrics join 01.csv 02.csv 02b.csv -o joined.csv
   kit metrics speed-to-lead joined.csv
   ```
   `join` matches tasks from `02` where `02.WhoId = 01.Id`, and from `02b` where `02b.WhoId = 01.ConvertedContactId` (conversion moves a lead's tasks to the Contact). A lead's first touch is its earliest matched task at or after the lead's `CreatedDate`. Leads with none get a blank `first_touch_at` and count as never touched. Tasks dated before the lead are skipped and counted in a `touches_before_created` column, and `join` says how many it skipped.
3. Read `% under 5 min` next to the never-touched share. The percentage only counts leads someone touched, so a team that never calls half its leads can still score well on it. `kit metrics` prints the share and warns above 20%.

The `+0000` timestamps Salesforce exports are read as they are. Files must be UTF-8; an Excel byte-order mark is fine.

To see the whole thing work before touching your org, run it on the [dev org sample](salesforce/devorg-sample/) (instructions in [DEV-ORG-RUN.md](salesforce/DEV-ORG-RUN.md#reproduce-it-in-60-seconds)).

### Touches from before the lead existed

A lead converted onto a Contact you already had brings that Contact's history with it: last year's calls are on the same `WhoId`. A merge can do the same to a lead, when the surviving lead is the newer one. Those tasks aren't a response to this lead, so `join` skips anything dated before the lead's `CreatedDate`. That's why `02` and `02b` return one row per task. A `MIN(CreatedDate)` per `WhoId` can't do this in SOQL: the aggregate can't compare each task with its own lead's created date, and the minimum hides any later touch.

If you feed `join` an older `MIN(CreatedDate)` export, it still reads it. A first touch before the lead was created then shows up in `kit metrics` as `before created`, is left out of the median, and comes with a warning to re-export. It isn't counted as a bad row. The dev org sample has no such touches.

### What 02 counts

The first call or email task logged by a user who isn't on the exclude list. That's a logged touch, not proof anyone answered: a voicemail and an email nobody opens both count. It's the right number for "how long until someone tried", and it's the number the pilot is meant to move.

### Which users to exclude

Most orgs have several users that log calls and emails without a person behind them, for example:

- a sales engagement or sequencing tool
- a call recorder or dialer
- an iPaaS (Workato, Zapier, Tray) or a sync user
- marketing automation

List each one's profile in the `NOT IN (...)` of `02` and `02b`. If an automation user shares a profile with real reps, exclude users instead: replace the profile line with `AND CreatedById NOT IN ('005...', '005...')`. Both forms ran on the dev org and returned the same rows as a single-profile filter.

To find these users in your org, run the GROUP BY query in [stack notes](../stack-notes.md), which also covers sequencers, call recorders and iPaaS. The filter can't help when a tool logs tasks as the rep's own user. Then find a field the tool sets on its tasks, such as a type or a subject prefix, and exclude on that. Check one known automated task before trusting the number.

Report-builder alternative: a "Leads with Activities" report filtered to Call and Email tasks not created by the integration user, grouped by lead, with the minimum activity created date. Check that converted leads show up in it. Export, then step 3.

### What the live run did and didn't cover

Loaded into an empty Developer Edition org: 40 leads with created dates spread over 34 days (set with the "Set Audit Fields upon Record Creation" permission), call and email tasks at known minutes after each lead, sequence emails created by a separate integration-profile user, plain to-dos that shouldn't count, meetings in the past and future, five conversions with an opportunity and one without. With the integration profile in the exclude list, `kit metrics` on the joined export gave the same leads, touched count, median and % under 5 minutes as the known answer. The output, an independent cross-check and what happens without the exclude list are in [salesforce/DEV-ORG-RUN.md](salesforce/DEV-ORG-RUN.md).

Not covered: an org with more than 2,000 touched leads in a window, leads merged into a Contact that already existed (its older tasks would come first and `kit metrics` counts the row as bad), all-day events, Einstein Activity Capture or a meeting tool that logs activities somewhere else, and timezones other than the running user's.

## HubSpot

Bodies for the CRM Search API. Send them with a private app token that has read-only CRM scopes. `_endpoint` is a note for you, not part of the request: drop it before sending.

| File | Gives you | Notes |
|---|---|---|
| [`01_contacts_created.json`](hubspot/01_contacts_created.json) | New leads with first engagement date | `hs_sa_first_engagement_date` is HubSpot's first sales engagement date. Confirm it's populated in your portal; if your team logs touches differently, use the matching property. Page with `after` past 100 rows; the search API stops at 10,000 results per query, so split by week |
| [`02_meetings.json`](hubspot/02_meetings.json) | Meetings and their outcome | `hs_meeting_outcome`: `SCHEDULED` counts as booked, `COMPLETED` as held |
| [`03_deals_created.json`](hubspot/03_deals_created.json) | Deals in the window | Associate back to contacts with the associations API if you need lead-to-deal by source |

## Synthetic sample

[`sample_speed_to_lead.csv`](sample_speed_to_lead.csv) is made up. `kit metrics speed-to-lead playbook/metrics/sample_speed_to_lead.csv` shows the output shape.
