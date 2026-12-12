import os
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from src.analyze import compute, measure, metrics, run
from src.fixtures import COUNTS, generate


def records(waits):
    events = []
    defects = []
    pick = datetime(2027, 1, 4, 8, tzinfo=timezone.utc)
    for i, wait in enumerate(waits):
        row = dict(order_line_id=str(i), site="SITE-A", shift_date="2027-01-04", shift="AM",
                   volume_class="HIGH", variant="baseline")
        events.append(dict(row, event_id=f"{i}-a", event_type="pick_complete", event_at_utc=pick.isoformat()))
        if wait is not None:
            pack = pick + timedelta(minutes=wait)
            events.append(dict(row, event_id=f"{i}-b", event_type="pack_start", event_at_utc=pack.isoformat()))
        if wait and wait > 30:
            defects.append(dict(order_line_id=str(i), primary_reason="Queue"))
    return events, defects


def test_hand_check_and_exactly_thirty():
    events, defects = records([30, 30, 27, 24, 21, 14, 33, 37, 45, 70, None])
    measured = measure(events, defects)
    result = compute(measured, [])
    assert result["baseline"] == dict(order_lines=11, eligible=10, excluded=1, late=4,
                                       late_pct=40.0, median_min=30.0, p90_min=45.0)
    assert result["exclusions"] == {"missing_pack": 1}
    assert result["pareto"] == [dict(primary_reason="Queue", late_lines=4, cumulative_pct=100.0)]


def test_retry_exact_duplicate_and_inverted_records():
    events, defects = records([37, -2])
    events.append(dict(events[0], event_id="retry", event_at_utc="2027-01-04T08:03:00+00:00"))
    events.append(dict(events[0]))
    result = compute(measure(events, defects), [])
    assert result["baseline"]["order_lines"] == 2
    assert result["baseline"]["late"] == 1
    assert result["exclusions"] == {"inverted_pair": 1}


def test_conflicting_duplicates_are_not_silently_removed():
    events, defects = records([37])
    events.append(dict(events[0], event_at_utc="2027-01-04T08:03:00+00:00"))
    with pytest.raises(ValueError, match="Conflicting duplicate"):
        measure(events, defects)


def test_same_mix_targeted_effect_and_precise_change():
    events, defects = records([30, 33, 42, 42, None])
    defects[-1]["primary_reason"] = "Label"
    result = compute(measure(events, defects), [
        dict(scenario="proposed", target_reason="Queue", minutes_saved="15", setup_cost_eur="350")
    ])
    baseline, first = result["scenarios"]
    assert baseline["eligible"] == first["eligible"] == 4
    assert baseline["excluded"] == first["excluded"] == 1
    assert first["late"] == 1
    assert first["change_pp"] == -50
    assert sum(r["late_lines"] for r in result["pareto"]) == baseline["late"]


def test_zero_eligible_and_uncoded():
    events, defects = records([None])
    assert metrics(measure(events, defects))["late_pct"] is None
    events, _ = records([31])
    assert compute(measure(events, []), [])["pareto"][0]["primary_reason"] == "Uncoded"


def test_reproducibility_and_shared_workload(tmp_path):
    fixture, fixture2, out1, out2 = [tmp_path / f"dir{i}" for i in range(4)]
    generate(fixture)
    generate(fixture2)
    assert all(p.read_bytes() == (fixture2 / p.name).read_bytes() for p in fixture.iterdir())
    first, second = run(fixture, out1), run(fixture2, out2)
    assert first == second and all(p.read_bytes() == (out2 / p.name).read_bytes() for p in out1.iterdir())
    assert [r["order_lines"] for r in first["shifts"]] == [n for s in COUNTS for n in s]
    assert first["baseline"]["late"] == 985
    assert first["scenarios"][2]["late"] == 772


def test_cli_runs_outside_repo(tmp_path):
    root = Path(__file__).resolve().parents[1]
    result = subprocess.run([sys.executable, "-m", "src.analyze", "--input", str(root / "data/fixtures"),
                             "--out", str(tmp_path / "report")], cwd=tmp_path,
                            env=dict(os.environ, PYTHONPATH=str(root)),
                            check=True, capture_output=True, text=True)
    assert '"late": 985' in result.stdout
    assert (tmp_path / "report/dmaic-dashboard.svg").is_file()
