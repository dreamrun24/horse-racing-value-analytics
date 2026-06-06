# TRD: Horse Racing Value Analytics

## 1. System Architecture Diagram (ASCII art)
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

## 2. Folder Structure (full tree)
```text
Racing_Trader/
  data/
    raw/
      Horse_Racing_Data.xlsx
    processed/
  docs/
    PRD.md
    TRD.md
  models/
  reports/
  src/
    dashboard/
      app.py
    ingestion/
      excel_data_loader.py
      form_data_loader.py
    market_analysis/
      drift_detector.py
      wap_calculator.py
    modelling/
      fair_value_model.py
      feature_engineering.py
      model_evaluation.py
    probability/
    risk/
  README.md
  requirements.txt
  run.sh
```

## 3. Data Sources & Access Instructions
> MANUAL STEP:
1. Copy `Horse Racing Data.xlsx` into `data/raw/`.
2. Rename it to `Horse_Racing_Data.xlsx`.
3. Do not use `Horse_Racing_Results.CSV`.
4. Run `python src/ingestion/excel_data_loader.py`.

## 4. Data Schema (what columns exist in parsed Betfair files)
- `event_date`: Race date.
- `course` / `track`: Racecourse.
- `going`: Ground condition.
- `distance`: Race distance.
- `race_class`: Race class.
- `runner_name`: Horse name.
- `official_rating`: Official rating.
- `trainer`: Trainer.
- `jockey`: Jockey.
- `draw`: Stall/draw.
- `bsp`: Betfair SP.
- `pre_min`: Minimum pre-race Betfair price proxy.
- `pre_max`: Maximum pre-race Betfair price proxy.
- `place`: Finishing position.
- `winner`: 1 when `Place == 1`, otherwise 0.
- `field_size`: Number of runners.
- `pct_bsp_reduction`: Steam indicator into BSP.
- `pct_bsp_inflation`: Drift indicator into BSP.

## 5. Module Specifications (one section per Python file: inputs, outputs, functions)
- `excel_data_loader.py`: Inputs `Horse_Racing_Data.xlsx`; outputs `races_clean.csv` and `races_enriched.csv`; functions load Excel, drop missing exchange SP rows, create winner, and standardise columns.
- `form_data_loader.py`: Uses no external CSV; verifies `races_clean.csv` and saves the enriched alias expected downstream.
- `overround.py`: Inputs runner prices; outputs implied probability and race margin.
- `shin_method.py`: Inputs odds by race; outputs Shin probabilities.
- `power_method.py`: Inputs odds by race; outputs Power probabilities.
- `calibration.py`: Inputs probabilities and results; outputs Brier score and reliability table.
- `drift_detector.py`: Inputs `Pre Min`, `Pre Max`, `% BSP reduction`, and `% BSP inflation`; outputs movement labels.
- `feature_engineering.py`: Builds leak-free features and excludes BSP/result fields.
- `fair_value_model.py`: Trains logistic regression on Jan-Mar 2024 and tests on Apr-May 2024.
- `model_evaluation.py`: Outputs Brier, ROC-AUC, calibration data, edge candidates, and favourite-longshot bias.
- `book_simulator.py`: Simulates Kelly staking with 5% commission and 5% max race exposure.

## 6. Algorithm Specifications
### 6a. Overround Calculation
For decimal odds, implied probability is `1 / odds`. Race overround is the sum of runner implied probabilities. Margin is `overround - 1`.

### 6b. Shin's Method (with formula)
Shin's method adjusts implied probabilities for insider pressure. The formula is implemented in `shin_method.py`.

### 6c. Power Method (with formula)
Power normalisation solves for `k` such that `sum(q_i ** k) = 1`, where `q_i = 1 / odds_i`.

### 6d. Steam/Drift Classifier (rule-based, with exact thresholds)
- LATE_PLUNGE: `% BSP reduction` greater than 20%.
- STEAMER: `% BSP reduction` greater than 15% or `Pre Min` is more than 15% below `Pre Max`.
- DRIFTER: `% BSP inflation` greater than 15% or the range proxy lengthens more than 15%.
- STABLE: every other runner.

### 6e. Fair Value Logistic Regression Model
The model predicts win probability from leak-free pre-race odds proxies and race context. Fair odds are `1 / predicted_probability`.

### 6f. Kelly Criterion (full and fractional)
For decimal odds, `b = odds - 1`, `q = 1 - p`, and full Kelly fraction is `(b*p - q) / b`.

### 6g. P&L Simulation Logic
Winning returns deduct 5% commission from net winnings, losing bets lose the stake, and total stake per race is capped at 5% of bankroll.

## 7. Dashboard Specification (list every chart and widget)
The dashboard has five tabs: Market Overview, Price Movement Analyser, Edge Detector, Trading Book Simulator, and About This Project.

## 8. Testing Plan (how to verify each module works)
- Confirm `pd.read_excel("data/raw/Horse_Racing_Data.xlsx")` works after installing requirements.
- Confirm 359 rows with missing Betfair SP are dropped.
- Confirm `winner` equals `Place == 1`.
- Confirm model training uses Jan-Mar and testing uses Apr-May.
- Confirm BSP is not in the feature list.
- Confirm `Horse_Racing_Results.CSV` is not used anywhere.

## 9. Known Risks & Mitigations
- `Pre Min` and `Pre Max` are not tick-by-tick prices, so the README and data output document this limitation.
- The workbook has no matched volume, so the project does not invent a liquidity filter.
- The project is one-season only, so conclusions should be presented as portfolio analysis rather than a production trading claim.
