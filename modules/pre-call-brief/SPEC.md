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

1. **Authenticate.** Shared-secret header on the webhook, plus an HMAC-SHA256 signature over the string `` `${timestamp}.${rawBody}` `` (the `x-brief-timestamp` header in unix seconds, a dot, then the exact request body bytes), using a second secret of at least 32 characters. Compare in constant time (`crypto.timingSafeEqual`, after checking both are the same length, since it throws otherwise). Reject if the signature doesn't match or the timestamp is more than 5 minutes old **or** more than 5 minutes in the future. Respond 401 and stop.
2. **Acknowledge** with 202 so the sender doesn't retry.
3. **Dedupe** on `meeting_id`. A meeting already seen gets its 202 and nothing else. This also closes replays inside the 5-minute window.
4. **Read** account context by contact email. GET only, read-only token.
5. **Shape** the CRM response: keep allowlisted fields only and escape `&`, `<`, `>` (to `&amp;`, `&lt;`, `&gt;`) in every CRM field and the meeting title, so a field set from a web form can't inject Slack links or mentions.
6. **Build** the brief, or the no-match note if there's no CRM record. Mark it "Internal only. Do not forward."
7. **(Optional, gated) Summarise** with the approved AI vendor, sending only allowlisted fields.
8. **Post** to the internal channel.

### Signature check: where the result lives

n8n's Crypto node can't do this check. Its current version (v2) has no HMAC action at all, only encrypt and decrypt, and v1's HMAC writes a hex string that then has to be compared with a plain, non-constant-time string compare. So the reference does the whole check in one Code node, `Verify Signature (constant-time)`, which emits exactly one item:

- pass: `{ valid: true, meeting_id, meeting_title, contact_email, start_time }`, parsed from the verified raw body
- fail: `{ valid: false, reason }`

The If node after it checks `$json.valid === true`. Nothing downstream reads the webhook's own output, so unverified input never reaches the CRM or Slack. The Code node needs the webhook's **Raw Body** option on (the bytes arrive as binary property `data`) and the host to allow the `crypto` builtin (`NODE_FUNCTION_ALLOW_BUILTIN=crypto`). Without either, every request gets a 401.

## Failure handling

- **No match in the CRM:** post a short "no CRM record for this attendee" note, so the rep knows to look. Never a brief full of blanks.
- **CRM timeout or error:** no brief, and an alert to the module owner. Never post partial data that looks complete.
- **Duplicate webhooks:** dedupe on `meeting_id`. Retries and replays get a 202 and no second post.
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
