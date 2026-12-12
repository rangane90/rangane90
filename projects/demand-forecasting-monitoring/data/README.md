# Data attribution

Publisher: **Bundesnetzagentur | SMARD.de**  
Source: [SMARD Download Market Data](https://www.smard.de/en/downloadcenter/download-market-data/)  
Data terms: [SMARD Data use](https://www.smard.de/en/datennutzung), [Creative Commons Attribution 4.0 International](https://creativecommons.org/licenses/by/4.0/).

Selection: Germany, electricity consumption, actual grid load, hourly resolution. The three compact archived English exports cover 2021–2025 local calendar years. Source-file identifiers, hashes, row counts, subset hashes and changes are listed in [fixtures/manifest.json](fixtures/manifest.json). Archive snapshot date: 2026-12-05; exact original source download time was not recorded. No employer extracts, thesis prose, weather data or third-party datasets are included.

The fixtures keep only the original local interval-start and grid-load fields, in their original row order. The pipeline then parses the load values as MWh and normalizes timestamps to UTC. The tests preserve true fall-back hours. Validation reports, comparison metrics, chart and predictions are project-generated analyses of the credited data; they are not results issued or endorsed by SMARD.

To build a new fixture, download the **same English CSV option and date partitions** (2021–2022, 2023–2024 and 2025) into the file names in the manifest, then run `python -m src.pack_source path/to/exports --out build/new_fixture --snapshot-note "Retrieved YYYY-MM-DD"`. New source revisions may differ from the committed snapshot. Verify the source date/selection, check the reported SHA-256 values, and use `python -m src.forecast --fixtures build/new_fixture --out build/revised`. Do not replace the pinned archived fixtures if reproducing the published result.
