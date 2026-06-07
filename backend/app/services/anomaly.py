"""Pure anomaly computation — no I/O, fully unit-testable."""
from app.models import AnomalyRow, Quote


def pct_change(today_close: float, prev_close: float) -> float:
    """Signed percent change from prev_close to today_close."""
    if prev_close == 0:
        return 0.0
    return (today_close - prev_close) / prev_close * 100.0


def compute_anomalies(quotes: list[Quote], threshold: float) -> list[AnomalyRow]:
    """Return rows whose absolute percent change meets/exceeds the threshold.

    A move of exactly +/-threshold counts as an anomaly (>= comparison).
    Sorted by absolute magnitude, largest first.
    """
    rows: list[AnomalyRow] = []
    for q in quotes:
        change = pct_change(q.today_close, q.prev_close)
        if abs(change) >= threshold:
            rows.append(
                AnomalyRow(
                    symbol=q.symbol,
                    company_name=q.company_name,
                    today_close=round(q.today_close, 2),
                    prev_close=round(q.prev_close, 2),
                    pct_change=round(change, 2),
                )
            )
    rows.sort(key=lambda r: abs(r.pct_change), reverse=True)
    return rows
