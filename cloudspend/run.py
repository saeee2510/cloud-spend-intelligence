"""Runs the full analysis and writes output/report.md plus CSVs for the dashboard.

Run: python -m cloudspend.run
"""
import json

import pandas as pd

from . import anomaly, forecast, generate, insights, optimize


def main():
    daily = generate.daily_costs()
    res = generate.resources()

    flagged = anomaly.detect(daily)
    ev = anomaly.evaluate(flagged)
    alerts = flagged[flagged.flagged][["date", "team", "service", "cost", "expected", "excess_cost"]]

    total = daily.groupby("date").cost.sum()
    anomaly_days = flagged[flagged.flagged].date.unique()
    origins = pd.date_range("2025-07-31", "2026-09-30", freq="ME")
    bt = forecast.backtest(total, origins, exclude=anomaly_days)
    nxt = forecast.fit_and_forecast(total, "2026-10-31", exclude=anomaly_days).sum()

    recs = optimize.recommend(res)
    facts = insights.facts_for(pd.Period("2026-10", "M"), daily, flagged, nxt, recs)
    summary = insights.llm_summary(facts) or insights.template_summary(facts)

    daily.to_csv("output/daily_costs.csv", index=False)
    alerts.to_csv("output/anomalies.csv", index=False)
    recs.to_csv("output/recommendations.csv", index=False)
    bt.to_csv("output/forecast_backtest.csv", index=False)
    json.dump(facts, open("output/facts.json", "w"), indent=2)

    by_action = recs.groupby("action").agg(resources=("resource_id", "count"),
                                           savings=("est_monthly_savings", "sum"))
    money = lambda x: f"${x:,.0f}"
    lines = ["# Cloud Spend Intelligence Report", "",
             "## Executive summary (October 2026)", "", summary, "",
             "## Anomaly detection", "",
             f"- {len(alerts)} alerts across {len(daily):,} service-days",
             f"- Caught {ev['tp']} of {ev['tp'] + ev['fn']} injected anomaly days "
             f"(recall {ev['recall']:.0%}) with {ev['fp']} false alarm(s) (precision {ev['precision']:.0%})",
             f"- Excess cost on flagged days: {money(alerts.excess_cost.sum())}", "",
             "## 30-day spend forecast", "",
             f"Backtested on {len(bt)} monthly forecasts (Aug 2025 - Oct 2026):", "",
             f"- Trend + weekday model: {bt.model_ape.mean():.1%} mean absolute error",
             f"- Naive benchmark (last 30 days repeated): {bt.naive_ape.mean():.1%}",
             f"- November 2026 forecast: {money(nxt)}", "",
             "## Optimization recommendations", "",
             "| Action | Resources | Est. monthly savings |", "|---|---|---|"]
    lines += [f"| {a} | {int(r.resources)} | {money(r.savings)} |" for a, r in by_action.iterrows()]
    lines += [f"| **Total** | **{len(recs)}** | **{money(recs.est_monthly_savings.sum())}** |"]
    open("output/report.md", "w").write("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
