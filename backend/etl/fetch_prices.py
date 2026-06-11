"""Fetch forex price data from yfinance and store in SQLite."""
import sqlite3
import logging
from pathlib import Path
from datetime import datetime, timedelta
import pandas as pd

logger = logging.getLogger(__name__)

DB_PATH = Path(__file__).parent.parent / "forex.db"

PAIRS = [
    "EURUSD", "EURGBP", "EURCHF", "EURJPY", "EURCAD", "EURNZD", "EURAUD",
    "GBPUSD", "GBPJPY", "GBPCHF", "GBPCAD", "GBPNZD", "GBPAUD",
    "USDJPY", "USDCAD",
    "AUDUSD", "AUDCAD", "AUDJPY", "AUDNZD", "AUDCHF",
    "NZDUSD", "NZDCAD", "NZDJPY", "NZDCHF",
    "CADCHF", "CADJPY", "CHFJPY",
]


def init_db():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA journal_mode=WAL")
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
    conn.commit()
    conn.close()


def fetch_all_pairs():
    """Fetch all 27 pairs via yfinance and upsert to SQLite."""
    init_db()
    try:
        import yfinance as yf
    except ImportError:
        logger.warning("yfinance not available, skipping price fetch")
        return

    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA journal_mode=WAL")
    success_count = 0
    fail_count = 0

    for pair in PAIRS:
        ticker = f"{pair}=X"
        try:
            df = yf.download(ticker, period="max", auto_adjust=True, progress=False)
            if df.empty:
                logger.warning(f"No data for {pair}")
                fail_count += 1
                continue

            # Flatten multi-index columns if present
            if isinstance(df.columns, pd.MultiIndex):
                df.columns = df.columns.get_level_values(0)

            df = df.reset_index()
            df["pair"] = pair
            df["Date"] = pd.to_datetime(df["Date"]).dt.strftime("%Y-%m-%d")

            # Rename columns
            col_map = {"Date": "date", "Open": "open", "High": "high", "Low": "low", "Close": "close", "Volume": "volume"}
            df = df.rename(columns=col_map)
            df = df[["pair", "date", "open", "high", "low", "close", "volume"]].dropna(subset=["close"])

            # Insert in chunks to avoid SQLite "too many SQL variables"
            chunk_size = 200
            for i in range(0, len(df), chunk_size):
                chunk = df.iloc[i:i + chunk_size]
                conn.executemany(
                    "INSERT OR REPLACE INTO prices (pair, date, open, high, low, close, volume) VALUES (?, ?, ?, ?, ?, ?, ?)",
                    chunk[["pair", "date", "open", "high", "low", "close", "volume"]].values.tolist(),
                )
            conn.commit()
            logger.info(f"Fetched {len(df)} rows for {pair}")
            success_count += 1
        except Exception as e:
            logger.warning(f"Failed to fetch {pair}: {e}")
            fail_count += 1

    conn.commit()
    conn.close()
    logger.info(f"Price fetch complete: {success_count} success, {fail_count} failed")


def get_last_update() -> str | None:
    """Get the most recent date in the prices table."""
    try:
        conn = sqlite3.connect(DB_PATH)
        result = conn.execute("SELECT MAX(date) FROM prices").fetchone()
        conn.close()
        return result[0] if result else None
    except Exception:
        return None


def get_pair_count() -> int:
    """Get number of distinct pairs in DB."""
    try:
        conn = sqlite3.connect(DB_PATH)
        result = conn.execute("SELECT COUNT(DISTINCT pair) FROM prices").fetchone()
        conn.close()
        return result[0] if result else 0
    except Exception:
        return 0
