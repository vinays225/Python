# Incident Forensic Engine

IFE is a server-rendered internal investigation platform for incident tracking, evidence intake, network diagnostics, queued forensic analysis, and optional LLM-assisted synthesis.

## Local setup (PowerShell)

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
alembic upgrade head
$env:SEED_ADMIN_PASSWORD="<secure-password>"
python scripts/seed_admin.py
uvicorn src.main:app --reload --host 0.0.0.0 --port 8001
```

Open `http://localhost:8001`. SQLite is the development default; set `DATABASE_URL=postgresql+psycopg://user:password@host/database` for PostgreSQL.

## Worker and tests

Set `ANALYSIS_QUEUE_MODE=database_worker`, then run:

```powershell
python -m workers.consumers.analysis_worker
pytest testcases/
```

The `testcases/` directory is the only pytest root and coverage must remain at or above 40%.

## Docker

```powershell
$env:SECRET_KEY="<at-least-32-random-characters>"
$env:POSTGRES_PASSWORD="<database-password>"
docker compose up --build
```

Compose starts PostgreSQL, the web application, and the database-backed analysis worker. Seed an admin with `docker compose exec -e SEED_ADMIN_PASSWORD="<secure-password>" app python scripts/seed_admin.py`.

## Operations

- Run `python scripts/cleanup_artifacts.py` on a schedule to enforce retention.
- Store API and SMTP keys only in the environment. Provider keys supported: Google, OpenAI, Anthropic, Groq, and Mistral.
- HTML routes use signed sessions and CSRF tokens. `/auth/api/token` issues JWTs for API clients.
- API docs are disabled unless `ENABLE_API_DOCS=true`.
- Production startup rejects weak secrets and non-HTTPS sessions.

