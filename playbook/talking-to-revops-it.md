# Talking to RevOps and IT

The fastest way to lose trust in a new job is to show up with an integration nobody approved. RevOps owns the CRM. IT and security own where data goes. Ask first, in writing, in their format if they have one.

## Before proposing anything

- Read the change process: is there a ticket queue, a change window, a sandbox?
- Find out what's already in flight. Your idea may be on their roadmap.
- Use their tools. If the company runs on Workato, don't propose n8n.

## The one-page proposal

```
Problem        What breaks today, with a number from the baseline.
Change         What I want to configure or build. Native or owned tool first; say why not, if not.
Data flow      Each system the data touches, which fields, read or write.
Access         Service account or integration user, with the smallest permissions that work.
Owner          Who runs it after launch. Not only me.
Kill switch    How to turn it off in one step, and who can.
Rollout        One team, dates, what happens to in-flight records.
Measure        Baseline, target, kill date.
Risk           What could go wrong, and what we'd see if it did.
```

## Phrases that help

- "Can you show me how you'd do this natively? I'd rather configure than build."
- "I'll run it in your sandbox first and send you the diff."
- "Nothing sends externally. It reads these fields and writes these two."
- "Here's the off switch, and you hold it."

## Things that look like shadow IT, even when they aren't meant to

- Personal API tokens in an automation.
- A spreadsheet that became the source of truth for territories.
- An integration running as your own user.
- Any tool your company hasn't signed a DPA with touching customer data.
- Code on your laptop on a schedule.
