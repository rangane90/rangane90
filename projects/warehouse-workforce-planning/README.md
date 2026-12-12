# Warehouse Workforce Planning

**Where do staffing shortfalls build up, and what is each recovery option worth?** This fictional industrial warehouse case turns demand, breaks, absences and overtime caps into a shift-by-shift staffing decision.

![Shift backlog heatmap for baseline, peak, absence and recovery options.](reports/shift_heatmap.svg)

## Decision

**Book one flex worker for Wednesday AM in the baseline week.** At the stated rates it costs €168 and cuts the worst modeled shift-end backlog from 90 to 60 lines. Both cases still clear the queue by Friday evening. Monday overtime costs €72 and cuts that morning's carry-out from 60 to 20 lines, but leaves Wednesday's 90-line bottleneck in place.

**Don't rely on overtime alone for a 25% peak.** Even the full 20 available overtime hours cost €720 and leave 509 lines after the final shift, compared with 909 without overtime. If the peak becomes likely, confirm flex-team availability or agree to move demand before publishing a staffing plan.

| Scenario | Worst shift carry-out | End-of-week backlog | Labor cost |
|---|---:|---:|---:|
| Baseline | 90 | 0 | €5,040 |
| Monday AM absence | 200 | 25 | €4,872 |
| Monday targeted overtime | 90 | 0 | €5,112 |
| Wednesday flex worker | 60 | 0 | €5,208 |
| Peak (+25%) | 916 | 909 | €5,040 |
| Peak with overtime | 556 | 509 | €5,760 |

Absence lowers modeled paid on-shift hours; the calculation does not estimate statutory pay or payroll. Backlog flags are planning signals, not measured late shipments.

## Reproduce

Python 3.12. All inputs are in the repo. No cloud services or employee records.

```bash
python -m venv .venv
# macOS/Linux: source .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
python -m src.run --input data/fixtures --output reports
python -m pytest -q
```

Open [the scorecard](reports/shift_heatmap.svg), [the scenario comparison](reports/scenario_summary.csv), or [the shift-level reconstruction](reports/shift_capacity.csv). See the [capacity decision brief](docs/decision-brief.md) and [input contracts](docs/data-dictionary.md).

## Method

One group-level queue per site. Required hours = (new lines + carried lines) ÷ 20 lines per person-hour. Available hours = present headcount × paid shift hours after breaks × productive share. Whole lines that cannot be completed carry into the next shift at the same site, exactly once. Overtime is capped, used only for remaining lines, and costed separately. The optional flex worker increases paid regular hours. See the [fixture assumptions](docs/data-dictionary.md).

**Scope:** This is a deterministic model, not an individual roster or an optimized scheduling solver. It assumes uniform productivity and fungible backlog; it doesn't model priority orders, intrashift timing, training, local labor rules, or staff availability beyond the fixture. The data are synthetic, shared by volume with a separate warehouse process improvement case, and unrelated to any employer.
