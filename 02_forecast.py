"""Monthly kitten-intake forecasting with rolling-origin backtest.

Target: cats aged < 6 months at intake, per calendar month (Austin, TX).
Complete months only (2013-11 .. 2025-04; the dataset starts 2013-10-01 and
ends 2025-05-05, so 2013-10 is kept only if complete -- we drop the first and
last partial-edge months conservatively).

Models compared at every origin, refit each time, 1-month-ahead:
  - seasonal_naive : same month last year
  - seasonal_mean  : mean of same calendar month in training data
  - drift_seasonal : same month last year x (last-12m mean / prior-12m mean)
  - harmonic_ridge : ridge regression on trend + Fourier(12, K=3) + lags 1,2,12
                     + rolling mean 3; target log1p. Implemented in numpy so
                     the coefficients can later be exported to JavaScript.
Also reports 3-month-ahead direct forecasts for seasonal_naive vs harmonic
(lags shifted so no future information is used).

Caveat (important): Austin has temperate seasonality. Malaysia is tropical;
timing/amplitude will differ. This proves the *method* on real data; local
calibration needs Malaysian shelter/rescuer intake logs.
"""
import json
import re
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).parent

def age_months(s):
    if not isinstance(s, str):
        return np.nan
    m = re.match(r"(\d+)\s+(year|month|week|day)", s.strip().lower())
    if not m:
        return np.nan
    n, unit = int(m.group(1)), m.group(2)
    return {"year": n * 12, "month": n, "week": n / 4.345, "day": n / 30.44}[unit]

df = pd.read_csv(HERE / "data/austin_cat_intakes.csv", parse_dates=["datetime"])
df["age_m"] = df["age_upon_intake"].map(age_months)
df["month"] = df["datetime"].dt.to_period("M")
monthly = pd.DataFrame({
    "cats": df.groupby("month").size(),
    "kittens": df[df.age_m < 6].groupby("month").size(),
    "stray_kittens": df[(df.age_m < 6) & (df.intake_type == "Stray")].groupby("month").size(),
}).fillna(0).astype(int)
monthly = monthly.reindex(pd.period_range(monthly.index.min(), monthly.index.max(), freq="M")).fillna(0)
monthly = monthly.iloc[1:-1]  # drop edge months
monthly.to_csv(HERE / "data/austin_monthly.csv")

y = monthly["kittens"].to_numpy(float)
months = np.array([p.month for p in monthly.index])
labels = [str(p) for p in monthly.index]

def features(t, hist, horizon=1):
    """Features to predict index t given history hist = y[:t-horizon+1]."""
    m = ((months[0] - 1 + t) % 12) + 1
    row = [1.0, t / 12.0]
    for k in (1, 2, 3):
        row += [np.sin(2 * np.pi * k * m / 12), np.cos(2 * np.pi * k * m / 12)]
    # lags relative to target, all strictly available at forecast time
    for lag in (horizon, horizon + 1, 12):
        row.append(np.log1p(hist[t - lag]) if t - lag < len(hist) else np.log1p(hist[-1]))
    row.append(np.log1p(np.mean(hist[-3:])))
    return np.array(row)

def fit_ridge(X, target, lam=1.0):
    mu, sd = X.mean(0), X.std(0); sd[sd == 0] = 1; mu[0], sd[0] = 0, 1
    Z = (X - mu) / sd
    A = Z.T @ Z + lam * np.eye(X.shape[1]); A[0, 0] -= lam
    return np.linalg.solve(A, Z.T @ target), mu, sd

def harmonic_predict(t, horizon=1):
    train_end = t - horizon + 1  # history available
    idx = list(range(13, train_end))
    X = np.vstack([features(i, y[:i - horizon + 1] if horizon > 1 else y[:i], horizon) for i in idx])
    # for training rows the lag definition must mirror forecast time
    w, mu, sd = fit_ridge(X, np.log1p(y[idx]))
    x = features(t, y[:train_end], horizon)
    return float(np.expm1(((x - mu) / sd) @ w))

def backtest(horizon=1, min_train=60):
    preds = {}
    for t in range(min_train, len(y)):
        hist = y[:t - horizon + 1]
        same = [y[i] for i in range(len(hist)) if months[i] == months[t]]
        p = {
            "seasonal_naive": y[t - 12],
            "seasonal_mean": float(np.mean(same)),
            "drift_seasonal": y[t - 12] * hist[-12:].mean() / hist[-24:-12].mean(),
            "harmonic_ridge": max(harmonic_predict(t, horizon), 0.0),
        }
        for k, v in p.items():
            preds.setdefault(k, []).append((t, v))
    out = {}
    for k, items in preds.items():
        idx = np.array([i for i, _ in items]); p = np.array([v for _, v in items]); a = y[idx]
        out[k] = {
            "n": int(len(a)),
            "MAE": round(float(np.mean(np.abs(p - a))), 2),
            "RMSE": round(float(np.sqrt(np.mean((p - a) ** 2))), 2),
            "MAPE_%": round(float(np.mean(np.abs(p - a) / a) * 100), 2),
            "bias": round(float(np.mean(p - a)), 2),
        }
    return out, preds

res1, preds1 = backtest(1)
res3, _ = backtest(3)

season = monthly.groupby(monthly.index.month)["kittens"].mean()
summary = {
    "rows_cat_intakes": int(len(df)),
    "age_parsed_share": round(float(df.age_m.notna().mean()), 4),
    "months": int(len(monthly)), "range": [labels[0], labels[-1]],
    "kittens_total": int(monthly.kittens.sum()),
    "kitten_share_of_cats": round(float(monthly.kittens.sum() / monthly.cats.sum()), 4),
    "avg_kittens_by_calendar_month": {int(k): round(float(v), 1) for k, v in season.items()},
    "peak_month": int(season.idxmax()), "trough_month": int(season.idxmin()),
    "peak_to_trough_ratio": round(float(season.max() / season.min()), 2),
    "backtest_1m_ahead": res1, "backtest_3m_ahead": res3,
    "backtest_period_1m": [labels[60], labels[-1]],
}
(HERE / "data/forecast_results.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
bt = pd.DataFrame({"month": [labels[i] for i, _ in preds1["harmonic_ridge"]],
                   "actual": [y[i] for i, _ in preds1["harmonic_ridge"]]})
for k, items in preds1.items():
    bt[k] = [round(v, 1) for _, v in items]
bt.to_csv(HERE / "data/backtest_1m.csv", index=False)
print(json.dumps(summary, indent=2))
