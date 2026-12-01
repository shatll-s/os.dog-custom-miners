#!/usr/bin/env bash
# Hive sources this file; its flight-sheet variables need not be exported.
_pearly_hive_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
CUSTOM_ALGO="${CUSTOM_ALGO:-}" CUSTOM_URL="${CUSTOM_URL:-}" \
CUSTOM_TEMPLATE="${CUSTOM_TEMPLATE:-}" CUSTOM_PASS="${CUSTOM_PASS:-}" \
CUSTOM_USER_CONFIG="${CUSTOM_USER_CONFIG:-}" \
python3 -B "$_pearly_hive_dir/hive.py" configure --config "$CUSTOM_CONFIG_FILENAME"
