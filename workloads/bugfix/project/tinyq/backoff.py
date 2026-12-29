"""Retry delays."""


def delay(attempt, base=2.0, factor=2.0, cap=300.0):
    """Seconds to wait before retry number `attempt`."""
    if attempt < 1:
        raise ValueError("attempt starts at 1")
    return min(cap, base * factor ** attempt)
