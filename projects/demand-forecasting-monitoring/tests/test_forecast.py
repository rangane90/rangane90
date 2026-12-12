from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from src.forecast import (
    END_LOCAL, FEATURES, HOLDOUT_START, HOUR, LAGS, UTC, VALIDATION_START, calibrate, comparison,
    feed_quality, issue_features, load_archive, local_to_utc, metrics_rows, monitor, rolling_holdout, train_and_predict,
)

FIXTURES = Path(__file__).resolve().parents[1] / "data" / "fixtures"


@pytest.fixture(scope="module")
def archive():
    return load_archive(FIXTURES)


@pytest.fixture(scope="module")
def replay(archive):
    load, _ = archive
    features = issue_features(load)
    dev = train_and_predict(features, VALIDATION_START, HOLDOUT_START)
    actual = train_and_predict(features, HOLDOUT_START, END_LOCAL.tz_convert(UTC).floor("D"))
    return features, dev, actual


def test_archive_hours_berlin_bounds_and_license(archive):
    load, audit = archive
    assert len(load) == audit["expected_hours"] == audit["rows_from_source"] == 43_824
    assert str(load.index[0]) == "2020-12-31 23:00:00+00:00"
    assert str(load.index[-1]) == "2025-12-31 22:00:00+00:00"
    assert audit["missing_aligned_observations"] == 0
    assert audit["duplicate_utc_timestamp_count"] == 0
    assert audit["repeated_local_start_count_resolved_as_dst"] == 5
    assert audit["incident_day_2025_03_31_berlin"]["hours_with_values"] == 24
    manifest = json.loads((FIXTURES / "manifest.json").read_text())
    assert manifest["publisher"] == "Bundesnetzagentur | SMARD.de"
    assert manifest["license"] == "CC BY 4.0"


def test_repeated_fall_hour_maps_to_distinct_adjacent_utc():
    times = local_to_utc(pd.Series(["Oct 31, 2021 1:00 AM", "Oct 31, 2021 2:00 AM",
                                   "Oct 31, 2021 2:00 AM", "Oct 31, 2021 3:00 AM"]))
    assert [t.isoformat() for t in times] == [
        "2021-10-30T23:00:00+00:00", "2021-10-31T00:00:00+00:00",
        "2021-10-31T01:00:00+00:00", "2021-10-31T02:00:00+00:00"]


def test_spring_gap_is_continuous_in_utc():
    times = local_to_utc(pd.Series(["Mar 28, 2021 1:00 AM", "Mar 28, 2021 3:00 AM"]))
    assert times[1] - times[0] == HOUR


def test_invalid_duplicate_is_not_disguised_as_dst():
    with pytest.raises(ValueError, match="overlap"):
        local_to_utc(pd.Series(["Mar 31, 2021 1:00 AM", "Mar 31, 2021 1:00 AM"]))


def test_fixture_tampering_is_rejected(tmp_path):
    import shutil
    shutil.copytree(FIXTURES, tmp_path / "fixtures")
    with (tmp_path / "fixtures" / "actual_2025.csv.gz").open("ab") as file:
        file.write(b"unexpected data")
    with pytest.raises(ValueError, match="checksum mismatch"):
        load_archive(tmp_path / "fixtures")


def test_baseline_and_feature_availability(archive, replay):
    load, _ = archive
    features, _, _ = replay
    assert (features.latest_feature_utc == features.issue_utc - 2 * HOUR).all()
    assert (features.latest_feature_utc + HOUR < features.issue_utc).all()
    for hours in LAGS:
        source_times = pd.DatetimeIndex(features.target_utc - hours * HOUR)
        assert np.all(source_times <= features.latest_feature_utc)
        np.testing.assert_array_equal(features[f"lag_{hours}h"], load.reindex(source_times).values)
    first = features.iloc[0]
    assert first.previous_day_mean_mwh == load.loc[first.latest_feature_utc - 23 * HOUR : first.latest_feature_utc].mean()


def test_mutating_future_actuals_does_not_change_this_issue_features(archive, replay):
    load, _ = archive
    features, _, _ = replay
    issue = pd.Timestamp("2025-06-08", tz=UTC)
    changed = load.copy()
    changed.loc[issue - HOUR:] += 25_000
    reissued = issue_features(changed)
    pd.testing.assert_frame_equal(
        features.loc[features.issue_utc.eq(issue), FEATURES],
        reissued.loc[reissued.issue_utc.eq(issue), FEATURES],
    )
    assert (features.loc[features.issue_utc.eq(issue), "actual_mwh"] !=
            reissued.loc[reissued.issue_utc.eq(issue), "actual_mwh"]).all()


def test_holdout_is_daily_nonoverlapping_with_closed_training_window(replay):
    _, dev, holdout = replay
    assert dev.issue_utc.max() < HOLDOUT_START
    assert (holdout.train_last_target_utc + HOUR < holdout.issue_utc).all()
    assert holdout.issue_utc.min() == HOLDOUT_START
    assert len(holdout) == 8_736
    assert holdout.groupby("issue_utc").size().eq(24).all()
    assert holdout.groupby("issue_utc")["horizon"].agg(list).map(lambda r: r == list(range(1, 25))).all()
    assert not holdout.duplicated(["issue_utc", "target_utc"]).any()
    assert holdout["target_utc"].is_unique
    assert (holdout.issue_utc.dt.hour == 0).all()
    np.testing.assert_array_equal(holdout.baseline_mwh, holdout.lag_168h)


def test_paired_metric_has_identical_comparison_rows(replay):
    _, _, holdout = replay
    dropped = holdout.copy()
    dropped.iloc[0, dropped.columns.get_loc("baseline_mwh")] = np.nan
    dropped.iloc[1, dropped.columns.get_loc("model_mwh")] = np.nan
    dropped.iloc[2, dropped.columns.get_loc("actual_mwh")] = np.nan
    common = comparison(dropped)
    assert len(common) == len(holdout) - 3
    assert common.index.tolist() == dropped.index[3:].tolist()
    score = metrics_rows(comparison(holdout), "2025 holdout")
    assert score[0]["evaluated_hours"] == 8_736
    assert score[0]["baseline_mae_mwh"] == pytest.approx(2618.463, abs=0.01)
    assert score[0]["candidate_mae_mwh"] == pytest.approx(1629.118, abs=2)
    assert score[1]["evaluated_hours"] == 1_456
    assert len(score) == 26


def test_duplicate_feed_rows_and_late_record_handling():
    expected = pd.date_range("2025-01-01", periods=5, freq="h", tz=UTC)
    feed = pd.Series(40_000, index=expected)
    duplicate = pd.concat([feed, feed.iloc[:1]])
    assert feed_quality(expected, duplicate)["duplicate_rows"] == 1
    assert feed_quality(expected, duplicate)["feed_alert"]
    assert feed_quality(expected, feed)["late_reports"] is None
    arrivals = pd.Series(expected + HOUR, index=expected)
    arrivals.loc[expected[0]] = expected[0] + 3 * HOUR
    assert feed_quality(expected, feed, arrivals)["late_reports"] == 1


def test_simulated_feed_failure_is_not_model_degradation(archive, replay):
    load, _ = archive
    _, dev, holdout = replay
    thresholds = calibrate(dev)
    assert thresholds["calibration_windows"] == 360
    healthy, model, missing, late = monitor(load, holdout, thresholds)
    assert (healthy["feed_alert"], healthy["model_alert"]) == (False, False)
    assert (model["feed_alert"], model["model_alert"]) == (False, True)
    assert (missing["feed_alert"], missing["model_alert"], missing["missing_or_invalid"]) == (True, None, 3)
    assert (late["feed_alert"], late["model_alert"], late["late_reports"]) == (True, None, 1)


def test_rolling_monitor_preserves_frozen_thresholds_and_full_windows(replay):
    _, dev, holdout = replay
    thresholds = calibrate(dev)
    clean = rolling_holdout(holdout, thresholds)
    assert len(clean) == 358
    assert clean.paired_hours.eq(168).all()
    assert clean.model_alert.notna().all()
    changed = holdout.copy()
    changed.iloc[0, changed.columns.get_loc("actual_mwh")] = np.nan
    interrupted = rolling_holdout(changed, thresholds)
    assert interrupted.iloc[0].feed_alert
    assert pd.isna(interrupted.iloc[0].model_alert)
    assert interrupted.iloc[1:].model_alert.notna().all()
    assert thresholds == calibrate(dev)
