"""Reproduce the published schedule, recovery analysis, and earned-value dashboard."""
import argparse
import csv
from collections import defaultdict
from datetime import date
from decimal import Decimal
import json
from pathlib import Path

from .schedule import Calendar, Status, Work, evm, solve
from .render import build_dashboard


def read_csv(path):
    with path.open(encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f))


def write_csv(path, rows):
    with path.open('w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def indexed(rows, key):
    result = {}
    for row in rows:
        k = key(row)
        if k in result:
            raise ValueError(f'duplicate key: {k}')
        result[k] = row
    return result


def euro(value):
    money = Decimal(value)
    if not money.is_finite() or money < 0:
        raise ValueError(f'invalid nonnegative EUR amount: {value}')
    if money != money.to_integral_value():
        raise ValueError('fixture amount must be in whole EUR')
    return int(money)


def make_period_plan(baseline, items, cal):
    for a, slot in baseline.items():
        w = items[a]
        if w.budget and not w.duration:
            raise ValueError(f'{a}: budget on a zero-duration milestone')
        for d in range(slot.start, slot.finish):
            q, r = divmod(w.budget, w.duration)
            yield {'activity_id': a, 'period_date': cal.at(d), 'planned_eur': q + int(d - slot.start < r)}


def run(data, output, *, freeze=False):
    cfg = json.loads((data / 'config.json').read_text(encoding='utf-8'))
    load = lambda name: read_csv(data / (name + '.csv'))
    calendar = indexed(load('calendar'), lambda r: date.fromisoformat(r['date']))
    if any(r['workday_flag'] not in {'0', '1'} for r in calendar.values()):
        raise ValueError('invalid workday flag')
    cal = Calendar([d for d, r in calendar.items() if r['workday_flag'] == '1'],
                   date.fromisoformat(cfg['project_start']))
    raw_works = indexed(load('activities'), lambda r: r['activity_id'])
    if len({r['calendar_id'] for r in raw_works.values()}) != 1:
        raise ValueError('expected one working calendar')
    items = {}
    for a, r in raw_works.items():
        dur = int(r['duration_workdays'])
        if r['milestone_flag'] != str(int(dur == 0)):
            raise ValueError(f'{a}: duration disagrees with milestone flag')
        items[a] = Work(a, r['wbs_id'], r['name'], dur, euro(r['baseline_budget_eur']))
    links = [(r['predecessor_id'], r['successor_id']) for r in load('links')]
    start, finish = cfg['start_activity'], cfg['finish_activity']
    status_day = cal.pos(cfg['status_date'])
    baseline = solve(items, links, start, finish)
    network_material_date = cal.pos(cfg['baseline_material_date'])
    frozen = list(make_period_plan(baseline, items, cal))
    frozen_dates = [{'activity_id': a, 'early_start': cal.at(t.start), 'early_finish': cal.at(t.finish),
                     'late_start': cal.at(t.late_start), 'late_finish': cal.at(t.late_finish),
                     'total_float_days': t.float_days} for a, t in baseline.items()]
    approved_inputs = {'period_plan': frozen, 'baseline_schedule': frozen_dates}
    if freeze:
        if any((data / (name + '.csv')).exists() for name in approved_inputs):
            raise ValueError('refusing to overwrite an approved period plan or schedule')
        for name, rows in approved_inputs.items():
            write_csv(data / (name + '.csv'), rows)
    for name, rows in approved_inputs.items():
        expected = [{k: str(v) for k, v in r.items()} for r in rows]
        if load(name) != expected:
            raise ValueError('project network/budget differs from approved baseline; rebaseline outside this demo')
    plan = load('period_plan')
    snapshots = defaultdict(dict)
    for (day, a), r in indexed(load('status'), lambda r: (cal.pos(r['status_date']), r['activity_id'])).items():
        if a not in items:
            raise ValueError(f'unknown status activity {a}')
        snapshots[day][a] = Status(cal.pos(r['actual_start']), cal.pos(r['actual_finish'])
                                   if r['actual_finish'] else None, float(r['physical_progress']),
                                   int(r['remaining_duration']))
    if status_day not in snapshots:
        raise ValueError('no status snapshot at requested cutoff')
    tx = indexed(load('cost_transactions'), lambda r: r['transaction_id'])
    for r in tx.values():
        if r['activity_id'] not in items:
            raise ValueError('unknown cost activity')
        date.fromisoformat(r['posting_date'])
        euro(r['actual_eur'])
    # Status is start-of-day for work; postings dated the cutoff are included in AC.
    # Such postings can be accrued invoices for work performed previously.
    def by_activity(day):
        period = cal.at(day)
        recorded = snapshots.get(day, {})
        pv, ac = defaultdict(int), defaultdict(int)
        for r in plan:
            if r['period_date'] < period:
                pv[r['activity_id']] += euro(r['planned_eur'])
        for r in tx.values():
            if r['posting_date'] <= period:
                ac[r['activity_id']] += euro(r['actual_eur'])
        return {a: (pv[a], int(round(Decimal(str(recorded[a].earned)) * items[a].budget))
                    if a in recorded else 0, ac[a]) for a in items}
    for day, mapping in snapshots.items():
        solve(items, links, start, finish, data_date=day, status=mapping)
    curve = [{'status_date': cal.at(day), **evm(*map(sum, zip(*by_activity(day).values())))} for day in sorted(snapshots)
             if day <= status_day]
    wbs = defaultdict(list)
    for a, triplet in by_activity(status_day).items():
        wbs[items[a].wbs.split('.')[0]].append(triplet)
    work_package_values = [{'wbs_group': group, **evm(*map(sum, zip(*parts)))} for group, parts in sorted(wbs.items())]

    forecasts = {}
    for s, frame in indexed(load('risk_scenarios'), lambda r: r['scenario_id']).items():
        a = frame['activity_id']
        if a not in items or raw_works[a]['po_id'] != frame['po_id'] or frame['po_id'] != cfg['po_id']:
            raise ValueError('scenario does not map to the configured PO')
        if items[a].duration or baseline[a].finish != network_material_date:
            raise ValueError('approved network material milestone disagrees with configured PO')
        received = cal.pos(frame['material_date'])
        if received - network_material_date != int(frame['working_day_delay']):
            raise ValueError('scenario delay does not match stated material date')
        variant_links = list(links)
        if frame['drop_link']:
            variant_links.remove(tuple(frame['drop_link'].split(':')))
        timing = solve(items, variant_links, start, finish, data_date=status_day, status=snapshots[status_day],
                       constraints={a: received})
        sensitivity = solve(items, variant_links, start, finish, data_date=status_day, status=snapshots[status_day],
                            constraints={a: received + 1})
        forecasts[s] = (frame, timing, sensitivity[finish].finish)
    current = forecasts['current'][1]
    expected_end = current[finish].finish
    base_end = baseline[finish].finish
    scenarios = [
        {'scenario_id': s, 'material_date': frame['material_date'], 'finish_date': cal.at(timing[finish].finish),
         'days_vs_baseline': timing[finish].finish - base_end, 'days_recovered': expected_end - timing[finish].finish,
         'incremental_cost_eur': euro(frame['incremental_cost_eur']), 'finish_if_po_one_day_later': cal.at(stress),
         'meets_target': 'Yes' if timing[finish].finish <= cal.pos(cfg['milestone_target']) else 'No',
         'rationale': frame['rationale']}
        for s, (frame, timing, stress) in forecasts.items()
    ]
    baseline_date_rows = []
    for a, item in items.items():
        b, c = baseline[a], current[a]
        status = snapshots[status_day].get(a)
        baseline_date_rows.append({
            'activity_id': a, 'wbs': item.wbs, 'activity': item.name,
            'baseline_start': cal.at(b.start), 'baseline_finish': cal.at(b.finish),
            'baseline_late_start': cal.at(b.late_start), 'baseline_late_finish': cal.at(b.late_finish),
            'baseline_float': b.float_days, 'baseline_budget_eur': item.budget,
            'actual_start': cal.at(status.start) if status else '',
            'actual_finish': cal.at(status.finish) if status and status.finish is not None else '',
            'forecast_start': cal.at(c.start), 'forecast_finish': cal.at(c.finish),
            'forecast_late_start': cal.at(c.late_start) if c.late_start is not None else '',
            'forecast_late_finish': cal.at(c.late_finish) if c.late_finish is not None else '',
            'forecast_float': c.float_days, 'forecast_critical_remaining': 'Yes' if c.float_days == 0 else
            '' if c.float_days is None else 'No'
        })
    output.mkdir(parents=True, exist_ok=True)
    write_csv(output / 'activity_schedule.csv', baseline_date_rows)
    write_csv(output / 'recovery_options.csv', scenarios)
    write_csv(output / 'weekly_earned_value.csv', curve)
    write_csv(output / 'work_package_costs.csv', work_package_values)
    build_dashboard(output, cfg, cal, items, baseline, current, curve, scenarios, baseline_date_rows)
    return {'baseline_finish': cal.at(base_end), 'current_finish': cal.at(expected_end),
            'status_date': cfg['status_date'], 'bac_eur': sum(w.budget for w in items.values()),
            'schedule': baseline_date_rows, 'scenarios': scenarios, 'evm': curve[-1]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data', type=Path, default=Path('data/fixtures'))
    parser.add_argument('--output', type=Path, default=Path('reports'))
    parser.add_argument('--freeze-new-period-plan', action='store_true', help='initialize a new, empty plan only')
    args = parser.parse_args()
    result = run(args.data, args.output, freeze=args.freeze_new_period_plan)
    summary = {k: v for k, v in result.items() if k not in ('schedule', 'scenarios')}
    print(json.dumps(summary, indent=2))


if __name__ == '__main__':
    main()
