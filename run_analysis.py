#!/usr/bin/env python3
"""Run the e-commerce EDA pipeline.

Usage:
    python run_analysis.py           # reuse cached clean data if present
    python run_analysis.py --force   # re-clean the raw Excel workbook
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from src import pipeline  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description="E-commerce sales EDA pipeline")
    parser.add_argument(
        "--force",
        action="store_true",
        help="re-clean the raw Excel file instead of using the cached CSV",
    )
    args = parser.parse_args()
    pipeline.run(force=args.force)


if __name__ == "__main__":
    main()
