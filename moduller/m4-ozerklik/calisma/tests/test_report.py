import unittest
from datetime import date

from ledger.models import Transaction, format_cents
from ledger.report import category_totals, monthly_report


def t(day: str, cents: int, category: str) -> Transaction:
    y, m, d = map(int, day.split("-"))
    return Transaction(date(y, m, d), cents, category)


class FormatTest(unittest.TestCase):
    def test_format_cents(self):
        self.assertEqual(format_cents(1250), "12.50")
        self.assertEqual(format_cents(-305), "-3.05")
        self.assertEqual(format_cents(7), "0.07")


class ReportTest(unittest.TestCase):
    def test_category_totals(self):
        data = [t("2026-03-02", 500, "food"), t("2026-03-05", 250, "food"), t("2026-03-07", 1000, "rent")]
        self.assertEqual(category_totals(data), {"food": 750, "rent": 1000})

    def test_monthly_report(self):
        data = [t("2026-03-02", 500, "food"), t("2026-03-15", 1000, "rent"), t("2026-04-01", 99, "food")]
        self.assertEqual(
            monthly_report(data, 2026, 3),
            "Report 2026-03\n  food               5.00\n  rent              10.00\n  TOTAL             15.00",
        )


if __name__ == "__main__":
    unittest.main()
