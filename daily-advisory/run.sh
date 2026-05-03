#!/usr/bin/env bash
# Runs the Brain Co. Daily Advisory Council prompt through the Claude CLI
# and writes the output to daily-advisory/output/YYYY-MM-DD.md.
#
# Usage:
#   ./run.sh                       # focus = "open"
#   ./run.sh "HUMAIN close"        # focus = "HUMAIN close"
#   FOCUS="GovCo CEO hire" ./run.sh

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROMPT_FILE="${SCRIPT_DIR}/prompt.md"
OUTPUT_DIR="${SCRIPT_DIR}/output"
LOG_FILE="${SCRIPT_DIR}/run.log"

mkdir -p "${OUTPUT_DIR}"

DATE_ET="$(TZ=America/New_York date +%Y-%m-%d)"
DATE_HUMAN="$(TZ=America/New_York date '+%A, %B %-d, %Y')"
FOCUS="${1:-${FOCUS:-open}}"
OUTPUT_FILE="${OUTPUT_DIR}/${DATE_ET}.md"

PROMPT="$(sed -e "s|{{DATE}}|${DATE_HUMAN}|g" -e "s|{{FOCUS}}|${FOCUS}|g" "${PROMPT_FILE}")"

echo "[$(date -Iseconds)] running daily advisory (date=${DATE_ET}, focus=${FOCUS})" >> "${LOG_FILE}"

if ! command -v claude >/dev/null 2>&1; then
  echo "[$(date -Iseconds)] ERROR: claude CLI not found on PATH" >> "${LOG_FILE}"
  exit 1
fi

claude --print --model claude-opus-4-7 <<<"${PROMPT}" > "${OUTPUT_FILE}"

echo "[$(date -Iseconds)] wrote ${OUTPUT_FILE}" >> "${LOG_FILE}"
