"""
OmniResolve v2 — Regulatory Reporting Router
RBI Banking Ombudsman-compliant report generation.
"""
import csv
import io
import json
from datetime import datetime, timedelta
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse
from sqlalchemy import select, func, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import Complaint, SLARecord, EscalationLog, ComplianceAudit

router = APIRouter(prefix="/api/v1/regulatory", tags=["Regulatory"])


def _get_period_range(period: str) -> tuple[datetime, datetime]:
    now = datetime.utcnow()
    if period == "monthly":
        start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        end = now
    elif period == "quarterly":
        quarter_month = ((now.month - 1) // 3) * 3 + 1
        start = now.replace(month=quarter_month, day=1, hour=0, minute=0, second=0, microsecond=0)
        end = now
    elif period == "annual":
        start = now.replace(month=1, day=1, hour=0, minute=0, second=0, microsecond=0)
        end = now
    else:
        start = now - timedelta(days=30)
        end = now
    return start, end


async def _build_report(db: AsyncSession, period: str) -> dict:
    start, end = _get_period_range(period)

    # Total complaints
    total_q = await db.execute(
        select(func.count(Complaint.id)).where(
            Complaint.created_at.between(start, end)
        )
    )
    total = total_q.scalar() or 0

    # By category
    cat_q = await db.execute(
        select(Complaint.category, func.count(Complaint.id))
        .where(Complaint.created_at.between(start, end))
        .group_by(Complaint.category)
    )
    by_category = {row[0] or "Uncategorised": row[1] for row in cat_q.fetchall()}

    # By channel
    ch_q = await db.execute(
        select(Complaint.channel, func.count(Complaint.id))
        .where(Complaint.created_at.between(start, end))
        .group_by(Complaint.channel)
    )
    by_channel = {row[0]: row[1] for row in ch_q.fetchall()}

    # Resolved
    resolved_q = await db.execute(
        select(func.count(Complaint.id)).where(
            Complaint.created_at.between(start, end),
            Complaint.status.in_(["resolved", "closed"]),
        )
    )
    resolved = resolved_q.scalar() or 0
    resolution_rate = round(resolved / total, 4) if total > 0 else 0.0

    # Escalated
    esc_q = await db.execute(
        select(func.count(EscalationLog.id)).where(
            EscalationLog.escalated_at.between(start, end)
        )
    )
    escalated = esc_q.scalar() or 0

    # SLA breaches
    breach_q = await db.execute(
        select(func.count(SLARecord.id)).where(
            SLARecord.created_at.between(start, end),
            SLARecord.sla_breached.is_(True),
        )
    )
    sla_breaches = breach_q.scalar() or 0
    sla_compliance_pct = round((1 - sla_breaches / total) * 100, 2) if total > 0 else 100.0

    # Pending > 30 days
    cutoff = datetime.utcnow() - timedelta(days=30)
    pending_q = await db.execute(
        select(func.count(Complaint.id)).where(
            Complaint.created_at < cutoff,
            Complaint.status.not_in(["resolved", "closed"]),
        )
    )
    pending_30 = pending_q.scalar() or 0

    return {
        "period": period,
        "from_date": start.isoformat(),
        "to_date": end.isoformat(),
        "generated_at": datetime.utcnow().isoformat(),
        "total_complaints": total,
        "resolved_complaints": resolved,
        "resolution_rate_pct": round(resolution_rate * 100, 2),
        "escalated_complaints": escalated,
        "sla_breaches": sla_breaches,
        "sla_compliance_pct": sla_compliance_pct,
        "pending_beyond_30_days": pending_30,
        "complaints_by_category": by_category,
        "complaints_by_channel": by_channel,
    }


@router.get("/report")
async def regulatory_report(
    db: Annotated[AsyncSession, Depends(get_db)],
    period: str = Query("monthly", pattern="^(monthly|quarterly|annual)$"),
    format: str = Query("json", pattern="^(json|csv)$"),
):
    """
    Generate RBI Banking Ombudsman-compliant regulatory report.
    Supports monthly, quarterly, and annual periods in JSON or CSV.
    """
    report = await _build_report(db, period)

    if format == "csv":
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(["Metric", "Value"])
        for k, v in report.items():
            if isinstance(v, dict):
                for sk, sv in v.items():
                    writer.writerow([f"{k}.{sk}", sv])
            else:
                writer.writerow([k, v])
        output.seek(0)
        filename = f"omniresolve_regulatory_{period}_{datetime.utcnow().strftime('%Y%m%d')}.csv"
        return StreamingResponse(
            iter([output.getvalue()]),
            media_type="text/csv",
            headers={"Content-Disposition": f"attachment; filename={filename}"},
        )

    return report


@router.get("/audit")
async def compliance_audit_trail(
    db: Annotated[AsyncSession, Depends(get_db)],
    limit: int = Query(100, le=500),
    offset: int = 0,
    event_type: str | None = None,
    outcome: str | None = None,
):
    """Return the compliance audit trail."""
    q = select(ComplianceAudit).order_by(ComplianceAudit.created_at.desc())
    if event_type:
        q = q.where(ComplianceAudit.event_type == event_type)
    if outcome:
        q = q.where(ComplianceAudit.outcome == outcome)

    result = await db.execute(q.limit(limit).offset(offset))
    records = result.scalars().all()
    return [
        {
            "id": r.id,
            "event_type": r.event_type,
            "complaint_id": r.complaint_id,
            "customer_id": r.customer_id,
            "agent_id": r.agent_id,
            "details": r.details,
            "outcome": r.outcome,
            "created_at": r.created_at.isoformat(),
        }
        for r in records
    ]
