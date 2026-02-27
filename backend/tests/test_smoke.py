"""Smoke tests — health check and basic API validation."""

from __future__ import annotations

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_health(client: AsyncClient):
    resp = await client.get("/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "ok"
    assert data["service"] == "guardian-agent"


@pytest.mark.asyncio
async def test_register_and_login(client: AsyncClient):
    # Register
    resp = await client.post("/api/v1/auth/register", json={
        "username": "testadmin",
        "email": "admin@test.com",
        "password": "secret123",
        "role": "admin",
    })
    assert resp.status_code == 201
    user = resp.json()
    assert user["username"] == "testadmin"

    # Login
    resp = await client.post("/api/v1/auth/login", json={
        "username": "testadmin",
        "password": "secret123",
    })
    assert resp.status_code == 200
    token = resp.json()
    assert "access_token" in token


@pytest.mark.asyncio
async def test_create_and_list_actions(client: AsyncClient):
    # Register + login
    await client.post("/api/v1/auth/register", json={
        "username": "actionuser",
        "email": "action@test.com",
        "password": "secret123",
        "role": "admin",
    })
    login_resp = await client.post("/api/v1/auth/login", json={
        "username": "actionuser",
        "password": "secret123",
    })
    token = login_resp.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Create action
    resp = await client.post("/api/v1/actions", json={
        "agent_id": "agent-001",
        "action_type": "send_email",
        "description": "Send quarterly report",
        "payload": {"to": "external@example.com", "subject": "Report"},
    }, headers=headers)
    assert resp.status_code == 201
    action = resp.json()
    assert action["status"] == "pending"

    # List actions
    resp = await client.get("/api/v1/actions", headers=headers)
    assert resp.status_code == 200
    data = resp.json()
    assert data["total"] >= 1


@pytest.mark.asyncio
async def test_create_and_list_policies(client: AsyncClient):
    # Register admin
    await client.post("/api/v1/auth/register", json={
        "username": "policyadmin",
        "email": "policy@test.com",
        "password": "secret123",
        "role": "admin",
    })
    login_resp = await client.post("/api/v1/auth/login", json={
        "username": "policyadmin",
        "password": "secret123",
    })
    token = login_resp.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Create policy
    resp = await client.post("/api/v1/policies", json={
        "name": "Block external emails",
        "description": "Block any action sending data to external addresses",
        "rules": {
            "operator": "AND",
            "conditions": [
                {"field": "action_type", "op": "eq", "value": "send_email"},
                {"field": "payload.to", "op": "contains", "value": "external"},
            ],
            "action": "block",
            "risk_boost": 0.3,
        },
    }, headers=headers)
    assert resp.status_code == 201

    # List policies
    resp = await client.get("/api/v1/policies", headers=headers)
    assert resp.status_code == 200
    assert resp.json()["total"] >= 1
