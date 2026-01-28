# FastAPI Boto3

Full-stack application with FastAPI backend, React frontend, and S3-compatible object storage.

## Technology Stack

**Backend:**
- FastAPI - Web framework
- SQLModel - ORM (Pydantic + SQLAlchemy)
- PostgreSQL - Database
- JWT - Authentication
- Alembic - Database migrations
- boto3 - S3-compatible storage (Cloudflare R2)
- Pillow - Image processing (WebP conversion)
- Pytest - Testing

**Frontend:**
- React + TypeScript
- Vite - Build tool
- TanStack Router - File-based routing
- TanStack Query - Server state management
- Tailwind CSS + shadcn/ui - UI components
- Playwright - E2E testing

**DevOps:**
- Docker Compose - Development and production
- Traefik - Reverse proxy

## Quick Start

```bash
# Start all services with hot reload
docker compose watch
```

Services available at:
- Frontend:  http://localhost:5173
- Backend:   http://localhost:8000
- API Docs:  http://localhost:8000/docs
- Adminer:   http://localhost:8080

## Development

### Backend

```bash
cd backend

# Install dependencies
uv sync

# Activate virtual environment
source .venv/bin/activate

# Run development server (with hot reload)
fastapi dev app/main.py

# Run tests
bash scripts/test.sh
uv run pytest
uv run pytest -x              # Stop on first failure
uv run coverage report        # View coverage report

# Code quality
uv run ruff check             # Lint
uv run ruff format            # Format
uv run mypy                   # Type check
```

### Frontend

```bash
cd frontend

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

### Docker Compose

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

# Run E2E tests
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

## Project Structure

```
fastapi-boto3/
├── backend/
│   ├── app/
│   │   ├── alembic/           # Database migrations
│   │   ├── api/               # API routes and dependencies
│   │   │   └── routes/        # media, storage, users, items, etc.
│   │   ├── core/              # Config, database, security
│   │   ├── services/          # Business logic (images, s3)
│   │   ├── models.py          # SQLModel models
│   │   ├── crud.py            # CRUD operations
│   │   └── main.py            # FastAPI entry point
│   ├── tests/                 # Backend tests
│   └── scripts/               # Utility scripts
├── frontend/
│   ├── src/
│   │   ├── client/            # Auto-generated API client
│   │   ├── components/        # React components
│   │   ├── routes/            # File-based routes (media, items, etc.)
│   │   └── hooks/             # Custom React hooks
│   └── tests/                 # E2E tests (Playwright)
├── compose.yml                # Production Docker Compose
├── compose.override.yml       # Development overrides
└── .env                       # Environment variables
```

## Features

- **Authentication**: JWT-based user authentication with role-based access control
- **Media Management**: Image upload with automatic WebP conversion and thumbnail generation
- **Object Storage**: S3-compatible storage using boto3 (Cloudflare R2 supported)
- **Storage Quotas**: Per-user and global storage usage tracking
- **Presigned URLs**: Secure direct-to-S3 uploads and downloads

## Configuration

Update `.env` file before deployment. Change at minimum:

```bash
# Generate secret keys
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

Required changes:
- `SECRET_KEY` - JWT signing key
- `FIRST_SUPERUSER_PASSWORD` - Admin password
- `POSTGRES_PASSWORD` - Database password

S3 Storage (optional - for media uploads):
- `S3_BUCKET_NAME` - S3 bucket name
- `S3_ENDPOINT_URL` - S3 endpoint (e.g., Cloudflare R2)
- `S3_ACCESS_KEY_ID` - S3 access key
- `S3_SECRET_ACCESS_KEY` - S3 secret key

## Key Patterns

- **UUID Primary Keys**: All models use UUID instead of integers
- **Timezone-Aware Datetimes**: All timestamps in UTC
- **Repository Pattern**: CRUD functions in `crud.py` separate from routes
- **Annotated Dependencies**: FastAPI dependencies use `Annotated` type aliases (e.g., `SessionDep`, `CurrentUser`)
- **OpenAPI-Driven**: Frontend client auto-generated from backend schema

## Code Quality

- **Backend**: Ruff (lint/format), MyPy (type check), prek (pre-commit hooks)
- **Frontend**: Biome (lint/format)
- **Coverage**: 90% minimum requirement

## Documentation

- **Backend**: [backend/README.md](./backend/README.md)
- **Frontend**: [frontend/README.md](./frontend/README.md)
- **Development**: [development.md](./development.md)
- **Deployment**: [deployment.md](./deployment.md)

## License

MIT
