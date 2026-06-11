"""Fetch forex price data via yfinance and store in SQLite."""

import sqlite3
import os
import logging
from pathlib import Path
from datetime import datetime, timezone

import pandas as pd

try:
    import yfinance as yf
    YFINANCE_AVAILABLE = True
except ImportError:
    YFINANCE_AVAILABLE = False

logger = logging.getLogger(__name__)

DB_PATH = os.environ.get("DB_PATH", str(Path(__file__).parent.parent / "forex.db"))

PAIRS = [
    "EURUSD", "EURGBP", "EURCHF", "EURJPY", "EURCAD", "EURNZD", "EURAUD",
    "GBPUSD", "GBPJPY", "GBPCHF", "GBPCAD", "GBPNZD", "GBPAUD",
    "USDJPY", "USDCAD",
    "AUDUSD", "AUDCAD", "AUDJPY", "AUDNZD", "AUDCHF",
    "NZDUSD", "NZDCAD", "NZDJPY", "NZDCHF",
    "CADCHF", "CADJPY", "CHFJPY",
]


def get_db_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA journal_mode=WAL")
    return conn


def init_db():
    conn = get_db_connection()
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
        CREATE TABLE IF NOT EXISTS etl_log (
            module TEXT PRIMARY KEY,
            last_updated TEXT
        )
    """)
    conn.commit()
    conn.close()


def _upsert_df(conn: sqlite3.Connection, pair: str, df: pd.DataFrame):
    """Upsert a DataFrame of OHLCV data into the prices table."""
    if df.empty:
        return 0

    rows = []
    for date, row in df.iterrows():
        date_str = str(date)[:10]
        rows.append((
            pair, date_str,
            float(row.get("Open", row.get("open", 0)) or 0),
            float(row.get("High", row.get("high", 0)) or 0),
            float(row.get("Low", row.get("low", 0)) or 0),
            float(row.get("Close", row.get("close", 0)) or 0),
            float(row.get("Volume", row.get("volume", 0)) or 0),
        ))

    conn.executemany(
        "INSERT OR REPLACE INTO prices(pair, date, open, high, low, close, volume) VALUES(?,?,?,?,?,?,?)",
        rows,
    )
    conn.commit()
    return len(rows)


def fetch_pair(pair: str) -> int:
    """Fetch max history for a single pair. Returns number of rows inserted."""
    if not YFINANCE_AVAILABLE:
        logger.warning("yfinance not available")
        return 0

    ticker = pair + "=X"
    try:
        ticker_obj = yf.Ticker(ticker)
        df = ticker_obj.history(period="max")
        if df.empty:
            logger.warning(f"No data returned for {pair}")
            return 0

        conn = get_db_connection()
        n = _upsert_df(conn, pair, df)
        conn.close()
        logger.info(f"Fetched {n} rows for {pair}")
        return n
    except Exception as e:
        logger.error(f"Error fetching {pair}: {e}")
        return 0


def fetch_all_pairs():
    """Fetch all 27 pairs and update the ETL log."""
    init_db()
    total = 0
    for pair in PAIRS:
        n = fetch_pair(pair)
        total += n
        logger.info(f"{pair}: {n} rows")

    # Update ETL log
    conn = get_db_connection()
    conn.execute(
        "INSERT OR REPLACE INTO etl_log(module, last_updated) VALUES(?, ?)",
        ("prices", datetime.now(timezone.utc).isoformat()),
    )
    conn.commit()
    conn.close()
    logger.info(f"fetch_all_pairs complete: {total} total rows")
    return total


def get_last_updated() -> str | None:
    """Return ISO timestamp of last prices update."""
    try:
        conn = get_db_connection()
        row = conn.execute("SELECT last_updated FROM etl_log WHERE module='prices'").fetchone()
        conn.close()
        return row[0] if row else None
    except Exception:
        return None


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    fetch_all_pairs()
