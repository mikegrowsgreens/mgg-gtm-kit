# Clay table recipe

A written spec for building enrich-and-score as a Clay table. **Not yet built in a live Clay workspace.** Column names are suggestions; Clay integration names and credit costs change, so check them when you build.

## Table: `Target accounts`

| # | Column | Type | Source / formula | Notes |
|---|---|---|---|---|
| 1 | `company` | Text | Import (CSV, CRM list, or webhook) | |
| 2 | `domain_raw` | Text | Import | |
| 3 | `domain` | Formula | lowercase, strip `http(s)://`, `www.` and paths | Dedupe on this column |
| 4 | `is_valid_domain` | Formula | has a dot, no spaces, not free mail | Filter the table view to `true` |
| 5 | `employee_count` | Enrichment (waterfall) | Input column first, then the providers the company already pays for, cheapest first | Stop the waterfall on first hit |
| 6 | `industry` | Enrichment (waterfall) | Same pattern as 5 | |
| 7 | `region` | Enrichment | HQ country, mapped to the profile's `icp.regions` | |
| 8 | `jobs_raw` | HTTP API | Public job-board endpoints (Greenhouse, Ashby, Lever) for the company's board slug | Try each; an empty board is "unknown", not zero |
| 9 | `target_roles` | Formula | count of `jobs_raw` titles matching `icp.target_titles`, capped | Cap so one huge hiring push doesn't dominate |
| 10 | `fit` | Formula | industry points + size band points + region points, max 50 | Weights in a small lookup table, not hard-coded |
| 11 | `intent` | Formula | role points, max 50 | |
| 12 | `score` | Formula | `fit + intent` | |
| 13 | `tier` | Formula | A ≥ 80, B ≥ 60, else C | Thresholds agreed with sales |
| 14 | `why` | Formula | join each component: `"saas (+18); 240 emp (+20); 2x 'revops' role (+10)"` | This is the column reps read |
| 15 | `confidence` | Formula | share of columns 5 to 8 that returned a real value | |
| 16 | `route` | Formula | `confidence < 0.5` → `review`, else `crm` | |
| 17 | CRM update | Integration | Write `tier`, `score`, `why` to account fields, only where `route = crm` | Run only after the table is reviewed once by RevOps |

## Rules

- **Credits are a budget.** Set a per-run row limit and turn off auto-run on enrichment columns until the table is approved.
- **No contact enrichment** (emails, phones) in this table. That's a separate decision with its own approvals.
- **No sequencing from this table.** It writes to the CRM. People decide what happens next.
- **Spot-check 50 rows** before the first CRM write. Record what was wrong.
