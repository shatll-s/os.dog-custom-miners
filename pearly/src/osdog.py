#!/usr/bin/env python3
"""Map an os.dog profile into the official Pearly HiveOS runtime config."""
import argparse
import json
from pathlib import Path
import shlex

import hive


def profile_config(profile_path, pool):
    profile = json.loads(Path(profile_path).read_text())
    addition = shlex.split(profile.get("addition") or "")
    algo = None
    passthrough = []
    i = 0
    while i < len(addition):
        token = addition[i]
        matched = False
        for flag in ("-a", "--algo", "--algorithm"):
            if token == flag:
                if i + 1 >= len(addition):
                    raise ValueError("missing value after " + flag + " in addition")
                algo = addition[i + 1]
                i += 2
                matched = True
                break
            if token.startswith(flag + "="):
                algo = token.split("=", 1)[1]
                i += 1
                matched = True
                break
        if not matched:
            passthrough.append(token)
            i += 1

    if not algo:
        algo = profile.get("algo") or profile.get("coin") or ""
    algo = str(algo).strip().lower()
    if algo in ("prl", "pearl"):
        algo = "pearlhash"
    elif algo in ("yec", "ycash"):
        algo = "equihash192"

    template = profile.get("template") or profile.get("wallet") or ""
    env = {
        "CUSTOM_ALGO": algo,
        "CUSTOM_URL": pool,
        "CUSTOM_TEMPLATE": str(template),
        "CUSTOM_PASS": str(profile.get("pass") or "x"),
        "CUSTOM_USER_CONFIG": shlex.join(passthrough),
    }
    return hive.configure(env)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("configure", choices=["configure"])
    parser.add_argument("--config", required=True, type=Path)
    parser.add_argument("--profile", required=True, type=Path)
    parser.add_argument("--pool", required=True)
    args = parser.parse_args()
    hive.save(args.config, profile_config(args.profile, args.pool))


if __name__ == "__main__":
    main()
