# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is a full-stack FastAPI application template based on [fastapi/full-stack-fastapi-template](https://github.com/fastapi/full-stack-fastapi-template). It consists of:

- **Backend**: FastAPI with SQLModel ORM, PostgreSQL, JWT authentication
- **Frontend**: React with TypeScript, Vite, TanStack Router/Query, Tailwind CSS + shadcn/ui
- **DevOps**: Docker Compose, Traefik reverse proxy, GitHub Actions CI/CD

## Common Commands

### Backend (from `backend/` directory)

```bash
# Install dependencies
uv sync

# Activate virtual environment
source .venv/bin/activate

# Run development server (with hot reload)
fastapi dev app/main.py

# Run tests with coverage
bash scripts/test.sh
uv run pytest
uv run pytest -x              # Stop on first failure
uv run coverage report        # View coverage report

# Code quality
uv run ruff check             # Lint
uv run ruff format            # Format
uv run mypy                   # Type check
```

### Frontend (from `frontend/` directory)

```bash
# Install dependencies (Bun recommended)
bun install

# Run development server
bun run dev

# Run E2E tests (requires Docker stack)
bunx playwright test
bunx playwright test --ui     # With UI mode

# Generate API client from OpenAPI schema
bun run generate-client
# Or from project root:
bash scripts/generate-client.sh
```

### Docker Compose (from project root)

```bash
# Start all services with hot reload
docker compose watch

# Start in detached mode
docker compose up -d

# View logs
docker compose logs backend
docker compose logs -f        # Follow logs

# Execute commands in container
docker compose exec backend bash

# Run tests in container
docker compose exec backend bash scripts/tests-start.sh

# Run E2E tests (requires e2e profile)
docker compose --profile e2e run --rm playwright bunx playwright test

# Stop and remove volumes
docker compose down -v
```

### Database Migrations

```bash
# Enter backend container
docker compose exec backend bash

# Create migration after changing models
alembic revision --autogenerate -m "Description"

# Apply migrations
alembic upgrade head
```

## Architecture

### Backend Structure (`backend/app/`)

- **`main.py`** - FastAPI application entry point
- **`core/config.py`** - Pydantic settings for configuration management
- **`core/db.py`** - Database engine and session initialization
- **`core/security.py`** - JWT and password hashing utilities
- **`models.py`** - SQLModel models (User, Item) with Pydantic schemas
- **`crud.py`** - CRUD operations (repository layer)
- **`utils.py`** - Email utilities and business logic helpers
- **`api/deps.py`** - FastAPI dependencies (SessionDep, CurrentUser, TokenDep)
- **`api/main.py`** - API router aggregator
- **`api/routes/`** - Endpoint modules (users, items, login, utils, private)
- **`alembic/versions/`** - Database migration files

### Authentication Flow

1. User submits credentials to `POST /api/v1/login/access-token`
2. Backend validates with `authenticate()` in `crud.py`
3. JWT token generated with user ID (8-day expiration)
4. Client includes token in `Authorization: Bearer <token>` header
5. `get_current_user` dependency in `api/deps.py` validates token
6. Protected endpoints use `CurrentUser` dependency

### Dependency Injection

Key dependencies in `api/deps.py`:

- `SessionDep` - Database session (Annotated type alias)
- `TokenDep` - JWT token from Authorization header
- `CurrentUser` - Authenticated user from token
- `get_current_active_superuser()` - Superuser verification

### Frontend Structure (`frontend/src/`)

- **`routes/`** - TanStack Router file-based routes
  - `__root.tsx` - Root layout with dev tools
  - `_layout.tsx` - Authenticated layout wrapper
  - `login.tsx`, `signup.tsx` - Public auth pages
  - `_layout/index.tsx` - Dashboard (protected)
  - `_layout/admin.tsx` - Admin panel (superuser only)
  - `_layout/items.tsx` - Items management
  - `_layout/settings.tsx` - User settings
- **`client/`** - Auto-generated OpenAPI client
- **`components/`** - React components (shadcn/ui)
- **`hooks/`** - Custom React hooks
- **`lib/`** - Utility libraries

### OpenAPI-Driven Development

The frontend API client is auto-generated from the backend's OpenAPI schema:

1. Backend defines OpenAPI schema at `/api/v1/openapi.json`
2. `openapi-ts` compiles schema to TypeScript client
3. Pre-commit hook auto-regenerates client on backend changes
4. Frontend uses typed client methods for all API calls

### Environment Configuration

The `.env` file contains all configuration. Key variables:

- `DOMAIN` - Base domain (localhost or localhost.tiangolo.com for local dev)
- `SECRET_KEY` - JWT signing key
- `FIRST_SUPERUSER` / `FIRST_SUPERUSER_PASSWORD` - Admin credentials
- `POSTGRES_*` - Database connection
- `SMTP_*` - Email configuration (Mailcatcher for local dev)

### Docker Compose Architecture

- **`compose.yml`** - Production configuration
- **`compose.override.yml`** - Development overrides (hot reload, volume mounts)
- **`compose.traefik.yml`** - Traefik reverse proxy setup

Services:
- `backend` - FastAPI (port 8000)
- `frontend` - React/Nginx (port 5173 dev, 80 prod)
- `db` - PostgreSQL 18
- `adminer` - Database web UI (port 8080)
- `traefik` - Reverse proxy (port 8090)
- `mailcatcher` - Email testing (port 1080)

## Testing

### Backend Tests (Pytest)

- **Location**: `backend/tests/`
- **Fixtures** (`conftest.py`): `db()`, `client()`, `superuser_token_headers()`, `normal_user_token_headers()`
- **Coverage requirement**: 90% minimum (enforced in CI)
- Each test gets clean database state (auto-cleanup)

### Frontend E2E Tests (Playwright)

- **Location**: `frontend/tests/`
- **Configuration**: `playwright.config.ts`
- **Parallel execution**: 4 shards
- Requires Docker stack to be running

## Code Quality Tools

- **Backend**: Ruff (lint/format), MyPy (type checking), prek (pre-commit hooks)
- **Frontend**: Biome (lint/format - modern replacement for ESLint/Prettier)
- Pre-commit hooks configured in `.pre-commit-config.yaml`

## Development Workflow

1. Start Docker stack: `docker compose watch`
2. For backend changes: Hot reload works automatically
3. For frontend changes: Either use Docker or run `bun run dev` locally (port 5173)
4. After backend API changes: Run `bash scripts/generate-client.sh` to update frontend
5. Create migrations after model changes: `alembic revision --autogenerate -m "desc"`
6. Write tests in `backend/tests/` and `frontend/tests/`
7. Run `uv run prek run --all-files` before committing

## Important Patterns

- **UUID Primary Keys**: All models use UUID instead of integers
- **Timezone-Aware Datetimes**: All timestamps in UTC
- **Cascade Deletes**: Related items deleted when owner deleted
- **Repository Pattern**: CRUD functions in `crud.py` separate from routes
- **Annotated Dependencies**: FastAPI dependencies use `Annotated` type aliases (e.g., `SessionDep`)
- **Password Hashing**: Argon2 with automatic rehashing on login
- **Timing Attack Prevention**: Dummy hash verification for non-existent users

## Local Domains

For production-like testing locally, set `DOMAIN=localhost.tiangolo.com` in `.env`:

- `api.localhost.tiangolo.com` → Backend
- `dashboard.localhost.tiangolo.com` → Frontend
- `localhost.tiangolo.com:8080` → Adminer
- `localhost.tiangolo.com:8090` → Traefik UI

## Git Commits

When creating git commits:
- **Commit messages must be in English**
- **DO NOT include** `Co-Authored-By: Claude` or any AI attribution in commit messages
- Use conventional commit format: `type(scope): description`
- Types: feat, fix, refactor, docs, test, chore, style, perf
