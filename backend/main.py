"""Forex Trading Dashboard - FastAPI Backend."""
import json
import logging
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional

import pandas as pd
from fastapi import FastAPI, BackgroundTasks, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

DB_PATH = Path(__file__).parent / "forex.db"
DATA_DIR = Path(__file__).parent.parent / "data"

PAIRS = [
    "EURUSD", "EURGBP", "EURCHF", "EURJPY", "EURCAD", "EURNZD", "EURAUD",
    "GBPUSD", "GBPJPY", "GBPCHF", "GBPCAD", "GBPNZD", "GBPAUD",
    "USDJPY", "USDCAD",
    "AUDUSD", "AUDCAD", "AUDJPY", "AUDNZD", "AUDCHF",
    "NZDUSD", "NZDCAD", "NZDJPY", "NZDCHF",
    "CADCHF", "CADJPY", "CHFJPY",
]

CURRENCIES = ["USD", "EUR", "GBP", "JPY", "CHF", "CAD", "AUD", "NZD"]

COT_CODES = {
    "EUR": "099741",
    "GBP": "096742",
    "JPY": "097741",
    "CHF": "092741",
    "CAD": "090741",
    "AUD": "232741",
    "NZD": "112741",
    "USD": "098662",
}

app = FastAPI(title="Forex Dashboard API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA journal_mode=WAL")
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Initialize SQLite database tables."""
    conn = get_db()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS prices (
            pair TEXT,
            date TEXT,
            open REAL,
            high REAL,
            low REAL,
            close REAL,
            volume REAL,
            PRIMARY KEY (pair, date)
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS cot_data (
            currency TEXT,
            report_date TEXT,
            noncomm_long INTEGER,
            noncomm_short INTEGER,
            comm_long INTEGER,
            comm_short INTEGER,
            nonrept_long INTEGER,
            nonrept_short INTEGER,
            open_interest INTEGER,
            PRIMARY KEY (currency, report_date)
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS interest_rates (
            currency TEXT,
            date TEXT,
            rate REAL,
            PRIMARY KEY (currency, date)
        )
    """)
    conn.commit()
    conn.close()
    logger.info("Database initialized")


def check_data_freshness():
    """Check if data needs refreshing and trigger updates."""
    from etl.fetch_rates import fetch_rates_data, get_last_update as rates_last
    
    # Always load seed rates on startup if DB is empty
    rates_date = rates_last()
    if not rates_date:
        logger.info("Loading seed rate data...")
        try:
            fetch_rates_data()
        except Exception as e:
            logger.warning(f"Rate data load failed: {e}")


@app.on_event("startup")
async def startup_event():
    init_db()
    check_data_freshness()
    logger.info("Forex Dashboard API started")


# ── Scheduler Setup ──────────────────────────────────────────────────────────
try:
    from apscheduler.schedulers.asyncio import AsyncIOScheduler
    from apscheduler.triggers.cron import CronTrigger

    scheduler = AsyncIOScheduler(timezone="Europe/Zurich")

    async def scheduled_cot():
        from etl.fetch_cot import fetch_cot_data
        logger.info("Scheduled COT refresh starting...")
        fetch_cot_data()

    async def scheduled_prices_rates():
        from etl.fetch_prices import fetch_all_pairs
        from etl.fetch_rates import fetch_rates_data
        logger.info("Scheduled prices+rates refresh starting...")
        fetch_all_pairs()
        fetch_rates_data()

    scheduler.add_job(scheduled_cot, CronTrigger(day_of_week="fri", hour=22, minute=30))
    scheduler.add_job(scheduled_prices_rates, CronTrigger(day_of_week="sun", hour=18, minute=0))
    scheduler.start()
except Exception as e:
    logger.warning(f"Scheduler setup failed: {e}")


# ── Endpoints ─────────────────────────────────────────────────────────────────

@app.get("/api/pairs")
def get_pairs():
    return {"pairs": PAIRS, "count": len(PAIRS)}


@app.get("/api/seasonality")
def get_seasonality(
    pair: str = Query("EURUSD"),
    lookback: int = Query(10, ge=1, le=30),
):
    from core.seasonality import load_prices, calc_seasonality, calc_monthly_stats, find_patterns

    df = load_prices(pair)
    data_updated_at = None

    if df.empty:
        return {
            "pair": pair,
            "lookback": lookback,
            "seasonality": {"avg": [], "years": {}, "current_year": [], "trading_days": [], "num_years": 0},
            "monthly_stats": [],
            "patterns": {"windows": {}},
            "data_updated_at": None,
            "warning": "No price data available. Please refresh data.",
        }

    data_updated_at = str(df.index.max())
    seasonality = calc_seasonality(df, lookback=lookback)
    monthly_stats = calc_monthly_stats(df, lookback=lookback)
    patterns = find_patterns(df, lookback=lookback)

    return {
        "pair": pair,
        "lookback": lookback,
        "seasonality": seasonality,
        "monthly_stats": monthly_stats,
        "patterns": patterns,
        "data_updated_at": data_updated_at,
    }


@app.get("/api/seasonality/range")
def get_seasonality_range(
    pair: str = Query("EURUSD"),
    start: str = Query(...),
    end: str = Query(...),
):
    from core.seasonality import load_prices, calc_range_analysis

    df = load_prices(pair)
    if df.empty:
        return {"error": "No price data available"}

    result = calc_range_analysis(df, start, end)
    result["pair"] = pair
    result["data_updated_at"] = str(df.index.max())
    return result


@app.get("/api/cot/overview")
def get_cot_overview(lookback_weeks: int = Query(52)):
    from etl.fetch_cot import get_cot_for_currency
    from core.cot_metrics import calc_net_position, calc_cot_index, classify_position, calc_weekly_delta

    overview = []
    for currency in CURRENCIES:
        df = get_cot_for_currency(currency, limit=lookback_weeks + 10)
        if df.empty:
            overview.append({
                "currency": currency,
                "current_index": None,
                "classification": "No Data",
                "net_position": None,
                "weekly_delta": None,
                "last_date": None,
            })
            continue

        longs = pd.to_numeric(df["noncomm_long"], errors="coerce").fillna(0)
        shorts = pd.to_numeric(df["noncomm_short"], errors="coerce").fillna(0)
        net = calc_net_position(longs, shorts)
        cot_idx = calc_cot_index(net, lookback_weeks=lookback_weeks)
        delta = calc_weekly_delta(net)

        current_idx = float(cot_idx.iloc[-1]) if not cot_idx.empty else None
        classification = classify_position(current_idx) if current_idx is not None else "No Data"

        overview.append({
            "currency": currency,
            "current_index": round(current_idx, 2) if current_idx is not None else None,
            "classification": classification,
            "net_position": int(net.iloc[-1]) if not net.empty else None,
            "weekly_delta": int(delta.iloc[-1]) if not delta.empty and not pd.isna(delta.iloc[-1]) else None,
            "last_date": df["report_date"].max() if not df.empty else None,
        })

    return {
        "overview": overview,
        "data_updated_at": max((o["last_date"] for o in overview if o["last_date"]), default=None),
    }


@app.get("/api/cot/{currency}")
def get_cot_currency(currency: str, lookback_weeks: int = Query(52)):
    from etl.fetch_cot import get_cot_for_currency
    from core.cot_metrics import calc_net_position, calc_cot_index, classify_position, calc_weekly_delta

    currency = currency.upper()
    if currency not in CURRENCIES:
        raise HTTPException(status_code=404, detail=f"Currency {currency} not found")

    df = get_cot_for_currency(currency)

    if df.empty:
        return {
            "currency": currency,
            "data": [],
            "current_index": None,
            "current_classification": "No Data",
            "data_updated_at": None,
            "warning": "No COT data. Please refresh.",
        }

    df = df.copy()
    longs = pd.to_numeric(df["noncomm_long"], errors="coerce").fillna(0)
    shorts = pd.to_numeric(df["noncomm_short"], errors="coerce").fillna(0)

    net = calc_net_position(longs, shorts)
    cot_idx = calc_cot_index(net, lookback_weeks=lookback_weeks)
    delta = calc_weekly_delta(net)

    df["net_position"] = net.values
    df["cot_index"] = cot_idx.values
    df["weekly_delta"] = delta.values

    current_idx = float(cot_idx.iloc[-1]) if not cot_idx.empty else None
    classification = classify_position(current_idx) if current_idx is not None else "No Data"

    records = []
    for _, row in df.iterrows():
        records.append({
            "date": row["report_date"],
            "noncomm_long": int(row.get("noncomm_long", 0)),
            "noncomm_short": int(row.get("noncomm_short", 0)),
            "net_position": float(row["net_position"]),
            "cot_index": float(row["cot_index"]) if not pd.isna(row["cot_index"]) else None,
            "weekly_delta": float(row["weekly_delta"]) if not pd.isna(row["weekly_delta"]) else None,
            "open_interest": int(row.get("open_interest", 0)),
        })

    return {
        "currency": currency,
        "data": records,
        "current_index": current_idx,
        "current_classification": classification,
        "data_updated_at": df["report_date"].max() if not df.empty else None,
    }


@app.get("/api/rates")
def get_rates():
    """Get current rates + next meetings."""
    from etl.fetch_rates import get_current_rates

    current_rates = get_current_rates()

    # Load next meetings
    meetings_data = []
    meetings_file = DATA_DIR / "meetings_2026.json"
    if meetings_file.exists():
        with open(meetings_file) as f:
            meetings_json = json.load(f)
        today = datetime.now().strftime("%Y-%m-%d")
        meetings_data = sorted(
            [m for m in meetings_json.get("meetings", []) if m["date"] >= today],
            key=lambda x: x["date"],
        )

    # Build response per bank
    bank_info = {
        "USD": {"bank": "Federal Reserve", "short": "Fed"},
        "EUR": {"bank": "European Central Bank", "short": "ECB"},
        "GBP": {"bank": "Bank of England", "short": "BoE"},
        "JPY": {"bank": "Bank of Japan", "short": "BoJ"},
        "CHF": {"bank": "Swiss National Bank", "short": "SNB"},
        "CAD": {"bank": "Bank of Canada", "short": "BoC"},
        "AUD": {"bank": "Reserve Bank of Australia", "short": "RBA"},
        "NZD": {"bank": "Reserve Bank of New Zealand", "short": "RBNZ"},
    }

    rates_response = []
    for currency, info in bank_info.items():
        rate_data = current_rates.get(currency, {})
        next_meeting = next(
            (m for m in meetings_data if m["currency"] == currency),
            None,
        )
        rates_response.append({
            "currency": currency,
            "bank": info["bank"],
            "short_name": info["short"],
            "current_rate": rate_data.get("rate"),
            "last_date": rate_data.get("date"),
            "next_meeting": next_meeting,
        })

    return {
        "rates": rates_response,
        "upcoming_meetings": meetings_data[:8],
        "data_updated_at": max(
            (r["last_date"] for r in rates_response if r["last_date"]), default=None
        ),
    }


@app.get("/api/rates/matrix")
def get_rates_matrix():
    """Get rate differential matrix for all 27 pairs."""
    from etl.fetch_rates import get_current_rates

    current_rates = get_current_rates()
    rates_dict = {ccy: data["rate"] for ccy, data in current_rates.items()}

    matrix = {}
    for pair in PAIRS:
        if len(pair) == 6:
            base = pair[:3]
            quote = pair[3:]
            base_rate = rates_dict.get(base)
            quote_rate = rates_dict.get(quote)
            if base_rate is not None and quote_rate is not None:
                matrix[pair] = round(base_rate - quote_rate, 4)
            else:
                matrix[pair] = None

    return {
        "matrix": matrix,
        "rates": rates_dict,
        "data_updated_at": max(
            (data["date"] for data in current_rates.values() if data.get("date")),
            default=None,
        ),
    }


@app.get("/api/rates/history/{currency}")
def get_rate_history(currency: str):
    from etl.fetch_rates import get_rate_history

    currency = currency.upper()
    if currency not in CURRENCIES:
        raise HTTPException(status_code=404, detail=f"Currency {currency} not found")

    history = get_rate_history(currency)
    return {"currency": currency, "history": history, "count": len(history)}


@app.get("/api/status")
def get_status():
    """Get data freshness per module."""
    from etl.fetch_prices import get_last_update as prices_last, get_pair_count
    from etl.fetch_cot import get_last_update as cot_last
    from etl.fetch_rates import get_last_update as rates_last

    now = datetime.now().isoformat()

    prices_date = prices_last()
    cot_date = cot_last()
    rates_date = rates_last()

    def freshness_status(last_date, max_days):
        if not last_date:
            return "no_data"
        delta = (datetime.now() - datetime.fromisoformat(last_date.replace("T", " ").split("T")[0])).days
        return "ok" if delta <= max_days else "stale"

    return {
        "checked_at": now,
        "prices": {
            "last_update": prices_date,
            "pair_count": get_pair_count(),
            "status": freshness_status(prices_date, 3) if prices_date else "no_data",
        },
        "cot": {
            "last_update": cot_date,
            "status": freshness_status(cot_date, 10) if cot_date else "no_data",
        },
        "rates": {
            "last_update": rates_date,
            "status": "ok" if rates_date else "no_data",
        },
    }


@app.post("/api/refresh")
async def manual_refresh(
    module: str = Query("all"),
    background_tasks: BackgroundTasks = None,
):
    """Trigger manual data refresh."""

    def do_refresh(mod):
        if mod in ("all", "prices"):
            try:
                from etl.fetch_prices import fetch_all_pairs
                fetch_all_pairs()
            except Exception as e:
                logger.warning(f"Price refresh failed: {e}")
        if mod in ("all", "cot"):
            try:
                from etl.fetch_cot import fetch_cot_data
                fetch_cot_data()
            except Exception as e:
                logger.warning(f"COT refresh failed: {e}")
        if mod in ("all", "rates"):
            try:
                from etl.fetch_rates import fetch_rates_data
                fetch_rates_data()
            except Exception as e:
                logger.warning(f"Rates refresh failed: {e}")

    if background_tasks:
        background_tasks.add_task(do_refresh, module)
        return {"status": "started", "module": module}
    else:
        do_refresh(module)
        return {"status": "complete", "module": module}
