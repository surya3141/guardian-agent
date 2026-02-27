"""Approval endpoints — list pending, approve/reject."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, require_role
from app.database import get_db
from app.models import ApprovalRequest, ApprovalStatus, User, UserRole
from app.schemas.schemas import ApprovalDecision, ApprovalList, ApprovalOut
from app.workflows.approval import decide_approval

router = APIRouter(prefix="/approvals", tags=["approvals"])


@router.get("/pending", response_model=ApprovalList)
async def list_pending(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_role(UserRole.ADMIN, UserRole.REVIEWER)),
):
    query = (
        select(ApprovalRequest)
        .where(ApprovalRequest.status == ApprovalStatus.PENDING)
        .order_by(ApprovalRequest.created_at.desc())
    )
    count_q = select(func.count(ApprovalRequest.id)).where(ApprovalRequest.status == ApprovalStatus.PENDING)
    total = (await db.execute(count_q)).scalar() or 0
    items = (await db.execute(query.offset(skip).limit(limit))).scalars().all()
    return ApprovalList(items=items, total=total)


@router.get("", response_model=ApprovalList)
async def list_all_approvals(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_role(UserRole.ADMIN, UserRole.REVIEWER)),
):
    query = select(ApprovalRequest).order_by(ApprovalRequest.created_at.desc())
    count_q = select(func.count(ApprovalRequest.id))
    total = (await db.execute(count_q)).scalar() or 0
    items = (await db.execute(query.offset(skip).limit(limit))).scalars().all()
    return ApprovalList(items=items, total=total)


@router.post("/{approval_id}/decide", response_model=ApprovalOut)
async def decide(
    approval_id: uuid.UUID,
    body: ApprovalDecision,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.ADMIN, UserRole.REVIEWER)),
):
    if body.decision not in (ApprovalStatus.APPROVED, ApprovalStatus.REJECTED):
        raise HTTPException(status_code=400, detail="Decision must be 'approved' or 'rejected'")
    try:
        approval = await decide_approval(db, approval_id, current_user.id, body.decision, body.reason)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    return approval
