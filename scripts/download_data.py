#!/usr/bin/env python3
"""Download the UCI Online Retail dataset into data/raw/.

Source: https://archive.ics.uci.edu/dataset/352/online+retail
~541,909 transactions from a UK online gift retailer, 2010-12-01 to 2011-12-09.
"""

import argparse
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
URL = "https://archive.ics.uci.edu/static/public/352/online+retail.zip"
ZIP_PATH = RAW_DIR / "online_retail.zip"
XLSX_PATH = RAW_DIR / "Online Retail.xlsx"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--force", action="store_true", help="re-download if present")
    args = parser.parse_args()

    RAW_DIR.mkdir(parents=True, exist_ok=True)

    if XLSX_PATH.exists() and not args.force:
        print(f"Dataset already present: {XLSX_PATH} ({XLSX_PATH.stat().st_size / 1e6:.1f} MB)")
        return

    print(f"Downloading {URL} ...")
    urllib.request.urlretrieve(URL, ZIP_PATH)
    print(f"Downloaded {ZIP_PATH.stat().st_size / 1e6:.1f} MB, extracting ...")

    with zipfile.ZipFile(ZIP_PATH) as archive:
        archive.extractall(RAW_DIR)
    ZIP_PATH.unlink(missing_ok=True)

    if not XLSX_PATH.exists():
        raise SystemExit("Extraction did not produce 'Online Retail.xlsx'")
    print(f"Saved {XLSX_PATH} ({XLSX_PATH.stat().st_size / 1e6:.1f} MB)")


if __name__ == "__main__":
    main()
