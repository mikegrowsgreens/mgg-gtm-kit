# Enrich and score: reference build setup

Reference: [mikegrowsgreens/gtm-enrichment-demo @ `5a5a6e8`](https://github.com/mikegrowsgreens/gtm-enrichment-demo/tree/5a5a6e8340094688739bbb22e26581113c8b769b) (MIT). This is the single source for the enrichment code; other repos link here instead of carrying a copy.

## Try it (no keys, nothing to install)

```bash
git clone https://github.com/mikegrowsgreens/gtm-enrichment-demo
cd gtm-enrichment-demo
git checkout 5a5a6e8340094688739bbb22e26581113c8b769b
python3 enrich.py
```

It scores ten made-up companies from mock data and writes `out/enriched.csv` with tier, score, `why`, per-field source, confidence and cost.

Live mode reads public Greenhouse, Ashby and Lever job boards:

```bash
python3 enrich.py --mode live --input sample/companies_real.csv --output out/enriched_live.csv
```

## Adapting it at a company

1. **Weights.** Edit `scoring.json` with the ICP from the company profile (`icp.segments`, `icp.regions`, `icp.target_titles`). Agree them with the sales leader. They are a guess until checked against closed-won.
2. **Input.** Export the target list as CSV with `company` and `domain`. Extra known columns are used first.
3. **Headcount.** Optional paid lookup when its key is set. Only with the budget owner's OK and an approved vendor.
4. **Output.** Map `tier`, `score` and `why` to CRM fields. Write back through the company's automation platform, not from a laptop.

## Known gaps (from the reference README)

- Industry is a keyword guess from homepage copy. In production, use a firmographic provider or a fixed-label classifier, then spot-check 50 rows.
- Role matching is substring based, so one title can earn two signals.
- The weights are a guess and the README says so.

Status: tested on synthetic data, plus one live run against public job boards. Not yet run inside a company's stack.
