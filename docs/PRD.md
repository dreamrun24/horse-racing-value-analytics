# PRD: Horse Racing Value Analytics

## 1. Problem Statement
Racing analysts need to understand whether horse racing odds are efficient before the off, especially when runners shorten or drift. This project builds an interview-ready framework that parses the supplied real GB racing Excel workbook, converts odds into fair probabilities, detects pre-race price movement patterns, models fair value, and simulates a risk-managed trading book.

## 2. Goals & Success Metrics
- Build a reproducible project using only `Horse_Racing_Data.xlsx`.
- Produce clean runner-level racing data with `Pre Min`, `Pre Max`, Betfair SP, winner flags, and race context.
- Compare raw implied probabilities against Shin and Power normalised probabilities.
- Classify runners into STEAMER, DRIFTER, LATE_PLUNGE, and STABLE groups.
- Train a chronological fair value model using January-March 2024 data and test only on April-May 2024 data.
- Simulate a trading book with Kelly sizing, a 5% race-level exposure cap, and 5% commission.
- Present the full workflow in a Streamlit dashboard suitable for interviews.

## 3. Target User (me, as a trader trainee)
The target user is a trainee racing trader who wants to demonstrate exchange-market awareness, quantitative thinking, Python skill, and practical risk control. The project should be easy to explain to non-technical interviewers while still showing enough technical depth for data and trading specialists.

## 4. Features (list all features with MoSCoW priority: Must/Should/Could/Won't)
- Must: Manual instructions for placing `Horse_Racing_Data.xlsx` into `data/raw`.
- Must: Loader for the Excel workbook columns including `Betfair SP`, `Pre Min`, and `Pre Max`.
- Must: Use race context already present in the workbook, including course, going, class, draw, trainer, jockey, and official rating.
- Must: Clean runner-level dataset saved to `data/processed/races_clean.csv`.
- Must: Overround, Shin probability, and Power probability calculations.
- Must: Rule-based steam and drift classifier.
- Must: Logistic regression fair value model with no BSP input leakage.
- Must: Chronological validation: train on January-March 2024, test on April-May 2024 only.
- Must: Clearly document that matched volume is unavailable in the supplied workbook, so no liquidity filter is invented.
- Must: Kelly staking, 5% max race exposure, and 5% commission.
- Must: Streamlit dashboard with five tabs and seven charts.
- Should: Clear documentation that `Pre_Min` and `Pre_Max` are movement proxies rather than tick-by-tick prices.
- Should: Calibration, ROC-AUC, and favourite-longshot bias analysis.
- Should: Beginner-friendly comments and docstrings.
- Could: Export model predictions and trading reports as CSV files.
- Could: Add screenshots to the README after running the dashboard.
- Won't: Use synthetic or fake market data.
- Won't: Place real bets or connect to any live trading API.

## 5. User Stories (at least 8, written as "As a trader, I want to... so that...")
- As a trader, I want to parse real racing odds data so that my analysis is based on actual market behaviour.
- As a trader, I want to see the overround by race so that I can understand market margin and efficiency.
- As a trader, I want to normalise implied probabilities so that I can compare runners on a fairer basis.
- As a trader, I want to identify steamers and drifters so that I can study meaningful pre-race market moves.
- As a trader, I want to merge race metadata so that model features include context such as class, field size, going, and distance.
- As a trader, I want a fair value model so that I can compare market price with estimated true price.
- As a trader, I want walk-forward validation so that my model evaluation resembles real trading conditions.
- As a trader, I want Kelly-based staking with caps so that the simulation respects bankroll risk.
- As a trader, I want commission included so that P&L is realistic.
- As a trader, I want a dashboard so that interviewers can quickly understand the project.

## 6. Out of Scope
- Live Betfair API betting or order placement.
- Automated scraping of paid data.
- Synthetic sample data generation for model claims.
- Complex deep learning models.
- Exotic packages outside the project constraints.
- Guaranteed profitable trading strategy claims.

## 7. Assumptions & Constraints
- The user places `Horse_Racing_Data.xlsx` in `data/raw`.
- The project uses one real GB racing workbook and does not generate synthetic rows.
- `Pre Min` and `Pre Max` are proxies because the workbook does not provide tick-by-tick ladders.
- `Horse_Racing_Results.CSV` is explicitly not used.
- File paths use `pathlib.Path`.
- Core packages are pinned in `requirements.txt`.
- The model never uses BSP, final result, or future-only columns as training inputs.
- Edge claims do not use a matched-volume filter because the supplied workbook does not contain matched volume.

## 8. Timeline (Day 1 / Day 2 breakdown)
Day 1 covers data download, Betfair parsing, Racing API enrichment, overround, Shin probabilities, Power probabilities, calibration basics, weighted average prices, and steam/drift classification.

Day 2 covers feature engineering, walk-forward logistic regression, fair value odds, model evaluation, favourite-longshot bias analysis, Kelly staking, book simulation, drawdown analysis, Streamlit dashboard, and final README polish.
