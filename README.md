# URL Shortener

A full-stack URL shortener built with **FastAPI**, **PostgreSQL**, **Redis**, and **Next.js**, deployed on **Render** and **Vercel**.

## Live Demo

- **Frontend (Vercel):** https://url-shortener-chi-neon.vercel.app/
- **Backend API (Render):** https://url-shortener-tnv2.onrender.com

> **Note:** The backend runs on Render's free tier, so the first request after idle may take ~30–50 seconds while the instance wakes up.

## Features

- **URL Shortening (`POST /shorten`)**: Validates URLs with Pydantic (`HttpUrl`), generates Base62 short codes with collision retries, and returns a shareable short link.
- **Fast Redirects (`GET /{code}`)**: Optional Redis caching (`300s` TTL) with PostgreSQL fallback, expiration checking (`expires_at`), and click logging.
- **Rate Limiting**: Redis sliding-window rate limiter on `POST /shorten` (`10` requests per `60` seconds per client IP) that degrades gracefully if Redis is unavailable.
- **Analytics**:
  - `GET /stats/{code}` — Daily click breakdown for a short code.
  - `GET /stats/top` — Top 10 most-clicked URLs leaderboard.
- **Next.js Frontend**: Shorten URLs, copy generated links, inspect daily click stats, and browse the Top 10 leaderboard at `/stats`.

## Tech Stack

- **Frontend:** Next.js 16, React 19, TypeScript, Tailwind CSS v4 (Vercel)
- **Backend:** FastAPI, Python 3.12, Pydantic, Psycopg 3 (Render)
- **Database & Cache:** PostgreSQL, Redis
- **CI/CD:** GitHub Actions (Ruff, Pytest with Postgres & Redis, GHCR Docker image build/push, and Render deploy on merge to `main`)

## API Endpoints

| Method | Path | Description |
| --- | --- | --- |
| `POST` | `/shorten` | Create a short URL (`{"url": "https://example.com"}`) |
| `GET` | `/{code}` | Redirect (`302`) to original URL and record a click |
| `GET` | `/stats/top` | Top 10 most-clicked URLs |
| `GET` | `/stats/{code}` | Daily click counts for a short code |
