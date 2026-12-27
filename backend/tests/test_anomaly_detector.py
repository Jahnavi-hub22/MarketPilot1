from __future__ import annotations

from app.data.historical_scenarios import generate_historical_series
from app.engine.anomaly_detector import compute_anomaly_metrics, evaluate_thresholds
from app.models.schemas import ThresholdConfig


def test_anomaly_detected_on_hdfc_demo_scenario():
    rows = generate_historical_series("HDFCBANK", days=60, scenario_id="hdfcbank_nim_volume_shock")
    metrics = compute_anomaly_metrics(rows)

    assert metrics.volume_ratio > 3.0
    assert metrics.volume_z_score >= 2.5
    assert metrics.price_change_pct < -5.0

    is_anom, anom_type, severity, explanation = evaluate_thresholds(metrics, ThresholdConfig())
    assert is_anom is True
    assert anom_type == "Volume & Price Shock"
    assert severity in ("high", "critical")
    assert "Volume Z-score" in explanation


def test_normal_session_not_flagged_with_standard_thresholds():
    rows = generate_historical_series("TCS", days=60, scenario_id=None)
    metrics = compute_anomaly_metrics(rows)

    is_anom, _, _, _ = evaluate_thresholds(metrics, ThresholdConfig())
    assert is_anom is False
