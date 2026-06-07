"""DynamoDB persistence tests against a moto-mocked table."""
from app.models import Quote
from app.services import dynamo


def _quote(symbol: str, today_date: str, today_close: float,
           prev_date: str, prev_close: float) -> Quote:
    return Quote(
        symbol=symbol,
        company_name=f"{symbol} Inc",
        today_date=today_date,
        today_close=today_close,
        prev_date=prev_date,
        prev_close=prev_close,
    )


def test_put_writes_both_days(dynamo_table):
    # One quote persists two dated points (prev + today).
    dynamo.put_quotes([_quote("AAA", "2024-01-03", 110.0, "2024-01-02", 100.0)])
    recent = dynamo.get_recent("AAA")
    assert [p.date for p in recent] == ["2024-01-03", "2024-01-02"]  # newest first
    assert recent[0].close == 110.0
    assert recent[1].close == 100.0


def test_get_latest_two(dynamo_table):
    dynamo.put_quotes([_quote("BBB", "2024-01-03", 105.0, "2024-01-02", 100.0)])
    dynamo.put_quotes([_quote("BBB", "2024-01-04", 120.0, "2024-01-03", 105.0)])

    two = dynamo.get_latest_two("BBB")
    assert len(two) == 2
    assert two[0].date == "2024-01-04" and two[0].close == 120.0
    assert two[1].date == "2024-01-03" and two[1].close == 105.0


def test_idempotent_same_day_overwrite(dynamo_table):
    dynamo.put_quotes([_quote("CCC", "2024-01-02", 50.0, "2024-01-01", 40.0)])
    # Same dates re-fetched with new closes -> overwrite, not duplicate.
    dynamo.put_quotes([_quote("CCC", "2024-01-02", 55.0, "2024-01-01", 45.0)])
    recent = dynamo.get_recent("CCC")
    assert len(recent) == 2  # 2024-01-02 and 2024-01-01
    assert recent[0].date == "2024-01-02" and recent[0].close == 55.0
    assert recent[1].date == "2024-01-01" and recent[1].close == 45.0
