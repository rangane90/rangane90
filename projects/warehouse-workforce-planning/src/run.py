"""CLI: python -m src.run --input data/fixtures --output reports."""
import argparse
from pathlib import Path

from .chart import draw
from .planning import load, plan, summarize, write_csv


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=Path("data/fixtures"))
    parser.add_argument("--output", type=Path, default=Path("reports"))
    args = parser.parse_args()
    shifts, scenarios, rate = load(args.input)
    rows = plan(shifts, scenarios, rate)
    summary = summarize(rows)
    args.output.mkdir(parents=True, exist_ok=True)
    write_csv(args.output / "shift_capacity.csv", rows)
    write_csv(args.output / "scenario_summary.csv", summary)
    draw(args.output / "shift_heatmap.svg", rows, summary)
    print(f"{len(shifts)} shifts × {len(scenarios)} scenarios: {args.output}")
    for row in summary:
        print(f'{row["label"]}: worst shift {row["worst_shift_backlog"]}, '
              f'week-end backlog {row["end_backlog"]}, labor €{row["labor_cost_eur"]:,.2f}')


if __name__ == "__main__":
    main()
