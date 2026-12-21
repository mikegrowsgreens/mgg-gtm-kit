# Legal and security

Not legal advice. Talk to an employment attorney about part 1 before signing an offer.

## 1. Prior inventions

This kit is mine, made before any employer. To keep it that way, and to be able to use it at work:

- [ ] **At the offer:** most offers include a proprietary information and inventions agreement (PIIA) with a "prior inventions" exhibit. List this repo there: URL, the commit hash and the date of the last commit before your start date.
- [ ] **Get written consent** from your manager (and legal, if they ask) before using any of it at work. An email reply is enough to point back to.
- [ ] **Freeze the public repo** before your start date. No commits to it on work time or work devices.
- [ ] Anything you build at work belongs to the company. Build it in the company's systems, from the SPECs, not by copying code across.
- [ ] Use your own devices and your own time for anything you add to this kit.

## 2. AI vendor checklist

Before any CRM data goes to an AI model, every box must be checked. These map to the `ai:` section of the profile, and `kit check` keeps the AI step off until they're answered.

- [ ] **Approved vendor.** On the company's approved list, or approved by the person in `approvers.ai_vendor`.
- [ ] **DPA signed** with the vendor.
- [ ] **Subprocessors** reviewed. Where the data is processed, and by whom.
- [ ] **Field allowlist.** The exact fields the AI step may see. Nothing else goes in the prompt. No free-text notes unless the allowlist names them.
- [ ] **No training** on your data, in the contract, not just the marketing page.
- [ ] **Retention.** How long the vendor keeps prompts and outputs. Matches `ai.retention_days`.
- [ ] **SOC 2 Type II** report (or ISO 27001) reviewed by security.
- [ ] **Output stays internal.** AI output goes to a rep, never straight to a customer.

## 3. Data flow and kill switch

For every module that goes live, write this down and get it signed off:

```
Source system   -> fields read      -> where processed    -> fields written  -> destination
CRM (Lead)      -> email, company   -> automation tool    -> owner, score    -> CRM (Lead)
```

- **Service accounts, not people.** Integrations run as an integration user with the smallest permission set that works.
- **Secrets in the platform's credential store**, never in code, docs or chat.
- **Kill switch.** One step to stop it (deactivate the recipe, turn off the Flow, disable the credential). Name who can do it.
- **Audit trail.** Every write logged with when, what and why.
- **Nothing sends externally without a person approving it.** Briefs go to internal channels. Drafts wait for a rep.

Filled-in examples: the IT review packets for the [pre-call brief](it-review-packet-pre-call-brief.md) (reads the CRM, posts to Slack) and the [routing writer](it-review-packet-routing-writer.md) (writes to Salesforce).
