"""Tests for COT metric calculations."""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))

import pandas as pd
import numpy as np
from backend.core.cot_metrics import calc_net_position, calc_cot_index, classify_position, calc_weekly_delta


def test_net_position():
    longs = pd.Series([100, 150, 200])
    shorts = pd.Series([80, 100, 120])
    net = calc_net_position(longs, shorts)
    assert list(net) == [20, 50, 80]


def test_net_position_negative():
    longs = pd.Series([50, 60])
    shorts = pd.Series([100, 80])
    net = calc_net_position(longs, shorts)
    assert list(net) == [-50, -20]


def test_cot_index_range():
    net = pd.Series(range(0, 100))
    idx = calc_cot_index(net, lookback_weeks=52)
    valid = idx.dropna()
    assert (valid >= 0).all() and (valid <= 100).all()


def test_cot_index_extremes():
    # Highest value should be 100
    net = pd.Series([0, 25, 50, 75, 100])
    idx = calc_cot_index(net, lookback_weeks=52)
    assert abs(idx.iloc[-1] - 100.0) < 0.01


def test_cot_index_constant():
    # All same values should give 50
    net = pd.Series([10, 10, 10, 10])
    idx = calc_cot_index(net, lookback_weeks=52)
    assert all(v == 50.0 for v in idx)


def test_classify_position():
    assert classify_position(95) == "Extreme Long"
    assert classify_position(75) == "Long"
    assert classify_position(50) == "Neutral"
    assert classify_position(25) == "Short"
    assert classify_position(5) == "Extreme Short"


def test_classify_boundaries():
    assert classify_position(90.1) == "Extreme Long"
    assert classify_position(90.0) == "Extreme Long"
    assert classify_position(60.1) == "Long"
    assert classify_position(39.9) == "Short"
    assert classify_position(9.9) == "Extreme Short"


def test_weekly_delta():
    series = pd.Series([100, 120, 110, 130])
    delta = calc_weekly_delta(series)
    assert pd.isna(delta.iloc[0])
    assert delta.iloc[1] == 20
    assert delta.iloc[2] == -10
    assert delta.iloc[3] == 20
