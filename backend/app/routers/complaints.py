"""
OmniResolve v2 — Complaints Router (Agent Dashboard API)
Full CRUD + SLA + escalation + copilot endpoints.
"""
from datetime import datetime
from typing import Annotated, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel
from sqlalchemy import select, func, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.database import get_db
from app.models import Complaint, AIAnalysis, SLARecord, EscalationLog, Message
from app.sla.engine import SLAEngine
from app.genai.agent_copilot import AgentCopilot

router = APIRouter(prefix="/api/v1/complaints", tags=["Complaints"])
_sla_engine = SLAEngine()
_copilot = AgentCopilot()


# ─── Response schemas ─────────────────────────────────────────────────────────

class SLAStatusResponse(BaseModel):
    priority: str
    first_response_due: Optional[datetime]
    resolution_due: Optional[datetime]
    first_responded_at: Optional[datetime]
    resolved_at: Optional[datetime]
    sla_breached: bool
    breach_type: Optional[str]
    seconds_to_breach: int
    status: str


class EscalateRequest(BaseModel):
    escalated_to: str
    reason: str
    agent_id: Optional[str] = "agent"


class UpdateStatusRequest(BaseModel):
    status: str
    agent_id: Optional[str] = None
    note: Optional[str] = None


class ComplaintListItem(BaseModel):
    id: str
    reference_number: str
    channel: str
    status: str
    priority: str
    category: Optional[str]
    sentiment_label: Optional[str]
    sla_status: str
    created_at: datetime
    customer_name: Optional[str] = None

    class Config:
        from_attributes = True


class ComplaintDetail(BaseModel):
    id: str
    reference_number: str
    channel: str
    status: str
    priority: str
    category: Optional[str]
    subcategory: Optional[str]
    body: Optional[str]
    sentiment_score: Optional[float]
    sentiment_label: Optional[str]
    sla_status: str
    created_at: datetime
    updated_at: datetime
    assigned_agent_id: Optional[str]

    class Config:
        from_attributes = True


# ─── Endpoints ────────────────────────────────────────────────────────────────

@router.get("", response_model=list[ComplaintListItem])
async def list_complaints(
    db: Annotated[AsyncSession, Depends(get_db)],
    status: Optional[str] = None,
    priority: Optional[str] = None,
    channel: Optional[str] = None,
    category: Optional[str] = None,
    sla_status: Optional[str] = None,
    agent_id: Optional[str] = None,
    limit: int = Query(50, le=200),
    offset: int = 0,
):
    q = select(Complaint).order_by(Complaint.created_at.desc())
    if status:
        q = q.where(Complaint.status == status)
    if priority:
        q = q.where(Complaint.priority == priority)
    if channel:
        q = q.where(Complaint.channel == channel)
    if category:
        q = q.where(Complaint.category == category)
    if sla_status:
        q = q.where(Complaint.sla_status == sla_status)
    if agent_id:
        q = q.where(Complaint.assigned_agent_id == agent_id)

    result = await db.execute(q.limit(limit).offset(offset))
    complaints = result.scalars().all()

    items = []
    for c in complaints:
        items.append(
            ComplaintListItem(
                id=c.id,
                reference_number=c.reference_number or "",
                channel=c.channel,
                status=c.status,
                priority=c.priority,
                category=c.category,
                sentiment_label=c.sentiment_label,
                sla_status=c.sla_status,
                created_at=c.created_at,
            )
        )
    return items


@router.get("/{complaint_id}", response_model=ComplaintDetail)
async def get_complaint(
    complaint_id: str,
    db: Annotated[AsyncSession, Depends(get_db)],
):
    q = await db.execute(select(Complaint).where(Complaint.id == complaint_id))
    c = q.scalar_one_or_none()
    if not c:
        raise HTTPException(404, detail="Complaint not found")
    return ComplaintDetail.model_validate(c)


@router.patch("/{complaint_id}/status")
async def update_status(
    complaint_id: str,
    payload: UpdateStatusRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
):
    valid_statuses = {"received", "in_review", "escalated", "resolved", "closed"}
    if payload.status not in valid_statuses:
        raise HTTPException(400, detail=f"Invalid status. Choose from: {valid_statuses}")

    q = await db.execute(select(Complaint).where(Complaint.id == complaint_id))
    c = q.scalar_one_or_none()
    if not c:
        raise HTTPException(404, detail="Complaint not found")

    c.status = payload.status
    if payload.agent_id:
        c.assigned_agent_id = payload.agent_id
    if payload.status == "resolved":
        sla_q = await db.execute(select(SLARecord).where(SLARecord.complaint_id == complaint_id))
        sla = sla_q.scalar_one_or_none()
        if sla:
            sla.resolved_at = datetime.utcnow()
    await db.commit()
    return {"message": "Status updated", "status": payload.status}


@router.get("/{complaint_id}/sla", response_model=SLAStatusResponse)
async def get_sla(
    complaint_id: str,
    db: Annotated[AsyncSession, Depends(get_db)],
):
    q = await db.execute(select(SLARecord).where(SLARecord.complaint_id == complaint_id))
    sla = q.scalar_one_or_none()
    if not sla:
        raise HTTPException(404, detail="SLA record not found")

    return SLAStatusResponse(
        priority=sla.priority,
        first_response_due=sla.first_response_due,
        resolution_due=sla.resolution_due,
        first_responded_at=sla.first_responded_at,
        resolved_at=sla.resolved_at,
        sla_breached=sla.sla_breached,
        breach_type=sla.breach_type,
        seconds_to_breach=_sla_engine.seconds_to_breach(sla),
        status=_sla_engine.compute_status(sla),
    )


@router.post("/{complaint_id}/escalate", status_code=status.HTTP_201_CREATED)
async def escalate_complaint(
    complaint_id: str,
    payload: EscalateRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
):
    q = await db.execute(select(Complaint).where(Complaint.id == complaint_id))
    c = q.scalar_one_or_none()
    if not c:
        raise HTTPException(404, detail="Complaint not found")

    c.status = "escalated"
    log = EscalationLog(
        complaint_id=complaint_id,
        escalated_by=payload.agent_id or "agent",
        escalated_to=payload.escalated_to,
        reason=payload.reason,
    )
    db.add(log)
    await db.commit()
    return {"message": "Complaint escalated successfully"}


@router.get("/{complaint_id}/copilot")
async def get_copilot(
    complaint_id: str,
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Return AI Copilot assistance for a given complaint."""
    # Load complaint + analysis + messages
    q = await db.execute(
        select(Complaint)
        .options(
            selectinload(Complaint.ai_analysis),
            selectinload(Complaint.messages),
            selectinload(Complaint.customer),
        )
        .where(Complaint.id == complaint_id)
    )
    c = q.scalar_one_or_none()
    if not c:
        raise HTTPException(404, detail="Complaint not found")

    analysis = c.ai_analysis
    messages = [{"sender_type": m.sender_type, "content": m.content} for m in c.messages]
    customer_name = (c.customer.name if c.customer else None) or "Customer"

    assist = await _copilot.get_assist(
        complaint_id=complaint_id,
        complaint_text=c.body or "",
        category=analysis.category if analysis else "Other",
        priority=c.priority,
        sentiment=c.sentiment_label or "neutral",
        entities=analysis.entities if analysis else {},
        summary=analysis.summary if analysis else "",
        conversation_history=messages,
        customer_name=customer_name,
    )

    return {
        "complaint_id": complaint_id,
        "conversation_summary": assist.conversation_summary,
        "suggested_response": assist.suggested_response,
        "next_best_actions": assist.next_best_actions,
        "similar_resolved": assist.similar_resolved,
        "knowledge_snippets": assist.knowledge_snippets,
        "compliance_flags": assist.compliance_flags,
    }


@router.get("/{complaint_id}/messages")
async def get_messages(
    complaint_id: str,
    db: Annotated[AsyncSession, Depends(get_db)],
):
    q = await db.execute(
        select(Message)
        .where(Message.complaint_id == complaint_id)
        .order_by(Message.created_at.asc())
    )
    msgs = q.scalars().all()
    return [
        {
            "id": m.id,
            "direction": m.direction,
            "channel": m.channel,
            "content": m.content,
            "sender_type": m.sender_type,
            "sender_id": m.sender_id,
            "created_at": m.created_at,
        }
        for m in msgs
    ]
