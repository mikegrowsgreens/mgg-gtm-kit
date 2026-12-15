# Pilot scorecard

Measure first. A pilot without a baseline is an opinion.

## Weeks 2 to 4: baseline

Change nothing. Pull these every week for the team the pilot will cover.

| Metric | Definition | Query |
|---|---|---|
| **Median lead to first human touch** | Minutes from lead created to the first call, email or meeting logged by a person (not a sequence or integration user) | [metrics/](metrics/) |
| **% touched under 5 minutes** | Share of touched leads with a first human touch in under 5 minutes, business hours only if the team only works business hours | same |
| **Never touched** | Leads with no human touch after 7 days. Counted, never dropped | same |

Run `kit metrics speed-to-lead export.csv` on the export. The SOQL and HubSpot recipes produce the CSV.

## Then: the funnel

Once speed is measured, track what it is supposed to move:

lead → meeting booked → meeting held → opportunity created

Report each step as a count and a conversion rate, per week, for pilot and baseline.

## Holdout (only if leadership agrees)

The cleanest comparison is an alternating round robin: odd leads go through the new process, even leads through the old one, same team, same weeks. It costs some leads the better process for a few weeks, so it needs the sales leader's explicit yes, recorded in the profile as `pilot.holdout_agreed: true`. Without it, compare to the baseline weeks and say so.

## Day-30 kill rule

Thirty days after go-live, compare to baseline. If the pilot metric hasn't moved in the right direction, stop. Write down:

- what we expected and what happened
- the most likely reason
- what we'd need to believe to try again

Then pick the next problem on the list. Killing a pilot on schedule is a result, not a failure.

## Weekly report (one screen)

```
Week of ____      baseline   pilot   change
median min        ____       ____    ____
% under 5 min     ____       ____    ____
never touched     ____       ____    ____
booked rate       ____       ____    ____
held rate         ____       ____    ____
opp rate          ____       ____    ____
Broke this week:  ____
Kill date:        ____
```
