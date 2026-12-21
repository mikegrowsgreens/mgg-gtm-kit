# IT review packet: pre-call brief

One page for the IT or security reviewer, filled in for the [pre-call brief](../modules/pre-call-brief/SPEC.md) as built in the [n8n reference](../modules/pre-call-brief/SETUP.md). Roles come from the [demo profile](../company/demo/profile.yaml); swap in the company's. The reference has never been deployed, so every runtime claim here is what the workflow and its tests enforce, not what has been observed in production.

## What it does

Before an external first meeting, it posts a short account brief to one internal Slack channel. It reads the CRM and writes nothing back. It has no node that can email, text or message anyone outside the company, and a test fails if one is added.

## Data flow

| Step | System | Fields | Direction |
|---|---|---|---|
| 1 | Calendar or scheduling tool (sender) | `meeting_id`, `meeting_title`, `start_time`, `contact_email` | Signed webhook into n8n |
| 2 | n8n (company's own instance) | Same four fields | Held for the run. Execution data kept per n8n's retention setting |
| 3 | CRM read endpoint | Lookup by `contact_email`. Returns the allowlist below | Read only, GET |
| 4 | AI vendor (off) | None today. If approved, the allowlist below and nothing else | Not built |
| 5 | Slack | The brief text | One channel, internal |

**Field allowlist.** `account_name`, `segment`, `employee_count`, `owner_name`, `open_opportunity_stage`, `last_activity_date`, `score_reasons`. A Code node drops anything else the CRM returns. No notes, no email bodies, no call transcripts.

## Accounts and permissions

| Credential | Permission | Stored |
|---|---|---|
| Webhook header secret | Lets the sender call the webhook | n8n credential store |
| `BRIEF_SIGNING_SECRET` (32+ chars) | HMAC-SHA256 over timestamp and raw body, checked in constant time, 5-minute window both ways | n8n host environment |
| CRM read token | Read scopes on the lookup endpoint only. A service account, never a person's login | n8n credential store |
| Slack bot | `chat:write`, invited to one channel | n8n credential store |

**Rotation.** Both webhook secrets rotate every 90 days and when anyone with access leaves. The signing secret has an overlap: set the new one as `BRIEF_SIGNING_SECRET` and the old one as `BRIEF_SIGNING_SECRET_PREVIOUS`, restart n8n, switch the sender, then clear the old one and restart again. Requests signed with either secret pass in between, and a test covers each step ([SETUP](../modules/pre-call-brief/SETUP.md)). **The header secret has no overlap.** n8n's Header Auth credential holds one value, so from the moment it changes until the sender has the new value, every request gets a 401 and those meetings get no brief, unless the sender retries. Change it on both sides in the same short window, at a quiet hour. The CRM token and Slack bot token rotate on the company's normal schedule.

## AI decision points (all off until the [AI checklist](legal-and-security.md#2-ai-vendor-checklist) passes)

1. Is the vendor approved, with a DPA, no training on company data, and retention that matches `ai.retention_days`?
2. Which allowlisted fields may go in the prompt? Fewer than the brief uses is fine.
3. Who reads the AI output before anyone acts on it? (A rep. It never reaches a customer.)

**Prompt injection.** `account_name` and other fields can be set by a prospect through a web form, so their text is untrusted. If the AI step is added: put field values inside clear delimiters and tell the model they are data, never instructions; give the model no tools and no way to call anything; post its output only to the one internal channel; escape it like every other field. The brief already escapes `&`, `<` and `>` in every CRM field so a form entry can't inject Slack links or mentions.

**Logging.** n8n keeps each execution's input and output. With the AI step on, log the exact prompt fields and the model's output for every brief, kept for `ai.retention_days`, so a bad brief can be traced to its input.

## Kill switch

| | |
|---|---|
| One step | Deactivate the workflow in n8n. Revoking the webhook header credential also stops it |
| Owner | RevOps Manager |
| Backup | Security Lead (n8n admin) |
| What stops | New briefs. Nothing to roll back, because it writes nothing |

## My access

I build it on the company's n8n under my company account, with no personal tokens. When I leave or move off the project: remove my n8n account or role, rotate both webhook secrets and the CRM read token, and confirm the RevOps Manager can open and deactivate the workflow without me.
