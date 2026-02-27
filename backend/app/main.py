"""Guardian Agent — FastAPI application entry point."""

from __future__ import annotations

import asyncio
import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import actions, analytics, approvals, auth, monitoring, policies, risk_logs

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Guardian Agent",
    description="AI Risk Monitoring & Control System — real-time agent oversight, risk scoring, policy enforcement.",
    version="0.1.0",
)

# ── CORS ──────────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # tighten in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Routes ────────────────────────────────────────────────
API_V1 = "/api/v1"
app.include_router(auth.router, prefix=API_V1)
app.include_router(actions.router, prefix=API_V1)
app.include_router(policies.router, prefix=API_V1)
app.include_router(approvals.router, prefix=API_V1)
app.include_router(monitoring.router, prefix=API_V1)
app.include_router(analytics.router, prefix=API_V1)
app.include_router(risk_logs.router, prefix=API_V1)


# ── Health ────────────────────────────────────────────────
@app.get("/health", tags=["health"])
async def health():
    return {"status": "ok", "service": "guardian-agent"}


# ── Startup / Shutdown ────────────────────────────────────
@app.on_event("startup")
async def on_startup():
    logger.info("Guardian Agent starting up")


@app.on_event("shutdown")
async def on_shutdown():
    logger.info("Guardian Agent shutting down")
