import argparse
import sys

from .io import export_json, load_csv
from .report import filter_month, monthly_report


def parse_month(text: str) -> tuple[int, int]:
    year, month = text.split("-")
    return int(year), int(month)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="ledger", description="Personal ledger tools.")
    sub = parser.add_subparsers(dest="command", required=True)

    report = sub.add_parser("report", help="print the category totals of one month")
    report.add_argument("file", help="transactions CSV file")
    report.add_argument("--month", required=True, help="month as YYYY-MM")

    export = sub.add_parser("export-json", help="export transactions as JSON")
    export.add_argument("file", help="transactions CSV file")
    export.add_argument("--month", help="only export this month (YYYY-MM)")
    export.add_argument("-o", "--output", help="output file (default: standard output)")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    transactions = load_csv(args.file)
    if args.command == "report":
        year, month = parse_month(args.month)
        print(monthly_report(transactions, year, month))
        return 0
    if args.command == "export-json":
        if args.month:
            transactions = filter_month(transactions, *parse_month(args.month))
        if args.output:
            with open(args.output, "w", encoding="utf-8") as f:
                export_json(transactions, f)
        else:
            export_json(transactions, sys.stdout)
        return 0
    return 2
