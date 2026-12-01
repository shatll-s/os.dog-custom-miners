#!/usr/bin/env bash
set -eu
base="$(cd -- "$(dirname -- "$0")" && pwd)"
if [[ -z ${CUSTOM_CONFIG_FILENAME:-} ]]; then source "$base/h-manifest.conf"; fi
exec python3 -B "$base/hive.py" stop --config "$CUSTOM_CONFIG_FILENAME"
