# Stock Anomaly Detector

Fetches daily close prices for a curated list of US tickers from Yahoo Finance,
stores them in DynamoDB, compares each ticker against its prior close, and flags
**anomalies** — any move of **±8% or more**. A web grid lists each anomaly with
ticker, company name, today's close, yesterday's close, and the percent change.

## Stack

- **Backend**: FastAPI (Python 3.12), `httpx` (Yahoo v8 chart API), `boto3`
  (DynamoDB), APScheduler (daily post-close job), pydantic-settings.
- **Frontend**: Next.js (App Router, TS), Tailwind, TanStack Query + TanStack Table.
- **Storage**: DynamoDB (local: DynamoDB Local; table `stock_prices`, PK `symbol`, SK `date`).
- **Local run**: Docker Compose (`dynamodb` + `api` + `web`).

## Run

```sh
docker compose up --build
```

- UI: <http://localhost:3000>
- API: <http://localhost:8000> (`/health`, `/refresh`, `/anomalies`, `/prices/{symbol}`)
- DynamoDB Local: `localhost:8001`

Click **Refresh** in the UI (or `POST /refresh`) to fetch the latest closes. The
grid shows tickers that moved ±8% vs. the prior close. A scheduled refresh also
runs 16:30 America/New_York, Mon–Fri.

## API

| Method | Path | Purpose |
|---|---|---|
| GET | `/health` | liveness |
| POST | `/refresh` | fetch watchlist, persist, return `RefreshResult` (counts + anomalies) |
| GET | `/anomalies` | anomalies recomputed from the two latest stored closes per ticker |
| GET | `/prices/{symbol}` | recent stored points for a symbol |

## Config (env)

| Var | Default | Notes |
|---|---|---|
| `WATCHLIST` | 30 large caps | comma-separated tickers |
| `ANOMALY_PCT` | `8.0` | absolute % threshold (±) |
| `DYNAMODB_ENDPOINT` | — | set for DynamoDB Local; unset → real AWS |
| `DYNAMODB_TABLE` | `stock_prices` | |
| `ENABLE_SCHEDULER` | `true` | daily cron toggle |
| `SCHEDULE_HOUR`/`SCHEDULE_MINUTE`/`SCHEDULE_TIMEZONE` | `16`/`30`/`America/New_York` | post-close run |
| `CORS_ORIGINS` | `http://localhost:3000` | |
| `NEXT_PUBLIC_API_URL` | `http://localhost:8000` | frontend → API base |

## Tests

```sh
cd backend
# Run in the 3.12 runtime (matches Docker; local 3.9/3.14 lack pinned wheels):
docker run --rm -v "$PWD":/app -w /app python:3.12-slim \
  sh -c "pip install -q -r requirements-dev.txt && python -m pytest -q"
```

Covers: anomaly math incl. ±8% boundary, DynamoDB persistence (moto), and the
`/refresh` → `/anomalies` flow (Yahoo mocked).

## Design notes

- **Yahoo access**: uses the public `v8/finance/chart` endpoint directly via
  `httpx` rather than `yfinance.download()`. The latter relies on a crumb/cookie
  handshake that fails (empty-body `JSONDecodeError`) in proxied/containerized
  environments; the chart endpoint needs no crumb and returns OHLC in one call.
- **Two-day compare**: a 5-day range yields the last two *trading* days, so
  weekends/holidays need no special-casing.
- **Durable anomalies**: each refresh persists *both* the prior and today close,
  so `/anomalies` recomputes from storage and survives restarts.
- **Resilience**: per-symbol fetch isolation (one bad ticker doesn't fail the
  run); `RefreshResult` reports `skipped` (<2 days) and `failed`.
- **Idempotent writes**: same `symbol`+`date` overwrites; intra-batch keys deduped.

## Corporate TLS (Zscaler)

Container egress to Yahoo / npm / PyPI behind a TLS-intercepting proxy needs the
corporate root CA. Drop it into `backend/certs/` and `frontend/certs/` (any
`*.pem`/`*.crt`); the Dockerfiles trust it. On a normal network the dirs can be
empty (the COPY is a no-op). `certs/` is gitignored.

## Out of scope (future)

- AuthN/users, intraday/streaming data.
- AWS deploy (Terraform/Fargate) — local-first for now.
