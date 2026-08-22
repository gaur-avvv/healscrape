# HealScrape — Self-Healing Web Scraper

**Into the Scrape-Verse** — WeMakeDevs Hackathon 2026

A live demo showing autonomous recovery when a product page DOM breaks. Scraper produces structured JSON, quality is monitored, drift is detected, and the system heals itself — all with an explainable repair timeline.

---

## Overview

HealScrape is a self-healing web scraping platform. When a target site changes its DOM (class renames, tag swaps, attribute changes), the extraction engine detects the drift, generates repair candidates, validates them in shadow mode, and promotes the best one — all without human intervention.

### Key Features

- **Tiered extraction** — API → JSON-LD → SPA state → CSS/XPath → Semantic (cheapest reliable strategy first)
- **Quality firewall** — Pydantic schema validation + quality scoring (0..1) before any data is promoted
- **Autonomous healing** — Drift detection → candidate generation → shadow validation → promotion
- **Explainable repairs** — Timeline shows *why* a strategy failed, *what* was tried, and *how* it was fixed
- **Chaos benchmark** — Injects 50-100 DOM mutations, targets >90% recovery rate
- **Resilience layer** — Exponential backoff, adaptive rate limiter, circuit breaker (NORMAL → OPEN → HALF_OPEN)

---

## Architecture

```
┌──────────────┐     ┌──────────────┐     ┌──────────────────┐
│  React Dash  │────▶│  FastAPI     │────▶│  PostgreSQL      │
│  (Vite)      │     │  (Python)    │     │  + Redis         │
└──────────────┘     └──────┬───────┘     └──────────────────┘
                            │
              ┌─────────────┼─────────────┐
              ▼             ▼             ▼
     ┌────────────┐ ┌────────────┐ ┌──────────┐
     │ Collection │ │ Extraction │ │ Quality  │
     │ Gateway    │ │ Engine     │ │ Firewall │
     │ (Bright    │ │ (6-tier    │ │ (Schema  │
     │  Data)     │ │  router)   │ │  + score)│
     └────────────┘ └─────┬──────┘ └──────────┘
                          │
              ┌───────────┼───────────┐
              ▼           ▼           ▼
     ┌────────────┐ ┌──────────┐ ┌──────────┐
     │ Self-Heal  │ │ Intel    │ │ Resil.   │
     │ (detect →  │ │ (finger- │ │ (retry → │
     │  candidate │ │  print + │ │  rate →  │
     │  → shadow  │ │  drift)  │ │  circuit)│
     │  → promote)│ │          │ │          │
     └────────────┘ └──────────┘ └──────────┘
```

---

## Project Structure

```
healscrape/
├── app/
│   ├── main.py                  # FastAPI app + lifespan
│   ├── config.py                # Pydantic settings
│   ├── api/
│   │   └── __init__.py          # REST endpoints
│   ├── core/
│   │   ├── collection/
│   │   │   ├── brightdata.py    # Bright Data Scraper Studio client
│   │   │   └── transport.py     # HTTP transport + status classification
│   │   ├── extraction/
│   │   │   ├── base.py          # BaseExtractor + ExtractionResult
│   │   │   ├── router.py        # Tiered strategy router
│   │   │   ├── api.py           # API/GraphQL endpoint extraction
│   │   │   ├── jsonld.py        # JSON-LD structured data
│   │   │   ├── spa_state.py     # SPA window.__STATE__ extraction
│   │   │   ├── css.py           # CSS selector extraction
│   │   │   ├── xpath.py         # XPath extraction
│   │   │   └── semantic.py      # Semantic regex extraction
│   │   ├── quality/
│   │   │   ├── contracts.py     # Pydantic entity schemas
│   │   │   ├── schema.py        # Field-level validation
│   │   │   └── scoring.py       # Quality score (0..1)
│   │   ├── healing/
│   │   │   ├── detector.py      # Failure classification
│   │   │   ├── candidates.py    # Repair candidate generation
│   │   │   ├── ranker.py        # Candidate ranking
│   │   │   ├── shadow.py        # Shadow validation (old vs new)
│   │   │   ├── rollback.py      # Strategy versioning + rollback
│   │   │   └── llm.py           # LLM reasoning on small DOM regions
│   │   ├── intelligence/
│   │   │   ├── fingerprints.py  # DOM fingerprinting
│   │   │   └── drift.py         # Drift calculation
│   │   └── resilience/
│   │       ├── retry.py         # Exponential backoff + jitter
│   │       ├── rate_limit.py    # Adaptive rate limiter
│   │       └── circuit_breaker.py # NORMAL → OPEN → HALF_OPEN
│   ├── database/
│   │   ├── __init__.py          # Async engine + session
│   │   └── models/
│   │       └── __init__.py      # SQLAlchemy models
│   └── workers/
│       └── scheduler.py         # Periodic scrape jobs
├── frontend/
│   ├── src/
│   │   ├── App.jsx              # Main app with sidebar nav
│   │   ├── pages/
│   │   │   ├── Dashboard.jsx    # Health + metrics + strategy graph
│   │   │   ├── Repairs.jsx      # Repair timeline
│   │   │   └── Benchmark.jsx    # Chaos benchmark UI
│   │   ├── main.jsx
│   │   └── index.css            # Dark theme styles
│   ├── package.json
│   ├── vite.config.js
│   └── Dockerfile
├── demo/
│   ├── run_demo.py              # Full demo narrative
│   └── chaos_benchmark.py       # Chaos mutation testing
├── tests/
│   └── test_core.py             # Unit tests
├── docker-compose.yml           # Full stack orchestration
├── Dockerfile                   # API service
├── Dockerfile.worker            # Scraper worker
├── pyproject.toml               # Python project config
└── .env.example                 # Environment template
```

---

## Quick Start

### Prerequisites

- Docker + Docker Compose
- Python 3.11+ (for local dev)
- Node.js 20+ (for frontend dev)
- Bright Data API key (optional, falls back to direct HTTP)

### Run with Docker Compose

```bash
cd healscrape
cp .env.example .env
# Edit .env to add your Bright Data API key (optional)
docker compose up --build
```

Services:
- **API**: http://localhost:8000
- **Frontend**: http://localhost:5173
- **PostgreSQL**: localhost:5432
- **Redis**: localhost:6379

### Run Locally (without Docker)

```bash
# Backend
cd healscrape
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
# Start PostgreSQL and Redis locally, then:
uvicorn app.main:app --reload --port 8000

# Frontend
cd frontend
npm install
npm run dev
```

### Run the Demo

```bash
cd healscrape
python demo/run_demo.py
```

This runs the full narrative:
1. Healthy scrape — extracts product data
2. Injects DOM mutation (class rename)
3. Detects drift and classifies the failure
4. Generates and ranks repair candidates
5. Shadow-validates the best candidate
6. Promotes the healed strategy

### Run Chaos Benchmark

```bash
python demo/chaos_benchmark.py
```

Injects 20+ DOM mutations and measures the recovery rate. Target: >90%.

---

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/health` | Health check |
| GET | `/api/health` | API health check |
| GET | `/api/sites` | List all sites |
| GET | `/api/sites/{id}/strategies` | Get strategies for a site |
| GET | `/api/sites/{id}/repairs` | Get repair events |
| GET | `/api/sites/{id}/snapshots` | Get snapshots |
| POST | `/api/sites/{id}/scrape` | Trigger a scrape job |
| POST | `/api/sites/{id}/mutate` | Inject a DOM mutation |
| GET | `/api/benchmark` | Get benchmark results |

---

## Configuration

All configuration is via environment variables (`.env` file):

| Variable | Default | Description |
|----------|---------|-------------|
| `DATABASE_URL` | `postgresql+asyncpg://healscrape:healscrape@localhost:5432/healscrape` | Async PostgreSQL URL |
| `REDIS_URL` | `redis://localhost:6379` | Redis URL |
| `BRIGHT_DATA_API_KEY` | (empty) | Bright Data API key |
| `BRIGHT_DATA_ZONE` | (empty) | Bright Data zone |
| `OPENAI_API_KEY` | (empty) | OpenAI API key for LLM healing |
| `OPENAI_MODEL` | `gpt-4o-mini` | Model for LLM reasoning |
| `DEMO_TARGET_URL` | `https://books.toscrape.com/catalogue/page-1.html` | Demo target URL |
| `DEMO_SITE_NAME` | `books-toscrape-demo` | Demo site identifier |
| `LOG_LEVEL` | `INFO` | Logging level |
| `SNAPSHOTS_DIR` | `./snapshots` | Snapshot storage directory |

---

## Extraction Strategy Router

The router tries strategies in order of cost/reliability:

| Priority | Strategy | Cost | Confidence |
|----------|----------|------|------------|
| 1 | API / GraphQL | Free | 0.90 |
| 2 | JSON-LD | Free | 0.95 |
| 3 | SPA State | Free | 0.75 |
| 4 | CSS Selector | Free | 0.85 |
| 5 | XPath | Free | 0.80 |
| 6 | Semantic Regex | Free | 0.60 |

On failure, the router skips to the next strategy. The cost hierarchy ensures LLM is only called as a last resort with small DOM regions.

---

## Self-Healing Pipeline

```
Detection → Classification → Candidates → Ranking → Shadow Validation → Promotion
```

1. **Detector** — Classifies failures: `element_missing`, `wrong_value`, `type_mismatch`, `empty_result`, `schema_violation`, `quality_drop`
2. **Candidate Generator** — Generates fallback strategies based on the failed strategy type
3. **Ranker** — Scores candidates using historical performance data
4. **Shadow Validator** — Runs old vs new strategy side-by-side, only promotes if quality improves
5. **Rollback** — Maintains version history; can roll back to any previous strategy

---

## Quality Firewall

Every extraction is validated against a Pydantic schema. The quality score combines:
- **Validity** (60% weight) — Does each field pass type/range/pattern validation?
- **Completeness** (40% weight) — What fraction of expected fields are present?

Extraction is rejected if `score < 0.6`.

---

## Circuit Breaker States

```
NORMAL ──(3 failures)──▶ OPEN ──(recovery timeout)──▶ HALF_OPEN ──(2 successes)──▶ NORMAL
                          ▲                                        │
                          └────────────(failure)───────────────────┘
```

- **NORMAL**: Requests flow normally; failures are counted
- **OPEN**: All requests are rejected immediately for `recovery_timeout` seconds
- **HALF_OPEN**: Limited traffic allowed; success resets to NORMAL, failure returns to OPEN

---

## Resilience Layer

- **Retry** — Exponential backoff with jitter: `delay = min(base * 2^attempt, max_delay) + random(0, delay*0.5)`
- **Rate Limiter** — Token bucket with adaptive rate: increases on success (×1.1), decreases on failure (×0.5)
- **Circuit Breaker** — Prevents cascading failures (see above)

---

## Database Models

| Model | Description |
|-------|-------------|
| `Site` | Target site configuration |
| `Field` | Extraction field definitions per site |
| `Strategy` | Active extraction strategy with success/failure counts |
| `StrategyVersion` | Immutable version history for rollback |
| `RepairEvent` | Log of every healing event with before/after quality |
| `Snapshot` | Raw HTML + extracted data + fingerprint |

---

## Testing

```bash
# Run unit tests
pytest tests/ -v

# Run with coverage
pytest tests/ --cov=app --cov-report=term-missing

# Run chaos benchmark
python demo/chaos_benchmark.py
```

---

## What We Do NOT Build

- Custom proxy network
- CAPTCHA solver
- Tor integration
- Custom TLS/fingerprint engine
- Kubernetes / Spark

---

## Tech Stack

- **Backend**: Python 3.11, FastAPI, SQLAlchemy, asyncpg, Redis, BeautifulSoup, lxml
- **Frontend**: React 18, Vite, Recharts
- **Infrastructure**: Docker Compose, PostgreSQL 16, Redis 7
- **AI**: OpenAI GPT-4o-mini (optional, for DOM region reasoning)

---

## License

MIT
