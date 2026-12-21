# Speed-to-lead routing: spec

Status: **spec + reference build**. The reference is tested on synthetic data and against mocked CRM responses. Its Salesforce writer also ran against a Developer Edition org on 2026-12-21, except for the client credentials login. The HubSpot writer has not run against a live account.

## Problem

Routing breaks quietly. The same person comes in twice and gets two reps. A lead from a known account goes to whoever is next in the round robin. A rep leaves and their leads sit. Someone re-runs the job and the CRM gets a second copy. Meanwhile the lead waits, and every hour of waiting lowers the odds of a meeting.

## Native first

Configure one of these before building anything:

| Option | Covers |
|---|---|
| **LeanData** (Salesforce) | Lead-to-account matching, routing graphs, round robin with capacity |
| **Chili Piper** | Instant booking from forms, routing, round robin |
| **CRM assignment rules** (Salesforce assignment rules or Flow, HubSpot rotate-to-owner workflows) | Territory and segment routing, round robin |
| **CRM duplicate rules** | Blocking or flagging duplicates at entry |

Build only the gaps, usually account matching or dedupe rules the tools can't express, and only after the baseline is measured.

## Trigger

Lead created, or a batch every N minutes. The batch is simpler to make idempotent; the event is faster. Start with the batch unless speed-to-lead is already under 5 minutes.

## Inputs and outputs

JSON Schema: [`schema.json`](schema.json). Summary:

- **In:** lead (`email`, `company`, `created_at`, `country`, `employee_count`, `source`), accounts (`account_id`, `name`, `domain`, `owner_id`), reps (`rep_id`, `territory`, `segment`, `active`).
- **Out:** per lead: `owner_id` (or null), `queue` (`rep` | `nurture` | `review`), `score`, `why` (human-readable reasons), `matched_account_id`, `match_method` (`domain` | `name` | `ambiguous` | `none`).

## Steps

1. **Normalise and dedupe.** Lowercase, trim, strip plus-tags from email. Earliest lead survives. Duplicates are recorded, not deleted.
2. **Match to an account.** Email domain first, then exact company name after removing legal suffixes. Free-mail domains never match by domain. Two candidate accounts means `review`, never a guess.
3. **Score.** Rules live in a table the owner can edit without code. Every score carries its reasons.
4. **Route.** Account owner first if the account has an active owner. Otherwise round robin within territory and segment. Below the score threshold goes to `nurture`. Nobody covers it means `review`, with the reason written down.
5. **Write to the CRM.** Upsert on a unique key (normalised email). Only allowlisted fields go out. Send only what changed since the last run.
6. **Audit.** Log every write, success or failure, with the CRM's reason when it refuses one.

## Failure handling

- **Idempotent.** Running twice writes nothing new.
- **One run at a time.** A lock covers the whole run including the CRM write.
- **Partial failure keeps what worked.** Only rows the CRM confirms are marked synced; the rest retry next run.
- **Auth failure stops the run** (every batch would fail the same way). Rate limits and gateway errors retry with backoff.
- **Never drop a lead.** Anything unroutable goes to `review` with a reason.
- **Dry run by default.** Nothing leaves the machine unless a CRM target is set explicitly.
- **Don't fight assignment rules.** If the CRM has its own, either turn them off for these records or don't write the owner.

## How it's measured

[Pilot scorecard](../../playbook/pilot-scorecard.md): median minutes to first human touch, % under 5 minutes, never touched, then booked, held and opportunity rates. Plus a weekly count of `review` rows and how long they sat.

## Implementations

| Platform | Shape |
|---|---|
| Salesforce Flow | Record-triggered Flow on Lead create; matching via a Get Records on Account by domain; round robin with a custom setting counter |
| Workato / Tray | Trigger on new Lead/Contact; lookup tables for territories; CRM upsert action keyed on the unique field |
| Zapier | Fine for small volume; dedupe and round robin get awkward. Prefer a native option |
| n8n | The reference repo ships an importable workflow (HubSpot only today) |
| Code | Reference build below |

## Reference build

[mikegrowsgreens/lead-routing-crm-sync](https://github.com/mikegrowsgreens/lead-routing-crm-sync/tree/a8562496a9c84c5eab53a810b0d238f73a4ebb32) at commit `a856249`. MIT. Python, Postgres and SQL, HubSpot and Salesforce writers, dry run by default. Setup: [SETUP.md](SETUP.md).
