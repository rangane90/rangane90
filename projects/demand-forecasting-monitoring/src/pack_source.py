"""Package the public grid-load field from the three English SMARD CSV exports."""
from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
import io
import json
from pathlib import Path

SOURCE = "https://www.smard.de/en/downloadcenter/download-market-data/"
FILES = ("actual_2021-2022.csv", "actual_2023-2024.csv", "actual_2025.csv")
LOAD_COLUMN = "grid load [MWh] Calculated resolutions"


def package(raw: Path, destination: Path, snapshot_note: str) -> dict:
    destination.mkdir(parents=True, exist_ok=True)
    manifest = {
        "publisher": "Bundesnetzagentur | SMARD.de",
        "source_url": SOURCE,
        "license": "CC BY 4.0",
        "license_url": "https://creativecommons.org/licenses/by/4.0/",
        "selection": "Germany | electricity consumption | actual grid load | hourly | English CSV",
        "local_coverage": "2021-01-01 00:00 inclusive to 2026-01-01 00:00 exclusive Europe/Berlin",
        "snapshot_note": snapshot_note,
        "transform": "Retain the source start date and grid load columns in original row order; UTF-8 CSV compressed with gzip. No value imputation.",
        "files": [],
    }
    for source_name in FILES:
        input_file = raw / source_name
        payload = input_file.read_bytes()
        reader = csv.DictReader(io.StringIO(payload.decode("utf-8-sig")), delimiter=";")
        output = io.StringIO(newline="")
        writer = csv.writer(output, lineterminator="\n")
        writer.writerow(["start_local", "load_source_mwh"])
        count = 0
        for row in reader:
            writer.writerow([row["Start date"], row[LOAD_COLUMN]])
            count += 1
        output_path = destination / (source_name + ".gz")
        output_path.write_bytes(gzip.compress(output.getvalue().encode("utf-8"), mtime=0))
        manifest["files"].append(
            {"source_file": source_name, "source_sha256": hashlib.sha256(payload).hexdigest(),
             "fixture": output_path.name, "fixture_sha256": hashlib.sha256(output_path.read_bytes()).hexdigest(),
             "rows": count}
        )
    (destination / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("raw", type=Path)
    parser.add_argument("--out", type=Path, default=Path("data/fixtures"))
    parser.add_argument("--snapshot-note", required=True, help="Record when and how source snapshots were downloaded or archived.")
    args = parser.parse_args()
    package(args.raw, args.out, args.snapshot_note)
