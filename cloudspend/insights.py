"""
Executive summary of the month's cloud spend. The default summary is a deterministic
template; an optional LLM version is checked so every number it states comes from the facts.
"""
import json
import os
import re
import urllib.request


def facts_for(month, daily, flagged, forecast_next, recs):
    m = daily[daily.date.dt.to_period("M") == month]
    prev = daily[daily.date.dt.to_period("M") == month - 1]
    anomalies = flagged[(flagged.date.dt.to_period("M") == month) & flagged.flagged]
    by_team = m.groupby("team").cost.sum().sort_values(ascending=False)
    return {
        "month": str(month),
        "total_spend": round(float(m.cost.sum())),
        "prior_month_spend": round(float(prev.cost.sum())),
        "change_pct": round(100 * (m.cost.sum() / prev.cost.sum() - 1), 1),
        "top_team": by_team.index[0],
        "top_team_spend": round(float(by_team.iloc[0])),
        "anomaly_days": int(len(anomalies)),
        "anomaly_excess_cost": round(float(anomalies.excess_cost.sum())),
        "next_month_forecast": round(float(forecast_next)),
        "savings_opportunity": round(float(recs.est_monthly_savings.sum())),
        "recommendation_count": int(len(recs)),
    }


def template_summary(f):
    direction = "up" if f["change_pct"] >= 0 else "down"
    return (
        f"Cloud spend in {f['month']} was ${f['total_spend']:,}, {direction} {abs(f['change_pct'])}% "
        f"from ${f['prior_month_spend']:,} the month before. {f['top_team']} was the largest spender at "
        f"${f['top_team_spend']:,}. We flagged {f['anomaly_days']} anomalous service-days costing about "
        f"${f['anomaly_excess_cost']:,} above expected. Next month is forecast at ${f['next_month_forecast']:,}. "
        f"{f['recommendation_count']} optimization actions could save about ${f['savings_opportunity']:,} a month."
    )


def ungrounded_numbers(text, facts):
    """Returns numbers in the text that don't match any fact, so hallucinated figures are caught."""
    allowed = set()
    for v in facts.values():
        if isinstance(v, (int, float)):
            allowed |= {f"{v}", f"{v:,}", f"{abs(v)}", f"{abs(v):,}"}
    found = re.findall(r"\d[\d,]*\.?\d*", text)
    month_digits = set(re.findall(r"\d+", facts["month"]))
    return [n.rstrip(".,") for n in found if n.rstrip(".,") not in allowed and n.rstrip(".,") not in month_digits]


def llm_summary(facts, model=None):
    """Optional: asks Claude for a short executive summary from the facts only.
    Needs ANTHROPIC_API_KEY. Returns None if unavailable or if the text uses a number not in the facts."""
    key = os.environ.get("ANTHROPIC_API_KEY")
    if not key:
        return None
    prompt = ("Write a 4-sentence executive summary of this month's cloud spend for finance leaders. "
              "Use only these facts and do not introduce any other numbers:\n" + json.dumps(facts))
    body = json.dumps({"model": model or os.environ.get("CLAUDE_MODEL", "claude-sonnet-4-6"),
                       "max_tokens": 400, "messages": [{"role": "user", "content": prompt}]}).encode()
    req = urllib.request.Request("https://api.anthropic.com/v1/messages", data=body, headers={
        "x-api-key": key, "anthropic-version": "2023-06-01", "content-type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        text = json.loads(resp.read())["content"][0]["text"]
    return None if ungrounded_numbers(text, facts) else text
