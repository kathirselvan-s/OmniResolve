"""
OmniResolve v2 — Compliance Router
DNC checks, audit trail, outbound content validation.
"""
from typing import Annotated, Optional
from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.compliance.dnc import DNCChecker
from app.compliance.content_validator import ContentValidator

router = APIRouter(prefix="/api/v1/compliance", tags=["Compliance"])
_dnc = DNCChecker()
_validator = ContentValidator()


class DNCCheckRequest(BaseModel):
    customer_id: str
    channel: str = "email"
    communication_type: str = "transactional"


class ContentCheckRequest(BaseModel):
    message: str
    complaint_id: Optional[str] = None
    agent_id: Optional[str] = None


@router.post("/dnc-check")
async def dnc_check(
    payload: DNCCheckRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Check if a customer can be contacted on a given channel."""
    result = await _dnc.check(
        customer_id=payload.customer_id,
        channel=payload.channel,
        db=db,
        communication_type=payload.communication_type,
    )
    return {
        "allowed": result.allowed,
        "reason": result.reason,
        "channel": result.channel,
        "checked_at": result.checked_at.isoformat(),
    }


@router.post("/validate-content")
async def validate_content(payload: ContentCheckRequest):
    """Validate outbound message content for regulatory compliance."""
    result = await _validator.validate(payload.message)
    return {
        "compliant": result.compliant,
        "confidence": result.confidence,
        "flags": result.flags,
        "reason": result.reason,
        "requires_supervisor": result.requires_supervisor,
    }
