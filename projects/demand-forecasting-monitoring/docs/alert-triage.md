# Alert triage card

**Order:** source integrity → matched actuals → residuals. Use timestamps in UTC for checks and local Berlin time when discussing peak hours.

| Trigger | First action | Resolution |
| --- | --- | --- |
| Missing, invalid, duplicate, unexpected or late feed rows | Check source timestamps, ingestion lag, duplicates and SMARD notices. Compare the affected coverage to the UTC expectation. Late-arrival checks require arrival logs; latency isn't inferred from archived exports. | Mark the affected model-error window unscorable. Restore and verify observations; only then replay scoring. |
| Feed is valid; rolling candidate MAE exceeds a calibrated limit | Check model and baseline errors on identical targets, then break down by hour, calendar and weather. Look for an error affecting both models, unexpected data revision, or a candidate-only pattern. | Use the baseline as fallback where justified during review. Log the evidence; don't label a root cause or start automatic retraining because a threshold tripped. |
| Feed and candidate within guardrails | Continue observing. Record relevant deployment or source version changes. | Keep forecast and feed metrics on different dashboards or streams. |

The demonstrated 168-hour window is scored only when all 168 paired values exist. The model guardrail is the **2024 validation 95th percentile** using daily-ending 168-hour windows: absolute candidate MAE above the limit, or candidate-to-baseline MAE ratio above its separate limit. These cutoffs are illustrative. Overlapping windows are correlated; a run of alerts is not a count of independent events.

The archive has no receipt timestamps. The `late delivery metadata` case fabricates timestamps for one simulated event and uses a demo latency limit of two hours after interval start (one hour after its end). The +10,000 MWh scenario introduces a forecast error only; the missing-actuals scenario changes feed completeness. Neither implies real demand drift.
