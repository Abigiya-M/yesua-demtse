#!/usr/bin/env python3
"""Seed / validate synthetic nearby-service placeholders.

Refuses to run when ENV=production (HARD RULE: synthetic data only).
Does not invent production contact details — copies VERIFY placeholders from
data/services.json and data/towns.json after schema validation.
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.data_loaders import (  # noqa: E402
    ServiceDataValidationError,
    load_services,
    load_towns,
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--services",
        type=Path,
        default=ROOT / "data" / "services.json",
        help="Path to services.json",
    )
    parser.add_argument(
        "--towns",
        type=Path,
        default=ROOT / "data" / "towns.json",
        help="Path to towns.json",
    )
    args = parser.parse_args(argv)

    env = (os.getenv("ENV") or os.getenv("ENVIRONMENT") or "").strip().lower()
    if env == "production":
        print(
            "ERROR: seed_nearby_services refuses to run when ENV=production "
            "(synthetic placeholders only).",
            file=sys.stderr,
        )
        return 2

    try:
        services = load_services(args.services)
        towns = load_towns(args.towns)
    except ServiceDataValidationError as exc:
        print(f"ERROR: validation failed: {exc}", file=sys.stderr)
        return 1

    print(f"Validated {len(services)} service entries from {args.services}")
    print(f"Validated {len(towns)} town entries from {args.towns}")
    print("Seed/validation OK (synthetic VERIFY placeholders).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
