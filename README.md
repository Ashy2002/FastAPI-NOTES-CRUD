# FastAPI Notes API

![CI](https://github.com/Ashy2002/FastAPI-NOTES-CRUD/actions/workflows/ci.yml/badge.svg)

A multi-user REST API for notes, built with **FastAPI** and **SQLModel**. Users sign up and log in with **JWT authentication**, and each user can only see and edit their own notes. Notes support tags, full-text search, filtering and pagination. The project includes automated tests, a Docker image, a Docker Compose setup with PostgreSQL, and a GitHub Actions CI pipeline.

## Tech stack
- **Python 3.13**, **FastAPI**, **SQLModel** (SQLAlchemy + Pydantic)
- **PostgreSQL** in production/Docker, **SQLite** for local development
- **JWT** (PyJWT) + **Argon2** password hashing (pwdlib)
- **pytest**, **Ruff** (lint/format), **Docker**, **GitHub Actions**

## Features
- Register / login (OAuth2 password flow) → bearer token
- Per-user data isolation: other users' notes return `404`
- CRUD for notes with partial updates (`PATCH`)
- Many-to-many **tags** (normalized: trimmed, lower-cased, de-duplicated)
- Search (`?q=`), filter by status (`?is_done=`) or tag (`?tag=`)
- Pagination (`?limit=&offset=`) with a `total` count
- Input validation (email format, password length, title length)
- `/health` endpoint for container health checks
- Config from environment variables, no secrets in code

## API

| Method | Endpoint | Auth | Description |
|---|---|---|---|
| POST | `/auth/register` | – | Create an account |
| POST | `/auth/login` | – | Get an access token (form: `username`, `password`) |
| GET | `/auth/me` | ✔ | Current user |
| POST | `/notes` | ✔ | Create a note |
| GET | `/notes` | ✔ | List notes (`q`, `tag`, `is_done`, `limit`, `offset`) |
| GET | `/notes/{id}` | ✔ | Get a note |
| PATCH | `/notes/{id}` | ✔ | Update a note |
| DELETE | `/notes/{id}` | ✔ | Delete a note |
| GET | `/health` | – | Health check |

Interactive docs: http://127.0.0.1:8000/docs (click **Authorize** to log in).

## Run locally

```bash
git clone https://github.com/Ashy2002/FastAPI-NOTES-CRUD.git
cd FastAPI-NOTES-CRUD
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
cp .env.example .env               # then set SECRET_KEY
fastapi dev app/main.py            # or: uvicorn app.main:app --reload
```

## Run with Docker + PostgreSQL

```bash
docker compose up --build
```
The API is then at http://localhost:8000/docs, backed by a Postgres container whose data persists in a Docker volume.

## Tests and linting

```bash
pytest -q
ruff check . && ruff format --check .
```
Every test runs against a fresh in-memory database. They cover auth, token expiry, data isolation between users, search/tag/pagination and validation. CI runs the same checks on every push and pull request, then builds the Docker image and smoke-tests it.

## Project structure

```
app/
  main.py          # app setup, routers, lifespan
  config.py        # settings from environment variables
  database.py      # engine + per-request session
  models.py        # tables (User, Note, Tag, NoteTagLink) and API schemas
  security.py      # password hashing, JWT create/verify, current-user dependency
  routers/
    auth.py        # register, login, me
    notes.py       # notes CRUD, search, pagination
tests/             # pytest suite
Dockerfile, docker-compose.yml, .github/workflows/ci.yml
```

## Deploying for free
1. Create a free Postgres database on [Neon](https://neon.tech) or [Supabase](https://supabase.com) and copy its connection string (`postgresql+psycopg://...`).
2. Deploy this repo on [Render](https://render.com) as a Docker web service (free tier).
3. Set the `DATABASE_URL` and `SECRET_KEY` environment variables there.
