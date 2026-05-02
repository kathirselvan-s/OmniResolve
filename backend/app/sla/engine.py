"""
OmniResolve v2 — SLA Engine
Deterministic SLA calculation based on complaint priority.
"""
from datetime import datetime, timedelta
from app.config import settings
from app.models import SLARecord


class SLAEngine:
    """Calculates and creates SLA records based on priority."""

    SLA_TIERS = {
        "critical": {
            "first_response": settings.SLA_CRITICAL_RESPONSE,
            "resolution": settings.SLA_CRITICAL_RESOLUTION,
            "escalate_at": settings.SLA_CRITICAL_RESPONSE * 4,  # 2h in minutes
        },
        "high": {
            "first_response": settings.SLA_HIGH_RESPONSE,
            "resolution": settings.SLA_HIGH_RESOLUTION,
            "escalate_at": settings.SLA_HIGH_RESOLUTION // 2,
        },
        "medium": {
            "first_response": settings.SLA_MEDIUM_RESPONSE,
            "resolution": settings.SLA_MEDIUM_RESOLUTION,
            "escalate_at": settings.SLA_MEDIUM_RESOLUTION * 2 // 3,
        },
        "low": {
            "first_response": settings.SLA_LOW_RESPONSE,
            "resolution": settings.SLA_LOW_RESOLUTION,
            "escalate_at": settings.SLA_LOW_RESOLUTION * 5 // 7,
        },
    }

    def create_record(
        self,
        complaint_id: str,
        priority: str,
        created_at: datetime | None = None,
    ) -> SLARecord:
        """Create a new SLA record for the given complaint."""
        tier = self.SLA_TIERS.get(priority, self.SLA_TIERS["medium"])
        base = created_at or datetime.utcnow()

        return SLARecord(
            complaint_id=complaint_id,
            priority=priority,
            first_response_due=base + timedelta(minutes=tier["first_response"]),
            resolution_due=base + timedelta(minutes=tier["resolution"]),
        )

    def compute_status(self, record: SLARecord) -> str:
        """Return on_track | at_risk | breached based on current time."""
        now = datetime.utcnow()

        if record.sla_breached:
            return "breached"
        if record.resolved_at:
            return "resolved"

        # Calculate how much time remains as a fraction
        if record.resolution_due:
            total = (record.resolution_due - record.first_response_due).total_seconds()
            elapsed = (now - record.first_response_due).total_seconds()
            if total > 0:
                fraction = elapsed / total
                if fraction >= 1.0:
                    return "breached"
                if fraction >= 0.75:
                    return "at_risk"
        return "on_track"

    def seconds_to_breach(self, record: SLARecord) -> int:
        """Return seconds remaining until resolution breach (negative if breached)."""
        if not record.resolution_due:
            return 0
        delta = record.resolution_due - datetime.utcnow()
        return int(delta.total_seconds())
