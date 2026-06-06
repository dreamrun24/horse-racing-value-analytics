# --- WHAT THIS FILE DOES ---
# This file trains a logistic regression model to predict runner win probability.
# It uses chronological validation by training on Jan-Mar 2024 and testing on Apr-May 2024.
# It saves predictions with model fair value odds equal to 1 divided by predicted probability.

from __future__ import annotations

import sys  # Lets this nested script import the local `src` package when run directly.
from pathlib import Path  # Uses safe project paths.

import joblib  # Saves the fitted model.
import numpy as np  # Handles numeric clipping.
import pandas as pd  # Handles feature data.
from sklearn.linear_model import LogisticRegression  # Simple interpretable fair value model.
from sklearn.pipeline import Pipeline  # Combines scaler and model cleanly.
from sklearn.preprocessing import StandardScaler  # Scales numeric inputs for logistic regression.

PROJECT_ROOT = Path(__file__).resolve().parents[2]  # Resolve the project root folder.
if str(PROJECT_ROOT) not in sys.path:  # Check whether Python can already see the project root.
    sys.path.insert(0, str(PROJECT_ROOT))  # Add the project root for direct script execution.

from src.modelling.feature_engineering import feature_columns, save_features  # Reuse feature builder.


FEATURE_FILE = Path("data") / "processed" / "features.csv"  # Feature input.
PREDICTIONS_FILE = Path("data") / "processed" / "model_predictions.csv"  # Prediction output.
MODEL_FILE = Path("models") / "fair_value_logistic_regression.joblib"  # Saved model.


def load_features() -> pd.DataFrame:
    """Load feature data, creating it first if needed."""
    try:
        return pd.read_csv(FEATURE_FILE)  # Load existing features.
    except FileNotFoundError:
        print("Feature file not found. Building features now.")
        return save_features()  # Build features from processed data.


def train_walk_forward_model(dataframe: pd.DataFrame) -> tuple[Pipeline, pd.DataFrame]:
    """Train on Jan-Mar 2024 rows and predict only on Apr-May 2024 rows."""
    if dataframe.empty:  # Cannot train without real data.
        raise ValueError("No feature data available. Parse the racing workbook first.")  # Helpful failure.
    columns = feature_columns(dataframe)  # Get leak-free model inputs.
    event_dates = pd.to_datetime(dataframe["event_date"], errors="coerce")  # Parse dates for chronological split.
    train_mask = event_dates.dt.month.isin([1, 2, 3])  # Train on January, February, and March 2024.
    test_mask = event_dates.dt.month.isin([4, 5])  # Test on April and May 2024.
    if not train_mask.any() or not test_mask.any():  # Real project needs both periods.
        raise ValueError("Chronological validation needs Jan-Mar 2024 training rows and Apr-May 2024 test rows.")  # Clear guidance.
    model = Pipeline(
        steps=[
            ("scaler", StandardScaler()),  # Scale numeric features.
            ("logistic_regression", LogisticRegression(max_iter=1000)),  # Predict win probability without artificial class rebalancing.
        ]
    )
    x_train = dataframe.loc[train_mask, columns].fillna(0.0)  # Training features only.
    y_train = dataframe.loc[train_mask, "winner"].astype(int)  # Training target.
    x_test = dataframe.loc[test_mask, columns].fillna(0.0)  # Test features only.
    predictions = dataframe.loc[test_mask].copy()  # Keep identifiers and prices for evaluation.
    model.fit(x_train, y_train)  # Fit the fair value model.
    predictions["model_prob"] = model.predict_proba(x_test)[:, 1]  # Predicted win probability.
    predictions["model_prob"] = predictions["model_prob"].clip(0.000001, 0.999999)  # Avoid divide by zero.
    predictions["model_fair_value"] = (1.0 / predictions["model_prob"]).clip(upper=1000.0)  # Decimal fair odds capped for readable reports.
    predictions["market_odds"] = predictions["bsp"]  # Use Betfair SP as the backtest execution/settlement price.
    predictions["market_bsp"] = predictions["bsp"]  # Keep BSP for post-race analysis only.
    return model, predictions  # Return model and test predictions.


def save_model_and_predictions() -> pd.DataFrame:
    """Train the model and save predictions plus the fitted pipeline."""
    dataframe = load_features()  # Load or build features.
    model, predictions = train_walk_forward_model(dataframe)  # Train and predict.
    MODEL_FILE.parent.mkdir(parents=True, exist_ok=True)  # Ensure model folder exists.
    PREDICTIONS_FILE.parent.mkdir(parents=True, exist_ok=True)  # Ensure data folder exists.
    joblib.dump(model, MODEL_FILE)  # Save fitted model.
    predictions.to_csv(PREDICTIONS_FILE, index=False)  # Save predictions for dashboard and risk.
    print(f"Saved model to {MODEL_FILE} and predictions to {PREDICTIONS_FILE}")  # Confirm success.
    return predictions  # Return predictions for tests.


if __name__ == "__main__":
    save_model_and_predictions()  # Train when run directly.
