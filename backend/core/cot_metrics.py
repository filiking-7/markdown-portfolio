"""COT (Commitment of Traders) metric calculations."""

import pandas as pd
import numpy as np


def calc_net_position(longs: pd.Series, shorts: pd.Series) -> pd.Series:
    """Calculate net position (longs - shorts)."""
    return longs - shorts


def calc_cot_index(net: pd.Series, lookback_weeks: int = 52) -> pd.Series:
    """
    Normalize net position to 0-100 scale over a rolling lookback window.

    0 = minimum net position in lookback, 100 = maximum.
    """
    rolling_min = net.rolling(window=lookback_weeks, min_periods=1).min()
    rolling_max = net.rolling(window=lookback_weeks, min_periods=1).max()
    denominator = rolling_max - rolling_min
    # Avoid division by zero
    index = (net - rolling_min) / denominator.replace(0, np.nan) * 100
    return index.round(2)


def classify_position(cot_index: float) -> str:
    """Classify a COT index value into a sentiment category."""
    if cot_index > 90:
        return "Extreme Long"
    elif cot_index > 60:
        return "Long"
    elif cot_index < 10:
        return "Extreme Short"
    elif cot_index < 40:
        return "Short"
    else:
        return "Neutral"


def calc_weekly_delta(series: pd.Series) -> pd.Series:
    """Calculate week-over-week change."""
    return series.diff(1)
