"""Rarity condition for POCP initialization."""

MIN_INITIALIZATION_SCORE_CENTI_BITS = 4000


def meets_initialization_rarity(score_centi_bits: int) -> bool:
    """Check the rarity condition on an integer score from the rarity model."""
    return score_centi_bits >= MIN_INITIALIZATION_SCORE_CENTI_BITS
