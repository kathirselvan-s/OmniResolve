"""v2 schema additions migration — applies all OmniResolve v2 table additions."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID, JSONB

revision = "v2_001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    # Enable pgvector extension (if available)
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")
    op.execute("CREATE EXTENSION IF NOT EXISTS \"uuid-ossp\"")

    # customers
    op.create_table(
        "customers",
        sa.Column("id", UUID(as_uuid=False), primary_key=True),
        sa.Column("name", sa.String(200), nullable=True),
        sa.Column("email", sa.String(255), nullable=True, index=True),
        sa.Column("phone", sa.String(50), nullable=True),
        sa.Column("account_number", sa.String(100), nullable=True, index=True),
        sa.Column("risk_score", sa.Float, default=0.0),
        sa.Column("created_at", sa.DateTime, nullable=False),
        sa.Column("updated_at", sa.DateTime, nullable=False),
    )

    # customer_preferences
    op.create_table(
        "customer_preferences",
        sa.Column("id", UUID(as_uuid=False), primary_key=True),
        sa.Column("customer_id", UUID(as_uuid=False), sa.ForeignKey("customers.id"), unique=True),
        sa.Column("preferred_channel", sa.String(50), default="web"),
        sa.Column("preferred_language", sa.String(10), default="en"),
        sa.Column("communication_time", sa.String(50), default="morning"),
        sa.Column("marketing_consent", sa.Boolean, default=False),
        sa.Column("transactional_consent", sa.Boolean, default=True),
        sa.Column("dnc_registered", sa.Boolean, default=False),
        sa.Column("consent_updated_at", sa.DateTime, nullable=True),
    )

    # complaints
    op.create_table(
        "complaints",
        sa.Column("id", UUID(as_uuid=False), primary_key=True),
        sa.Column("reference_number", sa.String(50), unique=True, index=True),
        sa.Column("customer_id", UUID(as_uuid=False), sa.ForeignKey("customers.id"), nullable=True),
        sa.Column("channel", sa.String(50), default="web"),
        sa.Column("status", sa.String(50), default="received"),
        sa.Column("priority", sa.String(50), default="medium"),
        sa.Column("category", sa.String(100), nullable=True),
        sa.Column("subcategory", sa.String(100), nullable=True),
        sa.Column("subject", sa.String(500), nullable=True),
        sa.Column("body", sa.Text, nullable=True),
        sa.Column("sentiment_score", sa.Float, nullable=True),
        sa.Column("sentiment_label", sa.String(50), nullable=True),
        sa.Column("assigned_agent_id", sa.String(100), nullable=True),
        sa.Column("sla_status", sa.String(50), default="on_track"),
        sa.Column("root_cause_tag", sa.String(200), nullable=True),
        sa.Column("raw_payload", JSONB, nullable=True),
        sa.Column("attachments", JSONB, nullable=True),
        sa.Column("language", sa.String(10), default="en"),
        sa.Column("created_at", sa.DateTime, nullable=False),
        sa.Column("updated_at", sa.DateTime, nullable=False),
    )

    # messages
    op.create_table(
        "messages",
        sa.Column("id", UUID(as_uuid=False), primary_key=True),
        sa.Column("complaint_id", UUID(as_uuid=False), sa.ForeignKey("complaints.id")),
        sa.Column("direction", sa.String(20), default="inbound"),
        sa.Column("channel", sa.String(50), default="web"),
        sa.Column("content", sa.Text),
        sa.Column("sender_type", sa.String(50), default="customer"),
        sa.Column("sender_id", sa.String(100), nullable=True),
        sa.Column("language", sa.String(10), default="en"),
        sa.Column("is_draft", sa.Boolean, default=False),
        sa.Column("compliance_checked", sa.Boolean, default=False),
        sa.Column("created_at", sa.DateTime, nullable=False),
    )

    # ai_analysis
    op.create_table(
        "ai_analysis",
        sa.Column("id", UUID(as_uuid=False), primary_key=True),
        sa.Column("complaint_id", UUID(as_uuid=False), sa.ForeignKey("complaints.id"), unique=True),
        sa.Column("category", sa.String(100), nullable=True),
        sa.Column("subcategory", sa.String(100), nullable=True),
        sa.Column("sentiment", sa.String(50), nullable=True),
        sa.Column("sentiment_score", sa.Float, nullable=True),
        sa.Column("priority", sa.String(50), nullable=True),
        sa.Column("urgency_score", sa.Float, nullable=True),
        sa.Column("entities", JSONB, nullable=True),
        sa.Column("summary", sa.Text, nullable=True),
        sa.Column("conversation_summary", sa.Text, nullable=True),
        sa.Column("draft_response", sa.Text, nullable=True),
        sa.Column("next_best_actions", JSONB, nullable=True),
        sa.Column("root_cause_hypothesis", sa.Text, nullable=True),
        sa.Column("duplicate_ids", JSONB, nullable=True),
        sa.Column("cluster_size", sa.Integer, default=1),
        sa.Column("parent_complaint_id", UUID(as_uuid=False), nullable=True),
        sa.Column("embedding", JSONB, nullable=True),
        sa.Column("model_used", sa.String(100), nullable=True),
        sa.Column("processing_time_ms", sa.Integer, nullable=True),
        sa.Column("created_at", sa.DateTime, nullable=False),
        sa.Column("updated_at", sa.DateTime, nullable=False),
    )

    # sla_records
    op.create_table(
        "sla_records",
        sa.Column("id", UUID(as_uuid=False), primary_key=True),
        sa.Column("complaint_id", UUID(as_uuid=False), sa.ForeignKey("complaints.id"), unique=True),
        sa.Column("priority", sa.String(50)),
        sa.Column("first_response_due", sa.DateTime),
        sa.Column("resolution_due", sa.DateTime),
        sa.Column("first_responded_at", sa.DateTime, nullable=True),
        sa.Column("resolved_at", sa.DateTime, nullable=True),
        sa.Column("sla_breached", sa.Boolean, default=False),
        sa.Column("breach_type", sa.String(50), nullable=True),
        sa.Column("escalation_triggered", sa.Boolean, default=False),
        sa.Column("created_at", sa.DateTime, nullable=False),
    )

    # escalation_log
    op.create_table(
        "escalation_log",
        sa.Column("id", UUID(as_uuid=False), primary_key=True),
        sa.Column("complaint_id", UUID(as_uuid=False), sa.ForeignKey("complaints.id")),
        sa.Column("escalated_by", sa.String(100)),
        sa.Column("escalated_to", sa.String(100)),
        sa.Column("reason", sa.Text),
        sa.Column("escalated_at", sa.DateTime, nullable=False),
    )

    # compliance_audit
    op.create_table(
        "compliance_audit",
        sa.Column("id", UUID(as_uuid=False), primary_key=True),
        sa.Column("event_type", sa.String(100)),
        sa.Column("complaint_id", UUID(as_uuid=False), sa.ForeignKey("complaints.id"), nullable=True),
        sa.Column("customer_id", UUID(as_uuid=False), sa.ForeignKey("customers.id"), nullable=True),
        sa.Column("agent_id", sa.String(100), nullable=True),
        sa.Column("details", JSONB, nullable=True),
        sa.Column("outcome", sa.String(50)),
        sa.Column("created_at", sa.DateTime, nullable=False),
    )

    # agents
    op.create_table(
        "agents",
        sa.Column("id", UUID(as_uuid=False), primary_key=True),
        sa.Column("username", sa.String(100), unique=True, index=True),
        sa.Column("email", sa.String(255), unique=True),
        sa.Column("full_name", sa.String(200)),
        sa.Column("hashed_password", sa.String(255)),
        sa.Column("role", sa.String(50), default="agent"),
        sa.Column("is_active", sa.Boolean, default=True),
        sa.Column("team", sa.String(100), nullable=True),
        sa.Column("created_at", sa.DateTime, nullable=False),
    )


def downgrade():
    op.drop_table("compliance_audit")
    op.drop_table("escalation_log")
    op.drop_table("sla_records")
    op.drop_table("ai_analysis")
    op.drop_table("messages")
    op.drop_table("complaints")
    op.drop_table("customer_preferences")
    op.drop_table("customers")
    op.drop_table("agents")
