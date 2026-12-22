# The GTM Engineering Toolkit

<img src="assets/hero.svg" alt="From lead to expansion, six of the tools in the order a deal happens: a lead list scores accounts with a reason, a call list ranks tomorrow's calls, a sales chat answers the buyer and books the right rep, a lead router sets the owner and sends the backstory to Slack, call notes write the summary and CRM updates for the rep to approve, and expansion alerts flag accounts outgrowing their plan." width="100%">

**The sales tools I build, from the lead list to the upgrade, fitted to the CRM a team already has.**

The [site](https://mikegrowsgreens.com/work/mgg-gtm-kit#suite) shows the full set as product screens with made-up data. This repo holds the method (a 90-day playbook and a week-1 audit), `kit check`, the metric queries, and three reference builds: speed-to-lead routing, enrich and score, and a pre-call brief. All of it is tested on synthetic data. Free and MIT licensed.

| You're the | Your 30-second question | Start here |
|---|---|---|
| **Sales leader** | What would he bring, and what does it look like? | [The tools as product screens](https://mikegrowsgreens.com/work/mgg-gtm-kit#suite), then the [sample pilot scorecard](assets/samples/pilot-scorecard-example-co.pdf) |
| **RevOps** | Will this fit our stack, and who owns what? | [The 90 days](#the-90-days), the [sample week-1 audit](assets/samples/week-1-audit-example-co.pdf), [build, buy or configure](playbook/build-buy-configure.md), and [stack notes](playbook/stack-notes.md) on which tools log Tasks as whom |
| **Engineer** | Is the code real and tested? | [Module specs](modules/) and their JSON Schemas, the [dev org run](playbook/metrics/salesforce/DEV-ORG-RUN.md), [tests](tests/), the [routing reference](https://github.com/mikegrowsgreens/lead-routing-crm-sync) |
| **IT / Security** | Where does data go, what about AI, where's the off switch? | IT review packets for the [pre-call brief](playbook/it-review-packet-pre-call-brief.md) and the [routing writer](playbook/it-review-packet-routing-writer.md), then [legal and security](playbook/legal-and-security.md): its [AI vendor checklist](playbook/legal-and-security.md#2-ai-vendor-checklist) and the [kill switch](playbook/legal-and-security.md#3-data-flow-and-kill-switch) every pilot write-up names |

<img src="assets/demo.gif" alt="Demo on a Salesforce dev org with test data: kit check on a profile, test leads routed into Salesforce with no duplicates on a re-run, then kit metrics showing 9.5 minutes, and 4.0 when the integration-user filter is left out." width="100%">

## The 90 days

Measure first, configure before building, run one pilot, and kill it at day 30 if the number doesn't move.

| When | What you get | Kit pieces |
|---|---|---|
| **Week 1** | A map of your systems | [Week-1 audit](playbook/week-1-systems-audit.md) ([sample](samples/week-1-audit-example-co.md)), `kit check` to-do list |
| **Weeks 2 to 4** | One baseline number | [Metric queries](playbook/metrics/), `kit metrics`. Nothing changes yet |
| **Days 31 to 60** | One pilot, with a kill date | [Pilot scorecard](playbook/pilot-scorecard.md) ([sample](samples/pilot-scorecard-example-co.md)), a write-up for [RevOps and IT](playbook/talking-to-revops-it.md) |
| **Days 61 to 90** | One working system, or a written kill | A runbook and an owner who isn't me. Keep, expand or stop. See [first 90 days](playbook/first-90-days.md) |

How to run it:

1. Copy [`company/_template/profile.yaml`](company/_template/profile.yaml) into a **private** repo the company owns and answer it during the [week-1 audit](playbook/week-1-systems-audit.md).
2. Check the profile:
   ```bash
   pip install -e .
   kit check path/to/profile.yaml
   ```
   It lists every unanswered question, then says per module whether to configure a tool the company already owns or build on its automation platform.
   `kit export-decisions -o decisions.json` writes what `kit check` decides for every allowed stack as JSON, with each module's status, SPEC and metric query paths; a test checks it against `kit check` for all of them.
3. Baseline for weeks 2 to 4 with the [metric queries](playbook/metrics/) and `kit metrics speed-to-lead export.csv`.
4. Pick one module, clear [legal and security](playbook/legal-and-security.md), roll out to one team, score it weekly.

Here is `kit check` on the synthetic demo profile (Salesforce, n8n, Gong, Slack):

```
MODULES
  speed-to-lead-routing  build    Build on n8n from the SPEC (the company already owns it).
                                  ref: github.com/mikegrowsgreens/lead-routing-crm-sync
  enrich-and-score       build    Build on n8n from the SPEC (the company already owns it).
                                  ref: github.com/mikegrowsgreens/gtm-enrichment-demo
  pre-call-brief         native   Use Gong meeting prep.
                                  AI summary: off until the legal-and-security AI checklist passes. ...
```

## Proof it runs

On test data with planted answers, the queries returned 9.5 min. Leave out the integration-user filter and the same leads read 4.0.

Sequence emails sent by an integration user get logged like a rep's email, so a first-touch report counts them as a rep reaching out. The team then looks more than twice as fast as it is, and nothing warns you. The [dev org run](playbook/metrics/salesforce/DEV-ORG-RUN.md) shows both numbers. It's a correctness check on a Salesforce Developer Edition org, not anyone's real speed.

- **Speed to lead.** 36 synthetic leads, 30 with a call or email logged by a person. Median 9.5 minutes, 40.0% under 5. A separate recount from a plain export of every Task matched both numbers. A touch is a logged attempt, not a conversation.
- **Reproduce it.** The exports are in the repo with fake IDs. `kit metrics join` and `kit metrics speed-to-lead` give 9.5 and 4.0 from them in about a minute: [steps](playbook/metrics/salesforce/DEV-ORG-RUN.md#reproduce-it-in-60-seconds). A test checks both on every push.
- **Routing.** The [routing reference](https://github.com/mikegrowsgreens/lead-routing-crm-sync) created 103 Leads in the same kind of org. Sending the same 110 rows again created none.
- **Code.** 179 tests. CI runs pytest, ruff, the guard and gitleaks on every push.

## What's in it, and how far each piece has been tested

Everything here is **tested on synthetic data** only. The Salesforce metric queries and the Salesforce routing writer have also run against a Salesforce Developer Edition org loaded with that kind of data. Nothing has run inside a real company's stack yet.

| Piece | Status | What that means |
|---|---|---|
| [Playbook](playbook/) (9 docs + metric queries) | Written | First 90 days, week-1 audit, build/buy/configure, pilot scorecard, talking to RevOps and IT, legal and security, IT review packets for the pre-call brief and the routing writer, stack notes |
| [Metric queries](playbook/metrics/) | SOQL run on a dev org | The SOQL ran against a Developer Edition org with synthetic leads, tasks, meetings and conversions on 2026-12-21, and the counts and speed-to-lead numbers matched the known answers after fixes. HubSpot bodies are syntax-checked only |
| [`kit check`](kit/check.py) | Built, tested | Validates a profile, lists TODOs, warns on answers that contradict each other, recommends native vs build. Python, pytest |
| [`kit metrics`](kit/metrics.py) | Built, tested | Median minutes to first human touch and % under 5 minutes from an export |
| [Speed-to-lead routing](modules/speed-to-lead-routing/SPEC.md) | Spec + reference | Reference: [lead-routing-crm-sync](https://github.com/mikegrowsgreens/lead-routing-crm-sync/tree/a8562496a9c84c5eab53a810b0d238f73a4ebb32), tested against mocked HubSpot and Salesforce responses. The Salesforce writer also ran against a Developer Edition org on 2026-12-21; its client credentials login didn't, because no Connected App was made |
| [Enrich and score](modules/enrich-and-score/SPEC.md) | Spec + reference + Clay recipe | Reference: [gtm-enrichment-demo](https://github.com/mikegrowsgreens/gtm-enrichment-demo/tree/5a5a6e8340094688739bbb22e26581113c8b769b). The [Clay recipe](modules/enrich-and-score/clay-recipe.md) is a written spec, not built in Clay yet |
| [Pre-call brief](modules/pre-call-brief/SPEC.md) | Spec + small n8n reference | Read-only, posts to one internal Slack channel, never contacts a prospect. Constant-time signature check with a replay window, dedupe on meeting, no-match note, Slack escaping. Passed n8n's validator and safety tests; its Code nodes run in the tests. Never deployed |
| [Guard](scripts/guard.py) | Built, tested | Blocks secrets, real IDs, personal contact details (including bare and international phone numbers and spelled-out emails), employer names (including accented and lookalike spellings), files it can't read, and filled company profiles |
| [Samples](samples/) | Synthetic | A week-1 audit and a filled pilot scorecard for a made-up company. The scorecard's pilot column is invented to show the format |
| [Next to build](backlog.md) | Not built | The site shows these as product screens with made-up data. Not built here yet: follow-up drafts, account signals brief, alerts, `kit render` |

Every module spec has the same shape: problem, native-first options, trigger, inputs and outputs as [JSON Schema](modules/speed-to-lead-routing/schema.json), steps, failure handling, and how it's measured. An n8n, Clay, Salesforce Flow, Tray or Zapier builder should be able to implement it without the reference code.

## What broke

Running on a real Salesforce org found what the mocks hadn't:

- **Converted leads lost their history.** Salesforce moves a converted lead's tasks and meetings to the new Contact, so the first queries undercounted touches and meetings. I added `02b`, `03b` and `04b` to follow them.
- **The CSV export dropped numbers.** `sf` exported aliased aggregate columns as blanks. The aliases are gone.
- **The held-meetings query used a placeholder field.** It's standard fields only now, which makes it an upper bound: Salesforce has no standard no-show field.
- **The routing reference never logged in the production way.** Its client credentials login didn't run, because no Connected App was made in the org.

Still untested: anything inside a real company's stack, the HubSpot query bodies beyond syntax, the Clay recipe, and a deployed pre-call brief.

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

CI runs all four on every push. The test suite has 179 tests; the pre-call brief ones run its Code nodes under Node.js and skip if `node` isn't installed.

## Who made it

I'm Mike Paulus. I carried a quota for six years before moving into GTM engineering, so I know what a lead that waits costs the rep who gets it late. Now I build the fix, at [mikegrowsgreens.com](https://mikegrowsgreens.com/work/mgg-gtm-kit). I built this kit with Claude Code: I design, direct, review and test.

MIT license.
