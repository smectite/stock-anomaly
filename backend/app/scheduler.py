"""APScheduler setup for the daily post-close refresh."""
import logging

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger

from app.config import get_settings
from app.services.refresh import run_refresh

log = logging.getLogger("scheduler")

_scheduler: AsyncIOScheduler | None = None


def _job() -> None:
    log.info("scheduled refresh starting")
    try:
        result = run_refresh()
        log.info("scheduled refresh done: %d anomalies", len(result.anomalies))
    except Exception:  # noqa: BLE001
        log.exception("scheduled refresh failed")


def start_scheduler() -> None:
    global _scheduler
    settings = get_settings()
    if not settings.enable_scheduler or _scheduler is not None:
        return
    _scheduler = AsyncIOScheduler(timezone=settings.schedule_timezone)
    _scheduler.add_job(
        _job,
        CronTrigger(
            day_of_week="mon-fri",
            hour=settings.schedule_hour,
            minute=settings.schedule_minute,
            timezone=settings.schedule_timezone,
        ),
        id="daily_refresh",
        replace_existing=True,
    )
    _scheduler.start()
    log.info(
        "scheduler started: %02d:%02d %s mon-fri",
        settings.schedule_hour, settings.schedule_minute, settings.schedule_timezone,
    )


def shutdown_scheduler() -> None:
    global _scheduler
    if _scheduler is not None:
        _scheduler.shutdown(wait=False)
        _scheduler = None
