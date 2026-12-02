"""Rule-based cost optimization recommendations from a resource inventory."""
import pandas as pd

RULES = [
    ("Shut down idle resource", 1.00,
     lambda r: r.kind != "bucket" and r.avg_utilization < 0.05 and r.days_idle >= 14),
    ("Downsize one tier", 0.50,
     lambda r: r.kind != "bucket" and r.avg_utilization < 0.15),
    ("Move to archive storage", 0.70,
     lambda r: r.kind == "bucket" and r.days_since_access > 90),
]


def recommend(resources):
    """Each resource gets at most one recommendation, in rule priority order."""
    recs = []
    for r in resources.itertuples():
        for action, saving_rate, rule in RULES:
            if rule(r):
                recs.append({"resource_id": r.resource_id, "team": r.team, "kind": r.kind,
                             "action": action, "monthly_cost": r.monthly_cost,
                             "est_monthly_savings": round(r.monthly_cost * saving_rate, 2)})
                break
    return pd.DataFrame(recs)
