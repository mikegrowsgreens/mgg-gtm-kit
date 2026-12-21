# Clean room

This kit has to be provably mine, made before any employer, and free of anything that belongs to one. These are the rules it's built under.

## What's in it

- Writing and code I made on my own time, on my own devices, in 2026, before starting at any company that might use it.
- Two reference repos, both mine and MIT licensed, linked by commit rather than copied:
  - [lead-routing-crm-sync @ `a856249`](https://github.com/mikegrowsgreens/lead-routing-crm-sync/tree/a8562496a9c84c5eab53a810b0d238f73a4ebb32)
  - [gtm-enrichment-demo @ `5a5a6e8`](https://github.com/mikegrowsgreens/gtm-enrichment-demo/tree/5a5a6e8340094688739bbb22e26581113c8b769b)
- General practice that any GTM engineer would recognise: routing, enrichment, scoring, measuring a pilot.

## What's not in it

- **No code, documents, data, prompts, templates or configs from any past employer**, and nothing written while working for one. Nothing was copied, adapted or paraphrased from that material.
- **No customer, prospect, account, rep or deal data** from anywhere. All sample data is synthetic and every sample domain ends in `.example`.
- **No names of past or future employers** in the content. The guard enforces this with a hashed blocklist, so the names don't appear even in the guard.
- **No secrets, real IDs, personal emails or phone numbers.**
- **No proprietary products of mine.** Paid MGG products are separate and not part of this kit.
- **No filled company profiles.** Only the blank template and a synthetic demo. A real company's answers go in a private repo that company owns.

## How it's enforced

- [`scripts/guard.py`](scripts/guard.py) runs in CI and fails on secrets, Google file IDs, non-example emails (plain or spelled out), phone numbers, blocked names (including lookalike spellings), files it can't read, and any `company/` folder other than `_template` and `demo`.
- gitleaks runs in CI on every push.
- Git history is the record of when each piece was written.

## At a new job

See [legal and security, part 1](playbook/legal-and-security.md#1-prior-inventions): list this repo with its commit and date in the offer's prior-inventions exhibit, get written consent before using it, freeze the public repo before the start date, and build company work in company systems from the specs.
