# Data contract | Rheinwerk Industrial

**Provenance:** all inputs are fictional; schema version 1. No plant, supplier, finance, or employee records from an employer are used. Values are EUR and whole units. Dates are ISO local project dates with no time-of-day fields. The demonstration calendar is Berlin weekdays only; it is not a validated holiday or shift calendar.

| File | Grain | Fields and rules |
|---|---|---|
| `config.json` | One installation | Site and cross-case identifiers, quantity trail, approved release and commissioning dates, status cutoff. |
| `activities.csv` | Activity ID | WBS hierarchy, workday duration, approved EUR budget, one common calendar, milestone flag and optional PO reference. Milestones are zero duration and carry no budget. |
| `links.csv` | Predecessor + successor | Directed zero-lag finish-to-start links. Explicit single start and finish; cycles, unknown or duplicate links and open ends fail validation. |
| `calendar.csv` | Calendar day | 1=working day, 0=non-working day. Finish boundary lands on next workday after the last worked day. |
| `baseline_schedule.csv` | Activity ID | Approved early and late dates and total float. Frozen outside scenario runs; rebaseline outside this demo. |
| `period_plan.csv` | Activity + productive day | Frozen whole-EUR time-phased budget, spread evenly across activity workdays with integer remainder in the earliest days. Reconciles to budget at completion. |
| `status.csv` | Status date + started activity | Actual start, optional finish, physical progress in 0–1, remaining workdays. Missing rows are presumed not started. Fixture is a complete weekly status extract. |
| `cost_transactions.csv` | Unique transaction ID | Activity, posting date and actual EUR. Starts may not imply incurred cost; later postings are excluded from earlier snapshots. |
| `risk_scenarios.csv` | Scenario ID | Activity and PO affected, minimum material milestone date, workday delay consistent with that date, incremental forecast recovery EUR, optional scoped relationship change, rationale. |

### Cutoff convention

The schedule status boundary is the start of the named workday. A finish on that day means work is complete at the boundary, and PV includes work scheduled up to that boundary, excluding work **starting** on the status date. Ledger postings dated on the status date are fixture entries already accrued at that boundary, not full-day costs. The signed status snapshot provides actual physical progress as of the same cutoff. EV is budget × physical progress, rounded to the nearest whole EUR activity by activity (half to even). No actual cost is treated as earned value. SV and CV are measured in EUR; SPI and CPI are ratios; a zero denominator yields N/A.

### CPM and recovery conventions

- Forward timing is zero-based, finish-exclusive. A five-day task on index 0 finishes at index 5. All remaining work is scheduled from the status boundary or later. A started activity keeps its actual start. A completed activity keeps both actual dates. In-progress work finishes at the status boundary plus remaining duration. A backward pass calculates total float for not-started work; completed and in-progress rows have no actionable float in this demo.
- The supplier's Jan 8 milestone is preserved in the approved baseline; the Jan 22 update changes only the forecast. `TRANSIT` denotes the originally completed supplier commitment, not physical receipt. `MATERIAL` alone releases the pieces. The baseline uses the original readiness gate; the resequence scenario removes just the material → staging link. Material → fit is retained.
- Recovery adds modeled incremental costs, separate from AC and with no asserted probability. The +1 workday sensitivity reruns the constrained pass. It does not account for transportation or site disruptions unrelated to the PO.

### Output contracts

`activity_schedule.csv` contains one row per activity, with independent baseline and forecast dates, actionable float and an explicit forecast-critical indicator. `weekly_earned_value.csv` has one row per actual progress snapshot up through the status boundary. `work_package_costs.csv` contains the first WBS level, with metrics recomputed for each rollup and not averaged across activities. `recovery_options.csv` records target compliance, days recovered vs. the unrecovered forecast and contingency impact.
