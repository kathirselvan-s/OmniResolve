"""
OmniResolve v2 — SLA Celery Tasks
Periodic task to detect and alert on SLA breaches.
"""
import asyncio
import logging
from app.tasks.celery_app import celery_app
from app.database import AsyncSessionLocal
from app.sla.breach import check_and_flag_breaches

logger = logging.getLogger(__name__)


@celery_app.task(name="app.tasks.sla_tasks.check_and_alert_breaches", bind=True, max_retries=3)
def check_and_alert_breaches(self):
    """Periodic task: scan SLA records and flag any breaches."""
    try:
        result = asyncio.run(_run_breach_check())
        logger.info("SLA breach check complete: %s", result)
        return result
    except Exception as exc:
        logger.error("SLA breach task failed: %s", exc)
        raise self.retry(exc=exc, countdown=60)


async def _run_breach_check():
    async with AsyncSessionLocal() as db:
        return await check_and_flag_breaches(db)
