# --- WHAT THIS FILE DOES ---
# This file simulates a racing trading book across up to 500 races.
# It stakes with fractional Kelly, caps total race exposure at 5% of bankroll,
# and deducts 5% commission from winning net profits.

from __future__ import annotations

import sys  # Lets this nested script import the local `src` package when run directly.
from pathlib import Path  # Uses safe paths.

import pandas as pd  # Handles bet and bankroll tables.

PROJECT_ROOT = Path(__file__).resolve().parents[2]  # Resolve the project root folder.
if str(PROJECT_ROOT) not in sys.path:  # Check whether Python can already see the project root.
    sys.path.insert(0, str(PROJECT_ROOT))  # Add the project root for direct script execution.

from src.modelling.model_evaluation import add_edge_columns, load_predictions  # Reuse edge logic.
from src.risk.kelly_sizing import kelly_stake  # Reuse Kelly calculation.


OUTPUT_FILE = Path("reports") / "book_simulation.csv"  # Simulation report path.
COMMISSION_RATE = 0.05  # Commission on net winnings.
MAX_RACE_EXPOSURE = 0.05  # Hard cap: never stake more than 5% of bankroll on one race.
MAX_RUNNER_EXPOSURE = 0.005  # Hard cap: never stake more than 0.5% of bankroll on one runner.


def settle_bet(stake: float, odds: float, winner: int) -> float:
    """Calculate one bet's profit or loss after commission."""
    if int(winner) == 1:  # Winning bet.
        gross_profit = stake * (odds - 1.0)  # Net profit before commission.
        commission = gross_profit * COMMISSION_RATE  # Deduct 5% from winnings.
        return gross_profit - commission  # Net winning P&L.
    return -stake  # Losing bet loses the stake.


def simulate_book(starting_bankroll: float = 1000.0, kelly_fraction: float = 0.25, max_races: int = 500) -> pd.DataFrame:
    """Simulate a commission-aware trading book over race-level value candidates."""
    predictions = add_edge_columns(load_predictions())  # Load model predictions and edge flags.
    candidates = predictions[predictions["is_value_bet"]].copy()  # Value bets only; matched volume is unavailable in the Excel dataset.
    race_ids = candidates["race_id"].drop_duplicates().head(max_races).tolist()  # Limit to first 500 races.
    bankroll = float(starting_bankroll)  # Current bankroll.
    records: list[dict[str, float | str]] = []  # Stores race-level results.
    for race_number, race_id in enumerate(race_ids, start=1):  # Simulate race by race.
        race = candidates[candidates["race_id"] == race_id].copy()  # Candidate bets in this race.
        max_race_stake = bankroll * MAX_RACE_EXPOSURE  # Hard exposure cap for this race.
        race["raw_stake"] = race.apply(lambda row: min(kelly_stake(bankroll, row["model_prob"], row["market_odds"], kelly_fraction), bankroll * MAX_RUNNER_EXPOSURE), axis=1)  # Kelly stakes capped per runner.
        total_raw_stake = race["raw_stake"].sum()  # Total uncapped stake.
        scale = min(1.0, max_race_stake / total_raw_stake) if total_raw_stake > 0 else 0.0  # Scale down if needed.
        race["stake"] = race["raw_stake"] * scale  # Apply 5% race exposure cap.
        race["pnl"] = race.apply(lambda row: settle_bet(row["stake"], row["market_odds"], row["winner"]), axis=1)  # Settle each bet.
        race_pnl = float(race["pnl"].sum())  # Race-level P&L.
        bankroll += race_pnl  # Update bankroll after the race.
        records.append(
            {
                "race_number": race_number,
                "race_id": race_id,
                "race_stake": float(race["stake"].sum()),
                "race_pnl": race_pnl,
                "bankroll": bankroll,
                "commission_rate": COMMISSION_RATE,
            }
        )
    simulation = pd.DataFrame(records)  # Convert records to table.
    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)  # Ensure reports folder exists.
    simulation.to_csv(OUTPUT_FILE, index=False)  # Save simulation.
    print(f"Saved commission-aware book simulation to {OUTPUT_FILE}")  # Confirm success.
    return simulation  # Return table for dashboard.


if __name__ == "__main__":
    simulate_book()  # Run default simulation when executed directly.
