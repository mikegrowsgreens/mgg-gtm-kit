# Pre-call brief: n8n reference setup

Files:

- [`n8n/pre-call-brief.workflow.json`](n8n/pre-call-brief.workflow.json): import this into n8n.
- [`n8n/workflow.sdk.js`](n8n/workflow.sdk.js): the same workflow written with the n8n Workflow SDK, which is what was validated.

Status: passed n8n's `validate_workflow` (12 nodes, valid) and the tests in [`tests/test_precall_workflow.py`](../../tests/test_precall_workflow.py), which also run both Code nodes under Node.js against signed, tampered, stale and future requests. Never deployed. Ships inactive.

## What it does

```
Webhook (header auth, raw body kept)
  -> Code: HMAC of `${timestamp}.${rawBody}`, constant-time compare, +/- 5-minute window
       fail -> 401
       pass -> 202 -> drop meeting_ids already seen -> GET account context from CRM
               -> Code: keep allowlisted fields, escape & < >
               -> CRM match?  yes -> brief   no -> short "no CRM record" note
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
   - `BRIEF_SIGNING_SECRET_PREVIOUS` (optional, only while rotating): the old secret, still accepted while it's set. Also at least 32 characters, or every request is refused. To rotate: set the new value as `BRIEF_SIGNING_SECRET` and the old one here, restart n8n, switch the sender to the new secret, then clear this one and restart again.
   - `CRM_READ_BASE_URL`: base URL of a read endpoint that returns account context by email. Usually a small internal API or the automation platform's own lookup. Adjust the URL path to match.
   - `BRIEF_SLACK_CHANNEL_ID`: the internal channel.
   - n8n must allow `$env` in expressions and Code nodes for these (check `N8N_BLOCK_ENV_ACCESS_IN_NODE` on your version).
   - `NODE_FUNCTION_ALLOW_BUILTIN=crypto` so the signature Code node can load `crypto`. Without it every request gets a 401.
4. **Sender.** The calendar or scheduling tool sends `POST /webhook/pre-call-brief` with JSON `meeting_id`, `meeting_title`, `contact_email` and headers `x-brief-timestamp` (unix seconds) and `x-brief-signature` = lowercase hex HMAC-SHA256 of `` `${timestamp}.${rawBody}` ``, where `rawBody` is the exact bytes sent. Sign after serialising and send those same bytes.
5. **CRM read endpoint.** Return the account as JSON, or `{}` / `[]` when there's no match (the HTTP node is set to always output, so an empty answer becomes the no-match note). Errors and timeouts stop the run.
6. **Test** with a synthetic meeting (`@*.example` email) into a test channel. Then switch the channel.
7. **Activate** for one team.

## Known gaps

- **Dedupe history** lives in n8n (the Remove Duplicates node keeps the last 10,000 `meeting_id`s for this node). A rescheduled meeting with the same id won't get a second brief; have the sender put the start time in the id if that matters.
- **CRM credential:** n8n's validator suggests a templated custom-auth credential instead of plain header auth for the CRM read. Either works; match whatever your CRM read endpoint expects.
- No AI step. Add it only after the AI checklist passes, and only with allowlisted fields.
- Teams: swap the Slack node for a Teams channel message node with the same channel-only rule.

These are on the [backlog](../../backlog.md).
