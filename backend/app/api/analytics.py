"""Analytics endpoint — dashboard summary."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import case, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.database import get_db
from app.models import ActionStatus, AgentAction, ApprovalRequest, ApprovalStatus, Policy, RiskLevel, User
from app.schemas.schemas import AnalyticsSummary

router = APIRouter(prefix="/analytics", tags=["analytics"])


@router.get("/summary", response_model=AnalyticsSummary)
async def get_summary(
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
):
    """Return dashboard-level analytics."""
    # Action counts by status
    status_counts = {}
    for s in ActionStatus:
        q = select(func.count(AgentAction.id)).where(AgentAction.status == s)
        status_counts[s.value] = (await db.execute(q)).scalar() or 0

    total_actions = sum(status_counts.values())

    # Average risk score
    avg_q = select(func.avg(AgentAction.risk_score)).where(AgentAction.risk_score.is_not(None))
    avg_risk = (await db.execute(avg_q)).scalar()

    # Risk distribution
    risk_dist = {}
    for lvl in RiskLevel:
        rq = select(func.count(AgentAction.id)).where(AgentAction.risk_level == lvl)
        risk_dist[lvl.value] = (await db.execute(rq)).scalar() or 0

    # Pending approvals
    pending_q = select(func.count(ApprovalRequest.id)).where(ApprovalRequest.status == ApprovalStatus.PENDING)
    pending = (await db.execute(pending_q)).scalar() or 0

    # Active policies
    policy_q = select(func.count(Policy.id)).where(Policy.is_active == True)  # noqa: E712
    active_policies = (await db.execute(policy_q)).scalar() or 0

    return AnalyticsSummary(
        total_actions=total_actions,
        blocked_actions=status_counts.get("blocked", 0),
        reviewed_actions=status_counts.get("review", 0),
        rewritten_actions=status_counts.get("rewritten", 0),
        allowed_actions=status_counts.get("allowed", 0),
        pending_approvals=pending,
        active_policies=active_policies,
        avg_risk_score=round(avg_risk, 4) if avg_risk else None,
        risk_distribution=risk_dist,
    )
