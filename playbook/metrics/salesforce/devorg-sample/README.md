# Dev org sample

**Test data.** Exports from a Salesforce Developer Edition org loaded with synthetic leads and with call and email tasks planted at known minutes. Exported 2026-12-21 with the queries in the folder above. Record IDs are replaced with fake ones in the same shape (`00Q…` leads, `003…` contacts, `005…` users) and the owner name with `Test Rep`. Timestamps and lead sources are as exported.

| File | Query | Exclude list |
|---|---|---|
| `01_leads_created.csv` | `01` | n/a |
| `02_first_human_touch.csv` | `02` | Integration user's profile |
| `02b_first_human_touch_converted.csv` | `02b` | Integration user's profile |
| `02_first_human_touch_no_filter.csv` | `02` | Empty (placeholders left in) |
| `02b_first_human_touch_converted_no_filter.csv` | `02b` | Empty (placeholders left in) |

How to run it: [DEV-ORG-RUN.md](../DEV-ORG-RUN.md#reproduce-it-in-60-seconds).
