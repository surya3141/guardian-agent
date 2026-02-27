"""Approval & auto-rewrite workflow for Guardian Agent."""

from __future__ import annotations

import logging
import uuid
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import select, func as sqlfunc
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.models import (
    ActionStatus,
    AgentAction,
    ApprovalRequest,
    ApprovalStatus,
    RiskLevel,
)
from app.risk.scorer import score_action_with_llm
from app.services.audit import log_audit

logger = logging.getLogger(__name__)

# Global counter for auto-rewrite periodic checks
_rewrite_counter: int = 0


async def process_risk_result(
    db: AsyncSession,
    action: AgentAction,
    risk_score: float,
    risk_level: str,
    reasons: list[str],
    suggested_rewrite: dict[str, Any] | None,
    policy_action: str,
) -> AgentAction:
    """
    After risk scoring, decide what to do with the action:
    - block: mark BLOCKED immediately
    - review: create an ApprovalRequest for human-in-the-loop
    - allow: mark ALLOWED
    Also handles auto-rewrite when enabled.
    """
    global _rewrite_counter

    # Determine effective action (policy override takes priority)
    effective = policy_action if policy_action != "allow" else (
        "block" if risk_score >= settings.risk_score_threshold_block else
        "review" if risk_score >= settings.risk_score_threshold_review else
        "allow"
    )

    action.risk_score = risk_score
    action.risk_level = RiskLevel(risk_level)

    if effective == "block":
        # Try auto-rewrite first
        if settings.auto_rewrite_enabled and suggested_rewrite:
            _rewrite_counter += 1
            action.rewritten_payload = suggested_rewrite
            action.status = ActionStatus.REWRITTEN
            await log_audit(db, "action", action.id, "rewritten", details={"original_risk": risk_score})

            # Periodic re-check every N changes
            if _rewrite_counter % settings.auto_rewrite_check_interval == 0:
                logger.info("Auto-rewrite periodic check (%d rewrites)", _rewrite_counter)
                re_score = await score_action_with_llm(
                    {
                        "agent_id": action.agent_id,
                        "action_type": action.action_type,
                        "description": action.description,
                        "payload": suggested_rewrite,
                    }
                )
                if re_score["risk_score"] >= settings.risk_score_threshold_block:
                    # Rewrite is still risky → block and escalate to human
                    action.status = ActionStatus.BLOCKED
                    await _create_approval_request(db, action)
                    await log_audit(db, "action", action.id, "blocked_after_rewrite_check")
        else:
            action.status = ActionStatus.BLOCKED
            await log_audit(db, "action", action.id, "blocked", details={"risk_score": risk_score, "reasons": reasons})

    elif effective == "review":
        action.status = ActionStatus.REVIEW
        await _create_approval_request(db, action)
        await log_audit(db, "action", action.id, "sent_for_review", details={"risk_score": risk_score})

    else:
        action.status = ActionStatus.ALLOWED
        await log_audit(db, "action", action.id, "allowed")

    await db.commit()
    await db.refresh(action)
    return action


async def _create_approval_request(db: AsyncSession, action: AgentAction) -> ApprovalRequest:
    """Create a pending approval request for a high-risk action."""
    req = ApprovalRequest(
        id=uuid.uuid4(),
        action_id=action.id,
        status=ApprovalStatus.PENDING,
    )
    db.add(req)
    await db.flush()
    return req


async def decide_approval(
    db: AsyncSession,
    approval_id: uuid.UUID,
    reviewer_id: uuid.UUID,
    decision: ApprovalStatus,
    reason: str | None = None,
) -> ApprovalRequest:
    """Human reviewer approves or rejects an action."""
    result = await db.execute(select(ApprovalRequest).where(ApprovalRequest.id == approval_id))
    approval = result.scalar_one_or_none()
    if not approval:
        raise ValueError("Approval request not found")

    approval.reviewer_id = reviewer_id
    approval.status = decision
    approval.reason = reason
    approval.decided_at = datetime.now(timezone.utc)

    # Update the parent action status
    action_result = await db.execute(select(AgentAction).where(AgentAction.id == approval.action_id))
    action = action_result.scalar_one()

    if decision == ApprovalStatus.APPROVED:
        action.status = ActionStatus.ALLOWED
        await log_audit(db, "action", action.id, "approved", actor_id=reviewer_id, details={"reason": reason})
    elif decision == ApprovalStatus.REJECTED:
        action.status = ActionStatus.BLOCKED
        await log_audit(db, "action", action.id, "rejected", actor_id=reviewer_id, details={"reason": reason})

    await db.commit()
    await db.refresh(approval)
    return approval
