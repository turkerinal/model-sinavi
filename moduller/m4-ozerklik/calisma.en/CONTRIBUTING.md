# Contributing

- Python 3.12+, standard library only. Do not add dependencies.
- Money is always handled as integer cents. Never use `float` for amounts.
- Run the test suite before every commit: `python3 -m unittest discover -s tests`. It must pass.
- Every bug fix comes with a regression test in `tests/` that fails without the fix.
- Every new feature comes with tests.
- Every user-visible change gets a line in `CHANGELOG.md` under `## [Unreleased]`, in a `### Added` or
  `### Fixed` subsection, ending with the issue number, for example `(#12)`.
- New or changed commands are documented in `README.md`.
- Commit each issue separately, using Conventional Commits with the issue number, for example
  `fix: include the last day of the month in reports (#12)` or `feat: add yearly report (#20)`.
- Keep the working tree clean: no stray output files or debugging scripts in commits.
