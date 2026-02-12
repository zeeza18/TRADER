"""Helper utility functions."""

from datetime import datetime, timedelta
from decimal import Decimal
from typing import Any

import pytz

# Indian timezone
IST = pytz.timezone("Asia/Kolkata")


def format_currency(amount: float | Decimal, symbol: str = "Rs.") -> str:
    """Format amount as Indian currency."""
    if isinstance(amount, Decimal):
        amount = float(amount)

    if abs(amount) >= 10_000_000:  # 1 crore
        return f"{symbol}{amount / 10_000_000:.2f} Cr"
    elif abs(amount) >= 100_000:  # 1 lakh
        return f"{symbol}{amount / 100_000:.2f} L"
    else:
        return f"{symbol}{amount:,.2f}"


def format_percentage(value: float, decimals: int = 2) -> str:
    """Format value as percentage with sign."""
    sign = "+" if value > 0 else ""
    return f"{sign}{value:.{decimals}f}%"


def calculate_change(current: float, previous: float) -> dict[str, float]:
    """Calculate absolute and percentage change."""
    if previous == 0:
        return {"absolute": 0, "percentage": 0}

    absolute = current - previous
    percentage = (absolute / previous) * 100

    return {
        "absolute": round(absolute, 2),
        "percentage": round(percentage, 2),
    }


def is_market_hours(dt: datetime | None = None) -> bool:
    """Check if given time is during Indian stock market hours."""
    if dt is None:
        dt = datetime.now(IST)
    elif dt.tzinfo is None:
        dt = IST.localize(dt)
    else:
        dt = dt.astimezone(IST)

    # Check weekday (Monday = 0, Friday = 4)
    if dt.weekday() > 4:
        return False

    # Market hours: 9:15 AM to 3:30 PM IST
    market_open = dt.replace(hour=9, minute=15, second=0, microsecond=0)
    market_close = dt.replace(hour=15, minute=30, second=0, microsecond=0)

    return market_open <= dt <= market_close


def get_next_market_open(dt: datetime | None = None) -> datetime:
    """Get the next market opening time."""
    if dt is None:
        dt = datetime.now(IST)
    elif dt.tzinfo is None:
        dt = IST.localize(dt)
    else:
        dt = dt.astimezone(IST)

    # Start with today's opening time
    next_open = dt.replace(hour=9, minute=15, second=0, microsecond=0)

    # If we're past today's open, move to tomorrow
    if dt >= next_open:
        next_open += timedelta(days=1)

    # Skip weekends
    while next_open.weekday() > 4:
        next_open += timedelta(days=1)

    return next_open


def parse_indian_number(text: str) -> float:
    """Parse Indian formatted number (with lakhs/crores)."""
    text = text.strip().upper().replace(",", "").replace("Rs.", "")

    multiplier = 1
    if text.endswith("CR") or text.endswith("CRORE"):
        multiplier = 10_000_000
        text = text.replace("CR", "").replace("CRORE", "")
    elif text.endswith("L") or text.endswith("LAKH"):
        multiplier = 100_000
        text = text.replace("L", "").replace("LAKH", "")
    elif text.endswith("K"):
        multiplier = 1_000
        text = text.replace("K", "")

    return float(text.strip()) * multiplier


def chunk_list(lst: list, chunk_size: int) -> list[list]:
    """Split a list into chunks of specified size."""
    return [lst[i:i + chunk_size] for i in range(0, len(lst), chunk_size)]


def safe_divide(numerator: float, denominator: float, default: float = 0.0) -> float:
    """Safely divide two numbers, returning default if denominator is zero."""
    if denominator == 0:
        return default
    return numerator / denominator


def truncate_string(s: str, max_length: int = 100, suffix: str = "...") -> str:
    """Truncate string to max length with suffix."""
    if len(s) <= max_length:
        return s
    return s[: max_length - len(suffix)] + suffix
