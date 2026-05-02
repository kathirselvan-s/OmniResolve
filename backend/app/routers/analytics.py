"""
OmniResolve v2 — Analytics Router
KPIs, trends, root cause clusters, and SLA breach analysis.
"""
from datetime import datetime, timedelta
from typing import Annotated, Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select, func, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import Complaint, AIAnalysis, SLARecord, EscalationLog

router = APIRouter(prefix="/api/v1/analytics", tags=["Analytics"])


@router.get("/kpis")
async def get_kpis(
    db: Annotated[AsyncSession, Depends(get_db)],
    days: int = Query(30, ge=1, le=365),
):
    """Return headline KPI metrics for the dashboard."""
    since = datetime.utcnow() - timedelta(days=days)

    total_q = await db.execute(
        select(func.count(Complaint.id)).where(Complaint.created_at >= since)
    )
    total = total_q.scalar() or 0

    resolved_q = await db.execute(
        select(func.count(Complaint.id)).where(
            Complaint.created_at >= since,
            Complaint.status.in_(["resolved", "closed"]),
        )
    )
    resolved = resolved_q.scalar() or 0

    breach_q = await db.execute(
        select(func.count(SLARecord.id)).where(
            SLARecord.created_at >= since,
            SLARecord.sla_breached.is_(True),
        )
    )
    breaches = breach_q.scalar() or 0

    esc_q = await db.execute(
        select(func.count(EscalationLog.id)).where(
            EscalationLog.escalated_at >= since
        )
    )
    escalations = esc_q.scalar() or 0

    resolution_rate = round(resolved / total * 100, 1) if total > 0 else 0.0
    sla_compliance = round((1 - breaches / total) * 100, 1) if total > 0 else 100.0
    escalation_rate = round(escalations / total * 100, 1) if total > 0 else 0.0

    return {
        "period_days": days,
        "total_complaints": total,
        "resolved_complaints": resolved,
        "resolution_rate_pct": resolution_rate,
        "sla_compliance_pct": sla_compliance,
        "escalation_rate_pct": escalation_rate,
        "sla_breaches": breaches,
        "escalations": escalations,
    }


@router.get("/category-trend")
async def category_trend(
    db: Annotated[AsyncSession, Depends(get_db)],
    days: int = Query(30, ge=7, le=90),
):
    """Daily complaint counts by category for the last N days."""
    since = datetime.utcnow() - timedelta(days=days)
    q = await db.execute(
        select(
            func.date_trunc("day", Complaint.created_at).label("day"),
            Complaint.category,
            func.count(Complaint.id).label("count"),
        )
        .where(Complaint.created_at >= since)
        .group_by(text("day"), Complaint.category)
        .order_by(text("day"))
    )
    rows = q.fetchall()
    return [{"day": str(r.day)[:10], "category": r.category, "count": r.count} for r in rows]


@router.get("/sentiment-heatmap")
async def sentiment_heatmap(
    db: Annotated[AsyncSession, Depends(get_db)],
    days: int = Query(30, ge=7, le=90),
):
    """Daily sentiment distribution for heatmap visualisation."""
    since = datetime.utcnow() - timedelta(days=days)
    q = await db.execute(
        select(
            func.date_trunc("day", Complaint.created_at).label("day"),
            Complaint.sentiment_label,
            func.count(Complaint.id).label("count"),
        )
        .where(Complaint.created_at >= since)
        .where(Complaint.sentiment_label.isnot(None))
        .group_by(text("day"), Complaint.sentiment_label)
        .order_by(text("day"))
    )
    rows = q.fetchall()
    return [{"day": str(r.day)[:10], "sentiment": r.sentiment_label, "count": r.count} for r in rows]


@router.get("/channel-distribution")
async def channel_distribution(
    db: Annotated[AsyncSession, Depends(get_db)],
    days: int = Query(30, ge=1, le=365),
):
    since = datetime.utcnow() - timedelta(days=days)
    q = await db.execute(
        select(Complaint.channel, func.count(Complaint.id).label("count"))
        .where(Complaint.created_at >= since)
        .group_by(Complaint.channel)
    )
    return [{"channel": r.channel, "count": r.count} for r in q.fetchall()]


@router.get("/root-cause")
async def root_cause_clusters(
    db: Annotated[AsyncSession, Depends(get_db)],
    days: int = Query(30, ge=7, le=90),
    min_cluster_size: int = 3,
):
    """AI-detected root cause clusters (complaints with shared root cause)."""
    since = datetime.utcnow() - timedelta(days=days)
    q = await db.execute(
        select(
            Complaint.root_cause_tag,
            Complaint.category,
            func.count(Complaint.id).label("count"),
        )
        .where(Complaint.created_at >= since)
        .where(Complaint.root_cause_tag.isnot(None))
        .group_by(Complaint.root_cause_tag, Complaint.category)
        .having(func.count(Complaint.id) >= min_cluster_size)
        .order_by(func.count(Complaint.id).desc())
    )
    return [
        {"root_cause": r.root_cause_tag, "category": r.category, "count": r.count}
        for r in q.fetchall()
    ]
