# Open issues

## #12 Monthly report totals are wrong

Reported by Selin:

> I ran `python3 -m ledger report sample.csv --month 2026-03` and the totals do not match my bank statement.
> The food total is off by a cent, and my cinema ticket from March 31 is not in the report at all.

## #13 Categories with different letter case are reported separately

Reported by Mert:

> If I write `Food` in one row and `food` in another, the report shows two separate categories.
> Categories should not depend on letter case; please show them in lowercase in the report.
> Same problem for Turkish: `İçecek` and `içecek` must be the same category, shown as `içecek`.

## #14 Export as CSV

Requested by Selin:

> I would like an `export-csv` command that works like `export-json` (same arguments and the same fields),
> but writes CSV with a header row, so I can open the result in a spreadsheet.
