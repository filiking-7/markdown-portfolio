"""Fetch CFTC COT data and store in SQLite."""
import sqlite3
import logging
from pathlib import Path
from datetime import datetime, timedelta
import pandas as pd

logger = logging.getLogger(__name__)

DB_PATH = Path(__file__).parent.parent / "forex.db"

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

CFTC_BASE_URL = "https://publicreporting.cftc.gov/resource/6dca-aqww.json"


def init_db():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA journal_mode=WAL")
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
    conn.commit()
    conn.close()


def fetch_cot_data():
    """Fetch COT data from CFTC Socrata API and upsert to SQLite."""
    init_db()
    try:
        import requests
    except ImportError:
        logger.warning("requests not available")
        return

    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA journal_mode=WAL")

    for currency, code in COT_CODES.items():
        try:
            # Check last date in DB
            last_date = conn.execute(
                "SELECT MAX(report_date) FROM cot_data WHERE currency = ?", (currency,)
            ).fetchone()[0]

            if last_date:
                # Incremental fetch
                params = {
                    "cftc_contract_market_code": code,
                    "$limit": 100,
                    "$order": "report_date_as_yyyy_mm_dd DESC",
                    "$where": f"report_date_as_yyyy_mm_dd > '{last_date}'",
                }
            else:
                # Full history (5+ years)
                five_years_ago = (datetime.now() - timedelta(days=5 * 365)).strftime("%Y-%m-%d")
                params = {
                    "cftc_contract_market_code": code,
                    "$limit": 500,
                    "$order": "report_date_as_yyyy_mm_dd DESC",
                    "$where": f"report_date_as_yyyy_mm_dd >= '{five_years_ago}'",
                }

            response = requests.get(CFTC_BASE_URL, params=params, timeout=30)
            response.raise_for_status()
            records = response.json()

            if not records:
                logger.info(f"No new COT data for {currency}")
                continue

            rows = []
            for r in records:
                try:
                    rows.append({
                        "currency": currency,
                        "report_date": r.get("report_date_as_yyyy_mm_dd", "")[:10],
                        "noncomm_long": int(r.get("noncomm_positions_long_all", 0)),
                        "noncomm_short": int(r.get("noncomm_positions_short_all", 0)),
                        "comm_long": int(r.get("comm_positions_long_all", 0)),
                        "comm_short": int(r.get("comm_positions_short_all", 0)),
                        "nonrept_long": int(r.get("nonrept_positions_long_all", 0)),
                        "nonrept_short": int(r.get("nonrept_positions_short_all", 0)),
                        "open_interest": int(r.get("open_interest_all", 0)),
                    })
                except Exception as e:
                    logger.warning(f"Skipping COT record: {e}")

            if rows:
                df = pd.DataFrame(rows)
                conn.executemany(
                    """INSERT OR REPLACE INTO cot_data
                       (currency, report_date, noncomm_long, noncomm_short, comm_long, comm_short,
                        nonrept_long, nonrept_short, open_interest)
                       VALUES (:currency, :report_date, :noncomm_long, :noncomm_short, :comm_long,
                               :comm_short, :nonrept_long, :nonrept_short, :open_interest)""",
                    rows,
                )
                conn.commit()
                logger.info(f"Upserted {len(rows)} COT rows for {currency}")

        except Exception as e:
            logger.warning(f"Failed to fetch COT for {currency}: {e}")

    conn.close()


def get_last_update() -> str | None:
    """Get the most recent report date in the COT table."""
    try:
        conn = sqlite3.connect(DB_PATH)
        result = conn.execute("SELECT MAX(report_date) FROM cot_data").fetchone()
        conn.close()
        return result[0] if result else None
    except Exception:
        return None


def get_cot_for_currency(currency: str, limit: int = 260) -> pd.DataFrame:
    """Get COT data for a currency from DB."""
    try:
        conn = sqlite3.connect(DB_PATH)
        df = pd.read_sql_query(
            "SELECT * FROM cot_data WHERE currency = ? ORDER BY report_date DESC LIMIT ?",
            conn,
            params=(currency, limit),
        )
        conn.close()
        return df.sort_values("report_date")
    except Exception:
        return pd.DataFrame()
