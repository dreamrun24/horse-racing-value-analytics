# --- WHAT THIS FILE DOES ---
# This file calculates implied probabilities and race overrounds from decimal odds.
# Overround is the sum of all runners' implied probabilities in one race.
# A value above 1.0 means the market contains margin before normalisation.

from __future__ import annotations

import pandas as pd  # Handles grouped racing tables.


def implied_probability(decimal_odds: float) -> float:
    """Convert decimal odds into raw implied probability."""
    if pd.isna(decimal_odds) or decimal_odds <= 1:  # Decimal odds must be greater than 1.
        return 0.0  # Invalid odds get zero probability.
    return 1.0 / float(decimal_odds)  # Decimal odds probability formula.


def add_overround_columns(dataframe: pd.DataFrame, price_column: str = "price_t5") -> pd.DataFrame:
    """Add implied probability, race overround, and margin columns."""
    output = dataframe.copy()  # Avoid changing the caller's dataframe in place.
    output["implied_prob"] = output[price_column].apply(implied_probability)  # Runner-level raw probability.
    output["overround"] = output.groupby("race_id")["implied_prob"].transform("sum")  # Race-level probability total.
    output["margin"] = output["overround"] - 1.0  # Exchange margin above a perfectly fair book.
    return output  # Return enriched table.
