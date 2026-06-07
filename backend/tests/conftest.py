"""Shared fixtures: fake AWS env + moto-backed DynamoDB table."""
import os

import pytest

# Set before boto3/app import so the SDK never reaches real AWS.
os.environ.setdefault("AWS_ACCESS_KEY_ID", "testing")
os.environ.setdefault("AWS_SECRET_ACCESS_KEY", "testing")
os.environ.setdefault("AWS_DEFAULT_REGION", "us-east-1")
# No DYNAMODB_ENDPOINT -> boto3 default endpoint, intercepted by moto.
os.environ.pop("DYNAMODB_ENDPOINT", None)
os.environ["DYNAMODB_TABLE"] = "stock_prices_test"
os.environ["ENABLE_SCHEDULER"] = "false"
os.environ["WATCHLIST"] = "AAA,BBB,CCC"
os.environ["ANOMALY_PCT"] = "8.0"


@pytest.fixture
def dynamo_table():
    """Provision the table inside a moto mock for the duration of a test."""
    from moto import mock_aws

    from app.config import get_settings
    from app.services import dynamo

    get_settings.cache_clear()
    with mock_aws():
        dynamo.ensure_table()
        yield
