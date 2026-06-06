# --- WHAT THIS FILE DOES ---
# This file loads the single Excel dataset `data/raw/Horse_Racing_Data.xlsx`.
# It drops rows where `Betfair SP` is missing and creates the `winner` target from `Place`.
# It saves clean project-ready CSV files for the rest of the modelling pipeline.

from __future__ import annotations

import re  # Cleans text fields and source column names.
from pathlib import Path  # Keeps every file path portable and safe.

import pandas as pd  # Reads Excel data and writes clean CSV files.


RAW_FILE = Path("data") / "raw" / "Horse_Racing_Data.xlsx"  # The only raw dataset used by this project.
PROCESSED_DIR = Path("data") / "processed"  # Folder where clean CSV files are written.
CLEAN_OUTPUT_FILE = PROCESSED_DIR / "races_clean.csv"  # Main clean output used by later modules.
ENRICHED_OUTPUT_FILE = PROCESSED_DIR / "races_enriched.csv"  # Same dataset with context already included.


def normalise_column_name(column_name: str) -> str:
    """Convert an Excel source column name into lowercase snake case."""
    clean_name = str(column_name).strip().lower()  # Lowercase and trim spaces.
    clean_name = clean_name.replace("%", "pct")  # Keep percentage columns readable.
    clean_name = re.sub(r"[^a-z0-9]+", "_", clean_name)  # Replace punctuation with underscores.
    clean_name = clean_name.strip("_")  # Remove edge underscores.
    return clean_name  # Return standard column name.


def normalise_horse_name(horse_name: object) -> str:
    """Create a simple key from a horse name for grouping and display safety."""
    clean_name = str(horse_name).lower().strip()  # Lowercase and trim the name.
    clean_name = re.sub(r"\([^)]*\)", "", clean_name)  # Remove suffixes such as `(IRE)` if present.
    clean_name = re.sub(r"[^a-z0-9]+", " ", clean_name)  # Keep alphanumeric tokens only.
    clean_name = re.sub(r"\s+", " ", clean_name).strip()  # Collapse repeated spaces.
    return clean_name  # Return clean horse key.


def read_excel_dataset(raw_file: Path = RAW_FILE) -> pd.DataFrame:
    """Load the single Excel dataset with helpful error handling."""
    try:
        return pd.read_excel(raw_file)  # Required instruction: read the Excel workbook from data/raw.
    except FileNotFoundError:
        print(f"Could not find {raw_file}. Copy `Horse Racing Data.xlsx` into data/raw and rename it to `Horse_Racing_Data.xlsx`.")
        return pd.DataFrame()  # Empty frame keeps scripts safe.
    except ImportError as error:
        print(f"Excel loading needs openpyxl. Run `pip install -r requirements.txt`. Details: {error}")
        return pd.DataFrame()  # Empty frame keeps scripts safe.
    except ValueError as error:
        print(f"Could not read {raw_file}: {error}")
        return pd.DataFrame()  # Empty frame keeps scripts safe.


def require_columns(dataframe: pd.DataFrame, required_columns: list[str]) -> None:
    """Raise a clear error when required dataset columns are missing."""
    missing_columns = [column for column in required_columns if column not in dataframe.columns]  # Find missing columns.
    if missing_columns:  # Stop if the workbook is not the expected dataset.
        raise ValueError(f"Missing required columns: {missing_columns}. Available columns: {list(dataframe.columns)}")


def clean_single_excel_dataset(raw_dataframe: pd.DataFrame) -> pd.DataFrame:
    """Transform the 57-column Excel dataset into the project schema."""
    dataframe = raw_dataframe.copy()  # Avoid mutating caller data.
    dataframe.columns = [normalise_column_name(column) for column in dataframe.columns]  # Standardise all column names.
    require_columns(dataframe, ["date_of_race", "track", "going", "distance", "class", "horse", "official_rating", "jockey", "trainer", "betfair_sp", "pre_min", "pre_max", "place", "runners"])  # Validate core fields.
    before_drop_count = len(dataframe)  # Count source rows before the Betfair SP filter.
    dataframe = dataframe.dropna(subset=["betfair_sp"]).copy()  # Required instruction: drop rows where Betfair SP is null.
    dropped_count = before_drop_count - len(dataframe)  # Count how many rows were removed.
    print(f"Dropped {dropped_count} rows with missing Betfair SP.")  # Make the filter visible.
    output = pd.DataFrame()  # Build a clean project table.
    output["event_date"] = pd.to_datetime(dataframe["date_of_race"], errors="coerce").dt.date.astype(str)  # Race date.
    output["event_month"] = pd.to_datetime(dataframe["date_of_race"], errors="coerce").dt.month  # Month for Jan-Mar vs Apr-May split.
    output["runner_name"] = dataframe["horse"].astype(str).str.strip()  # Horse name.
    output["horse_key"] = output["runner_name"].apply(normalise_horse_name)  # Clean horse key.
    output["course"] = dataframe["track"].astype(str).str.strip()  # Track/course context.
    output["track"] = output["course"]  # Keep both names for clarity.
    output["going"] = dataframe["going"].astype(str).str.strip()  # Ground condition.
    output["race_type"] = dataframe["type"].astype(str).str.strip() if "type" in dataframe.columns else "Unknown"  # Race type.
    output["distance"] = dataframe["distance"].astype(str).str.strip()  # Race distance.
    output["race_class"] = dataframe["class"].astype(str).str.strip()  # Race class.
    output["race_time"] = dataframe["time"].astype(str).str.strip() if "time" in dataframe.columns else ""  # Race time when available.
    output["draw"] = pd.to_numeric(dataframe["stall"], errors="coerce") if "stall" in dataframe.columns else pd.NA  # Stall/draw.
    output["official_rating"] = pd.to_numeric(dataframe["official_rating"], errors="coerce")  # Official rating.
    output["age"] = pd.to_numeric(dataframe["age"], errors="coerce") if "age" in dataframe.columns else pd.NA  # Horse age.
    output["pace"] = pd.to_numeric(dataframe["pace"], errors="coerce") if "pace" in dataframe.columns else pd.NA  # Pace score.
    output["weight"] = dataframe["weight"].astype(str) if "weight" in dataframe.columns else "Unknown"  # Weight can be text.
    output["jockey"] = dataframe["jockey"].astype(str).str.strip()  # Jockey.
    output["trainer"] = dataframe["trainer"].astype(str).str.strip()  # Trainer.
    output["headgear"] = dataframe["headgear"].astype(str).str.strip() if "headgear" in dataframe.columns else "None"  # Headgear.
    output["industry_sp"] = pd.to_numeric(dataframe["industry_sp"], errors="coerce") if "industry_sp" in dataframe.columns else pd.NA  # Industry SP.
    output["forecasted_odds"] = pd.to_numeric(dataframe["forecasted_odds"], errors="coerce") if "forecasted_odds" in dataframe.columns else pd.NA  # Forecast odds.
    output["bsp"] = pd.to_numeric(dataframe["betfair_sp"], errors="coerce")  # Betfair SP for evaluation and settlement only.
    output["pre_min"] = pd.to_numeric(dataframe["pre_min"], errors="coerce")  # Minimum pre-race price proxy.
    output["pre_max"] = pd.to_numeric(dataframe["pre_max"], errors="coerce")  # Maximum pre-race price proxy.
    output["ip_min"] = pd.to_numeric(dataframe["ip_min"], errors="coerce") if "ip_min" in dataframe.columns else pd.NA  # In-play minimum.
    output["ip_max"] = pd.to_numeric(dataframe["ip_max"], errors="coerce") if "ip_max" in dataframe.columns else pd.NA  # In-play maximum.
    output["place"] = pd.to_numeric(dataframe["place"], errors="coerce")  # Finishing position.
    output["winner"] = output["place"].eq(1).astype(int)  # Required instruction: winner is Place == 1.
    output["field_size"] = pd.to_numeric(dataframe["runners"], errors="coerce")  # Number of runners.
    output["runners"] = output["field_size"]  # Keep original concept too.
    output["tick_reduction"] = pd.to_numeric(dataframe["tick_reduction"], errors="coerce") if "tick_reduction" in dataframe.columns else pd.NA  # Tick shortening.
    output["tick_inflation"] = pd.to_numeric(dataframe["tick_inflation"], errors="coerce") if "tick_inflation" in dataframe.columns else pd.NA  # Tick drifting.
    output["pct_bsp_reduction"] = pd.to_numeric(dataframe["pct_bsp_reduction"], errors="coerce") if "pct_bsp_reduction" in dataframe.columns else pd.NA  # Steamed into BSP.
    output["pct_bsp_inflation"] = pd.to_numeric(dataframe["pct_bsp_inflation"], errors="coerce") if "pct_bsp_inflation" in dataframe.columns else pd.NA  # Drifted into BSP.
    output["days_since_last_time_out"] = pd.to_numeric(dataframe["days_since_last_time_out"], errors="coerce") if "days_since_last_time_out" in dataframe.columns else pd.NA  # Recency.
    output["course_wins"] = pd.to_numeric(dataframe["course_wins"], errors="coerce") if "course_wins" in dataframe.columns else pd.NA  # Course record.
    output["going_wins"] = pd.to_numeric(dataframe["going_wins"], errors="coerce") if "going_wins" in dataframe.columns else pd.NA  # Going record.
    output["distance_wins"] = pd.to_numeric(dataframe["distance_wins"], errors="coerce") if "distance_wins" in dataframe.columns else pd.NA  # Distance record.
    output["class_wins"] = pd.to_numeric(dataframe["class_wins"], errors="coerce") if "class_wins" in dataframe.columns else pd.NA  # Class record.
    output["price_t30"] = output["pre_max"]  # Proxy: earlier pre-race price uses Pre Max.
    output["price_t10"] = (output["pre_min"] + output["pre_max"]) / 2.0  # Proxy: midpoint of the observed pre-race range.
    output["price_t5"] = output["pre_min"]  # Proxy: later pre-race price uses Pre Min.
    output["price_t1"] = output["pre_min"]  # Leak-free late proxy; BSP is not used as a feature.
    output["matched_volume"] = pd.NA  # This Excel dataset does not include matched volume.
    race_key = output[["event_date", "course", "race_time", "distance", "race_class"]].astype(str).agg("_".join, axis=1)  # Build race identity.
    output["race_id"] = race_key.str.lower().str.replace(r"[^a-z0-9]+", "_", regex=True).str.strip("_")  # Stable race id.
    output["runner_id"] = range(1, len(output) + 1)  # Stable row-level id.
    output["price_proxy_note"] = "Pre Min/Pre Max are range proxies, not tick-by-tick Betfair prices"  # Store limitation in data.
    output = output.dropna(subset=["event_date", "runner_name", "bsp", "pre_min", "pre_max", "place"])  # Keep usable modelling rows.
    output = output[output["event_date"].ne("NaT")]  # Remove rows where date parsing failed.
    output = output[(output["bsp"] > 1.0) & (output["pre_min"] > 1.0) & (output["pre_max"] > 1.0)]  # Remove invalid odds.
    return output  # Return clean project table.


def build_clean_excel_files(raw_file: Path = RAW_FILE, clean_output_file: Path = CLEAN_OUTPUT_FILE, enriched_output_file: Path = ENRICHED_OUTPUT_FILE) -> pd.DataFrame:
    """Load the Excel dataset and save clean plus enriched project CSV files."""
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)  # Ensure output folder exists.
    raw_dataframe = read_excel_dataset(raw_file)  # Load the single source workbook.
    if raw_dataframe.empty:  # Stop gently if the workbook is unavailable.
        return raw_dataframe  # Return empty frame.
    clean_dataframe = clean_single_excel_dataset(raw_dataframe)  # Standardise the workbook.
    clean_dataframe.to_csv(clean_output_file, index=False)  # Save clean data.
    clean_dataframe.to_csv(enriched_output_file, index=False)  # Save enriched alias because context is already included.
    print(f"Saved {len(clean_dataframe)} rows to {clean_output_file} and {enriched_output_file}.")  # Confirm success.
    return clean_dataframe  # Return clean data for tests.


if __name__ == "__main__":
    build_clean_excel_files()  # Run the single-dataset loader when this file is executed directly.
