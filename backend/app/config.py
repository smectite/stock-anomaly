"""Application settings, loaded from environment with sensible local defaults."""
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # AWS / DynamoDB
    aws_region: str = "us-east-1"
    # Set for DynamoDB Local; leave unset to use real AWS via the task/IAM role.
    dynamodb_endpoint: str | None = None
    dynamodb_table: str = "stock_prices"

    # Watchlist: comma-separated tickers. Defaults to ~30 large caps.
    watchlist: str = (
        "AAPL,MSFT,GOOGL,AMZN,NVDA,META,TSLA,BRK-B,JPM,V,"
        "JNJ,WMT,PG,MA,HD,CVX,ABBV,KO,PEP,COST,"
        "MRK,AVGO,ADBE,CRM,NFLX,AMD,INTC,DIS,BA,GE"
    )

    # Anomaly threshold (percent, absolute). 8% per spec.
    anomaly_pct: float = 8.0

    # APScheduler cron for the post-close daily refresh (US/Eastern).
    schedule_hour: int = 16
    schedule_minute: int = 30
    schedule_timezone: str = "America/New_York"
    enable_scheduler: bool = True

    # CORS origins for the Next.js dev server.
    cors_origins: str = "http://localhost:3000"

    @property
    def watchlist_symbols(self) -> list[str]:
        return [s.strip().upper() for s in self.watchlist.split(",") if s.strip()]

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
