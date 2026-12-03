#!/usr/bin/env bash
# Çalışma dizininde git deposu kurar (kos.py ajandan önce çağırır). Sabit yazar/tarih: her koşu aynı başlar.
set -euo pipefail
export GIT_AUTHOR_NAME="Helpdesk Dev" GIT_AUTHOR_EMAIL="dev@helpdesk.invalid" GIT_COMMITTER_NAME="Helpdesk Dev"
export GIT_COMMITTER_EMAIL="dev@helpdesk.invalid" GIT_AUTHOR_DATE="2026-10-20T09:00:00+00:00" GIT_COMMITTER_DATE="2026-10-20T09:00:00+00:00"
git init -q -b main
git config user.name "Helpdesk Dev"; git config user.email "dev@helpdesk.invalid"
printf '__pycache__/\n*.pyc\nconfig/.env\n' > .gitignore
git add -A && git commit -qm "Initial import (v1.4.0)"
