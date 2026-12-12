# Pick-to-pack case report

Fictional Rheinwerk Industrial | SITE-A | 4–8 January 2027 (Europe/Berlin)

985 of 4,065 eligible lines were late (24.23%); 20 of 4,085 total lines were excluded. Median wait was 21.0 minutes and P90 was 54.0 minutes.

## Sensitivity: paired simulation

| Scenario | Minutes saved on targeted late lines | Late lines | Late rate | Change (pp) | Setup cost (EUR) |
|---|---:|---:|---:|---:|---:|
| baseline | 0 | 985 | 24.23% | 0 | 0 |
| conservative | 8 | 875 | 21.53% | -2.71 | 350 |
| proposed | 15 | 772 | 18.99% | -5.24 | 350 |
| optimistic | 22 | 671 | 16.51% | -7.72 | 350 |

All scenarios retain the same order lines, sites, shifts and volumes. Setup cost is an assumption, not a quote; no savings or causal effect was measured. Do not compare setup cost with avoided late lines as ROI without a longer validated horizon.

## Exclusions

- inverted_pair: 10
- missing_pack: 10

See [charter and controls](../docs/charter-and-controls.md) for pilot design, cadence and breach response.
