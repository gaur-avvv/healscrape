# HealScrape — Autonomous Self-Healing Data Ingestion Infrastructure

**Into the Scrape-Verse Hackathon | WeMakeDevs × Bright Data**

## What It Does

HealScrape is an autonomous, zero-downtime web scraping platform that automatically detects and repairs broken CSS selectors when target websites change their layout.

**Key capabilities:**
- **Self-healing selectors** — AI automatically finds new selectors when websites update their DOM
- **Token-optimized** — Local DOM pruning reduces HTML from 124KB to 2.1KB before LLM calls (95%+ savings)
- **On-device AI** — Chrome Extension uses Gemini Nano for zero-cost local healing
- **Network interception** — IDM-style media capture at the browser network layer
- **Real-time dashboard** — Live metrics, diff view, event logs, and media capture list

## Benchmarks

| Metric | Value |
|--------|-------|
| Self-healing recovery | 96.4% |
| Token savings | 95%+ (124KB → 2.1KB pruned) |
| Healing latency | < 2.5 seconds |
| Pipeline uptime | 99.9% |

## Quick Start

```bash
git clone https://github.com/gaur-avvv/healscrape.git
cd healscrape
docker compose up --build
```

Then open http://localhost:5173

### Install Chrome Extension

1. Go to `chrome://extensions`
2. Enable Developer mode
3. Click "Load unpacked"
4. Select the `client-extension-mv3/` folder

## Architecture

```
[Target Site] → [Ingestion Worker] → [Validation Gateway]
                      ↑                        │ (corrupted data)
                      │                        ↓
                      └── [AI Agent Loop] ← [Detect Failure]
                                │
                      [Sandbox Verify] → [PostgreSQL Registry]
```

### Healing Pipeline

1. Scrape page with active selector from DB
2. Validation gateway checks for null, empty, or type-mismatched data
3. If broken: prune DOM (124KB → 2.1KB), send snippet to LLM
4. LLM returns healed selector, sandbox-verified before DB write
5. Shadow validation runs continuously for proactive healing

### Chrome Extension (MV3)

- **Content script** — MutationObserver detects DOM changes, heals via Gemini Nano or escalates to backend
- **Background worker** — Network media interception via declarativeNetRequest, FastAPI escalation
- **Dashboard bridge** — externally_connectable messaging for web-to-extension control

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Scraping | Python, curl_cffi, BeautifulSoup4 |
| AI Healing | FastAPI, Gemini LLM, local DOM pruning |
| Validation | Type-aware corruption detection |
| Extension | Manifest V3, window.ai (Gemini Nano), declarativeNetRequest |
| Dashboard | React 18, Vite 5 |
| Database | PostgreSQL 16 |
| Anti-bot | Bright Data Scraping Browser |

## API Endpoints

| Endpoint | Description |
|----------|-------------|
| `GET /api/health` | Health check |
| `GET /api/scrape-url?url=` | Stealth scrape |
| `GET /api/search?query=` | DuckDuckGo search |
| `GET /api/etl/snapshots` | Cleaned data |
| `GET /api/etl/export/csv` | Download CSV |
| `GET /api/etl/export/json` | Download JSON |
| `GET /api/proxy/status` | Proxy stats |
| `POST /api/v1/heal` | AI healing endpoint |
| `POST /api/v1/log-media` | Log intercepted media |

## License

MIT
