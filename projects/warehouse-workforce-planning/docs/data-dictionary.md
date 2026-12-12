# Data dictionary · Rheinwerk Warehouse V1

Fictional group-level data for SITE-A, January 4–8, 2027. Site-local dates and clock times use Europe/Berlin; generated timestamps are UTC. Each input is UTF-8 CSV with a header. Source: deliberately constructed synthetic example; no source systems or employer data.

| File | Grain | Fields |
|---|---|---|
| `shift_calendar.csv` | `site,date,shift` | ISO start date, label, IANA timezone, local start/end, unpaid break minutes, minimum present headcount. An overnight shift belongs to its start date. |
| `workload.csv` | Same shift key | `new_lines` are integer lines; `opening_carryover` is permitted only at that site's first scheduled shift. |
| `staffing.csv` | Same shift key | Scheduled and absent group headcount; 0–1 productive share; group overtime cap in person-hours; regular and overtime EUR per paid hour. |
| `rates.csv` | `operation` | Positive lines per person-hour, one aggregate `pick_pack` rate in V1. |
| `scenarios.csv` | `scenario` | ID, label, volume multiplier, extra absences and extra flex headcount, enable-overtime flag (0/1), optional complete site/date/shift target for staffing and OT changes. Multiplier applies to all shifts and rounds added demand up to a whole line. |

Outputs:

- `shift_capacity.csv`: one scenario and shift. Columns reconcile required hours, coverage above/below floor, throughput by regular/OT capacity, carried workload, labor cost, and service-risk flag. No denominator for required headcount is represented by blank, except zero workload yields zero headcount.
- `scenario_summary.csv`: total arriving/served lines, final backlog (last shift per site), maximum carry-out across shifts, flagged shift count, modeled costs and OT hours. Summing shift backlog across a week would double count any line still waiting after multiple shifts.
- `shift_heatmap.svg`: all carry-out cells labeled numerically. A separate chart is generated per site when more than one exists.

## Assumptions and validations

Local boundaries convert to UTC before computing elapsed hours; ambiguous or nonexistent local boundary times and overlapping shifts are rejected. The three shift input files must cover identical keys. Staffing changes cannot produce negative present headcount. Group overtime requires at least one present worker, incurs hours only for whole lines actually completed, and doesn't exceed the input cap. Regular cost uses full paid attendance, not just active picking time; pay rules and labor standards are not inferred. A 100% productive share after unpaid breaks in the published fixture makes the hand check transparent, not a staffing forecast.
