"""Yahoo Finance data access via the public v8 chart endpoint.

yfinance's `download()` path depends on a crumb/cookie handshake that is brittle
(empty-body JSONDecodeError observed in containerized/proxied environments). The
`v8/finance/chart` endpoint needs no crumb and returns OHLC + metadata in one
call, so we query it directly with httpx. A 5-day daily range yields the last two
*trading* days (weekends/holidays handled automatically).
"""
import logging

import httpx

from app.models import Quote

log = logging.getLogger("yahoo")

_HOSTS = ["https://query1.finance.yahoo.com", "https://query2.finance.yahoo.com"]
_HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; stock-anomaly/1.0)"}
_TIMEOUT = httpx.Timeout(15.0)


def _chart_url(host: str, symbol: str) -> str:
    return f"{host}/v8/finance/chart/{symbol}?range=5d&interval=1d"


def _fetch_one(client: httpx.Client, symbol: str) -> Quote | None:
    """Fetch a single symbol's last two daily closes. None if <2 available."""
    last_err: Exception | None = None
    for host in _HOSTS:
        try:
            resp = client.get(_chart_url(host, symbol), headers=_HEADERS)
            resp.raise_for_status()
            payload = resp.json()
            result = payload["chart"]["result"][0]
            meta = result["meta"]
            timestamps = result.get("timestamp") or []
            closes = result["indicators"]["quote"][0].get("close") or []

            # Pair timestamps with closes, dropping nulls (non-trading/partial).
            points = [
                (ts, c)
                for ts, c in zip(timestamps, closes)
                if c is not None
            ]
            if len(points) < 2:
                return None

            (prev_ts, prev_close), (today_ts, today_close) = points[-2], points[-1]
            company = (
                meta.get("shortName")
                or meta.get("longName")
                or meta.get("symbol")
                or symbol
            )
            return Quote(
                symbol=symbol,
                company_name=company,
                today_date=_to_date(today_ts),
                today_close=float(today_close),
                prev_date=_to_date(prev_ts),
                prev_close=float(prev_close),
            )
        except Exception as exc:  # noqa: BLE001 - try next host, then report
            last_err = exc
            continue
    if last_err:
        raise last_err
    return None


def _to_date(epoch: int) -> str:
    from datetime import datetime, timezone

    return datetime.fromtimestamp(epoch, tz=timezone.utc).strftime("%Y-%m-%d")


def fetch_quotes(symbols: list[str]) -> tuple[list[Quote], list[str], list[str]]:
    """Fetch two-day quotes per symbol.

    Returns (quotes, skipped, failed):
      - quotes: symbols with >= 2 trading days of closes
      - skipped: symbols with < 2 days of data
      - failed: symbols that errored
    """
    quotes: list[Quote] = []
    skipped: list[str] = []
    failed: list[str] = []

    with httpx.Client(timeout=_TIMEOUT) as client:
        for sym in symbols:
            try:
                quote = _fetch_one(client, sym)
                if quote is None:
                    skipped.append(sym)
                else:
                    quotes.append(quote)
            except Exception as exc:  # noqa: BLE001 - isolate per-symbol failures
                log.warning("fetch failed for %s: %s", sym, exc)
                failed.append(sym)

    return quotes, skipped, failed
