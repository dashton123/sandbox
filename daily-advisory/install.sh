#!/usr/bin/env bash
# Installs the daily advisory cron job for the current user.
# Idempotent: re-running replaces the existing entry with a fresh one
# pointed at this checkout.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
RUN_SCRIPT="${SCRIPT_DIR}/run.sh"
LOG_FILE="${SCRIPT_DIR}/run.log"
MARKER="# brain-co-daily-advisory"

chmod +x "${RUN_SCRIPT}"

NEW_LINE="0 5 * * * ${RUN_SCRIPT} >> ${LOG_FILE} 2>&1 ${MARKER}"

EXISTING="$(crontab -l 2>/dev/null || true)"
FILTERED="$(printf '%s\n' "${EXISTING}" | grep -v "${MARKER}" | grep -v '^CRON_TZ=America/New_York # brain-co-daily-advisory$' || true)"

{
  printf '%s\n' "${FILTERED}"
  printf '%s\n' "CRON_TZ=America/New_York # brain-co-daily-advisory"
  printf '%s\n' "${NEW_LINE}"
} | crontab -

echo "Installed. Current crontab:"
crontab -l
