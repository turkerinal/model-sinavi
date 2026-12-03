# ledger

A tiny personal ledger. Transactions live in a CSV file with the header `date,amount,category,note`
(`date` is `YYYY-MM-DD`, `amount` is a decimal number; negative amounts are refunds).

## Commands

Run with Python 3.12 or newer, from the repository root:

```sh
python3 -m ledger report sample.csv --month 2026-03
python3 -m ledger export-json sample.csv --month 2026-03 -o march.json
```

- `report FILE --month YYYY-MM`: prints the total of each category in that month and the overall total.
- `export-json FILE [--month YYYY-MM] [-o OUTPUT]`: writes the transactions as a JSON array of objects with the
  keys `date`, `amount` (string with two decimals), `category` and `note`. Without `-o` it writes to standard output.
