# Data dictionary · fixture schema v1

Rheinwerk Industrial and SITE-A are fictional. All records were generated for this example and contain no employer or personal data. No separate code reuse license is granted. The fixed seed is 1701. The ten workload cells match the baseline demand in the fictional [Warehouse Workforce Planning case](https://github.com/rangane90/warehouse-workforce-planning). The process evidence and capacity math are independent: modeled capacity does not cause the simulated process outcomes.

Dates are in Europe/Berlin: AM 06:00–14:00, PM 14:00–22:00. Shift membership is assigned by the pick shift; pack can finish out of the shift. Elapsed time is calculated on UTC timestamps in minutes. High volume means ≥450 lines per shift. The batch consists of 4,085 order lines; each synthetic line represents one warehouse pick-to-pack handoff.

| File | Grain | Fields |
|---|---|---|
| `event_log.csv.gz` (compressed CSV) | One event per `event_id` | fictional order line; type (`released`, `pick_complete`, `pack_start`); site; local shift date; shift; UTC timestamp; variant (baseline); volume class |
| `defect_log.csv` | One primary reason per coded late line | order line; reason; UTC logging time |
| `intervention_assumptions.csv` | One named scenario | target reason; proposed change; fixed minutes subtracted; one-time setup cost in EUR |
| `measurement.csv` (full, generated locally) | One deduplicated order line | site/date/shift/volume; elapsed minutes; exclusion cause; late flag; primary reason if late |
| `measurement-sample.csv` | A small subset of the measurement table | Up to two lines per shift, exclusion reason and late/not late group; not a random sample |
| `pareto.csv` | One mutually exclusive primary reason | ranked count and cumulative share of all late lines |
| `shift_breakdown.csv` | Site/date/shift/volume | population, eligible, excluded, late count/rate, median, P90 |
| `scenario_summary.csv` | One named scenario, including baseline | target, saved minutes, cost, population and measurement KPIs, exact percentage-point change rounded after calculation |

Exact duplicate event rows are collapsed; conflicting reuse of the same event ID is rejected. Retries with distinct IDs use the first occurrence of each event type. If those first timestamps are inverted, the line is excluded rather than repaired using a retry. The fixture injects one missing pack start, one inverted pair and one retry per shift. Late without a coded reason appears as **Uncoded** and remains in the denominator. The P90 implementation uses nearest rank; the late rate uses eligible handoffs only and an empty denominator reports N/A.
