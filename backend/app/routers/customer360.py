"""
OmniResolve v2 — Customer 360 Router
Unified view of all customer interactions across all channels.
"""
from datetime import datetime
from typing import Annotated, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.database import get_db
from app.models import Customer, Complaint, Message, CustomerPreference

router = APIRouter(prefix="/api/v1/customers", tags=["Customers"])


class PreferencesUpdate(BaseModel):
    preferred_channel: Optional[str] = None
    preferred_language: Optional[str] = None
    communication_time: Optional[str] = None
    marketing_consent: Optional[bool] = None
    transactional_consent: Optional[bool] = None
    dnc_registered: Optional[bool] = None


@router.get("/{customer_id}/360")
async def customer_360(
    customer_id: str,
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Full 360-degree view of a customer across all channels."""
    q = await db.execute(
        select(Customer)
        .options(
            selectinload(Customer.complaints).selectinload(Complaint.ai_analysis),
            selectinload(Customer.complaints).selectinload(Complaint.sla_record),
            selectinload(Customer.complaints).selectinload(Complaint.messages),
            selectinload(Customer.preferences),
        )
        .where(Customer.id == customer_id)
    )
    customer = q.scalar_one_or_none()
    if not customer:
        raise HTTPException(404, detail="Customer not found")

    complaints = customer.complaints or []
    open_complaints = [c for c in complaints if c.status not in ("resolved", "closed")]
    channels_used = list({c.channel for c in complaints})

    # Sentiment trend
    sentiment_trend = []
    for c in sorted(complaints, key=lambda x: x.created_at):
        if c.ai_analysis and c.ai_analysis.sentiment_score is not None:
            sentiment_trend.append({
                "date": c.created_at.isoformat(),
                "score": c.ai_analysis.sentiment_score,
                "complaint_id": c.id,
            })

    # SLA compliance rate
    resolved_complaints = [c for c in complaints if c.sla_record and c.sla_record.resolved_at]
    on_time = [c for c in resolved_complaints if not c.sla_record.sla_breached]
    sla_compliance_rate = (
        len(on_time) / len(resolved_complaints) if resolved_complaints else 1.0
    )

    # Communication timeline (all messages across all complaints)
    timeline = []
    for c in complaints:
        for msg in (c.messages or []):
            timeline.append({
                "complaint_id": c.id,
                "reference": c.reference_number,
                "channel": msg.channel,
                "direction": msg.direction,
                "content": msg.content[:200],
                "sender_type": msg.sender_type,
                "timestamp": msg.created_at.isoformat(),
            })
    timeline.sort(key=lambda x: x["timestamp"])

    # Complaint history
    history = []
    for c in sorted(complaints, key=lambda x: x.created_at, reverse=True):
        history.append({
            "id": c.id,
            "reference_number": c.reference_number,
            "channel": c.channel,
            "category": c.category,
            "status": c.status,
            "priority": c.priority,
            "sla_status": c.sla_status,
            "created_at": c.created_at.isoformat(),
            "sentiment": c.sentiment_label,
        })

    prefs = customer.preferences
    preferences_data = None
    if prefs:
        preferences_data = {
            "preferred_channel": prefs.preferred_channel,
            "language": prefs.preferred_language,
            "dnc_status": prefs.dnc_registered,
            "marketing_consent": prefs.marketing_consent,
            "transactional_consent": prefs.transactional_consent,
        }

    return {
        "customer": {
            "id": customer.id,
            "name": customer.name,
            "email": customer.email,
            "phone": customer.phone,
            "account_number": customer.account_number,
            "risk_score": customer.risk_score,
            "created_at": customer.created_at.isoformat(),
        },
        "total_complaints": len(complaints),
        "open_complaints": len(open_complaints),
        "channels_used": channels_used,
        "sentiment_trend": sentiment_trend[-30:],  # last 30 data points
        "complaint_history": history,
        "communication_timeline": timeline[-50:],  # last 50 messages
        "preferences": preferences_data,
        "risk_score": customer.risk_score,
        "sla_compliance_rate": round(sla_compliance_rate, 4),
    }


@router.patch("/{customer_id}/preferences")
async def update_preferences(
    customer_id: str,
    payload: PreferencesUpdate,
    db: Annotated[AsyncSession, Depends(get_db)],
):
    q = await db.execute(
        select(CustomerPreference).where(CustomerPreference.customer_id == customer_id)
    )
    prefs = q.scalar_one_or_none()

    if not prefs:
        prefs = CustomerPreference(customer_id=customer_id)
        db.add(prefs)

    for field, value in payload.model_dump(exclude_none=True).items():
        setattr(prefs, field, value)
    prefs.consent_updated_at = datetime.utcnow()
    await db.commit()
    return {"message": "Preferences updated"}


@router.get("")
async def list_customers(
    db: Annotated[AsyncSession, Depends(get_db)],
    limit: int = 50,
    offset: int = 0,
    search: Optional[str] = None,
):
    q = select(Customer).order_by(Customer.created_at.desc())
    if search:
        q = q.where(
            Customer.name.ilike(f"%{search}%") |
            Customer.email.ilike(f"%{search}%") |
            Customer.account_number.ilike(f"%{search}%")
        )
    result = await db.execute(q.limit(limit).offset(offset))
    customers = result.scalars().all()
    return [
        {
            "id": c.id,
            "name": c.name,
            "email": c.email,
            "phone": c.phone,
            "account_number": c.account_number,
            "risk_score": c.risk_score,
            "created_at": c.created_at.isoformat(),
        }
        for c in customers
    ]
