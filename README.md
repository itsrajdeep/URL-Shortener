# URL Shortener

A full-stack URL shortener built with **FastAPI**, **PostgreSQL**, **Redis**, and **Next.js**.

## Features

- **URL Shortening (`POST /shorten`)**: Validates URLs with Pydantic (`HttpUrl`) and generates Base62 short codes with collision retries.
- **Fast Redirects (`GET /{code}`)**: Uses an optional Redis cache (`300s` TTL) with PostgreSQL fallback, expiration checking (`expires_at`), and click logging.
- **Rate Limiting**: Redis sliding-window rate limiter on `POST /shorten` (`10` requests per `60` seconds per client IP).
- **Analytics**:
  - `GET /stats/top` — Top 10 most-clicked URLs.
  - `GET /stats/{code}` — Daily click counts for a short code.
- **Next.js Frontend**: Shorten URLs, copy generated links, and inspect daily click statistics at `/stats`.
- **Docker & CI**: Multi-service Docker Compose stack (`postgres`, `redis`, `migrate`, `api`) and GitHub Actions CI (`ruff`, `pytest`, Docker image build).

## Project Structure

```text
.
├── .github/workflows/ci.yml      # GitHub Actions CI (Ruff, pytest, Docker build)
├── Backend/
│   ├── main.py                   # FastAPI app, rate limiter, Redis cache, routes
│   ├── schema.sql                # PostgreSQL schema (urls, clicks, index)
│   ├── dockerfile                # Backend container image
│   ├── docker-compose.yml        # Postgres, Redis, schema migration, API stack
│   ├── requirements.txt          # Python dependencies
│   ├── locustfile.py             # Locust load test for redirects
│   ├── scripts/seed_data.py      # Bulk seed script (100k URLs, 1M clicks)
│   └── tests/                    # Pytest unit and integration tests
└── frontend/
    ├── app/page.tsx              # Home page (URL shortener UI)
    ├── app/stats/page.tsx        # Analytics page (/stats)
    └── package.json              # Next.js 16 + React 19 + Tailwind CSS v4
```

## Quick Start

### 1. Run Backend with Docker Compose

From the repository root:

```bash
docker compose -f Backend/docker-compose.yml up --build -d
```

This starts PostgreSQL, Redis, runs `Backend/schema.sql`, and exposes the FastAPI server at `http://localhost:8000`.

### 2. Run Backend Locally (without Docker)

Ensure PostgreSQL (`urlshortener` database with `Backend/schema.sql` applied) and Redis are running, then:

```bash
cd Backend
python -m venv venv
# Windows: venv\Scripts\activate
# macOS/Linux: source venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

### 3. Run Frontend

```bash
cd frontend
npm install
```

Create `frontend/.env.local`:

```env
NEXT_PUBLIC_API_URL=http://127.0.0.1:8000
```

Start the dev server:

```bash
npm run dev
```

Open `http://localhost:3000`.

## Environment Variables

| Variable | Default | Description |
| --- | --- | --- |
| `DB_HOST` | `localhost` | PostgreSQL host (`postgres` in Docker Compose) |
| `DB_PORT` | `5432` | PostgreSQL port |
| `DB_NAME` | `urlshortener` | PostgreSQL database name |
| `DB_USER` | `postgres` | PostgreSQL username |
| `DB_PASSWORD` | `postgres` | PostgreSQL password |
| `REDIS_HOST` | `localhost` | Redis host (`redis` in Docker Compose) |
| `REDIS_PORT` | `6379` | Redis port |
| `URL_CACHE_ENABLED` | `true` | Enable/disable Redis redirect caching |
| `BASE_URL` | Request origin | Optional public base URL returned by `POST /shorten` |
| `DATABASE_URL` | `postgresql://postgres:postgres@localhost:5432/urlshortener` | Connection string used by `Backend/scripts/seed_data.py` |
| `NEXT_PUBLIC_API_URL` | — | Backend base URL used by the Next.js frontend |

## API Endpoints

| Method | Path | Description |
| --- | --- | --- |
| `POST` | `/shorten` | Create a short URL (`{"url": "https://example.com"}`) |
| `GET` | `/{code}` | Redirect (`302`) to original URL and record a click |
| `GET` | `/stats/top` | Top 10 most-clicked URLs |
| `GET` | `/stats/{code}` | Daily click counts for a short code |

## Testing, Linting & Load Testing

### Backend (`Backend/`)

```bash
ruff check .
pytest
```

### Frontend (`frontend/`)

```bash
npm run lint
npx tsc --noEmit
npm run build
```

### Seeding & Locust Load Tests (`Backend/`)

```bash
python scripts/seed_data.py
locust -f locustfile.py --host http://localhost:8000
```
