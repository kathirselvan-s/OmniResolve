"""
OmniResolve v2 — SLA Breach Detection
Used by Celery beat task to periodically identify and alert on breaches.
"""
import logging
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update
from app.models import SLARecord, Complaint, EscalationLog
from app.sla.engine import SLAEngine

logger = logging.getLogger(__name__)
_engine = SLAEngine()


async def check_and_flag_breaches(db: AsyncSession) -> dict:
    """
    Scan all active SLA records and:
    - Mark breached if overdue
    - Create escalation log entries
    - Update complaint.sla_status

    Returns summary dict with counts.
    """
    now = datetime.utcnow()
    summary = {"checked": 0, "newly_breached": 0, "at_risk": 0, "errors": 0}

    try:
        q = await db.execute(
            select(SLARecord)
            .where(SLARecord.sla_breached.is_(False))
            .where(SLARecord.resolved_at.is_(None))
        )
        records = q.scalars().all()
        summary["checked"] = len(records)

        for record in records:
            try:
                status = _engine.compute_status(record)

                if status == "breached":
                    record.sla_breached = True
                    record.breach_type = (
                        "first_response"
                        if not record.first_responded_at
                        else "resolution"
                    )
                    # Update parent complaint
                    await db.execute(
                        update(Complaint)
                        .where(Complaint.id == record.complaint_id)
                        .values(sla_status="breached")
                    )
                    # Create escalation log
                    log = EscalationLog(
                        complaint_id=record.complaint_id,
                        escalated_by="system",
                        escalated_to="supervisor",
                        reason=f"SLA {record.breach_type} breach auto-escalation",
                    )
                    db.add(log)
                    summary["newly_breached"] += 1
                    logger.warning(
                        "SLA breached: complaint=%s priority=%s",
                        record.complaint_id, record.priority,
                    )

                elif status == "at_risk":
                    await db.execute(
                        update(Complaint)
                        .where(Complaint.id == record.complaint_id)
                        .values(sla_status="at_risk")
                    )
                    summary["at_risk"] += 1

            except Exception as inner:
                logger.error("Breach check failed for record %s: %s", record.id, inner)
                summary["errors"] += 1

        await db.commit()
    except Exception as outer:
        logger.error("Global breach scan failed: %s", outer)
        await db.rollback()

    return summary
