from datetime import date
import hashlib
from pathlib import Path
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET

import pytest

from src.controls import run
from src.schedule import Calendar, Status, Work, evm, solve

DATA = Path(__file__).resolve().parents[1] / 'data' / 'fixtures'


def cpm(tasks):
    activities = {k: Work(k, '', k, n, 0) for k, n in tasks.items()}
    links = [('START', 'A'), ('START', 'B'), ('A', 'C'), ('B', 'C'), ('C', 'FINISH')]
    return activities, links


@pytest.mark.parametrize('a,b,finish', [(5, 3, 9), (7, 3, 11), (5, 5, 9)])
def test_parallel_branches(a, b, finish):
    activities, links = cpm(dict(START=0, A=a, B=b, C=4, FINISH=0))
    schedule = solve(activities, links, 'START', 'FINISH')
    assert schedule['FINISH'].finish == finish
    assert schedule['B'].float_days == max(0, a-b)


def test_reject_cycle_with_otherwise_closed_endpoints():
    activities, links = cpm(dict(START=0, A=5, B=3, C=4, FINISH=0))
    with pytest.raises(ValueError, match='cycle'):
        solve(activities, [*links, ('C', 'B')], 'START', 'FINISH')


def test_reject_missing_activity_and_open_end():
    items, links = cpm(dict(START=0, A=5, B=3, C=4, FINISH=0))
    with pytest.raises(ValueError, match='unknown'):
        solve(items, [*links, ('C', 'MISSING')], 'START', 'FINISH')
    with pytest.raises(ValueError, match='open'):
        solve(items, links[:-1], 'START', 'FINISH')


def test_data_date_and_actuals():
    activities, links = cpm(dict(START=0, A=5, B=3, C=4, FINISH=0))
    status = {'START': Status(0, 0, 1, 0), 'A': Status(1, None, .5, 2)}
    s = solve(activities, links, 'START', 'FINISH', data_date=4, status=status)
    assert (s['A'].start, s['A'].finish, s['A'].float_days) == (1, 6, None)
    assert s['B'].start == 4 and s['C'].start == 7


def test_reject_invalid_status():
    activities, links = cpm(dict(START=0, A=5, B=3, C=4, FINISH=0))
    status = {'START': Status(0, 0, 1, 0), 'A': Status(4, 3, 1, 0)}
    with pytest.raises(ValueError, match='completed'):
        solve(activities, links, 'START', 'FINISH', data_date=5, status=status)
    with pytest.raises(ValueError, match='predecessor'):
        solve(activities, links, 'START', 'FINISH', data_date=5, status={'A': Status(0, 3, 1, 0)})


def test_workday_conversion():
    cal = Calendar([date(2027, 1, 8), date(2027, 1, 11)], date(2027, 1, 8))
    assert cal.at(1) == '2027-01-11'
    with pytest.raises(ValueError, match='working calendar'):
        cal.pos('2027-01-09')


def test_earned_value_hand_check():
    r = evm(10000, 8000, 9000)
    assert r['sv_eur'] == -2000 and r['cv_eur'] == -1000
    assert r['spi'] == .8 and round(r['cpi'], 2) == .89
    assert evm(0, 0, 0)['spi'] is None and evm(0, 0, 0)['cpi'] is None


def test_demo_cutoff_budget_and_gating(tmp_path):
    checked = {p.name: hashlib.sha256(p.read_bytes()).digest() for p in DATA.glob('baseline*.csv')}
    r = run(DATA, tmp_path)
    assert r['baseline_finish'] == '2027-02-08' and r['current_finish'] == '2027-02-11'
    assert r['bac_eur'] == 91_000
    assert r['evm']['pv_eur'] == 24_167 and r['evm']['ev_eur'] == 23_625 and r['evm']['ac_eur'] == 26_000
    rows = {x['scenario_id']: x for x in r['scenarios']}
    assert rows['resequence']['days_recovered'] == 3 and rows['resequence']['incremental_cost_eur'] == 1800
    assert rows['resequence']['finish_if_po_one_day_later'] == '2027-02-08'
    assert rows['expedite']['finish_if_po_one_day_later'] == '2027-02-09'
    assert checked == {p.name: hashlib.sha256(p.read_bytes()).digest() for p in DATA.glob('baseline*.csv')}


def test_cli_reproduces_evidence(tmp_path):
    subprocess.run([sys.executable, '-m', 'src.controls', '--data', str(DATA), '--output', str(tmp_path)],
                   check=True)
    evidence = DATA.parents[1] / 'reports'
    for f in tmp_path.iterdir():
        assert f.read_bytes() == (evidence / f.name).read_bytes()
        if f.suffix == '.svg':
            ET.parse(f)
    assert '<h2>Recovery options</h2>' in (tmp_path / 'index.html').read_text(encoding='utf-8')


def test_refuse_mutated_approved_plan(tmp_path):
    copied = tmp_path / 'fixtures'
    shutil.copytree(DATA, copied)
    with pytest.raises(ValueError, match='refusing to overwrite'):
        run(copied, tmp_path / 'out', freeze=True)
    with (copied / 'baseline_schedule.csv').open('a') as f:
        f.write('NOW,2027-01-04,2027-01-04,2027-01-04,2027-01-04,0\n')
    with pytest.raises(ValueError, match='differs from approved baseline'):
        run(copied, tmp_path / 'out')
