"""Agent actions endpoints — CRUD + risk scoring trigger."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.database import get_db
from app.models import ActionStatus, AgentAction, Policy, RiskLog, User
from app.policy_engine import evaluate_action_against_policies
from app.risk.scorer import compute_final_risk, score_action_with_llm
from app.schemas.schemas import ActionCreate, ActionList, ActionOut, RiskLogList, RiskLogOut
from app.services.audit import log_audit
from app.streaming import publish_action
from app.workflows.approval import process_risk_result

router = APIRouter(prefix="/actions", tags=["actions"])


@router.post("", response_model=ActionOut, status_code=status.HTTP_201_CREATED)
async def create_action(
    body: ActionCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Log a new agent action."""
    action = AgentAction(
        id=uuid.uuid4(),
        agent_id=body.agent_id,
        action_type=body.action_type,
        description=body.description,
        payload=body.payload,
        status=ActionStatus.PENDING,
    )
    db.add(action)
    await db.commit()
    await db.refresh(action)

    await log_audit(db, "action", action.id, "created", actor_id=current_user.id)

    # Publish to Redis Stream for real-time consumers
    await publish_action({
        "id": str(action.id),
        "agent_id": action.agent_id,
        "action_type": action.action_type,
        "description": action.description,
        "payload": action.payload,
    })

    return action


@router.get("", response_model=ActionList)
async def list_actions(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    agent_id: str | None = None,
    status_filter: ActionStatus | None = Query(None, alias="status"),
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
):
    """List agent actions with optional filters."""
    query = select(AgentAction).order_by(AgentAction.created_at.desc())
    count_query = select(func.count(AgentAction.id))

    if agent_id:
        query = query.where(AgentAction.agent_id == agent_id)
        count_query = count_query.where(AgentAction.agent_id == agent_id)
    if status_filter:
        query = query.where(AgentAction.status == status_filter)
        count_query = count_query.where(AgentAction.status == status_filter)

    total = (await db.execute(count_query)).scalar() or 0
    items = (await db.execute(query.offset(skip).limit(limit))).scalars().all()
    return ActionList(items=items, total=total)


@router.get("/{action_id}", response_model=ActionOut)
async def get_action(
    action_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
):
    result = await db.execute(select(AgentAction).where(AgentAction.id == action_id))
    action = result.scalar_one_or_none()
    if not action:
        raise HTTPException(status_code=404, detail="Action not found")
    return action


@router.post("/{action_id}/score", response_model=ActionOut)
async def score_action(
    action_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Trigger risk scoring for an action using LLM + policy engine."""
    result = await db.execute(select(AgentAction).where(AgentAction.id == action_id))
    action = result.scalar_one_or_none()
    if not action:
        raise HTTPException(status_code=404, detail="Action not found")

    # Gather active policies
    policies_result = await db.execute(select(Policy).where(Policy.is_active == True))  # noqa: E712
    policies = policies_result.scalars().all()

    action_data = {
        "agent_id": action.agent_id,
        "action_type": action.action_type,
        "description": action.description,
        "payload": action.payload or {},
    }

    # 1. Policy engine evaluation
    policy_dicts = [{"id": str(p.id), "name": p.name, "rules": p.rules} for p in policies]
    policy_result = evaluate_action_against_policies(action_data, policy_dicts)

    # 2. LLM risk scoring
    policy_summaries = [f"{p.name}: {p.description}" for p in policies if p.description]
    llm_result = await score_action_with_llm(action_data, policy_summaries)

    # 3. Combine scores
    final_score, final_level = compute_final_risk(
        llm_result["risk_score"],
        policy_result["total_risk_boost"],
    )

    # 4. Save risk log
    risk_log = RiskLog(
        id=uuid.uuid4(),
        action_id=action.id,
        score=final_score,
        level=final_level,
        reasons=llm_result.get("reasons", []),
        policy_ids_matched=[m["id"] for m in policy_result["matched_policies"]],
        llm_response_raw=str(llm_result),
    )
    db.add(risk_log)
    await db.flush()

    # 5. Process the risk result (block / review / allow / rewrite)
    action = await process_risk_result(
        db=db,
        action=action,
        risk_score=final_score,
        risk_level=final_level,
        reasons=llm_result.get("reasons", []),
        suggested_rewrite=llm_result.get("suggested_rewrite"),
        policy_action=policy_result["final_action"],
    )

    return action


# ── Risk Logs ─────────────────────────────────────────────


@router.get("/{action_id}/risk-logs", response_model=RiskLogList)
async def list_risk_logs_for_action(
    action_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
):
    query = select(RiskLog).where(RiskLog.action_id == action_id).order_by(RiskLog.created_at.desc())
    count_q = select(func.count(RiskLog.id)).where(RiskLog.action_id == action_id)
    total = (await db.execute(count_q)).scalar() or 0
    items = (await db.execute(query)).scalars().all()
    return RiskLogList(items=items, total=total)
