# Data dictionary

## Archived source fixture

Grain: one **hourly Berlin-local interval start**, in original chronological row order (one apparent repeated wall-clock start during each October fall-back).

| Field | Type | Meaning |
| --- | --- | --- |
| `start_local` | English datetime string | Source interval start; interpreted in Europe/Berlin. The two repeated October rows are assigned DST then standard time in original order. Spring-forward omissions are expected local-clock skips. |
| `load_source_mwh` | Original numeric string | Actual grid load (MWh in the one-hour interval), preserving source separators and precision. |


The loaded series has one row per `interval_start_utc`, from **2020-12-31 23:00 UTC inclusive to 2025-12-31 23:00 UTC exclusive**. Internal join and issue keys use UTC. Local labels are derived only for calendar features and the peak slice. No unit conversion is made to MAE: for a one-hour interval the numerical average MW is identical, but source and main output units stay **MWh**. Chart axes divide by 1,000 to show **GWh**. A nonfinite, zero, negative or ≥120,000 MWh value is flagged invalid in this case study (120,000 is a guardrail, not a physical limit).

## `predictions_2025.csv.gz`

Grain: one `issue_utc + target_utc`; consecutive 00:00 UTC issues do not overlap.

| Field | Meaning |
| --- | --- |
| `issue_utc` | Timestamp for the simulated forecast issue. |
| `target_utc` | Start of the hourly interval being forecast. |
| `horizon` | Forecast hour 1–24; the interval for hour 1 starts at issue time. |
| `latest_feature_utc` | Most recent potentially used load interval start; issue minus two hours. Its interval ends one hour before issue. |
| `train_last_target_utc` | Most recent target interval in the frozen training set. |
| `actual_mwh` | Actual archived grid load for the target interval. |
| `baseline_mwh` | Observed load in the UTC interval starting 168 hours before the target. |
| `model_mwh` | Model prediction for the same target. |

## Other output grains

- `data_validation.json`: one replay per archived fixture collection. Missing timestamps and invalid values are reported separately before UTC reindexing. No gap is replaced with zero.
- `metrics.csv`: one record per split and slice. Both approaches use the same common valid rows. Relative reduction equals `100 × (baseline MAE − candidate MAE) / baseline MAE`, or null for a zero baseline.
- `rolling_monitor_2025.csv`: one rolling 168-hour holdout window at each complete 23:00 UTC window end. Model status is blank when the feed alert makes model performance unscorable.
- `monitoring.json`: calibration metadata and one record per replay scenario. `late_reports=null` means the archive did not include arrival records. `model_alert=null` means not scored, not a clear signal.
