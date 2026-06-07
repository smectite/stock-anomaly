"""Refresh orchestration: fetch -> persist -> compute anomalies.

Ties the yahoo, dynamo, and anomaly services together. Used by both the manual
POST /refresh endpoint and the scheduled job.
"""
import logging

from app.config import get_settings
from app.models import AnomalyRow, Quote, RefreshResult
from app.services import dynamo, yahoo
from app.services.anomaly import compute_anomalies

log = logging.getLogger("refresh")


def run_refresh() -> RefreshResult:
    """Fetch the watchlist, persist today's closes, and compute anomalies."""
    settings = get_settings()
    symbols = settings.watchlist_symbols

    quotes, skipped, failed = yahoo.fetch_quotes(symbols)
    stored = dynamo.put_quotes(quotes) if quotes else 0
    anomalies = compute_anomalies(quotes, settings.anomaly_pct)
    as_of = quotes[0].today_date if quotes else ""

    log.info(
        "refresh: fetched=%d stored=%d anomalies=%d skipped=%d failed=%d",
        len(quotes), stored, len(anomalies), len(skipped), len(failed),
    )
    return RefreshResult(
        fetched=len(quotes),
        stored=stored,
        anomalies=anomalies,
        skipped=skipped,
        failed=failed,
        as_of=as_of,
    )


def anomalies_from_store() -> list[AnomalyRow]:
    """Recompute anomalies from the two most-recent stored closes per symbol.

    Durable read path for GET /anomalies — survives process restarts without a
    re-fetch. Symbols with < 2 stored days are skipped.
    """
    settings = get_settings()
    quotes: list[Quote] = []
    for sym in settings.watchlist_symbols:
        points = dynamo.get_latest_two(sym)  # newest first
        if len(points) < 2:
            continue
        today, prev = points[0], points[1]
        quotes.append(
            Quote(
                symbol=sym,
                company_name=today.company_name,
                today_date=today.date,
                today_close=today.close,
                prev_date=prev.date,
                prev_close=prev.close,
            )
        )
    return compute_anomalies(quotes, settings.anomaly_pct)
