"""Audit trail service — log every significant event."""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.models import AuditTrail


async def log_audit(
    db: AsyncSession,
    entity_type: str,
    entity_id: uuid.UUID,
    event: str,
    actor_id: uuid.UUID | None = None,
    details: dict[str, Any] | None = None,
) -> AuditTrail:
    entry = AuditTrail(
        id=uuid.uuid4(),
        entity_type=entity_type,
        entity_id=entity_id,
        event=event,
        actor_id=actor_id,
        details=details,
    )
    db.add(entry)
    await db.commit()
    return entry
