"""Unit tests for the pure anomaly logic, including the +/-8% boundary."""
from app.models import Quote
from app.services.anomaly import compute_anomalies, pct_change


def _quote(symbol: str, today: float, prev: float) -> Quote:
    return Quote(
        symbol=symbol,
        company_name=f"{symbol} Inc",
        today_date="2024-01-02",
        today_close=today,
        prev_date="2024-01-01",
        prev_close=prev,
    )


def test_pct_change_basic():
    assert pct_change(110, 100) == 10.0
    assert pct_change(90, 100) == -10.0


def test_pct_change_zero_prev_safe():
    assert pct_change(50, 0) == 0.0


def test_boundary_exactly_8pct_is_anomaly():
    # +8% and -8% both qualify (>= comparison).
    up = _quote("UP", 108.0, 100.0)
    down = _quote("DOWN", 92.0, 100.0)
    rows = compute_anomalies([up, down], threshold=8.0)
    symbols = {r.symbol for r in rows}
    assert symbols == {"UP", "DOWN"}


def test_just_under_threshold_excluded():
    q = _quote("MID", 107.9, 100.0)  # +7.9%
    rows = compute_anomalies([q], threshold=8.0)
    assert rows == []


def test_sorted_by_magnitude_desc():
    rows = compute_anomalies(
        [_quote("A", 109.0, 100.0), _quote("B", 80.0, 100.0)],  # +9%, -20%
        threshold=8.0,
    )
    assert [r.symbol for r in rows] == ["B", "A"]
    assert rows[0].pct_change == -20.0
    assert rows[1].pct_change == 9.0


def test_pct_change_rounding():
    q = _quote("R", 108.333, 100.0)
    rows = compute_anomalies([q], threshold=8.0)
    assert rows[0].pct_change == 8.33
