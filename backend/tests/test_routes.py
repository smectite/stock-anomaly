"""API tests via FastAPI TestClient with Yahoo mocked and DynamoDB via moto."""
from unittest.mock import patch

from moto import mock_aws

from app.config import get_settings
from app.models import Quote


def _quotes() -> list[Quote]:
    # AAA +10% (anomaly), BBB +2% (normal), CCC -15% (anomaly)
    return [
        Quote(symbol="AAA", company_name="Alpha", today_date="2024-01-03",
              today_close=110.0, prev_date="2024-01-02", prev_close=100.0),
        Quote(symbol="BBB", company_name="Beta", today_date="2024-01-03",
              today_close=102.0, prev_date="2024-01-02", prev_close=100.0),
        Quote(symbol="CCC", company_name="Gamma", today_date="2024-01-03",
              today_close=85.0, prev_date="2024-01-02", prev_close=100.0),
    ]


def test_health():
    from fastapi.testclient import TestClient

    from app.main import app

    with mock_aws():
        get_settings.cache_clear()
        with TestClient(app) as client:
            assert client.get("/health").json() == {"status": "ok"}


def test_refresh_and_anomalies_flow():
    from fastapi.testclient import TestClient

    from app.main import app

    get_settings.cache_clear()
    with mock_aws():
        with patch("app.services.yahoo.fetch_quotes", return_value=(_quotes(), [], [])):
            with TestClient(app) as client:
                # POST /refresh
                r = client.post("/refresh")
                assert r.status_code == 200, r.text
                body = r.json()
                assert body["fetched"] == 3
                assert body["stored"] == 3
                anomaly_syms = {a["symbol"] for a in body["anomalies"]}
                assert anomaly_syms == {"AAA", "CCC"}  # BBB excluded (+2%)

                # refresh persists both prev+today closes, so /anomalies can
                # recompute from the store directly (no extra seeding needed).
                a = client.get("/anomalies")
                assert a.status_code == 200
                syms = {row["symbol"] for row in a.json()}
                assert syms == {"AAA", "CCC"}
