"""Tests for rate differential matrix computation."""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))

from backend.core.cot_metrics import calc_net_position


def compute_matrix(rates: dict, pairs: list) -> dict:
    """Compute rate differential matrix for given pairs."""
    return {f"{b}{q}": round(rates[b] - rates[q], 4) for b, q in pairs}


def test_rate_matrix_eurusd():
    rates = {
        "USD": 5.25, "EUR": 4.50, "GBP": 5.25, "JPY": -0.1,
        "CHF": 1.75, "CAD": 5.0, "AUD": 4.35, "NZD": 5.50,
    }
    pairs = [("EUR", "USD"), ("GBP", "USD")]
    matrix = compute_matrix(rates, pairs)
    assert matrix["EURUSD"] == -0.75
    assert matrix["GBPUSD"] == 0.0


def test_rate_matrix_all_pairs():
    rates = {
        "USD": 5.25, "EUR": 4.50, "GBP": 5.25, "JPY": -0.1,
        "CHF": 1.75, "CAD": 5.0, "AUD": 4.35, "NZD": 5.50,
    }
    all_pairs = [
        ("EUR", "USD"), ("EUR", "GBP"), ("EUR", "CHF"), ("EUR", "JPY"),
        ("EUR", "CAD"), ("EUR", "NZD"), ("EUR", "AUD"),
        ("GBP", "USD"), ("GBP", "JPY"), ("GBP", "CHF"),
        ("USD", "JPY"), ("USD", "CAD"),
        ("AUD", "USD"), ("NZD", "USD"),
    ]
    matrix = compute_matrix(rates, all_pairs)
    assert len(matrix) == len(all_pairs)
    for pair, diff in matrix.items():
        assert isinstance(diff, float)


def test_rate_differential_sign():
    rates = {"USD": 5.0, "EUR": 3.0}
    matrix = compute_matrix(rates, [("EUR", "USD"), ("USD", "EUR")])
    assert matrix["EURUSD"] == -2.0
    # USDEУР = USD rate - EUR rate = 5 - 3 = +2
    assert matrix["USDEUR"] == 2.0
    # EUR-USD = EUR rate - USD rate = 3 - 5 = -2 (USD has higher rate)
    assert matrix["EURUSD"] < 0


def test_cot_net_still_works():
    """Ensure cot_metrics module is importable from tests."""
    import pandas as pd
    longs = pd.Series([100, 200])
    shorts = pd.Series([50, 100])
    net = calc_net_position(longs, shorts)
    assert list(net) == [50, 100]
