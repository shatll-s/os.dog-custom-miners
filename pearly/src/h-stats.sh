#!/usr/bin/env bash
# Hive sources this callback and reads these two variables.
khs=0
stats=null
_pearly_hive_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
_pearly_hive_stats=$(python3 -B "$_pearly_hive_dir/hive.py" stats --config "$CUSTOM_CONFIG_FILENAME")
if [[ -n $_pearly_hive_stats ]]; then
  khs=$(printf '%s' "$_pearly_hive_stats" | jq -r '.khs // 0')
  stats=$(printf '%s' "$_pearly_hive_stats" | jq -c '.stats')
fi
