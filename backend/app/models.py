"""Pydantic models shared across services and API responses."""
from pydantic import BaseModel


class Quote(BaseModel):
    """A two-day price snapshot for one ticker, fetched from Yahoo."""

    symbol: str
    company_name: str
    today_date: str  # YYYY-MM-DD
    today_close: float
    prev_date: str
    prev_close: float


class PricePoint(BaseModel):
    """A single stored close price (one DynamoDB item)."""

    symbol: str
    date: str
    close: float
    company_name: str
    fetched_at: str


class AnomalyRow(BaseModel):
    """One row in the anomalies grid."""

    symbol: str
    company_name: str
    today_close: float
    prev_close: float
    pct_change: float  # signed percent


class RefreshResult(BaseModel):
    """Outcome of a refresh run."""

    fetched: int
    stored: int
    anomalies: list[AnomalyRow]
    skipped: list[str]  # symbols with <2 days of data
    failed: list[str]  # symbols that errored during fetch
    as_of: str  # YYYY-MM-DD of today's close used
