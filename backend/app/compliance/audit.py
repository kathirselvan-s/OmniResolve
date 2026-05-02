"""
OmniResolve v2 — Compliance Audit Trail Writer
Records all compliance events to the compliance_audit table.
"""
import logging
from datetime import datetime
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import ComplianceAudit

logger = logging.getLogger(__name__)


async def write_audit_event(
    db: AsyncSession,
    event_type: str,
    outcome: str,
    complaint_id: Optional[str] = None,
    customer_id: Optional[str] = None,
    agent_id: Optional[str] = None,
    details: Optional[dict] = None,
) -> ComplianceAudit:
    """
    Write a compliance audit event to the database.

    Args:
        db: AsyncSession
        event_type: 'outbound_blocked' | 'dnc_check' | 'consent_change'
        outcome: 'approved' | 'blocked' | 'flagged'
        complaint_id: Optional UUID string
        customer_id: Optional UUID string
        agent_id: Optional string
        details: Optional dict with additional details

    Returns:
        The created ComplianceAudit record
    """
    try:
        audit = ComplianceAudit(
            event_type=event_type,
            complaint_id=complaint_id,
            customer_id=customer_id,
            agent_id=agent_id,
            details=details or {},
            outcome=outcome,
            created_at=datetime.utcnow(),
        )
        db.add(audit)
        await db.flush()
        logger.info(
            "Compliance audit: type=%s outcome=%s complaint=%s",
            event_type, outcome, complaint_id,
        )
        return audit
    except Exception as e:
        logger.error("Failed to write compliance audit event: %s", e)
        raise


async def get_audit_trail(
    db: AsyncSession,
    complaint_id: Optional[str] = None,
    customer_id: Optional[str] = None,
    event_type: Optional[str] = None,
    limit: int = 100,
    offset: int = 0,
) -> list[ComplianceAudit]:
    """Retrieve compliance audit records with optional filters."""
    from sqlalchemy import select

    q = select(ComplianceAudit).order_by(ComplianceAudit.created_at.desc())
    if complaint_id:
        q = q.where(ComplianceAudit.complaint_id == complaint_id)
    if customer_id:
        q = q.where(ComplianceAudit.customer_id == customer_id)
    if event_type:
        q = q.where(ComplianceAudit.event_type == event_type)

    result = await db.execute(q.limit(limit).offset(offset))
    return result.scalars().all()
