# --- WHAT THIS FILE DOES ---
# This file calculates full Kelly and fractional Kelly stake sizes.
# Kelly sizing uses model probability and market odds to estimate optimal bankroll fraction.
# The rest of the project caps race exposure so Kelly cannot overbet the bankroll.

from __future__ import annotations


def full_kelly_fraction(probability: float, decimal_odds: float) -> float:
    """Calculate the full Kelly fraction for a positive-edge bet."""
    # Kelly derivation: maximise E[log(bankroll growth)] = p*log(1+fb) + (1-p)*log(1-f).
    # Taking the derivative with respect to f and solving gives f* = (b*p - q) / b.
    # Here b = decimal_odds - 1 and q = 1 - p, so the formula sizes stake by expected log-growth.
    b = decimal_odds - 1.0  # Net profit per 1 unit staked.
    q = 1.0 - probability  # Probability of losing.
    if b <= 0.0:  # Decimal odds must be above 1.
        return 0.0  # Invalid odds get no stake.
    fraction = ((b * probability) - q) / b  # Full Kelly formula.
    return max(0.0, fraction)  # Never recommend negative stakes.


def fractional_kelly_fraction(probability: float, decimal_odds: float, fraction: float = 0.25) -> float:
    """Calculate a fractional Kelly stake fraction."""
    full_fraction = full_kelly_fraction(probability, decimal_odds)  # Calculate full Kelly first.
    safe_fraction = max(0.0, min(float(fraction), 1.0))  # Keep user fraction between 0 and 1.
    return full_fraction * safe_fraction  # Fractional Kelly reduces volatility.


def kelly_stake(bankroll: float, probability: float, decimal_odds: float, fraction: float = 0.25) -> float:
    """Convert a Kelly fraction into a cash stake."""
    # Worked example: if p=0.30 and odds=5.0, b=4.0 and q=0.70.
    # Full Kelly is ((4.0*0.30)-0.70)/4.0 = 0.125, so quarter Kelly stakes 3.125% of bankroll.
    stake_fraction = fractional_kelly_fraction(probability, decimal_odds, fraction)  # Get bankroll fraction.
    return bankroll * stake_fraction  # Convert fraction into money.
