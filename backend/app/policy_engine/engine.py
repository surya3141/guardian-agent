"""
JSON/DSL Policy Rule Engine for Guardian Agent.

Policy rules are stored as JSON with the following structure:

{
  "operator": "AND" | "OR",
  "conditions": [
    {
      "field": "<dot-path into action payload>",
      "op": "eq" | "neq" | "contains" | "not_contains" | "in" | "not_in" | "regex" | "gt" | "lt" | "gte" | "lte",
      "value": <comparison value>
    },
    ...
  ],
  "action": "block" | "review" | "allow",
  "risk_boost": 0.0  // optional additive boost to risk score
}

Nested groups are supported: a condition can itself be a group with "operator" + "conditions".
"""

from __future__ import annotations

import re
from typing import Any


def _resolve_field(data: dict[str, Any], path: str) -> Any:
    """Resolve a dot-separated field path from a dictionary."""
    parts = path.split(".")
    current: Any = data
    for part in parts:
        if isinstance(current, dict):
            current = current.get(part)
        else:
            return None
    return current


def _eval_condition(action_data: dict[str, Any], condition: dict[str, Any]) -> bool:
    """Evaluate a single condition against action data."""
    # Nested group
    if "operator" in condition and "conditions" in condition:
        return evaluate_rules(action_data, condition)

    field_value = _resolve_field(action_data, condition["field"])
    op = condition["op"]
    expected = condition["value"]

    if op == "eq":
        return field_value == expected
    elif op == "neq":
        return field_value != expected
    elif op == "contains":
        return expected in (field_value or "")
    elif op == "not_contains":
        return expected not in (field_value or "")
    elif op == "in":
        return field_value in expected
    elif op == "not_in":
        return field_value not in expected
    elif op == "regex":
        return bool(re.search(expected, str(field_value or "")))
    elif op == "gt":
        return (field_value or 0) > expected
    elif op == "lt":
        return (field_value or 0) < expected
    elif op == "gte":
        return (field_value or 0) >= expected
    elif op == "lte":
        return (field_value or 0) <= expected
    return False


def evaluate_rules(action_data: dict[str, Any], rule_set: dict[str, Any]) -> bool:
    """
    Evaluate a rule_set (with operator + conditions) against action data.
    Returns True if the rule set matches (i.e. the policy is triggered).
    """
    operator = rule_set.get("operator", "AND").upper()
    conditions = rule_set.get("conditions", [])

    if operator == "AND":
        return all(_eval_condition(action_data, c) for c in conditions)
    elif operator == "OR":
        return any(_eval_condition(action_data, c) for c in conditions)
    return False


def evaluate_action_against_policies(
    action_data: dict[str, Any],
    policies: list[dict[str, Any]],
) -> dict[str, Any]:
    """
    Evaluate an agent action against all active policies.

    Returns:
        {
            "matched_policies": [{"id": ..., "name": ..., "action": ..., "risk_boost": ...}, ...],
            "final_action": "block" | "review" | "allow",
            "total_risk_boost": float,
        }
    """
    matched = []
    total_risk_boost = 0.0
    final_action = "allow"

    priority = {"block": 3, "review": 2, "allow": 1}

    for policy in policies:
        rules = policy.get("rules", {})
        if evaluate_rules(action_data, rules):
            action = rules.get("action", "review")
            risk_boost = rules.get("risk_boost", 0.0)
            matched.append({
                "id": str(policy.get("id", "")),
                "name": policy.get("name", ""),
                "action": action,
                "risk_boost": risk_boost,
            })
            total_risk_boost += risk_boost
            if priority.get(action, 0) > priority.get(final_action, 0):
                final_action = action

    return {
        "matched_policies": matched,
        "final_action": final_action,
        "total_risk_boost": total_risk_boost,
    }
