# Guardian Agent — AI Risk Monitoring & Control System

## Overview

Guardian Agent is a robust AI risk monitoring and control system that oversees agent actions in real time, assesses risks, and enforces compliance policies. It features a **FastAPI** backend, **PostgreSQL** for storing agent actions and risk logs, **Redis Streams** for real-time monitoring, **LLM** integration for dynamic risk scoring, and **DeepEval** for compliance testing.

## Key Features

| Feature | Description |
|---|---|
| **Real-Time Monitoring** | Watch agent actions via Redis Streams |
| **Risk-Based Blocking** | Auto-block risky actions (external data, sensitive info) |
| **Human-in-the-Loop** | Request human approval for high-risk actions |
| **Auto-Rewrite** | LLM rewrites unsafe actions; tested every 100 changes |
| **Policy Engine** | JSON/DSL-based rule engine with versioning |
| **Compliance Testing** | DeepEval unit tests for policy adherence |
| **RBAC** | Role-based access for dashboard & API |
| **Audit Trail** | Full history of decisions and approvals |

## Tech Stack

- **Backend**: FastAPI + SQLAlchemy (async) + Alembic
- **Database**: PostgreSQL
- **Streaming**: Redis Streams
- **Risk Scoring**: OpenAI GPT integration
- **Compliance**: DeepEval
- **Frontend**: Next.js 14 + Tailwind CSS
- **Deployment**: Docker Compose, GitHub Actions CI/CD

## Quick Start

```bash
# 1. Clone
git clone https://github.com/surya3141/guardian-agent.git
cd guardian-agent

# 2. Copy env
cp .env.example .env   # edit values

# 3. Run with Docker Compose
docker compose up --build -d

# 4. Run migrations
docker compose exec backend alembic upgrade head

# 5. Open dashboard
open http://localhost:3000
```

## API Docs

Once the backend is running: **http://localhost:8000/docs** (Swagger UI)

### Core Endpoints

| Method | Path | Description |
|--------|------|-------------|
| POST | `/api/v1/actions` | Log an agent action |
| GET | `/api/v1/actions` | List agent actions |
| GET | `/api/v1/actions/{id}` | Get action detail |
| POST | `/api/v1/actions/{id}/score` | Trigger risk scoring |
| GET | `/api/v1/risk-logs` | List risk logs |
| POST | `/api/v1/policies` | Create a policy |
| GET | `/api/v1/policies` | List policies |
| PUT | `/api/v1/policies/{id}` | Update a policy |
| GET | `/api/v1/approvals/pending` | List pending approvals |
| POST | `/api/v1/approvals/{id}/decide` | Approve/reject action |
| POST | `/api/v1/auth/register` | Register user |
| POST | `/api/v1/auth/login` | Login (JWT) |
| GET | `/api/v1/monitoring/stream` | SSE real-time stream |
| GET | `/api/v1/analytics/summary` | Dashboard analytics |

## Project Structure

```
guardian-agent/
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI app entry
│   │   ├── config.py            # Settings via pydantic
│   │   ├── database.py          # Async SQLAlchemy engine
│   │   ├── models/              # SQLAlchemy ORM models
│   │   ├── schemas/             # Pydantic request/response
│   │   ├── api/                 # Route handlers
│   │   ├── services/            # Business logic
│   │   ├── policy_engine/       # JSON/DSL rule engine
│   │   ├── risk/                # LLM risk scoring
│   │   ├── streaming/           # Redis Streams consumers
│   │   └── workflows/           # Approval & auto-rewrite
│   ├── alembic/                 # DB migrations
│   ├── tests/                   # Unit & compliance tests
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/                    # Next.js dashboard
├── docker-compose.yml
├── .github/workflows/ci.yml
└── README.md
```

## Running Tests

```bash
# Backend unit tests
docker compose exec backend pytest

# Compliance tests (DeepEval)
docker compose exec backend pytest tests/compliance/ -v
```

## License

MIT
