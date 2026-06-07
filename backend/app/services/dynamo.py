"""DynamoDB persistence for close-price points.

Single table `stock_prices`: PK=symbol (S), SK=date (S, YYYY-MM-DD).
Writes are idempotent (same symbol+date overwrites), so re-running a refresh on
the same day is safe.
"""
import logging
from datetime import datetime, timezone
from decimal import Decimal

import boto3

from app.config import get_settings
from app.models import PricePoint, Quote

log = logging.getLogger("dynamo")


def _table():
    s = get_settings()
    kwargs = {"region_name": s.aws_region}
    if s.dynamodb_endpoint:
        # DynamoDB Local accepts any credentials.
        kwargs.update(
            endpoint_url=s.dynamodb_endpoint,
            aws_access_key_id="local",
            aws_secret_access_key="local",
        )
    return boto3.resource("dynamodb", **kwargs).Table(s.dynamodb_table)


def ensure_table() -> None:
    """Create the table if missing (used by local init / tests)."""
    s = get_settings()
    kwargs = {"region_name": s.aws_region}
    if s.dynamodb_endpoint:
        kwargs.update(
            endpoint_url=s.dynamodb_endpoint,
            aws_access_key_id="local",
            aws_secret_access_key="local",
        )
    client = boto3.client("dynamodb", **kwargs)
    existing = client.list_tables().get("TableNames", [])
    if s.dynamodb_table in existing:
        return
    client.create_table(
        TableName=s.dynamodb_table,
        KeySchema=[
            {"AttributeName": "symbol", "KeyType": "HASH"},
            {"AttributeName": "date", "KeyType": "RANGE"},
        ],
        AttributeDefinitions=[
            {"AttributeName": "symbol", "AttributeType": "S"},
            {"AttributeName": "date", "AttributeType": "S"},
        ],
        BillingMode="PAY_PER_REQUEST",
    )
    client.get_waiter("table_exists").wait(TableName=s.dynamodb_table)
    log.info("created table %s", s.dynamodb_table)


def put_quotes(quotes: list[Quote]) -> int:
    """Persist both the today and previous close for each quote.

    Writing both dated points means GET /anomalies can recompute from the two
    most-recent stored closes (durable across restarts) without re-fetching.
    Returns the count of today-points written (one per symbol).
    """
    table = _table()
    fetched_at = datetime.now(timezone.utc).isoformat()

    # Build items keyed by (symbol, date) and dedupe — a single BatchWrite cannot
    # contain duplicate keys (e.g. if prev_date == today_date for some quote).
    items: dict[tuple[str, str], dict] = {}
    for q in quotes:
        items[(q.symbol, q.prev_date)] = {
            "symbol": q.symbol,
            "date": q.prev_date,
            "close": Decimal(str(round(q.prev_close, 4))),
            "company_name": q.company_name,
            "fetched_at": fetched_at,
        }
        items[(q.symbol, q.today_date)] = {
            "symbol": q.symbol,
            "date": q.today_date,
            "close": Decimal(str(round(q.today_close, 4))),
            "company_name": q.company_name,
            "fetched_at": fetched_at,
        }

    with table.batch_writer() as batch:
        for item in items.values():
            batch.put_item(Item=item)
    return len(quotes)


def get_recent(symbol: str, limit: int = 30) -> list[PricePoint]:
    """Most-recent stored points for a symbol, newest first."""
    table = _table()
    resp = table.query(
        KeyConditionExpression=boto3.dynamodb.conditions.Key("symbol").eq(symbol),
        ScanIndexForward=False,
        Limit=limit,
    )
    return [_to_point(i) for i in resp.get("Items", [])]


def get_latest_two(symbol: str) -> list[PricePoint]:
    """The two most-recent stored points for a symbol, newest first."""
    return get_recent(symbol, limit=2)


def _to_point(item: dict) -> PricePoint:
    return PricePoint(
        symbol=item["symbol"],
        date=item["date"],
        close=float(item["close"]),
        company_name=item.get("company_name", item["symbol"]),
        fetched_at=item.get("fetched_at", ""),
    )
