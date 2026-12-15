# Metric queries

Ready-to-run queries for the [pilot scorecard](../pilot-scorecard.md). **Status: syntax-checked by the tests in this repo, tested on synthetic data only.** They have not run against a live org yet. Check field and profile names against your org before trusting a number.

SOQL has no comment syntax, so the notes live here. Every `REPLACE_WITH_...` value must be set before running.

## Salesforce

Run in Workbench, the Developer Console query editor, or `sf data query --file <file> --result-format csv`.

| File | Gives you | Notes |
|---|---|---|
| [`01_leads_created.soql`](salesforce/01_leads_created.soql) | Every lead in the window | `Id` and `CreatedDate` are the left side of the join |
| [`02_first_human_touch.soql`](salesforce/02_first_human_touch.soql) | Earliest call or email per lead, by a person | Replace `REPLACE_WITH_INTEGRATION_PROFILE` with the integration user's profile name, or sequence and sync tasks quietly count as human touches (the query still runs, so nothing warns you). The window only has to cover the leads' 28 days; 35 is a margin for timezone edges. Aggregate queries return at most 2,000 rows; on bigger orgs run it per week |
| [`03_meetings_booked.soql`](salesforce/03_meetings_booked.soql) | Leads with any meeting booked | If meetings land on Contact after conversion, add a second query on `Who.Type = 'Contact'` |
| [`04_meetings_held.soql`](salesforce/04_meetings_held.soql) | Leads with a held meeting | There is no standard "held" field. Use whatever the team uses (a checkbox, an outcome picklist, or the meeting tool's field) |
| [`05_leads_to_opportunity.soql`](salesforce/05_leads_to_opportunity.soql) | Converted leads with an opportunity, by source | 90-day window because opportunities lag |

### Speed to lead from two queries

1. Export `01` and `02` as CSV.
2. Join `01.Id` to `02.WhoId` (spreadsheet lookup, SQL, or a few lines of pandas).
3. Rename columns to `lead_id, created_at, first_touch_at`. Leave `first_touch_at` blank where there is no match.
4. `kit metrics speed-to-lead joined.csv`

Report-builder alternative: a "Leads with Activities" report filtered to Call and Email tasks not created by the integration user, grouped by lead, with the minimum activity created date. Export, then step 3.

## HubSpot

Bodies for the CRM Search API. Send them with a private app token that has read-only CRM scopes. `_endpoint` is a note for you, not part of the request: drop it before sending.

| File | Gives you | Notes |
|---|---|---|
| [`01_contacts_created.json`](hubspot/01_contacts_created.json) | New leads with first engagement date | `hs_sa_first_engagement_date` is HubSpot's first sales engagement date. Confirm it's populated in your portal; if your team logs touches differently, use the matching property. Page with `after` past 100 rows; the search API stops at 10,000 results per query, so split by week |
| [`02_meetings.json`](hubspot/02_meetings.json) | Meetings and their outcome | `hs_meeting_outcome`: `SCHEDULED` counts as booked, `COMPLETED` as held |
| [`03_deals_created.json`](hubspot/03_deals_created.json) | Deals in the window | Associate back to contacts with the associations API if you need lead-to-deal by source |

## Synthetic sample

[`sample_speed_to_lead.csv`](sample_speed_to_lead.csv) is made up. `kit metrics speed-to-lead playbook/metrics/sample_speed_to_lead.csv` shows the output shape.
