# Lean Six Sigma | Pick-to-Pack Handoff

**Decision:** Which warehouse change is worth piloting to reduce late handoffs, and what would justify a wider rollout?

**Recommendation:** Test a dedicated pack-ready staging lane on comparable shifts before changing the layout. Staging queue is the largest investigation lead in the synthetic baseline (565 of 985 late lines). Assuming 15 fewer minutes on staged late lines, the model moves the late rate from **24.23% to 18.99%** (−5.24 percentage points). These are modeled outcomes on fictional data, not verified employer results or a causal estimate.

![DMAIC dashboard showing baseline, simulation, excluded rows and frequency Pareto](reports/dmaic-dashboard.png)

## What is here

| DMAIC stage | Evidence |
|---|---|
| Define | [Charter and process map](docs/charter-and-controls.md#define): measure elapsed time from pick complete to pack start |
| Measure | [Measurement sample](reports/measurement-sample.csv) and [10-shift breakdown](reports/shift_breakdown.csv): 985/4,065 eligible late, 20 exclusions, median 21 minutes, P90 54 |
| Analyze | [Ranked reasons](reports/pareto.csv) and [shift chart](reports/shift-run-chart.svg): frequency shows where to investigate, not cause |
| Improve | [Matched-mix comparison](reports/scenario_summary.csv): conservative, proposed and optimistic simulations |
| Control | [Pilot, metrics and breach response](docs/charter-and-controls.md#control): owner, rule, cadence and action |

Read the [case report](reports/case-report.md) and [data dictionary](docs/data-dictionary.md).

## Reproduce

From the repository root with Python 3.12:

```sh
python -m venv .venv
```

Activate with `source .venv/bin/activate` (Linux/macOS) or `.venv\Scripts\Activate.ps1` (PowerShell). If activation is blocked, use `.venv\Scripts\python.exe` in place of `python`.

```sh
python -m pip install -r requirements-dev.txt
python -m pytest -q
python -m src.fixtures --out build/fixtures
python -m src.analyze --input build/fixtures --out build/results
```

The checked-in event fixture is a compressed CSV; no manual decompression is needed. The CLI writes the full row-level `measurement.csv` locally; Git contains only its representative sample.

Expected console values include `order_lines: 4085`, `eligible: 4065`, `excluded: 20`, and `late: 985`. Open `build/results/dmaic-dashboard.svg` locally in a browser. `python -m src.analyze` alone uses the checked-in demo fixture. Tests check the 4/10 hand example, threshold boundary, duplicate and retry behavior, scenario reconciliation, deterministic output and CLI execution outside the repo. CI is configured for Windows and Linux.

**Limits:** The scenario assumes queue-coded late lines would respond to the intervention. It does not measure adherence, downstream congestion, savings or causal effect. No employee-level data or employer data was used. All five days come from a deterministic fictional workload; do not generalize its rates to an actual site.
