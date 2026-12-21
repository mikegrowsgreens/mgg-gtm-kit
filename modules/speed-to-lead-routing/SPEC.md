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
- **Don't fight assignment rules.** If the CRM has its own and this build writes the owner, switch the rules off on every write, per request:
  - **REST API** (the reference writes through sObject Collections): send `Sforce-Auto-Assign: FALSE`. Without the header, REST applies the active assignment rules to every Lead it creates or updates, and they can overwrite the owner you just set. The [reference build](https://github.com/mikegrowsgreens/lead-routing-crm-sync) sends it. On the kit's dev org the active rule didn't fire through any API path, with or without the header, so that test doesn't show the header's effect ([DEV-ORG-RUN](../../playbook/metrics/salesforce/DEV-ORG-RUN.md#assignment-rules-on-this-org)).
  - **SOAP API:** rules run only if the call carries an `AssignmentRuleHeader`, so leave it off.
  - **Apex:** `Database.DMLOptions.assignmentRuleHeader` (`useDefaultRule` or `assignmentRuleID`) controls which rule runs. Don't set it when the code picks the owner.
  - **Bulk API 2.0:** the job's optional `assignmentRuleId` names a rule to run. Leave it out.

  Or don't write the owner and let the rules decide. Picking one is the point: two systems assigning the same lead means nobody can say why a rep got it. (Checked against the Salesforce REST, SOAP, Apex and Bulk API 2.0 references, 2026-12-21.)

## How it's measured

[Pilot scorecard](../../playbook/pilot-scorecard.md): median minutes to first human touch, % under 5 minutes, never touched, then booked, held and opportunity rates. Plus a weekly count of `review` rows and how long they sat.

## Implementations

| Platform | Shape |
|---|---|
| Salesforce Flow | Record-triggered Flow on Lead create; matching via a Get Records on Account by domain; round robin from an Auto Number field (below), never a counter the Flow reads and writes |
| Workato / Tray | Trigger on new Lead/Contact; lookup tables for territories; CRM upsert action keyed on the unique field |
| Zapier | Fine for small volume; dedupe and round robin get awkward. Prefer a native option |
| n8n | The reference repo ships an importable workflow (HubSpot only today) |
| Code | Reference build below |

## Round robin that holds under load

A counter kept in a custom setting or a record, read and then incremented by a Flow, breaks under bulk and concurrent inserts. Two transactions read the same value before either writes, so two leads go to the same rep and the next rep is skipped. A 200-row data load or two forms submitted in the same second is enough. Nothing errors, so it shows up weeks later as an uneven split.

Safe options, in the order I'd try them:

1. **A routing tool or the CRM's own feature** (LeanData, Chili Piper, Omni-Channel). They own the concurrency problem.
2. **Auto Number + `MOD`.** Add an Auto Number field to Lead (display format `{0}`) and a formula `MOD(VALUE(Lead_Number__c), <active reps in the pool>)`. Salesforce assigns Auto Number values itself, so no two leads share one however they arrive. The formula picks the slot; a small table maps slot to rep. Gaps from rolled-back inserts make the split slightly uneven, never doubled. Changing the pool size reshuffles who's next, which is fine.
3. **Apex with a locked counter.** `SELECT ... FROM Routing_Counter__c ... FOR UPDATE` holds the row until the transaction ends, so concurrent inserts wait their turn. Correct, but it's code someone has to own, and lock waits can time out under heavy load.

Whichever you pick, skip inactive reps and send a lead to `review` when the pool is empty, never to a default owner nobody watches.

## Reference build

[mikegrowsgreens/lead-routing-crm-sync](https://github.com/mikegrowsgreens/lead-routing-crm-sync/tree/a8562496a9c84c5eab53a810b0d238f73a4ebb32) at commit `a856249`. MIT. Python, Postgres and SQL, HubSpot and Salesforce writers, dry run by default. Setup: [SETUP.md](SETUP.md).
