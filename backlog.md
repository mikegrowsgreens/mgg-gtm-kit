# Backlog

Drafts for later modules and fixes. Nothing here is built.

## Modules

- **Follow-up drafts (rep approves).** After a held meeting, draft a follow-up from the call notes and CRM fields into the rep's drafts folder or a Slack thread. Never sends. The rep edits and sends. Needs the AI checklist.
- **Account signals brief.** Weekly per-rep digest of changes on their accounts: new hires in target roles, funding, product usage changes, open support issues. Internal channel only.
- **Alerts.** Lead sat in `review` over N hours; owner inactive with open leads; enrichment cost over budget; routing run failed.
- **`kit render`.** Turn a filled profile into a pre-filled one-page proposal and pilot scorecard. Deferred until it has been used on a real stack.

## Pre-call brief fixes

- "No CRM match" branch with a short note instead of a brief full of blanks.
- Dedupe on `meeting_id`.
- Constant-time signature compare in a Code node.
- Optional AI summary node, gated by the profile's AI section.
- Teams variant.
- Escape `&`, `<`, `>` in CRM fields before posting to Slack.

## Guard

- Phone numbers without separators and international formats.
- Obfuscated emails (`name at domain dot com`) and non-ASCII spellings of blocked names.

## Verification still to do

- Run the SOQL recipes and the routing reference against a free Salesforce Developer org.
- Build the Clay recipe in a real workspace and note what changed.
