# Stack notes: who logs Tasks in your CRM

The speed-to-lead number is only as good as the list of users it excludes (see [which users to exclude](metrics/README.md#which-users-to-exclude)). Tools that log activity can show up as Tasks in several ways, and which user they log as depends on how each one was installed. I don't assert any vendor's default here. Run the query below in your org and look.

## The query

This query shows the split behind the [dev org run](metrics/salesforce/DEV-ORG-RUN.md): every Task in the window, counted by who created it and what kind it is.

```sql
SELECT CreatedBy.Profile.Name, TaskSubtype, COUNT(Id)
FROM Task
WHERE CreatedDate = LAST_N_DAYS:35
GROUP BY CreatedBy.Profile.Name, TaskSubtype
```

Run it with `--json`, not `--result-format csv`: the `sf` CLI's CSV output leaves the grouped profile name blank. On the dev org it returned:

| Profile | TaskSubtype | Tasks |
|---|---|---|
| Analytics Cloud Integration User | Email | 8 |
| System Administrator | Call | 48 |
| System Administrator | Email | 16 |
| System Administrator | Task | 4 |

The 8 integration-user emails are the planted sequence emails. Left in, they turn a 9.5 minute median into 4.0.

To see users instead of profiles, group by `CreatedById, TaskSubtype` and look the Ids up. Then open two or three Tasks from each row and read the subject and description to see which tool made them.

## Sequencers (for example Outreach, Salesloft)

**How they can show up:** an Email Task per step sent, and sometimes a Call Task per dialer call.

**Check:** do the Tasks come from a dedicated integration user, or from the rep whose sequence sent them? If it's the rep, no profile or user filter can separate them from emails the rep wrote by hand. Look for a field the tool sets on its Tasks (a type, a subject prefix, a custom field) and exclude on that instead. Also decide with the sales leader whether an automated first step counts as a touch. For this metric it usually shouldn't.

## Call recorders (for example Gong)

**How they can show up:** a Call Task or an Event per recorded call, sometimes created after the call ends, sometimes with a summary in the description.

**Check:** whether the call is logged once by the dialer and again by the recorder, and which user each one runs as. A real call logged twice is harmless to the median (the earliest wins). A Task created by the recorder's integration user is excluded along with real automation, so make sure the dialer's own log of the call survives the filter.

## iPaaS (for example Workato)

**How it can show up:** whatever a recipe creates. Commonly a Task when a form is processed, a lead is routed, or an alert goes out.

**Check:** which connection user the recipes run as. Recipes that create Call or Email Tasks for things no person did belong on the exclude list. If several recipes share one connection user with a real person, give the recipes their own integration user first. That's a change for the RevOps Manager to approve, not something to work around in the query.

## Also look for

Marketing automation (email sends logged as Tasks), a CRM's own email logging (check whether Einstein Activity Capture, if it's on, writes Task records at all; if it doesn't, those touches are invisible to these queries), and any user named after a tool. Every row in the query that isn't a person goes on the exclude list or gets a written reason why not.
