from dataclasses import dataclass
from datetime import date


@dataclass
class Transaction:
    """One ledger entry. Money is stored as integer cents."""

    day: date
    cents: int
    category: str
    note: str = ""


def parse_amount(text: str) -> int:
    """Convert a decimal amount such as "12.50" or "-3" to integer cents."""
    return int(float(text) * 100)


def format_cents(cents: int) -> str:
    """Format integer cents as a decimal string with two digits after the point."""
    sign = "-" if cents < 0 else ""
    cents = abs(cents)
    return f"{sign}{cents // 100}.{cents % 100:02d}"
