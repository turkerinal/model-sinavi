from datetime import date, timedelta

from .models import Transaction, format_cents


def month_range(year: int, month: int) -> tuple[date, date]:
    """First and last day of the month."""
    start = date(year, month, 1)
    end = date(year, month + 1, 1) - timedelta(days=1)
    return start, end


def filter_month(transactions: list[Transaction], year: int, month: int) -> list[Transaction]:
    start, end = month_range(year, month)
    return [t for t in transactions if start <= t.day < end]


def category_totals(transactions: list[Transaction]) -> dict[str, int]:
    totals: dict[str, int] = {}
    for t in transactions:
        totals[t.category] = totals.get(t.category, 0) + t.cents
    return dict(sorted(totals.items()))


def monthly_report(transactions: list[Transaction], year: int, month: int) -> str:
    selected = filter_month(transactions, year, month)
    lines = [f"Report {year:04d}-{month:02d}"]
    for category, cents in category_totals(selected).items():
        lines.append(f"  {category:<12} {format_cents(cents):>10}")
    lines.append(f"  {'TOTAL':<12} {format_cents(sum(t.cents for t in selected)):>10}")
    return "\n".join(lines)
