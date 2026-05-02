"""
OmniResolve v2 — Channel Ingest Routers
Email, SMS, Voice, Social ingest adapters that normalise into NormalisedMessage.
Each adapter validates the webhook, normalises the payload, and triggers the pipeline.
"""
from datetime import datetime
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.pipeline.ollama_pipeline import NormalisedMessage
from app.routers.public import _generate_ref
from app.models import Complaint, Message
from app.tasks.complaint_tasks import process_complaint

router = APIRouter(prefix="/api/v1/channels", tags=["Channels"])


# ─── Email Ingest ─────────────────────────────────────────────────────────────

class EmailWebhookPayload(BaseModel):
    from_email: str
    subject: Optional[str] = ""
    body: str
    attachments: list[str] = []
    language: str = "en"
    customer_id: Optional[str] = None


@router.post("/email/ingest", status_code=201)
async def email_ingest(
    payload: EmailWebhookPayload,
    db: AsyncSession = Depends(get_db),
):
    """Ingest email complaint via webhook (e.g., SendGrid, Mailgun)."""
    full_text = f"Subject: {payload.subject}\n\n{payload.body}".strip()
    msg = NormalisedMessage(
        text=full_text,
        channel="email",
        customer_id=payload.customer_id,
        raw_payload=payload.model_dump(),
        attachments=payload.attachments,
        language=payload.language,
    )
    return await _ingest_normalised(msg, db)


# ─── SMS Ingest ───────────────────────────────────────────────────────────────

class SMSWebhookPayload(BaseModel):
    from_number: str
    body: str
    customer_id: Optional[str] = None


@router.post("/sms/ingest", status_code=201)
async def sms_ingest(
    payload: SMSWebhookPayload,
    db: AsyncSession = Depends(get_db),
):
    """Ingest SMS complaint via Twilio/MSG91 webhook."""
    msg = NormalisedMessage(
        text=payload.body,
        channel="sms",
        customer_id=payload.customer_id,
        raw_payload=payload.model_dump(),
        language="en",
    )
    return await _ingest_normalised(msg, db)


# ─── Voice Ingest (Whisper transcript) ────────────────────────────────────────

class VoiceTranscriptPayload(BaseModel):
    transcript: str
    duration_seconds: Optional[int] = None
    customer_id: Optional[str] = None
    language: str = "en"


@router.post("/voice/ingest", status_code=201)
async def voice_ingest(
    payload: VoiceTranscriptPayload,
    db: AsyncSession = Depends(get_db),
):
    """Ingest voice complaint from a pre-transcribed transcript (Whisper output)."""
    msg = NormalisedMessage(
        text=payload.transcript,
        channel="voice",
        customer_id=payload.customer_id,
        raw_payload=payload.model_dump(),
        language=payload.language,
    )
    return await _ingest_normalised(msg, db)


# ─── Social / Branch ──────────────────────────────────────────────────────────

class SocialWebhookPayload(BaseModel):
    platform: str  # twitter|facebook|instagram|branch
    username: Optional[str] = None
    text: str
    post_url: Optional[str] = None
    customer_id: Optional[str] = None


@router.post("/social/ingest", status_code=201)
async def social_ingest(
    payload: SocialWebhookPayload,
    db: AsyncSession = Depends(get_db),
):
    """Ingest complaint from social media or branch kiosk."""
    full_text = f"[{payload.platform.upper()}] {payload.text}"
    msg = NormalisedMessage(
        text=full_text,
        channel="social",
        customer_id=payload.customer_id,
        raw_payload=payload.model_dump(),
        language="en",
    )
    return await _ingest_normalised(msg, db)


# ─── Shared ingest helper ─────────────────────────────────────────────────────

async def _ingest_normalised(msg: NormalisedMessage, db: AsyncSession) -> dict:
    """Persist a NormalisedMessage as a Complaint and trigger processing."""
    ref = _generate_ref()
    complaint = Complaint(
        reference_number=ref,
        customer_id=msg.customer_id,
        channel=msg.channel,
        body=msg.text,
        language=msg.language,
        status="received",
        raw_payload=msg.raw_payload,
        attachments=msg.attachments,
        created_at=msg.received_at,
    )
    db.add(complaint)
    await db.flush()

    message = Message(
        complaint_id=complaint.id,
        direction="inbound",
        channel=msg.channel,
        content=msg.text,
        sender_type="customer",
        language=msg.language,
    )
    db.add(message)
    await db.commit()

    try:
        process_complaint.delay(complaint.id)
    except Exception:
        pass

    return {
        "reference_number": ref,
        "complaint_id": complaint.id,
        "channel": msg.channel,
        "status": "received",
    }
