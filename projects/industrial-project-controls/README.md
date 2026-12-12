# Industrial Project Schedule & Cost Controls

**Decision:** A supplier moves a critical component delivery by two weeks. Can the project hold its commissioning date, and what is the least-cost recovery that still respects the installation dependencies?

![Project summary: baseline 8 February, current finish 11 February, resequence for €1,800 to recover three workdays](reports/overview.png)

## Recommendation

**Resequence staging and base-frame installation, subject to site approval.** In this fictional installation, 12 units of PART-017 were required at SITE-A on January 8, 2027, but only 10 were available. The remaining three units on PO-017 line 1 shifted from January 8 to January 22. Without any response, that two-week supply slip becomes a **three-workday commissioning slip** because the site-readiness path already consumed most of the supplier path's available float.

| Option | Commissioning | Days recovered | Added cost | Finish if PO slips one more workday |
|---|---|---:|---:|---|
| No intervention | 11 Feb 2027 | 0 | €0 | 12 Feb 2027 |
| Expedite delivery | 8 Feb 2027 | 3 | €4,500 | 9 Feb 2027 |
| **Resequence prep** | **8 Feb 2027** | **3** | **€1,800** | **8 Feb 2027** |

Resequencing is €2,700 cheaper than expediting in the modeled scenarios and protects against a one-workday PO slip. It holds the final mechanical fit behind the material availability gate. Approve only after site leads confirm early frame work is safe and the crew and bay are available. If early frame work is not approved, pursue expediting only against a confirmed date and cost. No scenario cost is booked into actuals.

**Status at 15 January 2027:** PV €24,167, EV €23,625, AC €26,000. Schedule variance −€542 (SPI 0.98); cost variance −€2,375 (CPI 0.91). The €542 is a budget-based progress variance, **not** a delay in days. The three-day delay comes from CPM.

## Review the evidence

- [Dashboard screenshot](reports/dashboard-desktop.png). For the **offline decision dashboard**, download the repo and open `reports/index.html`. No server, JavaScript, or account is required.
- [Baseline vs. current Gantt](reports/gantt.svg) and [18-activity schedule](reports/activity_schedule.csv), including workday dates and float.
- [Earned-value trend](reports/earned-value.svg), [weekly project figures](reports/weekly_earned_value.csv) and [current WBS rollup](reports/work_package_costs.csv).
- [Recovery results](reports/recovery_options.csv) and [project-manager brief](docs/weekly-brief.md).
- [Data dictionary and accounting conventions](docs/data-dictionary.md).

## Reproduce

From a checkout, use Python 3.12. The CLI has no third-party runtime dependency.

```bash
python -m src.controls --data data/fixtures --output reports
python -m pip install -r requirements-dev.txt
python -m pytest -q
```

Tested with Python 3.12.16 and pytest 8.3.5. CI is configured to run tests and check deterministic reports on Linux and Windows. The reproducible fixtures, schedules, CSVs and charts are included. The offline dashboard was tested in Chromium at desktop and mobile viewport sizes, including keyboard expansion of the activity schedule.

## Method and limits

The baseline is frozen separately from the weekly status, the PO date and the recovery options. A deterministic forward/backward pass calculates early and late dates and float on one workday calendar. Actuals stay fixed; unstarted tasks cannot enter the past. Physical progress, not the share of the budget spent, drives earned value. Run `--freeze-new-period-plan` only when initializing a new fixture; it cannot overwrite an existing approved baseline.

This is a fictional single-installation case with simplified working-day, finish-to-start logic and deterministic scenario assumptions. It does not resource-level crews, forecast final cost, or estimate likelihood of delivery. All amounts and impacts are simulated. No SAP, employer data or Primavera P6 artifacts were used.

Methods: [GAO Schedule Assessment Guide](https://www.gao.gov/products/gao-16-89g) · [U.S. Department of Energy earned value guidance](https://www.energy.gov/em/earned-value-management).
