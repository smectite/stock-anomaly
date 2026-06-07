"""API endpoints."""
import logging

from fastapi import APIRouter, HTTPException

from app.models import AnomalyRow, PricePoint, RefreshResult
from app.services import dynamo, refresh

log = logging.getLogger("routes")
router = APIRouter()


@router.get("/health")
def health() -> dict:
    return {"status": "ok"}


@router.post("/refresh", response_model=RefreshResult)
def post_refresh() -> RefreshResult:
    """Fetch the watchlist now, persist, and return the computed anomalies."""
    try:
        return refresh.run_refresh()
    except Exception as exc:  # noqa: BLE001
        log.exception("refresh failed")
        raise HTTPException(status_code=502, detail=f"Refresh failed: {exc}") from exc


@router.get("/anomalies", response_model=list[AnomalyRow])
def get_anomalies() -> list[AnomalyRow]:
    """Anomalies computed from the latest two stored closes per ticker."""
    try:
        return refresh.anomalies_from_store()
    except Exception as exc:  # noqa: BLE001
        log.exception("anomalies read failed")
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.get("/prices/{symbol}", response_model=list[PricePoint])
def get_prices(symbol: str) -> list[PricePoint]:
    """Recent stored price points for a symbol (debug/detail)."""
    return dynamo.get_recent(symbol.upper())
