"""Risk logs endpoint."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.database import get_db
from app.models import RiskLog, User
from app.schemas.schemas import RiskLogList

router = APIRouter(prefix="/risk-logs", tags=["risk-logs"])


@router.get("", response_model=RiskLogList)
async def list_risk_logs(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
):
    query = select(RiskLog).order_by(RiskLog.created_at.desc()).offset(skip).limit(limit)
    count_q = select(func.count(RiskLog.id))
    total = (await db.execute(count_q)).scalar() or 0
    items = (await db.execute(query)).scalars().all()
    return RiskLogList(items=items, total=total)
