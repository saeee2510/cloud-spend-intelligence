# Cloud Spend Intelligence

A cloud cost analytics app for a simulated engineering org: it detects cost anomalies, forecasts next month's spend, recommends savings, and writes an executive summary, with a Streamlit dashboard on top.

All data is synthetic: 22 months of daily spend for 6 teams across 5 services (20,070 team-service-days), with growth, weekday patterns, noise, and 6 injected incidents such as a runaway training job and a warehouse left at maximum size. A separate inventory of 400 resources includes idle machines, oversized warehouses and cold storage.

## Results

| | |
|---|---|
| Anomaly detection | Caught all 19 injected anomaly days with 1 false alarm (100% recall, 95% precision) |
| 30-day forecast | 0.4% mean error over 15 monthly backtests, vs 2.4% for a "repeat last month" benchmark |
| Optimization | 113 actions worth about $46,000 a month (18% of the resource inventory's cost) |

Full output: `output/report.md`.

## How it works

**Anomaly detection (`anomaly.py`).** Each team-service series is compared with the same weekday over the previous 8 weeks, using the median and median absolute deviation. A day is flagged only if it's both statistically unusual (robust z-score above 4) and a material jump (30%+ above expected). Requiring both kept false alarms to one, so alerts stay worth acting on. Only past data is used, and a test checks that changing future costs doesn't change past alerts.

**Forecasting (`forecast.py`).** A log-linear trend with weekday effects, fit on the last 180 days. Days flagged as anomalies are left out of the fit, so a one-off spike doesn't bend the forecast.

**Optimization (`optimize.py`).** Rules in priority order: shut down idle resources (under 5% utilization for 14+ days), downsize underused machines and warehouses (under 15% utilization, about 50% savings), and move storage not accessed in 90+ days to an archive tier (about 70% savings). Each resource gets at most one recommendation.

**Executive summary (`insights.py`).** A template turns the month's facts into a short summary. If `ANTHROPIC_API_KEY` is set, it asks Claude to write the summary instead, then rejects any version that contains a number not found in the facts, so the narrative can't invent figures.

**Dashboard (`app.py`).** Streamlit page with headline metrics, spend by service, the anomaly list and the recommendations, filterable by team.

## Run

```bash
pip install -r requirements.txt
python -m cloudspend.run          # writes output/
streamlit run app.py              # dashboard
python -m unittest discover -s tests -t .
```

## Limitations

- The data is simulated, and the forecast's structure matches how it was generated, so real errors would be higher than 0.4%.
- Savings rates are rule-of-thumb estimates, not priced against a real cloud bill.
- The LLM summary is optional and needs an API key; the template version is what the tests check.
