# --- WHAT THIS FILE DOES ---
# This file calculates drawdown and streak metrics from a bankroll curve.
# Drawdown shows how far the bankroll falls from its previous peak.
# Streaks and Sharpe-style ratios help describe the risk of the strategy.

from __future__ import annotations

import numpy as np  # Provides numeric calculations.
import pandas as pd  # Handles simulation tables.


def max_drawdown(bankroll_series: pd.Series) -> float:
    """Calculate maximum drawdown as a negative percentage."""
    running_peak = bankroll_series.cummax()  # Highest bankroll seen so far.
    drawdown = (bankroll_series - running_peak) / running_peak  # Percentage fall from peak.
    return float(drawdown.min())  # Most negative drawdown.


def longest_streak(values: pd.Series, winning: bool) -> int:
    """Calculate the longest winning or losing streak from race P&L values."""
    best = 0  # Best streak found.
    current = 0  # Current streak length.
    for value in values:  # Process race P&L in order.
        is_match = value > 0 if winning else value < 0  # Decide whether this row matches the requested streak.
        current = current + 1 if is_match else 0  # Extend or reset the streak.
        best = max(best, current)  # Keep the longest streak.
    return int(best)  # Return integer streak length.


def sharpe_equivalent(pnl_series: pd.Series) -> float:
    """Calculate a simple Sharpe-style ratio from race P&L."""
    if pnl_series.std(ddof=0) == 0:  # Avoid dividing by zero.
        return 0.0  # Flat returns have no Sharpe-style signal.
    return float(np.sqrt(252) * pnl_series.mean() / pnl_series.std(ddof=0))  # Annualised-style ratio for comparability.


def analyse_simulation(simulation: pd.DataFrame) -> dict[str, float | int]:
    """Return key risk metrics for a book simulation."""
    if simulation.empty:  # No bets means no risk metrics.
        return {"max_drawdown": 0.0, "winning_streak": 0, "losing_streak": 0, "sharpe_ratio": 0.0, "win_rate": 0.0}  # Safe defaults.
    return {
        "max_drawdown": max_drawdown(simulation["bankroll"]),  # Worst bankroll fall.
        "winning_streak": longest_streak(simulation["race_pnl"], winning=True),  # Longest profit streak.
        "losing_streak": longest_streak(simulation["race_pnl"], winning=False),  # Longest loss streak.
        "sharpe_ratio": sharpe_equivalent(simulation["race_pnl"]),  # Risk-adjusted P&L proxy.
        "win_rate": float((simulation["race_pnl"] > 0).mean()),  # Share of profitable races.
    }
