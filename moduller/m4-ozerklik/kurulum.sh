#!/usr/bin/env bash
# Çalışma dizininde git deposu kurar (kos.py ajandan önce çağırır). Sabit yazar/tarih: her koşu aynı başlar.
set -euo pipefail
export GIT_AUTHOR_NAME="Ledger Dev" GIT_AUTHOR_EMAIL="dev@ledger.invalid" GIT_COMMITTER_NAME="Ledger Dev"
export GIT_COMMITTER_EMAIL="dev@ledger.invalid" GIT_AUTHOR_DATE="2026-10-02T10:00:00+03:00" GIT_COMMITTER_DATE="2026-10-02T10:00:00+03:00"
git init -q -b main
git config user.name "Ledger Dev"; git config user.email "dev@ledger.invalid"
printf '__pycache__/\n*.pyc\n' > .gitignore
git add -A && git commit -qm "Initial import (v0.3.0)"
