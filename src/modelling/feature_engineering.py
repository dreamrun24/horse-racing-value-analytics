# --- WHAT THIS FILE DOES ---
# This file builds model features from pre-race information only.
# It deliberately excludes BSP, winner, and any post-race values from the feature matrix.
# This protects the project from lookahead bias.

from __future__ import annotations

import math  # Calculates stable log-volume features.
import sys  # Lets this nested script import the local `src` package when run directly.
from pathlib import Path  # Uses safe project paths.

import pandas as pd  # Builds feature tables.

PROJECT_ROOT = Path(__file__).resolve().parents[2]  # Resolve the project root folder.
if str(PROJECT_ROOT) not in sys.path:  # Check whether Python can already see the project root.
    sys.path.insert(0, str(PROJECT_ROOT))  # Add the project root for direct script execution.

from src.market_analysis.drift_detector import add_drift_classification  # Adds rule-based movement labels.
from src.probability.overround import add_overround_columns  # Adds market margin features.
from src.probability.power_method import add_power_probabilities  # Adds Power probabilities.
from src.probability.shin_method import add_shin_probabilities  # Adds Shin probabilities.


INPUT_FILE = Path("data") / "processed" / "races_enriched.csv"  # Preferred enriched input.
FALLBACK_FILE = Path("data") / "processed" / "races_clean.csv"  # Fallback parsed Betfair input.
OUTPUT_FILE = Path("data") / "processed" / "features.csv"  # Feature output for modelling.
LEAKAGE_COLUMNS = {"bsp", "winner"}  # Columns never allowed in X features.


def load_racing_data() -> pd.DataFrame:
    """Load enriched data when available, otherwise load clean Betfair data."""
    try:
        return pd.read_csv(INPUT_FILE)  # Prefer enriched data.
    except FileNotFoundError:
        try:
            print(f"{INPUT_FILE} not found. Falling back to {FALLBACK_FILE}.")
            return pd.read_csv(FALLBACK_FILE)  # Use Betfair-only data.
        except FileNotFoundError:
            print("No processed racing data found. Run ingestion scripts first.")
            return pd.DataFrame()  # Keep caller safe.


def build_features(dataframe: pd.DataFrame) -> pd.DataFrame:
    """Create a modelling table with leak-free features and the target."""
    output = dataframe.copy()  # Avoid mutating source data.
    if "field_size" not in output.columns:  # Field size is required for dashboard and model.
        output["field_size"] = output.groupby("race_id")["runner_id"].transform("count")  # Count runners per race.
    for column in ["course", "distance", "going", "race_class", "race_type", "trainer", "jockey"]:  # Metadata may be missing.
        if column not in output.columns:  # Create stable schema.
            output[column] = "Unknown"  # Fill simple default.
    for column in ["draw", "official_rating", "age", "pace", "forecasted_odds", "industry_sp", "days_since_last_time_out", "course_wins", "going_wins", "distance_wins", "class_wins"]:  # Numeric context fields may be missing.
        if column not in output.columns:  # Create stable schema.
            output[column] = 0.0  # Use zero for unknown numeric context.
        output[column] = pd.to_numeric(output[column], errors="coerce").fillna(0.0)  # Clean numeric context values.
    output = add_overround_columns(output, price_column="price_t5")  # Add pre-race overround.
    output = add_shin_probabilities(output, price_column="price_t5")  # Add Shin probability.
    output = add_power_probabilities(output, price_column="price_t5")  # Add Power probability.
    output = add_drift_classification(output)  # Add movement label.
    output["pre_range_pct"] = (output["pre_max"] - output["pre_min"]) / output["pre_max"]  # Leak-free range proxy from Pre Min and Pre Max.
    output["t30_implied_prob"] = 1.0 / output["price_t30"]  # Early market probability.
    output["t10_implied_prob"] = 1.0 / output["price_t10"]  # Mid market probability.
    output["t5_implied_prob"] = 1.0 / output["price_t5"]  # Late model input probability.
    encoded = pd.get_dummies(output["drift_classification"], prefix="drift", dtype=int)  # Encode movement label.
    output = pd.concat([output, encoded], axis=1)  # Add encoded columns.
    output["event_year"] = pd.to_datetime(output["event_date"], errors="coerce").dt.year  # Year for walk-forward split.
    if "matched_volume" not in output.columns:  # The single Excel dataset has no matched-volume field.
        output["matched_volume"] = pd.NA  # Keep the absence explicit.
    output["matched_volume_for_model"] = pd.to_numeric(output["matched_volume"], errors="coerce").fillna(0.0)  # Convert unavailable volume to zero.
    output["log_matched_volume"] = (output["matched_volume_for_model"].clip(lower=1)).apply(math.log)  # Stable volume feature.
    for column in ["trainer", "jockey", "course", "going", "race_class"]:  # Context categories can be high-cardinality.
        frequency_column = f"{column}_frequency"  # Name the frequency feature.
        frequencies = output[column].fillna("Unknown").value_counts(normalize=True)  # Estimate how common each category is.
        output[frequency_column] = output[column].fillna("Unknown").map(frequencies).fillna(0.0)  # Add numeric frequency encoding.
    return output  # Return full table with features plus identifiers.


def feature_columns(dataframe: pd.DataFrame) -> list[str]:
    """Return the exact leak-free feature columns used by the model."""
    base_columns = ["overround", "margin", "t30_implied_prob", "t10_implied_prob", "t5_implied_prob", "shin_prob", "power_prob", "pre_range_pct", "field_size", "draw", "official_rating", "age", "pace", "forecasted_odds", "industry_sp", "days_since_last_time_out", "course_wins", "going_wins", "distance_wins", "class_wins", "trainer_frequency", "jockey_frequency", "course_frequency", "going_frequency", "race_class_frequency"]  # Numeric inputs only.
    columns = base_columns  # Final model inputs exclude BSP-derived steam/drift labels.
    blocked = [column for column in columns if column in LEAKAGE_COLUMNS]  # Defensive leakage check.
    if blocked:  # This should never happen.
        raise ValueError(f"Lookahead bias guard triggered. Remove leakage columns: {blocked}")  # Stop loudly.
    return columns  # Return safe feature list.


def save_features(output_file: Path = OUTPUT_FILE) -> pd.DataFrame:
    """Build and save the full feature table."""
    dataframe = load_racing_data()  # Load processed data.
    if dataframe.empty:  # Stop if ingestion has not run.
        return dataframe  # Return empty frame.
    features = build_features(dataframe)  # Build features.
    output_file.parent.mkdir(parents=True, exist_ok=True)  # Ensure output folder exists.
    features.to_csv(output_file, index=False)  # Save features for modelling and dashboard.
    print(f"Saved leak-free features to {output_file}")  # Confirm success.
    return features  # Return features for tests.


if __name__ == "__main__":
    save_features()  # Build features when run directly.
