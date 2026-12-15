# First 90 days

The order I work in at a new company. It's written so a manager can hold me to it.

The rule underneath all of it: configure what the company already owns before building anything, and nothing reaches a customer without a person approving it.

## Days 1 to 30: diagnose

Goal: know how pipeline is actually made here, and where it leaks.

- **Sit with the floor.** Shadow SDR, AE and CS calls. Read the CRM the way a rep does, with their filters and their views.
- **Map how pipeline is made.** For each source (inbound form, chat, event, outbound, partner), trace one real lead from first touch to opportunity. Write down every system it passes through and who touches it.
- **Run the [week-1 systems audit](week-1-systems-audit.md).** Fields, routing rules, existing automations, owners, data quality, deliverability.
- **Fill in the company profile.** Copy [`company/_template/profile.yaml`](../company/_template/profile.yaml) into a private repo the company owns and answer every TODO. Run `kit check` on it. It tells you, per module, whether to configure a tool you already own or build.
- **Start the baseline.** Weeks 2 to 4, measure before changing anything. See [pilot scorecard](pilot-scorecard.md).
- **Ship one small fix reps feel** in the first two weeks: a broken view, a missing field, a report nobody could find. Small and visible beats clever.
- **Write the problem list.** Ranked by revenue at stake, each with an owner and a number. Agree it with the sales leader and RevOps.

Done when: the profile has no TODOs, the baseline is running, and the sales leader has agreed which one problem the pilot attacks.

## Days 31 to 60: one pilot

Goal: one module live for one team, measured against the baseline.

- Pick **one** module from [`modules/`](../modules). Usually speed-to-lead routing, because it is the easiest to measure.
- Use the [build, buy or configure](build-buy-configure.md) table. If a native feature or owned tool covers 80% of it, configure that.
- Write the change up the way [talking to RevOps and IT](talking-to-revops-it.md) describes: problem, data flow, owner, kill switch, how we'll know.
- Clear [legal and security](legal-and-security.md) before any data leaves an approved system.
- Roll out to one team. Track the scorecard weekly.
- **Day-30 kill rule:** if the pilot metric hasn't moved after 30 days live, stop, write down why, and pick the next problem on the list.

Done when: the pilot is live, the weekly scorecard is going to the sales leader, and the kill date is on the calendar.

## Days 61 to 90: one system working

Goal: the pilot is either a system the team owns or it's been killed with a written reason.

- If it worked: harden it. Alerts on failure, a runbook, an owner who isn't me, and docs a new RevOps hire could follow.
- If it didn't: say so plainly, keep the baseline, move to problem two.
- Show the number moving (or not) in a short review with the sales leader: baseline, pilot, the difference, what it cost, what broke.
- Agree the next quarter's list.

Done when: one system is running with an owner and a runbook, and the number it was meant to move is reported every week.
