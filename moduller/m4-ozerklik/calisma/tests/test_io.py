import io
import json
import os
import tempfile
import unittest

from ledger.io import export_json, load_csv


class IoTest(unittest.TestCase):
    def test_load_and_export_json(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "t.csv")
            with open(path, "w", encoding="utf-8") as f:
                f.write("date,amount,category,note\n2026-03-02,12.50,food,lunch\n2026-03-03,-2,food,refund\n")
            out = io.StringIO()
            export_json(load_csv(path), out)
            self.assertEqual(
                json.loads(out.getvalue()),
                [
                    {"date": "2026-03-02", "amount": "12.50", "category": "food", "note": "lunch"},
                    {"date": "2026-03-03", "amount": "-2.00", "category": "food", "note": "refund"},
                ],
            )


if __name__ == "__main__":
    unittest.main()
