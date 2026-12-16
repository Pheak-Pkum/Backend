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

## API

All routes live under `/api/v1`. Routes marked **auth** need an `Authorization: Bearer <access_token>` header.

| Method and path | Auth | Purpose |
|---|---|---|
| `GET /health` | | Health check |
| `GET /levels`, `GET /levels/{id}`, `GET /levels/words` | | Level list, a freshly generated board, and the word dictionary |
| `POST /auth/register` | | Create an account; returns tokens and the profile |
| `POST /auth/login` | | Sign in with username (or email) and password |
| `POST /auth/refresh` | | Trade a refresh token for a new access and refresh token |
| `POST /auth/logout` | | Acknowledged; tokens are stateless, so the client discards them |
| `GET /users/me`, `PUT /users/me` | auth | Read or update the profile (`full_name`, `email`) |
| `GET /users/stats` | auth | Games played and won, scores, XP, completed levels, current level |
| `GET /users/progress` | auth | One entry per level: best score, best stars, attempts, completed, unlocked |
| `POST /game/results` | auth | Save a finished game |
| `GET /leaderboard?limit=50` | | Players ranked by the sum of their best score on each level |
| `GET /leaderboard/me` | auth | The caller's rank (`null` until they have a score), score and the number of ranked players |

Validation problems on register, login and profile updates return `400` or `401` with a readable `detail` string, which the app shows as-is.

The server does not trust the client for rewards. `POST /game/results` recomputes stars and XP itself, caps the score at what the level allows, and works out whether the target score was reached. Only `is_completed` is taken from the client. Completing level N unlocks level N+1.

## Accounts, tokens and the database

- Passwords are hashed with scrypt and never returned by the API.
- Access tokens last 60 minutes and refresh tokens 30 days. They are HMAC-signed with `SECRET_KEY`. The built-in default is for local development only, so set your own in `.env` anywhere the API is shared.
- With no `DATABASE_URL`, the API stores data in a local SQLite file, `matching_words.db`, which is git-ignored and created on first use. Nothing needs to be installed or configured.
- Set `DATABASE_URL` (see `.env.example`) to use PostgreSQL instead. Tables are created on first database use, not at startup, so `/health` and `/levels` still work without a database. There are no migrations yet, so a changed table needs a manual change or a fresh database.

## Database

Copy `.env.example` to `.env` and set `DATABASE_URL` when PostgreSQL is available. The `Level` and `WordPiece` models establish the initial content schema; levels are currently generated from the word pool in `app/api/v1/routes/levels.py`. `User` and `GameResult` hold accounts and finished games. No database credentials are required for local API development.
