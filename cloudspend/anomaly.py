"""Cost anomaly detection on each team x service series, using only past data."""
import numpy as np
import pandas as pd


def detect(df, weeks=8, threshold=4.0, min_jump=0.30):
    """Compares each day with the same weekday over the previous `weeks` weeks
    (so Monday is compared with past Mondays), using the median and the median absolute
    deviation. A day is flagged only if it is both statistically unusual and a material
    jump in dollars, which keeps alert volume low enough for people to act on. Only past data is used, and a spike can't inflate its own baseline."""
    out = []
    for (team, service), g in df.sort_values("date").groupby(["team", "service"]):
        g = g.copy()
        wd = g["date"].dt.dayofweek
        past = g.groupby(wd)["cost"].shift(1)
        med = past.groupby(wd).transform(lambda s: s.rolling(weeks, min_periods=4).median())
        dev = (past - med).abs()
        mad = dev.groupby(wd).transform(lambda s: s.rolling(weeks, min_periods=4).median())
        g["expected"] = med.round(2)
        mad = np.maximum(mad, 0.03 * med)          # floor, so tiny-noise series don't over-alert
        g["z"] = 0.6745 * (g["cost"] - med) / mad
        # flag only if it's statistically unusual AND a material jump (30%+ over expected)
        g["flagged"] = (g["z"] > threshold) & (g["cost"] > (1 + min_jump) * med)
        g["excess_cost"] = np.where(g["flagged"], g["cost"] - g["expected"], 0.0).round(2)
        out.append(g)
    return pd.concat(out).sort_values(["date", "team", "service"])


def evaluate(flagged):
    tp = int((flagged.flagged & flagged.anomaly).sum())
    fp = int((flagged.flagged & ~flagged.anomaly).sum())
    fn = int((~flagged.flagged & flagged.anomaly).sum())
    return {"tp": tp, "fp": fp, "fn": fn,
            "precision": tp / (tp + fp) if tp + fp else 0.0,
            "recall": tp / (tp + fn) if tp + fn else 0.0}
