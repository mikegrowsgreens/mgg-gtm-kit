# Enrich and score: spec

Status: **spec + reference build + Clay recipe (written spec)**. The reference is tested on synthetic data plus one live run against public job boards. The Clay recipe has not been built in a live Clay workspace.

## Problem

Reps get a list with no reason to start with one account over another. If there is a score, it's a bare number, so they ignore it and go back to the accounts they already know. A score that explains itself gets argued with, and that's how it gets better.

## Native first

| Option | Covers |
|---|---|
| **Clay** | Waterfall enrichment across providers, HTTP columns for custom signals, formula columns for scoring. Recipe: [clay-recipe.md](clay-recipe.md) |
| **ZoomInfo, Apollo, Clearbit** (whatever is already paid for) | Firmographics and contacts, often with a native CRM sync |
| **CRM score fields** (HubSpot lead scoring, Salesforce formula fields or Einstein scoring) | The score itself, where reps already look |

Build only the signals none of those have, usually hiring signals or product-specific intent.

## Trigger

New account list (upload or a list view), new accounts created in the CRM, or a weekly refresh of the target list.

## Inputs and outputs

JSON Schema: [`schema.json`](schema.json). Summary:

- **In:** `company`, `domain`, optional known columns (`industry`, `employee_count`, `region`).
- **Out:** `tier` (A/B/C), `score` (0 to 100), `fit` (0 to 50), `intent` (0 to 50), `why`, per-field `source`, `confidence` (0 to 1), `cost_usd`.

## Steps

1. **Clean.** Normalise domains, drop duplicates, reject rows without a valid domain. Count what was rejected.
2. **Firmographics.** Use the input columns first, then the cheapest source that has the field, then paid sources. Record the source of every field.
3. **Signals.** Open roles from public job-board APIs, or whatever intent source the company owns. Cap repeated signals so forty open roles don't outscore everything else.
4. **Score.** Fit (industry, size, region) up to 50, intent up to 50. Weights live in a config file or table the owner edits without code.
5. **Explain.** Every row gets a `why` string listing each component and its points.
6. **Write back.** Tier, score and `why` to CRM fields. Low-confidence rows to review, not to a sequence.

## Failure handling

- **An empty source is not a "no".** A job board that returns 200 with zero jobs may be stale. Try the others; if all are empty, mark the field unknown.
- **Track cost per run.** Cache responses (24 hours is a reasonable default) so reruns are free. Paid lookups only when a key is set and the budget owner agreed.
- **Confidence is visible.** Share of core fields that came from a real source. Low-confidence rows are counted and routed to review.
- **Never invent a field.** Unknown is a valid value.

## How it's measured

- Weekly: rows scored, % low confidence, cost per 1,000 rows.
- Monthly, once there's data: meetings and opportunities by tier. If tier A doesn't convert better than tier C, the weights are wrong. Recheck them against closed-won before anyone routes on them.

## Implementations

| Platform | Shape |
|---|---|
| Clay | Table input, waterfall for firmographics, HTTP column for job boards, formula column for score and `why`. See [clay-recipe.md](clay-recipe.md) |
| Workato / Tray / n8n | Schedule, read list, batch, HTTP requests, a scoring step, CRM update. Add an error workflow |
| Warehouse | Land raw responses in a table, score in SQL, reverse ETL tier and `why` to the CRM |
| Code | Reference build below |

## Reference build

[mikegrowsgreens/gtm-enrichment-demo](https://github.com/mikegrowsgreens/gtm-enrichment-demo/tree/5a5a6e8340094688739bbb22e26581113c8b769b) at commit `5a5a6e8`. MIT. Plain Python, no dependencies, mock mode by default. Setup: [SETUP.md](SETUP.md).
