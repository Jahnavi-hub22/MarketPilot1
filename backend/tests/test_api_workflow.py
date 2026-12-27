from __future__ import annotations

import os
import tempfile
from pathlib import Path
from fastapi.testclient import TestClient


# Isolate test SQLite DB before importing app
_tmp_dir = tempfile.mkdtemp(prefix="marketpilot_test_")
os.environ["SQLITE_DB_PATH"] = str(Path(_tmp_dir) / "test_marketpilot.db")
os.environ["MARKETPILOT_DATA_MODE"] = "demo"

from app.main import app  # noqa: E402

client = TestClient(app)


def test_health_and_market_overview():
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"

    m = client.get("/api/market/overview")
    assert m.status_code == 200
    data = m.json()
    index_names = [i["name"] for i in data["indices"]]
    assert "NIFTY 50" in index_names
    assert "S&P BSE SENSEX" in index_names
    assert len(data["stocks"]) >= 10
    assert data["provenance"]["is_live"] is False
    assert data["provenance"]["data_mode"] == "historical_replay"


def test_auth_watchlist_portfolio_and_full_investigation_workflow():
    # 1. Register & login a test user
    reg = client.post(
        "/api/auth/register",
        json={
            "email": "student.tester@marketpilot.in",
            "password": "TestPassword@123",
            "full_name": "Test Student",
            "role": "student",
        },
    )
    assert reg.status_code == 200
    token = reg.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    me = client.get("/api/auth/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["email"] == "student.tester@marketpilot.in"

    # 2. Add symbol to watchlist with custom threshold
    wl_add = client.post(
        "/api/watchlists",
        headers=headers,
        json={"symbol": "INFY", "volume_z_threshold": 2.2, "price_z_threshold": 2.2, "volatility_ratio_threshold": 1.6, "auto_investigate": True},
    )
    assert wl_add.status_code == 200
    assert wl_add.json()["symbol"] == "INFY"

    # 3. Trigger Demo Scenario (Infosys cyber disclosure + unusual volume) -> Auto-activates 7 agents
    demo = client.post("/api/watchtower/demo-scenario/infy_cyber_disclosure_reaction", headers=headers)
    assert demo.status_code == 200
    demo_data = demo.json()
    assert demo_data["anomalies_detected"] >= 1
    assert demo_data["investigations_triggered"] >= 1

    inv = next((i for i in demo_data["investigations"] if i["symbol"] == "INFY"), demo_data["investigations"][0])
    assert len(inv["agent_traces"]) == 7
    assert len(inv["report"]["verified_facts"]) >= 2
    assert len(inv["report"]["ai_hypotheses"]) >= 1
    assert len(inv["report"]["alternative_explanations"]) >= 1
    assert len(inv["report"]["uncertainties"]) >= 1

    # 4. Ask AI Assistant about the investigation & cyber context
    ask = client.post(
        "/api/assistant/query",
        headers=headers,
        json={"question": "Why did INFY get flagged and are there cybersecurity incidents?", "symbol": "INFY", "investigation_id": inv["id"]},
    )
    assert ask.status_code == 200
    assert "INFY" in ask.json()["answer"] or "Infosys" in ask.json()["answer"]

    # 5. Portfolio Risk Awareness CRUD
    port = client.post(
        "/api/portfolio/holdings",
        headers=headers,
        json={"symbol": "INFY", "quantity": 20, "average_buy_price": 1500.0, "notes": "Test IT position"},
    )
    assert port.status_code == 200
    pdata = port.json()
    assert pdata["total_invested"] == 30000.0
    assert len(pdata["holdings"]) == 1
    assert pdata["concentration_hhi"] == 10000.0
    assert pdata["concentration_label"] == "High Concentration"

    # 6. Intelligence endpoints
    assert client.get("/api/intelligence/news").status_code == 200
    assert client.get("/api/intelligence/economic").status_code == 200
    assert client.get("/api/intelligence/cyber").status_code == 200
    assert client.get("/api/intelligence/business/HDFCBANK").status_code == 200
    assert client.get("/api/settings/status").status_code == 200
