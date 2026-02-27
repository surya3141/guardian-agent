"""Redis Streams consumer for real-time agent action monitoring."""

from __future__ import annotations

import asyncio
import json
import logging
from typing import Any, Callable, Coroutine

import redis.asyncio as aioredis

from app.config import settings

logger = logging.getLogger(__name__)

STREAM_NAME = "guardian:actions"
GROUP_NAME = "guardian-consumers"
CONSUMER_NAME = "worker-1"


async def get_redis() -> aioredis.Redis:
    """Create an async Redis client."""
    return aioredis.from_url(settings.redis_url, decode_responses=True)


async def publish_action(action_data: dict[str, Any]) -> str | None:
    """Publish an agent action to the Redis Stream. Returns the message ID."""
    try:
        r = await get_redis()
        msg_id = await r.xadd(STREAM_NAME, {"data": json.dumps(action_data, default=str)})
        await r.aclose()
        logger.info("Published action to stream: %s", msg_id)
        return msg_id
    except Exception as exc:
        logger.error("Failed to publish to Redis Stream: %s", exc)
        return None


async def ensure_consumer_group(r: aioredis.Redis) -> None:
    """Create the consumer group if it doesn't already exist."""
    try:
        await r.xgroup_create(STREAM_NAME, GROUP_NAME, id="0", mkstream=True)
        logger.info("Created consumer group '%s'", GROUP_NAME)
    except aioredis.ResponseError as e:
        if "BUSYGROUP" in str(e):
            pass  # group already exists
        else:
            raise


async def consume_actions(
    handler: Callable[[dict[str, Any]], Coroutine],
    batch_size: int = 10,
    block_ms: int = 2000,
) -> None:
    """
    Continuously consume actions from the Redis Stream and call `handler`
    for each message. Designed to run as a background task.
    """
    r = await get_redis()
    await ensure_consumer_group(r)

    logger.info("Starting Redis Stream consumer on '%s'", STREAM_NAME)
    while True:
        try:
            messages = await r.xreadgroup(
                GROUP_NAME,
                CONSUMER_NAME,
                {STREAM_NAME: ">"},
                count=batch_size,
                block=block_ms,
            )
            for stream, entries in messages:
                for msg_id, fields in entries:
                    try:
                        data = json.loads(fields.get("data", "{}"))
                        await handler(data)
                        await r.xack(STREAM_NAME, GROUP_NAME, msg_id)
                    except Exception as exc:
                        logger.exception("Error processing message %s: %s", msg_id, exc)
        except asyncio.CancelledError:
            logger.info("Consumer cancelled, shutting down")
            break
        except Exception as exc:
            logger.exception("Consumer error: %s", exc)
            await asyncio.sleep(2)

    await r.aclose()
