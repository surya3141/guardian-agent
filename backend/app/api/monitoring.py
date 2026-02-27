"""Real-time monitoring endpoint — Server-Sent Events (SSE)."""

from __future__ import annotations

import asyncio
import json

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse

from app.api.deps import get_current_user
from app.models import User
from app.streaming.redis_stream import STREAM_NAME, get_redis

router = APIRouter(prefix="/monitoring", tags=["monitoring"])


async def _sse_generator():
    """Yield server-sent events from the Redis Stream tail."""
    r = await get_redis()
    last_id = "$"  # only new messages
    while True:
        try:
            messages = await r.xread({STREAM_NAME: last_id}, count=20, block=3000)
            for stream, entries in messages:
                for msg_id, fields in entries:
                    data = fields.get("data", "{}")
                    yield f"data: {data}\n\n"
                    last_id = msg_id
        except asyncio.CancelledError:
            break
        except Exception:
            await asyncio.sleep(1)
    await r.aclose()


@router.get("/stream")
async def stream_events(_: User = Depends(get_current_user)):
    """SSE endpoint for real-time agent action monitoring."""
    return StreamingResponse(
        _sse_generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
