# --- WHAT THIS FILE DOES ---
# This file applies Shin's Method to convert raw odds into fair probabilities.
# Shin's Method estimates an insider-trading parameter and removes margin from prices.
# The output probabilities sum to one within each race.

from __future__ import annotations

import numpy as np  # Provides vector maths.
import pandas as pd  # Handles race-level tables.
from scipy.optimize import brentq  # Finds the Shin parameter safely.


def shin_probabilities_from_odds(odds: list[float]) -> np.ndarray:
    """Calculate Shin-normalised probabilities for one race."""
    q = np.array([1.0 / odd for odd in odds], dtype=float)  # Raw implied probabilities.
    q = np.nan_to_num(q, nan=0.0, posinf=0.0, neginf=0.0)  # Replace invalid values defensively.
    q = np.where(q < 0, 0.0, q)  # Probabilities cannot be negative.
    if q.sum() <= 1.0:  # Shin is mainly useful when the raw book is overround.
        return q / q.sum() if q.sum() > 0 else q  # Normalise or return zeros.
    s = float(np.sum(q * q))  # S is the sum of squared raw implied probabilities.

    def shin_sum_minus_one(z: float) -> float:
        """Return probability sum minus one for a candidate Shin z."""
        # Shin formula: p_i(z) = (\sqrt{z^2 + 4(1-z)q_i^2/S} - z) / (2(1-z))
        denominator = 2.0 * (1.0 - z)  # Denominator from Shin's probability equation.
        probabilities = (np.sqrt((z * z) + (4.0 * (1.0 - z) * q * q / s)) - z) / denominator  # Candidate fair probs.
        return float(probabilities.sum() - 1.0)  # Root equals the fair probability solution.

    try:
        z = brentq(shin_sum_minus_one, 0.000001, 0.999999)  # Solve for insider parameter.
    except ValueError:
        z = 0.0  # Fall back to proportional normalisation if no root is found.
    if z == 0.0:  # Simpler fallback when optimisation fails.
        return q / q.sum()  # Proportional normalisation.
    denominator = 2.0 * (1.0 - z)  # Denominator from Shin's equation.
    probabilities = (np.sqrt((z * z) + (4.0 * (1.0 - z) * q * q / s)) - z) / denominator  # Final Shin probabilities.
    return probabilities / probabilities.sum()  # Final safety normalisation.


def add_shin_probabilities(dataframe: pd.DataFrame, price_column: str = "price_t5") -> pd.DataFrame:
    """Add a `shin_prob` column to a runner-level dataframe."""
    output = dataframe.copy()  # Avoid mutating caller data.
    probability_parts = []  # Collect race-level probability frames.
    for race_id, race in output.groupby("race_id", sort=False):  # Process one race at a time.
        probabilities = shin_probabilities_from_odds(race[price_column].tolist())  # Calculate fair probabilities.
        part = pd.Series(probabilities, index=race.index, name="shin_prob")  # Preserve original row indexes.
        probability_parts.append(part)  # Store this race's result.
    output["shin_prob"] = pd.concat(probability_parts).sort_index() if probability_parts else pd.Series(dtype=float)  # Add column.
    return output  # Return enriched table.
