# Demand Forecasting & Monitoring

**Decision:** Is a next-24-hour German grid load forecast good enough to trial, and when should an operator fall back to last week's load?

On a fixed **2025 historical holdout**, a histogram gradient-boosted model reached **1,629.1 MWh MAE** vs. **2,618.5 MWh MAE** for the same hour one week earlier: **37.8% lower** across the same 8,736 hours. The candidate performed worse on 81 of 364 days. I'd trial it in shadow mode, keep the baseline available, and resolve input-feed alerts before treating a spike in error as model deterioration.

![Historical February 2025 load and two forecast traces, plus candidate and baseline mean absolute error across forecast hours 1–24](reports/backtest.png)

| Holdout slice | Hours | Same hour last week | Candidate | MAE reduction |
| --- | ---: | ---: | ---: | ---: |
| All paired observations | 8,736 | 2,618.5 MWh | 1,629.1 MWh | 37.8% |
| 17:00–21:00 Europe/Berlin | 1,456 | 2,569.5 MWh | 1,699.5 MWh | 33.9% |

## Reproduce

Run from the root of a fresh checkout with Python 3.12. Dependencies install from PyPI. The analysis uses checked-in source fixtures and runs without a network connection after install.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt -c constraints-py312.txt
python -m pytest -q
python -m src.forecast --out build
```

On Windows PowerShell, create the environment with `py -3.12 -m venv .venv`; then replace `python` on the last three lines with `.\.venv\Scripts\python.exe`. No activation is needed. Open `build/index.html` in a browser. The precomputed [report HTML](reports/index.html) is also viewable offline after checkout.

- [Metric table](reports/metrics.csv): validation and holdout, overall, peak hours and all 24 horizons.
- [Holdout predictions](reports/predictions_2025.csv.gz): issue, target, horizon, input cutoff and paired predictions.
- [Data validation](reports/data_validation.json) and [fixture manifest](data/fixtures/manifest.json): coverage, integrity, DST and archive provenance.
- [Monitoring replay](reports/monitoring.json) and [rolling alert history](reports/rolling_monitor_2025.csv): validation-calibrated signals and simulated faults.
- [Data dictionary](docs/data-dictionary.md), [methodology and operating limits](docs/methodology.md), [alert triage](docs/alert-triage.md).

## What was measured

A daily issue at 00:00 UTC predicts the next 24 hourly intervals. Each forecast uses time/calendar features and load observations whose intervals end at least one hour before the issue. The candidate is fit before the holdout; its forecast origins roll each day without fitting on 2025 outcomes. The last Berlin-local day ends at 23:00 UTC, so the final partial UTC issue is not scored. The baseline uses a UTC lag of 168 hours.

The monitoring replay treats three missing hours and a simulated late delivery as **feed alerts**. A separate +10,000 MWh candidate forecast offset triggers a **model alert** with the feed intact. These are injected checks, not measured episodes of true demand drift.

**Limits:** Archived actuals may contain revisions and have no original delivery-time metadata. The experiment is not point-in-time operational validation, live serving, or a dispatch recommendation. No weather or holiday feeds; no official SMARD forecast comparison. A historical alert calls for investigation, not automatic model promotion or proof of a structural shift.

**Source:** [Bundesnetzagentur | SMARD.de](https://www.smard.de/en/downloadcenter/download-market-data/), Germany actual grid load, hourly, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The data were subset to actual load, normalized from Europe/Berlin to UTC, and used to calculate the reported comparisons. [SMARD attribution and data-use terms](https://www.smard.de/en/datennutzung). See [data terms](data/README.md).
