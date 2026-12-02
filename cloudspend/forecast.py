"""30-day cloud spend forecast: log-linear trend plus weekday effects, fit on recent normal days."""
import numpy as np
import pandas as pd


def _design(t, weekdays):
    return np.column_stack([np.ones(len(t)), t] + [(weekdays == d).astype(float) for d in range(1, 7)])


def fit_and_forecast(daily_total, origin, horizon=30, history=180, exclude=None):
    """daily_total: Series indexed by date. Fits on the `history` days up to `origin`,
    skipping days flagged as anomalies so one-off spikes don't bend the trend."""
    hist = daily_total.loc[:origin].tail(history)
    if exclude is not None:
        hist = hist[~hist.index.isin(exclude)]
    t = (hist.index - hist.index[0]).days.to_numpy()
    X = _design(t, hist.index.dayofweek.to_numpy())
    beta, *_ = np.linalg.lstsq(X, np.log(hist.to_numpy()), rcond=None)
    future = pd.date_range(pd.Timestamp(origin) + pd.Timedelta(days=1), periods=horizon, freq="D")
    tf = (future - hist.index[0]).days.to_numpy()
    return pd.Series(np.exp(_design(tf, future.dayofweek.to_numpy()) @ beta), index=future)


def naive_forecast(daily_total, origin, horizon=30):
    """Benchmark: assume the next 30 days look like the last 30."""
    return float(daily_total.loc[:origin].tail(30).mean() * horizon)


def backtest(daily_total, origins, exclude=None, horizon=30):
    rows = []
    for o in origins:
        actual = daily_total.loc[pd.Timestamp(o) + pd.Timedelta(days=1):].head(horizon)
        if len(actual) < horizon:
            continue
        model = fit_and_forecast(daily_total, o, horizon, exclude=exclude).sum()
        naive = naive_forecast(daily_total, o, horizon)
        rows.append({"origin": pd.Timestamp(o).date(), "actual": actual.sum(), "model": model, "naive": naive})
    bt = pd.DataFrame(rows)
    bt["model_ape"] = (bt.model / bt.actual - 1).abs()
    bt["naive_ape"] = (bt.naive / bt.actual - 1).abs()
    return bt
