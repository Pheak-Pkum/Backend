# Backend

FastAPI service with versioned routes and SQLAlchemy models for PostgreSQL. The API does not connect to a database on startup, so health checks and the scaffolded levels endpoint work without a running PostgreSQL instance.

## Development

From this directory:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
uvicorn app.main:app --reload
pytest
```

Interactive API documentation is available at `http://127.0.0.1:8000/docs`.

## Database

Copy `.env.example` to `.env` and set `DATABASE_URL` when PostgreSQL is available. The `Level` and `WordPiece` models establish the initial content schema; database migrations and persistence-backed endpoints can be added when level authoring rules are finalized. No database credentials are required for local API development.
# Backend
