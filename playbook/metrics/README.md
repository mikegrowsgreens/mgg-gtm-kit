# Metric queries

Ready-to-run queries for the [pilot scorecard](../pilot-scorecard.md). **Status: the Salesforce queries ran against a Salesforce Developer Edition org on 2026-12-21, loaded with synthetic leads, tasks, meetings and conversions. After the fixes from that run (converted leads, CSV export, the held-meeting placeholder), every count and the speed-to-lead result matched the known answer. The HubSpot bodies are syntax-checked only.** Neither has run inside a company's org. Check field and profile names against your org before trusting a number.

SOQL has no comment syntax, so the notes live here. Every `REPLACE_WITH_...` value must be set before running.

## Salesforce

Run in Workbench, the Developer Console query editor, or `sf data query --file <file> --result-format csv`. Standard objects and fields only.

| File | Gives you | Notes |
|---|---|---|
| [`01_leads_created.soql`](salesforce/01_leads_created.soql) | Every lead in the window | Left side of the join. `ConvertedContactId` is there so converted leads can be joined to `02b` |
| [`02_first_human_touch.soql`](salesforce/02_first_human_touch.soql) | Earliest call or email per unconverted lead, by a person | Replace `REPLACE_WITH_INTEGRATION_PROFILE` with the integration user's profile name, or sequence and sync tasks quietly count as human touches (the query still runs, so nothing warns you). The window only has to cover the leads' 28 days; 35 is a margin for timezone edges. Aggregate queries return at most 2,000 rows; on bigger orgs run it per week |
| [`02b_first_human_touch_converted.soql`](salesforce/02b_first_human_touch_converted.soql) | The same for converted leads | Conversion moves a lead's tasks to the new Contact, so `02` can't see them. Without this, every converted lead counts as never touched. Same profile replacement |
| [`03_meetings_booked.soql`](salesforce/03_meetings_booked.soql) | Unconverted leads with a meeting booked in the window | Add `03b` |
| [`03b_meetings_booked_converted.soql`](salesforce/03b_meetings_booked_converted.soql) | Converted leads (created in the last 90 days) with a meeting booked in the window | Meetings move to the Contact on conversion too. A lead is in `03` or `03b`, never both, so add the two counts |
| [`04_meetings_held.soql`](salesforce/04_meetings_held.soql) | Unconverted leads with a meeting whose start time has passed | No standard field records a no-show, so this is an upper bound. If the team tracks it (a checkbox, an outcome picklist, the meeting tool's field), add `AND <that field> = true` to `04` and `04b` |
| [`04b_meetings_held_converted.soql`](salesforce/04b_meetings_held_converted.soql) | The same for converted leads | Add to `04` |
| [`05_leads_to_opportunity.soql`](salesforce/05_leads_to_opportunity.soql) | Converted leads with an opportunity, by source | 90-day window because opportunities lag |

Aggregates have no aliases on purpose: `sf data query --result-format csv` (CLI 2.162) prints an empty column for an aliased aggregate. The CSV headers come out as `min(CreatedDate)`, `count_distinct(WhoId)` and `count(Id)`.

### Speed to lead from three queries

1. Export `01`, `02` and `02b` as CSV.
2. For each lead in `01`, take the first touch from `02` where `02.WhoId = 01.Id`, else from `02b` where `02b.WhoId = 01.ConvertedContactId` (spreadsheet lookup, SQL, or a few lines of pandas).
3. Rename columns to `lead_id, created_at, first_touch_at`. Leave `first_touch_at` blank where there is no match.
4. `kit metrics speed-to-lead joined.csv`

The `+0000` timestamps Salesforce exports are read as they are.

Report-builder alternative: a "Leads with Activities" report filtered to Call and Email tasks not created by the integration user, grouped by lead, with the minimum activity created date. Check that converted leads show up in it. Export, then step 3.

### What the live run did and didn't cover

Loaded into an empty Developer Edition org: 40 leads with created dates spread over 34 days (set with the "Set Audit Fields upon Record Creation" permission), call and email tasks at known minutes after each lead, sequence emails created by a separate integration-profile user, plain to-dos that shouldn't count, meetings in the past and future, five conversions with an opportunity and one without. With the integration profile filled in, `kit metrics` on the joined export gave the same leads, touched count, median and % under 5 minutes as the known answer. The output, an independent cross-check and what happens without the integration-profile filter are in [salesforce/DEV-ORG-RUN.md](salesforce/DEV-ORG-RUN.md).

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
