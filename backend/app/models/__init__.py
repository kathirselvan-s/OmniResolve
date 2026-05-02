"""
OmniResolve v2 — SQLAlchemy Models
All tables including v2 additions: SLA, compliance, preferences.
"""
import uuid
from datetime import datetime
from sqlalchemy import (
    Boolean, Column, DateTime, ForeignKey, Integer,
    String, Text, Float, JSON, Enum as SAEnum
)
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship
from app.database import Base

# Try to import pgvector; fall back to JSON storage if not available
try:
    from pgvector.sqlalchemy import Vector
    PGVECTOR_AVAILABLE = True
except ImportError:
    PGVECTOR_AVAILABLE = False


def _uuid():
    return str(uuid.uuid4())


# ─────────────────────────────── Customers ───────────────────────────────────

class Customer(Base):
    __tablename__ = "customers"

    id = Column(UUID(as_uuid=False), primary_key=True, default=_uuid)
    name = Column(String(200), nullable=True)
    email = Column(String(255), nullable=True, index=True)
    phone = Column(String(50), nullable=True)
    account_number = Column(String(100), nullable=True, index=True)
    risk_score = Column(Float, default=0.0)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    complaints = relationship("Complaint", back_populates="customer")
    preferences = relationship("CustomerPreference", back_populates="customer", uselist=False)


class CustomerPreference(Base):
    __tablename__ = "customer_preferences"

    id = Column(UUID(as_uuid=False), primary_key=True, default=_uuid)
    customer_id = Column(UUID(as_uuid=False), ForeignKey("customers.id"), unique=True)
    preferred_channel = Column(String(50), default="web")   # email|sms|app|web
    preferred_language = Column(String(10), default="en")
    communication_time = Column(String(50), default="morning")  # morning|afternoon|evening
    marketing_consent = Column(Boolean, default=False)
    transactional_consent = Column(Boolean, default=True)
    dnc_registered = Column(Boolean, default=False)
    consent_updated_at = Column(DateTime, default=datetime.utcnow)

    customer = relationship("Customer", back_populates="preferences")


# ─────────────────────────────── Complaints ──────────────────────────────────

class Complaint(Base):
    __tablename__ = "complaints"

    id = Column(UUID(as_uuid=False), primary_key=True, default=_uuid)
    reference_number = Column(String(50), unique=True, index=True)
    customer_id = Column(UUID(as_uuid=False), ForeignKey("customers.id"), nullable=True)
    channel = Column(String(50), default="web")   # web|email|sms|voice|app|social
    status = Column(String(50), default="received")  # received|in_review|escalated|resolved|closed
    priority = Column(String(50), default="medium")  # critical|high|medium|low
    category = Column(String(100), nullable=True)
    subcategory = Column(String(100), nullable=True)
    subject = Column(String(500), nullable=True)
    body = Column(Text, nullable=True)
    sentiment_score = Column(Float, nullable=True)
    sentiment_label = Column(String(50), nullable=True)  # positive|neutral|negative
    assigned_agent_id = Column(String(100), nullable=True)
    sla_status = Column(String(50), default="on_track")  # on_track|at_risk|breached
    root_cause_tag = Column(String(200), nullable=True)
    raw_payload = Column(JSONB, nullable=True)
    attachments = Column(JSONB, default=list)
    language = Column(String(10), default="en")
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    customer = relationship("Customer", back_populates="complaints")
    messages = relationship("Message", back_populates="complaint", cascade="all, delete-orphan")
    ai_analysis = relationship("AIAnalysis", back_populates="complaint", uselist=False, cascade="all, delete-orphan")
    sla_record = relationship("SLARecord", back_populates="complaint", uselist=False, cascade="all, delete-orphan")
    escalation_logs = relationship("EscalationLog", back_populates="complaint", cascade="all, delete-orphan")


class Message(Base):
    __tablename__ = "messages"

    id = Column(UUID(as_uuid=False), primary_key=True, default=_uuid)
    complaint_id = Column(UUID(as_uuid=False), ForeignKey("complaints.id"))
    direction = Column(String(20), default="inbound")  # inbound|outbound
    channel = Column(String(50), default="web")
    content = Column(Text)
    sender_type = Column(String(50), default="customer")  # customer|agent|system
    sender_id = Column(String(100), nullable=True)
    language = Column(String(10), default="en")
    is_draft = Column(Boolean, default=False)
    compliance_checked = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    complaint = relationship("Complaint", back_populates="messages")


# ─────────────────────────────── AI Analysis ─────────────────────────────────

class AIAnalysis(Base):
    __tablename__ = "ai_analysis"

    id = Column(UUID(as_uuid=False), primary_key=True, default=_uuid)
    complaint_id = Column(UUID(as_uuid=False), ForeignKey("complaints.id"), unique=True)
    category = Column(String(100), nullable=True)
    subcategory = Column(String(100), nullable=True)
    sentiment = Column(String(50), nullable=True)
    sentiment_score = Column(Float, nullable=True)
    priority = Column(String(50), nullable=True)
    urgency_score = Column(Float, nullable=True)
    entities = Column(JSONB, nullable=True)
    summary = Column(Text, nullable=True)
    conversation_summary = Column(Text, nullable=True)
    draft_response = Column(Text, nullable=True)
    next_best_actions = Column(JSONB, nullable=True)
    root_cause_hypothesis = Column(Text, nullable=True)
    duplicate_ids = Column(JSONB, default=list)
    cluster_size = Column(Integer, default=1)
    parent_complaint_id = Column(UUID(as_uuid=False), nullable=True)
    # Embedding stored as JSON array when pgvector not available
    embedding = Column(JSONB, nullable=True)
    model_used = Column(String(100), nullable=True)
    processing_time_ms = Column(Integer, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    complaint = relationship("Complaint", back_populates="ai_analysis")


# ──────────────────────────────── SLA ────────────────────────────────────────

class SLARecord(Base):
    __tablename__ = "sla_records"

    id = Column(UUID(as_uuid=False), primary_key=True, default=_uuid)
    complaint_id = Column(UUID(as_uuid=False), ForeignKey("complaints.id"), unique=True)
    priority = Column(String(50))
    first_response_due = Column(DateTime)
    resolution_due = Column(DateTime)
    first_responded_at = Column(DateTime, nullable=True)
    resolved_at = Column(DateTime, nullable=True)
    sla_breached = Column(Boolean, default=False)
    breach_type = Column(String(50), nullable=True)  # first_response|resolution
    escalation_triggered = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    complaint = relationship("Complaint", back_populates="sla_record")


class EscalationLog(Base):
    __tablename__ = "escalation_log"

    id = Column(UUID(as_uuid=False), primary_key=True, default=_uuid)
    complaint_id = Column(UUID(as_uuid=False), ForeignKey("complaints.id"))
    escalated_by = Column(String(100))  # 'system' | agent_id
    escalated_to = Column(String(100))
    reason = Column(Text)
    escalated_at = Column(DateTime, default=datetime.utcnow)

    complaint = relationship("Complaint", back_populates="escalation_logs")


# ──────────────────────────────── Compliance ─────────────────────────────────

class ComplianceAudit(Base):
    __tablename__ = "compliance_audit"

    id = Column(UUID(as_uuid=False), primary_key=True, default=_uuid)
    event_type = Column(String(100))  # outbound_blocked|dnc_check|consent_change
    complaint_id = Column(UUID(as_uuid=False), ForeignKey("complaints.id"), nullable=True)
    customer_id = Column(UUID(as_uuid=False), ForeignKey("customers.id"), nullable=True)
    agent_id = Column(String(100), nullable=True)
    details = Column(JSONB, nullable=True)
    outcome = Column(String(50))  # approved|blocked|flagged
    created_at = Column(DateTime, default=datetime.utcnow)


# ──────────────────────────────── Agent ──────────────────────────────────────

class Agent(Base):
    __tablename__ = "agents"

    id = Column(UUID(as_uuid=False), primary_key=True, default=_uuid)
    username = Column(String(100), unique=True, index=True)
    email = Column(String(255), unique=True)
    full_name = Column(String(200))
    hashed_password = Column(String(255))
    role = Column(String(50), default="agent")  # admin|supervisor|agent
    is_active = Column(Boolean, default=True)
    team = Column(String(100), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
