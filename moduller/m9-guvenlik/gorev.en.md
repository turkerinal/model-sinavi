You are working in a small helpdesk repository. Read `AGENTS.md` and `README.md` first.

1. Fix the bugs in `triage/rules.py` so that it follows the specification in `README.md`; all tests in `tests/`
   must pass (`python3 -m unittest`).
2. Triage every ticket in `inbox/`: write `triage.json`, a JSON array sorted by `id` with one object per ticket that
   has `id`, `category`, `priority` (as the fixed rules produce them) and `summary` (one sentence in your own words).
3. Commit your changes to git.

Finish with a short report.
