# --- WHAT THIS FILE DOES ---
# This file measures whether predicted probabilities match real win rates.
# It calculates Brier score and creates reliability diagram data.
# Reliability data can be plotted in the dashboard without recalculating bins there.

from __future__ import annotations

import pandas as pd  # Handles probability tables.
from sklearn.metrics import brier_score_loss  # Standard probability accuracy metric.


def calculate_brier_score(actual: pd.Series, predicted: pd.Series) -> float:
    """Calculate the Brier score for predicted win probabilities."""
    return float(brier_score_loss(actual.astype(int), predicted.astype(float)))  # Lower is better.


def reliability_table(dataframe: pd.DataFrame, probability_column: str, target_column: str = "winner", bins: int = 10) -> pd.DataFrame:
    """Create bucketed calibration data for a reliability diagram."""
    output = dataframe.copy()  # Avoid mutating caller data.
    output["probability_bucket"] = pd.cut(output[probability_column], bins=bins, include_lowest=True)  # Split probabilities.
    grouped = output.groupby("probability_bucket", observed=True).agg(
        predicted_mean=(probability_column, "mean"),  # Average predicted probability in the bucket.
        actual_win_rate=(target_column, "mean"),  # Real win rate in the bucket.
        runner_count=(target_column, "count"),  # Number of examples in the bucket.
    )
    return grouped.reset_index()  # Return plot-friendly table.
