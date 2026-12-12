# DMAIC charter and control plan

## Define

**Sponsor:** fictional DC operations lead. **Owner:** SITE-A shift lead. **Scope:** pick complete to pack start at SITE-A on AM and PM shifts (4–8 Jan 2027). Out of scope: picking speed, packing completion, personal productivity, and staffing recommendations. An order line is late only when elapsed time exceeds 30 minutes. Use the same rule across both shifts and treat missing timestamps as an explicit data-quality measure.

![Pick-to-pack process map](process-map.svg)

## Measure and analyze

Capture every eligible order line, not only delayed ones. Check the event sample against the source queue at the start of each shift. Report late/eligible, eligible/total, median and P90, plus each exclusion cause. The denominator is all usable pairs; a retry is not a second order line. The first matching synthetic week has 4,065 eligible lines and 20 exclusions. Staging queue accounts for 565 of 985 late lines, which is a reason to observe staging rather than proof it caused the delays. Compare order type and volume, replenishment interruptions, and equipment availability before attributing the difference.

## Improve

Trial a marked pack-ready lane with a standard release sequence rather than approve a warehouse-wide layout. The paired simulation changes only initially late lines with the **Staging queue** reason. It reduces their waits by 8, 15 or 22 minutes, floors at zero, and leaves each line's membership and volume mix unchanged. The €350 setup amount is hypothetical. The simulation neither proves causation nor estimates financial return.

**Pilot design:** Record two weeks of baseline and at least two comparable weeks of pilot coverage as an initial feasibility check. Stagger introduction across comparable time blocks if operations allow. Compare by comparable shift, volume band and work mix; record late/eligible, median/P90, scan completeness, staging occupancy, pack tickets/hour, and blocked aisle/quality incidents. Collect actual setup and running cost. Track adherence to the lane procedure and contemporaneous changes. A real decision needs sufficient sample size and uncertainty estimates; the above trial length is a starting point, not a power calculation.

## Control

| Signal | Owner and cadence | Rule | Response |
|---|---|---|---|
| Late handoff rate | Shift lead, after each shift | >20% for two comparable consecutive shifts is an operational trigger, not a control limit | Verify event completeness and volume mix, then inspect lane occupancy and escalate repeat breaches at the next daily huddle |
| Missing/inverted pairs | Reporting owner, every shift | >1% of recorded lines | Inspect scan sequence and clock settings; flag that shift's late rate as potentially biased |
| Median/P90 and throughput | Process owner, weekly | Compare against matched baseline; investigate falling throughput with lower waits | Confirm work mix and check for displacement to another process; investigate before expanding pilot |
| Aisle access / quality holds | Shift lead, continuously | Any blocked marked access or quality hold attributable to the lane | Pause the trial, remove obstruction and log corrective action |

![Shift late rate and operational trigger](../reports/shift-run-chart.svg)

The chart is chronological monitoring for a synthetic baseline, not a statistical control chart. Do not claim process stability from these ten points. After data is stable, select a statistical chart only if independence, denominator sizes and subgroup definition support it.

Methods: [ASQ DMAIC](https://asq.org/quality-resources/dmaic) · [ASQ Pareto](https://asq.org/quality-resources/pareto) · [ASQ control charts](https://asq.org/quality-resources/control-chart).
