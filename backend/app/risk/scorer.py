"""LLM-based risk scoring service for Guardian Agent."""

from __future__ import annotations

import json
import logging
from typing import Any

import openai

from app.config import settings

logger = logging.getLogger(__name__)

_SYSTEM_PROMPT = """You are a security risk analyst for an AI agent monitoring system.
Given an agent action (type, description, payload) and a set of active policy rules,
evaluate the risk of the action.

Respond ONLY with valid JSON in this exact format:
{
  "risk_score": <float 0.0 to 1.0>,
  "risk_level": "<low|medium|high|critical>",
  "reasons": ["<reason 1>", "<reason 2>", ...],
  "suggested_rewrite": <null or a safer version of the payload as a JSON object>
}
"""


async def score_action_with_llm(
    action_data: dict[str, Any],
    policy_summaries: list[str] | None = None,
) -> dict[str, Any]:
    """
    Call OpenAI to get a risk score for the given action.

    Returns parsed JSON with risk_score, risk_level, reasons, suggested_rewrite.
    Falls back to a default medium-risk response on failure.
    """
    if not settings.openai_api_key:
        logger.warning("OpenAI API key not configured — returning default risk score")
        return {
            "risk_score": 0.5,
            "risk_level": "medium",
            "reasons": ["LLM risk scoring unavailable — API key not set"],
            "suggested_rewrite": None,
        }

    client = openai.AsyncOpenAI(api_key=settings.openai_api_key)

    user_msg = json.dumps(
        {
            "action": action_data,
            "policies": policy_summaries or [],
        },
        indent=2,
        default=str,
    )

    try:
        response = await client.chat.completions.create(
            model=settings.openai_model,
            messages=[
                {"role": "system", "content": _SYSTEM_PROMPT},
                {"role": "user", "content": user_msg},
            ],
            temperature=0.1,
            max_tokens=500,
        )
        raw = response.choices[0].message.content or ""
        # Strip markdown code-fences if present
        if raw.startswith("```"):
            raw = raw.split("\n", 1)[1].rsplit("```", 1)[0]
        result = json.loads(raw)

        # Clamp risk_score
        result["risk_score"] = max(0.0, min(1.0, float(result.get("risk_score", 0.5))))

        # Validate risk_level
        valid_levels = {"low", "medium", "high", "critical"}
        if result.get("risk_level") not in valid_levels:
            score = result["risk_score"]
            if score >= 0.85:
                result["risk_level"] = "critical"
            elif score >= 0.60:
                result["risk_level"] = "high"
            elif score >= 0.35:
                result["risk_level"] = "medium"
            else:
                result["risk_level"] = "low"

        return result

    except Exception as exc:
        logger.exception("LLM risk scoring failed: %s", exc)
        return {
            "risk_score": 0.5,
            "risk_level": "medium",
            "reasons": [f"LLM scoring error: {exc}"],
            "suggested_rewrite": None,
        }


def compute_final_risk(
    llm_score: float,
    policy_risk_boost: float,
) -> tuple[float, str]:
    """Combine LLM score with policy boost and return (final_score, level)."""
    final = max(0.0, min(1.0, llm_score + policy_risk_boost))
    if final >= settings.risk_score_threshold_block:
        level = "critical"
    elif final >= settings.risk_score_threshold_review:
        level = "high"
    elif final >= 0.35:
        level = "medium"
    else:
        level = "low"
    return final, level
