# --- WHAT THIS FILE DOES ---
# This file calculates weighted average price from price-size ladders.
# Weighted average price is useful when several matched prices are present.
# The formula is sum(price * size) divided by sum(size).

from __future__ import annotations

from typing import Iterable  # Type hint for ladder rows.

import pandas as pd  # Optional helper for dataframe columns.


def weighted_average_price(price_size_rows: Iterable[tuple[float, float]] | list[list[float]]) -> float | None:
    """Calculate weighted average price from `(price, size)` rows."""
    total_size = 0.0  # Total money matched.
    weighted_sum = 0.0  # Sum of price times matched size.
    for row in price_size_rows:  # Process every ladder row.
        if len(row) < 2:  # Ignore malformed rows.
            continue  # Move to the next row.
        price = float(row[0])  # Decimal price.
        size = float(row[1])  # Matched amount.
        total_size += size  # Add to total matched size.
        weighted_sum += price * size  # Add weighted contribution.
    if total_size == 0.0:  # Cannot divide by zero.
        return None  # No WAP is available.
    return weighted_sum / total_size  # Weighted average price formula.


def add_wap_column(dataframe: pd.DataFrame, ladder_column: str, output_column: str) -> pd.DataFrame:
    """Add a weighted average price column from a ladder column."""
    output = dataframe.copy()  # Avoid mutating caller data.
    output[output_column] = output[ladder_column].apply(weighted_average_price)  # Calculate row-level WAP.
    return output  # Return enriched table.
