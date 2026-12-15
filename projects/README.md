# Operations analytics portfolio

These six independently runnable case studies model decisions about stock, schedule, cost, data quality and staffing. The five local operations snapshots use a fictional manufacturer, Rheinwerk Industrial. For the maintained source and newer published-data companions, use the dedicated repositories and [public-data case index](https://rangane90.github.io/rangane90/#public-cases-title). The electricity case uses attributed public SMARD data and is independent of the operations examples.

## Follow one late component

| Step | Evidence |
| --- | --- |
| 1 · Inventory | At `SITE-A`, 10 usable units of `PART-017` cannot cover 12 due on January 8, 2027, if the three open units from `PO-017`, line 1, arrive late. [Inspect the allocation and exceptions](inventory-shortage-risk/). |
| 2 · Backlog | The weekly comparison shows a January 8 to January 22 date movement against the same PO line. [Inspect the typed staging and planner queue](order-backlog-pipeline/). |
| 3 · Project controls | The changed availability date becomes a scheduling constraint. [Compare the baseline, revised forecast and recovery trade-offs](industrial-project-controls/). |

[Workforce capacity](warehouse-workforce-planning/) and [pick-to-pack DMAIC](lean-six-sigma-pick-to-pack/) use the same fictional shift volumes to answer two different questions: **Do we have enough coverage?** and **Where are orders waiting too long?**

[Demand forecasting and monitoring](demand-forecasting-monitoring/) compares a seasonal baseline and a candidate model for German electricity demand on the same chronological holdout.

## Reproduce a case

Clone this repository and open one project directory. Each README specifies its input provenance, Python 3.12 setup, exact test and run commands, and included outputs. No company credentials, Fabric workspace or P6 license are required. Synthetic results are not measured employer outcomes.

### Verify the published site layout locally

Run `npm ci`, `npx playwright install chromium`, and `npm test` from `tests/pages/` in this repository. The suite serves `docs/` at the Pages project prefix and tests viewport sizes, both themes, local links, keyboard controls, interactive evidence and accessibility with axe.
