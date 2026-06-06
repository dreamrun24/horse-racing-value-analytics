# --- WHAT THIS FILE DOES ---
# This file evaluates the fair value model on the 2024 walk-forward test set.
# It calculates Brier score, ROC-AUC, calibration data, edge candidates, and favourite-longshot bias.
# The single Excel dataset has no matched-volume field, so no fake liquidity filter is applied.

from __future__ import annotations

import sys  # Lets this nested script import the local `src` package when run directly.
from pathlib import Path  # Uses safe project paths.

import pandas as pd  # Handles evaluation tables.
from sklearn.metrics import roc_auc_score  # Measures ranking quality.

PROJECT_ROOT = Path(__file__).resolve().parents[2]  # Resolve the project root folder.
if str(PROJECT_ROOT) not in sys.path:  # Check whether Python can already see the project root.
    sys.path.insert(0, str(PROJECT_ROOT))  # Add the project root for direct script execution.

from src.modelling.fair_value_model import PREDICTIONS_FILE, save_model_and_predictions  # Reuse model output.
from src.probability.calibration import calculate_brier_score, reliability_table  # Probability evaluation helpers.


REPORT_FILE = Path("reports") / "model_evaluation.csv"  # Main metric report.
EDGE_FILE = Path("reports") / "edge_candidates.csv"  # Liquidity-filtered value candidates.
BIAS_FILE = Path("reports") / "favourite_longshot_bias.csv"  # Bias check output.
MIN_MATCHED_VOLUME = 500.0  # Kept for compatibility, but not applied when matched volume is unavailable.
MAX_BACKTEST_ODDS = 50.0  # Avoid extreme longshot odds dominating the portfolio simulation.
MIN_MODEL_PROBABILITY = 0.02  # Avoid tiny model probabilities creating unstable fair-value claims.


def load_predictions() -> pd.DataFrame:
    """Load model predictions, training the model first if needed."""
    try:
        return pd.read_csv(PREDICTIONS_FILE)  # Load saved predictions.
    except FileNotFoundError:
        print("Prediction file not found. Training walk-forward model now.")
        return save_model_and_predictions()  # Create predictions.


def add_edge_columns(predictions: pd.DataFrame) -> pd.DataFrame:
    """Add model-versus-market edge columns using pre-race market odds."""
    output = predictions.copy()  # Avoid mutating caller data.
    output["market_prob_t5"] = 1.0 / output["market_odds"]  # Market-implied probability at T-5.
    output["probability_edge"] = output["model_prob"] - output["market_prob_t5"]  # Positive means model likes the runner.
    output["value_ratio"] = output["market_odds"] / output["model_fair_value"]  # Above 1 means market pays more than fair odds.
    has_real_volume = "matched_volume" in output.columns and pd.to_numeric(output["matched_volume"], errors="coerce").fillna(0.0).gt(0.0).any()  # Detect real liquidity data.
    if has_real_volume:  # Apply liquidity rule only when the dataset actually contains volume.
        output["is_value_bet"] = (output["value_ratio"] > 1.20) & (pd.to_numeric(output["matched_volume"], errors="coerce") >= MIN_MATCHED_VOLUME)  # >20% value and liquid.
    else:  # The current Excel dataset has no matched volume.
        output["is_value_bet"] = output["value_ratio"] > 1.20  # Do not invent or require unavailable liquidity.
        output["liquidity_note"] = "Matched volume unavailable in Horse_Racing_Data.xlsx"  # Make limitation explicit.
    output["is_value_bet"] = output["is_value_bet"] & (output["market_odds"] <= MAX_BACKTEST_ODDS) & (output["model_prob"] >= MIN_MODEL_PROBABILITY)  # Keep edges in a realistic odds/probability band.
    return output  # Return edge-enhanced data.


def favourite_longshot_bias(predictions: pd.DataFrame) -> pd.DataFrame:
    """Check whether favourites and longshots are systematically mispriced."""
    output = predictions.copy()  # Avoid mutating caller data.
    output["bucket"] = "MID_PRICE"  # Default bucket.
    output.loc[output["bsp"] < 3.0, "bucket"] = "FAVOURITE_BSP_LT_3"  # Favourite bucket.
    output.loc[output["bsp"] > 10.0, "bucket"] = "LONGSHOT_BSP_GT_10"  # Longshot bucket.
    output["bsp_implied_prob"] = 1.0 / output["bsp"]  # Closing market probability proxy.
    grouped = output.groupby("bucket").agg(
        runner_count=("winner", "count"),  # Number of runners in bucket.
        actual_win_rate=("winner", "mean"),  # Real result rate.
        average_bsp_probability=("bsp_implied_prob", "mean"),  # Market implied rate.
        average_model_probability=("model_prob", "mean"),  # Model implied rate.
    )
    grouped["actual_minus_bsp_probability"] = grouped["actual_win_rate"] - grouped["average_bsp_probability"]  # Bias indicator.
    return grouped.reset_index()  # Return report table.


def evaluate_predictions() -> dict[str, float]:
    """Evaluate predictions and save reports."""
    predictions = add_edge_columns(load_predictions())  # Load predictions and edge columns.
    brier = calculate_brier_score(predictions["winner"], predictions["model_prob"])  # Probability error.
    roc_auc = float(roc_auc_score(predictions["winner"], predictions["model_prob"]))  # Ranking score.
    calibration = reliability_table(predictions, "model_prob", "winner")  # Reliability data.
    edges = predictions[predictions["is_value_bet"]].sort_values("value_ratio", ascending=False)  # Liquid value candidates.
    bias = favourite_longshot_bias(predictions)  # Favourite-longshot bias check.
    REPORT_FILE.parent.mkdir(parents=True, exist_ok=True)  # Ensure reports folder exists.
    pd.DataFrame([{"brier_score": brier, "roc_auc": roc_auc, "train_period": "Jan-Mar 2024", "test_period": "Apr-May 2024"}]).to_csv(REPORT_FILE, index=False)  # Save metrics.
    calibration.to_csv(Path("reports") / "calibration.csv", index=False)  # Save calibration table.
    edges.to_csv(EDGE_FILE, index=False)  # Save edge candidates.
    bias.to_csv(BIAS_FILE, index=False)  # Save bias report.
    print(f"Saved evaluation reports to {REPORT_FILE.parent}")  # Confirm success.
    return {"brier_score": brier, "roc_auc": roc_auc}  # Return key metrics.


if __name__ == "__main__":
    evaluate_predictions()  # Evaluate when run directly.
