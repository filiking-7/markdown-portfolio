"""Tests for seasonality calculations."""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))

import pandas as pd
import numpy as np
from backend.core.seasonality import calc_seasonality, calc_monthly_stats


def make_test_data():
    """Create synthetic price data - linear increase each year."""
    dates = pd.date_range('2010-01-04', '2023-12-31', freq='B')
    prices = []
    for i, d in enumerate(dates):
        year_start = pd.Timestamp(d.year, 1, 1)
        day_of_year = (d - year_start).days
        price = 1.0 + day_of_year * 0.001  # gradual increase per day of year
        prices.append({'date': d, 'close': price})
    df = pd.DataFrame(prices).set_index('date')
    return df


def test_seasonality_shape():
    df = make_test_data()
    result = calc_seasonality(df, lookback=5)
    assert 'avg' in result
    assert 'trading_days' in result
    assert len(result['avg']) > 200
    assert result['num_years'] >= 5


def test_seasonality_has_years():
    df = make_test_data()
    result = calc_seasonality(df, lookback=5)
    assert len(result['years']) >= 5
    for year, data in result['years'].items():
        assert 'values' in data
        assert len(data['values']) > 0


def test_seasonality_avg_length():
    df = make_test_data()
    result = calc_seasonality(df, lookback=10)
    assert len(result['avg']) == 252


def test_monthly_stats():
    df = make_test_data()
    result = calc_monthly_stats(df, lookback=5)
    assert len(result) == 12
    for m in result:
        assert 'avg_return' in m
        assert 'win_rate' in m
        assert 0 <= m['win_rate'] <= 1
        assert 'month' in m
        assert 'month_name' in m


def test_monthly_stats_all_months():
    df = make_test_data()
    result = calc_monthly_stats(df, lookback=10)
    months = [m['month'] for m in result]
    assert months == list(range(1, 13))


def test_seasonality_empty_df():
    df = pd.DataFrame()
    result = calc_seasonality(df, lookback=5)
    assert result['num_years'] == 0
    assert result['avg'] == []
