# Methodology and limits

## Coverage and integrity

The bundled archived SMARD exports include 43,824 values across five **Berlin-local** calendar years. All expected UTC hourly intervals for those bounds have positive, finite observations in the pinned files, with no duplicate UTC key. Five repeated fall-back local hours map to distinct UTC intervals. Source hashes preserve identity, not proof of original publication time. SMARD reported a [31 March 2025 technical reporting incident](https://www.smard.de/en/smard-data-gaps-216650); the bundled snapshot has 24 valid values on that Berlin-local day. No claim is made about when those values arrived, whether revisions occurred, or historical data quality beyond the named archive checks.

## Replay design

1. **Development fit:** first eligible observations in 2021 to the cutoff immediately before 2024. The feature buffer plus label cutoff deliberately omits the latest interval before issue. The first 14 days of data are lag history.
2. **Validation:** all 366 UTC daily issues of 2024 (8,784 paired hours). Validation supplies alert thresholds, not a 2025 tuning signal. Model configuration is simple and fixed: absolute-error histogram gradient boosting, 160 iterations, 31 maximum leaf nodes and 0.08 learning rate; no random early-stopping split.
3. **Holdout candidate:** refit once with eligible data up to the pre-2025 cutoff, then freeze weights. For each of 364 00:00 UTC issues in the holdout, roll input lags forward using only already elapsed observations. The nominal one-hour publication buffer is an assumption, not measured feed latency. For the strict comparable backtest, incomplete feature or actual rows are excluded for both methods; counts are tracked.
4. **Benchmarks:** seasonal naive is exactly 168 UTC hours earlier. The model additionally uses 48-hour and 336-hour lags, latest eligible load and the average of 24 eligible intervals ending at that last load, plus local hour, weekday, month and forecast hour. For the final hour of an issue, the shortest target-relative lag (48h) still refers to at or before issue minus 25h. No same-day observation is used. Code tests alter future actuals and confirm issue inputs don't change.
5. **Scoring:** mean absolute error in MWh on common outcomes. A fixed local evening slice (17:00 inclusive to 21:00 exclusive) and 24 horizon slices give more detail than one mean. The source endpoint falls before the final full UTC issue can complete, so 31 December 2025 UTC is excluded from scoring, not treated as missing.

Reference: [scikit-learn histogram gradient boosting](https://scikit-learn.org/1.8/modules/generated/sklearn.ensemble.HistGradientBoostingRegressor.html). The implementation uses explicit chronological cutoffs rather than a random train/validation split.

## Decision and limits

The backtest supports a **shadow trial**, not production replacement. The simple baseline still beats the candidate on 81 of 364 holdout daily issues. Candidate misses could reflect holidays, weather, unmodeled unusual loads, revisions, or changes in reporting. The seasonal baseline can shift by a local hour around daylight saving because it is defined in UTC. There was no comparison with published operator or SMARD day-ahead forecasts.

No calibrated prediction intervals, notification service, production retraining, physical dispatch logic, trading use, or live-feed guarantees. To go beyond this portfolio case, archive point-in-time arrival and revision metadata, compare a local-calendar or holiday-aware benchmark, and review alerts against known incidents rather than interpreting error as causal evidence.
