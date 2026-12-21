# Speed-to-lead routing: reference build setup

Reference: [mikegrowsgreens/lead-routing-crm-sync @ `a856249`](https://github.com/mikegrowsgreens/lead-routing-crm-sync/tree/a8562496a9c84c5eab53a810b0d238f73a4ebb32) (MIT).

Pinned to a commit so this page and the code it describes don't drift. Check out that commit, or read the repo's own README at that commit, which is the source of truth for details.

## Try it on synthetic data (no keys)

You need Docker.

```bash
git clone https://github.com/mikegrowsgreens/lead-routing-crm-sync
cd lead-routing-crm-sync
git checkout a8562496a9c84c5eab53a810b0d238f73a4ebb32
docker compose run --rm app
```

It dedupes, matches, scores and routes 122 made-up leads and prints what it *would* write. Run it again: nothing new would be written. All the sample domains end in `.example`.

## Before pointing it at a real CRM

Do these at the company, in the company's systems, with RevOps and IT. See [talking to RevOps and IT](../../playbook/talking-to-revops-it.md).

1. **Agree where it runs.** A company-owned host or container platform, not a laptop.
2. **Integration user** with a permission set that can read and edit Lead and Contact plus the routing fields. Nothing else.
3. **Credentials in the company's secret store.** The repo reads them from environment variables.
4. **Sandbox first.** Run against a sandbox or dev org and send the diff to RevOps.

### HubSpot

Create four contact properties: `lead_owner`, `lead_queue`, `lead_score`, `lead_why`. Run with `--crm hubspot` and a private app token. Upserts by email.

### Salesforce

- Add `Lead_Key__c` on Lead (Text, External ID, Unique) holding the normalised email, plus `Lead_Owner__c`, `Lead_Queue__c`, `Lead_Score__c` and `Lead_Why__c` on Lead and Contact.
- Connected App with the client credentials flow and the `api` scope, run as the integration user.
- Set `CRM=salesforce`, `SF_DOMAIN` (My Domain URL), `SF_CLIENT_ID`, `SF_CLIENT_SECRET`.
- **Backfill `Lead_Key__c`** on existing Leads before the first real run, or duplicates are possible.
- Existing Contacts with the same email get routing fields updated instead of a new Lead.
- It sends `Sforce-Auto-Assign: FALSE` so assignment rules don't re-route what it routed.

## Known gaps (from the reference README)

- Writes the routing decision to custom fields; it doesn't set the real `OwnerId` yet. That needs a rep-to-user map.
- Exact name matching only, on purpose. A wrong match is worse than a review.
- Round robin doesn't know about capacity or time off.
- No Bulk API. Fine for hundreds of rows per run, not tens of thousands.
- The n8n version is HubSpot only.
- Scoring weights are made up, like the data.

Status: tested on synthetic data and mocked CRM responses. The Salesforce writer also ran against a Developer Edition org on 2026-12-21 (creates, Contact match, rule refusals, idempotent re-run; see the reference README). Its client credentials login and the HubSpot writer have not run against a live account.
