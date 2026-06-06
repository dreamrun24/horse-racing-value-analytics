# --- WHAT THIS FILE DOES ---
# This file no longer joins an external CSV because the project now uses one Excel dataset only.
# It verifies that `data/processed/races_clean.csv` exists and copies it to `races_enriched.csv`.
# The Excel dataset already contains course, going, class, draw, trainer, jockey, and official rating.

from __future__ import annotations

from pathlib import Path  # Uses portable paths instead of raw strings.

import pandas as pd  # Reads and writes the project CSV files.


CLEAN_INPUT_FILE = Path("data") / "processed" / "races_clean.csv"  # Clean output from the Excel loader.
ENRICHED_OUTPUT_FILE = Path("data") / "processed" / "races_enriched.csv"  # Enriched output expected by later modules.


def load_clean_excel_data(input_file: Path = CLEAN_INPUT_FILE) -> pd.DataFrame:
    """Load the clean single-dataset CSV with helpful error handling."""
    try:
        return pd.read_csv(input_file)  # Load the clean Excel-derived data.
    except FileNotFoundError:
        print(f"Could not find {input_file}. Run src/ingestion/excel_data_loader.py first.")
        return pd.DataFrame()  # Empty frame avoids a hard crash.
    except pd.errors.ParserError as error:
        print(f"Could not read {input_file}: {error}")
        return pd.DataFrame()  # Empty frame keeps the script predictable.


def enrich_with_form_data(input_file: Path = CLEAN_INPUT_FILE, output_file: Path = ENRICHED_OUTPUT_FILE) -> pd.DataFrame:
    """Save the clean Excel dataset as the enriched dataset used downstream."""
    dataframe = load_clean_excel_data(input_file)  # Load clean data.
    if dataframe.empty:  # Stop if the Excel loader has not run.
        return dataframe  # Return empty frame.
    output_file.parent.mkdir(parents=True, exist_ok=True)  # Ensure processed folder exists.
    dataframe.to_csv(output_file, index=False)  # Save enriched alias.
    print("No external CSV was used; the single Excel dataset already contains race context.")
    print(f"Saved enriched single-dataset file to {output_file}.")
    return dataframe  # Return data for tests.


if __name__ == "__main__":
    enrich_with_form_data()  # Run pass-through enrichment when executed directly.
