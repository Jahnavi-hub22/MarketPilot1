from __future__ import annotations

from typing import Any, Optional
import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest

from app.models.schemas import AnomalyMetrics, Severity, ThresholdConfig


def compute_anomaly_metrics(
    ohlcv_rows: list[dict[str, Any]],
    baseline_window: int = 20,
) -> AnomalyMetrics:
    """
    Performs genuine mathematical & ML anomaly detection on OHLCV market data:
      1. Volume Z-score against rolling 20-day baseline (excluding latest bar)
      2. Price return Z-score against rolling 20-day return distribution
      3. Historical volatility expansion ratio (5-day realized vol / 20-day realized vol)
      4. Scikit-learn IsolationForest multivariate outlier detection on [return, volume_ratio, intraday_range]
    """
    if len(ohlcv_rows) < 25:
        raise ValueError("At least 25 trading sessions are required for statistical baseline analysis.")

    df = pd.DataFrame(ohlcv_rows).copy()
    df["close"] = df["close"].astype(float)
    df["high"] = df["high"].astype(float)
    df["low"] = df["low"].astype(float)
    df["volume"] = df["volume"].astype(float)

    df["return_pct"] = df["close"].pct_change() * 100.0
    df["intraday_range_pct"] = ((df["high"] - df["low"]) / df["close"].replace(0, np.nan)) * 100.0

    # Baseline excludes the latest observation so spikes do not contaminate their own baseline
    hist = df.iloc[:-1].tail(baseline_window)
    latest = df.iloc[-1]
    prev = df.iloc[-2]

    mean_vol = float(hist["volume"].mean())
    std_vol = float(hist["volume"].std(ddof=0))
    std_vol = std_vol if std_vol > 1e-6 else max(mean_vol * 0.15, 1.0)

    latest_vol = float(latest["volume"])
    volume_ratio = latest_vol / max(mean_vol, 1.0)
    volume_z = (latest_vol - mean_vol) / std_vol

    hist_ret = hist["return_pct"].dropna()
    mean_ret = float(hist_ret.mean()) if len(hist_ret) else 0.0
    std_ret = float(hist_ret.std(ddof=0)) if len(hist_ret) else 1.0
    std_ret = std_ret if std_ret > 1e-4 else 0.85

    latest_ret = float(latest["return_pct"]) if not pd.isna(latest["return_pct"]) else 0.0
    price_z = (latest_ret - mean_ret) / std_ret

    # Volatility comparison (5-day vs 20-day annualized realized volatility)
    ret_series = df["return_pct"].dropna()
    vol_5d = float(ret_series.tail(5).std(ddof=0) * np.sqrt(252)) if len(ret_series) >= 5 else 15.0
    vol_20d = float(hist_ret.std(ddof=0) * np.sqrt(252)) if len(hist_ret) >= 5 else 15.0
    vol_20d_safe = max(vol_20d, 1.0)
    volatility_ratio = vol_5d / vol_20d_safe

    # Multivariate Isolation Forest on historical rows prior to latest bar
    df["roll_vol"] = df["volume"].rolling(10, min_periods=3).mean().shift(1).bfill()
    df["feat_vol_ratio"] = df["volume"] / df["roll_vol"].replace(0, 1.0)
    feat_cols = ["return_pct", "feat_vol_ratio", "intraday_range_pct"]
    feat_df = df[feat_cols].dropna()

    iso_score = 0.0
    iso_flagged = False
    if len(feat_df) >= 18:
        train_X = feat_df.iloc[:-1].to_numpy()
        test_X = feat_df.iloc[-1:].to_numpy()
        iso = IsolationForest(n_estimators=100, contamination=0.06, random_state=42)
        iso.fit(train_X)
        # decision_function < 0 indicates anomaly; invert so higher = more anomalous
        raw_df = float(iso.decision_function(test_X)[0])
        pred = int(iso.predict(test_X)[0])
        iso_score = round(-raw_df, 4)
        iso_flagged = pred == -1

    composite = (
        0.40 * abs(volume_z)
        + 0.30 * abs(price_z)
        + 0.20 * max(0.0, (volatility_ratio - 1.0) * 2.5)
        + 0.10 * (2.5 if iso_flagged else 0.0)
    )

    return AnomalyMetrics(
        latest_close=round(float(latest["close"]), 2),
        previous_close=round(float(prev["close"]), 2),
        price_change_pct=round(latest_ret, 2),
        latest_volume=int(latest_vol),
        rolling_mean_volume_20d=round(mean_vol, 0),
        volume_ratio=round(volume_ratio, 2),
        volume_z_score=round(volume_z, 2),
        price_return_z_score=round(price_z, 2),
        volatility_5d_pct=round(vol_5d, 2),
        volatility_20d_pct=round(vol_20d, 2),
        volatility_ratio=round(volatility_ratio, 2),
        isolation_forest_score=iso_score,
        isolation_forest_flagged=iso_flagged,
        composite_anomaly_score=round(composite, 2),
        baseline_window_days=baseline_window,
    )


def evaluate_thresholds(
    metrics: AnomalyMetrics,
    thresholds: ThresholdConfig,
) -> tuple[bool, Optional[str], Severity, str]:
    """
    Determines whether computed statistical metrics breach user/watchtower thresholds.
    Returns (is_anomaly, anomaly_type, severity, explanation).
    """
    triggers: list[str] = []
    if metrics.volume_z_score >= thresholds.volume_z_threshold:
        triggers.append(
            f"Volume Z-score {metrics.volume_z_score:.2f}σ breached threshold {thresholds.volume_z_threshold:.2f}σ "
            f"({metrics.volume_ratio:.2f}x of 20d avg volume)"
        )
    if abs(metrics.price_return_z_score) >= thresholds.price_z_threshold:
        triggers.append(
            f"Price return Z-score {metrics.price_return_z_score:.2f}σ breached ±{thresholds.price_z_threshold:.2f}σ "
            f"({metrics.price_change_pct:+.2f}% single-day move)"
        )
    if metrics.volatility_ratio >= thresholds.volatility_ratio_threshold:
        triggers.append(
            f"Short-term volatility expanded {metrics.volatility_ratio:.2f}x vs 20-day baseline "
            f"(5d={metrics.volatility_5d_pct:.1f}% vs 20d={metrics.volatility_20d_pct:.1f}%)"
        )

    # Require at least one explicit statistical threshold breach, or severe Isolation Forest + elevated Z
    is_anomaly = len(triggers) > 0 or (
        metrics.isolation_forest_flagged and (metrics.volume_z_score >= 1.8 or abs(metrics.price_return_z_score) >= 1.8)
    )
    if not is_anomaly:
        return False, None, "low", ""

    if metrics.isolation_forest_flagged:
        triggers.append(
            f"Isolation Forest flagged multivariate outlier (anomaly score {metrics.isolation_forest_score:+.3f})"
        )

    # Determine primary anomaly type
    if metrics.volume_z_score >= thresholds.volume_z_threshold and abs(metrics.price_return_z_score) >= thresholds.price_z_threshold:
        anomaly_type = "Volume & Price Shock"
    elif metrics.volume_z_score >= thresholds.volume_z_threshold:
        anomaly_type = "Abnormal Trading Volume Surge"
    elif abs(metrics.price_return_z_score) >= thresholds.price_z_threshold:
        anomaly_type = "Abnormal Price Repricing"
    elif metrics.volatility_ratio >= thresholds.volatility_ratio_threshold:
        anomaly_type = "Volatility Regime Expansion"
    else:
        anomaly_type = "Multivariate Statistical Outlier"

    # Determine severity
    score = metrics.composite_anomaly_score
    if score >= 5.0 or metrics.volume_z_score >= 4.0 or abs(metrics.price_return_z_score) >= 4.0:
        severity: Severity = "critical"
    elif score >= 3.3 or len(triggers) >= 3:
        severity = "high"
    elif score >= 2.2:
        severity = "medium"
    else:
        severity = "low"

    explanation = "; ".join(triggers) + "."
    return True, anomaly_type, severity, explanation
