"""Generate an accessible SVG scorecard with no chart dependencies."""
from html import escape


def draw(path, rows, summary):
    sites = list(dict.fromkeys(r["site"] for r in rows))
    for index, site in enumerate(sites):
        site_rows = [r for r in rows if r["site"] == site]
        output = path if index == 0 else path.with_name(f"{path.stem}-{index + 1}.svg")
        _draw_site(output, site_rows, summary, site)


def _draw_site(path, rows, summary, site):
    baseline = [r for r in rows if r["scenario"] == "baseline"]
    stride = 70
    width = max(1150, 445 + stride * len(baseline))
    card_x = width - 173
    height = 276 + 47 * len(summary)
    svg = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-labelledby="title description">',
        '<title id="title">Warehouse workforce shift capacity</title>',
        '<desc id="description">Comparison of lines carried past the end of each shift. Darker cells represent larger backlogs. The scenario_summary.csv file holds the exact values, costs and overtime.</desc>',
        f'<rect width="{width}" height="{height}" rx="16" fill="#121d28"/>',
        f'<rect x="22" y="126" width="{width-44}" height="{height-149}" rx="10" fill="#1e2d3b"/>',
    ]

    def label(x, y, value, size=14, color="#eaf1f6", extra=""):
        svg.append(f'<text x="{x}" y="{y}" font-family="system-ui,sans-serif" font-size="{size}" fill="{color}" {extra}>{escape(str(value))}</text>')

    label(32, 34, "RHEINWERK INDUSTRIAL  /  OPERATIONS ANALYTICS", 12, "#71dbc6", 'font-weight="700" letter-spacing="2"')
    label(32, 74, "Warehouse coverage by shift", 32, "#f7fbff", 'font-weight="700"')
    label(33, 100, f"{site}  •  Site-local shift dates  •  Fictional workload  •  Cells show carry-out lines", 14, "#b2c7d7")
    for j, r in enumerate(baseline):
        x = 183 + j * stride + 30
        label(x, 153, r["date"][5:], 13, "#c8d8e6", 'text-anchor="middle"')
        label(x, 170, r["shift"], 11, "#8facbe", 'text-anchor="middle"')
    label(card_x + 2, 153, "END BACKLOG", 10, "#9cb6c9", 'text-anchor="middle"')
    label(card_x + 100, 153, "LABOR", 10, "#9cb6c9", 'text-anchor="middle"')
    for i, t in enumerate(summary):
        y = 185 + 46 * i
        label(39, y + 24, t["label"], 13, extra='font-weight="650"')
        scenario_rows = [r for r in rows if r["scenario"] == t["scenario"]]
        for j, r in enumerate(scenario_rows):
            q = r["carry_out"]
            fill, ink = severity(q)
            x = 183 + j * stride
            svg.append(f'<rect x="{x}" y="{y}" width="62" height="36" rx="6" fill="{fill}"/>')
            label(x + 31, y + 23, q, 15, ink, 'text-anchor="middle" font-weight="700"')
        label(card_x + 2, y + 23, scenario_rows[-1]["carry_out"], extra='text-anchor="middle" font-weight="700"')
        label(card_x + 100, y + 23, f'€{sum(r["labor_cost_eur"] for r in scenario_rows):,.0f}', 13, "#deecf6", 'text-anchor="middle"')
    y = 202 + 46 * len(summary)
    label(40, y + 13, "CARRY-OUT", 10, "#9cb6c9", 'letter-spacing="1.2"')
    for j, (q, name) in enumerate([(0, "0"), (1, "1–59"), (60, "60–149"), (150, "150–399"), (400, "400+")]):
        fill, ink = severity(q)
        x = 130 + j * 90
        svg.append(f'<rect x="{x}" y="{y}" width="75" height="20" rx="4" fill="{fill}"/>')
        label(x + 37, y + 14, name, 12, ink, 'text-anchor="middle"')
    label(40, y + 42, "End backlog = final shift only; labor = sum of modeled paid hours. Compare identical demand scenarios for cost trade-offs.", 12, "#b2c7d7")
    svg.append("</svg>")
    path.write_text("\n".join(svg) + "\n", encoding="utf-8", newline="\n")


def severity(q):
    if q == 0:
        return "#234c49", "#dafff0"
    if q < 60:
        return "#dccb8c", "#22281b"
    if q < 150:
        return "#f5a46f", "#28221f"
    if q < 400:
        return "#ce644e", "#10161b"
    return "#6d2b37", "#fff3f4"
