# ProofLoop

AI-powered customer discovery and market validation platform.

## Architecture

- Frontend: React + TypeScript + Tailwind CSS
- Backend: FastAPI + Python
- Database: PostgreSQL
- Workflow orchestration: LangGraph
- Primary LLM: Claude Haiku 4.5

## Development

# ProofLoop

**AI-powered customer discovery and market validation platform.**

ProofLoop is designed to help founders validate business ideas through structured market research, lead discovery, automated email and voice outreach, customer conversation analysis, and evidence-based validation reports.

The platform uses six specialized AI agents orchestrated through LangGraph, with human approval gates at critical stages to maintain control over research, lead selection, and outreach.

---

## 1. Technology Stack

| Layer | Technology |
|---|---|
| Frontend | React, TypeScript, Vite |
| Styling | Tailwind CSS v4 |
| Frontend linting | Oxlint |
| Backend | Python, FastAPI |
| Data validation | Pydantic |
| ORM | SQLAlchemy |
| Database | PostgreSQL |
| Database migrations | Alembic |
| Workflow orchestration | LangGraph |
| LLM | Claude Haiku 4.5 (planned initial model) |
| Testing — Frontend | Vitest |
| Testing — Backend | Pytest |
| Containers | Docker, Docker Compose |
| Version control | Git, GitHub |

Additional integrations will include lead sourcing, email delivery, voice calling, object storage, and observability providers.

---

## 2. Repository Structure

```text
ProofLoop/
│
├── frontend/
│   ├── public/
│   ├── src/
│   │   ├── app/
│   │   ├── components/
│   │   │   ├── ui/
│   │   │   └── layout/
│   │   ├── features/
│   │   ├── hooks/
│   │   ├── lib/
│   │   ├── services/
│   │   ├── types/
│   │   └── styles/
│   ├── node_modules/
│   ├── package.json
│   └── vite.config.ts
│
├── backend/
│   ├── app/
│   │   ├── api/
│   │   ├── core/
│   │   ├── db/
│   │   ├── models/
│   │   ├── schemas/
│   │   ├── services/
│   │   ├── repositories/
│   │   ├── integrations/
│   │   └── workers/
│   ├── tests/
│   ├── .venv/
│   └── requirements.txt
│
├── infrastructure/
├── docs/
├── scripts/
│
├── .env.example
├── .gitignore
├── docker-compose.yml
└── README.md
```

---

## 3. Prerequisites

Install the following before starting development:

- **Git** — version control.
- **Node.js LTS** — frontend development.
- **npm** — frontend package management.
- **Python 3.12+** — backend development.
- **Docker Desktop** — local PostgreSQL environment.
- **Visual Studio Code** — recommended code editor.

Verify installations:

```powershell
git --version
node --version
npm --version
python --version
docker --version
docker compose version
```

---

## 4. Environment Setup

Clone the repository:

```powershell
git clone https://github.com/RustyCoder31/Idea-Validation-Agent.git
cd ProofLoop
```

### Root environment

Copy the example environment file:

```powershell
Copy-Item .env.example .env
```

The root `.env` contains backend and database configuration.

Example:

```env
APP_ENV=development
APP_NAME=ProofLoop

FRONTEND_URL=http://localhost:5173
BACKEND_URL=http://localhost:8000

DATABASE_URL=postgresql+psycopg://proofloop:local_dev_password@localhost:5432/proofloop

LOG_LEVEL=INFO
```

### Frontend environment

Navigate to the frontend:

```powershell
cd frontend
```

Create the local environment file:

```powershell
Copy-Item .env.example .env
```

Configure:

```env
VITE_API_URL=http://localhost:8000
```

Install frontend dependencies:

```powershell
npm install
```

Return to the root:

```powershell
cd ..
```

### Backend environment

Navigate to the backend:

```powershell
cd backend
```

Create and activate the Python virtual environment:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Install dependencies:

```powershell
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Return to the root when needed:

```powershell
cd ..
```

---

## 5. PostgreSQL Startup

PostgreSQL runs locally through Docker Compose.

From the project root:

```powershell
docker compose up -d postgres
```

Check container status:

```powershell
docker compose ps
```

View PostgreSQL logs:

```powershell
docker compose logs postgres
```

Stop PostgreSQL:

```powershell
docker compose stop postgres
```

Stop the container and other Compose services:

```powershell
docker compose down
```

The database uses a persistent Docker volume, so stopping the container does not normally delete database data.

**Note:** The credentials in the example configuration are for local development only.

---

## 6. Frontend Startup

Open a terminal in the project root:

```powershell
cd frontend
npm run dev
```

Default development URL:

```text
http://localhost:5173
```

Production build:

```powershell
npm run build
```

Lint:

```powershell
npm run lint
```

Frontend tests:

```powershell
npx vitest run
```

---

## 7. Backend Startup

Open a separate terminal in the project root:

```powershell
cd backend
```

Activate the virtual environment:

```powershell
.\.venv\Scripts\Activate.ps1
```

Start FastAPI:

```powershell
uvicorn app.main:app --reload
```

Default backend URL:

```text
http://localhost:8000
```

API documentation:

```text
http://localhost:8000/docs
```

Health endpoint:

```text
http://localhost:8000/health
```

Database health endpoint:

```text
http://localhost:8000/health/database
```

---

## 8. Database Migrations

Alembic manages database schema migrations.

From the backend directory, with the virtual environment activated:

```powershell
alembic upgrade head
```

Generate a migration after database models are configured:

```powershell
alembic revision --autogenerate -m "describe_change"
```

Apply migrations:

```powershell
alembic upgrade head
```

---

## 9. Testing and Code Quality

### Backend

Run tests:

```powershell
cd backend
pytest
```

Run linting:

```powershell
ruff check .
```

Format Python code:

```powershell
ruff format .
```

### Frontend

Run tests:

```powershell
cd frontend
npx vitest run
```

Run linting:

```powershell
npm run lint
```

Build for production:

```powershell
npm run build
```

---

## 10. Development Architecture

ProofLoop is designed around six specialized AI agents orchestrated through LangGraph.

| Agent | Responsibility |
|---|---|
| Agent 1 | Intake and independent research planning |
| Agent 2 | Lead discovery and qualification |
| Agent 3 | Outreach playbook and situation architecture |
| Agent 4 | Email outreach |
| Agent 5 | Voice outreach |
| Agent 6 | Conversation auditing and validation reporting |

Human approval is required at three stages:

1. Validation plan approval.
2. Vetted lead list approval.
3. Outreach playbook approval.

Conversation data will be preserved as structured evidence, including recordings where permitted, transcripts, speaker turns, customer signals, question evaluations, and strategy performance.

---

## 11. Current Development Status

**Current milestone: Phase 1 — Technical Foundation**

| Component | Status |
|---|---|
| Git repository | Completed |
| React + TypeScript frontend | Initialized |
| Vite configuration | Initialized |
| Tailwind CSS | Completed |
| Oxlint | Selected |
| FastAPI backend | Setup in progress |
| Python virtual environment | Configured |
| PostgreSQL | Completed |
| SQLAlchemy | Completed |
| Alembic | Completed |
| Frontend/backend communication | Completed |
| Automated tests | Completed |
| GitHub Actions CI | Completed |
| README | Documented |

Status should be updated as each Phase 1 acceptance criterion is verified.

### Upcoming Development Phases

1. Technical foundation.
2. Database schema and backend services.
3. LangGraph orchestration.
4. Individual AI agent development.
5. External integrations.
6. Frontend implementation.
7. Testing and hardening.
8. Controlled live pilot.
9. Evaluation and continuous improvement.

---

## 12. Development Principles

- Human approval before consequential outreach actions.
- Evidence-based validation rather than AI-generated assumptions.
- Immutable original customer evidence.
- Separate AI annotations from original customer statements.
- Workspace isolation from the beginning.
- Provider-independent integration adapters.
- Idempotent dispatch and webhook processing.
- Privacy, consent, and data governance built into the architecture.
- Test before live outreach.

---

**ProofLoop — Validate ideas through real customer evidence.**