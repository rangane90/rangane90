"""Workday calendar, deterministic CPM passes, and status-based rescheduling."""
from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True)
class Work:
    id: str
    wbs: str
    name: str
    duration: int
    budget: int


@dataclass(frozen=True)
class Status:
    start: int
    finish: int | None
    earned: float
    remaining: int


@dataclass(frozen=True)
class Timing:
    start: int
    finish: int
    late_start: int | None
    late_finish: int | None

    @property
    def float_days(self):
        return None if self.late_start is None else self.late_start - self.start


def solve(activities, links, start_id, finish_id, *, data_date=0, status=None, constraints=None):
    """Use a finish-exclusive workday index: 0 + 5 = day 5."""
    status, constraints = status or {}, constraints or {}
    if start_id == finish_id or {start_id, finish_id} - activities.keys():
        raise ValueError('distinct start and finish milestone IDs are required')
    if activities[start_id].duration or activities[finish_id].duration:
        raise ValueError('start and finish must be zero-duration milestones')
    if (status.keys() | constraints.keys()) - activities.keys():
        raise ValueError('unknown activity in status or constraints')
    if len(set(links)) != len(links):
        raise ValueError('duplicate relationship')
    preds = {key: set() for key in activities}
    succ = {key: set() for key in activities}
    for a, b in links:
        if a not in activities or b not in activities:
            raise ValueError(f'unknown activity in link {a} -> {b}')
        preds[b].add(a)
        succ[a].add(b)
    if {a for a in activities if not preds[a]} != {start_id}:
        raise ValueError('open start or missing/cyclic network')
    if {a for a in activities if not succ[a]} != {finish_id}:
        raise ValueError('open finish or missing/cyclic network')
    if any(w.duration < 0 or w.budget < 0 for w in activities.values()):
        raise ValueError('negative duration or budget')

    known = {}
    order = []
    remaining = set(activities)
    while remaining:
        ready = sorted(a for a in remaining if preds[a] <= known.keys())
        if not ready:
            raise ValueError('cycle in activity network')
        for a in ready:
            item = activities[a]
            s = status.get(a)
            pred_finish = max((known[p][1] for p in preds[a]), default=0)
            if s:
                if any(p not in status or status[p].finish is None for p in preds[a]):
                    raise ValueError(f'{a}: actual start before predecessor completed')
                if (
                    not (max(pred_finish, constraints.get(a, 0)) <= s.start <= data_date)
                    or not 0 <= s.earned <= 1 or s.remaining < 0
                ):
                    raise ValueError(f'{a}: conflicting actual start, progress, or duration')
                if s.finish is not None:
                    if not s.start <= s.finish <= data_date or s.earned != 1 or s.remaining:
                        raise ValueError(f'{a}: conflicting completed status')
                    known[a] = (s.start, s.finish)
                else:
                    if item.duration == 0 or s.earned == 1 or s.remaining == 0:
                        raise ValueError(f'{a}: invalid in-progress status')
                    known[a] = (s.start, data_date + s.remaining)
            else:
                start = max(pred_finish, constraints.get(a, 0), data_date)
                known[a] = (start, start + item.duration)
        order.extend(ready)
        remaining.difference_update(ready)

    timing = {}
    project_finish = known[finish_id][1]
    for a in reversed(order):
        if a in status:
            timing[a] = Timing(*known[a], None, None)
            continue
        late_finish = min((timing[b].late_start for b in succ[a]), default=project_finish)
        timing[a] = Timing(*known[a], late_finish - activities[a].duration, late_finish)
    return {a: timing[a] for a in order}


def evm(pv, ev, ac):
    return {'pv_eur': pv, 'ev_eur': ev, 'ac_eur': ac, 'sv_eur': ev - pv, 'cv_eur': ev - ac,
            'spi': None if pv == 0 else round(ev / pv, 4),
            'cpi': None if ac == 0 else round(ev / ac, 4)}


class Calendar:
    def __init__(self, workdays, first):
        self.days = sorted(set(d for d in workdays if d >= first))
        if not self.days or first != self.days[0]:
            raise ValueError('project start must be a workday')
        self.positions = {d: i for i, d in enumerate(self.days)}

    def pos(self, value):
        day = date.fromisoformat(value)
        if day not in self.positions:
            raise ValueError(f'{value} is outside the project working calendar')
        return self.positions[day]

    def at(self, day):
        if not 0 <= day < len(self.days):
            raise ValueError('schedule exceeds supplied project calendar')
        return self.days[day].isoformat()
