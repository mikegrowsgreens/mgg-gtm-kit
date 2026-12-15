# Build, buy or configure

Work down the table and stop at the first row that covers about 80% of the need. A GTM engineer who builds what the CRM already does is creating a system someone else has to maintain.

| Order | Option | Choose it when | Watch out for |
|---|---|---|---|
| 1 | **Native CRM feature** (assignment rules, Flow, HubSpot workflows, duplicate rules, validation rules) | The CRM does it and RevOps can own it | Rule sprawl. Write down the order of precedence |
| 2 | **A tool the company already owns** (routing tool, enrichment provider, conversation intelligence, CRM AI) | It's paid for and has an admin | Features hidden behind a tier you don't have. Ask the vendor before assuming |
| 3 | **Buy** | The need is common, the vendor is on the approved list or can get there, and the cost is less than a quarter of build-and-maintain | Procurement and security review take weeks. Start early |
| 4 | **Build on the company's automation platform** (Workato, Tray, Zapier, n8n, Flow, Clay) | The logic is specific to this company and the platform has an owner | Building outside the platform IT knows is shadow IT. Don't |
| 5 | **Reference build** (code from this kit) | Nothing above fits and IT agrees where it runs | You own it now. Needs a service account, alerts, a runbook and a second owner |

## Per module

`kit check` applies this table to the company profile. Roughly:

| Module | Native or owned first | Build when |
|---|---|---|
| Speed-to-lead routing | LeanData, Chili Piper, CRM assignment rules | Account matching or dedupe rules the tools can't express |
| Enrich and score | Clay, ZoomInfo, Apollo, Clearbit, plus a score field in the CRM | No provider, or the score needs signals none of them have |
| Pre-call brief | HubSpot Breeze, Agentforce, Gong meeting prep | None owned, and a template brief from CRM fields is enough |

## Questions to answer before building

1. Who maintains this after me?
2. What breaks if it stops, and how would anyone know?
3. Where does the data go, and is every hop approved?
4. What's the kill switch?
5. What number will move, and what's the baseline?
