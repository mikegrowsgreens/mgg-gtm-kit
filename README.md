<img src="assets/header.png" alt="mikegrowsgreens GTM kit: a week-1 audit, one measured pilot, and specs any automation tool can run" width="100%">

# mikegrowsgreens GTM kit

The method I bring to a new company as a GTM engineer, written down so I can run it in week 1 on whatever stack the company already has.

At a company with a thousand people, nobody needs a new engineer's favourite templates. They need someone who learns how pipeline is made there, measures before changing anything, configures what they already pay for, and builds only the gap. So this kit is mostly a method and tool-agnostic specs. Working code is included where I already have it, as reference builds.

Free and MIT licensed. Paid MGG products are separate and not part of this kit.

## How to use it at a new company

1. **Week 1.** Run the [week-1 systems audit](playbook/week-1-systems-audit.md). Copy [`company/_template/profile.yaml`](company/_template/profile.yaml) into a **private** repo the company owns and answer it.
2. **Check the profile.**
   ```bash
   pip install -e .
   kit check path/to/profile.yaml
   ```
   It lists every unanswered question, then says per module whether to configure a tool the company already owns or build on its automation platform.
3. **Baseline, weeks 2 to 4.** Use the [metric queries](playbook/metrics/) and `kit metrics speed-to-lead export.csv`. Change nothing yet.
4. **One pilot, days 31 to 60.** Pick one module, write it up for [RevOps and IT](playbook/talking-to-revops-it.md), clear [legal and security](playbook/legal-and-security.md), roll out to one team, and score it on the [pilot scorecard](playbook/pilot-scorecard.md). Kill it at day 30 if the number hasn't moved.
5. **Days 61 to 90.** One system working, with an owner who isn't me and a runbook. See [first 90 days](playbook/first-90-days.md).

Here is `kit check` on the synthetic demo profile (Salesforce, Workato, Gong):

```
MODULES
  speed-to-lead-routing  build    Build on Workato from the SPEC (the company already owns it).
                                  ref: github.com/mikegrowsgreens/lead-routing-crm-sync
  enrich-and-score       build    Build on Workato from the SPEC (the company already owns it).
                                  ref: github.com/mikegrowsgreens/gtm-enrichment-demo
  pre-call-brief         native   Use Gong meeting prep.
                                  AI summary: off until the legal-and-security AI checklist passes. ...
```

## What's in it, and how far each piece has been tested

Everything here is **tested on synthetic data** only. The Salesforce metric queries and the Salesforce routing writer have also run against a Salesforce Developer Edition org loaded with that kind of data. Nothing has run inside a real company's stack yet.

| Piece | Status | What that means |
|---|---|---|
| [Playbook](playbook/) (6 docs + metric queries) | Written | First 90 days, week-1 audit, build/buy/configure, pilot scorecard, talking to RevOps and IT, legal and security |
| [Metric queries](playbook/metrics/) | SOQL run on a dev org | The SOQL ran against a Developer Edition org with synthetic leads, tasks, meetings and conversions on 2026-12-21, and the counts and speed-to-lead numbers matched the known answers after fixes. HubSpot bodies are syntax-checked only |
| [`kit check`](kit/check.py) | Built, tested | Validates a profile, lists TODOs, warns on answers that contradict each other, recommends native vs build. Python, pytest |
| [`kit metrics`](kit/metrics.py) | Built, tested | Median minutes to first human touch and % under 5 minutes from an export |
| [Speed-to-lead routing](modules/speed-to-lead-routing/SPEC.md) | Spec + reference | Reference: [lead-routing-crm-sync](https://github.com/mikegrowsgreens/lead-routing-crm-sync/tree/a8562496a9c84c5eab53a810b0d238f73a4ebb32), tested against mocked HubSpot and Salesforce responses. The Salesforce writer also ran against a Developer Edition org on 2026-12-21; its client credentials login didn't, because no Connected App was made |
| [Enrich and score](modules/enrich-and-score/SPEC.md) | Spec + reference + Clay recipe | Reference: [gtm-enrichment-demo](https://github.com/mikegrowsgreens/gtm-enrichment-demo/tree/5a5a6e8340094688739bbb22e26581113c8b769b). The [Clay recipe](modules/enrich-and-score/clay-recipe.md) is a written spec, not built in Clay yet |
| [Pre-call brief](modules/pre-call-brief/SPEC.md) | Spec + small n8n reference | Read-only, posts to one internal Slack channel, never contacts a prospect. Constant-time signature check with a replay window, dedupe on meeting, no-match note, Slack escaping. Passed n8n's validator and safety tests; its Code nodes run in the tests. Never deployed |
| [Guard](scripts/guard.py) | Built, tested | Blocks secrets, real IDs, personal contact details (including bare and international phone numbers and spelled-out emails), employer names (including accented and lookalike spellings), files it can't read, and filled company profiles |
| [Backlog](backlog.md) | Not built | Follow-up drafts, account signals brief, alerts, `kit render` |

Every module spec has the same shape: problem, native-first options, trigger, inputs and outputs as [JSON Schema](modules/speed-to-lead-routing/schema.json), steps, failure handling, and how it's measured. A Workato, Tray, Zapier, Salesforce Flow, Clay or n8n builder should be able to implement it without the reference code.

## Rules it follows

- Runs on the company's tools. No laptop cron jobs, no personal tokens.
- Configure or buy before building.
- Nothing sends to a customer without a person approving it.
- Nothing comes from a past employer. See [CLEAN_ROOM.md](CLEAN_ROOM.md).
- Filled company profiles never live in this repo. The guard fails the build if a `company/` folder other than `_template` or `demo` appears.

## Development

```bash
python3 -m venv .venv && .venv/bin/pip install -e ".[dev]"
.venv/bin/pytest -q
.venv/bin/ruff check .
.venv/bin/python scripts/guard.py
gitleaks dir . --redact
```

CI runs all four on every push. The test suite has 103 tests; the pre-call brief ones run its Code nodes under Node.js and skip if `node` isn't installed.

## Who made it

I'm Mike Paulus. I carried a quota for six years before moving into GTM engineering, and I build revenue systems at [mikegrowsgreens.com](https://mikegrowsgreens.com). I built this with Claude Code: I design, direct, review and test.

MIT license.
