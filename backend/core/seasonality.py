"""Seasonality calculations for forex pairs."""
import sqlite3
import pandas as pd
import numpy as np
from pathlib import Path

DB_PATH = Path(__file__).parent.parent / "forex.db"


def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA journal_mode=WAL")
    return conn


def load_prices(pair: str) -> pd.DataFrame:
    """Load price data from SQLite for a given pair."""
    try:
        conn = get_db_connection()
        df = pd.read_sql_query(
            "SELECT date, open, high, low, close, volume FROM prices WHERE pair = ? ORDER BY date",
            conn,
            params=(pair,),
            parse_dates=["date"],
            index_col="date",
        )
        conn.close()
        return df
    except Exception:
        return pd.DataFrame(columns=["open", "high", "low", "close", "volume"])


def calc_seasonality(df: pd.DataFrame, lookback: int = 10) -> dict:
    """Calculate seasonal curve data.
    
    Returns per-year cumulative % change aligned by trading day index (1-252),
    average across lookback years, and current year overlay.
    """
    if df.empty or "close" not in df.columns:
        return {
            "avg": [],
            "years": {},
            "current_year": [],
            "trading_days": [],
            "num_years": 0,
        }

    df = df.copy()
    df.index = pd.to_datetime(df.index)
    df = df.sort_index()

    current_year = df.index[-1].year
    min_year = current_year - lookback

    yearly_curves = {}

    for year in range(min_year, current_year + 1):
        year_data = df[df.index.year == year]["close"]
        if len(year_data) < 20:
            continue
        # Cumulative % change from first trading day
        first_price = year_data.iloc[0]
        pct_changes = ((year_data / first_price) - 1) * 100
        yearly_curves[str(year)] = {
            "values": pct_changes.tolist(),
            "dates": year_data.index.strftime("%Y-%m-%d").tolist(),
        }

    # Build avg curve aligned by trading day index (1-252)
    max_days = 252
    avg_matrix = np.full((len(yearly_curves), max_days), np.nan)

    historical_years = {k: v for k, v in yearly_curves.items() if int(k) < current_year}
    for i, (year, data) in enumerate(historical_years.items()):
        vals = data["values"]
        n = min(len(vals), max_days)
        avg_matrix[i, :n] = vals[:n]

    # Average ignoring NaN
    with np.errstate(all="ignore"):
        avg_curve = np.nanmean(avg_matrix, axis=0).tolist()
    trading_days = list(range(1, max_days + 1))

    current_year_data = yearly_curves.get(str(current_year), {}).get("values", [])

    return {
        "avg": avg_curve,
        "years": historical_years,
        "current_year": current_year_data,
        "trading_days": trading_days,
        "num_years": len(historical_years),
    }


def calc_monthly_stats(df: pd.DataFrame, lookback: int = 10) -> list:
    """Calculate average return and win rate per month."""
    if df.empty or "close" not in df.columns:
        return [
            {"month": i, "month_name": pd.Timestamp(2000, i, 1).strftime("%b"), "avg_return": 0.0, "win_rate": 0.0}
            for i in range(1, 13)
        ]

    df = df.copy()
    df.index = pd.to_datetime(df.index)
    df = df.sort_index()

    current_year = df.index[-1].year
    df = df[df.index.year >= (current_year - lookback)]

    monthly = df["close"].resample("ME").last()
    monthly_returns = monthly.pct_change() * 100

    results = []
    for month in range(1, 13):
        month_returns = monthly_returns[monthly_returns.index.month == month].dropna()
        avg_return = float(month_returns.mean()) if len(month_returns) > 0 else 0.0
        win_rate = float((month_returns > 0).mean()) if len(month_returns) > 0 else 0.0
        results.append({
            "month": month,
            "month_name": pd.Timestamp(2000, month, 1).strftime("%b"),
            "avg_return": round(avg_return, 4),
            "win_rate": round(win_rate, 4),
            "sample_count": len(month_returns),
        })
    return results


def find_patterns(df: pd.DataFrame, lookback: int = 10) -> dict:
    """Find best/worst rolling 30/60/90 day windows historically."""
    if df.empty or "close" not in df.columns:
        return {"windows": {}}

    df = df.copy()
    df.index = pd.to_datetime(df.index)
    df = df.sort_index()

    current_year = df.index[-1].year
    df = df[df.index.year >= (current_year - lookback)]

    results = {}
    for window in [30, 60, 90]:
        rolling_returns = df["close"].pct_change(window) * 100
        rolling_returns = rolling_returns.dropna()

        if len(rolling_returns) == 0:
            results[str(window)] = {"best": None, "worst": None}
            continue

        best_idx = rolling_returns.idxmax()
        worst_idx = rolling_returns.idxmin()

        results[str(window)] = {
            "best": {
                "end_date": best_idx.strftime("%Y-%m-%d"),
                "return_pct": round(float(rolling_returns[best_idx]), 4),
            },
            "worst": {
                "end_date": worst_idx.strftime("%Y-%m-%d"),
                "return_pct": round(float(rolling_returns[worst_idx]), 4),
            },
            "avg_return": round(float(rolling_returns.mean()), 4),
            "win_rate": round(float((rolling_returns > 0).mean()), 4),
        }

    return {"windows": results}


def calc_range_analysis(df: pd.DataFrame, start_date: str, end_date: str) -> dict:
    """Custom date range analysis."""
    if df.empty or "close" not in df.columns:
        return {"error": "No data available"}

    df = df.copy()
    df.index = pd.to_datetime(df.index)
    df = df.sort_index()

    mask = (df.index >= start_date) & (df.index <= end_date)
    range_df = df[mask]

    if len(range_df) < 2:
        return {"error": "Insufficient data in range"}

    start_price = float(range_df["close"].iloc[0])
    end_price = float(range_df["close"].iloc[-1])
    total_return = ((end_price / start_price) - 1) * 100

    daily_returns = range_df["close"].pct_change().dropna() * 100

    return {
        "start_date": start_date,
        "end_date": end_date,
        "start_price": round(start_price, 5),
        "end_price": round(end_price, 5),
        "total_return_pct": round(total_return, 4),
        "trading_days": len(range_df),
        "avg_daily_return": round(float(daily_returns.mean()), 6),
        "volatility": round(float(daily_returns.std()), 6),
        "max_drawdown": round(float(
            ((range_df["close"] / range_df["close"].cummax()) - 1).min() * 100
        ), 4),
        "win_rate": round(float((daily_returns > 0).mean()), 4),
    }
