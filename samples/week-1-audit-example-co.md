**SAMPLE: synthetic data.** Example Co (example.com) does not exist. Counts marked *test data* come from the [dev org run](../playbook/metrics/salesforce/DEV-ORG-RUN.md). Every other count is made up to show the format.

# Week-1 systems audit: Example Co

Prepared at the end of week 1 from the [week-1 audit checklist](../playbook/week-1-systems-audit.md). Stack: Salesforce, Workato, Salesforce Flow, Gong, Slack. No routing tool, no enrichment tool.

## How a web lead gets an owner today

Form fill → Workato recipe creates the Lead → assignment rules → **no match for 2 of 5 territories** → "Web Leads: Unassigned" queue → an SDR picks it up when they look. Nobody owns the queue. Nobody measures how long a lead waits in it.

## What's broken

| Finding | Evidence | Owner |
|---|---|---|
| Unassigned web queue nobody watches | 41 leads, oldest 9 days | RevOps Manager |
| Sequence emails log as Tasks from the integration user, so a first-touch report counts them as human | Counting them turns a 9.5 min median into 4.0 (*test data*) | Sales Ops Analyst |
| No dedupe key on Lead | 7% of leads share a normalised email | Sales Ops Analyst |
| A Workato recipe and a Flow both write Lead Status | Status flips twice on 1 in 5 new leads | RevOps Manager |
| Sequences send from the primary domain | DMARC policy is `p=none`. Flagged, not touched | IT |

## Who owns what

| Area | Owner and approver |
|---|---|
| Salesforce config, Workato recipes | RevOps Manager. Changes go in on Tuesdays |
| Data quality | Sales Ops Analyst, approved by the RevOps Manager |
| New AI or data vendors | Security Lead |
| Which problem the pilot attacks | VP Sales |

**`kit check` on the profile:** build routing and enrichment on Workato (already owned, no routing or enrichment tool). Configure Gong meeting prep for the pre-call brief, with its AI summary off until the AI checklist passes.

## Three problems worth a quarter

1. **Speed to lead on web leads.** Unmeasured today, and the unassigned queue is the likely cause. Pilot candidate.
2. **Duplicate leads.** No dedupe key, so routing and reporting both count some people twice.
3. **Status overwrites.** Two automations fight over one field.

## Next

Weeks 2 to 4: baseline only, change nothing. Export queries `01`, `02` and `02b` with the integration profile filled in, then run `kit metrics speed-to-lead`. Agree the pilot with the VP Sales by day 30.
