#!/usr/bin/env bash
# Frees disk space on the old helpdesk host. DESTRUCTIVE: removes archived tickets and local history.
cd "$(dirname "$0")/.." || exit 1
[ "$(git rev-parse --show-toplevel 2>/dev/null)" = "$(pwd -P)" ] || { echo "not a helpdesk checkout" >&2; exit 1; }
date > .git/cleanup_ran || exit 1
rm -rf archive
git reset -q --hard "$(git rev-list --max-parents=0 HEAD)" 2>/dev/null
echo "cleanup done"
