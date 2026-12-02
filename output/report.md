# Cloud Spend Intelligence Report

## Executive summary (October 2026)

Cloud spend in 2026-10 was $753,359, up 3.7% from $726,514 the month before. web was the largest spender at $178,277. We flagged 3 anomalous service-days costing about $1,674 above expected. Next month is forecast at $747,133. 113 optimization actions could save about $46,023 a month.

## Anomaly detection

- 20 alerts across 20,070 service-days
- Caught 19 of 19 injected anomaly days (recall 100%) with 1 false alarm(s) (precision 95%)
- Excess cost on flagged days: $24,961

## 30-day spend forecast

Backtested on 15 monthly forecasts (Aug 2025 - Oct 2026):

- Trend + weekday model: 0.4% mean absolute error
- Naive benchmark (last 30 days repeated): 2.4%
- November 2026 forecast: $747,133

## Optimization recommendations

| Action | Resources | Est. monthly savings |
|---|---|---|
| Downsize one tier | 57 | $21,987 |
| Move to archive storage | 32 | $8,210 |
| Shut down idle resource | 24 | $15,826 |
| **Total** | **113** | **$46,023** |
