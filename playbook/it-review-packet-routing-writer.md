# IT review packet: routing writer (Salesforce)

One page for the IT or security reviewer, for the only reference build in the kit that writes to a CRM: the Salesforce writer in [lead-routing-crm-sync @ `a856249`](https://github.com/mikegrowsgreens/lead-routing-crm-sync/tree/a8562496a9c84c5eab53a810b0d238f73a4ebb32) (`crm/salesforce.py` and `run.py`). Everything below is read from that code and its README. Roles come from the [demo profile](../company/demo/profile.yaml).

## What it does

A batch job routes new leads in Postgres (dedupe, account match, score, owner choice), then writes the result to Salesforce over REST. It upserts Leads and updates the routing fields on Contacts that already have the same email. It never deletes, converts or emails anything.

**It does not change record ownership.** The chosen rep goes into a custom text field, `Lead_Owner__c`. The standard `OwnerId` is never sent. Setting it needs a rep-to-User map that isn't built.

## How it logs in, and what has actually run

OAuth 2.0 client credentials against the company's My Domain: a Connected App with the `api` scope, **Enable Client Credentials Flow** on, and **Run As** set to an integration user. Three secrets from the environment: `SF_DOMAIN`, `SF_CLIENT_ID`, `SF_CLIENT_SECRET`. Https only. An expired token is refreshed once; a second 401 stops the run.

**That login has not run live.** The 2026-12-21 Developer Edition test used a session from the Salesforce CLI (`sf`), because no Connected App was made. The writes, refusals and re-run below did run live; the auth path, token refresh and 502/503 retries are covered only by contract tests against a fake org.

## Minimum permissions for the integration user

- **API Enabled**, and nothing outside Lead and Contact.
- **Lead:** Read, Create, Edit. Edit on `Email`, `FirstName`, `LastName`, `Company`.
- **Contact:** Read, Edit. It queries Contacts by email and updates four fields.
- **Field-level edit** on the routing fields. The dev org's permission set `GTM_Kit_Routing_Fields` grants exactly this, and only this: read and edit on `Lead_Key__c`, `Lead_Owner__c`, `Lead_Queue__c`, `Lead_Score__c`, `Lead_Why__c` on Lead, and the last four on Contact. It has no object permissions and API Enabled is off, so on its own it isn't enough: the object access and API permission above go on the integration user's profile or a second permission set.
- No Delete, View All or Modify All.

## Fields written

| Object | Fields | When |
|---|---|---|
| Lead | `Lead_Key__c` (the key), `Email`, `FirstName`, `LastName`, `Company`, `Lead_Owner__c`, `Lead_Queue__c`, `Lead_Score__c`, `Lead_Why__c` | New or changed routing for a person with no Contact |
| Contact | `Lead_Owner__c`, `Lead_Queue__c`, `Lead_Score__c`, `Lead_Why__c` | Exactly one Contact has the email. Name and Account are never touched |

The field lists are hard-coded (`LEAD_FIELDS`, `CONTACT_FIELDS`). Nothing else is sent. Blank `LastName` or `Company` go in as `[not provided]` because a Lead won't save without them.

## Idempotency and refusals

- **Key:** `Lead_Key__c`, an External ID (unique, case-insensitive) holding the normalised email. Upserting twice updates the same Lead. On the dev org, re-sending all 110 rows created nothing.
- **Only changes are sent.** Postgres keeps a hash of each lead's last confirmed payload (`crm_sync`); unchanged leads are skipped.
- **One run at a time:** a Postgres advisory lock held through the Salesforce write.
- **Per-record refusals:** `allOrNone: false`, so a validation or duplicate rule refuses one record, not the batch of 200. Each refusal reason (for example `DUPLICATES_DETECTED`) goes to `audit_log` and the row retries next run. Two Contacts with the same email: the row fails and a person decides.
- **Assignment rules:** every request sends `Sforce-Auto-Assign: FALSE`. Not observed doing anything on the dev org: its active Lead rule didn't fire through any API path tried, with or without the header ([what was checked](metrics/salesforce/DEV-ORG-RUN.md#assignment-rules-on-this-org)).
- **Existing Leads without `Lead_Key__c`** aren't matched. Backfill the key with the lowercased email before the first real run, or a second Lead is possible.

## Kill switch

| | |
|---|---|
| Stop the next run | Disable the job's schedule on the host |
| Stop it for good, even if someone runs it by hand | Revoke the Connected App's consumer secret, or deactivate the integration user |
| Owner | RevOps Manager |
| Backup | Security Lead (Salesforce admin) |

## What stays after it's switched off, and how to undo it

Values already written stay in Salesforce. Switching it off writes nothing back.

- **Find them.** A Leads report and a Contacts report filtered on `Lead_Why__c` not blank (every write sets it). Leads it created also have `Lead_Key__c` set and were created by the integration user.
- **Revert the routing fields.** Export those records' Ids with Data Loader, blank the four routing fields, update. Record owners don't need reverting, because `OwnerId` was never written.
- **Leads it created** are real records reps may have worked. Delete them only with RevOps sign-off, after checking for activity.
- **Values it overwrote** on records that existed before it ran come back from the backup below. `audit_log` keeps what was written, not what was there before, so without the backup they're gone.

## Before the first real run: back up what it can overwrite

The writer can change two kinds of record that already exist: Contacts with a matching email (four routing fields) and Leads whose `Lead_Key__c` matches (the four routing fields plus `Email`, `FirstName`, `LastName`, `Company`). Export both the day of the first run, and again before any re-run after a long pause. Both queries ran on the dev org.

```sql
SELECT Id, Email, Lead_Owner__c, Lead_Queue__c, Lead_Score__c, Lead_Why__c
FROM Contact
WHERE Email != null
```

```sql
SELECT Id, Lead_Key__c, Email, FirstName, LastName, Company,
       Lead_Owner__c, Lead_Queue__c, Lead_Score__c, Lead_Why__c
FROM Lead
WHERE Lead_Key__c != null AND IsConverted = false
```

**Export, with Data Loader:** Export, log in as an admin (not the integration user), pick Contact, paste the first query, save as `contact-backup-YYYY-MM-DD.csv`. Repeat for Lead with the second query. Or `sf data query --file <file> --result-format csv > contact-backup.csv`. Keep both files where only Salesforce admins can read them: they hold names and emails. Delete them when the pilot ends.

**Restore, with Data Loader:**

1. Find what the writer touched: the `Lead_Why__c` not blank reports above. Export their Ids.
2. Cut the backup down to those Ids. Records the writer never touched don't need restoring, and overwriting them would undo reps' own edits.
3. For each remaining record, compare its current values with the backup. A rep may have changed a field since. Keep those rows out, or decide with RevOps.
4. Data Loader, Settings, turn on **Insert null values**. Without it, a blank cell in the backup is skipped and the writer's value stays.
5. Update, pick the object, choose the cut-down backup, map `Id` and the fields to restore. Don't map `Lead_Key__c` unless it was blank before the run.
6. Check the success and error files Data Loader writes. Run the `Lead_Why__c` report again: restored records should show their old value or blank.

Leads the writer created aren't in the backup. They're covered above.

## My access

I build and run it under a company account on the company's host. No personal tokens and no credentials on my laptop. When I leave or move off it: remove my access to the host and to the Connected App, rotate the consumer secret, and confirm the RevOps Manager can disable the schedule without me.
