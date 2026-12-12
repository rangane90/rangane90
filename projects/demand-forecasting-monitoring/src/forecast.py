"""Reproduce the historical German electricity load backtest and monitoring report."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
from threadpoolctl import threadpool_limits

TZ = "Europe/Berlin"
UTC = "UTC"
HOUR = pd.Timedelta(hours=1)
START_LOCAL = pd.Timestamp("2021-01-01", tz=TZ)
END_LOCAL = pd.Timestamp("2026-01-01", tz=TZ)
VALIDATION_START = pd.Timestamp("2024-01-01", tz=UTC)
HOLDOUT_START = pd.Timestamp("2025-01-01", tz=UTC)
LAGS = (48, 168, 336)
FEATURES = ["horizon", "local_hour", "local_dow", "month", "lag_48h", "lag_168h",
            "lag_336h", "last_available_mwh", "previous_day_mean_mwh"]
WINDOW_HOURS = 168


def local_to_utc(labels: pd.Series) -> pd.DatetimeIndex:
    # Validate that the only repeated wall-clock start is a DST fall-back pair.
    naive = pd.DatetimeIndex(pd.to_datetime(labels, format="%b %d, %Y %I:%M %p"))
    timestamps = naive.tz_localize(TZ, ambiguous="infer", nonexistent="raise").tz_convert(UTC)
    if timestamps.has_duplicates or not timestamps.is_monotonic_increasing:
        raise ValueError("UTC timestamps overlap or are out of sequence")
    return timestamps


def load_archive(directory: Path) -> tuple[pd.Series, dict]:
    manifest = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))
    fragments = []
    for item in manifest["files"]:
        path = directory / item["fixture"]
        if hashlib.sha256(path.read_bytes()).hexdigest() != item["fixture_sha256"]:
            raise ValueError(f"Fixture checksum mismatch: {path.name}")
        frame = pd.read_csv(path, dtype=str, keep_default_na=False)
        if len(frame) != item["rows"]:
            raise ValueError(f"Fixture row count mismatch: {path.name}")
        fragments.append(frame)
    frame = pd.concat(fragments, ignore_index=True)
    time = local_to_utc(frame["start_local"])
    normalized = frame["load_source_mwh"].str.replace(",", "", regex=False).str.strip()
    observed = pd.to_numeric(normalized, errors="coerce")
    valid = np.isfinite(observed) & (observed > 0) & (observed < 120_000)
    unexplained_invalid = int((~valid & ~normalized.isin({"", "-", "–", "n/e", "N/A"})).sum())
    load = pd.Series(observed.where(valid).to_numpy(), index=time, name="load_mwh")
    reference = pd.date_range(START_LOCAL.tz_convert(UTC), END_LOCAL.tz_convert(UTC),
                              freq="h", inclusive="left", name="interval_start_utc")
    extra = time.difference(reference)
    if len(extra):
        raise ValueError("Source has records outside the documented local date range")
    gaps = reference.difference(time)
    aligned = load.reindex(reference)
    incident = aligned[aligned.index.tz_convert(TZ).date == pd.Timestamp("2025-03-31").date()]
    validation = {
        "start_inclusive_utc": reference[0].isoformat(),
        "end_exclusive_utc": END_LOCAL.tz_convert(UTC).isoformat(),
        "expected_hours": len(reference),
        "rows_from_source": len(frame),
        "missing_timestamp_count": len(gaps),
        "missing_or_invalid_value_count": int((~valid).sum()),
        "invalid_nonempty_value_count": unexplained_invalid,
        "duplicate_utc_timestamp_count": int(time.duplicated().sum()),
        "repeated_local_start_count_resolved_as_dst": int(frame["start_local"].duplicated().sum()),
        "missing_aligned_observations": int(aligned.isna().sum()),
        "first_missing_utc": [stamp.isoformat() for stamp in aligned[aligned.isna()].index[:20]],
        "incident_notice": "https://www.smard.de/en/smard-data-gaps-216650",
        "incident_day_2025_03_31_berlin": {
            "hours_expected": len(incident), "hours_with_values": int(incident.notna().sum()),
            "interpretation": "Complete values in this archived extract do not verify publication punctuality or reconciliation with original TSO reports."
        },
    }
    return aligned, validation


def issue_features(load: pd.Series) -> pd.DataFrame:
    first_day = (load.index[0] + max(LAGS) * HOUR).ceil("D")
    days = pd.date_range(first_day, load.index[-1].floor("D"), freq="D")
    issue = days.repeat(24)
    hours_after_issue = np.tile(np.arange(24), len(days))
    target = issue + pd.to_timedelta(hours_after_issue, unit="h")
    valid_target = target <= load.index[-1]
    issue, target, hours_after_issue = issue[valid_target], target[valid_target], hours_after_issue[valid_target]
    feature_asof = issue - 2 * HOUR
    local = target.tz_convert(TZ)
    rows = pd.DataFrame({
        "issue_utc": issue, "target_utc": target, "latest_feature_utc": feature_asof,
        "horizon": hours_after_issue + 1, "local_hour": local.hour, "local_dow": local.dayofweek,
        "month": local.month, "actual_mwh": load.reindex(target).to_numpy(),
        "last_available_mwh": load.reindex(feature_asof).to_numpy(),
        "previous_day_mean_mwh": load.rolling(24, min_periods=24).mean().reindex(feature_asof).to_numpy(),
    })
    for offset in LAGS:
        source_times = target - offset * HOUR
        if not (source_times <= feature_asof).all():
            raise ValueError(f"Lag {offset} leaks future observations")
        rows[f"lag_{offset}h"] = load.reindex(source_times).to_numpy()
    return rows


def train_and_predict(rows: pd.DataFrame, from_date: pd.Timestamp, until_date: pd.Timestamp) -> pd.DataFrame:
    fit = rows[rows["target_utc"] <= from_date - 2 * HOUR].dropna(subset=[*FEATURES, "actual_mwh"])
    predict = rows[rows["issue_utc"].between(from_date, until_date, inclusive="left")].copy()
    if fit.empty or predict.empty or fit["target_utc"].max() + HOUR >= predict["issue_utc"].min():
        raise ValueError("Training labels do not strictly precede evaluation issue time")
    model = HistGradientBoostingRegressor(loss="absolute_error", learning_rate=0.08, max_iter=160,
                                          max_leaf_nodes=31, early_stopping=False, random_state=17)
    with threadpool_limits(limits=2):
        model.fit(fit[FEATURES], fit["actual_mwh"])
        ready = predict[FEATURES].notna().all(axis=1)
        predict["model_mwh"] = np.nan
        predict.loc[ready, "model_mwh"] = model.predict(predict.loc[ready, FEATURES])
    predict["baseline_mwh"] = predict["lag_168h"]
    predict["train_last_target_utc"] = fit["target_utc"].max()
    return predict


def comparison(predictions: pd.DataFrame) -> pd.DataFrame:
    scored = predictions.dropna(subset=["actual_mwh", "baseline_mwh", "model_mwh"]).copy()
    for model in ("baseline", "model"):
        scored[f"{model}_ae"] = (scored["actual_mwh"] - scored[f"{model}_mwh"]).abs()
    return scored


def metrics_rows(scored: pd.DataFrame, label: str) -> list[dict]:
    def measure(name: str, partition: pd.DataFrame) -> dict:
        if partition.empty:
            raise ValueError(f"No common, valid rows for slice {name}")
        benchmark = partition["baseline_ae"].mean()
        model = partition["model_ae"].mean()
        return {"split": label, "slice": name, "evaluated_hours": len(partition),
                "baseline_mae_mwh": round(benchmark, 3), "candidate_mae_mwh": round(model, 3),
                "relative_mae_reduction_pct": round(100 * (1 - model / benchmark), 3) if benchmark else None}
    return [measure("overall", scored), measure("peak_17_to_21_berlin", scored[scored["local_hour"].between(17, 20)]), *(
        measure(f"horizon_{h:02d}", part) for h, part in scored.groupby("horizon")
    )]


def feed_quality(expected: pd.DatetimeIndex, feed: pd.Series,
                 received_at: pd.Series | None = None) -> dict:
    if expected.tz is None or feed.index.tz is None:
        raise ValueError("Monitoring requires explicit timezone-aware indices")
    duplicate = int(feed.index.duplicated().sum())
    deduped = feed[~feed.index.duplicated(keep="last")]
    aligned = deduped.reindex(expected)
    values = aligned.to_numpy(dtype=float)
    valid = pd.Series(np.isfinite(values) & (values > 0) & (values < 120_000), index=expected)
    missing = int((~valid).sum())
    lagged_count = None
    if received_at is not None:
        arrived = received_at[~received_at.index.duplicated(keep="last")].reindex(expected)
        deadline = pd.Series(expected + 2 * HOUR, index=expected)
        lagged_count = int((arrived > deadline).sum())
    unexpected = int(len(deduped.index.difference(expected)))
    return {"missing_or_invalid": missing, "duplicate_rows": duplicate, "unexpected_timestamps": unexpected,
            "late_reports": lagged_count, "feed_alert": bool(missing or duplicate or unexpected or lagged_count)}


def model_signal(frame: pd.DataFrame, thresholds: dict) -> dict:
    scored = comparison(frame)
    if len(scored) != WINDOW_HOURS:
        return {"model_alert": None, "candidate_mae_mwh": None, "baseline_mae_mwh": None,
                "mae_ratio": None, "model_status": "insufficient paired observations"}
    baseline = float(scored["baseline_ae"].mean())
    model = float(scored["model_ae"].mean())
    ratio = model / baseline if baseline else None
    alert = bool(model > thresholds["mae_mwh_p95"] or
                 (ratio is not None and ratio > thresholds["mae_ratio_p95"]))
    return {"model_alert": alert, "candidate_mae_mwh": round(model, 3), "baseline_mae_mwh": round(baseline, 3),
            "mae_ratio": round(ratio, 4) if ratio is not None else None, "model_status": "evaluated"}


def calibrate(validation_predictions: pd.DataFrame) -> dict:
    daily = comparison(validation_predictions).set_index("target_utc")[["model_ae", "baseline_ae"]]
    grid = pd.date_range(daily.index.min(), daily.index.max(), freq="h")
    week = daily.reindex(grid).rolling(WINDOW_HOURS, min_periods=WINDOW_HOURS).mean().dropna()
    week = week[week.index.hour == 23]
    if week.empty:
        raise ValueError("No complete validation windows for alert calibration")
    ratio = (week["model_ae"] / week["baseline_ae"].replace(0, np.nan)).dropna()
    return {"calibration": "2024 only; 95th percentile of complete rolling 168h windows ending 23:00 UTC",
            "calibration_windows": len(week), "mae_mwh_p95": float(week["model_ae"].quantile(0.95)),
            "mae_ratio_p95": float(ratio.quantile(0.95))}


def rolling_holdout(predictions: pd.DataFrame, thresholds: dict) -> pd.DataFrame:
    """Holdout signal history; no recalibration on holdout actuals."""
    actuals = predictions.set_index("target_utc")["actual_mwh"]
    pair_errors = comparison(predictions).set_index("target_utc")[["model_ae", "baseline_ae"]].reindex(actuals.index)
    errors = pair_errors.rolling(WINDOW_HOURS, min_periods=WINDOW_HOURS).mean()
    result = errors.rename(columns={"model_ae": "candidate_mae_mwh", "baseline_ae": "baseline_mae_mwh"})
    result["paired_hours"] = pair_errors["model_ae"].notna().astype(int).rolling(WINDOW_HOURS).sum()
    result["missing_actuals"] = actuals.isna().astype(int).rolling(WINDOW_HOURS).sum()
    result = result.loc[(result.index.hour == 23) & result["paired_hours"].notna()].copy()
    result["mae_ratio"] = result["candidate_mae_mwh"] / result["baseline_mae_mwh"].replace(0, np.nan)
    result["feed_alert"] = result["missing_actuals"] > 0
    scoreable = ~result["feed_alert"] & result["paired_hours"].eq(WINDOW_HOURS)
    model_flag = result["candidate_mae_mwh"].gt(thresholds["mae_mwh_p95"]) | result["mae_ratio"].gt(thresholds["mae_ratio_p95"])
    result["model_alert"] = model_flag.astype("boolean").where(scoreable)
    return result.rename_axis("window_end_inclusive_utc").reset_index()


def monitor(load: pd.Series, predictions: pd.DataFrame, thresholds: dict) -> list[dict]:
    # Fixed February control week, not selected by optimizing a holdout metric.
    stamp = pd.Timestamp("2025-02-10", tz=UTC)
    expected = pd.date_range(stamp, periods=WINDOW_HOURS, freq="h")
    healthy = predictions[predictions.target_utc.isin(expected)].copy()
    control_feed = load.loc[expected]
    offset = healthy.copy()
    offset["model_mwh"] += 10_000.0
    broken_feed = control_feed.drop(expected[15:18])
    broken_predictions = healthy.copy()
    broken_predictions.loc[broken_predictions.target_utc.isin(expected[15:18]), "actual_mwh"] = np.nan
    last = expected[-1]
    late_times = pd.Series(expected + HOUR, index=expected)
    late_times.loc[last] = last + 4 * HOUR

    def result(label: str, feed: pd.Series, frame: pd.DataFrame, simulated: bool, times: pd.Series | None = None) -> dict:
        quality = feed_quality(expected, feed, times)
        if quality["feed_alert"]:
            signal = {"model_alert": None, "candidate_mae_mwh": None, "baseline_mae_mwh": None,
                      "mae_ratio": None, "model_status": "suppressed: resolve feed alert first"}
        else:
            signal = model_signal(frame, thresholds)
        return {"scenario": label, "simulated": simulated,
                "from_utc": expected[0].isoformat(), "to_utc_exclusive": (expected[-1] + HOUR).isoformat(),
                **quality, **signal}

    return [result("historical control", control_feed, healthy, False),
            result("candidate forecast +10,000 MWh", control_feed, offset, True),
            result("three missing actuals", broken_feed, broken_predictions, True),
            result("late delivery metadata", control_feed, healthy, True, late_times)]


def run(fixtures: Path, out: Path) -> None:
    from .report import render
    out.mkdir(parents=True, exist_ok=True)
    load, validation = load_archive(fixtures)
    features = issue_features(load)
    dev = train_and_predict(features, VALIDATION_START, HOLDOUT_START)
    # Restrict to full 24-hour issues. The source ends at local midnight (23:00 UTC).
    full_day_end = END_LOCAL.tz_convert(UTC).floor("D")
    holdout = train_and_predict(features, HOLDOUT_START, full_day_end)
    dev_scored, holdout_scored = comparison(dev), comparison(holdout)
    validation["holdout_issues"] = int(holdout["issue_utc"].nunique())
    validation["holdout_candidate_rows"] = len(holdout)
    validation["holdout_paired_scored_rows"] = len(holdout_scored)
    validation["holdout_excluded_unpaired_rows"] = len(holdout) - len(holdout_scored)
    validation["holdout_end_exclusive_utc"] = full_day_end.isoformat()
    (out / "data_validation.json").write_text(json.dumps(validation, indent=2) + "\n", encoding="utf-8")
    metrics = pd.DataFrame(metrics_rows(dev_scored, "2024 validation") + metrics_rows(holdout_scored, "2025 holdout"))
    metrics.to_csv(out / "metrics.csv", index=False)
    keep = ["issue_utc", "target_utc", "horizon", "latest_feature_utc", "train_last_target_utc",
            "actual_mwh", "baseline_mwh", "model_mwh"]
    holdout[keep].to_csv(out / "predictions_2025.csv.gz", compression={"method": "gzip", "mtime": 0},
                         index=False, float_format="%.4f")
    thresholds = calibrate(dev)
    rolling = rolling_holdout(holdout, thresholds)
    rolling.to_csv(out / "rolling_monitor_2025.csv", index=False, float_format="%.4f")
    thresholds["holdout_windows"] = len(rolling)
    thresholds["holdout_model_alert_windows"] = int(rolling["model_alert"].sum())
    scenarios = monitor(load, holdout, thresholds)
    (out / "monitoring.json").write_text(json.dumps({"thresholds": thresholds, "scenarios": scenarios}, indent=2)
                                          + "\n", encoding="utf-8")
    render(out, metrics, holdout_scored, validation, scenarios, thresholds)
    print(metrics[(metrics["split"] == "2025 holdout") & (metrics["slice"].isin(["overall", "peak_17_to_21_berlin"]))]
          .to_string(index=False))
    print(f"Reports: {out / 'index.html'}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fixtures", type=Path, default=Path("data/fixtures"))
    parser.add_argument("--out", type=Path, default=Path("build"))
    arguments = parser.parse_args()
    run(arguments.fixtures, arguments.out)
