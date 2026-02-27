"""Pydantic request/response schemas for Guardian Agent API."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, EmailStr, Field

from app.models.models import ActionStatus, ApprovalStatus, RiskLevel, UserRole


# ── Auth ──────────────────────────────────────────────────


class UserCreate(BaseModel):
    username: str = Field(..., min_length=3, max_length=100)
    email: str = Field(..., max_length=255)
    password: str = Field(..., min_length=6)
    role: UserRole = UserRole.VIEWER


class UserOut(BaseModel):
    id: uuid.UUID
    username: str
    email: str
    role: UserRole
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class LoginRequest(BaseModel):
    username: str
    password: str


# ── Agent Actions ─────────────────────────────────────────


class ActionCreate(BaseModel):
    agent_id: str = Field(..., max_length=150)
    action_type: str = Field(..., max_length=100)
    description: Optional[str] = None
    payload: Optional[dict[str, Any]] = None


class ActionOut(BaseModel):
    id: uuid.UUID
    agent_id: str
    action_type: str
    description: Optional[str]
    payload: Optional[dict[str, Any]]
    status: ActionStatus
    risk_score: Optional[float]
    risk_level: Optional[RiskLevel]
    rewritten_payload: Optional[dict[str, Any]]
    created_at: datetime
    updated_at: Optional[datetime]

    class Config:
        from_attributes = True


class ActionList(BaseModel):
    items: list[ActionOut]
    total: int


# ── Risk Logs ─────────────────────────────────────────────


class RiskLogOut(BaseModel):
    id: uuid.UUID
    action_id: uuid.UUID
    score: float
    level: RiskLevel
    reasons: Optional[list[str]]
    policy_ids_matched: Optional[list[str]]
    created_at: datetime

    class Config:
        from_attributes = True


class RiskLogList(BaseModel):
    items: list[RiskLogOut]
    total: int


# ── Policies ──────────────────────────────────────────────


class PolicyCreate(BaseModel):
    name: str = Field(..., max_length=200)
    description: Optional[str] = None
    rules: dict[str, Any]  # JSON policy rules


class PolicyUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    rules: Optional[dict[str, Any]] = None
    is_active: Optional[bool] = None


class PolicyOut(BaseModel):
    id: uuid.UUID
    name: str
    description: Optional[str]
    version: int
    rules: dict[str, Any]
    is_active: bool
    created_at: datetime
    updated_at: Optional[datetime]

    class Config:
        from_attributes = True


class PolicyList(BaseModel):
    items: list[PolicyOut]
    total: int


# ── Approvals ─────────────────────────────────────────────


class ApprovalOut(BaseModel):
    id: uuid.UUID
    action_id: uuid.UUID
    reviewer_id: Optional[uuid.UUID]
    status: ApprovalStatus
    reason: Optional[str]
    decided_at: Optional[datetime]
    created_at: datetime

    class Config:
        from_attributes = True


class ApprovalDecision(BaseModel):
    decision: ApprovalStatus = Field(..., description="approved or rejected")
    reason: Optional[str] = None


class ApprovalList(BaseModel):
    items: list[ApprovalOut]
    total: int


# ── Audit Trail ──────────────────────────────────────────


class AuditOut(BaseModel):
    id: uuid.UUID
    entity_type: str
    entity_id: uuid.UUID
    event: str
    actor_id: Optional[uuid.UUID]
    details: Optional[dict[str, Any]]
    created_at: datetime

    class Config:
        from_attributes = True


# ── Analytics ─────────────────────────────────────────────


class AnalyticsSummary(BaseModel):
    total_actions: int
    blocked_actions: int
    reviewed_actions: int
    rewritten_actions: int
    allowed_actions: int
    pending_approvals: int
    active_policies: int
    avg_risk_score: Optional[float]
    risk_distribution: dict[str, int]  # low/medium/high/critical counts
