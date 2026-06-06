# --- WHAT THIS FILE DOES ---
# This file applies Power Method probability normalisation to exchange odds.
# It solves for an exponent `k` so that all adjusted probabilities sum to one.
# The method is useful for comparing with Shin's Method.

from __future__ import annotations

import numpy as np  # Provides numeric arrays.
import pandas as pd  # Handles grouped runner tables.
from scipy.optimize import brentq  # Solves the exponent equation.


def power_probabilities_from_odds(odds: list[float]) -> np.ndarray:
    """Calculate Power Method probabilities for one race."""
    q = np.array([1.0 / odd for odd in odds], dtype=float)  # Raw implied probabilities.
    q = np.nan_to_num(q, nan=0.0, posinf=0.0, neginf=0.0)  # Clean invalid values.
    q = np.clip(q, 0.000001, 0.999999)  # Keep optimisation stable.

    def power_sum_minus_one(k: float) -> float:
        """Return `sum(q_i ** k) - 1` for a candidate exponent."""
        # Power formula: find k where \sum_i q_i^k = 1, then p_i = q_i^k.
        return float(np.sum(q**k) - 1.0)  # Root means adjusted probabilities sum to one.

    try:
        k = brentq(power_sum_minus_one, 0.01, 10.0)  # Solve for the power exponent.
    except ValueError:
        k = 1.0  # Fall back to raw proportional probabilities.
    probabilities = q**k  # Apply the solved exponent.
    return probabilities / probabilities.sum()  # Safety normalisation.


def add_power_probabilities(dataframe: pd.DataFrame, price_column: str = "price_t5") -> pd.DataFrame:
    """Add a `power_prob` column to a runner-level dataframe."""
    output = dataframe.copy()  # Avoid mutating caller data.
    probability_parts = []  # Store per-race outputs.
    for race_id, race in output.groupby("race_id", sort=False):  # Work one race at a time.
        probabilities = power_probabilities_from_odds(race[price_column].tolist())  # Calculate race probabilities.
        probability_parts.append(pd.Series(probabilities, index=race.index, name="power_prob"))  # Preserve indexes.
    output["power_prob"] = pd.concat(probability_parts).sort_index() if probability_parts else pd.Series(dtype=float)  # Add column.
    return output  # Return enriched table.
