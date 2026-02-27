"""Policy management endpoints — CRUD with versioning."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, require_role
from app.database import get_db
from app.models import Policy, User, UserRole
from app.schemas.schemas import PolicyCreate, PolicyList, PolicyOut, PolicyUpdate
from app.services.audit import log_audit

router = APIRouter(prefix="/policies", tags=["policies"])


@router.post("", response_model=PolicyOut, status_code=status.HTTP_201_CREATED)
async def create_policy(
    body: PolicyCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.ADMIN)),
):
    policy = Policy(
        id=uuid.uuid4(),
        name=body.name,
        description=body.description,
        rules=body.rules,
        version=1,
        created_by=current_user.id,
    )
    db.add(policy)
    await db.commit()
    await db.refresh(policy)
    await log_audit(db, "policy", policy.id, "created", actor_id=current_user.id)
    return policy


@router.get("", response_model=PolicyList)
async def list_policies(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    active_only: bool = True,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
):
    query = select(Policy).order_by(Policy.created_at.desc())
    count_query = select(func.count(Policy.id))
    if active_only:
        query = query.where(Policy.is_active == True)  # noqa: E712
        count_query = count_query.where(Policy.is_active == True)  # noqa: E712
    total = (await db.execute(count_query)).scalar() or 0
    items = (await db.execute(query.offset(skip).limit(limit))).scalars().all()
    return PolicyList(items=items, total=total)


@router.get("/{policy_id}", response_model=PolicyOut)
async def get_policy(
    policy_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
):
    result = await db.execute(select(Policy).where(Policy.id == policy_id))
    policy = result.scalar_one_or_none()
    if not policy:
        raise HTTPException(status_code=404, detail="Policy not found")
    return policy


@router.put("/{policy_id}", response_model=PolicyOut)
async def update_policy(
    policy_id: uuid.UUID,
    body: PolicyUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.ADMIN)),
):
    result = await db.execute(select(Policy).where(Policy.id == policy_id))
    policy = result.scalar_one_or_none()
    if not policy:
        raise HTTPException(status_code=404, detail="Policy not found")

    if body.name is not None:
        policy.name = body.name
    if body.description is not None:
        policy.description = body.description
    if body.rules is not None:
        policy.rules = body.rules
        policy.version += 1  # bump version on rule change
    if body.is_active is not None:
        policy.is_active = body.is_active

    await db.commit()
    await db.refresh(policy)
    await log_audit(db, "policy", policy.id, "updated", actor_id=current_user.id, details={"version": policy.version})
    return policy


@router.delete("/{policy_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_policy(
    policy_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.ADMIN)),
):
    result = await db.execute(select(Policy).where(Policy.id == policy_id))
    policy = result.scalar_one_or_none()
    if not policy:
        raise HTTPException(status_code=404, detail="Policy not found")
    await db.delete(policy)
    await db.commit()
    await log_audit(db, "policy", policy_id, "deleted", actor_id=current_user.id)
