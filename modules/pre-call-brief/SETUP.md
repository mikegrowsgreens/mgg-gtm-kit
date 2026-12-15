# Pre-call brief: n8n reference setup

Files:

- [`n8n/pre-call-brief.workflow.json`](n8n/pre-call-brief.workflow.json): import this into n8n.
- [`n8n/workflow.sdk.js`](n8n/workflow.sdk.js): the same workflow written with the n8n Workflow SDK, which is what was validated.

Status: passed n8n's `validate_workflow` (8 nodes, valid) and the tests in [`tests/test_precall_workflow.py`](../../tests/test_precall_workflow.py). Never deployed. Ships inactive.

## What it does

```
Webhook (header auth)
  -> HMAC signature + 5-minute freshness check
       fail -> 401
       pass -> 202 -> GET account context from CRM -> build brief from allowlisted fields
               -> post to one internal Slack channel
```

There is no node that can email, text or message a prospect. A test fails if one is added.

## Setup at a company

Only after the module is approved (see [talking to RevOps and IT](../../playbook/talking-to-revops-it.md)), on the company's own n8n instance.

1. **Import** the JSON. Leave it inactive.
2. **Credentials** (in n8n's credential store, never in the workflow):
   - `Brief Webhook Header`: Header Auth credential. The sender must send this header.
   - `CRM Read-Only Token`: Header Auth for the CRM read endpoint. Read scopes only.
   - `Slack Bot (chat:write only)`: a Slack app with `chat:write`, invited to one channel.
3. **Environment variables** on the n8n host:
   - `BRIEF_SIGNING_SECRET`: shared with the sender, used for the HMAC. At least 32 characters; the workflow rejects every request if it is shorter or unset.
   - `CRM_READ_BASE_URL`: base URL of a read endpoint that returns account context by email. Usually a small internal API or the automation platform's own lookup. Adjust the URL path to match.
   - `BRIEF_SLACK_CHANNEL_ID`: the internal channel.
   - n8n must allow `$env` in expressions for these (check `N8N_BLOCK_ENV_ACCESS_IN_NODE` on your version).
4. **Sender.** The calendar or scheduling tool sends `POST /webhook/pre-call-brief` with JSON `meeting_id`, `meeting_title`, `contact_email` and headers `x-brief-timestamp` (unix seconds) and `x-brief-signature` = hex HMAC-SHA256 of the four values `timestamp`, `meeting_id`, `contact_email`, `meeting_title` joined with newlines (`\n`).
5. **Test** with a synthetic meeting (`@*.example` email) into a test channel. Then switch the channel.
6. **Activate** for one team.

## Known gaps

- **Check on import:** the Crypto node must write the HMAC to `expected_signature`. If your n8n version writes it to `data`, every request gets a 401; point the If node at that field instead.
- A signed request can be replayed inside the 5-minute window. Dedupe on `meeting_id` before relying on it.
- CRM text goes into Slack unescaped. Escape `&`, `<` and `>` in the Set node if account fields can be set from outside (web forms).
- The signature compare in the If node is a plain string compare, not constant-time. Fine behind header auth and a freshness window; use a Code node with `crypto.timingSafeEqual` if your security team wants it.
- No dedupe on `meeting_id` yet. Add a Data Table or Redis check if the sender retries.
- No "no CRM match" branch yet; an empty CRM response produces a brief with blanks.
- No AI step. Add it only after the AI checklist passes, and only with allowlisted fields.
- Teams: swap the Slack node for a Teams channel message node with the same channel-only rule.

These are on the [backlog](../../backlog.md).
