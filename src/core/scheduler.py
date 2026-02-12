"""Job scheduler for automated trading tasks."""

from datetime import datetime
from typing import Callable

from apscheduler.executors.pool import ProcessPoolExecutor, ThreadPoolExecutor
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger
import pytz

from src.core.config import settings
from src.core.logging import get_logger

logger = get_logger(__name__)

# Indian timezone
IST = pytz.timezone("Asia/Kolkata")

# Optional Redis support
try:
    from apscheduler.jobstores.redis import RedisJobStore
    REDIS_AVAILABLE = True
except ImportError:
    REDIS_AVAILABLE = False


class TradingScheduler:
    """Scheduler for trading operations."""

    def __init__(self):
        jobstores = {}
        if REDIS_AVAILABLE and settings.redis_url:
            try:
                jobstores["default"] = RedisJobStore(
                    host=settings.redis_url.split("://")[1].split(":")[0],
                    port=int(settings.redis_url.split(":")[-1].split("/")[0]),
                    db=int(settings.redis_url.split("/")[-1] or 0),
                )
            except Exception:
                logger.warning("Redis not available, using memory jobstore")

        executors = {
            "default": ThreadPoolExecutor(20),
            "processpool": ProcessPoolExecutor(5),
        }

        job_defaults = {
            "coalesce": False,
            "max_instances": 3,
            "misfire_grace_time": 60,
        }

        self.scheduler = AsyncIOScheduler(
            jobstores=jobstores,
            executors=executors,
            job_defaults=job_defaults,
            timezone=IST,
        )

    def add_market_hours_job(
        self,
        func: Callable,
        job_id: str,
        interval_seconds: int = 30,
        **kwargs,
    ):
        """Add a job that runs during market hours (9:15 AM - 3:30 PM IST, Mon-Fri)."""
        self.scheduler.add_job(
            func,
            IntervalTrigger(seconds=interval_seconds),
            id=job_id,
            replace_existing=True,
            **kwargs,
        )
        logger.info(f"Added market hours job: {job_id}", interval=interval_seconds)

    def add_pre_market_job(self, func: Callable, job_id: str, **kwargs):
        """Add a job that runs before market open (8:30 AM IST, Mon-Fri)."""
        self.scheduler.add_job(
            func,
            CronTrigger(hour=8, minute=30, day_of_week="mon-fri", timezone=IST),
            id=job_id,
            replace_existing=True,
            **kwargs,
        )
        logger.info(f"Added pre-market job: {job_id}")

    def add_post_market_job(self, func: Callable, job_id: str, **kwargs):
        """Add a job that runs after market close (4:00 PM IST, Mon-Fri)."""
        self.scheduler.add_job(
            func,
            CronTrigger(hour=16, minute=0, day_of_week="mon-fri", timezone=IST),
            id=job_id,
            replace_existing=True,
            **kwargs,
        )
        logger.info(f"Added post-market job: {job_id}")

    def add_daily_job(self, func: Callable, job_id: str, hour: int, minute: int = 0, **kwargs):
        """Add a job that runs daily at a specific time."""
        self.scheduler.add_job(
            func,
            CronTrigger(hour=hour, minute=minute, timezone=IST),
            id=job_id,
            replace_existing=True,
            **kwargs,
        )
        logger.info(f"Added daily job: {job_id}", time=f"{hour:02d}:{minute:02d}")

    @staticmethod
    def is_market_open() -> bool:
        """Check if Indian stock market is currently open."""
        now = datetime.now(IST)

        # Check if weekday (Monday = 0, Friday = 4)
        if now.weekday() > 4:
            return False

        # Market hours: 9:15 AM to 3:30 PM IST
        market_open = now.replace(hour=9, minute=15, second=0, microsecond=0)
        market_close = now.replace(hour=15, minute=30, second=0, microsecond=0)

        return market_open <= now <= market_close

    def start(self):
        """Start the scheduler."""
        self.scheduler.start()
        logger.info("Trading scheduler started")

    def shutdown(self):
        """Shutdown the scheduler."""
        self.scheduler.shutdown()
        logger.info("Trading scheduler stopped")


# Global scheduler instance
trading_scheduler = TradingScheduler()
