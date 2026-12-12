"""Generate offline evidence from the audited calculation, with no external assets."""
from html import escape
from pathlib import Path


def money(n):
    return f'€{n:,.0f}' if n >= 0 else f'−€{abs(n):,.0f}'


def write(path: Path, value: str):
    with path.open('w', encoding='utf-8', newline='\n') as f:
        f.write(value)


def svg(w, h, title, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}"'
            f' role="img" aria-labelledby="title"><title id="title">{escape(title)}</title>'
            '<style>text{font-family:system-ui,Arial,sans-serif}</style>' + ''.join(body) + '</svg>\n')


def txt(x, y, value, *, size=14, color='#182a30', bold=False, anchor='start'):
    return (f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}" text-anchor="{anchor}"'
            f' font-weight="{650 if bold else 400}">{escape(str(value))}</text>')


def rect(x, y, w, h, color, radius=0):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{radius}" fill="{color}"/>'


def milestone(x, y, color):
    return f'<path d="M {x} {y-5} l 5 5 -5 5 -5 -5 Z" fill="{color}"/>'


def gantt(out, cal, items, baseline, current, finish, asof):
    w, h = 1040, 115 + len(items) * 28
    total = max(baseline[finish].finish, current[finish].finish) + 1
    x = lambda day: round(340 + day * 640 / total, 2)
    body = [rect(0, 0, w, h, '#ffffff', 12),
            txt(20, 32, 'Baseline vs. current schedule', size=22, bold=True),
            txt(20, 55, 'Workday axis • weekends excluded • finish dates exclusive', color='#495b62')]
    legend = ((450, 'Approved', '#aebbc4'), (593, 'Forecast', '#166963'), (739, 'Critical remaining', '#a43e25'))
    for lx, label, color in legend:
        body += [rect(lx, 47, 21, 7, color, 3), txt(lx + 29, 55, label, size=13)]
    for d in range(0, total, 5):
        body += [rect(x(d), 92, 1, h - 109, '#dce4e5'), txt(x(d), 85, cal.at(d)[5:], size=12, color='#495b62')]
    body.append(rect(x(asof), 92, 1.5, h - 109, '#132f38'))
    body.append(txt(x(asof) + 4, h - 5, 'Status date', size=11))
    for n, (a, work) in enumerate(items.items()):
        y = 110 + n * 28
        body.append(txt(20, y + 3, f'{work.wbs}  {work.name}', size=14))
        b, c = baseline[a], current[a]
        for timing, lane, color in [(b, -6, '#aebbc4'),
                                    (c, 5, '#a43e25' if c.float_days == 0 else '#166963')]:
            lx = x(timing.start)
            width = max(0, round(x(timing.finish) - lx, 2))
            body.append(rect(lx, y + lane - 3, width, 6, color, 3) if width else milestone(lx, y + lane, color))
    write(out / 'gantt.svg', svg(w, h, 'Schedule baseline and active forecast; exact dates in schedule table', body))


def cost(out, curve):
    w, h = 800, 286
    palette = {'pv_eur': ('Planned value', '#496680'), 'ev_eur': ('Earned value', '#126f69'),
               'ac_eur': ('Actual cost', '#ab4025')}
    ymax = max(5000, ((max(r[k] for r in curve for k in palette) + 4999) // 5000) * 5000)
    x = lambda i: 112 + i * 615 / max(1, len(curve) - 1)
    y = lambda n: 218 - n * 144 / ymax
    body = [rect(0, 0, w, h, '#fff', 12), txt(20, 28, 'Earned-value trend', size=22, bold=True)]
    for i, (k, (label, color)) in enumerate(palette.items()):
        body += [rect(23 + i * 180, 43, 19, 5, color, 2), txt(49 + i * 180, 50, label, size=13)]
        coords = ' '.join(f'{x(j)},{y(r[k])}' for j, r in enumerate(curve))
        body.append(f'<polyline points="{coords}" fill="none" stroke="{color}" stroke-width="2.5"/>')
        for j, r in enumerate(curve):
            body.append(f'<circle cx="{x(j)}" cy="{y(r[k])}" r="4" fill="{color}"/>')
    for i in range(4):
        n = ymax * i / 3
        body += [rect(106, y(n), 627, 0.6, '#aebbc4'), txt(94, y(n) + 4, money(n), size=11, anchor='end')]
    for j, r in enumerate(curve):
        body.append(txt(x(j), 242, r['status_date'], size=13, anchor='middle'))
    body.append(txt(20, 272, 'Two recorded snapshots. Lines connect observations; they are not forecasts.', size=12))
    write(out / 'earned-value.svg', svg(w, h, 'Weekly PV, EV, and AC; exact values in the earned-value table', body))


def table(headers, rows, caption):
    h = ''.join(f'<th scope="col">{escape(x)}</th>' for x in headers)
    b = ''.join('<tr>' + ''.join(f'<td>{escape(str(x))}</td>' for x in row) + '</tr>' for row in rows)
    return f'<div class="scroll" tabindex="0" role="region" aria-label="{escape(caption)}"><table><caption>{escape(caption)}</caption><thead><tr>{h}</tr></thead><tbody>{b}</tbody></table></div>'


STYLE = """*{box-sizing:border-box}body{margin:0;color:#122b34;background:#eff4f4;
font:16px/1.53 system-ui,sans-serif}main{max-width:1180px;margin:auto;padding:28px 20px 60px}
header{background:#122b34;color:white;padding:clamp(23px,5vw,62px);border-radius:24px;
border-bottom:7px solid #53baa9}h1{font-size:clamp(2rem,6vw,4.4rem);line-height:1.04;letter-spacing:-.05em;max-width:17ch;margin:.2em 0}
p{max-width:76ch}small,.eyebrow{font-weight:700;letter-spacing:.11em;text-transform:uppercase}
.eyebrow{color:#a7e4da}header p{color:#dde7e9}h2{font-size:clamp(1.35rem,4vw,2.1rem);letter-spacing:-.035em;margin:.4em 0}
.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:12px;margin:17px 0}
.cards div,section{background:white;border:1px solid #d5e0e1;border-radius:17px;padding:17px 22px}
.cards strong{display:block;font-size:1.35rem}section{margin:16px 0;padding:clamp(16px,4vw,36px)}
.reco{border-left:6px solid #166963}section img{max-width:100%;height:auto;display:block;margin:auto}
a{color:#145c58;text-decoration-thickness:2px}a:focus-visible,summary:focus-visible,.scroll:focus-visible,.chart:focus-visible{outline:2px solid #ab4025;outline-offset:3px}
.scroll,.chart{overflow-x:auto}.chart img{min-width:570px;width:100%}.chart.cost img{min-width:450px}table{border-collapse:collapse;width:100%;text-align:left}caption{text-align:left;font-weight:bold;padding:.7rem 0}
td,th{padding:.7rem;border-bottom:1px solid #d5e0e1}th{background:#edf5f5}td{font-variant-numeric:tabular-nums}
footer{padding:10px 24px}summary{cursor:pointer;font-weight:650}"""


def build_dashboard(out, cfg, cal, items, baseline, current, curve, scenarios, schedule):
    asof = cal.pos(cfg['status_date'])
    finish = cfg['finish_activity']
    gantt(out, cal, items, baseline, current, finish, asof)
    cost(out, curve)
    current_s = next(s for s in scenarios if s['scenario_id'] == 'current')
    by_target = [s for s in scenarios if s['meets_target'] == 'Yes']
    recovery = min(by_target, key=lambda s: s['incremental_cost_eur']) if by_target else None
    share = (f"Resequence at {money(recovery['incremental_cost_eur'])} to hold the {recovery['finish_date']} target. "
             "Proceed only if site leads verify the safe assembly method and confirm the crew and bay can be used "
             "before the part arrives. Keep the final fit dependent on material release."
             if recovery and recovery['scenario_id'] == 'resequence' else
             'Select only an approved option that meets the commissioning target; otherwise revise the target.')
    latest = curve[-1]
    kpis = [('Baseline finish', cal.at(baseline[finish].finish)),
            ('Current forecast', current_s['finish_date']),
            ('Slip vs. baseline', f"+{current_s['days_vs_baseline']} workdays"),
            ('Cost variance', money(latest['cv_eur']))]
    cards = '<div class="cards">' + ''.join(f'<div><small>{k}</small><strong>{v}</strong></div>' for k, v in kpis) + '</div>'
    recovery_table = table(['Option', 'Part release', 'Commissioning', 'Days recovered', 'Extra cost',
                            'Finish if PO slips 1 more workday', 'Assumption'],
                           [(s['scenario_id'].title(), s['material_date'], s['finish_date'], s['days_recovered'],
                             money(s['incremental_cost_eur']), s['finish_if_po_one_day_later'], s['rationale'])
                            for s in scenarios], 'Recovery options vs. current forecast')
    ev_table = table(['Status date', 'PV', 'EV', 'AC', 'SV', 'CV', 'SPI', 'CPI'],
                     [[r['status_date'], *(money(r[k]) for k in ['pv_eur','ev_eur','ac_eur','sv_eur','cv_eur']),
                       *('N/A' if r[k] is None else f'{r[k]:.2f}' for k in ['spi','cpi'])]
                      for r in curve], 'Reported earned-value snapshots (EUR)')
    schedule_table = table(['Activity', 'Baseline start', 'Baseline finish', 'Actual start', 'Actual finish',
                            'Current start', 'Current finish', 'Remaining total float'],
                           [[r[k] if r[k] is not None else 'N/A' for k in ['activity',
                              'baseline_start','baseline_finish','actual_start','actual_finish','forecast_start',
                              'forecast_finish','forecast_float']] for r in schedule], 'Activity dates (finish exclusive)')
    html = (f'<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width">'
            f'<title>Rheinwerk | Project controls</title><style>{STYLE}</style><main><header>'
            '<p class="eyebrow">01 / Site delivery · Synthetic case study</p>'
            '<h1>Recover the commissioning date.</h1>'
            f'<p>Rheinwerk Industrial · SITE-A equipment installation · Status {cfg["status_date"]}</p></header>'
            f'{cards}<section class="reco"><h2>Decision at the weekly gate</h2><p>{share}</p>'
            '<p>PART-017: 12 needed, 10 usable on hand, 3 still open on PO-017 line 1. Supplier release '
            'moved from 8 to 22 January. The low-cost option decouples staging from the material gate, '
            'not the final fit.</p></section>'
            '<section><h2>Schedule</h2><div class="chart" tabindex="0" role="region" aria-label="Schedule chart, scroll to see more"><img src="gantt.svg" alt="Baseline and current workday schedules; exact dates below"></div>'
            f'<details><summary>Read the activity schedule</summary>{schedule_table}</details></section>'
            f'<section><h2>Cost and progress</h2><div class="chart cost" tabindex="0" role="region" aria-label="Earned-value chart, scroll to see more"><img src="earned-value.svg" alt="Weekly planned value, earned value, and actual cost; exact values below"></div>{ev_table}'
            '<p>Schedule variance is in euros. Read calendar delay from the current commissioning date, not the earned-value variance.</p></section>'
            f'<section><h2>Recovery options</h2>{recovery_table}</section><footer>'
            '<a href="activity_schedule.csv">Download activity schedule</a> · '
            '<a href="weekly_earned_value.csv">Download earned value</a> · '
            '<a href="work_package_costs.csv">Download costs by WBS</a> · '
            '<a href="recovery_options.csv">Download options</a><p>Synthetic case. No employer data, '
            'production results, or Primavera P6 artifacts.</p></footer></main></html>\n')
    write(out / 'index.html', html)
    cover = [rect(0, 0, 920, 420, '#102b34', 22), rect(0, 407, 920, 13, '#52bba9', 5),
             txt(38, 51, 'RHEINWERK INDUSTRIAL  /  PROJECT CONTROLS', size=15, color='#a7e4da', bold=True),
             txt(38, 112, 'Recover the commissioning date.', size=45, color='#ffffff', bold=True),
             txt(38, 150, f"Two-week supplier slip • Status {cfg['status_date']} • Synthetic case", size=18, color='#c9dddf')]
    for i, (label, value) in enumerate(kpis):
        x = 38 + i * 213
        cover += [rect(x, 191, 203, 86, '#20434c', 12), txt(x + 13, 220, label, size=14, color='#d7e8e9'),
                  txt(x + 13, 254, value, size=22, color='#ffffff', bold=True)]
    if recovery and recovery['scenario_id'] == 'resequence':
        cover += [txt(38, 320, f"Recommended: resequence for {money(recovery['incremental_cost_eur'])}",
                      size=23, color='#a7e4da', bold=True),
                  txt(38, 355, f"Recover {recovery['days_recovered']} workdays without removing the final material gate.",
                      size=18, color='#d7e8e9')]
    write(out / 'overview.svg', svg(920, 420, 'Project controls summary with baseline, forecast, and decision', cover))
