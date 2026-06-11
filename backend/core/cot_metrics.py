"""COT (Commitment of Traders) metric calculations."""
import pandas as pd
import numpy as np


def calc_net_position(longs: pd.Series, shorts: pd.Series) -> pd.Series:
    """Calculate net position (longs - shorts)."""
    return longs - shorts


def calc_cot_index(net: pd.Series, lookback_weeks: int = 52) -> pd.Series:
    """Normalize net position to 0-100 scale over lookback period.
    
    100 = highest net long in lookback, 0 = most net short.
    """
    def rolling_normalize(x):
        if len(x) < 1:
            return np.nan
        min_val = x.min()
        max_val = x.max()
        if max_val == min_val:
            return 50.0
        return ((x.iloc[-1] - min_val) / (max_val - min_val)) * 100

    result = pd.Series(index=net.index, dtype=float)
    for i in range(len(net)):
        start = max(0, i - lookback_weeks + 1)
        window = net.iloc[start:i + 1]
        result.iloc[i] = rolling_normalize(window)
    return result


def classify_position(cot_index: float) -> str:
    """Classify COT position based on index value."""
    if cot_index >= 90:
        return "Extreme Long"
    elif cot_index > 60:
        return "Long"
    elif cot_index <= 10:
        return "Extreme Short"
    elif cot_index < 40:
        return "Short"
    else:
        return "Neutral"


def calc_weekly_delta(series: pd.Series) -> pd.Series:
    """Calculate week-over-week change."""
    return series.diff(1)
