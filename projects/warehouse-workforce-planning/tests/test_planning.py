from dataclasses import replace
from datetime import date
from decimal import Decimal as D
from pathlib import Path
import subprocess
import sys
import xml.etree.ElementTree as ET

import pytest

from src.planning import elapsed, evaluate, load, plan, Scenario, summarize

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "data/fixtures"


def test_exact_first_shift():
    shifts, scenarios, rate = load(FIXTURES)
    baseline = evaluate(shifts[0], 0, rate, scenarios[0])
    assert (baseline["required_hours"], baseline["regular_hours"]) == (24, 21)
    assert baseline["required_headcount"] == 4
    assert (baseline["completed_lines"], baseline["carry_out"]) == (420, 60)
    with_ot = evaluate(shifts[0], 0, rate, Scenario("test", "Test", enable_overtime=True))
    assert with_ot["overtime_hours"] == 2
    assert with_ot["overtime_lines"] == 40
    assert with_ot["carry_out"] == 20
    assert with_ot["overtime_cost_eur"] == 72


def test_carry_conservation_and_once():
    shifts, scenarios, rate = load(FIXTURES)
    rows = plan(shifts, scenarios[:1], rate)
    assert rows[1]["carry_in"] == 60
    assert rows[1]["completed_lines"] == 400
    assert rows[1]["carry_out"] == rows[2]["carry_in"] == 0
    assert sum(r["new_lines"] for r in rows) == sum(r["completed_lines"] for r in rows)
    for row in rows:
        assert row["carry_in"] + row["new_lines"] == row["completed_lines"] + row["carry_out"]


def test_zero_volume_and_all_absent():
    shifts, _, rate = load(FIXTURES)
    scenario = Scenario("test", "Test", enable_overtime=True)
    no_work = evaluate(replace(shifts[0], new_lines=0), 0, rate, scenario)
    assert no_work["completed_lines"] == no_work["overtime_hours"] == 0
    assert not no_work["service_risk"]
    nobody = evaluate(replace(shifts[0], absent_headcount=3), 5, rate, scenario)
    assert nobody["regular_hours"] == nobody["overtime_hours"] == 0
    assert nobody["below_coverage_floor"] and nobody["service_risk"]
    assert nobody["carry_out"] == 485


def test_shift_order_and_site_isolation():
    shifts, scenarios, rate = load(FIXTURES)
    s = replace(shifts[0], site="SITE-B", new_lines=0, opening_carryover=5)
    rows = plan(shifts[:2] + [s], scenarios[:1], rate)
    assert rows[2]["carry_in"] == rows[2]["completed_lines"] == 5


def test_overtime_bills_no_unused_capacity():
    shifts, _, rate = load(FIXTURES)
    shift = replace(shifts[0], new_lines=421)
    r = evaluate(shift, 0, rate, Scenario("test", "Test", enable_overtime=True))
    assert r["overtime_hours"] == D("0.05")
    assert r["overtime_cost_eur"] == D("1.80")
    assert r["carry_out"] == 0


def test_overnight_and_daylight_saving():
    zone = "Europe/Berlin"
    assert elapsed(date(2027, 1, 4), "22:00", "06:00", zone)[2] == 8
    assert elapsed(date(2027, 3, 27), "22:00", "06:00", zone)[2] == 7
    assert elapsed(date(2027, 10, 30), "22:00", "06:00", zone)[2] == 9
    with pytest.raises(ValueError, match="Ambiguous"):
        elapsed(date(2027, 10, 31), "02:30", "06:00", zone)


def test_absences_and_peaks_do_not_contaminate_baseline():
    shifts, scenarios, rate = load(FIXTURES)
    rows = plan(shifts, scenarios, rate)
    by_scenario = {r["scenario"]: r for r in summarize(rows)}
    assert by_scenario["baseline"]["new_lines"] == 4085
    assert by_scenario["baseline"]["worst_shift_backlog"] == 90
    assert by_scenario["absence"]["end_backlog"] == 25
    assert by_scenario["peak"]["end_backlog"] == 909
    assert by_scenario["peak_ot"]["end_backlog"] == 509
    assert by_scenario["flex_am"]["worst_shift_backlog"] == 60
    assert by_scenario["flex_am"]["labor_cost_eur"] - by_scenario["baseline"]["labor_cost_eur"] == 168


def test_cli_repeatability(tmp_path):
    a, b = tmp_path / "a", tmp_path / "b"
    for dest in (a, b):
        subprocess.run([sys.executable, "-m", "src.run", "--input", str(FIXTURES),
                        "--output", str(dest)], cwd=ROOT, check=True)
    for name in ("scenario_summary.csv", "shift_capacity.csv", "shift_heatmap.svg"):
        assert (a / name).read_bytes() == (b / name).read_bytes() == (ROOT / "reports" / name).read_bytes()
    assert "svg" in ET.parse(a / "shift_heatmap.svg").getroot().tag
