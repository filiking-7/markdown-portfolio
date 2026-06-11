# Forex Trading Dashboard

A comprehensive local Forex Trading Dashboard with real-time data from CFTC (COT), yfinance (prices), and central bank rate feeds.

## Features

- **Seasonality Analysis** — Historical seasonal curves for 27 forex pairs with monthly stats and pattern finder
- **COT Analysis** — CFTC Commitment of Traders data for 8 major currencies with COT Index and classification
- **Interest Rates** — Central bank rate history and differential matrix for all 8 major banks
- **Overview Dashboard** — Extreme COT readings, upcoming rate decisions, and data status

## Architecture

```
backend/          FastAPI + SQLite backend
├── main.py       API routes and scheduler
├── core/         Business logic (seasonality, COT metrics)
├── etl/          Data fetchers (prices, COT, rates)
└── tests/        pytest test suite

frontend/         React + TypeScript frontend
├── src/
│   ├── pages/    Overview, Seasonality, COT, Rates
│   ├── components/ Sidebar, StatusBar, RefreshButton
│   └── api/      API client
└── ...

data/
├── rates_seed.json    Central bank rate history (2015-2026)
└── meetings_2026.json 2026 meeting schedule for all 8 banks
```

## Quick Start

```bash
./start.sh
```

This will:
1. Install Python dependencies
2. Start FastAPI backend on port 8000
3. Install npm packages
4. Start Vite dev server on port 5173

Dashboard: http://localhost:5173  
API docs: http://localhost:8000/docs

## Manual Installation

### Backend
```bash
cd backend
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

### Frontend
```bash
cd frontend
npm install
npm run dev
```

## Data Sources

| Module | Source | Schedule |
|--------|--------|----------|
| Forex Prices | yfinance (27 pairs) | Sunday 18:00 CET |
| COT Data | CFTC Socrata API | Friday 22:30 CET |
| Interest Rates | BIS SDMX / Seed file | Sunday 18:00 CET |

### Manual Data Refresh

Via API:
```bash
curl -X POST "http://localhost:8000/api/refresh?module=all"
curl -X POST "http://localhost:8000/api/refresh?module=prices"
curl -X POST "http://localhost:8000/api/refresh?module=cot"
curl -X POST "http://localhost:8000/api/refresh?module=rates"
```

Via UI: Click the Refresh button on any page or the status bar.

## Maintaining Seed Data

If the BIS API is unavailable, rates fall back to `data/rates_seed.json`.

To update rates after a central bank decision, add an entry to the appropriate currency array:
```json
{
  "USD": [
    ...,
    {"date": "2026-01-01", "rate": 4.50}
  ]
}
```

To add 2027 meeting dates, update `data/meetings_2026.json` with entries following the same format.

## Running Tests

```bash
cd /path/to/project
python -m pytest backend/tests/ -v
```

## Data Notes

- SQLite database is created at `backend/forex.db` on first startup
- All data uses WAL mode for concurrent access safety
- ETL functions are idempotent (INSERT OR REPLACE)
- On fetch errors, existing data is preserved and a warning is shown
- No empty states — seed data ensures rates are always available
