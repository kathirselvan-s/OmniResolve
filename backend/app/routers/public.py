"""
OmniResolve v2 — Public Complaint Submission Router
Multi-channel ingest with immediate reference number return.
"""
import random
import string
from datetime import datetime
from typing import Annotated, Optional

from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File
from pydantic import BaseModel, EmailStr, field_validator
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import Complaint, Customer, Message
from app.tasks.complaint_tasks import process_complaint

router = APIRouter(prefix="/api/v1/public", tags=["Public"])


def _generate_ref() -> str:
    ts = datetime.utcnow().strftime("%Y%m%d")
    suffix = "".join(random.choices(string.ascii_uppercase + string.digits, k=6))
    return f"OMR-{ts}-{suffix}"


class SubmitComplaintRequest(BaseModel):
    text: str
    channel: str = "web"                 # web|email|sms|voice|app|social
    customer_name: Optional[str] = None
    customer_email: Optional[str] = None
    customer_phone: Optional[str] = None
    account_number: Optional[str] = None
    language: str = "en"

    @field_validator("channel")
    @classmethod
    def validate_channel(cls, v: str) -> str:
        valid = {"web", "email", "sms", "voice", "app", "social"}
        if v not in valid:
            raise ValueError(f"channel must be one of {valid}")
        return v

    @field_validator("text")
    @classmethod
    def validate_text(cls, v: str) -> str:
        if len(v.strip()) < 10:
            raise ValueError("Complaint text must be at least 10 characters")
        return v.strip()


class SubmitComplaintResponse(BaseModel):
    reference_number: str
    message: str
    complaint_id: str
    status: str = "received"


@router.post("/submit", response_model=SubmitComplaintResponse, status_code=status.HTTP_201_CREATED)
async def submit_complaint(
    payload: SubmitComplaintRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """
    Public endpoint for complaint submission across all channels.
    Returns immediately with a reference number; processing is async.
    """
    # Create or retrieve customer record
    customer = None
    if payload.customer_email or payload.account_number:
        customer = Customer(
            name=payload.customer_name,
            email=payload.customer_email,
            phone=payload.customer_phone,
            account_number=payload.account_number,
        )
        db.add(customer)
        await db.flush()

    ref = _generate_ref()
    complaint = Complaint(
        reference_number=ref,
        customer_id=customer.id if customer else None,
        channel=payload.channel,
        body=payload.text,
        language=payload.language,
        status="received",
        raw_payload=payload.model_dump(),
        created_at=datetime.utcnow(),
    )
    db.add(complaint)
    await db.flush()

    # Initial message record
    msg = Message(
        complaint_id=complaint.id,
        direction="inbound",
        channel=payload.channel,
        content=payload.text,
        sender_type="customer",
        language=payload.language,
    )
    db.add(msg)
    await db.commit()

    # Kick off async pipeline (fire and forget)
    try:
        process_complaint.delay(complaint.id)
    except Exception:
        pass  # Pipeline failure should not block response

    return SubmitComplaintResponse(
        reference_number=ref,
        complaint_id=complaint.id,
        message="Your complaint has been received. We will respond within the committed timeframe.",
    )


class TrackComplaintResponse(BaseModel):
    reference_number: str
    status: str
    category: Optional[str]
    created_at: datetime
    updated_at: datetime
    sla_status: Optional[str]
    message: str


@router.get("/track/{reference_number}", response_model=TrackComplaintResponse)
async def track_complaint(
    reference_number: str,
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Allow customers to track their complaint status."""
    from sqlalchemy import select
    q = await db.execute(
        select(Complaint).where(Complaint.reference_number == reference_number)
    )
    complaint = q.scalar_one_or_none()
    if not complaint:
        raise HTTPException(status_code=404, detail="Complaint not found")

    status_messages = {
        "received": "Your complaint has been received and is being processed.",
        "in_review": "An agent is currently reviewing your complaint.",
        "escalated": "Your complaint has been escalated to a specialist team.",
        "resolved": "Your complaint has been resolved. Please check your registered contact.",
        "closed": "Your complaint has been closed.",
    }

    return TrackComplaintResponse(
        reference_number=complaint.reference_number,
        status=complaint.status,
        category=complaint.category,
        created_at=complaint.created_at,
        updated_at=complaint.updated_at,
        sla_status=complaint.sla_status,
        message=status_messages.get(complaint.status, "Status update pending."),
    )
