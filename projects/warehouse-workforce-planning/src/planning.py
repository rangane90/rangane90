"""Reproducible, integer-line workload and group-level capacity planning."""
from __future__ import annotations

import csv
from collections import defaultdict
from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta
from decimal import Decimal as D, ROUND_CEILING
from pathlib import Path
from zoneinfo import ZoneInfo


def read(folder, filename):
    with (Path(folder) / filename).open(newline="", encoding="utf-8") as file:
        return list(csv.DictReader(file))


def keyed(rows):
    result = {}
    for row in rows:
        key = tuple(row[f] for f in ("site", "date", "shift"))
        if any(not item for item in key) or key in result:
            raise ValueError(f"Duplicate or empty shift key: {key}")
        result[key] = row
    if not result:
        raise ValueError("No shifts")
    return result


def aware(local, zone):
    a = local.replace(tzinfo=zone, fold=0)
    b = local.replace(tzinfo=zone, fold=1)
    if a.utcoffset() != b.utcoffset():
        raise ValueError(f"Ambiguous or nonexistent shift boundary: {local} ({zone})")
    return a.astimezone(UTC)


def elapsed(day, start_local, end_local, timezone):
    start_time, end_time = time.fromisoformat(start_local), time.fromisoformat(end_local)
    if start_time == end_time:
        raise ValueError("Identical shift start and end")
    zone = ZoneInfo(timezone)
    finish_day = day + timedelta(days=int(end_time < start_time))
    start = aware(datetime.combine(day, start_time), zone)
    finish = aware(datetime.combine(finish_day, end_time), zone)
    return start, finish, D(int((finish - start).total_seconds())) / 3600


@dataclass(frozen=True)
class Scenario:
    scenario: str
    label: str
    volume_multiplier: D = D("1")
    extra_absence: int = 0
    enable_overtime: bool = False
    target: tuple | None = None

    extra_headcount: int = 0

    def applies(self, key):
        return self.target is None or self.target == key


@dataclass(frozen=True)
class Shift:
    site: str
    date: str
    shift: str
    start: datetime
    finish: datetime
    elapsed_hours: D
    break_minutes: int
    minimum_headcount: int
    new_lines: int
    opening_carryover: int
    scheduled_headcount: int
    absent_headcount: int
    productive_share: D
    overtime_cap: D
    regular_rate: D
    overtime_rate: D

    @property
    def key(self):
        return (self.site, self.date, self.shift)

    def validate(self):
        if not (0 <= self.absent_headcount <= self.scheduled_headcount):
            raise ValueError(f"Invalid scheduled/absent headcount: {self.key}")
        if not (0 <= self.productive_share <= 1):
            raise ValueError(f"Invalid productive share: {self.key}")
        if not (0 <= self.break_minutes < self.elapsed_hours * 60):
            raise ValueError(f"Invalid break: {self.key}")
        if min(self.minimum_headcount, self.new_lines, self.opening_carryover,
               self.overtime_cap, self.regular_rate, self.overtime_rate) < 0:
            raise ValueError(f"Negative shift input: {self.key}")


def load(folder):
    calendar, workload, staffing = (
        keyed(read(folder, f)) for f in ("shift_calendar.csv", "workload.csv", "staffing.csv")
    )
    if set(calendar) != set(workload) or set(calendar) != set(staffing):
        raise ValueError("Calendar, workload and staffing must have identical shift keys")
    shifts = []
    for key, row in calendar.items():
        w, s = workload[key], staffing[key]
        start, finish, hours = elapsed(date.fromisoformat(key[1]), row["start_local"],
                                      row["end_local"], row["timezone"])
        shift = Shift(*key, start, finish, hours, int(row["break_minutes"]),
                      int(row["minimum_headcount"]), int(w["new_lines"]),
                      int(w["opening_carryover"]), int(s["scheduled_headcount"]),
                      int(s["absent_headcount"]), D(s["productive_share"]),
                      D(s["overtime_cap_hours"]), D(s["regular_eur_per_hour"]),
                      D(s["overtime_eur_per_hour"]))
        shift.validate()
        shifts.append(shift)
    shifts.sort(key=lambda s: (s.site, s.start))
    prior = {}
    for shift in shifts:
        if shift.site in prior:
            if prior[shift.site] > shift.start:
                raise ValueError(f"Overlapping shifts at {shift.site}")
            if shift.opening_carryover:
                raise ValueError(f"Opening carryover only allowed in first shift at {shift.site}")
        prior[shift.site] = shift.finish
    rate_rows = read(folder, "rates.csv")
    if len(rate_rows) != 1 or rate_rows[0]["operation"] != "pick_pack":
        raise ValueError("Exactly one pick_pack rate is required")
    rate = D(rate_rows[0]["lines_per_person_hour"])
    if rate <= 0:
        raise ValueError("Productivity rate must be positive")
    scenarios = []
    for row in read(folder, "scenarios.csv"):
        key = tuple(row[f"target_{f}"] for f in ("site", "date", "shift"))
        target = key if any(key) else None
        if target and target not in calendar:
            raise ValueError(f"Unknown scenario target: {target}")
        scenario = Scenario(row["scenario"], row["label"], D(row["volume_multiplier"]),
                            int(row["extra_absence"]), bool(int(row["enable_overtime"])), target,
                            int(row["extra_headcount"]))
        if (min(scenario.volume_multiplier, scenario.extra_absence, scenario.extra_headcount) < 0
                or row["enable_overtime"] not in {"0", "1"}
                or not scenario.scenario or not scenario.label):
            raise ValueError("Invalid scenario")
        scenarios.append(scenario)
    ids = {s.scenario for s in scenarios}
    if len(ids) != len(scenarios) or "baseline" not in ids:
        raise ValueError("Scenario IDs must be unique and include baseline")
    return shifts, scenarios, rate


def ceil(number):
    return int(number.to_integral_value(rounding=ROUND_CEILING))


def evaluate(shift, carry_in, rate, scenario):
    targeted = scenario.applies(shift.key)
    # The multiplier is scenario-wide; the target scopes attendance/OT changes.
    new_lines = ceil(shift.new_lines * scenario.volume_multiplier)
    additional_absence = scenario.extra_absence if targeted else 0
    flex = scenario.extra_headcount if targeted else 0
    available = shift.scheduled_headcount + flex - shift.absent_headcount - additional_absence
    if available < 0:
        raise ValueError(f"Scenario removes more workers than scheduled: {shift.key}")
    paid_hours = shift.elapsed_hours - D(shift.break_minutes) / 60
    effective_per_person = paid_hours * shift.productive_share
    regular_hours = available * effective_per_person
    total_lines = new_lines + carry_in
    required_hours = D(total_lines) / rate
    required_headcount = ceil(required_hours / effective_per_person) if effective_per_person else (
        None if total_lines else 0
    )
    regular_lines = min(total_lines, int(regular_hours * rate))
    deficit = total_lines - regular_lines
    # OT cap is a group total; no OT credit if nobody is present.
    ot_lines = (min(deficit, int(shift.overtime_cap * rate))
                if targeted and scenario.enable_overtime and available else 0)
    ot_hours = D(ot_lines) / rate
    completed = regular_lines + ot_lines
    carry_out = total_lines - completed
    floor_gap = max(0, shift.minimum_headcount - available)
    return dict(scenario=scenario.scenario, label=scenario.label, site=shift.site,
                date=shift.date, shift=shift.shift, shift_start_utc=shift.start.isoformat(),
                new_lines=new_lines, carry_in=carry_in, required_hours=required_hours,
                available_headcount=available, minimum_headcount=shift.minimum_headcount,
                required_headcount=required_headcount, below_coverage_floor=bool(floor_gap),
                regular_hours=regular_hours, overtime_hours=ot_hours,
                regular_lines=regular_lines, overtime_lines=ot_lines, completed_lines=completed,
                carry_out=carry_out, service_risk=bool(carry_out or floor_gap),
                regular_cost_eur=available * paid_hours * shift.regular_rate,
                overtime_cost_eur=ot_hours * shift.overtime_rate,
                labor_cost_eur=available * paid_hours * shift.regular_rate
                               + ot_hours * shift.overtime_rate)


def plan(shifts, scenarios, rate):
    rows = []
    for scenario in scenarios:
        carry = {}
        for shift in shifts:
            row = evaluate(shift, carry.get(shift.site, shift.opening_carryover), rate, scenario)
            rows.append(row)
            carry[shift.site] = row["carry_out"]
    return rows


def summarize(rows):
    groups = defaultdict(list)
    for row in rows:
        groups[row["scenario"]].append(row)
    result = []
    for scenario, group in groups.items():
        latest = {r["site"]: r for r in group}
        result.append(dict(
            scenario=scenario, label=group[0]["label"], new_lines=sum(r["new_lines"] for r in group),
            completed_lines=sum(r["completed_lines"] for r in group),
            end_backlog=sum(r["carry_out"] for r in latest.values()),
            worst_shift_backlog=max(r["carry_out"] for r in group),
            flagged_shifts=sum(r["service_risk"] for r in group),
            overtime_hours=sum(r["overtime_hours"] for r in group),
            overtime_cost_eur=sum(r["overtime_cost_eur"] for r in group),
            labor_cost_eur=sum(r["labor_cost_eur"] for r in group),
        ))
    return result


def write_csv(path, rows):
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow({k: str(v.quantize(D("0.01"))) if isinstance(v, D) else v
                             for k, v in row.items()})
