import csv
import json
from datetime import date
from typing import IO

from .models import Transaction, format_cents, parse_amount


def parse_date(text: str) -> date:
    year, month, day = (int(p) for p in text.strip().split("-"))
    return date(year, month, day)


def load_csv(path: str) -> list[Transaction]:
    """Read transactions from a CSV file with the header date,amount,category,note."""
    with open(path, newline="", encoding="utf-8") as f:
        return [
            Transaction(parse_date(r["date"]), parse_amount(r["amount"]), r["category"].strip(), r.get("note") or "")
            for r in csv.DictReader(f)
        ]


def to_record(t: Transaction) -> dict[str, str]:
    return {"date": t.day.isoformat(), "amount": format_cents(t.cents), "category": t.category, "note": t.note}


def export_json(transactions: list[Transaction], out: IO[str]) -> None:
    json.dump([to_record(t) for t in transactions], out, indent=2, ensure_ascii=False)
    out.write("\n")
