# Week-1 systems audit

A checklist, not a project. Most of it is reading and asking. Write the answers in the company's private repo next to the profile, never here.

## 1. Field inventory

For Lead, Contact, Account and Opportunity (or HubSpot Contact, Company, Deal):

- [ ] Which fields are required, and which are actually filled? Export a sample and count blanks per field.
- [ ] Which fields drive routing, scoring, reporting or comp? Those are the ones you can't break.
- [ ] Picklist values in use vs defined. Dead values are a sign of old process.
- [ ] Who can edit each critical field? (field-level security / property permissions)
- [ ] Is there a unique key for dedupe (normalised email, domain)? If not, write that down first.

## 2. Routing rules

- [ ] Every way a lead gets an owner: assignment rules, a routing tool, round robin, manual, an integration user.
- [ ] Order of precedence when two rules disagree.
- [ ] What happens to a lead from a known account? From free mail? From a rep who left?
- [ ] Is there a queue nobody watches? Count what's sitting in it and how old it is.
- [ ] Territory and segment definitions, and where they live (CRM, spreadsheet, someone's head).

## 3. Existing automations

- [ ] Workflows, Flows, process builders, Zaps, recipes, scripts, scheduled jobs. Name, trigger, what it writes, owner, last change.
- [ ] Which ones write to the same fields? (that's where loops and overwrites come from)
- [ ] Which ones send anything externally: emails, sequences, webhooks?
- [ ] Which run as a named person instead of an integration user?

## 4. Owners and approvers

- [ ] Who owns the CRM config? Who approves changes? Is there a change window?
- [ ] Who owns data quality? Who owns the enrichment budget?
- [ ] Who approves a new AI or data vendor? How long does that usually take?

## 5. Data quality

- [ ] Duplicate rate on leads/contacts (same normalised email).
- [ ] Accounts with no domain, or two accounts with the same domain.
- [ ] Leads with no owner, or owned by an inactive user.
- [ ] Opportunities with no primary contact or no source.
- [ ] Stale records: no activity in 12 months but still marked open.

## 6. Deliverability (read only, change nothing)

- [ ] Sending domains and who manages them. SPF, DKIM and DMARC present and passing?
- [ ] Is outbound sent from the primary domain or a separate one?
- [ ] Bounce and spam-complaint rates from the sequencing tool's own reports.
- [ ] Any automation that sends without a person approving it. Flag it; don't touch it.

## Output

One page: what exists, what's broken, who owns what, and the three problems worth a quarter. That page plus the filled profile is the input to the pilot choice.
