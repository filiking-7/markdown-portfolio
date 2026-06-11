"""Seasonality analysis calculations for forex pairs."""

import sqlite3
import os
from pathlib import Path
from typing import Optional
import pandas as pd
import numpy as np

DB_PATH = os.environ.get("DB_PATH", str(Path(__file__).parent.parent / "forex.db"))


def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA journal_mode=WAL")
    return conn


def load_prices(pair: str) -> pd.DataFrame:
    """Load OHLCV data for a pair from SQLite."""
    conn = get_db_connection()
    try:
        df = pd.read_sql_query(
            "SELECT date, open, high, low, close, volume FROM prices WHERE pair=? ORDER BY date",
            conn,
            params=(pair,),
            parse_dates=["date"],
            index_col="date",
        )
    except Exception:
        df = pd.DataFrame(columns=["open", "high", "low", "close", "volume"])
    finally:
        conn.close()
    return df


def calc_seasonality(df: pd.DataFrame, lookback: int = 10) -> dict:
    """
    Compute seasonal curve data.

    Returns:
        avg: average cumulative % change per trading day index (1-252)
        years: dict of year -> cumulative % change list
        current_year: current year's cumulative % change
        trading_days: [1, 2, ..., 252]
        num_years: number of years included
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
    current_year = pd.Timestamp.now().year
    min_year = current_year - lookback

    # Filter to lookback period (include current year for overlay)
    df_hist = df[df.index.year >= min_year].copy()

    years_data = {}
    for year in range(min_year, current_year + 1):
        year_df = df_hist[df_hist.index.year == year]["close"].dropna()
        if len(year_df) < 20:
            continue
        # Cumulative % change from first trading day
        first_price = year_df.iloc[0]
        cum_pct = ((year_df / first_price) - 1) * 100
        years_data[str(year)] = cum_pct.tolist()

    # Build aligned series by trading day index
    max_days = 252
    aligned = {}
    for year, series in years_data.items():
        padded = series[:max_days] + [None] * max(0, max_days - len(series))
        aligned[year] = padded

    # Average across historical years (exclude current year)
    hist_years = [y for y in aligned if int(y) < current_year]
    avg = []
    for day_idx in range(max_days):
        vals = [
            aligned[y][day_idx]
            for y in hist_years
            if aligned[y][day_idx] is not None
        ]
        avg.append(round(float(np.mean(vals)), 4) if vals else None)

    current_year_data = aligned.get(str(current_year), [])

    return {
        "avg": avg,
        "years": {y: aligned[y] for y in hist_years},
        "current_year": current_year_data,
        "trading_days": list(range(1, max_days + 1)),
        "num_years": len(hist_years),
    }


def calc_monthly_stats(df: pd.DataFrame, lookback: int = 10) -> list:
    """
    Compute average monthly return and win rate.

    Returns list of 12 dicts with month, avg_return, win_rate.
    """
    if df.empty or "close" not in df.columns:
        return [
            {"month": i, "month_name": _month_name(i), "avg_return": 0.0, "win_rate": 0.0}
            for i in range(1, 13)
        ]

    df = df.copy()
    df.index = pd.to_datetime(df.index)
    current_year = pd.Timestamp.now().year
    df = df[df.index.year >= current_year - lookback].copy()

    # Monthly returns
    monthly = df["close"].resample("ME").last().pct_change().dropna() * 100

    result = []
    for month in range(1, 13):
        month_returns = monthly[monthly.index.month == month]
        if len(month_returns) == 0:
            result.append(
                {
                    "month": month,
                    "month_name": _month_name(month),
                    "avg_return": 0.0,
                    "win_rate": 0.0,
                }
            )
        else:
            result.append(
                {
                    "month": month,
                    "month_name": _month_name(month),
                    "avg_return": round(float(month_returns.mean()), 4),
                    "win_rate": round(float((month_returns > 0).mean()), 4),
                }
            )
    return result


def find_patterns(df: pd.DataFrame, lookback: int = 10) -> dict:
    """
    Find best/worst rolling 30/60/90 day windows historically.

    Returns dict with windows: {30: {best: ..., worst: ...}, 60: ..., 90: ...}
    """
    if df.empty or "close" not in df.columns:
        return {"windows": {}}

    df = df.copy()
    df.index = pd.to_datetime(df.index)
    current_year = pd.Timestamp.now().year
    df = df[df.index.year >= current_year - lookback].copy()

    result = {"windows": {}}
    for window in [30, 60, 90]:
        rolling_ret = df["close"].pct_change(window).dropna() * 100
        if rolling_ret.empty:
            result["windows"][window] = {"best": None, "worst": None}
            continue

        # Average return per calendar day-of-year across history
        rolling_ret.index = pd.to_datetime(rolling_ret.index)
        by_doy = rolling_ret.groupby(rolling_ret.index.dayofyear).mean()
        best_doy = int(by_doy.idxmax())
        worst_doy = int(by_doy.idxmin())

        result["windows"][window] = {
            "best": {
                "day_of_year": best_doy,
                "avg_return": round(float(by_doy[best_doy]), 4),
                "approx_date": _doy_to_approx_date(best_doy),
            },
            "worst": {
                "day_of_year": worst_doy,
                "avg_return": round(float(by_doy[worst_doy]), 4),
                "approx_date": _doy_to_approx_date(worst_doy),
            },
        }
    return result


def calc_range_analysis(df: pd.DataFrame, start_date: str, end_date: str) -> dict:
    """Compute stats for a custom date range."""
    if df.empty or "close" not in df.columns:
        return {"error": "No data"}

    df = df.copy()
    df.index = pd.to_datetime(df.index)
    mask = (df.index >= start_date) & (df.index <= end_date)
    slice_df = df.loc[mask].copy()

    if slice_df.empty:
        return {"error": "No data in range"}

    closes = slice_df["close"]
    total_return = round(float((closes.iloc[-1] / closes.iloc[0] - 1) * 100), 4)
    daily_returns = closes.pct_change().dropna() * 100
    volatility = round(float(daily_returns.std() * (252 ** 0.5)), 4)
    max_price = round(float(slice_df["high"].max() if "high" in slice_df.columns else closes.max()), 6)
    min_price = round(float(slice_df["low"].min() if "low" in slice_df.columns else closes.min()), 6)
    num_days = len(slice_df)
    win_rate = round(float((daily_returns > 0).mean()), 4)

    return {
        "start_date": start_date,
        "end_date": end_date,
        "total_return_pct": total_return,
        "annualized_volatility": volatility,
        "max_price": max_price,
        "min_price": min_price,
        "num_trading_days": num_days,
        "win_rate": win_rate,
        "avg_daily_return": round(float(daily_returns.mean()), 6),
    }


def _month_name(month: int) -> str:
    months = [
        "Jan", "Feb", "Mar", "Apr", "May", "Jun",
        "Jul", "Aug", "Sep", "Oct", "Nov", "Dec",
    ]
    return months[month - 1]


def _doy_to_approx_date(doy: int) -> str:
    try:
        return pd.Timestamp(2024, 1, 1) + pd.Timedelta(days=doy - 1)
        return d.strftime("%b %d")
    except Exception:
        return str(doy)
