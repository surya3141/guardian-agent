"""SQLAlchemy ORM models for Guardian Agent."""

from __future__ import annotations

import enum
import uuid
from datetime import datetime

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
)
from sqlalchemy.dialects.postgresql import JSON, UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.database import Base


# ── Enumerations ──────────────────────────────────────────


class ActionStatus(str, enum.Enum):
    PENDING = "pending"
    ALLOWED = "allowed"
    BLOCKED = "blocked"
    REVIEW = "review"
    REWRITTEN = "rewritten"


class RiskLevel(str, enum.Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class ApprovalStatus(str, enum.Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    EXPIRED = "expired"


class UserRole(str, enum.Enum):
    ADMIN = "admin"
    REVIEWER = "reviewer"
    VIEWER = "viewer"


# ── Users ─────────────────────────────────────────────────


class User(Base):
    __tablename__ = "users"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    username = Column(String(100), unique=True, nullable=False, index=True)
    email = Column(String(255), unique=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    role = Column(Enum(UserRole), default=UserRole.VIEWER, nullable=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    approvals = relationship("ApprovalRequest", back_populates="reviewer")


# ── Agent Actions ─────────────────────────────────────────


class AgentAction(Base):
    __tablename__ = "agent_actions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    agent_id = Column(String(150), nullable=False, index=True)
    action_type = Column(String(100), nullable=False, index=True)
    description = Column(Text, nullable=True)
    payload = Column(JSON, nullable=True)
    status = Column(Enum(ActionStatus), default=ActionStatus.PENDING, nullable=False)
    risk_score = Column(Float, nullable=True)
    risk_level = Column(Enum(RiskLevel), nullable=True)
    rewritten_payload = Column(JSON, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    risk_logs = relationship("RiskLog", back_populates="action", cascade="all, delete-orphan")
    approval_requests = relationship("ApprovalRequest", back_populates="action", cascade="all, delete-orphan")

    __table_args__ = (
        Index("ix_agent_actions_created", "created_at"),
        Index("ix_agent_actions_status", "status"),
    )


# ── Risk Logs ─────────────────────────────────────────────


class RiskLog(Base):
    __tablename__ = "risk_logs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    action_id = Column(UUID(as_uuid=True), ForeignKey("agent_actions.id", ondelete="CASCADE"), nullable=False)
    score = Column(Float, nullable=False)
    level = Column(Enum(RiskLevel), nullable=False)
    reasons = Column(JSON, nullable=True)  # list of strings
    policy_ids_matched = Column(JSON, nullable=True)  # list of policy IDs
    llm_response_raw = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    action = relationship("AgentAction", back_populates="risk_logs")

    __table_args__ = (Index("ix_risk_logs_action", "action_id"),)


# ── Policies ──────────────────────────────────────────────


class Policy(Base):
    __tablename__ = "policies"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(200), unique=True, nullable=False)
    description = Column(Text, nullable=True)
    version = Column(Integer, default=1, nullable=False)
    rules = Column(JSON, nullable=False)  # JSON/DSL rules
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    created_by = Column(UUID(as_uuid=True), nullable=True)


# ── Approval Requests ────────────────────────────────────


class ApprovalRequest(Base):
    __tablename__ = "approval_requests"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    action_id = Column(UUID(as_uuid=True), ForeignKey("agent_actions.id", ondelete="CASCADE"), nullable=False)
    reviewer_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    status = Column(Enum(ApprovalStatus), default=ApprovalStatus.PENDING, nullable=False)
    reason = Column(Text, nullable=True)
    decided_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    action = relationship("AgentAction", back_populates="approval_requests")
    reviewer = relationship("User", back_populates="approvals")

    __table_args__ = (
        Index("ix_approval_status", "status"),
    )


# ── Audit Trail ──────────────────────────────────────────


class AuditTrail(Base):
    __tablename__ = "audit_trail"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    entity_type = Column(String(50), nullable=False)  # action, policy, approval
    entity_id = Column(UUID(as_uuid=True), nullable=False)
    event = Column(String(100), nullable=False)  # created, updated, blocked, approved, etc.
    actor_id = Column(UUID(as_uuid=True), nullable=True)
    details = Column(JSON, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (
        Index("ix_audit_entity", "entity_type", "entity_id"),
    )
