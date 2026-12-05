MAX_MONEY_MINOR = 10_000_000_000
MAX_DAILY_RATE_MINOR = 10_000_000


def round_minor(numerator: int, denominator: int) -> int:
    """Round a nonnegative fraction of a kopiyka half up."""
    return (2 * numerator + denominator) // (2 * denominator)
