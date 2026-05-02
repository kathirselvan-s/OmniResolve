"""
OmniResolve v2 — Complaint Processing Celery Tasks
Async complaint pipeline triggered after initial HTTP response.
"""
import asyncio
import logging
from app.tasks.celery_app import celery_app
from app.database import AsyncSessionLocal
from app.pipeline.ollama_pipeline import OllamaPipeline
from sqlalchemy import select
from app.models import Complaint

logger = logging.getLogger(__name__)
_pipeline = OllamaPipeline()


@celery_app.task(name="app.tasks.complaint_tasks.process_complaint", bind=True, max_retries=2)
def process_complaint(self, complaint_id: str):
    """Run the full 8-step AI pipeline for a complaint."""
    try:
        result = asyncio.run(_process(complaint_id))
        return result
    except Exception as exc:
        logger.error("Complaint processing failed for %s: %s", complaint_id, exc)
        raise self.retry(exc=exc, countdown=30)


async def _process(complaint_id: str):
    async with AsyncSessionLocal() as db:
        q = await db.execute(select(Complaint).where(Complaint.id == complaint_id))
        complaint = q.scalar_one_or_none()
        if not complaint:
            logger.error("Complaint %s not found", complaint_id)
            return None

        result = await _pipeline.process(complaint, db)
        await db.commit()
        logger.info(
            "Pipeline complete: id=%s category=%s priority=%s time=%dms",
            complaint_id, result.category, result.priority, result.processing_time_ms,
        )
        return {
            "complaint_id": complaint_id,
            "category": result.category,
            "priority": result.priority,
            "processing_time_ms": result.processing_time_ms,
        }
