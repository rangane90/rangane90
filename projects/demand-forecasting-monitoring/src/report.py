"""Generate read-only, offline portfolio evidence and accessible chart previews."""
from __future__ import annotations

import html
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import pandas as pd

INK, MUTED, PAPER, GRID = "#12273c", "#40566c", "#fcfbf7", "#dce3e6"
BLUE, RUST, TEAL = "#006c9d", "#a94c27", "#087060"


def charts(out: Path, metrics: pd.DataFrame, evaluated: pd.DataFrame) -> None:
    plt.rcParams.update({
        "font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": GRID,
        "axes.labelcolor": MUTED, "xtick.color": MUTED, "ytick.color": MUTED, "text.color": INK,
        "figure.facecolor": PAPER, "axes.facecolor": PAPER, "grid.color": GRID, "grid.linewidth": 0.8,
    })
    fig, (series, horizon) = plt.subplots(2, 1, figsize=(11, 7.3), gridspec_kw={"height_ratios": [1.3, 1]})
    fig.subplots_adjust(left=.085, right=.965, bottom=.105, top=.82, hspace=.55)
    fig.text(.085, .94, "GERMAN GRID LOAD  /  2025 HOLDOUT", weight="bold", color=TEAL, fontsize=11)
    fig.text(.085, .89, "Does a 24-hour forecast beat last week?", weight="bold", fontsize=24)
    week = evaluated[evaluated.target_utc.between(pd.Timestamp("2025-02-10", tz="UTC"),
                    pd.Timestamp("2025-02-17", tz="UTC"), inclusive="left")]
    series.plot(week.target_utc, week.actual_mwh / 1000, color=INK, linewidth=1.6, label="Actual")
    series.plot(week.target_utc, week.model_mwh / 1000, color=BLUE, linewidth=1.5, label="Candidate")
    series.plot(week.target_utc, week.baseline_mwh / 1000, color=RUST, linewidth=1.4, linestyle="--", label="Same hour last week")
    series.set_title("01   Historical control week · 10–16 February UTC", loc="left", pad=13, weight="bold", color=INK)
    series.set_ylabel("Hourly load (GWh)")
    series.xaxis.set_major_locator(mdates.DayLocator())
    series.xaxis.set_major_formatter(mdates.DateFormatter("%a %d"))
    series.set_xlim(pd.Timestamp("2025-02-10", tz="UTC"), pd.Timestamp("2025-02-16T23:00:00Z"))
    series.legend(loc="upper right", ncol=3, frameon=False, labelcolor=INK, fontsize=8)
    scores = metrics[metrics.slice.str.startswith("horizon_") & metrics.split.eq("2025 holdout")]
    h = scores["slice"].str[-2:].astype(int)
    horizon.plot(h, scores["candidate_mae_mwh"] / 1000, color=BLUE, lw=2, marker=".", label="Candidate")
    horizon.plot(h, scores["baseline_mae_mwh"] / 1000, color=RUST, lw=1.7, ls="--", marker=".", label="Same hour last week")
    horizon.set_title("02   Mean absolute error by forecast hour", loc="left", pad=12, weight="bold", color=INK)
    horizon.set_ylabel("MAE (GWh)")
    horizon.set_xlabel("Forecast hour (1 = issue-hour interval)")
    horizon.set_xticks([1, 4, 8, 12, 16, 20, 24])
    horizon.set_xlim(.7, 24.3)
    horizon.set_ylim(bottom=0)
    for ax in (series, horizon):
        ax.grid(axis="y")
        ax.set_axisbelow(True)
        ax.spines[["top", "right"]].set_visible(False)
    fig.text(.085, .026, "Data: Bundesnetzagentur | SMARD.de · CC BY 4.0 · Historical evaluation, not an operational forecast.",
             color=MUTED, fontsize=8)
    fig.savefig(out / "backtest.png", dpi=155)
    plt.close(fig)


def render(out: Path, metrics: pd.DataFrame, evaluated: pd.DataFrame, validation: dict, scenarios: list[dict], thresholds: dict) -> None:
    charts(out, metrics, evaluated)
    focus = metrics[metrics.split.eq("2025 holdout")].set_index("slice")
    overall = focus.loc["overall"]
    peak = focus.loc["peak_17_to_21_berlin"]
    daily = evaluated.groupby("issue_utc")[["model_ae", "baseline_ae"]].mean()
    losing_days = int((daily.model_ae > daily.baseline_ae).sum())
    esc = html.escape
    def alert(state: bool | None) -> str:
        return '<span class="pill bad">Alert</span>' if state else (
            '<span class="pill good">Clear</span>' if state is False else '<span class="pill quiet">Not scored</span>')
    def scenario_row(row: dict) -> str:
        value = row["candidate_mae_mwh"]
        metric = "—" if value is None else f"{value:,.0f} MWh"
        mode = "Simulation" if row["simulated"] else "Historical check"
        return (f"<tr><th scope='row'>{esc(row['scenario'])}<small>{mode}</small></th>"
                f"<td>{alert(row['feed_alert'])}</td><td>{alert(row['model_alert'])}</td><td>{metric}</td></tr>")
    table = "\n".join(map(scenario_row, scenarios))
    # Keep chart text summaries nearby so the downloaded report works without a chart reader.
    source = "https://www.smard.de/en/downloadcenter/download-market-data/"
    document = f"""<!doctype html>
<html lang="en"><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Demand Forecasting &amp; Monitoring | Portfolio case</title>
<style>
:root{{--ink:#12273c;--soft:#40566c;--paper:#fcfbf7;--navy:#112d43;--teal:#086251;--line:#dce3e6;}}
*{{box-sizing:border-box}} body{{margin:0;background:var(--paper);color:var(--ink);font:16px/1.6 system-ui,sans-serif}}
header{{background:var(--navy);color:#fff;padding:3rem 1.25rem 3.45rem;border-bottom:5px solid #78c8b3}}
.wrap{{max-width:1070px;margin:auto}} main{{padding:1.55rem 1.25rem 3rem}}
p{{max-width:74ch}} h1{{font-size:clamp(2rem,6.1vw,4.4rem);line-height:1.05;max-width:17ch;margin:.4rem 0 1rem;letter-spacing:-.043em}}
.kicker{{color:#a7e9d8;letter-spacing:.095em;font-size:.79rem;text-transform:uppercase;font-weight:700}}
header p{{color:#e0eaf0;font-size:1.05rem}} h2{{line-height:1.18;font-size:1.75rem;margin:.5rem 0 .65rem}}
.tiles{{display:grid;grid-template-columns:repeat(auto-fit,minmax(205px,1fr));gap:.75rem;margin:0 0 1.5rem}}
.tile,.card{{background:#fff;border:1px solid var(--line);border-radius:1rem;padding:1.15rem}}
.tile b{{font-size:2rem;color:var(--teal);display:block;letter-spacing:-.05em;line-height:1.1;margin:.3rem 0}}
.tile small,.note,small,figcaption{{color:var(--soft)}} section{{margin:1rem 0 1.65rem}}
figure{{margin:0}} figure img{{width:100%;height:auto;display:block;border:1px solid var(--line);border-radius:.7rem}}
figcaption{{margin-top:.65rem;font-size:.92rem}} .scroller{{overflow:auto}} table{{width:100%;border-collapse:collapse;min-width:490px}}
th,td{{text-align:left;padding:.7rem;border-bottom:1px solid var(--line)}} th small{{display:block;font-weight:400}}
thead th{{font-size:.77rem;letter-spacing:.025em;text-transform:uppercase}} .pill{{border-radius:2rem;padding:.17rem .55rem;white-space:nowrap;font-size:.8rem;font-weight:700}}
.good{{background:#dff5e8;color:#17543e}} .bad{{background:#ffe5de;color:#8e301b}} .quiet{{background:#edf1f4;color:#40566c}}
a{{color:#005d8a;text-underline-offset:.2em}} a:focus-visible{{outline:2px solid #005d8a;outline-offset:3px}}
footer{{border-top:1px solid var(--line);padding-top:1rem}}
</style>
<body><header><div class="wrap"><div class="kicker">Portfolio case study · Energy analytics · Historical replay</div>
<h1>When should a grid load forecast go on watch?</h1>
<p>Compare a 24-hour machine-learning forecast with the same hour last week, and separate a broken input feed from a worsening model.</p>
</div></header>
<main class="wrap">
<div class="tiles">
 <div class="tile">Candidate MAE<b>{overall.candidate_mae_mwh:,.0f} MWh</b><small>vs. {overall.baseline_mae_mwh:,.0f} MWh for the baseline</small></div>
 <div class="tile">Lower overall MAE<b>{overall.relative_mae_reduction_pct:.1f}%</b><small>Both methods scored on {int(overall.evaluated_hours):,} common hours</small></div>
 <div class="tile">Lower peak MAE<b>{peak.relative_mae_reduction_pct:.1f}%</b><small>17:00–21:00 Europe/Berlin; {int(peak.evaluated_hours):,} hours</small></div>
</div>
<section class="card" aria-labelledby="recommendation"><h2 id="recommendation">Recommendation</h2>
<p>Use the candidate in a shadow trial and keep the weekly baseline as the fallback. The candidate had higher daily MAE on {losing_days} of the {len(daily)} evaluated days. Before operational use, verify data availability in real time and investigate misses by holidays, weather, and unusual load events.</p></section>
<section aria-labelledby="evidence"><h2 id="evidence">Backtest evidence</h2>
<figure><img src="backtest.png" alt="Two charts: actual load and both forecasts on 10–16 February 2025, and comparison of mean absolute error across forecast hours 1 through 24.">
<figcaption>Chart units are GWh for readability; the exported metrics are MWh. The first chart shows a fixed control week; the second uses all {int(overall.evaluated_hours):,} common holdout hours. <a href="metrics.csv">Download the metric table</a>.</figcaption></figure>
</section>
<section class="card" aria-labelledby="monitoring"><h2 id="monitoring">What would trigger an alert?</h2>
<p class="note">Candidate thresholds were set from 2024 validation: weekly MAE above {thresholds['mae_mwh_p95']:,.0f} MWh or above {thresholds['mae_ratio_p95']:.3f}× baseline MAE. Missing, duplicate, or late observations (late when arrival logs exist) trigger feed triage before error scoring. In the holdout, {thresholds['holdout_model_alert_windows']} of {thresholds['holdout_windows']} rolling windows raised a model alert. Overlapping windows are not independent incidents.</p>
<div class="scroller" tabindex="0" role="region" aria-label="Monitoring scenario results">
<table><thead><tr><th scope="col">Replay scenario</th><th scope="col">Feed</th><th scope="col">Model</th><th scope="col">Candidate MAE</th></tr></thead><tbody>{table}</tbody></table>
</div><p class="note">The three failure cases are deliberately injected; none is evidence of real demand drift. Arrival timestamps are not in the archived export.</p>
</section>
<section class="card" aria-labelledby="data"><h2 id="data">Data and evaluation boundary</h2>
<p>{validation['expected_hours']:,} expected hours over five Berlin-local calendar years, with {validation['missing_aligned_observations']} missing aligned observations and {validation['duplicate_utc_timestamp_count']} duplicated UTC hours in this archived extract. Each run issues at 00:00 UTC, with the candidate fitted before the holdout. The last partial UTC day was excluded.</p>
<p><a href="data_validation.json">Data validation</a> · <a href="monitoring.json">Monitoring checks</a> · <a href="rolling_monitor_2025.csv">Rolling alert history</a> · <a href="predictions_2025.csv.gz">Hourly predictions (compressed CSV)</a></p>
</section>
<footer>Data: <a href="{source}">Bundesnetzagentur | SMARD.de</a> · <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>. Historical portfolio experiment, not a live forecast or dispatch tool.</footer>
</main></body></html>"""
    (out / "index.html").write_text(document, encoding="utf-8")
