"""
OmniResolve v2 — DNC (Do Not Contact) Checker
Checks internal DNC lists and customer consent flags before any outbound comms.
"""
import logging
from dataclasses import dataclass
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models import CustomerPreference, ComplianceAudit

logger = logging.getLogger(__name__)


@dataclass
class DNCResult:
    allowed: bool
    reason: str
    channel: str
    checked_at: datetime = None

    def __post_init__(self):
        self.checked_at = self.checked_at or datetime.utcnow()


class DNCChecker:
    """Checks whether a customer can be contacted on a given channel."""

    async def check(
        self,
        customer_id: str,
        channel: str,
        db: AsyncSession,
        communication_type: str = "transactional",  # transactional|marketing
    ) -> DNCResult:
        try:
            q = await db.execute(
                select(CustomerPreference).where(
                    CustomerPreference.customer_id == customer_id
                )
            )
            prefs = q.scalar_one_or_none()

            if prefs is None:
                return DNCResult(allowed=True, reason="No preferences set; allowed by default", channel=channel)

            if prefs.dnc_registered:
                await self._log_audit(
                    db, customer_id=customer_id, channel=channel,
                    outcome="blocked", reason="Customer registered on DNC list"
                )
                return DNCResult(
                    allowed=False,
                    reason="Customer is registered on the Do Not Contact list",
                    channel=channel,
                )

            if communication_type == "marketing" and not prefs.marketing_consent:
                await self._log_audit(
                    db, customer_id=customer_id, channel=channel,
                    outcome="blocked", reason="No marketing consent"
                )
                return DNCResult(
                    allowed=False,
                    reason="Customer has not consented to marketing communications",
                    channel=channel,
                )

            if communication_type == "transactional" and not prefs.transactional_consent:
                await self._log_audit(
                    db, customer_id=customer_id, channel=channel,
                    outcome="blocked", reason="No transactional consent"
                )
                return DNCResult(
                    allowed=False,
                    reason="Customer has opted out of all communications",
                    channel=channel,
                )

            await self._log_audit(
                db, customer_id=customer_id, channel=channel,
                outcome="approved", reason="All checks passed"
            )
            return DNCResult(allowed=True, reason="All DNC checks passed", channel=channel)

        except Exception as e:
            logger.error("DNC check error for customer %s: %s", customer_id, e)
            # Fail open for transactional (regulatory compliance), fail closed for marketing
            if communication_type == "marketing":
                return DNCResult(allowed=False, reason=f"DNC check error: {e}", channel=channel)
            return DNCResult(allowed=True, reason="DNC check error; allowed (transactional)", channel=channel)

    @staticmethod
    async def _log_audit(
        db: AsyncSession,
        customer_id: str,
        channel: str,
        outcome: str,
        reason: str,
    ):
        audit = ComplianceAudit(
            event_type="dnc_check",
            customer_id=customer_id,
            details={"channel": channel, "reason": reason},
            outcome=outcome,
        )
        db.add(audit)
        await db.flush()
