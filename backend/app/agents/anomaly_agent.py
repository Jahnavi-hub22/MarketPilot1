from __future__ import annotations

from datetime import datetime, timezone
import time
import uuid

from app.agents.state import InvestigationState
from app.engine.anomaly_detector import compute_anomaly_metrics
from app.models.schemas import ThresholdConfig
from app.engine.anomaly_detector import evaluate_thresholds


def anomaly_detection_agent(state: InvestigationState) -> dict:
    t0 = time.perf_counter()
    rows = state["ohlcv_rows"]
    alert = state.get("alert")

    if alert and alert.get("metrics"):
        metrics_dict = alert["metrics"]
        from app.models.schemas import AnomalyMetrics

        metrics_obj = AnomalyMetrics(**metrics_dict)
    else:
        metrics_obj = compute_anomaly_metrics(rows)
        metrics_dict = metrics_obj.model_dump()

    th = ThresholdConfig()
    is_anom, anom_type, severity, explanation = evaluate_thresholds(metrics_obj, th)

    why_text = (
        explanation
        if is_anom
        else (
            f"Manual investigation requested; statistical metrics are within normal thresholds "
            f"(Volume Z={metrics_obj.volume_z_score:.2f}σ, Return Z={metrics_obj.price_return_z_score:.2f}σ)."
        )
    )

    ev = {
        "id": f"ev-anom-{uuid.uuid4().hex[:8]}",
        "agent_name": "Agent 6: Anomaly Detection Agent",
        "category": "statistical",
        "claim_type": "statistical_observation",
        "summary": (
            f"Latest close ₹{metrics_obj.latest_close:,.2f} ({metrics_obj.price_change_pct:+.2f}%), "
            f"volume {metrics_obj.latest_volume:,} ({metrics_obj.volume_ratio:.2f}x 20d mean, Z={metrics_obj.volume_z_score:+.2f}σ), "
            f"volatility ratio {metrics_obj.volatility_ratio:.2f}x, Isolation Forest flagged={metrics_obj.isolation_forest_flagged}."
        ),
        "source_name": state.get("data_source", "Market Data Engine"),
        "source_url": None,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "credibility": "high",
        "supports_explanation": why_text,
    }

    dur = max(1, int((time.perf_counter() - t0) * 1000))
    trace = {
        "agent_name": "Agent 6: Anomaly Detection Agent",
        "role": "Statistical Anomaly & Outlier Prioritisation",
        "status": "completed",
        "duration_ms": dur,
        "summary": why_text,
        "key_findings": [
            f"Volume Z-score: {metrics_obj.volume_z_score:+.2f}σ ({metrics_obj.volume_ratio:.2f}x 20d average)",
            f"Price Return Z-score: {metrics_obj.price_return_z_score:+.2f}σ ({metrics_obj.price_change_pct:+.2f}%)",
            f"Volatility Ratio (5d/20d): {metrics_obj.volatility_ratio:.2f}x",
            f"Isolation Forest Outlier: {'Yes' if metrics_obj.isolation_forest_flagged else 'No'} (score={metrics_obj.isolation_forest_score:+.3f})",
        ],
        "evidence_count": 1,
    }

    return {
        "anomaly_metrics": {
            **metrics_dict,
            "is_anomaly": is_anom,
            "anomaly_type": anom_type or "Manual Review",
            "severity": severity if is_anom else "low",
            "why_flagged": why_text,
        },
        "evidence_items": [*(state.get("evidence_items") or []), ev],
        "agent_traces": [*(state.get("agent_traces") or []), trace],
    }
