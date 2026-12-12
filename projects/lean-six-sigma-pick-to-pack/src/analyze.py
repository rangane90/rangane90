"""Measure pick-to-pack and model a matched-mix intervention."""
import argparse
import csv
import gzip
import json
import math
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from html import escape
from pathlib import Path
from statistics import median

from .fixtures import write_csv

LIMIT = 30
PILOT_TRIGGER = 20.0


def read(path):
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", newline="", encoding="utf-8") as file:
        return list(csv.DictReader(file))


def timestamp(value):
    dt = datetime.fromisoformat(value)
    if dt.utcoffset() != timedelta(0):
        raise ValueError(f"Expected UTC event time, got {value}")
    return dt.astimezone(timezone.utc)


def measure(events, defects):
    groups, seen, reasons = defaultdict(list), {}, {}
    for row in events:
        event_id = row["event_id"]
        if event_id in seen:
            if seen[event_id] != row:
                raise ValueError(f"Conflicting duplicate event ID: {event_id}")
            continue
        seen[event_id] = row
        groups[row["order_line_id"]].append(row)
    for row in defects:
        line, reason = row["order_line_id"], row["primary_reason"].strip()
        if not reason:
            raise ValueError(f"Empty primary defect reason for {line}")
        if line in reasons and reasons[line] != reason:
            raise ValueError(f"Conflicting primary defect reasons for {line}")
        reasons[line] = reason
    if missing := reasons.keys() - groups.keys():
        raise ValueError(f"Orphan defect lines: {sorted(missing)}")
    output = []
    for line, rows in sorted(groups.items()):
        tags = {(r["site"], r["shift_date"], r["shift"], r["volume_class"], r["variant"]) for r in rows}
        if len(tags) != 1:
            raise ValueError(f"Inconsistent shift metadata for {line}")
        site, shift_date, shift, volume_class, variant = tags.pop()
        if variant != "baseline":
            raise ValueError(f"Expected baseline source variant for {line}")
        pair = defaultdict(list)
        for row in rows:
            pair[row["event_type"]].append(timestamp(row["event_at_utc"]))
        pick = min(pair["pick_complete"], default=None)
        pack = min(pair["pack_start"], default=None)
        minutes = (pack - pick).total_seconds() / 60 if pick and pack else None
        excluded = ("missing_pick" if pick is None else "missing_pack" if pack is None
                    else "inverted_pair" if minutes < 0 else "")
        late = not excluded and minutes > LIMIT
        output.append(dict(order_line_id=line, site=site, shift_date=shift_date, shift=shift,
                           volume_class=volume_class, wait_minutes=minutes if not excluded else None,
                           exclusion_reason=excluded, late=late,
                           primary_reason=(reasons.get(line, "Uncoded") if late else "")))
    return output


def metrics(rows):
    waits = sorted(r["wait_minutes"] for r in rows if not r["exclusion_reason"])
    count = len(waits)
    late = sum(m > LIMIT for m in waits)
    return dict(order_lines=len(rows), eligible=count, excluded=len(rows)-count, late=late,
                late_pct=round(100*late/count, 2) if count else None,
                median_min=median(waits) if count else None,
                p90_min=waits[math.ceil(0.9*count)-1] if count else None)


def compute(rows, assumptions):
    baseline = metrics(rows)
    pareto, grouped = Counter(), defaultdict(list)
    for row in rows:
        if row["late"]:
            pareto[row["primary_reason"]] += 1
        grouped[row["site"], row["shift_date"], row["shift"], row["volume_class"]].append(row)
    accumulated = 0
    ranked = []
    for reason, count in sorted(pareto.items(), key=lambda p: (-p[1], p[0])):
        accumulated += count
        ranked.append(dict(primary_reason=reason, late_lines=count,
                           cumulative_pct=round(100*accumulated/baseline["late"], 2)))
    shifts = [dict(site=site, shift_date=date, shift=shift, volume_class=volume, **metrics(group))
              for (site, date, shift, volume), group in sorted(grouped.items())]
    scenarios = [dict(scenario="baseline", target_reason="", minutes_saved=0, setup_cost_eur=0,
                      **baseline, change_pp=0 if baseline["eligible"] else None)]
    for case in assumptions:
        reduction, cost = int(case["minutes_saved"]), float(case["setup_cost_eur"])
        if reduction < 0 or cost < 0:
            raise ValueError("Scenario cost and reduction must be nonnegative")
        # Never change membership, shifts, volume mix or exclusions; only alter waits.
        adjusted = [dict(r, wait_minutes=max(0, r["wait_minutes"]-reduction))
                    if r["late"] and r["primary_reason"] == case["target_reason"] else r for r in rows]
        result = metrics(adjusted)
        pp = (round(100*(result["late"]-baseline["late"])/baseline["eligible"], 2)
              if baseline["eligible"] else None)
        scenarios.append(dict(scenario=case["scenario"], target_reason=case["target_reason"],
                              minutes_saved=reduction, setup_cost_eur=cost, **result, change_pp=pp))
    exclusion = Counter(r["exclusion_reason"] for r in rows if r["exclusion_reason"])
    return dict(baseline=baseline, scenarios=scenarios, pareto=ranked, shifts=shifts,
                exclusions=dict(sorted(exclusion.items())))


def report_svg(result):
    base = result["baseline"]
    proposed = next((r for r in result["scenarios"] if r["scenario"] == "proposed"), result["scenarios"][0])
    def pct(x):
        return "N/A" if x is None else f"{x:.2f}%"
    elements = []
    def label(x, y, s, size=17, fill="#233852", weight=500):
        elements.append(f'<text x="{x}" y="{y}" font-family="DejaVu Sans,sans-serif" font-size="{size}" fill="{fill}" font-weight="{weight}">{escape(str(s))}</text>')
    def rect(x,y,w,h,fill,r=8):
        elements.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}"/>')
    rect(0,0,1100,675,"#eef1f5",0)
    rect(0,0,1100,150,"#172e46",0)
    label(42,40,"RHEINWERK INDUSTRIAL  /  OPERATIONS EXCELLENCE",15,"#a9d9d4",700)
    label(42,91,"Where pick-to-pack breaks down",38,"#ffffff",700)
    label(42,125,"DMAIC case  ·  SITE-A  ·  04–08 Jan 2027  ·  Synthetic demonstration",16,"#d4e4ee")
    for x, title, value, meta in [
       (42,"LATE HANDOFFS",pct(base["late_pct"]), f'{base["late"]:,} late / {base["eligible"]:,} eligible'),
       (389,"PROPOSED PILOT",pct(proposed["late_pct"]), f'{proposed["change_pp"]} percentage points · simulated'),
       (736,"DATA EXCLUSIONS",str(base["excluded"]), f'{base["order_lines"]:,} total synthetic lines'),
    ]:
        rect(x,173,323,115,"#ffffff")
        label(x+20,202,title,13,"#376f72",700)
        label(x+20,243,value,30,"#172e46",700)
        label(x+20,267,meta,13)
    rect(42,311,1017,292,"#ffffff")
    label(62,350,"Late handoffs by primary reason",21,"#172e46",700)
    label(62,377,"Frequency Pareto                 ·                 Each late line has one primary reason.",14)
    max_count=max((r["late_lines"] for r in result["pareto"]),default=1)
    label(779,405,"LINES",12,"#376f72",700)
    label(854,405,"CUMULATIVE",12,"#376f72",700)
    for i, record in enumerate(result["pareto"][:5]):
        y=426+i*34
        label(62,y+16,record["primary_reason"],14)
        rect(312,y,record["late_lines"]/max_count*455,21,"#287a78" if i ==0 else "#75a8ab",4)
        label(781,y+16,record["late_lines"],14)
        label(862,y+16,f'{record["cumulative_pct"]:.1f}%',14)
    label(45,638,"Next decision: pilot a dedicated staging lane. Validate the assumed effect before rolling out.",16,"#172e46",700)
    return '<svg xmlns="http://www.w3.org/2000/svg" width="1100" height="675" viewBox="0 0 1100 675" role="img" aria-label="Synthetic pick-to-pack DMAIC baseline and scenario with ranked late reasons">'+"".join(elements)+"</svg>\n"


def shift_svg(result):
    width, height = 1000, 390
    left, top, baseline, span = 72, 96, 304, 855
    records = result["shifts"]
    rates = [r["late_pct"] for r in records if r["late_pct"] is not None]
    maximum = max(40, 10 * math.ceil(max(rates, default=0) / 10))
    def y(value):
        return baseline - (baseline - top) * value / maximum
    def t(x, y0, value, size=14, color="#243b53", weight=500, anchor="start"):
        return (f'<text x="{x}" y="{y0}" font-family="DejaVu Sans,sans-serif" '
                f'font-size="{size}" fill="{color}" font-weight="{weight}" text-anchor="{anchor}">'
                f'{escape(str(value))}</text>')
    fragments = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="Baseline late-handoff run chart by shift, with a 20 percent operational action threshold">',
                 '<rect width="1000" height="390" rx="14" fill="#eef1f5"/>',
                 t(36,43,"Shift-to-shift handoff performance",25,weight=700),
                 t(36,69,"Synthetic baseline  ·  20% pilot action threshold is not a statistical control limit",15)]
    for tick in range(0, maximum+1, 10):
        row = y(tick)
        fragments.extend([f'<line x1="{left}" y1="{row}" x2="944" y2="{row}" stroke="#c7d2df"/>',
                          t(59,row+4,f"{tick}%",12,anchor="end")])
    line = y(PILOT_TRIGGER)
    fragments.append(f'<line x1="{left}" y1="{line}" x2="944" y2="{line}" stroke="#934823" stroke-width="2" stroke-dasharray="7 6"/>')
    count = max(1, len(records))
    for i, (prior, current) in enumerate(zip(records, records[1:])):
        if prior["late_pct"] is not None and current["late_pct"] is not None:
            x1, x2 = left+(i+0.5)*span/count, left+(i+1.5)*span/count
            fragments.append(f'<line x1="{x1}" y1="{y(prior["late_pct"])}" x2="{x2}" y2="{y(current["late_pct"])}" stroke="#525c66" stroke-width="2"/>')
    for i, row in enumerate(records):
        x = left+(i+0.5)*span/count
        ceiling = row["late_pct"]
        if ceiling is None:
            continue
        figures = y(ceiling)
        color = "#287a78" if row["volume_class"] == "HIGH" else "#6a82a3"
        fragments.extend([f'<circle cx="{x}" cy="{figures}" r="6" fill="{color}" stroke="#fff" stroke-width="1.5"/>',
                          t(x,figures-12,f"{ceiling:.1f}%",11,weight=700,anchor="middle"),
                          t(x,325,row["shift_date"][-2:]+" "+row["shift"],12,anchor="middle")])
    fragments.extend([t(72,362,"JANUARY 2027   |   Teal: high volume (450+ lines)     Blue: normal volume",14),
                      t(944,362,"Dashed: 20% trigger",14,"#934823",700,"end"), "</svg>"])
    return "".join(fragments)+"\n"


def make_report(result):
    b = result["baseline"]
    lines = ["# Pick-to-pack case report","",
             "Fictional Rheinwerk Industrial | SITE-A | 4–8 January 2027 (Europe/Berlin)","",
             f'{b["late"]:,} of {b["eligible"]:,} eligible lines were late ({b["late_pct"]}%); '
             f'{b["excluded"]} of {b["order_lines"]:,} total lines were excluded. '
             f'Median wait was {b["median_min"]} minutes and P90 was {b["p90_min"]} minutes.',"",
             "## Sensitivity: paired simulation","",
             "| Scenario | Minutes saved on targeted late lines | Late lines | Late rate | Change (pp) | Setup cost (EUR) |",
             "|---|---:|---:|---:|---:|---:|"]
    for row in result["scenarios"]:
        lines.append(f'| {row["scenario"]} | {row["minutes_saved"]} | {row["late"]} | {row["late_pct"]}% | {row["change_pp"]} | {row["setup_cost_eur"]:,.0f} |')
    lines += ["", "All scenarios retain the same order lines, sites, shifts and volumes. Setup cost is an assumption, "
              "not a quote; no savings or causal effect was measured. Do not compare setup cost with avoided late lines "
              "as ROI without a longer validated horizon.",
              "", "## Exclusions", ""]
    lines += [f"- {reason}: {count}" for reason,count in result["exclusions"].items()]
    lines += ["", "See [charter and controls](../docs/charter-and-controls.md) for pilot design, cadence and breach response.", ""]
    return "\n".join(lines)


def run(input_dir, out):
    out.mkdir(parents=True, exist_ok=True)
    compressed = input_dir / "event_log.csv.gz"
    event_path = compressed if compressed.exists() else input_dir / "event_log.csv"
    measurement = measure(read(event_path), read(input_dir / "defect_log.csv"))
    result = compute(measurement, read(input_dir / "intervention_assumptions.csv"))
    columns = ["order_line_id", "site", "shift_date", "shift", "volume_class",
               "wait_minutes", "exclusion_reason", "late", "primary_reason"]
    write_csv(out / "measurement.csv", measurement, columns)
    sample, counts = [], Counter()
    for row in measurement:
        key = (row["shift_date"], row["shift"], row["exclusion_reason"], row["late"])
        if counts[key] < 2:
            sample.append(row)
        counts[key] += 1
    write_csv(out / "measurement-sample.csv", sample, columns)
    write_csv(out / "pareto.csv", result["pareto"], ["primary_reason","late_lines","cumulative_pct"])
    write_csv(out / "shift_breakdown.csv", result["shifts"], ["site", "shift_date", "shift", "volume_class",
                  "order_lines", "eligible", "excluded", "late", "late_pct", "median_min", "p90_min"])
    write_csv(out / "scenario_summary.csv", result["scenarios"])
    (out / "metrics.json").write_text(json.dumps(result, indent=2)+"\n", encoding="utf-8")
    (out / "case-report.md").write_text(make_report(result), encoding="utf-8")
    (out / "dmaic-dashboard.svg").write_text(report_svg(result), encoding="utf-8")
    (out / "shift-run-chart.svg").write_text(shift_svg(result), encoding="utf-8")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=Path("data/fixtures"))
    parser.add_argument("--out", type=Path, default=Path("reports"))
    args = parser.parse_args()
    print(json.dumps(run(args.input, args.out)["baseline"], indent=2))
