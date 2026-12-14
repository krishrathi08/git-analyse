# CodeReviewer

[![CI](https://github.com/krishrathi08/git-analyse/actions/workflows/ci.yml/badge.svg)](https://github.com/krishrathi08/git-analyse/actions/workflows/ci.yml)

Paste a GitHub repository URL and get a structured engineering review across architecture, security, code quality, and testing.

## What It Does

CodeReviewer fetches a public GitHub repository, samples and filters files, then runs a LangGraph-based review pipeline that scores the repo and produces prioritized fixes.

The current pipeline is partially agentic:
- it fetches repository contents with PyGithub
- routes analysis based on repo structure
- runs independent analysis nodes in parallel
- uses a tool-using security agent with a small investigate loop
- synthesizes the final verdict into a structured JSON report

## Current Architecture

```txt
Browser (Next.js)
    |
    |  HTTP / WebSocket
    v
FastAPI (Python)
    |
    +-- Auth + review API
    |
    +-- GitHub fetch layer (PyGithub)
    |     - fetch default branch
    |     - fetch recursive tree
    |     - fetch file contents
    |     - skip binaries / large files
    |
    +-- LangGraph review pipeline
          |
          +-- Fetcher
          +-- Router
          |     decides which agents to run
          |
          +-- Structure Agent   \
          +-- Security Agent     > runs in parallel after fetch
          +-- Quality Agent     /
          +-- Testing Agent
          |
          +-- Synthesizer
                produces final report
```

## Why It Is More Than A Prompt Wrapper

This project is not just a single prompt over a repo dump.

It currently includes:
- a graph-based workflow
- repo-local tool use (`list_files`, `get_file`, `search_code`)
- routing decisions after fetch
- a security investigate loop (`think -> choose tool -> observe -> continue/finish`)
- validated structured outputs for agent findings

It is still early-stage agentic, not fully autonomous.

## Tech Stack

| Layer | Technology |
|---|---|
| Backend | FastAPI |
| Graph Orchestration | LangGraph |
| GitHub Fetch | PyGithub |
| LLM | Hugging Face Router API or Ollama |
| Frontend | Next.js 16 |
| Styling | Tailwind CSS |
| Database | SQLite (dev) |
| Auth | JWT |
| Observability | Structured JSON logging |
| DevOps | Docker Compose + GitHub Actions |

## Report Shape

Each analysis returns a structured report like:

```json
{
  "overall_score": 76,
  "files_analyzed": 50,
  "mega_verdict": "Promising codebase with clear improvement paths.",
  "dimensions": {
    "structure": {
      "score": 85,
      "findings": [
        {
          "file": "backend/src/api/main.py",
          "reason": "Potential lack of separation between API routes and business logic",
          "evidence_snippet": "main.py appears to mix route and application logic",
          "severity": "medium",
          "confidence": 0.7
        }
      ],
      "flagged_files": ["backend/src/api/main.py"],
      "recommendations": ["Split route handlers from service logic"]
    }
  },
  "top_3_fixes": [
    "Refactor route handlers to reduce cross-layer coupling",
    "Add higher-value tests for critical flows",
    "Improve secrets/config handling"
  ],
  "summary": "Good foundation but several areas need attention."
}
```

## Backend Features Implemented

- JWT register/login/me flow
- structured JSON logging with correlation IDs
- CORS for local frontend
- PyGithub repository fetching
- binary and oversized file skipping
- parallel post-fetch analysis nodes
- persisted analysis history in SQLite
- WebSocket analysis streaming endpoint
- validated evidence-based findings schema
- Dockerized backend and frontend
- GitHub Actions CI for backend, frontend, and image builds
- Langfuse tracing on the live analysis pipeline

## Local Setup

### Prerequisites

- Python 3.10+
- Node 18+

### Backend

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Create your `.env` from the template and fill in what you need:

```powershell
Copy-Item .env.example .env
```

| Variable | Required | Default | Purpose |
|---|---|---|---|
| `JWT_SECRET` | Yes outside dev | `dev-insecure-change-me` | Signs access tokens. The app refuses to start with the default when `ENVIRONMENT` is not `dev` |
| `ENVIRONMENT` | No | `dev` | `dev` or anything else (enables the JWT secret guard) |
| `JWT_ALGORITHM` / `ACCESS_TOKEN_EXP_MINUTES` | No | `HS256` / `60` | Token settings |
| `DATABASE_URL` | No | `sqlite:///./gitanalyse.db` | SQLAlchemy URL |
| `GITHUB_TOKEN` | Recommended | - | Raises the GitHub API rate limit |
| `LLM_PROVIDER` | No | `ollama` | `ollama` or `huggingface` |
| `LLM_MODEL` | No | `qwen2.5-coder:14b` | Default model for every agent |
| `LLM_MODEL_STRUCTURE` / `_SECURITY` / `_QUALITY` / `_TESTING` / `_SYNTHESIZER` | No | - | Per-agent model overrides |
| `OLLAMA_BASE_URL` | With Ollama | `http://127.0.0.1:11434` | Local Ollama endpoint |
| `HF_TOKEN` | With Hugging Face | - | Hugging Face router token |
| `LLM_TEMPERATURE` / `LLM_MAX_TOKENS` | No | `0.2` / `1024` | Generation settings |
| `LANGFUSE_PUBLIC_KEY` / `LANGFUSE_SECRET_KEY` / `LANGFUSE_HOST` | No | - / - / `https://cloud.langfuse.com` | Optional tracing |
| `NEXT_PUBLIC_API_URL` (frontend) | No | `http://127.0.0.1:8000` | Backend URL used by the Next.js app |

Run backend:

```powershell
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

### Frontend

```powershell
cd frontend
npm install
npm run dev
```

Open:

- `http://localhost:3000`

## Docker Setup

Copy the example environment file and fill in your real tokens:

```powershell
Copy-Item .env.example .env
```

Then run the full stack:

```powershell
docker compose up --build
```

Services:

- Frontend: `http://localhost:3000`
- Backend: `http://localhost:8000`

Notes:

- backend data is persisted in the `backend_data` Docker volume
- Compose overrides SQLite to use `sqlite:///./data/gitanalyse.db`
- frontend is built with `NEXT_PUBLIC_API_URL=http://localhost:8000`

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| POST | `/auth/register` | Register a user |
| POST | `/auth/login` | Login and get JWT |
| GET | `/auth/me` | Current authenticated user |
| GET | `/health` | Liveness check |
| POST | `/review/tree` | Fetch repo tree preview |
| POST | `/review/file` | Fetch one file content |
| POST | `/analyze` | Run full analysis and persist report |
| GET | `/analyze` | List current user's analysis history |
| GET | `/analyze/{id}` | Get one persisted analysis report |
| WS | `/analyze/ws` | Stream analysis result chunks |

## Project Structure

```txt
git-analyse/
|-- app/
|   |-- main.py
|   |-- api/
|   |-- agents/
|   |   |-- pipeline.py
|   |   |-- router.py
|   |   |-- tools.py
|   |   |-- fetcher.py
|   |   |-- structure.py
|   |   |-- security.py
|   |   |-- quality.py
|   |   |-- testing.py
|   |   `-- synthesizer.py
|   |-- core/
|   |-- models/
|   |-- repositories/
|   |-- schemas/
|   `-- services/
|-- frontend/
|-- tests/                 offline pytest suite
|-- requirements.txt
|-- requirements-dev.txt   pytest, httpx, ruff
|-- .env.example
`-- README.md
```

## Known Limitations

- capped at 50 files per analysis
- large text files and binaries are skipped
- analysis is still slower than ideal for frontend UX
- findings are better grounded now, but still partly LLM-dependent
- SQLite is still dev-only

## Testing

The test suite runs fully offline: no GitHub, LLM or Langfuse calls (the LLM is stubbed and the API runs against in-memory SQLite).

```powershell
pip install -r requirements-dev.txt
ruff check .
pytest
```

Covered: GitHub URL parsing, the production `JWT_SECRET` guard, password hashing and JWT expiry/forgery, the register/login/me API, agent routing, the repo tools, the schema-validated LLM retry loop, and the deterministic scoring in the synthesizer.

## CI

GitHub Actions runs three jobs on push to `main` and on every pull request:

- backend: install, compile, `ruff check`, import check, `pytest`
- frontend: dependency install + production build
- Docker image builds for backend and frontend
