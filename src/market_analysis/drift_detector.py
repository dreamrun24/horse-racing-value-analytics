# --- WHAT THIS FILE DOES ---
# This file labels each runner as STEAMER, DRIFTER, LATE_PLUNGE, or STABLE.
# It uses `% BSP reduction` and `% BSP inflation` when available.
# It also stores the `Pre Min` to `Pre Max` range as a price-movement proxy.

from __future__ import annotations

import pandas as pd  # Handles runner-level market data.


def classify_runner(row: pd.Series) -> str:
    """Classify one runner's pre-race price movement."""
    bsp_reduction = pd.to_numeric(row.get("pct_bsp_reduction", 0.0), errors="coerce")  # Positive means shortened into BSP.
    bsp_inflation = pd.to_numeric(row.get("pct_bsp_inflation", 0.0), errors="coerce")  # Positive means lengthened into BSP.
    bsp_reduction = 0.0 if pd.isna(bsp_reduction) else float(bsp_reduction)  # Clean missing reduction.
    bsp_inflation = 0.0 if pd.isna(bsp_inflation) else float(bsp_inflation)  # Clean missing inflation.
    if bsp_reduction >= 50.0:  # Very strong shortening into BSP.
        return "LATE_PLUNGE"  # Label the strongest steam-style move.
    if bsp_reduction >= 15.0:  # Meaningful shortening into BSP.
        return "STEAMER"  # Market support label.
    if bsp_inflation >= 15.0:  # Meaningful drift into BSP.
        return "DRIFTER"  # Market weakness label.
    return "STABLE"  # Everything else is stable.


def add_drift_classification(dataframe: pd.DataFrame) -> pd.DataFrame:
    """Add movement percentages and a drift classification column."""
    output = dataframe.copy()  # Avoid mutating caller data.
    output["move_t30_to_t5_pct"] = (output["price_t5"] - output["price_t30"]) / output["price_t30"]  # Main move.
    output["move_t5_to_t1_pct"] = (output["price_t1"] - output["price_t5"]) / output["price_t5"]  # Late move.
    output["drift_classification"] = output.apply(classify_runner, axis=1)  # Add labels.
    return output  # Return labelled data.
