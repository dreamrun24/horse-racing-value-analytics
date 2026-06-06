# Horse Racing Value Analytics

This project analyses one real UK horse racing workbook: `Horse_Racing_Data.xlsx`. The file contains January-May 2024 GB racing rows with exchange SP, Pre Min, Pre Max, Industry SP, forecast odds, BSP movement fields, race context, trainer, jockey, official rating, course/going/distance/class history, and finishing position. The dashboard presents the data pipeline, probability modelling, value detection, and trading simulation in an interactive format.

## Architecture
```text
data/raw/Horse_Racing_Data.xlsx
              |
              v
src/ingestion/excel_data_loader.py
              |
              v
data/processed/races_clean.csv
data/processed/races_enriched.csv
              |
              v
Probability -> Market Analysis -> Modelling -> Risk -> Dashboard
```

## Installation
1. Install Python 3.11.
2. Open a terminal in this project folder.
3. Run `python -m venv .venv`.
4. Run `.venv\Scripts\Activate.ps1` on Windows PowerShell.
5. Run `pip install -r requirements.txt`.

## Data Setup
> MANUAL STEP:
1. Copy `Horse Racing Data.xlsx` into `data/raw/`.
2. Rename it to `Horse_Racing_Data.xlsx`.
3. Do not use `Horse_Racing_Results.CSV`; it is not part of this project and is not joined anywhere.

## Important Data Notes
1. The workbook is loaded with `pd.read_excel(Path("data") / "raw" / "Horse_Racing_Data.xlsx")`.
2. Rows where exchange SP is missing are dropped before modelling.
3. The target is `winner = (Place == 1).astype(int)`.
4. `Pre Min` and `Pre Max` are pre-race price range proxies, not tick-by-tick exchange prices.
5. `% BSP reduction` is treated as evidence that a horse steamed into BSP.
6. `% BSP inflation` is treated as evidence that a horse drifted into BSP.
7. The model uses a chronological split: train on January-March 2024, test on April-May 2024.
8. BSP is kept for evaluation and settlement only; it is not used as a model input.
9. The workbook does not include matched volume, so liquidity filtering is not applied.

## Field Glossary
- `GB`: Great Britain racing.
- `SP`: Starting price, meaning the final available price around the start of the race.
- `Exchange SP`: The exchange starting price recorded in the workbook.
- `BSP`: Starting-price field used for settlement and post-race evaluation.
- `Pre Min`: Lowest recorded pre-race price in the workbook.
- `Pre Max`: Highest recorded pre-race price in the workbook.
- `Industry SP`: Traditional industry starting price.
- `Forecast odds`: Pre-race forecast price.
- `% BSP reduction`: Percentage price shortening into BSP, used as a steam indicator.
- `% BSP inflation`: Percentage price lengthening into BSP, used as a drift indicator.
- `Official rating`: Handicap rating assigned to the horse.
- `Course/going/distance/class history`: Previous wins under similar race conditions.

## How To Run The Pipeline
1. Run `python src/ingestion/excel_data_loader.py`.
2. Run `python src/ingestion/form_data_loader.py`.
3. Run `python src/modelling/feature_engineering.py`.
4. Run `python src/modelling/fair_value_model.py`.
5. Run `python src/modelling/model_evaluation.py`.
6. Run `python src/risk/book_simulator.py`.

## How To Run The Dashboard
Run `streamlit run src/dashboard/app.py`.

## Data Citation
Dataset: `Horse_Racing_Data.xlsx`, 34,255 rows of real GB horse racing from January-May 2024.
