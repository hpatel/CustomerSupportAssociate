import uuid
import datetime
from sqlalchemy import (
    Column, String, Numeric, DateTime, ForeignKey, Text, Boolean, Integer
)
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import declarative_base, relationship

Base = declarative_base()


class Client(Base):
    """Multi-tenant client configuration for webhook secrets and settings."""
    __tablename__ = "clients"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(255), unique=True, nullable=False)
    zendesk_webhook_secret = Column(String(512), nullable=True)
    salesforce_cert_path = Column(String(512), nullable=True)
    config_json = Column(JSONB, nullable=True, default={})
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)


class User(Base):
    __tablename__ = "users"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email = Column(String, unique=True, nullable=False)
    external_crm_id = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)


class Ticket(Base):
    __tablename__ = "tickets"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    source = Column(String, nullable=False)  # 'email', 'zendesk', 'salesforce'
    intent = Column(String, nullable=True)
    status = Column(String, default="open")  # 'open', 'drafted', 'resolved', 'escalated'
    confidence_score = Column(Numeric, nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    # Enhanced fields for Phase 1
    client_id = Column(UUID(as_uuid=True), ForeignKey("clients.id"), nullable=True)
    external_ticket_id = Column(String(255), nullable=True)  # ID from Zendesk/Salesforce
    priority = Column(String, default="normal")  # 'low', 'normal', 'high', 'urgent'
    sentiment = Column(String, nullable=True)  # 'positive', 'neutral', 'negative', 'angry'
    tags = Column(JSONB, nullable=True, default=[])
    escalation_reason = Column(String, nullable=True)
    sla_deadline = Column(DateTime, nullable=True)


class Conversation(Base):
    __tablename__ = "conversations"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    ticket_id = Column(UUID(as_uuid=True), ForeignKey("tickets.id"), nullable=False)
    sender = Column(String, nullable=False)  # 'user', 'agent', 'human'
    content = Column(Text, nullable=False)
    timestamp = Column(DateTime, default=datetime.datetime.utcnow)


class ActionLog(Base):
    __tablename__ = "actions_log"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    ticket_id = Column(UUID(as_uuid=True), ForeignKey("tickets.id"), nullable=False)
    action_type = Column(String, nullable=False)  # e.g. 'stripe_refund', 'zendesk_update'
    payload = Column(JSONB, nullable=True)
    status = Column(String, nullable=False)  # 'success', 'failed'
    timestamp = Column(DateTime, default=datetime.datetime.utcnow)


class WebhookLog(Base):
    """Deduplication and audit log for incoming webhooks."""
    __tablename__ = "webhook_logs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    webhook_id = Column(String(255), unique=True, nullable=False, index=True)
    client_id = Column(UUID(as_uuid=True), ForeignKey("clients.id"), nullable=True)
    source = Column(String(50), nullable=False)  # 'zendesk', 'salesforce'
    payload_hash = Column(String(128), nullable=False)
    is_duplicate = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)


class EscalatedTicket(Base):
    """Tickets that require human intervention with full context."""
    __tablename__ = "escalated_tickets"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    ticket_id = Column(UUID(as_uuid=True), ForeignKey("tickets.id"), nullable=False, index=True)
    client_id = Column(UUID(as_uuid=True), ForeignKey("clients.id"), nullable=True)

    # Escalation context
    escalation_reason = Column(Text, nullable=False)
    customer_context = Column(JSONB, nullable=True, default={})
    issue_summary = Column(Text, nullable=True)
    order_policy_context = Column(JSONB, nullable=True, default={})
    ai_attempt_history = Column(JSONB, nullable=True, default=[])
    recommended_next_steps = Column(JSONB, nullable=True, default=[])

    # Status tracking
    status = Column(String(50), default="pending")  # 'pending', 'in_progress', 'resolved'
    assigned_to = Column(String(255), nullable=True)
    sla_deadline = Column(DateTime, nullable=True)
    resolved_at = Column(DateTime, nullable=True)

    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)


class RefundLog(Base):
    """Track all refunds for compliance and guardrails."""
    __tablename__ = "refund_logs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    ticket_id = Column(UUID(as_uuid=True), ForeignKey("tickets.id"), nullable=False, index=True)
    client_id = Column(UUID(as_uuid=True), ForeignKey("clients.id"), nullable=True)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)

    # Refund details
    refund_id = Column(String(255), nullable=True)  # External refund ID from Stripe/PayPal
    order_id = Column(String(255), nullable=False)
    amount = Column(Numeric(10, 2), nullable=False)
    currency = Column(String(3), default="USD")
    provider = Column(String(50), nullable=False)  # 'stripe', 'paypal'
    idempotency_key = Column(String(512), unique=True, nullable=False)
    status = Column(String(50), default="processing")  # 'processing', 'completed', 'failed'
    reason = Column(Text, nullable=True)

    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)
