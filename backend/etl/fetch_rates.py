"""Fetch central bank interest rate data and store in SQLite."""
import sqlite3
import json
import logging
from pathlib import Path
from datetime import datetime
import pandas as pd

logger = logging.getLogger(__name__)

DB_PATH = Path(__file__).parent.parent / "forex.db"
SEED_FILE = Path(__file__).parent.parent.parent / "data" / "rates_seed.json"

CURRENCIES = ["USD", "EUR", "GBP", "JPY", "CHF", "CAD", "AUD", "NZD"]

BIS_BASE_URL = "https://data.bis.org/sdmx/rest/data/BIS,WS_CBPOL,1.0"


def init_db():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA journal_mode=WAL")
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


def fetch_from_bis(currency: str) -> list[dict]:
    """Try fetching from BIS SDMX API."""
    try:
        import requests
        url = f"{BIS_BASE_URL}/M.{currency}?startPeriod=2015-01"
        response = requests.get(url, timeout=15)
        response.raise_for_status()

        # Parse SDMX XML (simplified)
        import xml.etree.ElementTree as ET
        root = ET.fromstring(response.text)
        ns = {"gen": "http://www.sdmx.org/resources/sdmxml/schemas/v2_1/data/generic"}

        rows = []
        for obs in root.iter("{http://www.sdmx.org/resources/sdmxml/schemas/v2_1/data/generic}Obs"):
            time_el = obs.find("{http://www.sdmx.org/resources/sdmxml/schemas/v2_1/data/generic}ObsDimension")
            val_el = obs.find("{http://www.sdmx.org/resources/sdmxml/schemas/v2_1/data/generic}ObsValue")
            if time_el is not None and val_el is not None:
                date_str = time_el.get("value", "")
                # Convert YYYY-MM to YYYY-MM-01
                if len(date_str) == 7:
                    date_str = date_str + "-01"
                try:
                    rate = float(val_el.get("value", "0"))
                    rows.append({"date": date_str, "rate": rate})
                except ValueError:
                    pass
        return rows
    except Exception as e:
        logger.warning(f"BIS API failed for {currency}: {e}")
        return []


def load_from_seed(currency: str) -> list[dict]:
    """Load rate data from seed file."""
    try:
        with open(SEED_FILE) as f:
            data = json.load(f)
        return data.get(currency, [])
    except Exception as e:
        logger.warning(f"Could not load seed data for {currency}: {e}")
        return []


def fetch_rates_data():
    """Fetch rate data: try BIS first, fallback to seed file."""
    init_db()
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA journal_mode=WAL")

    for currency in CURRENCIES:
        try:
            rows = fetch_from_bis(currency)
            source = "BIS"

            if not rows:
                rows = load_from_seed(currency)
                source = "seed"

            if not rows:
                logger.warning(f"No rate data available for {currency}")
                continue

            for row in rows:
                conn.execute(
                    "INSERT OR REPLACE INTO interest_rates (currency, date, rate) VALUES (?, ?, ?)",
                    (currency, row["date"], row["rate"]),
                )
            conn.commit()
            logger.info(f"Loaded {len(rows)} rate entries for {currency} from {source}")

        except Exception as e:
            logger.warning(f"Failed to process rates for {currency}: {e}")

    conn.close()


def get_last_update() -> str | None:
    """Get the most recent date in the interest_rates table."""
    try:
        conn = sqlite3.connect(DB_PATH)
        result = conn.execute("SELECT MAX(date) FROM interest_rates").fetchone()
        conn.close()
        return result[0] if result else None
    except Exception:
        return None


def get_current_rates() -> dict:
    """Get the latest rate for each currency."""
    try:
        conn = sqlite3.connect(DB_PATH)
        df = pd.read_sql_query(
            """SELECT currency, date, rate FROM interest_rates
               WHERE (currency, date) IN (
                   SELECT currency, MAX(date) FROM interest_rates GROUP BY currency
               )""",
            conn,
        )
        conn.close()
        return {row["currency"]: {"rate": row["rate"], "date": row["date"]} for _, row in df.iterrows()}
    except Exception:
        return {}


def get_rate_history(currency: str) -> list[dict]:
    """Get full rate history for a currency."""
    try:
        conn = sqlite3.connect(DB_PATH)
        df = pd.read_sql_query(
            "SELECT date, rate FROM interest_rates WHERE currency = ? ORDER BY date",
            conn,
            params=(currency,),
        )
        conn.close()
        return df.to_dict("records")
    except Exception:
        return []
