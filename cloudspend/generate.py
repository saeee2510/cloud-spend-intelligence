"""
Simulates 22 months (Jan 2025 - Oct 2026) of daily cloud spend for an engineering org:
6 teams x 5 services, with growth, weekday seasonality and noise, plus known injected anomalies,
and a resource inventory with idle, oversized and cold-storage resources. All data is synthetic.
"""
import numpy as np
import pandas as pd

TEAMS = ["search", "ingest", "ml-platform", "query-engine", "security", "web"]
SERVICES = {"compute": 900, "warehouse": 650, "storage": 300, "network": 120, "ml_training": 400}
WEEKDAY = np.array([1.08, 1.10, 1.10, 1.08, 1.04, 0.80, 0.80])  # Mon..Sun


def daily_costs(seed=7):
    rng = np.random.default_rng(seed)
    days = pd.date_range("2025-01-01", "2026-10-31", freq="D")
    t = np.arange(len(days))
    rows, labels = [], []
    for ti, team in enumerate(TEAMS):
        scale = 0.6 + 0.15 * ti
        for service, base in SERVICES.items():
            growth = 1 + rng.uniform(0.0006, 0.0016) * t               # 25-60% a year
            noise = np.exp(rng.normal(0, 0.06, len(days)))
            cost = base * scale * growth * WEEKDAY[days.dayofweek] * noise
            flag = np.zeros(len(days), dtype=bool)
            rows.append(pd.DataFrame({"date": days, "team": team, "service": service, "cost": cost, "anomaly": flag}))
    df = pd.concat(rows, ignore_index=True)

    # Injected anomalies: runaway jobs (short spikes) and a misconfiguration (multi-day jump)
    events = [
        ("ml-platform", "ml_training", "2025-06-10", 3, 4.0),   # runaway training job
        ("ingest", "compute", "2025-09-02", 2, 3.0),           # stuck autoscaling
        ("query-engine", "warehouse", "2026-02-14", 5, 2.2),   # warehouse left on max size
        ("web", "network", "2026-05-20", 2, 5.0),              # egress spike
        ("search", "compute", "2026-08-03", 4, 2.5),           # reindex loop
        ("security", "storage", "2026-10-12", 3, 2.0),         # log retention misconfig
    ]
    for team, service, start, length, mult in events:
        mask = (df.team == team) & (df.service == service) & \
               (df.date >= start) & (df.date < pd.Timestamp(start) + pd.Timedelta(days=length))
        df.loc[mask, "cost"] *= mult
        df.loc[mask, "anomaly"] = True
    df["cost"] = df["cost"].round(2)
    return df


def resources(seed=11):
    """Inventory of cloud resources with utilization, used for optimization recommendations."""
    rng = np.random.default_rng(seed)
    rows = []
    for i in range(400):
        team = TEAMS[rng.integers(len(TEAMS))]
        kind = rng.choice(["vm", "warehouse", "bucket"], p=[0.5, 0.2, 0.3])
        monthly = round(float(rng.gamma(2.0, 400 if kind != "bucket" else 150)), 2)
        util = float(np.clip(rng.beta(2, 3), 0, 1))
        days_idle = int(rng.integers(0, 10))
        days_since_access = int(rng.integers(0, 40))
        r = rng.random()
        if r < 0.08:                      # idle: almost no use for weeks
            util, days_idle = float(rng.uniform(0, 0.03)), int(rng.integers(15, 90))
        elif r < 0.20 and kind != "bucket":   # oversized
            util = float(rng.uniform(0.05, 0.15))
        elif r < 0.30 and kind == "bucket":   # cold storage
            days_since_access = int(rng.integers(91, 400))
        rows.append({"resource_id": f"r{i:04d}", "team": team, "kind": kind, "monthly_cost": monthly,
                     "avg_utilization": round(util, 3), "days_idle": days_idle,
                     "days_since_access": days_since_access})
    return pd.DataFrame(rows)
