# Pre-call brief: spec

Status: **spec + small n8n reference**. The reference passed n8n's workflow validator and the safety tests in this repo. It has never been deployed or run against real data.

## Problem

Reps walk into first meetings having skimmed the account for thirty seconds, or they spend twenty minutes clicking through the CRM, the call recorder and old emails. A short brief in the channel they already watch, ten minutes before the call, fixes most of that.

## Hard rules

- **Read-only.** It reads the CRM. It writes nothing back.
- **Internal only.** It posts to one internal channel. It never emails, messages or otherwise contacts a prospect, and has no node that could.
- **Allowlisted fields.** Only the fields in the profile's `ai.field_allowlist` (or the template's fixed list) go into the brief.
- **AI is optional and gated.** The default brief is a template filled from CRM fields. An AI summary is added only when the [AI checklist](../../playbook/legal-and-security.md#2-ai-vendor-checklist) passes. `kit check` says which applies.

## Native first

| Option | Covers |
|---|---|
| **HubSpot Breeze** | Meeting prep and record summaries inside HubSpot |
| **Agentforce** (Salesforce) | Meeting and account summaries inside Salesforce |
| **Gong** (or the company's conversation intelligence tool) | Meeting prep from prior calls and emails |

If any of these is owned, turn it on and tune it. Build only if none is.

## Trigger

A meeting is booked with an external attendee (calendar or scheduling tool webhook), or a scheduled job that looks N minutes ahead.

## Inputs and outputs

JSON Schema: [`schema.json`](schema.json). Summary:

- **In (webhook body):** `meeting_id`, `meeting_title`, `start_time`, `contact_email`. Headers: shared-secret auth header, `x-brief-timestamp`, `x-brief-signature`.
- **CRM read:** `account_name`, `segment`, `employee_count`, `owner_name`, `open_opportunity_stage`, `last_activity_date`, `score_reasons`.
- **Out:** one message in one internal channel.

## Steps

1. **Authenticate.** Shared-secret header on the webhook, plus an HMAC-SHA256 signature over `timestamp`, `meeting_id`, `contact_email` and `meeting_title` joined with newlines, using a second secret of at least 32 characters. Reject if the signature doesn't match or the timestamp is more than 5 minutes old. Respond 401 and stop.
2. **Acknowledge** with 202 so the sender doesn't retry.
3. **Read** account context by contact email. GET only, read-only token.
4. **Build** the brief from allowlisted fields only. Mark it "Internal only. Do not forward."
5. **(Optional, gated) Summarise** with the approved AI vendor, sending only allowlisted fields.
6. **Post** to the internal channel.

## Failure handling

- **No match in the CRM:** post a short "no CRM record for this attendee" note, so the rep knows to look.
- **CRM timeout or error:** no brief, and an alert to the module owner. Never post partial data that looks complete.
- **Duplicate webhooks:** dedupe on `meeting_id` if the sender retries.
- **Kill switch:** deactivate the workflow or revoke the webhook header credential.

## How it's measured

- % of external first meetings that got a brief at least 10 minutes before start.
- Rep survey after two weeks: did you read it, did it change anything. Qualitative is fine here.
- Only if leadership wants it: held rate and next-step rate for meetings with a brief vs without.

## Implementations

| Platform | Shape |
|---|---|
| Workato / Tray | Calendar or scheduler trigger, CRM search action, message to channel |
| Salesforce Flow | Scheduled path before Event start, Get Records, Slack or Teams action |
| Zapier | Same shape, fine at small volume |
| n8n | Reference below |

## Reference build

[`n8n/pre-call-brief.workflow.json`](n8n/pre-call-brief.workflow.json), with its SDK source [`n8n/workflow.sdk.js`](n8n/workflow.sdk.js). Setup: [SETUP.md](SETUP.md).
