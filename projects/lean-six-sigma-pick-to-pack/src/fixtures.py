"""Generate fictional order-line events and investigation labels, seed 1701."""
import csv
import gzip
import io
import random
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

COUNTS = [(480, 340), (420, 365), (510, 380), (455, 410), (395, 330)]
REASONS = ("Staging queue", "Pack materials unavailable", "Label exception", "Other")
EVENT_COLUMNS = ["order_line_id", "event_id", "event_type", "site", "shift_date", "shift",
                 "event_at_utc", "variant", "volume_class"]


def write_csv(path, records, fields=None):
    records = list(records)
    # Use a fixed gzip header timestamp and no embedded filename.
    payload = io.StringIO(newline="")
    with payload:
        writer = csv.DictWriter(payload, fieldnames=fields or list(records[0]))
        writer.writeheader()
        writer.writerows(records)
        data = payload.getvalue().encode("utf-8")
    path.write_bytes(gzip.compress(data, mtime=0) if path.suffix == ".gz" else data)


def generate(directory):
    directory.mkdir(parents=True, exist_ok=True)
    rng = random.Random(1701)
    events, defects = [], []
    for day, shift_counts in enumerate(COUNTS, 4):
        for shift, count in zip(("AM", "PM"), shift_counts):
            shift_date = f"2027-01-{day:02d}"
            start = datetime(2027, 1, day, 6 if shift == "AM" else 14,
                             tzinfo=ZoneInfo("Europe/Berlin")).astimezone(timezone.utc)
            volume_class = "HIGH" if count >= 450 else "NORMAL"
            for index in range(count):
                order = f"RW-{day:02d}-{shift}-{index+1:04d}"
                picked = start + timedelta(minutes=rng.randint(10, 393))
                missing = index == 0
                inverted = index == 1
                late = rng.random() < (0.32 if volume_class == "HIGH" else 0.21)
                minutes = rng.randint(31, 70) if late else rng.randint(4, 30)
                for seq, (kind, when) in enumerate([
                    ("released", picked - timedelta(minutes=5)), ("pick_complete", picked),
                    ("pack_start", picked + timedelta(minutes=-2 if inverted else minutes)),
                ], 1):
                    if missing and kind == "pack_start":
                        continue
                    event = dict(order_line_id=order, event_id=f"{order}-{seq}",
                                 event_type=kind, site="SITE-A", shift_date=shift_date,
                                 shift=shift, event_at_utc=when.isoformat(), variant="baseline",
                                 volume_class=volume_class)
                    events.append(event)
                    if index == 2 and kind == "pick_complete":
                        events.append(dict(event, event_id=f"{order}-retry",
                                           event_at_utc=(when + timedelta(minutes=1)).isoformat()))
                if late and not (missing or inverted):
                    reason = rng.choices(REASONS, weights=[60, 19, 13, 8])[0]
                    defects.append(dict(order_line_id=order, primary_reason=reason,
                                        logged_at_utc=(picked + timedelta(minutes=minutes)).isoformat()))
    write_csv(directory / "event_log.csv.gz", events, EVENT_COLUMNS)
    write_csv(directory / "defect_log.csv", defects)
    write_csv(directory / "intervention_assumptions.csv", [
        dict(scenario=name, target_reason="Staging queue", proposed_change="Dedicated pack-ready staging lane",
             minutes_saved=minutes, setup_cost_eur=cost)
        for name, minutes, cost in [("conservative", 8, 350), ("proposed", 15, 350), ("optimistic", 22, 350)]
    ])


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("data/fixtures"))
    generate(parser.parse_args().out)
