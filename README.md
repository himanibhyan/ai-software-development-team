# AI Software Development Team

A multi-agent AI system that simulates a complete software development team. Given a software idea, the system autonomously generates requirements, architecture, source code, tests, and documentation via a LangGraph pipeline.

## Architecture

```mermaid
graph TB
    subgraph Frontend["Frontend (React + Vite)"]
        UI[Dashboard UI]
        WS[WebSocket Client]
    end

    subgraph Backend["Backend (FastAPI)"]
        API[API Layer]
        RL[Rate Limiter]
        MG[Middleware]
    end

    subgraph Pipeline["AI Pipeline (LangGraph)"]
        RA[Requirements Agent]
        AA[Architect Agent]
        DA[Developer Agent]
        TA[Tester Agent]
        CRA[Code Review Agent]
        DOA[Documentation Agent]
        RA --> AA --> DA --> CRA --> TA --> DOA
    end

    subgraph Queue["Task Queue (Celery + Redis)"]
        W[Worker]
    end

    subgraph Storage["Storage"]
        PG[(PostgreSQL)]
        CH[(ChromaDB)]
        FS[(File System)]
    end

    UI -->|HTTP / WS| API
    API --> MG --> RL
    API -->|Dispatch| Queue
    W -->|Execute| Pipeline
    API -->|CRUD| PG
    Pipeline -->|Save Artifacts| PG
    Pipeline -->|Vector Embeddings| CH
    Pipeline -->|Generated Files| FS
```

Six specialized AI agents collaborate via a LangGraph pipeline:

1. **Requirements Agent** — Produces structured PRD/SRS documents
2. **Architect Agent** — Designs system architecture with component specs
3. **Developer Agent** — Generates complete, working source code
4. **Tester Agent** — Creates unit and integration test suites
5. **Code Review Agent** — Reviews code quality and suggests improvements
6. **Documentation Agent** — Generates README, API docs, and setup guides

## Demo Walkthrough

1. **Submit an idea** — Enter a software idea on the Dashboard (e.g., "A microservice-based task management system with real-time collaboration")
2. **Pipeline execution** — The Celery worker picks up the task and runs all 6 agents sequentially via LangGraph
3. **Live monitoring** — Watch agent progress in real-time via WebSocket updates on the Monitor page
4. **Review results** — Once complete, the Results page shows all generated artifacts (requirements, architecture, source code, tests, review, documentation)
5. **Download artifacts** — Download any artifact as JSON from the Results page
6. **Export to GitHub** — Export the full generated project to a GitHub repository

## Quick Start

### Prerequisites

- Python 3.12+
- Docker & Docker Compose (for PostgreSQL, Redis, ChromaDB)
- An LLM API key (Groq, OpenAI, or any OpenAI-compatible provider)

### Setup

```bash
# 1. Clone and configure environment
cp .env.example .env
# Edit .env: set OPENAI_API_KEY, SECRET_KEY, API_KEY
#   SECRET_KEY: python3 -c "import secrets; print(secrets.token_urlsafe(48))"
#   API_KEY:    python3 -c "import secrets; print(secrets.token_urlsafe(32))"

# 2. Start infrastructure (PostgreSQL, Redis, ChromaDB)
make docker-infra-up

# 3. Install dependencies
make dev

# 4. Run database migrations
make migrate

# 5. Start the API
make api-start

# 6. (Optional) Start the Celery worker for async pipeline execution
make worker-start
```

### Using Docker (full stack)

```bash
make docker-up
```

## Pipeline Workflow

```mermaid
sequenceDiagram
    participant U as User
    participant API as FastAPI
    participant Q as Celery/Redis
    participant W as Worker
    participant LG as LangGraph
    participant DB as PostgreSQL

    U->>API: POST /api/v1/projects (idea)
    API->>DB: Create project (PENDING)
    API->>Q: Dispatch pipeline task
    Q->>W: Deliver task
    W->>LG: Execute pipeline
    
    rect rgb(240, 248, 255)
        Note over LG: 6 agents run sequentially
        LG->>DB: Save requirements artifact
        LG->>DB: Save architecture artifact
        LG->>DB: Save source code artifact
        LG->>DB: Save code review artifact
        LG->>DB: Save test suite artifact
        LG->>DB: Save documentation artifact
    end
    
    LG->>DB: Update project status (COMPLETED)
    API->>U: WebSocket: pipeline_completed
    U->>API: GET /api/v1/projects/{id}
    API-->>U: All artifacts + metadata
```

## Authentication

The API supports two authentication methods:

- **API Key**: Pass `X-API-Key: <your-api-key>` header (matches `API_KEY` env var)
- **JWT Token**: Obtain via `POST /api/v1/auth/login` and pass `Authorization: Bearer <token>`

Requests without valid credentials receive a `401 Unauthorized` response.

### Rate Limiting

API endpoints are rate-limited (default: 100 requests/minute/IP). Rate limit headers are included in responses:

- `X-RateLimit-Limit`
- `X-RateLimit-Remaining`
- `X-RateLimit-Reset`

## API Overview

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/v1/projects` | Create a new project from an idea |
| `GET` | `/api/v1/projects` | List all projects |
| `GET` | `/api/v1/projects/{id}` | Get project details |
| `POST` | `/api/v1/projects/{id}/export` | Export project to GitHub |
| `WS` | `/api/v1/projects/{id}/ws` | WebSocket for real-time updates |
| `GET` | `/health` | Health check |

## Running Tests

```bash
# Unit tests (fast, no DB required)
cd backend && python -m pytest tests/unit/ -v

# Integration tests (require PostgreSQL)
cd backend && python -m pytest tests/integration/ -v

# All tests with coverage
cd backend && python -m pytest tests/ -v --cov=app --cov-report=term-missing
```

### Test Infrastructure

- **Unit tests**: 397 tests, no external dependencies
- **Integration tests**: require PostgreSQL (`ai_dev_team_test` database)
- Test settings are isolated via `ENVIRONMENT=test` env var

## CI/CD

- **CI**: GitHub Actions runs on push/PR to `main` — ruff, pytest (with coverage), mypy, frontend build
- **CD**: Docker images built and pushed to `ghcr.io` on version tags
- **Branch Protection**: `main` requires passing CI checks and review

## Code Quality

- **Ruff**: Python linting and formatting (`ruff check app/ tests/`)
- **Mypy**: Static type checking with strict mode (`mypy app/ --ignore-missing-imports`)
- **Pytest**: Unit + integration tests with coverage reporting

## Tech Stack

- **Backend**: Python 3.12, FastAPI, LangGraph, SQLAlchemy 2.0, Pydantic 2
- **Database**: PostgreSQL 16, ChromaDB (vector store), Redis (queue + pub/sub)
- **Queue**: Celery (async pipeline execution)
- **Frontend**: React, TypeScript, Vite, Tailwind CSS
- **Infrastructure**: Docker Compose, nginx reverse proxy, Prometheus, Grafana
- **LLM**: OpenAI-compatible API (Groq, OpenAI, etc.)

## Documentation

- [Software Requirements](docs/01-software-requirements-specification.md)
- [Architecture Design](docs/02-architecture-design-document.md)
- [Folder Structure](docs/03-folder-structure.md)
- [Development Roadmap](docs/04-development-roadmap.md)
- [Historical Reports](docs/history/) — archived documentation and reports

## License

MIT
